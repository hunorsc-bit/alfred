"""Számlaolvasás szövegből. Minden számla kitalált. A lényeg: amit rosszul olvas, azt jelölje; csendben ne tévedjen."""

import unittest

from alfred import szamla
from alfred.szamla import ado_jo, bank_jo, olvas

from . import szamla_proba

SAJAT = {"sajat_nev": "Walderkraft Kft.", "sajat_ado": "27654320-2-10", "ma": "2026-12-25"}
HALO = """Eladó:   Vevő:
Kovács és Fia Asztalos Bt.   Walderkraft Kft.
2112 Veresegyház, Fő út 4.   3000 Hatvan, Példa út 1.
Adószám: 12345676-2-41   Adószám: 27654320-2-10
Számla
Számlaszám: E-KOV-2026-118
Fizetési mód   Teljesítés dátuma   Számla kelte   Fizetési határidő
Átutalás   2026-12-01   2026-12-03   2026-12-18
Megnevezés   Menny.   Nettó egységár   Nettó ár   ÁFA   ÁFA érték   Bruttó ár
Beltéri ajtó   6 db   85 000   510 000   27%   137 700   647 700
Szállítás   1 db   20 000   20 000   27%   5 400   25 400
Összesen   530 000   143 100   673 100"""
KETNYELVU = """Számla / Invoice
Számlaszám / Invoice number:   BIL-2026-0457
Számla kelte / Date of issue:   2026.12.05.
Fizetési határidő / Due date:   2026.12.13.
Eladó / Seller   Vevő / Buyer
Fényforrás Villamosság Kft.   Walderkraft Kft.
Adószám / Tax number: 12345676-2-41   Adószám / Tax number: 27654320-2-10
Nettó / Net:   173 600 Ft
Áfa / VAT:   46 872 Ft
Fizetendő / Total:   220 472 Ft"""


