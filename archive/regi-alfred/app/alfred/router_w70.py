"""7.0 – Hercules (szokások, napló, hangulat) mondatai: közvetlen útvonal az eszközökre.

`s` a hajtogatott (ékezet nélküli, kisbetűs, hosszőrző) szöveg; a kiírt értéket az eredetiből vesszük, ékezettel.
A „keress a naplóban” a Sentinel biztonsági naplójáé marad; a saját napló „naplómban”, „naplóm”.
Az esti áttekintés csak kérésre indul (ezért itt sincs magától induló út).
"""
from __future__ import annotations

import re

_H = r"(?:hercules,?\s*)?"
_DAY = {"tegnap": "tegnap", "tegnapelott": "tegnapelőtt", "ma": ""}


def _o(text: str, m, g: int) -> str:
    return text[m.start(g):m.end(g)].strip(" .!?:")


def lifestyle_rules(text: str, s: str):
    from .router import Route
    text = text.strip()
    s = s.strip()

    def R(name, args=None):
        return Route("intent", name, args or {}, 1, 0.92)

    # ---- szokások
    m = re.match(r"^" + _H + r"(?:uj szokas|vegyel fel (?:egy )?(?:uj )?szokast|szokas felvetele)\s*:\s*(.+?)"
                 r"(?:\s*[,–—-]?\s*(?:heti|hetente)\s*([1-7])\s*(?:x|×|szor|szer|ször|alkalom\w*)?)?\s*[.!]?$", s)
    if m:
        a = {"name": _o(text, m, 1)}
        if m.group(2):
            a["per_week"] = int(m.group(2))
        return R("habit.add", a)
    m = re.match(r"^" + _H + r"(ma |tegnap |tegnapelott )?(?:megvolt|megcsinaltam|kesz|pipald ki|pipa)\s*:\s*(.+?)\s*[.!]?$", s) or \
        re.match(r"^" + _H + r"(ma |tegnap |tegnapelott )?(?:kipipalom|pipalom)\s*:?\s*(.+?)\s*[.!]?$", s)
    if not m:                                   # 7.0-B6 (mérleg): „megvolt ma a futás” – kettőspont nélkül csak rövid névvel
        m = re.match(r"^" + _H + r"(?:(ma |tegnap |tegnapelott )?megvolt|megvolt( ma| tegnap| tegnapelott)?) (?:az? )?(\S+(?: \S+)?)\s*[.!]?$", s)
        if m:
            d = (m.group(1) or m.group(2) or "").strip()
            a = {"name": _o(text, m, 3)}
            if d and _DAY[d]:
                a["day"] = _DAY[d]
            return R("habit.check", a)
    if m:
        a = {"name": _o(text, m, 2)}
        if m.group(1) and _DAY[m.group(1).strip()]:
            a["day"] = _DAY[m.group(1).strip()]
        return R("habit.check", a)
    m = re.match(r"^" + _H + r"(?:vond vissza a pipat|megsem volt|torold a pipat)\s*:\s*(.+?)\s*[.!]?$", s)
    if m:
        return R("habit.uncheck", {"name": _o(text, m, 1)})
    m = re.match(r"^" + _H + r"(?:archivald|tedd el) a szokast\s*:\s*(.+?)\s*[.!]?$", s)
    if m:
        return R("habit.archive", {"name": _o(text, m, 1)})
    if re.fullmatch(_H + r"(?:szokasaim|szokasok|mutasd a szokasaimat|hogy allnak a szokasaim|hogy allok a szokasaimmal|"
                    r"sorozataim|szokas-?sorozat\w*)\s*[?.!]*", s):
        return R("habit.list")

    # ---- napló
    m = re.match(r"^" + _H + r"(?:(tegnapi|tegnapelotti) )?(?:naplo|naplobejegyzes|irj a naplomba|ird a naplomba|jegyezd a naplomba)\s*:\s*(.+)$", s)
    if m:
        a = {"text": _o(text, m, 2)}
        if m.group(1):
            a["day"] = "tegnap" if m.group(1) == "tegnapi" else "tegnapelőtt"
        return R("journal.add", a)
    m = re.match(r"^" + _H + r"(?:keress a naplomban|keresd a naplomban|mit irtam a naplomba)\s*:?\s*(.+?)\s*[?.!]?$", s)
    if m:
        return R("journal.search", {"query": re.sub(r"(?i)-?r[oóöő]l$", "", _o(text, m, 1)).strip() or _o(text, m, 1)})
    if re.fullmatch(_H + r"(?:naplom|a naplom|mutasd a naplomat|legutobbi naplobejegyzes\w*|mit irtam (?:mostanaban|legutobb) a naplomba)\s*[?.!]*", s):
        return R("journal.recent")
    if re.fullmatch(_H + r"(?:mi (?:volt|tortent) )?ezen a napon(?: korabban| tavaly| regen)?|mit irtam ezen a napon(?: korabban| tavaly)?"
                    r"|ezen a napon a naplomban\s*[?.!]*", s.rstrip(" ?.!")):
        return R("journal.onthisday")

    # ---- hangulat
    m = re.match(r"^" + _H + r"(?:a )?(?:hangulat|hangulatom|kedvem)\s*(?:ma)?\s*:?\s*([1-5])(?:\s*/\s*5)?(?:\s*[,–—-]\s*(.+?))?\s*[.!]?$", s) or \
        re.match(r"^" + _H + r"ma ([1-5])-?(?:es|as|os|ös)? (?:a )?(?:hangulatom|kedvem)(?:\s*[,–—-]\s*(.+?))?\s*[.!]?$", s)
    if m:
        a = {"score": int(m.group(1))}
        if m.group(2):
            a["note"] = _o(text, m, 2)
        return R("mood.log", a)
    if re.fullmatch(_H + r"(?:heti hangulat\w*|hangulatom a heten|milyen volt a hangulatom a heten|hangulat(?:om)? az elmult (?:7 napban|heten))\s*[?.!]*", s):
        return R("mood.week")

    # ---- esti áttekintés – csak kérésre
    if re.fullmatch(_H + r"(?:esti attekintes|esti beszamolo|esti kerdes(?:ek)?|zarjuk a napot|milyen volt a napom|napzaras)\s*[?.!]*", s):
        return R("checkin.evening")
    return None


