"""6.0 (G3): dokumentum-asszisztens – magyar kérdés-bővítés, kódos újrarangsorolás, mondatonkénti alátámasztás,
forrás-előnézet kiemeléssel, darabméret-mérés, webes végpontok, felület."""
import re
import unittest

from alfred import golden60 as G
from alfred.eval60 import Merleg
from alfred.notebook import _terms
from alfred.rerank60 import concepts, expand, rerank
from alfred.store import Store
from alfred.verify60 import best_span
from tests import test_w2 as _t2


class Answerer:
    model = "proba"

    def __init__(self, text):
        self.text = text

    def chat(self, messages, **kw):
        return self.text


def sample():
    m = Merleg(Store(":memory:"), "x")
    kb, st, tmp = m._sample_kb()
    return m, kb


class Expansion(unittest.TestCase):
    def test_prefix_and_synonyms(self):
        cs = dict(concepts(["kifizet"]))
        self.assertIn("fizet", cs["kifizet"])
        w = expand(["versenye"], {"arajanl", "ajanlat", "kotber"})
        self.assertIn("arajanl", w)
        self.assertLess(w["arajanl"], 1.0)
        self.assertNotIn("kotber", w)

    def test_original_term_stronger(self):
        w = expand(["fizetes"], {"fizetes", "fizetni"})
        self.assertEqual(w["fizetes"], 1.0)

    def test_golden_kb_all_pass_and_without_expansion_worse(self):
        m, kb = sample()
        def score(exp):
            kb.expand = kb.rerank = exp
            return sum(p in [h["page"] for h in kb.hybrid(q, "Mérleg", k=3)["hits"]] for q, p, _ in G.KB_QA)
        self.assertEqual(score(True), len(G.KB_QA))
        self.assertLess(score(False), len(G.KB_QA) - 5)                  # a bővítés valóban számít

    def test_rerank_prefers_coverage(self):
        hits = [{"text": "A fizetési határidő 30 nap.", "score": 1.0}, {"text": "A fizetés módja átutalás, határidő nélkül.", "score": 1.2}]
        out = rerank("Mennyi a fizetési határidő napokban? 30", hits, _terms)
        self.assertIn("30 nap", out[0]["text"])
        self.assertIn("rerank", out[0])


class Support(unittest.TestCase):
    def test_cite_checks_sentences(self):
        m, kb = sample()
        kb.llm = Answerer("Az alapértelmezett fizetési határidő a számla kézhezvételétől számított 30 nap [1]. "
                          "Előleg legfeljebb 50 százalék lehet [1].")
        r = kb.cite("Mennyi az alapértelmezett fizetési határidő?", "Mérleg")
        self.assertTrue(r["by_model"])
        self.assertEqual(r["check"]["supported"], 1)
        self.assertEqual(r["check"]["unsupported"], 1)
        self.assertIn("⚠ hivatkozott, de nem alátámasztott", r["text"])
        self.assertNotIn("Ellenőrzés", r["raw"])

    def test_bad_reference_drops_model_answer(self):
        m, kb = sample()
        kb.llm = Answerer("30 nap [9].")
        r = kb.cite("Mennyi az alapértelmezett fizetési határidő?", "Mérleg")
        self.assertFalse(r["by_model"])
        self.assertIsNone(r["check"])

    def test_preview_highlight(self):
        m, kb = sample()
        hit = kb.hybrid("fizetési határidő", "Mérleg", k=1)["hits"][0]
        c = kb.chunk(hit["id"], "A fizetési határidő 30 nap [1].")
        a, b = c["mark"]
        self.assertIn("30 nap", c["text"][a:b])
        self.assertEqual(c["page"], 3)
        self.assertEqual(best_span("A Hold sajtból van.", c["text"]), (0, 0))


class ChunkSweep(unittest.TestCase):
    def test_sweep(self):
        m, kb = sample()
        r = m.chunk_sweep((120, 900))
        self.assertEqual([x["size"] for x in r], [120, 900])
        self.assertGreater(r[0]["chunks"], r[1]["chunks"])
        self.assertGreaterEqual(r[1]["top1"], r[0]["top1"])


class DocWeb(_t2.WebW2Tests):
    def test_team_endpoint(self):
        pass

    def _fill(self):
        kb = self.a.toolbox.kbase
        c = kb.coll("Szabályzat", create=True)
        did = kb.db.execute("INSERT INTO kb_docs(coll,path,name,sha,mtime,kind,pages,chunks,ocr,added) VALUES(?,?,?,?,?,?,?,?,?,?)",
                            (c["id"], "x", "Szabályzat.pdf", "s", 0, "pdf", 6, 6, 0, "2026-12-01")).lastrowid
        for i, p in enumerate(G.KB_PAGES, 1):
            kb.db.execute("INSERT INTO kb_chunks(coll,doc,pos,page,text,terms) VALUES(?,?,?,?,?,?)",
                          (c["id"], did, i - 1, i, p, " ".join(_terms(p))))
        kb.db.commit()
        return kb

    def test_ask_and_chunk(self):
        kb = self._fill()
        kb.llm = None
        code, r = self.req("/api/kb/ask?q=" + "fizet%C3%A9si%20hat%C3%A1rid%C5%91")
        self.assertEqual(code, 200, r)
        self.assertEqual(r["hits"][0]["page"], 3)
        code, c = self.req(f"/api/kb/chunk?id={r['hits'][0]['id']}&claim=30%20nap")
        self.assertEqual(code, 200)
        self.assertEqual(c["doc"], "Szabályzat.pdf")
        self.assertEqual(self.req("/api/kb/ask?q=")[0], 400)
        self.assertEqual(self.req("/api/kb/chunk?id=99999")[0], 400)
        self.assertEqual(self.req("/api/kb/colls")[1]["items"][0]["name"], "Szabályzat")
        self.assertEqual(self.req("/api/kb/colls", token=False)[0], 401)

    def test_ui(self):
        from alfred.uiw60 import DOC_JS
        self.assertNotIn("innerHTML", DOC_JS)
        self.assertIn("h('mark'", DOC_JS)


if __name__ == "__main__":
    unittest.main()
