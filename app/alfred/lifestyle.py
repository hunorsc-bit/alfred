"""Hercules – szokások, napló, hangulat (7.0-A6 + B1). Minden helyben; külső AI-hoz, Telegramra nem megy.

- Szokás: név + heti cél (1–7). A „pipa” napi; a sorozat napi szokásnál egymást követő napok, heti célnál egymást
  követő teljesített hetek. A mai pipa hiánya még nem töri meg a sorozatot (a nap végéig pótolható).
- Napló: rövid, napos bejegyzések; „ezen a napon” a korábbi évek ugyanezen napjának bejegyzései.
- Hangulat: 1–5 pont, opcionális megjegyzéssel.
- Esti áttekintés (checkin.evening): CSAK kérésre – magától soha nem szól, nem ütemezhető értesítésként.
- A napló és a hangulat-megjegyzés szövege bekapcsolt mezőszintű titkosításnál (W1.12) titkosítva tárolódik;
  ezért a keresés Pythonban, visszafejtett szövegen fut. Az eszközök `sensitive` jelzésűek: külső modellnek nem mennek.
"""
import re
import unicodedata
from datetime import date, datetime, timedelta

SCHEMA = """
CREATE TABLE IF NOT EXISTS habits(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE,
  per_week INTEGER NOT NULL DEFAULT 7, created TEXT NOT NULL, archived INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS habit_checks(habit INTEGER NOT NULL, day TEXT NOT NULL, ts TEXT NOT NULL, PRIMARY KEY(habit, day));
CREATE TABLE IF NOT EXISTS journal(id INTEGER PRIMARY KEY, day TEXT NOT NULL, ts TEXT NOT NULL, text TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS journal_day ON journal(day);
CREATE TABLE IF NOT EXISTS mood_log(id INTEGER PRIMARY KEY, day TEXT NOT NULL, ts TEXT NOT NULL, score INTEGER NOT NULL,
  note TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS mood_day ON mood_log(day);
"""
MAX_HABITS = 30
MAX_TEXT = 2000
MAX_SCAN = 5000
MOODS = {1: "nagyon rossz", 2: "rossz", 3: "közepes", 4: "jó", 5: "nagyon jó"}


class LifeError(Exception):
    pass


def _fold(s):
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return " ".join("".join(c for c in s if not unicodedata.combining(c)).split())


def _day(v, today: date) -> date:
    """'ma' / 'tegnap' / 'tegnapelőtt' / ÉÉÉÉ-HH-NN → dátum; üres = ma."""
    f = _fold(v)
    if not f or f == "ma":
        return today
    if f == "tegnap":
        return today - timedelta(days=1)
    if f == "tegnapelott":
        return today - timedelta(days=2)
    try:
        d = date.fromisoformat(f[:10])
    except ValueError:
        raise LifeError("a nap: ma, tegnap, tegnapelőtt vagy ÉÉÉÉ-HH-NN")
    if d > today:
        raise LifeError("jövőbeli napra nem lehet bejegyezni")
    return d


