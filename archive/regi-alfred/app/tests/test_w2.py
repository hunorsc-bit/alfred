import json
import tempfile
import unittest
import urllib.error
import urllib.request
from datetime import datetime

from alfred import roster
from alfred.modelroute import ModelRouter
from alfred.postbox import Notifier
from alfred.power import PowerManager
from alfred.settings import Settings, Secrets
from alfred.sharedmem import SharedMemory, MemoryError_
from tests.helpers import make
from tests.test_w1 import FakePort


class RosterTests(unittest.TestCase):
    def test_counts_and_validity(self):
        a, llm, st, clock = make()
        self.assertEqual(roster.validate_roster(tool_names=set(a.toolbox.tools)), [])
        self.assertEqual(sum(1 for x in roster.ROSTER if x.active), 38)      # W11: +7; W13: +4; 5.0: Ultron, Jerome; 7.0: Hercules, Storm, Fury; 8.06: Mímir; 9.0: Thor + 4 figyelő
        self.assertEqual(sum(1 for x in roster.ROSTER if not x.active), 0)

    def test_sleeper_with_tool_is_rejected(self):
        bad = [roster.Agent("x", "X", "X", "#000", "r", ["task.add"], active=False)]
        errs = roster.validate_roster(bad)
        self.assertTrue(any("alvó" in e for e in errs))

    def test_sleeper_with_model_is_rejected(self):
        bad = [roster.Agent("x", "X", "X", "#000", "r", [], active=False, model="big")]
        self.assertTrue(any("modellt" in e for e in roster.validate_roster(bad)))

    def test_unknown_tool_is_reported(self):
        bad = [roster.Agent("x", "X", "X", "#000", "r", ["nincs.ilyen"])]
        self.assertTrue(any("nincs ilyen eszköz" in e for e in roster.validate_roster(bad, tool_names={"a"})))

    def test_router_never_returns_sleeping_agent(self):
        a, llm, st, clock = make()
        for t in ("hozz létre zenét", "indíts háttérmunkát", "elemezd a szerződést", "írj kódot", "mi a kedvenc dalod"):
            r = a.router.route(t)
            if r.kind == "agent":
                self.assertTrue(roster.BY_ID[r.name].active if r.name in roster.BY_ID else True)

    def test_every_tool_has_an_owner(self):
        a, llm, st, clock = make()
        for t in a.toolbox.tools:
            self.assertIn(roster.owner_of(t), roster.BY_ID, t)

    def test_tiles_are_honest(self):
        a, llm, st, clock = make()
        from tests.helpers import sleeping_agent
        with sleeping_agent():
            tiles = {t["id"]: t for t in roster.Team(a).tiles()}
        self.assertEqual(tiles["kassza"]["state"], "ok")              # W3B.6: bekötve
        self.assertEqual(tiles["stark"]["state"], "ok")               # W3B.2: bekötve
        self.assertEqual(tiles["alvo"]["state"], "sleeping")
        self.assertEqual(tiles["thor"]["state"], "ok")                # 9.0 (E1): Thor ébren
        self.assertEqual(tiles["friday"]["state"], "ok")
        self.assertIn("0 nyitott teendő", tiles["friday"]["line"])
        self.assertEqual(tiles["pepper"]["state"], "limited")          # nincs bekötve a levelezés

    def test_friday_counts_real_tasks(self):
        a, llm, st, clock = make()
        st.add_task("egy")
        st.add_task("kettő")
        st.add_task("belső", agent="rose")
        line = {t["id"]: t for t in roster.Team(a).tiles()}["friday"]["line"]
        self.assertIn("2 nyitott", line)

    def test_plan_flags_destructive(self):
        a, llm, st, clock = make()
        p = roster.Team(a).plan("töröld az 5. eseményt")
        self.assertEqual((p["agent"], p["needs_approval"]), ("chronos", True))
        p = roster.Team(a).plan("új feladat: tej")
        self.assertEqual((p["agent"], p["needs_approval"]), ("friday", False))

    def test_summary(self):
        a, llm, st, clock = make()
        s = roster.Team(a).summary()
        self.assertEqual((s["active"], s["sleeping"]), (38, 0))
        self.assertEqual(s["ok"] + s["limited"] + s["error"], 38)

    def test_handoffs_from_traces(self):
        a, llm, st, clock = make()
        a.handle("új feladat: tej")
        h = roster.Team(a).handoffs()
        self.assertTrue(h)
        self.assertIn(h[0]["agent"], roster.BY_ID)


