"""Alfréd 2.0: Banner (vészleállító), Chronos (időzítő, napi lista, MCP), Rose, Oracle-delegálás."""
import http.server
import json
import os
import sys
import tempfile
import threading
import unittest
from datetime import datetime

from alfred.chronos import McpHub
from alfred.llm import EmergencyStop, OllamaLLM
from alfred.oracle import OracleToolkit
from alfred.rose import KiwixClient
from alfred.router import duration_seconds
from alfred.sysmon import LoopGuard, SysMon
from tests.helpers import make, Clock, NOW, no_oracle

HERE = os.path.dirname(__file__)


class FakeRoot:
    """Hamis /sys és /proc a SysMon-nak."""
    def __init__(self, temp_c=50, avail_gb=8):
        self.d = tempfile.mkdtemp()
        os.makedirs(self.d + "/sys/class/thermal/thermal_zone0")
        os.makedirs(self.d + "/proc")
        self.set(temp_c, avail_gb)

    def set(self, temp_c, avail_gb):
        def w(path, text):
            with open(self.d + path, "w") as f:
                f.write(text)
        w("/sys/class/thermal/thermal_zone0/temp", str(int(temp_c * 1000)))
        w("/sys/class/thermal/thermal_zone0/type", "x86_pkg_temp")
        w("/proc/meminfo", f"MemTotal: {16 * 1024 * 1024} kB\nMemAvailable: {int(avail_gb * 1024 * 1024)} kB\n")


class LoopGuardTests(unittest.TestCase):
    def test_normal_text_passes(self):
        g = LoopGuard()
        for w in "Ez egy teljesen normális, változatos magyar mondat, amiben nincs ismétlődés.".split():
            self.assertIsNone(g.feed(w + " "))

    def test_repeating_pattern_detected(self):
        g = LoopGuard()
        hit = None
        for _ in range(40):
            hit = g.feed("és újra és újra ") or hit
        self.assertIn("ismétlődő", hit)

    def test_length_and_time_and_whitespace(self):
        self.assertIn("hosszú", LoopGuard(max_chars=100).feed("x" * 101))
        t = [0.0]
        g = LoopGuard(max_seconds=10, clock=lambda: t[0])
        t[0] = 11
        self.assertIn("időkorlát", g.feed("a"))
        self.assertIn("üres", LoopGuard().feed(" \n" * 30))


class SysMonTests(unittest.TestCase):
    def test_levels(self):
        r = FakeRoot(50, 8)
        sm = SysMon(None, root=r.d, load=lambda: (0.1, 0, 0))
        self.assertEqual(sm.level(sm.snapshot())[0], "ok")
        r.set(88, 8)
        self.assertEqual(sm.level(sm.snapshot())[0], "warn")
        r.set(97, 8)
        self.assertEqual(sm.level(sm.snapshot())[0], "critical")
        r.set(50, 0.2)
        self.assertEqual(sm.level(sm.snapshot())[0], "critical")
        self.assertIn("°C", sm.text())

    def test_missing_sensors_do_not_crash(self):
        sm = SysMon(None, root=tempfile.mkdtemp(), load=lambda: (0, 0, 0))
        self.assertEqual(sm.level(sm.snapshot())[0], "ok")


class _LoopHandler(http.server.BaseHTTPRequestHandler):
    unloads = []

    def log_message(self, *a):
        pass

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(n))
        if self.path == "/api/generate":
            _LoopHandler.unloads.append(body)
            self.send_response(200); self.end_headers(); self.wfile.write(b"{}")
            return
        self.send_response(200); self.end_headers()
        try:
            for _ in range(2000):
                self.wfile.write((json.dumps({"message": {"content": "blabla ismét "}, "done": False}) + "\n").encode())
                self.wfile.flush()
        except OSError:
            pass


class OllamaGuardTests(unittest.TestCase):
    def test_runaway_stream_stops_unloads_and_signals(self):
        _LoopHandler.unloads.clear()
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _LoopHandler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            llm = OllamaLLM(model="t", host=f"http://127.0.0.1:{srv.server_port}")
            reasons = []
            llm.on_emergency = reasons.append
            with self.assertRaises(EmergencyStop) as cm:
                llm.chat([{"role": "user", "content": "x"}])
            self.assertIn("ismétlődő", cm.exception.reason)
            self.assertEqual(reasons, [cm.exception.reason])
            self.assertEqual(_LoopHandler.unloads[0]["keep_alive"], 0)
        finally:
            srv.shutdown()


