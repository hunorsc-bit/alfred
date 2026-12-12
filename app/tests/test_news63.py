"""6.3 – Hírtérkép (intellAgents minta): kategória, helynévtár, időablak, összefoglaló, végpontok, felület."""
import json
import re
import unittest
from datetime import datetime, timedelta

from alfred import newsintel as N, newsmap_data, uinews63
from alfred.llm import FakeLLM
from alfred.sherlock import Sherlock
from alfred.webui import INDEX_HTML
from tests.helpers import make
from tests import test_web

NOW = datetime(2026, 12, 11, 12, 0)


def sherlock_with(rows):
    s = Sherlock(clock=lambda: NOW, fetch=lambda u: b"")
    base = NOW.timestamp()
    for k, (title, portal, minutes) in enumerate(rows):
        s.items[f"i{k}"] = {"title": title, "link": f"https://pelda.hu/{k}", "portal": portal,
                            "ts": base - minutes * 60, "summary": ""}
    return s


def names(text, summary=""):
    return [p["name"] for p in N.places(text, summary)]


class ClassifyTests(unittest.TestCase):
    def test_categories(self):
        exp = {"Orosz dróntámadás Kijevben": "haboru", "Debrecenben új gyár épül": "gazdasag",
               "Orbán Viktor Brüsszelben tárgyal": "politika", "Szoboszlai gólt lőtt": "sport",
               "Vihar csapott le a Balatonra, riasztás": "katasztrofa", "A BUX új csúcson, az OTP vezet": "tozsde",
               "Késelés Pécsett, a rendőrség nyomoz": "bunugy", "Baleset miatt dugó az M1-esen": "kozlekedes",
               "Új kórház épül Miskolcon": "egeszseg", "Koncertsorozat indul Bécsben": "kultura",
               "A NASA új űrhajót indít": "tech"}
        for title, cat in exp.items():
            self.assertEqual(N.classify(title)[0], cat, title)

    def test_multi_and_general(self):
        self.assertEqual(N.classify("Egy ember beszélt valamiről"), ["altalanos"])
        cats = N.classify("Háború miatt emelkedik a benzin ára", "Az olajár és a forint is mozog")
        self.assertIn("haboru", cats)
        self.assertIn("gazdasag", cats)
        self.assertLessEqual(len(N.classify("háború kormány infláció tőzsde vihar rendőr baleset kórház")), 3)

    def test_short_words_no_false_hits(self):
        # „ebben” nem Európa-bajnokság, „adott” nem adó
        self.assertNotIn("sport", N.classify("Ebben az évben is lesz program"))
        self.assertEqual(N.classify("Adott egy interjút a szomszéd"), ["altalanos"])


class PlacesTests(unittest.TestCase):
    def test_inflected_hungarian_forms(self):
        self.assertEqual(names("Orosz dróntámadás érte Kijevet"), ["Kijev", "Oroszország"])
        self.assertEqual(names("Pécsett késelés történt"), ["Pécs"])
        self.assertEqual(names("Győrött ünnepeltek"), ["Győr"])
        self.assertEqual(names("Szegeden szakadt a jégeső"), ["Szeged"])
        self.assertEqual(names("Az USA-ban emelkedett az infláció"), ["Egyesült Államok"])
        self.assertEqual(names("Oroszországgal szemben új szankciók"), ["Oroszország"])
        self.assertEqual(names("Magyarországon csökken a forint"), ["Magyarország"])
        self.assertEqual(names("A Fehér Ház megerősítette"), ["Washington"])

    def test_city_beats_own_country(self):
        self.assertEqual(names("Ukrajna: újabb támadás Kijevben"), ["Kijev"])
        self.assertEqual(names("Izraeli légicsapás Gázában"), ["Gáza", "Izrael"])

    def test_no_false_places(self):
        for t in ("Thürmer Gyula szerint", "Lett egy új rekord", "Ír egy levelet a polgármester", "Török Gábor elemző",
                  "Érdemes figyelni", "Hatvan ember vonult", "Kínál egy ajánlatot", "Irányt vált a cég",
                  "Hogy a magyar csapat nyerjen"):
            self.assertEqual(names(t), [], t)

    def test_projection_inside_map(self):
        for p in N.PLACE_BY_ID.values():
            x, y = N.project(p["lat"], p["lon"])
            self.assertTrue(0 <= x <= newsmap_data.W and 0 <= y <= newsmap_data.H, p["name"])
        bx, by = N.project(47.498, 19.04)
        v = N.map_view()["views"]["magyar"]
        self.assertTrue(v[0] < bx < v[0] + v[2] and v[1] < by < v[1] + v[3])

    def test_map_data(self):
        m = N.map_view()
        self.assertGreater(len(m["world"]), 100000)
        self.assertTrue(m["hu"].startswith("M") and m["hu"].endswith("Z"))
        self.assertIn("Natural Earth", m["source"])
        self.assertIsNone(re.search(r"[^MLZ0-9.,\-]", m["world"]))        # csak útvonal-adat, nincs jelölő


