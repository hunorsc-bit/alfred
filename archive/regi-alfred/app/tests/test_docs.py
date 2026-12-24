"""A generált dokumentáció naprakész-e (a docs/ csak a repóban van, a kiadási zipben nincs)."""

import os
import unittest

from alfred import docgen
from alfred.roster import ROSTER

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
AGENTS_MD = os.path.join(ROOT, "docs", "ugynokok.md")


class DocsTest(unittest.TestCase):
    def test_render_lists_every_agent_and_tool(self):
        text = docgen.render()
        for a in ROSTER:
            self.assertIn(f'<a id="{a.id}"></a>', text)
            for name in a.tools:
                self.assertIn(f"`{name}`", text)

    @unittest.skipUnless(os.path.isfile(AGENTS_MD), "docs/ nincs a kiadási csomagban")
    def test_agents_md_is_current(self):
        with open(AGENTS_MD, encoding="utf-8") as f:
            stored = f.read()
        self.assertEqual(stored, docgen.render(),
                         "docs/ugynokok.md elavult: cd app && python -m alfred.docgen ../docs/ugynokok.md")


if __name__ == "__main__":
    unittest.main()
