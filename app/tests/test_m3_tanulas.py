"""M3 (#55–#57): heti mérés valós naplóból, javaslat-rangsor visszakövetéssel, előtte/utána visszamérés."""

import json
import unittest
import urllib.request
from datetime import timedelta

from alfred.learnmetric import Learning, LearnError, norm, week_key
from tests.helpers import make


class Base(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.store, self.clock = make()
        self.lr = self.a.toolbox.learning

    def ask(self, text, dt=30):
        self.clock.t += timedelta(seconds=dt)
        return self.a.handle(text)

    def miss_then_fix(self, n=2):
        for _ in range(n):
            self.ask("mi a helyzet a dolgaimmal", dt=3600)
            self.ask("mik a feladataim")


class Weekly(Base):
    def test_empty_is_honest(self):
        s = self.lr.summary()
        self.assertFalse(s["has_data"])
        self.assertIsNone(s["this"]["hit_pct"])
        self.assertEqual(len(s["weeks"]), 8)

    def test_counts_from_real_traces(self):
        self.ask("mik a feladataim")
        self.miss_then_fix(1)
        w = self.lr.weekly(2)[-1]
        self.assertEqual(w["week"], week_key(self.clock.t))
        self.assertEqual(w["requests"], 3)
        self.assertEqual(w["routed"], 2)
        self.assertEqual(w["missed"], 1)
        self.assertEqual(w["hit_pct"], 67)
        self.assertEqual(w["rephrases"], 1)
        self.assertEqual(w["corrections"], 1)

    def test_slow_followup_is_not_a_correction(self):
        self.ask("mi a helyzet a dolgaimmal")
        self.ask("mik a feladataim", dt=600)
        self.assertEqual(self.lr.weekly(1)[-1]["rephrases"], 0)

    def test_kb_fix_counts(self):
        from alfred.know50 import correct
        correct(self.a.toolbox.kbase, "mennyi a kaució", "két havi bérleti díj")
        self.assertEqual(self.lr.weekly(1)[-1]["kb_fixes"], 1)


class Suggestions(Base):
    def test_rephrase_becomes_ranked_suggestion_with_trail(self):
        self.miss_then_fix(2)
        self.assertEqual(self.lr.scan(), 1)
        s = self.lr.ranked()[0]
        self.assertEqual(s["kind"], "útvonal")
        self.assertEqual(s["detail"]["phrase"], norm("mi a helyzet a dolgaimmal"))
        self.assertEqual(s["score"], s["freq"] * 3)
        self.assertEqual(self.lr.scan(), 0)                    # másodszor nem duplikál
        r = self.lr.accept(s["id"])
        self.assertEqual(r["before"]["pct"], 0)
        whats = [e["what"] for e in self.lr.trail(s["id"])]
        self.assertEqual(whats[:2], ["felvéve", "elfogadva"])
        kinds = [x["kind"] for x in self.store.audit_tail(30)]
        self.assertIn("learn.elfogadva", kinds)

    def test_ranking_frequency_times_impact(self):
        self.miss_then_fix(2)
        for _ in range(5):                                     # ismétlődő eszközhiba
            self.store.add_trace({"text": "x", "kind": "intent", "name": "weather.now", "ok": False, "err": "nincs város"})
        self.lr.scan()
        r = self.lr.ranked()
        self.assertEqual([x["kind"] for x in r], ["hiba", "útvonal"])     # 5×2=10 > 2×3=6
        self.assertGreater(r[0]["score"], r[1]["score"])

    def test_no_rule_for_destructive_target(self):
        for _ in range(2):
            self.ask("szabadíts meg mindentől", dt=3600)
            self.ask("töröld az összes feladatot")
            self.a.pending = None
        self.lr.scan()
        self.assertFalse([s for s in self.lr.ranked() if s["kind"] == "útvonal"])

    def test_dismiss_logged_and_final(self):
        self.miss_then_fix(2)
        self.lr.scan()
        sid = self.lr.ranked()[0]["id"]
        self.lr.dismiss(sid, "nem kell")
        with self.assertRaises(LearnError):
            self.lr.accept(sid)
        self.assertEqual(self.lr.trail(sid)[-1]["what"], "elvetve")

    def test_error_suggestion_creates_steve_request(self):
        for _ in range(3):
            self.store.add_trace({"text": "x", "kind": "intent", "name": "weather.now", "ok": False, "err": "nincs város"})
        self.lr.scan()
        r = self.lr.accept(self.lr.ranked()[0]["id"])
        self.assertTrue(r["dev_request"])


class Measure(Base):
    def test_learned_rule_improves_and_is_measured(self):
        self.miss_then_fix(2)
        self.lr.scan()
        sid = self.lr.ranked()[0]["id"]
        self.lr.accept(sid)
        rep = self.ask("Mi a helyzet a dolgaimmal?", dt=3600)       # ugyanaz normalizálva → a tanult mondatra íródik
        self.assertNotEqual(self.store.traces(1)[0]["kind"], "chat")
        self.assertEqual(self.store.traces(1)[0]["name"], "task.list")
        self.assertTrue(rep.text)
        res = self.lr.measure(sid)
        self.assertEqual(res["before"]["pct"], 0)
        self.assertEqual(res["after"]["pct"], 100)
        self.assertEqual(res["verdict"], "javított")
        self.assertIn("javított", self.lr.report_md())
        self.assertEqual(self.lr.rules()[0]["used"], 1)

    def test_other_phrasing_not_rewritten(self):
        self.miss_then_fix(2)
        self.lr.scan()
        self.lr.accept(self.lr.ranked()[0]["id"])
        self.ask("mi a helyzet a dolgaimmal holnap")
        self.assertEqual(self.store.traces(1)[0]["kind"], "chat")

    def test_rule_off(self):
        self.miss_then_fix(2)
        self.lr.scan()
        self.lr.accept(self.lr.ranked()[0]["id"])
        self.lr.set_rule(norm("mi a helyzet a dolgaimmal"), False)
        self.assertIsNone(self.lr.rewrite("mi a helyzet a dolgaimmal"))

    def test_measure_needs_accept(self):
        self.miss_then_fix(2)
        self.lr.scan()
        with self.assertRaises(LearnError):
            self.lr.measure(self.lr.ranked()[0]["id"])


class Corpus(unittest.TestCase):
    def test_d15_measurement_reproducible(self):
        import tempfile
        from alfred.learnmetric import measure_corpus, CORPUS
        r = measure_corpus(tempfile.mkdtemp())
        self.assertEqual(r["after_hit"], len(CORPUS))
        self.assertTrue(r["control_same"])
        self.assertTrue(all(v == "javított" for v in r["verdicts"]))


class Web(Base):
    def test_api_and_readonly(self):
        from alfred.web import WebServer
        self.miss_then_fix(2)
        srv = WebServer(self.a, "127.0.0.1", 0)
        srv.start_background()
        try:
            def call(path, body=None):
                req = urllib.request.Request(f"http://127.0.0.1:{srv.port}{path}",
                                             data=None if body is None else json.dumps(body).encode(),
                                             headers={"Authorization": "Bearer " + srv.app.token, "Content-Type": "application/json"})
                try:
                    with urllib.request.urlopen(req, timeout=5) as r:
                        return r.status, json.loads(r.read())
                except urllib.error.HTTPError as e:
                    return e.code, json.loads(e.read())
            st, d = call("/api/learning")
            self.assertEqual(st, 200)
            self.assertTrue(d["has_data"])
            st, d = call("/api/learning/scan", {})
            self.assertEqual((st, d["new"]), (200, 1))
            sid = call("/api/learning")[1]["suggestions"][0]["id"]
            self.a.safe_mode = True                                    # csak olvasás → 409
            self.assertTrue(self.a.read_only())
            self.assertEqual(call("/api/learning/accept", {"id": sid})[0], 409)
            self.a.safe_mode = False
            self.assertEqual(call("/api/learning/accept", {"id": sid})[0], 200)
            st, d = call(f"/api/learning?trail={sid}")
            self.assertEqual(d["trail"][-1]["what"], "elfogadva")
        finally:
            srv.close()


if __name__ == "__main__":
    unittest.main()
