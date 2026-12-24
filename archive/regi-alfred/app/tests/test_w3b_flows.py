"""W3B.8/W3B.12: workflow-motor (lánc, jóváhagyási megálló, folytatás, napló, napi indító) + heti riport; W3B.9 jegyzőkönyv."""
import json
import os
import tempfile
import unittest
import zipfile
from datetime import datetime

from alfred.flows import FlowError, validate_minutes, rule_minutes
from tests.helpers import make, Clock
from tests.test_w3b_finance import INVOICE


class FlowTests(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, self.clock = make()
        self.fl = self.a.toolbox.flows
        self.fl.dir = tempfile.mkdtemp()
        self.inv = tempfile.mkdtemp()
        self.fl.invoice_dir = self.inv

    def write_flow(self, spec, fname="f.json"):
        json.dump(spec, open(os.path.join(self.fl.dir, fname), "w", encoding="utf-8"))

    def test_builtins_listed(self):
        t = self.a.handle("láncok").text
        self.assertIn("heti-riport", t)
        self.assertIn("szamla-feldolgozas", t)
        self.assertIn("jóváhagyási ponttal", t)          # a számla-feldolgozás pénzügyi lépése jóváhagyást kér

    def test_weekly_report_flow_runs_without_approval(self):
        tid = self.st.add_task("árajánlat Kovácsnak")
        self.st.set_task(tid, "done")
        r = self.a.handle("futtasd a heti-riport láncot")
        self.assertNotEqual(r.kind, "approval")
        self.assertIn("Lánc kész", r.text)
        x = [p for p in os.listdir(self.a.toolbox.office_out.root) if p.endswith(".xlsx")]
        self.assertTrue(x)
        with zipfile.ZipFile(os.path.join(self.a.toolbox.office_out.root, x[0])) as z:
            self.assertIn("árajánlat Kovácsnak", "".join(z.read(n).decode("utf-8") for n in z.namelist() if n.endswith(".xml")))
        from alfred.office import find_pdf_engine
        if find_pdf_engine()[0]:                                            # a lánc PDF-et is kér (W3B.8)
            self.assertTrue([p for p in os.listdir(self.a.toolbox.office_out.root) if p.endswith(".pdf")])
        runs = self.fl.runs()
        self.assertEqual(runs[0]["status"], "kész")
        acts = [r["kind"] for r in self.st.audit_tail(50)]
        self.assertIn("flow_start", acts)
        self.assertIn("flow_end", acts)

    def test_invoice_flow_pauses_per_file_and_resumes(self):
        for n in ("a.txt", "b.txt"):
            open(os.path.join(self.inv, n), "w", encoding="utf-8").write(INVOICE.replace("NY-2026-450", "NY-2026-45" + n[0]))
        r = self.a.handle("futtasd a szamla-feldolgozas láncot")
        self.assertEqual(r.kind, "approval")
        self.assertIn("1/2. lépés", r.text)
        self.assertEqual(self.st.db.execute("SELECT COUNT(*) FROM invoices").fetchone()[0], 0)   # jóváhagyás előtt semmi
        r = self.a.handle("igen")
        self.assertEqual(r.kind, "approval")
        self.assertIn("2/2. lépés", r.text)
        r = self.a.handle("igen")
        self.assertIn("Lánc kész", r.text)
        self.assertEqual(self.fl.runs()[0]["status"], "kész")
        self.assertEqual(self.st.db.execute("SELECT COUNT(*) FROM invoices").fetchone()[0], 2)

    def test_denial_stops_the_flow(self):
        open(os.path.join(self.inv, "a.txt"), "w", encoding="utf-8").write(INVOICE)
        open(os.path.join(self.inv, "b.txt"), "w", encoding="utf-8").write(INVOICE)
        self.a.handle("futtasd a szamla-feldolgozas láncot")
        r = self.a.handle("nem")
        self.assertIn("nem csináltam", r.text)
        self.assertEqual(self.fl.runs()[0]["status"], "leállítva")
        self.assertEqual(self.st.db.execute("SELECT COUNT(*) FROM invoices").fetchone()[0], 0)

    def test_empty_folder(self):
        self.assertIn("nincs mit", self.a.handle("futtasd a szamla-feldolgozas láncot").text)

    def test_user_flow_validation(self):
        with self.assertRaises(FlowError):
            self.fl.validate({"name": "x1", "steps": [{"tool": "nincs.ilyen", "args": {}}]})
        with self.assertRaises(FlowError):          # pusztító eszköz láncban tilos
            self.fl.validate({"name": "x2", "steps": [{"tool": "note.delete", "args": {"id": 1}}]})
        with self.assertRaises(FlowError):          # jóváhagyásos lépés nem indulhat napi indítóval
            self.fl.validate({"name": "x3", "trigger": {"type": "daily", "at": "08:00"},
                              "steps": [{"tool": "invoice.register", "args": {"path": "a"}}]})
        with self.assertRaises(FlowError):
            self.fl.validate({"name": "x4", "steps": [{"tool": "time.now"}] * 21})
        self.write_flow({"name": "rossz", "steps": []}, "rossz.json")
        self.assertIn("✗", self.a.handle("láncok").text)

    def test_user_daily_flow_due_once_a_day(self):
        self.write_flow({"name": "reggeli-jegyzet", "title": "Napi jegyzet", "trigger": {"type": "daily", "at": "09:00"},
                         "steps": [{"tool": "note.add", "args": {"text": "napi ellenőrzés"}}]})
        self.assertEqual(self.fl.due_daily(datetime(2026, 11, 20, 8, 0)), [])
        self.assertEqual(self.fl.due_daily(), ["reggeli-jegyzet"])          # 10:00
        r = self.a.handle("futtasd a reggeli-jegyzet láncot")
        self.assertIn("Lánc kész", r.text)
        self.assertEqual(self.fl.due_daily(), [])                           # ma már futott

    def test_unknown_flow(self):
        self.assertIn("Nem indítottam el", self.a.handle("futtasd a nincsilyen láncot").text)

    def test_weekly_report_sentence(self):
        r = self.a.handle("heti riport")
        self.assertIn("Heti riport kész", r.text)

    def test_flow_tools_limit(self):
        from alfred.roster import ROSTER
        for ag in ROSTER:
            self.assertLessEqual(len(ag.tools), 15, ag.id)


class MinutesTests(unittest.TestCase):
    NOTE = "Projektindító megbeszélés.\nDöntés: indulunk januárban\nTeendő: árajánlat Kovácsnak\nTeendő: szerződés átnézése"

    def test_validate_rejects_garbage(self):
        self.assertIsNone(validate_minutes("nem json"))
        self.assertIsNone(validate_minutes(json.dumps({"osszefoglalo": "x", "rossz": 1})))
        m = validate_minutes(json.dumps({"osszefoglalo": "Rövid.", "dontesek": ["A"],
                                         "teendok": [{"mit": "B", "ki": "Anna", "hatarido": "jövő hét"}]}))
        self.assertEqual(m["teendok"][0]["hatarido"], "")                  # nem dátum → üres

    def test_rule_fallback(self):
        m = rule_minutes(self.NOTE)
        self.assertEqual(len(m["teendok"]), 2)
        self.assertEqual(m["dontesek"], ["indulunk januárban"])

    def test_minutes_with_model_then_accept(self):
        a, llm, st, _ = make()
        llm.replies.append(json.dumps({"osszefoglalo": "Elindul a projekt.", "dontesek": ["januári indulás"],
                                       "teendok": [{"mit": "árajánlat Kovácsnak", "ki": "Anna", "hatarido": "2026-11-25"},
                                                   {"mit": "szerződés átnézése", "ki": "", "hatarido": ""}]}))
        r = a.handle("jegyzőkönyv Projektindító: " + self.NOTE)
        self.assertIn("Jegyzőkönyv kész", r.text)
        self.assertIn("1. árajánlat Kovácsnak (Anna) – 2026-11-25", r.text)
        self.assertEqual(st.list_tasks(), [])                              # javaslat, nem teendő
        r = a.handle("vedd fel a teendőket 1")
        self.assertIn("árajánlat Kovácsnak", r.text)
        ts = st.list_tasks()
        self.assertEqual(len(ts), 1)
        self.assertEqual(ts[0]["due"], "2026-11-25")
        a.handle("vedd fel a teendőket")
        self.assertEqual(len(st.list_tasks()), 2)

    def test_minutes_without_model(self):
        a, llm, st, _ = make(fail=True)
        r = a.handle("jegyzőkönyv: " + self.NOTE)
        self.assertIn("árajánlat Kovácsnak", r.text)


class MigrationTests(unittest.TestCase):
    def test_schema_7_has_flow_runs(self):
        from alfred import bootcheck
        self.assertGreaterEqual(bootcheck.SCHEMA_VERSION, 7)
        self.assertIn(7, bootcheck.MIGRATIONS)


if __name__ == "__main__":
    unittest.main()


class TickTests(unittest.TestCase):
    def test_daily_tick_runs_and_never_waits(self):
        import threading
        from alfred.web import WebApp
        a, llm, st, clock = make()
        fl = a.toolbox.flows
        fl.dir = tempfile.mkdtemp()
        json.dump({"name": "napi", "trigger": {"type": "daily", "at": "09:00"},
                   "steps": [{"tool": "note.add", "args": {"text": "x"}}]}, open(os.path.join(fl.dir, "n.json"), "w"))
        w = WebApp.__new__(WebApp)
        w.alfred, w.lock = a, threading.Lock()
        w._flow_tick()
        self.assertEqual(fl.runs()[0]["status"], "kész")
        # felhasználói „jóváhagy” szabály: a háttérben nem marad függő jóváhagyás
        a.perms.set_rule("note.add", "approve")
        fl.store.db.execute("DELETE FROM flow_runs")
        w._last_flow = 0
        w._flow_tick()
        self.assertIsNone(a.pending)
        self.assertEqual(fl.runs()[0]["status"], "leállítva")