class Lifestyle:
    def __init__(self, store, clock=datetime.now):
        self.store, self.db, self.clock = store, store.db, clock
        self.db.executescript(SCHEMA)
        self.db.commit()

    def today(self) -> date:
        return self.clock().date()

    def _ts(self):
        return self.clock().isoformat(timespec="seconds")

    # ---- W1.12 titkosítás (ha be van kapcsolva)
    def _box(self):
        b = getattr(self.store, "box", None)
        return b if (b is not None and b.enabled()) else None

    def _enc(self, text, field):
        b = self._box()
        return b.encrypt(text, field) if (b and text) else text

    def _dec(self, text, field):
        b = getattr(self.store, "box", None)
        if b is None or not text:
            return text
        try:
            return b.decrypt(text, field)
        except Exception:
            return "[titkosítva – a kulcs nem érhető el]"

    # ---- szokások
    def _habit_rows(self, archived=False):
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM habits WHERE archived=? ORDER BY id", (1 if archived else 0,)).fetchall()]

    def find(self, name) -> dict:
        f = _fold(name)
        if not f:
            raise LifeError("melyik szokás?")
        rows = self._habit_rows()
        f = re.sub(r"^(a|az)\s+", "", f)
        vs = [f] + [f[:-len(x)] for x in ("at", "et", "ot", "t") if f.endswith(x) and len(f) - len(x) >= 3]
        for v in vs:                                             # pontos egyezés, tárgyragos alakkal is („a sétát”)
            for r in rows:
                if _fold(r["name"]) == v:
                    return r
        hit = [r for r in rows if any(_fold(r["name"]).startswith(v) or v in _fold(r["name"]) for v in vs)]
        if len(hit) == 1:
            return hit[0]
        if len(hit) > 1:
            raise LifeError("több szokás illik rá: " + ", ".join(r["name"] for r in hit))
        raise LifeError(f"nincs ilyen szokás: {name}" + (" (meglévők: " + ", ".join(r["name"] for r in rows) + ")" if rows else ""))

    def add_habit(self, name, per_week=7) -> dict:
        name = " ".join(str(name or "").split())[:60]
        if not name:
            raise LifeError("a szokás neve üres")
        try:
            per_week = int(per_week or 7)
        except (TypeError, ValueError):
            raise LifeError("a heti cél 1 és 7 közötti szám")
        if not 1 <= per_week <= 7:
            raise LifeError("a heti cél 1 és 7 közötti szám")
        old = self.db.execute("SELECT * FROM habits WHERE name=?", (name,)).fetchone()
        if old and not old["archived"]:
            raise LifeError(f"már van ilyen szokás: {old['name']}")
        if not old and len(self._habit_rows()) >= MAX_HABITS:
            raise LifeError(f"legfeljebb {MAX_HABITS} aktív szokás")
        with self.db.lock:
            if old:                                              # archivált visszahozása: a régi pipák megmaradnak
                self.db.execute("UPDATE habits SET archived=0, per_week=? WHERE id=?", (per_week, old["id"]))
            else:
                self.db.execute("INSERT INTO habits(name, per_week, created) VALUES(?,?,?)", (name, per_week, self._ts()))
            self.db.commit()
        return self.find(name)

    def archive(self, name) -> dict:
        h = self.find(name)
        with self.db.lock:
            self.db.execute("UPDATE habits SET archived=1 WHERE id=?", (h["id"],))
            self.db.commit()
        return h

    def check(self, name, day="", undo=False) -> dict:
        h = self.find(name)
        d = _day(day, self.today()).isoformat()
        with self.db.lock:
            if undo:
                n = self.db.execute("DELETE FROM habit_checks WHERE habit=? AND day=?", (h["id"], d)).rowcount
            else:
                n = self.db.execute("INSERT OR IGNORE INTO habit_checks(habit, day, ts) VALUES(?,?,?)",
                                    (h["id"], d, self._ts())).rowcount
            self.db.commit()
        return dict(self.status(h), day=d, changed=bool(n))

    def _days(self, hid) -> set:
        return {r[0] for r in self.db.execute("SELECT day FROM habit_checks WHERE habit=?", (hid,)).fetchall()}

    def status(self, h, today=None) -> dict:
        today = today or self.today()
        days = self._days(h["id"])
        monday = today - timedelta(days=today.weekday())
        week = sum(1 for i in range(7) if (monday + timedelta(days=i)).isoformat() in days)
        if h["per_week"] >= 7:                                  # napi sorozat (ma még pótolható)
            d = today if today.isoformat() in days else today - timedelta(days=1)
            streak = 0
            while d.isoformat() in days:
                streak += 1
                d -= timedelta(days=1)
            unit = "nap"
        else:                                                    # teljesített hetek sorozata (a mostani hét még pótolható)
            streak, m = (1 if week >= h["per_week"] else 0), monday - timedelta(days=7)
            while sum(1 for i in range(7) if (m + timedelta(days=i)).isoformat() in days) >= h["per_week"]:
                streak += 1
                m -= timedelta(days=7)
            unit = "hét"
        return {"id": h["id"], "name": h["name"], "per_week": h["per_week"], "done_today": today.isoformat() in days,
                "week": week, "streak": streak, "unit": unit}

    def habits(self) -> list:
        t = self.today()
        return [self.status(h, t) for h in self._habit_rows()]

    # ---- napló
    def journal_add(self, text, day="") -> dict:
        text = " ".join(str(text or "").split())
        if not text:
            raise LifeError("üres bejegyzés")
        if len(text) > MAX_TEXT:
            raise LifeError(f"legfeljebb {MAX_TEXT} karakter")
        d = _day(day, self.today()).isoformat()
        with self.db.lock:
            cur = self.db.execute("INSERT INTO journal(day, ts, text) VALUES(?,?,?)", (d, self._ts(), self._enc(text, "journal.text")))
            self.db.commit()
        return {"id": cur.lastrowid, "day": d, "text": text}

    def _journal(self, where="", args=(), n=MAX_SCAN) -> list:
        rows = [dict(r) for r in self.db.execute(
            f"SELECT id, day, ts, text FROM journal {where} ORDER BY day DESC, id DESC LIMIT ?", (*args, n)).fetchall()]
        for r in rows:
            r["text"] = self._dec(r["text"], "journal.text")
        return rows

    def journal_day(self, day="") -> list:
        return self._journal("WHERE day=?", (_day(day, self.today()).isoformat(),), 50)

    def journal_recent(self, n=5) -> list:
        return self._journal(n=max(1, min(int(n or 5), 50)))

    def journal_search(self, q, n=10) -> list:
        words = _fold(q).split()
        if not words:
            raise LifeError("mit keressek a naplóban?")
        out = []
        for r in self._journal():
            f = _fold(r["text"])
            if all(w in f for w in words):
                out.append(r)
                if len(out) >= n:
                    break
        return out

    def on_this_day(self, day="") -> list:
        d = _day(day, self.today())
        return [r for r in self._journal("WHERE substr(day, 6)=? AND day<?", (d.isoformat()[5:], d.isoformat()), 20)]

    def journal_count(self) -> int:
        return self.db.execute("SELECT COUNT(*) FROM journal").fetchone()[0]

    # ---- hangulat
    def mood_log(self, score, note="") -> dict:
        try:
            score = int(score)
        except (TypeError, ValueError):
            raise LifeError("a hangulat 1 és 5 közötti szám (1 = nagyon rossz, 5 = nagyon jó)")
        if not 1 <= score <= 5:
            raise LifeError("a hangulat 1 és 5 közötti szám (1 = nagyon rossz, 5 = nagyon jó)")
        note = " ".join(str(note or "").split())[:300]
        d = self.today().isoformat()
        with self.db.lock:
            self.db.execute("INSERT INTO mood_log(day, ts, score, note) VALUES(?,?,?,?)",
                            (d, self._ts(), score, self._enc(note, "mood_log.note")))
            self.db.commit()
        return {"day": d, "score": score, "label": MOODS[score], "note": note}

    def mood_days(self, days=7) -> list:
        """Az utolsó `days` nap napi átlaga (None, ha aznap nincs bejegyzés), a legrégebbitől."""
        t = self.today()
        start = (t - timedelta(days=days - 1)).isoformat()
        avg = {r[0]: r[1] for r in self.db.execute(
            "SELECT day, AVG(score) FROM mood_log WHERE day>=? GROUP BY day", (start,)).fetchall()}
        return [{"day": (t - timedelta(days=i)).isoformat(),
                 "avg": round(avg[(t - timedelta(days=i)).isoformat()], 1) if (t - timedelta(days=i)).isoformat() in avg else None}
                for i in range(days - 1, -1, -1)]

    def mood_today(self):
        r = self.db.execute("SELECT score FROM mood_log WHERE day=? ORDER BY id DESC LIMIT 1", (self.today().isoformat(),)).fetchone()
        return r[0] if r else None

    # ---- esti áttekintés (csak kérésre)
    def evening(self) -> dict:
        hs = self.habits()
        done = [h["name"] for h in hs if h["done_today"]]
        left = [h["name"] for h in hs if not h["done_today"]]
        return {"habits_done": done, "habits_left": left, "journal_today": len(self.journal_day()),
                "mood": self.mood_today()}


