"""7.0-A (A1–A3): csempe-szerződés, állapotok, hibaelszigetelés, elrendezés, végpontok."""
import json
import tempfile
import unittest
import urllib.error
import urllib.request

from alfred.settings import Settings, SettingError
from alfred.tiles import Tile, TileHub, TileLimited, default_tiles, parse_layout
from alfred.web import WebServer
from tests.helpers import make


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def ok_tile(tid="a", agent="alfred", calls=None, **kw):
    def f(ctx):
        if calls is not None:
            calls.append(tid)
        return {"v": 1}
    return Tile(tid, "A", "A", agent, "helyi", 60, f, **kw)


class TileContractTests(unittest.TestCase):
    def test_contract_validation(self):
        with self.assertRaises(ValueError):
            Tile("x1", "X", "X", "alfred", "felhő", 60, lambda c: {})
        with self.assertRaises(ValueError):
            Tile("x1", "X", "X", "alfred", "helyi", 60, lambda c: {}, ("3x3",), "3x3")
        with self.assertRaises(ValueError):
            Tile("x1", "X", "X", "alfred", "helyi", 60, lambda c: {}, ("1x1",), "2x1")
        with self.assertRaises(ValueError):
            Tile("x1", "X", "X", "alfred", "helyi", 1, lambda c: {})
        with self.assertRaises(ValueError):
            TileHub(None, [ok_tile("a"), ok_tile("a")])

    def test_states_ok_limited_sleeping_error(self):
        def lim(ctx):
            raise TileLimited("nincs beállítva", {"part": 1})

        def boom(ctx):
            raise RuntimeError("elromlott")
        hub = TileHub(None, [
            ok_tile("ok"),
            Tile("lim", "L", "L", "alfred", "helyi", 60, lim),
            Tile("err", "E", "E", "alfred", "helyi", 60, boom),
            ok_tile("alszik", agent="alvo"),                  # ideiglenes alvó ügynök (Thor 9.0 óta ébren)
            ok_tile("sajat", sleep_reason="még nincs megvalósítva"),
            Tile("rossz", "R", "R", "alfred", "helyi", 60, lambda c: [1, 2]),
        ])
        o = hub.one("ok")
        self.assertEqual((o["state"], o["label"], o["data"]), ("ok", "KÉSZ", {"v": 1}))
        o = hub.one("lim")
        self.assertEqual((o["state"], o["label"], o["reason"], o["data"]), ("limited", "KORLÁTOZVA", "nincs beállítva", {"part": 1}))
        o = hub.one("err")
        self.assertEqual((o["state"], o["label"]), ("error", "HIBA"))
        self.assertIn("elromlott", o["reason"])
        self.assertIsNone(o["data"])
        from tests.helpers import sleeping_agent
        with sleeping_agent():
            o = hub.one("alszik")
        self.assertEqual((o["state"], o["label"]), ("sleeping", "ALSZIK"))
        self.assertIn("Alvó", o["reason"])
        self.assertEqual(hub.one("sajat")["reason"], "még nincs megvalósítva")
        self.assertEqual(hub.one("rossz")["state"], "error")
        with self.assertRaises(KeyError):
            hub.one("nincs")

    def test_sleeping_tile_never_fetches(self):
        calls = []
        from tests.helpers import sleeping_agent
        hub = TileHub(None, [ok_tile("z", agent="alvo", calls=calls)])
        with sleeping_agent():
            hub.one("z")
        self.assertEqual(calls, [])

    def test_cache_and_error_retry(self):
        calls, clk, n = [], Clock(), {"i": 0}

        def flaky(ctx):
            n["i"] += 1
            if n["i"] == 1:
                raise OSError("átmeneti")
            return {"i": n["i"]}
        hub = TileHub(None, [ok_tile("a", calls=calls), Tile("f", "F", "F", "alfred", "helyi", 600, flaky)], clock=clk)
        hub.one("a"); hub.one("a")
        self.assertEqual(len(calls), 1)
        clk.t += 61
        self.assertEqual(hub.one("a")["age_s"], 0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(hub.one("a", force=True)["state"], "ok")
        self.assertEqual(len(calls), 3)
        self.assertEqual(hub.one("f")["state"], "error")
        clk.t += 10
        self.assertEqual(hub.one("f")["state"], "error")       # a hiba is gyorsítótárban – nem kalapál
        clk.t += 25
        self.assertEqual(hub.one("f")["state"], "ok")          # 30 mp után újrapróbál

    def test_limited_retries_soon(self):                     # 6.3 kódátnézés: a KORLÁTOZOTT állapot se ragadjon 5 percig
        n = {"i": 0}

        def lim(ctx):
            n["i"] += 1
            if n["i"] == 1:
                raise TileLimited("még nincs betöltött hír", {})
            return {"i": n["i"]}
        clk = Clock()
        hub = TileHub(None, [Tile("h", "H", "H", "alfred", "helyi", 300, lim)], clock=clk)
        self.assertEqual(hub.one("h")["state"], "limited")
        clk.t += 31
        self.assertEqual(hub.one("h")["state"], "ok")

    def test_error_isolation_in_list(self):
        def boom(ctx):
            raise ValueError("x")
        hub = TileHub(None, [Tile("b", "B", "B", "alfred", "helyi", 60, boom), ok_tile("a")])
        self.assertEqual(hub.one("b")["state"], "error")
        self.assertEqual(hub.one("a")["state"], "ok")
        lv = hub.list_view()
        st = {t["id"]: t["state"] for t in lv["tiles"]}
        self.assertEqual(st, {"b": "error", "a": "ok"})

    def test_default_tiles_are_valid_and_owned(self):
        from alfred.roster import BY_ID
        ts = default_tiles()
        self.assertEqual(len({t.id for t in ts}), len(ts))
        from alfred.tiles80 import FUTURE
        for t in ts:
            self.assertTrue(t.title_en)
            if t.id.startswith("w-"):                 # UI-80 ügynök-widget: alvó/„hamarosan” ügynöké is lehet, de alapból rejtett
                self.assertFalse(t.on, t.id)
                self.assertTrue(t.agent in BY_ID or t.agent in FUTURE, t.id)
                continue
            self.assertIn(t.agent, BY_ID)
            self.assertTrue(BY_ID[t.agent].active, t.id)


class LayoutTests(unittest.TestCase):
    def setUp(self):
        self.a = make([])[0]
        self.s = Settings(self.a.store)
        self.hub = TileHub(None, [ok_tile("a", sizes=("1x1", "2x1")), ok_tile("b"), ok_tile("c", on=False)], settings=self.s)

    def test_default_layout(self):
        self.assertEqual(self.hub.layout(), [{"id": "a", "size": "1x1", "on": True}, {"id": "b", "size": "1x1", "on": True},
                                             {"id": "c", "size": "1x1", "on": False}])

    def test_save_and_merge(self):
        lay = self.hub.save_layout([{"id": "c", "size": "1x1", "on": True}, {"id": "a", "size": "2x1", "on": False}])
        self.assertEqual([x["id"] for x in lay], ["c", "a", "b"])          # az új/kimaradt csempe a végére
        self.assertEqual(lay[1], {"id": "a", "size": "2x1", "on": False})
        self.assertEqual(json.loads(self.s.get("ui.tiles"))[0]["id"], "c")

    def test_save_rejects_bad_input(self):
        for bad in ([{"id": "nincs"}], [{"id": "b", "size": "2x1"}], [{"id": "a"}, {"id": "a"}], [{"id": "a", "on": "igen"}],
                    [{"id": "A B"}], "nem json", {"id": "a"}, [1]):
            with self.assertRaises(ValueError, msg=repr(bad)):
                self.hub.save_layout(bad)
        self.assertEqual(self.s.get("ui.tiles"), "[]")

    def test_stale_saved_layout_is_tolerated(self):
        self.s.set("ui.tiles", json.dumps([{"id": "torolt", "size": "1x1", "on": True}, {"id": "b", "size": "2x2", "on": True}]))
        lay = self.hub.layout()
        self.assertEqual([x["id"] for x in lay], ["b", "a", "c"])
        self.assertEqual(lay[0]["size"], "1x1")                           # nem megengedett méret → alapméret

    def test_setting_validator(self):
        with self.assertRaises(SettingError):
            self.s.set("ui.tiles", "[{\"id\": \"a\", \"size\": \"9x9\"}]")
        self.assertEqual(self.s.set("ui.tiles", ""), "[]")
        self.assertEqual(parse_layout(None), [])


class TileWebTests(unittest.TestCase):
    def setUp(self):
        self.a = make([])[0]
        self.a.home = tempfile.mkdtemp()
        self.a.settings = Settings(self.a.store)
        self.srv = WebServer(self.a, "127.0.0.1", 0)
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
        r = urllib.request.Request(self.base + path, data=data, headers=h)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode())

    def test_list_and_each_default_tile(self):
        code, d = self.req("/api/tiles")
        self.assertEqual(code, 200)
        ids = [t["id"] for t in d["tiles"]]
        self.assertEqual(ids, [x["id"] for x in d["layout"]])
        for tid in ids:
            code, t = self.req("/api/tiles/" + tid)
            self.assertEqual(code, 200, tid)
            self.assertIn(t["state"], ("ok", "limited", "sleeping", "error"), tid)
            self.assertNotEqual(t["state"], "error", (tid, t["reason"]))
        self.assertEqual(self.req("/api/tiles/idojaras")[1]["state"], "limited")   # nincs város beállítva
        self.assertEqual(self.req("/api/tiles/napom")[1]["state"], "ok")

    def test_hatter_tile(self):                               # 7.0-A5: Háttérmunkák – valós adat, valós üres állapot
        code, t = self.req("/api/tiles/hatter")
        self.assertEqual((code, t["state"]), (200, "ok"))
        self.assertEqual(t["data"]["counts"]["all"], 0)
        self.assertEqual(t["data"]["jobs"], [])
        fg = self.a.toolbox.forge
        fg.add("reggeli hírek", "news.top", "naponta 7:00")
        fg.add("rossz", "task.list", "naponta 8:00")
        fg.db.execute("UPDATE forge_jobs SET last_run='2026-01-01T07:00:00', last_ok=0 WHERE name='rossz'")
        fg.db.commit()
        self.srv.app.tilehub.cache.clear()
        d = self.req("/api/tiles/hatter")[1]["data"]
        self.assertEqual((d["counts"]["all"], d["counts"]["failed"]), (2, 1))
        self.assertEqual(d["jobs"][0]["name"], "rossz")                 # a hibás elöl
        self.a.settings.set("forge.enabled", "0")
        self.srv.app.tilehub.cache.clear()
        t = self.req("/api/tiles/hatter")[1]
        self.assertEqual(t["state"], "limited")
        self.assertIn("forge.enabled", t["reason"])

    def test_unknown_404_and_error_isolated(self):
        self.assertEqual(self.req("/api/tiles/nincs-ilyen")[0], 404)

        def boom(ctx):
            raise RuntimeError("x")
        self.srv.app.tilehub.add(Tile("rossz", "R", "R", "alfred", "helyi", 60, boom))
        self.assertEqual(self.req("/api/tiles/rossz")[1]["state"], "error")
        self.assertEqual(self.req("/api/tiles/napom")[1]["state"], "ok")
        self.assertEqual(self.req("/api/tiles")[0], 200)

    def test_layout_post_and_read_only_409(self):
        code, d = self.req("/api/tiles/layout", {"layout": [{"id": "hirek", "size": "2x2", "on": True}]})
        self.assertEqual(code, 200)
        self.assertEqual(d["layout"][0], {"id": "hirek", "size": "2x2", "on": True})
        self.assertEqual(self.req("/api/tiles")[1]["layout"][0]["id"], "hirek")
        self.assertEqual(self.req("/api/tiles/layout", {"layout": [{"id": "nincs"}]})[0], 400)
        self.assertEqual(self.req("/api/tiles/layout", {})[0], 400)          # hiányzó kulcs nem nullázza az elrendezést
        self.a.settings.set("mode.readonly", "1")
        code, d = self.req("/api/tiles/layout", {"layout": []})
        self.assertEqual(code, 409)
        self.assertEqual(self.req("/api/tiles")[0], 200)                       # olvasni szabad
        self.assertEqual(self.req("/api/tiles/napom")[0], 200)


