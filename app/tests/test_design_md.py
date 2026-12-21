"""DESIGN.md (gyökér) nem csúszhat el a tokenfájltól: a táblázatbeli értékek = a generált CSS értékei."""

import os
import re
import unittest

from alfred import ui80_tokens

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DESIGN = os.path.join(ROOT, "DESIGN.md")


def _css_value(css: str, name: str):
    m = re.search(re.escape(name) + r"\s*:\s*([^;}\n]+)", css)
    return m.group(1).strip() if m else None


class DesignMdTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(DESIGN, encoding="utf-8") as f:
            cls.text = f.read()
        cls.css = ui80_tokens.BASE_CSS + ui80_tokens.T80_CSS
        cls.rows = re.findall(r"^\| `(--[a-z0-9-]+)` \| ([^|]+?) \|", cls.text, re.M)

    def test_has_token_tables(self):
        names = {n for n, _ in self.rows}
        for n in ("--fs-xs", "--fs-4xl", "--s1", "--s7", "--target", "--t-in", "--ease-out"):
            self.assertIn(n, names)

    def test_values_match_tokens(self):
        for name, val in self.rows:
            with self.subTest(token=name):
                self.assertEqual(_css_value(self.css, name), val.strip())

    def test_named_role_tokens_exist(self):
        for n in re.findall(r"`(--[a-z0-9-]+)`", self.text):
            with self.subTest(token=n):
                self.assertIsNotNone(_css_value(self.css, n), n + " nincs a tokenek között")

    def test_links_point_to_existing_files(self):
        for target in re.findall(r"\]\(((?:docs|app)/[^)#]+)\)", self.text):
            if "frontend-tudastar" in target:      # másik ágon él (tudastar-2026-12-20)
                continue
            with self.subTest(link=target):
                self.assertTrue(os.path.exists(os.path.join(ROOT, target)), target)


if __name__ == "__main__":
    unittest.main()
