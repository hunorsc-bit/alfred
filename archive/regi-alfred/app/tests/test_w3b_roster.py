"""W3B.10: az iroda-csapat (Stark, Zeus, Athena, Gecko) bemutatkozása valós adatból, önellenőrzés, kártyák."""
import unittest

from alfred import health
from alfred.roster import Team, ROSTER, validate_roster
from tests.helpers import make


class OfficeTeamTests(unittest.TestCase):
    def setUp(self):
        self.a, _, self.st, _ = make()
        self.team = Team(self.a)

    def tile(self, aid):
        return next(t for t in self.team.tiles() if t["id"] == aid)

    def test_new_agents_active_and_valid(self):
        for aid in ("stark", "zeus", "athena", "kassza"):
            ag = next(x for x in ROSTER if x.id == aid)
            self.assertTrue(ag.active)
            self.assertLessEqual(len(ag.tools), 15)
        self.assertEqual(validate_roster(tool_names=set(self.a.toolbox.tools)), [])

    def test_zeus_line_reflects_data(self):
        self.assertIn("Még nincs ügyfél", self.tile("zeus")["line"])
        self.a.toolbox.clients.add("Kiss Anna", email="anna@pelda.hu")
        self.assertIn("1 ügyfél", self.tile("zeus")["line"])
        self.assertEqual(self.tile("zeus")["state"], "limited")          # levelezés nincs bekötve – őszinte állapot

    def test_athena_line(self):
        t = self.tile("athena")
        self.assertIn("0 nyitott számla", t["line"])
        self.assertIn("2 lánc", t["line"])

    def test_kassza_shows_count_not_amount(self):
        self.a.toolbox.finance.add_expense(4500, "étterem")
        line = self.tile("kassza")["line"]
        self.assertIn("1 kiadást", line)
        self.assertNotIn("4500", line.replace(" ", ""))

    def test_stark_state_is_real(self):
        t = self.tile("stark")
        self.assertIn(t["state"], ("ok", "limited"))
        if t["state"] == "limited":
            self.assertIn("PDF", t["reason"])

    def test_health_office_checks(self):
        names = [c.name for c in health._office(self.a)]
        for n in ("Stark: Kimenet mappa", "Stark: PDF-készítő", "Zeus: ügyfelek", "Athena: számlák", "Athena: láncok"):
            self.assertIn(n, names)


if __name__ == "__main__":
    unittest.main()
