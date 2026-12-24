"""Audit (2026-12-20): magyar hálózati hibaszöveg, csak-https link, olvasás mód a beállításokon,
üzembe helyezési lista (modul + API + felület), csomagolási szabályok, függőség-verzió."""
import json
import os
import re
import socket
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from unittest import mock

from alfred import uzembe
from alfred.weather import net_error_text

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class NetErrorTest(unittest.TestCase):
    def test_hungarian_no_raw_urlopen(self):
        cases = [
            urllib.error.URLError(socket.gaierror(-3, "Temporary failure in name resolution")),
            urllib.error.URLError(socket.timeout("timed out")),
            urllib.error.HTTPError("https://x", 503, "Service Unavailable", {}, None),
            urllib.error.URLError(ConnectionRefusedError(111, "refused")),
            ValueError("bad json"),
        ]
        out = [net_error_text(e) for e in cases]
        self.assertIn("nincs internet", out[0])
        self.assertIn("időben", out[1])
        self.assertIn("503", out[2])
        self.assertIn("hálózati hiba", out[3])
        self.assertEqual(out[4], "hibás válasz")
        for t in out:
            self.assertNotIn("urlopen", t)
            self.assertNotIn("Errno", t)

    def test_weather_tool_uses_it(self):
        from alfred import weather, storm
        src = ""
        for f in (weather.__file__, storm.__file__):
            with open(f, encoding="utf-8") as fh:
                src += fh.read()
        self.assertNotRegex(src, r"WeatherError\(str\(e\)\)")
        self.assertIn("net_error_text(e)", src)


class UiLinkTest(unittest.TestCase):
    def test_safe_url_https_only(self):
        from alfred.webui import INDEX_HTML
        m = re.search(r"const safeUrl=u=>/(.+?)/i\.test", INDEX_HTML)
        self.assertIsNotNone(m)
        self.assertTrue(m.group(1).startswith(r"^https:\/\/"))
        self.assertNotIn("https?", m.group(1))


class _Srv:
    def __init__(self, a):
        from alfred.web import WebServer
        self.srv = WebServer(a, "127.0.0.1", 0)
        self.srv.start_background()

    def call(self, path, body=None):
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.srv.port, path),
                                     data=None if body is None else json.dumps(body).encode(),
                                     headers={"Authorization": "Bearer " + self.srv.app.token,
                                              "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")


class ReadOnlyTest(unittest.TestCase):
    def test_settings_and_secret_locked_in_readonly(self):
        from tests.helpers import make
        a, *_ = make()
        d = tempfile.mkdtemp()
        with mock.patch.dict(os.environ, {"ALFRED_DATA": d}):
            s = _Srv(a)
            try:
                if getattr(a, "settings", None) is None:
                    self.assertEqual(s.call("/api/settings", {"key": "weather.city", "value": "Pécs"})[0], 404)
                a.read_only = lambda: True
                self.assertEqual(s.call("/api/settings", {"key": "weather.city", "value": "Pécs"})[0],
                                 409 if getattr(a, "settings", None) is not None else 404)
                self.assertEqual(s.call("/api/secret", {"name": "brave.key", "value": "x"})[0], 409)
            finally:
                s.srv.close()


class FakeSettings(dict):
    def get(self, k, default=None):
        return dict.get(self, k, default)


class FakeTb:
    def __init__(self, integ=(), voice=None):
        self.integrations = mock.Mock(status=mock.Mock(return_value=list(integ)))
        self.voice = mock.Mock(status=mock.Mock(return_value=voice or {}))


class FakeAlfred:
    def __init__(self, st, tb=None):
        self.settings, self.toolbox = st, tb or FakeTb()