# ---------------------------------------------------------------------------- 7.0-B2: Storm – időjárás
def _place(raw: str) -> str:
    """„Debrecenben” → „Debrecen”, „Szegeden” → „Szeged”, „Pécsre” → „Pécs” (az eredeti írásmóddal)."""
    w = re.sub(r"(?i)^(a|az)\s+", "", raw.strip(" .!?:,"))
    if not w:
        return ""
    f = fold(w)
    for suf in ("ban", "ben", "bol", "rol", "ra", "re", "on", "en", "nal", "nel", "ba", "be"):
        if f.endswith(suf) and len(f) - len(suf) >= 3:
            return w[:len(w) - len(suf)]
    return w


def fold(s):
    from .router import fold as _f
    return _f(s)


_W = r"(?:storm,?\s*)?"
_TAIL = r"(?:\s+(?:most|ma|kint|odakint))?(?:\s+(.+?))?\s*[?.!]*$"


def weather_rules(text: str, s: str):
    from .router import Route
    text = text.strip()
    s = s.strip()

    def R(name, args=None):
        return Route("intent", name, {k: v for k, v in (args or {}).items() if v}, 1, 0.92)

    def P(m, g):
        return _place(_o(text, m, g)) if m.group(g) else ""

    # öltözködés (előbb: „mit vegyek fel holnap”)
    m = re.match(r"^" + _W + r"(?:mit vegyek fel|hogy(?:an)? oltozzek(?: fel)?|mit huzzak fel)(?:\s+(ma|holnap))?(?:\s+(.+?))?\s*[?.!]*$", s)
    if m:
        return R("weather.outfit", {"when": m.group(1) or "", "place": P(m, 2)})
    m = re.match(r"^" + _W + r"kell (?:(ma|holnap) )?(?:esernyo|kabat|sapka|kesztyu|naptej)(?: (ma|holnap))?\s*[?.!]*$", s)
    if m:
        return R("weather.outfit", {"when": m.group(1) or m.group(2) or ""})
    # múlt
    m = re.match(r"^" + _W + r"milyen (?:ido|idojaras) volt (?:tavaly(?: ilyenkor| ezen a napon| ma)?|egy eve)(?:\s+(.+?))?\s*[?.!]*$", s)
    if m:
        return R("weather.history", {"place": P(m, 1)})
    m = re.match(r"^" + _W + r"milyen (?:ido|idojaras) volt (\d{4}-\d{2}-\d{2})(?:-?[a-z]{1,3})?(?:\s+(.+?))?\s*[?.!]*$", s)
    if m:
        return R("weather.history", {"date": m.group(1), "place": P(m, 2)})
    # levegő, pollen
    m = re.match(r"^" + _W + r"(?:levegominoseg|milyen a levego(?:minoseg)?|szmog|pollen\w*|pollenjelentes|parlagfu\w*)(?:\s+(?:most|ma))?(?:\s+(.+?))?\s*[?.!]*$", s)
    if m:
        return R("weather.air", {"place": P(m, 1)})
    # figyelmeztetés
    m = re.match(r"^" + _W + r"(?:idojarasi (?:figyelmeztetes\w*|riasztas\w*)|figyelmeztetes az idojarasra|van (?:idojarasi )?(?:figyelmeztetes|riasztas)\w*"
                 r"|lesz (?:vihar|zivatar|fagy|hoseg|havazas)\w*(?: a heten| holnap| ma)?)(?:\s+(.+?))?\s*[?.!]*$", s)
    if m:
        return R("weather.alerts", {"place": P(m, 1)})
    # előrejelzés
    m = re.match(r"^" + _W + r"milyen (?:ido|idojaras) lesz\s+(ma|holnap|a hetvegen|hetvegen|a heten|heten|jovo heten)(?:\s+(.+?))?\s*[?.!]*$", s)
    if m:
        w = {"ma": "ma", "holnap": "holnap"}.get(m.group(1), "hétvége" if "hetvege" in m.group(1) else "")
        return R("weather.forecast", {"when": w, "place": P(m, 2)})
    m = re.match(r"^" + _W + r"(?:(?:heti |7 napos )?(?:idojaras-?)?elorejelzes|heti idojaras)(?:\s+(holnapra|a hetvegere|hetvegere|7 napra|a hetre|hetre))?(?:\s+(.+?))?\s*[?.!]*$", s)
    if m:
        g = m.group(1) or ""
        w = "holnap" if g == "holnapra" else "hétvége" if "hetvege" in g else ""
        return R("weather.forecast", {"when": w, "place": P(m, 2)})
    # most
    m = re.match(r"^" + _W + r"(?:milyen (?:az )?ido van|milyen az ido|milyen az idojaras|hany fok van|mennyi fok van|idojaras|"
                 r"mi az idojaras|hogy all az idojaras)" + _TAIL, s)
    if m:
        return R("weather.now", {"place": P(m, 1)})
    return None


