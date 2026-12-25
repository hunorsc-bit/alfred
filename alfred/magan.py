"""Magánközpont: napirend, követők, szokások, listák, étrend, rutinok, edzés, jegyzetek, pénz, saját szabályok.

Minden tétel egy sor a `magan` táblában; a fajtája mondja meg, milyen mezői lehetnek. A napi (vagy havi) pipák a `pipa` táblában vannak.
Ami itt van, az nem megy ki a gépről: modellhez csak a helyi agy kapja meg (szakertok.py, Friday).
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING

from .eszkozok import HONAP, NAP, EszkozHiba, eszkoz
from .kapu import Kockazat
from .tetel import KUKA_NAP, Fajta, Tetelek, egyik as _egyik, forint, nap as _nap, nap_vagy_ures as _hatarido, napok as _napok, ora as _ora, szam as _szam, szoveg as _sz  # noqa: F401

if TYPE_CHECKING:
    from .mag import Mag

KATEGORIAK = ["Élelmiszer", "Lakás", "Autó", "Rezsi és előfizetés", "Egészség", "Szórakozás", "Ruha", "Egyéb"]
ETKEZES = ["Reggeli", "Ebéd", "Vacsora", "Egyéb"]


def _rajz(v):
    """Kézírás: vonalak listája, mindegyik [toll, x, y, x, y, …] egész számokkal. Kép vagy szöveg nem lehet benne."""
    v = v or []
    jo = isinstance(v, list) and len(v) <= 3000 and all(
        isinstance(x, list) and 3 <= len(x) <= 4000 and all(type(n) is int and -20000 <= n <= 20000 for n in x) for x in v)
    if not jo:
        raise EszkozHiba("A rajz túl nagy, vagy hibás.")
    return v


FAJTAK: dict[str, Fajta] = {
    "napirend": Fajta("napirendi pont", {"cim": _sz(200), "ora": _ora, "jegyzet": _sz(300), "napok": _napok}, pipa="napi", lap="ma"),
    "koveto": Fajta("követő", {"cim": _sz(80), "jegyzet": _sz(120), "cel": _szam(1, 50, 1), "egyseg": _sz(20)}, pipa="napi", lap="ma"),
    "szokas": Fajta("szokás", {"cim": _sz(120), "napok": _napok}, pipa="napi", lap="ma"),
    "nap": Fajta("nap", {"cim": _sz(60), "kozerzet": _szam(0, 5), "energia": _szam(0, 5)}, kell=(), napos=True, lap="ma"),
    "lista": Fajta("lista", {"cim": _sz(80)}, lap="bevasarlas"),
    "listatetel": Fajta("listatétel", {"cim": _sz(120), "mennyiseg": _sz(30)}, szulo="lista", pipa="egyszer", lap="bevasarlas"),
    "etel": Fajta("étkezés", {"cim": _sz(120), "mikor": _egyik(ETKEZES)}, napos=True, lap="bevasarlas"),
    "rutin": Fajta("rutin", {"cim": _sz(80)}, lap="rutin"),
    "rutinlepes": Fajta("rutin lépése", {"cim": _sz(120), "jegyzet": _sz(200), "napok": _napok}, szulo="rutin", pipa="napi", lap="rutin"),
    "edzes": Fajta("edzés", {"cim": _sz(60), "ora": _ora, "perc": _szam(0, 900), "jegyzet": _sz(200)}, napos=True, pipa="egyszer", lap="edzes"),
    "jegyzet": Fajta("jegyzet", {"cim": _sz(120), "szoveg": _sz(50000, True), "rajz": _rajz}, kell=(), lap="jegyzet"),
    "kiadas": Fajta("kiadás", {"cim": _sz(120), "osszeg": _szam(1, 10**10), "kategoria": _egyik(KATEGORIAK)}, kell=("osszeg",), napos=True, lap="penz"),
    "bevetel": Fajta("bevétel", {"cim": _sz(120), "osszeg": _szam(1, 10**10)}, kell=("osszeg",), napos=True, lap="penz"),
    "szamla": Fajta("havi számla", {"cim": _sz(120), "osszeg": _szam(1, 10**10), "esedekes": _szam(1, 31, 1), "kategoria": _egyik(KATEGORIAK)}, kell=("cim", "osszeg"), pipa="havi", lap="penz"),
    "elv": Fajta("szabály", {"cim": _sz(300)}, lap="elvek"),
    "ugy": Fajta("személyes ügy", {"cim": _sz(200), "hatarido": _hatarido, "hol": _sz(200), "jegyzet": _sz(2000, True)}, pipa="egyszer", lap="szemelyes"),
}
TAR = Tetelek("magan", FAJTAK, "a Magánközpontból", modositva=("jegyzet",))
LAPOK = ("ma", "teendok", "naptar", "bevasarlas", "rutin", "edzes", "jegyzet", "penz", "elvek", "szemelyes")


# --- idő
def ma(mag: "Mag") -> str:
    return date.fromtimestamp(mag.tar.ora()).isoformat()


def _kezdet(nap: str) -> float:
    return datetime.fromisoformat(nap).timestamp()


def _eltol(nap: str, n: int) -> str:
    return (date.fromisoformat(nap) + timedelta(days=n)).isoformat()


def _het(nap: str) -> list[str]:
    d = date.fromisoformat(nap)
    return [(d + timedelta(days=i - d.weekday())).isoformat() for i in range(7)]


def _honap(nap: str) -> tuple[str, str]:
    """A hónap első napja és a következő hónap első napja."""
    d = date.fromisoformat(nap).replace(day=1)
    return d.isoformat(), (d + timedelta(days=32)).replace(day=1).isoformat()


def napnev(nap: str) -> str:
    d = date.fromisoformat(nap)
    return f"{HONAP[d.month - 1]} {d.day}., {NAP[d.weekday()]}"


# --- olvasás
tetelek, _egy = TAR.lista, TAR.egy


def _pipak(mag: "Mag", tol: str = "", ig: str = "~") -> dict[tuple[int, str], float]:
    return {(s["tetel"], s["nap"]): s["ertek"] for s in mag.tar.sorok("SELECT * FROM pipa WHERE nap>=? AND nap<?", tol, ig)}


def _aznap(t: dict, nap: str) -> bool:
    """Ismétlődő tétel ezen a napon esedékes-e. A felvétele előtti napokra nem kérünk számon semmit."""
    return (not t.get("napok") or date.fromisoformat(nap).weekday() in t["napok"]) and date.fromtimestamp(t["letrehozva"]).isoformat() <= nap


class _Napok:
    """Néhány nap összes pipálható tétele, egyetlen beolvasásból."""

    def __init__(self, mag: "Mag", tol: str, ig: str):
        self.ismetlodo = tetelek(mag, "napirend", "koveto", "szokas", "rutinlepes")
        rutinok = {r["id"] for r in tetelek(mag, "rutin")}
        self.ismetlodo = [t for t in self.ismetlodo if t["fajta"] != "rutinlepes" or t["szulo"] in rutinok]
        self.edzesek = tetelek(mag, "edzes", tol=tol, ig=ig)
        self.teendok = mag.tar.sorok("SELECT id,szoveg,ora,fontos,nap,kesz FROM teendo WHERE torolve IS NULL AND nap>=? AND nap<?", tol, ig)
        self.pipa, self.egyszer = _pipak(mag, tol, ig), _pipak(mag, "", "0")

    def kesz(self, t: dict, nap: str) -> bool:
        return self.pipa.get((t["id"], nap), 0) >= t.get("cel", 1)

    def szamol(self, nap: str) -> dict[str, list[int]]:
        ki = {k: [0, 0] for k in ("napirend", "koveto", "szokas", "rutinlepes", "teendo", "edzes")}
        for t in self.ismetlodo:
            if _aznap(t, nap) or (t["id"], nap) in self.pipa:
                ki[t["fajta"]][1] += 1
                ki[t["fajta"]][0] += self.kesz(t, nap)
        for t in self.teendok:
            if t["nap"] == nap:
                ki["teendo"][1] += 1
                ki["teendo"][0] += t["kesz"] is not None
        for t in self.edzesek:
            if t["nap"] == nap:
                ki["edzes"][1] += 1
                ki["edzes"][0] += bool(self.egyszer.get((t["id"], "")))
        return ki


def _hetsav(n: _Napok, nap: str) -> list[dict]:
    ki = []
    for x in _het(nap):
        sz = n.szamol(x).values()
        ki.append({"nap": x, "kesz": sum(a for a, _ in sz), "ossz": sum(b for _, b in sz)})
    return ki


def _napja(mag: "Mag", nap: str) -> dict:
    s = tetelek(mag, "nap", tol=nap, ig=_eltol(nap, 1))
    return s[0] if s else {"cim": "", "kozerzet": 0, "energia": 0}


def _esemenyek(mag: "Mag", tol: str, ig: str) -> list[dict]:
    return [{k: e[k] for k in ("cim", "kezd", "veg", "egesz_nap", "hely")} for e in mag.naptar.esemenyek(_kezdet(tol), _kezdet(ig))]


def _emlekeztetok(mag: "Mag", tol: str, ig: str) -> list[dict]:
    return mag.tar.sorok("SELECT id,szoveg,mikor,szolt IS NOT NULL kesz FROM emlekezteto WHERE torolve IS NULL AND mikor>=? AND mikor<? ORDER BY mikor", _kezdet(tol), _kezdet(ig))


def _ma(mag: "Mag", nap: str) -> dict:
    het = _het(nap)
    n = _Napok(mag, _eltol(nap, -6) if _eltol(nap, -6) < het[0] else het[0], _eltol(het[6], 1))
    aznapi = [t for t in n.ismetlodo if _aznap(t, nap) or (t["id"], nap) in n.pipa]
    utolso7 = [_eltol(nap, i - 6) for i in range(7)]
    ennek = lambda f: [t for t in aznapi if t["fajta"] == f]  # noqa: E731
    return {
        "napja": _napja(mag, nap), "het": _hetsav(n, nap), "szamok": n.szamol(nap),
        "napirend": sorted(({**t, "kesz": n.kesz(t, nap)} for t in ennek("napirend")), key=lambda t: (t["ora"] or "99", t["id"])),
        "kovetok": [{**t, "ertek": n.pipa.get((t["id"], nap), 0)} for t in ennek("koveto")],
        "szokasok": [{**t, "kesz": n.kesz(t, nap), "sor": [n.kesz(t, x) if _aznap(t, x) else None for x in utolso7]} for t in ennek("szokas")],
        "esemenyek": _esemenyek(mag, nap, _eltol(nap, 1)), "emlekeztetok": _emlekeztetok(mag, nap, _eltol(nap, 1)),
        "teendok": sorted((t for t in n.teendok if t["nap"] == nap), key=lambda t: (t["kesz"] is not None, -t["fontos"], t["ora"] or "99", t["id"])),
        "jon": _esemenyek(mag, _eltol(nap, 1), _eltol(nap, 8))[:6], "icloud": mag.naptar.bekotve(),
        "elkeszult": [s["szoveg"] for s in mag.tar.sorok("SELECT szoveg FROM teendo WHERE torolve IS NULL AND kesz>=? AND kesz<? ORDER BY kesz", _kezdet(nap), _kezdet(_eltol(nap, 1)))],
        "elakadt": mag.tar.sorok("SELECT id,szoveg FROM teendo WHERE torolve IS NULL AND kesz IS NULL AND letrehozva<? AND nap<? ORDER BY id LIMIT 5", mag.tar.ora() - 7 * 86400, ma(mag)),
    }


def _teendok(mag: "Mag", nap: str) -> dict:
    s = mag.tar.sorok("SELECT id,szoveg,nap,ora,fontos,kesz FROM teendo WHERE torolve IS NULL AND (kesz IS NULL OR kesz>? OR nap=?) ORDER BY kesz IS NOT NULL, fontos DESC, ora='', ora, id",
                      mag.tar.ora() - 7 * 86400, nap)
    m = ma(mag)
    return {"aznap": [t for t in s if t["nap"] == nap], "attolt": [t for t in s if t["nap"] and t["nap"] < m and t["nap"] != nap and not t["kesz"]],
            "jon": sorted((t for t in s if nap < t["nap"] <= _eltol(nap, 7) and not t["kesz"]), key=lambda t: (t["nap"], t["ora"])),
            "napnelkul": [t for t in s if not t["nap"]]}


def _naptar(mag: "Mag", nap: str) -> dict:
    tol, ig = _honap(nap)
    r_tol = _eltol(tol, -date.fromisoformat(tol).weekday())
    r_ig = r_tol
    while r_ig < ig:
        r_ig = _eltol(r_ig, 7)
    t = mag.tar.ertek("naptar_tar") or {}
    return {"tol": r_tol, "ig": r_ig, "esemenyek": _esemenyek(mag, r_tol, r_ig), "emlekeztetok": _emlekeztetok(mag, r_tol, r_ig),
            "teendok": mag.tar.sorok("SELECT id,szoveg,nap,ora,kesz FROM teendo WHERE torolve IS NULL AND nap>=? AND nap<? ORDER BY ora", r_tol, r_ig),
            "edzesek": tetelek(mag, "edzes", tol=r_tol, ig=r_ig), "icloud": mag.naptar.bekotve(),
            "latszik": [t["tol"], t["ig"]] if t.get("ig") else None,
            "kesobbi": mag.tar.sorok("SELECT id,szoveg,mikor FROM emlekezteto WHERE torolve IS NULL AND szolt IS NULL ORDER BY mikor LIMIT 20")}


def _listak(mag: "Mag") -> list[dict]:
    """Elöl a fő lista: aminek a neve bevásárlás, ha van ilyen; különben a legrégebbi."""
    return sorted(tetelek(mag, "lista"), key=lambda l: (not l["cim"].lower().startswith("bevás"), l["id"]))


def _bevasarlas(mag: "Mag", nap: str) -> dict:
    het, egyszer = _het(nap), _pipak(mag, "", "0")
    tetel = [{**t, "kesz": bool(egyszer.get((t["id"], "")))} for t in tetelek(mag, "listatetel")]
    return {"listak": [{**l, "tetelek": sorted((t for t in tetel if t["szulo"] == l["id"]), key=lambda t: t["kesz"])} for l in _listak(mag)],
            "het": het, "etelek": sorted(tetelek(mag, "etel", tol=het[0], ig=_eltol(het[6], 1)), key=lambda t: ETKEZES.index(t["mikor"])), "etkezes": ETKEZES,
            "elozo": bool(tetelek(mag, "etel", tol=_eltol(het[0], -7), ig=het[0]))}


def _rutin(mag: "Mag", nap: str) -> dict:
    het = _het(nap)
    n = _Napok(mag, het[0], _eltol(het[6], 1))
    lepesek = [{**t, "kesz": n.kesz(t, nap), "aznap": _aznap(t, nap) or (t["id"], nap) in n.pipa} for t in tetelek(mag, "rutinlepes")]
    return {"napja": _napja(mag, nap), "rutinok": [{**r, "lepesek": [x for x in lepesek if x["szulo"] == r["id"]]} for r in tetelek(mag, "rutin")],
            "het": [{"nap": x, "kesz": v[0], "ossz": v[1]} for x in het for v in [n.szamol(x)["rutinlepes"]]]}


def _edzes(mag: "Mag", nap: str) -> dict:
    het, (h_tol, h_ig), egyszer = _het(nap), _honap(nap), _pipak(mag, "", "0")
    mind = [{**t, "kesz": bool(egyszer.get((t["id"], "")))} for t in tetelek(mag, "edzes")]
    heti = [t for t in mind if het[0] <= t["nap"] <= het[6]]
    kesz = [t for t in heti if t["kesz"]]
    cel = mag.tar.ertek("edzes_cel", 3)
    hetek: dict[str, int] = {}
    for t in mind:
        if t["kesz"]:
            hetek[_het(t["nap"])[0]] = hetek.get(_het(t["nap"])[0], 0) + 1
    # Sorozat: hány egymást követő héten lett meg a cél; a folyó hét csak akkor számít bele, ha már megvan.
    sor, h = 0, het[0] if hetek.get(het[0], 0) >= cel else _eltol(het[0], -7)
    while hetek.get(h, 0) >= cel:
        sor, h = sor + 1, _eltol(h, -7)
    fajtak: dict[str, dict] = {}
    for t in kesz:
        f = fajtak.setdefault(t["cim"].lower(), {"cim": t["cim"], "db": 0, "perc": 0})
        f["db"], f["perc"] = f["db"] + 1, f["perc"] + t["perc"]
    return {"cel": cel, "het": het, "edzesek": sorted(heti, key=lambda t: (t["nap"], t["ora"] or "99")), "kesz": len(kesz), "perc": sum(t["perc"] for t in kesz),
            "aktiv": len({t["nap"] for t in kesz}), "sorozat": sor, "fajtak": list(fajtak.values()),
            "honap": {t["nap"]: 1 for t in mind if h_tol <= t["nap"] < h_ig and t["kesz"]}, "honap_tol": h_tol,
            "nevek": list(dict.fromkeys(t["cim"] for t in reversed(mind)))[:8]}


def _jegyzet(mag: "Mag", nap: str) -> dict:
    return {"jegyzetek": sorted(tetelek(mag, "jegyzet"), key=lambda t: -t.get("modositva", t["letrehozva"]))}


def _penz(mag: "Mag", nap: str) -> dict:
    tol, ig = _honap(nap)
    honap, pipak = tol[:7], _pipak(mag, tol[:7], tol[:7] + "~")
    kiadas, bevetel = tetelek(mag, "kiadas", tol=tol, ig=ig), tetelek(mag, "bevetel", tol=tol, ig=ig)
    # A havi számla attól a hónaptól él, amikor felvetted.
    szamla = sorted(({**t, "kesz": bool(pipak.get((t["id"], honap)))} for t in tetelek(mag, "szamla") if date.fromtimestamp(t["letrehozva"]).isoformat() < ig), key=lambda t: t["esedekes"])
    kat = {k: 0 for k in KATEGORIAK}
    for t in [*kiadas, *szamla]:
        kat[t["kategoria"]] += t["osszeg"]
    b, k, sz = (sum(t["osszeg"] for t in l) for l in (bevetel, kiadas, szamla))
    return {"honap": honap, "kiadasok": sorted(kiadas, key=lambda t: (t["nap"], t["id"]), reverse=True), "bevetelek": sorted(bevetel, key=lambda t: t["nap"], reverse=True), "szamlak": szamla,
            "bevetel": b, "kiadas": k, "szamla": sz, "marad": b - k - sz, "kategoriak": [{"cim": n, "osszeg": v} for n, v in kat.items()]}


def _elvek(mag: "Mag", nap: str) -> dict:
    return {"elvek": tetelek(mag, "elv")}


def _szemelyes(mag: "Mag", nap: str) -> dict:
    egyszer, m = _pipak(mag, "", "0"), date.fromisoformat(ma(mag))
    l = [{**t, "kesz": bool(egyszer.get((t["id"], ""))), "hatra": (date.fromisoformat(t["hatarido"]) - m).days if t["hatarido"] else None} for t in tetelek(mag, "ugy")]
    return {"ugyek": sorted(l, key=lambda t: (t["kesz"], t["hatarido"] or "9999", t["id"]))}


def lap(mag: "Mag", nev: str, nap: str = "") -> dict:
    """Egy lap teljes adata. A kukában lévő tételek 30 napig a saját lapjuk alján látszanak."""
    nap = _nap(nap) if nap else ma(mag)
    fajtak = [f for f, x in FAJTAK.items() if x.lap == nev and f != "nap"]
    d = {"ma": _ma, "teendok": _teendok, "naptar": _naptar, "bevasarlas": _bevasarlas, "rutin": _rutin, "edzes": _edzes, "jegyzet": _jegyzet, "penz": _penz, "elvek": _elvek, "szemelyes": _szemelyes}[nev](mag, nap)
    return {"nap": nap, "ma": ma(mag), **d, "kuka": TAR.kuka(mag, fajtak)}


# --- írás
_ment, _kidob = TAR.ment, TAR.kidob


@eszkoz("magan.uj", Kockazat.IR)
def _uj(mag, p) -> str:
    fajta = p.get("fajta")
    if fajta not in FAJTAK or fajta == "nap":
        raise EszkozHiba("Ismeretlen fajta.")
    f, szulo = FAJTAK[fajta], 0
    if f.szulo:
        szulo = _egy(mag, p.get("szulo") or 0)
        if szulo["fajta"] != f.szulo:
            raise EszkozHiba("Ez ide nem vehető fel.")
        szulo = szulo["id"]
    az = _ment(mag, fajta, p, szulo, _nap(p.get("nap") or ma(mag)) if f.napos else "")

    def vissza() -> str:
        _kidob(mag, az)
        return "Visszavontam, nem vettem fel."

    mag.visszavonhato(vissza)
    return str(az)


@eszkoz("magan.pipa", Kockazat.IR)
def _pipal(mag, p) -> str:
    """Bekapcsolja vagy kiveszi a pipát. A naphoz kötött tétel napra, a havi számla hónapra, a listatétel egyszer pipálható."""
    t = _egy(mag, p.get("id") or 0)
    f = FAJTAK[t["fajta"]]
    if not f.pipa:
        raise EszkozHiba("Ezt nem lehet kipipálni.")
    nap = "" if f.pipa == "egyszer" else _nap(p.get("nap") or ma(mag))
    if f.pipa == "havi":
        nap = nap[:7]
    ertek = _szam(0, 50)(p.get("ertek"))
    if ertek:
        mag.tar.ir("INSERT INTO pipa VALUES(?,?,?) ON CONFLICT(tetel,nap) DO UPDATE SET ertek=excluded.ertek", t["id"], nap, ertek)
    else:
        mag.tar.ir("DELETE FROM pipa WHERE tetel=? AND nap=?", t["id"], nap)
    return "Elmentve."


@eszkoz("magan.nap", Kockazat.IR)
def _nap_ment(mag, p) -> str:
    """A nap neve, közérzet, energia: naponta egy sor."""
    nap = _nap(p.get("nap") or ma(mag))
    with mag.tar.tranzakcio():
        s = tetelek(mag, "nap", tol=nap, ig=_eltol(nap, 1))
        az = s[0]["id"] if s else _ment(mag, "nap", {}, napja=nap)
        return TAR.modosit(mag, {**{k: p[k] for k in ("cim", "kozerzet", "energia") if k in p}, "id": az})


@eszkoz("magan.etrend", Kockazat.IR)
def _etrend(mag, p) -> str:
    """Az előző hét étkezéseit átmásolja oda, ahol ezen a héten még nincs semmi."""
    het = _het(_nap(p.get("nap") or ma(mag)))
    van = {(t["nap"], t["mikor"]) for t in tetelek(mag, "etel", tol=het[0], ig=_eltol(het[6], 1))}
    n = 0
    with mag.tar.tranzakcio():
        for t in tetelek(mag, "etel", tol=_eltol(het[0], -7), ig=het[0]):
            if (uj := _eltol(t["nap"], 7), t["mikor"])[0:2] not in van:
                _ment(mag, "etel", t, napja=uj)
                n += 1
    return f"{n} étkezést átmásoltam." if n else "Nem volt mit átmásolni."


@eszkoz("magan.edzescel", Kockazat.IR)
def _edzescel(mag, p) -> str:
    mag.tar.ertek_be("edzes_cel", _szam(1, 14, 3)(p.get("cel")))
    return "Elmentve."


def karbantart(mag: "Mag") -> None:
    with mag.tar.tranzakcio():
        TAR.karbantart(mag)
        mag.tar.ir("DELETE FROM pipa WHERE tetel NOT IN (SELECT id FROM magan)")


# --- mondatból: bevásárlólista, kiadás, jegyzet
@eszkoz("lista.bovit", Kockazat.IR)
def _lista_bovit(mag, p) -> str:
    szavak = [re.sub(r"^(?:az?|egy)\s+", "", x.strip(" .")) for x in re.split(r"[,;\n]|\s+(?:és|meg|valamint)\s+", p["szoveg"])]
    szavak = [x[0].upper() + x[1:] for x in szavak if x]
    if not szavak:
        raise EszkozHiba("Mit írjak a listára?")
    with mag.tar.tranzakcio():
        l = _listak(mag)
        szulo = l[0]["id"] if l else _ment(mag, "lista", {"cim": "Bevásárlás"})
        azok = [_ment(mag, "listatetel", {"cim": x}, szulo) for x in szavak[:30]]

    def vissza() -> str:
        for az in azok:
            _kidob(mag, az)
        return "Visszavontam, nem írtam fel a listára."

    mag.visszavonhato(vissza)
    return f"Felírtam a listára ({l[0]['cim'] if l else 'Bevásárlás'}): {', '.join(szavak[:30])}"


@eszkoz("lista.mutat", Kockazat.OLVAS)
def _lista_mutat(mag, p) -> str:
    l = _bevasarlas(mag, ma(mag))["listak"]
    nyitott = [t for t in l[0]["tetelek"] if not t["kesz"]] if l else []
    if not nyitott:
        return "A bevásárlólista üres. Így írhatsz rá: „bevásárlólista: tej, kenyér”"
    return f"{l[0]['cim']}, {len(nyitott)} tétel:\n" + "\n".join(t["cim"] + (f" ({t['mennyiseg']})" if t["mennyiseg"] else "") for t in nyitott)


_KATEGORIA_SZO = [("Autó", r"tankol|benzin|gazolaj|uzemanyag|parkol|auto|szerviz|matrica"), ("Élelmiszer", r"bolt|kaja|elelmiszer|bevasarl|pek|hus|tej|kenyer|piac"),
                  ("Rezsi és előfizetés", r"villany|gaz|viz|internet|telefon|elofizet|rezsi|biztosit"), ("Egészség", r"gyogyszer|orvos|patika|fogorvos|vitamin"),
                  ("Szórakozás", r"mozi|etterem|kave|konyv|jatek|koncert|utaz|ajandek"), ("Ruha", r"ruha|cipo|kabat|nadrag|polo"), ("Lakás", r"alberlet|lakber|butor|lakas|haztartas")]


@eszkoz("penz.kiadas", Kockazat.IR)
def _kiadas(mag, p) -> str:
    from .ertelmezo import hajt
    mire, h = p["szoveg"][:1].upper() + p["szoveg"][1:], hajt(p["szoveg"])
    kat = next((k for k, minta in _KATEGORIA_SZO if re.search(rf"(?<!\w)(?:{minta})", h)), "Egyéb")
    az = _ment(mag, "kiadas", {"cim": mire, "osszeg": p["osszeg"], "kategoria": kat}, napja=ma(mag))

    def vissza() -> str:
        _kidob(mag, az)
        return "Visszavontam a kiadást."

    mag.visszavonhato(vissza)
    d = _penz(mag, ma(mag))
    return f"Beírtam: {forint(int(p['osszeg']))}" + (f", {mire}" if mire else "") + f" ({kat}). Ebben a hónapban eddig {forint(d['kiadas'])} volt a kiadás."


@eszkoz("penz.mutat", Kockazat.OLVAS)
def _penz_mutat(mag, p) -> str:
    d = _penz(mag, ma(mag))
    if not (d["bevetel"] or d["kiadas"] or d["szamla"]):
        return "Erre a hónapra még nincs beírva pénzügyi tétel. A Magánközpont, Pénz résznél kezdheted, vagy így: „költöttem 5400 forintot tankolásra”."
    kat = "\n".join(f"{k['cim']}: {forint(k['osszeg'])}" for k in sorted(d["kategoriak"], key=lambda k: -k["osszeg"]) if k["osszeg"])
    return f"Ebben a hónapban\nBevétel: {forint(d['bevetel'])}\nHavi számlák: {forint(d['szamla'])}\nKiadás: {forint(d['kiadas'])}\nMarad: {forint(d['marad']) if d['marad'] >= 0 else 'mínusz ' + forint(-d['marad'])}" + (f"\n\nMire ment:\n{kat}" if kat else "")


@eszkoz("jegyzet.uj", Kockazat.IR)
def _jegyzet_uj(mag, p) -> str:
    szoveg = p["szoveg"][:1].upper() + p["szoveg"][1:]
    az = _ment(mag, "jegyzet", {"cim": szoveg.split("\n")[0][:60], "szoveg": szoveg})

    def vissza() -> str:
        _kidob(mag, az)
        return "Visszavontam a jegyzetet."

    mag.visszavonhato(vissza)
    return f"Feljegyeztem: {szoveg}"


# --- Friday ebből dolgozik (csak a gépen)
def szovegben(mag: "Mag") -> str:
    m = ma(mag)
    ki = [f"Most: {napnev(m)}, {datetime.fromtimestamp(mag.tar.ora()):%H:%M}"]
    for nap, cim in ((m, "MA"), (_eltol(m, 1), "HOLNAP")):
        d = _ma(mag, nap)
        sorok = [f"{'egész nap' if e['egesz_nap'] else datetime.fromtimestamp(e['kezd']).strftime('%H:%M')} {e['cim']}" for e in d["esemenyek"]]
        sorok += [f"{datetime.fromtimestamp(e['mikor']):%H:%M} emlékeztető: {e['szoveg']}" for e in d["emlekeztetok"] if not e["kesz"]]
        sorok += [f"{t['ora'] or 'bármikor'} {t['cim']}" + (" (kész)" if t["kesz"] else "") for t in d["napirend"]]
        sorok += [f"teendő{', fontos' if t['fontos'] >= 2 else ''}: {t['ora']} {t['szoveg']}" for t in d["teendok"] if not t["kesz"]]
        ki.append(f"{cim}:\n" + ("\n".join(sorok) or "nincs beírva semmi"))
    jon = [f"{date.fromtimestamp(e['kezd']).isoformat()} {e['cim']}" for e in _esemenyek(mag, _eltol(m, 2), _eltol(m, 8))]
    if jon:
        ki.append("A HÉT TÖBBI NAPJA:\n" + "\n".join(jon[:20]))
    t = _teendok(mag, m)
    nyitott = [x for x in [*t["attolt"], *t["napnelkul"]] if not x["kesz"]]
    if nyitott:
        ki.append("NYITOTT TEENDŐK NAP NÉLKÜL VAGY ELMARADVA:\n" + "\n".join(x["szoveg"] for x in nyitott[:20]))
    e = _edzes(mag, m)
    if e["edzesek"]:
        ki.append(f"EDZÉS EZEN A HÉTEN: {e['kesz']} kész, a cél {e['cel']}")
    etel = [f"{napnev(x['nap'])} {x['mikor'].lower()}: {x['cim']}" for x in _bevasarlas(mag, m)["etelek"]]
    if etel:
        ki.append("ÉTREND:\n" + "\n".join(etel))
    return "\n\n".join(ki)
