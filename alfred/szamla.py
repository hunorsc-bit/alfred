"""Számla adatai egy irat szövegéből, szabályokkal, modell nélkül. Minden mező mellett ott van, biztos-e, és ha nem, miért nem.

Biztos az, amit a számla maga is megerősít: az adószámot az ellenőrző számjegye, az összeget az, hogy a nettó és az áfa kiadja a bruttót.
Képről olvasott számlaszám, partner és dátum soha nem biztos, mert ott nincs mivel ellenőrizni.
"""

from __future__ import annotations

import re
from datetime import date
from itertools import islice

from .ertelmezo import hajt

_CEG = re.compile(r"(?<!\w)(?:kft|bt|zrt|nyrt|rt|kkt|e\.?\s?v|ev|egyeni vallalkozo|gmbh|ltd|s\.?r\.?o|s\.?r\.?l|kg|ag)(?!\w)\.?")
_OSSZEG = r"-?\d{1,3}(?:[ .\u00a0\u202f]\d{3})+(?:,\d{1,2})?|-?\d{1,3}(?:,\d{3})+(?:\.\d{1,2})|-?\d+(?:[.,]\d{1,2})?"
_PENZ = re.compile(rf"(?<![\w.,/-])({_OSSZEG})(?:\s*,-)?\s*(?:Ft|HUF|forint|EUR|€|USD|\$)?(?![\w/%]|[.,-]\d)", re.I)
_HO = "januar februar marcius aprilis majus junius julius augusztus szeptember oktober november december".split()
_DATUM = re.compile(r"(?<!\d)(?:(20\d{2})\s?[.\-/ ]\s?(\d{1,2})\s?[.\-/ ]\s?(\d{1,2})(?!\d)|(20\d{2})\.?\s+([a-z]{3,10})\.?\s+(\d{1,2})(?!\d)|(\d{1,2})[.\-/]\s?(\d{1,2})[.\-/]\s?(20\d{2})(?!\d))")
_ADO = re.compile(r"(?<!\d)(\d{8})\s?-\s?(\d)\s?-\s?(\d{2})(?!\d)")
_BANK = re.compile(r"(?<!\d)(\d{8})\s?-\s?(\d{8})(?:\s?-\s?(\d{8}))?(?!\d)")

SZAM = [r"szamla\s?sorszama?", r"szamlaszam(?!l)", r"szamla\s?szama?", r"szamla\s?azonosito(?:ja)?", r"bizonylat\s?szama?", r"bizonylatszam", r"szla\.?\s?szam", r"invoice (?:no|number|#)\.?", r"sorszama?", r"szamla"]
KELT = [r"(?:szamla\s?)?kelte", r"kiallitas(?:anak)?\s?(?:datuma|kelte|napja)", r"szamla\s?datuma", r"kiallitva", r"invoice date", r"kelt"]
TELJ = [r"teljesites(?:enek)?\s?(?:datuma|ideje|idopontja|napja|kelte)?"]
HATAR = [r"fizetesi\s?hatarido", r"fizetes\s?hatarideje", r"befizetesi\s?hatarido", r"esedekesseg(?:e|i datum)?", r"fizetendo\s?eddig", r"due date", r"hatarido"]
BRUTTO = [r"osszesen\s?brutto", r"fizetendo\s?(?:brutto\s?)?(?:vegosszeg|osszeg|osszesen)?", r"brutto\s?(?:vegosszeg|osszesen|osszeg|ertek)", r"osszesen\s?fizetendo", r"vegosszeg", r"szamla\s?osszege", r"mindosszesen", r"total due", r"brutto"]
NETTO = [r"osszesen\s?netto", r"netto\s?(?:osszesen|vegosszeg|osszeg|ertek)", r"adoalap(?:\s?osszesen)?", r"subtotal", r"netto"]
AFA = [r"osszesen\s?afa", r"(?:altalanos\s?forgalmi\s?ado|afa)\s?(?:osszesen|osszege?|ertek)", r"afa\s?\(?\s?\d{1,2}\s?%\)?", r"(?<!\d)\d{1,2}\s?%(?:-?os)?\s?afa", r"afa"]


