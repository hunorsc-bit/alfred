"""5.0 F3: saját eszköz mondatból (Steve + Sentinel + jóváhagyás), láncból eszköz, .alfred csomag, csak olvasó MCP."""
import hashlib
import json
import os
import sys
import tempfile
import unittest
import zipfile

from alfred.coder import Coder
from alfred.llm import FakeLLM
from alfred.router_w50 import w50_rules
from alfred.text import fold
from alfred.tools import ToolError
from tests.helpers import make

GOOD = ("TERV:\n1. összeg\n```python\ndef osszeg(xs):\n    return sum(xs)\n\ndef _teszt():\n    assert osszeg([1, 2]) == 3\n\n"
        "if __name__ == '__main__':\n    _teszt()\n    print('összeg kész', osszeg([2, 3]))\n```")
BAD = "TERV:\n1. rossz\n```python\nimport os\nos.system('dir')\n```"
SECRET = "TERV:\n1. kulcs\n```python\nK = '" + "ghp_" + "B" * 36 + "'\nprint(len(K))\n```"


def pkg(path, manifest, files, tamper=False):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("manifest.json", json.dumps(manifest))
        for n, b in files.items():
            z.writestr(n, b + (b"#x" if tamper else b""))
    return path


class ExtTests(unittest.TestCase):
    def setUp(self):
        self.a, *_ = make(["ok"])
        self.tb = self.a.toolbox
        self.d = tempfile.mkdtemp()
        self.replies = [GOOD]
        self.tb.coder = Coder(self.a.store, self.d, lambda: FakeLLM(list(self.replies)), python=sys.executable)
        self.ex = self.tb.extender
        self.t = self.tb.tools

    def test_make_tool_needs_approval_and_preview_shows_code(self):
        tool = self.t["tool.make"]
        self.assertTrue(tool.confirm)
        args = tool.prepare(tool.validate({"name": "Oszlop Össz", "task": "adja össze a számokat"}))
        self.assertEqual(args["name"], "oszlop-ssz")
        self.assertTrue(args["script"].endswith(".py"))
        pv = tool.preview(**args)
        self.assertIn("Sentinel", pv)
        self.assertIn("osszeg", pv)
        out = tool.fn(**tool.validate(args))
        self.assertIn("Saját eszköz kész", out["text"])
        self.assertEqual(self.ex.resolve("oszlop-ssz")["kind"], "script")
        run = self.t["tool.run"]
        self.assertTrue(run.confirm)
        r = run.fn(name="oszlop-ssz")
        self.assertIn("összeg kész 5", r["text"])

    def test_make_tool_rejects_bad_or_secret_code(self):
        tool = self.t["tool.make"]
        for rep in (BAD, SECRET):
            self.replies = [rep]
            with self.assertRaises(ToolError):
                tool.prepare({"name": "rossz", "task": "csináljon valamit a gépen"})
        self.assertEqual(self.ex.list(), [])

    def test_through_alfred_requires_approval(self):
        rep = self.a.handle("készíts eszközt: osszeado – adja össze a számokat egy listában")
        self.assertEqual(rep.kind, "approval")
        self.assertEqual(self.ex.list(), [])                                 # jóváhagyás nélkül nincs bekötve

    def test_flow_tool(self):
        out = self.t["tool.from_flow"].fn(name="riport", flow="heti-riport")
        self.assertIn("futtasd a saját eszközt: riport", out["text"])
        self.assertEqual(self.ex.resolve("riport"), {"kind": "flow", "name": "riport", "flow": "heti-riport"})
        with self.assertRaises(ToolError):
            self.t["tool.from_flow"].fn(name="x1", flow="nincs-ilyen")
        self.assertIn("riport", self.t["tool.list"].fn()["text"])

    def test_package_roundtrip_and_tamper(self):
        args = self.t["tool.make"].prepare({"name": "osszeg", "task": "adja össze a számokat"})
        self.t["tool.make"].fn(**self.t["tool.make"].validate(args))
        self.tb.office_out = tempfile.mkdtemp()
        out = self.t["pkg.export"].fn(name="osszeg")
        p = os.path.join(self.tb.office_out, "osszeg.alfred")
        self.assertIn(p, out["text"])
        # másik „gép”
        a2, *_ = make(["ok"])
        a2.toolbox.coder = Coder(a2.store, tempfile.mkdtemp(), lambda: None, python=sys.executable)
        imp = a2.toolbox.tools["pkg.import"]
        self.assertTrue(imp.confirm)
        imp.prepare({"path": p})
        self.assertIn("osszeg", imp.preview(path=p))
        r = imp.fn(path=p)
        self.assertIn("Csomag telepítve: osszeg", r["text"])
        self.assertEqual(a2.toolbox.extender.resolve("osszeg")["kind"], "script")
        # módosított csomag
        with zipfile.ZipFile(p) as z:
            man = json.loads(z.read("manifest.json"))
            files = {n: z.read(n) for n in z.namelist() if n != "manifest.json"}
        bad = pkg(os.path.join(tempfile.mkdtemp(), "rossz.alfred"), man, files, tamper=True)
        with self.assertRaises(ToolError):
            imp.prepare({"path": bad})

    def test_package_with_bad_code_or_path(self):
        code = b"import subprocess\nsubprocess.run(['x'])\n"
        man = {"format": 1, "name": "gonosz", "version": "1", "kind": "script", "description": "teszt",
               "files": {"g.py": hashlib.sha256(code).hexdigest()}}
        p = pkg(os.path.join(tempfile.mkdtemp(), "g.alfred"), man, {"g.py": code})
        with self.assertRaises(ToolError):
            self.t["pkg.import"].prepare({"path": p})
        p2 = os.path.join(tempfile.mkdtemp(), "t.alfred")
        with zipfile.ZipFile(p2, "w") as z:
            z.writestr("manifest.json", json.dumps(dict(man, files={"../x.py": "0" * 64})))
            z.writestr("../x.py", b"print(1)")
        with self.assertRaises(ToolError):
            self.t["pkg.import"].prepare({"path": p2})

    def test_flow_package_rules(self):
        self.tb.flows.dir = tempfile.mkdtemp()
        spec = {"name": "napi-lista", "steps": [{"tool": "brief.today", "args": {}}], "trigger": {"type": "manual"}}
        b = json.dumps(spec).encode()
        man = {"format": 1, "name": "napi-lista", "version": "1", "kind": "flow", "description": "napi lista",
               "files": {"napi-lista.json": hashlib.sha256(b).hexdigest()}}
        p = pkg(os.path.join(tempfile.mkdtemp(), "n.alfred"), man, {"napi-lista.json": b})
        r = self.t["pkg.import"].fn(path=p)
        self.assertIn("napi-lista lánc", r["text"])
        self.assertIn("napi-lista", self.tb.flows.all())
        bad_spec = {"name": "torles", "steps": [{"tool": "radio.remove", "args": {"name": "x"}}]}
        b2 = json.dumps(bad_spec).encode()
        man2 = dict(man, name="torles", files={"torles.json": hashlib.sha256(b2).hexdigest()})
        p2 = pkg(os.path.join(tempfile.mkdtemp(), "t.alfred"), man2, {"torles.json": b2})
        with self.assertRaises(ToolError):                                   # pusztító lépés csomagból sem
            self.t["pkg.import"].prepare({"path": p2})