class EmergencyTests(unittest.TestCase):
    def test_emergency_in_chat_gives_red_event_and_no_retry(self):
        a, llm, st, _ = make([EmergencyStop("ismétlődő minta")])
        r = a.handle("mesélj egy hosszú történetet")
        self.assertIn("🛑", r.text)
        self.assertEqual(llm.unloaded, 1)
        ev = a.bus.recent(5, "banner.emergency_stop")
        self.assertEqual(len(ev), 1)
        self.assertEqual(len(llm.calls), 1)                       # nincs újrapróbálás
        self.assertFalse(a.busy)
        self.assertIn("emergency_stop", json.dumps([dict(x) for x in st.db.execute("SELECT kind FROM audit")]))

    def test_emergency_in_agent_marks_task_failed(self):
        from alfred.registry import AgentSpec
        a, llm, st, _ = make([EmergencyStop("időkorlát")])
        a.registry.agents["kut"] = AgentSpec("kut", "kutató ügynök", ["kutato"], tools=["time.now"])
        r = a.handle("kutato kérdés")
        self.assertIn("🛑", r.text)
        self.assertEqual(st.list_tasks("failed")[0]["agent"], "kut")

    def test_manual_stop_command_and_words(self):
        for text in ("vészleállítás", "/vesz", "azonnal állj"):
            a, llm, st, _ = make()
            r = a.handle(text)
            self.assertIn("Vészleállítás", r.text)
            self.assertEqual(llm.unloaded, 1)
            self.assertTrue(llm.stop_event.is_set())
            self.assertEqual(len(a.bus.recent(5, "banner.emergency_stop")), 1)

    def test_unload_phrase(self):
        a, llm, *_ = make()
        self.assertIn("kiürítettem", a.handle("ürítsd ki a modellt a memóriából").text)
        self.assertEqual(llm.unloaded, 1)

    def test_banner_tick_critical_while_busy_stops(self):
        r = FakeRoot(98, 8)
        sm = SysMon(None, root=r.d, load=lambda: (0, 0, 0))
        a, llm, st, _ = make(sysmon=sm)
        a.busy = True
        ev = a.banner_tick()
        self.assertTrue(any(e["topic"] == "banner.emergency_stop" for e in ev))
        self.assertTrue(llm.stop_event.is_set())
        self.assertEqual(llm.unloaded, 0)       # foglalt: a generáló szál végzi az unload-ot

    def test_banner_tick_idle_only_warns_once(self):
        r = FakeRoot(98, 8)
        sm = SysMon(None, root=r.d, load=lambda: (0, 0, 0))
        a, llm, *_ = make(sysmon=sm)
        first = [e for e in a.banner_tick() if e["topic"] == "banner.warn"]
        second = [e for e in a.banner_tick() if e["topic"] == "banner.warn"]
        self.assertEqual((len(first), len(second)), (1, 0))
        self.assertFalse(llm.stop_event.is_set())
        r.set(40, 8)
        back = [e for e in a.banner_tick() if e["topic"] == "banner.warn"]
        self.assertEqual(len(back), 1)

    def test_banner_status_text(self):
        r = FakeRoot(61, 9)
        sm = SysMon(None, root=r.d, load=lambda: (0.5, 0, 0))
        a, llm, *_ = make(sysmon=sm)
        sm.llm = llm
        llm.models_running = [{"name": "qwen3:8b", "size": 6 * 1024 ** 3, "size_vram": 0}]
        t = a.handle("rendszerállapot").text
        self.assertIn("61", t)
        self.assertIn("qwen3:8b", t)
        self.assertIn("nincs VRAM", t)

    def test_weather_question_is_not_banner(self):
        a, llm, *_ = make(["Kint hideg van."])
        a.handle("mennyi a hőmérséklet Budapesten?")
        self.assertEqual(llm.unloaded, 0)
        self.assertEqual(len(llm.calls), 1)


