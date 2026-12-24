"""Csapatkézikönyv-generátor (docs/csapat/build.py): lefut, minden fejezet és ügynök benne van, személyes adat nincs."""
import os
import re
import subprocess
import sys
import unittest

from alfred.roster import ROSTER

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BUILD = os.path.join(ROOT, "docs", "csapat", "build.py")


@unittest.skipUnless(os.path.exists(BUILD), "a docs/ mappa nincs a kiadási csomagban")
class CsapatPdfTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = dict(os.environ, TESZTEK="1")
        subprocess.run([sys.executable, BUILD], check=True, env=env, capture_output=True, timeout=300)
        with open(os.path.join(ROOT, "docs", "csapat", "ki", "kezikonyv.html"), encoding="utf-8") as f:
            cls.html = f.read()

    def test_fejezetek(self):
        for h in ("1. Összefoglaló", "2. Marketing", "3. DevOps", "4. Frontend", "5. Backend", "Függelék"):
            self.assertIn(f"<h1>{h}</h1>", self.html)

    def test_minden_ugynok(self):
        for a in ROSTER:
            self.assertIn(a.team.replace("&", "&amp;"), self.html, a.id)

    def test_nincs_szemelyes_adat(self):
        self.assertIsNone(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", self.html))
        self.assertNotIn("<script", self.html)
        self.assertNotRegex(self.html, r"https?://")


if __name__ == "__main__":
    unittest.main()
