"""Frissítés az alkalmazáson belül: keresés, letöltés, ellenőrzés, kibontás, tesztek, jóváhagyás, eredmény."""

import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path
from unittest import mock

from alfred import __version__, frissito
from alfred.ertelmezo import ert
from alfred.frissito import Frissito, FrissitoHiba, ujabb, verzio
from alfred.kapu import Dontes, Kockazat, szabaly
from tesztek.segitseg import Alap

UJ = "9.9.9"


def csomag(v=UJ, extra=None, init=None, frissit=True) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr(f"alfred-{v}/alfred/__init__.py", init or f'__version__ = "{v}"\n')
        if frissit:
            z.writestr(f"alfred-{v}/windows/frissit.ps1", "# csere\n")
        z.writestr(f"alfred-{v}/tesztek/__init__.py", "")
        z.writestr(f"alfred-{v}/tesztek/test_semmi.py", "import unittest\nclass T(unittest.TestCase):\n    def test_jo(self): pass\n")
        for nev, tartalom in (extra or {}).items():
            z.writestr(nev, tartalom)
    return b.getvalue()


class AlGithub:
    """Az olvasó függvény helyett: URL → bájtok, és megjegyzi, mit kértek."""

    def __init__(self, v=UJ, zip_adat=None, sha=None, eszkozok=True):
        self.zip = zip_adat if zip_adat is not None else csomag(v)
        sha = sha if sha is not None else hashlib.sha256(self.zip).hexdigest()
        base = f"https://github.com/hunorsc-bit/alfred/releases/download/v{v}/"
        self.fajlok = {base + f"alfred-{v}.zip": self.zip, base + f"alfred-{v}.zip.sha256": f"{sha}  alfred-{v}.zip\n".encode()}
        assets = [{"name": u.rsplit("/", 1)[1], "browser_download_url": u} for u in self.fajlok] if eszkozok else []
        self.kiadas = {"tag_name": f"v{v}", "assets": assets, "body": "Új: frissítés az alkalmazásban."}
        self.kert = []

    def __call__(self, url, limit):
        self.kert.append(url)
        if url == frissito.KIADAS_API:
            regi = {"tag_name": "win-10.00", "assets": []}
            kisebb = {"tag_name": "v0.0.1", "assets": []}
            vazlat = {"tag_name": "v99.0.0", "draft": True, "assets": []}
            return json.dumps([regi, self.kiadas, kisebb, vazlat]).encode()
        if url in self.fajlok:
            return self.fajlok[url]
        raise FrissitoHiba("nincs ilyen")


class Verzio(Alap):
    def test_osszehasonlitas(self):
        self.assertEqual(verzio("v1.2.10"), (1, 2, 10))
        self.assertTrue(ujabb("0.10.0", "0.9.9"))
        self.assertFalse(ujabb("0.4.0", "0.4.0"))
        self.assertFalse(ujabb("valami", "0.4.0"))
        self.assertIsNone(verzio("1.2"))

    def test_csak_github_cim(self):
        for rossz in ("http://github.com/x", "https://github.com.rossz.hu/x", "https://example.com/a.zip", "file:///etc/passwd"):
            with self.subTest(rossz), self.assertRaises(FrissitoHiba):
                frissito._olvas(rossz, 10)
        self.assertTrue(frissito._jo_cim("https://objects.githubusercontent.com/a"))


