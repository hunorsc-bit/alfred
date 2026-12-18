"""UI-80 F5: főoldal – Alfréd dashboard (parancssor, gyorsgombok, alap csemperend, Figyelők, Levelek, hu/en)."""
import os
import re
import tempfile
import unittest
from datetime import datetime, timedelta
from unittest import mock

from alfred import tiles
from alfred.registry import Registry
from alfred.roster import owner_of
from alfred.router import Router
from alfred.settings import Settings
from alfred.tiles import TileHub, TileLimited, default_tiles
from alfred.ui80_agents import AGENTS80, WATCH, watchers
from alfred.ui80_home import H80_CSS, H80_JS, QUICK80, QUICK80_DEFAULT, parse_quick
from alfred.ui_en import EN_JS, UI_EN
from alfred.webui import INDEX_HTML
from tests.helpers import make

FILL = {"level": "Péternek a holnapi találkozóról", "ajanlat": "10 doboz papír jövő hétre", "kutatas": "napelemes töltők",
        "emlek": "holnap 9-kor, hogy hívjam Pétert", "szoveg": "a csomag holnap érkezik", "pc": "a jegyzettömböt",
        "teendo": "számla befizetése péntekig", "kiadas": "4500 Ft étterem", "angol": "jó reggelt",
        "kod": "összefűzi az Excel-fájlokat"}


class Ctx:
    def __init__(self, a):
        self.alfred = a

    def state(self):
        return {"pending": None}

    def team(self):
        from alfred.roster import Team
        if getattr(self.alfred, "team", None) is None:
            self.alfred.team = Team(self.alfred)
        return self.alfred.team


class QuickCatalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        a = make([])[0]
        cls.tb = a.toolbox
        cls.router = Router(Registry(os.path.join(tempfile.mkdtemp(), "agents.d"), cls.tb))

    def test_each_button_reaches_its_agent(self):
        """A gyorsgomb ügynöke nem díszlet: a valódi útválasztó ugyanahhoz az ügynökhöz küldi a mondatot."""
        for k, (label, ag, text, hint) in QUICK80.items():
            r = self.router.route(text + FILL.get(k, ""))
            self.assertEqual(r.kind, "intent", k)
            self.assertEqual(owner_of(r.name), ag, (k, r.name))

    def test_direct_send_is_read_only(self):
        """Súgó nélkül azonnal küld – ez csak olvasó kérésnél megengedett; ami ír, előtölt és megáll."""
        for k, (label, ag, text, hint) in QUICK80.items():
            if hint is None:
                r = self.router.route(text)
                self.assertEqual(self.tb.get(r.name).risk, "read", k)

    def test_catalog_shape(self):
        ids = {a["id"] for a in AGENTS80}
        for k, v in QUICK80.items():
            self.assertRegex(k, r"^[a-z]{2,20}$")
            self.assertEqual(len(v), 4)
            self.assertIn(v[1], ids)
        self.assertEqual(len(QUICK80_DEFAULT), 8)
        self.assertEqual(len(set(QUICK80_DEFAULT)), 8)
        self.assertTrue(set(QUICK80_DEFAULT) <= set(QUICK80))

    def test_parse_quick(self):
        self.assertEqual(parse_quick(""), [])
        self.assertEqual(parse_quick('["pc","level"]'), ["pc", "level"])
        for bad in ('["pc","pc"]', '["nincs"]', "nem json", '{"a":1}', str(list(QUICK80)[:9]).replace("'", '"')):
            with self.assertRaises(ValueError, msg=bad):
                parse_quick(bad)

    def test_setting_validated(self):
        st = Settings(make([])[0].store)
        st.set("ui.quick80", '["pc","szamla"]')
        self.assertEqual(parse_quick(st.get("ui.quick80")), ["pc", "szamla"])
        with self.assertRaises(ValueError):
            st.set("ui.quick80", '["level","level"]')
        with self.assertRaises(ValueError):
            st.set("ui.quick80", '["rm"]')


