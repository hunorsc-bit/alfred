import unittest
from datetime import datetime

from alfred.dateparse import parse
from tests.helpers import NOW


def w(s):
    return parse(s, NOW).when


class DateParse(unittest.TestCase):
    def test_cases(self):
        cases = {
            "holnap 14:00": datetime(2026, 11, 21, 14, 0),
            "holnap 14:00-kor hívjam Pétert": datetime(2026, 11, 21, 14, 0),
            "15 perc múlva": datetime(2026, 11, 20, 10, 15),
            "2 óra múlva": datetime(2026, 11, 20, 12, 0),
            "fél óra múlva": datetime(2026, 11, 20, 10, 30),
            "három perc múlva": datetime(2026, 11, 20, 10, 3),
            "hétfőn 9 órakor": datetime(2026, 11, 23, 9, 0),
            "pénteken 8:30": datetime(2026, 11, 27, 8, 30),   # ma péntek -> jövő hét
            "jövő hét szerdán 10:30": datetime(2026, 11, 25, 10, 30),
            "november 25 délután 3": datetime(2026, 11, 25, 15, 0),
            "24 december 18:00": datetime(2026, 12, 24, 18, 0),
            "2026-12-01 9:00": datetime(2026, 12, 1, 9, 0),
            "ma este 7-kor": datetime(2026, 11, 20, 19, 0),
            "holnap reggel": datetime(2026, 11, 21, 8, 0),
            "holnapután délben": datetime(2026, 11, 22, 12, 0),
            "fél 3-kor": datetime(2026, 11, 20, 14, 30),
            "háromnegyed 4": datetime(2026, 11, 20, 15, 45),
            "14:00": datetime(2026, 11, 20, 14, 0),
            "9-re": datetime(2026, 11, 21, 9, 0),         # már elmúlt -> holnap
            "január 5": datetime(2027, 1, 5, 0, 0),       # jövő év
            "ekkor: HOLNAP 9:15": datetime(2026, 11, 21, 9, 15),
        }
        for text, want in cases.items():
            with self.subTest(text):
                self.assertEqual(w(text), want)

    def test_noisy_accents(self):
        self.assertEqual(w("holnap delutan 3 orakor"), datetime(2026, 11, 21, 15, 0))
        self.assertEqual(w("hetfon 9 orakor"), datetime(2026, 11, 23, 9, 0))

    def test_no_date(self):
        for s in ["szia, hogy vagy?", "hívjam fel Pétert", "mennyi 2+2?"]:
            self.assertIsNone(w(s), s)

    def test_rest(self):
        self.assertEqual(parse("holnap 14:00-kor hívjam Pétert", NOW).rest, "hívjam Pétert")
        self.assertEqual(parse("hétfőn 9 órakor fogorvos", NOW).rest, "fogorvos")

    def test_date_only_flag(self):
        p = parse("hétfőn fogorvos", NOW)
        self.assertTrue(p.has_date)
        self.assertFalse(p.has_time)


if __name__ == "__main__":
    unittest.main()