def ado_jo(torzs: str) -> bool:
    """A magyar adószám nyolcadik jegye a többiből számolható."""
    return len(torzs) == 8 and torzs.isdigit() and (10 - sum(int(a) * b for a, b in zip(torzs, (9, 7, 3, 1, 9, 7, 3))) % 10) % 10 == int(torzs[7])


def _adoszam_jo(t: str) -> bool:
    """A teljes szám: ellenőrző számjegy, létező áfakód és megyekód."""
    return ado_jo(t[:8]) and t[9] in "12345" and (2 <= int(t[11:]) <= 44 and t[11:] != "21" or t[11:] == "51")


def bank_jo(szam: str) -> bool:
    s = re.sub(r"\D", "", szam)
    s = s.ljust(24, "0")
    jo = lambda t: sum(int(c) * (9, 7, 3, 1)[i % 4] for i, c in enumerate(t)) % 10 == 0  # noqa: E731
    return len(s) == 24 and jo(s[:8]) and (jo(s[8:24]) or jo(s[8:16]) and jo(s[16:]))


def osszeg(s: str) -> float:
    s = re.sub(r"[ \u00a0\u202f]", "", s)
    if re.fullmatch(r"-?\d{1,3}(?:,\d{3})+\.\d{1,2}", s):
        s = s.replace(",", "")
    elif re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?", s):
        s = s.replace(".", "").replace(",", ".")
    v = round(float(s.replace(",", ".")), 2)
    return int(v) if v == int(v) else v


def datum(m: re.Match) -> str:
    g = m.groups()
    try:
        if g[0]:
            return date(int(g[0]), int(g[1]), int(g[2])).isoformat()
        if g[3]:
            ho = next((i for i, h in enumerate(_HO, 1) if h.startswith(g[4][:3]) and (len(g[4]) < 4 or h.startswith(g[4][:4]))), 0)
            return date(int(g[3]), ho, int(g[5])).isoformat()
        return date(int(g[8]), int(g[7]), int(g[6])).isoformat()
    except ValueError:
        return ""


class _Lap:
    def __init__(self, szoveg: str):
        self.ered = [[x.strip() for x in re.split(r"\s{3,}|\t|\|", s) if x.strip()] for s in szoveg.split("\n") if s.strip()]
        self.sorok = [[hajt(x) for x in s] for s in self.ered]

    def keres(self, *p) -> tuple:
        return next(self.jeloltek(*p), (None, False))

    def jeloltek(self, cimkek: list[str], minta: re.Pattern, ertek, gyenge: int = 1):
        """(érték, erős-e a címke) párok, a legjobbal kezdve. Az érték a címke után, mellette vagy alatta áll."""
        for n, c in enumerate(cimkek):
            cim = re.compile(rf"(?<!\w){c}(?!\w)(?:\s?/\s?[a-z][a-z .]{{2,28}})?")  # kétnyelvű számlán: „Számla kelte / Date of issue”
            for i, sor in enumerate(self.sorok):
                for j, resz in enumerate(sor):
                    if not (m := cim.search(resz)):
                        continue
                    utan = resz[m.end():]
                    for v in minta.finditer(utan):
                        # A címke és az érték között csak írásjel vagy pénznem lehet, más szó nem.
                        if re.fullmatch(r"[\s:.\-–()=]*(?:(?:[a-z]{3,20}|\d{1,3} (?:banki |munka)?nap), )?(?:\(?\s?(?:ft|huf|eur|afa|\d{1,2} ?%)\s?\)?[\s:.\-]*)*", utan[:v.start()]) and (e := ertek(v)) not in ("", None):
                            yield e, n < len(cimkek) - gyenge
                        break
                    if len(re.sub(r"[\W\d_]", "", utan)) > 8:
                        continue  # nem címke volt, hanem mondat része
                    for k in range(j + 1, len(sor)):
                        if (v := minta.search(sor[k])) and v.end() - v.start() >= len(sor[k]) * .5:
                            if (e := ertek(v)) not in ("", None):
                                yield e, n < len(cimkek) - gyenge
                                break
                        if re.search(r"[a-z]{4}", sor[k]):
                            break
                    ures = [k for k, x in enumerate(sor) if not minta.search(x)]
                    for al in self.sorok[i + 1:i + 3]:
                        if len(al) == len(sor) > 1 and (v := minta.search(al[j])) and v.end() - v.start() >= len(al[j]) * .5 and (e := ertek(v)) not in ("", None):
                            yield e, n < len(cimkek) - gyenge
                            break
                        t = [v for x in al if (v := minta.search(x)) and v.end() - v.start() >= len(x) * .5]
                        if not t:
                            continue
                        v = t[j] if len(t) == len(sor) else t[ures.index(j)] if j in ures and len(t) == len(ures) else t[0] if len(sor) == 1 else None
                        if v and (e := ertek(v)) not in ("", None):
                            yield e, len(t) == len(sor) and n < len(cimkek) - gyenge
                        break


