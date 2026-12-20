"""6.3 – Áttekintés: három téma, gyors gombok, időjárás (Open-Meteo), összevont menüpontok."""
import json
import re
import tempfile
import unittest
from datetime import datetime, timedelta

from alfred import uiw61, uiw63, weather as W
from alfred.settings import SCHEMA, SettingError
from alfred.webui import INDEX_HTML
from tests.helpers import make
from tests.test_g61 import area_views, registered_views
from tests import test_web

GEO = {"results": [{"name": "Budapest", "latitude": 47.498, "longitude": 19.04}]}
FC = {"current": {"temperature_2m": 2.4, "weather_code": 3, "wind_speed_10m": 11.2},
      "daily": {"time": ["2026-12-11", "2026-12-12", "2026-12-13", "2026-12-14"], "weather_code": [3, 61, 0, 71],
                "temperature_2m_max": [4.1, 6, 3.2, 1], "temperature_2m_min": [-2.2, 0, -1, -4]}}


class FakeNet:
    def __init__(self, fail=False):
        self.urls, self.fail = [], fail

    def __call__(self, url, timeout=8.0):
        self.urls.append(url)
        if self.fail:
            raise OSError("nincs hálózat")
        return json.dumps(GEO if url.startswith(W.GEO_URL) else FC).encode()


class Clock:
    def __init__(self):
        self.t = datetime(2026, 12, 11, 20, 40)

    def __call__(self):
        return self.t


class WeatherTests(unittest.TestCase):
    def mk(self, city="Budapest", net=None, **kw):
        self.net, self.clock, self.city = net or FakeNet(), Clock(), [city]
        return W.Weather(city=lambda: self.city[0], cache_path=tempfile.mkdtemp() + "/w.json", clock=self.clock,
                         http_get=self.net, **kw)

    def test_no_city_no_network_no_fake_data(self):
        w = self.mk(city="")
        w.kick(sync=True)
        self.assertEqual(self.net.urls, [])
        v = w.view()
        self.assertFalse(v["configured"])
        self.assertNotIn("now", v)

    def test_fetch_and_view(self):
        w = self.mk()
        w.kick(sync=True)
        self.assertEqual(len(self.net.urls), 2)
        self.assertTrue(self.net.urls[0].startswith(W.GEO_URL + "?") and "name=Budapest" in self.net.urls[0])
        self.assertIn("latitude=47.498", self.net.urls[1])
        v = w.view()
        self.assertTrue(v["ok"])
        self.assertEqual((v["place"], v["now"]["temp"], v["now"]["text"], v["now"]["kind"]), ("Budapest", 2, "borult", "cloud"))
        self.assertEqual(v["days"][0]["dow"], "Ma")
        self.assertEqual([d["text"] for d in v["days"][1:]], ["gyenge eső", "derült", "gyenge havazás"])
        self.assertEqual(v["age_min"], 0)
        self.assertFalse(v["stale"])

    def test_cache_staleness_and_retry(self):
        w = self.mk()
        w.kick(sync=True)
        self.clock.t += timedelta(minutes=20)
        w.kick(sync=True)
        self.assertEqual(len(self.net.urls), 2)                 # 30 percen belül nincs új lekérés
        self.clock.t += timedelta(minutes=15)
        w.kick(sync=True)
        self.assertEqual(len(self.net.urls), 3)                 # a hely már ismert: csak előrejelzés
        self.assertTrue(self.net.urls[-1].startswith(W.FC_URL))

    def test_city_change_geocodes_again(self):
        w = self.mk()
        w.kick(sync=True)
        self.city[0] = "Debrecen"
        self.assertFalse(w.view()["ok"])                        # a régi város adata nem látszik az újénál
        w.kick(sync=True)
        self.assertTrue(self.net.urls[-2].startswith(W.GEO_URL) and "Debrecen" in self.net.urls[-2])

    def test_error_keeps_old_data_with_age(self):
        w = self.mk()
        w.kick(sync=True)
        self.net.fail = True
        self.clock.t += timedelta(minutes=100)
        w.kick(sync=True)
        v = w.view()
        self.assertTrue(v["ok"])
        self.assertTrue(v["stale"])
        self.assertEqual(v["age_min"], 100)
        self.assertIn("hálózati hiba", v["error"])     # magyar szöveg, nem a nyers kivétel
        n = len(self.net.urls)
        self.clock.t += timedelta(minutes=2)
        w.kick(sync=True)
        self.assertEqual(len(self.net.urls), n)                 # hiba után 5 percig nem próbálja újra

    def test_offline_and_error_without_cache(self):
        w = self.mk(allowed=lambda: False)
        w.kick(sync=True)
        self.assertEqual(self.net.urls, [])
        w2 = self.mk(net=FakeNet(fail=True))
        w2.kick(sync=True)
        v = w2.view()
        self.assertFalse(v["ok"])
        self.assertTrue(v["error"])

    def test_bad_answers_rejected(self):
        class Bad(FakeNet):
            def __call__(self, url, timeout=8.0):
                self.urls.append(url)
                return json.dumps(GEO if url.startswith(W.GEO_URL) else {"current": {"temperature_2m": "meleg"}}).encode()
        w = self.mk(net=Bad())
        self.assertFalse(w.refresh()["ok"])
        self.assertFalse(w.view()["ok"])
        with self.assertRaises(W.WeatherError):
            W._default_get("https://example.com/?x=1")
        self.assertEqual(W.code_text(None), "ismeretlen")

    def test_cache_survives_restart(self):
        w = self.mk()
        w.kick(sync=True)
        w2 = W.Weather(city=lambda: "Budapest", cache_path=w.cache_path, clock=self.clock, http_get=FakeNet())
        self.assertTrue(w2.view()["ok"])

    def test_corrupt_cache_does_not_crash(self):          # 6.3 kódátnézés: hibás „fetched” → elavult, újratölt
        w = self.mk()
        w.d = {"query": "Budapest", "fetched": "szemét"}
        w.kick(sync=True)
        self.assertTrue(self.net.urls)
        self.assertTrue(w.view()["ok"])


