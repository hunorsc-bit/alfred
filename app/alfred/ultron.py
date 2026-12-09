"""Ultron – háttérfelügyelő (5.0). SZIGORÚ ENGEDÉLYLISTA: jóváhagyás nélkül csak figyel, biztonságosan javít és letölt.

Engedélylista (felügyelet nélkül, minden lépés naplózva):
  - FIGYEL: Forge-futások, napi mentés kora, szabad lemezhely, a napló hash-lánca, Scout-hibák, új kiadás, token lejárata;
  - JAVÍT:  hibás Forge-feladat EGYSZERI újrafuttatása naponta, tudástár újraindexelése, helyi adatbázis-mentés;
  - LETÖLT: újabb kiadás a `_varakozo` mappába, kötelező sha256-ellenőrzéssel (telepíteni NEM tud).
Soha: telepítés, törlés, küldés, beállítás módosítása, pénzügyi adat olvasása. A pendrive-ra mentés is csak jóváhagyással.
Az engedélylista bővítése mindig külön döntés (CLAUDE.md).
"""
import json
import os
import secrets
import shutil
import string
import sys
import tempfile
from datetime import datetime, timedelta

from .tools import Tool, ToolError

ALLOWLIST = ("watch", "forge.rerun_once", "kb.reindex", "backup.local", "update.download")
MARKER = "ALFRED-MENTES.txt"              # ezzel jelölöd ki a mentési pendrive-ot (üres szövegfájl a gyökérben)
USB_DIR = "AlfredMentes"
MAGIC = b"ALFREDB1"
USB_KEEP = 5


class UltronError(Exception):
    pass


def _removable_drives():
    """Windows: a cserélhető meghajtók betűjelei, amelyek gyökerében ott a jelölőfájl. Máshol üres."""
    if not sys.platform.startswith("win"):
        return []
    import ctypes
    out = []
    mask = ctypes.windll.kernel32.GetLogicalDrives()
    for i, letter in enumerate(string.ascii_uppercase):
        if not mask & (1 << i) or letter in "AB":
            continue
        root = letter + ":\\"
        try:
            if ctypes.windll.kernel32.GetDriveTypeW(ctypes.c_wchar_p(root)) == 2 and os.path.exists(os.path.join(root, MARKER)):
                out.append(root)
        except Exception:
            pass
    return out


def encrypt_backup(src: str, dest: str, password: str) -> None:
    """AES-256-GCM, a kulcs scrypt(jelszó, véletlen só). Formátum: MAGIC | só[16] | nonce[12] | rejtjel+címke."""
    from .cryptobox import _aesgcm
    import hashlib
    if len(password or "") < 8:
        raise UltronError("a mentési jelszó legalább 8 karakter")
    salt, nonce = secrets.token_bytes(16), secrets.token_bytes(12)
    key = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2 ** 15, r=8, p=1, maxmem=64 * 1024 * 1024, dklen=32)
    with open(src, "rb") as f:
        data = f.read()
    ct = _aesgcm()(key).encrypt(nonce, data, MAGIC)
    tmp = dest + ".tmp"
    with open(tmp, "wb") as f:
        f.write(MAGIC + salt + nonce + ct)
    os.replace(tmp, dest)


def decrypt_backup(src: str, dest: str, password: str) -> None:
    from .cryptobox import _aesgcm
    import hashlib
    with open(src, "rb") as f:
        blob = f.read()
    if not blob.startswith(MAGIC) or len(blob) < 8 + 16 + 12 + 16:
        raise UltronError("ez nem Alfréd-mentés")
    salt, nonce, ct = blob[8:24], blob[24:36], blob[36:]
    key = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2 ** 15, r=8, p=1, maxmem=64 * 1024 * 1024, dklen=32)
    try:
        data = _aesgcm()(key).decrypt(nonce, ct, MAGIC)
    except Exception:
        raise UltronError("rossz jelszó, vagy sérült mentés")
    with open(dest, "wb") as f:
        f.write(data)


