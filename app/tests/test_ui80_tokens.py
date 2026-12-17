"""UI-80 F1: design tokenek, 20 téma, kontraszt (WCAG), vendorolt betűk és a /fonts/ útvonal."""
import json
import os
import re
import tempfile
import unittest
import urllib.error
import urllib.request

from alfred import ui80_tokens as U
from alfred.web import WebServer
from alfred.webui import INDEX_HTML
from tests.helpers import make

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KEYS = ("id", "name", "label", "layout", "bg", "surf", "surf2", "line", "text", "muted", "acc", "onAcc", "acc2", "accInk",
        "warn", "ok", "font", "head", "mono", "r", "rs", "hw", "case", "navBg", "cmdBg", "cmdText", "border", "shadow",
        "navLine", "blur", "source", "purpose")
PAIRS = (("text", "surf"), ("muted", "surf"), ("muted", "surf2"), ("onAcc", "acc"), ("text", "surf2"), ("accInk", "acc2"))
def _read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


IDS = ("mica", "grafitmenta", "turkizfokusz", "okosotthon", "arany", "naplo", "nagykontraszt", "puhakerek", "neonlabor",
       "orchideauveg", "alapzold", "jarvishud", "feketelyuk", "neumorf", "uveghatas", "brutalista", "minimalmono",
       "kartyafuzet", "ejszakai", "retroterminal")


class ThemeDataTests(unittest.TestCase):
    def test_twenty_themes_with_every_key(self):
        self.assertEqual(tuple(t["id"] for t in U.THEMES), IDS)
        for t in U.THEMES:
            self.assertEqual(sorted(t), sorted(KEYS), t["id"])
            self.assertIn(t["layout"], ("sidebar", "rail", "top"), t["id"])

    @unittest.skipUnless(os.path.isfile(os.path.join(ROOT, "docs", "terv", "8.0-ui-ux-terv.md")), "docs/ nincs a kiadási csomagban")
    def test_same_data_as_the_plan(self):          # a 6.1-es JSON a forrás: kézi átírás nincs
        s = _read(os.path.join(ROOT, "docs", "terv", "8.0-ui-ux-terv.md"))
        sec = s[s.index("### 6.1 Témák"):s.index("### 6.2")]
        start = sec.index("```json") + 7
        self.assertEqual(json.loads(sec[start:sec.index("```", start)]), U.THEMES)

    def test_contrast_at_least_4_5(self):
        for t in U.THEMES:
            for a, b in PAIRS:
                self.assertGreaterEqual(round(U.contrast(t[a], t[b]), 2), 4.5, f"{t['id']}: {a}/{b}")

    def test_contrast_formula(self):
        self.assertAlmostEqual(U.contrast("#000000", "#ffffff"), 21.0, places=2)
        self.assertAlmostEqual(U.contrast("#fff", "#ffffff"), 1.0, places=3)

    def test_light_and_dark(self):
        dark = {t["id"] for t in U.THEMES if U.is_dark(t)}
        self.assertEqual(dark, {"grafitmenta", "okosotthon", "arany", "neonlabor", "orchideauveg",
                                "alapzold", "jarvishud", "feketelyuk", "uveghatas", "ejszakai", "retroterminal"})


class CssTests(unittest.TestCase):
    def block(self, tid):
        m = re.search(r"\[data-theme=" + tid + r"\]\{([^}]*)\}", U.T80_CSS)
        self.assertIsNotNone(m, tid)
        return dict(p.split(":", 1) for p in m.group(1).split(";"))

    def test_block_per_theme_with_tokens_and_legacy_names(self):
        for t in U.THEMES:
            v = self.block(t["id"])
            for k in ("--bg", "--surf", "--surf2", "--ink", "--dim", "--acc", "--on-acc", "--acc-soft", "--acc-ink", "--r",
                      "--font", "--font-head", "--font-mono", "--layout",
                      "--card", "--soft", "--accSoft", "--acc2", "--dark", "color-scheme"):
                self.assertIn(k, v, f"{t['id']} {k}")
            self.assertEqual(v["--surf"], t["surf"])
            self.assertEqual(v["--card"], "var(--surf)")
            self.assertEqual(v["--soft"], "var(--surf2)")
            self.assertEqual(v["color-scheme"], "dark" if U.is_dark(t) else "light")

    def test_gradient_bg_has_solid_fallback(self):
        self.assertEqual(self.block("orchideauveg")["--bg"], "#2E0F35")
        self.assertIn("[data-theme=orchideauveg] body{background:radial-gradient", U.T80_CSS)
        self.assertEqual(self.block("uveghatas")["--bg"], "#4338ca")
        self.assertIn("[data-theme=uveghatas] body{background:linear-gradient", U.T80_CSS)
        for t in U.THEMES:                      # átmenet csak tömör tartalékkal
            self.assertTrue(t["bg"].startswith("#") or t["id"] in U.SOLID_BG, t["id"])

    def test_scale_and_motion_tokens(self):
        for k in ("--s1:4px", "--s7:40px", "--fs-xs:12px", "--fs-4xl:40px", "--target:44px", "--t-in:250ms", "prefers-reduced-motion"):
            self.assertIn(k, U.T80_CSS)

    def test_wired_last_and_legacy_dark_rules_follow_mode(self):
        self.assertIn(U.T80_CSS, INDEX_HTML)
        self.assertIn(U.T80_JS, INDEX_HTML)
        self.assertNotIn("[data-theme=dark]", INDEX_HTML)
        self.assertIn("[data-mode=dark]", INDEX_HTML)
        css_end = INDEX_HTML.index("</style>")
        self.assertLess(INDEX_HTML.index(U.T80_CSS), css_end)
        self.assertEqual(INDEX_HTML.rfind("[data-theme=", 0, css_end), INDEX_HTML.rfind("[data-theme=", 0, INDEX_HTML.index(U.T80_CSS) + len(U.T80_CSS)))

    def test_tab_strip_on_surf2(self):          # a --line háttér fekete témában olvashatatlan volt
        self.assertIn("html[data-theme] #atabs{background:var(--surf2)", U.T80_CSS)

    def test_offline_fonts_only(self):
        self.assertNotIn("fonts.googleapis", INDEX_HTML)
        self.assertNotIn("fonts.gstatic", INDEX_HTML)
        for src in re.findall(r"url\(([^)]*)\)", U.T80_CSS):
            self.assertTrue(src.startswith("/fonts/"), src)


