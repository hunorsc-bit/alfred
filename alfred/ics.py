"""Naptárfájlok (iCalendar) olvasása: események, ismétlődések, időzónák. Külső csomag nélkül."""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta, timezone, tzinfo
from functools import lru_cache
from zoneinfo import ZoneInfo

HETNAP = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
KORLAT = 4000


def sorok(szoveg: str) -> list[tuple[str, dict, str]]:
    ki = []
    for s in re.sub(r"\r?\n[ \t]", "", szoveg).splitlines():
        m = re.match(r'([\w-]+)((?:;[\w-]+=(?:"[^"]*"|[^;:"]*))*):(.*)', s, re.S)
        if m:
            ki.append((m[1].upper(), {k.upper(): v.strip('"') for k, v in re.findall(r';([\w-]+)=("[^"]*"|[^;:"]*)', m[2])}, m[3]))
    return ki


def _szoveg(s: str) -> str:
    return re.sub(r"\\(.)", lambda m: "\n" if m[1] in "nN" else m[1], s).strip()


def _nyers_ido(s: str) -> datetime:
    return datetime.strptime(s.rstrip("Z"), "%Y%m%dT%H%M%S" if "T" in s else "%Y%m%d")


def szabaly(s: str) -> dict:
    return {k.upper(): v for k, _, v in (r.partition("=") for r in s.split(";")) if v}


