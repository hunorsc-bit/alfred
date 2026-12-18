"""M4 (#58–#61): védett fájlok, folt elkülönített másolatban teljes tesztcsomaggal, jóváhagyás csak a Gépházból,
alkalmazás visszaállítási ponttal, bitre pontos visszavonás."""

import hashlib
import json
import os
import tempfile
import unittest
import urllib.request

from alfred.selfdev import PROTECTED, SelfDev, SelfDevError, check_path, parse_files, risk
from tests.helpers import make

CALC = "def add(a, b):\r\n    return a + b\r\n"          # CRLF: a visszavonásnak bájtra pontosnak kell lennie
TEST = "import unittest\nfrom alfred.calc import add\n\n\nclass T(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n"


def fake_app():
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "alfred"))
    os.makedirs(os.path.join(d, "tests"))
    for rel, body in (("alfred/__init__.py", ""), ("alfred/core.py", "X = 1\n"), ("tests/__init__.py", ""), ("tests/test_calc.py", TEST)):
        with open(os.path.join(d, rel), "w", encoding="utf-8", newline="\n") as f:
            f.write(body)
    with open(os.path.join(d, "alfred/calc.py"), "wb") as f:
        f.write(CALC.encode())
    return d


def tree(d):
    out = {}
    for root, dirs, files in os.walk(d):
        dirs[:] = [x for x in dirs if x != "__pycache__"]
        for n in files:
            p = os.path.join(root, n)
            with open(p, "rb") as f:
                out[os.path.relpath(p, d)] = hashlib.sha256(f.read()).hexdigest()
    return out


GOOD = {"alfred/calc.py": "def add(a, b):\n    return a + b\n\n\ndef mul(a, b):\n    return a * b\n",
        "tests/test_onfejl_mul.py": "import unittest\nfrom alfred.calc import mul\n\n\nclass M(unittest.TestCase):\n"
                                    "    def test_mul(self):\n        self.assertEqual(mul(2, 3), 6)\n"}
BAD = {"alfred/calc.py": "def add(a, b):\n    return a - b\n"}


