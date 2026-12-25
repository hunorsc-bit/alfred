"""Keresés Alfréd saját adataiban: teendők, a magán- és a céges központ tételei, emlékeztetők, naptár, levelek, beszélgetések. Modell nem kell hozzá."""

from __future__ import annotations

import json
import re
from datetime import datetime
from typing import TYPE_CHECKING

from .ertelmezo import hajt
from .eszkozok import eszkoz
from .kapu import Kockazat

if TYPE_CHECKING:
    from .mag import Mag

DARAB = 8
# Szavak, amelyek a kérésben állnak, de nem arról szólnak, amit keresünk.
_TOLTELEK = set("a az egy es is hogy mit mi mik melyik hol mikor ki kik volt van vannak meg valahol keresd keress nezd irtam emlitettem utoljara mult heten jegyzetemben jegyzeteimben jegyzeteimbol "
                "jegyzet level levelben gyujtsd rola errol arrol szo nap nekem nalam szerint beszeltem ezt azt ott itt".split())


def _tovek(szoveg: str) -> list[str]:
    """Durva szótövek: a magyar ragok miatt a hosszabb szavak végét elhagyjuk, így az „üveges” megtalálja az „üvegest” is."""
    szavak = [s for s in re.findall(r"\w+", hajt(szoveg)) if s not in _TOLTELEK and (len(s) > 2 or s.isdigit())]
    return list(dict.fromkeys(s if len(s) < 5 or s.isdigit() else s[:max(4, len(s) - 3)] for s in szavak))


def keres(mag: "Mag", kerdes: str) -> list[dict]:
    from .ceg import FAJTAK as CEG
    from .magan import FAJTAK
    tovek = _tovek(kerdes)
    if not tovek:
        return []
    forras: list[tuple[str, float, str]] = []
    for s in mag.tar.sorok("SELECT id,szoveg,letrehozva,kesz FROM teendo WHERE torolve IS NULL"):
        forras.append(("teendő, kész" if s["kesz"] else "teendő", s["letrehozva"], s["szoveg"]))
    for s in mag.tar.sorok("SELECT fajta,nap,adat,letrehozva FROM magan WHERE torolve IS NULL AND fajta<>'nap'"):
        d = json.loads(s["adat"])
        forras.append((FAJTAK[s["fajta"]].nev, s["letrehozva"], _szovege(d) + (f" ({s['nap']})" if s["nap"] else "")))
    for s in mag.tar.sorok("SELECT fajta,nap,adat,letrehozva FROM ceg WHERE torolve IS NULL"):
        d = json.loads(s["adat"])
        forras.append((CEG[s["fajta"]].nev, s["letrehozva"], " ".join(str(d[k]) for k in ("cim", "tipus", "kapcsolat", "partner", "szam", "csatorna", "telefon", "email", "hely", "jegyzet", "szoveg", "bevezeto") if d.get(k)) + "".join(f" {x['nev']}" for x in d.get("sorok") or []) + (f" ({s['nap']})" if s["nap"] else "")))
    for s in mag.tar.sorok("SELECT szoveg,mikor FROM emlekezteto WHERE torolve IS NULL"):
        forras.append(("emlékeztető", s["mikor"], s["szoveg"]))
    for e in mag.naptar.esemenyek(0, 1e12):
        forras.append(("naptár", e["kezd"], e["cim"] + (f" ({e['hely']})" if e["hely"] else "")))
    for l in mag.posta.levelek():
        forras.append(("levél", l["ido"] or 0, f"{l['felado']}: {l['targy']}"))
    for s in mag.tar.sorok("SELECT u.ido,u.szoveg FROM uzenet u JOIN uzenet v ON v.valasz_erre=u.id WHERE v.forras IN ('helyi','claude') ORDER BY u.id DESC LIMIT 2000"):
        forras.append(("beszélgetés", s["ido"], s["szoveg"]))
    ki, volt = [], set()
    for hol, ido, szoveg in forras:
        h = hajt(szoveg)
        pont = sum(1 for t in tovek if re.search(rf"(?<!\w){re.escape(t)}", h))
        kulcs = h.strip()[:200]
        if pont and szoveg.strip() != kerdes.strip() and kulcs not in volt:
            volt.add(kulcs)
            ki.append({"hol": hol, "ido": ido, "szoveg": _reszlet(szoveg, h, tovek), "pont": pont})
    ki.sort(key=lambda x: (-x["pont"], -x["ido"]))
    legjobb = ki[0]["pont"] if ki else 0
    return [x for x in ki if x["pont"] * 2 >= legjobb][:DARAB]


def _szovege(d: dict) -> str:
    cim, szoveg = d.get("cim") or "", d.get("szoveg") or ""
    return " ".join(x for x in ("" if szoveg.startswith(cim) else cim, szoveg, d.get("jegyzet"), d.get("mennyiseg")) if x) or cim


def _reszlet(szoveg: str, h: str, tovek: list[str], hossz: int = 300) -> str:
    """Hosszú szövegből csak a találat környéke kell."""
    if len(szoveg) <= hossz:
        return " ".join(szoveg.split())
    hely = min((i for i in (h.find(t) for t in tovek) if i >= 0), default=0)
    kezd = max(0, hely - hossz // 3)
    return ("…" if kezd else "") + " ".join(szoveg[kezd:kezd + hossz].split()) + ("…" if kezd + hossz < len(szoveg) else "")


def szovegben(talalatok: list[dict]) -> str:
    return "\n".join(f"{i}. ({x['hol']}, {datetime.fromtimestamp(x['ido']):%Y.%m.%d.}) {x['szoveg']}" for i, x in enumerate(talalatok, 1))


@eszkoz("keres.sajat", Kockazat.OLVAS)
def _keres(mag, p) -> str:
    t = keres(mag, p["szoveg"])
    return f"{len(t)} találat:\n{szovegben(t)}" if t else "Erre semmit nem találtam a teendőkben, jegyzetekben, céges adatokban, emlékeztetőkben, a naptárban, a levelekben és a beszélgetésekben. A gép fájljaiban így kereshetsz: „keresd meg az irataimban: …”"
