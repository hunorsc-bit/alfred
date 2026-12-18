import unittest

from alfred import planmode
from alfred.settings import Settings
from tests.helpers import make


class SplitTest(unittest.TestCase):
    def test_connectors(self):
        self.assertEqual(planmode.split_steps("feladat: a, majd feladat: b, aztán feladattábla"),
                         ["feladat: a", "feladat: b", "feladattábla"])
        self.assertEqual(planmode.split_steps("feladat: a; feladat: b"), ["feladat: a", "feladat: b"])
        self.assertEqual(planmode.split_steps("tervezd meg: 1) feladat: a 2) feladat: b"), ["feladat: a", "feladat: b"])
        self.assertEqual(planmode.split_steps("feladat: a és utána feladat: b"), ["feladat: a", "feladat: b"])

    def test_auto_ignores_multiline_and_semicolon(self):
        self.assertEqual(len(planmode.split_steps("diasor X: a\nb", auto=True)), 1)
        self.assertEqual(len(planmode.split_steps("jegyzet: a; b", auto=True)), 1)

    def test_single_step_is_not_a_plan(self):
        a, *_ = make()
        self.assertIsNone(planmode.build(a, "feladat: tej vásárlás"))


class PlanFlowTest(unittest.TestCase):
    def setUp(self):
        self.a, *_ = make()
        self.a.settings = Settings(self.a.store)

    def tasks(self):
        return [r["title"] for r in self.a.store.db.execute("SELECT title FROM tasks ORDER BY id")]

    def test_plan_first_then_execute(self):
        r = self.a.handle("feladat: tej, majd feladat: kenyér, aztán feladattábla")
        self.assertEqual(r.kind, "question")
        self.assertIn("Terv (3 lépés)", r.text)
        self.assertIn("task.add", r.text)
        self.assertEqual(self.tasks(), [])                       # még semmi nem futott
        r = self.a.handle("mehet a terv")
        self.assertIn("Terv kész (3 lépés)", r.text)
        self.assertEqual(self.tasks(), ["tej", "kenyér"])
        self.assertIsNone(self.a.plan_pending)

    def test_skip_and_reject(self):
        self.a.handle("feladat: a, majd feladat: b, majd feladat: c")
        r = self.a.handle("hagyd ki a 2. lépést")
        self.assertIn("Terv (2 lépés)", r.text)
        self.assertNotIn("feladat: b", r.text)
        r = self.a.handle("nem")
        self.assertIn("elvetettem", r.text)
        self.assertEqual(self.tasks(), [])

    def test_other_request_drops_plan(self):
        self.a.handle("feladat: a, majd feladat: b")
        self.a.handle("feladat: c")
        self.assertIsNone(self.a.plan_pending)
        self.assertEqual(self.tasks(), ["c"])

    def test_forced_plan_marks_unclear_step(self):
        r = self.a.handle("tervezd meg: feladat: a; mondj egy viccet")
        self.assertIn("kimarad", r.text)
        self.a.handle("igen")
        self.assertEqual(self.tasks(), ["a"])

    def test_destructive_step_never_planned(self):
        p = planmode.build(self.a, "feladat: a, majd töröld a konyvelo ügynököt", forced=True)
        bad = [s for s in p["steps"] if not s["ok"]]
        self.assertEqual(len(bad), 1)
        self.assertIn("törlés", bad[0]["why"])

    def test_approval_step_pauses_and_resumes(self):
        r = self.a.handle("tervezd meg: feladat: a; ütemezd: naponta 7-kor milyen idő lesz holnap; feladat: b")
        self.assertIn("jóváhagyást kér", r.text)
        r = self.a.handle("igen")
        self.assertEqual(r.kind, "approval")
        self.assertIn("2/3. lépés", r.text)
        self.assertEqual(self.tasks(), ["a"])
        r = self.a.handle("igen")
        self.assertIn("Terv kész (3 lépés)", r.text)
        self.assertEqual(self.tasks(), ["a", "b"])

    def test_denied_approval_stops_plan(self):
        self.a.handle("tervezd meg: feladat: a; ütemezd: naponta 7-kor milyen idő lesz holnap; feladat: b")
        self.a.handle("igen")
        self.a.handle("nem")
        self.assertIsNone(self.a.plan_run)
        self.assertEqual(self.tasks(), ["a"])

    def test_mode_off(self):
        r = self.a.handle("terv mód ki")
        self.assertIn("KIkapcsolva", r.text)
        r = self.a.handle("feladat: a, majd feladat: b")
        self.assertNotEqual(r.kind, "question")
        r = self.a.handle("tervezd meg: feladat: x, majd feladat: y")     # az előtag kikapcsolt módban is terv
        self.assertIn("Terv (2 lépés)", r.text)
        self.a.handle("terv mód be")
        self.assertTrue(planmode.enabled(self.a))


if __name__ == "__main__":
    unittest.main()
