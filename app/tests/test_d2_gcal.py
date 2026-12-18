import json
import unittest
from datetime import timedelta

from alfred.gcal import parse_events, conflicts, GoogleCal
from tests.helpers import make


class FakeMcp:
    def __init__(self, events, fail=False):
        self.specs = {"gcal_list": {"params": {"days": (int, False)}}}
        self.events, self.fail, self.calls = events, fail, 0
        self.problems = []

    def call(self, name, args):
        self.calls += 1
        if self.fail:
            raise RuntimeError("nincs kapcsolat")
        return json.dumps({"items": self.events})


class ParseTests(unittest.TestCase):
    def test_google_json(self):
        evs = parse_events(json.dumps({"items": [
            {"id": "a", "summary": "Fogorvos", "start": {"dateTime": "2026-11-23T10:00:00"}, "end": {"dateTime": "2026-11-23T11:00:00"}},
            {"id": "b", "summary": "Szabadság", "start": {"date": "2026-11-24"}, "end": {"date": "2026-11-25"}}]}))
        self.assertEqual(evs[0]["title"], "Fogorvos")
        self.assertEqual(evs[0]["start_dt"].hour, 10)
        self.assertTrue(evs[1]["allday"])

    def test_text_lines_and_missing_end(self):
        evs = parse_events("Események:\n- Csapatmegbeszélés (2026-11-23T09:00 – 2026-11-23T10:30)\n- Ebéd: 2026-11-23 12:00\n")
        self.assertEqual([e["title"] for e in evs], ["Csapatmegbeszélés", "Ebéd"])
        self.assertEqual(evs[1]["end_dt"] - evs[1]["start_dt"], timedelta(hours=1))

    def test_garbage(self):
        self.assertEqual(parse_events("semmi ilyen nincs"), [])
        self.assertEqual(parse_events('{"items": [{"summary": "x", "start": "nem dátum"}]}'), [])

    def test_conflicts_pairs_and_dedupe(self):
        it = lambda t, s, e, **k: dict({"title": t, "day": "2026-11-23", "start": s, "end": e}, **k)
        cf = conflicts([it("A", "09:00", "10:00"), it("B", "09:30", "11:00"), it("C", "11:00", "12:00"),
                        it("A", "09:00", "10:00", ext="Google"), it("Egész nap", "00:00", "23:59", allday=True)])
        self.assertEqual([(x["title"], y["title"]) for _, x, y in cf], [("A", "B"), ("A", "B")])


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.a, *_ = make()
        self.today = self.a.clock().date()
        d = (self.today + timedelta(days=1)).isoformat()
        self.mcp = FakeMcp([{"id": "g1", "summary": "Google-meeting", "start": {"dateTime": f"{d}T10:00:00"},
                             "end": {"dateTime": f"{d}T11:00:00"}}])
        self.a.toolbox.gcal = GoogleCal(self.mcp, self.a.toolbox.sget, self.a.clock)

    def on(self):
        self.a.store.set_setting("gcal.enabled", "1")

    def test_off_by_default(self):
        self.assertEqual(self.a.toolbox.gcal.state()[0], "ALSZIK")
        self.assertEqual(self.a.toolbox.planner.items(self.today, 3), [])
        self.assertEqual(self.mcp.calls, 0)

    def test_planner_free_and_conflict(self):
        self.on()
        items = self.a.toolbox.planner.items(self.today, 3)
        self.assertEqual([(i["title"], i["ext"], i["movable"]) for i in items], [("Google-meeting", "Google", False)])
        r = self.a.handle("van szabad időpontom holnap?")
        self.assertNotIn("10:00–11:00", r.text)
        self.assertIn("11:00", r.text)
        self.a.handle("holnap 10:30-kor megbeszélés Kováccsal")
        r = self.a.handle("van ütközés a naptárban?")
        self.assertIn("1 ütközés", r.text)
        self.assertIn("Google-meeting (Google)", r.text)

    def test_cache(self):
        self.on()
        self.a.toolbox.planner.items(self.today, 3)
        self.a.toolbox.planner.items(self.today, 3)
        self.assertEqual(self.mcp.calls, 1)

    def test_error_is_limited_not_crash(self):
        self.on()
        self.mcp.fail = True
        self.assertEqual(self.a.toolbox.planner.items(self.today, 3), [])
        st, why = self.a.toolbox.gcal.state()
        self.assertEqual(st, "KORLÁTOZVA")
        self.assertIn("nincs kapcsolat", why)
        r = self.a.handle("van ütközés a naptárban?")
        self.assertIn("KORLÁTOZVA", r.text)

    def test_not_configured(self):
        self.on()
        self.a.toolbox.gcal = GoogleCal(None, self.a.toolbox.sget, self.a.clock)
        self.assertEqual(self.a.toolbox.gcal.state()[0], "KORLÁTOZVA")


if __name__ == "__main__":
    unittest.main()
