"""Tervező (A29, Talmo-stílus): időblokkok a héten – foglalt / ceruzás / kész, „követi” lánc, húzás, visszavonás.

- Terv-blokk (plan_blocks): cím, nap, kezdés–vége, sáv (munka / ügyfél / személyes / iroda), állapot, követi (blokk-id),
  opcionálisan teendő (task_id). A naptári események (events) is megjelennek: sáv = naptár; vége = end vagy +60 perc.
- Mozgatás: egy blokk vagy esemény áthelyezése; a KÖVETŐ blokkok (follows lánc) ugyanannyival mozognak. Minden
  módosítás visszavonható (az utolsó 20 művelet), és naplózott (audit).
- Csak a felhasználó saját felületi műveletei írnak; csak olvasás módban a webes réteg 409-et ad.
"""
import re
from datetime import datetime, timedelta, date

SCHEMA = """
CREATE TABLE IF NOT EXISTS plan_blocks(
  id INTEGER PRIMARY KEY, title TEXT NOT NULL, day TEXT NOT NULL, start TEXT NOT NULL, end TEXT NOT NULL,
  lane TEXT NOT NULL DEFAULT 'munka', status TEXT NOT NULL DEFAULT 'booked', kind TEXT NOT NULL DEFAULT 'work',
  follows INTEGER, task_id INTEGER, note TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, updated TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS plan_day ON plan_blocks(day);
"""
LANES = {"naptar": "Naptár", "munka": "Munka", "ugyfel": "Ügyfelek", "szemelyes": "Személyes", "iroda": "Iroda"}
STATUSES = {"booked": "foglalt", "pencilled": "ceruzás", "done": "kész"}
KINDS = ("work", "meeting", "site", "review", "call", "reminder")
DAY_HU = ["Hétfő", "Kedd", "Szerda", "Csütörtök", "Péntek", "Szombat", "Vasárnap"]
DAY_SHORT = ["H", "K", "Sze", "Cs", "P", "Szo", "V"]
MON_HU = ["január", "február", "március", "április", "május", "június", "július", "augusztus", "szeptember", "október",
          "november", "december"]
WORK_FROM, WORK_TO = 8 * 60, 18 * 60          # „még van hely”: munkaidő 8–18


class PlanError(Exception):
    pass


def _m(hhmm: str) -> int:
    if not re.fullmatch(r"\d{2}:\d{2}", str(hhmm or "")):
        raise PlanError("időpont: ÓÓ:PP")
    h, m = int(hhmm[:2]), int(hhmm[3:])
    if h > 24 or m > 59 or (h == 24 and m):
        raise PlanError("érvénytelen időpont")
    return h * 60 + m


def _hm(mins: int) -> str:
    mins = max(0, min(24 * 60, int(mins)))
    return f"{mins // 60:02d}:{mins % 60:02d}"


def _day(s: str) -> date:
    try:
        return date.fromisoformat(str(s)[:10])
    except ValueError:
        raise PlanError("nap: ÉÉÉÉ-HH-NN")


def ensure_schema(db):
    db.executescript(SCHEMA)
    cols = [r[1] for r in db.execute("PRAGMA table_info(events)")]
    if "end" not in cols:
        db.execute("ALTER TABLE events ADD COLUMN end TEXT")
    db.commit()


