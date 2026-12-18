"""UI-80 F4: ügynökrendszer a felületen – 37 ügynök három kategóriában, valós állapottal (kitalált adat nélkül)."""
import json
import os
import re
import tempfile
import unittest
import urllib.error
import urllib.request
from datetime import timedelta

from alfred.postbox import Notifier
from alfred.power import PowerManager
from alfred.modelroute import ModelRouter
from alfred.roster import ROSTER
from alfred.settings import Settings, Secrets
from alfred.tiles80 import FUTURE, SOON
from alfred.ui80_agents import AGENTS80, AG80_CSS, AG80_JS
from alfred.ui80_icons import AGENT_ICONS
from alfred.ui80_nav import NAV80, NAV80_JS
from alfred.ui_en import UI_EN
from alfred.webui import INDEX_HTML
from tests.helpers import make
from tests.test_w1 import FakePort

PLAN = os.path.join(os.path.dirname(__file__), "..", "..", "docs", "terv", "8.0-ui-ux-terv.md")


def plan_agents():
    with open(PLAN, encoding="utf-8") as f:
        return json.loads(re.findall(r"```json\n(.*?)```", f.read(), re.S)[1])


class Agents80Data(unittest.TestCase):
    @unittest.skipUnless(os.path.isfile(PLAN), "docs/ nincs a kiadási csomagban")
    def test_matches_plan(self):
        pl = plan_agents()
        self.assertEqual(len(AGENTS80), 38)
        self.assertEqual([a["name"] for a in AGENTS80], [p["name"] for p in pl])
        awoke = {"Thor"}                                   # 9.0 (E1): felébredt – a feladatleírás és az állapot valós
        for a, p in zip(AGENTS80, pl):
            self.assertEqual((a["cat"], a["lead"], a["role"]), (p["category"], p["lead"], p["role"]), a["name"])
            if a["name"] in awoke:
                self.assertFalse(a.get("sleeping"))
                continue
            self.assertEqual(a["task"], p["task"], a["name"])
            self.assertEqual(bool(a.get("sleeping")), bool(p.get("sleeping")), a["name"])
            self.assertEqual(bool(a.get("new")), bool(p.get("new")), a["name"])
            if p["category"] == "allando":
                self.assertEqual((a["cadence"], a["writes"]), (p["cadence"], p["writes_to"]))

    def test_categories_and_ids(self):
        cnt = {c: sum(1 for a in AGENTS80 if a["cat"] == c) for c in ("fo", "al", "allando")}
        self.assertEqual(cnt, {"fo": 7, "al": 21, "allando": 10})
        ids = [a["id"] for a in AGENTS80]
        self.assertEqual(len(set(ids)), 38)
        self.assertEqual(set(ids), {a.id for a in ROSTER} | set(FUTURE))       # A1 = 37 + Mímir (8.06); 9.0 (E3) óta mind a 38 a rosterben
        self.assertEqual({a["id"] for a in AGENTS80 if a.get("new")}, {"quicksilver", "falcon", "wong", "antman"})   # 9.0 (E3): a rosterben
        for i in ids:
            self.assertIn(i, AGENT_ICONS)
        fo = {a["name"] for a in AGENTS80 if a["cat"] == "fo"}
        for a in AGENTS80:
            if a["cat"] == "al":
                self.assertIn(a["lead"], fo)                                    # minden al-ügynöknek fő a vezetője


