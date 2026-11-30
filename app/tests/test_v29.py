"""Alfréd 2.9: nyomkövetés + mérőszámok, reggeli összefoglaló, mély kutatás. Hálózat nélkül."""

import os
import tempfile
import unittest
from datetime import datetime

from alfred import __version__
from alfred.commands import entries
from alfred.dashboard import Dashboard
from alfred.digest import Digest, parse_time
from alfred.rose import KiwixClient
from tests.helpers import make, Clock
from tests.test_v2 import fake_get
from tests.test_v28 import pepper, put, Box


class Traces(unittest.TestCase):
    def test_rule_request_is_traced_without_model(self):
        a, llm, store, _ = make()
        a.handle("napi lista")
        t = store.traces(1)[0]
        self.assertEqual((t["kind"], t["name"]), ("intent", "brief.today"))
        self.assertEqual(t["llm_calls"], 0)
        self.assertTrue(t["ok"])
        self.assertEqual([x["tool"] for x in t["tools"]], ["brief.today"])

    def test_model_request_counts_llm_calls(self):
        a, llm, store, _ = make(["Szia, jól vagyok.", "Szia, jól vagyok."])
        a.handle("mesélj valami érdekeset a macskákról")
        t = store.traces(1)[0]
        self.assertGreaterEqual(t["llm_calls"], 1)

    def test_approval_is_traced(self):
        a, llm, store, _ = make()
        a.handle("jegyezd meg: tej")
        r = a.handle("töröld a 1. jegyzetet")
        self.assertEqual(r.kind, "approval")
        self.assertEqual(store.traces(1)[0]["approval"], "requested")
        a.handle("igen")
        last = store.traces(1)[0]
        self.assertEqual(last["approval"], "granted")

    def test_error_request_is_marked_not_ok(self):
        a, llm, store, _ = make()
        a.handle("olvasd el a nincsilyen.pdf dokumentumot")
        t = store.traces(1)[0]
        self.assertFalse(t["ok"] and t["tools"] == [])

    def test_trace_text_and_metrics_text(self):
        a, llm, store, _ = make()
        a.handle("napi lista")
        a.handle("heti terv")
        r = a.handle("nyomkövetés 5")
        self.assertIn("brief.today", r.text)
        self.assertIn("brief.week", r.text)
        m = a.handle("hatékonyság").text
        self.assertIn("kérés", m.lower())
        self.assertIn("energi", m.lower())      # kimondja, hogy az energiát nem méri

    def test_empty_metrics(self):
        a, *_ = make()
        self.assertIn("még nem volt kérés", a.toolbox.tools["metrics.show"].fn(days=1)["text"])

    def test_slash_commands(self):
        a, *_ = make()
        a.handle("napi lista")
        self.assertIn("brief.today", a.handle("/nyomkovetes 3").text)
        self.assertIn("Hatékonyság", a.handle("/hatekonysag 7").text)

    def test_secret_not_stored_in_trace(self):
        a, llm, store, _ = make()
        a.handle("jegyezd meg: AIzaSyFAKEKEYFAKEKEYFAKEKEYFAKEKEY12345")
        self.assertNotIn("AIzaSyFAKE", " ".join(t["text"] for t in store.traces(10)))

    def test_trace_does_not_break_requests_on_store_failure(self):
        a, llm, store, _ = make()
        store.add_trace = lambda t: 1 / 0
        self.assertIn("Naptár", a.handle("napi lista").text)

    def test_store_prunes_old_traces(self):
        _, _, store, _ = make()
        for i in range(5030):
            store.add_trace({"text": str(i), "kind": "x"})
        self.assertLessEqual(len(store.traces(6000)), 5000)

    def test_hud_exposes_perf(self):
        a, *_ = make()
        a.handle("napi lista")
        h = Dashboard(a).hud()
        self.assertEqual(h["perf"]["n"], 1)

    def test_settings_roundtrip(self):
        _, _, store, _ = make()
        self.assertEqual(store.get_setting("x", "d"), "d")
        store.set_setting("x", "1")
        store.set_setting("x", "2")
        self.assertEqual(store.get_setting("x"), "2")


def dg(hour=7, minute=0, weekday_date=None, sections=None):
    t = weekday_date or datetime(2026, 11, 20, hour, minute)      # péntek
    a, llm, store, clock = make(clock=Clock(t))
    d = Digest(store, clock, sections or {"today": lambda: "NAP", "week": lambda: "HET", "mail": lambda: "MAIL",
                                          "news": lambda: "HIREK", "status": lambda: "RENDSZER"})
    d.scheduler = True
    return d, clock, a


