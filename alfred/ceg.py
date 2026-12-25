"""Céges központ: ügyfelek, ajánlatok, számlák nyilvántartása, szerződések, marketing.

Alfréd számlát nem állít ki és nem fizet: a számlázóprogramod és a bankod marad az, ami. Itt csak azt tartjuk nyilván, mi mikor esedékes.
Az itteni adat nem megy ki a gépről: modellhez csak a helyi agy kapja meg (szakertok.py, Zeus).
"""

from __future__ import annotations

import json
import math
import re
from datetime import date, timedelta
from typing import TYPE_CHECKING

from . import jelentes
from .ertelmezo import hajt
from .eszkozok import EszkozHiba, eszkoz
from .kapu import Kockazat
from .magan import ma
from .tetel import Fajta, Tetelek, egyik, forint, nap, nap_vagy_ures, szoveg, tizedes

if TYPE_CHECKING:
    from .mag import Mag

UGYFEL_TIPUS = ["Ügyfél", "Érdeklődő", "Beszállító", "Alvállalkozó", "Egyéb"]
AJANLAT_ALLAPOT = ["Kérés érkezett", "Elküldve", "Elfogadva", "Elutasítva", "Készül"]       # a felsorolás vége az alapérték
MARKETING_ALLAPOT = ["Készül", "Kész", "Közzétéve", "Ötlet"]
EGYSEG = ["db", "m2", "m3", "fm", "m", "kg", "óra", "nap", "km", "csomag", "készlet"]
AFA = [27, 18, 5, 0]
PENZNEM = ["EUR", "USD", "HUF"]
UTANA_NAP = 7                       # ennyi nap válasz nélkül: utána kell kérdezni


def _sorok(v):
    """Az ajánlat tételei. Az összegeket mindig a gép számolja, soha nem a modell."""
    v = v or []
    if not isinstance(v, list) or len(v) > 300 or any(not isinstance(x, dict) for x in v):
        raise EszkozHiba("Hibásak az ajánlat tételei.")
    ki = []
    for x in v:
        t = {"nev": szoveg(300)(x.get("nev")), "menny": tizedes(-1e6, 1e6, 3)(x.get("menny")), "egyseg": szoveg(12)(x.get("egyseg")), "ar": tizedes(-1e9, 1e9)(x.get("ar")),
             "afa": x.get("afa") if x.get("afa") in AFA else 27}
        if t["nev"] or t["ar"]:
            ki.append(t)
    return ki


FAJTAK: dict[str, Fajta] = {
    "ugyfel": Fajta("ügyfél", {"cim": szoveg(120), "tipus": egyik(UGYFEL_TIPUS), "kapcsolat": szoveg(80), "telefon": szoveg(40), "email": szoveg(120), "hely": szoveg(200), "adoszam": szoveg(20), "jegyzet": szoveg(5000, True)}, lap="ugyfelek"),
    "bejegyzes": Fajta("bejegyzés", {"cim": szoveg(1000, True)}, napos=True, szulo="ugyfel", lap="ugyfelek"),
    "ajanlat": Fajta("ajánlat", {"cim": szoveg(200), "szam": szoveg(30), "allapot": egyik(AJANLAT_ALLAPOT), "ervenyes": nap_vagy_ures, "kuldve": nap_vagy_ures, "sorok": _sorok, "bevezeto": szoveg(3000, True), "zaro": szoveg(3000, True)},
                     napos=True, lap="ajanlatok"),
    "szamla": Fajta("számla", {"cim": szoveg(120), "irany": egyik(["Kimenő", "Bejövő"]), "szam": szoveg(40), "adoszam": szoveg(20), "bankszamla": szoveg(40), "teljesites": nap_vagy_ures, "hatarido": nap_vagy_ures,
                               "netto": tizedes(-1e10, 1e10), "afa": tizedes(-1e10, 1e10), "brutto": tizedes(-1e10, 1e10), "penznem": egyik(PENZNEM), "fizetve": nap_vagy_ures, "fajl": szoveg(200), "jegyzet": szoveg(1000, True)},
                    kell=("cim", "brutto"), napos=True, lap="szamlak"),
    "szerzodes": Fajta("szerződés", {"cim": szoveg(200), "partner": szoveg(120), "hatarido": nap_vagy_ures, "jegyzet": szoveg(2000, True)}, lap="vallalkozas"),
    "marketing": Fajta("marketing", {"cim": szoveg(200), "csatorna": szoveg(60), "allapot": egyik(MARKETING_ALLAPOT), "mikor": nap_vagy_ures, "szoveg": szoveg(10000, True)}, lap="vallalkozas"),
}
TAR = Tetelek("ceg", FAJTAK, "a Céges központból")
LAPOK = ("ugyfelek", "ajanlatok", "szamlak", "vallalkozas")
CEG_MEZOK = {"nev": szoveg(120), "hely": szoveg(200), "adoszam": szoveg(20), "cegjegyzek": szoveg(30), "telefon": szoveg(40), "email": szoveg(120), "web": szoveg(120), "bankszamla": szoveg(40), "zaro": szoveg(3000, True)}


