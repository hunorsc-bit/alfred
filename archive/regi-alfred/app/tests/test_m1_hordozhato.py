"""M1.1 – hordozható mód: a hordozhato.flag minden írható útvonalat a meghajtóra visz."""
import os
import tempfile
import unittest
from unittest import mock

from alfred import portable

ORIG_BASE = portable.base_dir


def _touch(path):
    with open(path, "w"):
        pass


def _rd(path, mode="r", **kw):
    with open(path, mode, **kw) as f:
        return f.read()


class PortableTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.prog = os.path.join(self.root, "program")
        os.makedirs(self.prog)
        # Windowson a valódi gyökér C:\Alfred lenne – a teszt soha ne írjon oda: ideiglenes mappára irányítjuk
        p = mock.patch.object(portable, "base_dir", lambda prog: os.path.join(self.root, "Alfred"))
        p.start()
        self.addCleanup(p.stop)

    def test_no_flag_changes_nothing(self):
        env = {"ALFRED_DATA": "x"}
        self.assertIsNone(portable.apply(env, self.prog))
        self.assertEqual(env, {"ALFRED_DATA": "x"})

    def test_flag_moves_every_path_to_drive(self):
        _touch(os.path.join(self.prog, portable.FLAG))
        local = r"C:\Users\x\AppData\Local"
        env = {"LOCALAPPDATA": local, "APPDATA": r"C:\Users\x\AppData\Roaming",
               "ALFRED_DATA": local + r"\Alfred\data", "TEMP": local + r"\Temp"}
        p = portable.apply(env, self.prog)
        base = os.path.join(self.root, "Alfred")
        for k in ("ALFRED_HOME", "ALFRED_DATA", "OLLAMA_MODELS", "ALFRED_OUT", "ALFRED_PROFILE", "TEMP", "TMP"):
            self.assertTrue(env[k].startswith(base), k)
            self.assertFalse(env[k].startswith(local), k)
            self.assertTrue(os.path.isdir(env[k]), k)
        self.assertEqual(env["ALFRED_PORTABLE"], "1")
        self.assertEqual(set(p) & {"ALFRED_HOME", "ALFRED_DATA", "OLLAMA_MODELS"}, {"ALFRED_HOME", "ALFRED_DATA", "OLLAMA_MODELS"})

    def test_windows_drive_paths(self):
        with mock.patch.object(portable, "base_dir", ORIG_BASE):
            p = portable.paths(r"E:\Alfred\program")
        self.assertEqual(p["ALFRED_DATA"], r"E:\Alfred\data")
        self.assertEqual(p["OLLAMA_MODELS"], r"E:\Alfred\modellek")
        self.assertEqual(p["ALFRED_HOME"], r"E:\Alfred\home")
        self.assertTrue(all(v.startswith("E:\\Alfred\\") for v in p.values()))

    def test_runtime_helpers_follow_portable_env(self):
        _touch(os.path.join(self.prog, portable.FLAG))
        env = dict(os.environ)
        with mock.patch.dict(os.environ, env, clear=True):
            portable.apply(None, self.prog)
            from alfred import terminal
            from alfred.scout import Scout
            base = os.path.join(self.root, "Alfred")
            self.assertTrue(terminal.data_dir().startswith(base))
            self.assertTrue(terminal.home_dir().startswith(base))
            self.assertTrue(portable.out_dir().startswith(base))
            self.assertTrue(portable.profile_dir("scout-profil").startswith(base))
            s = Scout.__new__(Scout)
            self.assertTrue(Scout._profile(s).startswith(base))

    def test_program_dir_points_to_repo_root(self):
        self.assertTrue(os.path.isdir(os.path.join(portable.program_dir(), "app", "alfred")))

    def test_ps1_scripts_know_the_flag(self):
        root = portable.program_dir()
        for f in ("alfred-win.ps1", "alfred-tray.ps1"):
            s = _rd(os.path.join(root, f), encoding="utf-8-sig")
            self.assertIn("hordozhato.flag", s)
            self.assertIn("OLLAMA_MODELS", s)
            self.assertNotIn("Join-Path $env:LOCALAPPDATA 'Alfred\\edge-profil')", s.replace("return (Join-Path $env:LOCALAPPDATA 'Alfred\\edge-profil')", ""))


