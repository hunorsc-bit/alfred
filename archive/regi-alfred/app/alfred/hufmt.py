"""Magyar formátumok (M6.2): dátum (2026. 12. 12.), szám (1 234,5), pénz (12 500 Ft), idő (9:05) – és
ugyanezek felolvasható alakja a hangválaszokhoz (Piper): „2026. 12. 12.” → „kétezer-huszonhat december tizenkettedike”.
"""
import re
from datetime import date as _date, datetime as _datetime

MONTHS = ["január", "február", "március", "április", "május", "június", "július", "augusztus", "szeptember",
          "október", "november", "december"]
DAYS = ["hétfő", "kedd", "szerda", "csütörtök", "péntek", "szombat", "vasárnap"]
SEP = " "                       # ezres elválasztó (szóköz); a tizedesjel vessző


# ---------------------------------------------------------------- írott alak
def num(x, dec=None) -> str:
    """1234.5 → „1 234,5”; dec: tizedesjegyek száma (None: ahány kell, legfeljebb 2)."""
    if x is None:
        return ""
    neg = x < 0
    x = abs(x)
    if dec is None:
        s = f"{x:.2f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(int(x))
    else:
        s = f"{x:.{dec}f}"
    whole, _, frac = s.partition(".")
    groups = []
    while len(whole) > 3:
        groups.insert(0, whole[-3:])
        whole = whole[:-3]
    groups.insert(0, whole)
    out = SEP.join(groups) + ("," + frac if frac else "")
    return ("−" if neg else "") + out


def money(x, cur: str = "Ft") -> str:
    return num(round(x) if cur == "Ft" else x, 0 if cur == "Ft" else 2) + " " + cur


def pct(x, dec: int = 0) -> str:
    return num(x, dec) + "%"


def date(d) -> str:
    """2026. 12. 12."""
    return f"{d.year}. {d.month:02d}. {d.day:02d}."


def date_long(d, weekday: bool = True) -> str:
    """2026. december 12., szombat"""
    s = f"{d.year}. {MONTHS[d.month - 1]} {d.day}."
    return s + (", " + DAYS[d.weekday()] if weekday else "")


def time(t) -> str:
    return f"{t.hour}:{t.minute:02d}"


def dt(d) -> str:
    return date(d) + (" " + time(d) if isinstance(d, _datetime) else "")


# ---------------------------------------------------------------- felolvasható alak
_ONES = ["", "egy", "kettő", "három", "négy", "öt", "hat", "hét", "nyolc", "kilenc"]
_ONES_C = ["", "egy", "két", "három", "négy", "öt", "hat", "hét", "nyolc", "kilenc"]     # összetételben
_TENS = ["", "tíz", "húsz", "harminc", "negyven", "ötven", "hatvan", "hetven", "nyolcvan", "kilencven"]
_TENS_C = ["", "tizen", "huszon", "harminc", "negyven", "ötven", "hatvan", "hetven", "nyolcvan", "kilencven"]


def _below_1000(n: int, compound: bool) -> str:
    h, r = divmod(n, 100)
    t, o = divmod(r, 10)
    s = ""
    if h:
        s += ("" if h == 1 else _ONES_C[h]) + "száz"
    if t:
        s += (_TENS_C[t] if o else _TENS[t])
    if o:
        s += (_ONES_C if compound else _ONES)[o]
    return s


def words(n: int) -> str:
    """Tőszámnév: 1234 → ezerkétszázharmincnégy, 2026 → kétezer-huszonhat, 1000000 → egymillió."""
    n = int(n)
    if n == 0:
        return "nulla"
    if n < 0:
        return "mínusz " + words(-n)
    orig = n
    scales = [(10 ** 9, "milliárd"), (10 ** 6, "millió"), (1000, "ezer")]
    parts = []
    for size, name in scales:
        q, n = divmod(n, size)
        if q:
            pre = _below_1000(q, True)
            if name == "ezer" and q == 1:
                pre = ""
            parts.append(pre + name)
    if n:
        parts.append(_below_1000(n, False))
    return ("-" if len(parts) > 1 and orig > 2000 else "").join(parts)          # 2000 fölött kötőjellel tagolva


_ORD_ONES = ["", "egyedike", "kettedike", "harmadika", "negyedike", "ötödike", "hatodika", "hetedike", "nyolcadika", "kilencedike"]
_ORD_DAY = {1: "elseje", 2: "másodika", 10: "tizedike", 20: "huszadika", 30: "harmincadika"}


def day_word(d: int) -> str:
    """A hónap napja: 1 → elseje, 12 → tizenkettedike, 21 → huszonegyedike."""
    if d in _ORD_DAY:
        return _ORD_DAY[d]
    t, o = divmod(d, 10)
    return _TENS_C[t] + _ORD_ONES[o]


def say_date(d) -> str:
    return f"{words(d.year)} {MONTHS[d.month - 1]} {day_word(d.day)}"


def say_time(h: int, m: int) -> str:
    return f"{words(h)} óra" + (f" {words(m)} perc" if m else "")


_DATE_RE = re.compile(r"\b(\d{4})\.\s?(\d{1,2})\.\s?(\d{1,2})\.?")
_DATE_LONG_RE = re.compile(r"\b(\d{4})\.\s(" + "|".join(MONTHS) + r")\s(\d{1,2})\.")
_TIME_RE = re.compile(r"\b([01]?\d|2[0-3]):([0-5]\d)\b(?:-(kor|ig|tól|től|ra|re))?")
_MONEY_RE = re.compile(r"(\d{1,3}(?:[ \u00a0]\d{3})+|\d+)(?:,(\d+))?\s?(Ft|HUF|forint|€|EUR)\b")
_PCT_RE = re.compile(r"(\d{1,3}(?:[ \u00a0]\d{3})+|\d+)(?:,(\d+))?\s?%")
_NUM_RE = re.compile(r"(?<![\d.,])(\d{1,3}(?:[ \u00a0]\d{3})+|\d+)(?:,(\d+))?(?![\d.])")


def _n(whole: str, frac) -> str:
    w = words(int(re.sub(r"[ \u00a0]", "", whole)))
    if frac:
        w += " egész " + words(int(frac)) + (" tized" if len(frac) == 1 else " század" if len(frac) == 2 else " ezred")
    return w


def speakable(text: str) -> str:
    """A számok, dátumok, időpontok, összegek és százalékok kiírása betűvel a felolvasáshoz."""
    t = str(text or "")

    def _d(m):
        try:
            return say_date(_date(int(m.group(1)), int(m.group(2)), int(m.group(3))))
        except ValueError:
            return m.group(0)
    t = _DATE_RE.sub(_d, t)
    t = _DATE_LONG_RE.sub(lambda m: f"{words(int(m.group(1)))} {m.group(2)} {day_word(int(m.group(3)))}"
                          if 1 <= int(m.group(3)) <= 31 else m.group(0), t)
    t = _TIME_RE.sub(lambda m: say_time(int(m.group(1)), int(m.group(2))) + (m.group(3) or ""), t)
    cur = {"Ft": "forint", "HUF": "forint", "forint": "forint", "€": "euró", "EUR": "euró"}
    t = _MONEY_RE.sub(lambda m: _n(m.group(1), m.group(2)) + " " + cur[m.group(3)], t)
    t = _PCT_RE.sub(lambda m: _n(m.group(1), m.group(2)) + " százalék", t)
    t = _NUM_RE.sub(lambda m: _n(m.group(1), m.group(2)), t)
    return t
