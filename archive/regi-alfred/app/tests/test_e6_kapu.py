"""E6 (#71): eszközminőség-kapu – a CI-ban fut, és piros, ha egy eszköznél valami hiányzik."""

import os
import unittest

from alfred import toolgate
from alfred.toolgap import GAPS
from alfred.tools import Tool


class Gate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tb, cls.st, cls.tmp = toolgate._toolbox()
        cls.found = toolgate.audit(cls.tb)
        cls.base = toolgate.load_base()

    @classmethod
    def tearDownClass(cls):
        cls.st.db.close()

    def test_gate_is_green(self):
        self.assertEqual(toolgate.new_gaps(self.found, self.base), {}, toolgate.report(self.found, self.base))

    def test_base_holds_no_security_gap_and_only_old_tools(self):
        for name, miss in self.base.items():
            self.assertFalse(set(miss) & set(toolgate.SECURITY), name)
            self.assertTrue(set(miss) <= set(toolgate.CHECKS), name)
        for g in GAPS:                                     # a 9.0-s (E3/E4) eszközök teljesek – nincsenek az alapállapotban
            self.assertNotIn(g[2], self.base, g[2])
            self.assertNotIn(g[2], self.found, (g[2], self.found.get(g[2])))

    def test_every_foreign_reader_is_marked(self):
        for name, t in self.tb.tools.items():
            if toolgate.FOREIGN.match(name):
                self.assertTrue(t.untrusted_output, name)

    def test_new_incomplete_tool_turns_gate_red(self):
        class TB:
            tools = {}
        tb = TB()
        nm = "proba" + ".uj"
        tb.tools[nm] = Tool(nm, "does something", "read", {}, lambda: {})
        tb.tools["web" + ".probaolvaso"] = Tool("web" + ".probaolvaso", "weboldal olvasása és kivonata", "read", {}, lambda: {})
        tb.tools["rossz" + ".szint"] = Tool("rossz" + ".szint", "valami írás a helyi adatbázisba", "read", {}, lambda: {})
        tb.tools["rossz" + ".szint"].risk = "maybe"
        found = toolgate.audit(tb, tests_text="")
        self.assertEqual(found[nm], ["teszt", "leiras", "peldamondat", "merleg"])
        new = toolgate.new_gaps(found, {"web.probaolvaso": ["teszt", "idegen"]})
        self.assertIn("idegen", new["web.probaolvaso"])            # biztonsági pont: alapállapottal sem mentesül
        self.assertIn("szint", new["rossz.szint"])
        self.assertIn("PIROS", toolgate.report(found, {}))

    def test_base_can_only_shrink(self):
        base = {"a.b": ["teszt", "merleg"], "c.d": ["teszt"]}
        found = {"a.b": ["merleg"], "e.f": ["teszt"]}
        self.assertEqual(toolgate.shrink(found, base), {"a.b": ["merleg"]})
        self.assertEqual(toolgate.fixed(found, base), ["a.b: teszt", "c.d: teszt"])

    def test_ci_runs_the_gate(self):
        wf = os.path.join(toolgate.ROOT, "..", ".github", "workflows", "tesztek.yml")
        if not os.path.isfile(wf):
            self.skipTest(".github/ nincs a kiadási csomagban")
        self.assertIn("python -m alfred.toolgate", open(wf, encoding="utf-8").read())


if __name__ == "__main__":
    unittest.main()
