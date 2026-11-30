"""2.3: irányítópult-végpontok (áttekintés, jelentések), csak olvasó adatréteg, új felület szerkezete."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import datetime

from alfred.core import Alfred
from alfred.dashboard import Dashboard, hu_date, greeting
from alfred.events import EventBus
from alfred.llm import FakeLLM
from alfred.oracle import OracleToolkit
from alfred.registry import Registry
from alfred.store import Store
from alfred.tools import build_toolbox
from alfred.web import WebServer
from alfred.webui import INDEX_HTML
from tests.helpers import Clock, make


def file_alfred(tmp, replies=None):
    clock = Clock()
    store = Store(os.path.join(tmp, "a.db"), clock)
    llm = FakeLLM(replies or ["ok"])
    bus = EventBus(clock=clock)
    reports = os.path.join(tmp, "reports")
    os.makedirs(reports)
    oracle = OracleToolkit(env={}, online=lambda: False, http_post=lambda *a, **k: 1 / 0)
    tb = build_toolbox(store, clock, oracle, llm=llm, bus=bus, reports_dir=reports)
    a = Alfred(store, llm, tb, Registry(os.path.join(tmp, "ag"), tb), b"s" * 32, clock, bus=bus)
    a.home = tmp
    return a, store, clock, reports


class DashboardData(unittest.TestCase):
    def test_overview_buckets_and_counts(self):
        a, llm, st, clock = make(["x"])
        a.handle("emlékeztess ma 15:00-kor, hogy menjek edzésre")
        a.handle("emlékeztess holnap 9-kor, hogy hívjam Pétert")
        a.handle("új feladat: számla befizetése")
        a.handle("új feladat: könyvelő hívása")
        st.add_task("lejárt dolog", due="2026-11-18")
        st.add_task("mai dolog", due="2026-11-20")
        a.handle("feladat 2 kész")
        a.handle("jegyezd meg: teszt jegyzet")
        d = Dashboard(a).overview({})
        by = {}
        for i in d["items"]:
            by.setdefault(i["bucket"], []).append(i["title"])
        self.assertIn("lejárt dolog", by["overdue"])
        self.assertIn("mai dolog", by["today"])
        self.assertTrue(any("edzés" in t for t in by["today"]))
        self.assertTrue(any("Pétert" in t for t in by["upcoming"]))
        self.assertIn("számla befizetése", by["open"])
        self.assertIn("könyvelő hívása", by["done"])
        c = d["counts"]
        self.assertEqual((c["overdue"], c["today"], c["done"], c["notes"]), (1, 2, 1, 1))
        self.assertEqual(c["today_done"], 1)
        self.assertEqual(c["upcoming"], 2)                   # holnapi emlékeztető + dátum nélküli feladat
        self.assertEqual(d["date_label"], "2026. november 20., péntek")
        self.assertEqual(d["greeting"], "Jó napot")
        self.assertEqual(len(d["week"]), 7)
        self.assertEqual([w["today"] for w in d["week"]].count(True), 1)
        self.assertEqual(d["week"][4]["day"], 20)             # péntek
        self.assertTrue(all(w["dow"] for w in d["week"]))

    def test_helpers(self):
        self.assertEqual(hu_date(datetime(2026, 1, 5)), "2026. január 5., hétfő")
        self.assertEqual(greeting(datetime(2026, 1, 1, 8)), "Jó reggelt")
        self.assertEqual(greeting(datetime(2026, 1, 1, 20)), "Jó estét")

    def test_overdue_reminder_and_fired_reminder(self):
        a, llm, st, clock = make(["x"])
        st.add_event("régi emlékeztető", datetime(2026, 11, 19, 9, 0), "reminder")
        e = st.add_event("elsült", datetime(2026, 11, 20, 8, 0), "reminder")
        st.mark_fired(e)
        d = Dashboard(a).overview({})
        b = {i["title"]: i["bucket"] for i in d["items"]}
        self.assertEqual(b["régi emlékeztető"], "overdue")
        self.assertEqual(b["elsült"], "done")
        self.assertEqual(d["counts"]["today_done"], 1)

    def test_agents_listed_with_status_and_prefix(self):
        a, llm, st, clock = make(["x"])
        d = Dashboard(a).overview({"online": False, "banner": {"level": "warn", "temp": 88.0, "ram_free_gb": 3.1}})
        names = {x["name"]: x for x in d["agents"]}
        for n in ("chronos", "rose", "oracle", "banner", "szerkeszto", "jegyzet"):
            self.assertIn(n, names)
        self.assertEqual(names["banner"]["status"], "warn")
        self.assertIn("88", names["banner"]["detail"])
        self.assertEqual(names["oracle"]["status"], "warn")
        self.assertEqual(names["rose"]["prefix"], "Rose, nézz utána: ")
        self.assertTrue(all(x["label"] for x in d["agents"]))

    def test_overview_does_not_write_and_uses_read_only_connection(self):
        tmp = tempfile.mkdtemp()
        try:
            a, st, clock, _ = file_alfred(tmp)
            a.handle("jegyezd meg: valami")
            before = st.audit_tail(50)
            dash = Dashboard(a)
            d = dash.overview({})
            self.assertEqual(d["counts"]["notes"], 1)
            self.assertEqual(st.audit_tail(50), before)
            from alfred.dashboard import _Db
            db = _Db(st)
            with self.assertRaises(Exception):                 # írás a nézeten át nem megy
                db.con.execute("DELETE FROM notes")
            db.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_stale_fallback_when_db_busy(self):
        tmp = tempfile.mkdtemp()
        try:
            a, st, clock, _ = file_alfred(tmp)
            dash = Dashboard(a)
            first = dash.overview({})
            import sqlite3
            orig = dash._build
            dash._build = lambda s: (_ for _ in ()).throw(sqlite3.OperationalError("database is locked"))
            again = dash.overview({})
            self.assertTrue(again["stale"])
            self.assertEqual(again["counts"], first["counts"])
            dash._build = orig
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_reports_listing_and_safe_read(self):
        tmp = tempfile.mkdtemp()
        try:
            a, st, clock, rdir = file_alfred(tmp)
            with open(os.path.join(rdir, "20261120-1000-duna.md"), "w", encoding="utf-8") as f:
                f.write("# A Duna hossza\n\nA Duna 2850 km hosszú.\n")
            with open(os.path.join(rdir, "titok.txt"), "w") as f:
                f.write("nem jelentés")
            with open(os.path.join(tmp, "kulso.md"), "w") as f:
                f.write("kívül")
            dash = Dashboard(a)
            reps = dash.overview({})["reports"]
            self.assertEqual([r["name"] for r in reps], ["20261120-1000-duna.md"])
            self.assertEqual(reps[0]["title"], "A Duna hossza")
            self.assertIn("2850", reps[0]["snippet"])
            self.assertEqual(reps[0]["date"], "2026-11-20 10:00")
            self.assertIn("2850", dash.report_text("20261120-1000-duna.md"))
            for bad in ("../kulso.md", "..%2Fkulso.md", "titok.txt", "20261120-1000-nincs.md", "", "/etc/passwd",
                        "20261120-1000-duna.md/../../kulso.md"):
                self.assertIsNone(dash.report_text(bad), bad)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class DashboardWeb(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.a, self.st, self.clock, self.rdir = file_alfred(self.tmp, ["Szia!"])
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()
        self.base = f"http://127.0.0.1:{self.srv.port}"
        self.tok = self.srv.app.token

    def tearDown(self):
        self.srv.close()
        self.st.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def get(self, path, token=True):
        h = {"Authorization": "Bearer " + self.tok} if token else {}
        try:
            with urllib.request.urlopen(urllib.request.Request(self.base + path, headers=h), timeout=10) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_overview_and_report_need_token(self):
        self.assertEqual(self.get("/api/overview", token=False)[0], 401)
        self.assertEqual(self.get("/api/report?name=20261120-1000-x.md", token=False)[0], 401)
        code, body = self.get("/api/overview")
        self.assertEqual(code, 200)
        d = json.loads(body)
        for k in ("counts", "items", "week", "agents", "notes", "reports", "activity", "state", "date_label"):
            self.assertIn(k, d)
        self.assertEqual(d["state"]["version"], __import__("alfred").__version__)

    def test_report_endpoint(self):
        with open(os.path.join(self.rdir, "20261120-1000-teszt.md"), "w", encoding="utf-8") as f:
            f.write("# Teszt\n\nszöveg")
        code, body = self.get("/api/report?name=20261120-1000-teszt.md")
        self.assertEqual(code, 200)
        self.assertIn("szöveg", json.loads(body)["text"])
        self.assertEqual(self.get("/api/report?name=../a.db")[0], 404)
        self.assertEqual(self.get("/api/report")[0], 404)

    def test_overview_works_while_alfred_is_busy(self):
        started, release = threading.Event(), threading.Event()
        orig = self.a.llm.chat

        def slow(*a, **k):
            started.set()
            release.wait(5)
            return orig(*a, **k)
        self.a.llm.chat = slow
        req = urllib.request.Request(self.base + "/api/say", data=json.dumps({"text": "beszélgessünk"}).encode(),
                                     headers={"Authorization": "Bearer " + self.tok, "Content-Type": "application/json"})
        t = threading.Thread(target=lambda: urllib.request.urlopen(req, timeout=10).close())
        t.start()
        self.assertTrue(started.wait(5))
        code, body = self.get("/api/overview")                  # nem blokkol a generálás alatt
        self.assertEqual(code, 200)
        self.assertTrue(json.loads(body)["state"]["busy"])
        release.set()
        t.join(5)

    def test_note_flow_matches_ui_commands(self):
        """Azok a mondatok, amiket a gombok küldenek, tényleg működnek (törlés jóváhagyással)."""
        self.a.handle("jegyezd meg: első")
        self.a.handle("új feladat: számla")
        nid = self.st.list_notes()[0]["id"]
        tid = self.st.list_tasks()[0]["id"]
        r = self.a.handle(f"töröld a {nid}. jegyzetet")
        self.assertEqual(r.kind, "approval")
        self.assertEqual(len(self.st.list_notes()), 1)
        self.a.handle("igen")
        self.assertEqual(self.st.list_notes(), [])
        r = self.a.handle(f"feladat {tid} kész")
        self.assertEqual(self.st.get_task(tid)["status"], "done")


class UiStructure(unittest.TestCase):
    def test_no_innerhtml_and_views_present(self):
        self.assertNotIn("innerHTML", INDEX_HTML)
        self.assertNotIn("insertAdjacentHTML", INDEX_HTML)
        self.assertNotIn("document.write", INDEX_HTML)
        for v in ("home", "chat", "tasks", "notes", "reports", "agents"):
            self.assertIn(f'id="v-{v}"', INDEX_HTML)
        self.assertIn("STOP", INDEX_HTML)
        self.assertIn("/api/overview", INDEX_HTML)
        self.assertIn("max-width:820px", INDEX_HTML)             # telefonos elrendezés

    def test_no_external_resources(self):
        self.assertNotRegex(INDEX_HTML, r"(src|href)=[\"']https?://")
        self.assertNotRegex(INDEX_HTML, r"url\(\s*[\"']?https?://")

    @unittest.skipUnless(shutil.which("node"), "nincs node")
    def test_js_syntax(self):
        js = re.search(r"<script>(.*)</script>", INDEX_HTML, re.S).group(1)
        p = os.path.join(tempfile.mkdtemp(), "ui.js")
        with open(p, "w", encoding="utf-8") as f:
            f.write(js)
        r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
