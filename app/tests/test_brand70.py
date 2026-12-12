"""7.0 arculat: a medve-logó minden formátumban, valódi fájlként, biztonságosan kiszolgálva."""
import json
import os
import struct
import tempfile
import unittest
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

from alfred.web import WebServer
from alfred.webui import BRAND_DIR, MANIFEST, INDEX_HTML
from tests.helpers import make

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATES = ("kesz", "dolgozik", "jovahagyasra-var", "riasztas", "nem-fut")


def png_size(path):
    raw = open(path, "rb").read(32)
    assert raw[:8] == b"\x89PNG\r\n\x1a\n", path
    return struct.unpack(">II", raw[16:24])


def ico_sizes(path):
    raw = open(path, "rb").read()
    assert raw[:4] == b"\x00\x00\x01\x00", path
    n = int.from_bytes(raw[4:6], "little")
    return sorted((raw[6 + 16 * i] or 256) for i in range(n))


class BrandFileTests(unittest.TestCase):
    def test_raster_sizes(self):
        for name, size in [("favicon-16.png", 16), ("favicon-32.png", 32), ("ikon-192.png", 192), ("ikon-512.png", 512),
                           ("ikon-maskable-512.png", 512), ("apple-touch-icon.png", 180), ("logo-feher-1024.png", 1024),
                           ("logo-fekete-1024.png", 1024)]:
            self.assertEqual(png_size(os.path.join(BRAND_DIR, name)), (size, size), name)
        self.assertEqual(png_size(os.path.join(BRAND_DIR, "betolto-sotet.png")), (1600, 1000))
        self.assertEqual(png_size(os.path.join(BRAND_DIR, "betolto-vilagos.png")), (1600, 1000))

    def test_ico_files(self):
        self.assertEqual(ico_sizes(os.path.join(BRAND_DIR, "favicon.ico")), [16, 32, 48])
        for st in STATES:
            sz = ico_sizes(os.path.join(BRAND_DIR, f"talca-{st}.ico"))
            self.assertIn(16, sz)
            self.assertIn(32, sz)
        if os.path.exists(os.path.join(ROOT, "alfred.ico")):
            for ico in ("alfred.ico", "alfred-frissites.ico"):
                sz = ico_sizes(os.path.join(ROOT, ico))
                for s in (16, 24, 32, 48, 256):
                    self.assertIn(s, sz, ico)

    def test_svgs_are_clean_vectors(self):
        svgs = [f for f in os.listdir(BRAND_DIR) if f.endswith(".svg")]
        for need in ("logo.svg", "logo-fekete.svg", "logo-feher.svg", "jel.svg", "ikon.svg", "ugynok.svg",
                     "betolto-sotet.svg", "betolto-vilagos.svg") + tuple(
                f"valtozat-{i}-{n}.svg" for i, n in enumerate(
                    ("classic-outline", "bold-silhouette", "circular-emblem", "negative-space", "minimal-tech"), 1)):
            self.assertIn(need, svgs)
        for f in svgs:
            txt = open(os.path.join(BRAND_DIR, f), encoding="utf-8").read()
            root = ET.fromstring(txt)
            self.assertTrue(root.tag.endswith("svg"), f)
            self.assertIn("viewBox", root.attrib, f)
            low = txt.lower()
            for bad in ("<script", "href=", "http://", "https://", "<image", "onload"):
                self.assertNotIn(bad, low.replace("http://www.w3.org/2000/svg", ""), f)

    def test_ascii_logo(self):
        txt = open(os.path.join(BRAND_DIR, "ascii.txt"), encoding="ascii").read()
        lines = txt.rstrip("\n").split("\n")
        self.assertGreaterEqual(len(lines), 10)
        self.assertLessEqual(max(map(len, lines)), 44)

    def test_tray_uses_brand_icons(self):
        p = os.path.join(ROOT, "alfred-tray.ps1")
        if not os.path.exists(p):
            self.skipTest("a csomag gyökere nincs meg")
        t = open(p, encoding="utf-8-sig").read()
        self.assertIn("app\\alfred\\brand\\talca-", t)
        for st in STATES:
            self.assertIn(f"LoadIcon '{st}'", t)

    def test_manifest_and_page(self):
        m = json.loads(MANIFEST)
        got = {(i["sizes"], i.get("purpose")) for i in m["icons"]}
        for need in (("192x192", "any"), ("512x512", "any"), ("512x512", "maskable"), ("any", "any")):
            self.assertIn(need, got)
        for i in m["icons"]:
            self.assertTrue(os.path.exists(os.path.join(BRAND_DIR, i["src"].split("/")[-1])), i["src"])
        for k in ("/brand/favicon-16.png", "/brand/favicon-32.png", "/brand/apple-touch-icon.png", "/brand/logo-feher.svg"):
            self.assertIn(k, INDEX_HTML)


class BrandWebTests(unittest.TestCase):
    def setUp(self):
        self.a = make([])[0]
        self.a.home = tempfile.mkdtemp()
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()
        self.base = f"http://127.0.0.1:{self.srv.port}"

    def tearDown(self):
        self.srv.close()

    def get(self, path):
        try:
            with urllib.request.urlopen(self.base + path, timeout=10) as r:
                return r.status, r.headers.get("Content-Type"), r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers.get("Content-Type"), e.read()

    def test_public_brand_files(self):
        code, ct, body = self.get("/brand/ikon.svg")
        self.assertEqual((code, ct), (200, "image/svg+xml"))
        self.assertIn(b"<svg", body)
        code, ct, body = self.get("/favicon.ico")
        self.assertEqual((code, ct, body[:4]), (200, "image/x-icon", b"\x00\x00\x01\x00"))
        self.assertEqual(self.get("/brand/ikon-192.png")[:2], (200, "image/png"))

    def test_only_brand_files(self):
        for p in ("/brand/ascii.txt", "/brand/../web.py", "/brand/..%2Fweb.py", "/brand/nincs.svg", "/brand/", "/brand/LOGO.svg"):
            self.assertEqual(self.get(p)[0], 404, p)
        self.assertEqual(self.get("/api/state")[0], 401)               # a többi továbbra is belépéshez kötött


if __name__ == "__main__":
    unittest.main()
