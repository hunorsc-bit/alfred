"""E2 (#67): eszköz-hiánylista ügynökönként, legfeljebb 15 eszközzel."""
import os
import sqlite3
import unittest
from datetime import datetime

from alfred import toolgap
from tests.helpers import make

DOC = os.path.join(os.path.dirname(__file__), "..", "..", "docs", "eszkoz-hianylista.md")


class HianylistaTest(unittest.TestCase):
    def test_nincs_hiba_es_15_alatt(self):
        a, *_ = make()
        self.assertEqual(toolgap.problems(a.toolbox.tools), [])
        for aid, tools in toolgap.plan().items():
            self.assertLessEqual(len(tools), 15, aid)

    def test_minden_csomagban_van_sor(self):
        for pkg in toolgap.PACKAGES:
            self.assertTrue([g for g in toolgap.GAPS if g[3] == pkg], pkg)

    def test_athelyezes_a_forrasbol_tunik_el(self):
        p = toolgap.plan()
        for tool, src, dst, _ in toolgap.MOVES:
            self.assertNotIn(tool, p[src])
            self.assertIn(tool, p[dst])

    def test_hibat_jelez_ha_foglalt(self):
        old = toolgap.GAPS
        try:                                          # egy sor, amelynek eszköze már egy másik ügynöknél van
            toolgap.GAPS = old + [(99, "friday", "mail.list", "9.1", "read", "teszt", "teszt", r"x")]
            self.assertTrue(any("már létező" in e for e in toolgap.problems()))
        finally:
            toolgap.GAPS = old

    def test_kerdesnaplo_ujrarangsorol(self):
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE traces (id INTEGER PRIMARY KEY, ts TEXT, text TEXT, kind TEXT, ok INT)")
        now = datetime(2026, 12, 18, 12)
        rows = [("mennyi az akku töltöttség", "chat", 1), ("merül az akku?", "clarify", 1),
                ("tedd át a megbeszélést holnapra", "chat", 1), ("mennyi az akku", "intent", 1),
                ("régi akku kérdés", "chat", 1)]
        for i, (t, k, ok) in enumerate(rows):
            ts = "2026-12-10T10:00:00" if i < 4 else "2026-01-01T10:00:00"
            db.execute("INSERT INTO traces (ts,text,kind,ok) VALUES (?,?,?,?)", (ts, t, k, ok))
        u = toolgap.usage(db, 60, now)
        self.assertEqual(u["requests"], 4)
        self.assertEqual(u["missed"], 3)
        self.assertEqual(u["hits"], {"sys.battery": 2, "calendar.move": 1})
        self.assertEqual(toolgap.ranked(u["hits"])[0][2], "sys.battery")
        md = toolgap.render_md(u)
        self.assertIn("(napló: 2)", md)

    @unittest.skipUnless(os.path.isfile(DOC), "docs/ nincs a kiadási csomagban")
    def test_dokumentum_naprakesz(self):
        with open(DOC, encoding="utf-8") as f:
            self.assertEqual(f.read(), toolgap.render_md(),
                             "futtasd: python -m alfred.toolgap ../docs/eszkoz-hianylista.md")


if __name__ == "__main__":
    unittest.main()
