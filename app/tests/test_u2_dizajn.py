"""U2 (#74): dizájnrendszer – a nézetek csak tokeneket használnak; komponenskönyvtár és élő mintaoldal."""
import re
import unittest

from alfred import ui80_tokens as T
from alfred import ui_ds, webui

COLOR = re.compile(r"#[0-9a-fA-F]{8}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|\b(?:rgba?|hsla?)\(")
ILL = re.compile(r"/\* ILLUSZTRÁCIÓ: [^*]+\*/.*?/\* /ILLUSZTRÁCIÓ \*/", re.S)


def views_only(html):
    """A felület a token-modul (témák, nézet-tokenek), a böngészősáv színe és a jelölt illusztrációk nélkül."""
    s = html.replace(T.T80_CSS, "").replace(T.T80_JS, "")
    s = re.sub(r'<meta name="theme-color" content="[^"]*">', "", s)
    return ILL.sub("", s)


class NoHardcodedColors(unittest.TestCase):
    def test_views_use_tokens_only(self):
        left = [views_only(webui.INDEX_HTML)[max(0, m.start() - 50):m.end() + 10]
                for m in COLOR.finditer(views_only(webui.INDEX_HTML))]
        self.assertEqual(left, [], "beégetett szín a nézetekben – tedd tokenbe (ui80_tokens.VIEW_TOKENS)")

    def test_illustrations_are_few_and_named(self):
        blocks = ILL.findall(webui.INDEX_HTML)
        self.assertLessEqual(len(blocks), 3, "illusztráció-kivétel csak rajzra (avatár, vászon)")
        for b in blocks:
            self.assertNotIn("<style", b)
            self.assertNotRegex(b, r"\.\w[\w-]*\{[^}]*color:", "CSS nem bújhat illusztráció-blokkba")

    def test_every_used_token_is_defined(self):
        page = webui.INDEX_HTML
        used = set(re.findall(r"var\(--([\w-]+)\)", page))          # fallback nélküli használat
        defined = set(re.findall(r"--([\w-]+)\s*:", page))
        dynamic = {"origin", "g1", "g2"}                              # JS állítja be elemenként
        self.assertEqual(sorted(used - defined - dynamic), [])

    def test_view_tokens_in_one_place(self):
        self.assertGreater(len(T.VIEW_TOKENS), 50)
        for k, v in T.VIEW_TOKENS.items():
            self.assertRegex(k, r"^[a-z][a-z0-9-]*$")
            self.assertRegex(v, r"^(#[0-9a-f]{6}|#[0-9a-f]{8}|rgba?\([\d.,]+\))$", k)
        self.assertIn(T.VIEW_CSS, T.T80_CSS)


class Components(unittest.TestCase):
    def test_components_exist(self):
        for name in ("btn(", "card(", "tile(", "list(", "field(", "dialog(", "toast("):
            self.assertIn(name, ui_ds.DS_JS)
        for st in ("KÉSZ", "KORLÁTOZVA", "ALSZIK", "HIBA", "ELAVULT", "BETÖLT", "ÜRES"):
            self.assertIn(st, ui_ds.DS_JS)
        for kind in (".ds-btn.p{", ".ds-btn.s{", ".ds-btn.q{", ".ds-btn.d{"):
            self.assertIn(kind, ui_ds.DS_CSS)

    def test_components_are_token_only_and_accessible(self):
        self.assertNotRegex(ui_ds.DS_CSS, COLOR)
        self.assertNotRegex(ui_ds.DS_JS, COLOR)
        self.assertIn(":focus-visible", ui_ds.DS_CSS)
        self.assertIn("min-height:var(--target)", ui_ds.DS_CSS)          # 44 px érintési cél
        self.assertIn("showModal()", ui_ds.DS_JS)                         # natív fókuszcsapda
        self.assertIn("'aria-live':'polite'", ui_ds.DS_JS)
        self.assertIn("aria-describedby", ui_ds.DS_JS)
        self.assertNotIn("innerHTML", ui_ds.DS_JS)

    def test_sample_page_is_wired_and_harmless(self):
        page = webui.INDEX_HTML
        self.assertIn(".ds-btn{all:unset", page)
        self.assertIn("const DS={", page)
        self.assertIn("RENDER.ds=dsDraw", page)
        self.assertNotRegex(ui_ds.DS_JS, r"api\(|fetch\(", "a mintaoldal nem hív végpontot")
        from alfred.ui80_nav import NAV80
        tabs = [t for m in NAV80 for g in m["groups"] for i in g["items"] for t in i["tabs"]]
        self.assertTrue(any(t.get("view") == "ds" and t["label"] == "Dizájnrendszer" for t in tabs))


if __name__ == "__main__":
    unittest.main()
