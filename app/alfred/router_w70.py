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
