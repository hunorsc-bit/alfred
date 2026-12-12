"""7.0-B2: Storm – időjárás (Open-Meteo, MOCKOLT hálózat: valódi kérés soha)."""
import json
import os
import tempfile
import unittest
import urllib.parse
from datetime import date, datetime, timedelta

from alfred import roster, storm as S
from alfred.storm import STORM_TOOLS, Storm, WeatherError
from alfred.tools import ToolError
from tests.helpers import Clock, make

NOW = datetime(2026, 12, 10, 9, 0)


def days(start=date(2026, 12, 10), n=7, **over):
    d = [(start + timedelta(days=i)).isoformat() for i in range(n)]
    base = {"time": d, "weather_code": [3] * n, "temperature_2m_max": [4.2] * n, "temperature_2m_min": [-1.4] * n,
            "apparent_temperature_max": [1.0] * n, "apparent_temperature_min": [-5.0] * n, "precipitation_sum": [0.0] * n,
            "precipitation_probability_max": [10] * n, "snowfall_sum": [0.0] * n, "wind_speed_10m_max": [12] * n,
            "wind_gusts_10m_max": [25] * n, "uv_index_max": [1.0] * n}
    for k, v in over.items():
        base[k] = v
    return base


class FakeNet:
    def __init__(self, daily=None):
        self.urls, self.daily, self.fail = [], daily or days(), False

    def __call__(self, url):
        assert any(url.startswith(u + "?") for u in S.ALLOWED), url
        self.urls.append(url)
        if self.fail:
            raise OSError("nincs hálózat")
        q = dict(urllib.parse.parse_qsl(url.split("?", 1)[1]))
        if url.startswith(S.GEO_URL):
            if q["name"] == "Sehol":
                return b'{"results": []}'
            return json.dumps({"results": [{"name": q["name"], "latitude": 47.53, "longitude": 21.63}]}).encode()
        if url.startswith(S.FC_URL):
            return json.dumps({"current": {"temperature_2m": 2.6, "apparent_temperature": -1.2, "relative_humidity_2m": 81,
                                           "precipitation": 0, "weather_code": 3, "wind_speed_10m": 14.4, "wind_gusts_10m": 31},
                               "daily": self.daily}).encode()
        if url.startswith(S.AIR_URL):
            return json.dumps({"current": {"european_aqi": 47, "pm10": 22.1, "pm2_5": 15.3, "ozone": 30, "nitrogen_dioxide": 18,
                                           "birch_pollen": 0, "grass_pollen": None, "ragweed_pollen": 0, "alder_pollen": 3.2}}).encode()
        if url.startswith(S.ARCHIVE_URL):
            return json.dumps({"daily": {"time": [q["start_date"]], "weather_code": [61], "temperature_2m_max": [7.9],
                                         "temperature_2m_min": [1.2], "precipitation_sum": [4.4]}}).encode()
        raise AssertionError(url)


def mk(city="Debrecen", offline="0", net=None, cache=None):
    sets = {"weather.city": city, "world.offline": offline}
    clock = Clock(NOW)
    net = net or FakeNet()
    return Storm(lambda k: sets.get(k, ""), clock, cache_path=cache, http=net), net, clock, sets


