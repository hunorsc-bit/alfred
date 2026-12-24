import json
import unittest

from alfred.ertelmezo import SZABALYOK, claude_keres, ert, hajt
from alfred.eszkozok import ESZKOZOK
from alfred.kapu import Dontes, Kockazat, szabaly
from tesztek.segitseg import Alap


class Ertelmezo(unittest.TestCase):
    JO = {
        "új teendő: Rehau-ajánlat elküldése": ("teendo.uj", {"szoveg": "Rehau-ajánlat elküldése"}),
        "Alfréd, vegyél fel egy teendőt: hívjam Pétert": ("teendo.uj", {"szoveg": "hívjam Pétert"}),
        "írd fel, hogy vegyek csavart": ("teendo.uj", {"szoveg": "vegyek csavart"}),
        "mik a teendőim?": ("teendo.lista", {}),
        "milyen teendők vannak": ("teendo.lista", {}),
        "mi a dolgom ma?": ("teendo.lista", {}),
        "kész a 2": ("teendo.kesz", {"szam": 2}),
        "a harmadik kész": ("teendo.kesz", {"szam": 3}),
        "töröld a 3-as teendőt, kérlek!": ("teendo.torol", {"szam": 3}),
        "torold a masodik feladatot": ("teendo.torol", {"szam": 2}),
        "Töröld az összes kész teendőt.": ("teendo.torol", {"mind": "kesz"}),
        "töröld az összes teendőt": ("teendo.torol", {"mind": "nyitott"}),
        "hozd vissza az 5-öt": ("teendo.visszahoz", {"szam": 5}),
        "hány óra van?": ("ido.most", {}),
        "mentés": ("mentes.keszit", {}),
        "Alfréd, minden rendben?": ("allapot.mutat", {}),
        "mit tudsz?": ("sugo.mutat", {}),
    }
    KERDES = ["kész a 3 ablak rajza?", "töröld az e-mailt", "írj egy levelet Péternek", "miért kék az ég?",
              "mennyi idő alatt készül el egy ház?", "mi a teendő csőtörésnél?", "új teendő:", "Alfréd"]

    def test_parancsok(self):
        for mondat, (eszkoz, p) in self.JO.items():
            with self.subTest(mondat):
                s = ert(mondat)
                self.assertIsNotNone(s)
                self.assertEqual((s.eszkoz, s.parameterek), (eszkoz, p))

    def test_kerdes_nem_parancs(self):
        for mondat in self.KERDES:
            with self.subTest(mondat):
                self.assertIsNone(ert(mondat))

    def test_ekezet_nelkul_is(self):
        for mondat, (eszkoz, _) in self.JO.items():
            with self.subTest(mondat):
                self.assertEqual(ert(hajt(mondat)).eszkoz, eszkoz)

    def test_hossz_megmarad(self):
        for s in ("ŐŰőű İI ẞß", "Árvíztűrő tükörfúrógép"):
            self.assertEqual(len(hajt(s)), len(s))

    def test_claude_megszolitas(self):
        self.assertEqual(claude_keres("Alfréd, Claude: Miért kék az ég?"), "Miért kék az ég?")
        self.assertIsNone(claude_keres("a Claude jó"))

    def test_minden_szabaly_letezo_eszkoz(self):
        self.assertEqual({e for e, _, _ in SZABALYOK} - set(ESZKOZOK), set())


