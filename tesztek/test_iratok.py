"""Tudásközpont: mappák átnézése, keresés, feltöltés, letöltés csak a kijelölt mappákból, válasz csak a gépen."""

import json
import os
import sqlite3
import time
import unittest
from contextlib import closing
from pathlib import Path
from unittest import mock

from alfred import iratok
from alfred.iratok import _darabol
from tesztek.segitseg import Alap, al_claude
from tesztek.test_olvaso import HELV, oldal
from tesztek.test_szerver import Kiszolgalt


class Alapok(Alap):
    def setUp(self):
        super().setUp()
        (self.mappa / "adat").mkdir()
        self.iratmappa = (self.mappa / "Irataim").resolve()
        (self.iratmappa / "Szerződések").mkdir(parents=True)
        self._tilt = mock.patch.object(iratok, "_tiltott", lambda: [])  # a Windows ideiglenes mappája az AppData alatt van
        self._tilt.start()
        self.addCleanup(self._tilt.stop)
        self.ir("Szerződések/Ablak szerződés.txt", "Garancia\nA vállalkozó a nyílászárókra öt év garanciát vállal.")
        self.ir("Rétegrend.txt", "Külső fal: 160 mm üveggyapot, OSB 12 mm, homlokzati hőszigetelés 100 mm.")

    def ir(self, nev, szoveg) -> Path:
        ut = self.iratmappa / nev
        ut.write_text(szoveg, encoding="utf-8")
        return ut

    def tesz(self, m, mit, **k) -> dict:
        return m.gombbol("irat." + mit, k, "gep")

    def felvesz(self, m):
        v = self.tesz(m, "mappa", ut=str(self.iratmappa))
        self.assertTrue(v["jo"], v)
        m.iratok.atnez()
        self.addCleanup(m.iratok.leall)


