"""Tudásközpont: a kijelölt mappák iratainak kereshető jegyzéke, és az Alfrédhoz feltöltött iratok.

A jegyzék külön adatbázisban van (`iratok.db`): bármikor újraépíthető, ezért a mentésbe nem kerül bele. A fájlokat csak olvassuk, soha nem módosítjuk.
Az iratok szövege nem megy ki a gépről: modellhez csak a helyi agy kapja meg (szakertok.py, Dr. Strange).
"""

from __future__ import annotations

import logging
import os
import re
import sqlite3
import stat
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from .ertelmezo import hajt
from .eszkozok import EszkozHiba, eszkoz
from .kapu import Kockazat
from .olvaso import KEP, TIPUSOK, Olvaso, OlvasoHiba

if TYPE_CHECKING:
    from .mag import Mag

naplo = logging.getLogger("alfred")
SAJAT, KUKA = "iratok", "torolt"
FAJL_MAX, RESZ_KAR, KOR_MP = 20000, 1400, 600
FELTOLT_MB = 25
KIHAGY = {"node_modules", "__pycache__", "venv", ".venv", "appdata", "$recycle.bin", "system volume information", "windows", "program files", "program files (x86)", "programdata"}
MIME = {".pdf": "application/pdf", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".txt": "text/plain; charset=utf-8", ".csv": "text/csv; charset=utf-8",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document", ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}
_SEMA = """
CREATE TABLE IF NOT EXISTS fajl (
    id INTEGER PRIMARY KEY AUTOINCREMENT, ut TEXT NOT NULL UNIQUE, mappa TEXT NOT NULL, nev TEXT NOT NULL, tipus TEXT NOT NULL, meret INTEGER NOT NULL, modositva REAL NOT NULL,
    allapot TEXT NOT NULL, gond TEXT NOT NULL DEFAULT '', oldal INTEGER NOT NULL DEFAULT 0, kep INTEGER NOT NULL DEFAULT 0, elso INTEGER NOT NULL DEFAULT 0, utolso INTEGER NOT NULL DEFAULT -1);
CREATE INDEX IF NOT EXISTS fajl_mappa ON fajl(mappa);
CREATE INDEX IF NOT EXISTS fajl_utolso ON fajl(utolso);
CREATE VIRTUAL TABLE IF NOT EXISTS resz USING fts5(nev, szoveg, fajl UNINDEXED, oldal UNINDEXED, tokenize="unicode61 remove_diacritics 2");
PRAGMA user_version=1;
"""


def _tiltott() -> list[Path]:
    """A Windows és a programok saját mappái."""
    nevek = ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramData", "APPDATA", "LOCALAPPDATA") if sys.platform == "win32" else ()
    return [Path(os.environ[n]).resolve() for n in nevek if os.environ.get(n)] or [Path("/etc"), Path("/usr"), Path("/proc"), Path("/sys"), Path("/dev")]


def _darabol(oldalak: list[str]) -> list[tuple[int, str]]:
    """Oldalanként legfeljebb ekkora részek, sorhatáron vágva: a találat így pontos helyre mutat."""
    ki = []
    for i, o in enumerate(oldalak, 1):
        most = ""
        for sor in o.split("\n"):
            while len(sor) > RESZ_KAR:  # sortörés nélküli hosszú szöveg
                v = sor.rfind(" ", 200, RESZ_KAR)
                v = v if v > 0 else RESZ_KAR
                most, sor = most + "\n" + sor[:v], sor[v:]
                ki.append((i, most.strip()))
                most = ""
            if len(most) + len(sor) > RESZ_KAR and most.strip():
                ki.append((i, most.strip()))
                most = ""
            most += "\n" + sor
        if most.strip():
            ki.append((i, most.strip()))
    return ki


class Iratok:
    def __init__(self, mag: "Mag", olvaso=None):
        self.mag, self.olvaso, self._uj_olvaso = mag, olvaso or Olvaso(), (lambda: olvaso) if olvaso else Olvaso
        self.sajat = mag.mappa / SAJAT
        self._zar, self._kor, self._all, self._jel = threading.RLock(), threading.Lock(), threading.Event(), threading.Event()
        self.most: dict = {}
        self._gondosak = False                # kérésre a korábban nem olvasható iratokat is újrapróbálja
        self._kapcs: sqlite3.Connection | None = None

    @property
    def _k(self) -> sqlite3.Connection:
        with self._zar:
            if self._kapcs is None:
                self._kapcs = self._nyit()
            return self._kapcs

    def _nyit(self) -> sqlite3.Connection:
        ut = self.mag.mappa / "iratok.db"
        for proba in (1, 2):
            k = sqlite3.connect(ut, check_same_thread=False, isolation_level=None, timeout=10)
            k.row_factory = sqlite3.Row
            try:
                k.execute("PRAGMA journal_mode=WAL")
                k.execute("PRAGMA synchronous=NORMAL")
                k.executescript(_SEMA)
                return k
            except sqlite3.DatabaseError:
                k.close()
                if proba == 2:
                    raise
                naplo.warning("az iratok jegyzéke sérült, újraépítem")  # a fájlokhoz ez nem nyúl, csak a jegyzékhez
                for v in ("", "-wal", "-shm"):
                    Path(str(ut) + v).unlink(missing_ok=True)

    def _sorok(self, sql: str, *p) -> list[dict]:
        with self._zar:
            return [dict(s) for s in self._k.execute(sql, p).fetchall()]

    # --- mappák
    def mappak(self) -> list[str]:
        return self.mag.tar.ertek("irat_mappak", [])

    def _engedett(self, nyers: str) -> Path:
        try:
            ut = Path(os.path.expandvars(str(nyers).strip().strip('"'))).expanduser()
            ut = ut.resolve(strict=True) if ut.is_absolute() else None
        except (OSError, RuntimeError, ValueError):
            ut = None
        if ut is None or not ut.is_dir():
            raise EszkozHiba("Nincs ilyen mappa ezen a gépen.")
        if ut.parent == ut or ut == Path.home().resolve():
            raise EszkozHiba("Ez túl tág. Válassz egy mappát, például a Dokumentumokat.")
        if any(ut.is_relative_to(t) or t.is_relative_to(ut) for t in _tiltott()) or ut.is_relative_to(self.mag.mappa.resolve()) or self.mag.mappa.resolve().is_relative_to(ut):
            raise EszkozHiba("Ez rendszermappa, ezt nem nézem át.")
        return ut

    def javaslat(self) -> list[str]:
        """Létező, szokásos mappák, amik még nincsenek a jegyzékben."""
        otthon = Path.home()
        jeloltek = [otthon / n for n in ("Documents", "Dokumentumok", "Desktop", "Asztal", "Downloads", "Letöltések")]
        for od in sorted(otthon.glob("OneDrive*")):
            jeloltek += [od / n for n in ("Documents", "Dokumentumok", "Desktop", "Asztal")]
        van, ki = [Path(m) for m in self.mappak()], []
        for j in jeloltek:
            try:
                j = j.resolve(strict=True)
                if j.is_dir() and not any(j.is_relative_to(v) for v in van) and str(j) not in ki:
                    self._engedett(str(j))
                    ki.append(str(j))
            except (OSError, EszkozHiba):
                pass
        return ki

    # --- háttérmunka
    def ciklus(self) -> None:
        """Induláskor, kérésre, és tízpercenként átnézi a mappákat; csak azt olvassa el, ami új vagy megváltozott."""
        if self._all.wait(20):
            return
        while not self._all.is_set():
            self._jel.clear()
            try:
                self.atnez()
            except Exception:
                naplo.exception("az iratok átnézése nem sikerült")
                self.most = {}
            self._jel.wait(KOR_MP)

    def atnezes_most(self, gondosak: bool = False) -> None:
        self._gondosak = gondosak
        self._jel.set()

    def leall(self) -> None:
        self._all.set()
        self._jel.set()
        self.olvaso.leall()

    def bezar(self) -> None:
        with self._zar:
            if self._kapcs:
                self._kapcs.close()
                self._kapcs = None

    def _fajlok(self, mappa: str, kepek: bool):
        """A mappa olvasható iratai. A rejtett, a hivatkozott és a csak a felhőben lévő fájlokat kihagyja."""
        for gyoker, alm, fajlok in os.walk(mappa):
            alm[:] = [] if mappa == str(self.sajat) else sorted(a for a in alm if not a.startswith((".", "~", "$")) and a.lower() not in KIHAGY and not os.path.islink(os.path.join(gyoker, a)))
            for f in fajlok:
                vegz = os.path.splitext(f)[1].lower()
                if vegz not in TIPUSOK or not kepek and vegz in KEP or f.startswith((".", "~$")):
                    continue
                ut = os.path.join(gyoker, f)
                try:
                    s = os.stat(ut, follow_symlinks=False)
                except OSError:
                    continue
                if not stat.S_ISREG(s.st_mode) or getattr(s, "st_file_attributes", 0) & (0x400000 | 0x1000 | 0x2):
                    continue
                yield ut, s.st_size, s.st_mtime

    def atnez(self) -> None:
        with self._kor:
            van: dict[str, tuple] = {}
            aktiv = [*([str(self.sajat)] if self.sajat.is_dir() else []), *self.mappak()]
            for mappa in aktiv:
                elerheto = os.path.isdir(mappa)
                if not elerheto:  # leválasztott meghajtó: a régi jegyzék marad
                    van.update({s["ut"]: (s["mappa"], s["meret"], s["modositva"]) for s in self._sorok("SELECT ut,mappa,meret,modositva FROM fajl WHERE mappa=?", mappa)})
                    continue
                for ut, meret, ido in self._fajlok(mappa, mappa == str(self.sajat)):
                    if self._all.is_set():
                        return
                    if len(van) < FAJL_MAX:
                        van.setdefault(ut, (mappa, meret, ido))
            regi = {s["ut"]: s for s in self._sorok("SELECT * FROM fajl")}
            for ut in regi.keys() - van.keys():
                if regi[ut]["mappa"] not in aktiv or not os.path.isfile(ut):  # ami közben érkezett, az maradjon
                    self._kivesz(regi[ut])
            gondosak, self._gondosak = self._gondosak, False
            uj = sorted((ut for ut, (_, m, t) in van.items() if ut not in regi or gondosak and regi[ut]["gond"] or regi[ut]["meret"] != m or abs(regi[ut]["modositva"] - t) > 1), key=lambda u: -van[u][2])
            for i, ut in enumerate(uj):
                if self._all.is_set() or van[ut][0] != str(self.sajat) and van[ut][0] not in self.mappak():
                    continue
                self.most = {"kesz": i, "ossz": len(uj), "nev": os.path.basename(ut)}
                self._felvesz(ut, *van[ut], regi.get(ut))
            self.most = {}
            self.mag.tar.ertek_be("irat_atnezve", self.mag.tar.ora())

    def _kivesz(self, s: dict) -> None:
        with self._zar:
            self._k.execute("BEGIN IMMEDIATE")
            try:
                self._k.execute("DELETE FROM resz WHERE rowid BETWEEN ? AND ?", (s["elso"], s["utolso"]))
                self._k.execute("DELETE FROM fajl WHERE id=?", (s["id"],))
            except BaseException:
                self._k.execute("ROLLBACK")
                raise
            self._k.execute("COMMIT")

    def _felvesz(self, ut: str, mappa: str, meret: int, ido: float, regi: dict | None, olvaso=None) -> dict:
        gond, oldalak, kep = "", [], False
        try:
            v = (olvaso or self.olvaso).olvas(Path(ut))
            oldalak, gond, kep = v["oldalak"], v["gond"], v["kep"]
        except OlvasoHiba as h:
            gond, meret = str(h), -1 if h.ujra else meret  # a méret eltérése miatt a következő átnézés újra megpróbálja
        if self._all.is_set():  # leállás közben félbemaradt olvasás ne kerüljön a jegyzékbe
            return {"id": 0, "nev": os.path.basename(ut), "gond": "Közben leálltam.", "oldalak": [], "kep": False}
        reszek = _darabol(oldalak)
        nev = os.path.basename(ut)
        with self._zar:
            self._k.execute("BEGIN IMMEDIATE")
            try:
                if regi:
                    self._k.execute("DELETE FROM resz WHERE rowid BETWEEN ? AND ?", (regi["elso"], regi["utolso"]))
                az = self._k.execute("INSERT INTO fajl(ut,mappa,nev,tipus,meret,modositva,allapot,gond,oldal,kep) VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(ut) DO UPDATE SET mappa=excluded.mappa, "
                                     "meret=excluded.meret, modositva=excluded.modositva, allapot=excluded.allapot, gond=excluded.gond, oldal=excluded.oldal, kep=excluded.kep RETURNING id",
                                     (ut, mappa, nev, os.path.splitext(nev)[1].lower().lstrip("."), meret, ido, "kesz" if reszek else "ures", gond or ("" if reszek else "Nincs benne olvasható szöveg."), len(oldalak), int(kep))).fetchone()[0]
                elso = (self._k.execute("SELECT MAX(utolso) FROM fajl").fetchone()[0] or 0) + 1
                # A fájlnév csak az első résznél áll, így nem nyomja el a tartalmat.
                for i, (o, sz) in enumerate(reszek or [(1, "")]):
                    self._k.execute("INSERT INTO resz(rowid,nev,szoveg,fajl,oldal) VALUES(?,?,?,?,?)", (elso + i, re.sub(r"[_.\-]", " ", nev) if i == 0 else "", sz, az, o))
                self._k.execute("UPDATE fajl SET elso=?, utolso=? WHERE id=?", (elso, elso + max(len(reszek), 1) - 1, az))
            except BaseException:
                self._k.execute("ROLLBACK")
                raise
            self._k.execute("COMMIT")
        return {"id": az, "nev": nev, "gond": gond, "oldalak": oldalak, "kep": kep}

    # --- keresés
    def keres(self, kerdes: str, db: int = 12, reszenkent: bool = False) -> list[dict]:
        """A legjobb találatok. Alapból iratonként egy; a modellnek részenként, hogy a hosszú iratból is több hely legyen meg."""
        from .kereses import _reszlet, _tovek
        tovek = _tovek(kerdes)
        if not tovek:
            return []
        sorok = self._sorok("SELECT r.rowid az, r.nev cimke, r.szoveg, r.oldal, bm25(resz, 6.0, 1.0) pont, f.id, f.nev, f.ut, f.tipus, f.modositva, f.kep, f.oldal osszes FROM resz r JOIN fajl f ON f.id=r.fajl "
                            "WHERE resz MATCH ? ORDER BY pont LIMIT 400", " OR ".join(f'"{t}"*' for t in tovek))
        for s in sorok:
            h = hajt(s["cimke"] + " " + s["szoveg"])
            s["egyezik"] = sum(1 for t in tovek if re.search(rf"(?<!\w){re.escape(t)}", h))
        sorok.sort(key=lambda s: (-s["egyezik"], s["pont"]))
        legjobb, ki, volt = sorok[0]["egyezik"] if sorok else 0, [], set()
        for s in sorok:
            if s["egyezik"] * 2 < legjobb or not reszenkent and s["id"] in volt:
                continue
            volt.add(s["id"])
            ki.append({k: s[k] for k in ("id", "nev", "tipus", "oldal", "osszes", "modositva", "kep")} | {"hol": self._hol(s["ut"]), "reszlet": s["szoveg"] if reszenkent else _reszlet(s["szoveg"], hajt(s["szoveg"]), tovek, 260)})
            if len(ki) >= db:
                break
        return ki

    def _hol(self, ut: str) -> str:
        """A mappa rövid, olvasható helye."""
        m = Path(ut).parent
        if m == self.sajat:
            return "Alfréd iratai"
        for gy in self.mappak():
            if m.is_relative_to(gy):
                return " / ".join([Path(gy).name, *m.relative_to(gy).parts])
        return m.name

    def lista(self, szo: str = "", tipus: str = "") -> list[dict]:
        csoport = {"pdf": ("pdf",), "word": ("docx", "odt", "rtf"), "tabla": ("xlsx", "ods", "csv"), "kep": tuple(k[1:] for k in KEP)}.get(tipus)
        s = self._sorok("SELECT id,ut,nev,tipus,meret,modositva,allapot,gond,kep FROM fajl" + (f" WHERE tipus IN ({','.join('?' * len(csoport))})" if csoport else "") + " ORDER BY modositva DESC", *(csoport or ()))
        h = hajt(szo).split()
        s = [x for x in s if all(w in hajt(x["nev"]) for w in h)][:60]
        return [{**{k: x[k] for k in x if k != "ut"}, "hol": self._hol(x["ut"]), "sajat": Path(x["ut"]).parent == self.sajat} for x in s]

    def allapot(self) -> dict:
        db = {s["mappa"]: s for s in self._sorok("SELECT mappa, COUNT(*) db, SUM(allapot='ures') ures, SUM(gond<>'') gond FROM fajl GROUP BY mappa")}
        return {"mappak": [{"ut": m, "nev": Path(m).name, "db": db.get(m, {}).get("db", 0), "elerheto": os.path.isdir(m)} for m in self.mappak()], "sajat": db.get(str(self.sajat), {}).get("db", 0),
                "db": sum(x["db"] for x in db.values()), "ures": sum(x["ures"] or 0 for x in db.values()), "most": self.most, "atnezve": self.mag.tar.ertek("irat_atnezve", 0), "tele": sum(x["db"] for x in db.values()) >= FAJL_MAX}

    # --- egy irat
    def ut(self, az: int) -> Path:
        """Csak olyan fájl adható ki, ami a jegyzékben van, és most is a kijelölt mappák egyikében áll."""
        s = self._sorok("SELECT ut FROM fajl WHERE id=?", az)
        try:
            p = Path(s[0]["ut"]) if s else None
            jo = p is not None and not p.is_symlink() and p.is_file() and any(p.resolve().is_relative_to(Path(m).resolve()) for m in [str(self.sajat), *self.mappak()])
        except OSError:
            jo = False
        if not jo:
            raise EszkozHiba("Ez az irat már nincs a helyén. Nyomd meg az Átnézés most gombot.")
        return p

    def nevbol(self, nev: str) -> int:
        """Feltöltött irat azonosítója a neve alapján (a számla a nevet jegyzi meg, mert a jegyzék újraépülhet)."""
        s = self._sorok("SELECT id FROM fajl WHERE ut=?", str(self.sajat / nev))
        return s[0]["id"] if s else 0

    def feltolt(self, nev: str, tartalom: bytes) -> dict:
        nev = re.sub(r"[^\w .()\-]", "_", Path(nev.replace("\\", "/")).name).strip(" .")[-120:]
        torzs, vegz = os.path.splitext(nev)
        if vegz.lower() not in TIPUSOK:
            raise EszkozHiba("Ezt a fajta fájlt nem tudom elolvasni. PDF, Word, Excel, sima szöveg vagy fénykép lehet.")
        if not tartalom:
            raise EszkozHiba("Ez a fájl üres.")
        self.sajat.mkdir(exist_ok=True)
        for f in self.sajat.iterdir():  # ugyanaz a fájl másodszor: nem mentjük el kétszer
            if f.is_file() and f.stat().st_size == len(tartalom) and f.suffix.lower() == vegz.lower() and f.read_bytes() == tartalom:
                return self._ujra(f)
        elo = datetime.fromtimestamp(self.mag.tar.ora()).strftime("%Y-%m-%d ")
        torzs = torzs.strip() or "irat"
        for i in range(1, 1000):
            cel = self.sajat / f"{elo}{torzs}{f' ({i})' if i > 1 else ''}{vegz.lower()}"
            try:
                with open(cel, "xb") as f:
                    f.write(tartalom)
                break
            except FileExistsError:
                continue
        self.mag.tar.naploz("irat_feltoltve", tipus=vegz.lower())
        return self._ujra(cel)

    def _ujra(self, ut: Path) -> dict:
        """Egy feltöltött irat azonnali elolvasása. Saját olvasóval, hogy ne kelljen megvárni a mappák átnézését."""
        s, olvaso, regi = ut.stat(), self._uj_olvaso(), self._sorok("SELECT * FROM fajl WHERE ut=?", str(ut))
        try:
            return self._felvesz(str(ut), str(self.sajat), s.st_size, s.st_mtime, regi[0] if regi else None, olvaso)
        finally:
            olvaso.leall()

    def karbantart(self) -> None:
        """A törölt feltöltések harminc nap után tűnnek el végleg."""
        for f in (self.sajat / KUKA).glob("*"):
            if f.is_file() and time.time() - f.stat().st_ctime > 30 * 86400 and time.time() - f.stat().st_mtime > 30 * 86400:
                f.unlink(missing_ok=True)


# --- eszközök
@eszkoz("irat.mappa", Kockazat.IR)
def _mappa(mag, p) -> str:
    ut, van = mag.iratok._engedett(p.get("ut") or p.get("szoveg") or ""), mag.iratok.mappak()
    if any(ut.is_relative_to(v) for v in van):
        raise EszkozHiba("Ez a mappa már benne van.")
    if len(van) >= 20:
        raise EszkozHiba("Legfeljebb húsz mappa lehet.")
    mag.tar.ertek_be("irat_mappak", [*(v for v in van if not Path(v).is_relative_to(ut)), str(ut)])
    mag.iratok.atnezes_most()
    return f"Átnézem: {ut.name}. A fájlokat csak olvasom."


@eszkoz("irat.mappaki", Kockazat.IR)
def _mappaki(mag, p) -> str:
    van, ut = mag.iratok.mappak(), str(p.get("ut") or "")
    if ut not in van:
        raise EszkozHiba("Ez a mappa nincs a listában.")
    mag.tar.ertek_be("irat_mappak", [v for v in van if v != ut])
    mag.iratok.atnezes_most()
    return f"Kivettem a jegyzékből: {Path(ut).name}. A fájljaid a helyükön maradtak."


@eszkoz("irat.atnez", Kockazat.IR)
def _atnez(mag, p) -> str:
    mag.iratok.atnezes_most(gondosak=True)
    return "Átnézem a mappákat."


@eszkoz("irat.keres", Kockazat.OLVAS)
def _keres(mag, p) -> str:
    if not mag.iratok.allapot()["db"]:
        raise EszkozHiba("Még nincs átnézett irat. A Tudásközpont, Dokumentumok résznél jelölj ki egy mappát.")
    t = mag.iratok.keres(p["szoveg"], 8)
    if not t:
        return "Az irataidban erre semmit nem találtam."
    return f"{len(t)} irat:\n" + "\n".join(f"{i}. {x['nev']}" + (f", {x['oldal']}. oldal" if x["osszes"] > 1 else "") + f": {' '.join(x['reszlet'].split())[:160]}" for i, x in enumerate(t, 1))


def _torles_elo(mag, p) -> tuple[dict, str]:
    ut = mag.iratok.ut(p.get("id") or 0)
    if ut.parent != mag.iratok.sajat:
        raise EszkozHiba("Csak az Alfrédhoz feltöltött iratot tudom törölni, a saját mappáidban lévőt nem.")
    return {"nev": ut.name}, f"Feltöltött irat törlése:\n{ut.name}\n30 napig az adatmappa iratok, torolt részében megmarad."


@eszkoz("irat.torol", Kockazat.TOROL, _torles_elo)
def _torol(mag, p) -> str:
    ut = mag.iratok.sajat / p["nev"]
    kuka = mag.iratok.sajat / KUKA
    try:
        kuka.mkdir(exist_ok=True)
        cel = kuka / f"{int(mag.tar.ora())} {ut.name}"
        ut.rename(cel)
        os.utime(cel)
    except OSError as h:
        raise EszkozHiba("Most nem tudom áthelyezni ezt a fájlt. Zárd be, ha meg van nyitva.") from h
    s = mag.iratok._sorok("SELECT * FROM fajl WHERE ut=?", str(ut))
    if s:
        mag.iratok._kivesz(s[0])
    return f"Töröltem: {ut.name}"
