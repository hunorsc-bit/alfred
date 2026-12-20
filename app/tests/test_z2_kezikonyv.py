"""Z2 (#84): a kézikönyv a valódi menüből, ügynöklistából, csempékből és beállításokból készül, naprakész,
a felületen (Gép és ügynökök → Kézikönyv) olvasható; a telepítési útmutató és a hibaelhárítás a csomagban is ott van."""
import json
import os
import re
import tempfile
import unittest
import urllib.error
import urllib.request
from unittest import mock

from alfred import kezikonyv

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DOCS = os.path.join(ROOT, "docs")
MD = os.path.join(DOCS, "kezikonyv.md")


class RenderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = kezikonyv.render()

    def test_every_agent_with_examples(self):
        from alfred.roster import ROSTER
        for a in ROSTER:
            self.assertIn(f"### {a.team} – {a.func}", self.text)
        sec = self.text.split("## 5.")[1].split("## 6.")[0]
        for part in re.split(r"\n### ", sec)[1:]:
            self.assertIn("| `", part, part.split("\n")[0] + ": nincs példamondat")

    def test_every_nav_item_and_tile(self):
        from alfred.ui80_nav import NAV80
        from alfred.tiles import default_tiles, MODULE_TILES
        for m in NAV80:
            for g in m["groups"]:
                for it in g["items"]:
                    self.assertIn(it["label"], self.text)
        for t in default_tiles():
            if t.id in MODULE_TILES:
                continue
            self.assertIn(t.title, self.text)
        self.assertIn("**Kézikönyv** (Alfréd)", self.text)

    def test_settings_without_internal(self):
        from alfred.settings import SCHEMA
        for k, v in SCHEMA.items():
            if "(belső)" in v[2]:
                self.assertNotIn(f"`{k}`", self.text)
            else:
                self.assertIn(f"`{k}`", self.text)

    def test_no_personal_data_or_secrets(self):
        self.assertNotRegex(self.text, r"[\w.+-]+@(gmail|icloud|outlook)\.")
        from alfred.settings import SECRET_NAMES
        for n in SECRET_NAMES:
            self.assertNotIn(f"| `{n}` |", self.text)

    @unittest.skipUnless(os.path.isfile(MD), "docs/ nincs a csomagban")
    def test_md_is_current(self):
        with open(MD, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), self.text,
                             "docs/kezikonyv.md elavult: cd app && python -m alfred.kezikonyv ../docs/kezikonyv.md")


class DocsTest(unittest.TestCase):
    @unittest.skipUnless(os.path.isdir(DOCS), "docs/ nincs a csomagban")
    def test_guides_exist_and_links_resolve(self):
        for _, _, fn in kezikonyv.FILES:
            p = os.path.join(DOCS, fn)
            self.assertTrue(os.path.isfile(p), fn)
            with open(p, encoding="utf-8") as fh:
                t = fh.read()
            for link in re.findall(r"\]\(([^)#\s]+\.md)", t):
                self.assertTrue(os.path.isfile(os.path.join(DOCS, link)), f"{fn}: {link}")

    @unittest.skipUnless(os.path.isdir(DOCS), "docs/ nincs a csomagban")
    def test_guides_cover_paths(self):
        with open(os.path.join(DOCS, "telepites.md"), encoding="utf-8") as fh:
            t = fh.read()
        for s in ("ellenorzes.cmd", "menu.cmd → S", "menu.cmd → A", "Alfred-hordozhato.cmd", "certutil", "-Vissza", "menu.cmd → R"):
            self.assertIn(s, t)
        with open(os.path.join(DOCS, "hibaelharitas.md"), encoding="utf-8") as fh:
            t = fh.read()
        for s in ("menu.cmd → D", "alfred-hatter.log", "mode.readonly", "-Vissza", "alkalmazásjelszó", "menu.cmd → 7"):
            self.assertIn(s, t)

    def test_shipped_in_package(self):
        ga = os.path.join(ROOT, ".gitattributes")
        if not os.path.isfile(ga):
            self.skipTest("nincs .gitattributes a csomagban")
        with open(ga, encoding="utf-8") as fh:
            t = fh.read()
        for _, _, fn in kezikonyv.FILES:
            self.assertIn(f"docs/{fn} -export-ignore", t)


class ManualApiTest(unittest.TestCase):
    def test_manual_parts_and_fallback(self):
        d = tempfile.mkdtemp()
        r = kezikonyv.manual(d)                     # üres mappa: a kézikönyv akkor is megvan (generálva)
        self.assertEqual([p["id"] for p in r["parts"]], ["kezikonyv"])
        with open(os.path.join(d, "hibaelharitas.md"), "w", encoding="utf-8") as fh:
            fh.write("# H\n")
        self.assertEqual([p["id"] for p in kezikonyv.manual(d)["parts"]], ["kezikonyv", "hibaelharitas"])

    def test_api_manual_readonly_ok(self):
        from tests.helpers import make
        from alfred.web import WebServer
        a, *_ = make()
        a.read_only = lambda: True
        with mock.patch.dict(os.environ, {"ALFRED_DATA": tempfile.mkdtemp()}):
            srv = WebServer(a, "127.0.0.1", 0)
            srv.start_background()
            try:
                req = urllib.request.Request("http://127.0.0.1:%d/api/manual" % srv.port,
                                             headers={"Authorization": "Bearer " + srv.app.token})
                with urllib.request.urlopen(req, timeout=20) as r:
                    d = json.loads(r.read())
                self.assertEqual(d["parts"][0]["id"], "kezikonyv")
                self.assertIn("## 5. Ügynökök", d["parts"][0]["text"])
            finally:
                srv.close()


class UiTest(unittest.TestCase):
    def test_view_wired_and_safe(self):
        from alfred.uiz2 import Z2_JS, Z2_CSS
        from alfred.webui import INDEX_HTML
        self.assertIn("/api/manual", Z2_JS)
        self.assertIn("RENDER.manual=z2Draw", INDEX_HTML)
        self.assertIn("safeUrl(url)", Z2_JS)
        self.assertNotRegex(Z2_JS, r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|eval\(")
        self.assertNotRegex(Z2_CSS + Z2_JS, r"#[0-9a-fA-F]{3,6}\b")

    def test_nav_item(self):
        from alfred.ui80_nav import NAV80
        ids = [it.get("view") for m in NAV80 for g in m["groups"] for it in g["items"]]
        self.assertIn("manual", ids)


if __name__ == "__main__":
    unittest.main()