class Folyamat(Alap):
    def setUp(self):
        super().setUp()
        self.program = self.mappa / "program"
        (self.program / "alfred").mkdir(parents=True)
        self.inditott = []

    def fr(self, gh=None, rendszer="win32", **k) -> Frissito:
        self.gh = gh or AlGithub()
        return Frissito(self.mappa / "adat", olvas=self.gh, program=self.program, rendszer=rendszer,
                        indito=self.inditott.append, **k)

    def test_csak_uj_alfred_kiadas(self):
        def csak_regi(url, limit):
            return json.dumps([{"tag_name": "win-10.00", "assets": []}]).encode()
        f = Frissito(self.mappa / "adat", olvas=csak_regi, program=self.program)
        a = f.keres()
        self.assertIsNone(a["elerheto"])
        self.assertIn("még nincs kiadás", a["hiba"])

    def test_nincs_ujabb(self):
        f = self.fr(AlGithub(v=__version__))
        a = f.keres()
        self.assertIsNone(a["elerheto"])
        self.assertEqual(a["hiba"], "")

    def test_keres_elokeszit_telepit(self):
        f = self.fr()
        self.assertEqual(f.keres()["elerheto"], UJ)
        a = f.elokeszit()
        self.assertEqual((a["kesz"], a["tesztek"]), (UJ, "zold"), a)
        self.assertIn("Ran 1 test", a["teszt_osszeg"])
        szoveg = f.telepit()
        self.assertIn(UJ, szoveg)
        p = self.inditott[0]
        self.assertEqual(p[0], "powershell")
        self.assertEqual(p[p.index("-Verzio") + 1], UJ)
        self.assertEqual(p[p.index("-Cel") + 1], str(self.program))
        self.assertTrue((self.mappa / "adat" / "frissites" / "frissit.ps1").exists())
        # a második előkészítés nem tölti le újra
        n = len(self.gh.kert)
        f.elokeszit()
        self.assertEqual(len(self.gh.kert), n)

    def test_rossz_ellenorzo_osszeg(self):
        f = self.fr(AlGithub(sha="0" * 64))
        f.keres()
        a = f.elokeszit()
        self.assertIsNone(a["kesz"])
        self.assertIn("ellenőrző összege nem egyezik", a["hiba"])
        with self.assertRaises(FrissitoHiba):
            f.telepit()

    def test_kilepo_utvonal(self):
        f = self.fr(AlGithub(zip_adat=csomag(extra={"../kint.txt": "x"})))
        f.keres()
        self.assertIn("szabálytalan", f.elokeszit()["hiba"])
        self.assertFalse((self.mappa / "adat" / "kint.txt").exists())

    def test_verzio_elteres(self):
        f = self.fr(AlGithub(zip_adat=csomag(init='__version__ = "1.0.0"\n')))
        f.keres()
        self.assertIn("nem egyezik a kiadás nevével", f.elokeszit()["hiba"])

    def test_hiányzo_csere_szkript(self):
        f = self.fr(AlGithub(zip_adat=csomag(frissit=False)))
        f.keres()
        self.assertIn("csere szkriptje", f.elokeszit()["hiba"])

    def test_piros_teszt_nem_telepitheto(self):
        rossz = csomag(extra={f"alfred-{UJ}/tesztek/test_rossz.py": "import unittest\nclass T(unittest.TestCase):\n    def test_x(self): self.fail()\n"})
        f = self.fr(AlGithub(zip_adat=rossz))
        f.keres()
        a = f.elokeszit()
        self.assertEqual(a["tesztek"], "hibas")
        with self.assertRaises(FrissitoHiba):
            f.telepit()

    def test_hianyos_kiadas(self):
        f = self.fr(AlGithub(eszkozok=False))
        a = f.keres()
        self.assertIn("nincs meg a zip", a["hiba"])

    def test_halozati_hiba(self):
        def nincs(url, limit):
            raise FrissitoHiba("A GitHub most nem érhető el (URLError).")
        f = Frissito(self.mappa / "adat", olvas=nincs, program=self.program)
        self.assertIn("nem érhető el", f.keres()["hiba"])

    def test_nem_windows(self):
        f = self.fr(rendszer="linux")
        f.keres()
        f.elokeszit()
        self.assertFalse(f.allapot()["telepitheto"])
        with self.assertRaises(FrissitoHiba):
            f.telepit()

    def test_visszaallas(self):
        f = self.fr()
        with self.assertRaises(FrissitoHiba):
            f.telepit(vissza=True)
        (self.program / "elozo" / "alfred").mkdir(parents=True)
        (self.program / "elozo" / "alfred" / "__init__.py").write_text('__version__ = "0.3.0"\n', encoding="utf-8")
        (self.program / "windows").mkdir()
        (self.program / "windows" / "frissit.ps1").write_text("#", encoding="utf-8")
        self.assertEqual(f.allapot()["elozo"], "0.3.0")
        f.telepit(vissza=True)
        self.assertIn("-Vissza", self.inditott[0])

    def test_eredmeny_egyszer(self):
        f = self.fr()
        (f.mappa / "eredmeny.json").write_text('\ufeff{"jo": true, "szoveg": "Frissítettem.", "verzio": "9.9.9"}', encoding="utf-8")
        self.assertEqual(f.eredmeny()["szoveg"], "Frissítettem.")
        self.assertIsNone(f.eredmeny())


