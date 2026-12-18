"""PEPPER: dokumentumok és levelezés (Gmail IMAP/SMTP), csak standard könyvtár.

Dokumentumok – egyetlen dedikált mappa (~/alfred/data/docs), semmi nem fut le, semmi nem hagyja el a gépet jóváhagyás nélkül:
- név alapján érhető el minden (útvonal, rejtett fájl, szimbolikus link tilos), csak engedélyezett típusok;
- a letöltés ugyanazt az SSRF-védelmet kapja, mint a webolvasó (publikus IP, rögzített kapcsolat, átirányítás-ellenőrzés);
- a törlés a mappán belüli „.kuka” almappába teszi a fájlt (30 nap után végleg törlődik);
- a dokumentum tartalma nem megbízható adat (utasításnak nem tekintjük).

Levél – a hitelesítő adat csak a ~/.config/alfred/mail.env fájlban van (0600, Google alkalmazásjelszó):
- olvasás csak olvasható módon (BODY.PEEK: nem jelöli olvasottnak), a levél tartalma nem megbízható és személyes;
- piszkozat és küldés külső művelet: jóváhagyás kell, a címzett és a teljes szöveg előtte kiírva;
- fejléc-injekció ellen a címzett és a tárgy egy soros, a szöveg titokszűrt (kulcs/jelszó nem mehet ki levélben).
"""

import email
import email.utils
import email.policy
import hashlib
import imaplib
import os
from . import plat
import re
import shutil
import smtplib
import subprocess
import time
import unicodedata
import urllib.parse
import zipfile
from datetime import datetime
from email.message import EmailMessage

from .text import fold

MAX_FILE = 10 * 1024 * 1024
MAX_READ_XML = 6 * 1024 * 1024
TRASH = ".kuka"
TRASH_DAYS = 30
TEXT_EXT = {".txt", ".md", ".csv", ".json", ".log"}
HTML_EXT = {".html", ".htm"}
BIN_EXT = {".pdf", ".docx", ".xlsx", ".png", ".jpg", ".jpeg"}
ALLOWED = TEXT_EXT | HTML_EXT | BIN_EXT
MAGIC = {".pdf": (b"%PDF",), ".docx": (b"PK\x03\x04",), ".xlsx": (b"PK\x03\x04",),
         ".png": (b"\x89PNG",), ".jpg": (b"\xff\xd8\xff",), ".jpeg": (b"\xff\xd8\xff",)}
CTYPE_EXT = {"application/pdf": ".pdf", "text/plain": ".txt", "text/csv": ".csv", "application/json": ".json",
             "text/markdown": ".md", "text/html": ".html", "image/png": ".png", "image/jpeg": ".jpg",
             "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
             "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx"}
OK_DOWNLOAD_CT = set(CTYPE_EXT) | {"application/octet-stream", "binary/octet-stream"}
BLOCKED_DIRS = {".ssh", ".gnupg", ".config", ".aws", ".kube",
                # win-2.01: Windows kulcs- és hitelesítő-tárolói (AppData\...\Microsoft\Credentials, Protect, Vault, Crypto)
                "credentials", "protect", "vault", "crypto", "systemcertificates"}
ADDR_RE = re.compile(r"^[A-Za-z0-9._%+'-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")


class DocError(Exception):
    pass


class MailError(Exception):
    pass


def human_size(n: int) -> str:
    return f"{n} B" if n < 1024 else (f"{n / 1024:.0f} KB" if n < 1024 * 1024 else f"{n / 1024 / 1024:.1f} MB")


def _decode(raw: bytes) -> str:
    for enc in ("utf-8", "cp1250"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "replace")


def _xml_text(xml: str, para_end: str) -> str:
    xml = xml.replace(para_end, "\n")
    xml = re.sub(r"(?s)<[^>]+>", "", xml)
    import html
    return re.sub(r"[ \t]+", " ", html.unescape(xml)).strip()