class StormCore(unittest.TestCase):
    def test_allowlist_rejects_other_hosts(self):
        with self.assertRaises(WeatherError):
            S.http_get("https://example.com/?x=1")
        with self.assertRaises(WeatherError):
            S.http_get("https://api.open-meteo.com.evil.hu/v1/forecast?x=1")

    def test_forecast_parses_and_caches(self):
        sm, net, clock, _ = mk()
        f = sm.forecast()
        self.assertEqual((f["place"], f["now"]["temp"], f["now"]["feels"], len(f["days"])), ("Debrecen", 3, -1, 7))
        n = len(net.urls)
        sm.forecast()
        self.assertEqual(len(net.urls), n)                                 # 60 percig gyorsítótár
        clock.t += timedelta(minutes=61)
        sm.forecast()
        self.assertEqual(len(net.urls), n + 1)                             # helynév-keresés nem ismétlődik

    def test_only_place_and_coords_leave_the_machine(self):
        sm, net, *_ = mk()
        sm.forecast(); sm.air(); sm.history()
        for u in net.urls:
            q = dict(urllib.parse.parse_qsl(u.split("?", 1)[1]))
            self.assertTrue(set(q) <= {"name", "count", "language", "format", "latitude", "longitude", "timezone", "forecast_days",
                                       "wind_speed_unit", "current", "daily", "start_date", "end_date"}, q)

    def test_offline_uses_cache_or_says_so(self):
        sm, net, clock, sets = mk()
        sets["world.offline"] = "1"
        with self.assertRaises(WeatherError):
            sm.forecast()
        self.assertEqual(net.urls, [])
        sets["world.offline"] = "0"
        sm.forecast()
        sets["world.offline"] = "1"
        clock.t += timedelta(hours=3)
        f = sm.forecast()
        self.assertTrue(f["stale"])

    def test_network_error_keeps_old_data(self):
        sm, net, clock, _ = mk()
        sm.forecast()
        net.fail = True
        clock.t += timedelta(hours=2)
        self.assertTrue(sm.forecast()["stale"])
        sm2, net2, *_ = mk(city="Szeged")
        net2.fail = True
        with self.assertRaises(WeatherError):
            sm2.forecast()

    def test_no_city_and_unknown_place(self):
        sm, net, *_ = mk(city="")
        with self.assertRaises(WeatherError):
            sm.forecast()
        self.assertEqual(net.urls, [])
        with self.assertRaises(WeatherError):
            sm.forecast("Sehol")
        self.assertEqual(sm.tile(), {"configured": False})

    def test_history_dates(self):
        sm, net, *_ = mk()
        h = sm.history()
        self.assertEqual((h["date"], h["max"]), ("2025-12-10", 8))
        with self.assertRaises(WeatherError):
            sm.history("2026-12-08")                                       # túl friss az archívumhoz
        with self.assertRaises(WeatherError):
            sm.history("tavaly")
        n = len(net.urls)
        sm.history()
        self.assertEqual(len(net.urls), n)                                 # a múlt nem változik: tartós gyorsítótár

    def test_alert_thresholds(self):
        base = {"date": "2026-07-01", "code": 3, "max": 25, "min": 15, "gust": 20, "rain": 0, "snow": 0, "uv": 3}
        self.assertEqual(Storm.alerts_for([base]), [])
        hot = Storm.alerts_for([dict(base, max=36, gust=95, rain=45, code=96, uv=9)])
        kinds = {(a["kind"], a["level"]) for a in hot}
        self.assertTrue({("hőség", 2), ("szél", 2), ("csapadék", 2), ("zivatar", 2), ("UV", 1)} <= kinds)
        cold = Storm.alerts_for([dict(base, max=-3, min=-7, snow=4)])
        self.assertEqual({a["kind"] for a in cold}, {"fagy", "havazás"})

    def test_outfit_rules(self):
        d = {"date": "x", "code": 61, "max": 3, "min": -2, "feels_max": 0, "feels_min": -6, "rain_p": 70, "rain": 4,
             "snow": 0, "gust": 20, "uv": 1}
        t = " | ".join(Storm.outfit_for(d))
        self.assertIn("téli kabát", t)
        self.assertIn("esernyő", t)
        t = " | ".join(Storm.outfit_for(dict(d, code=0, max=30, min=17, feels_max=31, feels_min=17, rain_p=0, rain=0, uv=7)))
        self.assertIn("naptej", t)
        self.assertIn("réteges", t)
        self.assertNotIn("esernyő", t)

    def test_cache_file_roundtrip(self):
        p = os.path.join(tempfile.mkdtemp(), "storm.json")
        sm, net, *_ = mk(cache=p)
        sm.forecast()
        sm2, net2, *_ = mk(cache=p)
        sm2.forecast()
        self.assertEqual(net2.urls, [])

    def test_tile_from_cache_only(self):
        sm, net, *_ = mk(net=FakeNet(days(**{"temperature_2m_max": [36] + [20] * 6})))
        self.assertFalse(sm.tile()["ok"])
        self.assertEqual(net.urls, [])                                     # a csempe nem vár a hálózatra
        sm.forecast(); sm.air()
        t = sm.tile()
        self.assertEqual((t["now"]["temp"], t["days"][0]["dow"], t["air"]["text"], t["alerts"][0]["kind"]), (3, "Ma", "közepes", "hőség"))
        self.assertTrue(t["outfit"])


