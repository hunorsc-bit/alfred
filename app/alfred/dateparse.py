"""Magyar dátum/idő kifejezések értelmezése (kóddal, nem LLM-mel).

parse("holnap 14:00-kor hívjam Pétert", now) -> Parsed(when=..., rest="hívjam Pétert", ...)
"""

import re
from dataclasses import dataclass
from datetime import datetime, date, time, timedelta
from typing import Optional

from .text import fold

MONTHS = [("januar", 1), ("februar", 2), ("marcius", 3), ("aprilis", 4),
          ("majus", 5), ("junius", 6), ("julius", 7), ("augusztus", 8),
          ("szeptember", 9), ("oktober", 10), ("november", 11), ("december", 12)]
MONTH_RE = "(" + "|".join(m for m, _ in MONTHS) + ")"
MONTH_NUM = dict(MONTHS)
WEEKDAYS = [("hetfo", 0), ("kedd", 1), ("szerd", 2), ("csutortok", 3),
            ("pentek", 4), ("szombat", 5), ("vasarnap", 6)]
WD_RE = "(" + "|".join(w for w, _ in WEEKDAYS) + r")\w*"
WD_NUM = dict(WEEKDAYS)
WD_NAMES = ["hétfő", "kedd", "szerda", "csütörtök", "péntek", "szombat", "vasárnap"]
NUMW = {"egy": 1, "ket": 2, "ketto": 2, "harom": 3, "negy": 4, "ot": 5, "hat": 6,
        "het": 7, "nyolc": 8, "kilenc": 9, "tiz": 10, "tizenot": 15, "husz": 20,
        "harminc": 30}
HOUR = r"(2[0-3]|[01]?\d)"
SUFFIX = r"(?:-(?:kor|re|ra|ig|tol|en|an|ei|ere|ara))?"
DAYPART_DEFAULT = {"reggel": (8, 0), "delelott": (10, 0), "delutan": (15, 0),
                   "este": (19, 0)}


@dataclass
class Parsed:
    when: Optional[datetime]
    rest: str
    has_date: bool = False
    has_time: bool = False

    @property
    def found(self) -> bool:
        return self.when is not None


class _Buf:
    def __init__(self, s: str):
        self.orig = s
        self.c = list(fold(s))
        self.blank = set()

    def text(self) -> str:
        return "".join(self.c)

    def search(self, pat: str):
        m = re.search(pat, self.text())
        if m:
            for i in range(m.start(), m.end()):
                self.c[i] = " "
                self.blank.add(i)
        return m

    def rest(self) -> str:
        s = "".join(" " if i in self.blank else ch for i, ch in enumerate(self.orig))
        s = re.sub(r"\s+", " ", s).strip()
        return s.strip(" ,.;:-–")


def _num(tok: str) -> int:
    return int(tok) if tok.isdigit() else NUMW[tok]


