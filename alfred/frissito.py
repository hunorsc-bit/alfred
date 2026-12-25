"""Frissítés az alkalmazáson belül: új kiadás keresése a GitHubon, letöltés, ellenőrzés, tesztek, csere.

Az út: a Claude Code (telefonról kérve) feltölti a változást a repó fő ágára, és megemeli a verziót →
a „Kiadás” munkafolyamat zipet és .sha256-ot tesz a GitHub Release-be → Alfréd félóránként megnézi,
letölti, ellenőrzi az ellenőrző összeget, kibontja, és a gépen lefuttatja az új változat tesztjeit →
ha zöldek, jóváhagyásra vár (csúszka), vagy, ha bekapcsoltad, magától telepíti.

A cserét a `windows/frissit.ps1` végzi külön folyamatban: leállítja Alfrédot, mentést készít, a régi
programot az `elozo` mappába teszi, elindítja az újat, és ha az nem válaszol, visszaállítja a régit.
"""

from __future__ import annotations

import hashlib
import io
import json
import logging
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import TYPE_CHECKING, Callable
from urllib.parse import urlsplit

from . import __version__
from .eszkozok import EszkozHiba, eszkoz
from .kapu import Kockazat
from .tar import SEMAK

if TYPE_CHECKING:
    from .mag import Mag

naplo = logging.getLogger("alfred")
REPO = "hunorsc-bit/alfred"
# A repóban a régi Alfréd „win-…” kiadásai is ott vannak; csak a „v0.4.1” alakúak az újéi.
KIADAS_API = f"https://api.github.com/repos/{REPO}/releases?per_page=30"
# Csak ezekről a címekről tölt le: a GitHub API-ja és a kiadások fájlszerverei.
ENGEDETT = {"api.github.com", "github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com"}
MAX_ZIP = 80 * 1024 * 1024
MAX_KIBONTVA = 300 * 1024 * 1024
TESZT_MP = 900
PROGRAM = Path(__file__).resolve().parent.parent   # a telepített Alfréd mappája (benne az `alfred` csomag)


class FrissitoHiba(EszkozHiba):
    """Emberi nyelvű hiba a frissítés útján."""


def verzio(szoveg: str) -> tuple[int, ...] | None:
    m = re.fullmatch(r"v?(\d{1,4})\.(\d{1,4})\.(\d{1,4})", (szoveg or "").strip())
    return tuple(int(x) for x in m.groups()) if m else None


def ujabb(a: str, b: str) -> bool:
    va, vb = verzio(a), verzio(b)
    return bool(va and vb and va > vb)