class Iratok(Alapok):
    def setUp(self):
        super().setUp()
        self.mappa = self.mappa / "adat"
        self.m = self.mag()

    def nevek(self, mit) -> list[str]:
        return [x["nev"] for x in self.m.iratok.keres(mit)]

    def test_atnezes_es_kereses_ekezet_es_rag_nelkul(self):
        self.felvesz(self.m)
        self.assertEqual(self.m.iratok.allapot()["db"], 2)
        self.assertEqual(self.nevek("garancia a nyilaszarora"), ["Ablak szerződés.txt"])
        self.assertEqual(self.nevek("milyen vastag a hőszigetelésünk"), ["Rétegrend.txt"])
        self.assertEqual(self.nevek("retegrend"), ["Rétegrend.txt"], "a fájl nevére is talál")
        self.assertEqual(self.nevek("medence"), [])
        t = self.m.iratok.keres("garancia")[0]
        self.assertEqual((t["hol"], t["oldal"]), ("Irataim / Szerződések", 1))

    def test_modositott_uj_es_torolt_fajl(self):
        self.felvesz(self.m)
        uj = self.ir("Rétegrend.txt", "Belső fal: 75 mm")
        os.utime(uj, (time.time() + 5, time.time() + 5))
        self.ir("Terasz.txt", "Vörösfenyő burkolat")
        (self.iratmappa / "Szerződések" / "Ablak szerződés.txt").unlink()
        self.m.iratok.atnez()
        self.assertEqual((self.nevek("hőszigetelés"), self.nevek("belső"), self.nevek("vörösfenyő"), self.nevek("garancia")), ([], ["Rétegrend.txt"], ["Terasz.txt"], []))
        self.assertEqual(self.m.iratok._sorok("SELECT COUNT(*) n FROM resz")[0]["n"], 2)

    def test_valtozatlan_fajlt_nem_olvas_ujra(self):
        self.felvesz(self.m)
        with mock.patch.object(self.m.iratok.olvaso, "olvas", side_effect=AssertionError("nem kellett volna olvasni")):
            self.m.iratok.atnez()

    def test_kiveszem_a_mappat_a_fajlok_maradnak(self):
        self.felvesz(self.m)
        self.tesz(self.m, "mappaki", ut=str(self.iratmappa))
        self.m.iratok.atnez()
        self.assertEqual(self.m.iratok.allapot()["db"], 0)
        self.assertTrue((self.iratmappa / "Rétegrend.txt").exists())

    def test_rejtett_kizart_es_kepfajl_kimarad(self):
        (self.iratmappa / "node_modules").mkdir()
        for n in ("node_modules/a.txt", ".titkos.txt", "~$nyitva.docx", "kep.jpg", "program.exe"):
            self.ir(n, "garancia")
        self.felvesz(self.m)
        self.assertEqual(self.m.iratok.allapot()["db"], 2)

    def test_tiltott_mappak(self):
        for ut in (str(Path.home()), self.iratmappa.anchor, str(self.mappa), str(self.mappa.parent), "nincs/ilyen", str(self.iratmappa / "Rétegrend.txt")):
            self.assertFalse(self.tesz(self.m, "mappa", ut=ut)["jo"], ut)
        with mock.patch.object(iratok, "_tiltott", lambda: [self.iratmappa.parent]):
            self.assertIn("rendszermappa", self.tesz(self.m, "mappa", ut=str(self.iratmappa))["szoveg"])

    def test_belso_mappa_nem_kerul_be_ketszer(self):
        self.tesz(self.m, "mappa", ut=str(self.iratmappa / "Szerződések"))
        self.tesz(self.m, "mappa", ut=str(self.iratmappa))
        self.assertEqual(self.m.iratok.mappak(), [str(self.iratmappa)])
        self.assertFalse(self.tesz(self.m, "mappa", ut=str(self.iratmappa / "Szerződések"))["jo"])

    def test_feltoltes_nev_ismetles_torles(self):
        self.addCleanup(self.m.iratok.leall)
        a = self.m.iratok.feltolt("..\\..\\gonosz/Számla: egy.txt", "Üveg számla".encode())
        self.assertRegex(a["nev"], r"^\d{4}-\d\d-\d\d Számla_ egy\.txt$")
        self.assertEqual(self.m.iratok.feltolt("más.txt", "Üveg számla".encode())["nev"], a["nev"], "ugyanaz a tartalom nem kerül be kétszer")
        b = self.m.iratok.feltolt("Számla: egy.txt", b"masik")
        self.assertTrue(b["nev"].endswith("(2).txt"))
        self.m.iratok.atnez()
        self.assertEqual(self.m.iratok.allapot()["sajat"], 2)
        self.assertEqual(self.m.iratok.nevbol(a["nev"]), a["id"])
        v = self.tesz(self.m, "torol", id=a["id"])
        self.assertTrue(v["engedely"])
        self.assertTrue((self.m.iratok.sajat / a["nev"]).exists(), "jóváhagyásig a helyén marad")
        self.m.engedelyez(v["engedely"])
        self.m.iratok.atnez()
        self.assertEqual((self.m.iratok.allapot()["sajat"], len(list((self.m.iratok.sajat / "torolt").iterdir()))), (1, 1))
        self.felvesz(self.m)
        idegen = self.m.iratok.lista("retegrend")[0]["id"]
        self.assertIn("nem", self.tesz(self.m, "torol", id=idegen)["szoveg"])

    def test_nem_olvashato_irat_megmondja_miert_es_nev_szerint_megvan(self):
        (self.iratmappa / "Terv.pdf").write_bytes(b"%PDF-1.4 csonka")
        self.felvesz(self.m)
        x = self.m.iratok.lista("terv")[0]
        self.assertTrue(x["gond"])
        self.assertEqual(self.nevek("terv"), ["Terv.pdf"])

    def test_most_nem_olvashato_fajlt_kesobb_ujraprobalja(self):
        from alfred.olvaso import OlvasoHiba
        valodi = self.m.iratok.olvaso.olvas
        with mock.patch.object(self.m.iratok.olvaso, "olvas", side_effect=OlvasoHiba("Most nem érem el ezt a fájlt.", ujra=True)):
            self.felvesz(self.m)
        self.assertEqual(self.m.iratok.allapot()["ures"], 2)
        self.m.iratok.atnez()
        self.assertEqual((self.m.iratok.allapot()["ures"], self.nevek("garancia")), (0, ["Ablak szerződés.txt"]))
        # a véglegesen hibásat csak kérésre próbálja újra
        self.ir("Rossz.docx", "nem zip")
        self.m.iratok.atnez()
        with mock.patch.object(self.m.iratok.olvaso, "olvas", side_effect=valodi) as o:
            self.m.iratok.atnez()
            self.assertEqual(o.call_count, 0)
            self.tesz(self.m, "atnez")
            self.m.iratok.atnez()
            self.assertEqual(o.call_count, 1)

    def test_leallas_nem_varja_meg_a_lassu_olvasast(self):
        import threading
        self.felvesz(self.m)
        self.ir("Nagy.txt", "x")
        o = self.m.iratok.olvaso
        o.olvas(self.iratmappa / "Rétegrend.txt")
        with mock.patch.object(o._f.stdin, "write"):  # a kérés nem jut el a munkáshoz: úgy látszik, mintha sokáig olvasna
            sz = threading.Thread(target=self.m.iratok.atnez)
            sz.start()
            time.sleep(.3)
            kezd = time.time()
            self.m.iratok.leall()
            sz.join(10)
        self.assertFalse(sz.is_alive())
        self.assertLess(time.time() - kezd, 5)
        self.assertEqual(self.m.iratok.lista("nagy"), [], "a félbemaradt fájl nem kerül a jegyzékbe")

    def test_oldalszam_es_darabolas(self):
        lap = oldal(b"BT /F1 10 Tf 50 700 Td (A garancialis ido ot ev a nyilaszarokra ervenyes) Tj ET", HELV)
        (self.iratmappa / "Terv.pdf").write_bytes(lap.replace(b"/Kids [3 0 R]", b"/Kids [7 0 R 3 0 R]").replace(b"xref\n", b"7 0 obj\n<< /Type /Page /Contents 8 0 R >>\nendobj\nxref\n", 1))
        self.felvesz(self.m)
        self.assertEqual([(x["nev"], x["oldal"]) for x in self.m.iratok.keres("garancialis ido ervenyes")][0], ("Terv.pdf", 2))
        d = _darabol(["egy " * 1000, "", "kettő"])
        self.assertTrue(all(len(s) <= 1401 for _, s in d))
        self.assertEqual((d[0][0], d[-1]), (1, (3, "kettő")))
        self.assertEqual(sum(s.count("egy") for _, s in d), 1000)

    def test_serult_jegyzek_ujraepul(self):
        self.felvesz(self.m)
        self.m.iratok.bezar()
        for v in ("-wal", "-shm"):
            Path(str(self.mappa / "iratok.db") + v).unlink(missing_ok=True)
        (self.mappa / "iratok.db").write_bytes(b"ez nem adatbazis" * 500)
        self.m.iratok.atnez()
        self.assertEqual(self.nevek("garancia"), ["Ablak szerződés.txt"])

    def test_dr_strange_az_iratbol_valaszol_csak_a_gepen(self):
        o = self.ollama(valasz="Öt év, az Ablak szerződés.txt szerint.")
        m = self.mag(ollama_cim=o.cim, claude_parancs=al_claude(self.mappa))
        self.felvesz(m)
        v = self.kerdez(m, "Dr. Strange, mennyi a garancia a nyílászárókra?")
        self.assertEqual((v["forras"], v["bizalmas"]), ("helyi", 1))
        self.assertIn("(irat: Ablak szerződés.txt)\nGarancia\nA vállalkozó a nyílászárókra öt év", o.kapott[-1]["messages"][-1]["content"])
        self.assertIsNone(self.claude_hivas())
        self.assertIn("Ablak szerződés.txt", self.kerdez(m, "keresd meg az irataimban: garancia")["szoveg"])

    def test_a_mentesbe_nem_kerul_bele_a_jegyzek(self):
        self.felvesz(self.m)
        with closing(sqlite3.connect(self.mappa / "alfred.db")) as k:
            self.assertEqual(k.execute("SELECT COUNT(*) FROM sqlite_master WHERE name='resz'").fetchone()[0], 0)