class HomeTiles(unittest.TestCase):
    def setUp(self):
        self.a = make([])[0]
        self.a.home = tempfile.mkdtemp()
        self.hub = TileHub(Ctx(self.a), settings=Settings(self.a.store))

    def test_default_layout(self):
        """Terv 6.6: Rád vár 2×2, Ügynökök most 2×1, Napom, Időjárás, Árfolyam, Levelek, Figyelők 2×1 – a ritkábbak alapból ki."""
        lay = self.hub.layout()
        on = [(x["id"], x["size"]) for x in lay if x["on"]]
        self.assertEqual(on[:7], [("radvar", "2x2"), ("ugynokok", "2x1"), ("napom", "1x1"), ("idojaras", on[3][1]),
                                  ("arfolyam", "1x1"), ("levelek", "1x1"), ("figyelok", "2x1")])
        off = {x["id"] for x in lay if not x["on"]}
        self.assertTrue({"naptar", "teendok", "emlekeztetok", "szokasok", "naplo", "kihivni", "hatter", "hirterkep"} <= off)

    def test_levelek_is_limited_honestly(self):
        """Quicksilver még nincs: a Levelek csempe soha nem mutat kitalált levelet, csak a postafiók valós állapotát."""
        t = self.hub.one("levelek")
        self.assertEqual(t["state"], "limited")
        self.assertIn("postafiók", t["reason"])
        self.assertFalse(t["data"]["configured"])
        with mock.patch.object(self.a.toolbox, "mail", mock.Mock(configured=lambda: True), create=True):
            with self.assertRaises(TileLimited) as cm:
                tiles._levelek(Ctx(self.a))
        self.assertTrue(cm.exception.data["configured"])
        self.assertIn("Quicksilver", str(cm.exception.reason))

    def test_one_task_count(self):
        """A teendőszám egy forrásból jön: a Napom és a Teendők csempe ugyanazt mondja."""
        ov = {"counts": {"overdue": 1, "today": 2}, "items": [
            {"id": 1, "type": "task", "title": "a", "bucket": "overdue"}, {"id": 2, "type": "task", "title": "b", "bucket": "today"},
            {"id": 3, "type": "reminder", "title": "c", "bucket": "today"}, {"id": 4, "type": "task", "title": "d", "bucket": "upcoming"}]}
        with mock.patch.object(tiles, "_overview", return_value=ov), mock.patch.object(tiles, "_journal_line", return_value=None):
            n = tiles._napom(Ctx(self.a))["tasks"]
            t = tiles._teendok(Ctx(self.a))
        self.assertEqual(n, {"n": 2, "overdue": 1})
        self.assertEqual((t["n"], t["overdue"]), (n["n"], n["overdue"]))

    def test_agents_now_from_running_request(self):
        d = self.hub.one("ugynokok")
        self.assertEqual(d["state"], "ok", d)
        self.assertEqual(d["data"]["now"], [])

    def test_watchers_states(self):
        """Figyelők: 10 állandó ügynök; a 4 új „hamarosan”; az állapot a Forge valós feladataiból jön."""
        now = self.a.clock()
        iso = lambda d: d.isoformat(timespec="seconds")
        tool = {}
        for name in self.a.toolbox.names() if hasattr(self.a.toolbox, "names") else [t.name for t in self.a.toolbox.all()]:
            tool.setdefault(owner_of(name), name)
        jobs = [
            {"tool": tool["atlas"], "enabled": 1, "last_run": iso(now - timedelta(minutes=5)), "last_ok": 1, "next_run": iso(now + timedelta(minutes=25))},
            {"tool": tool["scout"], "enabled": 1, "last_run": iso(now - timedelta(hours=2)), "last_ok": 1, "next_run": iso(now - timedelta(hours=1))},
            {"tool": tool["ultron"], "enabled": 1, "last_run": iso(now - timedelta(minutes=3)), "last_ok": 0, "next_run": iso(now + timedelta(minutes=27))},
            {"tool": tool["storm"], "enabled": 0, "last_run": None, "last_ok": None, "next_run": None},
        ]
        fg = mock.Mock(jobs=lambda: jobs)
        with mock.patch.object(self.a.toolbox, "forge", fg, create=True):
            w = {x["id"]: x for x in watchers(self.a)}
        self.assertEqual(len(w), 10)
        for x in w.values():
            self.assertIn(x["state"], WATCH)
        for fid in ("quicksilver", "falcon", "wong", "antman"):      # 9.0 (E3): valós állapot – forrás-jóváhagyás nélkül szünetel
            self.assertEqual(w[fid]["state"], "paused")
            self.assertTrue(w[fid]["reason"])
        self.assertEqual(w["atlas"]["state"], "fresh")
        self.assertEqual(w["scout"]["state"], "stale")
        self.assertEqual(w["ultron"]["state"], "error")
        self.assertEqual(w["storm"]["state"], "paused")
        t = self.hub.one("figyelok")
        self.assertEqual(t["state"], "ok", t)
        self.assertEqual(len(t["data"]["items"]), 10)


class HomeUi(unittest.TestCase):
    def test_wired(self):
        for s in ("h80Cmd", "h80QuickRow", "h80Head", "d80-cmd", "d80-src"):
            self.assertIn(s, INDEX_HTML)
        self.assertIn(H80_CSS.strip()[:60], INDEX_HTML)

    def test_no_innerhtml_and_text_only(self):
        self.assertNotIn("innerHTML", H80_JS)
        self.assertNotIn("insertAdjacentHTML", H80_JS)

    def test_selector_is_honest(self):
        """Az „Ügynök:” választó nem kényszerít útvonalat: csak mondatkezdetet és súgót tesz be, a küldés a sima útválasztó."""
        self.assertIn("Az útválasztó a mondat alapján dönt", H80_JS)
        send = H80_JS[H80_JS.index("function h80Send("):H80_JS.index("function h80Cmd(")]
        self.assertIn("say(t)", send)                                 # a beírt mondat megy, változtatás nélkül
        self.assertNotRegex(send, r"H80\.agent\s*\+|\+\s*H80\.agent|AGENT_PREFIX")

    def test_home_strip_moved_and_phone_order(self):
        self.assertRegex(H80_JS, r"w11HomeStrip\s*=\s*function")
        self.assertIn("ag80-path", H80_JS)
        self.assertRegex(H80_CSS, r"\[data-tile=radvar\]\{order:1")
        self.assertRegex(H80_CSS, r"\.d80-cmd\{order:2")
        self.assertRegex(H80_CSS, r"\.d80-q\{order:3")

    def test_theme_tokens(self):
        """A főoldal a témaszíneket használja, nem a régi zöld panelt."""
        self.assertIn("var(--surf)", H80_CSS)
        self.assertNotRegex(H80_CSS, r"#1f3d2b|#2f5d3a|#14532d")

    def test_english(self):
        for k in ("Parancs Alfrédnak", "Ügynök: automatikus", "Gyorsgombok cseréje", "Ügynökök most", "Nincs postafiók",
                  "Minden rendben. Ami a jóváhagyásodra vár, itt jelenik meg.", "friss", "elavult"):
            self.assertIn(k, UI_EN)
        for v in QUICK80.values():
            self.assertIn(v[0], UI_EN, v[0])
            if v[3]:
                self.assertIn(v[3], UI_EN, v[3])
        for pat in ("teendő hátra", "Figyelők: ", "Bekapcsolási útvonal · ", "Jóváhagyásra vár: "):
            self.assertIn(pat, EN_JS)


if __name__ == "__main__":
    unittest.main()