class _CsakEngedett(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _jo_cim(newurl):
            raise FrissitoHiba("A letöltés ismeretlen címre irányított át, ezért leállítottam.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _jo_cim(url: str) -> bool:
    r = urlsplit(url)
    return r.scheme == "https" and (r.hostname or "").lower() in ENGEDETT


def _olvas(url: str, limit: int) -> bytes:
    """https-letöltés csak a GitHubról, méretkorláttal. Azonosító, süti, személyes adat nem megy ki."""
    if not _jo_cim(url):
        raise FrissitoHiba("Csak a GitHubról töltök le frissítést.")
    nyit = urllib.request.build_opener(_CsakEngedett)
    keres = urllib.request.Request(url, headers={"User-Agent": "Alfred-frissito", "Accept": "application/vnd.github+json"
                                                 if "api.github.com" in url else "application/octet-stream"})
    try:
        with nyit.open(keres, timeout=60) as v:
            adat = v.read(limit + 1)
    except FrissitoHiba:
        raise
    except urllib.error.HTTPError as h:
        raise FrissitoHiba(f"A GitHub hibát adott ({h.code}).") from h
    except OSError as h:
        raise FrissitoHiba(f"A GitHub most nem érhető el ({type(h).__name__}).") from h
    if len(adat) > limit:
        raise FrissitoHiba("A letöltött fájl a vártnál nagyobb, ezért eldobtam.")
    return adat


class Frissito:
    def __init__(self, mappa: Path, port: int = 8790, olvas: Callable[[str, int], bytes] = _olvas,
                 program: Path = PROGRAM, python: str = sys.executable, rendszer: str = sys.platform,
                 indito: Callable[[list[str]], None] | None = None):
        self.mappa = Path(mappa) / "frissites"
        self.port, self.olvas, self.program, self.python, self.rendszer = port, olvas, Path(program), python, rendszer
        self.indito = indito or _leval
        self._zar = threading.Lock()        # egyszerre egy letöltés/teszt vagy telepítés
        self._fajl_zar = threading.RLock()  # az állapotfájl olvasása és írása
        self.mappa.mkdir(parents=True, exist_ok=True)

    # --- állapot (a felület ezt mutatja)
    @property
    def _fajl(self) -> Path:
        return self.mappa / "allapot.json"

    def allapot(self) -> dict:
        with self._fajl_zar:
            try:
                a = json.loads(self._fajl.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                a = {}
        return {"most": __version__, "elerheto": None, "ellenorizve": 0, "kesz": None, "tesztek": "", "hiba": "",
                "dolgozik": "", "kerdezve": None, "telepitheto": self.rendszer == "win32", **a, "elozo": self._elozo()}

    def _ir(self, **valtozas) -> dict:
        with self._fajl_zar:
            a = {k: v for k, v in self.allapot().items() if k not in ("most", "telepitheto", "elozo")}
            a.update(valtozas)
            ideigl = self._fajl.with_suffix(f".{threading.get_ident()}.uj")
            ideigl.write_text(json.dumps(a, ensure_ascii=False, indent=1), encoding="utf-8")
            for _ in range(5):  # Windowson egy épp futó olvasás pillanatra foghatja
                try:
                    os.replace(ideigl, self._fajl)
                    break
                except PermissionError:
                    time.sleep(0.2)
            else:
                ideigl.unlink(missing_ok=True)
            return self.allapot()

    def _elozo(self) -> str | None:
        f = self.program / "elozo" / "alfred" / "__init__.py"
        try:
            m = re.search(r'__version__\s*=\s*"([^"]+)"', f.read_text(encoding="utf-8"))
        except OSError:
            return None
        return m[1] if m else None

    def elozo_olvassa(self, sema: int) -> bool:
        """Az előző változat meg tudja-e nyitni a mostani adattárat. Újabb szerkezetűt a régi program nem nyit meg."""
        try:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:  # egy üres, de mostani szerkezetszámú adattárral próbáljuk ki, nem az élessel
                proba = Path(t) / "proba.db"
                k = sqlite3.connect(proba)
                k.execute(f"PRAGMA user_version={int(sema)}")
                k.close()
                return subprocess.run([_konzolos(self.python), "-c", "import sys; from alfred.tar import Tar; Tar(sys.argv[1]).bezar()", str(proba)], cwd=self.program / "elozo",
                                      capture_output=True, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            return False

    # --- 1. keresés
    def keres(self) -> dict:
        """Megnézi a legutóbbi kiadást. Visszaadja az állapotot; hálózati hiba esetén a hiba mezőben."""
        try:
            lista = json.loads(self.olvas(KIADAS_API, 2_000_000))
            if not isinstance(lista, list):
                raise ValueError
            jok = [k for k in lista if isinstance(k, dict) and not k.get("draft") and not k.get("prerelease") and verzio(str(k.get("tag_name", "")))
                   and str(k["tag_name"]).startswith("v")]
            if not jok:
                raise FrissitoHiba("A GitHubon még nincs kiadás az új Alfrédból.")
            k = max(jok, key=lambda x: verzio(x["tag_name"]))
            fajlok = {a.get("name"): a.get("browser_download_url") for a in k.get("assets", []) if isinstance(a, dict)}
            uj = str(k["tag_name"]).lstrip("v")
            zip_nev = f"alfred-{uj}.zip"
            adat = {"elerheto": uj if ujabb(uj, __version__) else None, "legujabb": uj, "ellenorizve": time.time(), "hiba": "",
                    "zip": fajlok.get(zip_nev), "sha": fajlok.get(zip_nev + ".sha256"), "megjegyzes": str(k.get("body") or "")[:2000]}
            if adat["elerheto"] and not (adat["zip"] and adat["sha"]):
                adat["hiba"] = "Az új kiadásban nincs meg a zip és az ellenőrző összeg. Később újra megnézem."
            return self._ir(**adat)
        except (FrissitoHiba, ValueError, AttributeError, TypeError) as h:
            return self._ir(ellenorizve=time.time(), elerheto=None, legujabb=None, hiba=str(h) if isinstance(h, FrissitoHiba) else "A GitHub válasza nem értelmezhető.")

    # --- 2. letöltés, ellenőrzés, tesztek
    def elokeszit(self) -> dict:
        """Letölti, ellenőrzi és kibontja az elérhető kiadást, majd lefuttatja a tesztjeit. Csak egy fut egyszerre."""
        if not self._zar.acquire(blocking=False):
            return self.allapot()
        try:
            a = self.allapot()
            uj = a.get("elerheto")
            if not uj or not a.get("zip") or not a.get("sha") or a.get("dolgozik") in ("telepítés", "vissza"):
                return a
            if a.get("kesz") == uj and a.get("tesztek") == "zold" and (self.mappa / f"uj-{uj}").is_dir():
                return a
            self._ir(dolgozik="letöltés", hiba="", tesztek="", kesz=None)
            try:
                cel = self._letolt_kibont(uj, a["zip"], a["sha"])
                self._ir(dolgozik="tesztek")
                jo, osszeg = self._tesztel(cel)
            except FrissitoHiba as h:
                return self._ir(dolgozik="", hiba=str(h))
            return self._ir(dolgozik="", kesz=uj, tesztek="zold" if jo else "hibas", teszt_osszeg=osszeg,
                            hiba="" if jo else "Az új változat tesztjei ezen a gépen nem zöldek, ezért nem telepítem.")
        finally:
            self._zar.release()

    def _letolt_kibont(self, uj: str, zip_url: str, sha_url: str) -> Path:
        vart = self.olvas(sha_url, 10_000).decode("utf-8", "replace").split()
        if not vart or not re.fullmatch(r"[0-9a-fA-F]{64}", vart[0]):
            raise FrissitoHiba("Az ellenőrző összeg fájlja hibás.")
        adat = self.olvas(zip_url, MAX_ZIP)
        if hashlib.sha256(adat).hexdigest() != vart[0].lower():
            raise FrissitoHiba("A letöltött csomag ellenőrző összege nem egyezik. Nem telepítem.")
        for regi in self.mappa.glob("uj-*"):
            shutil.rmtree(regi, ignore_errors=True)
        cel = self.mappa / f"uj-{uj}"
        try:
            with zipfile.ZipFile(io.BytesIO(adat)) as z:
                _biztonsagos_kibont(z, cel)
        except zipfile.BadZipFile as h:
            raise FrissitoHiba("A letöltött csomag nem olvasható zip.") from h
        gyoker = _csomag_gyoker(cel)
        m = re.search(r'__version__\s*=\s*"([^"]+)"', (gyoker / "alfred" / "__init__.py").read_text(encoding="utf-8"))
        if not m or m[1] != uj:
            raise FrissitoHiba("A csomagban lévő verzió nem egyezik a kiadás nevével.")
        if not (gyoker / "windows" / "frissit.ps1").is_file():
            raise FrissitoHiba("A csomagból hiányzik a csere szkriptje.")
        return gyoker

    def _tesztel(self, gyoker: Path) -> tuple[bool, str]:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as adat:
            env = {**os.environ, "ALFRED_ADAT": adat, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
            try:
                p = subprocess.run([_konzolos(self.python), "-m", "unittest", "discover", "-s", "tesztek", "-t", "."], cwd=gyoker,
                                   env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=TESZT_MP,
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            except subprocess.TimeoutExpired:
                return False, "a tesztek nem futottak le 15 perc alatt"
            except OSError as h:
                raise FrissitoHiba(f"A teszteket nem tudtam elindítani: {h}") from h
        sorok = [s for s in p.stderr.splitlines() if re.match(r"(Ran \d+ tests?\b|OK|FAILED)", s)]
        return p.returncode == 0, " | ".join(sorok)[:200] or f"kilépési kód: {p.returncode}"

    # --- 3. csere
    def telepit(self, vissza: bool = False) -> str:
        """Elindítja a cserét egy külön folyamatban, és azonnal visszatér. Alfréd utána újraindul."""
        if self.rendszer != "win32":
            raise FrissitoHiba("Telepíteni csak a Legion Gón (Windowson) tudok.")
        if not self._zar.acquire(blocking=False):
            raise FrissitoHiba("Most töltöm le vagy tesztelem az új változatot. Pár perc múlva próbáld újra.")
        try:
            return self._telepit(vissza)
        finally:
            self._zar.release()

    def _telepit(self, vissza: bool) -> str:
        a = self.allapot()
        if vissza:
            if not a["elozo"]:
                raise FrissitoHiba("Nincs előző változat, amire visszaállhatnék.")
            szkript, uj = self.program / "windows" / "frissit.ps1", None
            if not szkript.is_file():
                szkript = self.mappa / "frissit.ps1"
        else:
            uj = a.get("kesz")
            if not uj or a.get("tesztek") != "zold" or not ujabb(uj, __version__):
                raise FrissitoHiba("Nincs telepíthető, ezen a gépen tesztelt új változat.")
            szkript = _csomag_gyoker(self.mappa / f"uj-{uj}") / "windows" / "frissit.ps1"
        if not szkript.is_file():
            raise FrissitoHiba("Nem találom a csere szkriptjét (frissit.ps1).")
        # A szkriptet a saját helyére másoljuk: csere közben a programmappa alatta nem változhat meg.
        futo = self.mappa / "frissit.ps1"
        if szkript != futo:
            shutil.copyfile(szkript, futo)
        parancs = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", str(futo),
                   "-Cel", str(self.program), "-Python", _konzolos(self.python), "-Adat", str(self.mappa.parent),
                   "-Port", str(self.port), "-Regi", __version__]
        parancs += ["-Vissza"] if vissza else ["-Uj", str(_csomag_gyoker(self.mappa / f"uj-{uj}")), "-Verzio", uj]
        self._ir(dolgozik="vissza" if vissza else "telepítés")
        self.indito(parancs)
        return ("Visszaállok az előző változatra" if vissza else f"Telepítem a(z) {uj} változatot") + \
            ". Egy-két percre leállok, utána magamtól újraindulok, és megírom, sikerült-e."

    def eredmeny(self) -> dict | None:
        """A csere szkriptje egy eredményfájlt hagy; induláskor ezt egyszer felolvassuk."""
        f = self.mappa / "eredmeny.json"
        try:
            e = json.loads(f.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            return None
        f.unlink(missing_ok=True)
        self._ir(dolgozik="", kerdezve=None)
        return e if isinstance(e, dict) else None

    # --- háttér: félóránként
    def kor(self, mag: "Mag") -> None:
        if not mag.b.frissites_kereses:
            return
        a = self.keres()
        if not a.get("elerheto") or a.get("hiba"):
            return
        a = self.elokeszit()
        uj = a.get("kesz")
        if not uj or a.get("tesztek") != "zold" or not a["telepitheto"]:
            return
        # Egy változatért naponta legfeljebb egyszer kérdez (a jóváhagyás 15 perc után lejár).
        if a.get("kerdezve") == uj and time.time() - float(a.get("kerdezve_ido") or 0) < 86400:
            return
        if any(x["eszkoz"] == "frissites.telepit" for x in mag.kapu.varok()):
            return
        self._ir(kerdezve=uj, kerdezve_ido=time.time())
        if mag.b.frissites_auto:
            mag.kozol(f"Új változat érkezett ({uj}), a tesztjei ezen a gépen zöldek. Telepítem, ahogy beállítottad.")
            mag.tar.naploz("frissites_auto", verzio=uj)
            mag.kozol(self.telepit())
        else:
            mag.kerdez_engedely("frissites.telepit", {"verzio": uj},
                                f"Új Alfréd-változat: {uj} (most: {__version__}). A tesztjei ezen a gépen zöldek. Telepítsem?")


def _konzolos(python: str) -> str:
    """A pythonw.exe nem ír ki semmit; tesztekhez és a csere szkriptjéhez a python.exe kell mellőle."""
    p = Path(python)
    if p.name.lower() == "pythonw.exe" and (p.parent / "python.exe").exists():
        return str(p.parent / "python.exe")
    return python


def _leval(parancs: list[str]) -> None:
    """Külön, ablak nélküli folyamat, ami túléli Alfréd leállását."""
    jelzok = 0
    if sys.platform == "win32":
        jelzok = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0)
    try:
        subprocess.Popen(parancs, creationflags=jelzok, close_fds=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        # Feladatobjektumból nem mindig lehet kilépni; akkor nélküle próbáljuk.
        subprocess.Popen(parancs, creationflags=jelzok & ~getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0), close_fds=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _biztonsagos_kibont(z: zipfile.ZipFile, cel: Path) -> None:
    """Nem enged a célmappán kívülre írni, és nem bont ki gyanúsan nagy csomagot."""
    if sum(i.file_size for i in z.infolist()) > MAX_KIBONTVA:
        raise FrissitoHiba("A csomag kibontva túl nagy.")
    gyoker = cel.resolve()
    for i in z.infolist():
        nev = i.filename.replace("\\", "/")
        ut = (cel / nev).resolve()
        if nev.startswith("/") or ".." in nev.split("/") or not ut.is_relative_to(gyoker) or (i.external_attr >> 16) & 0o170000 == 0o120000:
            raise FrissitoHiba("A csomagban szabálytalan fájlnév van. Nem bontom ki.")
    cel.mkdir(parents=True, exist_ok=True)
    z.extractall(cel)


def _csomag_gyoker(cel: Path) -> Path:
    """A zipben egy `alfred-<verzió>` mappa van; abban az `alfred` csomag."""
    if (cel / "alfred" / "__init__.py").is_file():
        return cel
    jeloltek = [d for d in cel.iterdir() if d.is_dir() and (d / "alfred" / "__init__.py").is_file()] if cel.is_dir() else []
    if len(jeloltek) != 1:
        raise FrissitoHiba("A csomagban nem találom az Alfréd programját.")
    return jeloltek[0]


# --- eszközök: ugyanazon a kapun mennek át, mint minden más
def _frissito(mag: "Mag") -> Frissito:
    return mag.frissito


@eszkoz("frissites.keres", Kockazat.OLVAS)
def _keres(mag, p) -> str:
    a = _frissito(mag).keres()
    if a.get("hiba") and not a.get("elerheto"):
        return f"Nem sikerült megnézni a frissítést. {a['hiba']}"
    if not a.get("elerheto"):
        return f"A legfrissebb változat fut: {__version__}."
    threading.Thread(target=_frissito(mag).elokeszit, name="frissito-elokeszit", daemon=True).start()
    return (f"Van új változat: {a['elerheto']} (most: {__version__}). Letöltöm és lefuttatom a tesztjeit a gépen; "
            "ha zöldek, a Rendszerfelügyelet, Frissítés résznél telepítheted, vagy szólj, hogy „telepítsd a frissítést”.")


def _telepit_elo(mag, p) -> tuple[dict, str]:
    a = _frissito(mag).allapot()
    uj = a.get("kesz")
    if not uj or a.get("tesztek") != "zold" or not ujabb(uj, __version__):
        if a.get("dolgozik") in ("letöltés", "tesztek"):
            raise FrissitoHiba("Még töltöm le, vagy most futnak a tesztjei. Pár perc múlva szólj újra.")
        raise FrissitoHiba("Nincs telepíthető új változat. Előbb mondd: „van frissítés?”")
    return {"verzio": uj}, f"Alfréd frissítése: {__version__} → {uj}. A tesztek ezen a gépen zöldek. Utána újraindulok."


@eszkoz("frissites.telepit", Kockazat.RENDSZER, _telepit_elo)
def _telepit(mag, p) -> str:
    a = _frissito(mag).allapot()
    if a.get("kesz") != p.get("verzio"):
        raise FrissitoHiba("Közben másik változat érkezett. Kérd újra a telepítést.")
    mag.tar.naploz("frissites_telepit", verzio=p.get("verzio"))
    return _frissito(mag).telepit()


def _vissza_elo(mag, p) -> tuple[dict, str]:
    elozo = _frissito(mag).allapot()["elozo"]
    if not elozo:
        raise FrissitoHiba("Nincs előző változat, amire visszaállhatnék.")
    if not _frissito(mag).elozo_olvassa(len(SEMAK)):
        raise FrissitoHiba(f"Az előző változat ({elozo}) nem tudja megnyitni a mostani adattárat, ezért nem állok vissza rá. Ha baj van, írd meg a Fejlesztés résznél.")
    return {"verzio": elozo}, f"Visszaállás az előző változatra: {__version__} → {elozo}. Az adataid maradnak."


@eszkoz("frissites.vissza", Kockazat.RENDSZER, _vissza_elo)
def _vissza(mag, p) -> str:
    mag.tar.naploz("frissites_vissza", verzio=p.get("verzio"))
    return _frissito(mag).telepit(vissza=True)