class Ultron:
    def __init__(self, store, toolbox, clock=datetime.now, sget=None, drives=None):
        self.store, self.tb, self.clock = store, toolbox, clock
        self.sget = sget or (lambda k: "")
        self.drives = drives or _removable_drives
        self.updater = None              # a teljes összeállítás köti be (titoktár kell hozzá)
        self.notify = lambda level, title, body="", key=None, external=False: None
        self.secrets = None
        self.backup_dir = ""
        self.home = ""
        self._rerun_day = {}             # feladat -> nap (egy nap egyszer)
        self._seen_drives = set()
        self._last = {}                  # periódusok (monoton idő helyett óra: tesztelhető)
        self._notified = set()

    def audit(self, kind, detail):
        try:
            self.store.audit("ultron." + kind, detail, "ultron")
        except Exception:
            pass

    # ---------- FIGYEL ----------
    def watch(self) -> list:
        """-> [{level: ok|warn|error, area, text}] – csak olvas."""
        out = []
        fg = getattr(self.tb, "forge", None)
        if fg is not None:
            try:
                bad = [j for j in fg.jobs() if j.get("enabled") and j.get("last_run") and j.get("last_ok") == 0]
                out.append({"level": "warn", "area": "forge", "text": "Hibás ütemezett feladat: " + ", ".join(j["name"] for j in bad)}
                           if bad else {"level": "ok", "area": "forge", "text": "Az ütemezett feladatok rendben."})
            except Exception as e:
                out.append({"level": "warn", "area": "forge", "text": f"A Forge nem olvasható: {e}"})
        if self.backup_dir:
            try:
                fs = sorted(f for f in os.listdir(self.backup_dir) if f.startswith("alfred-") and f.endswith(".db"))
            except OSError:
                fs = []
            if not fs:
                out.append({"level": "warn", "area": "mentés", "text": "Még nincs helyi adatbázis-mentés."})
            else:
                age = self.clock() - datetime.fromtimestamp(os.path.getmtime(os.path.join(self.backup_dir, fs[-1])))
                out.append({"level": "warn" if age > timedelta(days=2) else "ok", "area": "mentés",
                            "text": f"Utolsó helyi mentés: {age.days} napja." if age.days else "Utolsó helyi mentés: ma."})
            try:
                free = shutil.disk_usage(self.backup_dir if os.path.isdir(self.backup_dir) else os.path.expanduser("~")).free
                gb = free / 1024 ** 3
                out.append({"level": "warn" if gb < 5 else "ok", "area": "lemez", "text": f"Szabad hely: {gb:.0f} GB."})
            except OSError:
                pass
        try:
            ok, bad_id = self.store.audit_verify()
            out.append({"level": "ok" if ok else "error", "area": "napló",
                        "text": "A napló hash-lánca ép." if ok else f"A napló hash-lánca SÉRÜLT (#{bad_id})."})
        except Exception:
            pass
        sc = getattr(self.tb, "scout", None)
        if sc is not None:
            try:
                errs = [w for w in sc.watches() if int(w.get("errors") or 0) >= 3]
                if errs:
                    out.append({"level": "warn", "area": "scout", "text": f"{len(errs)} figyelt oldal többször nem volt elérhető."})
            except Exception:
                pass
        up = self.updater
        if up is not None:
            try:
                s = up.status()
                if s["pending"]:
                    out.append({"level": "ok", "area": "frissítés", "text": up.message(s["pending"])})
                elif not s["root"]:
                    out.append({"level": "ok", "area": "frissítés", "text": "A távfrissítés csak a C:\\Alfred szerkezetben működik."})
                elif not up.configured():
                    out.append({"level": "ok", "area": "frissítés", "text": "A távfrissítés nincs beállítva (Gépház → Frissítés)."})
                exp = getattr(up, "token_expires", "")
                if exp:
                    try:
                        left = datetime.fromisoformat(exp[:19]) - self.clock()
                        if left < timedelta(days=30):
                            out.append({"level": "warn", "area": "token", "text": f"A GitHub-token {max(0, left.days)} nap múlva lejár – cseréld a Gépházban."})
                    except ValueError:
                        pass
            except Exception:
                pass
        return out

    # ---------- JAVÍT (engedélylista) ----------
    def rerun_job(self, name: str) -> dict:
        fg = getattr(self.tb, "forge", None)
        if fg is None:
            raise UltronError("nincs ütemező")
        job = next((j for j in fg.jobs() if j["name"].lower() == str(name).strip().lower()), None)
        if job is None:
            raise UltronError("nincs ilyen ütemezett feladat")
        if job.get("last_ok") != 0:
            raise UltronError("ez a feladat nem hibás – nincs mit újrafuttatni")
        day = self.clock().strftime("%Y-%m-%d")
        if self._rerun_day.get(job["name"]) == day:
            raise UltronError("ma már egyszer újrafuttattam – holnap újra, vagy indítsd te")
        self._rerun_day[job["name"]] = day
        r = fg.run(job["name"])
        self.audit("rerun", {"job": job["name"], "ok": bool(r.get("ok"))})
        return r

    def reindex(self) -> dict:
        kb = getattr(self.tb, "kbase", None)
        if kb is None:
            raise UltronError("nincs tudástár")
        r = kb.reindex(None, embed_limit=200)
        self.audit("reindex", {})
        return r if isinstance(r, dict) else {"text": str(r)}

    def backup_local(self) -> str:
        if not self.backup_dir:
            raise UltronError("nincs mentési mappa")
        dest = self.store.backup(self.backup_dir)
        self.audit("backup", {"file": os.path.basename(dest or "")})
        return dest or ""

    # ---------- LETÖLT (engedélylista) ----------
    def update_check(self, download: bool = True) -> dict:
        up = self.updater
        if up is None:
            raise UltronError("a távfrissítés nincs bekötve")
        try:
            info = up.check()
            up.last_error = ""
            if not info["newer"]:
                return {"text": f"Nincs újabb kiadás (a legújabb: {info['tag']}, a futó: {up.current}).", "new": False}
            if not download:
                return {"text": f"Újabb kiadás érhető el: {info['tag']}.", "new": True}
            p = up.download(info)
            self.notify("important", up.message(p), (p.get("notes") or "")[:1200], key="update:" + p["version"], external=True)
            return {"text": up.message(p), "new": True, "pending": p}
        except Exception as e:
            up.last_error = str(e)[:300]
            raise UltronError(str(e))

    # ---------- pendrive (CSAK jóváhagyással) ----------
    def usb_targets(self) -> list:
        try:
            return list(self.drives())
        except Exception:
            return []

    def usb_backup(self, drive: str = "") -> dict:
        ts = self.usb_targets()
        if not ts:
            raise UltronError(f"nincs bedugva kijelölt pendrive (a gyökerében legyen egy {MARKER} fájl)")
        root = drive if drive in ts else ts[0]
        pw = self.secrets.get("backup.password") if self.secrets else None
        if not pw:
            raise UltronError("előbb állíts be mentési jelszót (Gépház → Frissítés és mentés)")
        if self.store.path == ":memory:":
            raise UltronError("memóriabeli adatbázis nem menthető")
        tmpdir = tempfile.mkdtemp(prefix="alfred-usb-")
        try:
            src = self.store.backup(tmpdir, keep=1)
            target_dir = os.path.join(root, USB_DIR)
            os.makedirs(target_dir, exist_ok=True)
            name = "alfred-" + self.clock().strftime("%Y%m%d-%H%M") + ".amb"
            encrypt_backup(src, os.path.join(target_dir, name), pw)
            key = os.path.join(self.home, "data.key") if self.home else ""
            if key and os.path.isfile(key):        # mezőtitkosítás kulcsfájlja (új gépre: helyreállítási kóddal oldható fel)
                encrypt_backup(key, os.path.join(target_dir, name[:-4] + ".key.amb"), pw)
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)
        olds = sorted(f for f in os.listdir(target_dir) if f.startswith("alfred-") and f.endswith(".amb") and not f.endswith(".key.amb"))
        for f in olds[:-USB_KEEP]:                 # csak a SAJÁT mentéseinket ritkítjuk, a saját mappánkban
            os.remove(os.path.join(target_dir, f))
            try:
                os.remove(os.path.join(target_dir, f[:-4] + ".key.amb"))
            except OSError:
                pass
        self.audit("usb_backup", {"drive": root[:3], "file": name})
        return {"text": f"Titkosított mentés kész: {os.path.join(target_dir, name)} (legfeljebb {USB_KEEP} marad).", "file": name}

    # ---------- háttér ----------
    def _due(self, key: str, minutes: int) -> bool:
        now = self.clock()
        last = self._last.get(key)
        if last is not None and now - last < timedelta(minutes=minutes):
            return False
        self._last[key] = now
        return True

    def tick(self) -> list:
        """A web-tick hívja (csak ébren, nem olvasás módban, nem játék alatt). -> mit tett (naplózva)."""
        did = []
        if self.sget("ultron.enabled") == "0":
            return did
        for d in self.usb_targets():                       # pendrive: csak SZÓL, menteni a jóváhagyásoddal ment
            if d not in self._seen_drives:
                self._seen_drives.add(d)
                self.notify("normal", f"Mentési pendrive bedugva ({d[:2]})",
                            "Mondd: „ments a pendrive-ra” – jóváhagyás után titkosított mentést készítek.", key="usb:" + d)
                did.append("usb")
        self._seen_drives &= set(self.usb_targets())
        if self._due("watch", 60):
            for f in self.watch():
                k = f"{f['area']}:{f['text']}"
                if f["level"] != "ok" and k not in self._notified:
                    self._notified.add(k)
                    self.notify("normal", f"Ultron: {f['text']}"[:200], "", key="ultron:" + k[:80])
            fg = getattr(self.tb, "forge", None)
            if fg is not None:
                for j in fg.jobs():
                    if j.get("enabled") and j.get("last_run") and j.get("last_ok") == 0:
                        try:
                            self.rerun_job(j["name"])
                            did.append("rerun:" + j["name"])
                        except UltronError:
                            pass
        up = self.updater
        if up is not None and up.configured() and up.root and self.sget("update.auto_download") != "0" and self._due("update", 60):
            try:
                r = self.update_check(download=True)
                if r.get("new"):
                    did.append("download")
            except UltronError:
                pass
            p = up.pending()                           # ha a futtató később ír jelentést, egyszer még szólunk
            if p and p["newer"] and p["tests"] is not None and ("rep:" + p["version"]) not in self._notified:
                self._notified.add("rep:" + p["version"])
                self.notify("important", up.message(p), "", key="update-rep:" + p["version"], external=True)
        if self.clock().hour >= 20 and self._due("daily:" + self.clock().strftime("%Y%m%d"), 24 * 60):
            ws = self.watch()
            self.notify("info", "Ultron napi összefoglaló", "\n".join(("✓ " if f["level"] == "ok" else "! ") + f["text"] for f in ws),
                        key="ultron-daily:" + self.clock().strftime("%Y%m%d"))
            did.append("daily")
        return did


