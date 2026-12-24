"""Magyar időpont a mondatból: „holnap 9-kor”, „pénteken délután fél 4-kor”, „20 perc múlva”, „jan. 5-én 8:30-kor”."""

from __future__ import annotations

import re
from datetime import datetime, timedelta

HET = ["hetfo", "kedd", "szerda", "csutortok", "pentek", "szombat", "vasarnap"]
_NAPRAG = r"(?:hetfon?|kedden?|szerdan?|csutortok(?:on)?|pentek(?:en)?|szombat(?:on)?|vasarnap)"
_HO = r"(?:jan|feb|mar|apr|maj|jun|jul|aug|sze|okt|nov|dec)"
_HOSORREND = ["jan", "feb", "mar", "apr", "maj", "jun", "jul", "aug", "sze", "okt", "nov", "dec"]
_SZO = {"egy": 1, "ketto": 2, "ket": 2, "harom": 3, "negy": 4, "ot": 5, "hat": 6, "het": 7, "nyolc": 8, "kilenc": 9, "tiz": 10,
        "tizenegy": 11, "tizenketto": 12, "tizenket": 12, "tizenot": 15, "husz": 20, "harminc": 30}
_N = r"(?:\d{1,3}|" + "|".join(sorted(_SZO, key=len, reverse=True)) + ")"
_NAPSZAK = r"(?:hajnal(?:ban|i)?|reggel|delelott|delutan|este|ejjel)"

RELATIV = re.compile(rf"\b(?:(?P<fel>fel|masfel|negyed|haromnegyed)|(?P<n>{_N}))\s+(?P<e>perc|ora|nap|het)\s+mulva\b")
NAP = re.compile(rf"\b(?:(?P<rel>ma|holnaputan|holnap)|(?P<jovo>jovo\s+(?:heten\s+)?|kovetkezo\s+)?(?P<het>{_NAPRAG})"
                 rf"|(?:(?P<ev>20\d\d)\.?\s+)?(?P<ho>{_HO})[a-z]*\.?\s+(?P<napja>\d{{1,2}})(?:\.|-?(?:an|en|jen|jan|ere|ara|ig))?"
                 rf"|(?P<iso>20\d\d-\d\d-\d\d))(?![\w-])")
ORA = re.compile(rf"\b(?:(?P<szak>{_NAPSZAK})\s+)?(?:(?P<tort>fel|negyed|haromnegyed)\s+(?P<to>{_N})(?:\s*-?kor|\s+orakor)?(?![\w:])"
                 rf"|(?P<o>\d{{1,2}})[:.](?P<p>[0-5]\d)(?:\s*-?(?:kor|ra|re|tol|ig))?(?![\w.:])"
                 rf"|(?P<o2>{_N})(?:\s*-?kor|\s+orakor|\s+orara|\s+ora(?=\s|$))(?![\w])|(?P<del>delben)|(?P<ejfel>ejfelkor))")
CSAKSZAK = re.compile(rf"\b(?P<szak>{_NAPSZAK})\b")
SZAKORA = {"hajnal": 5, "reggel": 8, "delelott": 10, "delutan": 15, "este": 19, "ejjel": 22}


class Elmult(ValueError):
    pass


def _szam(s: str) -> int:
    return int(s) if s.isdigit() else _SZO[s]


def _szak(s: str | None) -> str:
    return next((k for k in SZAKORA if s and s.startswith(k)), "")


