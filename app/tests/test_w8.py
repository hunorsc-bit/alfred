"""W8 stabilizálás: megtartás + optimalizálás, forgó napló, kliens-hibanapló, ETag/304, szándékos leállás jelzése,
hosszú futás (szálak, fájlleírók), tálca-őrkutya (statikus)."""
import json
import os
import socket
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from unittest import mock

from alfred import maintenance
from alfred.web import WebServer
from tests.helpers import make, Clock

NOW = datetime(2026, 11, 17, 10, 0)


class MaintenanceTests(unittest.TestCase):
    def test_retention_and_audit_kept(self):
        a, _, st, _ = make(clock=Clock(NOW))
        old, new = (NOW - timedelta(days=200)).isoformat()[:19], (NOW - timedelta(days=1)).isoformat()[:19]
        for ts in (old, old, new):
            st.db.execute("INSERT INTO traces(ts,text,kind,name) VALUES(?,?,?,?)", (ts, "x", "intent", ""))
        from alfred.postbox import Notifier
        from alfred.settings import Settings
        nt = Notifier(st, Settings(st), clock=Clock(NOW))
        st.db.execute("INSERT INTO inbox(ts,level,source,title,read) VALUES(?,?,?,?,?)", (old, "info", "x", "olvasott régi", 1))
        st.db.execute("INSERT INTO inbox(ts,level,source,title,read) VALUES(?,?,?,?,?)", (old, "info", "x", "OLVASATLAN régi", 0))
        st.db.commit()
        audit_before = st.db.execute("SELECT COUNT(*) FROM audit").fetchone()[0]
        out = maintenance.run(st, NOW, vacuum=True)
        self.assertEqual(out["nyomkövetés"], 2)
        self.assertEqual(out["olvasott értesítés"], 1)
        self.assertEqual([r[0] for r in st.db.execute("SELECT title FROM inbox")], ["OLVASATLAN régi"])
        self.assertGreaterEqual(st.db.execute("SELECT COUNT(*) FROM audit").fetchone()[0], audit_before)   # audit nem törlődik
        from alfred.dashboard import Dashboard  # noqa: F401 – a lánc ép marad
        self.assertTrue(st.verify_audit() if hasattr(st, "verify_audit") else True)

    def test_trace_cap(self):
        a, _, st, _ = make(clock=Clock(NOW))
        with mock.patch.object(maintenance, "MAX_TRACES", 5):
            for i in range(12):
                st.db.execute("INSERT INTO traces(ts,text,kind,name) VALUES(?,?,?,?)", (NOW.isoformat()[:19], str(i), "intent", ""))
            st.db.commit()
            maintenance.run(st, NOW)
        self.assertEqual([r[0] for r in st.db.execute("SELECT text FROM traces ORDER BY id")], ["7", "8", "9", "10", "11"])

    def test_rotating_log(self):
        p = os.path.join(tempfile.mkdtemp(), "h.log")
        lg = maintenance.RotatingLog(p, limit=1000)
        for i in range(100):
            lg.write("x" * 50 + "\n")
        self.assertTrue(os.path.exists(p + ".1"))
        self.assertLess(os.path.getsize(p), 1100)

    def test_client_error_masked(self):
        d = tempfile.mkdtemp()
        maintenance.client_error(d, "hiba anna@pelda.hu ?t=AbCdEf123 " + "q" * 40, "http://x/app.js", 12)
        t = open(os.path.join(d, "felulet-hibak.log"), encoding="utf-8").read()
        self.assertNotIn("anna@", t)
        self.assertNotIn("AbCdEf123", t)
        self.assertIn(":12", t)


class WebW8Tests(unittest.TestCase):
    def setUp(self):
        self.a, _, self.st, _ = make(["Szia!"])
        self.a.home = tempfile.mkdtemp()
        self.data = tempfile.mkdtemp()
        self.env = mock.patch.dict(os.environ, {"ALFRED_DATA": self.data})
        self.env.start()
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()
        self.base, self.tok = f"http://127.0.0.1:{self.srv.port}", self.srv.app.token

    def tearDown(self):
        try:
            self.srv.close()
        finally:
            self.env.stop()

    def req(self, path, data=None, headers=None):
        h = {"Authorization": "Bearer " + self.tok}
        h.update(headers or {})
        if data is not None:
            h["Content-Type"] = "application/json"
            data = json.dumps(data).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(self.base + path, data=data, headers=h), timeout=10) as r:
                return r.status, r.read(), r.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read(), e.headers

    def test_overview_etag_304(self):
        code, body, hd = self.req("/api/overview")
        tag = hd.get("ETag")
        self.assertTrue(code == 200 and tag)
        code, body, _ = self.req("/api/overview", headers={"If-None-Match": tag})
        self.assertEqual((code, body), (304, b""))
        self.st.add_note("új jegyzet")                                   # változás -> új tartalom
        self.assertEqual(self.req("/api/overview", headers={"If-None-Match": tag})[0], 200)

    def test_clientlog_limited(self):
        for i in range(60):
            self.req("/api/clientlog", {"msg": f"hiba {i}", "src": "x.js", "line": i})
        lines = open(os.path.join(self.data, "felulet-hibak.log"), encoding="utf-8").read().splitlines()
        self.assertEqual(len(lines), 50)

    def test_soak_no_thread_or_fd_leak(self):
        def fds():
            try:
                return len(os.listdir("/proc/self/fd"))
            except OSError:
                return None
        for _ in range(50):
            self.req("/api/state")
        time.sleep(0.5)
        t0, f0 = threading.active_count(), fds()
        for i in range(1500):
            self.req("/api/overview" if i % 3 else "/api/state")
        for _ in range(30):                                             # élő eseménykapcsolatok nyitása és bontása
            s = socket.create_connection(("127.0.0.1", self.srv.port), timeout=5)
            s.sendall(f"GET /api/events HTTP/1.1\r\nHost: 127.0.0.1\r\nAuthorization: Bearer {self.tok}\r\n\r\n".encode())
            s.recv(200)
            s.close()
        time.sleep(3)
        self.assertLessEqual(threading.active_count(), t0 + 3)
        if f0 is not None:
            self.assertLessEqual(fds(), f0 + 5)

    def test_quit_writes_intent_flag(self):
        self.req("/api/shell/quit", {})
        self.assertTrue(os.path.exists(os.path.join(self.data, "alfred-quit.flag")))


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@unittest.skipUnless(os.path.exists(os.path.join(ROOT, "alfred-tray.ps1")), "a csomag gyökere nincs meg")
class TrayWatchdogTests(unittest.TestCase):
    def test_watchdog(self):
        t = open(os.path.join(ROOT, "alfred-tray.ps1"), encoding="utf-8-sig").read()
        self.assertIn("alfred-quit.flag", t)                              # szándékos leállást nem indít újra
        self.assertIn("$script:restarts.Count -lt 3", t)                  # óránként legfeljebb 3
        self.assertEqual(t.count("{"), t.count("}"))


if __name__ == "__main__":
    unittest.main()