class Planner:
    def __init__(self, store, clock=datetime.now, toolbox=None):
        self.store, self.clock, self.tb = store, clock, toolbox
        self.db = store.db
        ensure_schema(self.db)
        self.undo_stack = []
        self.undo_seq = 0

    def _now(self):
        return self.clock().strftime("%Y-%m-%dT%H:%M:%S")

    # ------------------------------------------------------------ olvasás
    def _block(self, r) -> dict:
        r = dict(r)
        return {"ref": f"b:{r['id']}", "title": r["title"], "day": r["day"], "start": r["start"], "end": r["end"],
                "lane": r["lane"], "status": r["status"], "kind": r["kind"], "follows": f"b:{r['follows']}" if r["follows"] else None,
                "task": r["task_id"], "note": r["note"], "movable": True}

    def _event(self, r) -> dict:
        r = dict(r)
        due = str(r["due"])
        day, start = due[:10], due[11:16] or "09:00"
        if r["kind"] == "reminder":
            end = _hm(_m(start) + 15)
        else:
            e = str(r.get("end") or "")
            end = e[11:16] if e[:10] == day and len(e) >= 16 else _hm(_m(start) + 60)
            if _m(end) <= _m(start):
                end = _hm(_m(start) + 60)
        return {"ref": f"e:{r['id']}", "title": r["title"], "day": day, "start": start, "end": end, "lane": "naptar",
                "status": "done" if r.get("fired") and r["kind"] == "reminder" else "booked",
                "kind": "reminder" if r["kind"] == "reminder" else "meeting", "follows": None, "task": None, "note": "",
                "movable": True, "allday": not r.get("has_time", 1)}

    def items(self, d0: date, days: int) -> list:
        d1 = d0 + timedelta(days=days)
        out = [self._block(r) for r in self.db.execute(
            "SELECT * FROM plan_blocks WHERE day>=? AND day<? ORDER BY day, start", (d0.isoformat(), d1.isoformat()))]
        out += [self._event(r) for r in self.db.execute(
            "SELECT * FROM events WHERE due>=? AND due<? ORDER BY due", (d0.isoformat(), d1.isoformat()))]
        ig = getattr(self.tb, "integrations", None) if self.tb is not None else None
        if ig is not None:                                     # W5.9: külső naptár – csak olvasható (a forrásban szerkeszthető)
            for e in ig.events(d0, days):
                out.append({"ref": f"x:{e['id']}", "title": e["title"], "day": e["day"], "start": e["start"], "end": e["end"],
                            "lane": "naptar", "status": "booked", "kind": "meeting", "follows": None, "task": None,
                            "note": e["source"], "movable": False, "allday": bool(e["allday"]), "ext": e["source"]})
        gc = getattr(self.tb, "gcal", None) if self.tb is not None else None
        if gc is not None:                                     # D2: Google Naptár – csak olvasható (a Google-ban szerkeszthető)
            seen = {(i["title"], i["day"], i["start"]) for i in out}
            for e in gc.events(d0, days):
                if (e["title"], e["day"], e["start"]) in seen:
                    continue                                   # már bent van (pl. ugyanaz a naptár iCal-ként is)
                out.append({"ref": f"x:{e['id']}", "title": e["title"], "day": e["day"], "start": e["start"], "end": e["end"],
                            "lane": "naptar", "status": "booked", "kind": "meeting", "follows": None, "task": None,
                            "note": "Google", "movable": False, "allday": bool(e["allday"]), "ext": "Google"})
        pr = getattr(self.tb, "procurement", None) if self.tb is not None else None
        if pr is not None:                                     # W11: Hawkeye – várt beérkezések (csak olvasható)
            for o in pr.arrivals(d0, days):
                out.append({"ref": f"o:{o['id']}", "title": f"Beérkezés: {o['number']} ({o['supplier']})", "day": o["due"],
                            "start": "08:00", "end": "08:30", "lane": "naptar", "status": "booked", "kind": "meeting",
                            "follows": None, "task": None, "note": "Hawkeye", "movable": False, "allday": True, "ext": "Hawkeye"})
        out.sort(key=lambda i: (i["day"], i["start"]))
        return out

    @staticmethod
    def hours(items: list) -> float:
        """Foglalt órák: az idősávok UNIÓJA (az egymást átfedő blokkok nem számítanak kétszer)."""
        iv = sorted((_m(i["start"]), _m(i["end"])) for i in items if i["kind"] != "reminder" and not i.get("allday"))
        tot, cur_s, cur_e = 0, None, None
        for a, b in iv:
            if cur_e is None or a > cur_e:
                if cur_e is not None:
                    tot += cur_e - cur_s
                cur_s, cur_e = a, b
            else:
                cur_e = max(cur_e, b)
        if cur_e is not None:
            tot += cur_e - cur_s
        return round(tot / 60, 1)

    def free(self, items: list) -> float:
        busy = sorted((max(WORK_FROM, _m(i["start"])), min(WORK_TO, _m(i["end"]))) for i in items
                      if i["kind"] != "reminder" and not i.get("allday"))
        used, cur = 0, WORK_FROM
        for a, b in busy:
            a, b = max(a, cur), b
            if b > a:
                used += b - a
                cur = b
        return round((WORK_TO - WORK_FROM - used) / 60, 1)

    def week(self, day: str = "") -> dict:
        today = self.clock().date()
        sel = _day(day) if day else today
        mon = sel - timedelta(days=sel.weekday())
        its = self.items(mon, 7)
        days = []
        for k in range(7):
            d = mon + timedelta(days=k)
            di = [i for i in its if i["day"] == d.isoformat()]
            days.append({"date": d.isoformat(), "name": DAY_HU[k], "short": DAY_SHORT[k], "num": d.day,
                         "hours": self.hours(di), "free": self.free(di), "today": d == today,
                         "fill": min(1.0, self.hours(di) / ((WORK_TO - WORK_FROM) / 60))})
        si = [i for i in its if i["day"] == sel.isoformat()]
        nums = {"day": sel.isoformat(), "label": f"{DAY_HU[sel.weekday()]} – {MON_HU[sel.month - 1]} {sel.day}.",
                "hours": self.hours(si), "target": (WORK_TO - WORK_FROM) / 60,
                "sessions": len([i for i in si if i["kind"] != "reminder"]),
                "events": len([i for i in si if i["lane"] == "naptar" and i["kind"] != "reminder"]),
                "done": len([i for i in si if i["status"] == "done"]),
                "pencilled": len([i for i in si if i["status"] == "pencilled"])}
        return {"monday": mon.isoformat(), "sel": sel.isoformat(), "today": today.isoformat(),
                "now": self.clock().strftime("%H:%M"), "days": days, "items": its, "numbers": nums,
                "lanes": LANES, "week_hours": self.hours(its),
                "title": f"{mon.year}. {MON_HU[mon.month - 1]} {mon.day}. hete"}

    def calendar(self, start: str = "", days: int = 7, mode: str = "") -> dict:
        """mode=week: a megadott (vagy a mai) nap hete H–V; mode=month: a hónap 6 hetes rácsa (hétfőtől)."""
        ref = _day(start) if start else self.clock().date()
        if mode == "week":
            d0, days = ref - timedelta(days=ref.weekday()), 7
        elif mode == "month":
            first = ref.replace(day=1)
            d0, days = first - timedelta(days=first.weekday()), 42
        else:
            d0 = ref
        days = max(1, min(42, int(days)))
        return {"start": d0.isoformat(), "days": days, "ref": ref.isoformat(), "items": self.items(d0, days),
                "today": self.clock().date().isoformat(),
                "now": self.clock().strftime("%H:%M")}

    def next_up(self, limit: int = 3) -> list:
        now = self.clock()
        its = [i for i in self.items(now.date(), 2) if i["status"] != "done" and not i.get("allday")
               and f"{i['day']}T{i['end']}" > now.strftime("%Y-%m-%dT%H:%M")]
        out = []
        for i in its[:limit]:
            st = datetime.fromisoformat(f"{i['day']}T{i['start']}")
            mins = int((st - now).total_seconds() // 60)
            out.append(dict(i, in_min=mins))
        return out

    # ------------------------------------------------------------ írás
    def _audit(self, what: str, d: dict):
        try:
            self.store.audit("plan_" + what, d, "user")
        except Exception:
            pass

    def add(self, title, day, start, end, lane="munka", status="booked", kind="work", follows=None, task_id=None) -> dict:
        title = " ".join(str(title or "").split())[:120]
        if not title:
            raise PlanError("cím kell")
        _day(day)
        if _m(end) <= _m(start):
            raise PlanError("a vége a kezdés után legyen")
        if lane not in LANES or lane == "naptar":
            raise PlanError("sáv: munka, ügyfél, személyes vagy iroda")
        if status not in STATUSES or kind not in KINDS:
            raise PlanError("ismeretlen állapot vagy fajta")
        fid = None
        if follows:
            fid = int(str(follows).split(":")[-1])
            if not self.db.execute("SELECT 1 FROM plan_blocks WHERE id=?", (fid,)).fetchone():
                raise PlanError("a követett blokk nem létezik")
        cur = self.db.execute("INSERT INTO plan_blocks(title,day,start,end,lane,status,kind,follows,task_id,created,updated) "
                              "VALUES(?,?,?,?,?,?,?,?,?,?,?)", (title, str(day)[:10], start, end, lane, status, kind, fid,
                                                                task_id, self._now(), self._now()))
        self.db.commit()
        self._audit("add", {"id": cur.lastrowid, "day": day, "start": start})
        return self._block(self.db.execute("SELECT * FROM plan_blocks WHERE id=?", (cur.lastrowid,)).fetchone())

    def _get(self, ref: str):
        kind, _, key = str(ref).partition(":")
        if kind == "x":
            raise PlanError("külső naptár eleme: a saját naptáradban (Google, iCloud…) módosítható")
        if kind == "b":
            r = self.db.execute("SELECT * FROM plan_blocks WHERE id=?", (int(key),)).fetchone()
            return ("b", self._block(r)) if r else (None, None)
        if kind == "e":
            r = self.db.execute("SELECT * FROM events WHERE id=?", (int(key),)).fetchone()
            return ("e", self._event(r)) if r else (None, None)
        return None, None

    def _followers(self, bid: int, seen=None) -> list:
        seen = seen or set()
        out = []
        for r in self.db.execute("SELECT id FROM plan_blocks WHERE follows=?", (bid,)).fetchall():
            if r["id"] not in seen:
                seen.add(r["id"])
                out.append(r["id"])
                out += self._followers(r["id"], seen)
        return out

    def _snap(self, kind, key) -> tuple:
        if kind == "b":
            r = self.db.execute("SELECT day,start,end,status FROM plan_blocks WHERE id=?", (key,)).fetchone()
            return ("b", key, dict(r))
        r = self.db.execute("SELECT due,end FROM events WHERE id=?", (key,)).fetchone()
        return ("e", key, dict(r))

    def _set_pos(self, kind, key, day, start, end):
        if kind == "b":
            self.db.execute("UPDATE plan_blocks SET day=?, start=?, end=?, updated=? WHERE id=?", (day, start, end, self._now(), key))
        else:
            self.db.execute("UPDATE events SET due=?, end=?, fired=0 WHERE id=?", (f"{day}T{start}:00", f"{day}T{end}:00", key))

    def move(self, ref: str, day: str, start: str) -> dict:
        kind, it = self._get(ref)
        if not it:
            raise PlanError("nincs ilyen elem")
        _day(day)
        dur = _m(it["end"]) - _m(it["start"])
        new_s = _m(start)
        if new_s + dur > 24 * 60:
            raise PlanError("a blokk nem lóghat át a következő napra")
        delta_days = (_day(day) - _day(it["day"])).days
        delta_min = new_s - _m(it["start"])
        key = int(ref.split(":")[1])
        snaps = [self._snap(kind, key)]
        self._set_pos(kind, key, day, _hm(new_s), _hm(new_s + dur))
        moved = 1
        if kind == "b":
            for fid in self._followers(key):
                r = self.db.execute("SELECT * FROM plan_blocks WHERE id=?", (fid,)).fetchone()
                snaps.append(self._snap("b", fid))
                nd = (_day(r["day"]) + timedelta(days=delta_days)).isoformat()
                s2, e2 = _m(r["start"]) + delta_min, _m(r["end"]) + delta_min
                if s2 < 0 or e2 > 24 * 60:
                    self.db.rollback()
                    raise PlanError("egy követő blokk kilógna a napból – nem mozgattam")
                self._set_pos("b", fid, nd, _hm(s2), _hm(e2))
                moved += 1
        self.db.commit()
        uid = self._push_undo(snaps, f"{it['title']} → {_hm(new_s)}" + (" · a követők is" if moved > 1 else ""))
        self._audit("move", {"ref": ref, "day": day, "start": start, "followers": moved - 1})
        return {"undo": uid, "text": self.undo_stack[-1]["text"], "moved": moved}

    def shift(self, ref: str, minutes: int) -> dict:
        kind, it = self._get(ref)
        if not it:
            raise PlanError("nincs ilyen elem")
        r = self.move(ref, it["day"], _hm(_m(it["start"]) + int(minutes)))
        r["text"] = f"{it['title']} {int(minutes):+d} perc" + (" · a követők is" if r["moved"] > 1 else "")
        self.undo_stack[-1]["text"] = r["text"]
        return r

    def set_status(self, ref: str, status: str) -> dict:
        if not str(ref).startswith("b:") or status not in STATUSES:
            raise PlanError("csak terv-blokk állapota állítható (foglalt / ceruzás / kész)")
        key = int(ref[2:])
        snaps = [self._snap("b", key)]
        cur = self.db.execute("UPDATE plan_blocks SET status=?, updated=? WHERE id=?", (status, self._now(), key))
        if not cur.rowcount:
            raise PlanError("nincs ilyen blokk")
        self.db.commit()
        uid = self._push_undo(snaps, f"állapot: {STATUSES[status]}")
        self._audit("status", {"ref": ref, "status": status})
        return {"undo": uid, "text": f"Állapot: {STATUSES[status]}"}

    def delete(self, ref: str) -> dict:
        if not str(ref).startswith("b:"):
            raise PlanError("naptári eseményt a Naptárban (jóváhagyással) törölhetsz; itt csak terv-blokkot")
        key = int(ref[2:])
        r = self.db.execute("SELECT * FROM plan_blocks WHERE id=?", (key,)).fetchone()
        if not r:
            raise PlanError("nincs ilyen blokk")
        self.db.execute("UPDATE plan_blocks SET follows=? WHERE follows=?", (r["follows"], key))   # a lánc nem szakad
        self.db.execute("DELETE FROM plan_blocks WHERE id=?", (key,))
        self.db.commit()
        uid = self._push_undo([("del", key, dict(r))], f"törölve: {r['title']}")
        self._audit("delete", {"ref": ref})
        return {"undo": uid, "text": f"Törölve: {r['title']}"}

    def _push_undo(self, snaps, text) -> int:
        self.undo_seq += 1
        uid = self.undo_seq
        self.undo_stack.append({"id": uid, "snaps": snaps, "text": text})
        del self.undo_stack[:-20]
        return uid

    def undo(self, uid: int) -> dict:
        op = next((o for o in self.undo_stack if o["id"] == int(uid)), None)
        if not op:
            raise PlanError("ez a művelet már nem vonható vissza")
        for kind, key, old in op["snaps"]:
            if kind == "b":
                self.db.execute("UPDATE plan_blocks SET day=?, start=?, end=?, status=?, updated=? WHERE id=?",
                                (old["day"], old["start"], old["end"], old["status"], self._now(), key))
            elif kind == "e":
                self.db.execute("UPDATE events SET due=?, end=? WHERE id=?", (old["due"], old["end"], key))
            elif kind == "del":
                cols = ",".join(old)
                self.db.execute(f"INSERT INTO plan_blocks({cols}) VALUES({','.join('?' * len(old))})", list(old.values()))
                self.db.execute("UPDATE plan_blocks SET follows=? WHERE follows=? AND id!=?", (key, old["follows"], key)) \
                    if old["follows"] else None
        self.db.commit()
        self.undo_stack = [o for o in self.undo_stack if o["id"] != op["id"]]
        self._audit("undo", {"op": op["text"]})
        return {"text": "Visszavonva: " + op["text"]}

    def add_event(self, title, day, start, end) -> dict:
        title = " ".join(str(title or "").split())[:120]
        if not title:
            raise PlanError("cím kell")
        _day(day)
        if _m(end) <= _m(start):
            raise PlanError("a vége a kezdés után legyen")
        eid = self.store.add_event(title, datetime.fromisoformat(f"{day}T{start}"), kind="event", has_time=True)
        self.db.execute("UPDATE events SET end=? WHERE id=?", (f"{day}T{end}:00", eid))
        self.db.commit()
        self._audit("event_add", {"id": eid, "day": day})
        return self._event(self.db.execute("SELECT * FROM events WHERE id=?", (eid,)).fetchone())

    # ------------------------------------------------------------ Főoldal
    def home(self, alfred=None) -> dict:
        now = self.clock()
        today = now.date()
        wk = self.week(today.isoformat())
        st = self.store
        tasks = [t for t in st.list_tasks(active_only=True) if not t.get("agent")]
        late = [t for t in tasks if t.get("due") and str(t["due"])[:10] < today.isoformat()]
        due_today = [t for t in tasks if t.get("due") and str(t["due"])[:10] == today.isoformat()]
        import os
        files, size = 0, 0
        week0 = datetime.combine(today - timedelta(days=today.weekday()), datetime.min.time()).timestamp()
        roots = []
        tb = self.tb
        if tb is not None and getattr(tb, "office_out", None) is not None:
            roots.append(tb.office_out.root)
        if tb is not None and getattr(tb, "docs", None) is not None:
            roots.append(getattr(tb.docs, "root", ""))
        recent_file = None
        for rt in roots:
            if rt and os.path.isdir(rt):
                for n in os.listdir(rt):
                    p = os.path.join(rt, n)
                    if os.path.isfile(p) and not n.startswith("."):
                        mt = os.path.getmtime(p)
                        if mt >= week0:
                            files += 1
                            size += os.path.getsize(p)
                        if recent_file is None or mt > recent_file[1]:
                            recent_file = (n, mt)
        money = None
        fi = getattr(tb, "finance", None) if tb else None
        if fi is not None:
            try:
                mo = fi.month()
                money = {"total": int(mo["total"]), "count": mo["count"], "open_invoices": len(fi.invoices("nyitott"))}
            except Exception:
                money = None
        clients = []
        cl = getattr(tb, "clients", None) if tb else None
        if cl is not None:
            try:
                clients = [{"name": c["name"], "company": c.get("company") or ""} for c in cl.list()[:5]]
            except Exception:
                clients = []
        today_items = [i for i in wk["items"] if i["day"] == today.isoformat()]
        nxt = self.next_up(4)
        rest_today = [i for i in today_items if f"{i['day']}T{i['end']}" > now.strftime("%Y-%m-%dT%H:%M")
                      and i["kind"] != "reminder"]
        return {"date_label": f"{DAY_HU[today.weekday()]}, {MON_HU[today.month - 1]} {today.day}.",
                "today": today.isoformat(), "now": now.strftime("%H:%M"),
                "left_today": len(rest_today),
                "week_hours": wk["week_hours"], "week_target": 5 * (WORK_TO - WORK_FROM) / 60,
                "week_days": [d["hours"] for d in wk["days"]],
                "tasks_open": len(tasks), "tasks_today": len(due_today), "tasks_late": len(late),
                "tasks": [{"id": t["id"], "title": t["title"], "due": str(t.get("due") or "")[:10]} for t in
                          sorted(tasks, key=lambda t: (str(t.get("due") or "9999"), t["id"]))[:6]] +
                         [{"id": None, "title": t["title"], "due": t["due"], "src": t["source"]} for t in
                          (tb.integrations.tasks()[:4] if tb is not None and getattr(tb, "integrations", None) else [])],
                "files_week": files, "files_mb": round(size / 1024 / 1024, 1),
                "recent_file": recent_file[0] if recent_file else None,
                "money": money, "clients": clients, "items": today_items, "next": nxt, "lanes": LANES}
