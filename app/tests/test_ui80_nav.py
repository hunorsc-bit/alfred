"""UI-80 F3: navigáció – 8 főpont, 71 menüpont, három forma, Hamarosan, Ctrl K, kedvencek, telefon."""
import json
import re
import unittest
from pathlib import Path

from alfred import ui80_nav as N
from alfred.ui80_icons import NAV_ICONS
from alfred.ui80_tokens import THEMES

ROOT = Path(__file__).resolve().parents[2]
PLAN_MD = ROOT / "docs/terv/8.0-ui-ux-terv.md"


def _plan_menu():
    s = (ROOT / "docs/terv/8.0-ui-ux-terv.md").read_text(encoding="utf-8")
    return json.loads(re.findall(r"```json\n(.*?)```", s, re.S)[2])


AWOKE = {"Ötletek (alszik)": "Ötletek"}     # 9.0 (E1): Thor felébredt – a terv „alszik” jelzése valós állapotra vált
ADDED = {"gep.kezikonyv"}                      # Z2 (#84): a terv után felvett menüpontok


class Nav80Data(unittest.TestCase):
    @unittest.skipUnless(PLAN_MD.is_file(), "docs/ nincs a kiadási csomagban")
    def test_8_main_71_items_like_the_plan(self):
        plan = _plan_menu()
        self.assertEqual([m["id"] for m in N.NAV80], [m["id"] for m in plan])
        self.assertEqual(len(N.NAV80), 8)
        self.assertEqual(len(N.items()), 71 + len(ADDED))                    # Z2: + Kézikönyv
        for m, pm in zip(N.NAV80, plan):
            self.assertEqual([(g["title"], [i["label"] for i in g["items"] if i["id"] not in ADDED]) for g in m["groups"]],
                             [(g["title"], [AWOKE.get(i["label"], i["label"]) for i in g["items"]]) for g in pm["groups"]])
        self.assertIn("eletem", [m["id"] for m in N.NAV80])                  # A2: az Életem külön főpont
        self.assertEqual(set(NAV_ICONS), {m["id"] for m in N.NAV80})          # minden főpontnak van ikonja

    @unittest.skipUnless(PLAN_MD.is_file(), "docs/ nincs a kiadási csomagban")
    def test_plan_tabs_kept(self):
        plan = {(m["id"], AWOKE.get(i["label"], i["label"])): i["tabs"] for m in _plan_menu() for g in m["groups"] for i in g["items"]}
        extra = {"Widgetek", "Kijelző mód", "Csapatszoba", "Napilap", "Lista"}   # Áttekintés: kért Widgetek + 6.4 hud; F6 nézetmódok
        extra_talk = {"Beszélgetés", "Beszélgetés-első"}                     # F6: Beszélgetés › Alfréd
        for m in N.NAV80:
            for i in (i for g in m["groups"] for i in g["items"] if i["id"] not in ADDED):
                labels = [t["label"] for t in i["tabs"]]
                ex = extra if m["id"] == "ma" else extra_talk if i["id"] == "beszelgetes.alfred" else \
                    {"Holografikus HUD", "Dizájnrendszer"} if i["id"] == "gep.megjelenites" else set()
                self.assertEqual([x for x in labels if x not in ex], plan[(m["id"], i["label"])], i["id"])
        self.assertEqual(sum(len(i["tabs"]) for i in N.items() if i["id"] not in ADDED), 223 + 2 + 6 + 1)   # U2: Megjelenítés › Dizájnrendszer

    def test_every_old_view_reachable(self):
        """Elfogadás: minden régi nézet elérhető a menüből (menüpont vagy fül)."""
        from tests.test_g61 import registered_views
        reach = {v for i in N.items() for v in [i.get("view")] + [t.get("view") for t in i["tabs"]] if v}
        self.assertEqual(registered_views() - reach - {"soon"}, set())

    def test_mapping_follows_6_4(self):
        by = {(i["id"].split(".")[0], i["label"]): i for i in N.items()}
        for (m, lab), v in {("ma", "Áttekintés"): "hud80", ("ma", "Teendők"): "tasks", ("ma", "Naptár"): "calendar",   # F6 / A3: HUD
                            ("ma", "Összefoglalók"): "paper", ("rad-var", "Minden döntés"): "rad", ("beszelgetes", "Alfréd"): "chat",
                            ("beszelgetes", "Postaláda"): "inbox", ("munka", "Beszerzés"): "buy", ("munka", "Jelentések"): "reports",
                            ("tudas", "Tudásbázisok"): "kb", ("tudas", "Jegyzetek"): "notes", ("tudas", "Emlékek"): "mem",
                            ("tudas", "Hírek"): "news", ("gep", "Beállítások"): "settings", ("gep", "Ügynökök"): "agents",
                            ("gep", "Eszköztár"): "tools", ("gep", "Megjelenítés"): "kiosk"}.items():
            self.assertEqual(by[(m, lab)].get("view"), v, lab)
        tabs = {t.get("view") for i in N.items() for t in i["tabs"]}
        self.assertTrue({"planner", "world", "team", "universe", "boot", "hud", "widgets", "home", "brief", "talk", "squad"} <= tabs)

    def test_unique_ids(self):
        ids = [i["id"] for i in N.items()]
        self.assertEqual(len(ids), len(set(ids)))
        for i in ids:
            self.assertTrue(re.fullmatch(r"[a-z-]+\.[a-z0-9-]+", i), i)


