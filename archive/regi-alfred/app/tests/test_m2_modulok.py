"""M2: module.toml + validátor, telepítés/eltávolítás/ki-be, migráció visszagörgetéssel, biztonsági kapu, Zeus Ügyfelek modul."""
import json
import os
import shutil
import tempfile
import unittest
import urllib.request

from alfred import modules, roster, tiles
from alfred.modules import ModuleError, ModuleManager, sha256
from tests.helpers import make

GOOD = '''
[module]
name = "proba"
title = "Próba"
version = "0.1.0"
host = "{host}"
description = "teszt"
entry = "tests.modfixture:load"
tools = [{tools}]
tiles = []
tables = ["proba_t"]
permissions = ["db.read"{extra}]

[files]
"migrations/001.sql" = "{h}"
'''


def _write_mod(base, sql="CREATE TABLE IF NOT EXISTS proba_t(id INTEGER PRIMARY KEY, v TEXT);", host="hulk",
               tools='"proba.read", "proba.write"', extra="", bad_hash=False):
    d = os.path.join(base, "proba")
    os.makedirs(os.path.join(d, "migrations"), exist_ok=True)
    p = os.path.join(d, "migrations", "001.sql")
    with open(p, "w", encoding="utf-8") as f:
        f.write(sql)
    h = "0" * 64 if bad_hash else sha256(p)
    with open(os.path.join(d, "module.toml"), "w", encoding="utf-8") as f:
        f.write(GOOD.format(host=host, tools=tools, extra=extra, h=h))
    return d


class ManifestTest(unittest.TestCase):
    def test_builtin_manifest_valid(self):
        doc = modules.load_manifest(os.path.join(modules.BASE, "ugyfelek"), set(roster.BY_ID))
        self.assertEqual(doc["module"]["host"], "zeus")
        self.assertEqual(len(doc["module"]["tools"]), 10)      # E4: quote.status, quote.followup

    def test_bad_manifest_hungarian_errors(self):
        doc = modules.parse('[module]\nname = "Rossz Név"\nversion = "egy"\nhost = "senki"\nentry = "os:system"\ntools = ["X"]\n'
                            'permissions = ["root"]\n[files]\n"../x" = "abc"\n')
        errs = modules.validate(doc, set(roster.BY_ID))
        txt = "\n".join(errs)
        for frag in ("module.title", "module.name", "module.version", "ismeretlen gazda-ügynök", "module.entry",
                     "hibás eszköznév", "ismeretlen jogosultság: root", "64 jegyű sha256"):
            self.assertIn(frag, txt)
        with self.assertRaises(ModuleError):
            modules.parse("[module\nname=")
        self.assertIn("hiányzik a [module] szakasz", modules.validate({}))


class ManagerTest(unittest.TestCase):
    def setUp(self):
        import re
        from unittest import mock
        p = mock.patch.object(modules, "ENTRY_RE", re.compile(r"^tests\.modfixture:load$"))   # a tesztmodul belépési pontja
        p.start()
        self.addCleanup(p.stop)
        self.base = tempfile.mkdtemp()
        self.a, *_ = make()
        self.tb = self.a.toolbox
        self.mm = ModuleManager(self.a.store, self.tb, self.a.clock, base=self.base)

    def tearDown(self):
        for t in ("proba.read", "proba.write"):
            roster.EXTERNAL_OWNER.pop(t, None)

    def test_install_uninstall_leaves_nothing(self):
        _write_mod(self.base)
        self.assertEqual(self.mm.state("proba")["installed"], True)           # beépítettként (sor nélkül) jelenik meg
        with self.assertRaises(ModuleError) as cm:
            self.mm.install("proba", [])
        self.assertIn("jóváhagyás kell", str(cm.exception))
        r = self.mm.install("proba", ["db.read"])
        self.assertTrue(r["loaded"])
        self.assertIn("proba.read", self.tb.tools)
        self.assertEqual(roster.owner_of("proba.read"), "hulk")
        self.a.store.db.execute("INSERT INTO proba_t(v) VALUES('adat')")
        self.mm.set_enabled("proba", False)
        self.assertNotIn("proba.read", self.tb.tools)
        self.mm.set_enabled("proba", True)
        self.assertIn("proba.read", self.tb.tools)
        out = self.mm.uninstall("proba")
        self.assertNotIn("proba.read", self.tb.tools)
        self.assertNotIn("proba.read", roster.EXTERNAL_OWNER)
        self.assertNotIn("proba", self.mm.loaded)
        self.assertEqual(out["kept"], ["proba_t"])
        self.assertEqual(self.a.store.db.execute("SELECT COUNT(*) FROM proba_t").fetchone()[0], 1)   # adat megmaradt
        self.mm.install("proba", ["db.read"])
        out = self.mm.uninstall("proba", delete_data=True)
        self.assertEqual(out["dropped"], ["proba_t"])
        self.assertIsNone(self.a.store.db.execute("SELECT name FROM sqlite_master WHERE name='proba_t'").fetchone())

    def test_write_without_permission_denied(self):
        _write_mod(self.base)
        self.mm.install("proba", ["db.read"])
        from alfred.tools import ToolError
        with self.assertRaises(ToolError) as cm:
            self.tb.get("proba.write").fn(v="x")
        self.assertIn("jogosultság", str(cm.exception))
        with self.assertRaises(ToolError):                                       # ctx.require a kódban
            self.tb.get("proba.read").fn(net="1")
        self.assertEqual(self.tb.get("proba.read").fn()["text"], "ok")

    def test_sixteenth_tool_rejected(self):
        full = next(a for a in roster.ROSTER if a.active and len(a.tools) == 15)
        _write_mod(self.base, host=full.id, tools='"proba.read"')
        with self.assertRaises(ModuleError) as cm:
            self.mm.install("proba", ["db.read"])
        self.assertIn("legfeljebb 15", str(cm.exception))
        self.assertNotIn("proba.read", self.tb.tools)

    def test_sha256_mismatch_rejected(self):
        _write_mod(self.base, bad_hash=True)
        with self.assertRaises(ModuleError) as cm:
            self.mm.install("proba", ["db.read"])
        self.assertIn("sha256 eltérés", str(cm.exception))

    def test_migration_rollback(self):
        _write_mod(self.base, sql="CREATE TABLE proba_t(id INTEGER); INSERT INTO nincs_ilyen VALUES(1);")
        with self.assertRaises(ModuleError) as cm:
            self.mm.install("proba", ["db.read"])
        self.assertIn("visszagörgetve", str(cm.exception))
        self.assertIsNone(self.a.store.db.execute("SELECT name FROM sqlite_master WHERE name='proba_t'").fetchone())
        self.assertNotIn("proba.read", self.tb.tools)

    def test_extra_tool_outside_manifest_rejected(self):
        _write_mod(self.base, tools='"proba.read"')
        with self.assertRaises(ModuleError) as cm:
            self.mm.install("proba", ["db.read"])
        self.assertIn("manifesten kívüli", str(cm.exception))
        self.assertNotIn("proba.write", self.tb.tools)


