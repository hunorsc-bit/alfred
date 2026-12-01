"""W1.11 (A40): kockázati szintek és jogosultság-mátrix."""
import json
import unittest

from alfred.permissions import Permissions, PermissionError_, default_level, min_level
from alfred.tools import Tool
from tests.helpers import make


def _tools(a):
    a.toolbox.add(Tool("finance.pay", "fizetés (teszt)", "write", {}, lambda: {"text": "fizetve"}))
    a.toolbox.add(Tool("kassza.report", "kassza-jelentés (teszt)", "read", {}, lambda: {"text": "jelentés"}))


class LevelTests(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, _ = make()
        _tools(self.a)
        self.p = self.a.perms

    def test_defaults(self):
        tb = self.a.toolbox
        self.assertEqual(default_level(tb.get("note.list")) if "note.list" in tb.tools else 1, 1)
        self.assertEqual(default_level(tb.get("note.add")), 2)
        self.assertEqual(default_level(tb.get("note.delete")), 3)
        self.assertEqual(default_level(tb.get("finance.pay")), 3)          # pénzügyi: mindig 3
        self.assertEqual(default_level(tb.get("kassza.report")), 1)        # pénzügyi ADAT olvasása: nem művelet (érzékeny marad)
        self.assertEqual(min_level(tb.get("note.add")), 1)
        self.assertEqual(min_level(tb.get("note.delete")), 3)

    def test_every_tool_classified(self):
        rows = self.p.matrix()
        self.assertEqual(len(rows), len(self.a.toolbox.tools))
        self.assertTrue(all(r["level"] in (1, 2, 3) for r in rows))
        for r in rows:
            if r["risk"] in ("destructive", "external") or r["financial"]:
                self.assertEqual(r["level"], 3, r["tool"])

    def test_cannot_loosen_destructive_external_financial(self):
        for name in ("note.delete", "finance.pay"):
            for act in ("allow", "notify"):
                with self.assertRaises(PermissionError_):
                    self.p.set_rule(name, act)
        self.assertEqual(self.p.describe("note.delete")["level"], 3)

    def test_rule_allow_write_and_revoke_logged(self):
        self.p.set_rule("note.add", "allow")
        tool = self.a.toolbox.get("note.add")
        self.assertEqual(self.p.decide(tool, "agent"), "allow")
        self.assertTrue(self.p.revoke("note.add"))
        self.assertEqual(self.p.decide(tool, "agent"), "notify")
        kinds = [x["kind"] for x in self.st.audit_tail(20)]
        self.assertIn("perm_rule_set", kinds)
        self.assertIn("perm_rule_revoked", kinds)
        self.assertEqual(len(self.p.history()), 1)

    def test_rule_approve_tightens_write(self):
        self.p.set_rule("note.add", "approve")
        r = self.a.handle("jegyezd meg, hogy szigorú")
        self.assertEqual(r.kind, "approval")
        self.assertEqual(self.st.list_notes(), [])
        self.a.handle("igen")
        self.assertEqual(self.st.list_notes()[0]["text"], "szigorú")

    def test_deny_blocks_even_after_approval(self):
        self.st.add_note("marad")
        nid = self.st.list_notes()[0]["id"]
        r = self.a.handle(f"töröld a {nid}. jegyzetet")
        self.assertEqual(r.kind, "approval")
        self.p.set_rule("note.delete", "deny")                 # közben letiltja
        r = self.a.handle("igen")
        self.assertIn("tiltja", r.text)
        self.assertEqual(len(self.st.list_notes()), 1)

    def test_deny_write_blocks_direct_command(self):
        self.p.set_rule("note.add", "deny")
        r = self.a.handle("jegyezd meg, hogy tilos")
        self.assertIn("tiltja", r.text)
        self.assertEqual(self.st.list_notes(), [])

    def test_taint_still_forces_approval_even_with_allow_rule(self):
        self.p.set_rule("note.add", "allow")
        self.a.tainted = True
        self.assertEqual(self.p.decide(self.a.toolbox.get("note.add"), "agent", tainted=True), "approve")

    def test_emergency_stop_cannot_be_restricted(self):
        if "banner.stop" not in self.a.toolbox.tools:
            self.skipTest("nincs banner.stop")
        for act in ("deny", "approve", "notify"):
            with self.assertRaises(PermissionError_):
                self.p.set_rule("banner.stop", act)
        self.assertEqual(self.p.decide(self.a.toolbox.get("banner.stop"), "agent"), "allow")
        self.assertTrue(self.p.describe("banner.stop")["fixed"])

    def test_unknown_tool_or_action(self):
        with self.assertRaises(PermissionError_):
            self.p.set_rule("nincs.ilyen", "allow")
        with self.assertRaises(PermissionError_):
            self.p.set_rule("note.add", "mindig")

    def test_markdown_lists_all(self):
        md = self.p.markdown()
        self.assertIn("| `note.delete` |", md)
        self.assertIn("**jóváhagyás**", md)


class NotifyTests(unittest.TestCase):
    def test_agent_write_posts_to_inbox(self):
        from alfred.registry import AgentSpec
        a, llm, st, clock = make([json.dumps({"tool": "note.add", "args": {"text": "tej"}}),
                                  json.dumps({"final": "kész"})])
        posted = []

        class NT:
            def notify(self, level, source, title, body="", **k):
                posted.append((level, source, title, body))
        a.notifier = NT()
        a.registry.agents["asszi"] = AgentSpec("asszi", "asszisztens", ["asszi"], "Segíts.", ["note.add"])
        a.handle("asszi: tej kell")
        self.assertEqual(st.list_notes()[0]["text"], "tej")
        self.assertEqual(len(posted), 1)
        self.assertEqual(posted[0][0], "info")
        self.assertIn("note.add", posted[0][2])

    def test_user_write_no_inbox_entry(self):
        a, *_ = make()
        posted = []

        class NT:
            def notify(self, *x, **k):
                posted.append(x)
        a.notifier = NT()
        a.handle("jegyezd meg, hogy saját")
        self.assertEqual(posted, [])


if __name__ == "__main__":
    unittest.main()


class WebPermTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        from alfred.settings import Settings
        from alfred.web import WebServer
        self.a, self.llm, self.st, _ = make()
        self.a.home = tempfile.mkdtemp()
        self.a.settings = Settings(self.st)
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()
        self.base = f"http://127.0.0.1:{self.srv.port}"

    def tearDown(self):
        self.srv.close()

    def req(self, path, data=None):
        import urllib.error
        import urllib.request
        h = {"Authorization": "Bearer " + self.srv.app.token}
        if data is not None:
            h["Content-Type"] = "application/json"
            data = json.dumps(data).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(self.base + path, data=data, headers=h), timeout=10) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_matrix_and_markdown(self):
        c, b = self.req("/api/permissions")
        self.assertEqual(c, 200)
        names = [t["tool"] for t in json.loads(b)["tools"]]
        self.assertIn("note.delete", names)
        c, b = self.req("/api/permissions?format=md")
        self.assertEqual(c, 200)
        self.assertIn("jogosultság-mátrix", b)

    def test_set_and_revoke(self):
        c, b = self.req("/api/permissions/set", {"tool": "note.add", "action": "approve"})
        self.assertEqual(c, 200)
        self.assertEqual(json.loads(b)["tool"]["level"], 3)
        c, b = self.req("/api/permissions/revoke", {"tool": "note.add"})
        self.assertEqual(c, 200)
        self.assertTrue(json.loads(b)["revoked"])

    def test_cannot_loosen_destructive_via_web(self):
        c, b = self.req("/api/permissions/set", {"tool": "note.delete", "action": "allow"})
        self.assertEqual(c, 400)
        self.assertIn("jóváhagyás", json.loads(b)["error"])

    def test_readonly_mode_blocks_changes(self):
        self.a.settings.set("mode.readonly", "1")
        c, _ = self.req("/api/permissions/set", {"tool": "note.add", "action": "allow"})
        self.assertEqual(c, 409)
        self.assertIsNone(self.a.perms.rule("note.add"))