def add_tools(tb, ul: Ultron):
    tb.ultron = ul

    def guard(fn):
        def w(*a, **k):
            try:
                return fn(*a, **k)
            except UltronError as e:
                return f"nem végezhető el: {e}"
        return w

    def t_status():
        ws = ul.watch()
        return {"text": "Ultron (háttérfelügyelet):\n" + "\n".join(
            ("✓ " if f["level"] == "ok" else ("✗ " if f["level"] == "error" else "! ")) + f"{f['area']}: {f['text']}" for f in ws)
            + "\nEngedélylista: figyel, hibás feladatot naponta egyszer újrafuttat, újraindexel, helyben ment, frissítést letölt."
              " Telepíteni, törölni, küldeni nem tud."}

    def t_update_status():
        up = ul.updater
        if up is None:
            return {"text": "A távfrissítés nincs bekötve."}
        s = up.status()
        lines = [f"Futó verzió: {s['current']}."]
        if not s["root"]:
            lines.append("A program nem a C:\\Alfred\\aktualis szerkezetben fut: távfrissítés itt nem lehetséges.")
        elif not up.configured():
            lines.append("Nincs beállítva a repó vagy az olvasó token: Gépház → Frissítés.")
        if s["pending"]:
            lines.append(up.message(s["pending"]) + " (Gépház → Frissítés → Telepítés)")
        if s["last_result"]:
            r = s["last_result"]
            lines.append(f"Utolsó telepítés: {r['version']} – {'sikeres' if r['ok'] in ('True', 'true', '1') else 'nem sikerült'} ({r['ts'][:16]}).")
        if s["error"]:
            lines.append("Utolsó hiba: " + s["error"])
        return {"text": "\n".join(lines)}

    pv_usb = lambda drive="": ("Titkosított adatbázis-mentés a kijelölt pendrive-ra (AES-256-GCM, a Gépházban megadott mentési jelszóval). "
                               f"A pendrive {USB_DIR} mappájában legfeljebb {USB_KEEP} mentés marad; mást nem töröl.")
    tb.add(Tool("ultron.status", "Ultron háttérfelügyelet: Forge, mentés, lemez, napló, frissítés állapota", "read", {}, guard(t_status)))
    tb.add(Tool("ultron.update_status", "távfrissítés állapota: futó és várakozó verzió", "read", {}, guard(t_update_status)))
    tb.add(Tool("ultron.update_check", "újabb kiadás keresése és letöltése (telepíteni nem telepít)", "write", {"download": (str, False)},
                guard(lambda download="1": ul.update_check(download=str(download) not in ("0", "nem", "false")))))
    tb.add(Tool("ultron.rerun", "hibás ütemezett feladat egyszeri újrafuttatása (name)", "write", {"name": (str, True)},
                guard(lambda name: (lambda r: {"text": f"Újrafuttatva: {name} – {'rendben' if r.get('ok') else 'megint hibás'}."})(ul.rerun_job(name)))))
    tb.add(Tool("ultron.backup", "helyi adatbázis-mentés most", "write", {},
                guard(lambda: {"text": "Mentés kész: " + os.path.basename(ul.backup_local())})))
    tb.add(Tool("ultron.usb_backup", "titkosított mentés a kijelölt pendrive-ra (drive?)", "write", {"drive": (str, False)},
                guard(lambda drive="": ul.usb_backup(drive)), confirm=True, preview=pv_usb,
                prepare=lambda a: a if ul.usb_targets() else (_ for _ in ()).throw(ToolError(f"nincs bedugva kijelölt pendrive (gyökerében: {MARKER})"))))