class Szamla(unittest.TestCase):
    def mezo(self, szoveg, **k):
        v = olvas(szoveg, **{**SAJAT, **k})
        return v["mezok"], v["bizonytalan"], v["gondok"]

    def test_tablazatos_szamla(self):
        m, b, g = self.mezo(HALO)
        self.assertEqual((m["szam"], m["partner"], m["adoszam"]), ("E-KOV-2026-118", "Kovács és Fia Asztalos Bt.", "12345676-2-41"))
        self.assertEqual((m["kelt"], m["teljesites"], m["hatarido"]), ("2026-12-03", "2026-12-01", "2026-12-18"))
        self.assertEqual((m["netto"], m["afa"], m["brutto"], m["penznem"]), (530000, 143100, 673100, "HUF"))
        self.assertEqual((b, g), ({}, []))

    def test_ketnyelvu_szamla(self):
        m, b, _ = self.mezo(KETNYELVU)
        self.assertEqual((m["szam"], m["partner"], m["kelt"], m["hatarido"], m["brutto"]), ("BIL-2026-0457", "Fényforrás Villamosság Kft.", "2026-12-05", "2026-12-13", 220472))
        self.assertEqual(set(b), {"teljesites"})

    def test_alany_mentes_es_forditott_ado(self):
        m, b, _ = self.mezo("Számla\nSorszám: 7/2026\nKibocsátó: Nagy Béla e.v.\nAdószám: 11223344-1-41\nKelt: Hatvan, 2026. november 30.\nFizetési határidő: 8 nap, 2026.12.08.\nÁFA: AAM\nFizetendő összeg: 180 000 Ft")
        self.assertEqual((m["netto"], m["afa"], m["brutto"], m["kelt"], m["hatarido"]), (180000, 0, 180000, "2026-11-30", "2026-12-08"))
        self.assertNotIn("brutto", b)

    def test_vegszamlan_a_fizetendo_dont(self):
        m, b, _ = self.mezo("Számla\nTeljes díj   2 000 000   540 000   2 540 000\nElőleg   -1 000 000   -270 000   -1 270 000\nÖsszesen   1 000 000   270 000   1 270 000\nFizetendő: 1 270 000 Ft")
        self.assertEqual((m["netto"], m["afa"], m["brutto"]), (1000000, 270000, 1270000))
        self.assertNotIn("brutto", b)

    def test_ha_nem_jon_ki_az_osszeg_szol(self):
        m, b, g = self.mezo("Számla\nSzámlaszám: H-1\nAdószám: 12345678-2-41\nSzámla kelte: 2026.12.01.\nFizetési határidő: 2026.11.01.\nNettó összesen: 100 000 Ft\nÁFA összesen: 27 000 Ft\nBruttó összesen: 137 000 Ft")
        self.assertTrue({"netto", "afa", "brutto", "adoszam", "hatarido"} <= set(b))
        self.assertIn("nem adja ki", g[0])
        self.assertEqual(m["brutto"], 137000)

    def test_elozo_egyenleg_nem_zavarja_meg(self):
        m, b, _ = self.mezo("Távközlési számla\nElőző egyenleg   12 990 Ft\nTárgyhavi díjak nettó   10 228 Ft\n27% áfa   2 762 Ft\nFizetendő összesen   25 980 Ft")
        self.assertEqual(m["brutto"], 25980)
        self.assertTrue({"netto", "afa"} <= set(b), "a két összeg nem adja ki a fizetendőt, ezt jelezni kell")

    def test_kepnel_a_szam_es_a_partner_mindig_ellenorizendo(self):
        _, b, _ = self.mezo(HALO, kep=True)
        self.assertEqual(set(b), {"szam", "partner", "kelt", "teljesites", "hatarido"}, "az összegek kiadják egymást, az adószám ellenőrizhető; a többi nem")
        _, b, g = self.mezo("Számla elmosódott", kep=True)
        self.assertIn("brutto", b)
        self.assertIn("világosabb", g[0])

    def test_szetcsuszott_sorokbol_nem_lesz_csendes_tevedes(self):
        m, b, _ = self.mezo("SZÁMLA\n530 000 Ft\nNettó összesen:\n143 100 Ft\nÁFA 27%:\n673 100 Ft\nFizetendő:", kep=True)
        self.assertTrue(m["brutto"] == 673100 or {"netto", "afa", "brutto"} <= set(b), (m, b))

    def test_dijbekero_nem_szamla(self):
        self.assertIn("díjbekérőnek", self.mezo("Díjbekérő\nFizetendő: 10 000 Ft")[2][-1])

    def test_sajat_kimeno_szamla(self):
        self.assertTrue(olvas("Számla\nEladó: Walderkraft Kft.\nAdószám: 27654320-2-10\nVevő: Kiss Anna\nFizetendő: 10 000 Ft", **SAJAT)["kimeno"])
        self.assertFalse(olvas(HALO, **SAJAT)["kimeno"])

    def test_mintasor(self):
        for minta in szamla_proba.ADAT["szamlak"]:
            r = szamla_proba.olvas(minta["szoveg"])
            self.assertEqual(szamla_proba.merleg(r, minta), (len(minta["jo"]), [], []), minta["nev"])
            self.assertLessEqual(set(minta["bizonytalan"]), set(r["bizonytalan"]), minta["nev"])

    def test_osszekevert_sorrendnel_is_ritka_a_csendes_hiba(self):
        z = szamla_proba.zavar(8)
        self.assertLess(z["csendes"] / z["mezo"], 0.005, z)

    def test_ellenorzo_szamjegyek(self):
        self.assertTrue(ado_jo("12345676"))
        self.assertFalse(ado_jo("12345678"))
        self.assertTrue(bank_jo("11773016-11111018-00000000"))
        self.assertFalse(bank_jo("11773016-11111019-00000000"))

    def test_osszeg_irasmodok(self):
        for s, v in (("816.788", 816788), ("1 234,50", 1234.5), ("2.124,00", 2124), ("1,234.50", 1234.5), ("710\u00a0700", 710700), ("95 000,-".removesuffix(",-"), 95000)):
            self.assertEqual(szamla.osszeg(s), v, s)


if __name__ == "__main__":
    unittest.main()
