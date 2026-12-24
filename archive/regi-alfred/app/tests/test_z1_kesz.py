"""Z1: a 10.0 KÉSZ-kritérium – TESZTKARTYA-bontás, jelölés, a négy feltétel valós állapota, API és felület."""
import json
import os
import tempfile
import unittest
import urllib.request
from datetime import datetime, timedelta
from unittest import mock

from alfred import kesz10
from alfred.kesz10 import Ready10, parse_card, save_fulltest, load_fulltest
from alfred.store import Store

CARD = """TESZTKARTYA win-9.99 - pontonkent: MUKODIK / HIBAS / NEM PROBALTAM

T. Tiszta gep - egy ut - 30 perc
   [ ] Elso pont.
   [ ] Masodik pont, ket sorban:
       a folytatas itt.

M. Modulok - 20 perc
   [ ] Modul telepitese.

TESZTKARTYA win-9.50 - regi
   [ ] regi pont
"""


class FakeMeasure:
    def __init__(self, days=0, errors=0, since="2026-12-01T00:00:00"):
        self.u = {"days": days, "errors": errors, "turns": days * 5, "since": since}

    def usage(self, version):
        return dict(self.u, version=version)


class FakeMerleg:
    def __init__(self, reg=None):
        self.reg = reg or []

    def regression(self):
        return self.reg


def mk(card=CARD, **kw):
    d = tempfile.mkdtemp()
    p = os.path.join(d, "TESZTKARTYA.txt")
    with open(p, "w", encoding="utf-8") as f:
        f.write(card)
    st = Store(os.path.join(d, "a.db"))
    return Ready10(st, "win-9.99", data_dir=d, card_path=p, **kw), d


class CardTest(unittest.TestCase):
    def test_parse_only_latest_card_with_sections(self):
        c = parse_card(mk()[0].card_path)
        self.assertEqual(c["title"], "TESZTKARTYA win-9.99")
        self.assertEqual([s["code"] for s in c["sections"]], ["T", "M"])
        self.assertEqual(len(c["sections"][0]["items"]), 2)
        self.assertIn("a folytatas itt.", c["sections"][0]["items"][1]["text"])
        self.assertNotIn("regi pont", json.dumps(c))

    def test_id_stable_and_section_bound(self):
        self.assertEqual(kesz10.item_id("T", "Elso  pont."), kesz10.item_id("T", "Elso pont."))
        self.assertNotEqual(kesz10.item_id("T", "Elso pont."), kesz10.item_id("M", "Elso pont."))

    def test_real_card_parses(self):
        c = parse_card()
        self.assertTrue(c["title"].startswith("TESZTKARTYA win-"))
        self.assertGreater(sum(len(s["items"]) for s in c["sections"]), 20)
        codes = {s["code"] for s in c["sections"]}
        for _n, _name, _m, _t, secs in kesz10.PRINCIPLES:      # minden alapelvhez van igazoló szakasz a kártyán
            for s in secs:
                self.assertIn(s, codes, _name)


class MarkTest(unittest.TestCase):
    def test_mark_unmark_and_validation(self):
        rd, _ = mk()
        ids = [i["id"] for s in parse_card(rd.card_path)["sections"] for i in s["items"]]
        r = rd.mark(ids[0], "ok")
        self.assertEqual(r["card"]["ok"], 1)
        r = rd.mark(ids[1], "hiba", "  nem  indul\n" + "x" * 300)
        self.assertEqual(r["card"]["bad"], 1)
        self.assertLessEqual(len(rd.marks()[ids[1]]["note"]), 200)
        r = rd.mark(ids[0], "torol")
        self.assertEqual(r["card"]["ok"], 0)
        with self.assertRaises(ValueError):
            rd.mark("nincs-ilyen", "ok")
        with self.assertRaises(ValueError):
            rd.mark(ids[0], "kesz")

    def test_changed_text_drops_old_mark(self):
        rd, _ = mk()
        iid = parse_card(rd.card_path)["sections"][0]["items"][0]["id"]
        rd.mark(iid, "ok")
        with open(rd.card_path, "w", encoding="utf-8") as f:
            f.write(CARD.replace("Elso pont.", "Elso pont, uj szoveggel."))
        self.assertEqual(rd.report()["card"]["ok"], 0)

    def test_broken_setting_is_empty(self):
        rd, _ = mk()
        rd.store.set_setting(kesz10.KEY, "nem json")
        self.assertEqual(rd.marks(), {})


