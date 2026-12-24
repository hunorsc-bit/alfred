"""2.6: HUD-nézet (élő telemetria, Alfréd-életjelek), heti terv, mentés most, admin vezérlőpult."""

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
import urllib.request
from datetime import datetime, timedelta

from alfred import __version__, webui
from alfred.core import HELP
from alfred.dashboard import Dashboard
from alfred.hudview import HUD_CSS, HUD_JS
from alfred.store import Store
from alfred.sysmon import SysMon
from alfred.telemetry import Telemetry
from alfred.web import WebServer
from tests.helpers import make, Clock

NOW = datetime(2026, 11, 20, 10, 0)


def fake_proc(cpu_lines, mem_total=16 * 1024 * 1024, mem_avail=4 * 1024 * 1024):
    root = tempfile.mkdtemp()
    os.makedirs(os.path.join(root, "proc"))
    seq = iter(cpu_lines)
    meminfo = f"MemTotal: {mem_total} kB\nMemFree: 1000 kB\nMemAvailable: {mem_avail} kB\n"
    open(os.path.join(root, "proc", "meminfo"), "w").write(meminfo)
    open(os.path.join(root, "proc", "loadavg"), "w").write("1.50 1.00 0.50 1/100 123\n")
    open(os.path.join(root, "proc", "uptime"), "w").write("93784.12 1000.0\n")

    def set_cpu():
        open(os.path.join(root, "proc", "stat"), "w").write(next(seq) + "\n")
    return root, set_cpu


class FakeMon(SysMon):
    def cpu_temp(self):
        return 61.25


class TelemetryTests(unittest.TestCase):
    def test_cpu_percent_from_two_samples(self):
        root, set_cpu = fake_proc(["cpu  100 0 100 800 0 0 0 0", "cpu  200 0 200 1000 0 0 0 0"])
        t = Telemetry(FakeMon(), root=root, disk_path=root)
        set_cpu(); s1 = t.sample()
        self.assertIsNone(s1["cpu"])                       # az első mintából még nincs különbség
        set_cpu(); s2 = t.sample()
        self.assertAlmostEqual(s2["cpu"], 50.0, delta=0.1)  # (200 foglalt) / (400 összes)
        self.assertEqual(s2["temp"], 61.2 if round(61.25, 1) == 61.2 else 61.3)

    def test_snapshot_shape(self):
        root, set_cpu = fake_proc(["cpu  1 0 1 8 0 0 0 0", "cpu  2 0 2 16 0 0 0 0"])
        t = Telemetry(FakeMon(), root=root, disk_path=root)
        set_cpu(); t.sample(); set_cpu(); t.sample()
        snap = t.snapshot()
        now = snap["now"]
        self.assertEqual(now["mem"]["total_gb"], 16.0)
        self.assertEqual(now["mem"]["used_gb"], 12.0)
        self.assertEqual(now["mem"]["pct"], 75.0)
        self.assertEqual(now["load"], 1.5)
        self.assertEqual(now["uptime_s"], 93784)
        self.assertIsNotNone(now["disk"]["free_gb"])
        self.assertEqual(set(snap["series"]), {"cpu", "temp", "ram", "load"})
        self.assertEqual(len(snap["series"]["cpu"]), 2)
        json.dumps(snap)                                   # JSON-barát

    def test_missing_proc_is_not_an_error(self):
        t = Telemetry(None, root=tempfile.mkdtemp(), disk_path=tempfile.mkdtemp())
        t.sample(); t.sample()
        snap = t.snapshot()
        self.assertIsNone(snap["now"]["cpu"])
        self.assertIsNone(snap["now"]["mem"])
        self.assertIsNone(snap["now"]["temp"])
        json.dumps(snap)

    def test_ring_buffer_bounded(self):
        root, _ = fake_proc([])
        t = Telemetry(None, root=root, disk_path=root, maxlen=5)
        for _ in range(12):
            t.sample()
        self.assertEqual(len(t.snapshot()["series"]["load"]), 5)

    def test_thread_starts_and_stops(self):
        root, _ = fake_proc([])
        t = Telemetry(None, root=root, disk_path=root, interval=0.05)
        t.start()
        import time
        time.sleep(0.3)
        t.stop()
        self.assertGreaterEqual(t.snapshot()["n"], 3)


