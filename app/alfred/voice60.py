"""6.0 (G5) Hang: szabad időpont, foglalás koppintásos jóváhagyással, félbeszakítás gombbal, visszakérdezés.

- „Van szabad időpontom kedden?” → a nap szabad sávjai munkaidőben (8–18), a Tervező blokkjai, a naptár eseményei és a
  külső (iCal/CalDAV) naptár alapján. Rövid, felolvasható válasz.
- Foglalás (`calendar.book`): mindig előnézet + jóváhagyás (confirm). Hangból a „igen” nem hagy jóvá (core) – koppintás kell
  a felületen vagy a telefonon; a felület egy jóváhagyó sávot mutat, a telefon értesítést kap (részletek nélkül).
- Félbeszakítás: csak gombbal (fülhallgató-gomb / koppintás / F9). Felolvasás közben nincs „hangra figyelés”.
- Visszakérdezés: ha a beszédfelismerés bizonytalan (alacsony token-valószínűség, tipikus whisper-hallucináció, túl rövid
  vagy ismétlődő szöveg), nem hajtjuk végre, hanem visszakérdezünk.
"""
import re
from datetime import datetime, date, timedelta

from .text import fold

WORK_FROM, WORK_TO = 8 * 60, 18 * 60
DAYPART = {"reggel": (7 * 60, 10 * 60), "delelott": (8 * 60, 12 * 60), "delben": (11 * 60, 14 * 60),
           "delutan": (12 * 60, 18 * 60), "este": (17 * 60, 21 * 60)}
WD = ["hétfő", "kedd", "szerda", "csütörtök", "péntek", "szombat", "vasárnap"]
MONTHS = ["január", "február", "március", "április", "május", "június", "július", "augusztus", "szeptember", "október",
          "november", "december"]
CONF_MIN = 0.60
HALLUCINATIONS = ("feliratok", "felirat", "amara.org", "koszonom a figyelmet", "koszonom, hogy megnezted",
                  "koszonom szepen a figyelmet", "iratkozz fel", "zene", "taps", "nevetes", "subtitles", "thank you for watching")


def _m(hm: str) -> int:
    h, m = str(hm).split(":")[:2]
    return int(h) * 60 + int(m)


def _hm(n: int) -> str:
    return f"{n // 60:d}:{n % 60:02d}"


def _hhmm(n: int) -> str:
    return f"{n // 60:02d}:{n % 60:02d}"


def day_label(d: date, today: date) -> str:
    rel = {0: "ma", 1: "holnap", 2: "holnapután"}.get((d - today).days)
    base = f"{WD[d.weekday()]} ({MONTHS[d.month - 1]} {d.day}.)"
    return f"{rel}, {base}" if rel else base


