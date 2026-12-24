"""2.7: Parancstár (tesztelt katalógus), /parancsok, jegyzet-keresés javítás."""

import os
import re
import shutil
import subprocess
import tempfile
import unittest

from alfred import __version__, webui, commands
from alfred.commands import CATALOG, entries, search
from alfred.core import HELP
from alfred.dashboard import Dashboard
from alfred.hudview import HUD_JS
from alfred.registry import BUILTINS
from tests.helpers import make

INTENT_NO_TOOL = {"plan.make", "gmail.search", "gmail.read", "gtasks.list", "drive.read", "gcal.list", "gcal.add", "drive.search", "oracle.ask", "oracle.delegate", "timer.set",
                  "agent.create", "agent.edit", "agent.list", "agent.delete", "backup.now",
                  "mail.compose", "mail.reply", "mail.revise", "mail.attach", "mail.show_draft", "mail.drop_draft",
                  "mimir.add"}


def route_key(rt):
    return ("command:" + rt.name) if rt.kind == "command" else rt.name


class Catalog(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.store, self.clock = make()

    def test_every_example_routes_where_the_catalog_claims(self):
        bad = []
        for e in entries():
            got = route_key(self.a.router.route(e["ex"]))
            if got != e["expect"]:
                bad.append((e["ex"], got, e["expect"]))
        self.assertEqual(bad, [])

    def test_no_model_needed_for_catalog_sentences(self):
        for e in entries():
            self.a.router.route(e["ex"])
        self.assertEqual(self.llm.calls if hasattr(self.llm, "calls") else [], [])

    def test_risk_matches_the_gate(self):
        for e in entries():
            t = self.a.toolbox.tools.get(e["expect"])
            if t:
                self.assertEqual(t.risk, e["risk"], e["ex"])
            else:
                self.assertIn(e["risk"], ("read", "write", "destructive", "external"))

    def test_delete_and_external_are_never_labelled_safe(self):
        for e in entries():
            if re.search(r"\b(t[oö]r[oö]ld|online|frissítsd|kövesd|Oracle|kérdezd)\b", e["ex"], re.I):
                self.assertIn(e["risk"], ("destructive", "external", "write"), e["ex"])
        for e in entries():
            if e["expect"].endswith(".delete"):
                self.assertEqual(e["risk"], "destructive")

    def test_agents_exist_and_examples_are_concrete(self):
        known = {b.name for b in BUILTINS} | {"alfred"}
        for e in entries():
            self.assertIn(e["agent"], known)
            self.assertNotIn("<", e["ex"])
            self.assertNotIn(">", e["ex"])
            self.assertTrue(e["desc"].strip() and e["group"].strip() and e["cmd"].strip())

    def test_known_intents_only(self):
        for e in entries():
            ex = e["expect"]
            ok = ex in self.a.toolbox.tools or ex in INTENT_NO_TOOL or ex.startswith("command:")
            self.assertTrue(ok, ex)

    def test_every_builtin_agent_has_commands(self):
        for b in BUILTINS:
            self.assertTrue(entries(b.name), b.name)
        self.assertTrue(entries("alfred"))

    def test_every_tool_that_a_rule_can_reach_is_covered(self):
        covered = {e["expect"] for e in entries()}
        # ezek külön szabállyal elérhető eszközök; ha új eszköz kerül be, a katalógusba is be kell tenni
        for name in self.a.toolbox.tools:
            if name.startswith("oracle.ask_"):
                continue            # az oracle.ask a szolgáltatót a mondatból választja (Claude/ChatGPT/Gemini)
            if name in ("mimir.add_url", "mimir.add_note", "mimir.add_image"):
                continue            # 8.06: a „tudástárba vele” (mimir.add) a forrás szerint választ közülük
            if name in ("time.now", "task.cancel"):
                continue            # időkérdés a /ido parancson át; lemondás a /feladat megse parancson át
            self.assertIn(name, covered, "nincs a Parancstárban: " + name)

    def test_unique_examples(self):
        ex = [e["ex"] for e in entries()]
        self.assertEqual(len(ex), len(set(ex)))

    def test_count(self):
        self.assertGreaterEqual(len(CATALOG), 50)

    def test_search_is_accent_and_case_insensitive(self):
        self.assertTrue(any(e["expect"] == "reminder.add" for e in search("EMLEKEZTETO")))
        self.assertTrue(any(e["expect"] == "reminder.add" for e in search("emlékeztető")))
        self.assertEqual(search("zzzzqq"), [])
        both = search("hirek benzin")
        self.assertTrue(all("news" in e["expect"] for e in both))

    def test_search_filters_by_agent(self):
        self.assertTrue(all(e["agent"] == "chronos" for e in entries("chronos")))
        self.assertEqual(entries("nincs_ilyen"), [])


class CommandText(unittest.TestCase):
    def setUp(self):
        self.a, *_ = make()

    def test_parancsok_lists_everything(self):
        r = self.a.handle("/parancsok")
        self.assertIn(f"{len(CATALOG)} parancs", r.text)
        self.assertIn("CHRONOS", r.text)
        self.assertIn("SHERLOCK", r.text)
        self.assertIn("[törlés – jóváhagyás]", r.text)
        self.assertIn("[külső – jóváhagyás]", r.text)

    def test_parancsok_by_agent_and_word(self):
        r = self.a.handle("/parancsok jegyzet")
        self.assertIn("JEGYZET", r.text)
        self.assertNotIn("SHERLOCK", r.text)
        r = self.a.handle("/parancsok időzítő")
        self.assertIn("időzítő", r.text)
        self.assertIn("1 parancs", r.text)

    def test_parancsok_no_hit(self):
        r = self.a.handle("/parancsok zzzzqq")
        self.assertIn("Nincs találat", r.text)

    def test_plain_sentences(self):
        for s in ("parancsok", "Mit tudsz?", "mutasd a parancsokat"):
            self.assertIn("Parancstár", self.a.handle(s).text, s)

    def test_help_mentions_it(self):
        self.assertIn("/parancsok", HELP)
        self.assertIn("Mit tudok (Alfréd", HELP)

    def test_parancsok_does_not_touch_data_or_use_the_model(self):
        a, llm, store, _ = make()
        a.handle("/parancsok")
        self.assertEqual(llm.calls if hasattr(llm, "calls") else [], [])
        self.assertEqual(store.list_notes(10), [])


class NoteSearch(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.store, self.clock = make()

    def test_routes(self):
        r = self.a.router
        cases = {
            "keress a jegyzeteimben: wifi": ("note.search", "wifi"),
            "keress a jegyzetek között: Wifi jelszó": ("note.search", "Wifi jelszó"),
            "kutass a jegyzeteimben: számla": ("note.search", "számla"),
            "keress a jegyzeteimben wifi": ("note.search", "wifi"),
        }
        for text, (name, q) in cases.items():
            rt = r.route(text)
            self.assertEqual((rt.name, rt.args.get("query")), (name, q), text)

    def test_no_hijacking(self):
        r = self.a.router
        self.assertEqual(r.route("mutasd a jegyzeteimet").name, "note.list")
        self.assertEqual(r.route("keress a hírek között: benzinár").name, "news.search")
        self.assertEqual(r.route("jegyezd meg, hogy a wifi jelszó a hűtőn van").name, "note.add")
        self.assertEqual(r.route("Rose, nézz utána: a Duna hossza").name, "rose.research")
        self.assertEqual(r.route("keress a jegyzeteimben:").name, "note.list")      # keresőszó nélkül: lista

    def test_end_to_end(self):
        self.a.handle("jegyezd meg, hogy a wifi jelszó a hűtőn van")
        self.a.handle("jegyezd meg, hogy hétfőn orvos")
        r = self.a.handle("keress a jegyzeteimben: wifi")
        self.assertIn("wifi", r.text.lower())
        self.assertNotIn("orvos", r.text.lower())


class DashboardAndUi(unittest.TestCase):
    html = webui.INDEX_HTML

    def test_version(self):
        self.assertGreaterEqual(tuple(int(x) for x in __version__.split(".")), (2, 7))

    def test_agents_carry_catalog(self):
        a, *_ = make()
        d = Dashboard(a).overview({})
        by = {x["name"]: x for x in d["agents"]}
        self.assertTrue(by["chronos"]["catalog"])
        self.assertTrue(all(c["agent"] == "chronos" for c in by["chronos"]["catalog"]))
        self.assertEqual(sum(len(x["catalog"]) for x in d["agents"]), len(CATALOG))

    def test_hud_has_search_and_no_innerhtml(self):
        self.assertIn("catFilter", self.html)
        self.assertIn("hud-cat", self.html)
        self.assertIn("Mind", self.html)
        self.assertNotIn("innerHTML", HUD_JS)

    def test_search_does_not_rebuild_input(self):
        # a keresés a meglévő gombokat rejti, nem építi újra a mezőt (különben elvesznél a fókusz)
        self.assertIn("style.display", HUD_JS)
        self.assertIn("oninput", HUD_JS)

    @unittest.skipUnless(shutil.which("node"), "nincs node")
    def test_js_syntax(self):
        js = re.search(r"<script>(.*)</script>", self.html, re.S).group(1)
        p = os.path.join(tempfile.mkdtemp(), "ui.js")
        open(p, "w", encoding="utf-8").write(js)
        r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
