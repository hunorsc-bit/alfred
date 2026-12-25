"""Feladatkártyák: Alfréd egy nagyobb célt lépésekre bont, kiosztja a szakértőknek, és egy közös eredményt ad vissza.

terv → (indulhat) → fut → kesz; közben megallt vagy hiba, ahonnan ugyanattól a lépéstől folytatható.
A szakértők itt is csak szöveget írnak. Ami saját adatból készült (bizalmas lépés), azt a Claude nem kapja meg: helyette egy mondat áll ott.
"""

from __future__ import annotations

import logging
import queue
import re
import threading
from datetime import datetime
from typing import TYPE_CHECKING

from . import jelentes, szakertok
from .agy import AgyHiba
from .ertelmezo import hajt
from .eszkozok import EszkozHiba, eszkoz
from .kapu import Kockazat
from .szakertok import NEVEK, SZAKERTOK

if TYPE_CHECKING:
    from .mag import Mag

naplo = logging.getLogger("alfred")
MAX_LEPES = 5
KONTEXTUS = 6000
FOLYTATHATO = ("terv", "megallt", "hiba")
_SOR = re.compile(r"^[\W\d]*(?P<ki>friday|(?:dr\.?\s*)?strange|rose|steve|zeus|veroni[ck]a|alfred)[\s*_]*(?:\([^)]*\))?[\s*_]*[|:–—-]+[\s*_]*(?P<mit>.+)$")


