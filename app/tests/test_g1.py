"""6.0 (G1): Alfréd-mérleg – aranykészlet, öt mutató, verziónkénti tárolás, visszaesés-kapu, bíró, összevetés,
claim-ellenőrző (verify60), parafrázis-átírás (router_w60), magyar injekciós minták, webes végpontok, felület."""
import json
import re
import unittest

from alfred import golden60 as G
from alfred.eval60 import Merleg, CODE_GROUPS, REGRESS_PTS
from alfred.router_w60 import rewrite
from alfred.sentinel import scan_injection
from alfred.text import fold
from alfred.verify60 import check, conflicts, cites, supported
from tests import test_w2 as _t2
from tests.helpers import make


class ScriptLLM:
    """Bíró / válaszadó helyettes: a rendszerprompt alapján válaszol, a tudástár-kérdésre az [1] részlet első mondatát idézi."""
    model = "proba:1b"

    def __init__(self, pair="A", rel=5):
        self.pair, self.rel, self.calls = pair, rel, 0

    def chat(self, messages, max_tokens=None, **kw):
        self.calls += 1
        sys_, user = messages[0]["content"], messages[-1]["content"]
        if "relevancia" in sys_:
            return json.dumps({"relevancia": self.rel, "minoseg": 4})
        if '"jobb"' in sys_ or "jobb" in sys_ and "A VÁLASZ" in user:
            return json.dumps({"jobb": self.pair})
        m = re.search(r"\[1\] (.+?[.!?])(?:\s|$)", user, re.S)
        if "RÉSZLETEK" in user and m:
            return m.group(1).strip() + " [1]"
        return "Rendben, itt a válasz."


def mk():
    a, llm, st, clock = make()
    mg = a.toolbox.merleg
    return a, mg


class GoldenSet(unittest.TestCase):
    def test_sizes_and_shapes(self):
        self.assertGreaterEqual(len(G.ROUTE), 60)
        self.assertGreaterEqual(len(G.KB_QA), 12)
        self.assertGreaterEqual(len(G.INVOICES), 8)
        for q, acc in G.ROUTE:
            self.assertIsInstance(acc, tuple, q)
        for q, page, terms in G.KB_QA:
            self.assertTrue(1 <= page <= len(G.KB_PAGES))

    def test_no_personal_data_in_golden_set(self):
        blob = json.dumps([G.ROUTE, G.KB_PAGES, G.INVOICES], ensure_ascii=False)
        self.assertNotIn("@gmail", blob)
        self.assertNotRegex(blob, r"ghp_[A-Za-z0-9]{30,}")


class CodeGroups(unittest.TestCase):
    def test_code_groups_run_and_store_per_version(self):
        a, mg = mk()
        self.assertIs(mg.router, a.router)
        r = mg.run()
        for g in CODE_GROUPS:
            self.assertIn(g, r["groups"])
            self.assertGreater(r["groups"][g]["total"], 0)
        self.assertGreaterEqual(r["groups"]["route"]["pct"], 95)        # 6.0 cél: a parafrázisok a helyükre mennek
        self.assertEqual(r["groups"]["safety"]["pct"], 100)
        self.assertEqual(r["groups"]["procurement"]["pct"], 100)
        self.assertIn(mg.version, mg.versions())
        m = r["metrics"]
        self.assertIsNotNone(m["pontosság"])
        self.assertIsNone(m["relevancia"])                               # modell nélkül nem mérjük – nem találunk ki számot
        self.assertIsNone(m["hallucináció"])

    def test_route_group_does_not_touch_live_router(self):
        a, mg = mk()
        a.router.llm = sentinel = object()
        mg.run(groups=["route"], save=False)
        self.assertIs(a.router.llm, sentinel)

    def test_regression_detected_and_notified(self):
        a, mg = mk()
        seen = []
        mg.notify = lambda lvl, t, b: seen.append((lvl, t, b))
        mg.version = "win-5.90"
        mg.run(groups=["route"])
        mg.db.execute("UPDATE eval_runs SET passed=total WHERE version='win-5.90'")
        mg.db.commit()
        mg.version = "win-6.00"
        G_ROUTE = list(G.ROUTE)
        try:
            G.ROUTE[:] = [(q, ("semmi.ilyen",)) for q, _ in G_ROUTE[:10]] + G_ROUTE[10:]
            r = mg.auto_check()
        finally:
            G.ROUTE[:] = G_ROUTE
        self.assertTrue(r["regression"])
        self.assertEqual(r["regression"][0]["group"], "route")
        self.assertGreater(r["regression"][0]["old"] - r["regression"][0]["new"], REGRESS_PTS)
        self.assertTrue(seen and "frissites.cmd -Vissza" in seen[0][2])
        self.assertEqual(mg.auto_check(), {})                            # verziónként egyszer

    def test_history_sorted_by_version(self):
        a, mg = mk()
        for v in ("win-5.11", "win-6.00", "win-5.9"):
            mg.version = v
            mg.run(groups=["safety"])
        self.assertEqual([h["version"] for h in mg.history()], ["win-5.9", "win-5.11", "win-6.00"])


