"""Telefonos főoldal (ma80): bekötés, tokenek, valós adat, akadálymentesség."""
import re
import unittest

from alfred import ui80_phone, ui80_tokens, webui


class TestPhoneHome(unittest.TestCase):
    def test_bekotve(self):
        self.assertIn(ui80_phone.PH80_JS.strip()[:60], webui.INDEX_HTML)
        self.assertIn("RENDER.ma80=ph80Draw", webui.INDEX_HTML)
        self.assertIn("w11View('ma80'", webui.INDEX_HTML)

    def test_szin_csak_tokenbol(self):
        both = ui80_phone.PH80_CSS + ui80_phone.PH80_JS
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b", both))
        used = set(re.findall(r"var\((--ph-[a-z-]+)\)", both))
        defined = set(re.findall(r"(--ph-[a-z-]+):", ui80_tokens.BASE_CSS))
        self.assertTrue(used)
        self.assertEqual(used - defined, set())

    def test_nincs_innerhtml_es_kitalalt_adat(self):
        js = ui80_phone.PH80_JS
        self.assertNotIn("innerHTML", js)
        # minden szám a csempe-gyorsítótárból, a Rád vár sorból vagy az ügynöklistából jön
        for src in ("m80D('napom')", "m80Rad()", "M80.ag", "m80D('idojaras')"):
            self.assertIn(src, js)

    def test_erintesi_cel_es_mozgas(self):
        css = ui80_phone.PH80_CSS
        self.assertIn("prefers-reduced-motion", css)
        for cls in (".ph80-x", ".ph80-voice", ".ph80-pill button", ".ph80-row"):
            rule = re.search(re.escape(cls) + r"\{[^}]*\}", css).group(0)
            self.assertRegex(rule, r"(min-height|height):(4[4-9]|[5-9]\d)px", cls)

    def test_hangsav_es_lap(self):
        js = ui80_phone.PH80_JS
        self.assertIn("recStart()", js)
        self.assertIn("rep80CapStop()", js)                 # a leírt szöveg a mai jelentésbe megy, nem a csevegőbe
        self.assertIn("op:'note'", js)
        self.assertIn("/api/voice/stt", js)
        self.assertIn("'aria-modal':'true'", js)
        self.assertIn("Escape", js)


if __name__ == "__main__":
    unittest.main()
