"""Tudásbázis-letöltő (W3.4b): ZIM-csomagok ellenőrzött letöltése a Kiwix hivatalos tárhelyéről, a felületről indítva.

- Forrás KIZÁRÓLAG https://download.kiwix.org/zim/<kategória>/ ; a fájlnevet a könyvtárlistából választja
  (a csomag előtagja + _ÉÉÉÉ-HH.zim, a legújabb). A tükörre irányítás http-je https-re emelve.
- Ellenőrzés: a download.kiwix.org által közölt .sha256; ha nincs, a felhasználónak kell elfogadnia (TOFU),
  különben nem kerül a tudásbázisba. Fájlfej (ZIM) és méret is ellenőrizve.
- Folytatható (Range), .reszleges ideiglenes fájlba; a feladatok állapota a ZIM-mappa .letoltes.json fájljában.
- Csak kattintásra indul; játék / teljes képernyő alatt és akkun szünetel, majd magától folytatódik.
  Újraindítás után a félbemaradt letöltés „szünetel”, a Folytatás gomb viszi tovább.
- Keret: a tudásbázisok összmérete legfeljebb knowledge.quota_gb, és a lemezen 2 GB tartalék marad.
- Régebbi változatot NEM töröl magától (törlés csak a felhasználó kérésére).
"""
import hashlib
import json
import os
import re
import shutil
import threading
import time
import urllib.error
import urllib.request

BASE = "https://download.kiwix.org/zim/"
GB = 1024 ** 3
RESERVE = 2 * GB
CHUNK = 1024 * 1024
SAFE_NAME = re.compile(r"^[A-Za-z0-9._-]+\.zim$")

# id, csoport, név, kategória-mappa, előtagok (elsőbbségi sorrendben), becsült GB, leírás
CATALOG = [
    ("hu_wp", "Magyar", "Magyar Wikipédia", "wikipedia", ["wikipedia_hu_all_nopic"], 3.5,
     "a teljes magyar Wikipédia, képek nélkül"),
    ("hu_wikt", "Magyar", "Magyar Wikiszótár", "wiktionary", ["wiktionary_hu_all_nopic", "wiktionary_hu_all_maxi"], 0.4,
     "szójelentések, ragozás, fordítások"),
    ("hu_quote", "Magyar", "Magyar Wikidézet", "wikiquote", ["wikiquote_hu_all_nopic", "wikiquote_hu_all_maxi"], 0.05,
     "idézetek, közmondások"),
    ("hu_books", "Magyar", "Magyar Wikikönyvek", "wikibooks", ["wikibooks_hu_all_nopic", "wikibooks_hu_all_maxi"], 0.1,
     "szabad tankönyvek, receptek"),
    ("en_wp_mini", "Angol általános", "Angol Wikipédia – kivonat", "wikipedia", ["wikipedia_en_all_mini"], 11.0,
     "minden angol cikk bevezetője, képek nélkül"),
    ("en_med", "Gyakorlati", "Orvosi Wikipédia (angol)", "wikipedia",
     ["wikipedia_en_medicine_nopic", "wikipedia_en_medicine_maxi"], 1.5, "betegségek, tünetek, kezelések"),
    ("mdwiki", "Gyakorlati", "MDWiki – orvosi kézikönyv (angol)", "other", ["mdwiki_en_all_nopic", "mdwiki_en_all_maxi"], 1.0,
     "gyógyszerek, adagolás, egészségügyi tájékoztatók"),
    ("voyage", "Gyakorlati", "Wikivoyage útikönyv (angol)", "wikivoyage", ["wikivoyage_en_all_nopic", "wikivoyage_en_all_maxi"],
     0.9, "országok, városok, közlekedés, látnivalók"),
    ("ifixit", "Gyakorlati", "iFixit javítási útmutatók (angol)", "ifixit", ["ifixit_en_all_maxi", "ifixit_en_all_nopic"], 3.3,
     "lépésenkénti javítás: telefon, gép, háztartási eszköz"),
    ("dd_python", "Programozás", "Python-dokumentáció", "devdocs", ["devdocs_en_python"], 0.05, "DevDocs"),
    ("dd_js", "Programozás", "JavaScript-dokumentáció", "devdocs", ["devdocs_en_javascript"], 0.05, "DevDocs"),
    ("dd_html", "Programozás", "HTML-dokumentáció", "devdocs", ["devdocs_en_html"], 0.02, "DevDocs"),
    ("dd_css", "Programozás", "CSS-dokumentáció", "devdocs", ["devdocs_en_css"], 0.02, "DevDocs"),
    ("superuser", "Programozás", "Super User kérdés-válasz", "stack_exchange", ["superuser.com_en_all"], 3.7,
     "Windows, hardver, hálózat – gyakorlati megoldások"),
    ("askubuntu", "Programozás", "Ask Ubuntu kérdés-válasz", "stack_exchange", ["askubuntu.com_en_all"], 2.7,
     "Linux, parancssor"),
]
BY_ID = {c[0]: c for c in CATALOG}
ACTIVE = ("queued", "resolving", "downloading", "waiting", "verifying")