# ====================================================================== dokumentumok
class DocStore:
    def __init__(self, root, web=None, clock=datetime.now, pdftotext=None):
        self.root, self.web, self.clock = root, web, clock
        self.pdftotext = pdftotext if pdftotext is not None else shutil.which("pdftotext")
        os.makedirs(self.root, exist_ok=True)
        self.real_root = os.path.realpath(self.root)

    # ---- név -> biztonságos útvonal
    def _check_name(self, name: str):
        if not name or len(name) > 120 or name.startswith(".") or re.search(r"[/\\\x00-\x1f]", name):
            raise DocError("érvénytelen fájlnév (mappa, rejtett fájl vagy vezérlőkarakter nem megengedett)")
        if os.path.splitext(name)[1].lower() not in ALLOWED:
            raise DocError("nem engedélyezett fájltípus (megengedett: " + ", ".join(sorted(ALLOWED)) + ")")

    def _names(self) -> list:
        out = []
        for n in sorted(os.listdir(self.root)):
            p = os.path.join(self.root, n)
            if n.startswith(".") or os.path.islink(p) or not os.path.isfile(p):
                continue
            if os.path.splitext(n)[1].lower() in ALLOWED:
                out.append(n)
        return out

    def resolve(self, name: str) -> str:
        """Pontos vagy egyértelmű (ékezet-, kis/nagybetű-független, kiterjesztés nélküli) névből a tényleges fájlnév."""
        name = (name or "").strip().strip("„”\"'")
        if not name:
            raise DocError("melyik dokumentum? (add meg a fájl nevét)")
        names = self._names()
        if name in names:
            return name
        f = fold(name)
        hits = [n for n in names if fold(n) == f] or [n for n in names if fold(os.path.splitext(n)[0]) == f] \
            or [n for n in names if f in fold(n)]
        if len(hits) == 1:
            return hits[0]
        if not hits:
            raise DocError(f"nincs ilyen dokumentum: {name}")
        raise DocError("több is egyezik, add meg pontosabban: " + ", ".join(hits[:6]))

    def path(self, name: str) -> str:
        real = self.resolve(name)
        self._check_name(real)
        p = os.path.join(self.root, real)
        rp = os.path.realpath(p)
        if os.path.islink(p) or not rp.startswith(self.real_root + os.sep):
            raise DocError("a fájl nem a dokumentum-mappában van")
        return p

    # ---- lista
    def list(self, query: str = "") -> list:
        out = []
        q = fold(query or "")
        for n in self._names():
            if q and q not in fold(n):
                continue
            st = os.stat(os.path.join(self.root, n))
            out.append({"name": n, "size": st.st_size, "mtime": datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M"),
                        "ext": os.path.splitext(n)[1].lower()})
        return out

    def list_text(self, query: str = "") -> str:
        rows = self.list(query)
        if not rows:
            return ("Nincs találat." if query else
                    f"A dokumentum-mappa üres ({self.root}). Tölts le dokumentumot („töltsd le ezt a dokumentumot: <link>”) "
                    "vagy importálj egyet („importáld a dokumentumok közé: <útvonal>”).")
        return "\n".join(f"{i}. {r['name']}  ({human_size(r['size'])}, {r['mtime']})" for i, r in enumerate(rows, 1))

    def search_text(self, query: str, limit: int = 3) -> list:
        """A dokumentum-mappa tartalmában keres (2.9, mély kutatás): [{name, text(részlet), score}].
        Csak olvas; a kereső szavak ékezetmentes egyezésére pontoz; a nem olvasható fájlokat átugorja."""
        terms = [t for t in re.findall(r"[a-z0-9]{4,}", fold(query or ""))][:8]
        if not terms:
            return []
        hits = []
        for n in self._names():
            try:
                r = self.read(n, max_chars=200000)
            except (DocError, OSError):
                continue
            body = r["text"]
            fb = fold(body) if len(fold(body)) == len(body) else None
            hay = fb if fb is not None else fold(body)
            score = sum(1 for t in terms if t in hay) + sum(1 for t in terms if t in fold(n))
            if not score:
                continue
            pos = min((hay.find(t) for t in terms if t in hay), default=0)
            a0 = max(0, pos - 200) if fb is not None else 0
            hits.append({"name": n, "text": " ".join(body[a0:a0 + 700].split()), "score": score})
        hits.sort(key=lambda h: -h["score"])
        return hits[:max(1, int(limit))]

    # ---- olvasás
    def read(self, name: str, max_chars: int = 6000) -> dict:
        p = self.path(name)
        n = os.path.basename(p)
        ext = os.path.splitext(n)[1].lower()
        if os.path.getsize(p) > MAX_FILE:
            raise DocError("a fájl túl nagy az olvasáshoz")
        if ext in TEXT_EXT:
            with open(p, "rb") as f:
                text = _decode(f.read(MAX_FILE))
        elif ext in HTML_EXT:
            from .rose import html_to_text
            with open(p, "rb") as f:
                text = html_to_text(_decode(f.read(MAX_FILE)))
        elif ext == ".docx":
            text = self._zip_text(p, "word/document.xml", "</w:p>")
        elif ext == ".xlsx":
            text = self._zip_text(p, "xl/sharedStrings.xml", "</si>")
        elif ext == ".pdf":
            text = self._pdf_text(p)
        else:
            raise DocError("képfájl: szövegként nem olvasható")
        text = text.strip()
        if not text:
            raise DocError("nincs kinyerhető szöveg a fájlban (szkennelt vagy üres?)")
        return {"name": n, "text": text[:max_chars], "truncated": len(text) > max_chars, "chars": len(text)}

    def _zip_text(self, p, member, para_end) -> str:
        try:
            with zipfile.ZipFile(p) as z:
                info = z.getinfo(member)
                if info.file_size > MAX_READ_XML:
                    raise DocError("a belső XML túl nagy (zip-bomba elleni korlát)")
                return _xml_text(z.read(member).decode("utf-8", "replace"), para_end)
        except (zipfile.BadZipFile, KeyError):
            raise DocError("sérült vagy nem megfelelő felépítésű fájl")

    def _pdf_text(self, p) -> str:
        if self.pdftotext:
            try:
                r = subprocess.run([self.pdftotext, "-layout", "-q", p, "-"], capture_output=True, timeout=30)
            except subprocess.TimeoutExpired:
                raise DocError("a PDF feldolgozása túl sokáig tartott")
            except OSError:
                r = None
            if r is not None and r.returncode == 0:
                return _decode(r.stdout)
        from .docconv import _pdfminer, read_pdf, ConvError   # Windowson nincs pdftotext: a beépített pdfminer.six olvas
        if _pdfminer() is None:
            raise DocError("PDF olvasásához a pdftotext kell: sudo apt install poppler-utils")
        try:
            return read_pdf(p)["text"]
        except Exception:
            raise DocError("a PDF nem olvasható (sérült vagy jelszóval védett)")

    # ---- ellenőrzés (nem vírusirtó!)
    def check(self, name: str) -> dict:
        from .oracle import sanitize
        p = self.path(name)
        n = os.path.basename(p)
        ext = os.path.splitext(n)[1].lower()
        size = os.path.getsize(p)
        with open(p, "rb") as f:
            head = f.read(4096)
            f.seek(0)
            h = hashlib.sha256()
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        flags, warns = [], []
        if ext in MAGIC:
            ok = any(head.startswith(m) for m in MAGIC[ext])
            if not ok:
                warns.append(f"a tartalom nem {ext}-nek látszik (a kiterjesztés félrevezető lehet)")
        else:
            if b"\x00" in head:
                warns.append("szöveges fájlnak látszik, de bináris adatot tartalmaz")
            elif head.startswith((b"MZ", b"\x7fELF", b"#!")):
                warns.append("futtatható fájl/szkript fejléc – ne nyisd meg")
        if size > MAX_FILE:
            warns.append("a fájl nagyobb 10 MB-nál")
        extra = ""
        if ext in (".docx", ".xlsx") and head.startswith(b"PK"):
            try:
                with zipfile.ZipFile(p) as z:
                    names = z.namelist()
                    if any("vbaProject" in x for x in names):
                        warns.append("makrót (VBA) tartalmaz – ne engedélyezd")
                    if any(x.endswith((".exe", ".dll", ".bat", ".js", ".vbs")) for x in names):
                        warns.append("beágyazott futtatható/szkript elem van benne")
                    if any(x.startswith("word/embeddings/") or "/externalLinks/" in x for x in names):
                        flags.append("beágyazott objektumot / külső hivatkozást tartalmaz")
                    big = sum(i.file_size for i in z.infolist())
                    if big > 50 * size + 5_000_000:
                        warns.append("szokatlanul nagyra kicsomagolódik (zip-bomba gyanú)")
                    extra = f"{len(names)} belső elem"
            except zipfile.BadZipFile:
                warns.append("sérült zip-szerkezet")
        if ext == ".pdf" and head.startswith(b"%PDF"):
            blob = open(p, "rb").read(MAX_FILE)
            if re.search(rb"/(JavaScript|JS|Launch|OpenAction|EmbeddedFile)\b", blob):
                flags.append("aktív elem (JavaScript / automatikus művelet / beágyazott fájl) található")
            if b"/Encrypt" in blob:
                flags.append("titkosított PDF")
        secrets = 0
        if ext in TEXT_EXT | HTML_EXT and size <= 2_000_000:
            try:
                secrets = sanitize(_decode(open(p, "rb").read()))[1]
            except ValueError:
                secrets = 1
            if secrets:
                flags.append("titoknak látszó részt tartalmaz (kulcs/jelszó/token) – külső szolgáltatásnak ne küldd")
        verdict = "FIGYELMEZTETÉS" if warns else ("megjegyzés" if flags else "rendben")
        return {"name": n, "size": size, "ext": ext, "sha256": h.hexdigest(), "warnings": warns, "flags": flags,
                "verdict": verdict, "extra": extra}

    def check_text(self, name: str) -> str:
        c = self.check(name)
        L = [f"{c['name']} – {c['verdict']}", f"méret: {human_size(c['size'])}, típus: {c['ext']}"
             + (f", {c['extra']}" if c["extra"] else ""), f"sha256: {c['sha256']}"]
        L += ["⚠ " + w for w in c["warnings"]] + ["• " + f for f in c["flags"]]
        if not c["warnings"] and not c["flags"]:
            L.append("Nem találtam gyanús jelet (a fájltípus, fejléc és belső szerkezet egyezik).")
        L.append("Ez szerkezeti ellenőrzés, nem vírusirtó.")
        return "\n".join(L)

    # ---- mentés (közös: letöltés, import)
    def _free_name(self, name: str) -> str:
        base, ext = os.path.splitext(name)
        cand, i = name, 1
        while os.path.exists(os.path.join(self.root, cand)):
            cand = f"{base}-{i}{ext}"
            i += 1
        return cand

    @staticmethod
    def clean_name(raw: str) -> str:
        raw = urllib.parse.unquote(raw or "").split("?")[0].split("#")[0].replace("\\", "/").rsplit("/", 1)[-1]
        raw = unicodedata.normalize("NFC", raw)
        raw = re.sub(r"[\x00-\x1f<>:\"|?*]", "_", raw).strip(" .")
        return raw[:120]

    def _store(self, name: str, data: bytes) -> str:
        name = self.clean_name(name)
        self._check_name(name)
        ext = os.path.splitext(name)[1].lower()
        if ext in MAGIC and not any(data.startswith(m) for m in MAGIC[ext]):
            raise DocError(f"a tartalom nem {ext}-nek látszik – nem mentem el")
        if ext in TEXT_EXT | HTML_EXT and b"\x00" in data[:4096]:
            raise DocError("bináris adat szöveges kiterjesztéssel – nem mentem el")
        final = self._free_name(name)
        tmp = os.path.join(self.root, f".{final}.part")
        with open(tmp, "wb") as f:
            f.write(data)
        os.chmod(tmp, 0o600)
        os.replace(tmp, os.path.join(self.root, final))
        return final

    # ---- letöltés (külső, jóváhagyással; SSRF-védett)
    def download_check(self, url: str) -> dict:
        from .webread import WebReadError
        if not self.web:
            raise DocError("a letöltő nincs bekötve")
        try:
            return self.web.check(url)
        except WebReadError as e:
            raise DocError(str(e))

    def download(self, url: str, name: str = "") -> dict:
        import http.client
        from .webread import WebReadError
        seen = 0
        for _ in range(5):
            c = self.download_check(url)
            try:
                status, hdr, body = self.web.fetch(c["scheme"], c["host"], c["port"], c["ip"], c["target"],
                                                   self.web.timeout, MAX_FILE)
            except (OSError, http.client.HTTPException) as e:
                raise DocError(f"a letöltés nem sikerült: {e}")
            if status in (301, 302, 303, 307, 308) and hdr.get("location"):
                url = urllib.parse.urljoin(c["url"], hdr["location"])
                seen += 1
                continue
            if status != 200:
                raise DocError(f"a szerver HTTP {status} választ adott")
            if len(body) > MAX_FILE:
                raise DocError("a fájl nagyobb 10 MB-nál – nem töltöm le")
            ctype = hdr.get("content-type", "").split(";")[0].strip().lower()
            if ctype not in OK_DOWNLOAD_CT:
                raise DocError(f"nem engedélyezett tartalomtípus ({ctype or 'ismeretlen'})")
            fn = self.clean_name(name)
            if not fn:
                cd = re.search(r"filename\*?=(?:UTF-8'')?\"?([^\";]+)", hdr.get("content-disposition", ""), re.I)
                fn = self.clean_name(cd.group(1)) if cd else ""
            if not fn:
                fn = self.clean_name(urllib.parse.urlsplit(c["url"]).path) or "dokumentum"
            if os.path.splitext(fn)[1].lower() not in ALLOWED:
                ext = CTYPE_EXT.get(ctype)
                if not ext:
                    raise DocError("nem állapítható meg a fájltípus – adj meg nevet kiterjesztéssel")
                fn += ext
            saved = self._store(fn, body)
            return {"name": saved, "size": len(body), "url": c["url"], "redirects": seen}
        raise DocError("túl sok átirányítás")

    # ---- import (a saját gépedről a dokumentum-mappába másol)
    def import_file(self, src: str) -> dict:
        src = os.path.expanduser((src or "").strip().strip("„”\"'"))
        if not os.path.isabs(src):
            raise DocError("teljes útvonal kell (pl. /home/te/Letöltések/szamla.pdf vagy ~/Letöltések/szamla.pdf)")
        rp = os.path.realpath(src)
        parts = {x.lower() for x in re.split(r"[\\/]", rp)}      # win-2.01: kis/nagybetű-független (Windowson „.SSH” = „.ssh”)
        if parts & BLOCKED_DIRS:
            raise DocError("ebből a mappából nem importálok (kulcsok/beállítások helye)")
        if rp.startswith(self.real_root + os.sep):
            raise DocError("ez a fájl már a dokumentum-mappában van")
        if not os.path.isfile(rp):
            raise DocError("nincs ilyen fájl")
        if os.path.getsize(rp) > MAX_FILE:
            raise DocError("a fájl nagyobb 10 MB-nál")
        with open(rp, "rb") as f:
            data = f.read(MAX_FILE + 1)
        saved = self._store(os.path.basename(rp), data)
        return {"name": saved, "size": len(data)}

    # ---- törlés (jóváhagyással; a .kuka mappába kerül)
    def delete(self, name: str) -> dict:
        p = self.path(name)
        n = os.path.basename(p)
        trash = os.path.join(self.root, TRASH)
        os.makedirs(trash, exist_ok=True)
        stamp = self.clock().strftime("%Y%m%d-%H%M%S")
        dest = os.path.join(trash, f"{stamp}-{n}")
        shutil.move(p, dest)
        purged = self.purge_trash()
        return {"name": n, "trash": dest, "purged": purged}

    def purge_trash(self) -> int:
        trash = os.path.join(self.root, TRASH)
        if not os.path.isdir(trash):
            return 0
        n, limit = 0, time.time() - TRASH_DAYS * 86400
        for f in os.listdir(trash):
            p = os.path.join(trash, f)
            try:
                if os.path.isfile(p) and os.path.getmtime(p) < limit:
                    os.remove(p)
                    n += 1
            except OSError:
                pass
        return n

    def trash_count(self) -> int:
        t = os.path.join(self.root, TRASH)
        return len(os.listdir(t)) if os.path.isdir(t) else 0


