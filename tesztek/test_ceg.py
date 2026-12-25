"""Céges központ: ügyfelek, ajánlat összegei és Word-fájlja, számlák határideje, parancsok, Zeus csak a gépen."""

import io
import unittest
import zipfile
from datetime import datetime
from xml.etree import ElementTree

from alfred import ceg, kereses, napi
from alfred.ertelmezo import ert
from tesztek.segitseg import Alap, al_claude
from tesztek.test_szerver import Kiszolgalt


class Ceg(Alap):
    def setUp(self):
        super().setUp()
        self.ora.t = datetime(2026, 12, 25, 10, 0).timestamp()
        self.m = self.mag()

    def uj(self, fajta, m=None, **k) -> int:
        v = (m or self.m).gombbol("ceg.uj", {"fajta": fajta, **k}, "gep")
        self.assertTrue(v["jo"], v)
        return int(v["szoveg"])

    def tesz(self, mit, **k) -> dict:
        return self.m.gombbol("ceg." + mit, k, "gep")

    SOROK = [{"nev": "Falváz", "menny": "142,5", "egyseg": "m2", "ar": "38 900", "afa": 5}, {"nev": "Szállítás", "menny": 1, "egyseg": "db", "ar": 320000, "afa": 27}]

    def test_ajanlat_osszegei_kulcsonkent(self):
        self.uj("ajanlat", ugyfel="Kovács Péter", cim="Ház", sorok=self.SOROK)
        a = ceg.lap(self.m, "ajanlatok")["ajanlatok"][0]
        o = ceg.osszesit(a["sorok"])
        self.assertEqual((o["netto"], o["afak"], o["brutto"]), (5863250, [{"kulcs": 27, "alap": 320000, "afa": 86400}, {"kulcs": 5, "alap": 5543250, "afa": 277163}], 6226813))
        self.assertEqual((a["szam"], a["ugyfel"], a["osszeg"], a["allapot"]), ("A-2026-001", "Kovács Péter", 6226813, "Készül"))

    def test_fel_forint_felfele(self):
        self.assertEqual(ceg.osszesit([{"menny": 2.5, "ar": 40001, "afa": 27}])["netto"], 100003)
        self.assertEqual(ceg.osszesit([{"menny": 2.5, "ar": 1, "afa": 0}])["netto"], 3, "ugyanúgy kerekít, mint a felület")

    def test_uj_ajanlat_ugyfelet_is_felvesz_de_ketszer_nem(self):
        self.uj("ugyfel", cim="Nagy és Társa Kft.", tipus="Ügyfél")
        self.uj("ajanlat", ugyfel="nagy és társa", cim="A")
        self.uj("ajanlat", ugyfel="Szabó Anna", cim="B")
        self.uj("ajanlat", ugyfel="Szabó Anna", cim="C")
        self.assertEqual([(u["cim"], u["tipus"], len(u["ajanlatok"])) for u in ceg.lap(self.m, "ugyfelek")["ugyfelek"]], [("Nagy és Társa Kft.", "Ügyfél", 1), ("Szabó Anna", "Érdeklődő", 2)])

    def test_szamozas_nem_ismetlodik_torles_utan_sem(self):
        self.uj("ajanlat", cim="A")
        az = self.uj("ajanlat", cim="B")
        v = self.tesz("torol", id=az)
        self.assertTrue(self.m.engedelyez(v["engedely"])[0])
        self.uj("ajanlat", cim="C")
        self.assertEqual([a["szam"] for a in ceg.lap(self.m, "ajanlatok")["ajanlatok"]], ["A-2026-003", "A-2026-001"])
        self.assertFalse(self.m.gombbol("ceg.uj", {"fajta": "ajanlat", "cim": "D", "szam": "A-2026-001"}, "gep")["jo"])

    def test_elkuldott_ajanlat_het_nap_utan_szol(self):
        az = self.uj("ajanlat", ugyfel="Kovács Péter", cim="Ház", sorok=self.SOROK)
        self.tesz("modosit", id=az, allapot="Elküldve")
        self.assertEqual(ceg.allas(self.m)["utana"], 0)
        self.ora.t += 7 * 86400
        a = ceg.lap(self.m, "ajanlatok")
        self.assertEqual((a["ajanlatok"][0]["var"], a["ajanlatok"][0]["utana"], a["var"]["utana"]), (7, True, 1))
        self.assertIn("rákérdezni: Kovács Péter, A-2026-001, 7 napja vár", napi._reggeli(self.m, {}))
        self.assertIn("ideje rákérdezni", self.kerdez(self.m, "ajánlataim")["szoveg"])

    def test_masolat_uj_szamot_kap(self):
        az = self.uj("ajanlat", ugyfel="Kovács Péter", cim="Ház", sorok=self.SOROK, allapot="Elfogadva")
        self.tesz("masol", id=az)
        uj = ceg.lap(self.m, "ajanlatok")["ajanlatok"][0]
        self.assertEqual((uj["szam"], uj["allapot"], len(uj["sorok"]), uj["ugyfel"]), ("A-2026-002", "Készül", 2, "Kovács Péter"))

    def test_word_ajanlat_ep_es_teljes(self):
        self.tesz("adatok", nev="Mintaház Kft.", adoszam="27654320-2-10")
        nev, b = ceg.fajl(self.m, self.uj("ajanlat", ugyfel="Kovács / Péter", cim="Ház: 86 m²", sorok=self.SOROK, zaro="40% előleg"))
        self.assertRegex(nev, r"^A-2026-001 [\w .()-]+\.docx$")
        x = zipfile.ZipFile(io.BytesIO(b)).read("word/document.xml").decode()
        ElementTree.fromstring(x)
        for s in ("Mintaház Kft.", "Adószám: 27654320-2-10", "Falváz", "142,5 m2", "38 900 Ft", "5 543 250 Ft", "6 226 813 Ft", "40% előleg"):
            self.assertIn(s, x)

    def szamla(self, cim="Dunamenti Kft.", szam="D-1", **k):
        return self.uj("szamla", **{"cim": cim, "szam": szam, "irany": "Bejövő", "brutto": "127 000", "penznem": "HUF", "nap": "2026-12-10", "hatarido": "2026-12-23", **k})

    def test_szamlak_hatarido_es_osszeg(self):
        az = self.szamla()
        self.szamla(szam="D-2", hatarido="2026-12-28", brutto="50 000")
        self.szamla("Fenster GmbH", "F-1", brutto="2.124,50", penznem="EUR", hatarido="2027-01-20")
        self.szamla("Nagy Kft.", "K-1", irany="Kimenő", hatarido="2026-12-01")
        d = ceg.lap(self.m, "szamlak")
        self.assertEqual([(s["szam"], s["hatra"], s["lejart"]) for s in d["bejovo"]], [("D-1", -2, True), ("D-2", 3, False), ("F-1", 26, False)])
        self.assertEqual(d["osszeg"], {"bejovo": "177 000 Ft, 2 124,50 €", "kimeno": "127 000 Ft", "lejart": "127 000 Ft", "keses": "127 000 Ft"})
        self.assertEqual(ceg.allas(self.m), {"lejart": 1, "heten": 1, "utana": 0, "keres": 0})
        self.assertEqual(self.tesz("fizetve", id=az)["szoveg"], "Kifizetve: Dunamenti Kft. D-1")
        self.assertEqual(ceg.lap(self.m, "szamlak")["fizetve"][0]["fizetve"], "2026-12-25")
        self.assertIn("Újra nyitott", self.tesz("fizetve", id=az)["szoveg"])

    def test_ugyanaz_a_szamla_ketszer_nem(self):
        self.szamla()
        v = self.m.gombbol("ceg.uj", {"fajta": "szamla", "cim": "DUNAMENTI", "szam": "D-1", "brutto": 1}, "gep")
        self.assertFalse(v["jo"])
        self.assertIn("már fel van véve", v["szoveg"])

    def test_torles_csak_jovahagyassal_es_visszahozhato(self):
        u = self.uj("ugyfel", cim="Kovács Péter")
        self.uj("bejegyzes", szulo=u, cim="Hívás")
        v = self.tesz("torol", id=u)
        self.assertIn("Vele együtt 1 tétel", v["szoveg"])
        self.assertEqual(len(ceg.lap(self.m, "ugyfelek")["ugyfelek"]), 1)
        self.m.engedelyez(v["engedely"])
        d = ceg.lap(self.m, "ugyfelek")
        self.assertEqual((d["ugyfelek"], len(d["kuka"])), ([], 1))
        self.tesz("visszahoz", id=u)
        self.assertEqual(len(ceg.lap(self.m, "ugyfelek")["ugyfelek"][0]["bejegyzesek"]), 1)
        self.assertIn("nem lehet", self.m.gombbol("ceg.torol", {"id": u}, "hang")["szoveg"])

    def test_parancsok(self):
        for s, e in (("új ügyfél: Kovács Péter, 06 30 123 4567", "ceg.ugyfel"), ("számláim", "ceg.szamlak"), ("mit kell befizetnem a héten?", "ceg.szamlak"), ("van lejárt számlám?", "ceg.szamlak"), ("ajánlataim", "ceg.ajanlatok"), ("mire várok választ?", "ceg.ajanlatok"),
                     ("keresd meg az irataimban: hőszigetelés", "irat.keres"), ("keress a dokumentumokban garancia", "irat.keres")):
            self.assertEqual(ert(s).eszkoz if ert(s) else None, e, s)
        for s in ("írj egy ajánlatot az új házra", "mi a különbség a számla és a díjbekérő között?", "új ügyfeleket szeretnék szerezni", "keresd meg nekem a legjobb szigetelést"):
            self.assertIsNone(ert(s), s)

    def test_ugyfel_mondatbol(self):
        self.assertEqual(self.kerdez(self.m, "új ügyfél: Kovács Péter, 06 30 123 4567, kovacs@pelda.hu, Gyöngyös")["szoveg"], "Felvettem az ügyfelek közé: Kovács Péter, 06 30 123 4567, kovacs@pelda.hu")
        u = ceg.lap(self.m, "ugyfelek")["ugyfelek"][0]
        self.assertEqual((u["telefon"], u["email"], u["jegyzet"]), ("06 30 123 4567", "kovacs@pelda.hu", "Gyöngyös"))
        self.assertEqual(self.kerdez(self.m, "új ügyfél: kovács péter")["allapot"], "hiba")
        self.assertEqual(kereses.keres(self.m, "gyöngyösi ügyfél")[0]["hol"], "ügyfél")

    def test_zeus_sajat_adattal_csak_a_gepen_dolgozik(self):
        o = self.ollama(valasz="A Dunamenti tartozása 127 000 Ft.")
        m = self.mag(ollama_cim=o.cim, claude_parancs=al_claude(self.mappa))
        self.uj("szamla", m, cim="Dunamenti Kft.", szam="D-1", irany="Bejövő", brutto=127000, penznem="HUF", hatarido="2026-12-23")
        v = self.kerdez(m, "Zeus, kinek tartozunk most?")
        self.assertEqual((v["forras"], v["szakerto"], v["bizalmas"]), ("helyi", "zeus", 1))
        self.assertIn("Dunamenti Kft., D-1: 127 000 Ft, 2 napja lejárt", o.kapott[-1]["messages"][-1]["content"])
        self.assertIn("Összesen kifizetendő: 127 000 Ft", o.kapott[-1]["messages"][-1]["content"])
        self.kerdez(m, "Zeus, mit írjunk a dunamenti cégnek?")
        self.assertIn("D-1", o.kapott[-1]["messages"][-1]["content"])
        self.assertIsNone(self.claude_hivas(), "céges adat nem mehet ki")

    def test_zeus_sajat_adat_nelkul_a_claude_is_segithet(self):
        m = self.mag(claude_parancs=al_claude(self.mappa))
        v = self.kerdez(m, "Zeus, fogalmazz meg egy alvállalkozói szerződés vázlatot")
        self.assertEqual((v["forras"], v["bizalmas"]), ("claude", 0))