# ---------------------------------------------------------------------------- 7.0-B3: Fury – kapcsolatok
_F = r"(?:fury,?\s*)?"
_NM = r"(\S+(?:\s\S+){0,2}?)"                    # 1–3 szavas név (ragozva is)
_AMT = r"(\d[\d .]*)\s*(?:ft|forint|huf)(?:-?\w+)?"


def _cap(text, m, g) -> bool:
    """A név nagybetűvel kezdődik az eredeti szövegben (különben valószínűleg nem név)."""
    v = _o(text, m, g)
    return bool(v) and v[0].isupper()


def fury_rules(text: str, s: str):
    from .router import Route
    text = text.strip()
    s = s.strip().rstrip(" ?.!")

    def R(name, args=None):
        return Route("intent", name, {k: v for k, v in (args or {}).items() if v}, 1, 0.92)

    m = re.match(r"^" + _F + r"(?:uj kapcsolat|vedd fel a kapcsolataim koze|vegyel fel kapcsolatnak|uj ismeros)\s*:\s*(.+?)"
                 r"(?:\s*\((.+?)\)|\s*[,–—-]\s*(.+))?$", s)
    if m:
        return R("contact.add", {"name": _o(text, m, 1), "relation": _o(text, m, 2) if m.group(2) else (_o(text, m, 3) if m.group(3) else "")})
    m = re.match(r"^" + _F + r"(?:jegyezd fel\s*:?\s*)?(.{2,40}?) (?:szuletesnapja|szulinapja)\s*:?\s*(?:van\s+|lesz\s+)?(.+)$", s)
    if m and _cap(text, m, 1) and not re.match(r"^(?:kinek|mikor|ki)\b", m.group(1)):
        return R("birthday.set", {"name": _o(text, m, 1), "date": _o(text, m, 2)})
    if re.fullmatch(_F + r"(?:(?:kozelgo|kovetkezo) )?(?:szuletesnap(?:ok)?|szulinapok)|kinek lesz (?:hamarosan )?(?:szuletesnapja|szulinapja)", s):
        return R("birthday.upcoming")
    if re.fullmatch(_F + r"(?:kit kene (?:felhivni|megkeresni|hivni)|kit hivjak fel|ki kell hivni|kivel (?:nem )?beszeltem (?:mar )?(?:reg(?:ota)?)"
                    r"|kivel kene beszelnem|kiket kene felhivni|kit (?:kellene|kene|kell) (?:meg)?(?:felhiv|hiv)nom)", s):
        return R("contact.due")
    m = re.match(r"^" + _F + r"(?:ma )?(beszeltem|telefonaltam|talalkoztam|felhivtam|beszeltunk)\s+" + _NM + r"(?:\s*[:,–—-]\s*(.+))?$", s)
    if m and _cap(text, m, 2):
        how = {"telefonaltam": "telefon", "felhivtam": "telefon", "talalkoztam": "találkozó"}.get(m.group(1), "")
        return R("contact.contacted", {"name": _o(text, m, 2), "how": _o(text, m, 3) if m.group(3) else how})
    m = re.match(r"^" + _F + r"(?:jegyezd fel|jegyzet|megjegyzes)\s+" + _NM + r"\s*:\s*(.+)$", s)
    if m and _cap(text, m, 1):
        return R("contact.note", {"name": _o(text, m, 1), "text": _o(text, m, 2)})
    m = re.match(r"^" + _F + r"(?:mit tudok|mit tudsz|mutasd)\s+" + _NM + r"(?:\s+adatlapjat)?$", s) or \
        re.match(r"^" + _F + _NM + r"\s+(?:adatlapja|idovonala)$", s)
    if m and _cap(text, m, 1):
        return R("contact.timeline", {"name": _o(text, m, 1)})
    m = re.match(r"^" + _F + r"(?:keress a kapcsolataim (?:kozott|kozt)|keresd a kapcsolatok (?:kozott|kozt))\s*:?\s*(.+)$", s)
    if m:
        return R("contact.find", {"query": _o(text, m, 1)})
    if re.fullmatch(_F + r"(?:kapcsolataim|kapcsolatok|mutasd a kapcsolataimat|ismeroseim)", s):
        return R("contact.find")
    m = re.match(r"^" + _F + r"(?:hivjam|keressem)\s+" + _NM + r"\s+(hetente|kethetente|havonta|kethavonta|negyedevente|felevente|evente|\d+ naponta)$", s) \
        or re.match(r"^" + _F + _NM + r"\s+(?:t |et |ot )?(hetente|kethetente|havonta|kethavonta|negyedevente|felevente|evente|\d+ naponta)"
                    r"\s+(?:hivjam|keressem|beszeljek vele)$", s)
    if m and _cap(text, m, 1):
        return R("contact.remind", {"name": _o(text, m, 1), "every": _o(text, m, 2)})
    m = re.match(r"^" + _F + r"ajandekotlet\s+" + _NM + r"\s*:\s*(.+)$", s)
    if m and _cap(text, m, 1):
        return R("gift.idea", {"name": _o(text, m, 1), "idea": _o(text, m, 2)})
    m = re.fullmatch(_F + r"ajandekotlet(?:ek|eim)?(?:\s+" + _NM + r")?", s)
    if m and (not m.group(1) or _cap(text, m, 1)):
        return R("gift.list", {"name": _o(text, m, 1) if m.group(1) else ""})
    # tartozás
    m = re.match(r"^" + _F + _NM + r"\s+tartozik(?: nekem)?\s+" + _AMT + r"$", s) or \
        re.match(r"^" + _F + r"kolcsonadtam\s+" + _NM + r"\s+" + _AMT + r"$", s)
    if m and _cap(text, m, 1):
        return R("debt.note", {"name": _o(text, m, 1), "amount": _o(text, m, 2).replace(" ", "").replace(".", ""), "direction": "owe_me"})
    m = re.match(r"^" + _F + _NM + r"\s+tartozom\s+" + _AMT + r"$", s) or \
        re.match(r"^" + _F + r"kolcsonkertem\s+" + _NM + r"\s+" + _AMT + r"$", s)
    if m and _cap(text, m, 1):
        return R("debt.note", {"name": _o(text, m, 1), "amount": _o(text, m, 2).replace(" ", "").replace(".", ""), "direction": "i_owe"})
    if re.fullmatch(_F + r"(?:tartozasok|nyitott tartozasok|ki tartozik nekem|kinek tartozom|tartozasaim)", s):
        return R("debt.list")
    m = re.match(r"^" + _F + _NM + r"\s+(?:megadta|visszaadta|kifizette)(?: a tartozast| a penzt| amivel tartozott)?$", s) or \
        re.match(r"^" + _F + r"(?:megadtam|visszaadtam|rendeztem)\s+" + _NM + r"(?:\s+a tartozast| a penzt)?$", s)
    if m and _cap(text, m, 1):
        return R("debt.settle", {"name": _o(text, m, 1)})
    m = re.match(r"^" + _F + r"vond ossze a kapcsolatokat\s*:?\s*(.+?)\s+(?:es|meg)\s+(.+)$", s)
    if m:
        return R("contact.merge", {"keep": _o(text, m, 1), "drop": _o(text, m, 2)})
    return None