class UnplugTest(unittest.TestCase):
    """M1.3: megszakított írás (a folyamat tranzakció közben hal meg) után az adatbázis épen nyílik."""

    def _child(self, path, code):
        import subprocess
        import sys
        app = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        src = "import os,sys; sys.path.insert(0, %r); from alfred.store import Store; s = Store(%r)\n" % (app, path) + code
        return subprocess.run([sys.executable, "-c", src], env=dict(os.environ, ALFRED_PORTABLE="1"), timeout=60).returncode

    def test_interrupted_write_keeps_db_intact(self):
        from alfred.store import Store
        from datetime import datetime
        path = os.path.join(tempfile.mkdtemp(), "alfred.db")
        self.assertEqual(self._child(path, "from datetime import datetime\nfor i in range(50): s.add_event('kesz%d' % i, datetime(2026,12,18,9,0))\n"), 0)
        rc = self._child(path, (
            "from datetime import datetime\n"
            "s.db.execute('BEGIN')\n"
            "for i in range(2000): s.db.execute(\"INSERT INTO events(kind,title,due,has_time,created) VALUES('event','felbe',?,1,?)\", ('2026-12-18T10:00','2026-12-18T10:00'))\n"
            "os._exit(9)\n"))
        self.assertEqual(rc, 9)
        s = Store(path)
        try:
            self.assertEqual(s.integrity(), "ok")
            self.assertEqual(s.journal_mode(), "wal")
            titles = [r["title"] for r in s.list_events()]
            self.assertEqual(sum(t.startswith("kesz") for t in titles), 50)
            self.assertNotIn("felbe", titles)
            s.add_event("utana", datetime(2026, 12, 18, 11, 0))
        finally:
            s.close()
        self.assertFalse(os.path.exists(path + "-wal") and os.path.getsize(path + "-wal") > 0)

    def test_portable_uses_full_sync(self):
        from alfred.store import Store
        path = os.path.join(tempfile.mkdtemp(), "a.db")
        with mock.patch.dict(os.environ, {"ALFRED_PORTABLE": "1"}):
            s = Store(path)
        self.assertEqual(s.db.execute("PRAGMA synchronous").fetchone()[0], 2)
        s.close()

    def test_portable_launcher(self):
        root = portable.program_dir()
        c = _rd(os.path.join(root, "Alfred-hordozhato.cmd"), encoding="utf-8")
        self.assertIn("-Mod Hordozhato", c)
        self.assertIn("hordozhato.flag", c)
        w = _rd(os.path.join(root, "alfred-win.ps1"), encoding="utf-8-sig")
        self.assertRegex(w, r"ValidateSet\([^)]*'Hordozhato'")
        self.assertIn("ollama\\ollama.exe", w)
        self.assertIn("--user-data-dir=", w)
        if os.path.isfile(os.path.join(root, ".gitignore")):            # a kiadási csomagban nincs
            self.assertIn("hordozhato.flag", _rd(os.path.join(root, ".gitignore"), encoding="utf-8"))
        self.assertIn("Alfred-hordozhato.cmd", _rd(os.path.join(root, "TESZTKARTYA.txt"), encoding="utf-8-sig"))

    def test_tray_has_safe_eject(self):
        s = _rd(os.path.join(portable.program_dir(), "alfred-tray.ps1"), encoding="utf-8-sig")
        self.assertIn("Biztonságos leállítás", s)
        self.assertIn("/api/shell/quit", s)


FAST = {"n": 2 ** 10, "r": 8, "p": 1}