class ThemeJsTests(unittest.TestCase):
    def test_engine(self):
        js = U.T80_JS
        self.assertIn("LEGACY80={light:'mica',dark:'grafitmenta'}", js)
        self.assertIn("T80.mq.matches?'grafitmenta':'mica'", js)    # A4: rendszer szerint
        self.assertIn("de.dataset.mode=t.dark?'dark':'light'", js)
        self.assertIn("setTheme(t80Pref())", js)
        self.assertNotIn("innerHTML", js)
        ids = [t["id"] for t in json.loads(re.search(r"const THEMES80=(\[.*?\]),LEGACY80", js).group(1))]
        self.assertEqual(tuple(ids), IDS)


    def test_english_labels(self):
        from alfred.ui_en import UI_EN
        for k in ("Színtéma", "Azonnal érvényes, ezen az eszközön.", "Rendszer szerint", "Világosban Mica, sötétben Grafit menta"):
            self.assertIn(k, UI_EN)
        for t in U.THEMES:
            self.assertIn(t["label"], UI_EN)
            self.assertIn(t["purpose"], UI_EN)


class FontFileTests(unittest.TestCase):
    def test_every_family_vendored_with_licence(self):
        fams = {t[k] for t in U.THEMES for k in ("font", "head", "mono")}
        self.assertEqual(fams, set(U.FONT_FILES))
        got = U.font_files()
        for fam in fams:
            subs = {s for f, _, _, s in got if f == fam}
            self.assertEqual(subs, {"latin", "latin-ext"}, fam)   # az ő és ű a latin-ext-ben van
        lic = os.listdir(os.path.join(U.FONT_DIR, "licenc"))
        self.assertEqual(len(lic), len(fams))
        for name in lic:
            txt = _read(os.path.join(U.FONT_DIR, "licenc", name))
            self.assertIn("SIL OPEN FONT LICENSE", txt.upper(), name)
        for _, name, _, _ in got:
            with open(os.path.join(U.FONT_DIR, name), "rb") as f:
                self.assertEqual(f.read(4), b"wOF2", name)
        third = _read(os.path.join(ROOT, "HARMADIK-FELEK.txt"))
        for fam in fams:
            self.assertIn(fam, third)


class FontRouteTests(unittest.TestCase):
    def setUp(self):
        self.a = make([])[0]
        self.a.home = tempfile.mkdtemp()
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()
        self.base = f"http://127.0.0.1:{self.srv.port}"

    def tearDown(self):
        self.srv.close()

    def get(self, path):
        try:
            with urllib.request.urlopen(self.base + path, timeout=10) as r:
                return r.status, r.headers, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read()

    def test_serves_woff2(self):
        code, hd, body = self.get("/fonts/inter-latin-ext-wght-normal.woff2")
        self.assertEqual((code, hd.get("Content-Type"), body[:4]), (200, "font/woff2", b"wOF2"))
        self.assertIn("immutable", hd.get("Cache-Control"))
        self.assertNotIn("no-store", ",".join(hd.get_all("Cache-Control")))

    def test_only_font_files(self):
        for p in ("/fonts/licenc/inter-OFL.txt", "/fonts/../web.py", "/fonts/..%2Fweb.py", "/fonts/nincs.woff2", "/fonts/",
                  "/fonts/Inter-latin-wght-normal.woff2"):
            self.assertEqual(self.get(p)[0], 404, p)
        self.assertEqual(self.get("/api/state")[0], 401)


if __name__ == "__main__":
    unittest.main()
