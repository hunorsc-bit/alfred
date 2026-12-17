"""7.1-C1: Olvasólista (saját RSS) és világhírek – Vision."""
import os
import tempfile
import unittest

from alfred import olvaso
from alfred.roster import BY_ID, owner_of
from alfred.router_w50 import w50_rules
from alfred.text import fold
from tests.helpers import make


def feed(*titles, host="blog.pelda.hu"):
    items = "".join(f"<item><title>{t}</title><link>https://{host}/{i}</link><description>&lt;b&gt;{t} leírás&lt;/b&gt;</description></item>"
                    for i, t in enumerate(titles))
    return f'<?xml version="1.0"?><rss><channel>{items}</channel></rss>'.encode()


class Base(unittest.TestCase):
    def setUp(self):
        self.a, *_ = make()
        self.tb = self.a.toolbox
        self.tb.oracle.online = lambda: True
        self.fetched = []
        self.bodies = {}

        def fetch(u):
            self.fetched.append(u)
            if u in self.bodies:
                return self.bodies[u]
            if any(u == w[0] for w in olvaso.WORLD):
                return feed("Peace talks resume", host="world.example.org")
            raise OSError("nincs hálózat")
        self.tb.news.fetch_url = fetch
        self.tb.news.reader.check = lambda u: {"url": u}
        self.rd = self.tb.reading


class Tools(Base):
    def test_add_needs_approval_and_fetches_once(self):
        self.bodies["https://blog.pelda.hu/feed"] = feed("Python 3.14 újdonságai", "Tavaszi kertészkedés")
        r = self.a.handle("rss: https://blog.pelda.hu/feed Kerti blog")
        self.assertIn("Jóváhagyás kell", r.text)
        self.assertEqual(self.fetched, [])
        r = self.a.handle("igen")
        self.assertIn("Olvasólistához adva: Kerti blog", r.text)
        self.assertIn("2 tétel", r.text)
        self.assertEqual(self.fetched, ["https://blog.pelda.hu/feed"])
        r = self.a.handle("mutasd az olvasólistát")
        self.assertIn("Kerti blog", r.text)
        self.assertIn("Python 3.14 újdonságai", r.text)
        self.assertIn("python", self.a.handle("keress az olvasólistában: python").text.lower())
        self.assertIn("Nincs találat", self.a.handle("keress az olvasólistában: autó").text)

    def test_add_rejects(self):
        with self.assertRaises(olvaso.ReadError):
            self.rd.add("javascript:alert(1)")
        self.bodies["https://x.hu/rss"] = feed("a")
        self.rd.add("https://x.hu/rss")
        with self.assertRaises(olvaso.ReadError):
            self.rd.add("https://x.hu/rss")
        with self.assertRaises(olvaso.ReadError):
            self.rd.add(olvaso.WORLD[0][0])

    def test_add_failed_fetch_keeps_feed(self):
        f = self.rd.add("https://nincs.hu/rss", "Nincs")
        self.assertEqual(f["items"], 0)
        self.assertTrue(f["error"])
        self.assertIn("Nincs ⚠", self.rd.text_list())

    def test_offline(self):
        self.tb.oracle.online = lambda: False
        r = self.a.handle("rss: https://blog.pelda.hu/feed")
        self.assertIn("offline", r.text.lower())
        self.assertEqual(self.rd.feeds, [])

    def test_world_via_news_refresh(self):
        self.assertIn("Még nincs letöltött világhír", self.a.handle("világhírek").text)
        r = self.a.handle("frissítsd a híreket")
        self.assertIn("nemzetközi hírforrás", r.text)
        self.assertIn("BBC World", r.text)
        self.a.handle("igen")
        for u, _ in olvaso.WORLD:
            self.assertIn(u, self.fetched)
        r = self.a.handle("világhírek")
        self.assertIn("Peace talks resume", r.text)
        self.assertIn("Nincs világhír", self.a.handle("világhírek: Ukrajna").text)

    def test_persist(self):
        p = os.path.join(tempfile.mkdtemp(), "olvasolista.json")
        rd = olvaso.Reading(self.tb.news, p)
        self.bodies["https://blog.pelda.hu/feed"] = feed("Első")
        rd.add("https://blog.pelda.hu/feed", "B")
        rd2 = olvaso.Reading(self.tb.news, p)
        self.assertEqual(rd2.feeds[0]["name"], "B")
        self.assertEqual(rd2.list_items()[0]["title"], "Első")
        with open(p, "w") as f:
            f.write("{rossz")
        self.assertEqual(olvaso.Reading(self.tb.news, p).feeds, [])

    def test_html_stripped(self):
        self.bodies["https://blog.pelda.hu/feed"] = feed("&lt;script&gt;x&lt;/script&gt;Cím")
        self.rd.add("https://blog.pelda.hu/feed")
        t = self.rd.list_items()[0]
        self.assertNotIn("<", t["title"] + t["summary"])


class Wiring(Base):
    def test_routes(self):
        cases = {"rss: https://a.hu/feed Blog": ("rss.add", {"url": "https://a.hu/feed", "name": "Blog"}),
                 "add hozzá az olvasólistához: https://a.hu/rss.xml": ("rss.add", {"url": "https://a.hu/rss.xml"}),
                 "olvasólista": ("rss.list", {}), "keress az olvasólistában: AI": ("rss.search", {"query": "AI"}),
                 "világhírek": ("news.world", {}), "mi történt a világban?": ("news.world", {}),
                 "világhírek: Gáza": ("news.world", {"query": "Gáza"})}
        for t, (name, args) in cases.items():
            r = w50_rules(t, fold(t))
            self.assertEqual((r.name, r.args), (name, args), t)
        t = "kövesd ezt a csatornát: https://example.com/rss.xml"
        self.assertIsNone(w50_rules(t, fold(t)))

    def test_owner_and_limit(self):
        for n in ("rss.add", "rss.list", "rss.search", "news.world"):
            self.assertEqual(owner_of(n), "sherlock")
        self.assertLessEqual(len(BY_ID["sherlock"].tools), 15)
        self.assertEqual(self.tb.tools["rss.add"].risk, "external")
        self.assertTrue(self.tb.tools["news.world"].untrusted_output)

    def test_tile(self):
        from alfred.tiles import TileLimited, _olvasolista

        class Ctx:
            alfred = self.a
        with self.assertRaises(TileLimited) as c:
            _olvasolista(Ctx)
        self.assertIn("nincs saját csatornád", c.exception.reason)
        self.bodies["https://blog.pelda.hu/feed"] = feed("Egy", "Kettő")
        self.rd.add("https://blog.pelda.hu/feed", "Blog")
        d = _olvasolista(Ctx)
        self.assertEqual(d["feeds"], 1)
        self.assertEqual(len(d["items"]), 2)
        self.assertEqual(set(d["items"][0]), {"title", "link", "feed", "ago"})