def cegem(mag: "Mag") -> dict:
    return {**{k: "" for k in CEG_MEZOK}, **(mag.tar.ertek("ceg_adat") or {})}


def _kerek(x: float) -> int:
    """Egész forint, a fél felfelé: a felület is így számol, és a számlázóprogramok is."""
    return math.floor(x + .5)


def osszesit(sorok: list[dict]) -> dict:
    """Nettó, áfa kulcsonként, bruttó. Az áfát kulcsonként, az összegre számoljuk, egész forintra kerekítve."""
    tetelek = [_kerek(x["menny"] * x["ar"]) for x in sorok]
    kulcs: dict[int, int] = {}
    for x, o in zip(sorok, tetelek):
        kulcs[x["afa"]] = kulcs.get(x["afa"], 0) + o
    afa = {k: _kerek(v * k / 100) for k, v in kulcs.items()}
    return {"tetelek": tetelek, "netto": sum(tetelek), "afak": [{"kulcs": k, "alap": kulcs[k], "afa": afa[k]} for k in sorted(kulcs, reverse=True)], "afa": sum(afa.values()), "brutto": sum(tetelek) + sum(afa.values())}


def penz(n, nem: str = "HUF") -> str:
    return forint(n) if nem == "HUF" else forint(n)[:-2] + {"EUR": "€", "USD": "$"}[nem]


def _osszegek(l: list[dict]) -> str:
    """Pénznemenként külön összeg, egymás mellett."""
    ki: dict[str, float] = {}
    for x in l:
        ki[x["penznem"]] = ki.get(x["penznem"], 0) + x["brutto"]
    return ", ".join(penz(round(v, 2), k) for k, v in sorted(ki.items(), key=lambda x: x[0] != "HUF")) or "0 Ft"


# --- lapok
def _ugyfelei(mag: "Mag") -> dict[int, dict]:
    return {u["id"]: u for u in TAR.lista(mag, "ugyfel")}


def _ajanlatok(mag: "Mag") -> list[dict]:
    m, u = ma(mag), _ugyfelei(mag)
    ki = []
    for a in TAR.lista(mag, "ajanlat"):
        var = (date.fromisoformat(m) - date.fromisoformat(a["kuldve"])).days if a["allapot"] == "Elküldve" and a["kuldve"] else 0
        ki.append({**a, "ugyfel": u.get(a["szulo"], {}).get("cim", ""), "osszeg": osszesit(a["sorok"])["brutto"], "var": var, "utana": var >= UTANA_NAP, "lejart": a["allapot"] == "Elküldve" and bool(a["ervenyes"]) and a["ervenyes"] < m})
    return sorted(ki, key=lambda a: (a["nap"], a["id"]), reverse=True)


def _szamlak(mag: "Mag") -> list[dict]:
    m = date.fromisoformat(ma(mag))
    ki = []
    for s in TAR.lista(mag, "szamla"):
        nap_ = (date.fromisoformat(s["hatarido"]) - m).days if s["hatarido"] else None
        ki.append({**s, "hatra": nap_, "lejart": not s["fizetve"] and nap_ is not None and nap_ < 0})
    return sorted(ki, key=lambda s: (s["hatarido"] or "9999", s["id"]))


