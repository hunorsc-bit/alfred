"""3.3 (A29): Tervező – blokkok, követők, húzás, visszavonás, +15 perc, állapotok, foglalt órák (unió), naptár, Főoldal, API."""
import json
import re
import tempfile
import unittest
import urllib.error
import urllib.request
from datetime import datetime, date

from alfred.planner import PlanError
from alfred.web import WebServer
from tests.helpers import make, Clock

D = "2026-11-17"


def world():
    a, llm, st, _ = make(clock=Clock(datetime(2026, 11, 17, 10, 27)))
    return a, st, a.toolbox.planner


class PlannerTests(unittest.TestCase):
    def test_add_validation(self):
        a, st, pl = world()
        for args in [("", D, "09:00", "10:00"), ("x", D, "10:00", "09:00"), ("x", "2026-13-01", "09:00", "10:00"),
                     ("x", D, "9:00", "10:00"), ("x", D, "09:00", "10:00", "naptar")]:
            with self.assertRaises(PlanError):
                pl.add(*args)
        with self.assertRaises(PlanError):
            pl.add("x", D, "09:00", "10:00", follows="b:999")

    def test_move_with_followers_and_undo(self):
        a, st, pl = world()
        b1 = pl.add("A", D, "09:00", "10:00")
        b2 = pl.add("B", D, "11:00", "12:00", follows=b1["ref"])
        b3 = pl.add("C", "2026-11-18", "09:00", "09:30", follows=b2["ref"])
        other = pl.add("Független", D, "13:00", "14:00")
        r = pl.move(b1["ref"], "2026-11-18", "10:00")                 # +1 nap, +60 perc
        self.assertEqual(r["moved"], 3)
        got = {i["title"]: (i["day"], i["start"], i["end"]) for i in pl.items(date(2026, 11, 16), 7)}
        self.assertEqual(got["A"], ("2026-11-18", "10:00", "11:00"))
        self.assertEqual(got["B"], ("2026-11-18", "12:00", "13:00"))
        self.assertEqual(got["C"], ("2026-11-19", "10:00", "10:30"))
        self.assertEqual(got["Független"], (D, "13:00", "14:00"))
        pl.undo(r["undo"])
        got = {i["title"]: (i["day"], i["start"]) for i in pl.items(date(2026, 11, 16), 7)}
        self.assertEqual((got["A"], got["B"], got["C"]), ((D, "09:00"), (D, "11:00"), ("2026-11-18", "09:00")))
        with self.assertRaises(PlanError):
            pl.undo(r["undo"])                                            # kétszer nem
        self.assertIn("plan_move", [x["kind"] for x in st.audit_tail(20)])

    def test_follower_out_of_day_refused_atomically(self):
        a, st, pl = world()
        b1 = pl.add("A", D, "20:00", "21:00")
        pl.add("B", D, "22:30", "23:30", follows=b1["ref"])
        with self.assertRaises(PlanError):
            pl.move(b1["ref"], D, "22:00")                                # a követő kilógna
        self.assertEqual([i["start"] for i in pl.items(date(2026, 11, 17), 1)], ["20:00", "22:30"])

    def test_shift_event_and_status(self):
        a, st, pl = world()
        ev = pl.add_event("Hívás", D, "14:00", "14:30")
        r = pl.shift(ev["ref"], 15)
        self.assertIn("+15 perc", r["text"])
        it = next(i for i in pl.items(date(2026, 11, 17), 1) if i["ref"] == ev["ref"])
        self.assertEqual((it["start"], it["end"]), ("14:15", "14:45"))
        b = pl.add("Rajz", D, "09:00", "10:00")
        pl.set_status(b["ref"], "done")
        self.assertEqual(pl.week(D)["numbers"]["done"], 1)
        with self.assertRaises(PlanError):
            pl.set_status(ev["ref"], "done")                               # eseménynek nincs ilyen állapota

    def test_delete_keeps_chain_and_undo_restores(self):
        a, st, pl = world()
        b1 = pl.add("A", D, "09:00", "10:00")
        b2 = pl.add("B", D, "11:00", "12:00", follows=b1["ref"])
        b3 = pl.add("C", D, "13:00", "14:00", follows=b2["ref"])
        r = pl.delete(b2["ref"])
        c = next(i for i in pl.items(date(2026, 11, 17), 1) if i["title"] == "C")
        self.assertEqual(c["follows"], b1["ref"])                         # a lánc nem szakad
        pl.undo(r["undo"])
        titles = sorted(i["title"] for i in pl.items(date(2026, 11, 17), 1))
        self.assertEqual(titles, ["A", "B", "C"])
        with self.assertRaises(PlanError):
            pl.delete("e:1")                                               # eseményt itt nem

    def test_hours_union_and_free(self):
        a, st, pl = world()
        pl.add("A", D, "09:00", "11:00")
        pl.add("B", D, "10:00", "12:00")                                  # átfedés
        pl.add_event("C", D, "13:00", "14:00")
        w = pl.week(D)
        self.assertEqual(w["numbers"]["hours"], 4.0)                       # 9–12 + 13–14, nem 5
        self.assertEqual(next(d for d in w["days"] if d["date"] == D)["free"], 6.0)
        self.assertEqual(w["monday"], "2026-11-16")

    def test_calendar_modes(self):
        a, st, pl = world()
        self.assertEqual(pl.calendar(D, mode="week")["start"], "2026-11-16")
        m = pl.calendar(D, mode="month")
        self.assertEqual((m["start"], m["days"]), ("2026-10-26", 42))

    def test_home(self):
        a, st, pl = world()
        pl.add("Ablak", D, "09:30", "12:00")
        pl.add("Metszet", D, "15:00", "17:00")
        st.add_task("lejárt", due="2026-11-10")
        H = pl.home(a)
        self.assertEqual(H["date_label"], "Kedd, november 17.")
        self.assertEqual(H["next"][0]["title"], "Ablak")                   # most zajlik
        self.assertEqual(H["next"][1]["in_min"], 273)
        self.assertEqual(H["tasks_late"], 1)
        self.assertEqual(H["left_today"], 2)