# ---------------------------------------------------------------- 7.0-B4: árfolyam-trend (Gecko, fx.history)
_CUR = r"(euro|eur|dollar|usd|frank|chf|font|gbp|zloty|pln|korona|czk|lej|ron)"
_G = r"(?:gecko,?\s*)?"


def fx_rules(text: str, s: str):
    from .router import Route
    from .router_w11 import _cur
    s = s.strip()

    def R(c, n):
        a = {"currency": _cur(c) if c else "EUR"}
        if n:
            a["days"] = int(n)
        return Route("intent", "fx.history", a, 1, 0.92)

    pats = (
        r"^" + _G + r"(?:hogy(?:an)?|mikent)? ?alakult (?:az? )?" + _CUR + r"\w*(?: arfolyam\w*)?(?: az? (?:elmult|utolso) (\d+) nap\w*)?\s*[?.!]*$",
        r"^" + _G + r"(?:mutasd (?:meg )?)?(?:az? )?" + _CUR + r"\w* ?arfolyam\w* (?:alakulas\w*|trend\w*|valtozas\w*)(?: az? (?:elmult|utolso) (\d+) nap\w*)?\s*[?.!]*$",
        r"^" + _G + r"(?:mutasd (?:meg )?)?(?:az? )?" + _CUR + r"\w* az? (?:elmult|utolso) (\d+) nap\w*\s*[?.!]*$",
    )
    for p in pats:
        m = re.match(p, s)
        if m:
            return R(m.group(1), m.group(2))
    m = re.match(r"^" + _G + r"arfolyam-? ?trend(?: " + _CUR + r"\w*)?(?: (\d+) nap\w*)?\s*[?.!]*$", s)
    if m:
        return R(m.group(1), m.group(2))
    return None