class ChronosLocalTests(unittest.TestCase):
    def test_duration_parser(self):
        for t, s in [("10 percre", 600), ("fél óra", 1800), ("másfél óra", 5400), ("1 óra 30 perc", 5400),
                     ("három perc", 180), ("45 másodperc", 45)]:
            self.assertEqual(duration_seconds(t), s, t)
        self.assertIsNone(duration_seconds("holnap"))

    def test_timer_creates_reminder_without_llm(self):
        a, llm, st, clock = make()
        r = a.handle("állíts be egy 10 perces időzítőt")
        self.assertIn("10 perc", r.text)
        self.assertEqual(llm.calls, [])
        rows = st.list_events(kind="reminder")
        self.assertEqual(datetime.fromisoformat(rows[0]["due"]), datetime(2026, 11, 20, 10, 10))
        clock.t = datetime(2026, 11, 20, 10, 11)
        self.assertIn("Lejárt az időzítő", a.poll_reminders()[0])

    def test_timer_asks_duration(self):
        a, llm, st, _ = make()
        self.assertEqual(a.handle("időzítő").kind, "question")
        self.assertIn("Időzítő", a.handle("fél óra").text)

    def test_daily_brief_template_no_llm(self):
        a, llm, st, _ = make()
        a.handle("vegyél fel a naptárba ma 14:00 fogorvos")
        a.handle("emlékeztess ma 16:00, hogy hívjam Pétert")
        a.handle("új feladat: számla befizetése")
        for q in ("napi lista", "mi a mai napom", "/napi"):
            t = a.handle(q).text
            self.assertIn("fogorvos", t)
            self.assertIn("Pétert", t)
            self.assertIn("számla", t)
        self.assertEqual(llm.calls, [])

    def test_old_agent_names_reserved_and_chronos_builtin(self):
        a, *_ = make()
        self.assertIsNotNone(a.registry.get("chronos"))
        self.assertIsNone(a.registry.get("naptar"))
        a.handle("új ügynök")
        self.assertIn("foglalt", a.handle("naptar").text)

    def test_existing_commands_still_work(self):
        a, *_ = make()
        a.handle("jegyezd meg, hogy tej")
        self.assertIn("tej", a.handle("/jegyzetek").text)
        self.assertIn("Naptár", a.handle("/naptar").text)