class HudStats(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.clock = Clock(NOW)
        self.a, self.llm, _, _ = make(["x"], clock=self.clock)
        self.store = Store(os.path.join(self.tmp, "a.db"), self.clock)
        self.a.store = self.store
        self.a.toolbox.store = self.store
        self.dash = Dashboard(self.a)

    def test_counts_and_chain(self):
        self.store.audit("tool", {"tool": "note.add", "ok": True})
        self.store.audit("tool", {"tool": "calendar.add", "ok": True})
        self.store.audit("approval_granted", {})
        self.store.audit("approval_denied", {})
        h = self.dash.hud()
        self.assertEqual(h["tools_1h"], 2)
        self.assertEqual(h["approved_24h"], 1)
        self.assertEqual(h["denied_24h"], 1)
        self.assertEqual(h["audit_total"], 4)
        self.assertTrue(h["chain_ok"])
        self.assertEqual(h["by_agent"], {"note": 1, "calendar": 1})
        self.assertGreater(h["tools_total"], 20)
        self.assertEqual(h["agents_total"], len(self.a.registry.agents) + 1)

    def test_tampered_chain_is_reported(self):
        for i in range(3):
            self.store.audit("tool", {"tool": "note.add", "n": i})
        self.store.db.execute("DROP TRIGGER audit_no_update")          # a védelem megkerülése: közvetlen módosítás
        self.store.db.execute("UPDATE audit SET detail='{\"tool\": \"x\"}' WHERE id=2")
        self.store.db.commit()
        self.dash._slow.clear()
        h = self.dash.hud()
        self.assertFalse(h["chain_ok"])
        self.assertEqual(h["chain_bad"], 2)

    def test_old_entries_not_counted_in_hour(self):
        self.store.audit("tool", {"tool": "note.add"})
        self.clock.t = NOW + timedelta(hours=3)
        h = self.dash.hud()
        self.assertEqual(h["tools_1h"], 0)
        self.assertEqual(h["tools_24h"], 1)

    def test_backup_info(self):
        self.a.backup_dir = os.path.join(self.tmp, "bk")
        self.assertEqual(self.dash.hud()["backups"], 0)
        self.a.handle("mentés most")
        h = self.dash.hud()
        self.assertEqual(h["backups"], 1)
        self.assertTrue(h["last_backup"])
        self.assertGreater(h["db_kb"], 0)


class WeekPlan(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, self.clock = make(["x"])

    def test_groups_by_day_and_marks_free_days(self):
        self.st.add_event("Fogorvos", datetime(2026, 11, 21, 14, 0), "event")
        self.st.add_event("Hívni Pétert", datetime(2026, 11, 23, 9, 0), "reminder")
        self.st.add_task("Számla", due="2026-11-24")
        r = self.a.handle("heti terv").text
        self.assertIn("Heti terv – 11. 20. – 11. 26.", r)
        self.assertIn("holnap (11. 21.):", r)
        self.assertIn("14:00 – Fogorvos", r)
        self.assertIn("⏰ Hívni Pétert", r)
        self.assertIn("határidő – #1 Számla", r)
        self.assertRegex(r, r"Szabad napok: ma, ")

    def test_overdue_and_undated_tasks(self):
        self.st.add_event("Régi", datetime(2026, 11, 18, 9, 0), "reminder")
        self.st.add_task("Valamikor")
        r = self.a.handle("heti terv").text
        self.assertIn("⚠ Lemaradt emlékeztetők: Régi", r)
        self.assertIn("Határidő nélküli teendők: #1 Valamikor", r)

    def test_empty_week(self):
        self.assertIn("nincs semmi felvéve", self.a.handle("heti terv").text)

    def test_phrases_and_command_need_no_approval(self):
        for t in ["heti terv", "mi lesz a jövő héten?", "a heti program", "/het", "heti lista"]:
            r = self.a.handle(t)
            self.assertEqual(r.kind, "text", t)
            self.assertIn("Heti terv", r.text, t)

    def test_note_text_containing_plan_words_is_still_a_note(self):
        self.a.handle("jegyezd meg, hogy a heti program csütörtökön van")
        self.assertEqual(len(self.st.list_notes()), 1)
        self.a.handle("jegyezd meg, hogy napi lista kell")
        self.assertEqual(len(self.st.list_notes()), 2)

    def test_today_brief_unchanged(self):
        self.assertIn("Naptár:", self.a.handle("napi lista").text)
        self.assertNotIn("Heti terv", self.a.handle("napi lista").text)

    def test_week_item_ends_at_seventh_day(self):
        self.st.add_event("Messze", datetime(2026, 11, 27, 9, 0), "event")      # a 8. nap: nem kerül bele
        self.assertNotIn("Messze", self.a.handle("heti terv").text)


class BackupNow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.clock = Clock(NOW)
        self.a, _, _, _ = make(["x"], clock=self.clock)
        st = Store(os.path.join(self.tmp, "a.db"), self.clock)
        self.a.store = st
        self.a.toolbox.store = st

    def test_without_dir(self):
        self.assertIn("nincs mentési könyvtár", self.a.handle("mentés most").text)

    def test_creates_file_and_audits(self):
        self.a.backup_dir = os.path.join(self.tmp, "bk")
        r = self.a.handle("mentés most")
        self.assertIn("Mentés kész: alfred-20261120-100000.db", r.text)
        self.assertEqual(len(os.listdir(self.a.backup_dir)), 1)
        self.assertTrue(any(x["kind"] == "backup_manual" for x in self.a.store.audit_tail(5)))
        self.assertTrue(self.a.store.audit_verify()[0])

    def test_keeps_last_seven(self):
        self.a.backup_dir = os.path.join(self.tmp, "bk")
        for i in range(10):
            self.clock.t = NOW + timedelta(seconds=i)
            self.a.handle("/mentes")
        self.assertEqual(len(os.listdir(self.a.backup_dir)), 7)

    def test_phrases(self):
        self.a.backup_dir = os.path.join(self.tmp, "bk")
        for t in ["mentsd el az adatokat", "készíts biztonsági mentést", "backup most"]:
            self.assertIn("Mentés kész", self.a.handle(t).text, t)

    def test_unrelated_save_sentences_not_hijacked(self):
        self.a.backup_dir = os.path.join(self.tmp, "bk")
        r = self.a.handle("jegyezd meg, hogy mentés most nem kell")
        self.assertNotIn("Mentés kész", r.text)
        self.assertFalse(os.path.isdir(self.a.backup_dir) and os.listdir(self.a.backup_dir))

    def test_memory_store_nothing_to_back_up(self):
        a, _, _, _ = make(["x"])
        a.backup_dir = os.path.join(self.tmp, "bk2")
        self.assertIn("nincs mit menteni", a.handle("mentés most").text)


class HudApi(unittest.TestCase):
    def setUp(self):
        self.a, _, _, _ = make(["x"])
        self.a.home = tempfile.mkdtemp()
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()
        self.base = f"http://127.0.0.1:{self.srv.port}"
        self.tok = self.srv.app.token

    def tearDown(self):
        self.srv.close()

    def get(self, path, token=True):
        r = urllib.request.Request(self.base + path, headers={"Authorization": "Bearer " + self.tok} if token else {})
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_requires_login(self):
        self.assertEqual(self.get("/api/hud", token=False)[0], 401)

    def test_shape(self):
        st, body = self.get("/api/hud")
        self.assertEqual(st, 200)
        j = json.loads(body)
        self.assertEqual(set(j), {"t", "a"})
        self.assertIn("now", j["t"])
        self.assertIn("series", j["t"])
        for k in ("tools_1h", "chain_ok", "backups", "agents_total", "tools_total"):
            self.assertIn(k, j["a"])

    def test_telemetry_thread_runs_and_stops(self):
        import time
        for _ in range(40):
            if self.srv.app.tele._thread:
                break
            time.sleep(0.05)
        self.assertTrue(self.srv.app.tele._thread.is_alive())
        self.srv.close()
        self.srv.app.tele._thread.join(3)
        self.assertFalse(self.srv.app.tele._thread.is_alive())

    def test_hud_read_only_does_not_write(self):
        before = self.a.store.audit_tail(50)
        self.get("/api/hud")
        self.get("/api/hud")
        self.assertEqual(before, self.a.store.audit_tail(50))


class HudUi(unittest.TestCase):
    html = webui.INDEX_HTML

    def test_version_and_help(self):
        self.assertGreaterEqual(tuple(map(int, __version__.split("."))), (2, 6))
        self.assertIn("Alfréd 2.", HELP)
        self.assertIn("HUD", HELP)
        self.assertIn("heti terv", HELP)
        self.assertIn("mentés most", HELP)

    def test_assembled(self):
        self.assertNotIn("@@HUD", self.html)
        self.assertIn('id="v-hud"', self.html)
        self.assertIn("renderHud", self.html)
        self.assertIn("/api/hud", self.html)
        # a HUD közvetlenül a Főoldal után, külön menüpont
        self.assertRegex(self.html, r"const VIEWS=\[\['home','Főoldal','home'\],\['hud','HUD','hud'\],\['chat'")

    def test_safe_ui(self):
        self.assertNotIn("innerHTML", self.html)
        self.assertNotRegex(HUD_JS, r"(src|href)\s*[=:]\s*[\"']https?://")
        self.assertNotRegex(HUD_CSS, r"url\(\s*[\"']?https?://")
        self.assertNotIn("eval(", HUD_JS)

    def test_hud_style_is_scoped_to_hud_page_only(self):
        """A sötét holografikus stílus csak a HUD-oldalé: a többi nézet kinézete nem változik."""
        css = re.sub(r"/\*.*?\*/", "", HUD_CSS, flags=re.S)
        ok = re.compile(r"^\.(hudv|hud-|hp\b|hq\b|hag\b|hst\b|hkv\b|hmn\b|hwk\b|hwd\b|hrow\b|hck\b|hrank\b|hempty\b|hmsg\b|hrisk\b)")
        sels = [m.group(1).strip() for m in re.finditer(r"(?:^|\})\s*([^{}@]+)\{", css)]
        self.assertGreater(len(sels), 50)
        for s in sels:
            for part in s.split(","):
                self.assertRegex(part.strip(), ok, "nem HUD-hatókörű szabály: " + part)
        # a globális elemeket (body, .card, .rail, :root) a HUD nem módosítja
        self.assertNotRegex(css, r"(^|\})\s*(body|html|:root|\.card|\.rail|\.top|\.main|\.shell)\b")
        # egyetlen megengedett globális finomítás: keskeny telefonon a menügombok kisebbek (8 menüpont fér el)
        media = re.findall(r"@media[^{]+\{(.*?)\}\s*(?=@media|$)", css, flags=re.S)
        extra = [x for x in re.findall(r"\.nb\{[^}]*\}", css)]
        self.assertEqual(len(extra), 1)

    def test_say_supports_hud_sink(self):
        self.assertIn("hud=!!opt.hud", self.html)
        self.assertIn("hudAdd", self.html)
        self.assertIn("{hud:true}", self.html)

    def test_admin_actions_go_through_sentences(self):
        """A gombok mondatokat küldenek (router + kapu + napló); a törlés/külső hívás jóváhagyást kér."""
        for s in ["ellenőrizd a rendszert", "mentés most", "/audit", "frissítsd a híreket",
                  "kövesd a híreket 15 percenként", "állítsd le a hírkövetést", "heti terv", "napi lista",
                  "fejlesztési igények", "hozz létre egy új ügynököt", "stopNow()"]:
            self.assertIn(s, HUD_JS)
        self.assertIn("jóváhagyás", HUD_JS)                       # a felület kimondja, hogy a kapu él
        self.assertNotIn("fetch('/api/say'", HUD_JS)               # nincs külön, kapu nélküli út

    def test_quick_add_sentences_are_routable(self):
        a, _, st, _ = make(["x"])
        r = a.handle("emlékeztess holnap 9-kor, hogy hívjam fel Pétert")
        self.assertEqual(len(st.list_events(None, None, "reminder")), 1, r.text)
        a.handle("jegyezd meg, hogy a kapukód 1234")
        self.assertEqual(len(st.list_notes()), 1)
        a.handle("új feladat: számla befizetése")
        self.assertEqual(len(st.list_tasks()), 1)
        a.handle("vegyél fel a naptárba hétfőn 14:00 fogorvos")
        self.assertEqual(len(st.list_events(None, None, "event")), 1)

    @unittest.skipUnless(shutil.which("node"), "nincs node")
    def test_js_syntax(self):
        js = re.search(r"<script>(.*)</script>", self.html, re.S).group(1)
        p = os.path.join(tempfile.mkdtemp(), "ui.js")
        open(p, "w", encoding="utf-8").write(js)
        r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