class CriteriaTest(unittest.TestCase):
    def test_nothing_measured_is_not_ready(self):
        rd, _ = mk()
        r = rd.report()
        self.assertFalse(r["ready"])
        self.assertEqual(r["done"], 0)
        txt = {c["key"]: c["text"] for c in r["criteria"]}
        self.assertIn("nincs mérve", txt["hasznalat"])
        self.assertIn("még nem futott", txt["automata"])
        self.assertIn("kódban 14/14", txt["alapelvek"])        # a bizonyító modulok és tesztek a csomagban vannak

    def test_all_green_is_ready(self):
        rd, d = mk(measure=FakeMeasure(days=14), merleg=FakeMerleg())
        for s in parse_card(rd.card_path)["sections"]:
            for i in s["items"]:
                rd.mark(i["id"], "ok")
        save_fulltest({"ok": True, "steps": [{"name": "Tesztcsomag", "ok": True, "text": "1850 teszt – OK"}]}, "win-9.99", d)
        # a kártyán csak T és M van: a többi alapelv célgépes szakasza hiányzik → az 1. feltétel nem teljesül
        r = rd.report()
        self.assertEqual({c["key"]: c["done"] for c in r["criteria"]},
                         {"alapelvek": False, "kartya": True, "hasznalat": True, "automata": True})
        self.assertEqual(load_fulltest(d)["tests"], 1850)
        full = "\n\n".join(f"{c}. Szakasz {c}\n   [ ] pont {c}." for c in ["T", "H", "E", "K", "G", "M", "U7", "U8"])
        rd2, d2 = mk("TESZTKARTYA win-9.99 - x\n\n" + full + "\n", measure=FakeMeasure(days=15), merleg=FakeMerleg())
        for s in parse_card(rd2.card_path)["sections"]:
            for i in s["items"]:
                rd2.mark(i["id"], "ok")
        save_fulltest({"ok": True, "steps": []}, "win-9.99", d2)
        r2 = rd2.report()
        self.assertTrue(r2["ready"], r2["criteria"])
        self.assertIn("KÉSZ", rd2.report_text())

    def test_usage_needs_14_days_and_no_errors(self):
        self.assertFalse(mk(measure=FakeMeasure(days=13))[0].report()["usage"]["done"])
        self.assertFalse(mk(measure=FakeMeasure(days=20, errors=1))[0].report()["usage"]["done"])
        self.assertTrue(mk(measure=FakeMeasure(days=14))[0].report()["usage"]["done"])

    def test_fulltest_old_build_or_red_or_regression(self):
        rd, d = mk(merleg=FakeMerleg())
        save_fulltest({"ok": True, "steps": []}, "win-9.50", d)
        a = [c for c in rd.report()["criteria"] if c["key"] == "automata"][0]
        self.assertFalse(a["done"])
        self.assertIn("win-9.50", a["text"])
        save_fulltest({"ok": False, "steps": []}, "win-9.99", d)
        self.assertFalse([c for c in rd.report()["criteria"] if c["key"] == "automata"][0]["done"])
        save_fulltest({"ok": True, "steps": []}, "win-9.99", d)
        rd.merleg = FakeMerleg([{"name": "útválasztás", "old": 100, "new": 90, "group": "r", "prev": "win-9.50"}])
        a = [c for c in rd.report()["criteria"] if c["key"] == "automata"][0]
        self.assertFalse(a["done"])
        self.assertIn("visszaesés", a["text"])

    def test_principles_evidence_exists(self):
        app = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.assertEqual(len(kesz10.PRINCIPLES), 14)
        for n, name, mods, tests, secs in kesz10.PRINCIPLES:
            for m in mods:
                self.assertTrue(os.path.isfile(os.path.join(app, "alfred", m)), (n, m))
            for t in tests:
                self.assertTrue(os.path.isfile(os.path.join(app, "tests", t)), (n, t))
            self.assertTrue(secs, name)

    def test_missing_evidence_is_reported(self):
        d = tempfile.mkdtemp()
        rd, _ = mk()
        rd.app_dir = d
        p = rd.report()["principles"][0]
        self.assertFalse(p["code"])
        self.assertTrue(p["missing"])


class ApiTest(unittest.TestCase):
    def test_api_read_mark_and_readonly(self):
        from tests.helpers import make
        from alfred.web import WebServer
        a, *_ = make()
        rd = a.toolbox.ready10
        self.assertIsInstance(rd, Ready10)
        d = tempfile.mkdtemp()
        with mock.patch.dict(os.environ, {"ALFRED_DATA": d}):
            srv = WebServer(a, "127.0.0.1", 0)
            srv.start_background()
            try:
                def call(path, body=None):
                    req = urllib.request.Request("http://127.0.0.1:%d%s" % (srv.port, path),
                                                 data=None if body is None else json.dumps(body).encode(),
                                                 headers={"Authorization": "Bearer " + srv.app.token, "Content-Type": "application/json"})
                    try:
                        with urllib.request.urlopen(req, timeout=20) as r:
                            return r.status, json.loads(r.read())
                    except urllib.error.HTTPError as e:
                        return e.code, json.loads(e.read() or b"{}")
                c, r = call("/api/ready10")
                self.assertEqual(c, 200)
                self.assertEqual(len(r["criteria"]), 4)
                iid = r["card"]["sections"][0]["items"][0]["id"]
                c, r = call("/api/ready10/mark", {"id": iid, "state": "ok"})
                self.assertEqual((c, r["card"]["ok"]), (200, 1))
                self.assertEqual(call("/api/ready10/mark", {"id": "x", "state": "ok"})[0], 400)
                a.read_only = lambda: True
                self.assertEqual(call("/api/ready10/mark", {"id": iid, "state": "torol"})[0], 409)
                self.assertEqual(call("/api/ready10")[0], 200)
            finally:
                srv.close()

    def test_fulltest_saves_result(self):
        from alfred import fulltest
        d = tempfile.mkdtemp()
        res = {"ok": True, "steps": [{"name": "Tesztcsomag", "ok": True, "seconds": 1, "text": "12 teszt – OK", "details": []}],
               "card": "", "manual": []}
        with mock.patch.dict(os.environ, {"ALFRED_DATA": d}), mock.patch.object(fulltest, "run", return_value=res), \
                mock.patch("builtins.print"):
            self.assertEqual(fulltest.main(["--check-nelkul"]), 0)
        self.assertEqual(load_fulltest(d)["tests"], 12)


class UiTest(unittest.TestCase):
    def test_card_wired_safe_and_tokenized(self):
        from alfred.uiz1 import Z1_JS, Z1_CSS
        from alfred.webui import INDEX_HTML
        self.assertIn("/api/ready10/mark", Z1_JS)
        self.assertIn("10.0 KÉSZ-kritérium", INDEX_HTML)
        self.assertNotIn("innerHTML", Z1_JS)
        self.assertNotRegex(Z1_CSS + Z1_JS, r"#[0-9a-fA-F]{3,6}\b")
        self.assertIn("aria-pressed", Z1_JS)


if __name__ == "__main__":
    unittest.main()
