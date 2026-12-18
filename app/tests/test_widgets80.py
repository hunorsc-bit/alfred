"""UI-80: élő alapcsempék a kezdőlapon és a Widgetek fül – minden ügynöknek legalább egy widgetje."""
import inspect
import json
import tempfile
import unittest

from alfred import tiles80
from alfred.roster import ROSTER
from alfred.tiles import TileHub, default_tiles, agent_list
from alfred.ui80_widgets import W80_JS, W80_CSS
from alfred.ui_en import UI_EN
from alfred.webui import INDEX_HTML
from alfred.settings import Settings
from tests.helpers import make


class Ctx:
    def __init__(self, a):
        self.alfred = a

    def state(self):
        return {"pending": None}


class WidgetTests(unittest.TestCase):
    def setUp(self):
        self.a = make([])[0]
        self.a.home = tempfile.mkdtemp()
        self.hub = TileHub(Ctx(self.a), settings=Settings(self.a.store))

    def test_every_agent_has_a_widget(self):
        owners = {t.agent for t in default_tiles()}
        for ag in ROSTER:
            self.assertIn(ag.id, owners, ag.id)
        for fid in tiles80.FUTURE:
            self.assertIn(fid, owners)

    def test_agent_widgets_never_fail(self):
        for tid in self.hub.tiles:
            if not tid.startswith("w-"):
                continue
            d = self.hub.one(tid)
            self.assertIn(d["state"], ("ok", "limited", "sleeping"), f"{tid}: {d['reason']}")
            if d["state"] != "sleeping":
                self.assertEqual(set(d["data"]), {"big", "cap", "rows", "act"}, tid)
                self.assertLessEqual(len(d["data"]["rows"]), 4)
                for r in d["data"]["rows"]:
                    self.assertEqual(set(r), {"t", "v"})
                    self.assertIsInstance(r["t"], str)

    def test_sleeping_and_coming_soon(self):
        self.assertEqual(self.hub.one("w-thor")["state"], "ok")              # 9.0 (E1): Thor ébren, valós adattal
        for fid in tiles80.FUTURE:
            d = self.hub.one("w-" + fid)
            self.assertEqual((d["state"], d["reason"], d["data"]), ("sleeping", tiles80.SOON, None))
        m = self.hub.tiles["w-falcon"].meta()
        self.assertEqual((m["agent_name"], m["color"]), ("Falcon", "#f59e0b"))

    def test_real_data_shows_up(self):
        tb = self.a.toolbox
        tb.trends.add("acélár")
        tb.english.add("lead time", "átfutási idő")
        d = self.hub.one("w-atlas", force=True)
        self.assertEqual((d["state"], d["data"]["big"]), ("ok", 1))
        self.assertEqual(self.hub.one("w-shuri", force=True)["data"]["rows"][0]["v"], "1")

    def test_local_only(self):
        src = inspect.getsource(tiles80)
        for bad in ("urlopen", "requests", "http_get", "socket", ".fetch_folder", ".list(n=", "is_online", "o.status()"):
            self.assertNotIn(bad, src)

    def test_core_tiles_first_and_on(self):
        lay = self.hub.layout()
        on = [x["id"] for x in lay if x["on"]]                    # UI-80 F5 (terv 6.6): az új alap főoldal
        self.assertEqual(on, ["radvar", "ugynokok", "napom", "idojaras", "arfolyam", "levelek", "figyelok", "gep", "hirek"])
        self.assertEqual([x["id"] for x in lay[:len(on)]], on)
        self.assertFalse(any(x["on"] for x in lay if x["id"].startswith("w-")))
        self.assertLessEqual(len(lay), 60)                        # parse_layout korlátja

    def test_add_widget_to_home(self):
        lay = self.hub.layout()
        for x in lay:
            if x["id"] == "w-rose":
                x["on"] = True
            if x["id"] == "hirek":
                x["on"] = False                                   # az alapcsempe elrejthető (döntés)
        got = {x["id"]: x["on"] for x in self.hub.save_layout(json.dumps(lay))}
        self.assertTrue(got["w-rose"])
        self.assertFalse(got["hirek"])

    def test_agent_list(self):
        al = agent_list()
        self.assertEqual([a["id"] for a in al[:len(ROSTER)]], [a.id for a in ROSTER])
        self.assertEqual(len(al), len(ROSTER))                     # 9.0 (E3): a 4 figyelő a rosterben, nincs „hamarosan”
        self.assertNotIn("soon", {a["state"] for a in al})
        self.assertIn("agents", self.hub.list_view())


class WidgetUiTests(unittest.TestCase):
    def test_wired(self):
        self.assertIn(W80_JS, INDEX_HTML)
        self.assertIn(W80_CSS, INDEX_HTML)
        self.assertIn("VIEWS.push(['widgets','Widgetek'", W80_JS)
        self.assertIn("RENDER.widgets=w80Draw", W80_JS)
        self.assertNotIn("innerHTML", W80_JS)
        self.assertIn("id.startsWith('w-')&&!T70R[id])T70R[id]=w80R", W80_JS)   # minden w-* csempének van felülete
        self.assertIn("/^#[0-9a-fA-F]{3,8}$/", W80_JS)              # szín csak #hex

    def test_english(self):
        for k in ("Widgetek", "+ Kezdőlapra", "✓ A kezdőlapon", "HAMAROSAN", "24 óra: nem dolgozott", tiles80.SOON):
            self.assertIn(k, UI_EN)
        for t in default_tiles():
            self.assertTrue(t.title_en, t.id)


if __name__ == "__main__":
    unittest.main()
