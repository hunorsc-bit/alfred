"""UI-80 F2: egységes ikoncsalád (ui80_icons)."""
import json
import re
import unittest
from pathlib import Path

from alfred import ui80_icons as I
from alfred.roster import ROSTER
from alfred.tiles80 import FUTURE

ROOT = Path(__file__).resolve().parents[2]
PLAN_MD = ROOT / "docs/terv/8.0-ui-ux-terv.md"
PATH_RE = re.compile(r"[MmLlHhVvCcSsQqTtAaZz0-9 .,\-]+")


def _plan_json():
    return re.findall(r"```json\n(.*?)```", (ROOT / "docs/terv/8.0-ui-ux-terv.md").read_text(encoding="utf-8"), re.S)


class Icons80(unittest.TestCase):
    @unittest.skipUnless(PLAN_MD.is_file(), "docs/ nincs a kiadási csomagban")
    def test_every_agent_has_its_plan_icon(self):
        ids = {a.id for a in ROSTER} | set(FUTURE)
        self.assertEqual(set(I.AGENT_ICONS), ids)                       # 33 + 4 „hamarosan” = 37
        plan = {x["icon"] for x in json.loads(_plan_json()[1])}
        self.assertEqual(set(I.AGENT_ICONS.values()), plan)               # pontosan a terv 6.2 ikonjai

    @unittest.skipUnless(PLAN_MD.is_file(), "docs/ nincs a kiadási csomagban")
    def test_nav_icons_from_plan(self):
        menu = json.loads(_plan_json()[2])
        self.assertEqual(I.NAV_ICONS, {m["id"]: m["icon"] for m in menu})

    def test_one_path_same_family(self):
        for k, d in I.ICONS80.items():
            self.assertTrue(d.startswith("M") and PATH_RE.fullmatch(d), k)   # egy path, csak útvonal-parancsok
        js = I.ICON80_JS
        for k in ("viewBox:'0 0 24 24'", "stroke:'currentColor'", "'stroke-width':1.75", "'stroke-linecap':'round'",
                  "'stroke-linejoin':'round'", "fill:'none'"):
            self.assertIn(k, js)
        self.assertIn("v.setAttribute('aria-hidden','true')", js)          # dekoratív ikon rejtett
        self.assertIn("v.setAttribute('role','img');v.setAttribute('aria-label',label)", js)
        self.assertNotIn("innerHTML", js)

    def test_every_icon_name_used_exists(self):
        """Elfogadás: a felületen csak ez az ikoncsalád szerepel – minden ico('x') neve benne van."""
        from alfred.webui import INDEX_HTML as H
        used = set(re.findall(r"ico\('([a-z]+)'", H))
        used |= set(re.findall(r"\bic:'([a-z]+)'", H))                    # a területek ikonjai (navRender)
        used |= set(re.findall(r"w11View\('[a-z]+','[^']*','([a-z]+)'", H))
        self.assertGreater(len(used), 20)
        self.assertEqual(used - set(I.ICONS80), set())

    def test_wired_before_first_use(self):
        from alfred.webui import INDEX_HTML as H
        i = H.index("const ICONS80=")
        self.assertLess(H.index("function ico("), i)
        self.assertLess(i, H.index("function h(tag"))                    # az induló gombok is az új ikont kapják
        self.assertIn("ico=function(n,s){return ico80(n,s)}", H)
        self.assertIn("ico80('ag-'+a.id,22)", H)                         # Widgetek fül: ügynökikon
        self.assertIn(I.ICON80_CSS, H)                                     # régi rajzolók is 1,75-ös vonallal

    def test_area_icons_follow_plan(self):
        for k, n in {"home": "ma", "rad": "rad-var", "chat": "beszelgetes", "work": "munka", "know": "tudas", "sys": "gep"}.items():
            self.assertEqual(I.UI_ICONS[k], I.NAV_ICONS[n], k)


if __name__ == "__main__":
    unittest.main()