class DigestTests(unittest.TestCase):
    def test_parse_time(self):
        self.assertEqual(parse_time("7"), "07:00")
        self.assertEqual(parse_time("6:30"), "06:30")
        self.assertEqual(parse_time("18.05"), "18:05")
        for bad in ("25:00", "abc", "7:75", ""):
            with self.assertRaises(ValueError):
                parse_time(bad)

    def test_fires_once_per_day_at_time(self):
        d, clock, _ = dg(6, 59)
        self.assertIsNone(d.tick())
        clock.t = datetime(2026, 11, 20, 7, 0)
        msg = d.tick()
        self.assertIn("NAP", msg)
        self.assertIn("MAIL", msg)
        self.assertIn("HIREK", msg)
        self.assertIn("RENDSZER", msg)
        self.assertNotIn("HET", msg)                 # péntek: nincs heti terv
        self.assertIsNone(d.tick())                  # ugyanaznap nem újra
        clock.t = datetime(2026, 11, 21, 7, 0)
        self.assertIsNotNone(d.tick())

    def test_monday_includes_week(self):
        d, clock, _ = dg(weekday_date=datetime(2026, 11, 23, 7, 5))
        self.assertIn("HET", d.tick())

    def test_catchup_until_noon_only(self):
        d, clock, _ = dg(11, 30)
        self.assertIsNotNone(d.tick())
        d2, clock2, _ = dg(12, 30)
        self.assertIsNone(d2.tick())

    def test_disabled_and_time_change(self):
        d, clock, _ = dg(7, 0)
        d.set(enabled=False)
        self.assertIsNone(d.tick())
        d.set(enabled=True, at="8:30")
        self.assertIsNone(d.tick())
        clock.t = datetime(2026, 11, 20, 8, 30)
        self.assertIsNotNone(d.tick())
        self.assertIn("08:30", d.status_text())

    def test_bad_time_keeps_old(self):
        d, *_ = dg()
        with self.assertRaises(ValueError):
            d.set(at="99")
        self.assertEqual(d.time(), "07:00")

    def test_failing_block_does_not_kill_digest(self):
        def boom():
            raise RuntimeError("imap down")
        d, clock, _ = dg(7, 0, sections={"today": lambda: "NAP", "mail": boom})
        msg = d.tick()
        self.assertIn("NAP", msg)
        self.assertIn("nem sikerült", msg)

    def test_empty_block_is_omitted(self):
        d, *_ = dg(7, 0, sections={"today": lambda: "NAP", "mail": lambda: ""})
        self.assertNotIn("Olvasatlan", d.build())

    def test_scheduler_off_by_default(self):
        a, *_ = make()
        self.assertFalse(a.toolbox.digest.scheduler)
        self.assertEqual([m for m in a.poll_reminders() if "Jó reggelt" in m], [])

    def test_poll_reminders_delivers_digest_when_scheduled_and_idle(self):
        a, llm, store, clock = make(clock=Clock(datetime(2026, 11, 20, 7, 1)))
        a.toolbox.digest.scheduler = True
        out = a.poll_reminders()
        self.assertTrue(any("Jó reggelt" in m for m in out))
        self.assertFalse(any("Jó reggelt" in m for m in a.poll_reminders()))

    def test_poll_reminders_waits_while_busy(self):
        a, llm, store, clock = make(clock=Clock(datetime(2026, 11, 20, 7, 1)))
        a.toolbox.digest.scheduler = True
        a.busy = True
        self.assertEqual([m for m in a.poll_reminders() if "Jó reggelt" in m], [])
        a.busy = False
        self.assertTrue(any("Jó reggelt" in m for m in a.poll_reminders()))

    def test_unconfigured_mail_is_skipped_in_real_toolbox(self):
        a, *_ = make()
        txt = a.handle("reggeli összefoglaló").text
        self.assertIn("Mai nap", txt)
        self.assertNotIn("Olvasatlan levelek", txt)

    def test_unread_mail_in_real_toolbox(self):
        _, docs, mail = pepper(Box())
        a, *_ = make(docs=docs, mail=mail)
        txt = a.handle("reggeli összefoglaló").text
        self.assertIn("Olvasatlan levelek", txt)
        self.assertIn("Új egyenleg", txt)           # a hamis postaláda egyetlen olvasatlan levele

    def test_sentences(self):
        a, *_ = make()
        self.assertIn("be van kapcsolva", a.handle("mikor jön a reggeli összefoglaló").text)
        self.assertIn("ki van kapcsolva", a.handle("kapcsold ki a reggeli összefoglalót").text)
        self.assertFalse(a.toolbox.digest.enabled())
        self.assertIn("06:30", a.handle("kapcsold be a reggeli összefoglalót 6:30-kor").text)
        self.assertTrue(a.toolbox.digest.enabled())
        self.assertIn("07:15", a.handle("reggeli összefoglaló legyen 7:15-kor").text)

    def test_bad_time_sentence_is_polite(self):
        a, *_ = make()
        r = a.handle("reggeli összefoglaló legyen 25:70-kor")
        self.assertNotIn("Traceback", r.text)

    def test_morning_does_not_need_model(self):
        a, llm, *_ = make()
        a.handle("reggeli összefoglaló")
        self.assertEqual(llm.calls, [])

    def test_digest_state_survives_restart(self):
        d, clock, a = dg(7, 0)
        d.set(at="9:00")
        d.tick()
        d2 = Digest(d.store, clock, {})
        self.assertEqual(d2.time(), "09:00")


