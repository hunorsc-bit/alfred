"""U9 (#81): képernyőkép-regresszió a CI-ban + használhatósági teszt feladatlapja."""
import os
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


@unittest.skipUnless(os.path.isdir(os.path.join(ROOT, "a11y")), "a11y/ nincs a csomagban")
class Regression(unittest.TestCase):
    def test_runner(self):
        js = _read("a11y", "kepek.js")
        self.assertIn("'390x844,1280x800,1920x1200'", js)
        self.assertIn("ctx.clock.setFixedTime(", js)                 # rögzített böngészőóra
        self.assertIn("'#hp-sys'", js)                               # valós gépállapot takarva
        self.assertIn("'#hp-ag-b .d'", js)                           # háttérellenőrzés írta alcímek
        self.assertIn('srv.app.tele.snapshot = lambda:', _read("a11y", "demo.py"))   # rögzített gépállapot
        self.assertIn("const KUSZOB=+(process.env.KUSZOB||200);", js)
        self.assertIn("process.exit(bad?1:0)", js)

    def test_ci_job(self):
        ci = _read(".github", "workflows", "tesztek.yml")
        self.assertIn("kepregresszio:", ci)
        self.assertIn("name: kepalap", ci)
        self.assertIn("node kepek.js osszevet run run/alap run/kul", ci)
        self.assertIn('grep -q "^Képváltozás:"', ci)
        self.assertIn("kepek_minden_tema:", ci)
        self.assertIn("actions: read", ci)

    def test_rule_documented(self):
        self.assertIn("„Képváltozás: <mi és hol>”", _read("CLAUDE.md"))


@unittest.skipUnless(os.path.isdir(os.path.join(ROOT, "docs")), "docs/ nincs a csomagban")
class Usability(unittest.TestCase):
    def test_protocol(self):
        d = _read("docs", "hasznalhatosagi-teszt.md")
        for k in ("nem segítesz", "1 (nagyon nehéz) – 7 (nagyon könnyű)", "DONTESEK D29", "javítandó"):
            self.assertIn(k, d)


if __name__ == "__main__":
    unittest.main()