if __name__ == "__main__":
    unittest.main()


class TileUiTests(unittest.TestCase):
    """A4: a csemperács a lapon van, nem használ innerHTML-t, és minden felirata angolul is megvan."""

    def test_page_has_grid_and_en_labels(self):
        import re
        from alfred import uiw70
        from alfred.ui_en import UI_EN
        from alfred.webui import INDEX_HTML as html
        for k in ("t70Refresh", "/api/tiles/layout", "Csempék szerkesztése", ".t70-2x2"):
            self.assertIn(k, html)
        self.assertNotIn("innerHTML", uiw70.T70_JS)
        for s in ("Csempék szerkesztése", "Elrejt", "Rejtett csempék", "Alaphelyzet", "Kész", "Újra", "Csempék betöltése…",
                  "Minden csempe el van rejtve.", "NINCS ADAT"):
            self.assertIn(s, UI_EN, s)
        for t in default_tiles():
            self.assertTrue(re.fullmatch(r"[a-z0-9_-]{1,30}", t.id))
            if t.id.startswith("w-"):                 # közös W80-megjelenítő (ui80_widgets.w80R) kapja meg
                continue
            from alfred.ui80_home import H80_JS       # UI-80 F5: az új főoldali csempék megjelenítője
            self.assertIn(t.id + "(", (uiw70.T70_JS + H80_JS).replace(" ", ""), "nincs felülete: " + t.id)
