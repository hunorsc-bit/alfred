"""win-1.00 (A54): iPhone-Origin, Referrer-Policy, Windows-hibatűrés, Tailscale Serve mód."""
import contextlib
import io
import json
import os
import tempfile
import unittest
import urllib.error
import urllib.parse
import urllib.request

from alfred import __build__, __version__
from alfred.web import WebServer
from tests.helpers import make


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


class Win100Tests(unittest.TestCase):
    def setUp(self):
        self.a, *_ = make(["Szia!"])
        self.a.home = tempfile.mkdtemp()
        self.srv = WebServer(self.a, "127.0.0.1", 0, allowed_hosts=["gep.tail1234.ts.net"], pin="123456")
        self.srv.start_background()
        self.base = f"http://127.0.0.1:{self.srv.port}"
        self.tok = self.srv.app.token

    def tearDown(self):
        self.srv.close()

    def post(self, path, data, headers):
        h = {"Content-Type": "application/json", "Authorization": "Bearer " + self.tok, "Host": "gep.tail1234.ts.net"}
        h.update(headers)
        r = urllib.request.Request(self.base + path, data=json.dumps(data).encode(), headers=h)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, dict(resp.headers)
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers)

    def test_build_label_and_version_format(self):
        self.assertRegex(__build__, r"^win-\d+\.\d{2}$")
        self.assertRegex(__version__, r"^\d+\.\d+$")

    def test_origin_null_accepted_for_ios_safari(self):
        code, _ = self.post("/api/say", {"text": "x"}, {"Origin": "null"})
        self.assertEqual(code, 200)

    def test_foreign_origin_still_rejected(self):
        self.assertEqual(self.post("/api/say", {"text": "x"}, {"Origin": "https://evil.example"})[0], 403)

    def test_https_tailnet_origin_accepted(self):
        self.assertEqual(self.post("/api/say", {"text": "x"}, {"Origin": "https://gep.tail1234.ts.net"})[0], 200)

    def test_referrer_policy_same_origin(self):
        r = urllib.request.Request(self.base + "/", headers={"Authorization": "Bearer " + self.tok, "Host": "gep.tail1234.ts.net"})
        with urllib.request.urlopen(r, timeout=10) as resp:
            hdr = dict(resp.headers)
        self.assertEqual({k.lower(): v for k, v in hdr.items()}.get("referrer-policy"), "same-origin")

    def test_unknown_host_rejected(self):
        self.assertEqual(self.post("/api/say", {"text": "x"}, {"Host": "evil.example"})[0], 421)

    def test_loadavg_shim_exists(self):
        self.assertTrue(hasattr(os, "getloadavg"))
        self.assertEqual(len(os.getloadavg()), 3)

    def test_serve_mode_binds_loopback_and_prints_https_url(self):
        from alfred import phone as ph, web
        info = {"ip": "100.64.1.2", "names": ["gep", "gep.tail1234.ts.net"]}
        old_info, old_srv = ph.tailscale_info, web.WebServer
        seen = {}

        class FakeSrv:
            def __init__(self, alfred, host, port, allowed_hosts=(), pin=None):
                seen.update(host=host, names=list(allowed_hosts), pin=pin)
                self.port, self.app = port, type("A", (), {"token": "t"})()
                self.url = "http://127.0.0.1/?t=t"

            def serve_forever(self):
                raise KeyboardInterrupt

        ph.tailscale_info = lambda *x, **k: (info, "")
        web.WebServer = FakeSrv
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                code = web.run(self.a, port=8787, quick=True, phone=True, serve=True)
        finally:
            ph.tailscale_info, web.WebServer = old_info, old_srv
        self.assertEqual(code, 0)
        self.assertEqual(seen["host"], "127.0.0.1")
        self.assertIn("gep.tail1234.ts.net", seen["names"])
        self.assertIn("https://gep.tail1234.ts.net", buf.getvalue())
        self.assertRegex(seen["pin"], r"^\d{6}$")


if __name__ == "__main__":
    unittest.main()
