"""Tételek közös tára: egy tétel egy sor, a fajtája mondja meg, milyen mezői lehetnek. A Magánközpont és a Céges központ is ezt használja, külön táblában."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Callable

from .eszkozok import EszkozHiba, eszkoz
from .kapu import Kockazat

if TYPE_CHECKING:
    from .mag import Mag

KUKA_NAP = 30


# --- mezők: mindegyik megtisztítja az értéket, vagy érthető hibát ad
def szoveg(hossz: int, sorok: bool = False) -> Callable:
    def f(v):
        v = str(v or "").strip() if sorok else " ".join(str(v or "").split())
        if len(v) > hossz:
            raise EszkozHiba(f"Ez túl hosszú, legfeljebb {hossz} karakter lehet.")
        return v
    return f


def ora(v):
    v = str(v or "").strip()
    if v and not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", v):
        raise EszkozHiba("Az időpont óra és perc legyen, például 07:30.")
    return v


def nap(v) -> str:
    try:
        return date.fromisoformat(str(v)).isoformat()
    except ValueError as h:
        raise EszkozHiba("Hibás dátum.") from h


def nap_vagy_ures(v) -> str:
    return nap(v) if v else ""


def napok(v):
    v = v or []
    if not isinstance(v, list) or any(type(x) is not int or not 0 <= x <= 6 for x in v):
        raise EszkozHiba("Hibás napok.")
    v = sorted(set(v))
    return [] if len(v) == 7 else v


def szam(tol: int, ig: int, alap: int = 0) -> Callable:
    def f(v):
        if v in (None, ""):
            return alap
        try:
            n = int(v) if isinstance(v, int) else int(re.sub(r"[\s.\u00a0\u202f]", "", str(v)))
        except ValueError as h:
            raise EszkozHiba("Itt számot várok.") from h
        if not tol <= n <= ig:
            raise EszkozHiba(f"A szám {tol} és {ig} között lehet.")
        return n
    return f


def tizedes(tol: float, ig: float, jegy: int = 2) -> Callable:
    """„1 234,5” vagy „1.234,50”: tizedesvessző, ezres szóköz vagy pont. Egész értéknél egész marad."""
    def f(v):
        if v in (None, ""):
            return 0
        if isinstance(v, bool) or not isinstance(v, (int, float, str)):
            raise EszkozHiba("Itt számot várok.")
        if isinstance(v, str):
            s = re.sub(r"[\s\u00a0\u202f]", "", v)
            s = s.replace(".", "") if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+(?:,\d+)?", s) else s
            try:
                v = float(s.replace(",", "."))
            except ValueError as h:
                raise EszkozHiba("Itt számot várok, például 1 250,5.") from h
        if not tol <= v <= ig:
            raise EszkozHiba(f"A szám {tol:g} és {ig:g} között lehet.")
        v = round(v, jegy)
        return int(v) if v == int(v) else v
    return f


def egyik(lista: list[str]) -> Callable:
    def f(v):
        return v if v in lista else lista[-1]
    return f


@dataclass(frozen=True)
class Fajta:
    nev: str
    mezok: dict
    kell: tuple[str, ...] = ("cim",)
    napos: bool = False          # egyetlen naphoz tartozik
    szulo: str = ""              # ennek a fajtának a része
    pipa: str = ""               # napi | egyszer | havi: mire szól a pipa
    lap: str = ""


def forint(n) -> str:
    return (f"{n:,}" if n == int(n) else f"{n:,.2f}").replace(",", " ").replace(".", ",") + " Ft"


class Tetelek:
    """Egy tábla tételei, a hozzá tartozó eszközökkel: módosítás, törlés jóváhagyással, visszahozás."""

    def __init__(self, tabla: str, fajtak: dict[str, Fajta], honnan: str, modositva: tuple[str, ...] = ()):
        self.tabla, self.fajtak, self.honnan, self.modositva = tabla, fajtak, honnan, modositva
        eszkoz(f"{tabla}.modosit", Kockazat.IR)(self.modosit)
        eszkoz(f"{tabla}.torol", Kockazat.TOROL, self._torles_elo)(self._torol)
        eszkoz(f"{tabla}.visszahoz", Kockazat.IR)(self._visszahoz)

    # --- olvasás
    @staticmethod
    def tetel(s: dict) -> dict:
        return {"id": s["id"], "fajta": s["fajta"], "szulo": s["szulo"], "nap": s["nap"], "letrehozva": s["letrehozva"], **json.loads(s["adat"])}

    def lista(self, mag: "Mag", *fajtak: str, tol: str = "", ig: str = "") -> list[dict]:
        sql, p = f"SELECT * FROM {self.tabla} WHERE torolve IS NULL AND fajta IN ({','.join('?' * len(fajtak))})", list(fajtak)
        if tol:
            sql, p = sql + " AND nap>=? AND nap<?", [*p, tol, ig]
        return [self.tetel(s) for s in mag.tar.sorok(sql + " ORDER BY id", *p)]

    def egy(self, mag: "Mag", az: int, torolt: bool = False) -> dict:
        s = mag.tar.sor(f"SELECT * FROM {self.tabla} WHERE id=? AND torolve IS {'NOT ' if torolt else ''}NULL", az)
        if not s:
            raise EszkozHiba("Ez a tétel már nincs meg. Frissítsd a lapot.")
        return self.tetel(s)

    def kuka(self, mag: "Mag", fajtak: list[str]) -> list[dict]:
        s = mag.tar.sorok(f"SELECT * FROM {self.tabla} WHERE torolve IS NOT NULL AND fajta IN ({','.join('?' * len(fajtak))}) ORDER BY torolve DESC LIMIT 20", *fajtak)
        return [{"id": x["id"], "nev": self.megnevez(self.tetel(x))} for x in s]

    def megnevez(self, t: dict) -> str:
        f = self.fajtak[t["fajta"]]
        ertek = t.get("cim") or (t.get("szoveg") or "").split("\n")[0][:60] or t.get("kategoria") or "név nélkül"
        return f"{ertek} ({f.nev}" + (f", {forint(t['osszeg'])}" if t.get("osszeg") else "") + ")"

    # --- írás
    def ment(self, mag: "Mag", fajta: str, nyers: dict, szulo: int = 0, napja: str = "") -> int:
        f = self.fajtak[fajta]
        adat = {k: tiszta(nyers.get(k)) for k, tiszta in f.mezok.items()}
        for k in f.kell:
            if not adat[k]:
                raise EszkozHiba("Adj neki nevet." if k == "cim" else "Írd be az összeget.")
        return mag.tar.ir(f"INSERT INTO {self.tabla}(fajta,szulo,nap,adat,letrehozva) VALUES(?,?,?,?,?)", fajta, szulo, napja, json.dumps(adat, ensure_ascii=False), mag.tar.ora()).lastrowid

    def kidob(self, mag: "Mag", az: int) -> None:
        mag.tar.ir(f"UPDATE {self.tabla} SET torolve=? WHERE id=? AND torolve IS NULL", mag.tar.ora(), az)

    def modosit(self, mag: "Mag", p: dict) -> str:
        t = self.egy(mag, p.get("id") or 0)
        f = self.fajtak[t["fajta"]]
        adat = {k: tiszta(p[k]) if k in p else t.get(k, tiszta(None)) for k, tiszta in f.mezok.items()}
        if any(not adat[k] for k in f.kell):
            raise EszkozHiba("Ez nem lehet üres.")
        if t["fajta"] in self.modositva:
            adat["modositva"] = mag.tar.ora()
        mag.tar.ir(f"UPDATE {self.tabla} SET adat=?, nap=? WHERE id=?", json.dumps(adat, ensure_ascii=False), nap(p["nap"]) if f.napos and p.get("nap") else t["nap"], t["id"])
        return "Elmentve."

    def _torles_elo(self, mag: "Mag", p: dict) -> tuple[dict, str]:
        t = self.egy(mag, p.get("id") or 0)
        resz = mag.tar.sor(f"SELECT COUNT(*) n FROM {self.tabla} WHERE szulo=? AND torolve IS NULL", t["id"])["n"]
        return {"id": t["id"]}, f"Törlés {self.honnan}:\n{self.megnevez(t)}" + (f"\nVele együtt {resz} tétel" if resz else "") + f"\n{KUKA_NAP} napig a lap alján visszahozható."

    def _torol(self, mag: "Mag", p: dict) -> str:
        t = self.egy(mag, p["id"])
        self.kidob(mag, t["id"])
        return f"Töröltem: {self.megnevez(t)}. {KUKA_NAP} napig a lap alján visszahozható."

    def _visszahoz(self, mag: "Mag", p: dict) -> str:
        t = self.egy(mag, p.get("id") or 0, torolt=True)
        if t["szulo"]:
            self.egy(mag, t["szulo"])
        mag.tar.ir(f"UPDATE {self.tabla} SET torolve=NULL WHERE id=?", t["id"])
        return f"Visszahoztam: {self.megnevez(t)}"

    def karbantart(self, mag: "Mag") -> None:
        hatar = mag.tar.ora() - KUKA_NAP * 86400
        mag.tar.ir(f"DELETE FROM {self.tabla} WHERE torolve<? OR szulo IN (SELECT id FROM {self.tabla} WHERE torolve<?)", hatar, hatar)
