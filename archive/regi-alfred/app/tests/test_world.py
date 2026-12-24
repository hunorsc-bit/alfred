import json
import os
import tempfile
import unittest
import urllib.error
import urllib.request
from datetime import datetime

from alfred import world
from alfred.world import World, WorldError, parse_usgs, parse_eonet, parse_gdacs, SOURCES
from tests.helpers import make

USGS = json.dumps({"features": [
    {"id": "a", "properties": {"mag": 6.4, "place": "Japán, Honsú", "time": 1764460800000, "url": "https://x/a"},
     "geometry": {"coordinates": [142.1, 38.2, 10.5]}},
    {"id": "b", "properties": {"mag": 4.6, "place": "Chile", "time": 1764464400000},
     "geometry": {"coordinates": [-70.0, -30.0, 50]}},
    {"id": "bad1", "properties": {"mag": 5, "place": "x", "time": 1}, "geometry": {"coordinates": [999, 999]}},
    {"id": "bad2", "properties": {"mag": 5, "place": "x"}, "geometry": {"coordinates": [10, 10]}},
    {"id": "bad3", "properties": {}, "geometry": None}]}).encode()
EONET = json.dumps({"events": [
    {"id": "EONET_1", "title": "Wildfire X", "categories": [{"id": "wildfires"}], "sources": [{"url": "https://s/1"}],
     "geometry": [{"date": "2026-11-29T10:00:00Z", "type": "Point", "coordinates": [-120.5, 36.2]}]},
    {"id": "EONET_2", "title": "Storm Y", "categories": [{"id": "severeStorms"}],
     "geometry": [{"date": "2026-11-28T00:00:00Z", "type": "Polygon", "coordinates": [[[10, 10], [20, 10], [20, 20], [10, 20], [10, 10]]]}]},
    {"id": "EONET_3", "title": "nincs geo", "categories": [], "geometry": []}]}).encode()
GDACS = """<?xml version="1.0"?><rss xmlns:gdacs="http://www.gdacs.org" xmlns:geo="http://www.w3.org/2003/01/geo/wgs84_pos#"><channel>
<item><title>Green EQ</title><link>https://g/1</link><pubDate>Sun, 29 Nov 2026 08:00:00 GMT</pubDate>
<gdacs:eventtype>EQ</gdacs:eventtype><gdacs:eventid>11</gdacs:eventid><gdacs:alertlevel>Orange</gdacs:alertlevel>
<geo:Point><geo:lat>12.5</geo:lat><geo:long>-88.1</geo:long></geo:Point></item>
<item><title>geo nélkül</title><pubDate>Sun, 29 Nov 2026 08:00:00 GMT</pubDate></item></channel></rss>""".encode()
FEEDS = {SOURCES["usgs"]["url"]: USGS, SOURCES["eonet"]["url"]: EONET, SOURCES["gdacs"]["url"]: GDACS}


class Clk:
    def __init__(self, t): self.t = t
    def __call__(self): return self.t


class ParseTests(unittest.TestCase):
    def test_usgs(self):
        it = parse_usgs(USGS)
        self.assertEqual(len(it), 2)
        self.assertEqual((it[0]["sev"], it[0]["type"]), ("high", "földrengés"))
        self.assertEqual(it[1]["sev"], "low")
        self.assertEqual((it[0]["lat"], it[0]["lon"]), (38.2, 142.1))

    def test_eonet(self):
        it = parse_eonet(EONET)
        self.assertEqual([i["type"] for i in it], ["tűz", "vihar"])
        self.assertEqual((it[1]["lat"], it[1]["lon"]), (14.0, 14.0))      # sokszög középpontja

    def test_gdacs(self):
        it = parse_gdacs(GDACS)
        self.assertEqual(len(it), 1)
        self.assertEqual((it[0]["type"], it[0]["sev"], it[0]["lat"]), ("földrengés", "medium", 12.5))

    def test_gdacs_rejects_entities(self):
        bomb = b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><rss><channel><item/></channel></rss>'
        with self.assertRaises(WorldError):
            parse_gdacs(bomb)

    def test_garbage_raises(self):
        for fn in (parse_usgs, parse_eonet):
            with self.assertRaises(Exception):
                fn(b"nem json")

    def test_geo_bounds(self):
        self.assertIsNone(world._ok_geo(100, 0))
        self.assertIsNone(world._ok_geo("x", 0))
        self.assertEqual(world._ok_geo("10", "20"), (10.0, 20.0))


