"""U3 (#75): témák a tokenekből – nincs téma nélküli palettaszín, a bőrök témából épülnek, a jelzőszínek témánként olvashatók."""
import re
import unittest

from alfred import ui80_tokens as T
from alfred.webui import INDEX_HTML


def _theme(tid):
    return next(t for t in T.THEMES if t["id"] == tid)


class NoThemelessPalette(unittest.TestCase):
    def test_no_pal_tokens_left(self):
        self.assertNotIn("--pal-", INDEX_HTML)
        self.assertFalse([k for k in T.VIEW_TOKENS if k.startswith("pal-")])

    def test_no_undefined_fallback_vars(self):          # a régi --ink2/--chip/--bad… sosem létezett: a tartalék fix szín rajzolt
        used = set(re.findall(r"var\(--([\w-]+)", INDEX_HTML))
        for name in ("ink2", "chip", "bad", "danger", "ok-bg", "warn-bg"):
            self.assertNotIn(name, used)

    def test_every_view_token_is_used(self):
        body = INDEX_HTML.replace(T.T80_CSS, "")
        used = set(re.findall(r"var\(--([\w-]+)", body)) | set(re.findall(r"getPropertyValue\('--([\w-]+)", body))
        self.assertEqual([k for k in T.VIEW_TOKENS if k not in used], [])

    def test_backdrops_share_one_scrim(self):
        self.assertIn("--scrim:", T.VIEW_CSS)
        for sel in (".modal{", ".x-sheet-bg{", ".x-modal-bg{", ".w-bg{", ".m1-ov{"):
            i = INDEX_HTML.find(sel)
            self.assertGreater(i, -1, sel)
            self.assertIn("var(--scrim)", INDEX_HTML[i:INDEX_HTML.find("}", i)], sel)


class SkinsFromThemes(unittest.TestCase):
    def test_skin_blocks_carry_the_theme_tokens(self):
        for sel, tid in T.SKINS.items():
            t = _theme(tid)
            i = T.T80_CSS.find(sel + "{")
            self.assertGreater(i, -1, sel)
            block = T.T80_CSS[i:T.T80_CSS.find("}", i)]
            for k, v in (("--acc", t["acc"]), ("--surf", t["surf"]), ("--ink", t["text"]), ("--dim", t["muted"])):
                self.assertIn(f"{k}:{v};", block, (sel, k))
        self.assertEqual(set(T.SKINS.values()), {"jarvishud", "feketelyuk"})

    def test_skin_css_uses_only_theme_tokens(self):
        from alfred.uiw63 import O63_CSS, O63_JS
        skin = "\n".join(l for l in O63_CSS.splitlines() if re.search(r"\.(jarvis|fekete)\b", l))
        self.assertTrue(skin)
        # a fekete lyuk korongja rajz (fk-h*), minden más a téma tokenje
        self.assertEqual(sorted(set(re.findall(r"--(?:jv|fk|hud|pal)-[\w-]+", skin))), ["--fk-h0", "--fk-h1", "--fk-h2", "--fk-h3", "--fk-h5"])
        self.assertNotRegex(O63_JS, r"var\(--(jv|fk)-")

    def test_choosing_theme_switches_matching_skin(self):
        self.assertIn("function t80Skin(id)", T.T80_JS)
        self.assertIn("{alapzold:'alap',jarvishud:'jarvis',feketelyuk:'fekete'}", T.T80_JS)
        self.assertIn("onclick:()=>{setTheme(id);t80Skin(id)}", T.T80_JS)


class SignalColours(unittest.TestCase):
    def test_crit_ink_readable_in_every_theme(self):
        for t in T.THEMES:
            c = T.crit_ink(t)
            self.assertRegex(c, r"^#[0-9a-fA-F]{6}$")
            for g in (t["surf"], t["surf2"]):
                self.assertGreaterEqual(T.contrast(c, g), 4.5, (t["id"], c, g))
            self.assertIn(f"--crit-ink:{c};", T.theme_css(t))

    def test_ok_warn_dim_readable_as_text(self):
        for t in T.THEMES:
            for k in ("ok", "warn", "muted"):
                self.assertGreaterEqual(T.contrast(t[k], t["surf"]), 4.5, (t["id"], k))

    def test_status_views_use_theme_signals(self):
        from alfred import uie3, uim1, uim2, uim4
        for mod in (uie3, uim1, uim2, uim4):
            with open(mod.__file__, encoding="utf-8") as fh:
                src = fh.read()
            self.assertNotRegex(src, r"#[0-9a-fA-F]{6}\b", mod.__name__)

    def test_boot_wait_and_orb_letters(self):
        m = re.search(r"--boot-wait:(#[0-9a-f]{6})", T.BASE_CSS)
        p = re.search(r"--boot-panel:(#[0-9a-f]{6})", T.BASE_CSS)
        self.assertGreaterEqual(T.contrast(m.group(1), p.group(1)), 4.5)
        self.assertIn("function xLight(c)", INDEX_HTML)
        self.assertIn(".x-orb.lt{color:var(--rail-on-ink)}", INDEX_HTML)
        self.assertIn("font-weight:700;font-size:19px", INDEX_HTML)      # nagy szöveg: 3:1 elég az átmenetes korongon


if __name__ == "__main__":
    unittest.main()