def _ugyfelek_lap(mag: "Mag") -> dict:
    aj, sz, be = _ajanlatok(mag), _szamlak(mag), TAR.lista(mag, "bejegyzes")
    ki = []
    for u in _ugyfelei(mag).values():
        sajat = [b for b in be if b["szulo"] == u["id"]]
        nevek = _kulcs(u["cim"])
        ki.append({**u, "bejegyzesek": sorted(sajat, key=lambda b: (b["nap"], b["id"]), reverse=True), "ajanlatok": [{k: a[k] for k in ("id", "cim", "szam", "allapot", "osszeg", "nap")} for a in aj if a["szulo"] == u["id"]],
                   "szamlak": [{k: s[k] for k in ("id", "szam", "irany", "brutto", "penznem", "hatarido", "fizetve", "lejart")} for s in sz if s["szulo"] == u["id"] or _kulcs(s["cim"]) == nevek],
                   "utolso": max([b["nap"] for b in sajat] + [a["nap"] for a in aj if a["szulo"] == u["id"]], default="")})
    return {"ugyfelek": sorted(ki, key=lambda u: hajt(u["cim"])), "tipusok": UGYFEL_TIPUS}


def _ajanlatok_lap(mag: "Mag") -> dict:
    l, ev = _ajanlatok(mag), ma(mag)[:4]
    var = [a for a in l if a["allapot"] == "Elküldve"]
    idei = [a for a in l if a["nap"][:4] == ev and a["allapot"] in ("Elfogadva", "Elutasítva")]
    nyert = [a for a in idei if a["allapot"] == "Elfogadva"]
    return {"ajanlatok": l, "allapotok": ["Kérés érkezett", "Készül", "Elküldve", "Elfogadva", "Elutasítva"], "egysegek": EGYSEG, "afak": AFA, "ugyfelek": sorted((u["cim"] for u in _ugyfelei(mag).values()), key=hajt),
            "var": {"db": len(var), "osszeg": sum(a["osszeg"] for a in var), "utana": sum(a["utana"] for a in var)}, "nyert": {"db": len(nyert), "osszeg": sum(a["osszeg"] for a in nyert), "dontott": len(idei)},
            "alap": {"szam": _kov_szam(mag), "ervenyes": (date.fromisoformat(ma(mag)) + timedelta(days=30)).isoformat(), "zaro": cegem(mag)["zaro"]}, "sajat": bool(cegem(mag)["nev"])}


def _szamlak_lap(mag: "Mag") -> dict:
    l = _szamlak(mag)
    nyitott = lambda i: [s for s in l if s["irany"] == i and not s["fizetve"]]  # noqa: E731
    for s in l:
        s["irat"] = mag.iratok.nevbol(s["fajl"]) if s["fajl"] else 0
    ki, be = nyitott("Kimenő"), nyitott("Bejövő")
    kesz = sorted((s for s in l if s["fizetve"]), key=lambda s: s["fizetve"], reverse=True)
    return {"bejovo": be, "kimeno": ki, "fizetve": kesz[:60], "fizetve_db": len(kesz), "osszeg": {"bejovo": _osszegek(be), "kimeno": _osszegek(ki), "lejart": _osszegek([s for s in be if s["lejart"]]), "keses": _osszegek([s for s in ki if s["lejart"]])},
            "partnerek": sorted({s["cim"] for s in l} | {u["cim"] for u in _ugyfelei(mag).values()}, key=hajt), "sajat": bool(cegem(mag)["nev"])}


def _vallalkozas_lap(mag: "Mag") -> dict:
    m = date.fromisoformat(ma(mag))
    sz = [{**s, "hatra": (date.fromisoformat(s["hatarido"]) - m).days if s["hatarido"] else None} for s in TAR.lista(mag, "szerzodes")]
    return {"ceg": cegem(mag), "szerzodesek": sorted(sz, key=lambda s: (s["hatarido"] or "9999", s["id"])), "marketing": sorted(TAR.lista(mag, "marketing"), key=lambda t: (t["allapot"] == "Közzétéve", t["mikor"] or "9999", t["id"])),
            "allapotok": ["Ötlet", "Készül", "Kész", "Közzétéve"]}


def lap(mag: "Mag", nev: str) -> dict:
    d = {"ugyfelek": _ugyfelek_lap, "ajanlatok": _ajanlatok_lap, "szamlak": _szamlak_lap, "vallalkozas": _vallalkozas_lap}[nev](mag)
    return {"ma": ma(mag), **d, "kuka": TAR.kuka(mag, [f for f, x in FAJTAK.items() if x.lap == nev])}