class UzembeTest(unittest.TestCase):
    def test_empty_machine_not_ready_with_todos(self):
        d = tempfile.mkdtemp()
        with mock.patch.dict(os.environ, {"HOME": d, "USERPROFILE": d}):
            r = uzembe.report(FakeAlfred(FakeSettings()), d, phone={"enabled": False})
        self.assertFalse(r["ready"])
        self.assertEqual(r["needed_total"], 3)
        self.assertEqual(r["needed_ok"], 0)
        keys = [x["key"] for x in r["rows"]]
        for k in ("onboard", "model", "backup", "phone", "telegram", "mail", "calendar", "weather", "voice", "watchers"):
            self.assertIn(k, keys)
        for x in r["rows"]:
            self.assertFalse(x["ok"], x["key"])
            self.assertTrue(x["todo"], x["key"])
            self.assertIn(x["state"], (uzembe.HIANYZIK, uzembe.NINCS))
        self.assertIn("alap 0/3", uzembe.report_text(r))

    def test_configured_rows_are_ready(self):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "backup"))
        open(os.path.join(d, "backup", "alfred-1.db"), "w").close()
        inv = os.path.join(d, "szamlak"); os.makedirs(inv)
        st = FakeSettings({"ui.onboarded": "1", "user.address": "Péter", "telegram.mode": "commands",
                           "telegram.allow": "123", "weather.city": "Pécs", "invoice.watch_dir": inv,
                           "jerome.music_dir": d, "company.name": "Kft",
                           "watch.quicksilver.consent": "1", "watch.falcon.consent": "1", "watch.wong.consent": "1"})
        tb = FakeTb(integ=[{"adapter": "mail", "enabled": True, "secrets": {"mail.password": True}},
                           {"adapter": "ical", "enabled": True, "secrets": {}},
                           {"adapter": "brave", "enabled": True, "secrets": {"brave.key": False}}],
                    voice={"stt": True, "tts": True})
        with mock.patch("alfred.postinstall.load", return_value={"state": "RENDBEN", "at": "2026-12-20T10:00:00"}):
            r = uzembe.report(FakeAlfred(st, tb), d, phone={"enabled": True}, now=time.time())
        self.assertTrue(r["ready"])
        bad = [x["key"] for x in r["rows"] if not x["ok"]]
        self.assertEqual(bad, ["brave"])          # engedélyezve, de a kulcs hiányzik → nem kész
        self.assertEqual(r["ok"], r["total"] - 1)

    def test_old_backup_and_failed_install(self):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "backup"))
        p = os.path.join(d, "backup", "regi.db"); open(p, "w").close()
        old = time.time() - 10 * 86400
        os.utime(p, (old, old))
        with mock.patch("alfred.postinstall.load", return_value={"state": "HIBA", "at": "x"}):
            r = uzembe.report(FakeAlfred(FakeSettings({"ui.onboarded": "1"})), d, phone={})
        rows = {x["key"]: x for x in r["rows"]}
        self.assertFalse(rows["backup"]["ok"])
        self.assertIn("10 napja", rows["backup"]["detail"])
        self.assertFalse(rows["model"]["ok"])
        self.assertEqual(r["needed_ok"], 1)

    def test_no_secret_values_leak(self):
        st = FakeSettings({"telegram.allow": "123"})
        r = uzembe.report(FakeAlfred(st), tempfile.mkdtemp(), phone={})
        self.assertNotIn("123", json.dumps(r, ensure_ascii=False))

    def test_api_deploy(self):
        from tests.helpers import make
        a, *_ = make()
        d = tempfile.mkdtemp()
        with mock.patch.dict(os.environ, {"ALFRED_DATA": d}):
            s = _Srv(a)
            try:
                c, r = s.call("/api/deploy")
                self.assertEqual(c, 200)
                self.assertEqual(r["total"], len(r["rows"]))
                self.assertGreaterEqual(r["total"], 15)
            finally:
                s.srv.close()

    def test_ui_card_safe(self):
        from alfred.uiz1 import Z1_JS
        from alfred.webui import INDEX_HTML
        self.assertIn("/api/deploy", Z1_JS)
        self.assertIn("x-dp", Z1_JS)
        self.assertIn("Üzembe helyezés", INDEX_HTML)
        self.assertNotIn("innerHTML", Z1_JS)


class PackagingTest(unittest.TestCase):
    def _read(self, *p):
        f = os.path.join(ROOT, *p)
        if not os.path.exists(f):                       # a kiadási zipben (git archive) nincs .github / .gitattributes
            self.skipTest(f"nincs a csomagban: {'/'.join(p)}")
        with open(f, encoding="utf-8") as fh:
            return fh.read()

    def test_cryptography_pinned_patched(self):
        req = self._read("app", "requirements-vendor.txt")
        m = re.search(r"^cryptography==(\d+)\.", req, re.M)
        self.assertIsNotNone(m)
        self.assertGreaterEqual(int(m.group(1)), 50)     # 46.x: ismert sérülékenységek (beépített OpenSSL)
        ver = re.search(r"^cryptography==([\d.]+)", req, re.M).group(1)
        self.assertIn("cryptography " + ver, self._read("HARMADIK-FELEK.txt"))

    def test_gitattributes_ships_card_docs_and_crlf(self):
        ga = self._read(".gitattributes")
        self.assertIn("docs/** export-ignore", ga)
        for doc in ("hasznalhatosagi-teszt.md", "akadalymentesseg.md"):
            self.assertIn(f"docs/{doc} -export-ignore", ga)
            self.assertTrue(os.path.isfile(os.path.join(ROOT, "docs", doc)))
        self.assertIn("*.cmd text eol=crlf", ga)

    def test_rerelease_moves_tag(self):
        wf = self._read(".github", "workflows", "kiadas.yml")
        self.assertIn('git tag -f "$TAG" "$GITHUB_SHA"', wf)
        self.assertIn("gh release edit", wf)

    def test_deploy_guide_in_root(self):
        t = self._read("UZEMBE-HELYEZES.txt")
        for s in ("ellenorzes.cmd", "frissites.cmd", "telefon.cmd", "teszt.cmd", "-Vissza", "Uzembe helyezes"):
            self.assertIn(s, t)


if __name__ == "__main__":
    unittest.main()
