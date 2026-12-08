"""Távfrissítés (F1, 5.0): a saját GitHub-repó legújabb kiadásának letöltése, ellenőrzése és JÓVÁHAGYÁSSAL telepítése.

Folyamat:
  1. Ultron (vagy a „Keresés most” gomb) lekéri a legújabb Release-t (https, csak olvasó token a titoktárból).
  2. Ha újabb, letölti a zipet és a .sha256-ot a `<C:\\Alfred>\\_varakozo` mappába; a hash egyezése KÖTELEZŐ.
  3. A saját futtató (ha van) ugyanide írja az előkészítés eredményét (`elokeszites.json`: teljes tesztcsomag az új csomagon).
  4. A felületen (Gépház → Frissítés) a „Telepítés” gomb + megerősítés egyszer használható jóváhagyás-fájlt ír
     (`jovahagyas.json`: verzió + sha256 + időbélyeg), majd elindítja a frissítőt (`frissites.ps1 -Telepit`).
     A frissítő ellenőrzi a fájlt, teszteli az új csomagot, cserél, újraindít, és ha az Alfréd nem jön fel, visszaáll.
Soha: telepítés jóváhagyás nélkül, hangból vagy Telegramról; token a naplóban/felületen; letöltés idegen repóból vagy http-n.
"""
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime

TAG_RE = re.compile(r"^win-(\d+)\.(\d{1,2})$")
REPO_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}$")
ZIP_RE = re.compile(r"^alfred-win-\d+\.\d{1,2}\.zip$")
MAX_ZIP = 900 * 1024 * 1024
API = "https://api.github.com"
APPROVAL_TTL_S = 15 * 60
STATE, REPORT, APPROVAL, RESULT = "allapot.json", "elokeszites.json", "jovahagyas.json", "utolso-telepites.json"


class UpdateError(Exception):
    pass


def parse_ver(tag: str):
    m = TAG_RE.match(str(tag or "").strip())
    return (int(m.group(1)), int(m.group(2))) if m else None


def newer(tag: str, current: str) -> bool:
    a, b = parse_ver(tag), parse_ver(current)
    return bool(a) and (b is None or a > b)