class DownloadError(Exception):
    pass


class _HttpsRedirect(urllib.request.HTTPRedirectHandler):
    """A tükörre irányítást követi, de csak https-en (http → https emelés)."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if newurl.startswith("http://"):
            newurl = "https://" + newurl[len("http://"):]
        if not newurl.startswith("https://"):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_OPENER = urllib.request.build_opener(_HttpsRedirect)


def _open(req, timeout=60):
    return _OPENER.open(req, timeout=timeout)


def newest(listing_html: str, prefixes) -> str:
    """A könyvtárlistából az első (legelőnyösebb) előtag legújabb fájlja, vagy ''."""
    names = set(re.findall(r'href="([A-Za-z0-9._-]+\.zim)"', listing_html))
    for p in prefixes:
        rx = re.compile(re.escape(p) + r"_(\d{4}-\d{2})\.zim$")
        hits = sorted((m.group(1), n) for n in names for m in [rx.match(n)] if m)
        if hits:
            return hits[-1][1]
    return ""


def prefix_of(name: str) -> str:
    m = re.match(r"^(.+)_\d{4}-\d{2}\.zim$", name)
    return m.group(1) if m else ""


class Downloader:
    def __init__(self, knowledge, opener=_open, gate=None, quota_gb=lambda: 60, disk=shutil.disk_usage,
                 audit=None, sleep=time.sleep, retry_wait=(10, 30, 60, 120, 300)):
        self.kn, self.opener, self.gate, self.quota_gb, self.disk = knowledge, opener, gate, quota_gb, disk
        self.audit, self.sleep, self.retry_wait = audit, sleep, retry_wait
        self.lock = threading.RLock()
        self.jobs = None              # id -> dict (lustán töltve a mappából)
        self.listing = {}             # kategória -> (idő, html)
        self.worker = None
        self.speed = {}

    # ---- állapot
    @property
    def state_path(self):
        return os.path.join(self.kn.dir, ".letoltes.json")

    def _load(self):
        if self.jobs is not None:
            return
        self.jobs = {}
        try:
            with open(self.state_path, encoding="utf-8") as f:
                for j in json.load(f).get("jobs", []):
                    if j.get("id") in BY_ID:
                        if j.get("state") in ACTIVE:               # újraindítás után: a felhasználó viszi tovább
                            j["state"], j["reason"] = "paused", "az Alfréd újraindult – Folytatás"
                        self.jobs[j["id"]] = j
        except (OSError, ValueError):
            pass

    def _save(self):
        os.makedirs(self.kn.dir, exist_ok=True)
        tmp = "%s.%d.%d.tmp" % (self.state_path, os.getpid(), threading.get_ident())    # párhuzamos mentés ne üsse egymást
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"jobs": list(self.jobs.values())}, f, ensure_ascii=False)
        os.replace(tmp, self.state_path)

    def _set(self, j, **kw):
        with self.lock:
            j.update(kw)
            self._save()

    def _part(self, j):
        return os.path.join(self.kn.dir, j["file"] + ".reszleges") if j.get("file") else ""

    def used_bytes(self) -> int:
        return sum(z["size"] for z in self.kn.list())

    def status(self) -> dict:
        with self.lock:
            self._load()
            have = {z["name"]: z for z in self.kn.list()}
            cat = []
            for cid, group, name, folder, prefixes, gb, desc in CATALOG:
                inst = sorted(n for n in have if prefix_of(n) in prefixes)
                j = dict(self.jobs.get(cid) or {})
                if j:
                    p = self._part(j)
                    j["done"] = os.path.getsize(p) if p and os.path.exists(p) else (j.get("size") or 0) * (j.get("state") == "done")
                    j["bps"] = self.speed.get(cid, 0) if j.get("state") == "downloading" else 0
                cat.append({"id": cid, "group": group, "name": name, "desc": desc, "approx_gb": gb,
                            "installed": inst[-1] if inst else "", "job": j or None})
            try:
                free = self.disk(self.kn.dir if os.path.isdir(self.kn.dir) else os.path.dirname(self.kn.dir) or ".").free
            except OSError:
                free = None
            return {"catalog": cat, "quota_gb": self.quota_gb(), "used": self.used_bytes(), "free": free,
                    "active": any((j.get("state") in ACTIVE) for j in self.jobs.values())}

    # ---- műveletek
    def enqueue(self, ids) -> list:
        ids = [i for i in (ids or []) if i in BY_ID]
        if not ids:
            raise DownloadError("nincs kiválasztott tudásbázis")
        added = []
        with self.lock:
            self._load()
            for i in ids:
                j = self.jobs.get(i)
                if j and j.get("state") in ACTIVE:
                    continue
                if j and j.get("state") in ("paused", "error") and j.get("file"):
                    self._set(j, state="queued", reason="", user_paused=False)
                else:
                    self.jobs[i] = {"id": i, "state": "queued", "file": "", "url": "", "size": 0, "sha256": "",
                                    "reason": "", "user_paused": False}
                    self._save()
                added.append(i)
            self._kick()
        return added

    def action(self, cid: str, act: str) -> str:
        with self.lock:
            self._load()
            j = self.jobs.get(cid)
            if not j:
                raise DownloadError("nincs ilyen letöltés")
            if act == "pause":
                if j["state"] in ACTIVE:
                    self._set(j, state="paused", reason="szüneteltetve", user_paused=True)
                return "Szüneteltetve."
            if act == "resume":
                if j["state"] in ("paused", "error"):
                    self._set(j, state="queued", reason="", user_paused=False)
                    self._kick()
                return "Folytatás…"
            if act == "accept":                          # nincs hivatalos ellenőrzőösszeg: a felhasználó fogadja el
                if j["state"] != "consent":
                    raise DownloadError("nincs elfogadásra váró letöltés")
                self._set(j, state="verifying", reason="", accepted=True)
                threading.Thread(target=self._finish, args=(j,), daemon=True).start()
                return "Elfogadva, telepítés…"
            if act == "cancel":
                if j["state"] in ACTIVE:
                    self._set(j, state="paused", reason="megszakítás…", user_paused=True)
                    time.sleep(0.05)
                p = self._part(j)
                for _ in range(40):
                    try:
                        if p and os.path.exists(p):
                            os.remove(p)                 # csak a saját félkész ideiglenes fájlunk
                        break
                    except PermissionError:
                        time.sleep(0.25)
                del self.jobs[cid]
                self._save()
                return "Megszakítva, a félkész fájl törölve."
            raise DownloadError("ismeretlen művelet")

    def _kick(self):
        if self.worker is None or not self.worker.is_alive():
            self.worker = threading.Thread(target=self._run, daemon=True, name="kb-letolto")
            self.worker.start()

    # ---- munkaszál
    def _next(self):
        with self.lock:
            for cid, *_ in CATALOG:
                j = self.jobs.get(cid)
                if j and j["state"] in ("queued", "waiting", "resolving", "downloading"):
                    return j
        return None

    def _blocked(self):
        try:
            return self.gate() if self.gate else None
        except Exception:
            return None

    def _run(self):
        while True:
            j = self._next()
            if j is None:
                return
            why = self._blocked()
            if why:
                self._set(j, state="waiting", reason=why)
                self.sleep(30)
                continue
            try:
                self._one(j)
            except DownloadError as e:
                self._set(j, state="error", reason=str(e))
            except Exception as e:                               # váratlan: ne álljon le a többi
                self._set(j, state="error", reason=f"hiba: {type(e).__name__}")

    def _get(self, url, headers=None, timeout=60):
        if not url.startswith("https://"):
            raise DownloadError("csak https forrás engedélyezett")
        req = urllib.request.Request(url, headers=dict({"User-Agent": "Alfred-tudasbazis/1"}, **(headers or {})))
        return self.opener(req, timeout=timeout)

    def _listing(self, folder):
        t, html = self.listing.get(folder, (0, ""))
        if time.time() - t > 3600 or not html:
            with self._get(BASE + folder + "/", timeout=30) as r:
                html = r.read(8 * 1024 * 1024).decode("utf-8", "replace")
            self.listing[folder] = (time.time(), html)
        return html

    def _resolve(self, j):
        cid, group, name, folder, prefixes, gb, desc = BY_ID[j["id"]]
        self._set(j, state="resolving", reason="")
        try:
            fn = newest(self._listing(folder), prefixes)
        except (urllib.error.URLError, OSError) as e:
            raise DownloadError(f"a Kiwix-tárhely nem érhető el ({type(e).__name__})")
        if not fn or not SAFE_NAME.match(fn):
            raise DownloadError("nem található a Kiwix-tárhelyen (lehet, hogy átnevezték)")
        if fn in {z["name"] for z in self.kn.list()}:
            self._set(j, state="done", file=fn, reason="már telepítve (ez a legújabb)")
            return False
        url = BASE + folder + "/" + fn
        sha = ""
        try:
            with self._get(url + ".sha256", timeout=30) as r:
                m = re.search(r"\b([0-9a-fA-F]{64})\b", r.read(4096).decode("ascii", "replace"))
                sha = m.group(1).lower() if m else ""
        except (urllib.error.URLError, OSError):
            sha = ""
        self._set(j, file=fn, url=url, sha256=sha)
        return True

    def _check_space(self, j, total):
        have = os.path.getsize(self._part(j)) if os.path.exists(self._part(j)) else 0
        need = max(0, total - have)
        quota = int(self.quota_gb()) * GB
        others = sum((x.get("size") or 0) - (os.path.getsize(self._part(x)) if os.path.exists(self._part(x)) else 0)
                     for x in self.jobs.values() if x is not j and x.get("state") in ACTIVE and x.get("size"))
        if self.used_bytes() + have + need + max(0, others) > quota:
            raise DownloadError(f"túllépné a {int(self.quota_gb())} GB-os keretet (Beállítások: knowledge.quota_gb)")
        if need > self.disk(self.kn.dir).free - RESERVE:
            raise DownloadError("nincs elég hely a lemezen (2 GB tartalék marad)")

    def _one(self, j):
        if not j.get("file") or not j.get("url"):
            if not self._resolve(j):
                return
        os.makedirs(self.kn.dir, exist_ok=True)
        part, tries = self._part(j), 0
        while True:
            if j["state"] in ("paused", "error"):
                return
            have = os.path.getsize(part) if os.path.exists(part) else 0
            if j.get("size") and have >= j["size"]:
                break
            self._set(j, state="downloading", reason="")
            try:
                with self._get(j["url"], {"Range": f"bytes={have}-"} if have else None, timeout=60) as r:
                    code = getattr(r, "status", 200)
                    if code == 206:
                        m = re.search(r"/(\d+)$", r.headers.get("Content-Range", ""))
                        total = int(m.group(1)) if m else have + int(r.headers.get("Content-Length") or 0)
                        mode = "ab"
                    else:
                        total, mode, have = int(r.headers.get("Content-Length") or 0), "wb", 0
                    if not total:
                        raise DownloadError("a tárhely nem közölte a méretet")
                    if j.get("size") and j["size"] != total:      # új változat került a régi név alá: elölről
                        mode, have = "wb", 0
                    self._set(j, size=total)
                    self._check_space(j, total)
                    stop = self._pump(j, r, part, mode, have)
                    if stop:
                        return
                tries = 0
            except urllib.error.HTTPError as e:
                if e.code == 416 and have:
                    break
                raise DownloadError(f"a tárhely hibát adott ({e.code})")
            except (urllib.error.URLError, OSError, TimeoutError) as e:
                if isinstance(e, OSError) and getattr(e, "errno", None) == 28:
                    raise DownloadError("megtelt a lemez")
                if tries >= len(self.retry_wait):
                    raise DownloadError("a hálózat többször megszakadt – Folytatás gombbal újrapróbálható")
                self._set(j, state="waiting", reason="hálózati hiba, újrapróbálás…")
                self.sleep(self.retry_wait[tries])
                tries += 1
                if j["state"] != "waiting":
                    return
        self._finish(j)

    def _pump(self, j, r, part, mode, have):
        """Írás 1 MB-onként; True, ha szünet / megszakítás / játék / akku miatt abbahagyta."""
        t0, b0, last_gate = time.monotonic(), have, 0.0
        with open(part, mode) as f:
            while True:
                if j["state"] != "downloading":
                    return True
                now = time.monotonic()
                if now - last_gate > 5:
                    last_gate = now
                    why = self._blocked()
                    if why:
                        self._set(j, state="waiting", reason=why)
                        return True
                buf = r.read(CHUNK)
                if not buf:
                    return False
                f.write(buf)
                have += len(buf)
                dt = now - t0
                if dt > 2:
                    self.speed[j["id"]] = int((have - b0) / dt)
                    t0, b0 = now, have

    def _finish(self, j):
        part = self._part(j)
        self._set(j, state="verifying", reason="ellenőrzés (sha256)…")
        size = os.path.getsize(part) if os.path.exists(part) else 0
        if not size or (j.get("size") and size != j["size"]):
            self._set(j, state="error", reason="a letöltött fájl mérete eltér – Folytatás")
            return
        if not self.kn.is_zim(part):
            os.remove(part)
            self._set(j, state="error", reason="nem ZIM-fájl érkezett – törölve")
            return
        if j.get("sha256"):
            h = hashlib.sha256()
            with open(part, "rb") as f:
                for b in iter(lambda: f.read(4 * CHUNK), b""):
                    h.update(b)
            if h.hexdigest() != j["sha256"]:
                os.remove(part)
                self._set(j, state="error", reason="az ellenőrzőösszeg NEM egyezik – a fájl törölve, újra kell tölteni")
                return
        elif not j.get("accepted"):
            self._set(j, state="consent", reason="a Kiwix nem közölt ellenőrzőösszeget – elfogadod?")
            return
        dst = os.path.join(self.kn.dir, j["file"])
        os.replace(part, dst)
        self._set(j, state="done", reason="telepítve" + ("" if j.get("sha256") else " (ellenőrzőösszeg nélkül, elfogadva)"))
        if self.audit:
            try:
                self.audit("kb_download", {"file": j["file"], "sha256": bool(j.get("sha256"))})
            except Exception:
                pass
        try:
            self.kn.stop()
            self.kn.start()
        except Exception:
            pass
