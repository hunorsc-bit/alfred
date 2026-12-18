"""7.0-B4: Árfolyam csempe és fx.history (Gecko) – MNB, 30 napos trend; hálózat nélkül KORLÁTOZVA az utolsó adattal.
A tesztben az MNB-t soha nem hívjuk: a lekérő hamis."""
import tempfile
import time
import unittest
from datetime import date, timedelta

from alfred import roster
from tests.helpers import make


def mnb_xml(start: date, end: date, base=390.0, step=0.5, currs=("EUR", "USD", "CHF")):
    days, d, i = [], start, 0
    while d <= end:
        if d.weekday() < 5:
            rates = "".join(f'<Rate unit="1" curr="{c}">{base + k * -30 + i * step:.2f}</Rate>'.replace(".", ",")
                            for k, c in enumerate(currs))
            days.append(f'<Day date="{d.isoformat()}">{rates}</Day>')
            i += 1
        d += timedelta(days=1)
    return "<MNBExchangeRates>" + "".join(days) + "</MNBExchangeRates>"


class FakeMNB:
    def __init__(self, fail=False):
        self.calls, self.fail = [], fail

    def __call__(self, method, body=""):
        self.calls.append(method)
        if self.fail:
            raise OSError("nincs hálózat")
        import re
        m = re.search(r"<startDate>(.+?)</startDate><endDate>(.+?)</endDate>", body)
        a, b = (date.fromisoformat(m.group(1)), date.fromisoformat(m.group(2))) if m else (date(2026, 11, 20),) * 2
        return mnb_xml(a, b)