# --- írás
def _kulcs(nev: str) -> str:
    """Két név egyezik-e: cégforma és írásjel nélkül."""
    return re.sub(r"\W", "", re.sub(r"(?<!\w)(?:kft|bt|zrt|nyrt|kkt|ev|e v)(?!\w)\.?", "", hajt(nev)))


def _ugyfele(mag: "Mag", nev: str, tipus: str = "Érdeklődő") -> int:
    nev = szoveg(120)(nev)
    if not nev:
        return 0
    return next((u["id"] for u in _ugyfelei(mag).values() if _kulcs(u["cim"]) == _kulcs(nev)), 0) or TAR.ment(mag, "ugyfel", {"cim": nev, "tipus": tipus})


def _kov_szam(mag: "Mag") -> str:
    ev = ma(mag)[:4]
    volt = [int(m[1]) for s in mag.tar.sorok("SELECT adat FROM ceg WHERE fajta='ajanlat'") if (m := re.fullmatch(rf"A-{ev}-(\d+)", json.loads(s["adat"]).get("szam", "")))]
    return f"A-{ev}-{max(volt, default=0) + 1:03d}"


def _vissza(mag: "Mag", az: int) -> None:
    def vissza() -> str:
        TAR.kidob(mag, az)
        return "Visszavontam, nem vettem fel."
    mag.visszavonhato(vissza)


@eszkoz("ceg.uj", Kockazat.IR)
def _uj(mag, p) -> str:
    fajta = p.get("fajta")
    if fajta not in FAJTAK:
        raise EszkozHiba("Ismeretlen fajta.")
    f, szulo, p = FAJTAK[fajta], 0, dict(p)
    with mag.tar.tranzakcio():
        if fajta == "bejegyzes":
            szulo = TAR.egy(mag, p.get("szulo") or 0)
            if szulo["fajta"] != "ugyfel":
                raise EszkozHiba("Ez ide nem vehető fel.")
            szulo = szulo["id"]
        elif fajta == "ajanlat":
            p["szam"] = p.get("szam") or _kov_szam(mag)
            if any(x["szam"] == p["szam"] for x in TAR.lista(mag, "ajanlat")):
                raise EszkozHiba(f"Már van ilyen számú ajánlat: {p['szam']}.")
            if p.get("allapot") == "Elküldve":
                p["kuldve"] = p.get("kuldve") or ma(mag)
            szulo = _ugyfele(mag, p.get("ugyfel") or "")
        elif fajta == "szamla":
            if p.get("szam") and any(_kulcs(s["cim"]) == _kulcs(str(p.get("cim", ""))) and s["szam"] == str(p["szam"]).strip() for s in TAR.lista(mag, "szamla")) and not p.get("megis"):
                raise EszkozHiba("Ez a számla már fel van véve: ugyanaz a partner és számlaszám.")
        az = TAR.ment(mag, fajta, p, szulo, nap(p.get("nap") or ma(mag)) if f.napos else "")
    _vissza(mag, az)
    return str(az)


@eszkoz("ceg.modosit", Kockazat.IR)
def _modosit(mag, p) -> str:
    t = TAR.egy(mag, p.get("id") or 0)
    with mag.tar.tranzakcio():
        if t["fajta"] == "ajanlat":
            if p.get("szam") and any(x["szam"] == p["szam"] and x["id"] != t["id"] for x in TAR.lista(mag, "ajanlat")):
                raise EszkozHiba(f"Már van ilyen számú ajánlat: {p['szam']}.")
            if p.get("allapot") == "Elküldve" and t["allapot"] != "Elküldve" and not p.get("kuldve"):
                p = {**p, "kuldve": ma(mag)}
            if "ugyfel" in p:
                mag.tar.ir("UPDATE ceg SET szulo=? WHERE id=?", _ugyfele(mag, p["ugyfel"]), t["id"])
        return TAR.modosit(mag, p)


@eszkoz("ceg.fizetve", Kockazat.IR)
def _fizetve(mag, p) -> str:
    """Csak a nyilvántartást írja: Alfréd pénzt nem mozgat."""
    t = TAR.egy(mag, p.get("id") or 0)
    if t["fajta"] != "szamla":
        raise EszkozHiba("Ez nem számla.")
    uj = "" if t["fizetve"] and not p.get("nap") else nap(p.get("nap") or ma(mag))
    TAR.modosit(mag, {"id": t["id"], "fizetve": uj})

    def vissza() -> str:
        TAR.modosit(mag, {"id": t["id"], "fizetve": t["fizetve"]})
        return f"Visszavontam: {t['cim']} {t['szam']}"

    mag.visszavonhato(vissza)
    return f"{'Kifizetve' if uj else 'Újra nyitott'}: {t['cim']} {t['szam']}".strip()


