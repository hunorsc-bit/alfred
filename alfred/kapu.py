"""Jóváhagyó kapu: ez dönti el, hogy egy művelet lefuthat, vár rád, vagy tilos.

Az engedély egyetlen, pontosan rögzített műveletre szól, egyszer használható, és lejár.
"""

from __future__ import annotations

import hashlib
import json
import secrets
from enum import Enum

from .tar import Tar


class Kockazat(str, Enum):
    OLVAS = "olvas"      # csak megnéz valamit
    IR = "ir"            # a gépen ír, visszavonható
    KULSO = "kulso"      # kimegy a gépről
    TOROL = "torol"      # töröl
    RENDSZER = "rendszer"  # Alfréd saját programját cseréli (frissítés, visszaállás)


class Dontes(str, Enum):
    MEHET = "mehet"
    VAR = "var"
    TILOS = "tilos"


def szabaly(kockazat: Kockazat, csatorna: str) -> Dontes:
    if kockazat in (Kockazat.OLVAS, Kockazat.IR):
        return Dontes.MEHET
    if kockazat in (Kockazat.TOROL, Kockazat.RENDSZER) and csatorna == "hang":
        return Dontes.TILOS
    return Dontes.VAR


def _lenyomat(eszkoz: str, parameterek: str) -> str:
    return hashlib.sha256(f"{eszkoz}|{parameterek}".encode()).hexdigest()


class Kapu:
    def __init__(self, tar: Tar, perc: int = 15):
        self.tar, self.perc = tar, perc

    def ker(self, eszkoz: str, parameterek: dict, leiras: str, csatorna: str) -> str:
        p = json.dumps(parameterek, ensure_ascii=False, sort_keys=True)
        az, most = secrets.token_hex(8), self.tar.ora()
        with self.tar.tranzakcio():
            self.tar.ir("INSERT INTO engedely(id,ido,lejar,eszkoz,parameterek,leiras,ujjlenyomat,csatorna) "
                        "VALUES(?,?,?,?,?,?,?,?)",
                        az, most, most + self.perc * 60, eszkoz, p, leiras, _lenyomat(eszkoz, p), csatorna)
            self.tar.naploz("engedelykeres", az=az, eszkoz=eszkoz, leiras=leiras)
        return az

    def lejarat(self) -> int:
        n = self.tar.ir("UPDATE engedely SET allapot='lejart' WHERE allapot='var' AND lejar<=?", self.tar.ora()).rowcount
        if n:
            self.tar.naploz("engedely_lejart", darab=n)
        return n

    def varok(self) -> list[dict]:
        self.lejarat()
        return self.tar.sorok("SELECT id,ido,lejar,eszkoz,leiras FROM engedely WHERE allapot='var' ORDER BY ido")

    def elutasit(self, az: str) -> bool:
        with self.tar.tranzakcio():
            jo = self.tar.ir("UPDATE engedely SET allapot='elutasitva', dontes=? WHERE id=? AND allapot='var'",
                             self.tar.ora(), az).rowcount == 1
            if jo:
                self.tar.naploz("engedely_elutasitva", az=az)
        return jo

    def enged(self, az: str) -> tuple[str, dict] | None:
        """Egyszer adja vissza a műveletet. Lejárt, elhasznált vagy átírt engedélyre None."""
        self.lejarat()
        with self.tar.tranzakcio():
            if self.tar.ir("UPDATE engedely SET allapot='engedve', dontes=? WHERE id=? AND allapot='var'",
                           self.tar.ora(), az).rowcount != 1:
                return None
            s = self.tar.sor("SELECT * FROM engedely WHERE id=?", az)
            if s["ujjlenyomat"] != _lenyomat(s["eszkoz"], s["parameterek"]):
                self.tar.ir("UPDATE engedely SET allapot='hiba', eredmeny='megváltozott' WHERE id=?", az)
                self.tar.naploz("engedely_megvaltozott", az=az)
                return None
            self.tar.naploz("engedely_megadva", az=az, eszkoz=s["eszkoz"])
        return s["eszkoz"], json.loads(s["parameterek"])

    def lezar(self, az: str, jo: bool, eredmeny: str) -> None:
        self.tar.ir("UPDATE engedely SET allapot=?, eredmeny=? WHERE id=?",
                    "vegrehajtva" if jo else "hiba", eredmeny, az)

    def felbemaradt(self) -> int:
        """Induláskor: ami engedélyt kapott, de nem fejeződött be, azt nem futtatjuk újra magunktól."""
        n = self.tar.ir("UPDATE engedely SET allapot='hiba', eredmeny='Leállás szakította meg' WHERE allapot='engedve'").rowcount
        if n:
            self.tar.naploz("engedely_felbemaradt", darab=n)
        return n