class Munkas:
    """Külön szálon dolgozik, hogy közben beszélgetni lehessen. Egyszerre egy kártya fut, a többi sorban áll."""

    def __init__(self, mag: "Mag"):
        self.mag, self.tar = mag, mag.tar
        self._sor: queue.Queue[int | None] = queue.Queue()

    def felbemaradtak(self) -> None:
        self.tar.ir("UPDATE kartyalepes SET allapot='var' WHERE allapot='fut'")
        self.tar.ir("UPDATE feladatkartya SET allapot='megallt', uzenet='Közben újraindultam. A folytatás innen megy tovább.' WHERE allapot IN ('fut','tervez')")

    def ciklus(self) -> None:
        while (az := self._sor.get()) is not None:
            try:
                self.dolgozz(az)
            except Exception:
                naplo.exception("feladatkártya hibája")
                self._all(az, "hiba", "Váratlan hiba történt. A részletek a naplófájlban vannak.")

    def sorba(self, az: int | None) -> None:
        self._sor.put(az)

    # --- segédek
    def egy(self, az: int) -> dict:
        m = self.tar.sor("SELECT * FROM feladatkartya WHERE id=? AND torolve IS NULL", az)
        if not m:
            raise EszkozHiba("Ez a feladat már nincs meg.")
        return m

    def lepesek(self, az: int) -> list[dict]:
        return self.tar.sorok("SELECT * FROM kartyalepes WHERE kartya=? ORDER BY id", az)

    def _all(self, az: int, allapot: str, uzenet: str = "", ha: tuple[str, ...] = ("tervez", "fut")) -> bool:
        return self.tar.ir(f"UPDATE feladatkartya SET allapot=?, uzenet=? WHERE id=? AND allapot IN ({','.join('?' * len(ha))})", allapot, uzenet, az, *ha).rowcount == 1

    def _el(self, az: int, allapot: str) -> bool:
        s = self.tar.sor("SELECT allapot FROM feladatkartya WHERE id=? AND torolve IS NULL", az)
        return bool(s) and s["allapot"] == allapot

    # --- munka
    def dolgozz(self, az: int) -> None:
        m = self.tar.sor("SELECT * FROM feladatkartya WHERE id=? AND torolve IS NULL", az)
        if m and m["allapot"] == "tervez":
            self._tervez(m)
        elif m and m["allapot"] == "fut":
            self._fut(m)

    def _tervez(self, m: dict) -> None:
        lista = "\n".join(f"{s.nev}: {s.terulet}" for s in SZAKERTOK.values())
        kerdes = (f"Bontsd a célt 2–{MAX_LEPES} egymásra épülő lépésre, és minden lépést ossz ki egy szakértőnek. Annyi lépés legyen, amennyi tényleg kell.\n"
                  f"Szakértők:\n{lista}\n\nMinden lépés egy sor, pontosan így: Név | mit csináljon meg\nMást ne írj, se bevezetőt, se összefoglalót.\n\nCÉL:\n{m['cel']}")
        lep: list[tuple[str, str]] = []
        try:
            v = self.mag.agy.valaszol([{"role": "user", "content": kerdes}], m["agy"], claude_elol=True)
            lep = terv_olvas(v.szoveg)
        except AgyHiba as h:
            naplo.info("a tervhez nincs agy: %s", h)
        if not lep:  # modell nélkül vagy használhatatlan tervnél: egyetlen lépés, a szabály által választott szakértőnek
            lep = [(szakertok.valaszt(m["cel"]), m["cel"])]
        if not self._el(m["id"], "tervez"):
            return
        with self.tar.tranzakcio():
            for ki, mit in lep:
                self.tar.ir("INSERT INTO kartyalepes(kartya,szakerto,feladat) VALUES(?,?,?)", m["id"], ki, mit[:1000])
            self._all(m["id"], "terv")
        self.tar.naploz("munka_terv", id=m["id"], lepes=len(lep))
        self.mag.kozol(f"Terv: {_rovid(m['cel'])}\n" + "\n".join(f"{i}. {NEVEK[k]}: {t}" for i, (k, t) in enumerate(lep, 1)) + "\n\nHa jó, írd azt, hogy „indulhat”. A Feladatoknál lépést is kivehetsz belőle.")

    def _fut(self, m: dict) -> None:
        az = m["id"]
        while l := next((x for x in self.lepesek(az) if x["allapot"] != "kesz"), None):
            if not self._el(az, "fut"):
                return
            self.tar.ir("UPDATE kartyalepes SET allapot='fut', kezdve=? WHERE id=?", self.tar.ora(), l["id"])
            try:
                v, sajat = szakertok.kerdez(self.mag, l["szakerto"], [{"role": "user", "content": self._megbizas(m, l)}], m["agy"], f"{l['feladat']} {m['cel']}")
            except AgyHiba as h:
                self.tar.ir("UPDATE kartyalepes SET allapot='var' WHERE id=?", l["id"])
                if self._all(az, "hiba", str(h), ("fut",)):
                    self.mag.kozol(f"Elakadtam: {_rovid(m['cel'])}. {h}", False)
                return
            # Ha közben megállítottad, az eredményt eldobjuk.
            if not self._el(az, "fut"):
                self.tar.ir("UPDATE kartyalepes SET allapot='var' WHERE id=?", l["id"])
                return
            bizalmas = sajat or (v.forras == "helyi" and any(x["bizalmas"] for x in self.lepesek(az)))
            self.tar.ir("UPDATE kartyalepes SET allapot='kesz', eredmeny=?, forras=?, bizalmas=?, kesz=? WHERE id=?", v.szoveg, v.forras, int(bizalmas), self.tar.ora(), l["id"])
            self.tar.naploz("munka_lepes", id=az, szakerto=l["szakerto"], agy=v.forras)
        self._zar(m)

    def _megbizas(self, m: dict, l: dict) -> str:
        """A lépés feladata, a cél és az eddigi eredmények. A bizalmas eredményt csak a gépen futó modell láthatja."""
        s, elozo = SZAKERTOK.get(l["szakerto"]), []
        # Aki magától is a gépen dolgozik, az mindent láthat; akinek a kérése a Claude-hoz is mehet, az nem.
        marad = m["agy"] == "helyi" or bool(s and s.adat)
        for x in self.lepesek(m["id"]):
            if x["allapot"] == "kesz":
                szoveg = x["eredmeny"][:KONTEXTUS // MAX_LEPES * 2] if marad or not x["bizalmas"] else "(Saját adatból készült, a gépen marad.)"
                elozo.append(f"{NEVEK[x['szakerto']]}, {x['feladat']}:\n{szoveg}")
        return f"{l['feladat']}\n\nEz egy nagyobb munka része. A teljes cél: {m['cel']}" + ("\n\nADDIG ELKÉSZÜLT:\n" + "\n\n".join(elozo)[-KONTEXTUS:] if elozo else "") + "\n\nCsak a te lépésedet csináld meg."

    def _zar(self, m: dict) -> None:
        lep = self.lepesek(m["id"])
        osszegzes, forras = lep[-1]["eredmeny"], lep[-1]["forras"]
        if len(lep) > 1:
            bizalmas = any(x["bizalmas"] for x in lep)
            anyag = "\n\n".join(f"{NEVEK[x['szakerto']]}, {x['feladat']}:\n{x['eredmeny'][:KONTEXTUS // MAX_LEPES * 2]}" for x in lep)
            kerdes = (f"A csapatod elkészült a munkával. Írj belőle rövid összegzést: mi az eredmény, miben kell a felhasználónak döntenie, és mi bizonytalan. "
                      f"Új adatot ne tegyél hozzá, és ha a részek ellentmondanak egymásnak, írd meg.\n\nCÉL:\n{m['cel']}\n\nADATOK:\n{anyag}")
            try:
                v = self.mag.agy.valaszol([{"role": "user", "content": kerdes}], "helyi" if bizalmas else m["agy"], claude_elol=True)
                osszegzes, forras = v.szoveg, v.forras
            except AgyHiba as h:
                osszegzes, forras = f"A lépések elkészültek, de összegzést most nem tudtam írni. {h}", "szabaly"
        ellenorzes = self._ellenoriz(m, osszegzes, any(x["bizalmas"] for x in lep)) if len(lep) > 1 and forras != "szabaly" and self._el(m["id"], "fut") else ""
        # Egyetlen, feltételes írás: amit közben megállítottak, az nem lehet kész.
        if not self.tar.ir("UPDATE feladatkartya SET allapot='kesz', uzenet='', osszegzes=?, ellenorzes=?, forras=?, kesz=? WHERE id=? AND allapot='fut' AND torolve IS NULL",
                           osszegzes, ellenorzes, forras, self.tar.ora(), m["id"]).rowcount:
            return
        self.tar.naploz("munka_kesz", id=m["id"], lepes=len(lep))
        try:
            nev, tartalom = self.fajl(m["id"])
            mappa = self.mag.mappa / "jelentesek"
            mappa.mkdir(exist_ok=True)
            (mappa / nev).write_bytes(tartalom)
        except OSError:
            naplo.exception("a jelentés mentése nem sikerült")
        self.mag.kozol(f"Elkészült: {_rovid(m['cel'])}\n\n{osszegzes}" + (f"\n\nAz ellenőrző megjegyzése:\n{ellenorzes}" if ellenorzes else "") + "\n\nA részletek és a Word-jelentés a Feladatoknál vannak.")

    def _ellenoriz(self, m: dict, osszegzes: str, bizalmas: bool) -> str:
        """Egy másik szempár a végén. Ha nincs mit szóvá tenni, vagy nem érhető el, a munka enélkül is kész."""
        try:
            v = self.mag.agy.valaszol([{"role": "user", "content": f"A CÉL:\n{m['cel']}\n\nA KÉSZ ÖSSZEGZÉS:\n{osszegzes}"}], "helyi" if bizalmas else m["agy"], szakertok.ELLENOR, claude_elol=True)
        except AgyHiba:
            return ""
        return "" if re.fullmatch(r"\W*rendben\W*", v.szoveg, re.I) else v.szoveg[:3000]

    # --- kifelé
    def lista(self) -> list[dict]:
        ki = []
        for m in self.tar.sorok("SELECT * FROM feladatkartya WHERE torolve IS NULL ORDER BY id DESC LIMIT 30"):
            ki.append({k: m[k] for k in ("id", "cel", "agy", "allapot", "uzenet", "osszegzes", "ellenorzes", "forras", "letrehozva", "kesz")}
                      | {"lepesek": [{**{k: x[k] for k in ("id", "feladat", "allapot", "eredmeny", "forras", "bizalmas", "kezdve", "kesz")}, "ki": NEVEK[x["szakerto"]]} for x in self.lepesek(m["id"])]})
        return ki

    def fajl(self, az: int) -> tuple[str, bytes]:
        m = self.egy(az)
        kesz = [x for x in self.lepesek(az) if x["allapot"] == "kesz"]
        if not kesz:
            raise EszkozHiba("Ennek a feladatnak még nincs eredménye.")
        d = datetime.fromtimestamp(m["kesz"] or self.tar.ora())
        reszek = ([("Összegzés", m["osszegzes"])] if m["osszegzes"] and len(kesz) > 1 else []) + ([("Az ellenőrző megjegyzése", m["ellenorzes"])] if m["ellenorzes"] else []) + [(f"{NEVEK[x['szakerto']]}: {x['feladat']}", x["eredmeny"]) for x in kesz]
        nev = re.sub(r"[^\w -]", "", _rovid(m["cel"], 50)).strip() or "jelentés"
        return f"{d:%Y-%m-%d} {nev} {az}.docx", jelentes.docx(_rovid(m["cel"], 120), f"Alfréd jelentése, {d:%Y.%m.%d. %H:%M}. A gép írta, felhasználás előtt olvasd át.", reszek)


def _rovid(szoveg: str, hossz: int = 80) -> str:
    szoveg = " ".join(szoveg.split())
    return szoveg if len(szoveg) <= hossz else szoveg[:hossz].rsplit(" ", 1)[0] + "…"


def terv_olvas(szoveg: str) -> list[tuple[str, str]]:
    """„Név | feladat” sorok. Ismeretlen nevet nem fogadunk el; ami nem ilyen sor, az kimarad."""
    ki = []
    for sor in szoveg.splitlines():
        m = _SOR.match(hajt(sor))
        if m and (mit := sor[m.start("mit"):].strip(" *_|")):
            nev = m["ki"].split()[-1].replace("dr.", "")
            nev = "veronica" if nev.startswith("veron") else nev
            if nev in SZAKERTOK and hajt(mit) == hajt(SZAKERTOK[nev].terulet):
                continue  # a modell csak visszaírta a névsort
            ki.append((nev, mit))
    return ki[:MAX_LEPES]


# --- eszközök
@eszkoz("munka.uj", Kockazat.IR)
def _uj(mag, p) -> str:
    cel = p["szoveg"].strip()[:4000]
    if len(cel) < 4:
        raise EszkozHiba("Írd le, mit csináljunk meg.")
    agy = "helyi" if re.search(r"csak a gepen", hajt(cel)) else p.get("agy") if p.get("agy") in ("auto", "helyi", "claude") else "auto"
    az = mag.tar.ir("INSERT INTO feladatkartya(cel,agy,allapot,letrehozva) VALUES(?,?,'tervez',?)", cel, agy, mag.tar.ora()).lastrowid
    mag.munkas.sorba(az)

    def vissza() -> str:
        mag.tar.ir("UPDATE feladatkartya SET torolve=? WHERE id=?", mag.tar.ora(), az)
        return "Visszavontam a feladatot."

    mag.visszavonhato(vissza)
    return "Tervet készítek hozzá. Csak akkor kezdek neki, ha jóváhagyod."


def _legutobbi(mag, allapotok: tuple[str, ...]) -> int:
    s = mag.tar.sor(f"SELECT id FROM feladatkartya WHERE torolve IS NULL AND allapot IN ({','.join('?' * len(allapotok))}) ORDER BY id DESC LIMIT 1", *allapotok)
    if not s:
        raise EszkozHiba("Most nincs ilyen feladat. Újat így adhatsz: „dolgozz rajta: …”")
    return s["id"]


@eszkoz("munka.indit", Kockazat.IR)
def _indit(mag, p) -> str:
    az = p.get("id") or _legutobbi(mag, FOLYTATHATO)
    m = mag.munkas.egy(az)
    # Ha a terv sem készült el (újraindulás), onnan folytatjuk.
    if not mag.munkas._all(az, "fut" if mag.munkas.lepesek(az) else "tervez", "", FOLYTATHATO):
        raise EszkozHiba("Ez a feladat már fut, vagy elkészült.")
    mag.munkas.sorba(az)

    def vissza() -> str:
        mag.munkas._all(az, "megallt", "Megállítottad.")
        return "Megállítottam a feladatot."

    mag.visszavonhato(vissza)
    return f"Nekikezdtünk: {_rovid(m['cel'])}"


@eszkoz("munka.lista", Kockazat.OLVAS)
def _lista(mag, p) -> str:
    szo = {"tervez": "készül a terve", "terv": "a terve kész, te indítod („indulhat”)", "fut": "dolgoznak rajta", "kesz": "kész", "megallt": "megállt", "hiba": "elakadt"}
    l = mag.munkas.lista()[:5]
    return "\n".join(f"{_rovid(m['cel'], 60)}: {szo[m['allapot']]} ({sum(x['allapot'] == 'kesz' for x in m['lepesek'])}/{len(m['lepesek'])} lépés)" for m in l) if l \
        else "Most nincs feladatkártya. Így adhatsz egyet: „dolgozz rajta: …” vagy „szakértők: …”"


@eszkoz("munka.allj", Kockazat.IR)
def _allj(mag, p) -> str:
    az = p.get("id") or _legutobbi(mag, ("fut", "tervez"))
    m = mag.munkas.egy(az)
    if not mag.munkas._all(az, "megallt", "Megállítottad."):
        raise EszkozHiba("Ez a feladat most nem fut.")
    return f"Megállítottam: {_rovid(m['cel'])}. A kész lépések megmaradtak."


@eszkoz("munka.kihagy", Kockazat.IR)
def _kihagy(mag, p) -> str:
    """Egy lépés kivétele, amíg a terv nem indult el. Legalább egy lépésnek maradnia kell."""
    m = mag.munkas.egy(p.get("id") or 0)
    if m["allapot"] not in FOLYTATHATO or len(mag.munkas.lepesek(m["id"])) < 2:
        raise EszkozHiba("Ezt a lépést most nem lehet kivenni.")
    mag.tar.ir("DELETE FROM kartyalepes WHERE id=? AND kartya=? AND allapot='var'", p.get("lepes") or 0, m["id"])
    return "Kivettem a lépést."


def _torles_elo(mag, p) -> tuple[dict, str]:
    m = mag.munkas.egy(p.get("id") or 0)
    return {"id": m["id"]}, f"Feladat törlése, az eredményével együtt:\n{_rovid(m['cel'], 200)}\nA már elmentett Word-jelentés megmarad."


@eszkoz("munka.torol", Kockazat.TOROL, _torles_elo)
def _torol(mag, p) -> str:
    m = mag.munkas.egy(p["id"])
    mag.munkas._all(m["id"], "megallt")
    mag.tar.ir("UPDATE feladatkartya SET torolve=? WHERE id=?", mag.tar.ora(), m["id"])
    return f"Töröltem a feladatot: {_rovid(m['cel'])}"