class SettingsTests(unittest.TestCase):
    def test_new_settings(self):
        self.assertEqual(SCHEMA["ui.theme"][0], "alap")
        v = SCHEMA["ui.theme"][1]
        self.assertEqual(v("jarvis"), "jarvis")
        with self.assertRaises(SettingError):
            v("piros")
        c = SCHEMA["weather.city"][1]
        self.assertEqual(c("  Szeged "), "Szeged")
        with self.assertRaises(SettingError):
            c("<script>")


class WeatherApiTests(unittest.TestCase):
    setUp, tearDown, req = test_web.WebTests.setUp, test_web.WebTests.tearDown, test_web.WebTests.req

    def test_weather_endpoint_unconfigured(self):
        code, body = self.req("/api/weather")
        self.assertEqual(code, 200)
        self.assertFalse(json.loads(body)["configured"])


class Overview63Tests(unittest.TestCase):
    def test_wired_and_safe(self):
        self.assertIn("function o63Alap(", INDEX_HTML)
        self.assertIn(".o63w.alap{", INDEX_HTML)
        js = uiw63.O63_JS + uiw63.O63_CSS
        self.assertNotIn("innerHTML", js)
        self.assertNotIn("eval(", js)
        self.assertIsNone(re.search(r"https?://(?!www\.w3\.org/2000/svg)", js))
        self.assertIn("newsLink(r,'tt')", js)                # hírlink csak a safeUrl-es úton

    def test_three_themes_and_content(self):
        js = uiw63.O63_JS
        for f in ("o63Alap", "o63Jarvis", "o63Fekete"):
            self.assertIn("function " + f + "(", js)
        alap = js.split("function o63Alap(")[1].split("function o63Jarvis(")[0]
        self.assertIn("UI-80 F8", alap)                 # az Alap-főoldalt a ui80_home rajzolja (F5), a régi törzs kivezetve
        from alfred.ui80_home import H80_JS
        self.assertIn("o63Alap=function(){", H80_JS)
        for f in ("o63Jarvis", "o63Fekete"):
            body = js.split("function " + f + "(")[1].split("\nfunction ")[0]
            self.assertIn("o63Agents()", body)
            self.assertIn("o63News(4)", body)
            self.assertIn("o63Quick(", body)
            self.assertNotIn("o63Weather", body)               # a két téma csak ügynök + hír + gyors gomb

    def test_quick_buttons_route_to_safe_intents(self):
        a = make()[0]
        js = uiw63.O63_JS
        exp = {"kérdezd meg a ChatGPT-t: mi a helyzet?": "oracle.ask", "kutass a weben: ERP": "research.start",
               "reggeli összefoglaló": "brief.morning", "mikor érek rá ma?": "calendar.free", "frissítsd a híreket": "news.refresh"}
        for text, intent in exp.items():
            self.assertIn(text.split(":")[0].split(" mi ")[0], js)
            self.assertEqual(a.router.route(text).name, intent, text)
        self.assertEqual(a.toolbox.tools["oracle.ask"].risk if "oracle.ask" in a.toolbox.tools else "external", "external")

    def test_theme_saved_in_settings(self):
        self.assertIn("xapi('/api/settings',{key:'ui.theme',value:t})", uiw63.O63_JS)
        self.assertIn("s.settings['ui.theme']", uiw63.O63_JS)


class Menu63Tests(unittest.TestCase):
    def test_tasks_moved_to_today(self):
        a = area_views()
        self.assertIn("tasks", a["day"])
        self.assertNotIn("tasks", a["work"])

    def test_every_view_still_in_exactly_one_area(self):
        a = area_views()
        for v in registered_views():
            self.assertEqual(sum(v in s for s in a.values()), 1, v)

    def test_pairs_and_hidden(self):
        js = uiw61.NAV61_JS
        self.assertIn("const PAIR63={calendar:'planner',agents:'team',news:'world'}", js)
        hidden = set(re.findall(r"'([a-z]+)'", js.split("const HIDE63=[")[1].split("]")[0]))
        self.assertEqual(hidden, {"planner", "team", "world", "hud", "universe", "boot", "soon", "ds", "manual"})   # U2: Dizájnrendszer fül; Z2: Kézikönyv (NAV80-ból)
        self.assertIn("mView(a).map(", js)                     # a menü és a „Több” lap a rejtetteket nem mutatja


if __name__ == "__main__":
    unittest.main()