# ---------------------------------------------------------------- 9.0 (E1): Thor – ötletek
_T = r"(?:thor,?\s*)?"
_N = r"(?:az?\s+)?(\d{1,5})\.?\s*"


def idea_rules(text: str, s: str):
    """Ötletnapló. A „ajándékötlet” Furyé marad; a szám az ötlet sorszáma („a 3. ötlet”)."""
    from .router import Route
    text, s = text.strip(), s.strip()

    def R(name, args=None):
        return Route("intent", name, args or {}, 1, 0.92)
    if "ajandek" in s:
        return None
    m = re.match(r"^" + _T + r"(?:uj )?otlet(?:em)?\s*:\s*(.+)$", s) or re.match(r"^" + _T + r"(?:jegyezd fel|ird fel|mentsd el) (?:egy |az )?otlet(?:kent|et)?\s*:\s*(.+)$", s)
    if m:
        return R("idea.add", {"text": _o(text, m, 1)})
    m = re.match(r"^" + _T + r"(?:mutasd az?|nyisd meg az?)\s*" + _N + r"otlet(?:et)?\s*[?.!]*$", s) or \
        re.match(r"^" + _T + r"(?:az?\s+)?(\d{1,5})\.?\s*otlet(?: reszletei)?\s*[?.!]*$", s)
    if m:
        return R("idea.show", {"id": m.group(1)})
    m = re.match(r"^" + _T + r"(?:az?\s+)?(\d{1,5})\.?\s*otlet(?:bol|et)\s*(?:legyen|csinalj|tedd|alakitsd)\s*(?:egy\s+)?(teendo|feladat|terv)\w*\s*[.!]*$", s) or \
        re.match(r"^" + _T + r"otletbol\s+(teendo|feladat|terv)\w*\s*:?\s*(\d{1,5})\s*[.!]*$", s)
    if m:
        g = m.groups()
        num, kind = (g[0], g[1]) if g[0].isdigit() else (g[1], g[0])
        return R("idea.to_plan" if kind == "terv" else "idea.to_task", {"id": num})
    m = re.match(r"^" + _T + r"cimkezd (?:fel )?" + _N + r"otletet\s*:?\s*(.+?)\s*[.!]*$", s)
    if m:
        return R("idea.tag", {"id": m.group(1), "tags": _o(text, m, 2)})
    m = re.match(r"^" + _T + r"(?:jegyzet|megjegyzes)\s+(?:az?\s+)?(\d{1,5})\.?\s*otlethez\s*:\s*(.+)$", s)
    if m:
        return R("idea.note", {"id": m.group(1), "text": _o(text, m, 2)})
    m = re.match(r"^" + _T + r"(?:vesd el|dobd el)\s+" + _N + r"otletet\s*[.!]*$", s)
    if m:
        return R("idea.status", {"id": m.group(1), "status": "elvetve"})
    m = re.match(r"^" + _T + r"(?:az?\s+)?(\d{1,5})\.?\s*otlet (?:allapota|kesz|vizsgalom|megvalosult)\s*:?\s*(uj|vizsgalom|terv|teendo|kesz|elvetve)?\s*[.!]*$", s)
    if m:
        st = m.group(2) or ("kesz" if "kesz" in s or "megvalosult" in s else "vizsgalom")
        names = {"uj": "új", "vizsgalom": "vizsgálom", "terv": "terv", "teendo": "teendő", "kesz": "kész", "elvetve": "elvetve"}
        return R("idea.status", {"id": m.group(1), "status": names[st]})
    m = re.match(r"^" + _T + r"(?:keress az otleteim kozott|keress az otletek kozott|volt mar otletem)\s*:?\s*(.+?)\s*[?.!]*$", s)
    if m:
        return R("idea.search", {"query": re.sub(r"(?i)\s*-?r[oóöő]l$", "", _o(text, m, 1))})
    if re.fullmatch(_T + r"(?:heti )?otlet-?attekintes|otleteim attekintese|otletek attekintese|tekintsuk at az otleteimet", s.rstrip(" ?.!")):
        return R("idea.review")
    m = re.fullmatch(_T + r"(?:otleteim|otletek|mutasd az otleteimet|milyen otleteim vannak|ötleteim)(?:\s+#?([\wáéíóöőúüű-]{2,30}))?", s.rstrip(" ?.!"))
    if m:
        return R("idea.list", {"tag": m.group(1)} if m.group(1) else {})
    return None


