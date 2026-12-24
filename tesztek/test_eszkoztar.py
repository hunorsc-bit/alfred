"""Az eszköztár és a tudástár épsége: minden régi eszköz megtalálható, minden hivatkozás él."""

import csv
import re
import unittest
from pathlib import Path

import alfred.mag  # noqa: F401 – betölti az összes eszközt
from alfred.eszkozok import ESZKOZOK

GYOKER = Path(__file__).resolve().parents[1]


class Eszkoztar(unittest.TestCase):
    def test_minden_regi_eszkoz_elerheto(self):
        with (GYOKER / "eszkoztar/regi-eszkozok.csv").open(encoding="utf-8", newline="") as f:
            sorok = list(csv.DictReader(f, delimiter=";"))
        self.assertEqual(len({s["eszkoz"] for s in sorok}), 359)
        for s in sorok:
            self.assertIn(s["allapot"], ("Kész", "Beépíthető", "Tartalék"), s["eszkoz"])
            self.assertRegex(s["fomenu"], r"^0\d ")
            fajl = GYOKER / "archive/regi-alfred" / s["regi_fajl"]
            self.assertTrue(fajl.is_file(), s["regi_fajl"])
            self.assertEqual(s["allapot"] == "Kész", bool(s["uj_neve"]), s["eszkoz"])
            uj = re.match(r"([a-z]+\.[a-z]+)\b", s["uj_neve"])
            if uj and not s["uj_neve"].startswith(("hang.", "agy.")):
                self.assertIn(uj[1], ESZKOZOK, s["eszkoz"])

    def test_hivatkozasok_elnek(self):
        for lap in [*(GYOKER / "tudastar").rglob("*.md"), *(GYOKER / "eszkoztar").rglob("*.md"), GYOKER / "archive/OLVASS-EL.md", GYOKER / "README.md"]:
            for cel in re.findall(r"\]\(([^)\s#]+)", lap.read_text(encoding="utf-8")):
                if not cel.startswith(("http", "mailto")):
                    self.assertTrue((lap.parent / cel).exists(), f"{lap.name}: {cel}")