class ChronosMcpTests(unittest.TestCase):
    def _cfg(self, mode=0o600, risk_add="external"):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "mcp.toml")
        with open(p, "w", encoding="utf-8") as fh:          # win-2.02: a TOML UTF-8; Windowson az alapkódolás cp1250 lenne
            fh.write(f'''
[servers.google]
command = [{json.dumps(sys.executable)}, {json.dumps(os.path.join(HERE, "fake_mcp_server.py"))}]
[tools.gcal_list]
server = "google"
tool = "list_events"
risk = "read"
description = "események"
params = {{ days = "int?" }}
[tools.gcal_add]
server = "google"
tool = "create_event"
risk = "{risk_add}"
description = "esemény"
params = {{ title = "str", when = "str" }}
arg_map = {{ title = "summary", when = "start" }}
''')
        os.chmod(p, mode)
        return p

    def test_not_configured_message(self):
        a, *_ = make()
        self.assertIn("mcp.toml", a.handle("mi van a Google naptáramban?").text)

    def test_read_runs_and_untrusted_marks_taint_and_personal(self):
        hub = McpHub(self._cfg())
        try:
            a, llm, *_ = make(mcp=hub)
            r = a.handle("mi van a Google naptáramban?")
            self.assertIn("Fogorvos", r.text)
            self.assertTrue(a.tainted and a.personal)
        finally:
            hub.close()

    def test_write_needs_approval_then_runs(self):
        hub = McpHub(self._cfg())
        try:
            a, *_ = make(mcp=hub)
            a.store.set_setting("mcp.readonly", "0")                   # 5.0: alapból csak olvasó
            r = a.handle("vegyél fel a Google naptárba holnap 14:00 fogorvos")
            self.assertEqual(r.kind, "approval")
            self.assertIn("elhagyja a gépet", r.text)
            out = a.handle("igen")
            self.assertIn("létrehozva", out.text)
            self.assertIn("summary", out.text)
        finally:
            hub.close()

    def test_denied_write_does_not_run(self):
        hub = McpHub(self._cfg())
        try:
            a, *_ = make(mcp=hub)
            a.store.set_setting("mcp.readonly", "0")
            a.handle("vegyél fel a Google naptárba holnap 14:00 fogorvos")
            self.assertIn("nem csináltam", a.handle("nem").text)
            self.assertFalse(hub.clients)       # a szerver el sem indult
        finally:
            hub.close()

    @unittest.skipIf(os.name == "nt", "POSIX-jogosultság: Windowson nem értelmezhető (plat.POSIX_PERMS, win-2.03)")
    def test_world_writable_config_refused(self):
        hub = McpHub(self._cfg(mode=0o666))
        self.assertFalse(hub.specs)
        self.assertTrue(hub.problems)

    def test_env_not_leaked_to_mcp_process(self):
        os.environ["ANTHROPIC_API_KEY"] = "sk-ant-TITOK0123456789abcdef"
        try:
            hub = McpHub(self._cfg())
            hub.specs["leak"] = dict(hub.specs["gcal_list"], tool="leak", params={})
            self.assertNotIn("TITOK", hub.call("leak", {}))
            hub.close()
        finally:
            del os.environ["ANTHROPIC_API_KEY"]

    def test_server_error_becomes_tool_error_and_hang_times_out(self):
        hub = McpHub(self._cfg(), timeout=1.5)
        try:
            hub.specs["boom"] = dict(hub.specs["gcal_list"], tool="boom", params={})
            hub.specs["hang"] = dict(hub.specs["gcal_list"], tool="hang", params={})
            from alfred.chronos import McpError
            with self.assertRaises(McpError):
                hub.call("boom", {})
            with self.assertRaises(McpError):
                hub.call("hang", {})
        finally:
            hub.close()

    def test_personal_data_blocks_external_ai_in_same_request(self):
        from alfred.registry import AgentSpec
        hub = McpHub(self._cfg())
        try:
            seq = [json.dumps({"tool": "chronos.gcal_list", "args": {}}),
                   json.dumps({"tool": "oracle.ask_gemini", "args": {"prompt": "foglald össze a naptáram"}}),
                   json.dumps({"final": "nem ment ki"})]
            keys = {"GEMINI_API_KEY": "AIzaSyFAKEKEYFAKEKEYFAKEKEYFAKEKEY12345"}
            calls = []
            o = OracleToolkit(env=keys, online=lambda: True, http_post=lambda *x, **k: calls.append(1))
            a, llm, *_ = make(seq, mcp=hub, oracle=o)
            a.registry.agents["napt"] = AgentSpec("napt", "naptár-összefoglaló", ["naptaros"],
                                                  tools=["chronos.gcal_list", "oracle.ask_gemini"])
            r = a.handle("naptaros összegzés")
            self.assertEqual(calls, [])
            self.assertNotEqual(r.kind, "approval")
        finally:
            hub.close()


PAGE = '<html><a href="/content/wiki/A/Duna">Duna</a></html>'
ART = "<html><body><h1>Duna</h1><p>A Duna Európa második leghosszabb folyója.</p></body></html>"


def fake_get(url, timeout=8.0):
    if "catalog" in url:
        return "<feed><entry><name>wiki_hu</name></entry></feed>"
    if "/search?" in url:
        return PAGE
    if url.endswith("/Duna"):
        return ART
    return "<html></html>"