class SharedMemoryTests(unittest.TestCase):
    def setUp(self):
        a, llm, st, clock = make()
        self.m = SharedMemory(st, clock)

    def test_acl_write(self):
        self.m.remember("archivum", "general", "a cég Hatvanban van")
        with self.assertRaises(MemoryError_):
            self.m.remember("sherlock", "finance", "10 millió")
        with self.assertRaises(MemoryError_):
            self.m.remember("oracle", "general", "valami")          # a külső híd nem ír a közösbe
        self.m.remember("kassza", "finance", "keret 100", origin="agent")

    def test_acl_read(self):
        self.m.remember("kassza", "finance", "keret 100")
        self.m.remember("archivum", "general", "közös tény")
        self.assertEqual(len(self.m.recall("alfred", "finance")), 1)
        self.assertEqual(self.m.recall("sherlock", "finance"), [])
        self.assertEqual(self.m.recall("oracle", "finance"), [])
        self.assertEqual([r["text"] for r in self.m.recall("sherlock")], ["közös tény"])

    def test_external_origin_needs_approval(self):
        r = self.m.remember("rose", "general", "egy weboldal szerint X", origin="external")
        self.assertEqual(r["status"], "pending")
        self.assertEqual(self.m.recall("alfred"), [])
        self.assertEqual(len(self.m.pending()), 1)
        self.assertTrue(self.m.approve(r["id"]))
        self.assertEqual(len(self.m.recall("alfred")), 1)
        self.assertFalse(self.m.approve(r["id"]))

    def test_finance_never_exported(self):
        self.m.remember("kassza", "finance", "keret 100")
        self.m.remember("archivum", "general", "közös")
        rows = self.m.listing()
        safe = SharedMemory.external_safe(rows)
        self.assertEqual([r["ns"] for r in safe], ["general"])

    def test_user_can_edit_delete(self):
        r = self.m.remember("alfred", "general", "régi", origin="user")
        self.assertTrue(self.m.update(r["id"], "új"))
        self.assertEqual(self.m.listing()[0]["text"], "új")
        self.assertTrue(self.m.delete(r["id"]))
        self.assertEqual(self.m.listing(), [])

    def test_validation(self):
        with self.assertRaises(ValueError):
            self.m.remember("alfred", "titkos", "x")
        with self.assertRaises(ValueError):
            self.m.remember("alfred", "general", "   ")
        with self.assertRaises(ValueError):
            self.m.remember("alfred", "general", "x" * 601)
        with self.assertRaises(ValueError):
            self.m.remember("alfred", "general", "x", origin="idegen")

    def test_counts(self):
        self.m.remember("archivum", "general", "a")
        self.m.remember("rose", "general", "b", origin="external")
        c = self.m.counts()
        self.assertEqual((c["general"], c["pending"]), (1, 1))


class ModelRouteTests(unittest.TestCase):
    def setUp(self):
        a, llm, st, clock = make()
        self.st = st
        self.s = Settings(st)
        self.port = FakePort()
        self.pm = PowerManager(self.port, self.s, None, None)

    def mr(self, installed=None):
        return ModelRouter(self.s, self.pm, None, installed=installed)

    def test_defaults(self):
        self.assertEqual(self.mr().choose("route")["model"], "qwen3:4b")
        self.assertEqual(self.mr().choose("chat")["model"], "qwen3:4b")

    def test_big_needs_setting_and_ram(self):
        r = self.mr().choose("research")
        self.assertEqual(r["model"], "qwen3:4b")                    # nincs engedve
        self.assertTrue(any("nagy modell" in w for w in r["why"]))
        self.s.set("power.allow_big_model", "1")
        self.assertIn(self.mr().choose("research")["model"], ("qwen3:4b", "qwen3:8b"))

    def test_finance_never_online(self):
        self.s.set("model.online", "1")
        r = self.mr().choose("summary", finance=True, want_online=True)
        self.assertFalse(r["online"])
        self.assertTrue(any("pénzügyi" in w for w in r["why"]))

    def test_online_only_with_permission(self):
        self.assertFalse(self.mr().choose("research", want_online=True)["online"])
        self.s.set("model.online", "1")
        self.assertTrue(self.mr().choose("research", want_online=True)["online"])

    def test_fallback_when_not_installed(self):
        self.s.set("model.normal", "qwen3:14b")
        r = self.mr(installed=lambda: ["qwen3:4b"]).choose("chat")
        self.assertEqual(r["model"], "qwen3:4b")

    def test_unknown_task_is_normal(self):
        self.assertEqual(self.mr().choose("valami")["class"], "normal")

    def test_model_name_validated(self):
        from alfred.settings import SettingError
        with self.assertRaises(SettingError):
            self.s.set("model.quick", "x; rm -rf")