class WorldTests(unittest.TestCase):
    def mk(self, feeds=None, path=None, allowed=None, t=datetime(2026, 11, 30, 9, 0)):
        self.calls = []
        feeds = FEEDS if feeds is None else feeds

        def get(url, timeout=10):
            self.calls.append(url)
            v = feeds[url]
            if isinstance(v, Exception):
                raise v
            return v
        self.clk = Clk(t)
        return World(path, self.clk, get, allowed)

    def test_refresh_and_view(self):
        w = self.mk()
        r = w.refresh()
        self.assertTrue(r["ok"])
        v = w.view()
        self.assertEqual(v["total"], 5)
        self.assertFalse(v["stale"])
        self.assertTrue(all("rel_label" in i and "reliability" in i for i in v["items"]))
        self.assertEqual({i["rel_label"] for i in v["items"]}, {"Műszeres mérés", "Intézményi adat", "Intézményi riasztás (ENSZ/EU)"})
        self.assertEqual([i["ts"] for i in v["items"]], sorted((i["ts"] for i in v["items"]), reverse=True))

    def test_one_source_failure_isolated_and_old_data_kept(self):
        w = self.mk()
        w.refresh()
        self.calls.clear()
        w2 = self.mk({SOURCES["usgs"]["url"]: urllib.error.URLError("nincs net"), SOURCES["eonet"]["url"]: EONET,
                      SOURCES["gdacs"]["url"]: GDACS})
        w2.items, w2.status, w2.fetched = w.items, w.status, w.fetched
        r = w2.refresh()
        self.assertTrue(r["ok"])
        v = w2.view()
        usgs = [i for i in v["items"] if i["source"] == "usgs"]
        self.assertEqual(len(usgs), 2)                                  # a régi adat megmaradt
        self.assertTrue(all(i["stale"] for i in usgs))                  # …de jelölve
        self.assertFalse(next(s for s in v["sources"] if s["id"] == "usgs")["ok"])

    def test_all_fail_keeps_cache_and_not_fresh(self):
        w = self.mk()
        w.refresh()
        fetched = w.fetched
        w.http_get = lambda url, timeout=10: (_ for _ in ()).throw(OSError("offline"))
        r = w.refresh()
        self.assertFalse(r["ok"])
        self.assertEqual(w.fetched, fetched)                            # nem látszik frissnek
        self.assertEqual(w.view()["total"], 5)

    def test_offline_mode_makes_no_calls(self):
        w = self.mk(allowed=lambda: False)
        r = w.refresh()
        self.assertTrue(r["offline"])
        self.assertEqual(self.calls, [])
        self.assertTrue(w.view()["offline"])

    def test_disk_cache_roundtrip(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "x", "world.json")
        w = self.mk(path=p)
        w.refresh()
        w2 = World(p, Clk(datetime(2026, 11, 30, 18, 0)), lambda *a, **k: b"", lambda: False)
        v = w2.view()
        self.assertEqual(v["total"], 5)
        self.assertTrue(v["stale"])                                     # 9 óra: elavult jelzés
        self.assertEqual(v["age_hours"], 9.0)
        self.assertIn("gyorsítótárból", w2.text())

    def test_corrupt_cache_ignored(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "world.json")
        open(p, "w").write("{nem json")
        w = World(p, Clk(datetime(2026, 11, 30)), lambda *a, **k: b"")
        self.assertTrue(w.view()["empty"])

    def test_filters(self):
        w = self.mk()
        w.refresh()
        self.assertEqual(w.view(kind="tűz")["total"], 5)               # total = összes, items = szűrt
        self.assertEqual(len(w.view(kind="tűz")["items"]), 1)
        self.assertEqual(len(w.view(sev="high")["items"]), 1)

    def test_only_fixed_https_urls(self):
        for s in SOURCES.values():
            self.assertTrue(s["url"].startswith("https://"))

    def test_empty_text(self):
        w = self.mk()
        self.assertIn("még üres", w.text())

    def test_never_fresh_without_data(self):
        w = self.mk()
        self.assertTrue(w.view()["stale"])


class WebWorldTests(unittest.TestCase):
    def setUp(self):
        from alfred.web import WebServer
        from alfred.settings import Settings
        a, llm, st, clock = make(["ok"])
        a.settings = Settings(st)
        self.feeds_called = []
        a.world = World(None, clock, lambda url, timeout=10: FEEDS[url], lambda: not a.settings.flag("world.offline"))
        self.a = a
        self.srv = WebServer(a, "127.0.0.1", 0)
        self.srv.start_background()
        self.base = f"http://127.0.0.1:{self.srv.port}"
        self.tok = self.srv.app.token

    def tearDown(self):
        self.srv.close()

    def req(self, path, data=None):
        h = {"Authorization": "Bearer " + self.tok}
        if data is not None:
            h["Content-Type"] = "application/json"
            data = json.dumps(data).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(self.base + path, data=data, headers=h), timeout=10) as r:
                return r.status, json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode() or "{}")

    def test_view_refresh_flow(self):
        self.assertTrue(self.req("/api/world")[1]["empty"])
        code, r = self.req("/api/world/refresh", {})
        self.assertEqual((code, r["ok"]), (200, True))
        v = self.req("/api/world?type=" + urllib.request.quote("földrengés"))[1]
        self.assertEqual(len(v["items"]), 3)

    def test_offline_setting_respected(self):
        self.a.settings.set("world.offline", "1")
        self.assertTrue(self.req("/api/world/refresh", {})[1]["offline"])


if __name__ == "__main__":
    unittest.main()
