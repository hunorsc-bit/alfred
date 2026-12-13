"""UI-80 F7: mozgás, akadálymentesség, telefon."""
import re
import unittest

from alfred.ui80_a11y import A11Y_CSS, A11Y_JS, MAX_MS, hover_guard, motion_guard
from alfred.ui80_tokens import BASE_CSS, THEMES, contrast
from alfred.webui import INDEX_HTML


def _css():
    return "".join(re.findall(r"<style[^>]*>(.*?)</style>", INDEX_HTML, flags=re.S))


def _strip_hover_media(css):
    """A @media (hover:hover){...} blokkok kivágása (zárójel-egyeztetéssel)."""
    out, i = "", 0
    key = "@media (hover:hover){"
    while True:
        j = css.find(key, i)
        if j < 0:
            return out + css[i:]
        out += css[i:j]
        k, depth = j + len(key), 1
        while depth:
            depth += {"{": 1, "}": -1}.get(css[k], 0)
            k += 1
        i = k


class HoverGuard(unittest.TestCase):
    def test_mixed_selector_split(self):
        r = hover_guard("a:hover,a:focus-visible{color:red}")
        self.assertEqual(r, "a:focus-visible{color:red}@media (hover:hover){a:hover{color:red}}")

    def test_nested_media_and_keyframes(self):
        r = hover_guard("@media (max-width:9px){.b:hover{x:1}}@keyframes k{from{opacity:0}}.c{y:2}")
        self.assertIn("@media (max-width:9px){@media (hover:hover){.b:hover{x:1}}}", r)
        self.assertIn("@keyframes k{from{opacity:0}}", r)
        self.assertTrue(r.endswith(".c{y:2}"))

    def test_built_css_has_no_bare_hover(self):
        rest = _strip_hover_media(_css())
        self.assertNotIn(":hover", rest)


class MotionGuard(unittest.TestCase):
    def test_caps_and_expands(self):
        r = motion_guard(".a{transition:.4s}.b{transition:transform 600ms ease,opacity .1s}.c{transition:none}")
        self.assertIn(".a{transition:color 250ms,", r)
        self.assertNotIn("transition:.4s", r)
        self.assertIn("transform 250ms ease,opacity .1s", r)
        self.assertIn(".c{transition:none}", r)

    def test_built_css_short_and_explicit(self):
        css = _css()
        for m in re.finditer(r"transition:([^;}]+)", css):
            val = m.group(1).strip()
            if val in ("none", "inherit", "initial", "unset") or "var(" in val:
                continue
            for part in val.split(","):
                toks = part.split()
                self.assertFalse(re.fullmatch(r"[\d.]+m?s", toks[0] or ""), "tulajdonság nélküli átmenet: " + val)
                for t in toks:
                    mm = re.fullmatch(r"([\d.]+)(ms|s)", t)
                    if mm:
                        ms = float(mm.group(1)) * (1000 if mm.group(2) == "s" else 1)
                        self.assertLessEqual(ms, 300, val)
                        break
        self.assertEqual(MAX_MS, 250)


class A11y(unittest.TestCase):
    def test_wired(self):
        self.assertIn("#a80-live", INDEX_HTML.replace("id:'a80-live'", "#a80-live"))
        self.assertIn("aria-live", A11Y_JS)
        self.assertIn("MutationObserver", A11Y_JS)
        self.assertIn("aria-label", A11Y_JS)
        self.assertIn(A11Y_JS.strip()[:60], INDEX_HTML)
        self.assertNotIn("innerHTML", A11Y_JS)

    def test_css_rules(self):
        for k in (":focus-visible{outline:2px solid var(--acc)", "touch-action:manipulation", "@media (pointer:coarse)",
                  "safe-area-inset-left", "prefers-reduced-motion", "animation-iteration-count:1", "#stop{background:var(--stop-bg)}",
                  ".ib{width:44px;height:44px}", "#cmd:focus-within{outline:2px solid var(--acc)"):
            self.assertIn(k, A11Y_CSS)

    def test_bottom_safe_area_and_viewport(self):
        from alfred.ui80_nav import NAV80_CSS
        self.assertIn("viewport-fit=cover", INDEX_HTML)
        self.assertIn("safe-area-inset-bottom", NAV80_CSS)

    def test_stagger_only_on_view_entry(self):
        self.assertIn(".a80-enter ", A11Y_CSS)
        self.assertNotIn(".a80-stg>*{", A11Y_CSS)
        self.assertIn("classList.add('a80-enter')", A11Y_JS)
        delays = [int(x) for x in re.findall(r"animation-delay:(\d+)ms", A11Y_CSS)]
        self.assertEqual(max(delays), 280)

    def test_contrast_tokens(self):
        root = BASE_CSS[BASE_CSS.index(":root{"):BASE_CSS.index("}")]
        vals = dict(re.findall(r"(--[\w-]+):(#[0-9a-fA-F]{6})", root))
        for k in ("--stop-bg", "--pad-a", "--pad-b", "--pad-x", "--pad-y"):
            self.assertGreaterEqual(contrast(vals[k], "#ffffff"), 4.5, k)
        for t in THEMES:
            for k in ("warn", "ok"):
                self.assertGreaterEqual(contrast(t[k], t["surf"]), 4.5, (t["id"], k))


if __name__ == "__main__":
    unittest.main()