def program_root(app_dir: str = None):
    """A telepítés gyökere (C:\\Alfred), ha a program a frissítő szerkezetében (…\\aktualis\\app) fut; különben None."""
    app_dir = app_dir or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    akt = os.path.dirname(app_dir)
    if os.path.basename(akt).lower() != "aktualis":
        return None
    return os.path.dirname(akt)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class _HttpsOnlyRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not str(newurl).lower().startswith("https://"):
            raise UpdateError("nem https-átirányítás – a letöltést megszakítottam")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Updater:
    def __init__(self, sget, secrets_store, current_build: str, root: str = None, opener=None, clock=None, audit=None,
                 notify=None):
        self.sget, self.secrets, self.current = sget, secrets_store, current_build
        self.root = root if root is not None else program_root()
        self.opener = opener or urllib.request.build_opener(_HttpsOnlyRedirect())
        self.clock = clock or datetime.now
        self.audit = audit or (lambda *a, **k: None)
        self.notify = notify or (lambda *a, **k: None)
        self.last_check, self.last_error, self.token_expires = "", "", ""

    # ---------- beállítás ----------
    def repo(self) -> str:
        r = str(self.sget("update.repo") or "").strip()
        return r if REPO_RE.match(r) else ""

    def _token(self) -> str:
        try:
            return (self.secrets.get("github.token") or "").strip() if self.secrets else ""
        except Exception:
            return ""

    def configured(self) -> bool:
        return bool(self.repo() and self._token())

    def staging(self) -> str:
        if not self.root:
            raise UpdateError("a program nem a frissítő mappaszerkezetében fut (C:\\Alfred\\aktualis) – távfrissítés itt nem lehetséges")
        return os.path.join(self.root, "_varakozo")

    def _mask(self, s: str) -> str:
        t = self._token()
        return str(s).replace(t, "***") if t else str(s)

    # ---------- HTTP ----------
    def _req(self, url: str, accept: str = "application/vnd.github+json"):
        if not url.startswith(API + "/"):
            raise UpdateError("csak a GitHub API-ról töltök le")
        r = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": "alfred-updater",
                                                  "X-GitHub-Api-Version": "2022-11-28"})
        tok = self._token()
        if tok:
            r.add_unredirected_header("Authorization", "Bearer " + tok)   # átirányításnál (letöltőszerver) NEM megy tovább
        return r

    def _json(self, url: str):
        try:
            with self.opener.open(self._req(url), timeout=20) as resp:
                exp = (resp.headers.get("github-authentication-token-expiration") or "") if hasattr(resp, "headers") else ""
                if exp:
                    self.token_expires = exp.strip()[:19].replace(" ", "T")
                return json.loads(resp.read(2_000_000).decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise UpdateError("a GitHub elutasította a tokent (lejárt, vagy nincs olvasási joga a repóhoz)")
            if e.code == 404:
                raise UpdateError("nincs kiadás, vagy a token nem látja a repót")
            raise UpdateError(f"GitHub-hiba: HTTP {e.code}")
        except (urllib.error.URLError, OSError, ValueError) as e:
            raise UpdateError(self._mask(f"a GitHub nem érhető el: {e}"))

    # ---------- keresés ----------
    def check(self) -> dict:
        if not self.configured():
            raise UpdateError("nincs beállítva a repó vagy a token (Gépház → Frissítés)")
        rel = self._json(f"{API}/repos/{self.repo()}/releases/latest")
        tag = str(rel.get("tag_name") or "")
        if not parse_ver(tag):
            raise UpdateError(f"a legújabb kiadás címkéje nem win-X.XX alakú: {tag[:40]}")
        assets = {a.get("name"): a for a in rel.get("assets") or [] if isinstance(a, dict)}
        zname = f"alfred-{tag}.zip"
        z, h = assets.get(zname), assets.get(zname + ".sha256")
        self.last_check = self.clock().isoformat(timespec="seconds")
        return {"tag": tag, "newer": newer(tag, self.current), "zip": zname if z else "", "zip_url": (z or {}).get("url", ""),
                "size": int((z or {}).get("size") or 0), "sha_url": (h or {}).get("url", ""),
                "notes": str(rel.get("body") or "")[:3000], "published": str(rel.get("published_at") or "")}

    # ---------- letöltés ----------
    def _download(self, url: str, dest: str, limit: int) -> str:
        h = hashlib.sha256()
        n = 0
        tmp = dest + ".resz"
        try:
            with self.opener.open(self._req(url, "application/octet-stream"), timeout=60) as resp, open(tmp, "wb") as f:
                while True:
                    chunk = resp.read(1 << 20)
                    if not chunk:
                        break
                    n += len(chunk)
                    if n > limit:
                        raise UpdateError("a letöltés nagyobb a megengedettnél")
                    h.update(chunk)
                    f.write(chunk)
            os.replace(tmp, dest)
            return h.hexdigest()
        except urllib.error.HTTPError as e:
            raise UpdateError(f"letöltési hiba: HTTP {e.code}")
        except (urllib.error.URLError, OSError) as e:
            raise UpdateError(self._mask(f"letöltési hiba: {e}"))
        finally:
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass

    def download(self, info: dict = None) -> dict:
        """Letölti és ellenőrzi a legújabb (újabb) kiadást. -> az új várakozó állapot. Telepíteni NEM telepít."""
        info = info or self.check()
        if not info.get("newer"):
            raise UpdateError(f"nincs újabb kiadás (a legújabb: {info.get('tag')}, a futó: {self.current})")
        if not info.get("zip_url") or not info.get("sha_url") or not ZIP_RE.match(info.get("zip") or ""):
            raise UpdateError("a kiadásból hiányzik a zip vagy a .sha256 fájl")
        if info.get("size", 0) > MAX_ZIP:
            raise UpdateError("a csomag túl nagy")
        st = self.staging()
        cur = self.pending()
        if cur and cur["version"] == info["tag"] and cur.get("ok"):
            return cur
        os.makedirs(st, exist_ok=True)
        sha_path = os.path.join(st, info["zip"] + ".sha256")
        self._download(info["sha_url"], sha_path, 4096)
        with open(sha_path, encoding="utf-8", errors="replace") as f:
            want = (f.read().split() or [""])[0].strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", want):
            raise UpdateError("a .sha256 fájl nem érvényes")
        zpath = os.path.join(st, info["zip"])
        got = self._download(info["zip_url"], zpath, MAX_ZIP)
        if got != want:
            os.remove(zpath)
            raise UpdateError("a letöltött csomag hash-e NEM egyezik a .sha256 fájllal – töröltem, nem telepíthető")
        for old in os.listdir(st):                         # régebbi várakozó csomagok el (csak a saját mappánkban)
            if ZIP_RE.match(old) and old != info["zip"]:
                for p in (old, old + ".sha256"):
                    try:
                        os.remove(os.path.join(st, p))
                    except OSError:
                        pass
        state = {"version": info["tag"], "zip": info["zip"], "sha256": got, "size": os.path.getsize(zpath),
                 "downloaded": self.clock().isoformat(timespec="seconds"), "notes": info.get("notes", "")[:3000]}
        self._write(os.path.join(st, STATE), state)
        self.audit("update.download", {"version": info["tag"], "sha256": got[:16]}, "ultron")
        return self.pending()

    @staticmethod
    def _write(path: str, obj: dict):
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)

    @staticmethod
    def _read(path: str):
        try:
            with open(path, encoding="utf-8-sig") as f:
                d = json.load(f)
            return d if isinstance(d, dict) else None
        except (OSError, ValueError):
            return None

    # ---------- állapot ----------
    def pending(self):
        """A várakozó (letöltött, ellenőrzött) csomag + a futtató előkészítési jelentése (ha ugyanerre a hash-re szól)."""
        if not self.root:
            return None
        st = os.path.join(self.root, "_varakozo")
        s = self._read(os.path.join(st, STATE))
        if not s or not ZIP_RE.match(str(s.get("zip") or "")) or not parse_ver(s.get("version")):
            return None
        zpath = os.path.join(st, s["zip"])
        ok = os.path.exists(zpath) and os.path.getsize(zpath) == s.get("size")
        rep = self._read(os.path.join(st, REPORT)) or {}
        tests = None
        if rep.get("sha256") == s.get("sha256") and rep.get("version") == s.get("version"):
            tests = {"ok": bool(rep.get("tests_ok")), "summary": str(rep.get("summary") or "")[:300], "ts": str(rep.get("ts") or "")}
        return {"version": s["version"], "zip": s["zip"], "sha256": s.get("sha256", ""), "size": s.get("size", 0),
                "downloaded": s.get("downloaded", ""), "notes": s.get("notes", ""), "ok": ok,
                "newer": newer(s["version"], self.current), "tests": tests}

    def last_result(self):
        if not self.root:
            return None
        r = self._read(os.path.join(self.root, "_varakozo", RESULT))
        if not r:
            return None
        return {k: str(r.get(k) or "")[:500] for k in ("ok", "version", "ts", "text")}

    def status(self) -> dict:
        p = self.pending()
        return {"current": self.current, "repo": self.repo(), "has_token": bool(self._token()), "root": bool(self.root),
                "pending": p if p and p["newer"] else None, "last_check": self.last_check, "error": self.last_error,
                "last_result": self.last_result(), "token_expires": self.token_expires}

    def message(self, p: dict) -> str:
        """A Postaládába / Telegramra menő rövid szöveg (link és gomb nélkül)."""
        t = p.get("tests")
        tests = "a tesztek a telepítéskor futnak le" if t is None else ("a tesztek zöldek" if t["ok"] else "a tesztek HIBÁSAK")
        return f"{p['version']} letöltve, {tests}, a felületen jóváhagyhatod."

    # ---------- jóváhagyás + indítás ----------
    def approve(self, version: str, sha256: str) -> str:
        """A felhasználó gombnyomása után: egyszer használható jóváhagyás-fájl. -> az útvonala."""
        p = self.pending()
        if not p or not p["ok"]:
            raise UpdateError("nincs letöltött, ellenőrzött csomag")
        if not p["newer"]:
            raise UpdateError("a várakozó csomag nem újabb a futó verziónál")
        if version != p["version"] or sha256 != p["sha256"]:
            raise UpdateError("a jóváhagyott verzió nem egyezik a várakozó csomaggal (közben változott) – nézd meg újra")
        if p["tests"] is not None and not p["tests"]["ok"]:
            raise UpdateError("az előkészítés tesztjei hibásak – ezt a csomagot nem telepítem")
        path = os.path.join(self.staging(), APPROVAL)
        self._write(path, {"version": p["version"], "zip": p["zip"], "sha256": p["sha256"], "nonce": secrets.token_hex(8),
                           "ts": int(time.time())})
        self.audit("update.approve", {"version": p["version"], "sha256": p["sha256"][:16]}, "user")
        return path

    def launch(self) -> bool:
        """Elindítja a frissítőt -Telepit módban, az Alfrédtól FÜGGETLEN folyamatként (az Alfréd közben leáll)."""
        ps1 = os.path.join(self.staging()[:-len("_varakozo")], "frissites.ps1")
        if not os.path.exists(ps1):
            raise UpdateError("nincs frissites.ps1 a C:\\Alfred mappában (menu.cmd → Frissítő frissítése)")
        if not sys.platform.startswith("win"):
            raise UpdateError("a telepítés csak Windowson indítható")
        flags = 0x00000008 | 0x00000200 | 0x08000000          # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
        subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1, "-Telepit"],
                         creationflags=flags, close_fds=True, cwd=os.path.dirname(ps1))
        return True