class FxHistory(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, self.clock = make()
        self.fx = self.a.toolbox.fx
        self.net = FakeMNB()
        self.fx.fetch = self.net

    def test_series_and_range_fetch_throttled(self):
        self.assertTrue(self.fx.needs_range())
        self.assertTrue(self.fx.ensure_range())
        s = self.fx.series("EUR", 30)
        self.assertGreaterEqual(len(s), 20)
        self.assertEqual(s[-1][0], "2026-11-20")
        self.assertFalse(self.fx.needs_range())
        self.assertEqual(self.net.calls, ["GetExchangeRates"])
        self.assertFalse(self.fx.ensure_range())                 # már teljes: nincs újabb hívás
        self.assertEqual(len(self.net.calls), 1)

    def test_failure_is_throttled_and_reported(self):
        self.net.fail = True
        self.assertFalse(self.fx.ensure_range())
        self.assertFalse(self.fx.ensure_range())                 # egy órán belül nem próbálja újra
        self.assertEqual(len(self.net.calls), 1)
        self.assertEqual(self.fx.range_err, "az MNB nem érhető el")
        self.clock.t += timedelta(hours=1, minutes=1)
        self.fx.ensure_range()
        self.assertEqual(len(self.net.calls), 2)

    def test_weekend_needs_no_new_fetch(self):
        self.fx.ensure_range()
        self.clock.t += timedelta(days=1)                        # szombat: a pénteki a legutolsó
        self.assertFalse(self.fx.needs_range())

    def test_chat_history_text(self):
        t = self.a.handle("hogyan alakult az euró az elmúlt 30 napban?").text
        self.assertIn("EUR az elmúlt 30 napban (MNB", t)
        self.assertIn("→ 2026-11-20:", t)
        self.assertIn("Legalacsonyabb", t)
        self.assertIn("+", t)

    def test_offline_no_fetch_uses_stored(self):
        self.st.set_setting("world.offline", "1")
        t = self.a.handle("dollár árfolyam alakulása").text
        self.assertIn("nincs tárolt USD", t)
        self.assertEqual(self.net.calls, [])
        self.st.set_setting("world.offline", "0")
        self.fx.ensure_range()
        self.st.set_setting("world.offline", "1")
        self.clock.t += timedelta(days=10)
        t = self.a.handle("dollár árfolyam alakulása").text
        self.assertIn("nem frissült", t)
        self.assertEqual(len(self.net.calls), 1)

    def test_routes(self):
        cases = {"hogyan alakult az euró az elmúlt 30 napban?": {"currency": "EUR", "days": 30},
                 "dollár árfolyam alakulása": {"currency": "USD"},
                 "árfolyam-trend frank 60 nap": {"currency": "CHF", "days": 60},
                 "euró az elmúlt 14 napban": {"currency": "EUR", "days": 14}}
        for t, args in cases.items():
            r = self.a.router.route(t)
            self.assertEqual((r.name, r.args), ("fx.history", args), t)
        self.assertEqual(self.a.router.route("mennyi az euró árfolyam").name, "fx.rate")

    def test_owner_is_falcon(self):                                       # 9.0 (E3): Gecko → Falcon
        self.assertIn("fx.history", roster.BY_ID["falcon"].tools)
        self.assertLessEqual(len(roster.BY_ID["falcon"].tools), 15)
        self.assertEqual(roster.owner_of("fx.history"), "falcon")
        self.assertEqual(self.a.toolbox.tools["fx.history"].risk, "read")
        self.assertEqual(roster.validate_roster(tool_names=set(self.a.toolbox.tools)), [])


class FxTile(unittest.TestCase):
    def setUp(self):
        from alfred.settings import Settings
        from alfred.web import WebServer
        self.a = make([])[0]
        self.a.home = tempfile.mkdtemp()
        self.a.settings = Settings(self.a.store)
        self.fx = self.a.toolbox.fx
        self.net = FakeMNB()
        self.fx.fetch = self.net
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()
        self.hub = self.srv.app.tilehub

    def tearDown(self):
        self.srv.close()

    def _wait(self):
        for _ in range(100):
            if not self.fx.running:
                return
            time.sleep(0.02)

    def test_tile_on_and_fresh(self):
        self.assertTrue(next(x for x in self.hub.layout() if x["id"] == "arfolyam")["on"])
        self.fx.ensure_range()
        t = self.hub.one("arfolyam")
        self.assertEqual(t["state"], "ok", t)
        rows = t["data"]["rows"]
        self.assertEqual([r["curr"] for r in rows], ["EUR", "USD", "CHF"])
        self.assertGreater(rows[0]["d30"], 0)
        self.assertGreaterEqual(len(rows[0]["series"]), 20)
        self.assertEqual(len(self.net.calls), 1)                 # friss adatnál a csempe nem kér újat

    def test_missing_data_kicks_background_fetch(self):
        t = self.hub.one("arfolyam")
        self._wait()
        self.assertEqual(self.net.calls, ["GetExchangeRates"])
        self.assertIn(t["state"], ("limited", "ok"))
        self.assertEqual(self.hub.one("arfolyam", force=True)["state"], "ok")

    def test_offline_limited_with_last_data_and_no_network(self):
        self.fx.ensure_range()
        self.a.settings.set("world.offline", "1")
        self.a.clock.t += timedelta(days=3)
        t = self.hub.one("arfolyam")
        self.assertEqual(t["state"], "limited")
        self.assertIn("offline mód – utolsó adat: 2026-11-20", t["reason"])
        self.assertEqual(len(t["data"]["rows"]), 3)
        self.assertEqual(len(self.net.calls), 1)

    def test_offline_without_data(self):
        self.a.settings.set("world.offline", "1")
        t = self.hub.one("arfolyam")
        self.assertEqual(t["state"], "limited")
        self.assertIn("nincs tárolt árfolyam", t["reason"])
        self.assertEqual(self.net.calls, [])

    def test_mnb_down_stale_limited(self):
        self.fx.ensure_range()
        self.net.fail = True
        self.a.clock.t += timedelta(days=8)
        self.hub.one("arfolyam")
        self._wait()
        t = self.hub.one("arfolyam", force=True)
        self.assertEqual(t["state"], "limited")
        self.assertIn("az MNB nem érhető el – utolsó adat: 2026-11-20", t["reason"])

    def test_read_only_no_fetch(self):
        self.a.settings.set("mode.readonly", "1")
        self.hub.one("arfolyam")
        self._wait()
        self.assertEqual(self.net.calls, [])


if __name__ == "__main__":
    unittest.main()