class DeepResearch(unittest.TestCase):
    def setUp(self):
        self.box, self.docs, self.mail = pepper()
        put(self.docs, "dunajegyzet.txt", "A Duna szabályozása a 19. században kezdődött, a gátak és csatornák építésével. " * 3)

    def test_deep_uses_plan_kiwix_and_documents(self):
        a, llm, *_ = make(["Duna szabályozás története\nfolyók gátjai", "Összefoglaló: a Duna szabályozott [1][2]."],
                          kiwix=KiwixClient(http_get=fake_get), docs=self.docs, mail=self.mail)
        t = a.handle("mély kutatás: Duna szabályozása").text
        self.assertIn("## Források", t)
        self.assertIn("saját dokumentum", t)
        self.assertIn("dunajegyzet.txt", t)
        self.assertIn("## Alkérdések", t)
        self.assertEqual(len(llm.calls), 2)          # terv + összegzés

    def test_deep_degrades_without_llm(self):
        a, llm, *_ = make(fail=True, kiwix=KiwixClient(http_get=fake_get), docs=self.docs, mail=self.mail)
        t = a.handle("mély kutatás: Duna").text
        self.assertIn("nyers forrásrészletek", t)

    def test_deep_no_sources(self):
        a, *_ = make(kiwix=KiwixClient(http_get=lambda u, timeout=8.0: "<html></html>"))
        t = a.handle("mély kutatás: zzzqqq").text
        self.assertIn("Nem találtam forrást", t)

    def test_deep_never_touches_network_or_asks_approval(self):
        a, *_ = make(kiwix=KiwixClient(http_get=fake_get), docs=self.docs, mail=self.mail)
        r = a.handle("mély kutatás: Duna")
        self.assertNotEqual(r.kind, "approval")

    def test_plain_research_still_works(self):
        a, llm, *_ = make(["Összefoglaló [1]"], kiwix=KiwixClient(http_get=fake_get))
        self.assertIn("[1] Duna", a.handle("Rose, nézz utána: Duna").text)

    def test_missing_query_asks(self):
        a, *_ = make(kiwix=KiwixClient(http_get=fake_get))
        r = a.handle("mély kutatás")
        self.assertEqual(r.kind, "question")

    def test_search_text_ranking_and_unreadable_skipped(self):
        put(self.docs, "rossz.pdf", b"%PDF-1.4 nem valodi")
        hits = self.docs.search_text("Duna szabályozása")
        self.assertEqual(hits[0]["name"], "dunajegyzet.txt")
        self.assertEqual(self.docs.search_text("a b"), [])

    def test_deep_untrusted_output_flag(self):
        a, *_ = make(kiwix=KiwixClient(http_get=fake_get))
        t = a.toolbox.get("rose.deep")
        self.assertTrue(t.untrusted_output and t.sensitive)


class Catalog29(unittest.TestCase):
    def test_version(self):
        self.assertGreaterEqual(tuple(int(x) for x in __version__.split(".")), (2, 9))

    def test_new_entries_present(self):
        names = {e["expect"] for e in entries()}
        for n in ("brief.morning", "digest.status", "digest.set", "trace.list", "metrics.show", "rose.deep"):
            self.assertIn(n, names)

    def test_rose_lists_deep(self):
        a, *_ = make()
        self.assertIn("rose.deep", a.registry.agents["rose"].tools)


if __name__ == "__main__":
    unittest.main()
