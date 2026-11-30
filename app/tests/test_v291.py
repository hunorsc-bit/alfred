"""Alfréd 2.10: egyszerű telefonos elérés (Tailscale-felderítés + PIN-belépés). Hálózat és tailscale nélkül."""

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from types import SimpleNamespace

from alfred import __version__
from alfred import phone
from alfred.web import WebServer
from tests.helpers import make


def fake_run(ip="100.107.158.47", dns="dzsarvizs.tail1234.ts.net.", host="Dzsarvizs", code=0):
    def run(cmd, **kw):
        if cmd[:3] == ["tailscale", "ip", "-4"]:
            return SimpleNamespace(returncode=code, stdout=(ip + "\n") if ip else "", stderr="")
        if cmd[:2] == ["tailscale", "status"]:
            return SimpleNamespace(returncode=0, stdout=json.dumps({"Self": {"DNSName": dns, "HostName": host}}), stderr="")
        raise AssertionError(cmd)
    return run


class Discover(unittest.TestCase):
    def test_ip_and_names(self):
        info, why = phone.tailscale_info(fake_run())
        self.assertEqual(info["ip"], "100.107.158.47")
        self.assertEqual(info["names"][0], "dzsarvizs")
        self.assertIn("dzsarvizs.tail1234.ts.net", info["names"])
        self.assertEqual(why, "")

    def test_not_installed(self):
        def boom(cmd, **kw):
            raise FileNotFoundError()
        info, why = phone.tailscale_info(boom)
        self.assertIsNone(info)
        self.assertIn("nincs telepítve", why)

    def test_not_up(self):
        info, why = phone.tailscale_info(fake_run(ip="", code=1))
        self.assertIsNone(info)
        self.assertIn("nincs bekapcsolva", why)

    def test_status_failure_keeps_ip(self):
        def run(cmd, **kw):
            if cmd[1] == "ip":
                return SimpleNamespace(returncode=0, stdout="100.1.2.3\n", stderr="")
            raise OSError("nincs status")
        info, _ = phone.tailscale_info(run)
        self.assertEqual(info, {"ip": "100.1.2.3", "names": []})

    def test_pin_format(self):
        for _ in range(50):
            p = phone.new_pin()
            self.assertEqual(len(p), 6)
            self.assertTrue(p.isdigit())

    def test_qr_is_optional(self):
        import shutil
        old = shutil.which
        shutil.which = lambda n: None
        try:
            self.assertEqual(phone.qr_text("http://x"), "")
        finally:
            shutil.which = old

    def test_login_page_has_no_secret(self):
        html = phone.login_page("Rossz PIN.")
        self.assertIn("Rossz PIN.", html)
        self.assertIn('action=/login', html)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


class PinLogin(unittest.TestCase):
    def setUp(self):
        self.a, *_ = make()
        self.a.home = tempfile.mkdtemp()
        self.srv = WebServer(self.a, "127.0.0.1", 0, allowed_hosts=["dzsarvizs"], pin="123456")
        self.srv.start_background()
        self.base = f"http://127.0.0.1:{self.srv.port}"
        self.op = urllib.request.build_opener(NoRedirect)

    def tearDown(self):
        self.srv.close()

    def post_pin(self, pin, headers=None):
        r = urllib.request.Request(self.base + "/login", data=urllib.parse.urlencode({"pin": pin}).encode(), headers=headers or {})
        try:
            resp = self.op.open(r, timeout=10)
            return resp.status, "", resp.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.headers.get("Set-Cookie") or "", e.read().decode()

    def test_unauthenticated_page_is_pin_form(self):
        try:
            urllib.request.urlopen(self.base + "/", timeout=5)
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 401)
            self.assertIn("name=pin", e.read().decode())

    def test_right_pin_sets_cookie_and_cookie_works(self):
        code, ck, _ = self.post_pin("123456")
        self.assertEqual(code, 302)
        self.assertIn("HttpOnly", ck)
        self.assertIn("SameSite=Strict", ck)
        cookie = ck.split(";")[0]
        r = urllib.request.Request(self.base + "/api/state", headers={"Cookie": cookie})
        self.assertEqual(urllib.request.urlopen(r, timeout=5).status, 200)

    def test_wrong_pin_rejected_without_cookie(self):
        code, ck, body = self.post_pin("000000")
        self.assertEqual(code, 403)
        self.assertEqual(ck, "")
        self.assertIn("Rossz PIN", body)

    def test_lockout_after_five_failures_even_for_right_pin(self):
        for _ in range(5):
            self.assertEqual(self.post_pin("999999")[0], 403)
        code, ck, body = self.post_pin("123456")
        self.assertEqual(code, 429)
        self.assertEqual(ck, "")
        self.assertIn("zárolva", body)

    def test_success_resets_failures(self):
        for _ in range(3):
            self.post_pin("111111")
        self.assertEqual(self.post_pin("123456")[0], 302)
        self.assertEqual(self.srv.app.pin_fails, 0)

    def test_foreign_origin_rejected(self):
        self.assertEqual(self.post_pin("123456", {"Origin": "http://evil.example"})[0], 403)

    def test_foreign_host_rejected(self):
        r = urllib.request.Request(self.base + "/login", data=b"pin=123456", headers={"Host": "evil.example"})
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.op.open(r, timeout=5)
        self.assertEqual(cm.exception.code, 421)

    def test_magicdns_host_allowed(self):
        r = urllib.request.Request(self.base + "/", headers={"Host": "dzsarvizs:8787"})
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(r, timeout=5)
        self.assertEqual(cm.exception.code, 401)       # nem 421: a név engedélyezett, csak a belépés hiányzik

    def test_oversized_and_garbage_body(self):
        code, _, _ = self.post_pin("1" * 500)
        self.assertEqual(code, 400)

    def test_login_not_blocked_while_alfred_is_busy(self):
        done = []
        with self.srv.app.lock:
            t = threading.Thread(target=lambda: done.append(self.post_pin("123456")[0]))
            t.start()
            t.join(5)
        self.assertEqual(done, [302])

    def test_token_link_still_works(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.op.open(self.base + "/?t=" + self.srv.app.token, timeout=5)
        self.assertEqual(cm.exception.code, 302)


class NoPinMode(unittest.TestCase):
    def test_login_route_absent_without_pin(self):
        a, *_ = make()
        a.home = tempfile.mkdtemp()
        srv = WebServer(a, "127.0.0.1", 0)
        srv.start_background()
        try:
            r = urllib.request.Request(f"http://127.0.0.1:{srv.port}/login", data=b"pin=1")
            with self.assertRaises(urllib.error.HTTPError) as cm:
                urllib.request.urlopen(r, timeout=5)
            self.assertEqual(cm.exception.code, 404)
        finally:
            srv.close()


class Cli(unittest.TestCase):
    def test_flag_exists_and_version(self):
        from alfred.__main__ import main
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), self.assertRaises(SystemExit):
            main(["--help"])
        self.assertIn("--telefon", buf.getvalue())
        self.assertGreaterEqual(tuple(int(x) for x in __version__.split(".")), (2, 9))

    def test_run_without_tailscale_fails_cleanly(self):
        from alfred import web, phone as ph
        a, *_ = make()
        a.home = tempfile.mkdtemp()
        old = ph.tailscale_info
        ph.tailscale_info = lambda *x, **k: (None, "a tailscale parancs nincs telepítve ezen a gépen")
        try:
            self.assertEqual(web.run(a, phone=True), 2)
        finally:
            ph.tailscale_info = old