@eszkoz("ceg.masol", Kockazat.IR)
def _masol(mag, p) -> str:
    """Új ajánlat egy régiből: a tételek maradnak, a szám, a kelte és az állapot új."""
    t = TAR.egy(mag, p.get("id") or 0)
    if t["fajta"] != "ajanlat":
        raise EszkozHiba("Ezt nem lehet lemásolni.")
    az = TAR.ment(mag, "ajanlat", {**t, "szam": _kov_szam(mag), "allapot": "Készül", "kuldve": "", "ervenyes": (date.fromisoformat(ma(mag)) + timedelta(days=30)).isoformat()}, t["szulo"], ma(mag))
    _vissza(mag, az)
    return str(az)


@eszkoz("ceg.adatok", Kockazat.IR)
def _adatok(mag, p) -> str:
    mag.tar.ertek_be("ceg_adat", {k: f(p.get(k)) for k, f in CEG_MEZOK.items()})
    return "Elmentve."


def fajl(mag: "Mag", az: int) -> tuple[str, bytes]:
    """Az ajánlat Wordben, a cég fejlécével."""
    a = TAR.egy(mag, az)
    if a["fajta"] != "ajanlat":
        raise EszkozHiba("Ehhez nincs letölthető fájl.")
    c, u, o = cegem(mag), _ugyfelei(mag).get(a["szulo"], {}), osszesit(a["sorok"])
    datum = lambda n: n.replace("-", ". ") + "." if n else ""  # noqa: E731
    menny = lambda n: f"{n:,}".replace(",", " ").replace(".", ",")  # noqa: E731
    reszek: list = []
    felek = [("Ajánlatadó", [c["nev"], c["hely"], c["adoszam"] and f"Adószám: {c['adoszam']}", c["telefon"], c["email"], c["web"]]),
             ("Megrendelő", [u.get("cim", ""), u.get("kapcsolat", ""), u.get("hely", ""), u.get("adoszam", "") and f"Adószám: {u['adoszam']}", u.get("telefon", ""), u.get("email", "")])]
    if any(filter(None, felek[0][1] + felek[1][1])):
        reszek.append(("", jelentes.Tabla([[n for n, _ in felek], ["\n".join(filter(None, s)) for _, s in felek]], (50, 50), keret=False)))
    reszek.append(("", f"Ajánlat száma: {a['szam']}\nKelte: {datum(a['nap'])}" + (f"\nÉrvényes: {datum(a['ervenyes'])}" if a["ervenyes"] else "")))
    if a["bevezeto"]:
        reszek.append(("", a["bevezeto"]))
    if a["sorok"]:
        sorok = [["Megnevezés", "Mennyiség", "Egységár", "Áfa", "Nettó"]] + [[x["nev"], f"{menny(x['menny'])} {x['egyseg']}".strip(), forint(x["ar"]), f"{x['afa']}%", forint(n)] for x, n in zip(a["sorok"], o["tetelek"])]
        reszek.append(("Tételek", jelentes.Tabla(sorok, (42, 15, 17, 8, 18), jobbra=(1, 2, 3, 4))))
        zaro = [["Nettó összesen", forint(o["netto"])]] + [[f"Áfa {x['kulcs']}%", forint(x["afa"])] for x in o["afak"] if x["kulcs"]] + [["Fizetendő", forint(o["brutto"])]]
        reszek.append(("", jelentes.Tabla(zaro, (70, 30), jobbra=(1,), fejlec=False, kiemelt=len(zaro) - 1)))
    if a["zaro"]:
        reszek.append(("Feltételek", a["zaro"]))
    nev = re.sub(r"[^\w .()-]", " ", f"{a['szam']} {u.get('cim', '')} {a['cim']}")
    return " ".join(nev.split())[:90].strip() + ".docx", jelentes.docx(a["cim"], "Árajánlat", reszek)


