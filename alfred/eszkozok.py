"""Alfréd eszközei. Egy eszköz = egy művelet, saját kockázattal. A 0. szakaszban szándékosan kevés van belőlük."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from datetime import date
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


def _mikor(p: dict, alap: dict | None = None) -> tuple[str, str, int]:
    """Nap, időpont, fontosság (0–3); ami nincs megadva, az az alapértéknél marad."""
    a = {"nap": "", "ora": "", "fontos": 0} | (alap or {}) | {k: p[k] for k in ("nap", "ora", "fontos") if p.get(k) is not None}
    try:
        nap = date.fromisoformat(a["nap"]).isoformat() if a["nap"] else ""
    except (ValueError, TypeError) as h:
        raise EszkozHiba("Hibás dátum.") from h
    if a["ora"] and not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", str(a["ora"])) or a["fontos"] not in (0, 1, 2, 3):
        raise EszkozHiba("Hibás időpont vagy fontosság.")
    return nap, a["ora"], a["fontos"]


@eszkoz("teendo.modosit", Kockazat.IR)
def _modosit(mag, p) -> str:
    s = _egy(mag, p["szam"], "torolve IS NULL")
    szoveg = " ".join(str(p.get("szoveg") or s["szoveg"]).split())[:500]
    mag.tar.ir("UPDATE teendo SET szoveg=?, nap=?, ora=?, fontos=? WHERE id=?", szoveg, *_mikor(p, s), s["id"])
    return f"Módosítottam: {szoveg}"


@eszkoz("teendo.mara", Kockazat.IR)
def _mara(mag, p) -> str:
    """Ami korábbi napról maradt, átkerül a mai napra."""
    m = date.fromtimestamp(mag.tar.ora()).isoformat()
    n = mag.tar.ir("UPDATE teendo SET nap=? WHERE kesz IS NULL AND torolve IS NULL AND nap<>'' AND nap<?", m, m).rowcount
    return f"{n} teendőt áttettem mára." if n else "Nincs elmaradt teendő."


@eszkoz("teendo.uj", Kockazat.IR)
def _uj(mag, p) -> str:
    szoveg = " ".join(str(p["szoveg"]).split())[:500]
    if not szoveg:
        raise EszkozHiba("Üres teendőt nem tudok felvenni.")
    nap, ora, fontos = _mikor(p)
    az = mag.tar.ir("INSERT INTO teendo(szoveg,letrehozva,nap,ora,fontos) VALUES(?,?,?,?,?)", szoveg, mag.tar.ora(), nap, ora, fontos).lastrowid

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
            "új teendő: Péter visszahívása\n"
            "teendőim\n"
            "bevásárlólista: tej, kenyér; mi van a bevásárlólistán\n"
            "költöttem 5400 forintot tankolásra; mennyit költöttem\n"
            "jegyzet: a padló 18 mm vastag; keresd meg a jegyzeteimben: padló\n"
            "új ügyfél: Kovács Péter, 06 30 123 4567; számláim; ajánlataim\n"
            "új projekt: Kovács-ház, Szeged; új weboldal projekt: pekseg.hu; projektjeim; projekthatáridők\n"
            "munkalap, Kovács-ház: 8 óra zsaluzás, Feri\n"
            "keresd meg az irataimban: hőszigetelés vastagsága\n"
            "dolgozz rajta: … vagy szakértők: … (nagyobb munka, tervvel); indulhat; állítsd le a munkát; hogy állnak a szakértők\n"
            "van frissítés, telepítsd a frissítést\n"
            "fejlesztés: … (kérés a Claude Code-nak, aki Alfrédot fejleszti)\n"
            "kész a 2\n"
            "töröld a 2-t (ehhez a jóváhagyásodat kérem)\n"
            "hozd vissza a 2-t\n"
            "stop (fél percen belül visszavonja az utolsót)\n"
            "mentés, állapot, hány óra van\n"
            "Bármi mást is kérdezhetsz, arra a helyi modell vagy a Claude válaszol. "
            "Ha „Claude,” kezdettel írsz, biztosan ő felel. Szakértőt is szólíthatsz: Friday, Dr. Strange, Rose, Steve, Zeus, Veronica.")
