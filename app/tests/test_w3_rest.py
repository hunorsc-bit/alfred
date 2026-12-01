"""W3 maradék: Tudásbázisok (K14), varázsló- és kedvenc-beállítások, gyorsparancsok, kontroller/billentyűzet (statikus)."""
import os
import re
import tempfile
import unittest

from alfred.knowledge import Knowledge, KnowledgeError
from alfred.settings import Settings, SettingError
from tests.helpers import make


def zim(path, ok=True):
    with open(path, "wb") as f:
        f.write((b"ZIM\x04" if ok else b"PK\x03\x04") + b"\0" * 1000)
    return path


class KnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.src = tempfile.mkdtemp()
        self.kn = Knowledge(self.d)

    def test_add_list_remove(self):
        r = self.kn.add(zim(os.path.join(self.src, "wiki_hu.zim")))
        self.assertEqual(r["name"], "wiki_hu.zim")
        self.assertTrue(os.path.exists(os.path.join(self.src, "wiki_hu.zim")))        # másolat, az eredeti marad
        self.assertEqual([z["name"] for z in self.kn.list()], ["wiki_hu.zim"])
        with self.assertRaises(KnowledgeError):
            self.kn.add(os.path.join(self.src, "wiki_hu.zim"))                         # már megvan
        self.assertTrue(self.kn.remove("wiki_hu.zim"))
        self.assertEqual(self.kn.list(), [])

    def test_rejects_non_zim_and_traversal(self):
        with self.assertRaises(KnowledgeError):
            self.kn.add(zim(os.path.join(self.src, "fake.zim"), ok=False))
        with self.assertRaises(KnowledgeError):
            self.kn.add(os.path.join(self.src, "nincs.zim"))
        with self.assertRaises(KnowledgeError):
            self.kn.remove("../../etc/passwd")

    def test_server_start_needs_exe_and_zims(self):
        self.assertIn("nincs telepítve", Knowledge(self.d, kiwix_dir=tempfile.mkdtemp()).start())
        kd = tempfile.mkdtemp()
        open(os.path.join(kd, "kiwix-serve.exe"), "w").close()
        calls = []

        class P:
            def __init__(self, cmd, **kw):
                calls.append(cmd)

            def terminate(self):
                pass

            def wait(self, timeout=None):
                pass
        kn = Knowledge(self.d, kiwix_dir=kd, popen=P)
        self.assertEqual(kn.start(), "nincs ZIM-fájl")
        zim(os.path.join(self.d, "a.zim"))
        self.assertEqual(kn.start(), "elindítva")
        self.assertIn("--address=127.0.0.1", calls[0])                               # csak helyben


class SettingsTests(unittest.TestCase):
    def test_favs_and_onboarding(self):
        a, _, st, _ = make()
        s = Settings(st)
        s.set("ui.favs", '{"chronos": ["mik az emlékeztetőim"]}')
        self.assertIn("chronos", s.get("ui.favs"))
        with self.assertRaises(SettingError):
            s.set("ui.favs", '{"chronos": ["1","2","3","4","5","6"]}')                # legfeljebb 5
        with self.assertRaises(SettingError):
            s.set("ui.favs", "nem json")
        with self.assertRaises(SettingError):
            s.set("ui.favs", '{"<script>": ["x"]}')
        self.assertEqual(s.get("ui.onboarded"), "0")
        s.set("ui.onboarded", "1")
        self.assertTrue(s.flag("ui.onboarded"))


class WebTests(unittest.TestCase):
    def test_commands_and_knowledge_api(self):
        import json
        import urllib.request
        from alfred.web import WebServer
        a, _, st, _ = make()
        a.home = tempfile.mkdtemp()
        a.settings = Settings(st)
        a.toolbox.knowledge.dir = tempfile.mkdtemp()
        srv = WebServer(a, "127.0.0.1", 0)
        srv.start_background()
        try:
            def get(p):
                r = urllib.request.Request(f"http://127.0.0.1:{srv.port}{p}", headers={"Authorization": "Bearer " + srv.app.token})
                with urllib.request.urlopen(r, timeout=10) as x:
                    return json.loads(x.read())
            items = get("/api/commands?agent=chronos")["items"]
            self.assertTrue(items and all(i["agent"] == "chronos" for i in items))
            k = get("/api/knowledge")
            self.assertEqual(k["items"], [])
            self.assertTrue(all(s["url"].startswith("https://") for s in k["suggested"]))
        finally:
            srv.close()


class UiTests(unittest.TestCase):
    def test_static(self):
        from alfred.uiw3 import W3_JS
        from alfred.uiinteg import INTEG_JS
        for js in (W3_JS, INTEG_JS):
            self.assertNotIn("innerHTML", js)
        self.assertNotIn("target:'_blank'", W3_JS)                                    # W3.4b: nincs külső link, a letöltő helyben dolgozik
        self.assertIn("navigator.getGamepads", W3_JS)
        self.assertIn("mapping==='standard'", W3_JS)                                  # 3.61: csak szabványos kiosztás
        self.assertIn("PADN.rest", W3_JS)                                             # nyugalmi helyzet kalibrálva
        self.assertIn("pad-cur", W3_JS)                                               # szövegmező csak A-ra kap fókuszt
        self.assertIn("visualViewport", W3_JS)
        self.assertIn("ui.onboarded", W3_JS)
        self.assertFalse(re.search(r"https?://(?!download\.kiwix\.org)", W3_JS))


if __name__ == "__main__":
    unittest.main()


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@unittest.skipUnless(os.path.exists(os.path.join(ROOT, "installer", "alfred.iss")), "a csomag gyökere nincs meg")
class InstallerTests(unittest.TestCase):
    def test_iss(self):
        s = open(os.path.join(ROOT, "installer", "alfred.iss"), encoding="utf-8-sig").read()
        self.assertIn("PrivilegesRequired=lowest", s)                  # rendszergazda nélkül
        self.assertIn(r"DefaultDirName={sd}\Alfred", s)                # a frissítő szerkezete
        self.assertIn('DestDir: "{app}\\aktualis"', s)
        self.assertIn("HotKey: ctrl+alt+a", s)
        self.assertIn("-Mod Leallitas", s)                             # eltávolításkor mentéssel leáll
        self.assertNotIn("APPDATA}\\Alfred", s.split("[UninstallDelete]")[1])   # az adatokat nem törli
        self.assertRegex(s, r"AppId=\{\{[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}\}")

    def test_ps_modes_and_menu(self):
        w = open(os.path.join(ROOT, "alfred-win.ps1"), encoding="utf-8-sig").read()
        for m in ("'Kiwix'", "'Telepito'", "'Leallitas'"):
            self.assertIn(m, w)
        self.assertIn("winget install --id JRSoftware.InnoSetup", w)
        self.assertIn("visszaolvasott", w)                               # pendrive: visszaolvasásos ellenőrzés
        self.assertIn(".sha256", w.split("if ($Mod -eq 'Kiwix')")[1].split("Finish 'kiwix'")[0])
        self.assertEqual(w.count("{"), w.count("}"))
        m = open(os.path.join(ROOT, "menu.cmd"), encoding="ascii").read()
        self.assertIn('"%v%"=="K"', m)
        self.assertIn('"%v%"=="S"', m)
