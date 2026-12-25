"""Fejlesztői kapcsolat: Alfréd gyűjti a fejlesztési kéréseket, a Claude Code dolgozik rajtuk, és visszaírja, hol tart.

A kettő fájlokon át beszél, az adatmappa `fejlesztes` mappájában (tehát soha nem a nyilvános repóban):
  keresek.json          Alfréd írja: a nyitott kérések
  mappa.txt             a fejlesztes.cmd írja: hol van a fejlesztői másolat (a felületről nem állítható)
  valasz/<szám>.json    a Claude Code írja: állapot és egy mondat (python -m alfred --keres 3 kesz "…")
Alfréd modelljei itt sem kapnak eszközt. A Claude Code külön program, látható ablakban fut, és a módosításokhoz a felhasználótól kér engedélyt.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from . import __version__
from .eszkozok import EszkozHiba, eszkoz
from .kapu import Kockazat

if TYPE_CHECKING:
    from .mag import Mag

ALLAPOTOK = {"uj": "vár", "folyamatban": "dolgozik rajta", "kesz": "kész", "kerdes": "kérdése van", "elvetve": "nem készül el"}
INDITO = "fejlesztes.cmd"


# --- a Claude Code oldala: csak fájlt olvas és ír, az adattárhoz nem nyúl
def kiir(mappa: Path) -> str:
    try:
        d = json.loads((mappa / "fejlesztes" / "keresek.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "Nincs nyitott fejlesztési kérés."
    sorok = [f"{k['id']}. [{ALLAPOTOK.get(k['allapot'], k['allapot'])}] {k['szoveg']}" + (f"\n   eddig: {k['valasz']}" if k["valasz"] else "") for k in d["keresek"]]
    return (f"Nyitott fejlesztési kérések (a telepített Alfréd: {d['verzio']}):\n" + "\n".join(sorok)) if sorok else "Nincs nyitott fejlesztési kérés."


def valaszol(mappa: Path, az: str, allapot: str, szoveg: str) -> str:
    if not az.isdigit() or allapot not in ALLAPOTOK or allapot == "uj":
        raise ValueError("Így add meg: SZÁM ÁLLAPOT SZÖVEG, ahol az állapot: " + ", ".join(k for k in ALLAPOTOK if k != "uj"))
    ide = mappa / "fejlesztes" / "valasz"
    ide.mkdir(parents=True, exist_ok=True)
    uj = ide / f"{az}.uj"
    uj.write_text(json.dumps({"allapot": allapot, "szoveg": " ".join(szoveg.split())[:1000]}, ensure_ascii=False), encoding="utf-8")
    os.replace(uj, ide / f"{az}.json")
    return f"Megírtam Alfrédnak: a(z) {az}. kérés {ALLAPOTOK[allapot]}."


def beallit(mappa: Path, hol: str) -> str:
    ide = mappa / "fejlesztes"
    ide.mkdir(parents=True, exist_ok=True)
    (ide / "mappa.txt").write_text(str(Path(hol).resolve()), encoding="utf-8")
    return str(Path(hol).resolve())


# --- Alfréd oldala
def keresek(mag: "Mag", mind: bool = False) -> list[dict]:
    return mag.tar.sorok("SELECT id,szoveg,allapot,valasz,letrehozva,modositva FROM fejlesztes WHERE torolve IS NULL" + ("" if mind else " AND allapot NOT IN ('kesz','elvetve')") + " ORDER BY id DESC LIMIT 100")


def kiad(mag: "Mag") -> None:
    ide = mag.mappa / "fejlesztes"
    ide.mkdir(exist_ok=True)
    uj = ide / "keresek.uj"
    uj.write_text(json.dumps({"verzio": __version__, "keresek": keresek(mag)[::-1]}, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(uj, ide / "keresek.json")


def atvesz(mag: "Mag") -> int:
    """A Claude Code válaszai: állapot és egy mondat. Hibás fájlt félreteszünk, a szövege csak megjelenik, soha nem utasítás."""
    n = 0
    for f in sorted((mag.mappa / "fejlesztes" / "valasz").glob("*.json")):
        try:
            v = json.loads(f.read_text(encoding="utf-8"))
            allapot, szoveg = v["allapot"], str(v["szoveg"])[:1000]
            s = mag.tar.sor("SELECT * FROM fejlesztes WHERE id=? AND torolve IS NULL", int(f.stem))
        except (OSError, ValueError, KeyError, TypeError):
            f.replace(f.with_suffix(".hibas"))
            continue
        if s and allapot in ALLAPOTOK and (s["allapot"], s["valasz"]) != (allapot, szoveg):
            mag.tar.ir("UPDATE fejlesztes SET allapot=?, valasz=?, modositva=? WHERE id=?", allapot, szoveg, mag.tar.ora(), s["id"])
            mag.tar.naploz("fejlesztes_valasz", id=s["id"], allapot=allapot)
            if allapot in ("kesz", "kerdes"):
                mag.kozol(f"Fejlesztés, {ALLAPOTOK[allapot]}: {s['szoveg'][:120]}" + (f"\n{szoveg}" if szoveg else ""))
            n += 1
        f.unlink(missing_ok=True)
    if n:
        kiad(mag)
    return n


def fejleszto_mappa(mag: "Mag") -> Path | None:
    try:
        m = Path((mag.mappa / "fejlesztes" / "mappa.txt").read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None
    return m if m.is_absolute() and (m / ".git").exists() and (m / "CLAUDE.md").is_file() and (m / INDITO).is_file() else None


def allapot(mag: "Mag") -> dict:
    atvesz(mag)
    return {"keresek": keresek(mag, True), "allapotok": ALLAPOTOK, "mappa": str(fejleszto_mappa(mag) or ""), "claude": bool(mag.agy.claude.parancs()), "windows": sys.platform == "win32"}


@eszkoz("fejlesztes.uj", Kockazat.IR)
def _uj(mag, p) -> str:
    szoveg = " ".join(p["szoveg"].split())[:2000]
    if len(szoveg) < 4:
        raise EszkozHiba("Írd le, mit fejlesszünk.")
    szoveg = szoveg[0].upper() + szoveg[1:]
    az = mag.tar.ir("INSERT INTO fejlesztes(szoveg,letrehozva,modositva) VALUES(?,?,?)", szoveg, mag.tar.ora(), mag.tar.ora()).lastrowid
    kiad(mag)

    def vissza() -> str:
        mag.tar.ir("UPDATE fejlesztes SET torolve=? WHERE id=?", mag.tar.ora(), az)
        kiad(mag)
        return "Visszavontam a fejlesztési kérést."

    mag.visszavonhato(vissza)
    return f"Steve felírta a fejlesztési listára: {az}. {szoveg}"


@eszkoz("fejlesztes.lista", Kockazat.OLVAS)
def _lista(mag, p) -> str:
    atvesz(mag)
    k = keresek(mag)
    return f"{len(k)} nyitott fejlesztési kérés:\n" + "\n".join(f"{x['id']}. {x['szoveg']} ({ALLAPOTOK[x['allapot']]})" for x in k) if k else "Nincs nyitott fejlesztési kérés. Újat így adhatsz: „fejlesztés: …”"


@eszkoz("fejlesztes.lezar", Kockazat.IR)
def _lezar(mag, p) -> str:
    """Kézi lezárás vagy újranyitás: a felhőben dolgozó Claude Code nem tudja visszaírni, hogy elkészült."""
    uj = "uj" if p.get("ujra") else "kesz"
    if not mag.tar.ir("UPDATE fejlesztes SET allapot=?, modositva=? WHERE id=? AND torolve IS NULL", uj, mag.tar.ora(), p.get("id") or 0).rowcount:
        raise EszkozHiba("Ez a kérés már nincs meg.")
    kiad(mag)
    return "Újranyitottam." if uj == "uj" else "Lezártam."


def _torles_elo(mag, p) -> tuple[dict, str]:
    s = mag.tar.sor("SELECT * FROM fejlesztes WHERE id=? AND torolve IS NULL", p.get("id") or 0)
    if not s:
        raise EszkozHiba("Ez a kérés már nincs meg.")
    return {"id": s["id"]}, f"Fejlesztési kérés törlése:\n{s['szoveg'][:300]}"


@eszkoz("fejlesztes.torol", Kockazat.TOROL, _torles_elo)
def _torol(mag, p) -> str:
    mag.tar.ir("UPDATE fejlesztes SET torolve=? WHERE id=?", mag.tar.ora(), p["id"])
    kiad(mag)
    return "Töröltem a fejlesztési kérést."


def _indit_elo(mag, p) -> tuple[dict, str]:
    m = fejleszto_mappa(mag)
    if sys.platform != "win32" or not m:
        raise EszkozHiba("A fejlesztői mappa még nincs kész. A Legion Gón indítsd el a fejlesztes.cmd fájlt, az mindent beállít.")
    if not mag.agy.claude.parancs():
        raise EszkozHiba("A Claude Code nincs telepítve a gépen.")
    return {}, f"A Claude Code elindítása a Legion Gón, a fejlesztői mappában:\n{m}\nLátható ablakban fut, a telefonodról a Claude alkalmazás Code részében éred el. A módosításokhoz tőled kér engedélyt."


@eszkoz("fejlesztes.indit", Kockazat.KULSO, _indit_elo)
def _indit(mag, p) -> str:
    _indit_elo(mag, p)
    m = fejleszto_mappa(mag)
    kiad(mag)
    try:
        subprocess.Popen(["cmd.exe", "/c", INDITO], cwd=m, creationflags=0x00000010, env=mag.agy.claude._kornyezet())  # új, látható ablak
    except OSError as h:
        raise EszkozHiba("Nem sikerült elindítani a Claude Code-ot.") from h
    return "Elindítottam a Claude Code-ot a fejlesztői mappában. Nyisd meg a telefonodon a Claude alkalmazást, a Code résznél találod, „Alfréd fejlesztése” néven."