WATCH_NAMES = (("quicksilver", r"(?:quicksilver|level ?figyelo\w*)", "watch.mail"),
               ("falcon", r"(?:falcon|arfolyam ?figyelo\w*)", "watch.fx"),
               ("wong", r"(?:wong|naptar[- ]?szinkron\w*)", "watch.calendar"),
               ("antman", r"(?:ant[- ]?man|beerkezo[- ]?figyelo\w*)", "watch.inbox"))


def watch_rules(text: str, s: str):
    """E3: a négy figyelő állapota / azonnali futtatása. Írni egyik sem tud – a „futtasd” is csak olvas."""
    from .router import Route

    def R(name, args=None):
        return Route("intent", name, args or {}, 1, 0.92)
    s = s.strip()
    if re.fullmatch(r"(?:mi (?:a )?|mutasd (?:a )?)?(?:figyelok|figyelo ugynokok)(?: allapota)?(?: most)?\s*[?.!]*|"
                    r"mit (?:csinalnak|latnak) a figyelok\s*[?.!]*", s):
        return R("watch.status")
    if re.fullmatch(r"(?:szinkronizald|frissitsd) a (?:kulso )?naptar(?:ak)?at\s*(?:most)?\s*[.!]*", s):
        return R("watch.calendar", {"now": "1"})
    for _aid, rx, tool in WATCH_NAMES:
        if re.fullmatch(r"(?:mi (?:a |az )?|mutasd (?:a |az )?)?" + rx + r"(?: allapota| mit lat| mit talalt)?\s*[?.!]*", s):
            return R(tool)
        if re.fullmatch(r"(?:futtasd|inditsd|nezd at) (?:most )?(?:a |az )?" + rx + r"(?:t|et)?\s*(?:most)?\s*[.!]*", s):
            return R(tool, {"now": "1"} if tool != "watch.inbox" else {})
    return None