# --- mondatból
@eszkoz("ceg.ugyfel", Kockazat.IR)
def _ugyfel(mag, p) -> str:
    """„új ügyfél: Kovács Péter, 06 30 123 4567, kovacs@pelda.hu”: a telefon és az e-mail a helyére kerül."""
    s = p["szoveg"]
    email = re.search(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", s)
    s = s.replace(email[0], "") if email else s
    tel = re.search(r"(?:\+|00)?\d(?:[ /()-]{0,2}\d){7,12}", s)
    s = s.replace(tel[0], "") if tel else s
    reszek = [x.strip(" ,;.") for x in re.split(r"[,;]", s) if x.strip(" ,;.")]
    if not reszek:
        raise EszkozHiba("Hogy hívják? Például így: „új ügyfél: Kovács Péter, 06 30 123 4567”")
    if any(_kulcs(u["cim"]) == _kulcs(reszek[0]) for u in _ugyfelei(mag).values()):
        raise EszkozHiba(f"Már van ilyen ügyfeled: {reszek[0]}.")
    az = TAR.ment(mag, "ugyfel", {"cim": reszek[0], "tipus": "Érdeklődő", "telefon": tel[0].strip() if tel else "", "email": email[0] if email else "", "jegyzet": ", ".join(reszek[1:])})
    _vissza(mag, az)
    return f"Felvettem az ügyfelek közé: {reszek[0]}" + "".join(f", {x[0].strip()}" for x in (tel, email) if x)


def _hatarido(s: dict) -> str:
    n = s["hatra"]
    return "nincs határideje" if n is None else "ma esedékes" if n == 0 else f"{-n} napja lejárt" if n < 0 else "holnap esedékes" if n == 1 else f"{n} nap múlva"


@eszkoz("ceg.szamlak", Kockazat.OLVAS)
def _szamlaim(mag, p) -> str:
    d = _szamlak_lap(mag)
    if not d["bejovo"] and not d["kimeno"]:
        return "Nincs nyitott számla. Újat a Céges központ, Számlák résznél vehetsz fel, fotóról vagy PDF-ből is."
    r = []
    for cim, l, o in (("Kifizetendő", d["bejovo"], d["osszeg"]["bejovo"]), ("Rád vár, hogy kifizessék", d["kimeno"], d["osszeg"]["kimeno"])):
        if l:
            r.append(f"{cim}, {len(l)} számla, {o}:\n" + "\n".join(f"{s['cim']}: {penz(s['brutto'], s['penznem'])}, {_hatarido(s)}" for s in l[:12]))
    return "\n\n".join(r)


@eszkoz("ceg.ajanlatok", Kockazat.OLVAS)
def _ajanlataim(mag, p) -> str:
    l = _ajanlatok(mag)
    var, dolgod = [a for a in l if a["allapot"] == "Elküldve"], [a for a in l if a["allapot"] in ("Kérés érkezett", "Készül")]
    if not var and not dolgod:
        return "Nincs nyitott ajánlatod. Újat a Céges központ, Ajánlatok résznél készíthetsz."
    r = []
    if var:
        r.append(f"Válaszra vár, {len(var)} ajánlat, {forint(sum(a['osszeg'] for a in var))}:\n" + "\n".join(f"{a['ugyfel'] or 'ügyfél nélkül'}: {a['cim']}, {forint(a['osszeg'])}, {a['var']} napja" + (", ideje rákérdezni" if a["utana"] else "") for a in sorted(var, key=lambda a: -a["var"])[:12]))
    if dolgod:
        r.append(f"Még el kell készíteni, {len(dolgod)}:\n" + "\n".join(f"{a['ugyfel'] or 'ügyfél nélkül'}: {a['cim']}" for a in dolgod[:12]))
    return "\n\n".join(r)


# --- reggeli lap, kezdőlap, Zeus
def allas(mag: "Mag") -> dict:
    """A kezdőlap számai."""
    be = [s for s in _szamlak(mag) if s["irany"] == "Bejövő" and not s["fizetve"]]
    aj = _ajanlatok(mag)
    return {"lejart": sum(s["lejart"] for s in be), "heten": sum(s["hatra"] is not None and 0 <= s["hatra"] <= 7 for s in be), "utana": sum(a["utana"] for a in aj), "keres": sum(a["allapot"] == "Kérés érkezett" for a in aj)}


def reggeli(mag: "Mag") -> list[str]:
    ki = [f"számla: {s['cim']}, {penz(s['brutto'], s['penznem'])}, {_hatarido(s)}" for s in _szamlak(mag) if s["irany"] == "Bejövő" and not s["fizetve"] and s["hatra"] is not None and s["hatra"] <= 3]
    ki += [f"késik a fizetés: {s['cim']}, {penz(s['brutto'], s['penznem'])}, {_hatarido(s)}" for s in _szamlak(mag) if s["irany"] == "Kimenő" and s["lejart"]]
    ki += [f"rákérdezni: {a['ugyfel'] or a['cim']}, {a['szam']}, {a['var']} napja vár" for a in _ajanlatok(mag) if a["utana"]]
    ki += [f"szerződés: {s['cim']}, {_hatarido(s)}" for s in _vallalkozas_lap(mag)["szerzodesek"] if s["hatra"] is not None and 0 <= s["hatra"] <= 14]
    return ki[:12]


_SAJAT = re.compile(r"(?<!\w)(?:szamlaim|szamlak|szamlat|kifizet|befizet|tartoz|kintlev|lejart|esedekes|ajanlataim|ajanlatok|ugyfeleim|ugyfelek|beszallitoim|szerzodeseim|kinek (?:kell|van|tartoz)|ki tartozik|varok valasz)")


def szovegben(mag: "Mag", kerdes: str) -> str:
    """Zeus ebből dolgozik, csak a gépen. Üres, ha a kérdés nem a cég saját adatairól szól."""
    h, ugyf, aj, sz, ki = hajt(kerdes), _ugyfelei(mag), _ajanlatok(mag), _szamlak(mag), []

    def szoba_jon(nev: str) -> bool:
        szavak = [w for w in re.findall(r"\w{4,}", hajt(nev))][:2]
        return any(re.search(rf"(?<!\w){re.escape(w[:max(4, len(w) - 1)])}", h) for w in szavak)

    nevek = [u for u in ugyf.values() if szoba_jon(u["cim"])]
    kulcsok = {_kulcs(u["cim"]) for u in nevek} | {_kulcs(s["cim"]) for s in sz if szoba_jon(s["cim"])}  # a számlán szereplő partner akkor is, ha nincs az ügyfelek között
    if not kulcsok and not _SAJAT.search(h):
        return ""
    for u in nevek[:3]:
        ki.append(f"ÜGYFÉL: {u['cim']} ({u['tipus']})" + "".join(f", {u[k]}" for k in ("kapcsolat", "telefon", "email", "hely") if u[k]) + (f"\nJegyzet: {u['jegyzet'][:800]}" if u["jegyzet"] else ""))
        ki += [f"{b['nap']}: {b['cim']}" for b in TAR.lista(mag, "bejegyzes") if b["szulo"] == u["id"]][-8:]
    szur = lambda l, mezo: [x for x in l if not kulcsok or _kulcs(x[mezo]) in kulcsok]  # noqa: E731
    if s := [f"{s['irany'].lower()} számla, {s['cim']}, {s['szam']}: {penz(s['brutto'], s['penznem'])}, {'kifizetve ' + s['fizetve'] if s['fizetve'] else _hatarido(s)}" for s in szur(sz, "cim") if kulcsok or not s["fizetve"]]:
        d = _szamlak_lap(mag)["osszeg"]
        ki.append("SZÁMLÁK:\n" + "\n".join(s[:25]) + ("" if kulcsok else f"\nÖsszesen kifizetendő: {d['bejovo']}, ebből lejárt: {d['lejart']}. Nekünk tartoznak: {d['kimeno']}, ebből lejárt: {d['keses']}."))
    if a := [f"{a['szam']}, {a['ugyfel']}, {a['cim']}: {forint(a['osszeg'])}, {a['allapot'].lower()}" + (f", {a['var']} napja vár" if a["var"] else "") for a in szur(aj, "ugyfel")]:
        ki.append("AJÁNLATOK:\n" + "\n".join(a[:25]))
    if not kulcsok and (u := [f"{x['cim']} ({x['tipus']})" for x in ugyf.values()]) and re.search(r"ugyfel|beszallit", h):
        ki.append(f"ÜGYFELEK, {len(u)}:\n" + "\n".join(u[:40]))
    return "\n\n".join(ki)