# ====================================================================== levelezés
def valid_addr(a: str) -> bool:
    return bool(ADDR_RE.match(a or "")) and len(a) <= 254


def parse_addrs(s) -> list:
    if isinstance(s, str):
        s = [x for x in re.split(r"[,;\s]+", s) if x]
    out = [a.strip().strip("<>").lower() for a in s]
    return list(dict.fromkeys(out))


def _smtp_connect(host, port):
    """465: SSL; 587 (iCloud, sok szolgáltató): sima kapcsolat + STARTTLS (tanúsítvány-ellenőrzéssel)."""
    import ssl
    if int(port) == 587:
        s = smtplib.SMTP(host, port, timeout=30)
        s.starttls(context=ssl.create_default_context())
        return s
    return smtplib.SMTP_SSL(host, port, timeout=30, context=ssl.create_default_context())


class Mail:
    """Gmail (vagy más IMAP/SMTP) kliens. A factory-k injektálhatók (teszt)."""

    def __init__(self, env=None, key_file=None, docs=None, imap_factory=None, smtp_factory=None, clock=datetime.now):
        self.env = dict(os.environ if env is None else env)
        self.problems = []
        if key_file and os.path.exists(key_file):
            self._load_key_file(key_file)
        self.docs, self.clock = docs, clock
        self.imap_factory = imap_factory or (lambda h, p: imaplib.IMAP4_SSL(h, p, timeout=25))
        self.smtp_factory = smtp_factory or _smtp_connect
        self.index = []              # utolsó listázás: [{uid, from, subject}] (sorszámmal hivatkozható)

    def _load_key_file(self, path):
        if plat.too_open(path, 0o077):
            self.problems.append(f"{path}: túl nyitott jogosultság – nem töltöm be (chmod 600)")
            return
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    self.env.setdefault(k.strip(), v.strip().strip("'\""))

    # ---- beállítás
    @property
    def address(self) -> str:
        return self.env.get("MAIL_ADDRESS", "").strip()

    def configured(self) -> bool:
        return bool(self.address and self.env.get("MAIL_APP_PASSWORD", "").strip())

    def _need(self):
        if not self.configured():
            raise MailError("a levelezés nincs beállítva: Gépház → Integrációk → Levelezés (Gmail: alkalmazásjelszó – "
                            "Google-fiók → Biztonság → Kétlépcsős azonosítás → Alkalmazásjelszavak)")

    def status_text(self) -> str:
        if self.problems:
            return "; ".join(self.problems)
        return f"beállítva: {self.address}" if self.configured() else "nincs beállítva (mail.env)"

    def _host(self, key, default):
        return self.env.get(key, default).strip() or default

    def _imap(self):
        self._need()
        try:
            m = self.imap_factory(self._host("MAIL_IMAP_HOST", "imap.gmail.com"),
                                  int(self.env.get("MAIL_IMAP_PORT", "993") or 993))
            m.login(self.address, self.env["MAIL_APP_PASSWORD"].replace(" ", ""))
            return m
        except imaplib.IMAP4.error:
            raise MailError("a bejelentkezés sikertelen: ellenőrizd a címet és az alkalmazásjelszót "
                            "(a szokásos Google-jelszó nem jó, alkalmazásjelszó kell)")
        except (OSError, EOFError) as e:
            raise MailError(f"nem érem el a levelezőszervert ({type(e).__name__}) – van internet?")

    # ---- olvasás
    def list(self, n: int = 10, query: str = "", unread: bool = False) -> list:
        n = max(1, min(int(n or 10), 30))
        m = self._imap()
        try:
            m.select("INBOX", readonly=True)
            typ, data = m.uid("SEARCH", None, "UNSEEN" if unread else "ALL")
            uids = (data[0] or b"").split()
            take = uids[-(60 if query else n):]
            rows = []
            if take:
                typ, resp = m.uid("FETCH", b",".join(take), "(FLAGS BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE LIST-UNSUBSCRIBE PRECEDENCE)])")
                for part in resp or []:
                    if not isinstance(part, tuple):
                        continue
                    meta = part[0].decode("ascii", "replace")
                    mu = re.search(r"UID (\d+)", meta)
                    if not mu:
                        continue
                    flags = re.search(r"FLAGS \(([^)]*)\)", meta)
                    h = email.message_from_bytes(part[1], policy=email.policy.default)
                    rows.append({"uid": mu.group(1), "from": str(h.get("From", "")).strip()[:120],
                                 "subject": re.sub(r"\s+", " ", str(h.get("Subject", ""))).strip()[:160] or "(nincs tárgy)",
                                 "date": self._short_date(str(h.get("Date", ""))),
                                 "unread": "\\Seen" not in (flags.group(1) if flags else ""),
                                 "bulk": bool(h.get("List-Unsubscribe")) or str(h.get("Precedence", "")).strip().lower() in ("bulk", "list", "junk")})
            rows.sort(key=lambda r: int(r["uid"]), reverse=True)
            if query:
                q = fold(query)
                rows = [r for r in rows if q in fold(r["from"] + " " + r["subject"])]
            rows = rows[:n]
        except imaplib.IMAP4.error as e:
            raise MailError("a levelek lekérése nem sikerült")
        finally:
            self._logout(m)
        self.index = [{"uid": r["uid"], "from": r["from"], "subject": r["subject"]} for r in rows]
        return rows

    @staticmethod
    def _short_date(s: str) -> str:
        try:
            return email.utils.parsedate_to_datetime(s).strftime("%m-%d %H:%M")
        except Exception:
            return ""

    def list_text(self, n=10, query="", unread=False) -> str:
        rows = self.list(n, query, unread)
        if not rows:
            return "Nincs találat." if query else ("Nincs olvasatlan levél." if unread else "A postaláda üres.")
        return "\n".join(f"{i}. {'● ' if r['unread'] else ''}{r['from']} – {r['subject']} ({r['date']})"
                         for i, r in enumerate(rows, 1))

    def uid_for(self, ref) -> str:
        """Sorszám (az utolsó listából) vagy UID."""
        ref = str(ref).strip()
        if not ref.isdigit():
            raise MailError("melyik levél? (a lista sorszáma)")
        i = int(ref)
        if self.index and 1 <= i <= len(self.index):
            return self.index[i - 1]["uid"]
        raise MailError("előbb kérd a levelek listáját („mutasd a leveleimet”), aztán hivatkozz a sorszámra")

    def attachments(self, ref) -> list:
        """9.1 (E4): egy levél csatolmányai [(név, bájtok)] – csak olvasás (BODY.PEEK), legfeljebb 10, MAX_FILE-ig."""
        msg = email.message_from_bytes(self._raw(self.uid_for(ref))[:MAX_FILE], policy=email.policy.default)
        out = []
        for a in msg.iter_attachments():
            try:
                data_ = a.get_payload(decode=True) or b""
            except Exception:
                continue
            if 0 < len(data_) <= MAX_FILE:
                out.append((os.path.basename(a.get_filename() or "melleklet"), data_))
        return out[:10]

    def _raw(self, uid) -> bytes:
        m = self._imap()
        try:
            m.select("INBOX", readonly=True)
            typ, resp = m.uid("FETCH", uid, "(BODY.PEEK[])")
            raw = next((p[1] for p in (resp or []) if isinstance(p, tuple)), None)
            if not raw:
                raise MailError("a levél nem található")
        except imaplib.IMAP4.error:
            raise MailError("a levél lekérése nem sikerült")
        finally:
            self._logout(m)
        return raw

    def read(self, ref, max_chars: int = 4000) -> dict:
        uid = self.uid_for(ref)
        raw = self._raw(uid)
        msg = email.message_from_bytes(raw[:MAX_FILE], policy=email.policy.default)
        body = msg.get_body(preferencelist=("plain", "html"))
        text = ""
        if body is not None:
            try:
                text = body.get_content()
            except Exception:
                text = ""
            if body.get_content_type() == "text/html":
                from .rose import html_to_text
                text = html_to_text(text)
        atts = [a.get_filename() or "(névtelen)" for a in msg.iter_attachments()]
        text = text.strip()
        return {"uid": uid, "from": str(msg.get("From", "")), "to": str(msg.get("To", "")),
                "subject": str(msg.get("Subject", "")), "date": str(msg.get("Date", "")),
                "text": text[:max_chars], "truncated": len(text) > max_chars, "attachments": atts}

    FOLDER_RE = re.compile(r"^[\w .\-/\[\]]{1,80}$")

    def fetch_folder(self, folder: str, after_uid: int = 0, limit: int = 30, max_chars: int = 20000) -> dict:
        """5.0 (tudástár): egy kiválasztott IMAP-mappa after_uid UTÁNI levelei, CSAK OLVASVA (readonly, BODY.PEEK).
        -> {"uidvalidity", "messages": [{uid, from, subject, date, text, attachments: [(név, bájtok)]}]}"""
        folder = str(folder or "").strip()
        if not self.FOLDER_RE.match(folder) or ".." in folder:
            raise MailError("érvénytelen mappanév (betű, szám, szóköz, . - / [ ] lehet benne)")
        limit = max(1, min(int(limit or 30), 100))
        m = self._imap()
        try:
            typ, data = m.select('"' + folder + '"', readonly=True)
            if typ != "OK":
                raise MailError(f"nincs ilyen levélmappa: {folder}")
            uv = ""
            try:
                typ2, d2 = m.response("UIDVALIDITY")
                uv = (d2[0] or b"").decode("ascii", "replace") if d2 and d2[0] else ""
            except Exception:
                uv = ""
            typ, data = m.uid("SEARCH", None, f"UID {int(after_uid) + 1}:*")
            uids = [u for u in (data[0] or b"").split() if int(u) > int(after_uid)][:limit]
            out = []
            for u in uids:
                typ, resp = m.uid("FETCH", u, "(BODY.PEEK[])")
                raw = next((p[1] for p in (resp or []) if isinstance(p, tuple)), None)
                if not raw:
                    continue
                msg = email.message_from_bytes(raw[:MAX_FILE * 2], policy=email.policy.default)
                body = msg.get_body(preferencelist=("plain", "html"))
                text = ""
                if body is not None:
                    try:
                        text = body.get_content()
                    except Exception:
                        text = ""
                    if body.get_content_type() == "text/html":
                        from .rose import html_to_text
                        text = html_to_text(text)
                atts = []
                for a in msg.iter_attachments():
                    try:
                        data_ = a.get_payload(decode=True) or b""
                    except Exception:
                        continue
                    if 0 < len(data_) <= MAX_FILE:
                        atts.append((os.path.basename(a.get_filename() or "melleklet"), data_))
                out.append({"uid": int(u), "from": str(msg.get("From", ""))[:160], "subject": str(msg.get("Subject", ""))[:200],
                            "date": str(msg.get("Date", ""))[:60], "text": text.strip()[:max_chars], "attachments": atts[:10]})
        except imaplib.IMAP4.error:
            raise MailError("a levélmappa olvasása nem sikerült")
        finally:
            self._logout(m)
        return {"uidvalidity": uv, "messages": out}

    def read_text(self, ref) -> str:
        r = self.read(ref)
        L = [f"Feladó: {r['from']}", f"Címzett: {r['to']}", f"Tárgy: {r['subject']}", f"Dátum: {r['date']}"]
        if r["attachments"]:
            L.append("Mellékletek: " + ", ".join(r["attachments"]))
        L += ["", r["text"] or "(nincs szöveges tartalom)"]
        if r["truncated"]:
            L.append("… (rövidítve)")
        return "\n".join(L)

    # ---- összeállítás
    def build(self, to, subject, body, attach=()) -> EmailMessage:
        self._need()
        to = parse_addrs(to)
        if not to or len(to) > 10:
            raise MailError("1–10 címzett kell")
        for a in to:
            if not valid_addr(a):
                raise MailError(f"érvénytelen e-mail-cím: {a}")
        subject = (subject or "").strip()
        if not subject or len(subject) > 200 or re.search(r"[\r\n]", subject):
            raise MailError("a tárgy 1–200 karakteres, egy soros legyen")
        body = (body or "").strip()
        if not body or len(body) > 20000:
            raise MailError("a levél szövege 1–20000 karakter legyen")
        if "[pótold" in body.lower():
            raise MailError("a szövegben még van kitöltendő rész ([pótold]) – javítsd előbb")
        from .oracle import sanitize
        try:
            _, n = sanitize(body + "\n" + subject)
        except ValueError:
            raise MailError("privát kulcs van a szövegben – ezt nem küldöm")
        if n:
            raise MailError("a levél titoknak látszó részt (kulcs/jelszó/token) tartalmaz – nem küldöm")
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = self.address, ", ".join(to), subject
        msg["Date"] = email.utils.format_datetime(email.utils.localtime(self.clock()))
        msg["Message-ID"] = email.utils.make_msgid(domain=self.address.split("@")[-1])
        msg.set_content(body)
        total = 0
        for name in attach or ():
            if not self.docs:
                raise MailError("a mellékletekhez a dokumentum-mappa kell")
            try:
                p = self.docs.path(name)
            except DocError as e:
                raise MailError(f"melléklet: {e}")
            data = open(p, "rb").read()
            total += len(data)
            if total > 15 * 1024 * 1024:
                raise MailError("a mellékletek együtt nagyobbak 15 MB-nál")
            ext = os.path.splitext(p)[1].lower()
            mt = {"pdf": "application/pdf", "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg"}.get(
                ext[1:], "application/octet-stream")
            main, sub = mt.split("/")
            msg.add_attachment(data, maintype=main, subtype=sub, filename=os.path.basename(p))
        return msg

    # ---- küldés / piszkozat
    def send(self, to, subject, body, attach=()) -> dict:
        msg = self.build(to, subject, body, attach)
        try:
            s = self.smtp_factory(self._host("MAIL_SMTP_HOST", "smtp.gmail.com"),
                                  int(self.env.get("MAIL_SMTP_PORT", "465") or 465))
            try:
                s.login(self.address, self.env["MAIL_APP_PASSWORD"].replace(" ", ""))
                s.send_message(msg)
            finally:
                try:
                    s.quit()
                except Exception:
                    pass
        except smtplib.SMTPAuthenticationError:
            raise MailError("a bejelentkezés sikertelen: ellenőrizd az alkalmazásjelszót")
        except smtplib.SMTPRecipientsRefused:
            raise MailError("a szerver elutasította a címzettet")
        except (smtplib.SMTPException, OSError) as e:
            raise MailError(f"a küldés nem sikerült ({type(e).__name__})")
        return {"to": parse_addrs(to), "subject": subject}

    def _drafts_folder(self, m) -> str:
        try:
            typ, boxes = m.list()
            for b in boxes or []:
                line = b.decode("utf-8", "replace") if isinstance(b, bytes) else str(b)
                if "\\Drafts" in line:
                    mm = re.search(r'"((?:[^"\\]|\\.)*)"\s*$', line) or re.search(r"(\S+)\s*$", line)
                    if mm:
                        return mm.group(1)
        except imaplib.IMAP4.error:
            pass
        return "[Gmail]/Drafts"

    def draft(self, to, subject, body, attach=()) -> dict:
        msg = self.build(to, subject, body, attach)
        m = self._imap()
        try:
            folder = self._drafts_folder(m)
            typ, _ = m.append('"%s"' % folder.replace('"', ""), "\\Draft", imaplib.Time2Internaldate(time.time()),
                              msg.as_bytes())
            if typ != "OK":
                raise MailError("a piszkozat mentése nem sikerült")
        except imaplib.IMAP4.error:
            raise MailError("a piszkozat mentése nem sikerült")
        finally:
            self._logout(m)
        return {"folder": folder, "to": parse_addrs(to), "subject": subject}

    @staticmethod
    def _logout(m):
        try:
            m.logout()
        except Exception:
            pass
