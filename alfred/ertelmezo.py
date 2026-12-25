"""Magyar értelmező: mondatból művelet, modell nélkül. Ékezet nélkül írt mondatot is ért.

Minden parancs egy sor a SZABALYOK táblában. Ha egyik sem illik rá, a mondat az agyhoz kerül.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .idopont import _NAPRAG, NAP, ORA, RELATIV

_HAJT = str.maketrans("áéíóöőúüűÁÉÍÓÖŐÚÜŰ", "aeiooouuuaeiooouuu")


def hajt(szoveg: str) -> str:
    """Kisbetűs, ékezet nélküli alak. A hossza megegyezik az eredetivel, így a találat helye visszavetíthető."""
    return "".join(k if len(k) == 1 else e for e, k in ((c, c.translate(_HAJT).lower()) for c in szoveg))


@dataclass
class Szandek:
    eszkoz: str
    parameterek: dict = field(default_factory=dict)


SZAMNEV = {"egy": 1, "ketto": 2, "harom": 3, "harma": 3, "negy": 4, "nyolc": 8, "kilenc": 9, "tiz": 10, "elso": 1, "egyes": 1, "masodik": 2, "kettes": 2, "harmadik": 3, "harmas": 3, "negyedik": 4, "negyes": 4,
           "otodik": 5, "otos": 5, "hatodik": 6, "hatos": 6, "hetedik": 7, "hetes": 7, "nyolcadik": 8, "nyolcas": 8,
           "kilencedik": 9, "kilences": 9, "tizedik": 10, "tizes": 10}
_SZAM = r"(?P<szam>\d{1,6}|" + "|".join(SZAMNEV) + r")(?:\.|[- ]?(?:as|es|os|e?t|at|ast|est|ost|ot))?"
_T = r"(?:teendo|feladat|tennivalo)"


def _szam(m: re.Match, _: str) -> dict:
    s = m["szam"]
    return {"szam": int(s) if s.isdigit() else SZAMNEV[s]}


def _szoveg(m: re.Match, eredeti: str) -> dict:
    return {"szoveg": eredeti[m.start("szoveg"):m.end("szoveg")].strip(" .,:;„”\"")}


def _projekt(m: re.Match, eredeti: str) -> dict:
    return {**_szoveg(m, eredeti), "web": bool(m["web"])}


def _munkalap(m: re.Match, eredeti: str) -> dict:
    return {**_szoveg(m, eredeti), "projekt": eredeti[m.start("projekt"):m.end("projekt")].strip(" .,:;„”\"")}


def _nincs(_: re.Match, __: str) -> dict:
    return {}


def _idovel(m: re.Match, eredeti: str) -> dict | None:
    """Csak akkor parancs, ha időpont is van benne: a „szólj, ha kész” maradjon beszélgetés."""
    p = _szoveg(m, eredeti)
    h = hajt(p["szoveg"])
    return p if RELATIV.search(h) or NAP.search(h) or ORA.search(h) else None


def _nap(m: re.Match, eredeti: str) -> dict:
    return {"nap": hajt(eredeti[m.start("nap"):m.end("nap")]) if m["nap"] else "ma"}


def _osszeg(nyers: str, szorzo: str | None) -> int:
    """„5 400”, „5.400”, „12 ezer”, „1,5 millió”. Amit nem lehet egyértelműen érteni („5.4”), arra 0: pénznél nem találgatunk."""
    nyers = nyers.strip(" .,").replace(" ", "")
    if re.fullmatch(r"\d+|\d{1,3}(?:\.\d{3})+", nyers):
        egesz = int(nyers.replace(".", ""))
        return egesz * {"ezer": 1000, "millio": 10**6}.get(szorzo or "", 1)
    if szorzo and re.fullmatch(r"\d+[.,]\d{1,2}", nyers):
        return round(float(nyers.replace(",", ".")) * {"ezer": 1000, "millio": 10**6}[szorzo])
    return 0


def _kiadas(m: re.Match, eredeti: str) -> dict | None:
    """Összeg és hogy mire. A céges költés nem a magánpénz közé való, azt a beszélgetésre hagyjuk."""
    osszeg = _osszeg(m["osszeg"], m["ezer"])
    mire = eredeti[m.start("szoveg"):m.end("szoveg")].strip(" .,:;„”\"")
    return None if not osszeg or re.search(r"\bceges|\bceg", hajt(mire)) else {"osszeg": osszeg, "szoveg": mire}


SZABALYOK: list[tuple[str, str, object]] = [
    # törlés: mindig előbb, mint a felvétel, hogy a „töröld” szó ne vesszen el
    ("teendo.torol", rf"(?:torold|toroljed|vedd ki|szedd ki)\s+(?:ki\s+|le\s+)?(?:az?\s+)?(?:osszes|minden)\s+(?P<mi>kesz|elvegzett|lezart)?\s*{_T}\w*",
     lambda m, _: {"mind": "kesz" if m["mi"] else "nyitott"}),
    ("teendo.torol", rf"(?:torold|toroljed|vedd ki|szedd ki)\s+(?:ki\s+|le\s+)?(?:az?\s+)?{_SZAM}(?:\s+{_T}\w*)?", _szam),
    ("teendo.torol", rf"{_SZAM}(?:\s+{_T}\w*)?\s+(?:torlese|torolheto|torold)", _szam),
    ("teendo.visszahoz", rf"(?:hozd vissza|allitsd vissza|nyisd ujra)\s+(?:az?\s+)?{_SZAM}(?:\s+{_T}\w*)?", _szam),
    ("teendo.kesz", rf"(?:kesz(?:en van)?|megvan|pipald ki|elvegeztem|befejeztem)\s*:?\s+(?:az?\s+)?{_SZAM}(?:\s+{_T}\w*)?", _szam),
    ("teendo.kesz", rf"(?:az?\s+)?{_SZAM}(?:\s+{_T}\w*)?\s+(?:kesz(?:en van)?|megvan|kipipalhato|elvegezve)", _szam),
    # emlékeztető
    ("emlekezteto.torol", rf"(?:torold|toroljed|vedd ki)\s+(?:az?\s+)?{_SZAM}\s+emlekezteto\w*", _szam),
    ("emlekezteto.lista", r"(?:mutasd\s+(?:meg\s+)?az?\s+|mik?\s+az?\s+|milyen\s+)?emlekezteto(?:k|im|ket|imet|m)?(?:\s+(?:van|vannak))?", _nincs),
    ("emlekezteto.uj", r"(?:emlekeztess|(?:uj\s+)?emlekezteto|allits be\s+(?:egy\s+)?emlekeztetot)\b\s*[:,]?\s*(?P<szoveg>.+)", _szoveg),
    ("emlekezteto.uj", r"szolj\b\s*[:,]?\s*(?P<szoveg>.+)", _idovel),
    # naptár, reggeli lap, napzáró, levelek
    ("naptar.uj", r"(?:ird|tedd|vedd)\s+(?:be|fel)\s+a\s+naptar(?:am)?ba\s*[:,]?\s*(?:hogy\s+)?(?P<szoveg>.+)", _idovel),
    ("naptar.uj", r"(?:naptarba|uj esemeny|esemeny)\s*:\s*(?P<szoveg>.+)", _szoveg),
    ("naptar.mutat", rf"(?:mi (?:van|lesz)|mi a program(?:om)?|milyen programom van|mi van a naptar(?:am)?ban|naptar(?:am)?|program(?:om)?)\s*(?P<nap>ma|holnap|holnaputan|(?:jovo )?{_NAPRAG}|a heten|ezen a heten|jovo heten)?", _nap),
    ("lap.reggeli", r"(?:reggeli\s+(?:lap|osszefoglalo|brief)|mi var (?:ma )?ram(?: ma)?|napindito)", _nincs),
    ("lap.napzaro", r"(?:(?:esti\s+)?napzaro|zarjuk (?:le )?a napot|esti osszefoglalo)", _nincs),
    ("level.lista", r"(?:(?:mutasd\s+(?:meg\s+)?az?\s+)?(?:uj\s+|olvasatlan\s+)?level(?:ek|eim|eket|eimet)|(?:van|jott)\s+uj\s+levelem|jott\s+level(?:em)?)", _nincs),
    # magánközpont: lista, pénz, jegyzet, keresés
    ("lista.mutat", r"(?:mi van\s+a\s+|mutasd\s+(?:meg\s+)?a\s+|olvasd fel a\s+)?bevasarlolista(?:n|t|m|mon|mat)?|mit kell (?:venni|vennem|vasarolni|vasarolnom)(?: a boltban| ma)?", _nincs),
    ("lista.bovit", r"(?:bevasarlolista(?:ra|hoz|mra)?|bevasarlas)\s*:\s*(?P<szoveg>.+)", _szoveg),
    ("lista.bovit", r"bevasarlolista(?:ra|mra|hoz)\s*,?\s+(?P<szoveg>.+)", _szoveg),  # kimondva nincs kettőspont
    ("lista.bovit", r"(?:ird|tedd|vedd|rakd|add|jegyezd)\s+(?:fel\s+|ra\s+|hozza\s+)?a\s+bevasarlolista(?:ra|hoz|mra|mhoz)\s*[:,]?\s*(?:hogy\s+)?(?P<szoveg>.+)", _szoveg),
    ("lista.bovit", r"(?:ird|tedd|vedd|rakd|add)\s+(?:fel\s+|ra\s+|hozza\s+)?(?P<szoveg>.+?)\s+a\s+bevasarlolista(?:ra|hoz|mra|mhoz)", _szoveg),
    ("penz.kiadas", r"(?:el)?(?:koltottem|kifizettem|fizettem)\s+(?P<osszeg>\d[\d .,]*)\s*(?P<ezer>ezer|millio)?\s*(?:ft(?:-?ot)?|forint\w*)\s*[:,]?\s*(?P<szoveg>.*)", _kiadas),
    ("penz.kiadas", r"kiadas\s*:\s*(?P<osszeg>\d[\d .,]*)\s*(?P<ezer>ezer|millio)?\s*(?:ft(?:-?ot)?|forint\w*)?\s*[:,]?\s*(?P<szoveg>.*)", _kiadas),
    ("penz.mutat", r"(?:mennyit koltottem|mennyi penzem maradt)(?: ebben a honapban| a honapban| eddig)?|penzugyeim", _nincs),
    ("jegyzet.uj", r"(?:uj\s+)?jegyzet\s*:\s*(?P<szoveg>.+)", _szoveg),
    ("keres.sajat", r"(?:keresd meg|keress ra|keress|keresd)\s+(?:a\s+)?(?:jegyzeteimben|jegyzeteim kozott|teendoim kozott|sajat adataimban|adataimban)\s*[:,]?\s*(?P<szoveg>.+)", _szoveg),
    # céges központ, iratok
    ("ceg.ugyfel", r"uj ugyfel\s*[:,]?\s+(?P<szoveg>.+)", _szoveg),
    ("ceg.szamlak", r"(?:(?:mutasd (?:meg )?a |melyek a |mik a )?(?:nyitott |lejart |kifizetetlen |kifizetendo |esedekes )?szamla(?:im|imat|k|kat)|mit kell (?:kifizetni|kifizetnem|befizetni|befizetnem)|milyen szamlat kell (?:kifizetni|kifizetnem|befizetni|befizetnem)|(?:van )?lejart szamla(?:m)?)(?: ma| ezen a heten| a heten)?", _nincs),
    ("ceg.ajanlatok", r"(?:(?:mutasd (?:meg )?az? )?(?:nyitott |elkuldott )?ajanlata(?:im|imat)|mire varok valaszt|melyik ajanlat(?:om)? var valaszra)", _nincs),
    ("irat.keres", r"(?:keresd (?:meg|elo)|keress ra|keress|keresd)\s+(?:az?\s+)?(?:irataim(?:ban| kozott)|dokumentumaim(?:ban| kozott)|fajljaim(?:ban| kozott)|irat(?:ok)?ban|dokumentumok(?:ban| kozott)|fajlok(?:ban| kozott))\s*[:,]?\s*(?P<szoveg>.+)", _szoveg),
    # projektek (07 Projektközpont)
    ("projekt.mondat", r"uj\s+(?P<web>weboldal\s+)?projekt\s*:\s*(?!.*\?)(?P<szoveg>.+)", _projekt),
    ("projekt.munkalap", r"munkalap(?:\s*,\s*|\s+)(?!.*\?)(?P<projekt>[^:,]{2,80}?)\s*:\s*(?!.*\?)(?P<szoveg>.+)", _munkalap),
    ("projekt.lista", r"(?:mutasd (?:meg )?a )?projekt(?:ek|jeim|jeimet)|(?:hol tartanak|hogy allnak) a projekt(?:ek|jeim)", _nincs),
    ("projekt.hataridok", r"(?:mik a |melyek a |mutasd (?:meg )?a )?projekt ?hataridok|(?:milyen|mik a) hataridok(?: vannak)? a projekt(?:eknel|jeimnel)", _nincs),
    # szakértők: nagyobb munka tervvel; fejlesztési kérés a Claude Code-nak
    ("munka.uj", r"(?:dolgozz(?:atok)? (?:rajta|ezen)|oszd ki|(?:uj )?(?:nagy|csapat)\s?munka)\s*[:,]\s*(?P<szoveg>.+)", _szoveg),
    ("munka.indit", r"(?:indulhat(?: a munka| a terv)?|kezdjetek(?: el)?|folytasd a munkat|johet a munka)", _nincs),
    ("munka.allj", r"(?:allitsd (?:le|meg) a munkat|allj le a munkaval|hagyjatok abba)", _nincs),
    ("fejlesztes.lista", r"(?:mutasd a )?fejlesztesi (?:keresek|keresem|kereseim|lista|listat)", _nincs),
    ("fejlesztes.uj", r"(?:(?:steve\s*[:,]\s*)?fejleszd|fejlesztes)\s*:\s*(?P<szoveg>.+)", _szoveg),
    ("fejlesztes.uj", r"(?:uj\s+)?fejlesztesi (?:keres|otlet|hiba)\s*[:,]?\s+(?P<szoveg>.+)", _szoveg),
    # felvétel
    ("teendo.uj", rf"(?:uj\s+{_T}|{_T})\s*:\s*(?P<szoveg>.+)", _szoveg),
    ("teendo.uj", rf"(?:vegyel fel|vedd fel|irj fel|adj hozza)\s+(?:egy\s+)?(?:uj\s+)?(?:{_T}\w*)\s*[:,]?\s*(?:hogy\s+)?(?P<szoveg>.+)", _szoveg),
    ("teendo.uj", r"(?:ird fel|jegyezd fel|jegyezd meg|vedd fel(?:\s+a\s+(?:listara|teendok koze|teendokhoz))?)\s*[:,]?\s*(?:hogy\s+)?(?P<szoveg>.+)", _szoveg),
    ("teendo.uj", rf"uj\s+{_T}\s*,?\s+(?P<szoveg>\S.+)", _szoveg),  # kimondva nincs kettőspont
    # megállítás és visszavonás
    ("hang.stop", r"(?:stopp?|allj(?: meg| le)?|meg ?sem?|hagyd(?: abba| el)?|vond vissza|visszavonom|csendet?|eleg(?: lesz)?)", _nincs),
    # megnézés
    ("teendo.lista", rf"(?:mik?\s+az?\s+|mutasd\s+(?:meg\s+)?az?\s+|sorold fel az?\s+|milyen\s+)?(?:(?:nyitott|mai)\s+)?{_T}(?:k|im|ket|imet|m|lista|listat|listam)?(?:\s+(?:van|vannak|varnak)(?:\s+(?:rem|ram|ma))?)?", _nincs),
    ("teendo.lista", r"mi(?:t)?\s+(?:a\s+|kell\s+)?(?:dolgom|tennem|csinalnom|intezni valom)(?:\s+(?:van|ma))*", _nincs),
    ("ido.most", r"(?:hany ora(?: van)?|mennyi az ido|milyen nap van(?: ma)?|hanyadika van(?: ma)?|mi a mai datum)", _nincs),
    ("mentes.keszit", r"(?:keszits\s+(?:egy\s+)?(?:biztonsagi\s+)?mentest|ments(?:d)?\s+(?:most|el mindent)|(?:biztonsagi\s+)?mentes(?:\s+most)?)", _nincs),
    # szakértők
    ("munka.lista", r"(?:hogy all(?:nak)?|mi van)\s+(?:a\s+)?szakertok(?:kel)?|szakertoi munka(?:k)?(?:\s+allasa)?|(?:mutasd\s+(?:meg\s+)?)?a\s+szakertoi munkakat", _nincs),
    ("munka.uj", r"(?:szakertok|szakertoi munka|(?:kerdezd meg|kerdezzed meg)\s+a\s+szakertoket|add ki a szakertoknek|dolgozzatok (?:rajta|ezen))\s*[:,]\s*(?:hogy\s+)?(?P<szoveg>\S.+)", _szoveg),
    ("munka.uj", r"add ki a szakertoknek\s*(?:,?\s*hogy\s+)?(?P<szoveg>\S.+)", _szoveg),
    ("frissites.vissza", r"(?:allj|allitsd|terj)\s+vissza\s+az?\s+elozo\s+(?:valtozatra|verziora)", _nincs),
    ("frissites.telepit", r"(?:telepitsd|told fel|rakd fel|vedd fel)\s+az?\s+(?:uj\s+)?(?:frissitest|valtozatot|verziot)|frissits(?:\s+most)?|frissitsd magad", _nincs),
    ("frissites.keres", r"(?:van(?:\s+uj)?\s+frissites|van\s+uj\s+(?:valtozat|verzio)|nezd meg(?:,)?\s+(?:van-?e\s+)?(?:uj\s+)?frissites(?:t)?|frissites(?:\s+kereses)?)", _nincs),
    ("allapot.mutat", r"(?:allapot(?:od)?|minden rendben(?: van)?|hogy allsz|mukodsz)", _nincs),
    ("sugo.mutat", r"(?:segitseg|sugo|mit? tudsz(?: csinalni)?|miben tudsz segiteni)", _nincs),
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
            if p is None:
                continue
            if p.get("szoveg") == "" and "osszeg" not in p:
                return None
            return Szandek(eszkoz, p)
    return None


def claude_keres(szoveg: str) -> str | None:
    """„Claude, …” kezdetű mondatnál a kérdés maga; különben None."""
    h = hajt(szoveg)
    kezd = _MEGSZOLITAS.match(h).end()
    m = _CLAUDE.match(h[kezd:])
    return szoveg[kezd + m.end():].strip() if m else None


# --- kimondott mondat: a beszédfelismerő elírásai
_PARANCSSZO = ("új teendő teendők teendőim kész hozd vissza töröld emlékeztess emlékeztető emlékeztetőim szólj írd vedd naptárba mutasd "
               "levelek leveleim leveleimet reggeli napzáró stop mégse állj hány óra").split()
_IDOSZO = ("ötkor hatkor hétkor nyolckor kilenckor tízkor tizenegykor tizenkettőkor holnap holnapután hétfőn kedden szerdán csütörtökön "
           "pénteken szombaton vasárnap délelőtt délután").split()
_KETTEVAGOTT = re.compile(r"\b(egy|ket|harom|negy|ot|hat|het|nyolc|kilenc|tiz|tizenegy|tizenket|tizenketto)[ -]+(?=kor\b)")


def _tavolsag(a: str, b: str) -> int:
    sor = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        uj = [i]
        for j, y in enumerate(b, 1):
            uj.append(min(sor[j] + 1, uj[-1] + 1, sor[j - 1] + (x != y)))
        sor = uj
    return sor[-1]


def _hangzas(szo: str) -> str:
    """Ahogy hangzik: a „szólj” és a „szói” ugyanaz."""
    return re.sub(r"(.)\1+", r"\1", re.sub(r"l[jy]|j", "i", hajt(szo)))


def _igazit(szo: str, szotar: list[str], turelem) -> str:
    """A legközelebbi ismert szó, ha elég közel van. Ami egy ismert szó ragozott alakja, az marad."""
    h = hajt(szo)
    if any(h.startswith(hajt(x)) or len(h) > 4 and szotar is _IDOSZO and hajt(x).startswith(h.removesuffix("i")) for x in szotar if len(x) > 2):  # „hétfői” maradjon
        return szo
    tav, jelolt = min((_tavolsag(_hangzas(szo), _hangzas(x)), x) for x in szotar)
    return (jelolt.capitalize() if szo[0].isupper() else jelolt) if tav <= turelem(len(jelolt)) else szo


def kimondott(szoveg: str) -> str:
    """Kijavítja a félrehallott parancs- és időszavakat, de csak akkor, ha így érthető parancs lesz a mondatból."""
    s = szoveg
    for m in reversed(list(_KETTEVAGOTT.finditer(hajt(s)))):
        s = s[:m.end(1)] + s[m.end():]
    s = re.sub(r"(?<=[a-záéíóöőúüű])-(?=[a-záéíóöőúüű]{4})", " ", s)
    s = re.sub(r"\w{5,}", lambda m: _igazit(m[0], _IDOSZO, lambda _: 1), s)
    if ert(s):
        return s
    n = iter(range(99))
    t = re.sub(r"\w+", lambda m: _igazit(m[0], _PARANCSSZO, lambda k: 0 if k < 3 else 1 if k < 7 else 2) if next(n) < 4 else m[0], s)
    return t if ert(t) else szoveg
