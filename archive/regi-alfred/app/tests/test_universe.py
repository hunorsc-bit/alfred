"""Univerzum 3D (ex Agy, A32): valós adat, valós kapcsolatok, üdvözlés, statisztika, elem-részletek, API, felület-szabályok."""
import json
import re
import tempfile
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timedelta

from alfred.settings import Settings
from alfred.universe import Universe
from alfred.web import WebServer
from tests.helpers import make, Clock


def world():
    a, llm, st, clock = make(clock=Clock(datetime(2026, 11, 21, 9, 0)))   # szombat
    a.settings = Settings(st)
    tb = a.toolbox
    st.add_task("árajánlat Kovácsnak", due="2026-11-19")
    st.add_task("tej")
    done = st.add_task("régi teendő")
    st.set_task(done, "done")
    st.add_note("Kovács árajánlat sablonja\nrészletek")
    st.add_note("bevásárlás")
    st.add_event("fogorvos", datetime(2026, 11, 21, 14, 0))
    tb.clients.add("Kiss Anna", email="anna@pelda.hu")
    a.handle("árajánlat Kiss Annának: 2 db telepítés 10000 Ft")
    return a, st


class UniverseDataTests(unittest.TestCase):
    def test_groups_nodes_are_real(self):
        a, st = world()
        d = Universe(a).build()
        g = {x["id"]: x["n"] for x in d["groups"]}
        self.assertEqual(g["tasks"], 3)
        self.assertEqual(g["notes"], 2)
        self.assertEqual(g["events"], 1)
        self.assertEqual(g["clients"], 2)                    # ügyfél + ajánlat
        self.assertNotIn("invoices", g)                      # üres csoport nem jelenik meg
        self.assertEqual(len(d["nodes"]), sum(g.values()))
        self.assertIn("skills", g)
        self.assertTrue(all(set(n) - {"busy"} == {"ref", "g", "kind", "title", "upd"} for n in d["nodes"]))   # W11: busy = éppen dolgozó ügynök
        self.assertEqual(g["talks"], len([t for t in st.traces(200) if t["text"].strip()]))

    def test_links_only_real_relations(self):
        a, st = world()
        u = Universe(a)
        items = u.items()
        edges = u.links(items)
        refs = {(items[i]["ref"], items[j]["ref"]) for i, j in edges}
        q = next(i["ref"] for i in items if i["kind"] == "quote")
        self.assertTrue(any(q in e and "client:1" in e for e in refs))           # ügyfél–ajánlat
        self.assertTrue(any("task:1" in e and "note:1" in e for e in refs))      # közös ritka kulcsszó: „kovacs”
        self.assertFalse(any("task:2" in e for e in refs))                       # a „tej”-nek nincs kapcsolata
        from collections import Counter
        own = {"agent", "skill", "talk"}                                  # szerkezeti élek: ügynök–képesség, beszélgetés–képesség
        deg = Counter(x for i, j in edges if items[i]["kind"] not in own and items[j]["kind"] not in own for x in (i, j))
        self.assertLessEqual(max(deg.values()), 3)                         # kulcsszavas/üzleti élek: elemenként ≤ 3

    def test_greeting_and_coming(self):
        a, st = world()
        a.settings.set("user.name", "Peter")
        G = Universe(a).build("2026-11-18T10:00:00")["greeting"]
        self.assertEqual(G["hello"], "Szép szombatot, Peter.")
        self.assertEqual(G["since"], "Legutóbb itt jártál: 3 napja")
        self.assertIn("2 nyitott teendőd van, ebből 1 lejárt", G["summary"])
        self.assertIn("fogorvos (14:00)", G["summary"])
        self.assertEqual(G["coming"][0]["text"], "árajánlat Kovácsnak")
        self.assertTrue(G["coming"][0]["late"])
        a.settings.set("user.name", "")
        self.assertEqual(Universe(a).build()["greeting"]["hello"], "Szép szombatot!")

    def test_stats(self):
        a, st = world()
        S = Universe(a).build()["stats"]
        self.assertEqual(len(S["per_day"]), 30)
        self.assertEqual(S["open_tasks"], 2)
        self.assertEqual(S["late_tasks"], 1)
        self.assertEqual(S["items"], len(Universe(a).items()))
        self.assertTrue(all(x["upd"] for x in S["recent"]))                 # dátum nélküli (ügynök, képesség) nem „tevékenység”

    def test_item_details(self):
        a, st = world()
        u = Universe(a)
        it = u.item("note:1")
        self.assertEqual(it["kind"], "Jegyzet")
        self.assertIn("részletek", it["body"])
        self.assertEqual(u.item("task:1")["meta"][0], "Állapot: nyitott")
        with self.assertRaises(KeyError):
            u.item("note:999")

    def test_empty_user_data_still_shows_alfred(self):
        a, st, *_ = make()
        d = Universe(a).build()
        g = {x["id"]: x["n"] for x in d["groups"]}
        self.assertEqual(set(g), {"agents", "skills"})                       # üresen is van valós szerkezet
        self.assertEqual(g["agents"], 38)                                  # W13: +DocOps, Sentinel, Scout, Forge; 7.0: +Storm, Fury; 9.0: +4 figyelő
        self.assertEqual(g["skills"], len(a.toolbox.tools))
        self.assertEqual(len(d["links"]), sum(1 for n in d["nodes"] if n["kind"] == "skill"))   # képesség–ügynök élek

    def test_talks_link_to_skills(self):
        a, st, *_ = make()
        a.handle("jegyezd fel: tej")
        u = Universe(a)
        items = u.items()
        refs = {(items[i]["ref"], items[j]["ref"]) for i, j in u.links(items)}
        self.assertTrue(any("talk:1" in e and "skill:note.add" in e for e in refs))

    def test_name_setting_validated(self):
        a, st = world()
        from alfred.settings import SettingError
        with self.assertRaises(SettingError):
            a.settings.set("user.name", "<script>")


