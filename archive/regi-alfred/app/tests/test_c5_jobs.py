"""7.1-C5: Forge – ütemezés egy mondatból (job.from_sentence) és feladattábla (job.board)."""
import unittest

from alfred.forge import ForgeError
from alfred.jobboard import LANES, board, split_sentence
from alfred.roster import BY_ID, owner_of
from alfred.router_w50 import w50_rules
from alfred.text import fold
from tests.helpers import make


def route(t):
    return w50_rules(t, fold(t))


class Split(unittest.TestCase):
    def test_schedules(self):
        cases = {"minden reggel 7:30-kor nézd meg a híreket": ("naponta 07:30", "nézd meg a híreket"),
                 "hétköznap 8-kor időjárás": ("hétköznap 08:00", "időjárás"),
                 "minden hétfőn 9 órakor mutasd a heti teendőket": ("hetente hetfo 09:00", "mutasd a heti teendőket"),
                 "3 óránként gép állapota": ("3 óránként", "gép állapota"),
                 "este 9-kor foglald össze a napot": ("naponta 21:00", "foglald össze a napot"),
                 "minden nap délben levelek": ("naponta 12:00", "levelek")}
        for t, (s, a) in cases.items():
            self.assertEqual(split_sentence(t), {"schedule": s, "action": a}, t)

    def test_errors(self):
        for t in ("hírek", "minden reggel", ""):
            with self.assertRaises(ForgeError):
                split_sentence(t)


class Routing(unittest.TestCase):
    def test_routes(self):
        self.assertEqual(route("minden reggel 7:30-kor nézd meg a híreket").name, "job.from_sentence")
        self.assertEqual(route("ütemezd: hétköznap 8-kor időjárás").args, {"text": "hétköznap 8-kor időjárás"})
        self.assertEqual(route("feladattábla").name, "job.board")

    def test_leaves_others_alone(self):
        self.assertIsNone(route("ütemezd naponta 7:30: hírek – news.top"))        # a régi Forge-mondat marad forge.add
        self.assertIsNone(route("minden nap 8-kor emlékeztess a gyógyszerre"))   # emlékeztető, nem ütemezés
        self.assertIsNone(route("minden rendben?"))

    def test_owner(self):
        self.assertEqual(owner_of("job.board"), "forge")
        self.assertLessEqual(len(BY_ID["forge"].tools), 15)


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.a, *_ = make()

    def test_create_with_approval_then_board(self):
        r = self.a.handle("minden reggel 7:30-kor mutasd a teendőket")
        self.assertEqual(r.kind, "approval")
        self.assertIn("task.list", r.text)
        self.assertEqual(self.a.toolbox.forge.jobs(), [])                 # jóváhagyás előtt semmi
        r = self.a.handle("igen")
        self.assertIn("Ütemezve: „Mutasd a teendőket”", r.text)
        jobs = self.a.toolbox.forge.jobs()
        self.assertEqual((jobs[0]["tool"], jobs[0]["sched_text"]), ("task.list", "naponta 07:30"))
        self.a.toolbox.forge.run("Mutasd a teendőket")
        b = board(self.a.toolbox.forge)
        self.assertEqual(b["counts"]["scheduled"], 1)
        self.assertEqual(b["counts"]["done"], 1)
        self.assertIn("Kész (1)", self.a.handle("feladattábla").text)

    def test_pending_lane_and_write_tools_refused(self):
        self.a.handle("minden reggel 7:30-kor mutasd a teendőket")
        b = board(self.a.toolbox.forge, self.a.pending)
        self.assertEqual(b["counts"]["waiting"], 1)
        self.a.handle("nem")
        r = self.a.handle("minden reggel 8-kor új feladat: tejet venni")
        self.assertNotEqual(r.kind, "approval")
        self.assertEqual(self.a.toolbox.forge.jobs(), [])

    def test_lanes_order(self):
        self.assertEqual([k for k, _ in LANES], ["scheduled", "running", "waiting", "done"])


if __name__ == "__main__":
    unittest.main()
