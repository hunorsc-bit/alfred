"""UI-80 F6: nézetmódok – Jarvis HUD (A3: alapból ez nyílik), Napilap, Beszélgetés-első, Csapatszoba."""
import json
import os
import re
import tempfile
import threading
import unittest
import urllib.parse
import urllib.request

from alfred.registry import Registry
from alfred.roster import owner_of
from alfred.router import Router
from alfred.ui80_agents import AGENTS80
from alfred.ui80_home import H80_JS
from alfred.ui80_modes import M80_CSS, M80_JS, SQUAD80, TEAMS80, route_preview
from alfred.ui80_nav import NAV80
from alfred.ui_en import EN_JS, UI_EN
from alfred.webui import INDEX_HTML
from tests.helpers import make


class _App:
    def __init__(self, a):
        self.alfred = a


class SquadData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        a = make([])[0]
        cls.tb = a.toolbox
        cls.router = Router(Registry(os.path.join(tempfile.mkdtemp(), "agents.d"), cls.tb))

    def test_teams(self):
        """Csapatszoba: 7 fő ügynök csapata + az állandók; minden ügynök pontosan egy csapatban."""
        self.assertEqual(len(TEAMS80), 8)
        ids = [m for t in TEAMS80 for m in t["members"]]
        self.assertEqual(sorted(ids), sorted(a["id"] for a in AGENTS80))

    def test_tasks_shape_and_safety(self):
        """Legfeljebb 4 feladat (A/B/X/Y); romboló nincs; azonnal csak olvasó kérés megy, és az útválasztó is olvasónak látja."""
        for ag, L in SQUAD80.items():
            self.assertLessEqual(len(L), 4, ag)
            for label, text, hint, risk in L:
                self.assertNotEqual(risk, "destructive")
                self.assertNotIn("<", text)
                if hint is None:
                    self.assertEqual(risk, "read")
                    r = self.router.route(text)
                    self.assertEqual(r.kind, "intent", text)
                    try:
                        self.assertEqual(self.tb.get(r.name).risk, "read", text)
                    except Exception as e:                      # a magban kezelt szándék (pl. agent.list): a katalógus kockázata számít
                        self.assertIn("ismeretlen eszköz", str(e))
                    self.assertEqual(owner_of(r.name), ag, text)

    def test_main_agents_have_tasks(self):
        for a in ("pepper", "athena", "chronos", "kassza", "hawkeye", "banner"):
            self.assertTrue(SQUAD80.get(a), a)


class RoutePreview(unittest.TestCase):
    def setUp(self):
        a, *_ = make([])
        self.app = _App(a)
        self.calls = []
        a.router.llm = mock_llm = type("L", (), {"chat": lambda s, *x, **k: self.calls.append(1)})()
        self.mock = mock_llm

    def test_read_and_write(self):
        p = route_preview(self.app, "mutasd a számlasort")
        self.assertEqual((p["kind"], p["tool"], p["agent"], p["risk"]), ("intent", "invoice.queue", "kassza", "read"))
        self.assertEqual(p["agent_name"], "Gecko")
        p = route_preview(self.app, "heti riport")
        self.assertEqual((p["tool"], p["risk"]), ("report.weekly", "write"))

    def test_no_model_and_nothing_runs(self):
        before = self.app.alfred.store.db.execute("SELECT COUNT(*) FROM traces").fetchone()[0] if hasattr(self.app.alfred.store, "db") else None
        route_preview(self.app, "szia, mi újság?")
        route_preview(self.app, "heti riport")
        self.assertEqual(self.calls, [])                                    # modellhívás nincs
        if before is not None:
            self.assertEqual(self.app.alfred.store.db.execute("SELECT COUNT(*) FROM traces").fetchone()[0], before)

    def test_empty_and_long(self):
        self.assertEqual(route_preview(self.app, "   ")["kind"], "empty")
        self.assertIn("kind", route_preview(self.app, "x" * 5000))


class ModesUi(unittest.TestCase):
    def test_wired(self):
        for s in ("w11View('hud80'", "w11View('paper'", "w11View('talk'", "w11View('squad'", "/api/route80"):
            self.assertIn(s, INDEX_HTML)
        self.assertIn(M80_CSS.strip()[:50], INDEX_HTML)

    def test_hud_is_default_start(self):
        """A3 = HUD: hash nélkül a Kijelző mód nyílik, és az Áttekintés menüpont is oda visz."""
        self.assertRegex(INDEX_HTML, r"VIEWS\.some\(v=>v\[0\]==='hud80'\)\?'hud80':'home'")
        it = next(i for m in NAV80 for g in m["groups"] for i in g["items"] if i["id"] == "ma.attekintes")
        self.assertEqual(it["view"], "hud80")
        self.assertEqual([t.get("view") for t in it["tabs"]][:2], ["hud80", "home"])

    def test_same_data_as_home(self):
        """Elfogadás: minden mód ugyanazt az adatot mutatja, mint a főoldal (csempe-gyorsítótár, Rád vár, ügynökállapot)."""
        for s in ("T70.data[id]", "'/api/tiles/'+id", "radItems()", "'/api/agents80'", "h80Q()", "h80RadItem"):
            self.assertIn(s, M80_JS)

    def test_exit_keys(self):
        """Esc kilép (a globális kontroller B gombja Esc-et küld); a Csapatszobában a Vissza (View) gomb lép ki."""
        self.assertIn("e.key==='Escape'", M80_JS)
        self.assertIn("if(e('back'))go('home')", M80_JS)
        self.assertRegex(M80_JS, r"/\^F\(\[1-8\]\)\$/")

    def test_global_pad_yields_in_squad(self):
        self.assertIn("view==='squad')return", INDEX_HTML)

    def test_undo_before_send(self):
        """Író/kimenő kérés: 30 mp-ig visszavonható, előtte semmi nem megy ki; olvasó kérés azonnal megy."""
        send = M80_JS[M80_JS.index("function m80Send("):M80_JS.index("function m80Undo(")]
        self.assertIn("p.risk==='read'", send)
        self.assertIn("30000", send)
        self.assertNotIn("say(", send.split("setInterval")[0].split("m80Dispatch(p.text);return}")[1])

    def test_no_innerhtml(self):
        self.assertNotIn("innerHTML", M80_JS)
        self.assertNotIn("insertAdjacentHTML", M80_JS)

    def test_reduced_motion_and_targets(self):
        self.assertIn("prefers-reduced-motion", M80_CSS)
        self.assertNotIn("transition:all", M80_CSS.replace(" ", ""))

    def test_english(self):
        for k in ("Napilap", "Beszélgetés-első", "Csapatszoba", "Áttekintés küldés előtt", "Visszavonás", "Most történik",
                  "Esc / B: vissza a csempékhez", "Vissza (View) vagy Esc: kilépés", "Reggeli kiadás", "Esti kiadás"):
            self.assertIn(k, UI_EN, k)
        for pat in ("mp múlva", "figyelő friss"):
            self.assertIn(pat, EN_JS)


if __name__ == "__main__":
    unittest.main()
