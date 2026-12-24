"""Magyar értelmező: mondatból művelet, modell nélkül. Ékezet nélkül írt mondatot is ért.

Minden parancs egy sor a SZABALYOK táblában. Ha egyik sem illik rá, a mondat az agyhoz kerül.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_HAJT = str.maketrans("áéíóöőúüűÁÉÍÓÖŐÚÜŰ", "aeiooouuuaeiooouuu")


def hajt(szoveg: str) -> str:
    """Kisbetűs, ékezet nélküli alak. A hossza megegyezik az eredetivel, így a találat helye visszavetíthető."""
    return "".join(k if len(k) == 1 else e for e, k in ((c, c.translate(_HAJT).lower()) for c in szoveg))


@dataclass
class Szandek:
    eszkoz: str
    parameterek: dict = field(default_factory=dict)


SZAMNEV = {"elso": 1, "egyes": 1, "masodik": 2, "kettes": 2, "harmadik": 3, "harmas": 3, "negyedik": 4, "negyes": 4,
           "otodik": 5, "otos": 5, "hatodik": 6, "hatos": 6, "hetedik": 7, "hetes": 7, "nyolcadik": 8, "nyolcas": 8,
           "kilencedik": 9, "kilences": 9, "tizedik": 10, "tizes": 10}
_SZAM = r"(?P<szam>\d{1,6}|" + "|".join(SZAMNEV) + r")(?:\.|[- ]?(?:as|es|os|e?t|at|ast|est|ost|ot))?"
_T = r"(?:teendo|feladat|tennivalo)"


def _szam(m: re.Match, _: str) -> dict:
    s = m["szam"]
    return {"szam": int(s) if s.isdigit() else SZAMNEV[s]}


def _szoveg(m: re.Match, eredeti: str) -> dict:
    return {"szoveg": eredeti[m.start("szoveg"):m.end("szoveg")].strip(" .,:;„”\"")}


def _nincs(_: re.Match, __: str) -> dict:
    return {}


SZABALYOK: list[tuple[str, str, object]] = [
    # törlés: mindig előbb, mint a felvétel, hogy a „töröld” szó ne vesszen el
    ("teendo.torol", rf"(?:torold|toroljed|vedd ki|szedd ki)\s+(?:ki\s+|le\s+)?(?:az?\s+)?(?:osszes|minden)\s+(?P<mi>kesz|elvegzett|lezart)?\s*{_T}\w*",
     lambda m, _: {"mind": "kesz" if m["mi"] else "nyitott"}),
    ("teendo.torol", rf"(?:torold|toroljed|vedd ki|szedd ki)\s+(?:ki\s+|le\s+)?(?:az?\s+)?{_SZAM}(?:\s+{_T}\w*)?", _szam),
    ("teendo.torol", rf"{_SZAM}(?:\s+{_T}\w*)?\s+(?:torlese|torolheto|torold)", _szam),
    ("teendo.visszahoz", rf"(?:hozd vissza|allitsd vissza|nyisd ujra)\s+(?:az?\s+)?{_SZAM}(?:\s+{_T}\w*)?", _szam),
    ("teendo.kesz", rf"(?:kesz(?:en van)?|megvan|pipald ki|elvegeztem|befejeztem)\s*:?\s+(?:az?\s+)?{_SZAM}(?:\s+{_T}\w*)?", _szam),
    ("teendo.kesz", rf"(?:az?\s+)?{_SZAM}(?:\s+{_T}\w*)?\s+(?:kesz(?:en van)?|megvan|kipipalhato|elvegezve)", _szam),
    # felvétel
    ("teendo.uj", rf"(?:uj\s+{_T}|{_T})\s*:\s*(?P<szoveg>.+)", _szoveg),
    ("teendo.uj", rf"(?:vegyel fel|vedd fel|irj fel|adj hozza)\s+(?:egy\s+)?(?:uj\s+)?(?:{_T}\w*)\s*[:,]?\s*(?:hogy\s+)?(?P<szoveg>.+)", _szoveg),
    ("teendo.uj", r"(?:ird fel|jegyezd fel|jegyezd meg|vedd fel(?:\s+a\s+(?:listara|teendok koze|teendokhoz))?)\s*[:,]?\s*(?:hogy\s+)?(?P<szoveg>.+)", _szoveg),
    # megnézés
    ("teendo.lista", rf"(?:mik?\s+az?\s+|mutasd\s+(?:meg\s+)?az?\s+|sorold fel az?\s+|milyen\s+)?(?:(?:nyitott|mai)\s+)?{_T}(?:k|im|ket|imet|m|lista|listat|listam)?(?:\s+(?:van|vannak|varnak)(?:\s+(?:rem|ram|ma))?)?", _nincs),
    ("teendo.lista", r"mi(?:t)?\s+(?:a\s+|kell\s+)?(?:dolgom|tennem|csinalnom|intezni valom)(?:\s+(?:van|ma))*", _nincs),
    ("ido.most", r"(?:hany ora(?: van)?|mennyi az ido|milyen nap van(?: ma)?|hanyadika van(?: ma)?|mi a mai datum)", _nincs),
    ("mentes.keszit", r"(?:keszits\s+(?:egy\s+)?(?:biztonsagi\s+)?mentest|ments(?:d)?\s+(?:most|el mindent)|(?:biztonsagi\s+)?mentes(?:\s+most)?)", _nincs),
    ("allapot.mutat", r"(?:allapot(?:od)?|minden rendben(?: van)?|hogy allsz|mukodsz)", _nincs),
    ("sugo.mutat", r"(?:segitseg|sugo|mit tudsz(?: csinalni)?|miben tudsz segiteni)", _nincs),
]
_MEGSZOLITAS = re.compile(r"^\s*(?:(?:hello|szia|hallod|kerlek|legy szives)[ ,!]+)*(?:alfred[ ,:!]+)?(?:(?:kerlek|legy szives|legyszi)[ ,]+)?")
_VEGE = r"(?:[ ,]+(?:kerlek|legy szives|legyszi|koszonom|koszi))?[ .!?]*"
# A mintának a teljes mondatra kell illeszkednie: a „kész a 3 ablak rajza?” kérdés maradjon kérdés.
_KESZ = [(eszkoz, re.compile(f"(?:{minta}){_VEGE}"), epit) for eszkoz, minta, epit in SZABALYOK]
_CLAUDE = re.compile(r"^(?:kerdezd meg a claude-?ot(?:ol)?|kerdezd a claude-?ot|claude)\s*[:,]\s*(?=\S)")


def ert(szoveg: str) -> Szandek | None:
    h = hajt(szoveg)
    kezd = _MEGSZOLITAS.match(h).end()
    for eszkoz, minta, epit in _KESZ:
        m = minta.fullmatch(h, kezd)
        if m:
            p = epit(m, szoveg)
            if p.get("szoveg") == "":
                return None
            return Szandek(eszkoz, p)
    return None


def claude_keres(szoveg: str) -> str | None:
    """„Claude, …” kezdetű mondatnál a kérdés maga; különben None."""
    h = hajt(szoveg)
    kezd = _MEGSZOLITAS.match(h).end()
    m = _CLAUDE.match(h[kezd:])
    return szoveg[kezd + m.end():].strip() if m else None
