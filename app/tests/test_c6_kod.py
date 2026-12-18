"""7.1-C6: code.symbols, code.refs (Steve) · page.snapshot (Scout) · uptime.watch (Banner)."""
import os
import tempfile
import unittest

from alfred import c6tools as C
from alfred.roster import BY_ID, owner_of
from alfred.router_w50 import w50_rules
from alfred.text import fold
from tests.helpers import make

PY = '''"""modul"""
LIMIT = 5


class Reader:
    def parse(self, raw, *rest, strict=False, **kw):
        return helper(raw)


async def fetch(url):
    return Reader().parse(url)


def helper(x):
    return x  # helper itt csak megjegyzésben
'''
JS = "export function add(a, b) { return a + b }\nconst mul = (a, b) => a * b\nclass Box {}\n"


def route(t):
    return w50_rules(t, fold(t))


class Code(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        with open(os.path.join(self.d, "a.py"), "w", encoding="utf-8") as f:
            f.write(PY)
        os.makedirs(os.path.join(self.d, "web"))
        with open(os.path.join(self.d, "web", "b.js"), "w", encoding="utf-8") as f:
            f.write(JS + "add(1, 2)\n")
        os.makedirs(os.path.join(self.d, "node_modules"))
        with open(os.path.join(self.d, "node_modules", "x.js"), "w", encoding="utf-8") as f:
            f.write("function add(){}\n")
        with open(os.path.join(self.d, "rossz.py"), "w", encoding="utf-8") as f:
            f.write("def (:\n")

    def test_symbols_python_and_js(self):
        r = C.symbols(self.d)
        by = {os.path.basename(f["file"]): f["symbols"] for f in r["files"]}
        self.assertEqual([(s["kind"], s["name"], s["line"]) for s in by["a.py"]],
                         [("konstans", "LIMIT", 2), ("osztály", "Reader", 5), ("metódus", "Reader.parse", 6),
                          ("függvény", "fetch", 10), ("függvény", "helper", 14)])
        self.assertEqual(by["a.py"][2]["sig"], "(self, raw, *rest, strict, **kw)")
        self.assertEqual([s["name"] for s in by["b.js"]], ["add", "mul", "Box"])
        self.assertNotIn("x.js", by)                                   # node_modules kimarad
        self.assertEqual([os.path.basename(p) for p in r["syntax_errors"]], ["rossz.py"])

    def test_refs_whole_word_with_definition(self):
        r = C.refs("helper", self.d)
        self.assertEqual(r["total"], 3)
        self.assertEqual([h["line"] for h in r["hits"] if h["def"]], [14])
        self.assertEqual(C.refs("Reader.parse", self.d)["total"], 2)      # a rövid név számít
        self.assertEqual(C.refs("add", self.d)["total"], 2)
        with self.assertRaises(C.C6Error):
            C.refs("a b", self.d)

    def test_blocked_and_missing(self):
        with self.assertRaises(C.C6Error):
            C.symbols(os.path.join(self.d, "nincs"))
        os.makedirs(os.path.join(self.d, ".ssh"))
        with self.assertRaises(C.C6Error):
            C.symbols(os.path.join(self.d, ".ssh"))

    def test_tools_through_handle(self):
        a, *_ = make()
        r = a.handle(f"szimbólumok: {self.d}")
        self.assertIn("Reader.parse(self, raw, *rest, strict, **kw)", r.text)
        r = a.handle(f"hol használom a helper függvényt a {self.d} mappában?")
        self.assertIn("3 előfordulás", r.text)
        self.assertIn("a.py:14  [def]", r.text)


class Uptime(unittest.TestCase):
    def test_states_and_notify(self):
        state = {"up": True}
        sent = []

        def probe(url):
            if not state["up"]:
                raise OSError("időtúllépés")
        p = os.path.join(tempfile.mkdtemp(), "u.json")
        u = C.Uptime(p, probe, notify=lambda t, b: sent.append(t))
        it = u.add("https://pelda.hu", "bolt")
        self.assertTrue(it["up"])
        with self.assertRaises(C.C6Error):
            u.add("http://pelda.hu")
        state["up"] = False
        self.assertEqual(len(u.check_all()), 1)
        self.assertEqual(sent, ["✗ Nem elérhető: bolt"])
        self.assertEqual(u.check_all(), [])                           # nincs újabb váltás → nincs újabb értesítés
        state["up"] = True
        u.check_all()
        self.assertEqual(sent[-1], "✓ Újra elérhető: bolt")
        u2 = C.Uptime(p, probe)                                       # megmarad
        self.assertEqual(u2.items[0]["checks"], 4)
        self.assertIn("50% sikeres", C.uptime_text(u2.items))
        self.assertTrue(u2.remove("bolt"))

    def test_offline_and_limit(self):
        u = C.Uptime(None, lambda url: None, offline=lambda: True)
        with self.assertRaises(C.C6Error):
            u.add("https://pelda.hu")
        u = C.Uptime(None, lambda url: None)
        for i in range(C.MAX_UPTIME):
            u.add(f"https://p{i}.hu")
        with self.assertRaises(C.C6Error):
            u.add("https://tobb.hu")


class Snapshot(unittest.TestCase):
    def test_snapshot_and_compare(self):
        a, *_ = make()
        sc = a.toolbox.scout
        page = {"text": "Alumínium profil 1200 Ft"}
        sc.read = lambda url, js=False, max_chars=8000: {"url": url, "title": "Árlista", "text": page["text"]}
        t = a.toolbox.get("page.snapshot")
        r1 = t.fn(url="https://pelda.hu/arak")
        self.assertTrue(r1["file"].endswith(".md"))
        with open(r1["file"], encoding="utf-8") as f:
            body = f.read()
        self.assertIn("Forrás: https://pelda.hu/arak", body)
        self.assertIn("Idegen tartalom", body)
        self.assertIn("NEM változott", t.fn(url="https://pelda.hu/arak")["text"])
        page["text"] = "Alumínium profil 1350 Ft"
        self.assertIn("VÁLTOZOTT", t.fn(url="https://pelda.hu/arak")["text"])
        self.assertTrue(t.untrusted_output)


class Routing(unittest.TestCase):
    def test_routes(self):
        self.assertEqual(route("szimbólumok: C:\\Projekt\\app").args, {"path": "C:\\Projekt\\app"})
        self.assertEqual(route("hol használom a parse_feed függvényt a C:\\Projekt mappában?").args,
                         {"name": "parse_feed", "path": "C:\\Projekt"})
        self.assertEqual(route("készíts pillanatképet: https://pelda.hu/arak").name, "page.snapshot")
        self.assertEqual(route("figyeld az elérhetőségét: https://pelda.hu (bolt)").args, {"url": "https://pelda.hu", "label": "bolt"})
        self.assertEqual(route("elérhetőség").name, "uptime.watch")
        for t in ("hol használom a pénzt", "hol van a kulcs?", "figyeld ezt az oldalt: https://pelda.hu"):
            r = route(t)
            self.assertFalse(r and r.name in ("code.refs", "uptime.watch"), t)

    def test_owners_and_limits(self):
        self.assertEqual(owner_of("code.refs"), "steve")
        self.assertEqual(owner_of("page.snapshot"), "scout")
        self.assertEqual(owner_of("uptime.watch"), "banner")
        self.assertEqual(owner_of("pkg.import"), "hulk")             # helyet csinált Steve-nél (15-ös korlát)
        for ag in ("steve", "scout", "banner", "hulk"):
            self.assertLessEqual(len(BY_ID[ag].tools), 15, ag)


if __name__ == "__main__":
    unittest.main()
