import json
import os
import tempfile
import unittest
import urllib.request

from alfred import phonelink
from tests.helpers import make

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")


class R:
    def __init__(self, code=0, out=""):
        self.returncode, self.stdout, self.stderr = code, out, ""


def fake_ts(state="Running", serve_status="", serve_out="", serve_code=0):
    calls = []

    def run(cmd, **k):
        calls.append(cmd[1:])
        if cmd[1:3] == ["status", "--json"]:
            return R(0, json.dumps({"BackendState": state}))
        if cmd[1:3] == ["serve", "status"]:
            return R(0, serve_status)
        if cmd[1:3] == ["serve", "--bg"]:
            return R(serve_code, serve_out)
        return R(1, "")
    run.calls = calls
    return run


class Resp:
    def __init__(self, d):
        self.d = d

    def read(self):
        return json.dumps(self.d).encode()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Opener:
    def __init__(self, d=None, err=None):
        self.d, self.err, self.reqs = d, err, []

    def open(self, req, timeout=None):
        self.reqs.append(req)
        if self.err:
            raise self.err
        return Resp(self.d)


class PhoneLinkSteps(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        with open(os.path.join(self.home, "web.token"), "w") as f:
            f.write("tok")
        os.environ["ALFRED_HOME"] = self.home

    def tearDown(self):
        os.environ.pop("ALFRED_HOME", None)

    def test_no_tailscale(self):
        self.assertEqual(phonelink.main([], run=fake_ts(), find=lambda: None), phonelink.NO_TS)

    def test_tailscale_off(self):
        self.assertEqual(phonelink.main([], run=fake_ts("NeedsLogin"), find=lambda: "ts"), phonelink.TS_OFF)

    def test_https_not_enabled_gives_link(self):
        run = fake_ts(serve_out="Serve is not enabled on your tailnet.\nhttps://login.tailscale.com/f/serve?node=abc\n", serve_code=1)
        self.assertEqual(phonelink.main([], run=run, find=lambda: "ts"), phonelink.NO_HTTPS)

    def test_core_not_running(self):
        op = Opener(err=urllib.error.URLError("refused"))
        self.assertEqual(phonelink.main([], run=fake_ts(), find=lambda: "ts", opener=op), phonelink.NO_CORE)

    def test_all_good_new_pin(self):
        run = fake_ts(serve_status="https://legion-go.tail1.ts.net (tailnet only)\n|-- / proxy http://127.0.0.1:8787\n")
        op = Opener({"enabled": True, "url": "https://legion-go.tail1.ts.net", "pin": "123456", "ok": True})
        self.assertEqual(phonelink.main([], run=run, find=lambda: "ts", opener=op), phonelink.OK)
        self.assertNotIn(["serve", "--bg", "8787"], run.calls)        # már futó Serve-hez nem nyúl
        req = op.reqs[0]
        self.assertEqual(req.full_url, "http://127.0.0.1:8787/api/phone/link")
        self.assertEqual(json.loads(req.data), {"new_pin": True})
        self.assertEqual(req.get_header("Authorization"), "Bearer tok")

    def test_serve_is_switched_on_when_missing(self):
        run = fake_ts(serve_status="No serve config\n")
        op = Opener({"enabled": True, "url": "https://g.ts.net", "pin": "000111", "ok": True})
        self.assertEqual(phonelink.main(["--marad-a-pin"], run=run, find=lambda: "ts", opener=op), phonelink.OK)
        self.assertIn(["serve", "--bg", "8787"], run.calls)
        self.assertEqual(json.loads(op.reqs[0].data), {"new_pin": False})

    def test_box(self):
        b = phonelink.box("https://g.ts.net", "123456")
        self.assertIn("PIN: 1 2 3 4 5 6", b)
        self.assertIn("CÍM: https://g.ts.net", b)


class PhoneLinkEndpoint(unittest.TestCase):
    def setUp(self):
        from alfred import web
        self.web = web
        self.a = make([])[0]
        self.a.home = tempfile.mkdtemp()
        self.srv = web.WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()
        self.orig = web._phone_names
        web._phone_names = lambda app, info=None: app.enable_phone(["legion-go", "legion-go.tail1.ts.net"])

    def tearDown(self):
        self.web._phone_names = self.orig
        self.srv.close()

    def post(self, body, headers=None):
        req = urllib.request.Request(f"http://127.0.0.1:{self.srv.port}/api/phone/link", data=json.dumps(body).encode(),
                                     method="POST", headers={"Authorization": "Bearer " + self.srv.app.token,
                                                             "Content-Type": "application/json", **(headers or {})})
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def test_enables_phone_and_rotates_pin(self):
        code, d = self.post({"new_pin": True})
        self.assertEqual(code, 200)
        self.assertTrue(d["enabled"])
        self.assertEqual(d["url"], "https://legion-go.tail1.ts.net")
        self.assertRegex(d["pin"], r"^\d{6}$")
        first = d["pin"]
        self.srv.app.pin_fails = 5                                   # zárolt PIN is feloldódik az új PIN-nel
        pins = {first}
        for _ in range(3):
            pins.add(self.post({"new_pin": True})[1]["pin"])
        self.assertGreater(len(pins), 1)
        self.assertEqual(self.srv.app.pin_fails, 0)
        code, d = self.post({"new_pin": False})
        self.assertEqual(d["pin"], self.srv.app.pin)
        rows = self.a.store.audit_tail(20)
        self.assertTrue(any(r["kind"] == "phone_link" for r in rows))
        self.assertFalse(any(self.srv.app.pin in (r["detail"] or "") for r in rows))   # a PIN nem kerül a naplóba

    def test_not_from_phone(self):
        code, _ = self.post({"new_pin": True}, {"X-Forwarded-For": "100.64.0.5"})    # a Tailscale Serve-en át jön
        self.assertEqual(code, 403)

    def test_needs_token(self):
        req = urllib.request.Request(f"http://127.0.0.1:{self.srv.port}/api/phone/link", data=b"{}", method="POST",
                                     headers={"Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=10)
        self.assertIn(cm.exception.code, (401, 403))

    def test_read_only_refused(self):
        self.a.read_only = lambda: True
        code, _ = self.post({"new_pin": True})
        self.assertEqual(code, 409)


class PhoneLinkWiring(unittest.TestCase):
    def read(self, name, enc="utf-8-sig"):
        with open(os.path.join(ROOT, name), encoding=enc) as f:
            return f.read()

    def test_cmd_menu_tray_installer(self):
        self.assertIn("-Mod TelefonKapcsolat", self.read("telefon.cmd", "ascii"))
        self.assertIn('"P" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod TelefonKapcsolat',
                      self.read("menu.cmd", "ascii"))
        ps = self.read("alfred-win.ps1")
        self.assertRegex(ps, r"ValidateSet\([^)]*'TelefonKapcsolat'")
        blk = ps[ps.index("if ($Mod -eq 'TelefonKapcsolat')"):ps.index("if ($Mod -eq 'Ellenorzes')")]
        self.assertIn("'-m', 'alfred.phonelink'", blk)
        self.assertLess(blk.index("Stop-Transcript"), blk.index("alfred.phonelink"))   # a PIN nem kerül átiratba
        self.assertIn("-notmatch 'PIN:'", blk)
        self.assertIn("'Alfréd – telefon.lnk'", ps)                                      # eltávolításkor törlődik
        tray = self.read("alfred-tray.ps1")
        self.assertIn("DeskLnk 'Alfréd – telefon' $tc", tray)
        self.assertIn("Telefon csatlakoztatása", tray)
        self.assertIn("Alfréd – telefon\"; Filename: \"{app}\\aktualis\\telefon.cmd\"", self.read("installer/alfred.iss"))


if __name__ == "__main__":
    unittest.main()