def parse(text: str, now: Optional[datetime] = None) -> Parsed:
    now = now or datetime.now()
    today = now.date()
    b = _Buf(text)

    # --- relatív: "15 perc múlva", "2 óra múlva", "fél óra múlva"
    m = b.search(r"\bfel\s*ora\s*mulva\b")
    if m:
        return Parsed(now + timedelta(minutes=30), b.rest(), True, True)
    nums = "|".join(["\\d+"] + sorted(NUMW, key=len, reverse=True))
    m = b.search(rf"(?<!\w)({nums})\s*(perc|ora|nap)\s*mulva\b")
    if m:
        n, unit = _num(m.group(1)), m.group(2)
        delta = {"perc": timedelta(minutes=n), "ora": timedelta(hours=n),
                 "nap": timedelta(days=n)}[unit]
        return Parsed(now + delta, b.rest(), True, True)

    # --- dátum
    d: Optional[date] = None
    m = b.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b")
    if m:
        d = _safe_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    if d is None:
        m = b.search(r"\b(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\.?")
        if m:
            d = _safe_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    if d is None:
        m = b.search(rf"(?<![\d:.])(\d{{1,2}})\.?\s+{MONTH_RE}\w*\b")
        if m:
            d = _year_for(MONTH_NUM[m.group(2)], int(m.group(1)), today)
    if d is None:
        m = b.search(rf"\b(?:(\d{{4}})\.?\s*)?{MONTH_RE}\w*\.?\s+(\d{{1,2}}){SUFFIX}(?![:\d])")
        if m:
            if m.group(1):
                d = _safe_date(int(m.group(1)), MONTH_NUM[m.group(2)], int(m.group(3)))
            else:
                d = _year_for(MONTH_NUM[m.group(2)], int(m.group(3)), today)
    if d is None:
        m = b.search(r"(?<![\d:])(\d{1,2})\.\s*(\d{1,2})\.(?!\d)")
        if m:
            d = _year_for(int(m.group(1)), int(m.group(2)), today)
    if d is None:
        if b.search(r"\btegnap\w*"):
            d = today - timedelta(days=1)
        elif b.search(r"\bholnaputan\w*"):
            d = today + timedelta(days=2)
        elif b.search(r"\bholnap\w*"):
            d = today + timedelta(days=1)
        elif b.search(r"\b(?:mama|ma)\b"):
            d = today
    if d is None:
        nextw = b.search(r"\b(?:jovo|kovetkezo)\s+het(?:en)?\b")
        m = b.search(rf"\b{WD_RE}\b")
        if m:
            wd = WD_NUM[m.group(1)]
            if nextw:
                d = today + timedelta(days=7 - today.weekday()) + timedelta(days=wd)
            else:
                ahead = (wd - today.weekday()) % 7 or 7
                d = today + timedelta(days=ahead)
                b.search(r"\b(?:jovo|kovetkezo)\b")
        elif nextw:
            d = today + timedelta(days=7 - today.weekday())

    # --- időpont
    t: Optional[time] = None
    pm = False
    m = b.search(rf"\b(reggel|delelott|delutan|este|ejjel)\w*\s+{HOUR}(?::(\d{{2}}))?{SUFFIX}\b")
    if m:
        t = _mk(int(m.group(2)), int(m.group(3) or 0), m.group(1) in ("delutan", "este"))
    if t is None:
        m = b.search(rf"\b{HOUR}:(\d{{2}}){SUFFIX}")
        if m:
            t = _mk(int(m.group(1)), int(m.group(2)))
    if t is None:
        m = b.search(rf"\bfel\s+{HOUR}{SUFFIX}\b")
        if m:
            t = ("half", int(m.group(1)), 30)
    if t is None:
        m = b.search(rf"\bharomnegyed\s+{HOUR}{SUFFIX}\b")
        if m:
            t = ("half", int(m.group(1)), 45)
    if t is None:
        m = b.search(rf"\b{HOUR}\s*(?:orakor|oraig|ora|-kor|-re|-ra|kor)\b"
                     r"(?:\s*(\d{1,2})\s*perc)?")
        if m:
            h0 = int(m.group(1))
            t = _mk(h0, int(m.group(2) or 0), 1 <= h0 <= 6)  # "3 órakor" -> 15:00
    if t is None and b.search(r"\bdelben\b"):
        t = time(12, 0)
    pm_m = b.search(r"\b(delutan|este)\w*")
    if pm_m:
        pm = True
    am_m = b.search(r"\b(reggel|delelott)\w*")
    if isinstance(t, tuple):  # "fél 3" -> 2:30
        _, h, mi = t
        h = (h - 1) % 24
        if (pm or 1 <= h <= 6) and h < 12:
            h += 12
        t = time(h, mi)
    elif t is not None and pm and t.hour < 12 and not m_has_daypart_prefix(text):
        t = time(t.hour + 12, t.minute)
    if t is None:
        word = pm_m.group(1) if pm_m else (am_m.group(1) if am_m else None)
        if word in DAYPART_DEFAULT:
            h, mi = DAYPART_DEFAULT[word]
            t = time(h, mi)

    if d is None and t is None:
        return Parsed(None, text.strip(), False, False)

    has_date = d is not None
    if d is None:
        d = today
    when = datetime.combine(d, t or time(0, 0))
    if not has_date and when <= now:
        when += timedelta(days=1)
    return Parsed(when, b.rest(), has_date, t is not None)


def m_has_daypart_prefix(text: str) -> bool:
    return bool(re.search(r"(?:reggel|delelott|delutan|este|ejjel)\s+\d", fold(text)))


def _mk(h: int, mi: int, pm: bool = False) -> time:
    if pm and h < 12:
        h += 12
    return time(h % 24, min(mi, 59))


def _safe_date(y: int, mo: int, d: int) -> Optional[date]:
    try:
        return date(y, mo, d)
    except ValueError:
        return None


def _year_for(month: int, day: int, today: date) -> Optional[date]:
    d = _safe_date(today.year, month, day)
    if d is None:
        return None
    if d < today:
        d = _safe_date(today.year + 1, month, day) or d
    return d


def human(when: datetime, now: Optional[datetime] = None, has_time: bool = True) -> str:
    now = now or datetime.now()
    diff = (when.date() - now.date()).days
    names = {0: "ma", 1: "holnap", 2: "holnapután"}
    if diff in names:
        day = names[diff]
    else:
        day = f"{when.year}. {when.month:02d}. {when.day:02d}. ({WD_NAMES[when.weekday()]})"
    if has_time and (when.hour or when.minute):
        return f"{day} {when:%H:%M}"
    return day
