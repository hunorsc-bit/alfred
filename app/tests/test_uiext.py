import os
import re
import shutil
import subprocess
import tempfile
import unittest

from alfred.webui import INDEX_HTML
from alfred import uiext


class UiExtTests(unittest.TestCase):
    def test_markers_replaced(self):
        for m in ("@@HUD_JS@@", "@@HUD_CSS@@", "@@EXT_JS@@", "@@EXT_CSS@@"):
            self.assertNotIn(m, INDEX_HTML)
        self.assertIn("function xInbox", INDEX_HTML)

    def test_no_inner_html_or_external_loads(self):
        self.assertNotIn("innerHTML", uiext.EXT_JS)
        self.assertNotIn("eval(", uiext.EXT_JS)
        self.assertIsNone(re.search(r"https?://(?!www\.w3\.org)", uiext.EXT_JS + uiext.EXT_CSS))

    def test_i18n_keys_complete(self):
        js = uiext.EXT_JS
        hu = set(re.findall(r"([a-z_0-9]+):'", js.split("en:{")[0].split("hu:{")[1]))
        en = set(re.findall(r"([a-z_0-9]+):'", js.split("en:{")[1].split("const SETLBL_EN")[0]))
        self.assertEqual(hu ^ en, set())
        used = set(re.findall(r"xt\('([a-z_A-Z0-9]+)'\)", js))
        self.assertEqual({k for k in used if not k.endswith("_")} - hu, set())

    @unittest.skipUnless(shutil.which("node"), "nincs node")
    def test_js_syntax(self):
        js = re.search(r"<script>(.*)</script>", INDEX_HTML, re.S).group(1)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "ui.js")
            open(p, "w", encoding="utf-8").write(js)
            r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
