"""Webes főoldal (dash80, Áttekintés): bekötés, tokenek, valós adat, akadálymentesség, átirányítás."""
import re
import unittest

from alfred import ui80_dash, ui80_tokens, webui


class TestDashHome(unittest.TestCase):
    def test_bekotve(self):
        self.assertIn(ui80_dash.DB80_JS.strip()[:60], webui.INDEX_HTML)
        self.assertIn(ui80_dash.DB80_CSS.strip()[:40], webui.INDEX_HTML)
        self.assertIn("RENDER.dash80=db80Draw", webui.INDEX_HTML)
        # a telefonos modul után jön (PH80, ph80Next, REP kell neki)
        self.assertLess(webui.INDEX_HTML.index("const PH80="), webui.INDEX_HTML.index("const DB80="))

    def test_szin_csak_tokenbol(self):
        both = ui80_dash.DB80_CSS + ui80_dash.DB80_JS
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b", both))
        self.assertIsNone(re.search(r"rgba?\(", both))
        used = set(re.findall(r"var\((--ph-[a-z-]+)\)", both))
        defined = set(re.findall(r"(--ph-[a-z-]+):", ui80_tokens.BASE_CSS))
        self.assertTrue(used)
        self.assertEqual(used - defined, set())

    def test_valos_adat_nincs_innerhtml(self):
        js = ui80_dash.DB80_JS
        self.assertNotIn("innerHTML", js)
        for src in ("m80D('napom')", "m80Rad()", "M80.ag", "m80D('idojaras')", "D.week", "REP.d", "t70Grid()"):
            self.assertIn(src, js)
        self.assertNotIn("Math.random", js)

    def test_atiranyitas(self):
        js = ui80_dash.DB80_JS
        # asztalon a Kijelző helyett az Áttekintés; telefonon a ma80; a Kijelző a nézetváltóból elérhető
        self.assertIn("if(v==='hud80'&&!ph80Phone()&&!PH80.hud)v='dash80'", js)
        self.assertIn("if(v==='dash80'&&ph80Phone())v='ma80'", js)
        self.assertIn("PH80.hud=true;go('hud80')", js)

    def test_erintesi_cel_es_mozgas(self):
        css = ui80_dash.DB80_CSS
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn("@media (hover:hover){", css)
        for cls in (".db80 .db80-nav button", ".db80 .db80-ib", ".db80 .db80-rb", ".db80 .db80-pill",
                    ".db80 .db80-tli", ".db80 .db80-sw button", ".db80 .db80-link"):
            rule = re.search(re.escape(cls) + r"\{[^}]*\}", css).group(0)
            self.assertRegex(rule, r"(min-height|height):(4[4-9]|[5-9]\d)px", cls)

    def test_akadalymentes_cimkek(self):
        js = ui80_dash.DB80_JS
        self.assertIn("'aria-label':'Parancs Alfrédnak'", js)
        self.assertIn("'aria-current':id==='dash80'?'page':false", js)
        self.assertIn("role:'img'", js)

    def test_affectui_mintak(self):
        js = ui80_dash.DB80_JS
        af = js[js.index("affectUI-minták saját kóddal"):]
        # Ügynök-sziget: lenyitható, Escape zárja, valós „most” és napló adatból
        self.assertIn("'aria-expanded':AF80.open?'true':'false'", af)
        self.assertIn("e.key==='Escape'", af)
        self.assertIn("m80D('ugynokok')", af)
        self.assertIn("a.log", af)
        # Rád vár: a Rád vár oldal saját kártyái és gombjai – új végpont, új hálózati hívás nincs
        self.assertIn("map(radCard)", af)
        self.assertNotIn("xapi(", af)
        self.assertNotIn("fetch(", af)
        # Amíg távol voltál: csak korábbi látogatás után, és ha történt valami
        self.assertIn("if(!S.length&&!rad)return null", af)
        self.assertIn("localStorage", af)


if __name__ == "__main__":
    unittest.main()
