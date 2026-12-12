"""W4.1: Windows-héj – tálca-API (állapot + értesítések), kilépés mentéssel, háttér mód, csak a gépről."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request

from alfred.shell import ShellQueue, ShellAbsent, ABSENT_AFTER
from alfred.web import WebServer
from tests.helpers import make


class Mono:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


class QueueTests(unittest.TestCase):
    def test_push_needs_live_tray(self):
        m = Mono()
        q = ShellQueue(m)
        with self.assertRaises(ShellAbsent):
            q.push("x")
        self.assertEqual(q.pop(), [])
        q.push("  Emlékeztető:\n  tej  ")
        self.assertEqual(q.pop(), ["Emlékeztető: tej"])
        m.t += ABSENT_AFTER + 1
        with self.assertRaises(ShellAbsent):
            q.push("y")

    def test_queue_bounded(self):
        q = ShellQueue(Mono())
        q.pop()
        for i in range(50):
            q.push(str(i))
        out = q.pop()
        self.assertEqual(len(out), 20)
        self.assertEqual(out[-1], "49")


class ShellWebTests(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, _ = make(["Szia!"])
        self.a.home = tempfile.mkdtemp()
        from alfred.settings import Settings
        from alfred.postbox import Notifier
        self.a.settings = Settings(self.st)
        self.a.settings.set("notify.quiet.enabled", "0")          # a valós óra (csendes órák) ne számítson
        self.a.notifier = Notifier(self.st, self.a.settings)
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()
        self.url = f"http://127.0.0.1:{self.srv.port}"
        self.tok = self.srv.app.token

    def tearDown(self):
        try:
            self.srv.close()
        except Exception:
            pass

    def req(self, path, data=None, headers=None):
        h = {"Authorization": "Bearer " + self.tok}
        h.update(headers or {})
        if data is not None:
            h["Content-Type"] = "application/json"
            data = json.dumps(data).encode()
        r = urllib.request.Request(self.url + path, data=data, headers=h)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_poll_state_and_windows_toast(self):
        self.srv.app.attach_shell()
        code, d = self.req("/api/shell/poll")
        self.assertEqual(code, 200)
        self.assertEqual((d["state"], d["unread"], d["toasts"]), ("kész", 0, []))
        self.a.notifier.notify("important", "chronos", "Emlékeztető: tej")
        self.a.notifier.notify("important", "athena", "Számla esedékes", sensitive=True)
        self.a.notifier.flush()
        code, d = self.req("/api/shell/poll")
        self.assertEqual(d["toasts"], ["Emlékeztető: tej", "Új értesítés az Alfrédban."])     # érzékeny: tartalom nélkül
        self.assertEqual(d["unread"], 2)

    def test_no_tray_means_retry_not_lost(self):
        self.srv.app.attach_shell()                     # a tálca még nem jelentkezett
        self.a.notifier.notify("important", "chronos", "Emlékeztető")
        n = self.a.notifier.flush()
        self.assertEqual(n["failed"], 1)
        self.assertEqual(self.a.notifier.unread_count(), 1)         # a Postaládában megvan

    def test_not_attached_without_background(self):
        self.a.notifier.notify("important", "chronos", "x")
        self.assertNotIn("windows", self.a.notifier.drivers)

    def test_needs_token_and_local(self):
        r = urllib.request.Request(self.url + "/api/shell/poll")
        with self.assertRaises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(r, timeout=5)
        self.assertEqual(e.exception.code, 401)
        self.assertEqual(self.req("/api/shell/poll", headers={"X-Forwarded-For": "100.64.0.2"})[0], 403)   # Tailscale Serve
        self.assertEqual(self.req("/api/shell/quit", {}, headers={"Tailscale-User-Login": "x@y"})[0], 403)

    def test_quit_saves_and_stops(self):
        code, d = self.req("/api/shell/quit", {})
        self.assertEqual(code, 200)
        import time
        for _ in range(50):
            try:
                urllib.request.urlopen(self.url + "/api/state", timeout=0.5)
            except Exception:
                break
            time.sleep(0.1)
        else:
            self.fail("a szerver nem állt le")
        self.assertIn("shell_quit", [x["kind"] for x in self.st.audit_tail(10)])


class BackgroundModeTests(unittest.TestCase):
    def test_hatter_logs_to_file_without_token(self):
        home, data = tempfile.mkdtemp(), tempfile.mkdtemp()
        env = dict(os.environ, ALFRED_HOME=home, ALFRED_DATA=data, PYTHONUTF8="1")
        p = subprocess.Popen([sys.executable, "-m", "alfred", "--hatter", "--gyors", "--port", "0"],
                             cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        import time
        log = os.path.join(data, "alfred-hatter.log")
        try:
            for _ in range(100):
                if os.path.exists(log) and "Háttér mód" in open(log, encoding="utf-8").read():
                    break
                time.sleep(0.1)
        finally:
            p.terminate()
            out, err = p.communicate(timeout=10)
        txt = open(log, encoding="utf-8").read()
        self.assertIn("Háttér mód", txt)
        tok = open(os.path.join(home, "web.token")).read().strip()
        self.assertNotIn(tok, txt)
        self.assertEqual(out, b"")                          # a konzolra semmi (pythonw alatt nincs is)


if __name__ == "__main__":
    unittest.main()


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@unittest.skipUnless(os.path.exists(os.path.join(ROOT, "alfred-tray.ps1")), "a csomag gyökere nincs meg")
class WindowsFilesTests(unittest.TestCase):
    """A Windows-oldali fájlok statikus ellenőrzése (PowerShell itt nem fut)."""
    def read(self, name, enc="utf-8-sig"):
        return open(os.path.join(ROOT, name), encoding=enc).read()

    def test_tray_script_encoding_and_safety(self):
        raw = open(os.path.join(ROOT, "alfred-tray.ps1"), "rb").read()
        self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))                      # PS 5.1: ékezet csak BOM-mal
        t = self.read("alfred-tray.ps1")
        self.assertIn("'http://127.0.0.1:'", t)                               # csak helyben
        self.assertIn("Local\\AlfredTray", t)                                 # egy példány
        self.assertIn("--hatter", t)
        self.assertIn("pythonw.exe", t)
        self.assertIn("GetTempPath", t)                                       # nem fogja az aktualis mappát
        self.assertIn("CTRL+ALT+A", t)
        self.assertNotIn("Write-Host", t)                                     # nincs konzol, nincs kiírt token
        self.assertEqual(t.count("{"), t.count("}"))
        self.assertEqual(t.count("("), t.count(")"))

    def test_vbs_launcher_ascii(self):
        raw = open(os.path.join(ROOT, "inditas-alfred.vbs"), "rb").read()
        raw.decode("ascii")
        self.assertIn(b"alfred-tray.ps1", raw)
        self.assertIn(b", 0, False", raw)                                     # rejtett ablak, nem vár

    def test_menu_and_updater(self):
        m = self.read("menu.cmd", "ascii")
        self.assertIn('"%v%"=="H"', m)
        self.assertIn("FrissitoFrissites", m)
        f = self.read(os.path.join("frissito", "frissites.ps1"))
        self.assertIn("frissito-1.10", f)
        self.assertIn("MappaFolyamatok", f)                                # 1.06: a folyamat kilépését is megvárja
        self.assertIn("A frissítő is frissült", f)                          # 1.05: önfrissítés a csomagból
        self.assertEqual(f.count("AlfredLeallit"), 4)                         # definíció + frissítés + visszaállás + egészség-visszaállás
        self.assertIn("Remove-Item -LiteralPath $jf -Force", f)               # 1.10: a jóváhagyás egyszer használható
        self.assertIn("-gt 900", f)                                          # 15 perc
        self.assertIn("$hash -ne $jovaSha", f)                               # a jóváhagyott hash kell
        self.assertIn("Egeszseg 120", f)
        self.assertIn("elokeszites.json", f)
        self.assertIn("/api/shell/quit", f)
        w = self.read("alfred-win.ps1")
        self.assertIn("'FrissitoFrissites'", w)


class SafeModeAndDiagTests(unittest.TestCase):
    def test_safe_mode_is_read_only(self):
        a, _, st, _ = make()
        a.safe_mode = True
        self.assertTrue(a.read_only())
        a.handle("jegyezd fel: tej")
        self.assertEqual(st.list_notes(10), [])
        from alfred import health
        self.assertIn("Biztonságos mód", [c.name for c in health._w1(a)])

    def test_mask(self):
        from alfred.diag import mask
        t = mask("anna@pelda.hu C:\\Users\\Peter\\x 100.64.1.2 gep.tail1234.ts.net ?t=abcdef "
                 "0123456789abcdef0123456789abcdef")
        for bad in ("anna@", "Peter", "100.64", "tail1234", "abcdef0123"):
            self.assertNotIn(bad, t)

    def test_diag_package_has_no_data_or_secrets(self):
        import zipfile
        a, _, st, _ = make()
        from alfred.settings import Settings
        a.settings = Settings(st)
        st.add_note("TITKOS-JEGYZET-SZÖVEG")
        out = os.path.join(tempfile.mkdtemp(), "d.zip")
        from unittest import mock
        from alfred.diag import make_package
        with mock.patch.dict(os.environ, {"ALFRED_DATA": tempfile.mkdtemp()}):
            make_package(a, out)
        with zipfile.ZipFile(out) as z:
            blob = "".join(z.read(n).decode("utf-8") for n in z.namelist())
            names = z.namelist()
        self.assertNotIn("TITKOS-JEGYZET", blob)
        self.assertFalse([n for n in names if n.endswith(".db")])
        d = json.loads(zipfile.ZipFile(out).read("alfred-diagnosztika.json"))
        self.assertGreaterEqual(d["tablak"]["notes"], 1)                    # csak darabszám
        self.assertIn("ellenorzes", d)


@unittest.skipUnless(os.path.exists(os.path.join(ROOT, "alfred-tray.ps1")), "a csomag gyökere nincs meg")
class DesktopIconTests(unittest.TestCase):
    def test_icons_and_shortcuts(self):
        for ico in ("alfred.ico", "alfred-frissites.ico"):
            raw = open(os.path.join(ROOT, ico), "rb").read()
            self.assertEqual(raw[:4], b"\x00\x00\x01\x00")                     # valódi ICO
            self.assertGreaterEqual(int.from_bytes(raw[4:6], "little"), 4)     # több méret
        t = open(os.path.join(ROOT, "alfred-tray.ps1"), encoding="utf-8-sig").read()
        self.assertIn("'Alfréd frissítése'", t)
        self.assertIn("FrissitoCsere", t)
        self.assertIn("Frissítés (a Letöltések mappából)", t)
        self.assertNotIn("$args", t)                                         # PowerShell foglalt neve
        w = open(os.path.join(ROOT, "alfred-win.ps1"), encoding="utf-8-sig").read()
        self.assertIn("'Alfréd frissítése.lnk'", w)                           # eltávolításkor törli
