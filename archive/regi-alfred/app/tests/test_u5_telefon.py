"""U5 (#77): telefon – nagy érintési célok, telepíthető webalkalmazás, szél-gesztus vissza, TESZTKARTYA-pontok."""
import json
import os
import re
import unittest

from alfred.ui80_a11y import A11Y_CSS
from alfred.ui80_nav import NAV80_JS
from alfred.webui import INDEX_HTML, MANIFEST

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
CARD = os.path.join(ROOT, "TESZTKARTYA.txt")


def coarse_block():
    i = A11Y_CSS.index("@media (pointer:coarse){")
    depth, j = 0, A11Y_CSS.index("{", i)
    for k in range(j, len(A11Y_CSS)):
        depth += {"{": 1, "}": -1}.get(A11Y_CSS[k], 0)
        if depth == 0:
            return A11Y_CSS[j:k]
    raise AssertionError("nincs lezárva")


class TouchTargets(unittest.TestCase):
    def test_coarse_rule_beats_view_rules(self):
        b = coarse_block()
        # html[data-theme] előtag: erősebb a nézetek saját (32–40 px-es) szabályainál
        self.assertIn("html[data-theme] :is(button,[role=button],[role=tab],[role=option],select,summary,", b)
        self.assertIn("html[data-theme] label:has(>input:is([type=checkbox],[type=radio])){min-height:var(--target,44px)", b)
        # a beágyazott style="min-height:38/40px" gyors gombokat csak az !important írja felül
        self.assertIn("html[data-theme] .o63-qb{min-height:var(--target,44px)!important}", b)
        self.assertIn("html[data-theme] #v-news .n63seg button{min-height:var(--target,44px)}", b)

    def test_target_token_is_44(self):
        self.assertRegex(A11Y_CSS + INDEX_HTML, r"--target:\s*44px")

    def test_coarse_only(self):
        # asztalon (egér) a sűrűbb méret marad: az !important csak a coarse blokkban van
        outside = A11Y_CSS.replace(coarse_block(), "")
        self.assertNotIn(".o63-qb{min-height:var(--target,44px)!important}", outside)


class Pwa(unittest.TestCase):
    def setUp(self):
        self.m = json.loads(MANIFEST)

    def test_installable_fields(self):
        m = self.m
        self.assertEqual((m["id"], m["start_url"], m["scope"], m["display"]), ("/", "/", "/", "standalone"))
        self.assertEqual(m["lang"], "hu")
        sizes = {i["sizes"] for i in m["icons"]}
        self.assertTrue({"192x192", "512x512"} <= sizes)
        self.assertTrue(any(i.get("purpose") == "maskable" for i in m["icons"]))

    def test_shortcuts_open_real_views(self):
        from alfred import navmap
        known = set(navmap.steps())
        sc = self.m["shortcuts"]
        self.assertTrue(1 <= len(sc) <= 4)                       # Android legfeljebb 4-et mutat
        for s in sc:
            self.assertRegex(s["url"], r"^/#/[a-z0-9]+$")
            self.assertIn(s["url"][3:], known, s)

    def test_manifest_and_sw_linked(self):
        self.assertIn('<link rel="manifest" href="/manifest.webmanifest">', INDEX_HTML)
        self.assertIn("navigator.serviceWorker.register('/sw.js')", INDEX_HTML)


class EdgeSwipe(unittest.TestCase):
    def test_edge_swipe_uses_unified_back(self):
        self.assertIn("function n80Edge(){", NAV80_JS)
        self.assertIn("matchMedia('(display-mode: standalone)').matches||navigator.standalone===true", NAV80_JS)
        self.assertIn("t.clientX<24", NAV80_JS)                 # csak a bal szélről
        self.assertIn("if(ok)navBack()", NAV80_JS)
        self.assertIn(" n80Edge();\n", NAV80_JS)
        # nyitott lap / ablak alatt nem lapoz vissza
        self.assertIn("!document.querySelector('.n80-sheet,.x-sheet-bg,.x-modal-bg,.modal,dialog[open]')", NAV80_JS)

    def test_passive_listeners(self):
        body = NAV80_JS[NAV80_JS.index("function n80Edge(){"):NAV80_JS.index("function n80Fav(")]
        self.assertEqual(len(re.findall(r"\{passive:true\}", body)), 2)


@unittest.skipUnless(os.path.exists(CARD), "kiadási csomagban nincs TESZTKARTYA")
class Card(unittest.TestCase):
    def test_phone_points(self):
        with open(CARD, encoding="utf-8") as f:
            s = f.read()
        sec = s[s.index("U5. Telefon"):]
        sec = sec[:sec.index("\n\n")]
        for w in ("oldalra gorgetes", "Alkalmazas telepitese", "Fooldalhoz adas", "gyors gombok", "bal szelrol", "nem erheto el"):
            self.assertIn(w, sec)
        self.assertGreaterEqual(sec.count("[ ]"), 6)


if __name__ == "__main__":
    unittest.main()
