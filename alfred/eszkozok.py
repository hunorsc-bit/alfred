"""Alfréd eszközei. Egy eszköz = egy művelet, saját kockázattal. A 0. szakaszban szándékosan kevés van belőlük."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable

from . import mentes
from .kapu import Kockazat

if TYPE_CHECKING:
    from .mag import Mag

HONAP = ["január", "február", "március", "április", "május", "június", "július", "augusztus", "szeptember",
         "október", "november", "december"]
NAP = ["hétfő", "kedd", "szerda", "csütörtök", "péntek", "szombat", "vasárnap"]


class EszkozHiba(Exception):
    """Emberi nyelvű hiba: ezt látja a felhasználó."""


@dataclass(frozen=True)
class Eszkoz:
    nev: str
    kockazat: Kockazat
    fut: Callable[["Mag", dict], str]
    # Jóváhagyás előtt pontosítja a paramétert (például „összes” helyett a konkrét sorszámok), és megírja, mi fog történni.
    elokeszit: Callable[["Mag", dict], tuple[dict, str]] | None = None


ESZKOZOK: dict[str, Eszkoz] = {}


def eszkoz(nev: str, kockazat: Kockazat, elokeszit=None):
    def be(f):
        ESZKOZOK[nev] = Eszkoz(nev, kockazat, f, elokeszit)
        return f
    return be


def _nyitott(mag: "Mag") -> list[dict]:
    return mag.tar.sorok("SELECT id, szoveg FROM teendo WHERE kesz IS NULL AND torolve IS NULL ORDER BY id")


def _egy(mag: "Mag", szam: int, feltetel: str) -> dict:
    s = mag.tar.sor(f"SELECT * FROM teendo WHERE id=? AND {feltetel}", szam)
    if not s:
        raise EszkozHiba(f"Nincs ilyen teendő: {szam}. A „teendőim” paranccsal látod a listát.")
    return s


@eszkoz("ido.most", Kockazat.OLVAS)
def _ido(mag, p) -> str:
    t = time.localtime(mag.tar.ora())
    return f"{t.tm_hour}:{t.tm_min:02d}, {t.tm_year}. {HONAP[t.tm_mon - 1]} {t.tm_mday}., {NAP[t.tm_wday]}."


@eszkoz("teendo.uj", Kockazat.IR)
def _uj(mag, p) -> str:
    szoveg = " ".join(str(p["szoveg"]).split())[:500]
    if not szoveg:
        raise EszkozHiba("Üres teendőt nem tudok felvenni.")
    az = mag.tar.ir("INSERT INTO teendo(szoveg,letrehozva) VALUES(?,?)", szoveg, mag.tar.ora()).lastrowid

    def vissza() -> str:
        mag.tar.ir("UPDATE teendo SET torolve=? WHERE id=?", mag.tar.ora(), az)
        return f"Visszavontam, nem vettem fel: {szoveg}"

    mag.visszavonhato(vissza)
    return f"Felvettem. {az}. {szoveg}"


@eszkoz("teendo.lista", Kockazat.OLVAS)
def _lista(mag, p) -> str:
    sorok = _nyitott(mag)
    if not sorok:
        return "Nincs nyitott teendőd. Újat így vehetsz fel: „új teendő: …”"
    return f"{len(sorok)} nyitott teendőd van:\n" + "\n".join(f"{s['id']}. {s['szoveg']}" for s in sorok)


@eszkoz("teendo.kesz", Kockazat.IR)
def _kesz(mag, p) -> str:
    s = _egy(mag, p["szam"], "kesz IS NULL AND torolve IS NULL")
    mag.tar.ir("UPDATE teendo SET kesz=? WHERE id=?", mag.tar.ora(), s["id"])

    def vissza() -> str:
        mag.tar.ir("UPDATE teendo SET kesz=NULL WHERE id=?", s["id"])
        return f"Visszavontam, újra nyitott: {s['szoveg']}"

    mag.visszavonhato(vissza)
    return f"Kész: {s['szoveg']}"


def _torles_elo(mag, p) -> tuple[dict, str]:
    if "szam" in p:
        sorok = [_egy(mag, p["szam"], "torolve IS NULL")]
    elif p.get("mind") == "kesz":
        sorok = mag.tar.sorok("SELECT id, szoveg FROM teendo WHERE kesz IS NOT NULL AND torolve IS NULL ORDER BY id")
    else:
        sorok = _nyitott(mag)
    if not sorok:
        raise EszkozHiba("Nincs mit törölni.")
    nevek = "\n".join(f"{s['id']}. {s['szoveg']}" for s in sorok)
    return {"szamok": [s["id"] for s in sorok]}, f"{len(sorok)} teendő törlése:\n{nevek}"


@eszkoz("teendo.torol", Kockazat.TOROL, _torles_elo)
def _torol(mag, p) -> str:
    n = 0
    with mag.tar.tranzakcio():
        for az in p["szamok"]:
            n += mag.tar.ir("UPDATE teendo SET torolve=? WHERE id=? AND torolve IS NULL", mag.tar.ora(), az).rowcount
    elso = p["szamok"][0]
    return f"{n} teendőt töröltem. 30 napig visszahozható, például így: „hozd vissza a {elso}-t”."


@eszkoz("teendo.visszahoz", Kockazat.IR)
def _vissza(mag, p) -> str:
    s = _egy(mag, p["szam"], "(torolve IS NOT NULL OR kesz IS NOT NULL)")
    mag.tar.ir("UPDATE teendo SET torolve=NULL, kesz=NULL WHERE id=?", s["id"])

    def vissza() -> str:
        mag.tar.ir("UPDATE teendo SET torolve=?, kesz=? WHERE id=?", s["torolve"], s["kesz"], s["id"])
        return f"Visszavontam: {s['szoveg']}"

    mag.visszavonhato(vissza)
    return f"Visszahoztam: {s['id']}. {s['szoveg']}"


@eszkoz("mentes.keszit", Kockazat.IR)
def _mentes(mag, p) -> str:
    ut = mentes.keszit(mag.tar, mag.mappa, mag.b.mentes_darab)
    return f"Elkészült a mentés, és a próba-visszatöltése is sikerült. ({ut.name})"


@eszkoz("hang.stop", Kockazat.IR)
def _stop(mag, p) -> str:
    return mag.stop()


@eszkoz("allapot.mutat", Kockazat.OLVAS)
def _allapot(mag, p) -> str:
    return "\n".join(f"{s['nev']}: {s['szoveg']}" for s in mag.allapot())


@eszkoz("sugo.mutat", Kockazat.OLVAS)
def _sugo(mag, p) -> str:
    return ("Ezeket értem biztosan:\n"
            "reggeli lap, napzáró\n"
            "emlékeztess holnap 9-kor: üveges visszahívása\n"
            "emlékeztetőim, töröld az 1. emlékeztetőt\n"
            "mi van ma, mi lesz pénteken, naptár a héten\n"
            "írd be a naptárba: pénteken 10-kor felmérés (jóváhagyással)\n"
            "levelek\n"
            "szakértők: ajánlat 6 ablakra (kiadom a szakértőknek, összegzem és ellenőriztetem)\n"
            "van frissítés?, telepítsd a frissítést\n"
            "új teendő: Péter visszahívása\n"            "teendőim\n"
            "kész a 2\n"
            "töröld a 2-t (ehhez a jóváhagyásodat kérem)\n"
            "hozd vissza a 2-t\n"
            "stop (fél percen belül visszavonja az utolsót)\n"
            "mentés, állapot, hány óra van\n"
            "Bármi mást is kérdezhetsz, arra a helyi modell vagy a Claude válaszol. "
            "Ha „Claude,” kezdettel írsz, biztosan ő felel.")