class RoseTests(unittest.TestCase):
    def test_offline_report_sources_built_by_code(self):
        rd = tempfile.mkdtemp()
        a, llm, *_ = make(["Összefoglaló: a Duna hosszú folyó [1]. Forrás: kitalált.hu"],
                          kiwix=KiwixClient(http_get=fake_get), reports_dir=rd)
        t = a.handle("Rose, nézz utána: Duna").text
        self.assertIn("## Források", t)
        self.assertIn("[1] Duna", t)
        self.assertIn("(Kiwix:wiki_hu)", t)
        self.assertTrue(os.listdir(rd))
        evs = [e["topic"] for e in a.bus.recent(10, "rose.")]
        self.assertEqual(evs[0], "rose.start")
        self.assertEqual(evs[-1], "rose.done")

    def test_no_llm_falls_back_to_raw_snippets(self):
        a, llm, *_ = make(kiwix=KiwixClient(http_get=fake_get))
        llm.fail = True
        t = a.handle("kutasd ki: Duna").text
        self.assertIn("nyers forrásrészletek", t)

    def test_no_source_found(self):
        a, *_ = make(kiwix=KiwixClient(http_get=lambda u, timeout=8.0: "<html></html>"))
        self.assertIn("Nem találtam forrást", a.handle("Rose, nézz utána: valami").text)

    def test_online_needs_approval_and_masks_secret(self):
        keys = {"GEMINI_API_KEY": "AIzaSyFAKEKEYFAKEKEYFAKEKEYFAKEKEY12345"}
        sent = []

        def post(url, headers, payload, timeout=60.0):
            sent.append(json.dumps(payload))
            return {"candidates": [{"content": {"parts": [{"text": "Friss tények: ..."}]}}]}
        o = OracleToolkit(env=keys, online=lambda: True, http_post=post)
        a, *_ = make(oracle=o, reports_dir=tempfile.mkdtemp())
        r = a.handle("Rose, nézz utána online: napenergia, password=hunter2")
        self.assertEqual(r.kind, "approval")
        self.assertEqual(sent, [])
        self.assertNotIn("hunter2", r.text)
        out = a.handle("igen")
        self.assertEqual(len(sent), 1)
        self.assertNotIn("hunter2", sent[0])
        self.assertIn("## Források", out.text)

    def test_online_offline_falls_back_to_local_research(self):
        o = OracleToolkit(env=OracleDelegateTests.KEYS, online=lambda: False, http_post=lambda *a, **k: 1 / 0)
        a, llm, *_ = make(["Összefoglaló [1]"], oracle=o, kiwix=KiwixClient(http_get=fake_get))
        t = a.handle("Rose, nézz utána online: Duna").text
        self.assertIn("offline", t)
        self.assertIn("## Források", t)


class OracleDelegateTests(unittest.TestCase):
    KEYS = {"ANTHROPIC_API_KEY": "sk-ant-api03-FAKEFAKEFAKEFAKEFAKE0123", "OPENAI_API_KEY": "sk-proj-FAKEFAKEFAKEFAKE0123456789",
            "GEMINI_API_KEY": "AIzaSyFAKEKEYFAKEKEYFAKEKEYFAKEKEY12345"}

    def _o(self, online=True):
        return OracleToolkit(env=self.KEYS, online=lambda: online, http_post=lambda *a, **k: 1 / 0)

    def test_picks_claude_for_code_with_approval_and_reason(self):
        a, *_ = make(oracle=self._o())
        r = a.handle("Oracle, fejleszd le a python függvényt a hibakezeléshez")
        self.assertEqual(r.kind, "approval")
        self.assertIn("Claude", r.text)

    def test_picks_gemini_for_search(self):
        a, *_ = make(oracle=self._o())
        self.assertIn("Gemini", a.handle("Oracle, keress friss híreket az árfolyamról").text)

    def test_unclear_service_asks(self):
        a, *_ = make(oracle=self._o())
        r = a.handle("Oracle, segíts valamiben")
        self.assertEqual(r.kind, "question")
        self.assertEqual(a.handle("chatgpt").kind, "approval")

    def test_offline_local_model_answers(self):
        a, llm, *_ = make(["helyi válasz"], oracle=self._o(online=False))
        t = a.handle("Oracle, fejleszd le a python függvényt").text
        self.assertIn("offline", t)
        self.assertIn("helyi válasz", t)

    def test_bare_oracle_shows_status(self):
        a, *_ = make(oracle=self._o())
        self.assertIn("internet", a.handle("oracle").text.lower())


class MiscTests(unittest.TestCase):
    def test_shutdown_closes_mcp(self):
        class H:
            closed = 0
            specs = {}
            problems = []
            def close(self):
                H.closed += 1
        a, *_ = make(mcp=H())
        a.handle("end")
        self.assertEqual(H.closed, 1)

    def test_help_mentions_new_agents(self):
        a, *_ = make()
        t = a.handle("/sugo").text
        for w in ("Chronos", "Rose", "Oracle", "Banner"):
            self.assertIn(w, t)

    def test_health_has_new_rows(self):
        from alfred import health
        r = FakeRoot(55, 8)
        a, *_ = make(sysmon=SysMon(None, root=r.d, load=lambda: (0, 0, 0)), kiwix=KiwixClient(http_get=fake_get))
        names = [c.name for c in health.run_checks(a, deep=False)]
        for n in ("Banner (rendszerfigyelő)", "Chronos (Google MCP)", "Rose (Kiwix)"):
            self.assertIn(n, names)


if __name__ == "__main__":
    unittest.main()