@unittest.skipUnless(__import__("alfred.cryptobox", fromlist=["x"]).available(), "nincs cryptography")
class PasswordKeyTest(unittest.TestCase):
    """M1.4: hordozható módban a titkok és az adatkulcs jelszóval védett – másik gépen csak a jelszóval nyílnak."""

    def setUp(self):
        from alfred.winport import PosixPort
        self.home = tempfile.mkdtemp()
        self.base = PosixPort()

    def port(self):
        from alfred.passport import PasswordPort
        return PasswordPort(self.base, self.home, FAST)

    def test_secret_and_key_open_only_with_password_on_other_machine(self):
        from alfred.passport import PortLocked
        from alfred.settings import Secrets, SettingError
        from alfred.cryptobox import CryptoBox, CryptoError
        p = self.port()
        with self.assertRaises(PortLocked):
            p.set_password("rovid")
        p.set_password("hosszu-jelszo-123")
        Secrets(self.home, p).set("telegram.token", "titkos-ertek")
        box = CryptoBox(self.home, p)
        box.enable()
        enc = box.encrypt("bizalmas", "teszt")
        raw = _rd(os.path.join(self.home, "secrets", "telegram.token.bin"), "rb")
        self.assertNotIn(b"titkos-ertek", raw)
        # „másik gép”: új folyamat, ugyanaz a pendrive-mappa, zárolt port
        q = self.port()
        self.assertTrue(q.locked())
        self.assertIsNone(Secrets(self.home, q).get("telegram.token"))
        with self.assertRaises(SettingError):
            Secrets(self.home, q).set("telegram.token", "x")
        with self.assertRaises(CryptoError):
            CryptoBox(self.home, q).decrypt(enc, "teszt")
        with self.assertRaises(PortLocked):
            q.unlock("rossz-jelszo-999")
        self.assertTrue(q.locked())
        q.unlock("hosszu-jelszo-123")
        self.assertEqual(Secrets(self.home, q).get("telegram.token"), "titkos-ertek")
        self.assertEqual(CryptoBox(self.home, q).decrypt(enc, "teszt"), "bizalmas")
        doc = _rd(os.path.join(self.home, "hordozhato.kulcs"), encoding="utf-8")
        self.assertNotIn("hosszu-jelszo-123", doc)

    def test_delegates_platform_functions(self):
        p = self.port()
        self.assertIn("ac", p.power())
        p.set_password("hosszu-jelszo-123")
        self.assertTrue(all(ok for _, ok in p.selftest()[:1]))

    def test_web_endpoint_and_readonly(self):
        import json
        import urllib.request
        from alfred.web import WebServer
        from tests.helpers import make
        a, *_ = make()
        a.portport = self.port()
        srv = WebServer(a, "127.0.0.1", 0)
        srv.start_background()
        try:
            base = "http://127.0.0.1:%d" % srv.port

            def call(path, body=None):
                req = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(),
                                             headers={"Authorization": "Bearer " + srv.app.token, "Content-Type": "application/json"})
                try:
                    with urllib.request.urlopen(req, timeout=10) as r:
                        return r.status, json.loads(r.read())
                except urllib.error.HTTPError as e:
                    return e.code, json.loads(e.read() or b"{}")
            self.assertEqual(call("/api/security/portable")[1], {"active": True, "has_password": False, "locked": True})
            self.assertEqual(call("/api/security/portable", {"action": "set", "password": "hosszu-jelszo-123", "confirm": "mas"})[0], 400)
            c, st = call("/api/security/portable", {"action": "set", "password": "hosszu-jelszo-123", "confirm": "hosszu-jelszo-123"})
            self.assertEqual((c, st["locked"]), (200, False))
            self.assertFalse(call("/api/security/portable", {"action": "lock"})[1]["locked"] is False)
            self.assertEqual(call("/api/security/portable", {"action": "unlock", "password": "rossz-jelszo-00"})[0], 400)
            self.assertFalse(call("/api/security/portable", {"action": "unlock", "password": "hosszu-jelszo-123"})[1]["locked"])
            a.read_only = lambda: True
            self.assertEqual(call("/api/security/portable", {"action": "lock"})[0], 409)
        finally:
            srv.close()

    def test_ui_has_unlock_dialog(self):
        from alfred.uim1 import M1_JS
        self.assertIn("/api/security/portable", M1_JS)
        self.assertNotIn("innerHTML", M1_JS)
        self.assertNotIn("localStorage", M1_JS)


if __name__ == "__main__":
    unittest.main()
