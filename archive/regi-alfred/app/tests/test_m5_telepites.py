"""M5: egy telepítési út, magyar teendőlista (mockolt ágak), telepítés utáni ellenőrzés jelentése."""
import json
import os
import tempfile
import unittest
import urllib.request
from unittest import mock

from alfred import setupflow, postinstall

GB = setupflow.GB


def st(**kw):
    base = {"model": "qwen3:4b", "net": True, "free_bytes": 50 * GB, "need_bytes": setupflow.need_bytes("qwen3:4b"),
            "ollama": True, "ollama_running": True, "model_ok": True, "igpu": True, "portable": False}
    base.update(kw)
    return base


class TodoTest(unittest.TestCase):
    def test_all_ok(self):
        self.assertEqual(setupflow.todo(st()), [])
        self.assertIn("Minden megvan", setupflow.format_todo([]))

    def test_no_net(self):
        t = setupflow.todo(st(net=False))
        self.assertEqual(len(t), 1)
        self.assertIn("Nincs internet", t[0]["title"])
        self.assertFalse(setupflow.blocked(t))

    def test_low_disk(self):
        t = setupflow.todo(st(free_bytes=1 * GB))
        self.assertTrue(setupflow.blocked(t))
        self.assertIn("Kevés a szabad hely", t[0]["title"])
        self.assertIn("1,0 GB", t[0]["title"])
        self.assertTrue(any("Tárhely" in s for s in t[0]["steps"]))

    def test_no_ollama_with_and_without_net(self):
        t = setupflow.todo(st(ollama=False, ollama_running=False, model_ok=False))
        self.assertTrue(setupflow.blocked(t))
        self.assertIn("Nincs Ollama", t[0]["title"])
        self.assertTrue(any("aláírás" in s for s in t[0]["steps"]))
        t2 = setupflow.todo(st(ollama=False, ollama_running=False, model_ok=False, net=False))
        self.assertIn("nincs internet", t2[0]["title"])
        self.assertTrue(any("Standalone" in s for s in t2[0]["steps"]))

    def test_ollama_not_running_and_model_missing(self):
        t = setupflow.todo(st(ollama_running=False, model_ok=False))
        titles = [i["title"] for i in t]
        self.assertTrue(any("nem fut" in x for x in titles))
        self.assertTrue(any("modell még nincs letöltve" in x for x in titles))
        self.assertFalse(setupflow.blocked(t))
        t2 = setupflow.todo(st(model_ok=False, net=False))
        self.assertTrue(setupflow.blocked(t2))

    def test_igpu_hint(self):
        t = setupflow.todo(st(igpu=False))
        self.assertEqual(t[0]["step"], "igpu")

    def test_probe_mocked(self):
        d = tempfile.mkdtemp()
        with mock.patch.object(setupflow, "_http_ok", return_value=False), \
                mock.patch.object(setupflow, "ollama_models", return_value=None), \
                mock.patch.object(setupflow, "find_ollama", return_value=""):
            p = setupflow.probe("qwen3:4b", d, {})
        self.assertEqual((p["net"], p["ollama"], p["ollama_running"], p["model_ok"]), (False, False, False, False))
        self.assertGreater(p["free_bytes"], 0)

    def test_cli_exit_code(self):
        from alfred.__main__ import main
        with mock.patch.object(setupflow, "probe", return_value=st(ollama=False, net=False, ollama_running=False, model_ok=False)), \
                mock.patch("builtins.print"):
            self.assertEqual(main(["--elokeszites"]), 3)
        with mock.patch.object(setupflow, "probe", return_value=st()), mock.patch("builtins.print"):
            self.assertEqual(main(["--elokeszites"]), 0)


class PostInstallTest(unittest.TestCase):
    def test_report_and_api(self):
        from tests.helpers import make
        from alfred.winport import PosixPort
        a, llm, *_ = make()
        d = tempfile.mkdtemp()
        with mock.patch.object(setupflow, "probe", return_value=st()):
            rep = postinstall.run(a, d, port=PosixPort())
        names = [i["name"] for i in rep["items"]]
        self.assertTrue(any(n.startswith("Platform: titokvédelem") for n in names))
        self.assertTrue(any(n.startswith("Modell") for n in names))
        self.assertTrue(any(n.startswith("Hang") for n in names))
        self.assertIn(rep["state"], ("RENDBEN", "FIGYELEM", "HIBA"))
        self.assertEqual(postinstall.load(d)["at"], rep["at"])
        self.assertIn("Telepítés utáni ellenőrzés", postinstall.format_report(rep))
        # API: jelentés olvasása, újrafuttatás, olvasás módban 409
        from alfred.web import WebServer
        with mock.patch.dict(os.environ, {"ALFRED_DATA": d}), mock.patch.object(setupflow, "probe", return_value=st()):
            srv = WebServer(a, "127.0.0.1", 0)
            srv.start_background()
            try:
                def call(path, body=None):
                    req = urllib.request.Request("http://127.0.0.1:%d%s" % (srv.port, path),
                                                 data=None if body is None else json.dumps(body).encode(),
                                                 headers={"Authorization": "Bearer " + srv.app.token, "Content-Type": "application/json"})
                    try:
                        with urllib.request.urlopen(req, timeout=20) as r:
                            return r.status, json.loads(r.read())
                    except urllib.error.HTTPError as e:
                        return e.code, json.loads(e.read() or b"{}")
                self.assertEqual(call("/api/install/report")[1]["report"]["at"], rep["at"])
                c, r = call("/api/install/check", {})
                self.assertEqual(c, 200)
                self.assertTrue(r["report"]["items"])
                a.read_only = lambda: True
                self.assertEqual(call("/api/install/check", {})[0], 409)
            finally:
                srv.close()

    def test_ui_and_menu(self):
        from alfred.uim1 import M1_JS
        from alfred.portable import program_dir
        self.assertIn("/api/install/report", M1_JS)
        self.assertIn("Telepítés utáni ellenőrzés", M1_JS)
        with open(os.path.join(program_dir(), "menu.cmd"), encoding="utf-8") as f:
            self.assertIn("-Mod EgyUt", f.read())
        with open(os.path.join(program_dir(), "alfred-win.ps1"), encoding="utf-8-sig") as f:
            w = f.read()
        self.assertIn("--elokeszites", w)
        self.assertIn("--telepites-ellenorzes", w)


if __name__ == "__main__":
    unittest.main()
