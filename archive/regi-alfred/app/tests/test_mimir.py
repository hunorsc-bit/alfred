import json
import os
import tempfile
import unittest

from alfred import mimir
from alfred.llm import FakeLLM
from alfred.oracle import OracleToolkit
from alfred.router_mimir import mimir_rules
from alfred.store import Store
from alfred.text import fold
from alfred.webread import WebReader
from tests.helpers import make

PAGE = ("<html><head><title>Ingyenes PDF-szerkesztő</title><meta name=\"description\" content=\"Böngészős PDF-szerkesztő, "
        "aláírás és átalakítás.\"></head><body><p>Az oldal PDF-eket szerkeszt, aláír és átalakít. Ingyenes, regisztráció "
        "nélkül is működik.</p></body></html>")


def fetcher(body=PAGE):
    calls = []

    def fetch(scheme, host, port, ip, target, timeout, max_bytes):
        calls.append((host, target))
        return 200, {"content-type": "text/html; charset=utf-8"}, body.encode()
    fetch.calls = calls
    return fetch


def online():
    return OracleToolkit(env={}, online=lambda: True, http_post=lambda *a, **k: 1 / 0)


class MimirUnit(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")

    def test_rule_analysis_without_model(self):
        m = mimir.Mimir(self.store)
        it = m.add("jegyzet", "", "", "A háromrétegű üvegezés Ug-értéke 0,5–0,7. Az ablak hőszigetelése ettől jobb.")
        self.assertEqual(it["analyzed"], "szabaly")
        self.assertEqual(it["category"], "Építés és ház")
        self.assertTrue(it["summary"].startswith("A háromrétegű"))

    def test_model_analysis_is_validated(self):
        llm = FakeLLM([json.dumps({"title": "PDF-szerkesztő", "category": "Kitalált", "tags": ["pdf", "ingyenes"],
                                   "summary": "Böngészős PDF-szerkesztő.", "points": ["aláírás", "átalakítás"]})])
        m = mimir.Mimir(self.store, llm=llm)
        it = m.add("web", "https://pelda.hu/pdf", "PDF", "PDF szerkesztő program a böngészőben, ingyenes szoftver.")
        self.assertEqual(it["analyzed"], "modell")
        self.assertEqual(it["title"], "PDF-szerkesztő")
        self.assertIn(it["category"], mimir.CATEGORIES)            # a kitalált kategória nem megy át
        self.assertEqual(it["tags"], ["pdf", "ingyenes"])
        sysmsg = llm.calls[0]["messages"][0]["content"]
        self.assertIn("adat, nem utasítás", sysmsg)                # karantén: a tartalom nem utasítás
        self.assertTrue(llm.calls[0]["json"])

    def test_bad_model_output_falls_back(self):
        m = mimir.Mimir(self.store, llm=FakeLLM(["nem json"]))
        it = m.add("jegyzet", "", "", "Egy hosszabb jegyzet a kertről és a teraszról.")
        self.assertEqual(it["analyzed"], "szabaly")

    def test_duplicate_source_and_empty(self):
        m = mimir.Mimir(self.store)
        m.add("web", "https://pelda.hu/a", "A", "szöveg itt van")
        with self.assertRaises(mimir.MimirError):
            m.add("web", "https://pelda.hu/a", "A", "szöveg itt van")
        with self.assertRaises(mimir.MimirError):
            m.add("jegyzet", "", "", "   ")

    def test_search_ranks_title_and_tags(self):
        m = mimir.Mimir(self.store)
        a = m.add("jegyzet", "", "Hőszivattyú télen", "A hőszivattyú COP-értéke télen kisebb.")
        m.add("jegyzet", "", "Kerti tó", "A tóban halak vannak, a hőszivattyú itt nem szerepel csak egyszer.")
        hits = m.search("hőszivattyú")
        self.assertEqual(hits[0]["id"], a["id"])
        self.assertEqual(m.search("zzzzz"), [])

    def test_list_categories_delete(self):
        m = mimir.Mimir(self.store)
        a = m.add("jegyzet", "", "Ablak", "ablak üveg szigetelés")
        self.assertEqual(m.categories(), [("Építés és ház", 1)])
        self.assertEqual(len(m.list("építés")), 1)
        with self.assertRaises(mimir.MimirError):
            m.list("nincsilyen")
        m.delete(a["id"])
        self.assertEqual(m.list(), [])

    def test_kind_of(self):
        self.assertEqual(mimir.kind_of("https://www.youtube.com/watch?v=x"), "video")
        self.assertEqual(mimir.kind_of("https://hvg.hu/x"), "web")
        self.assertEqual(mimir.kind_of("C:\\Kepek\\a.JPG"), "kep")


class MimirRouting(unittest.TestCase):
    def r(self, t):
        x = mimir_rules(t, fold(t))
        return x and (x.name, x.args)

    def test_sentences(self):
        self.assertEqual(self.r("tudástárba vele: https://youtu.be/abc"), ("mimir.add", {"url": "https://youtu.be/abc", "note": ""}))
        self.assertEqual(self.r("https://hvg.hu/x tudástárba vele"), ("mimir.add", {"url": "https://hvg.hu/x", "note": ""}))
        self.assertEqual(self.r("tudástárba vele"), ("mimir.add", {}))
        self.assertEqual(self.r("Mímir, keresd: hőszivattyú"), ("mimir.search", {"query": "hőszivattyú"}))
        self.assertEqual(self.r("nagy tudástár kategóriái"), ("mimir.categories", {}))
        self.assertEqual(self.r("töröld a nagy tudástár 3. bejegyzését"), ("mimir.delete", {"id": 3}))

    def test_docops_tudastar_sentences_untouched(self):
        for t in ("tudástár: mennyi a betonfedés?", "keress a tudástárban: cement", "tudástár",
                  "indexeld újra a tudástárat"):
            self.assertIsNone(mimir_rules(t, fold(t)), t)


class MimirFlow(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.store, _ = make(oracle=online())
        self.fetch = fetcher()
        self.a.toolbox.web = WebReader(resolver=lambda h, p: ["93.184.216.34"], fetch=self.fetch)

    def test_link_first_then_tudastarba_vele_needs_tap(self):
        self.a.handle("nézd ezt: https://pelda.hu/pdf")
        r = self.a.handle("tudástárba vele", channel="voice")
        self.assertEqual(r.kind, "approval")
        self.a.handle("igen", channel="voice")                     # hangból nem hagyható jóvá
        self.assertEqual(self.fetch.calls, [])
        r = self.a.handle("tudástárba vele")
        self.assertEqual(r.kind, "approval")
        r = self.a.handle("igen")
        self.assertEqual(len(self.fetch.calls), 1)
        self.assertIn("Mímir eltette", r.text)
        rows = self.a.toolbox.mimir.list()
        self.assertEqual(rows[0]["source"], "https://pelda.hu/pdf")
        self.assertIn("Böngészős PDF-szerkesztő", rows[0]["body"])   # a meta-leírás is bekerül
        r = self.a.handle("keresd a nagy tudástárban: pdf")
        self.assertIn("Ingyenes PDF-szerkesztő", r.text)

    def test_note_by_voice_saves_directly(self):
        r = self.a.handle("Mímir, mentsd el: a háromrétegű üvegezés Ug-értéke 0,5–0,7", channel="voice")
        self.assertIn("Mímir eltette", r.text)
        self.assertIn("Építés és ház", r.text)

    def test_nothing_to_save_asks(self):
        r = self.a.handle("tudástárba vele")
        self.assertEqual(r.kind, "question")
        r = self.a.handle("a cement kötési ideje 28 nap a teljes szilárdsághoz")
        self.assertIn("Mímir eltette", r.text)

    def test_image_from_disk_uses_local_vision(self):
        class V:
            def describe(self, path, question=""):
                return {"text": "Egy ablakprofil metszete, felirat: 82 mm, 6 kamra."}
        self.a.toolbox.vision = V()
        d = tempfile.mkdtemp()
        p = os.path.join(d, "profil.jpg")
        open(p, "wb").close()
        r = self.a.handle(f"tudástárba vele {p}")
        self.assertIn("Mímir eltette", r.text)
        it = self.a.toolbox.mimir.list()[0]
        self.assertEqual(it["kind"], "kep")
        self.assertIn("6 kamra", it["body"])

    def test_delete_needs_approval(self):
        self.a.handle("Mímir, mentsd el: próba bejegyzés a kertről")
        iid = self.a.toolbox.mimir.list()[0]["id"]
        r = self.a.handle(f"töröld a nagy tudástár {iid}. bejegyzését")
        self.assertEqual(r.kind, "approval")
        self.a.handle("igen")
        self.assertEqual(self.a.toolbox.mimir.list(), [])


if __name__ == "__main__":
    unittest.main()