def _honap_napjai(ev: int, ho: int, r: dict, alap: int) -> list[int]:
    utolso = (date(ev + ho // 12, ho % 12 + 1, 1) - timedelta(days=1)).day
    if "BYMONTHDAY" in r:
        return sorted({n if n > 0 else utolso + 1 + n for n in map(int, r["BYMONTHDAY"].split(","))} & set(range(1, utolso + 1)))
    if "BYDAY" in r:
        ki = set()
        for sorszam, nap in re.findall(r"([+-]?\d*)([A-Z]{2})", r["BYDAY"]):
            jok = [d for d in range(1, utolso + 1) if date(ev, ho, d).weekday() == HETNAP.index(nap)]
            if sorszam:
                i = int(sorszam)
                jok = jok[i - 1:i] if i > 0 else (jok[i:][:1] if -i <= len(jok) else [])
            ki |= set(jok)
        ki = sorted(ki)
        if "BYSETPOS" in r:
            ki = sorted({ki[p - 1 if p > 0 else p] for p in map(int, r["BYSETPOS"].split(",")) if abs(p) <= len(ki)})
        return ki
    return [alap] if alap <= utolso else []


def ismetlodesek(kezd: datetime, r: dict, vege: datetime, eddig: datetime | None = None):
    """A sorozat helyi idejű kezdetei a „vege” időpontig."""
    lep, darab = max(1, int(r.get("INTERVAL", 1))), int(r.get("COUNT", 0))
    fajta, honapok = r.get("FREQ", ""), [int(x) for x in r["BYMONTH"].split(",")] if "BYMONTH" in r else []
    napok = [HETNAP.index(x[-2:]) for x in r["BYDAY"].split(",")] if "BYDAY" in r else []
    ido, n = kezd.time(), 0
    for i in range(KORLAT):
        if fajta == "DAILY":
            jelolt = [kezd.date() + timedelta(days=i * lep)]
            elso = jelolt[0]
            jelolt = [d for d in jelolt if (not napok or d.weekday() in napok)]
        elif fajta == "WEEKLY":
            elso = kezd.date() - timedelta(days=kezd.weekday()) + timedelta(weeks=i * lep)
            jelolt = [elso + timedelta(days=d) for d in sorted(napok or [kezd.weekday()])]
        elif fajta == "MONTHLY":
            k = kezd.month - 1 + i * lep
            ev, ho = kezd.year + k // 12, k % 12 + 1
            elso, jelolt = date(ev, ho, 1), [date(ev, ho, d) for d in _honap_napjai(ev, ho, r, kezd.day)]
        elif fajta == "YEARLY":
            ev = kezd.year + i * lep
            elso, jelolt = date(ev, 1, 1), [date(ev, ho, d) for ho in sorted(honapok or [kezd.month]) for d in _honap_napjai(ev, ho, r, kezd.day)]
        else:
            yield kezd
            return
        if datetime.combine(elso, ido) > vege:
            return
        for d in jelolt:
            t = datetime.combine(d, ido)
            if t < kezd or honapok and d.month not in honapok:
                continue
            if eddig and t > eddig:
                return
            n += 1
            if t <= vege:
                yield t
            if darab and n >= darab:
                return


class _Zona(tzinfo):
    """Időzóna a naptárfájl saját leírásából. A Windowson nincs beépített időzóna-adatbázis."""

    def __init__(self, reszek: list[tuple[datetime, timedelta, dict]]):
        self.reszek = reszek

    def utcoffset(self, t):
        return self._eltolas(t.replace(tzinfo=None))

    @lru_cache(maxsize=4096)
    def _eltolas(self, t: datetime) -> timedelta:
        jo = None
        for kezd, elt, r in self.reszek:
            utolso = max((x for x in ismetlodesek(kezd, r, t)), default=None) if r else (kezd if kezd <= t else None)
            if utolso and (jo is None or utolso > jo[0]):
                jo = (utolso, elt)
        return jo[1] if jo else self.reszek[0][1]

    def fromutc(self, t):
        n = t.replace(tzinfo=None)
        return (n + self._eltolas(n + self._eltolas(n))).replace(tzinfo=self)

    def dst(self, t):
        return None

    def tzname(self, t):
        return None


def _zonak(ss: list) -> dict[str, tzinfo]:
    ki, nev, reszek, resz = {}, None, [], None
    for k, _, v in ss:
        if (k, v) == ("BEGIN", "VTIMEZONE"):
            nev, reszek = None, []
        elif k == "TZID" and resz is None:
            nev = nev or v
        elif k == "BEGIN" and v in ("STANDARD", "DAYLIGHT"):
            resz = {}
        elif resz is not None and k in ("DTSTART", "RRULE", "TZOFFSETTO"):
            resz[k] = v
        elif k == "END" and v in ("STANDARD", "DAYLIGHT") and resz:
            o = resz.get("TZOFFSETTO", "+0000")
            elt = timedelta(hours=int(o[1:3]), minutes=int(o[3:5])) * (-1 if o[0] == "-" else 1)
            reszek.append((_nyers_ido(resz["DTSTART"]), elt, szabaly(resz.get("RRULE", ""))))
            resz = None
        elif (k, v) == ("END", "VTIMEZONE") and nev and reszek:
            ki[nev] = _Zona(reszek)
    return ki


def _zona(nev: str | None, zonak: dict) -> tzinfo | None:
    if not nev:
        return None
    try:
        return ZoneInfo(nev)
    except Exception:  # nincs időzóna-adatbázis, vagy egyedi név
        return zonak.get(nev)


def esemenyek(szoveg: str, tol: float, ig: float) -> list[dict]:
    """A [tol, ig) időszakba eső események, az ismétlődők kibontva."""
    ss = sorok(szoveg)
    zonak, nyers, e, melyseg = _zonak(ss), [], None, 0
    for k, p, v in ss:
        if k == "BEGIN":
            if v == "VEVENT":
                e, melyseg = {"EXDATE": []}, 0
            elif e is not None:
                melyseg += 1  # riasztás az eseményen belül
        elif k == "END":
            if v == "VEVENT" and e:
                nyers.append(e)
                e = None
            elif e is not None:
                melyseg -= 1
        elif e is not None and not melyseg:
            if k == "EXDATE":
                e[k] += [(p, x) for x in v.split(",")]
            else:
                e.setdefault(k, (p, v))

    def ido(par: tuple[dict, str]) -> tuple[datetime, tzinfo | None, bool]:
        p, v = par
        return _nyers_ido(v), timezone.utc if v.endswith("Z") else _zona(p.get("TZID"), zonak), "T" not in v

    def mp(t: datetime, z: tzinfo | None) -> float:
        return t.replace(tzinfo=z).timestamp() if z else t.timestamp()  # zóna nélkül: a gép helyi ideje

    atirt = {(x["UID"][1], mp(*ido(x["RECURRENCE-ID"])[:2])) for x in nyers if "RECURRENCE-ID" in x and "UID" in x}
    ki = []
    for x in nyers:
        if "DTSTART" not in x or x.get("STATUS", ({}, ""))[1] == "CANCELLED":
            continue
        kezd, z, egesz = ido(x["DTSTART"])
        if "DTEND" in x:
            v, vz, _ = ido(x["DTEND"])
            hossz = mp(v, vz) - mp(kezd, z)
        elif m := re.fullmatch(r"P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", x.get("DURATION", ({}, "-"))[1]):
            hossz = sum(int(g or 0) * s for g, s in zip(m.groups(), (604800, 86400, 3600, 60, 1)))
        else:
            hossz = 86400 if egesz else 0
        uid = x.get("UID", ({}, ""))[1]
        kezdetek = [kezd]
        if "RRULE" in x and "RECURRENCE-ID" not in x:
            r = szabaly(x["RRULE"][1])
            eddig = None
            if u := r.get("UNTIL"):
                eddig = _nyers_ido(u) if "T" in u else _nyers_ido(u) + timedelta(days=1, seconds=-1)
                if u.endswith("Z"):
                    eddig = datetime.fromtimestamp(eddig.replace(tzinfo=timezone.utc).timestamp(), z).replace(tzinfo=None)
            kihagy = {mp(*ido(k)[:2]) for k in x["EXDATE"]}
            vege = datetime.fromtimestamp(ig, z).replace(tzinfo=None)
            kezdetek = [t for t in ismetlodesek(kezd, r, vege, eddig) if mp(t, z) not in kihagy and (uid, mp(t, z)) not in atirt]
        for t in kezdetek:
            a = mp(t, z)
            if a < ig and (a + hossz > tol or hossz == 0 and a >= tol):
                ki.append({"uid": uid, "cim": _szoveg(x.get("SUMMARY", ({}, "Névtelen esemény"))[1]) or "Névtelen esemény",
                           "hely": _szoveg(x.get("LOCATION", ({}, ""))[1]), "kezd": a, "veg": a + hossz, "egesz_nap": egesz})
    return sorted(ki, key=lambda k: (not k["egesz_nap"], k["kezd"]))


def _vedett(s: str) -> str:
    return re.sub(r"([\\;,])", r"\\\1", " ".join(s.split()))


def keszit(uid: str, cim: str, kezd: float, veg: float, most: float, riaszt_perc: int | None = 0, hely: str = "") -> str:
    def u(t: float) -> str:
        return datetime.fromtimestamp(t, timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    s = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Alfred//HU", "BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{u(most)}",
         f"DTSTART:{u(kezd)}", f"DTEND:{u(veg)}", f"SUMMARY:{_vedett(cim)}"]
    if hely:
        s.append(f"LOCATION:{_vedett(hely)}")
    if riaszt_perc is not None:
        s += ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_vedett(cim)}", f"TRIGGER:-PT{riaszt_perc}M", "END:VALARM"]
    s += ["END:VEVENT", "END:VCALENDAR", ""]
    ki = []
    for sor in s:  # 75 bájtnál hosszabb sort tördelni kell, karakter közepén soha
        darab = ""
        for c in sor:
            if len((darab + c).encode()) > 73:
                ki.append(darab)
                darab = " "
            darab += c
        ki.append(darab)
    return "\r\n".join(ki)