class UniverseWebTests(unittest.TestCase):
    def setUp(self):
        self.a, self.st = world()
        self.a.home = tempfile.mkdtemp()
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()
        self.url = f"http://127.0.0.1:{self.srv.port}"
        self.tok = self.srv.app.token

    def tearDown(self):
        self.srv.close()

    def get(self, path, token=True):
        r = urllib.request.Request(self.url + path, headers={"Authorization": "Bearer " + self.tok} if token else {})
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as e:
            return e.code, None

    def test_api_and_last_seen(self):
        self.assertEqual(self.get("/api/universe", token=False)[0], 401)
        code, d = self.get("/api/universe")
        self.assertEqual(code, 200)
        self.assertEqual(d["greeting"]["since"], "")
        self.assertEqual(self.a.settings.get("ui.last_seen"), "2026-11-21T09:00:00")
        code, d = self.get("/api/universe")
        self.assertEqual(d["greeting"]["since"], "Legutóbb itt jártál: ma")
        self.assertEqual(self.get("/api/universe/item?ref=note%3A1")[1]["kind"], "Jegyzet")
        self.assertEqual(self.get("/api/universe/item?ref=xyz")[0], 404)

    def test_read_only_does_not_write(self):
        self.a.settings.set("mode.readonly", "1")
        self.get("/api/universe")
        self.assertEqual(self.a.settings.get("ui.last_seen"), "")


class UniverseUiTests(unittest.TestCase):
    def test_ui_rules(self):
        from alfred.uiuniverse import UNI_JS, UNI_CSS
        from alfred.webui import INDEX_HTML
        self.assertIn("/api/universe", INDEX_HTML)
        self.assertNotIn("innerHTML", UNI_JS)                                  # külső szöveg csak textContent
        self.assertNotIn(".replaceChildren(", UNI_JS.replace("el.replaceChildren(", ""))   # null ne legyen „null” szöveg
        self.assertFalse(re.search(r"https?://", UNI_JS + UNI_CSS))            # nincs külső forrás (offline)
        self.assertIn("nb-universe", UNI_JS)


if __name__ == "__main__":
    unittest.main()