class Nav80Ui(unittest.TestCase):
    def setUp(self):
        from alfred.webui import INDEX_HTML
        self.H = INDEX_HTML
        self.js = N.NAV80_JS

    def test_wired_after_themes(self):
        from alfred.ui80_a11y import hover_guard, motion_guard
        self.assertIn(hover_guard(motion_guard(N.NAV80_CSS)), self.H)   # F7: a kész CSS hover-/mozgás-őrrel
        self.assertLess(self.H.index("const THEMES80="), self.H.index("const NAV80="))
        self.assertIn("navRender=n80Render;aSheet=n80Sheet;RENDER.soon=n80Soon;", self.js)
        self.assertNotIn("innerHTML", self.js)

    def test_three_layouts_from_theme(self):
        self.assertEqual({t["layout"] for t in THEMES}, set(N.LAYOUTS))
        self.assertIn('"layout": t["layout"]', (ROOT / "app/alfred/ui80_tokens.py").read_text(encoding="utf-8"))
        for k in ("html[data-nav=side] .shell{grid-template-columns:236px", "html[data-nav=rail] .shell{grid-template-columns:92px",
                  "html[data-nav=rail] .n80-m{flex-direction:column", "font-size:11px", "html[data-nav=top] .rail{position:sticky;top:0;z-index:30;height:64px"):
            self.assertIn(k, N.NAV80_CSS)
        self.assertIn("if(!matchMedia('(min-width:821px)').matches)return 'phone'", self.js)

    def test_phone_bar_five(self):
        self.assertIn("box.append(n80MainBtn(by('ma'),cm),n80MainBtn(by('rad-var'),cm),micBtn(),n80MainBtn(by('munka'),cm),", self.js)
        self.assertIn("'aria-label':'Több – minden oldal',onclick:()=>n80Sheet()", self.js)
        self.assertIn(".n80-sheet{position:fixed;inset:0", N.NAV80_CSS)             # teljes képernyős lap

    def test_soon_is_honest(self):
        self.assertIn("Ez az oldal még nem készült el. Addig nem mutatunk kitalált tartalmat.", self.js)
        self.assertIn("'ALSZIK':'HAMAROSAN'", self.js)
        self.assertIn("else go('soon')", self.js)
        soon = [i for i in N.items() if not i.get("view")]
        self.assertEqual(len(soon), 71 - 28)

    def test_search_fav_keys(self):
        for k in ("function n80Lev(", "normalize('NFD')", "N80IDX.push({it,tab:t", "aria-activedescendant", "role','combobox'",
                  "N80MAX=6", "localStorage.setItem('alfred_fav80'", "ArrowDown", "Escape", "Home", "End", ":focus-visible"):
            self.assertIn(k, self.js + N.NAV80_CSS, k)
        self.assertEqual(N.MAX_FAV, 6)

    def test_english(self):
        from alfred.ui_en import UI_EN
        for m in N.NAV80:
            self.assertIn(m["label"], UI_EN, m["label"])
        for i in N.items():
            self.assertIn(i["label"].replace(" (alszik)", ""), UI_EN, i["label"])
        for s in ("Hamarosan", "Kedvencek", "Minden oldal", "Tervezett fülek:", "Ctrl K: bármelyik menüpont, fül vagy parancs"):
            self.assertIn(s, UI_EN, s)


if __name__ == "__main__":
    unittest.main()
