"""5.0 F4: teljes angol felület – fordítótábla és fordítóréteg."""
import re
import unittest

from alfred import commands
from alfred.ui_en import UI_EN, EN_JS
from alfred.webui import INDEX_HTML


class EnglishUITests(unittest.TestCase):
    def test_table_is_clean(self):
        self.assertGreater(len(UI_EN), 1000)
        for k, v in UI_EN.items():
            self.assertTrue(k.strip() and v.strip(), k)
            self.assertEqual(k, k.strip())
            self.assertNotIn("<", v)                                   # csak szöveg, nincs HTML
            self.assertFalse(re.search(r"[őű]", v), (k, v))            # az angolban nincs magyar betű

    def test_commands_are_not_translated(self):
        """A parancsszöveg (amit beírsz / a gomb elküld) magyar marad – az útválasztó magyarul ért."""
        cmds = {e["ex"].strip() for e in commands.entries()}
        self.assertFalse(cmds & set(UI_EN), sorted(cmds & set(UI_EN))[:5])

    def test_translator_wired_and_safe(self):
        self.assertIn("function xTrApply()", INDEX_HTML)
        self.assertIn("xTrApply()}", INDEX_HTML)                      # a nyelvváltás hívja
        self.assertIn(".msg,[data-notr],textarea", EN_JS)             # csevegés és bevitel kimarad
        self.assertNotIn("innerHTML", EN_JS)
        self.assertIn("location.reload()", EN_JS)                     # vissza magyarra: újratöltés


if __name__ == "__main__":
    unittest.main()