class IratSzerver(Kiszolgalt):
    def feltolt(self, ut, nev, torzs, **fej):
        import http.client
        from urllib.parse import quote
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        c.request("POST", ut, torzs, {"Host": f"localhost:{self.port}", "X-Alfred": "1", "X-Fajlnev": quote(nev), "Cookie": self.suti or "", **fej})
        v = c.getresponse()
        d = json.loads(v.read())
        c.close()
        return v.status, d

    def test_szamla_beolvasasa_vegig(self):
        self.addCleanup(self.m.iratok.leall)
        szoveg = "Számla\nSzámlaszám: ÚJ-77\nEladó: Üveg Kft.\nAdószám: 12345676-2-41\nSzámla kelte: 2026.12.01.\nFizetési határidő: 2026.12.15.\nNettó: 100 000 Ft\nÁFA: 27 000 Ft\nFizetendő: 127 000 Ft"
        self.assertEqual(self.feltolt("/api/ceg/szamlabe", "a.txt", szoveg.encode())[0], 401)
        self.assertFalse(self.m.iratok.sajat.exists(), "belépés nélkül semmi nem íródik lemezre")
        self.belep()
        kod, v = self.feltolt("/api/ceg/szamlabe", "Üveges számla.txt", szoveg.encode())
        self.assertEqual((kod, v["mezok"]["szam"], v["mezok"]["brutto"], v["olvashato"]), (200, "ÚJ-77", 127000, True))
        self.assertEqual(set(v["bizonytalan"]), {"teljesites"})
        self.assertEqual(self.hiv("/api/ceg/szamlak")[1]["bejovo"], [], "rögzíteni csak a felhasználó tudja")
        kod, tart, valasz = self.hiv(f"/api/irat/{v['id']}/fajl")
        self.assertEqual((kod, tart.decode()), (200, szoveg))
        self.assertIn("attachment", valasz.getheader("Content-Disposition"))
        self.hiv("/api/ceg/uj", {"fajta": "szamla", "cim": "Üveg Kft.", "szam": "ÚJ-77", "irany": "Bejövő", "brutto": 127000, "fajl": v["nev"]})
        self.assertEqual(self.hiv("/api/ceg/szamlak")[1]["bejovo"][0]["irat"], v["id"])
        self.assertEqual(self.feltolt("/api/iratok/uj", "virus.exe", b"MZ")[0], 400)
        self.assertEqual(self.feltolt("/api/iratok/uj", "a.txt", b"x", **{"X-Alfred": "0"})[0], 403)

    def test_jegyzeken_kivuli_fajl_nem_adhato_ki(self):
        self.belep()
        self.addCleanup(self.m.iratok.leall)
        v = self.feltolt("/api/iratok/uj", "a.txt", b"alma")[1]
        titok = self.mappa / "alfred.db"
        self.m.iratok._k.execute("UPDATE fajl SET ut=? WHERE id=?", (str(titok), v["id"]))
        self.assertEqual(self.hiv(f"/api/irat/{v['id']}/fajl")[0], 404)
        self.assertEqual(self.hiv("/api/irat/9999/fajl")[0], 404)
        self.assertEqual(self.hiv("/api/iratok/keres?mit=alma")[0], 200)
        self.assertEqual(self.hiv("/api/iratok?tipus=pdf&szo=x")[1]["iratok"], [])


if __name__ == "__main__":
    unittest.main()
