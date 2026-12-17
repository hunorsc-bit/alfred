import os
import tempfile
import unittest
from unittest import mock

from alfred import fulltest


class FullTestParse(unittest.TestCase):
    def test_unittest_ok(self):
        u = fulltest.parse_unittest("....\n----\nRan 1435 tests in 80.1s\n\nOK (skipped=3)\n")
        self.assertEqual(u["ran"], 1435)
        self.assertTrue(u["ok"])
        self.assertIn("skipped=3", u["detail"])

    def test_unittest_failed(self):
        u = fulltest.parse_unittest("FAIL: test_a (tests.test_x.T)\nERROR: test_b (tests.test_y.T)\n"
                                    "Ran 10 tests in 1s\n\nFAILED (failures=1, errors=1)\n")
        self.assertFalse(u["ok"])
        self.assertEqual(len(u["bad"]), 2)

    def test_selfcheck(self):
        s = fulltest.parse_selfcheck("OK 300 · előfeltétel 2 · jóváhagyást kért 9 · HIBA 1\n\nHibák:\n  steve | x | kivétel\n")
        self.assertEqual(s["errors"], 1)
        self.assertEqual(s["list"], ["steve | x | kivétel"])
        self.assertIsNone(fulltest.parse_selfcheck("semmi")["errors"])

    def test_manual_items_newest_section_only(self):
        card = ("TESZTKARTYA win-9.01 (proba) - pontonkent\n1. Elso\n   [ ] egy\n   [ ] ketto\n\n"
                "TESZTKARTYA win-9.00 (regi) - pontonkent\n   [ ] regi pont\n")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "k.txt")
            with open(p, "w", encoding="utf-8") as f:
                f.write(card)
            title, items = fulltest.manual_items(p)
        self.assertEqual(title, "TESZTKARTYA win-9.01 (proba)")
        self.assertEqual(items, ["egy", "ketto"])

    def test_real_card_has_items(self):
        title, items = fulltest.manual_items()
        self.assertTrue(title.startswith("TESZTKARTYA win-"))
        self.assertTrue(items)

    def test_run_and_report(self):
        outs = iter([(0, "Ran 5 tests in 1s\n\nOK\n", 1), (1, "OK 9 · HIBA 2\n\nHibák:\n  a | b | c\n", 2)])
        with mock.patch.object(fulltest, "_run", side_effect=lambda *a, **k: next(outs)):
            res = fulltest.run(check=False)
        self.assertFalse(res["ok"])
        txt = fulltest.report(res)
        self.assertTrue(txt.startswith("ÖSSZESÍTÉS: HIBA"))
        self.assertIn("1. Tesztcsomag: OK | 5 teszt", txt)
        self.assertIn("2. Önellenőrzés: HIBA | HIBA 2", txt)
        self.assertIn("     - a | b | c", txt)
        self.assertIn("Kézzel kipróbálandó", txt)

    def test_all_green(self):
        outs = iter([(0, "Ran 5 tests in 1s\n\nOK\n", 1), (0, "OK 9 · HIBA 0\n", 2), (0, "✓ minden rendben\n", 1)])
        with mock.patch.object(fulltest, "_run", side_effect=lambda *a, **k: next(outs)):
            res = fulltest.run(check=True)
        self.assertTrue(res["ok"])
        self.assertTrue(fulltest.report(res).startswith("ÖSSZESÍTÉS: RENDBEN"))


class FullTestWiring(unittest.TestCase):
    ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    def read(self, name, enc="utf-8-sig"):
        with open(os.path.join(self.ROOT, name), encoding=enc) as f:
            return f.read()

    def test_teszt_cmd_one_command(self):
        c = self.read("teszt.cmd", "ascii")
        self.assertIn("-Mod TeljesTeszt", c)
        self.assertIn("chcp 65001", c)

    def test_menu_and_ps(self):
        self.assertIn('"T" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod TeljesTeszt',
                      self.read("menu.cmd", "ascii"))
        ps = self.read("alfred-win.ps1")
        self.assertRegex(ps, r"ValidateSet\([^)]*'TeljesTeszt'")
        self.assertIn("'-m', 'alfred.fulltest'", ps[ps.index("if ($Mod -eq 'TeljesTeszt')"):])


if __name__ == "__main__":
    unittest.main()
