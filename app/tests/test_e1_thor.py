"""E1 (#66): Thor ébred – ötletnapló, ötlet → teendő / terv, címkék, heti áttekintés csak kérésre, Ötletek csempe."""

import unittest
from datetime import timedelta

from alfred import roster
from alfred.ideas import THOR_TOOLS, split_tags
from alfred.tiles import TileHub, default_tiles
from tests.helpers import make


class Wiring(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.store, self.clock = make()

    def test_thor_awake_max_15_tools(self):
        t = roster.BY_ID["thor"]
        self.assertTrue(t.active)
        self.assertEqual(t.tools, THOR_TOOLS)
        self.assertLessEqual(len(t.tools), 15)
        self.assertEqual(sum(1 for x in roster.ROSTER if x.active), 38)      # 9.0 (E3): +4 figyelő
        self.assertEqual(roster.validate_roster(tool_names=set(self.a.toolbox.tools)), [])
        for n in THOR_TOOLS:
            self.assertEqual(roster.owner_of(n), "thor")

    def test_catalog_and_golden_route(self):
        from alfred.commands import CATALOG
        from alfred.golden60 import ROUTE
        cat = {c[5] for c in CATALOG if c[0] == "thor"}
        self.assertEqual(cat, set(THOR_TOOLS))
        self.assertGreaterEqual(sum(1 for _, want in ROUTE if any(w.startswith("idea.") for w in want)), 4)
        for c in (c for c in CATALOG if c[0] == "thor"):
            r = self.a.router.route(c[3])
            self.assertEqual((r.kind, r.name), ("intent", c[5]), c[3])

    def test_gift_idea_stays_with_fury(self):
        self.assertEqual(self.a.router.route("ajándékötlet Katinak: könyv").name, "gift.idea")


class Flow(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.store, self.clock = make()

    def say(self, t):
        return self.a.handle(t).text

    def test_full_flow(self):
        self.assertIn("Ötlet elmentve: 1.", self.say("ötlet: helyi sajtbolt webshoppal #üzlet #helyi"))
        self.say("ötlet: podcast a szakmáról")
        out = self.say("ötleteim")
        self.assertIn("1. helyi sajtbolt webshoppal #üzlet #helyi [új]", out)
        self.assertIn("2. podcast", out)
        self.assertIn("sajtbolt", self.say("ötleteim #üzlet"))
        self.assertNotIn("podcast", self.say("ötleteim #üzlet"))
        self.say("címkézd a 2. ötletet: média")
        self.say("jegyzet a 1. ötlethez: beszélni a sajtossal")
        self.assertIn("beszélni a sajtossal", self.say("mutasd az 1. ötletet"))
        out = self.say("a 1. ötletből legyen teendő")
        self.assertIn("Teendő lett belőle", out)
        self.assertTrue(any("sajtbolt" in t["title"] for t in self.store.list_tasks()))
        self.assertIn("Cél", self.say("a 2. ötletből legyen terv"))
        self.assertEqual(self.a.toolbox.ideas.get(2)["status"], "terv")
        self.say("vesd el a 2. ötletet")
        self.assertNotIn("podcast", self.say("ötleteim"))
        self.assertIn("sajtbolt", self.say("keress az ötleteim között: webshop"))
        self.assertIn("2 új ötlet", self.say("heti ötlet-áttekintés"))

    def test_errors_are_hungarian(self):
        self.assertIn("nincs 9. ötlet", self.say("mutasd a 9. ötletet"))
        self.say("ötlet: kerékpártúrák")
        self.assertIn("már megvan", self.say("ötlet: kerékpártúrák"))
        self.say("a 1. ötletből legyen teendő")
        self.assertIn("már van teendő", self.say("a 1. ötletből legyen teendő"))

    def test_review_only_on_request(self):
        self.say("ötlet: valami új")
        self.clock.t += timedelta(days=8)
        from alfred.tools import Tool
        self.assertNotIn("idea.review", [j.get("tool") for j in getattr(self.a.toolbox.forge, "jobs", lambda: [])()])
        self.assertIn("0 új ötlet", self.say("heti ötlet-áttekintés"))

    def test_read_tools_sensitive(self):
        for n in ("idea.list", "idea.show", "idea.search", "idea.review"):
            self.assertTrue(self.a.toolbox.get(n).sensitive, n)

    def test_split_tags(self):
        self.assertEqual(split_tags("sajtbolt #üzlet #helyi"), ("sajtbolt", ["üzlet", "helyi"]))


class Tile(unittest.TestCase):
    def test_tile_real_data(self):
        a, *_ = make()
        from tests.test_widgets80 import Ctx
        hub = TileHub(Ctx(a), default_tiles())
        d = hub.one("otletek")
        self.assertEqual((d["state"], d["data"]["open"], d["data"]["items"]), ("ok", 0, []))
        a.handle("ötlet: helyi sajtbolt #üzlet")
        d = hub.one("otletek", force=True)
        self.assertEqual(d["data"]["open"], 1)
        self.assertEqual(d["data"]["items"][0]["tags"], ["üzlet"])


if __name__ == "__main__":
    unittest.main()
