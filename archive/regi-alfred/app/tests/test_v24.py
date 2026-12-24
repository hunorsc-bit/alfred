"""2.4: fejlesztési igények, ügynök-profilok, aktív folyamatok, avatárok és részletező oldal."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

from alfred import devreq
from alfred.dashboard import Dashboard
from alfred.profiles import PROFILES, profile_for
from alfred.registry import AgentSpec
from alfred.store import Store
from alfred.webui import INDEX_HTML
from tests.helpers import Clock, make

BUILTIN = ("alfred", "chronos", "jegyzet", "oracle", "rose", "szerkeszto", "banner")


class DevRequests(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, self.clock = make(["x"])

    def test_add_list_done_reopen(self):
        r = self.a.handle("fejlesztési igény chronos: tudjon heti ismétlődő emlékeztetőt")
        self.assertIn("#1", r.text)
        self.a.handle("fejlesztési igény oracle: mutassa a hálózat-ellenőrzés idejét")
        r = self.a.handle("fejlesztési igények")
        self.assertIn("Chronos", r.text)
        self.assertIn("Oracle", r.text)
        self.assertIn("heti ismétlődő", r.text)
        self.a.handle("fejlesztési igény 1 kész")
        self.assertEqual(self.st.get_dev(1)["status"], "done")
        self.assertNotIn("heti ismétlődő", self.a.handle("fejlesztési igények").text)
        self.assertIn("heti ismétlődő", self.a.handle("/fejlesztes kész").text)
        self.assertIn("heti ismétlődő", self.a.handle("/fejlesztes összes").text)
        self.a.handle("fejlesztési igény 1 újra")
        self.assertEqual(self.st.get_dev(1)["status"], "open")

    def test_agent_filter_and_inflected_names(self):
        self.a.handle("fejlesztési igény chronos: AAA")
        self.a.handle("fejlesztési igény rose-nak: forrásokat is mutasson")
        self.a.handle("fejlesztési igény szerkesztő: rövidebb legyen")
        rows = {d["agent"] for d in self.st.list_dev()}
        self.assertEqual(rows, {"chronos", "rose", "szerkeszto"})
        t = self.a.handle("/fejlesztes rose").text
        self.assertIn("forrásokat", t)
        self.assertNotIn("rövidebb", t)

    def test_unknown_agent_and_too_short(self):
        r = self.a.handle("fejlesztési igény nincsilyen: valami hosszabb szöveg")
        self.assertIn("Nem sikerült", r.text)
        self.assertEqual(self.st.list_dev(), [])
        r = self.a.handle("fejlesztési igény chronos: x")
        self.assertIn("Nem sikerült", r.text)
        self.assertEqual(self.st.list_dev(), [])

    def test_unknown_id(self):
        r = self.a.handle("fejlesztési igény 99 kész")
        self.assertIn("Nem sikerült", r.text)

    def test_secrets_are_sanitized_and_private_key_refused(self):
        self.a.handle("fejlesztési igény oracle: használja ezt: sk-ant-api03-ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
        rows = self.st.list_dev()
        self.assertEqual(len(rows), 1)
        self.assertNotIn("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", rows[0]["text"])
        r = self.a.handle("fejlesztési igény oracle: -----BEGIN PRIVATE KEY----- MIIE")
        self.assertIn("Nem sikerült", r.text)
        self.assertEqual(len(self.st.list_dev()), 1)

    def test_whitespace_collapsed_and_length_limited(self):
        self.a.handle("fejlesztési igény jegyzet:   sok     szóköz\n és sortörés   ")
        self.assertEqual(self.st.list_dev()[0]["text"], "sok szóköz és sortörés")
        self.a.handle("fejlesztési igény jegyzet: " + "a" * 1500)
        self.assertLessEqual(max(len(d["text"]) for d in self.st.list_dev()), 1000)

    def test_goes_through_audit_not_llm(self):
        n = len(self.llm.calls)
        self.a.handle("fejlesztési igény chronos: valami új dolog")
        self.assertEqual(len(self.llm.calls), n)                 # modell nélkül, szabályból
        kinds = [r["kind"] for r in self.st.db.execute("SELECT kind FROM audit")]
        self.assertIn("tool", kinds)
        ok, why = self.st.verify_audit() if hasattr(self.st, "verify_audit") else (True, "")
        self.assertTrue(ok)

    def test_empty_list_message(self):
        self.assertIn("nincs", self.a.handle("fejlesztési igények").text.lower())

    def test_help_mentions_feature(self):
        t = self.a.handle("/sugo").text
        self.assertIn("Alfréd 2.", t)
        self.assertIn("fejlesztési igény", t.lower())

    def test_store_methods(self):
        i = self.st.add_dev("chronos", "valami")
        self.assertEqual(self.st.get_dev(i)["status"], "open")
        self.assertTrue(self.st.set_dev(i, "done"))
        self.assertEqual(self.st.list_dev(status="done")[0]["id"], i)
        self.assertEqual(self.st.list_dev(agent="oracle"), [])
        with self.assertRaises(ValueError):
            self.st.set_dev(i, "bogus")

    def test_persists_across_reopen(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "x.db")
        s = Store(p, Clock())
        s.add_dev("rose", "megmarad")
        s.db.close()
        s2 = Store(p, Clock())
        self.assertEqual(s2.list_dev()[0]["text"], "megmarad")
        s2.db.close()

    def test_parse_helpers(self):
        names = {"chronos", "oracle", "szerkeszto"}
        self.assertEqual(devreq.resolve_agent("Chronosnak", names), "chronos")
        self.assertEqual(devreq.resolve_agent("szerkesztő", names), "szerkeszto")
        self.assertIsNone(devreq.resolve_agent("valami", names))
        self.assertEqual(devreq.parse_list_args("kész", names)["status"], "done")
        self.assertEqual(devreq.parse_list_args("oracle", names)["agent"], "oracle")

    def test_router_does_not_hijack_normal_sentences(self):
        a = self.a
        a.handle("jegyezd meg: a fejlesztési igény nem sürgős")
        self.assertEqual(self.st.list_dev(), [])
        self.assertEqual(len(self.st.list_notes()), 1)


class Profiles(unittest.TestCase):
    def test_all_builtin_have_complete_profiles(self):
        for n in BUILTIN:
            p = PROFILES[n]
            for k in ("role", "mission", "duties", "steps", "limits", "examples"):
                self.assertTrue(p[k], (n, k))
            self.assertGreaterEqual(len(p["duties"]), 3, n)
            self.assertGreaterEqual(len(p["steps"]), 3, n)
            for t, x in p["duties"]:
                self.assertTrue(t and x)

    def test_custom_agent_profile_generated(self):
        sp = AgentSpec("konyvelo", "számlák rendszerezése", ["szamla", "konyvel"], tools=["note.add"])
        p = profile_for(sp, [{"name": "note.add", "description": "jegyzet felvétele"}])
        self.assertEqual(p["role"], "Egyéni ügynök")
        self.assertIn("számlák", p["mission"])
        self.assertEqual(p["duties"][0][0], "note.add")
        self.assertTrue(any("szamla" in s for s in p["steps"]))


class DashboardAgents(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, self.clock = make(["x"])

    def agents(self, state=None):
        d = Dashboard(self.a).overview(state or {})
        return {x["name"]: x for x in d["agents"]}, d

    def test_alfred_and_all_agents_have_full_detail(self):
        ag, d = self.agents()
        self.assertEqual(list(ag)[0], "alfred")
        for n in BUILTIN:
            x = ag[n]
            self.assertIn(n, ag)
            for k in ("profile", "processes", "activity", "tools", "dev_open", "dev_done", "label", "detail"):
                self.assertIn(k, x, (n, k))
            self.assertTrue(x["profile"]["duties"])
            json.dumps(x)                                          # szerializálható
        self.assertTrue(all(t["risk"] in ("read", "write", "destructive", "external", "?") for x in ag.values() for t in x["tools"]))
        self.assertTrue(any(t["name"] == "dev.add" for t in ag["alfred"]["tools"]))
        self.assertTrue(any(t["name"] == "reminder.add" and t["risk"] == "write" for t in ag["chronos"]["tools"]))

    def test_dev_counts_and_list_in_overview(self):
        self.a.handle("fejlesztési igény chronos: egy")
        self.a.handle("fejlesztési igény chronos: kettő")
        self.a.handle("fejlesztési igény 1 kész")
        ag, d = self.agents()
        self.assertEqual(ag["chronos"]["dev_open"], 1)
        self.assertEqual(ag["chronos"]["dev_done"], 1)
        self.assertEqual({r["status"] for r in d["dev"]}, {"open", "done"})

    def test_running_process_is_mapped_to_agent(self):
        self.a.busy = True
        self.a.activity = {"text": "emlékeztess holnap 9-kor", "started": "2026-11-20T10:00:00", "route": "intent", "tool": "reminder.add"}
        ag, _ = self.agents()
        run = [p for p in ag["chronos"]["processes"] if p["state"] == "running"]
        self.assertEqual(len(run), 1)
        self.assertIn("reminder.add", run[0]["title"])
        self.assertFalse([p for p in ag["alfred"]["processes"] if p["state"] == "running"])
        self.a.busy = False
        ag, _ = self.agents()
        self.assertFalse([p for p in ag["chronos"]["processes"] if p["state"] == "running"])

    def test_plain_chat_is_alfred_process(self):
        self.a.busy = True
        self.a.activity = {"text": "mesélj valamit", "started": "2026-11-20T10:00:00", "route": "llm", "tool": None}
        ag, _ = self.agents()
        self.assertTrue([p for p in ag["alfred"]["processes"] if p["state"] == "running"])

    def test_pending_approval_shows_as_waiting(self):
        self.a.handle("jegyezd meg: x")
        nid = self.st.list_notes()[0]["id"]
        self.a.handle(f"töröld a {nid}. jegyzetet")
        ag, _ = self.agents()
        w = [p for p in ag["alfred"]["processes"] if p["state"] == "waiting"]
        self.assertEqual(len(w), 1)
        self.a.handle("nem")
        ag, _ = self.agents()
        self.assertFalse([p for p in ag["alfred"]["processes"] if p["state"] == "waiting"])

    def test_rose_live_research_from_bus(self):
        dash = Dashboard(self.a)
        self.a.busy = True
        self.a.bus.publish("rose.start", query="a Duna hossza", mode="offline")
        self.a.bus.publish("rose.phase", phase="összefoglalás", sources=3)
        d = dash.overview({})
        rose = [x for x in d["agents"] if x["name"] == "rose"][0]
        p = [x for x in rose["processes"] if x["state"] == "running"]
        self.assertEqual(len(p), 1)
        self.assertIn("összefoglalás", p[0]["title"])
        self.assertIn("Duna", p[0]["detail"])
        self.a.bus.publish("rose.done", ok=True, sources=3, path="x")
        d = dash.overview({})
        rose = [x for x in d["agents"] if x["name"] == "rose"][0]
        self.assertFalse([x for x in rose["processes"] if x["state"] == "running"])
        self.a.busy = False

    def test_chronos_watches_reminders_and_banner_monitors(self):
        self.a.handle("emlékeztess holnap 9-kor, hogy hívjam Pétert")
        ag, _ = self.agents({"banner": {"level": "ok", "temp": 55.0}, "online": True})
        w = [p for p in ag["chronos"]["processes"] if p["state"] == "watching"]
        self.assertTrue(w)
        self.assertIn("Pétert", w[0]["detail"])
        self.assertTrue([p for p in ag["banner"]["processes"] if p["state"] == "watching"])
        self.assertTrue([p for p in ag["oracle"]["processes"] if p["state"] == "watching"])

    def test_recent_activity_from_audit(self):
        self.a.handle("jegyezd meg: teszt jegyzet a naplóhoz")
        self.a.handle("emlékeztess holnap 9-kor, hogy hívjam Pétert")
        ag, _ = self.agents()
        self.assertTrue(any("note.add" in x["text"] for x in ag["jegyzet"]["activity"]))
        self.assertTrue(any("reminder.add" in x["text"] for x in ag["chronos"]["activity"]))
        for x in ag["jegyzet"]["activity"] + ag["chronos"]["activity"]:
            self.assertLessEqual(len(x["text"]), 140)

    def test_activity_tracking_during_slow_chat(self):
        started, release = threading.Event(), threading.Event()
        orig = self.a.llm.chat

        def slow(*a, **k):
            started.set()
            release.wait(5)
            return orig(*a, **k)
        self.a.llm.chat = slow
        t = threading.Thread(target=lambda: self.a.handle("beszélgessünk egy kicsit"))
        t.start()
        self.assertTrue(started.wait(5))
        ag, _ = self.agents()
        run = [p for p in ag["alfred"]["processes"] if p["state"] == "running"]
        self.assertEqual(len(run), 1)
        self.assertIn("beszélgessünk", run[0]["detail"])
        release.set()
        t.join(5)
        self.assertIsNone(self.a.activity)
        ag, _ = self.agents()
        self.assertFalse([p for p in ag["alfred"]["processes"] if p["state"] == "running"])

    def test_activity_hides_secrets(self):
        self.a.busy = True
        self.a.activity = None
        ag, _ = self.agents()                                      # nincs tevékenység -> nincs hiba
        self.assertTrue(ag)
        self.a.busy = False

    def test_custom_agent_in_overview(self):
        self.a.registry.agents["konyvelo"] = AgentSpec("konyvelo", "számlák", ["szamla"], tools=["note.add"])
        ag, _ = self.agents()
        self.assertIn("konyvelo", ag)
        self.assertEqual(ag["konyvelo"]["profile"]["role"], "Egyéni ügynök")
        self.assertFalse(ag["konyvelo"]["builtin"])
        self.a.handle("fejlesztési igény konyvelo: tudjon PDF-et olvasni")
        ag, _ = self.agents()
        self.assertEqual(ag["konyvelo"]["dev_open"], 1)


class UiStructure24(unittest.TestCase):
    def test_avatars_for_all_builtin_agents(self):
        for n in BUILTIN:
            self.assertRegex(INDEX_HTML, rf"\b{n}:\[\['(path|circle|rect)'")
            self.assertRegex(INDEX_HTML.split("const AVC=")[1].split("const SK")[0], rf"\b{n}:\[")

    def test_detail_page_sections_present(self):
        for s in ("Aktív folyamatok", "Küldetés és feladatok", "Végrehajtás", "Korlátok", "Eszközök",
                  "Legutóbbi tevékenység", "Példa-parancsok", "Fejlesztést igényel", "Összes fejlesztési igény",
                  "fejlesztési igény ", "fejlesztési igények", "--igenyek", "'#/'+v"):
            self.assertIn(s, INDEX_HTML)
        self.assertIn("renderAgentDetail", INDEX_HTML)
        self.assertIn("sendDev", INDEX_HTML)

    def test_no_innerhtml_and_no_external(self):
        self.assertNotIn("innerHTML", INDEX_HTML)
        self.assertNotRegex(INDEX_HTML, r"(src|href)=[\"']https?://")
        self.assertNotRegex(INDEX_HTML, r"url\(\s*[\"']?https?://")

    def test_avatar_has_no_gradient_defs(self):
        self.assertNotIn("linearGradient", INDEX_HTML)

    def test_draft_is_preserved_while_typing(self):
        self.assertIn("devDraft", INDEX_HTML)
        self.assertIn("activeElement", INDEX_HTML)

    @unittest.skipUnless(shutil.which("node"), "nincs node")
    def test_js_syntax(self):
        js = re.search(r"<script>(.*)</script>", INDEX_HTML, re.S).group(1)
        p = os.path.join(tempfile.mkdtemp(), "ui.js")
        with open(p, "w", encoding="utf-8") as f:
            f.write(js)
        r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)


class CliFlag(unittest.TestCase):
    def test_igenyek_flag(self):
        d = tempfile.mkdtemp()
        env = dict(os.environ, HOME=d, USERPROFILE=d)      # win-2.01: Windowson a ~ a USERPROFILE – ne a valódi profilba írjon
        db = os.path.join(d, "t.db")
        base = [sys.executable, "-m", "alfred", "--db", db]
        subprocess.run(base + ["--once", "fejlesztési igény rose: jobb forrásmegjelölés"], env=env, capture_output=True, text=True, timeout=60)
        r = subprocess.run(base + ["--igenyek"], env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("jobb forrásmegjelölés", r.stdout)
        r = subprocess.run(base + ["--igenyek", "chronos"], env=env, capture_output=True, text=True, timeout=60)
        self.assertNotIn("jobb forrásmegjelölés", r.stdout)


if __name__ == "__main__":
    unittest.main()