def ertelmez(h: str, most: datetime) -> tuple[datetime, list[tuple[int, int]], bool] | None:
    """A hajtott (kisbetűs, ékezet nélküli) mondatból az időpont, a hozzá tartozó szövegrészek és hogy volt-e óra megadva."""
    if m := RELATIV.search(h):
        n = {"fel": .5, "masfel": 1.5, "negyed": .25, "haromnegyed": .75}[m["fel"]] if m["fel"] else _szam(m["n"])
        t = most + timedelta(minutes=n * {"perc": 1, "ora": 60, "nap": 1440, "het": 10080}[m["e"]])
        return t.replace(second=0, microsecond=0), [m.span()], True

    n, o = NAP.search(h), ORA.search(h)
    if o and n and o.start() < n.end() and n.start() < o.end():  # „5-én” ne legyen óra is
        o = ORA.search(h, n.end())
    szak = CSAKSZAK.search(h) if not o else None
    if not n and not o:
        return None
    reszek = [x.span() for x in (n, o, szak) if x]

    ora, perc, van_szak = 9, 0, _szak(o["szak"]) if o else ""
    if o:
        if o["del"] or o["ejfel"]:
            ora = 12 if o["del"] else 0
        elif o["tort"]:
            egesz = _szam(o["to"]) - 1
            ora, perc = (egesz if egesz > 0 else 12), {"fel": 30, "negyed": 15, "haromnegyed": 45}[o["tort"]]
        else:
            ora, perc = _szam(o["o"] or o["o2"]), int(o["p"] or 0)
        if ora > 23:
            return None
        if van_szak in ("delutan", "este") and ora < 12 or van_szak == "ejjel" and 9 <= ora < 12:
            ora += 12
    elif szak:
        ora = SZAKORA[_szak(szak["szak"])]

    def ekkor(d) -> datetime:
        return datetime(d.year, d.month, d.day, ora, perc)

    ma = most.date()
    delutanra = bool(o) and not van_szak and 1 <= ora <= 11 and not (o["o"] and len(o["o"]) == 2)
    if delutanra and ora <= 5:
        ora += 12  # napszak nélkül a „3-kor” délután három; hajnalhoz azt is ki kell mondani
    if not n:
        t = ekkor(ma)
        if t <= most and delutanra and ora == 6:
            t += timedelta(hours=12)
        return (t if t > most else t + timedelta(days=1)), reszek, True
    if n["rel"]:
        t = ekkor(ma + timedelta(days={"ma": 0, "holnap": 1, "holnaputan": 2}[n["rel"]]))
        if t <= most and delutanra:
            t += timedelta(hours=12)  # „ma 5-kor” délután kettőkor ötöt jelent, nem hajnalt
    elif n["het"]:
        cel = next(i for i, x in enumerate(HET) if n["het"].startswith(x[:5]))
        if n["jovo"]:
            t = ekkor(ma + timedelta(days=7 - ma.weekday() + cel))
        else:
            t = ekkor(ma + timedelta(days=(cel - ma.weekday()) % 7))
            if t <= most:
                t += timedelta(days=7)
    else:
        try:
            if n["iso"]:
                t = ekkor(datetime.strptime(n["iso"], "%Y-%m-%d"))
            else:
                ho = _HOSORREND.index(n["ho"]) + 1
                t = ekkor(datetime(int(n["ev"] or ma.year), ho, int(n["napja"])))
                if t <= most and not n["ev"]:
                    t = ekkor(datetime(ma.year + 1, ho, int(n["napja"])))
        except ValueError:
            return None
    if t <= most:
        raise Elmult("Ez az időpont már elmúlt.")
    return t, reszek, bool(o)


_ELEJE = re.compile(r"^(?:[\s:,.–-]|(?:arra|ra|re|hogy|a|az|engem|nekem|meg|fogok|kell)\b(?=[\s,:]))+")


def kiemel(szoveg: str, h: str, reszek: list[tuple[int, int]]) -> str:
    """A mondat az időpont nélkül. A szöveg és a hajtott alak hossza megegyezik."""
    ki, hol = [], 0
    for a, b in sorted(reszek):
        ki.append((szoveg[hol:a], h[hol:a]))
        hol = b
    ki.append((szoveg[hol:], h[hol:]))
    e, hh = "".join(x[0] for x in ki), "".join(x[1] for x in ki)
    if m := _ELEJE.match(hh):
        e = e[m.end():]
    return re.sub(r"\s+", " ", e).strip(" ,.:;–-„”\"")