class McpReadOnlyTests(unittest.TestCase):
    def test_non_read_tools_blocked_by_default(self):
        class M:
            specs = {"gcal_list": {"description": "naptár", "risk": "read", "params": {}},
                     "gcal_add": {"description": "új esemény", "risk": "external", "params": {}}}

            def call(self, n, kw):
                return "ok"
        a, *_ = make(["ok"], mcp=M())
        self.assertIsNone(a.toolbox.tools["chronos.gcal_list"].prepare)
        with self.assertRaises(ToolError):
            a.toolbox.tools["chronos.gcal_add"].prepare({})              # a jóváhagyás előtt megáll
        a.store.set_setting("mcp.readonly", "0")
        self.assertEqual(a.toolbox.tools["chronos.gcal_add"].prepare({"x": 1}), {"x": 1})


class RouterF3Tests(unittest.TestCase):
    def r(self, text):
        x = w50_rules(text, fold(text))
        return (x.name, x.args) if x else None

    def test_phrases(self):
        self.assertEqual(self.r("készíts eszközt: osszeg – adja össze a B oszlopot"), ("tool.make", {"name": "osszeg", "task": "adja össze a B oszlopot"}))
        self.assertEqual(self.r("legyen eszköz a heti-riport láncból: riport"), ("tool.from_flow", {"flow": "heti-riport", "name": "riport"}))
        self.assertEqual(self.r("futtasd a saját eszközt: riport"), ("tool.run", {"name": "riport"}))
        self.assertEqual(self.r("saját eszközeim")[0], "tool.list")
        self.assertEqual(self.r("telepítsd a csomagot: C:\\Le\\a.alfred"), ("pkg.import", {"path": "C:\\Le\\a.alfred"}))
        self.assertEqual(self.r("csomagold be: osszeg"), ("pkg.export", {"name": "osszeg"}))
        self.assertIsNone(self.r("exportáld az emlékeket"))


if __name__ == "__main__":
    unittest.main()