class WebW2Tests(unittest.TestCase):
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
        self.a, self.st, self.clock = a, st, clock
        self.srv = WebServer(a, "127.0.0.1", 0)
        self.srv.start_background()
        self.base = f"http://127.0.0.1:{self.srv.port}"
        self.tok = self.srv.app.token

    def tearDown(self):
        self.srv.close()

    def req(self, path, data=None, token=True):
        h = {}
        if token:
            h["Authorization"] = "Bearer " + self.tok
        if data is not None:
            h["Content-Type"] = "application/json"
            data = json.dumps(data).encode()
        r = urllib.request.Request(self.base + path, data=data, headers=h)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode() or "{}")

    def test_team_endpoint(self):
        self.assertEqual(self.req("/api/team", token=False)[0], 401)
        code, d = self.req("/api/team")
        self.assertEqual(code, 200)
        self.assertEqual(len(d["tiles"]), 38)
        self.assertEqual(d["summary"]["sleeping"], 0)
        self.assertEqual(len(d["models"]), 4)

    def test_plan_endpoint(self):
        code, d = self.req("/api/team/plan?text=" + urllib.request.quote("töröld az 5. eseményt"))
        self.assertEqual((code, d["agent"], d["needs_approval"]), (200, "chronos", True))
        self.assertEqual(self.req("/api/team/plan?text=")[0], 200)

    def test_memory_flow(self):
        code, r = self.req("/api/memory/add", {"ns": "general", "text": "tény"})
        self.assertEqual(code, 200)
        code, d = self.req("/api/memory")
        self.assertEqual(len(d["items"]), 1)
        self.assertEqual(self.req("/api/memory/delete", {"id": r["id"]})[0], 400)       # megerősítés nélkül nem
        self.assertEqual(self.req("/api/memory/delete", {"id": r["id"], "confirm": True})[1]["deleted"], True)
        self.assertEqual(self.req("/api/memory/add", {"ns": "x", "text": "y"})[0], 400)

    def test_memory_read_only_mode_blocks_writes(self):
        self.a.settings.set("mode.readonly", "1")
        code, d = self.req("/api/memory/add", {"ns": "general", "text": "tény"})
        self.assertEqual(code, 409)
        self.assertEqual(self.req("/api/memory")[0], 200)                                 # olvasni lehet

    def test_brief_endpoints(self):
        self.st.add_task("számla", due=self.clock().strftime("%Y-%m-%d"))
        code, d = self.req("/api/brief?kind=morning")
        self.assertEqual(code, 200)
        self.assertIn("Jó reggelt", d["text"])
        self.assertEqual(self.req("/api/brief?kind=bogyo")[0], 400)
        code, d = self.req("/api/brief?kind=evening")
        self.assertEqual(code, 200)
        self.assertTrue(d["pending"])
        pid = d["pending"][0]["id"]
        code, r = self.req("/api/brief/approve", {"id": pid})
        self.assertEqual(code, 200)
        self.assertEqual(self.req("/api/brief/approve", {"id": pid})[0], 404)
        self.assertEqual(self.req("/api/brief/dismiss", {"id": 99})[1]["dismissed"], False)


if __name__ == "__main__":
    unittest.main()