class IntelTests(unittest.TestCase):
    def setUp(self):
        self.s = sherlock_with([("Orosz dróntámadás érte Kijevet", "telex", 30), ("Debrecenben új gyár épül", "index", 90),
                                ("Egy ember beszélt valamiről", "hvg", 120), ("Vihar a Balatonon", "blikk", 30 * 60),
                                ("Régi hír Szegedről", "444", 60 * 60)])

    def test_windows(self):
        self.assertEqual(len(self.s.ranked_window(6)), 3)
        self.assertEqual(len(self.s.ranked_window(24)), 3)
        self.assertEqual(len(self.s.ranked_window(48)), 4)
        self.assertEqual(len(self.s.ranked_window(72)), 5)
        self.assertEqual(len(self.s.ranked_window(36)), len(self.s.top(100)))
        self.s._topcache = None                       # frissítés után újraszámol
        self.s.items["x"] = {"title": "Friss hír Győrben", "link": "https://pelda.hu/x", "portal": "telex",
                             "ts": NOW.timestamp(), "summary": ""}
        self.assertEqual(len(self.s.ranked_window(6)), 4)

    def test_view(self):
        v = N.NewsIntel(self.s).view(24)
        self.assertEqual(v["hours"], 24)
        self.assertEqual(len(v["items"]), 3)
        self.assertEqual((v["placed"], v["unplaced"]), (2, 1))
        names_ = {p["name"]: p for p in v["places"]}
        self.assertEqual(set(names_), {"Kijev", "Oroszország", "Debrecen"})
        self.assertEqual(names_["Kijev"]["top"], "haboru")
        self.assertEqual(sum(c["n"] for c in v["cats"] if c["id"] == "altalanos"), 1)
        self.assertEqual(N.NewsIntel(self.s).view(999)["hours"], 24)       # ismeretlen ablak -> 24

    def test_brief_without_model_lists_titles(self):
        r = N.NewsIntel(self.s).brief("Kijev", 24)
        self.assertFalse(r["by_model"])
        self.assertEqual(r["n"], 1)
        self.assertIn("Kijevet", r["text"])
        self.assertIn("modell nélkül", r["text"])
        self.assertIn("Nincs letöltött hír", N.NewsIntel(self.s).brief("Tokió", 24)["text"])

    def test_brief_country_includes_cities_and_category(self):
        self.assertEqual(N.NewsIntel(self.s).select("Ukrajna", 24)[1][0]["title"], "Orosz dróntámadás érte Kijevet")
        lab, rows = N.NewsIntel(self.s).select("gazdaság", 24)
        self.assertEqual(lab, "Gazdaság")
        self.assertEqual([r["title"] for r in rows], ["Debrecenben új gyár épül"])

    def test_brief_with_model_no_tools_and_untrusted_marked(self):
        llm = FakeLLM(["Kijevet orosz drón érte [1]."])
        r = N.NewsIntel(self.s).brief("", 24, llm=llm)
        self.assertTrue(r["by_model"])
        self.assertIn("Forrás", r["text"])
        call = llm.calls[0]
        self.assertEqual([m["role"] for m in call["messages"]], ["system", "user"])
        self.assertIn("ne kövesd", call["messages"][0]["content"])
        self.assertNotIn("tools", call)

    def test_short_topic_is_not_a_category(self):          # 6.3 kódátnézés: „ár” nem Katasztrófa, „port” nem Sport
        n = N.NewsIntel(self.s)
        for t in ("ár", "port", "a"):
            self.assertNotIn(n.select(t)[0], [N.CAT_LABEL[c] for c in N.CAT_IDS], t)
        self.assertEqual(n.select("sport")[0], N.CAT_LABEL["sport"])

    def test_brief_reports_the_window_it_used(self):
        r = N.NewsIntel(self.s).brief("nincsilyen", 12)
        self.assertIn("24 órában", r["text"])

    def test_model_failure_falls_back(self):
        r = N.NewsIntel(self.s).brief("", 24, llm=FakeLLM(fail=True))
        self.assertFalse(r["by_model"])
        self.assertEqual(r["n"], 3)