def _harmasok(lap: _Lap) -> list[tuple]:
    """Sorok, ahol nettó + áfa = bruttó: egy áfakulcs sora, vagy a több kulcsot összesítő sor. A negyedik érték: összesítő-e."""
    ki = []
    for sor in lap.sorok:
        s = "   ".join(sor)
        sz = [osszeg(m[1]) for m in _PENZ.finditer(s)]
        for a, b, c in zip(sz, sz[1:], sz[2:]):
            jo = any(abs(b / a - k) < .006 for k in (.27, .18, .05)) or re.search(r"osszesen|vegosszeg|total", s) and .04 < b / a < .275 if a > 100 and b > 0 else False
            if jo and abs(a + b - c) <= 1.01:
                ki.append((a, b, c, bool(re.search(r"osszesen|vegosszeg|total", s))))
    return ki


def _nev(s: str) -> str:
    """A cégforma utáni részt (cím, adószám) levágja."""
    s = re.sub(r"^(?:n[eé]v|c[eé]gn[eé]v)\s*:?\s*", "", s, flags=re.I)
    m = _CEG.search(hajt(s))
    return s[:m.end()].strip() if m else s


def _nevek(lap: _Lap, sajat: str) -> tuple[str, bool]:
    """A kibocsátó neve: az Eladó rész alatti cégnév, különben az első cégnév, ami nem a tiéd."""
    sajat = re.sub(r"\W", "", hajt(sajat))
    jo = lambda s: 3 < len(s) < 90 and (not sajat or sajat[:12] not in re.sub(r"\W", "", hajt(s)))  # noqa: E731
    cim = re.compile(r"^(?:elado|szallito|supplier|seller|vendor|(?:szamla)?kibocsato|szamla kiallitoja|szolgaltato)(?!\w)(?: ?/ ?[a-z]{4,10})?(?: (?:neve|adatai))?\s*:?\s*")
    for i, sor in enumerate(lap.sorok):
        for j, resz in enumerate(sor):
            if not (m := cim.match(resz)):
                continue
            marad = lap.ered[i][j][m.end():].strip(" :")
            if marad and not cim.match(hajt(marad)) and jo(marad):
                return _nev(marad), bool(_CEG.search(hajt(marad)))
            for k in range(i + 1, min(i + 4, len(lap.sorok))):
                al = lap.ered[k]
                x = al[j] if j < len(al) and len(al) == len(sor) else al[0]
                x = _nev(x)
                if jo(x) and not re.match(r"(?:vevo|adoszam|cim)\b", hajt(x)):
                    return x, bool(_CEG.search(hajt(x)))
    mas = [_nev(re.sub(r"^[^:]{0,20}:\s*", "", x)) for sor in lap.ered[:40] for x in sor if _CEG.search(hajt(x)) and jo(x) and not re.match(r"(?:vevo|megrendelo)\b", hajt(x))]
    return (mas[0], bool(sajat) and len(set(mas)) == 1) if mas else ("", False)


