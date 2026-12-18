import json
import os
import sys
import tempfile
import unittest

from alfred.chronos import McpHub
from alfred.roster import EXTERNAL_OWNER, owner_of, resolve_agent, agent_tool_count, BY_ID
from tests.helpers import make

HERE = os.path.dirname(os.path.abspath(__file__))


def _cfg(server_agent="", tools=None):
    d = tempfile.mkdtemp()
    p = os.path.join(d, "mcp.toml")
    srv = [json.dumps(sys.executable), json.dumps(os.path.join(HERE, "fake_mcp_server.py"))]
    body = f'[servers.google]\ncommand = [{", ".join(srv)}]\n'
    if server_agent:
        body += f'agent = "{server_agent}"\n'
    for name, agent in (tools or {"gcal_list": ""}).items():
        body += f'[tools.{name}]\nserver = "google"\ntool = "list_events"\nrisk = "read"\ndescription = "{name}"\n'
        if agent:
            body += f'agent = "{agent}"\n'
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(body)
    os.chmod(p, 0o600)
    return p


class D1Tests(unittest.TestCase):
    def tearDown(self):
        for k in [k for k in EXTERNAL_OWNER if k.startswith("chronos.")]:
            del EXTERNAL_OWNER[k]

    def _make(self, path):
        hub = McpHub(path)
        self.addCleanup(hub.close)
        a, *_ = make(mcp=hub)
        return a, hub

    def test_resolve_agent_by_id_team_runtime(self):
        self.assertEqual(resolve_agent("pepper").id, "pepper")
        self.assertEqual(resolve_agent("Dr. Strange").id, "archivum")
        self.assertEqual(resolve_agent("jegyzet").id, "archivum")
        self.assertIsNone(resolve_agent("nincsilyen"))

    def test_server_level_agent_and_tool_override(self):
        a, hub = self._make(_cfg("chronos", {"gcal_list": "", "drive_search": "Hulk"}))
        self.assertEqual(hub.problems, [])
        self.assertEqual(owner_of("chronos.gcal_list"), "chronos")
        self.assertEqual(owner_of("chronos.drive_search"), "hulk")

    def test_without_agent_stays_with_alfred(self):
        self._make(_cfg("", {"sajat_eszkoz": ""}))
        self.assertEqual(owner_of("chronos.sajat_eszkoz"), "alfred")

    def test_sleeping_unknown_and_full_agent_refused(self):
        full = next(x.id for x in BY_ID.values() if x.active and len(x.tools) >= 15)
        from tests.helpers import sleeping_agent
        with sleeping_agent():
            a, hub = self._make(_cfg("", {"gcal_list": "alvo", "drive_search": "senki", "drive_read": full}))
        txt = " | ".join(hub.problems)
        self.assertIn("alszik", txt)
        self.assertIn("ismeretlen ügynök", txt)
        self.assertIn("15 eszközt", txt)
        for t in ("gcal_list", "drive_search", "drive_read"):
            self.assertEqual(owner_of(f"chronos.{t}"), "alfred")
        self.assertLessEqual(agent_tool_count(full), 15)

    def test_dashboard_lists_external_tool_under_agent(self):
        a, hub = self._make(_cfg("", {"drive_search": "pepper"}))
        from alfred.dashboard import Dashboard
        d = Dashboard(a).overview({})["agents"]
        runtime = BY_ID["pepper"].runtime or "pepper"
        ag = next(x for x in d if x["name"] == runtime)
        self.assertIn("chronos.drive_search", [t["name"] for t in ag["tools"]])
        alf = next(x for x in d if x["name"] == "alfred")
        self.assertNotIn("chronos.drive_search", [t["name"] for t in alf["tools"]])

    def test_rebuild_clears_old_assignment(self):
        self._make(_cfg("", {"drive_search": "pepper"}))
        self._make(_cfg("", {"sajat_eszkoz": ""}))
        self.assertNotIn("chronos.drive_search", EXTERNAL_OWNER)

    def test_bad_agent_type(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "mcp.toml")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write('[servers.g]\ncommand = ["x"]\nagent = 5\n[tools.abc]\nserver = "g"\ntool = "t"\nagent = ["a"]\n')
        os.chmod(p, 0o600)
        hub = McpHub(p)
        self.assertTrue(any("szerver g" in x for x in hub.problems))
        self.assertTrue(any("eszköz abc" in x for x in hub.problems))


if __name__ == "__main__":
    unittest.main()