# --------------------------------------------------------------------------- eszközök (Hercules)
def _habit_line(h) -> str:
    goal = "naponta" if h["per_week"] >= 7 else f"heti {h['per_week']}×"
    s = f" · sorozat: {h['streak']} {h['unit']}" if h["streak"] else ""
    return f"{'✓' if h['done_today'] else '○'} {h['name']} ({goal}, ezen a héten {h['week']}){s}"


def _entries(rows) -> str:
    return "\n".join(f"• {r['day']}: {r['text'][:300]}" for r in rows)


def add_tools(tb, life: Lifestyle):
    from .tools import Tool, ToolError
    tb.lifestyle = life

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except LifeError as e:
                raise ToolError(str(e))
        return w

    def t_add(name, per_week=7):
        h = life.add_habit(name, per_week)
        goal = "naponta" if h["per_week"] >= 7 else f"hetente {h['per_week']}×"
        return {"text": f"Új szokás: „{h['name']}” – {goal}. Pipáld: „megvolt: {h['name']}”."}

    def t_check(name, day=""):
        r = life.check(name, day)
        when = "ma" if r["day"] == life.today().isoformat() else r["day"]
        head = f"Pipa: {r['name']} ({when})." if r["changed"] else f"{r['name']}: {when} már ki volt pipálva."
        return {"text": head + (f" Sorozat: {r['streak']} {r['unit']}." if r["streak"] else "")}

    def t_uncheck(name, day=""):
        r = life.check(name, day, undo=True)
        return {"text": f"Pipa visszavonva: {r['name']} ({r['day']})." if r["changed"] else f"{r['name']}: {r['day']} nem volt kipipálva."}

    def t_list():
        hs = life.habits()
        if not hs:
            return {"text": "Még nincs szokásod. Példa: „új szokás: séta” vagy „új szokás: futás heti 3”."}
        return {"text": "Szokásaid ma:\n" + "\n".join(_habit_line(h) for h in hs)}

    def t_archive(name):
        h = life.archive(name)
        return {"text": f"Archiválva: {h['name']} (a pipák megmaradnak; „új szokás: {h['name']}” visszahozza)."}

    def t_jadd(text, day=""):
        r = life.journal_add(text, day)
        return {"text": f"Naplóba írva ({r['day']})."}

    def t_jsearch(query, n=10):
        rs = life.journal_search(query, max(1, min(int(n or 10), 30)))
        return {"text": (f"Napló – „{query}”:\n" + _entries(rs)) if rs else f"Nincs naplóbejegyzés erre: „{query}”."}

    def t_jday(day=""):
        rs = life.on_this_day(day)
        if not rs:
            return {"text": "Ezen a napon a korábbi években nincs naplóbejegyzés."}
        return {"text": "Ezen a napon korábban:\n" + _entries(rs)}

    def t_jrecent(n=5):
        rs = life.journal_recent(n)
        return {"text": ("Legutóbbi naplóbejegyzések:\n" + _entries(rs)) if rs else "Még üres a napló. Írj bele: „napló: …”."}

    def t_mood(score, note=""):
        r = life.mood_log(score, note)
        return {"text": f"Hangulat rögzítve: {r['score']}/5 ({r['label']})."}

    def t_mood_week():
        ds = life.mood_days(7)
        vals = [d["avg"] for d in ds if d["avg"] is not None]
        if not vals:
            return {"text": "Az elmúlt héten nincs hangulat-bejegyzés. Rögzítsd: „hangulat: 4”."}
        return {"text": f"Hangulat, elmúlt 7 nap (átlag {round(sum(vals) / len(vals), 1)}/5):\n"
                        + "\n".join(f"• {d['day']}: {d['avg'] if d['avg'] is not None else '–'}" for d in ds)}

    def t_evening():
        e = life.evening()
        lines = ["Esti áttekintés:"]
        if e["habits_done"] or e["habits_left"]:
            lines.append(f"Szokások: {len(e['habits_done'])} kész" + (f" ({', '.join(e['habits_done'])})" if e["habits_done"] else "")
                         + (f"; még hátra: {', '.join(e['habits_left'])}" if e["habits_left"] else "") + ".")
        else:
            lines.append("Szokás még nincs felvéve.")
        lines.append("Napló: " + (f"ma {e['journal_today']} bejegyzés." if e["journal_today"] else "ma még üres – „napló: …”."))
        lines.append("Hangulat: " + (f"{e['mood']}/5." if e["mood"] else "még nincs – „hangulat: 1–5”."))
        lines.append("Milyen volt a napod? Ha akarod, írd le egy mondatban: „napló: …”.")
        return {"text": "\n".join(lines)}

    S = dict(sensitive=True)
    tb.add(Tool("habit.add", "új szokás felvétele (name, per_week? 1–7, alap: naponta)", "write",
                {"name": (str, True), "per_week": (int, False)}, guard(t_add)))
    tb.add(Tool("habit.check", "szokás kipipálása (name, day?: ma/tegnap/ÉÉÉÉ-HH-NN)", "write",
                {"name": (str, True), "day": (str, False)}, guard(t_check)))
    tb.add(Tool("habit.uncheck", "szokás pipájának visszavonása (name, day?)", "write",
                {"name": (str, True), "day": (str, False)}, guard(t_uncheck)))
    tb.add(Tool("habit.list", "szokások mai állapota és sorozata", "read", {}, guard(t_list), **S))
    tb.add(Tool("habit.archive", "szokás archiválása (name; a pipák megmaradnak)", "write", {"name": (str, True)}, guard(t_archive)))
    tb.add(Tool("journal.add", "naplóbejegyzés (text, day?: ma/tegnap/ÉÉÉÉ-HH-NN)", "write",
                {"text": (str, True), "day": (str, False)}, guard(t_jadd)))
    tb.add(Tool("journal.search", "keresés a naplóban (query, n?)", "read", {"query": (str, True), "n": (int, False)}, guard(t_jsearch), **S))
    tb.add(Tool("journal.recent", "legutóbbi naplóbejegyzések (n?)", "read", {"n": (int, False)}, guard(t_jrecent), **S))
    tb.add(Tool("journal.onthisday", "naplóbejegyzések a korábbi évek ugyanezen napjáról (day?)", "read",
                {"day": (str, False)}, guard(t_jday), **S))
    tb.add(Tool("mood.log", "hangulat rögzítése (score 1–5, note?)", "write", {"score": (int, True), "note": (str, False)}, guard(t_mood)))
    tb.add(Tool("mood.week", "hangulat az elmúlt 7 napban", "read", {}, guard(t_mood_week), **S))
    tb.add(Tool("checkin.evening", "esti áttekintés – csak kérésre (szokások, napló, hangulat ma)", "read", {}, guard(t_evening), **S))


HERCULES_TOOLS = ["habit.add", "habit.check", "habit.uncheck", "habit.list", "habit.archive", "journal.add", "journal.search",
                  "journal.recent", "journal.onthisday", "mood.log", "mood.week", "checkin.evening",
                  "habit.stats", "goal.add", "goal.list"]                                   # E4: kimutatás, célok
