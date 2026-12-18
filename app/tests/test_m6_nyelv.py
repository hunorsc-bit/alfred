"""M6: automatikus nyelvi ellenőrzés (M6.1) és magyar dátum/szám formázó + felolvasható alak (M6.2)."""
import os
import unittest
from datetime import date, datetime

from alfred import hufmt, langcheck

PKG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "alfred")


class LangCheckTest(unittest.TestCase):
    def test_package_has_no_english_in_hungarian_texts(self):
        found = langcheck.scan(PKG)
        self.assertEqual(found, [], "\n".join(f"{f} ({k}): {w} – {s[:80]}" for f, k, s, w in found))

    def test_detects_english(self):
        self.assertEqual(langcheck.english_words("Hiba: failed to load the file"), ["failed", "the", "file"])
        self.assertEqual(langcheck.english_words("Loading… kérlek várj"), ["loading"])

    def test_allowlist_and_hungarian_lookalikes(self):
        self.assertEqual(langcheck.english_words("Az Ollama CPU-n fut, most is mind a test hat percig"), [])
        self.assertEqual(langcheck.english_words("Telegram, Tailscale, PIN, OK, Wi-Fi, GPU"), [])
        self.assertEqual(langcheck.english_words("add meg a jelszót"), [])
        self.assertEqual(langcheck.english_words("Indítsd: `python -m alfred --check` vagy sudo apt install x"), [])
        self.assertEqual(langcheck.english_words("Feltöltés kész", allow=["kész"]), [])
        self.assertEqual(langcheck.english_words("save", allow=["save"]), [])

    def test_extractors(self):
        src = 'def f():\n    raise ValueError("a fájl not found")\n    print("Mentés: done")\n    return {"error": "hibás kérés"}\n'
        kinds = langcheck.py_messages(src)
        self.assertIn(("hiba", "a fájl not found"), kinds)
        self.assertIn(("napló", "Mentés: done"), kinds)
        self.assertIn(("hiba", "hibás kérés"), kinds)
        ui = "h('div',{class:'x'},'Save changes'),xBtn('Mentés',f),{placeholder:'Keresés…'},en:{t:'Loading {d}',u:'x'},x:'Betöltés vár'"
        got = langcheck.ui_strings(ui)
        self.assertIn("Save changes", got)
        self.assertIn("Mentés", got)
        self.assertNotIn("Loading {d}", got)
        self.assertIn("Betöltés vár", got)

    def test_setup_texts_hungarian(self):
        from alfred import setupflow
        st = {"model": "qwen3:4b", "net": False, "free_bytes": 0, "need_bytes": 10, "ollama": False,
              "ollama_running": False, "model_ok": False, "igpu": False, "portable": False}
        self.assertEqual(langcheck.english_words(setupflow.format_todo(setupflow.todo(st))), [])


class FormatTest(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(hufmt.num(1234.5), "1 234,5")
        self.assertEqual(hufmt.num(1234567), "1 234 567")
        self.assertEqual(hufmt.num(999), "999")
        self.assertEqual(hufmt.num(0.25), "0,25")
        self.assertEqual(hufmt.num(-5.5), "−5,5")
        self.assertEqual(hufmt.num(3, 2), "3,00")
        self.assertEqual(hufmt.money(12499.6), "12 500 Ft")
        self.assertEqual(hufmt.money(12.5, "€"), "12,50 €")
        self.assertEqual(hufmt.pct(45), "45%")

    def test_dates(self):
        d = date(2026, 12, 12)
        self.assertEqual(hufmt.date(d), "2026. 12. 12.")
        self.assertEqual(hufmt.date(date(2026, 3, 5)), "2026. 03. 05.")
        self.assertEqual(hufmt.date_long(d), "2026. december 12., szombat")
        self.assertEqual(hufmt.date_long(d, weekday=False), "2026. december 12.")
        self.assertEqual(hufmt.dt(datetime(2026, 12, 12, 9, 5)), "2026. 12. 12. 9:05")

    def test_words(self):
        cases = {0: "nulla", 2: "kettő", 12: "tizenkettő", 21: "huszonegy", 100: "száz", 1000: "ezer",
                 1234: "ezerkétszázharmincnégy", 2000: "kétezer", 2026: "kétezer-huszonhat",
                 12500: "tizenkétezer-ötszáz", 1000000: "egymillió", 1250000: "egymillió-kétszázötvenezer"}
        for n, w in cases.items():
            self.assertEqual(hufmt.words(n), w, n)
        self.assertEqual([hufmt.day_word(i) for i in (1, 2, 12, 21, 31)],
                         ["elseje", "másodika", "tizenkettedike", "huszonegyedike", "harmincegyedike"])

    def test_speakable(self):
        s = hufmt.speakable("2026. 12. 12. 9:05-kor; számla 12 500 Ft, kedvezmény 15%, 21,5 fok, 2026. december 24.")
        self.assertIn("kétezer-huszonhat december tizenkettedike", s)
        self.assertIn("kilenc óra öt perckor", s)
        self.assertIn("tizenkétezer-ötszáz forint", s)
        self.assertIn("tizenöt százalék", s)
        self.assertIn("huszonegy egész öt tized", s)
        self.assertIn("december huszonnegyedike", s)
        self.assertNotRegex(s, r"\d")

    def test_voice_uses_it(self):
        from alfred.voice import tts_text
        self.assertEqual(tts_text("Holnap 9:30-kor"), "Holnap kilenc óra harminc perckor")


if __name__ == "__main__":
    unittest.main()