class CegSzerver(Kiszolgalt):
    def test_lapok_es_letoltes(self):
        self.assertEqual(self.hiv("/api/ceg/szamlak")[0], 401)
        self.belep()
        for l in ceg.LAPOK:
            self.assertEqual(self.hiv(f"/api/ceg/{l}")[0], 200)
        self.assertEqual(self.hiv("/api/ceg/titok")[0], 404)
        az = int(self.hiv("/api/ceg/uj", {"fajta": "ajanlat", "cim": "Ház", "sorok": [{"nev": "X", "menny": 1, "ar": 5, "afa": 27}]})[1]["szoveg"])
        kod, b, v = self.hiv(f"/api/ceg/{az}/fajl")
        self.assertEqual((kod, b[:2]), (200, b"PK"))
        self.assertIn("attachment", v.getheader("Content-Disposition"))
        self.assertEqual(self.hiv("/api/ceg/999/fajl")[0], 404)
        for rossz in ({"fajta": "ajanlat", "cim": "X", "sorok": "x"}, {"fajta": "ajanlat", "cim": "X", "sorok": [{"menny": [1]}]}, {"fajta": "nincs"}, {"fajta": "szamla", "cim": "X", "brutto": "sok"}):
            self.assertFalse(self.hiv("/api/ceg/uj", rossz)[1]["jo"], rossz)


if __name__ == "__main__":
    unittest.main()