def busy_intervals(items: list) -> list:
    iv = sorted((_m(i["start"]), _m(i["end"])) for i in items if i.get("kind") != "reminder" and not i.get("allday"))
    out = []
    for a, b in iv:
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def free_slots(items: list, frm=WORK_FROM, to=WORK_TO, min_len=30, not_before=None) -> list:
    """Szabad sávok [(kezdet, vég)] percben, legalább min_len hosszúak."""
    cur = frm
    if not_before is not None:
        cur = max(cur, -(-not_before // 15) * 15)              # következő negyedóra
    out = []
    for a, b in busy_intervals(items):
        if b <= cur:
            continue
        if a > cur and min(a, to) - cur >= min_len:
            out.append((cur, min(a, to)))
        cur = max(cur, b)
        if cur >= to:
            break
    if to - cur >= min_len:
        out.append((cur, to))
    return out


def assess(text: str, conf=None) -> tuple:
    """A felismert szöveg megbízhatósága. -> (bizonytalan?, ok)"""
    t = " ".join(str(text or "").split())
    f = fold(t)
    if len(re.sub(r"[^a-z]", "", f)) < 3:
        return True, "túl rövid"
    if conf is not None and conf < CONF_MIN:
        return True, f"alacsony felismerési bizonyosság ({round(conf * 100)}%)"
    if re.search(r"[\[\]♪*#]", t) or any(h in f for h in HALLUCINATIONS):
        return True, "tipikus félrehallás (zaj vagy csend)"
    words = re.findall(r"[a-z]+", f)
    if len(words) >= 6 and len(set(words)) <= len(words) / 3:
        return True, "ismétlődő szöveg"
    return False, ""


def parse_minutes(f: str) -> int:
    m = re.search(r"\b(\d{1,3})\s*perc", f)
    if m:
        return max(5, min(int(m.group(1)), 600))
    if re.search(r"\bfel\s*or", f):
        return 30
    if re.search(r"\bmasfel\s*or", f):
        return 90
    m = re.search(r"\b(\d{1,2})\s*or[aá]", f)
    if m:
        return int(m.group(1)) * 60
    if re.search(r"\b(?:egy|1)\s+(?:szabad\s+)?or", f):
        return 60
    if re.search(r"\b(?:ket|2)\s+(?:szabad\s+)?or", f):
        return 120
    return 0


class Calendar60:
    def __init__(self, planner, clock=datetime.now):
        self.pl, self.clock = planner, clock

    def free(self, day: date, minutes: int = 30, part: str = "") -> dict:
        today = self.clock().date()
        frm, to = DAYPART.get(part, (WORK_FROM, WORK_TO))
        items = [i for i in self.pl.items(day, 1) if i["day"] == day.isoformat()]
        nb = None
        if day == today:
            now = self.clock()
            nb = now.hour * 60 + now.minute
        slots = free_slots(items, frm, to, max(15, int(minutes or 30)), nb) if day >= today else []
        allday = [i["title"] for i in items if i.get("allday")]
        return {"day": day.isoformat(), "label": day_label(day, today), "slots": slots, "allday": allday,
                "busy": len([i for i in items if not i.get("allday") and i.get("kind") != "reminder"]),
                "minutes": int(minutes or 30), "part": part}

    @staticmethod
    def say(r: dict) -> str:
        lab = r["label"]
        lab = lab[0].upper() + lab[1:]
        if not r["slots"]:
            need = f" {r['minutes']} perces" if r["minutes"] > 30 else ""
            out = f"{lab}: nincs{need} szabad sávod" + (" ebben a napszakban." if r["part"] else " munkaidőben (8–18).")
        else:
            parts = [f"{_hm(a)}–{_hm(b)}" for a, b in r["slots"][:5]]
            out = f"{lab} szabad vagy: " + ", ".join(parts) + "."
            if len(r["slots"]) > 5:
                out += f" (és még {len(r['slots']) - 5} sáv)"
        if r["allday"]:
            out += " Egész napos: " + ", ".join(r["allday"][:3]) + "."
        return out

    def conflicts(self, day: date, start: int, end: int) -> list:
        items = [i for i in self.pl.items(day, 1) if i["day"] == day.isoformat() and not i.get("allday")
                 and i.get("kind") != "reminder"]
        return [i for i in items if _m(i["start"]) < end and _m(i["end"]) > start]

    def check_booking(self, title: str, day: date, start: int, end: int) -> dict:
        if end <= start:
            raise ValueError("a vége a kezdés után legyen")
        if datetime.combine(day, datetime.min.time()) + timedelta(minutes=start) < self.clock():
            raise ValueError("ez az időpont már elmúlt")
        cf = self.conflicts(day, start, end)
        alt = None
        if cf:
            for a, b in free_slots([i for i in self.pl.items(day, 1) if i["day"] == day.isoformat()],
                                   WORK_FROM, WORK_TO, end - start,
                                   (self.clock().hour * 60 + self.clock().minute) if day == self.clock().date() else None):
                alt = (a, a + (end - start))
                break
        return {"title": title, "day": day, "start": start, "end": end, "conflicts": cf, "alt": alt}

    def preview(self, title, day, start, end) -> str:
        c = self.check_booking(title, day, start, end)
        lab = day_label(day, self.clock().date())
        s = f"Foglalás a naptárba: {lab} {_hm(start)}–{_hm(end)} – „{title}”."
        if c["conflicts"]:
            s += "\n⚠ Ütközik: " + ", ".join(f"{i['title']} ({i['start']}–{i['end']})" for i in c["conflicts"][:3]) + "."
            if c["alt"]:
                s += f" Legközelebbi szabad sáv: {_hm(c['alt'][0])}–{_hm(c['alt'][1])}."
        s += "\nJóváhagyás csak koppintással vagy beírva (hangból nem)."
        return s


def _day_arg(s: str, clock) -> date:
    s = str(s or "").strip()
    if not s:
        return clock().date()
    try:
        return date.fromisoformat(s[:10])
    except ValueError:
        from .dateparse import parse
        p = parse(s, clock())
        if p.found:
            return p.when.date()
    raise ValueError(f"nem értem a napot: {s}")


def add_tools(tb, cal: "Calendar60", clock=datetime.now):
    from .tools import Tool, ToolError
    tb.cal60 = cal

    def t_free(day="", minutes=30, part=""):
        try:
            d = _day_arg(day, clock)
        except ValueError as e:
            raise ToolError(str(e))
        r = cal.free(d, int(minutes or 30), part if part in DAYPART else "")
        return {"text": Calendar60.say(r), "slots": [[_hhmm(a), _hhmm(b)] for a, b in r["slots"]], "day": r["day"]}

    def _args(title, day, start, end="", minutes=0):
        try:
            d = _day_arg(day, clock)
            st = _m(start)
            en = _m(end) if end else st + (int(minutes or 0) or 60)
        except (ValueError, IndexError) as e:
            raise ToolError(str(e) or "érvénytelen időpont")
        title = " ".join(str(title or "").split())[:120] or "Foglalás"
        return title, d, st, en

    def t_book(title, day, start, end="", minutes=0):
        title, d, st, en = _args(title, day, start, end, minutes)
        try:
            c = cal.check_booking(title, d, st, en)
        except ValueError as e:
            raise ToolError(str(e))
        if c["conflicts"]:
            alt = f" Legközelebbi szabad sáv: {_hm(c['alt'][0])}–{_hm(c['alt'][1])}." if c["alt"] else ""
            raise ToolError("ütközik ezzel: " + ", ".join(i["title"] for i in c["conflicts"][:3]) + "." + alt)
        if en > 24 * 60:
            raise ToolError("a foglalás nem nyúlhat át a következő napra")
        ev = cal.pl.add_event(title, d.isoformat(), _hhmm(st), _hhmm(en))
        return {"text": f"Lefoglaltam: {day_label(d, clock().date())} {_hm(st)}–{_hm(en)} – „{title}”.", "event": ev["ref"]}

    def p_book(title, day, start, end="", minutes=0):
        title, d, st, en = _args(title, day, start, end, minutes)
        try:
            return cal.preview(title, d, st, en)
        except ValueError as e:
            return f"Nem foglalható: {e}"

    tb.add(Tool("calendar.free", "szabad időpontok egy napon munkaidőben (day?, minutes? 30, part? delelott/delutan/…)", "read",
                {"day": (str, False), "minutes": (int, False), "part": (str, False)}, t_free, sensitive=True))
    tb.add(Tool("calendar.book", "időpont foglalása a naptárba ütközésvizsgálattal – mindig jóváhagyással, hangból csak "
                "koppintással (title, day, start, end? vagy minutes?)", "write",
                {"title": (str, False), "day": (str, True), "start": (str, True), "end": (str, False), "minutes": (int, False)},
                t_book, confirm=True, preview=p_book))
