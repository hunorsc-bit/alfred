"""7.0-B5: Hírtérkép-mini csempe – a 6.3 hírtérkép adatából, top 3 helyszín; hálózatot nem hív."""
import tempfile
import unittest

from alfred.webui import INDEX_HTML
from tests.helpers import make
from tests.test_news63 import sherlock_with


class NewsMiniTile(unittest.TestCase):
    def _hub(self, rows):
        from alfred.settings import Settings
        from alfred.web import WebServer
        self.calls = []
        ns = sherlock_with(rows)
        ns.fetch = lambda u: self.calls.append(u) or b""
        self.a = make([], news=ns)[0]
        self.a.home = tempfile.mkdtemp()
        self.a.settings = Settings(self.a.store)
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()
        self.addCleanup(self.srv.close)
        return self.srv.app.tilehub

    def test_top_three_places(self):
        hub = self._hub([("Orosz dróntámadás Kijevben", "Telex", 10), ("Újabb támadás Kijevben éjjel", "Index", 20),
                         ("Kijevben áramszünet van", "HVG", 30), ("Debrecenben új gyár épül", "Portfolio", 40),
                         ("Debrecenben dugó az M35-ön", "Telex", 50), ("Koncertsorozat indul Bécsben", "Index", 60),
                         ("Szoboszlai gólt lőtt", "Nemzeti Sport", 70), ("Vihar Pécsett", "HVG", 80)])
        self.assertIn("hirterkep", [x["id"] for x in hub.layout()])   # UI-80 F5 (terv 6.6): alapból ki, bekapcsolható
        t = hub.one("hirterkep")
        self.assertEqual(t["state"], "ok", t)
        top = t["data"]["top"]
        self.assertEqual(len(top), 3)
        self.assertEqual((top[0]["name"], top[0]["n"]), ("Kijev", 3))
        self.assertEqual(top[1]["name"], "Debrecen")
        self.assertTrue(top[0]["title"])
        self.assertTrue(top[0]["color"].startswith("#"))
        self.assertEqual(t["data"]["items"], 8)
        self.assertEqual(self.calls, [])                          # nem tölt le semmit

    def test_no_news_limited(self):
        t = self._hub([]).one("hirterkep")
        self.assertEqual(t["state"], "limited")
        self.assertIn("még nincs betöltött hír", t["reason"])

    def test_unplaced_limited(self):
        t = self._hub([("Egy ember beszélt valamiről", "Telex", 5)]).one("hirterkep")
        self.assertEqual(t["state"], "limited")
        self.assertIn("helyszínhez", t["reason"])

    def test_ui_uses_no_innerhtml_and_checks_color(self):
        i = INDEX_HTML.index("hirterkep(d,sz,t)")
        js = INDEX_HTML[i:i + 2000]
        self.assertNotIn("innerHTML", js)
        self.assertIn("#[0-9a-fA-F]{3,8}", js)


if __name__ == "__main__":
    unittest.main()
