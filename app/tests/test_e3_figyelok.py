"""E3 (#68): négy állandó figyelő – Quicksilver, Falcon, Wong, Ant-Man. Csak olvasnak, külső forráshoz egyszeri
jóváhagyás, 30 perc (akkun 60), csendes órákban a levélfigyelő szünetel, döntésnél Rád vár kártya."""

import json
import os
import tempfile
import unittest
import urllib.request
from datetime import datetime, timedelta
from decimal import Decimal

from alfred import roster
from alfred.watch90 import WATCH_TOOLS, WATCHERS, WatchError
from tests.helpers import make

NEW = ("quicksilver", "falcon", "wong", "antman")


class FakeMail:
    def __init__(self, rows):
        self.rows, self.index = rows, [{"uid": "x"}]

    def configured(self):
        return True

    def list(self, n=10, query="", unread=False):
        self.index = [{"uid": r["uid"]} for r in self.rows]
        return [dict(r) for r in self.rows]


class FakePower:
    def __init__(self, state):
        self.state = state

    def policy(self):
        return {"state": self.state, "background_ok": True}


class Base(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.store, self.clock = make()
        self.clock.t = datetime(2026, 12, 18, 10, 0)
        self.tb = self.a.toolbox
        self.w = self.tb.watch


class Wiring(Base):
    def test_each_watch_tool_answers_without_consent(self):
        for name in ("watch.mail", "watch.fx", "watch.calendar", "watch.inbox", "watch.status"):
            out = self.tb.get(name).fn()
            self.assertTrue(out["text"].strip(), name)
        self.assertIn("Most nem futtattam", self.tb.get("watch.fx").fn(now="1")["text"])

    def test_roster_37_plus_thor_max_15(self):
        self.assertEqual(len(roster.ROSTER), 38)
        self.assertEqual(sum(1 for x in roster.ROSTER if x.active), 38)
        self.assertEqual(roster.validate_roster(tool_names=set(self.tb.tools)), [])
        for x in roster.ROSTER:
            self.assertLessEqual(len(x.tools), 15, x.id)
        for aid, tool in WATCH_TOOLS.items():
            self.assertEqual(roster.owner_of(tool), aid)
            self.assertEqual(self.tb.get(tool).risk, "read")
        self.assertEqual(roster.owner_of("watch.status"), "forge")
        for t in ("fx.history", "market.watch", "market.quote"):          # Falcon átvette Geckótól
            self.assertEqual(roster.owner_of(t), "falcon")
        self.assertNotIn("fx.history", roster.BY_ID["kassza"].tools)

    def test_registry_has_four(self):
        for aid in NEW:
            self.assertIn(aid, self.a.registry.agents)

    def test_catalog_routes(self):
        from alfred.commands import CATALOG
        rows = [c for c in CATALOG if c[5].startswith("watch.")]
        self.assertEqual({c[5] for c in rows}, set(WATCH_TOOLS.values()) | {"watch.status"})
        for c in rows:
            r = self.a.router.route(c[3])
            self.assertEqual((r.kind, r.name), ("intent", c[5]), c[3])

    def test_arfolyam_tile_owner_falcon(self):
        from alfred.tiles import default_tiles
        self.assertEqual({t.id: t.agent for t in default_tiles()}["arfolyam"], "falcon")

    def test_no_future_tiles(self):
        from alfred.tiles80 import FUTURE, agent_tiles
        self.assertEqual(FUTURE, {})
        ids = {t.id: t for t in agent_tiles()}
        for aid in NEW:
            self.assertIn("w-" + aid, ids)
            self.assertFalse(getattr(ids["w-" + aid], "sleep_reason", ""))


class States(Base):
    def test_consent_needed_limited(self):
        self.tb.mail = FakeMail([])
        s = self.w.status("quicksilver")
        self.assertEqual(s["state"], "limited")
        self.assertIn("jóváhagyásra vár", s["reason"])
        with self.assertRaises(WatchError):
            self.w.run("quicksilver")
        self.w.consent("quicksilver")
        self.assertEqual(self.w.status("quicksilver")["state"], "ok")

    def test_antman_no_consent_but_needs_folder(self):
        s = self.w.status("antman")
        self.assertEqual((s["state"], s["needs_consent"]), ("limited", False))
        self.assertIn("számlamappa", s["reason"])

    def test_disabled_is_paused(self):
        self.w.set_enabled("falcon", False)
        self.assertEqual(self.w.status("falcon")["state"], "paused")

    def test_interval_battery_60(self):
        self.assertEqual(self.w.interval(), 30)
        self.w.power_ref = lambda: FakePower("battery")
        self.assertEqual(self.w.interval(), 60)

    def test_quiet_hours_pause_mail_only(self):
        self.tb.mail = FakeMail([])
        self.w.consent("quicksilver")
        self.w.consent("falcon")
        self.clock.t = datetime(2026, 12, 18, 23, 30)          # alap csendes órák 22:00–07:00
        self.assertEqual(self.w.status("quicksilver")["state"], "paused")
        self.assertEqual(self.w.status("falcon")["state"], "ok")
        self.assertEqual([r["agent"] for r in self.w.due()], ["falcon"])


class Runs(Base):
    def test_mail_cards_once_and_index_kept(self):
        rows = [{"uid": "11", "from": "Főnök <fonok@ceg.hu>", "subject": "Sürgős: határidő ma délig", "bulk": False},
                {"uid": "12", "from": "news@bolt.hu", "subject": "Hírlevél – 20% kedvezmény", "bulk": True},
                {"uid": "13", "from": "ugyfel@pelda.hu", "subject": "Ajánlat egyeztetés", "bulk": False}]
        m = FakeMail(rows)
        self.tb.mail = m
        self.w.consent("quicksilver")
        r = self.w.run("quicksilver")
        self.assertTrue(r["ok"])
        self.assertEqual(r["cards"], 2)
        self.assertEqual(m.index, [{"uid": "x"}])                # Pepper „2. levél” mutatója nem ugrott el
        cards = self.w.cards()
        self.assertEqual(len(cards), 2)
        self.assertTrue(all(c["agent"] == "quicksilver" for c in cards))
        self.clock.t += timedelta(minutes=31)
        self.assertEqual(self.w.due()[0]["cards"], 0)           # ugyanarra a levélre nincs új kártya
        self.assertTrue(self.w.done(cards[0]["id"]))
        self.assertEqual(len(self.w.cards()), 1)

    def test_next_run_and_due(self):
        self.tb.mail = FakeMail([])
        self.w.consent("quicksilver")
        self.w.run("quicksilver")
        self.assertEqual(self.w.status("quicksilver")["next"], "2026-12-18T10:30:00")
        self.clock.t += timedelta(minutes=10)
        self.assertNotIn("quicksilver", [r["agent"] for r in self.w.due()])

    def test_falcon_threshold_card(self):
        fx = self.tb.fx
        fx.refresh = lambda force=False: False
        fx.ensure_range = lambda *a, **k: False
        base = {"EUR": [Decimal("400"), Decimal("406")], "USD": [Decimal("380"), Decimal("381")]}
        fx.series = lambda c, days=30, on=None: [("2026-12-17", base[c][0]), ("2026-12-18", base[c][1])] if c in base else []
        self.w.settings.set("watch.falcon.currencies", "EUR,USD")
        self.w.consent("falcon")
        r = self.w.run("falcon")
        self.assertEqual(r["cards"], 1)                            # EUR +1,5% ≥ 1%, USD +0,26% nem
        self.assertIn("EUR", self.w.cards()[0]["title"])

    def test_wong_conflict_card(self):
        pl = self.tb.planner
        d = self.clock().date().isoformat()
        pl.add("Megbeszélés", d, "10:00", "11:00")
        pl.add("Fogorvos", d, "10:30", "11:30")
        self.w.consent("wong")
        r = self.w.run("wong")
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["cards"], 1)
        self.assertIn("ütközés", self.w.cards()[0]["kind"])

    def test_antman_scans_folder_into_queue(self):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "szamla.txt"), "w", encoding="utf-8") as f:
            f.write("SZÁMLA Sorszám: A-1 Eladó: Példa Kft. Bruttó: 12 700 Ft")
        self.w.settings.set("invoice.watch_dir", d)
        r = self.w.run("antman")
        self.assertTrue(r["ok"], r)
        self.assertIn("új számla: 1", r["text"])
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM inv_queue").fetchone()[0], 1)

    def test_error_state(self):
        class Bad(FakeMail):
            def list(self, *a, **k):
                raise OSError("nincs kapcsolat")
        self.tb.mail = Bad([])
        self.w.consent("quicksilver")
        r = self.w.run("quicksilver")
        self.assertFalse(r["ok"])
        self.assertEqual(self.w.status("quicksilver")["state"], "error")

    def test_tool_now_and_antman_cannot_scan_via_tool(self):
        out = self.a.handle("futtasd az árfolyamfigyelőt").text
        self.assertIn("Most nem futtattam", out)
        self.assertIn("jóváhagyásra vár", out)
        self.assertNotIn("Hiba történt", out)
        from alfred.tools import ToolError
        with self.assertRaises(ToolError) as e:
            self.tb.get("watch.inbox").fn(now="1")
        self.assertIn("invoice.scan", str(e.exception))


class Web(Base):
    def setUp(self):
        super().setUp()
        from alfred.web import WebServer
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()
        self.base = f"http://127.0.0.1:{self.srv.port}"
        self.tok = self.srv.app.token

    def tearDown(self):
        self.srv.close()

    def req(self, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        r = urllib.request.Request(self.base + path, data=data, headers={"Authorization": "Bearer " + self.tok,
                                                                        "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def test_get_and_consent_needs_confirm(self):
        st, d = self.req("/api/watch")
        self.assertEqual(st, 200)
        self.assertEqual([w["id"] for w in d["watchers"]], list(WATCHERS))
        st, d = self.req("/api/watch/consent", {"agent": "falcon"})
        self.assertEqual(st, 400)
        st, d = self.req("/api/watch/consent", {"agent": "falcon", "confirm": True})
        self.assertEqual(st, 200)
        self.assertTrue(d["consent"])

    def test_read_only_409(self):
        self.a.safe_mode = True
        for p in ("/api/watch/consent", "/api/watch/enable", "/api/watch/run", "/api/watch/done"):
            st, _ = self.req(p, {"agent": "falcon", "confirm": True})
            self.assertEqual(st, 409, p)


if __name__ == "__main__":
    unittest.main()
