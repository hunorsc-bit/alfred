"""U7 (#79): WCAG 2.2 AA – felolvasható értesítés, nevesített vezérlők, külön fülsor, görgethető területek
billentyűvel, szövegméret, hibaszín a háttéren is, és az axe-mérés a CI-ben."""
import os
import re
import unittest

from alfred import ui80_tokens as T
from alfred.ui80_a11y import A11Y_CSS
from alfred.ui80_nav import NAV80_JS
from alfred.webui import INDEX_HTML

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


class Page(unittest.TestCase):
    def test_lang_and_zoom_allowed(self):
        self.assertIn('<html lang="hu">', INDEX_HTML)
        vp = re.search(r'<meta name="viewport" content="([^"]+)"', INDEX_HTML).group(1)
        self.assertNotIn("user-scalable=no", vp)                    # 1.4.4: a nagyítás nem tiltott
        self.assertNotIn("maximum-scale=1", vp)

    def test_toasts_live_region(self):
        self.assertIn('<div id="toasts" role="status" aria-live="polite"></div>', INDEX_HTML)

    def test_reduced_motion(self):
        self.assertIn("@media (prefers-reduced-motion:reduce)", A11Y_CSS)


class Names(unittest.TestCase):
    def test_visible_label_in_name(self):
        # 2.5.3: a látható felirat a hozzáférhető név elején
        for frag in ("'aria-label':'STOP – vészleállítás'", "'aria-label':'Bezárás – kilépés a töltőképernyőből'",
                     "'aria-label':(x.on?'A kezdőlapon – levétel: ':'Kezdőlapra – ')+t70T(m)"):
            self.assertIn(frag, INDEX_HTML)

    def test_form_controls_named(self):
        for lbl in ("Melyik ügynök emlékei", "Hová mentsem", "Új emlék"):
            self.assertIn("'aria-label':'%s'" % lbl, INDEX_HTML)

    def test_scroll_regions_focusable(self):
        # 2.1.1: a görgethető területek billentyűvel is elérhetők
        for lbl in ("Eszközök listája", "Napi idővonal", "Heti mérés táblázata"):
            self.assertIn("tabindex:'0',role:'region','aria-label':'%s'" % lbl, INDEX_HTML)


class Tabs(unittest.TestCase):
    def test_tablist_holds_only_tabs(self):
        self.assertIn("t.removeAttribute('role')", NAV80_JS)
        self.assertIn("h('div',{role:'tablist',class:'n80-tl','aria-label':n80Lbl(cur.label)})", NAV80_JS)
        self.assertIn("tl.append(h('button',{role:'tab'", NAV80_JS)


class TextSize(unittest.TestCase):
    def test_scale_feature(self):
        self.assertIn("const T80SC=[90,100,115,130];", INDEX_HTML)
        self.assertIn("function t80Scale(v,save){v=Math.max(85,Math.min(140,", INDEX_HTML)
        self.assertIn("xapi('/api/settings',{key:'ui.scale',value:String(v)})", INDEX_HTML)
        self.assertIn("localStorage.setItem('alfred_scale'", INDEX_HTML)
        self.assertIn("role:'group','aria-label':'Szövegméret'", INDEX_HTML)
        self.assertIn("g.append(t80Picker(),t80ScalePick())", INDEX_HTML)


class Contrast(unittest.TestCase):
    def test_error_ink_readable_on_page_background(self):
        # a hibaszöveg a kártyán kívül, a lap hátterén (átmenet minden színén) is ≥ 4,5:1
        for t in T.THEMES:
            c = T.crit_ink(t)
            for g in [t["surf"], t["surf2"]] + re.findall(r"#[0-9a-fA-F]{6}", t["bg"]):
                self.assertGreaterEqual(T.contrast(c, g), 4.5, (t["id"], g))


@unittest.skipUnless(os.path.isdir(os.path.join(ROOT, "a11y")), "a11y/ nincs a csomagban")
class Audit(unittest.TestCase):
    def test_axe_runner_and_ci(self):
        js = _read("a11y", "axe.js")
        self.assertIn("'wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa'", js)
        self.assertIn("alfred-reflow", js)
        self.assertIn("process.exit(bad?1:0)", js)
        ci = _read(".github", "workflows", "tesztek.yml")
        self.assertIn("akadalymentesseg:", ci)
        self.assertIn("node axe.js run", ci)
        self.assertIn("a11y/ export-ignore", _read(".gitattributes"))
        gi = _read(".gitignore")
        self.assertIn("a11y/node_modules", gi)
        self.assertIn("a11y/run", gi)


if __name__ == "__main__":
    unittest.main()
