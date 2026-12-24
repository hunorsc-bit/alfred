import json
import os
import sys
import tempfile
import unittest

from alfred.chronos import McpHub
from alfred.roster import EXTERNAL_OWNER, owner_of
from tests.helpers import make

HERE = os.path.dirname(os.path.abspath(__file__))


def _cfg(tools):
    d = tempfile.mkdtemp()
    p = os.path.join(d, "mcp.toml")
    srv = [json.dumps(sys.executable), json.dumps(os.path.join(HERE, "fake_mcp_server.py"))]
    body = f'[servers.google]\ncommand = [{", ".join(srv)}]\n'
    for name, (risk, params, agent) in tools.items():
        body += f'[tools.{name}]\nserver = "google"\ntool = "{"create_event" if risk != "read" else "list_events"}"\n' \
                f'risk = "{risk}"\ndescription = "{name}"\nparams = {{ {params} }}\n'
        if agent:
            body += f'agent = "{agent}"\n'
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(body)
    os.chmod(p, 0o600)
    return p


TOOLS = {"gmail_search": ("read", 'query = "str"', ""), "gmail_read": ("read", 'id = "str"', ""),
         "drive_search": ("read", 'query = "str"', ""), "drive_read": ("read", 'id = "str"', ""),
         "gtasks_list": ("read", "", ""), "gmail_send": ("external", 'to = "str"', "")}


class D3Tests(unittest.TestCase):
    def setUp(self):
        self.hub = McpHub(_cfg(TOOLS))
        self.addCleanup(self.hub.close)
        self.a, *_ = make(mcp=self.hub)

    def tearDown(self):
        for k in [k for k in EXTERNAL_OWNER if k.startswith("chronos.")]:
            del EXTERNAL_OWNER[k]

    def test_default_owners(self):
        self.assertEqual(owner_of("chronos.gmail_search"), "pepper")
        self.assertEqual(owner_of("chronos.gmail_send"), "pepper")
        self.assertEqual(owner_of("chronos.gtasks_list"), "friday")
        self.assertIn(owner_of("chronos.drive_search"), ("archivum", "mimir"))       # Dr. Strange tele → Mímir

    def test_explicit_agent_wins(self):
        hub = McpHub(_cfg({"gmail_search": ("read", 'query = "str"', "Hulk")}))
        self.addCleanup(hub.close)
        make(mcp=hub)
        self.assertEqual(owner_of("chronos.gmail_search"), "hulk")

    def test_gmail_search_read_untrusted(self):
        r = self.a.handle("keress a Gmailben: árajánlat")
        self.assertIn("Fogorvos", r.text)                     # a hamis szerver eseménylistája jön vissza
        self.assertTrue(self.a.tainted and self.a.personal)
        r = self.a.handle("mik a Google feladataim?")
        self.assertIn("Fogorvos", r.text)

    def test_missing_args_ask(self):
        r = self.a.handle("keress a gmailben")
        self.assertEqual(r.kind, "question")
        self.assertIn("Gmailben", r.text)
        self.a.handle("mégse")
        r = self.a.handle("nyisd meg a gmail levelet")
        self.assertEqual(r.kind, "question")

    def test_write_never_from_voice(self):
        from alfred.tools import ToolError
        self.a.store.set_setting("mcp.readonly", "0")
        self.a.channel = "voice"
        with self.assertRaises(ToolError) as cm:
            self.a._run_gated("chronos.gmail_send", {"to": "x@example.com"})
        self.assertIn("hangból", str(cm.exception))
        self.a.channel = "text"
        st, _ = self.a._run_gated("chronos.gmail_send", {"to": "x@example.com"})
        self.assertEqual(st, "approval")

    def test_readonly_default_blocks_write(self):
        from alfred.tools import ToolError
        with self.assertRaises(ToolError):
            self.a._run_gated("chronos.gmail_send", {"to": "x@example.com"})


if __name__ == "__main__":
    unittest.main()
