"""Projektközpont és Tervezőműhely: projektek (építkezés, felújítás, weboldal), munkalapok, határidők, rajzok és dokumentáció projektenként.

Minden tétel a `projekt` táblában van, a fajtákat a FAJTAK írja le; a közös rész (mezők, törlés a kapun át, visszahozás) a tetel.py.
A rajz és a dokumentum fájlja a feltöltött iratok között van (iratok.py): a tétel csak a nevét jegyzi meg, mert a jegyzék újraépülhet.
Az itteni adat nem megy ki a gépről. Az órákat és a határidőket mindig a kód számolja, soha nem a modell.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

from . import ceg
from .ertelmezo import hajt
from .eszkozok import EszkozHiba, eszkoz
from .kapu import Kockazat
from .magan import ma
from .olvaso import KEP
from .tetel import Fajta, Tetelek, egyik, nap, nap_vagy_ures, szoveg, tizedes

if TYPE_CHECKING:
    from .mag import Mag

TIPUS = ["Építkezés", "Felújítás", "Weboldal", "Tervezés", "Egyéb"]                 # a felsorolás vége az alapérték
ALLAPOT = ["Folyamatban", "Szünetel", "Kész", "Előkészítés"]
RAJZ = ["Alaprajz", "Metszet", "Homlokzat", "Részletrajz", "Helyszínrajz", "Látványterv", "Fénykép", "Egyéb"]
DOKUMENTUM = ["Műszaki leírás", "Kimutatás", "Engedély", "Szerződés", "Jegyzőkönyv", "Egyéb"]
KOZEL = 14                          # ennyi napon belüli határidő számít közelinek

FAJTAK: dict[str, Fajta] = {
    "projekt": Fajta("projekt", {"cim": szoveg(120), "tipus": egyik(TIPUS), "allapot": egyik(ALLAPOT), "ugyfel": szoveg(120), "hely": szoveg(200), "kezdes": nap_vagy_ures, "hatarido": nap_vagy_ures,
                                 "web": szoveg(200), "tarhely": szoveg(120), "domain_lejar": nap_vagy_ures, "jegyzet": szoveg(5000, True)}, lap="projektek"),
    "munkalap": Fajta("munkalap", {"cim": szoveg(1000, True), "ki": szoveg(80), "ora": tizedes(0, 24), "anyag": szoveg(2000, True)}, napos=True, szulo="projekt", lap="munkalapok"),
    "hatarido": Fajta("határidő", {"cim": szoveg(200), "kesz": nap_vagy_ures}, napos=True, szulo="projekt", lap="hataridok"),
    "rajz": Fajta("rajz", {"cim": szoveg(200), "tipus": egyik(RAJZ), "valtozat": szoveg(20), "fajl": szoveg(200), "jegyzet": szoveg(2000, True)}, szulo="projekt", lap="rajzok"),
    "dokumentum": Fajta("dokumentum", {"cim": szoveg(200), "tipus": egyik(DOKUMENTUM), "hatarido": nap_vagy_ures, "fajl": szoveg(200), "jegyzet": szoveg(2000, True)}, szulo="projekt", lap="dokumentacio"),
}
TAR = Tetelek("projekt", FAJTAK, "a Projektközpontból")
LAPOK = ("projektek", "munkalapok", "hataridok", "rajzok", "haromd", "dokumentacio")


def _hatra(mag: "Mag", n: str) -> int | None:
    return (date.fromisoformat(n) - date.fromisoformat(ma(mag))).days if n else None


def _ora(x: float) -> float:
    x = round(x, 2)
    return int(x) if x == int(x) else x


def _projektek(mag: "Mag") -> dict[int, dict]:
    return {p["id"]: p for p in TAR.lista(mag, "projekt")}


def _fajl(mag: "Mag", t: dict) -> dict:
    """A rajz vagy dokumentum fájlja: megvan-e még, és kép-e (a kép a lapon is megnézhető)."""
    az = mag.iratok.nevbol(t["fajl"]) if t["fajl"] else 0
    return {**t, "irat": az, "kep": bool(az) and Path(t["fajl"]).suffix.lower() in KEP - {".tif", ".tiff", ".bmp"}}


def hataridok(mag: "Mag") -> list[dict]:
    """Minden nyitott határidő egy listában: a projekté, a külön felvetteké, a dokumentumoké és a weboldalak domainjéé."""
    p, ki = _projektek(mag), []

    def be(cim, nev, n, fajta, az, projekt=0):
        ki.append({"cim": cim, "projekt": nev, "pid": projekt, "nap": n, "hatra": _hatra(mag, n), "fajta": fajta, "id": az})
    for x in p.values():
        if x["allapot"] == "Kész":
            continue
        if x["hatarido"]:
            be("A projekt határideje", x["cim"], x["hatarido"], "projekt", x["id"], x["id"])
        if x["domain_lejar"]:
            be(f"Lejár a domain: {x['web'] or 'weboldal'}", x["cim"], x["domain_lejar"], "domain", x["id"], x["id"])
    for t in TAR.lista(mag, "hatarido"):
        if not t["kesz"] and t["szulo"] in p and p[t["szulo"]]["allapot"] != "Kész":
            be(t["cim"], p[t["szulo"]]["cim"], t["nap"], "hatarido", t["id"], t["szulo"])
    for t in TAR.lista(mag, "dokumentum"):
        if t["hatarido"] and t["szulo"] in p and p[t["szulo"]]["allapot"] != "Kész":
            be(f"{t['tipus']}: {t['cim']}", p[t["szulo"]]["cim"], t["hatarido"], "dokumentum", t["id"], t["szulo"])
    return sorted(ki, key=lambda x: (x["nap"], x["projekt"]))


# --- lapok
def _projektek_lap(mag: "Mag") -> dict:
    ml, hi, rz, dk = (TAR.lista(mag, f) for f in ("munkalap", "hatarido", "rajz", "dokumentum"))
    nyitott = hataridok(mag)
    ki = []
    for p in _projektek(mag).values():
        sajat = sorted((m for m in ml if m["szulo"] == p["id"]), key=lambda m: (m["nap"], m["id"]), reverse=True)
        kov = next((x for x in nyitott if x["pid"] == p["id"]), None)
        ki.append({**p, "munkalapok": sajat[:30], "munkalap_db": len(sajat), "ora": _ora(sum(m["ora"] for m in sajat)), "utolso": sajat[0]["nap"] if sajat else "",
                   "hataridok": sorted((t for t in hi if t["szulo"] == p["id"]), key=lambda t: (bool(t["kesz"]), t["nap"])), "kovetkezo": kov,
                   "rajz_db": sum(r["szulo"] == p["id"] for r in rz), "dokumentum_db": sum(d["szulo"] == p["id"] for d in dk)})
    sor = {a: i for i, a in enumerate(["Folyamatban", "Előkészítés", "Szünetel", "Kész"])}
    return {"projektek": sorted(ki, key=lambda p: (sor[p["allapot"]], p["kovetkezo"]["nap"] if p["kovetkezo"] else "9999", hajt(p["cim"]))),
            "tipusok": TIPUS, "allapotok": ["Előkészítés", "Folyamatban", "Szünetel", "Kész"], "ugyfelek": sorted({u["cim"] for u in ceg.TAR.lista(mag, "ugyfel")}, key=hajt)}


def _munkalapok_lap(mag: "Mag") -> dict:
    p, honap = _projektek(mag), ma(mag)[:7]
    l = sorted(({**m, "projekt": p[m["szulo"]]["cim"]} for m in TAR.lista(mag, "munkalap") if m["szulo"] in p), key=lambda m: (m["nap"], m["id"]), reverse=True)
    havi = [m for m in l if m["nap"][:7] == honap]
    szerint = lambda k: sorted(({"nev": n, "ora": _ora(sum(m["ora"] for m in havi if m[k] == n)), "db": sum(m[k] == n for m in havi)} for n in {m[k] for m in havi}), key=lambda x: -x["ora"])  # noqa: E731
    return {"munkalapok": l[:200], "db": len(l), "honap": honap, "havi": {"ora": _ora(sum(m["ora"] for m in havi)), "db": len(havi), "projektenkent": szerint("projekt"), "kinkent": [x for x in szerint("ki") if x["nev"]]},
            "projektek": [{"id": x["id"], "cim": x["cim"]} for x in p.values() if x["allapot"] != "Kész"], "kik": sorted({m["ki"] for m in l if m["ki"]}, key=hajt)}


def _hataridok_lap(mag: "Mag") -> dict:
    p = _projektek(mag)
    kesz = sorted(({**t, "projekt": p[t["szulo"]]["cim"]} for t in TAR.lista(mag, "hatarido") if t["kesz"] and t["szulo"] in p), key=lambda t: t["kesz"], reverse=True)
    return {"hataridok": hataridok(mag), "kesz": kesz[:30], "kozel": KOZEL, "projektek": [{"id": x["id"], "cim": x["cim"]} for x in p.values() if x["allapot"] != "Kész"]}


def _csoport(mag: "Mag", fajta: str, csak_kep: bool = False) -> dict:
    """Projektenként csoportosítva, házanként: a rajzok és a dokumentumok így látszanak."""
    p, ki = _projektek(mag), {}
    for t in TAR.lista(mag, fajta):
        if t["szulo"] in p:
            t = _fajl(mag, t)
            if not csak_kep or t["kep"]:
                ki.setdefault(t["szulo"], []).append(t)
    return {"csoportok": [{"id": az, "cim": p[az]["cim"], "tipus": p[az]["tipus"], "tetelek": sorted(l, key=lambda t: (t["tipus"], hajt(t["cim"])))} for az, l in sorted(ki.items(), key=lambda x: hajt(p[x[0]]["cim"]))],
            "projektek": [{"id": x["id"], "cim": x["cim"]} for x in p.values()], "tipusok": RAJZ if fajta == "rajz" else DOKUMENTUM}


def lap(mag: "Mag", nev: str) -> dict:
    d = {"projektek": _projektek_lap, "munkalapok": _munkalapok_lap, "hataridok": _hataridok_lap, "rajzok": lambda m: _csoport(m, "rajz"),
         "haromd": lambda m: _csoport(m, "rajz", True), "dokumentacio": lambda m: _csoport(m, "dokumentum")}[nev](mag)
    return {"ma": ma(mag), **d, "kuka": TAR.kuka(mag, [f for f, x in FAJTAK.items() if x.lap == nev])}


# --- írás
def _vissza(mag: "Mag", az: int) -> None:
    def vissza() -> str:
        TAR.kidob(mag, az)
        return "Visszavontam, nem vettem fel."
    mag.visszavonhato(vissza)


def _keres(mag: "Mag", nev: str) -> dict | None:
    """Projekt a neve alapján: pontos egyezés, különben az egyetlen, amelyiknek a nevében benne van."""
    h = hajt(" ".join(nev.split())).strip(" .,:")
    if not h:
        return None
    l = list(_projektek(mag).values())
    pontos = [p for p in l if hajt(p["cim"]) == h]
    if pontos:
        return pontos[0]
    resz = [p for p in l if h in hajt(p["cim"])]
    return resz[0] if len(resz) == 1 else None


@eszkoz("projekt.uj", Kockazat.IR)
def _uj(mag, p) -> str:
    fajta = p.get("fajta")
    if fajta not in FAJTAK:
        raise EszkozHiba("Ismeretlen fajta.")
    f, szulo = FAJTAK[fajta], 0
    with mag.tar.tranzakcio():
        if f.szulo:
            s = TAR.egy(mag, p.get("szulo") or 0)
            if s["fajta"] != "projekt":
                raise EszkozHiba("Válaszd ki, melyik projekthez tartozik.")
            szulo = s["id"]
        elif any(hajt(x["cim"]) == hajt(" ".join(str(p.get("cim", "")).split())) for x in _projektek(mag).values()):
            raise EszkozHiba(f"Már van ilyen nevű projekt: {p.get('cim')}.")
        az = TAR.ment(mag, fajta, p, szulo, nap(p.get("nap") or ma(mag)) if f.napos else "")
    _vissza(mag, az)
    return str(az)


@eszkoz("projekt.modosit", Kockazat.IR)
def _modosit(mag, p) -> str:
    with mag.tar.tranzakcio():  # az átsorolás és a mezők együtt mentődnek, vagy egyik sem
        return _modosit_most(mag, p)


def _modosit_most(mag, p) -> str:
    t = TAR.egy(mag, p.get("id") or 0)
    if t["fajta"] == "projekt" and "cim" in p and any(hajt(x["cim"]) == hajt(" ".join(str(p["cim"]).split())) and x["id"] != t["id"] for x in _projektek(mag).values()):
        raise EszkozHiba(f"Már van ilyen nevű projekt: {p['cim']}.")
    if "szulo" in p and FAJTAK[t["fajta"]].szulo:
        s = TAR.egy(mag, p["szulo"] or 0)
        if s["fajta"] != "projekt":
            raise EszkozHiba("Válaszd ki, melyik projekthez tartozik.")
        mag.tar.ir("UPDATE projekt SET szulo=? WHERE id=?", s["id"], t["id"])
    return TAR.modosit(mag, p)


def _visszahoz(mag, p) -> str:
    """Részt csak élő projekt alá lehet visszahozni: előbb a projektet kell."""
    t = TAR.egy(mag, p.get("id") or 0, torolt=True)
    if t["szulo"] and not mag.tar.sor("SELECT 1 FROM projekt WHERE id=? AND torolve IS NULL", t["szulo"]):
        raise EszkozHiba("Előbb a projektet hozd vissza, ehhez tartozik.")
    return TAR._visszahoz(mag, p)


eszkoz("projekt.visszahoz", Kockazat.IR)(_visszahoz)


@eszkoz("projekt.kesz", Kockazat.IR)
def _kesz(mag, p) -> str:
    """A határidő teljesítve (vagy újra nyitott)."""
    t = TAR.egy(mag, p.get("id") or 0)
    if t["fajta"] != "hatarido":
        raise EszkozHiba("Ez nem határidő.")
    uj = "" if t["kesz"] else ma(mag)
    TAR.modosit(mag, {"id": t["id"], "kesz": uj})

    def vissza() -> str:
        TAR.modosit(mag, {"id": t["id"], "kesz": t["kesz"]})
        return f"Visszavontam: {t['cim']}"
    mag.visszavonhato(vissza)
    return f"{'Kész' if uj else 'Újra nyitott'}: {t['cim']}"


# --- mondatból
@eszkoz("projekt.mondat", Kockazat.IR)
def _mondat(mag, p) -> str:
    """„új projekt: Kovács-ház, Szeged” vagy „új weboldal projekt: pekseg.hu”."""
    reszek = [x.strip(" ,;.") for x in re.split(r"[,;]", p["szoveg"]) if x.strip(" ,;.")]
    if not reszek:
        raise EszkozHiba("Mi legyen a neve? Például így: „új projekt: Kovács-ház, Szeged”")
    nev, web = reszek[0][:120], p.get("web")
    tipus = "Weboldal" if web or re.fullmatch(r"[\w-]+(?:\.[\w-]+)+", nev) else "Egyéb"
    if any(hajt(x["cim"]) == hajt(nev) for x in _projektek(mag).values()):
        raise EszkozHiba(f"Már van ilyen nevű projekt: {nev}.")
    az = TAR.ment(mag, "projekt", {"cim": nev, "tipus": tipus, "allapot": "Előkészítés", "web": nev if tipus == "Weboldal" and "." in nev else "", "hely": ", ".join(reszek[1:]) if tipus != "Weboldal" else "",
                                   "jegyzet": ", ".join(reszek[1:]) if tipus == "Weboldal" else ""})
    _vissza(mag, az)
    return f"Felvettem a projektek közé: {nev}" + (" (weboldal)" if tipus == "Weboldal" else "") + ". A részleteit a Projektközpontban írhatod be."


@eszkoz("projekt.munkalap", Kockazat.IR)
def _munkalap(mag, p) -> str:
    """„munkalap, Kovács-ház: 8 óra zsaluzás, Feri” – a projekt neve, az órák és ki csinálta."""
    pr = _keres(mag, str(p.get("projekt", "")))
    if not pr:
        raise EszkozHiba(f"Nem találom ezt a projektet: {p.get('projekt', '')}. A Projektközpontban nézd meg a pontos nevét.")
    s = str(p.get("szoveg", ""))
    ora_ = re.search(r"(?<![\d.,])(\d+(?:[.,]\d+)?)\s*(?:orat?|oran(?: at)?|h)\b", hajt(s))  # „8 óra”, „8 órát”, „8 órán át”; a „18 órakor” időpont, nem munkaidő
    s2 = (s[:ora_.start()] + s[ora_.end():]) if ora_ else s
    reszek = [x.strip(" ,;.") for x in re.split(r"[,;]", s2) if x.strip(" ,;.")]
    if not reszek:
        raise EszkozHiba("Mi készült el? Például: „munkalap, Kovács-ház: 8 óra zsaluzás, Feri”")
    ora_szam = tizedes(0, 24)(ora_[1]) if ora_ else 0
    ki = reszek[1][:80] if len(reszek) > 1 else ""
    az = TAR.ment(mag, "munkalap", {"cim": reszek[0], "ki": ki, "ora": ora_szam}, pr["id"], ma(mag))
    _vissza(mag, az)
    return f"Munkalap felvéve, {pr['cim']}: {reszek[0]}" + (f", {str(ora_szam).replace('.', ',')} óra" if ora_szam else "") + (f", {ki}" if ki else "") + "."


def _hatra_szo(n: int | None) -> str:
    return "" if n is None else "ma" if n == 0 else "holnap" if n == 1 else f"{-n} napja lejárt" if n < 0 else f"{n} nap múlva"


@eszkoz("projekt.lista", Kockazat.OLVAS)
def _lista(mag, p) -> str:
    d = _projektek_lap(mag)
    fut = [x for x in d["projektek"] if x["allapot"] != "Kész"]
    if not fut:
        return "Nincs folyamatban lévő projekted. Újat így vehetsz fel: „új projekt: Kovács-ház, Szeged”."
    return f"Projektek, {len(fut)}:\n" + "\n".join(
        f"{x['cim']} ({x['tipus'].lower()}, {x['allapot'].lower()})" + (f", {str(x['ora']).replace('.', ',')} óra munka" if x["ora"] else "")
        + (f", következő határidő: {x['kovetkezo']['cim'].lower() if x['kovetkezo']['fajta'] == 'projekt' else x['kovetkezo']['cim']}, {_hatra_szo(x['kovetkezo']['hatra'])}" if x["kovetkezo"] else "") for x in fut[:15])


@eszkoz("projekt.hataridok", Kockazat.OLVAS)
def _hataridoim(mag, p) -> str:
    l = [x for x in hataridok(mag) if x["hatra"] <= KOZEL]
    if not l:
        return f"A következő {KOZEL} napban nincs projekthatáridő."
    return "Projekthatáridők:\n" + "\n".join(f"{x['projekt']}: {x['cim']}, {_hatra_szo(x['hatra'])}" for x in l[:15])


# --- kezdőlap, reggeli lap
def allas(mag: "Mag") -> dict:
    h, p = hataridok(mag), _projektek(mag)
    return {"fut": sum(x["allapot"] in ("Folyamatban", "Előkészítés") for x in p.values()), "lejart": sum(x["hatra"] < 0 for x in h), "heten": sum(0 <= x["hatra"] <= 7 for x in h),
            "rajz": sum(t["szulo"] in p for t in TAR.lista(mag, "rajz")), "dokumentum": sum(t["szulo"] in p for t in TAR.lista(mag, "dokumentum"))}


def reggeli(mag: "Mag") -> list[str]:
    return [f"határidő: {x['projekt']}, {x['cim']}, {_hatra_szo(x['hatra'])}" for x in hataridok(mag) if x["hatra"] <= 3][:8]