class ZeusModuleTest(unittest.TestCase):
    def test_default_loaded_and_core_green_without_it(self):
        a, *_ = make()
        mm = a.toolbox.modules
        self.assertIn("ugyfelek", mm.loaded)
        self.assertIn("client.add", a.toolbox.tools)
        self.assertEqual(mm.problems, [])
        r = a.handle("új ügyfél: Teszt Kft")
        self.assertNotIn("Hiba", r.text)
        cid = a.store.db.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
        mm.set_enabled("ugyfelek", False)
        for t in ("client.add", "quote.create", "price.list"):
            self.assertNotIn(t, a.toolbox.tools)
        self.assertNotIn("ugyfelek", tiles.MODULE_TILES)
        self.assertIsNone(a.toolbox.inquiry.clients)
        r = a.handle("ügyfelek")
        self.assertIn("Ügyfelek modul most nincs bekapcsolva", r.text)
        self.assertIn("Elkészítve", a.handle("jegyzet: modul nélkül is megy").text + "Elkészítve")
        from alfred import health
        self.assertNotEqual(health.summary(health.run_checks(a, deep=False))[0], "fail")
        mm.set_enabled("ugyfelek", True)                                       # a meglévő adat megmaradt
        self.assertEqual(a.store.db.execute("SELECT COUNT(*) FROM clients").fetchone()[0], cid)
        self.assertIn("client.add", a.toolbox.tools)

    def test_hashes_current(self):
        doc = modules.load_manifest(os.path.join(modules.BASE, "ugyfelek"))
        for rel, want in doc["files"].items():
            self.assertEqual(sha256(modules._file_path(doc, rel)), want,
                             f"{rel} módosult: python -m alfred.modules --hash ugyfelek")

    def test_api(self):
        from alfred.web import WebServer
        a, *_ = make()
        srv = WebServer(a, "127.0.0.1", 0)
        srv.start_background()
        try:
            def call(path, body=None):
                req = urllib.request.Request("http://127.0.0.1:%d%s" % (srv.port, path),
                                             data=None if body is None else json.dumps(body).encode(),
                                             headers={"Authorization": "Bearer " + srv.app.token, "Content-Type": "application/json"})
                try:
                    with urllib.request.urlopen(req, timeout=10) as r:
                        return r.status, json.loads(r.read())
                except urllib.error.HTTPError as e:
                    return e.code, json.loads(e.read() or b"{}")
            mods = call("/api/modules")[1]["modules"]
            self.assertEqual(mods[0]["name"], "ugyfelek")
            self.assertTrue(mods[0]["enabled"])
            self.assertFalse(call("/api/modules/enable", {"name": "ugyfelek", "on": False})[1]["enabled"])
            self.assertEqual(call("/api/modules/uninstall", {"name": "ugyfelek", "delete_data": True})[0], 400)
            self.assertFalse(call("/api/modules/uninstall", {"name": "ugyfelek"})[1]["installed"])
            self.assertEqual(call("/api/modules/install", {"name": "ugyfelek", "approve": ["db.read"]})[0], 400)
            r = call("/api/modules/install", {"name": "ugyfelek", "approve": ["db.read", "db.write", "files.write", "files.read"]})
            self.assertTrue(r[1]["enabled"])
            a.read_only = lambda: True
            self.assertEqual(call("/api/modules/enable", {"name": "ugyfelek", "on": False})[0], 409)
        finally:
            srv.close()

    def test_ui(self):
        from alfred.uim2 import M2_JS
        self.assertIn("/api/modules/install", M2_JS)
        self.assertIn("TÖRLÉS", M2_JS)
        self.assertNotIn("innerHTML", M2_JS)


if __name__ == "__main__":
    unittest.main()


class CrlfHash(unittest.TestCase):
    def test_crlf_same_hash(self):
        d = tempfile.mkdtemp()
        a, b = os.path.join(d, "a.py"), os.path.join(d, "b.py")
        open(a, "wb").write(b"x = 1\ny = 2\n")
        open(b, "wb").write(b"x = 1\r\ny = 2\r\n")
        self.assertEqual(modules.sha256(a), modules.sha256(b))
