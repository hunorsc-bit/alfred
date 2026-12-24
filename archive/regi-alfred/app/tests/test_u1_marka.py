"""U1 (#73): márkakönyv és SVG ikonkészlet."""
import os
import unittest
import xml.etree.ElementTree as ET

from alfred import ui80_icons

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MARKA = os.path.join(ROOT, "docs", "marka.md")


class IconSprite(unittest.TestCase):
    def test_sprite_is_current(self):
        with open(ui80_icons.SPRITE_PATH, encoding="utf-8") as f:
            self.assertEqual(f.read(), ui80_icons.sprite_svg(), "futtasd: cd app && python -m alfred.ui80_icons")

    def test_sprite_is_safe_and_complete(self):
        root = ET.parse(ui80_icons.SPRITE_PATH).getroot()
        ns = "{http://www.w3.org/2000/svg}"
        ids = [s.get("id") for s in root.iter(ns + "symbol")]
        self.assertEqual(sorted(ids), sorted(ui80_icons.ICONS80))
        for el in root.iter():
            tag = el.tag.replace(ns, "")
            self.assertIn(tag, ("svg", "symbol", "path"))
            for k in el.attrib:
                self.assertFalse(k.lower().startswith("on") or "href" in k.lower(), k)

    def test_one_family(self):
        s = ui80_icons.sprite_svg()
        self.assertIn('stroke-width="1.75"', s)
        self.assertIn('stroke="currentColor"', s)
        self.assertNotIn("fill=\"#", s)


@unittest.skipUnless(os.path.isfile(MARKA), "docs/ nincs a kiadási csomagban")
class BrandBook(unittest.TestCase):
    def test_sections_and_links(self):
        md = open(MARKA, encoding="utf-8").read()
        for h in ("## 1. Név", "## 2. Logó", "## 3. Hangnem", "## 4. Színek", "## 5. Tipográfia", "## 6. Ikonok",
                  "## 7. Illusztráció", "## 8. Mozgás", "## 9. Döntések"):
            self.assertIn(h, md)
        for rel in ("arculat/README.md", "arculat/ikonkeszlet.png"):
            self.assertIn(rel, md)
            self.assertTrue(os.path.isfile(os.path.join(ROOT, "docs", rel)), rel)

    def test_token_values_match_themes(self):
        from alfred.ui80_tokens import THEMES
        md = open(MARKA, encoding="utf-8").read()
        by = {t["id"]: t for t in THEMES}
        for tid in ("mica", "grafitmenta"):
            for k in ("bg", "surf", "text", "muted", "acc", "ok", "warn"):
                self.assertIn(f"`{by[tid][k]}`", md, (tid, k))