class Base(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.store, self.clock = make()
        self.app = fake_app()
        self.sd = SelfDev(self.store, tempfile.mkdtemp(), app_dir=self.app, background=False)


class Protected(Base):
    def test_protected_file_rejected(self):
        p = self.sd.propose("a mag egyszerűsítése", {"alfred/core.py": "X = 2\n"})
        self.assertEqual(p["status"], "elutasítva")
        self.assertIn("védett", p["error"])
        with self.assertRaises(SelfDevError):
            self.sd.apply(p["id"], p["patch_sha"])

    def test_list_covers_security_gate_updater_perms_secretscan(self):
        for f in ("alfred/permissions.py", "alfred/updater.py", "alfred/secretscan.py", "alfred/core.py", "alfred/selfdev.py",
                  "alfred/settings.py", "alfred/sentinel.py"):
            self.assertIn(f, PROTECTED)
        real = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for f in PROTECTED:                                   # a lista valódi fájlokra mutat
            self.assertTrue(os.path.exists(os.path.join(real, f)), f)

    def test_existing_test_and_traversal_rejected(self):
        self.assertIn("meglévő teszt", check_path("tests/test_calc.py", self.app))
        self.assertTrue(check_path("../menu.cmd", self.app))
        self.assertTrue(check_path("alfred/../../x.py", self.app))
        self.assertTrue(check_path("_vendor/x.py", self.app))
        self.assertTrue(check_path("C:/Windows/x.py", self.app))
        self.assertEqual(check_path("alfred/calc.py", self.app), "")
        self.assertEqual(check_path("tests/test_uj.py", self.app), "")


class Sandbox(Base):
    def test_green_patch_waits_for_approval_and_live_unchanged(self):
        before = tree(self.app)
        p = self.sd.propose("szorzás hozzáadása", GOOD)
        self.assertEqual(p["status"], "jóváhagyásra vár", p["error"] + p["tests"])
        self.assertIn("OK", p["tests"])
        self.assertIn("+def mul(a, b):", p["diff"])
        self.assertNotIn("-def add(a, b):", p["diff"])                # sorvég-különbség nem változás
        self.assertIn(p["risk"]["level"], ("alacsony", "közepes", "magas"))
        self.assertEqual(tree(self.app), before)                # az éles mappa érintetlen, amíg nincs jóváhagyás
        self.assertFalse(os.path.exists(os.path.join(self.sd._dir(p["id"]), "app")))   # a másolat eltakarítva

    def test_red_patch_no_approval(self):
        p = self.sd.propose("hibás összeadás", BAD)
        self.assertEqual(p["status"], "elutasítva")
        self.assertIn("piros", p["error"])
        self.assertIn("FAILED", p["tests"])
        with self.assertRaises(SelfDevError):
            self.sd.apply(p["id"], p["patch_sha"])

    def test_risk_flags(self):
        r = risk({"alfred/x.py": "import subprocess\nsubprocess.run(['a'])\neval('1')\n"}, {"alfred/x.py": "A = 1\n"})
        self.assertEqual(r["level"], "magas")
        self.assertTrue(any("subprocess" in x for x in r["reasons"]))

    def test_parse_files(self):
        f = parse_files("szöveg\n=== FÁJL: alfred/a.py\n```python\nA = 1\n```\n=== VÉGE\n")
        self.assertEqual(f, {"alfred/a.py": "A = 1\n"})


class ApplyUndo(Base):
    def test_apply_then_undo_bit_exact(self):
        before = tree(self.app)
        p = self.sd.propose("szorzás hozzáadása", GOOD)
        with self.assertRaises(SelfDevError):
            self.sd.apply(p["id"], "rossz")                       # sha nélkül nincs jóváhagyás
        with self.assertRaises(SelfDevError):
            self.sd.apply(p["id"], p["patch_sha"], channel="voice")   # hangból soha
        r = self.sd.apply(p["id"], p["patch_sha"])
        self.assertEqual(sorted(r["applied"]), sorted(GOOD))
        self.assertNotEqual(tree(self.app), before)
        with open(os.path.join(self.app, "alfred/calc.py"), "rb") as f:
            self.assertIn(b"def mul(a, b):\r\n", f.read())             # az eredeti CRLF sorvég megmaradt
        u = self.sd.undo(p["id"])
        self.assertTrue(u["bit_exact"])
        self.assertEqual(tree(self.app), before)                  # bitre egyezik, az új tesztfájl eltűnt
        with open(os.path.join(self.app, "alfred/calc.py"), "rb") as f:
            self.assertEqual(f.read(), CALC.encode())
        self.assertEqual(self.sd.get(p["id"])["status"], "visszavonva")
        kinds = [x["kind"] for x in self.store.audit_tail(20)]
        self.assertIn("selfdev.applied", kinds)
        self.assertIn("selfdev.undone", kinds)

    def test_base_changed_refused(self):
        p = self.sd.propose("szorzás hozzáadása", GOOD)
        with open(os.path.join(self.app, "alfred/calc.py"), "a", encoding="utf-8") as f:
            f.write("# kézi módosítás\n")
        with self.assertRaises(SelfDevError):
            self.sd.apply(p["id"], p["patch_sha"])

    def test_tampered_patch_file_refused(self):
        p = self.sd.propose("szorzás hozzáadása", GOOD)
        path = os.path.join(self.sd._dir(p["id"]), "folt.json")
        d = json.load(open(path, encoding="utf-8"))
        d["alfred/calc.py"] += "import os\n"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(d, f)
        with self.assertRaises(SelfDevError):
            self.sd.apply(p["id"], p["patch_sha"])


class NoVoice(unittest.TestCase):
    def test_no_tool_and_chat_cannot_apply(self):
        a, *_ = make()
        self.assertFalse([t for t in a.toolbox.tools if "selfdev" in t or "onfejl" in t])
        sd = a.toolbox.selfdev
        sd.app_dir = fake_app()
        sd.background = False
        p = sd.propose("szorzás hozzáadása", GOOD)
        for t in ("alkalmazd az önfejlesztési foltot", f"hagyd jóvá a(z) {p['id']}. foltot", "igen"):
            a.handle(t)
        self.assertEqual(sd.get(p["id"])["status"], "jóváhagyásra vár")


class Web(unittest.TestCase):
    def test_api(self):
        from alfred.web import WebServer
        a, *_ = make()
        sd = a.toolbox.selfdev
        sd.app_dir, sd.background = fake_app(), False
        p = sd.propose("szorzás hozzáadása", GOOD)
        srv = WebServer(a, "127.0.0.1", 0)
        srv.start_background()
        try:
            def call(path, body=None):
                req = urllib.request.Request(f"http://127.0.0.1:{srv.port}{path}",
                                             data=None if body is None else json.dumps(body).encode(),
                                             headers={"Authorization": "Bearer " + srv.app.token, "Content-Type": "application/json"})
                try:
                    with urllib.request.urlopen(req, timeout=10) as r:
                        return r.status, json.loads(r.read())
                except urllib.error.HTTPError as e:
                    return e.code, json.loads(e.read())
            st, d = call("/api/selfdev")
            self.assertEqual(st, 200)
            self.assertEqual(d["patches"][0]["status"], "jóváhagyásra vár")
            self.assertEqual(call("/api/selfdev/apply", {"id": p["id"], "sha": p["patch_sha"]})[0], 400)   # megerősítés nélkül
            a.safe_mode = True
            self.assertEqual(call("/api/selfdev/apply", {"id": p["id"], "sha": p["patch_sha"], "confirm": "ALKALMAZ"})[0], 409)
            a.safe_mode = False
            st, d = call("/api/selfdev/apply", {"id": p["id"], "sha": p["patch_sha"], "confirm": "ALKALMAZ"})
            self.assertEqual(st, 200, d)
            st, d = call("/api/selfdev/undo", {"id": p["id"]})
            self.assertTrue(d["bit_exact"])
        finally:
            srv.close()


if __name__ == "__main__":
    unittest.main()