class Kapuval(Alap):
    """A telepítés ugyanazon a kapun megy, mint a törlés: csúszka, hangból tilos."""

    def setUp(self):
        super().setUp()
        self.m = self.mag()
        self.program = self.mappa / "program"
        (self.program / "alfred").mkdir(parents=True)
        self.inditott = []
        self.m.frissito = Frissito(self.mappa, olvas=AlGithub(), program=self.program, rendszer="win32", indito=self.inditott.append)

    def test_szabaly(self):
        self.assertIs(szabaly(Kockazat.RENDSZER, "telefon"), Dontes.VAR)
        self.assertIs(szabaly(Kockazat.RENDSZER, "hang"), Dontes.TILOS)

    def test_parancsok(self):
        for mondat, eszkoz in {"van frissítés?": "frissites.keres", "Alfréd, van új verzió?": "frissites.keres",
                               "telepítsd a frissítést": "frissites.telepit", "frissíts": "frissites.telepit",
                               "állj vissza az előző változatra": "frissites.vissza"}.items():
            with self.subTest(mondat):
                self.assertEqual(ert(mondat).eszkoz, eszkoz)
        for mondat in ("mi a frissítés lényege?", "frissítsd a naptárat", "telepítsd a Photoshopot", "állj vissza"):
            with self.subTest(mondat):
                s = ert(mondat)
                self.assertFalse(s and s.eszkoz.startswith("frissites"), mondat)

    def test_jovahagyas_utan_telepit(self):
        self.m.frissito.keres()
        self.m.frissito.elokeszit()
        v = self.kerdez(self.m, "telepítsd a frissítést")
        self.assertTrue(v["engedely"])
        self.assertEqual(self.inditott, [])
        jo, szoveg = self.m.engedelyez(v["engedely"])
        self.assertTrue(jo, szoveg)
        self.assertEqual(len(self.inditott), 1)

    def test_hangbol_tilos(self):
        self.m.frissito.keres()
        self.m.frissito.elokeszit()
        v = self.kerdez(self.m, "telepítsd a frissítést", csatorna="hang")
        self.assertIsNone(v["engedely"])
        self.assertIn("Frissíteni hangból nem lehet", v["szoveg"])
        self.assertEqual(self.inditott, [])

    def test_visszaallas_csak_ha_a_regi_olvassa_az_adattarat(self):
        regi = self.program / "elozo" / "alfred"
        regi.mkdir(parents=True)
        (regi / "__init__.py").write_text('__version__ = "0.3.0"\n', encoding="utf-8")
        # a 0.5.0 módján: az újabb szerkezetű adattárat nem nyitja meg
        (regi / "tar.py").write_text("class Tar:\n    def __init__(self, ut): raise RuntimeError('újabb')\n", encoding="utf-8")
        v = self.kerdez(self.m, "állj vissza az előző változatra")
        self.assertIsNone(v["engedely"])
        self.assertIn("nem tudja megnyitni", v["szoveg"])
        # a 0.6.0-tól a régebbi program is elindul rajta, mert az adattár csak bővülhet
        forras = (Path(__file__).resolve().parents[1] / "alfred" / "tar.py").read_text(encoding="utf-8")
        (regi / "tar.py").write_text(forras.replace("KEZDOLANC =", "SEMAK = SEMAK[:1]\nKEZDOLANC =", 1), encoding="utf-8")
        self.assertTrue(self.kerdez(self.m, "állj vissza az előző változatra")["engedely"])
        self.assertEqual(self.inditott, [])

    def test_nincs_mit_telepiteni(self):
        v = self.kerdez(self.m, "frissíts")
        self.assertIsNone(v["engedely"])
        self.assertIn("Nincs telepíthető", v["szoveg"])

    def test_kor_jovahagyast_ker_egyszer(self):
        self.m.frissito.kor(self.m)
        self.m.frissito.kor(self.m)
        varok = self.m.kapu.varok()
        self.assertEqual([x["eszkoz"] for x in varok], ["frissites.telepit"])
        u = self.m.tar.sor("SELECT * FROM uzenet WHERE engedely=?", varok[0]["id"])
        self.assertIn(UJ, u["szoveg"])
        self.assertEqual(self.inditott, [])

    def test_lejart_jovahagyas_utan_masnap_ujra_ker(self):
        self.m.frissito.kor(self.m)
        az = self.m.kapu.varok()[0]["id"]
        self.m.elutasit(az)
        self.m.frissito.kor(self.m)
        self.assertEqual(self.m.kapu.varok(), [], "aznap nem kérdez újra")
        self.m.frissito._ir(kerdezve_ido=0)
        self.m.frissito.kor(self.m)
        self.assertEqual(len(self.m.kapu.varok()), 1)

    def test_telepites_alatt_nem_tolt_le(self):
        self.m.frissito.keres()
        self.m.frissito.elokeszit()
        self.m.frissito._ir(dolgozik="telepítés", kesz=None)
        self.assertIsNone(self.m.frissito.elokeszit()["kesz"])

    def test_kor_automatikusan(self):
        self.m.b.frissites_auto = True
        self.m.frissito.kor(self.m)
        self.assertEqual(len(self.inditott), 1)
        self.assertEqual(self.m.kapu.varok(), [])

    def test_kor_kikapcsolva(self):
        self.m.b.frissites_kereses = False
        gh = self.m.frissito.olvas
        self.m.frissito.kor(self.m)
        self.assertEqual(gh.kert, [])

    def test_eredmeny_a_beszelgetesbe(self):
        (self.m.frissito.mappa / "eredmeny.json").write_text('{"jo": false, "szoveg": "Visszaálltam a régire.", "verzio": "0.4.0"}', encoding="utf-8")
        self.m._felbemaradtak()
        u = self.m.tar.sor("SELECT * FROM uzenet ORDER BY id DESC LIMIT 1")
        self.assertEqual((u["szoveg"], u["allapot"]), ("Visszaálltam a régire.", "hiba"))

    def test_beallitas_feluletrol(self):
        self.assertEqual(sorted(self.m.b.modosit({"frissites_auto": True, "frissites_kereses": False})), ["frissites_auto", "frissites_kereses"])
        self.assertEqual(self.m.b.modosit({"frissites_auto": "igen"}), [])


class Szkriptek(Alap):
    GYOKER = Path(__file__).resolve().parents[1]

    def test_regi_torles_nem_nyul_az_ujhoz(self):
        s = (self.GYOKER / "windows" / "regi-torles.ps1").read_text(encoding="utf-8-sig")
        self.assertIn("AlfredMag", s)
        self.assertIn("TOROL", s)
        self.assertIn("-Proba", (self.GYOKER / "windows" / "telepit.ps1").read_text(encoding="utf-8-sig"))

    def test_kiadas_csomag_tartalma(self):
        k = (self.GYOKER / ".github" / "workflows" / "kiadas.yml").read_text(encoding="utf-8") if (self.GYOKER / ".github").exists() else None
        if k is None:
            self.skipTest("a csomagban nincs munkafolyamat")
        for kell in ("alfred windows tesztek", "sha256sum", "gh release create"):
            self.assertIn(kell, k)
        self.assertNotIn("archive", k.split("git archive", 1)[1].split("\n")[1])