class KapuTeszt(Alap):
    def test_szabalyok(self):
        for cs in ("telefon", "gep", "hang"):
            self.assertIs(szabaly(Kockazat.OLVAS, cs), Dontes.MEHET)
            self.assertIsNot(szabaly(Kockazat.KULSO, cs), Dontes.MEHET)
            self.assertIsNot(szabaly(Kockazat.TOROL, cs), Dontes.MEHET)
        self.assertIs(szabaly(Kockazat.TOROL, "hang"), Dontes.TILOS)

    def ket_teendo(self):
        m = self.mag()
        self.kerdez(m, "új teendő: egy")
        self.kerdez(m, "új teendő: kettő")
        return m

    def elo(self, m):
        return [s["szoveg"] for s in m.tar.sorok("SELECT szoveg FROM teendo WHERE torolve IS NULL ORDER BY id")]

    def test_torles_csak_jovahagyassal(self):
        m = self.ket_teendo()
        v = self.kerdez(m, "töröld az 1-et")
        self.assertIn("Jóváhagyást kérek", v["szoveg"])
        self.assertEqual(self.elo(m), ["egy", "kettő"])
        self.assertTrue(m.engedelyez(v["engedely"])[0])
        self.assertEqual(self.elo(m), ["kettő"])
        self.assertFalse(m.engedelyez(v["engedely"])[0], "egy engedély csak egyszer jó")

    def test_az_osszes_a_kereskor_letezokre_szol(self):
        m = self.ket_teendo()
        v = self.kerdez(m, "töröld az összes teendőt")
        self.kerdez(m, "új teendő: később jött")
        m.engedelyez(v["engedely"])
        self.assertEqual(self.elo(m), ["később jött"])

    def test_elutasitas_es_lejarat(self):
        m = self.ket_teendo()
        v = self.kerdez(m, "töröld az 1-et")
        self.assertTrue(m.elutasit(v["engedely"]))
        self.assertFalse(m.engedelyez(v["engedely"])[0])
        v = self.kerdez(m, "töröld a 2-t")
        self.ora.t += 15 * 60
        self.assertFalse(m.engedelyez(v["engedely"])[0])
        self.assertEqual(self.elo(m), ["egy", "kettő"])

    def test_atirt_engedely_nem_fut_le(self):
        m = self.ket_teendo()
        v = self.kerdez(m, "töröld az 1-et")
        m.tar.ir("UPDATE engedely SET parameterek=? WHERE id=?", json.dumps({"szamok": [1, 2]}), v["engedely"])
        self.assertFalse(m.engedelyez(v["engedely"])[0])
        self.assertEqual(self.elo(m), ["egy", "kettő"])

    def test_hangbol_nincs_torles(self):
        m = self.ket_teendo()
        v = self.kerdez(m, "töröld az 1-et", csatorna="hang")
        self.assertIsNone(v["engedely"])
        self.assertEqual(m.kapu.varok(), [])

    def test_visszahozas_es_lomtar(self):
        m = self.ket_teendo()
        m.engedelyez(self.kerdez(m, "töröld az 1-et")["engedely"])
        self.kerdez(m, "hozd vissza az 1-et")
        self.assertEqual(self.elo(m), ["egy", "kettő"])
        m.engedelyez(self.kerdez(m, "töröld az 1-et")["engedely"])
        self.ora.t += 31 * 86400
        m.karbantart()
        self.assertIsNone(m.tar.sor("SELECT * FROM teendo WHERE id=1"))


class MagTeszt(Alap):
    def test_azonos_kulcs_egyszer(self):
        m = self.mag()
        a, b = m.fogad("új teendő: x", kulcs="k1"), m.fogad("új teendő: x", kulcs="k1")
        self.assertEqual(a, b)
        self.assertEqual(m.tar.sor("SELECT COUNT(*) n FROM teendo")["n"], 1)

    def test_ujrainditas_nem_ismetel(self):
        m = self.mag()
        az = m.fogad("miért kék az ég?")
        m._felbemaradtak()
        s = m.tar.sor("SELECT * FROM uzenet WHERE id=?", az)
        self.assertEqual(s["allapot"], "hiba")
        self.assertIn("újraindultam", s["szoveg"])

    def test_nincs_ilyen_teendo(self):
        v = self.kerdez(self.mag(), "kész a 99")
        self.assertEqual(v["allapot"], "hiba")
        self.assertIn("Nincs ilyen teendő", v["szoveg"])

    def test_naplo_lanc(self):
        m = self.mag()
        self.kerdez(m, "új teendő: x")
        self.kerdez(m, "új teendő: y")
        self.assertTrue(m.tar.naplo_ep())
        utolso = m.tar.sor("SELECT * FROM naplo ORDER BY id DESC LIMIT 1")
        m.tar.ir("DELETE FROM naplo WHERE id=?", utolso["id"])
        self.assertFalse(m.tar.naplo_ep(), "a levágott vég is kiderül")
        m.tar.ir("INSERT INTO naplo VALUES(?,?,?,?,?)", *utolso.values())
        self.assertTrue(m.tar.naplo_ep())
        m.tar.ir("UPDATE naplo SET esemeny='más' WHERE id=1")
        self.assertFalse(m.tar.naplo_ep())

    def test_allapot_oszinte(self):
        a = {s["nev"]: s for s in self.mag().allapot()}
        self.assertFalse(a["Helyi modell"]["jo"])
        self.assertFalse(a["Claude"]["jo"])
        self.assertFalse(a["Mentés"]["jo"])
        self.assertTrue(a["Adattár"]["jo"])