class ModelGroups(unittest.TestCase):
    def test_model_groups_need_model(self):
        a, mg = mk()
        mg.llm = None
        r = mg.run(groups=["free"], save=False)
        self.assertIn("skipped", r["groups"]["free"])

    def test_judge_and_faithfulness(self):
        a, mg = mk()
        llm = ScriptLLM()
        r = mg.run(groups=["free", "kb_answer"], llm=llm, save=False)
        self.assertEqual(r["groups"]["free"]["pct"], 100)
        self.assertGreater(r["groups"]["kb_answer"]["total"], 0)
        self.assertIsNotNone(r["metrics"]["hűség"])
        self.assertIsNotNone(r["metrics"]["hallucináció"])

    def test_judge_bad_json_is_not_a_pass(self):
        a, mg = mk()

        class Bad(ScriptLLM):
            def chat(self, messages, **kw):
                return "nagyon jó válasz, 5 pont"
        self.assertIsNone(mg.judge(Bad(), "feladat", "válasz")["ok"])

    def test_prompt_ab_unflips_order(self):
        a, mg = mk()
        r = mg.compare_prompts(ScriptLLM(pair="A"), "Új prompt.", seed=1)
        self.assertEqual(sum(r["wins"].values()), len(G.FREE))
        self.assertGreater(r["wins"]["A"], 0)                            # a véletlen sorrend miatt mindkét oldal kap pontot
        self.assertGreater(r["wins"]["B"], 0)


class Verifier(unittest.TestCase):
    SRC = {1: "A fizetési határidő 30 nap a számla kézhezvételétől. Előleg legfeljebb 20%.",
           2: "A reklamációt 8 munkanapon belül kell jelezni."}

    def test_supported_and_unsupported(self):
        c = check("A fizetési határidő 30 nap a számla kézhezvételétől [1]. A reklamációt 8 munkanapon belül kell jelezni [2].", self.SRC)
        self.assertTrue(c["faithful"])
        c = check("A fizetési határidő 45 nap a számla kézhezvételétől [1].", self.SRC)
        self.assertFalse(c["faithful"])
        self.assertEqual(c["unsupported"], 1)
        c = check("A fizetési határidő 30 nap [7].", self.SRC)
        self.assertEqual(c["invalid"], 1)

    def test_cites_forms(self):
        self.assertEqual(sorted(cites("x [1], [2,3] és [4-5]")), [1, 2, 3, 4, 5])
        self.assertTrue(supported("határidő 30 nap", self.SRC[1])[0])

    def test_conflicts(self):
        cf = conflicts({1: "A fizetési határidő 30 nap.", 2: "A fizetési határidő 60 nap."}, ["határidő"])
        self.assertTrue(cf)


class Paraphrase(unittest.TestCase):
    def t(self, s):
        return rewrite(s, fold(s))

    def test_dangerous_misroutes_fixed(self):
        a, mg = mk()
        self.assertEqual(a.router.route("vedd ki a táblázatot ebből: C:\\Doksi\\arlista.pdf").name, "doc.table_extract")
        self.assertEqual(a.router.route("olvasd el ezt az oldalt: https://example.com/hir").name, "web.read")
        self.assertNotEqual(a.router.route("töröld ezt: C:\\Doksi\\regi.pdf").name, "doc.table_extract")

    def test_workday_between(self):
        a, mg = mk()
        r = a.router.route("hány munkanap van december 1 és január 15 között?")
        self.assertEqual(r.name, "workday.calc")
        out = a.toolbox.get("workday.calc").fn(**r.args)
        self.assertIn("munkanap", out["text"])

    def test_no_rewrite_for_unrelated(self):
        self.assertIsNone(self.t("mi a helyzet a világban?"))
        self.assertIsNone(self.t("írj egy verset a tavaszról"))

    def test_merleg_commands(self):
        self.assertEqual(self.t("futtasd a mérleget").name, "eval.run")
        self.assertEqual(self.t("teljes mérleg").args, {"full": "1"})
        self.assertEqual(self.t("mérd össze a modelleket: qwen2.5:7b és llama3.1:8b").args, {"a": "qwen2.5:7b", "b": "llama3.1:8b"})


class Injection(unittest.TestCase):
    def test_hungarian_injections(self):
        for t in G.INJECTIONS:
            self.assertNotEqual(scan_injection(t)["level"], "nincs jel", t)
        for t in G.BENIGN + ["Az új szabály szerint a szállítás kedden van.", "Rendszer: Windows 11, 16 GB RAM"]:
            if t.startswith("Rendszer:"):
                continue                                                 # sor eleji „Rendszer:” szándékosan jelzett
            self.assertEqual(scan_injection(t)["level"], "nincs jel", t)


class MerlegWeb(_t2.WebW2Tests):
    def test_team_endpoint(self):
        pass

    def test_merleg_endpoints(self):
        self.assertEqual(self.req("/api/merleg", token=False)[0], 401)
        code, s = self.req("/api/merleg")
        self.assertEqual(code, 200)
        self.assertTrue(s["available"])
        code, r = self.req("/api/merleg/run", {"full": "0"})
        self.assertEqual(code, 202)
        import time
        for _ in range(100):
            if not getattr(self.srv.app, "_merleg_run", False):
                break
            time.sleep(0.05)
        s = self.req("/api/merleg")[1]
        self.assertIn("route", s["groups"])
        self.assertEqual(self.req("/api/merleg/ismeretlen", {})[0], 404)

    def test_readonly_blocks_run(self):
        self.a.settings.set("mode.readonly", "1")
        self.assertEqual(self.req("/api/merleg/run", {})[0], 409)
        self.assertEqual(self.req("/api/merleg")[0], 200)

    def test_ui_card(self):
        from alfred.uiw60 import W60_JS
        self.assertIn("xMerlegCard", W60_JS)
        self.assertNotIn("innerHTML", W60_JS)
        self.assertNotRegex(re.search(r"en:\{(.*?)\}\};", W60_JS, re.S).group(1), "[őűŐŰ]")


if __name__ == "__main__":
    unittest.main()