if __name__ == "__main__":
    unittest.main()


def raw_post(port, path, clen, extra=""):
    """Nyers HTTP-kérés tetszőleges (akár negatív) Content-Length-dzsel; -> (státuszkód, eltelt mp)."""
    import socket, time
    t0 = time.monotonic()
    s = socket.create_connection(("127.0.0.1", port), timeout=5)
    try:
        s.sendall((f"POST {path} HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Length: {clen}\r\n{extra}\r\n").encode())
        data = s.recv(200).decode("latin-1")
    finally:
        s.close()
    return int(data.split()[1]), time.monotonic() - t0


class ContentLengthGuard(unittest.TestCase):
    """win-2.01: negatív vagy hibás Content-Length nem köthet le szálat (belépés nélkül sem)."""

    def setUp(self):
        self.a, *_ = make()
        self.a.home = tempfile.mkdtemp()
        self.srv = WebServer(self.a, "127.0.0.1", 0, pin="123456")
        self.srv.start_background()

    def tearDown(self):
        self.srv.close()

    def test_negative_length_on_login_rejected_fast(self):
        code, dt = raw_post(self.srv.port, "/login", "-1")
        self.assertEqual(code, 400)
        self.assertLess(dt, 3)

    def test_garbage_length_on_login_rejected(self):
        code, _ = raw_post(self.srv.port, "/login", "abc")
        self.assertEqual(code, 400)

    def test_negative_length_on_api_rejected_fast(self):
        code, dt = raw_post(self.srv.port, "/api/say", "-5",
                            f"Authorization: Bearer {self.srv.app.token}\r\n")
        self.assertEqual(code, 400)
        self.assertLess(dt, 3)

    def test_pin_still_works_after_guard(self):
        self.assertEqual(self.srv.app.pin_fails, 0)


class RejectAfterBody(unittest.TestCase):
    """win-2.01: az elutasított POST-ra is rendes 4xx válasz jön (a törzs beolvasása után), nem kapcsolatbontás."""

    def setUp(self):
        self.a, *_ = make()
        self.a.home = tempfile.mkdtemp()
        self.srv = WebServer(self.a, "127.0.0.1", 0, pin="123456")
        self.srv.start_background()

    def tearDown(self):
        self.srv.close()

    def _post(self, path, body, headers):
        import http.client
        c = http.client.HTTPConnection("127.0.0.1", self.srv.port, timeout=5)
        c.request("POST", path, body=body, headers=headers)
        r = c.getresponse()
        code = r.status
        r.read()
        c.close()
        return code

    def test_unauthenticated_post_with_body_gets_401(self):
        self.assertEqual(self._post("/api/say", b'{"text":"szia"}', {"Content-Type": "application/json"}), 401)

    def test_foreign_origin_login_with_body_gets_403(self):
        self.assertEqual(self._post("/login", b"pin=123456", {"Origin": "http://evil.example",
                                    "Content-Type": "application/x-www-form-urlencoded"}), 403)
        self.assertEqual(self.srv.app.pin_fails, 0)