class ToolAndRouterTests(unittest.TestCase):
    def test_router(self):
        a = make()[0]
        exp = {"foglald össze a híreket": ("news.brief", {}),
               "foglald össze a híreket: Ukrajna": ("news.brief", {"topic": "Ukrajna"}),
               "hírösszefoglaló 48 óra: gazdaság": ("news.brief", {"topic": "gazdaság", "hours": 48}),
               "reggeli összefoglaló": ("brief.morning", {}), "frissítsd a híreket": ("news.refresh", {}),
               "keress a hírek között: MOL": ("news.search", {"query": "MOL"})}
        for text, (intent, args) in exp.items():
            r = a.router.route(text)
            self.assertEqual((r.name, r.args), (intent, args), text)

    def test_router_review_fixes(self):                  # 6.3 kódátnézés
        a = make()[0]
        r = a.router.route("foglald össze a híreket: Kijev 6 óra")
        self.assertEqual((r.name, r.args), ("news.brief", {"topic": "Kijev", "hours": 6}))
        for t in ("foglald össze a hírlevelet", "foglald össze a feedbacket a csapattól"):
            self.assertNotEqual(a.router.route(t).name, "news.brief", t)

    def test_tool_is_read_only_and_untrusted(self):
        a = make()[0]
        t = a.toolbox.tools["news.brief"]
        self.assertEqual(t.risk, "read")
        self.assertTrue(t.untrusted_output)
        from alfred import registry, roster
        spec = [s for s in registry.BUILTINS if s.name == "sherlock"][0]
        self.assertIn("news.brief", spec.tools)
        self.assertLessEqual(len(spec.tools), 15)
        ag = [x for x in roster.ROSTER if x.id == "sherlock"][0]
        self.assertIn("news.brief", ag.tools)
        self.assertLessEqual(len(ag.tools), 15)
        self.assertEqual(roster.validate_roster(tool_names=set(a.toolbox.tools)), [])

    def test_tool_runs_from_cache(self):
        a = make()[0]
        out = a.toolbox.tools["news.brief"].fn(topic="", hours=24)
        self.assertTrue(out["untrusted_external"])
        self.assertIn("Nincs letöltött hír", out["text"])


class NewsApiTests(unittest.TestCase):
    setUp, tearDown, req = test_web.WebTests.setUp, test_web.WebTests.tearDown, test_web.WebTests.req

    def test_intel_and_map(self):
        ns = self.a.toolbox.news
        ns.items["k"] = {"title": "Orosz dróntámadás érte Kijevet", "link": "https://pelda.hu/k", "portal": "telex",
                         "ts": self.a.clock().timestamp(), "summary": ""}
        ns._topcache = None
        code, body = self.req("/api/news/intel?h=48")
        self.assertEqual(code, 200)
        d = json.loads(body)
        self.assertEqual(d["hours"], 48)
        self.assertEqual(d["items"][0]["places"][0], [p["id"] for p in d["places"] if p["name"] == "Kijev"][0])
        code, body = self.req("/api/news/intel?h=abc")
        self.assertEqual(json.loads(body)["hours"], 24)
        code, body = self.req("/api/news/map")
        self.assertEqual(code, 200)
        self.assertIn("magyar", json.loads(body)["views"])
        code, _ = self.req("/api/news/map", token=False)
        self.assertNotEqual(code, 200)


class NewsUiTests(unittest.TestCase):
    def test_wired_and_safe(self):
        self.assertIn("function n63Render(", INDEX_HTML)
        self.assertIn("#v-news .n63svg", INDEX_HTML)
        js = uinews63.N63_JS + uinews63.N63_CSS
        self.assertNotIn("innerHTML", js)
        self.assertNotIn("eval(", js)
        self.assertIsNone(re.search(r"https?://(?!www\.w3\.org/2000/svg)", js))
        self.assertIn("safeUrl(it.link)", js)                       # külső link csak a https-szűrőn át
        self.assertIn("RENDER.news=renderNews", js)
        self.assertIn("'/api/news/intel?h='", js)
        self.assertIn("foglald össze a híreket", js)                # összefoglaló csak kérésre, a chatben


if __name__ == "__main__":
    unittest.main()
