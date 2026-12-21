"""Napi jelentés (rep80): tároló, webes végpont, olvasás mód."""
import json
import tempfile
import unittest
import urllib.error
import urllib.request
from datetime import datetime

from alfred.dailyreport import DailyReports, ReportError
from alfred.web import WebServer
from tests.helpers import make, Clock


def world(t=datetime(2026, 12, 21, 21, 52)):
    clk = Clock(t)
    a, llm, st, _ = make(clock=clk)
    return a, st, clk


class ReportTests(unittest.TestCase):
    def test_ures_vazlat_nem_ir(self):
        a, st, clk = world()
        r = DailyReports(st, clk).today()
        self.assertFalse(r["exists"])
        self.assertEqual(r["seq"], 1)
        self.assertEqual(r["counts"], {"rendeles": 0, "visszaigazolas": 0, "ajanlat": 0, "szallitas": 0})
        self.assertEqual(st.db.execute("SELECT COUNT(*) c FROM daily_reports").fetchone()["c"], 0)

    def test_hangjegyzet_az_elvegzett_munkaba(self):
        a, st, clk = world()
        dr = DailyReports(st, clk)
        r = dr.add_voice("  Leadtam a Rehau-rendelést. ")
        self.assertEqual(r["filed"], {"section": "Elvégzett munka", "t": "21:52"})
        self.assertEqual(r["work"], "Leadtam a Rehau-rendelést.")
        r = dr.add_voice("Visszaigazolás jött.")
        self.assertEqual(r["work"], "Leadtam a Rehau-rendelést.\nVisszaigazolás jött.")
        self.assertEqual(len(r["notes"]), 2)
        with self.assertRaises(ReportError):
            dr.add_voice("   ")

    def test_mentes_ellenorzes(self):
        a, st, clk = world()
        dr = DailyReports(st, clk)
        r = dr.save({"counts": {"rendeles": 3, "ismeretlen": 5}, "delays": {"on": True, "text": "csúszik"}})
        self.assertEqual(r["counts"]["rendeles"], 3)
        self.assertNotIn("ismeretlen", r["counts"])
        self.assertEqual(r["delays"], {"on": True, "text": "csúszik"})
        for bad in ({"counts": {"rendeles": -1}}, {"counts": {"rendeles": "x"}}, {"counts": []},
                    {"work": "x" * 9000}, {"delays": {"text": "y" * 2000}}):
            with self.assertRaises(ReportError):
                dr.save(bad)

    def test_lezaras_helyben_jegyzetbe(self):
        a, st, clk = world()
        dr = DailyReports(st, clk)
        dr.save({"counts": {"rendeles": 2}, "work": "kész", "delays": {"on": False, "text": ""}})
        r = dr.close()
        self.assertEqual(r["status"], "closed")
        note = st.list_notes(1)[0]["text"]
        self.assertIn("Napi jelentés – 2026-12-21", note)
        self.assertIn("Rendelés leadva: 2", note)
        self.assertIn("Késés: nem volt", note)
        with self.assertRaises(ReportError):                 # lezárt jelentés nem írható
            dr.save({"work": "más"})
        with self.assertRaises(ReportError):
            dr.add_voice("új")
        self.assertEqual(dr.reopen()["status"], "draft")
        clk.t = datetime(2026, 12, 22, 8, 0)                  # másnap új jelentés, a sorszám nő
        self.assertEqual(dr.today()["seq"], 2)


class ReportWebTests(unittest.TestCase):
    def setUp(self):
        self.a, self.st, _ = world()
        self.a.home = tempfile.mkdtemp()
        from alfred.settings import Settings
        self.a.settings = Settings(self.st)
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()
        self.url = f"http://127.0.0.1:{self.srv.port}"
        self.tok = self.srv.app.token

    def tearDown(self):
        self.srv.close()

    def req(self, path, data=None):
        h = {"Authorization": "Bearer " + self.tok}
        if data is not None:
            h["Content-Type"] = "application/json"
            data = json.dumps(data).encode()
        r = urllib.request.Request(self.url + path, data=data, headers=h)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def test_flow(self):
        self.assertEqual(self.req("/api/report80")[0], 200)
        code, r = self.req("/api/report80", {"op": "note", "text": "Leadtam a rendelést."})
        self.assertEqual(code, 200)
        self.assertEqual(r["filed"]["section"], "Elvégzett munka")
        self.assertEqual(self.req("/api/report80", {"op": "save", "counts": {"ajanlat": 1}})[1]["counts"]["ajanlat"], 1)
        self.assertEqual(self.req("/api/report80", {"op": "close"})[1]["status"], "closed")
        self.assertEqual(self.req("/api/report80", {"op": "note", "text": "x"})[0], 400)
        self.assertEqual(self.req("/api/report80", {"op": "torol"})[0], 400)

    def test_read_only(self):
        self.a.settings.set("mode.readonly", "1")
        self.assertEqual(self.req("/api/report80", {"op": "note", "text": "x"})[0], 409)
        self.assertEqual(self.req("/api/report80")[0], 200)                  # olvasni lehet


if __name__ == "__main__":
    unittest.main()