class PlannerWebTests(unittest.TestCase):
    def setUp(self):
        self.a, self.st, self.pl = world()
        self.a.home = tempfile.mkdtemp()
        from alfred.settings import Settings
        self.a.settings = Settings(self.st)
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()
        self.url = f"http://127.0.0.1:{self.srv.port}"
        self.tok = self.srv.app.token

    def tearDown(self):
        self.srv.close()

    def req(self, path, data=None):
        h = {"Authorization": "Bearer " + self.tok}
        if data is not None:
            h["Content-Type"] = "application/json"
            data = json.dumps(data).encode()
        r = urllib.request.Request(self.url + path, data=data, headers=h)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def test_flow(self):
        code, b = self.req("/api/plan/add", {"title": "Rajz", "day": D, "start": "09:00", "end": "10:00"})
        self.assertEqual(code, 200)
        code, r = self.req("/api/plan/move", {"ref": b["ref"], "day": D, "start": "09:30"})
        self.assertEqual(code, 200)
        self.assertIn("undo", r)
        self.assertEqual(self.req("/api/plan/undo", {"undo": r["undo"]})[0], 200)
        self.assertEqual(self.req("/api/plan/delete", {"ref": b["ref"]})[0], 400)          # megerősítés kell
        self.assertEqual(self.req("/api/plan/delete", {"ref": b["ref"], "confirm": True})[0], 200)
        self.assertEqual(self.req("/api/plan/week?day=" + D)[1]["monday"], "2026-11-16")
        self.assertEqual(self.req("/api/plan/cal?mode=month&start=" + D)[1]["days"], 42)
        self.assertEqual(self.req("/api/plan/home")[0], 200)
        self.assertEqual(self.req("/api/plan/add", {"title": "", "day": D, "start": "09:00", "end": "10:00"})[0], 400)

    def test_read_only(self):
        self.a.settings.set("mode.readonly", "1")
        self.assertEqual(self.req("/api/plan/add", {"title": "x", "day": D, "start": "09:00", "end": "10:00"})[0], 409)
        self.assertEqual(self.req("/api/plan/week")[0], 200)                                # olvasni lehet


class PlannerUiTests(unittest.TestCase):
    def test_ui_rules(self):
        from alfred.uiplanner import PLAN_JS, PLAN_CSS
        from alfred.webui import INDEX_HTML
        self.assertIn("/api/plan/home", INDEX_HTML)
        self.assertNotIn("innerHTML", PLAN_JS)
        self.assertFalse(re.search(r"https?://", PLAN_JS + PLAN_CSS))
        self.assertIn("confirm(", PLAN_JS)                                                  # törlés csak megerősítéssel

    def test_migration_8(self):
        from alfred import bootcheck
        self.assertGreaterEqual(bootcheck.SCHEMA_VERSION, 8)
        self.assertIn(8, bootcheck.MIGRATIONS)


if __name__ == "__main__":
    unittest.main()