class Agents80Api(unittest.TestCase):
    def setUp(self):
        from alfred.web import WebServer
        a, llm, st, clock = make(["ok"])
        a.home = tempfile.mkdtemp()
        a.settings = Settings(st)
        a.secrets = Secrets(a.home, FakePort())
        a.notifier = Notifier(st, a.settings, FakePort(), clock, a.bus)
        a.power = PowerManager(FakePort(), a.settings, None, a.bus)
        a.boot = []
        a.modelroute = ModelRouter(a.settings, a.power, None)
        self.a, self.st = a, st
        self.srv = WebServer(a, "127.0.0.1", 0)
        self.srv.start_background()
        self.base = f"http://127.0.0.1:{self.srv.port}"
        self.tok = self.srv.app.token

    def tearDown(self):
        self.srv.close()

    def req(self, path, data=None, token=True):
        h = {"Authorization": "Bearer " + self.tok} if token else {}
        if data is not None:
            h["Content-Type"] = "application/json"
            data = json.dumps(data).encode()
        r = urllib.request.Request(self.base + path, data=data, headers=h)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode() or "{}")

    def get(self):
        code, d = self.req("/api/agents80")
        self.assertEqual(code, 200, d)
        return d, {x["id"]: x for x in d["agents"]}

    def trace(self, tool, ok=True, hours=1):
        ts = (self.a.clock() - timedelta(hours=hours)).isoformat(timespec="seconds")
        self.st.db.execute("INSERT INTO traces(ts,text,kind,name,tools,ok) VALUES(?,?,?,?,?,?)",
                           (ts, "teszt", "intent", tool, json.dumps([{"tool": tool, "ok": ok}]), int(ok)))
        self.st.db.commit()

    def test_needs_token_and_states_are_real(self):
        self.assertEqual(self.req("/api/agents80", token=False)[0], 401)
        d, by = self.get()
        self.assertEqual(len(d["agents"]), 38)
        self.assertEqual(d["counts"], {"fo": 7, "al": 21, "allando": 10})
        self.assertNotEqual(by["thor"]["state"], "sleeping")                    # 9.0 (E1): Thor ébren
        for f in FUTURE:
            self.assertEqual((by[f]["state"], by[f]["reason"], by[f]["jobs"], by[f]["log"]), ("soon", SOON, [], []))
            self.assertEqual(by[f]["standing"], {"last": None, "next": None, "sched": None, "on": None})
        for x in d["agents"]:
            self.assertIn(x["state"], ("ok", "limited", "error", "sleeping", "soon"))
            self.assertIsNone(x["now"])                                         # nincs futó kérés → nincs kitalált „most”
            self.assertEqual((x["log"], x["n24"]), ([], 0))
        self.assertEqual(sum(d["states"].values()), 38)
        team = {t["id"]: t["state"] for t in self.req("/api/team")[1]["tiles"]}
        for i, s in team.items():
            self.assertEqual(by[i]["state"], s, i)                              # ugyanaz, mint a csapat nézet

    def test_log_from_traces(self):
        self.trace("task.add")
        self.trace("task.list", ok=False)
        self.trace("calendar.list")
        self.trace("task.done", hours=30)                                       # 24 órán kívül
        _, by = self.get()
        self.assertEqual(by["friday"]["n24"], 2)
        self.assertEqual([x["tool"] for x in by["friday"]["log"]], ["task.list", "task.add"])
        self.assertFalse(by["friday"]["log"][0]["ok"])
        self.assertEqual(by["chronos"]["n24"], 1)
        self.assertEqual(by["pepper"]["log"], [])

    def test_now_is_the_running_request(self):
        self.a.busy = True
        self.a.activity = {"text": "x", "started": "2026-11-20T10:05:00", "route": "", "tool": "task.add"}
        try:
            _, by = self.get()
        finally:
            self.a.busy, self.a.activity = False, None
        self.assertIn("task.add", by["friday"]["now"]["title"])
        self.assertEqual(by["friday"]["now"]["since"], "10:05")
        self.assertIsNone(by["chronos"]["now"])

    def test_jobs_and_pause_via_existing_endpoint(self):
        self.a.toolbox.forge.add("napi lista", "brief.today", "naponta 7:00")
        d, by = self.get()
        self.assertEqual([j["name"] for j in by["friday"]["jobs"]], ["napi lista"])
        self.assertEqual([j["name"] for j in by["forge"]["jobs"]], ["napi lista"])   # a Forge mindet látja
        self.assertEqual(by["chronos"]["jobs"], [])
        self.assertIsNotNone(by["forge"]["standing"]["next"])
        self.assertEqual(self.req("/api/w13/forge", {"action": "pause", "name": "napi lista"})[0], 200)
        _, by = self.get()
        self.assertFalse(by["friday"]["jobs"][0]["enabled"])
        self.a.safe_mode = True                                                 # olvasás mód: a szünet tiltott
        try:
            self.assertEqual(self.req("/api/w13/forge", {"action": "resume", "name": "napi lista"})[0], 409)
            self.assertTrue(self.get()[0]["read_only"])
        finally:
            self.a.safe_mode = False


class Agents80Ui(unittest.TestCase):
    def test_wired_after_nav(self):
        self.assertIn(AG80_JS, INDEX_HTML)
        self.assertIn(AG80_CSS, INDEX_HTML)
        self.assertLess(INDEX_HTML.index(NAV80_JS), INDEX_HTML.index(AG80_JS))
        self.assertIn("RENDER.agents=ag80Draw", AG80_JS)
        self.assertIn("if(agentSel)return renderAgents()", AG80_JS)            # a régi részletes oldal megmarad
        self.assertNotIn("innerHTML", AG80_JS)
        self.assertEqual(set(re.findall(r"xapi\('([^']+)'", AG80_JS)), {"/api/agents80", "/api/w13/forge"})

    def test_tabs_filter_by_category(self):
        gep = next(m for m in NAV80 if m["id"] == "gep")
        it = next(i for g in gep["groups"] for i in g["items"] if i["id"] == "gep.ugynokok")
        self.assertEqual([(t["label"], t.get("view"), t.get("cat")) for t in it["tabs"]],
                         [("Fő ügynökök", "agents", "fo"), ("Al-ügynökök", "agents", "al"),
                          ("Állandó ügynökök", "agents", "allando"), ("Csapattérkép", "team", None)])
        self.assertIn("if(tab&&tab.cat)N80.cat=tab.cat", NAV80_JS)
        self.assertIn("x.cat===N80.cat", NAV80_JS)

    def test_honest_and_accessible(self):
        for s in ("nincs adat – a háttér még nem ad lépéstervet", "most nincs futó kérése", "Az elmúlt 24 órában nem dolgozott.",
                  "60 perc a terv szerint – a háttér még nem lassít", "Nincs ütemezett munkája. Futó kérést a STOP állít le."):
            self.assertIn(s, AG80_JS)
        self.assertIn("sleeping:['ALSZIK'", AG80_JS)
        self.assertIn("soon:['HAMAROSAN'", AG80_JS)
        self.assertIn("'aria-expanded'", AG80_JS)
        self.assertIn("'aria-controls'", AG80_JS)
        self.assertIn(".ag80-head:focus-visible", AG80_CSS)
        self.assertIn("min-height:44px", AG80_CSS)
        self.assertNotRegex(AG80_CSS, r"#[0-9a-fA-F]{3,8}\b")                    # csak tokenek

    def test_english(self):
        for k in ("Fő ügynökök", "Al-ügynökök", "Állandó ügynökök", "Lépésekre bontott terv", "Hová ír", "Eszközök és profil",
                  "Nincs ütemezett munkája. Futó kérést a STOP állít le.", "Ütem (terv)"):
            self.assertIn(k, UI_EN)
        for a in AGENTS80:
            self.assertIn(a["role"], UI_EN, a["name"])


if __name__ == "__main__":
    unittest.main()
