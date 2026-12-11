"""Webes felület: belépés, Host/Origin védelem, chat-folyam, jóváhagyás, STOP, események."""
import os
import json
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request

from alfred.web import WebServer
from tests.helpers import make


NT_SKIP = unittest.skipIf(os.name == "nt", "POSIX-jogosultság/symlink: Windowson nem értelmezhető (win-1.01)")


class WebTests(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, self.clock = make(["Szia, itt vagyok!"])
        self.a.home = tempfile.mkdtemp()
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()
        self.base = f"http://127.0.0.1:{self.srv.port}"
        self.tok = self.srv.app.token

    def tearDown(self):
        self.srv.close()

    def req(self, path, data=None, token=True, headers=None):
        h = dict(headers or {})
        if token:
            h["Authorization"] = "Bearer " + self.tok
        if data is not None:
            h["Content-Type"] = "application/json"
            data = json.dumps(data).encode()
        r = urllib.request.Request(self.base + path, data=data, headers=h)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def say(self, text, **kw):
        code, body = self.req("/api/say", {"text": text}, **kw)
        return code, [json.loads(l) for l in body.splitlines() if l.strip().startswith("{")] if code == 200 else body

    def test_page_needs_login_api_needs_token(self):
        self.assertEqual(self.req("/", token=False)[0], 401)
        self.assertEqual(self.req("/api/state", token=False)[0], 401)
        self.assertEqual(self.req("/api/say", {"text": "x"}, token=False)[0], 401)
        self.assertEqual(self.req("/api/stop", {}, token=False)[0], 401)
        code, html = self.req("/")
        self.assertEqual(code, 200)
        self.assertIn("Alfréd", html)

    def test_token_login_sets_httponly_cookie(self):
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        op = urllib.request.build_opener(NoRedirect)
        with self.assertRaises(urllib.error.HTTPError) as cm:
            op.open(self.base + "/?t=" + self.tok)
        self.assertEqual(cm.exception.code, 302)
        ck = cm.exception.headers["Set-Cookie"]
        self.assertIn("HttpOnly", ck)
        self.assertIn("SameSite=Strict", ck)
        # rossz token
        with self.assertRaises(urllib.error.HTTPError) as cm2:
            op.open(self.base + "/?t=rossz")
        self.assertEqual(cm2.exception.code, 403)
        # a süti belép
        code, _ = self.req("/api/state", token=False, headers={"Cookie": "alfred_t=" + self.tok})
        self.assertEqual(code, 200)

    def test_foreign_host_and_origin_rejected(self):
        self.assertEqual(self.req("/api/state", headers={"Host": "evil.example"})[0], 421)
        self.assertEqual(self.req("/api/say", {"text": "x"}, headers={"Origin": "http://evil.example"})[0], 403)
        self.assertEqual(self.req("/api/say", {"text": "x"}, headers={"Origin": f"http://127.0.0.1:{self.srv.port}"})[0], 200)

    def test_chat_streams_tokens_then_reply(self):
        code, msgs = self.say("mesélj valamit")
        self.assertEqual(code, 200)
        self.assertEqual(msgs[0]["t"], "token")
        self.assertEqual(msgs[-1]["t"], "reply")
        self.assertEqual(msgs[-1]["text"], "Szia, itt vagyok!")

    def test_approval_via_ui_buttons_text(self):
        self.a.handle("emlékeztess holnap 9-kor, hogy hívjam Pétert")
        eid = self.st.list_events(kind="reminder")[0]["id"]
        code, msgs = self.say(f"töröld az {eid}. emlékeztetőt")
        self.assertEqual(msgs[-1]["kind"], "approval")
        self.assertEqual(len(self.st.list_events(kind="reminder")), 1)       # még nincs törölve
        code, msgs = self.say("igen")
        self.assertIn("Kész", msgs[-1]["text"])
        self.assertEqual(self.st.list_events(kind="reminder"), [])

    def test_busy_returns_409_and_stop_works_without_lock(self):
        started, release = threading.Event(), threading.Event()
        orig = self.llm.chat

        def slow(*a, **k):
            started.set()
            release.wait(5)
            return orig(*a, **k)
        self.llm.chat = slow
        out = {}
        t = threading.Thread(target=lambda: out.update(r=self.say("beszélgessünk")))
        t.start()
        self.assertTrue(started.wait(5))
        self.assertEqual(self.req("/api/say", {"text": "második"})[0], 409)
        code, body = self.req("/api/stop", {})
        self.assertEqual(code, 200)
        self.assertIn("Vészleállítás", body)
        self.assertTrue(self.llm.stop_event.is_set())
        release.set()
        t.join(5)

    def test_events_stream_delivers_bus_events(self):
        got = []
        r = urllib.request.Request(self.base + "/api/events", headers={"Authorization": "Bearer " + self.tok})
        resp = urllib.request.urlopen(r, timeout=10)

        def reader():
            for raw in resp:
                if raw.startswith(b"data:"):
                    got.append(json.loads(raw[5:]))
                    return
        th = threading.Thread(target=reader, daemon=True)
        th.start()
        time.sleep(0.3)
        self.a.bus.publish("banner.emergency_stop", reason="teszt")
        th.join(5)
        resp.close()
        self.assertEqual(got[0]["topic"], "banner.emergency_stop")

    def test_state_and_reminder_push(self):
        code, body = self.req("/api/state")
        s = json.loads(body)
        self.assertEqual(code, 200)
        self.assertIn("version", s)
        self.a.handle("10 percre időzítő")
        from datetime import datetime
        q = self.srv.app.add_client()            # előbb feliratkozás: a háttérszál is elsütheti az emlékeztetőt
        self.clock.t = datetime(2026, 11, 20, 10, 11)
        self.srv.app.tick(False)
        # 6.3 / 0.2: a háttérszál közben más eseményt is küldhet (állapot, szívverés) – az emlékeztetőt keressük,
        # nem azt várjuk, hogy az első legyen; terhelt gépen (teljes csomag) a 2 mp kevés volt.
        import queue as _q, time as _t
        topics, end = [], _t.monotonic() + 10
        while _t.monotonic() < end:
            try:
                ev = q.get(timeout=max(0.05, end - _t.monotonic()))
            except _q.Empty:
                break
            topics.append(ev.get("topic"))
            if ev.get("topic") == "reminder.fired":
                break
        self.assertIn("reminder.fired", topics)

    def test_end_shuts_down(self):
        code, msgs = self.say("end")
        self.assertEqual(msgs[-1]["kind"], "exit")
        self.assertTrue(self.a.closed)

    def test_bad_body_and_empty(self):
        self.assertEqual(self.req("/api/say", {"text": "  "})[0], 400)
        r = urllib.request.Request(self.base + "/api/say", data=b"nem json",
                                   headers={"Authorization": "Bearer " + self.tok})
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(r, timeout=5)
        self.assertEqual(cm.exception.code, 400)

    def test_extra_host_from_env(self):
        import os
        os.environ["ALFRED_WEB_HOSTS"] = "dzsarvizs.tail1234.ts.net"
        try:
            srv = WebServer(self.a, "127.0.0.1", 0)
        finally:
            del os.environ["ALFRED_WEB_HOSTS"]
        self.assertIn("dzsarvizs.tail1234.ts.net", srv.app.allowed_hosts)
        srv.httpd.server_close()

    def test_ui_has_no_innerhtml_with_data(self):
        from alfred.webui import INDEX_HTML
        self.assertNotIn("innerHTML", INDEX_HTML)

    @NT_SKIP

    def test_token_file_private(self):
        import os, stat
        p = os.path.join(self.a.home, "web.token")
        self.assertEqual(stat.S_IMODE(os.stat(p).st_mode), 0o600)


if __name__ == "__main__":
    unittest.main()
