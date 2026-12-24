"""E5 (#70): több ügynököt érintő kérés – felbontás, átadás, egy válasz; naplózva, nem olvasó lépés jóváhagyással."""

import json
import unittest

from alfred import coord90, golden60
from alfred.eval60 import Merleg
from tests.helpers import make


class Base(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.store, self.clock = make()

    def audit(self, kind):
        return [json.loads(r["detail"]) for r in self.store.db.execute("SELECT * FROM audit WHERE kind=? ORDER BY id", (kind,))]


class Decompose(Base):
    def test_golden_multi(self):
        multi = [x for x in golden60.MULTI if x[1]]
        self.assertGreaterEqual(len(multi), 10)
        for q, acc in golden60.MULTI:
            d = coord90.decompose(self.a.router, q)
            self.assertEqual(tuple(x["name"] for x in d) if d else (), acc, q)
            if d:
                self.assertGreaterEqual(len({x["agent"] for x in d}), 2, q)

    def test_merleg_group(self):
        mg = Merleg(self.store, "t", router=self.a.router)
        r = mg.run(groups=["multi"], save=False)
        self.assertEqual(r["groups"]["multi"]["pct"], 100, r["groups"]["multi"].get("fails"))

    def test_same_agent_and_payload_are_not_split(self):
        for t in ("mik a teendőim és mik a teendőim", "jegyzet: tej és kenyér", "keress zenét: queen és abba",
                  "szia, hogy vagy", "tervezd meg és csináld"):
            self.assertIsNone(coord90.decompose(self.a.router, t), t)


class Run(Base):
    def test_read_only_steps_run_at_once_in_one_answer(self):
        r = self.a.handle("mennyi az akku és figyelők állapota")
        self.assertTrue(r.text.startswith("Összefogva (Jarvis + Forge):"), r.text)
        self.assertIn("1. Jarvis: ", r.text)
        self.assertIn("2. Forge: Figyelők:", r.text)
        steps = self.audit("coord_step")
        self.assertEqual([(s["agent"], s["tool"], s["ok"]) for s in steps],
                         [("jarvis", "sys.battery", True), ("forge", "watch.status", True)])
        self.assertEqual(self.audit("coord_split")[0]["steps"], [["jarvis", "sys.battery"], ["forge", "watch.status"]])

    def test_write_step_needs_plan_approval(self):
        r = self.a.handle("emlékeztess holnap 9-kor a számlára és mik a teendőim")
        self.assertEqual(r.kind, "question")
        self.assertIn("Ez több ügynököt érint (Chronos + Friday)", r.text)
        self.assertIn("1. Chronos: emlékeztess holnap 9-kor a számlára  → reminder.add (ír)", r.text)
        self.assertEqual(self.store.list_events(kind="reminder"), [])          # még semmi nem történt
        r = self.a.handle("mehet")
        self.assertTrue(r.text.startswith("Összefogva (Chronos + Friday):"), r.text)
        self.assertEqual(len(self.store.list_events(kind="reminder")), 1)
        self.assertEqual(len(self.audit("coord_step")), 2)

    def test_rejected_plan_does_nothing(self):
        self.a.handle("nézd meg az időjárást és tegyél be holnap 10-re egy sétát a naptárba")
        r = self.a.handle("nem")
        self.assertIn("elvetettem", r.text)
        self.assertEqual(self.store.list_events(kind="event"), [])
        self.assertEqual(self.audit("coord_step"), [])

    def test_plan_mode_off_disables_coordinator(self):
        from alfred.settings import Settings
        self.a.settings = Settings(self.store)
        self.a.handle("terv mód ki")
        r = self.a.handle("mennyi az akku és figyelők állapota")
        self.assertNotIn("Összefogva", r.text)

    def test_destructive_step_is_never_split_into_plan(self):
        nid = self.store.add_note("x")
        d = coord90.decompose(self.a.router, f"töröld a {nid}. jegyzetet és mik a teendőim")
        if d:                                                    # ha az útválasztó felbontja, a koordinátor akkor sem futtatja
            r = coord90.offer(self.a, f"töröld a {nid}. jegyzetet és mik a teendőim")
            self.assertIsNone(r)
        self.assertIsNotNone(self.store.get_note(nid))


if __name__ == "__main__":
    unittest.main()