def olvas(szoveg: str, kep: bool = False, sajat_nev: str = "", sajat_ado: str = "", ma: str = "") -> dict:
    """{"mezok": {...}, "bizonytalan": {mező: miért}, "gondok": [...]}; a pénznem HUF, EUR vagy USD."""
    lap, h = _Lap(szoveg), hajt(szoveg)
    bizt: dict[str, str] = {}
    m: dict = {}

    # számlaszám
    szam, eros = lap.keres(SZAM, re.compile(r"[a-z0-9][a-z0-9/\-_.]{1,28}[a-z0-9]"), lambda v: v[0] if re.search(r"\d", v[0]) and not _DATUM.fullmatch(v[0]) and not _BANK.fullmatch(v[0]) else "", 1)
    if szam:  # az eredeti betűkkel
        hol = h.find(szam)
        szam = szoveg[hol:hol + len(szam)] if hol >= 0 else szam
    m["szam"] = szam or ""
    if not szam:
        bizt["szam"] = "nem találtam"
    elif not eros or kep:
        bizt["szam"] = "képről olvastam, vesd össze" if kep else "a címkéje nem egyértelmű"

    # partner és adószám
    nev, eros = _nevek(lap, sajat_nev)
    m["partner"] = nev
    if not nev or not eros or kep:
        bizt["partner"] = "nem találtam" if not nev else "képről olvastam, vesd össze" if kep else "nem egyértelmű, ki állította ki"
    sajat8 = re.sub(r"\D", "", sajat_ado)[:8]
    mind = list(dict.fromkeys((a, "-".join(x)) for x in _ADO.findall(szoveg) for a in [x[0]] if a != sajat8))
    jok = [t for _, t in mind if _adoszam_jo(t)]
    jok = [t for t in jok if t[9] != "5"] or jok  # az ötös áfakód a csoport közös száma
    m["adoszam"] = jok[0] if jok else mind[0][1] if mind else ""
    if mind and not jok:
        bizt["adoszam"] = "az ellenőrző számjegye nem stimmel" if not ado_jo(m["adoszam"][:8]) else "a végén lévő kód nem létezik"
    elif jok and jok[0][9] == "5":
        bizt["adoszam"] = "ez csoportos adószám, lehet mellette saját is"
    elif len({a[:8] for a in jok}) > 1:
        bizt["adoszam"] = "több adószám is van rajta"
    elif not mind:
        bizt["adoszam"] = "nem találtam"
    bank = ["-".join(filter(None, x)) for x in _BANK.findall(szoveg)]
    jobank = [b for b in bank if bank_jo(b)]
    m["bankszamla"] = (jobank or bank or [""])[0]
    if bank and not jobank:
        bizt["bankszamla"] = "az ellenőrző számjegye nem stimmel"

    # dátumok
    for kulcs, cimkek, gy in (("kelt", KELT, 0), ("teljesites", TELJ, 0), ("hatarido", HATAR, 1)):
        d, eros = lap.keres(cimkek, _DATUM, datum, gy)
        m[kulcs] = d or ""
        if not d:
            bizt[kulcs] = "nem találtam"
        elif not eros:
            bizt[kulcs] = "a helyéből következtettem"
    if m["kelt"] and m["hatarido"]:
        nap = (date.fromisoformat(m["hatarido"]) - date.fromisoformat(m["kelt"])).days
        if not 0 <= nap <= 120:
            bizt["hatarido"] = bizt["kelt"] = "a határidő és a kelte nem illik össze"
    if m["kelt"] and ma and m["kelt"] > ma:
        bizt["kelt"] = "jövőbeli dátum"
    if kep:
        for k in ("kelt", "teljesites", "hatarido"):
            if m[k] and k not in bizt:
                bizt[k] = "képről olvastam, vesd össze"

    # összegek
    penz = lambda v: osszeg(v[1]) if not (v[1].isdigit() and len(v[1]) < 3 and "%" in v.string[v.end():v.end() + 2]) else None  # noqa: E731
    jel = [list(dict.fromkeys(islice(lap.jeloltek(c, _PENZ, penz), 12))) for c in (BRUTTO, NETTO, AFA)]
    (br, be), (ne, nee), (af, ae) = (j[0] if j else (None, False) for j in jel)
    m["penznem"] = "EUR" if re.search(r"(?<!\w)eur(?!o?\w)|€|(?<!\w)euro", h) and not re.search(r"\d\s?ft(?!\w)|(?<!\w)huf(?!\w)", h) else "USD" if re.search(r"(?<!\w)usd(?!\w)|\$", h) and not re.search(r"\d\s?ft(?!\w)|(?<!\w)huf(?!\w)", h) else "HUF"
    harmasok, tures = _harmasok(lap), 1 if m["penznem"] == "HUF" else .02
    mentes = bool(re.search(r"(?<!\w)(?:aam|tam)(?!\w)|alanyi(?:\s+ado)?mentes|alanyi mentes|adomentes|forditott\s+ado|afa\s?hatalyan kivuli|kulonbozeti", h))
    # Ha több jelölt is van, az a hármas a jó, amelyik kijön: nettó + áfa = bruttó.
    jok_ = [(n, f, b, e) for b, e in jel[0] for n, _ in jel[1] for f, _ in jel[2] if b > 0 and f >= 0 and abs(n + f - b) <= tures and (f or mentes)]
    jok_ += harmasok
    if be and any(abs(x[2] - br) <= tures for x in jok_):  # a „fizetendő” dönt: végszámlán a teljes díj sora nagyobb
        jok_ = [x for x in jok_ if abs(x[2] - br) <= tures]
    jo = max(jok_, key=lambda x: x[2], default=None)
    if jo and be and br > jo[2] + tures:
        jo = None  # a fizetendő több, mint amit az összesítő sorok kiadnak: nem tippelünk
    egyezik, ossz = jo is not None, bool(jo and jo[3])
    cimkes = be and jo is not None and abs(br - jo[2]) <= tures
    if jo:
        ne, af, br = jo[:3]
    if not egyezik and br and ne and af is None and br >= ne and (mentes or abs(br - ne * 1.27) <= max(tures, br * .0001)):
        af, egyezik = round(br - ne, 2), True
    if not egyezik and br and af is not None and ne is None and any(abs((br - af) * k - af) <= max(tures, br * .0005) for k in (.27, .18, .05)):
        ne, egyezik = round(br - af, 2), True
    if br and mentes and not af and (ne is None or abs(ne - br) <= tures):
        ne, af, egyezik = br, 0, True
    m |= {"netto": ne or 0, "afa": af or 0, "brutto": br or 0}
    gondok = []
    latszik = sum(osszeg(x[1]) == br for x in _PENZ.finditer(h)) if br else 0
    if br and egyezik and (kep or not be) and latszik < 2 and not (ossz or cimkes and af):  # egyetlen sorból jött, és más nem erősíti meg
        bizt["brutto"] = "képről olvastam, vesd össze" if kep else "csak egy helyen találtam, lehet, hogy nem ez a végösszeg"
        bizt |= {"netto": bizt["brutto"], **({"afa": bizt["brutto"]} if af else {})}
    if not br:
        bizt |= {k: "az összegek nem ellenőrizhetők egymásból" if m[k] else "nem találtam" for k in ("netto", "afa", "brutto")}
    elif not egyezik:
        if ne is not None and af is not None:
            gondok.append("A nettó és az áfa összege nem adja ki a bruttót.")
        for k, v, e in (("netto", ne, nee), ("afa", af, ae), ("brutto", br, be)):
            if v is None:
                bizt[k] = "nem találtam"
            elif k != "brutto" or kep or not e or gondok:
                bizt[k] = "az összegek nem ellenőrizhetők egymásból"
    if kep and not br and len(re.findall(r"\w{3,}", szoveg)) < 25:
        gondok.append("A képből kevés szöveget tudtam kiolvasni. Próbáld világosabb, egyenes fotóval.")
    if not re.search(r"szamla|invoice|rechnung|nyugta", h):
        gondok.append("Ez nem biztos, hogy számla.")
    if re.search(r"dijbekero|proforma|elolegbekero", h):
        gondok.append("Ez díjbekérőnek látszik, nem számlának.")
    for k in ("netto", "afa", "brutto"):
        if isinstance(m[k], float) and m[k] == int(m[k]):
            m[k] = int(m[k])
    return {"mezok": m, "bizonytalan": bizt, "gondok": gondok, "kimeno": bool(sajat8 and (elso := _ADO.search(szoveg)) and elso[1] == sajat8 and re.search(r"elado|szallito|kibocsato", h[:max(400, elso.start())]))}