class StormWiring(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, self.clock = make()
        self.net = FakeNet(days(start=self.clock().date()))
        self.a.toolbox.storm.http = self.net
        self.a.settings = None

    def test_agent_and_tools(self):
        ag = roster.BY_ID["storm"]
        self.assertTrue(ag.active)
        self.assertEqual(ag.tools, STORM_TOOLS)
        for t in STORM_TOOLS:
            tool = self.a.toolbox.tools[t]
            self.assertEqual((tool.risk, tool.untrusted_output, roster.owner_of(t)), ("read", True, "storm"))
        self.assertEqual(roster.validate_roster(tool_names=set(self.a.toolbox.tools)), [])

    def test_no_city_no_network(self):
        r = self.a.handle("milyen idő van?")
        self.assertIn("weather.city", r.text)
        self.assertEqual(self.net.urls, [])

    def test_chat_end_to_end(self):
        self.st.set_setting("weather.city", "Debrecen")
        t = self.a.handle("milyen idő van?").text
        self.assertIn("Debrecen: 3 °C (hőérzet -1 °C), borult", t)
        self.assertIn("Open-Meteo", t)
        self.assertIn("ma:", self.a.handle("milyen idő lesz a héten").text.lower())
        self.assertIn("Szeged", self.a.handle("milyen idő van Szegeden?").text)
        self.assertIn("közepes", self.a.handle("levegőminőség").text)
        self.assertIn("NEM hivatalos", self.a.handle("lesz vihar?").text)
        self.assertIn("tavaly", self.a.handle("milyen idő volt tavaly ilyenkor?").text)
        self.assertIn("Mit vegyél fel holnap", self.a.handle("mit vegyek fel holnap?").text)
        self.assertEqual(self.llm.calls if hasattr(self.llm, "calls") else [], [])

    def test_routes(self):
        cases = {"Milyen idő van Debrecenben?": ("weather.now", {"place": "Debrecen"}),
                 "időjárás a Balatonon": ("weather.now", {"place": "Balaton"}),
                 "milyen idő lesz a hétvégén Győrben?": ("weather.forecast", {"when": "hétvége", "place": "Győr"}),
                 "pollen": ("weather.air", {}),
                 "milyen idő volt 2025-07-20-án?": ("weather.history", {"date": "2025-07-20"}),
                 "kell esernyő?": ("weather.outfit", {})}
        for t, (name, args) in cases.items():
            r = self.a.router.route(t)
            self.assertEqual((r.name, r.args), (name, args), t)


class StormTile(unittest.TestCase):
    def setUp(self):
        from alfred.settings import Settings
        from alfred.web import WebServer
        self.a = make([])[0]
        self.a.home = tempfile.mkdtemp()
        self.a.settings = Settings(self.a.store)
        self.net = FakeNet(days(start=self.a.clock().date()))
        self.a.toolbox.storm.http = self.net
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()

    def tearDown(self):
        self.srv.close()

    def test_tile_hidden_by_default_and_limited_without_city(self):
        hub = self.srv.app.tilehub
        self.assertFalse(next(x for x in hub.layout() if x["id"] == "idojarasplusz")["on"])
        t = hub.one("idojarasplusz")
        self.assertEqual(t["state"], "limited")
        self.assertIn("weather.city", t["reason"])
        self.assertEqual(self.net.urls, [])

    def test_overview_card_shares_storm_fetcher(self):
        self.assertIs(self.srv.app.weather(), self.a.toolbox.storm.w)


if __name__ == "__main__":
    unittest.main()
