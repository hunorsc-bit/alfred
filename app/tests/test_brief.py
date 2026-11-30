import json
import unittest
from datetime import datetime, timedelta

from alfred.brief import Brief
from alfred.store import Store
from alfred.tools import build_toolbox
from alfred.router import Router


class Clk:
    def __init__(self, t): self.t = t
    def __call__(self): return self.t


def mk(t=datetime(2026, 11, 30, 8, 5)):
    clk = Clk(t)
    st = Store(":memory:", clock=clk)
    br = Brief(st, clk, None, lambda: 3)
    br.scheduler = True
    return st, clk, br


class BriefTests(unittest.TestCase):
    def test_morning_has_priorities_and_inbox(self):
        st, clk, br = mk()
        st.add_task("számla", due="2026-11-29")
        st.add_task("hívni Pétert", due="2026-11-30")
        st.add_task("rendrakás")
        b = br.morning()
        txt = b["text"]
        self.assertIn("Jó reggelt", txt)
        self.assertIn("(lejárt)", txt)
        self.assertLess(txt.index("számla"), txt.index("hívni Pétert"))
        self.assertIn("3 olvasatlan", txt)

    def test_agent_tasks_not_in_priorities(self):
        st, clk, br = mk()
        st.add_task("belső", agent="rose")
        self.assertEqual(br.priorities(), [])

    def test_due_windows_and_once_per_day(self):
        st, clk, br = mk(datetime(2026, 11, 30, 7, 59))
        self.assertFalse(br.due("morning"))
        clk.t = datetime(2026, 11, 30, 8, 0)
        self.assertTrue(br.due("morning"))
        clk.t = datetime(2026, 11, 30, 10, 59)
        self.assertTrue(br.due("morning"))          # késői kézbesítés
        clk.t = datetime(2026, 11, 30, 11, 0)
        self.assertFalse(br.due("morning"))
        clk.t = datetime(2026, 11, 30, 17, 0)
        self.assertTrue(br.due("evening"))
        clk.t = datetime(2026, 11, 30, 22, 0)
        self.assertFalse(br.due("evening"))

    def test_tick_delivers_once(self):
        st, clk, br = mk()
        got = []
        br.deliver = lambda k, t, x: got.append(k)
        br.tick(); br.tick()
        self.assertEqual(got, ["morning"])
        clk.t = datetime(2026, 11, 30, 17, 30)
        br.tick(); br.tick()
        self.assertEqual(got, ["morning", "evening"])

    def test_tick_without_deliver_returns_text(self):
        st, clk, br = mk()
        out = br.tick()
        self.assertEqual(len(out), 1)
        self.assertIn("Jó reggelt", out[0])

    def test_scheduler_off_is_silent(self):
        st, clk, br = mk()
        br.scheduler = False
        self.assertEqual(br.tick(), [])

    def test_disabled(self):
        st, clk, br = mk()
        st.set_setting("digest.enabled", "0")
        self.assertFalse(br.due("morning"))

    def test_custom_time(self):
        st, clk, br = mk(datetime(2026, 11, 30, 6, 40))
        st.set_setting("digest.time", "06:30")
        self.assertTrue(br.due("morning"))

    def test_evening_sections_and_proposals_need_approval(self):
        st, clk, br = mk(datetime(2026, 11, 30, 17, 0))
        t1 = st.add_task("számla", due="2026-11-30")
        t2 = st.add_task("kész dolog")
        st.set_task(t2, "done")
        st.add_note("holnap fel kell hívni a beszállítót\nmás sor")
        b = br.evening()
        self.assertIn("Ma elkészült", b["text"])
        self.assertIn("kész dolog", b["text"])
        self.assertIn("Vállalás-javaslatok", b["text"])
        kinds = [p["kind"] for p in b["proposals"]]
        self.assertIn("reschedule", kinds)
        self.assertIn("new", kinds)
        # semmi nem hajtódott végre magától
        self.assertEqual(st.get_task(t1)["due"], "2026-11-30")
        self.assertEqual(len(st.list_tasks()), 2)

    def test_approve_reschedule_and_new(self):
        st, clk, br = mk(datetime(2026, 11, 30, 17, 0))
        t1 = st.add_task("számla", due="2026-11-30")
        st.add_note("holnap fel kell hívni a beszállítót")
        br.evening()
        props = br.pending_proposals()
        pr = next(p for p in props if p["kind"] == "reschedule")
        msg = br.approve(pr["id"])
        self.assertIn("2026-12-01", msg)
        self.assertEqual(st.get_task(t1)["due"], "2026-12-01")
        pn = next(p for p in br.pending_proposals() if p["kind"] == "new")
        br.approve(pn["id"])
        self.assertTrue(any(t["source"] == "esti-zárás" for t in st.list_tasks()))
        with self.assertRaises(KeyError):
            br.approve(pr["id"])                      # kétszer nem

    def test_dismiss(self):
        st, clk, br = mk(datetime(2026, 11, 30, 17, 0))
        st.add_task("számla", due="2026-11-30")
        br.evening()
        self.assertTrue(br.dismiss(1))
        self.assertFalse(br.dismiss(1))
        self.assertEqual(br.pending_proposals(), [])

    def test_approve_done_task_is_safe(self):
        st, clk, br = mk(datetime(2026, 11, 30, 17, 0))
        t1 = st.add_task("számla", due="2026-11-30")
        br.evening()
        st.set_task(t1, "done")
        self.assertIn("lezárult", br.approve(1))

    def test_tomorrow_listed(self):
        st, clk, br = mk(datetime(2026, 11, 30, 17, 0))
        st.add_event("fogorvos", datetime(2026, 12, 1, 9, 30))
        self.assertIn("09:30 fogorvos", br.evening()["text"])

    def test_bad_kind(self):
        st, clk, br = mk()
        with self.assertRaises(ValueError):
            br.build("délben")


class RouterEveningTests(unittest.TestCase):
    def test_phrases(self):
        from tests.test_router import make
        a, llm, store, clock = make()
        r = Router(a.registry, None, clock)
        for t in ("esti zárás", "Esti összefoglaló", "zárd le a napot", "mutasd az esti zárást"):
            rt = r.route(t)
            self.assertEqual(rt.name, "brief.evening", t)


if __name__ == "__main__":
    unittest.main()
