"""Magánközpont: tételek, napi pipák, összesítések, törlés jóváhagyással, és hogy ebből semmi nem megy ki a gépről."""

import json
import time
import unittest
from datetime import date, datetime

from alfred import magan
from alfred.ertelmezo import ert
from tesztek.segitseg import Alap, al_claude
from tesztek.test_szerver import Kiszolgalt


class Magan(Alap):
    def setUp(self):
        super().setUp()
        self.ora.t = datetime(2026, 12, 25, 10, 0).timestamp()  # péntek
        self.m = self.mag()

    def uj(self, fajta, **k) -> int:
        v = self.m.gombbol("magan.uj", {"fajta": fajta, **k}, "gep")
        self.assertTrue(v["jo"], v)
        return int(v["szoveg"])

    def tesz(self, mit, **k) -> dict:
        return self.m.gombbol("magan." + mit, k, "gep")

    def nap(self, n):
        self.ora.t = datetime(2026, 12, n, 10, 0).timestamp()

    def test_napirend_ismetlodik_es_naponta_pipalhato(self):
        self.nap(21)
        minden, hetvege = self.uj("napirend", cim="Reggeli", ora="07:00"), self.uj("napirend", cim="Alvás tovább", napok=[5, 6])
        self.tesz("pipa", id=minden, nap="2026-12-21", ertek=1)
        self.nap(25)
        self.assertEqual([t["cim"] for t in magan.lap(self.m, "ma")["napirend"]], ["Reggeli"])
        self.assertEqual([t["cim"] for t in magan.lap(self.m, "ma", "2026-12-26")["napirend"]], ["Reggeli", "Alvás tovább"])
        d = magan.lap(self.m, "ma", "2026-12-21")
        self.assertTrue(d["napirend"][0]["kesz"])
        self.assertFalse(magan.lap(self.m, "ma")["napirend"][0]["kesz"])
        self.assertEqual([(x["kesz"], x["ossz"]) for x in d["het"]], [(1, 1), (0, 1), (0, 1), (0, 1), (0, 1), (0, 2), (0, 2)])
        self.assertTrue(hetvege)

    def test_a_felvetel_elotti_napok_nem_szamitanak(self):
        self.uj("szokas", cim="Olvasás")
        self.assertEqual([x["ossz"] for x in magan.lap(self.m, "ma")["het"]], [0, 0, 0, 0, 1, 1, 1])
        self.assertEqual(magan.lap(self.m, "ma")["szokasok"][0]["sor"], [None] * 6 + [False])

    def test_koveto_a_celig_szamol(self):
        v = self.uj("koveto", cim="Víz", cel=8, egyseg="pohár")
        self.tesz("pipa", id=v, ertek=7)
        self.assertEqual(magan.lap(self.m, "ma")["szamok"]["koveto"], [0, 1])
        self.tesz("pipa", id=v, ertek=8)
        self.assertEqual(magan.lap(self.m, "ma")["szamok"]["koveto"], [1, 1])

    def test_kozerzet_naponta_egy_sor(self):
        self.tesz("nap", kozerzet=4)
        self.tesz("nap", cim="Műhelynap", energia=2)
        d = magan.lap(self.m, "ma")["napja"]
        self.assertEqual((d["cim"], d["kozerzet"], d["energia"]), ("Műhelynap", 4, 2))
        self.assertEqual(self.m.tar.sor("SELECT COUNT(*) n FROM magan")["n"], 1)
        self.assertEqual(magan.lap(self.m, "ma", "2026-12-24")["napja"]["kozerzet"], 0)

    def test_hibas_adat_erthetoen_visszajon(self):
        for k in ({"fajta": "napirend", "cim": "x", "ora": "25:00"}, {"fajta": "napirend", "cim": "  "}, {"fajta": "kiadas", "osszeg": "sok"}, {"fajta": "kiadas", "osszeg": "-5"},
                  {"fajta": "listatetel", "cim": "x", "szulo": 99}, {"fajta": "nincs"}, {"fajta": "nap"}, {"fajta": "etel", "cim": "x", "nap": "holnap"}, {"fajta": "jegyzet", "rajz": [["x"]]}, {"fajta": "szokas", "cim": "x", "napok": [9]}):
            v = self.m.gombbol("magan.uj", k, "gep")
            self.assertFalse(v["jo"], k)
            self.assertGreater(len(v["szoveg"]), 10)
        self.assertEqual(self.m.tar.sor("SELECT COUNT(*) n FROM magan")["n"], 0)

    def test_torles_csak_jovahagyassal_es_visszahozhato(self):
        l = self.uj("lista", cim="Bevásárlás")
        t = self.uj("listatetel", cim="Tej", szulo=l)
        v = self.tesz("torol", id=l)
        self.assertIn("Vele együtt 1 tétel", self.m.kapu.varok()[0]["leiras"])
        self.assertEqual(len(magan.lap(self.m, "bevasarlas")["listak"]), 1)
        self.assertTrue(self.m.engedelyez(v["engedely"])[0])
        d = magan.lap(self.m, "bevasarlas")
        self.assertEqual((d["listak"], [x["id"] for x in d["kuka"]]), ([], [l]))
        self.tesz("visszahoz", id=l)
        self.assertEqual(magan.lap(self.m, "bevasarlas")["listak"][0]["tetelek"][0]["id"], t)

    def test_hangbol_torles_nincs(self):
        t = self.uj("elv", cim="Este 9 után nincs munka")
        self.assertIsNone(self.m.gombbol("magan.torol", {"id": t}, "hang")["engedely"])
        self.assertEqual(len(magan.lap(self.m, "elvek")["elvek"]), 1)

    def test_kuka_harminc_nap_utan_urul(self):
        t = self.uj("elv", cim="x")
        self.m.engedelyez(self.tesz("torol", id=t)["engedely"])
        self.ora.t += 29 * 86400
        magan.karbantart(self.m)
        self.assertEqual(len(magan.lap(self.m, "elvek")["kuka"]), 1)
        self.ora.t += 2 * 86400
        magan.karbantart(self.m)
        self.assertEqual(self.m.tar.sorok("SELECT * FROM magan"), [])

    def test_etrend_masolas_nem_ir_felul(self):
        self.uj("etel", cim="Leves", nap="2026-12-15", mikor="Ebéd")
        self.uj("etel", cim="Pizza", nap="2026-12-16", mikor="Vacsora")
        self.uj("etel", cim="Pörkölt", nap="2026-12-22", mikor="Ebéd")
        self.assertIn("1 étkezést", self.tesz("etrend")["szoveg"])
        self.assertEqual([(t["nap"], t["cim"]) for t in magan.lap(self.m, "bevasarlas")["etelek"]], [("2026-12-22", "Pörkölt"), ("2026-12-23", "Pizza")])

    def test_edzes_cel_es_sorozat(self):
        self.tesz("edzescel", cel="2")
        for n in ("2026-12-08", "2026-12-09", "2026-12-15", "2026-12-17", "2026-12-22"):
            self.tesz("pipa", id=self.uj("edzes", cim="Futás", nap=n, perc=30), ertek=1)
        self.uj("edzes", cim="futás", nap="2026-12-25", perc=40)
        d = magan.lap(self.m, "edzes")
        self.assertEqual((d["kesz"], d["cel"], d["perc"], d["aktiv"], d["sorozat"]), (1, 2, 30, 1, 2), "a folyó hét még nem számít a sorozatba, de nem is szakítja meg")
        self.tesz("pipa", id=d["edzesek"][-1]["id"], ertek=1)
        d = magan.lap(self.m, "edzes")
        self.assertEqual((d["sorozat"], d["fajtak"][0]["db"], d["fajtak"][0]["perc"]), (3, 2, 70))

    def test_penz_honapja(self):
        self.uj("bevetel", osszeg="520 000", cim="Fizetés")
        self.uj("kiadas", osszeg="21.400", cim="Tankolás", kategoria="Autó")
        self.uj("kiadas", osszeg=9999, nap="2026-11-30")
        sz = self.uj("szamla", cim="Villany", osszeg=18500, esedekes=8, kategoria="Rezsi és előfizetés")
        self.tesz("pipa", id=sz, nap="2026-12-01", ertek=1)
        d = magan.lap(self.m, "penz")
        self.assertEqual((d["bevetel"], d["kiadas"], d["szamla"], d["marad"]), (520000, 21400, 18500, 480100))
        self.assertTrue(d["szamlak"][0]["kesz"])
        jan = magan.lap(self.m, "penz", "2027-01-10")
        self.assertEqual((jan["szamlak"][0]["kesz"], jan["marad"]), (False, -18500), "a havi számla következő hónapban újra esedékes")
        self.assertEqual(magan.lap(self.m, "penz", "2026-11-10")["szamla"], 0, "a felvétele előtti hónapban még nem volt")

    def test_teendo_napra_es_atteves(self):
        t = lambda **k: self.m.gombbol("teendo.uj", {"szoveg": "x", **k}, "gep")  # noqa: E731
        t(nap="2026-12-22", fontos=3)
        t(nap="2026-12-27", ora="09:00")
        t()
        self.assertFalse(t(nap="szombat")["jo"])
        d = magan.lap(self.m, "teendok")
        self.assertEqual([len(d[k]) for k in ("aznap", "attolt", "jon", "napnelkul")], [0, 1, 1, 1])
        self.m.gombbol("teendo.mara", {}, "gep")
        self.m.gombbol("teendo.modosit", {"szam": 3, "ora": "14:00", "nap": "2026-12-25", "fontos": 1, "szoveg": None}, "gep")
        d = magan.lap(self.m, "teendok")
        self.assertEqual([(x["id"], x["fontos"], x["ora"]) for x in d["aznap"]], [(1, 3, ""), (3, 1, "14:00")])

    def test_reggeli_lap_a_mait_es_fontosat_hozza_elore(self):
        from alfred import napi
        for szoveg, k in (("nap nélkül", {}), ("jövő héten", {"nap": "2026-12-30", "fontos": 3}), ("mai sima", {"nap": "2026-12-25"}), ("mai fontos", {"nap": "2026-12-25", "fontos": 3})):
            self.m.gombbol("teendo.uj", {"szoveg": szoveg, **k}, "gep")
        self.assertEqual([x["szoveg"] for x in napi.lap(self.m)["legfontosabb"]], ["mai fontos", "mai sima", "nap nélkül"])

    def test_jegyzet_es_rajz(self):
        j = self.uj("jegyzet")
        self.assertTrue(self.tesz("modosit", id=j, cim="Terasz", szoveg="  a\n b ", rajz=[[0, 1, 2, 3, 4]])["jo"])
        self.assertFalse(self.tesz("modosit", id=j, rajz=[[0, 1]])["jo"])
        d = magan.lap(self.m, "jegyzet")["jegyzetek"][0]
        self.assertEqual((d["cim"], d["szoveg"], d["rajz"]), ("Terasz", "a\n b", [[0, 1, 2, 3, 4]]))

    def test_minden_lap_ures_adattal_is_megy(self):
        for l in magan.LAPOK:
            self.assertEqual(magan.lap(self.m, l)["ma"], "2026-12-25")

    # --- mondatból
    def test_mondatok(self):
        for mondat, eszkoz, p in [
            ("bevásárlólista: tej, kenyér", "lista.bovit", {"szoveg": "tej, kenyér"}), ("Írd fel a bevásárlólistára, hogy vaj", "lista.bovit", {"szoveg": "vaj"}),
            ("tedd fel a tejfölt a bevásárlólistára", "lista.bovit", {"szoveg": "a tejfölt"}), ("mi van a bevásárlólistán?", "lista.mutat", {}), ("mit kell venni a boltban", "lista.mutat", {}),
            ("költöttem 5 400 forintot tankolásra", "penz.kiadas", {"osszeg": 5400, "szoveg": "tankolásra"}), ("kiadás: 12 ezer Ft mozi", "penz.kiadas", {"osszeg": 12000, "szoveg": "mozi"}),
            ("fizettem 3000 forintot", "penz.kiadas", {"osszeg": 3000, "szoveg": ""}), ("fizettem 5.000 Ft-ot parkolásra", "penz.kiadas", {"osszeg": 5000, "szoveg": "parkolásra"}),
            ("költöttem 1,5 ezer forintot kávéra", "penz.kiadas", {"osszeg": 1500, "szoveg": "kávéra"}), ("elköltöttem 1.2 millió forintot autóra", "penz.kiadas", {"osszeg": 1200000, "szoveg": "autóra"}),
            ("bevásárlólistára tej és kenyér", "lista.bovit", {"szoveg": "tej és kenyér"}), ("mennyit költöttem ebben a hónapban?", "penz.mutat", {}), ("jegyzet: a padló 18 mm", "jegyzet.uj", {"szoveg": "a padló 18 mm"}),
        ]:
            s = ert(mondat)
            self.assertIsNotNone(s, mondat)
            self.assertEqual((s.eszkoz, s.parameterek), (eszkoz, p), mondat)
        for m in ("Mennyit költöttünk céges reklámra tavaly?", "költöttem 5000 forintot céges tankolásra", "Milyen legyen a bevásárlólista egy hétre?", "Készíts jegyzetet a tegnapi megbeszélésről", "a boltban voltam", "költöttem 5.4 forintot"):
            self.assertIsNone(ert(m), m)

    def test_lista_a_fo_listara_kerul_es_visszavonhato(self):
        self.uj("lista", cim="Bevásárlás")
        self.uj("lista", cim="Barkácsbolt")
        self.assertIn("Bevásárlás", self.kerdez(self.m, "bevásárlólista: tej, a kenyér és 2 kiló alma")["szoveg"])
        l = magan.lap(self.m, "bevasarlas")["listak"][0]
        self.assertEqual((l["cim"], [t["cim"] for t in l["tetelek"]]), ("Bevásárlás", ["Tej", "Kenyér", "2 kiló alma"]))
        self.assertIn("Visszavontam", self.kerdez(self.m, "stop")["szoveg"])
        self.assertEqual(magan.lap(self.m, "bevasarlas")["listak"][0]["tetelek"], [])

    def test_kiadas_kategoriat_kap(self):
        self.kerdez(self.m, "költöttem 5400 forintot tankolásra")
        k = magan.lap(self.m, "penz")["kiadasok"][0]
        self.assertEqual((k["kategoria"], k["osszeg"], k["nap"]), ("Autó", 5400, "2026-12-25"))
        self.assertIn("5 400 Ft", self.kerdez(self.m, "mennyit költöttem?")["szoveg"].replace("\u00a0", " "))

    def test_semmi_nem_megy_ki_belole(self):
        self.m.b.claude_parancs = al_claude(self.mappa)
        for s in ("jegyzet: titkos padló", "költöttem 5400 forintot titkos dologra", "bevásárlólista: titkos ital"):
            self.kerdez(self.m, s)
        self.kerdez(self.m, "Claude, miről beszéltünk?")
        self.assertNotIn("titkos", json.dumps(self.claude_hivas()["be"], ensure_ascii=False))
        self.assertNotIn("titkos", json.dumps(self.m.tar.sorok("SELECT reszlet FROM naplo"), ensure_ascii=False))

    def test_regi_adattar_atall(self):
        """A 0.4.0 adattárából a teendők, és a „csak a gépen” kérések jelölése is átjön."""
        import sqlite3

        from alfred import tar
        ut = self.mappa / "regi.db"
        k = sqlite3.connect(ut)
        for s in tar.SEMAK[:2]:
            k.executescript(s)
        k.execute("PRAGMA user_version=2")
        k.execute("INSERT INTO teendo(szoveg,letrehozva) VALUES('régi',?)", (time.time(),))
        k.execute("INSERT INTO uzenet(id,ido,ki,szoveg,agy) VALUES(1,1,'te','bizalmas kérdés','helyi')")
        k.execute("INSERT INTO uzenet(id,ido,ki,szoveg,valasz_erre) VALUES(2,1,'alfred','válasz',1)")
        k.commit()
        k.close()
        t = tar.Tar(ut)
        self.addCleanup(t.bezar)
        self.assertEqual(t.sor("SELECT szoveg,nap,fontos FROM teendo"), {"szoveg": "régi", "nap": "", "fontos": 0})
        self.assertEqual([s["bizalmas"] for s in t.sorok("SELECT bizalmas FROM uzenet")], [1, 1])


class MaganApi(Kiszolgalt):
    def test_lapok_es_muveletek(self):
        self.belep()
        kod, v, _ = self.hiv("/api/magan/uj", {"fajta": "elv", "cim": "Próba"})
        self.assertEqual((kod, v["jo"]), (200, True))
        for l in magan.LAPOK:
            self.assertEqual(self.hiv(f"/api/magan/{l}")[0], 200, l)
        self.assertEqual(self.hiv("/api/magan/ma?nap=2026-12-25")[1]["nap"], "2026-12-25")
        for ut, test, kod in (("/api/magan/ma?nap=butasag", None, 400), ("/api/magan/nincs", None, 404), ("/api/magan/kuld", {}, 400), ("/api/magan/torol", {"id": "1"}, 400), ("/api/munka/uj", {"szoveg": ["x"]}, 400)):
            self.assertEqual(self.hiv(ut, test)[0], kod, ut)

    def test_belepes_nelkul_semmi(self):
        for ut in ("/api/magan/penz", "/api/munkak", "/api/munka/1/jelentes", "/api/fejlesztes"):
            self.assertEqual(self.hiv(ut)[0], 401, ut)
        for ut in ("/api/magan/uj", "/api/munka/uj", "/api/fejlesztes/uj", "/api/fejlesztes/indit"):
            self.assertEqual(self.hiv(ut, {"szoveg": "x"})[0], 401, ut)


class Datum(unittest.TestCase):
    def test_het_es_honap(self):
        self.assertEqual(magan._het("2026-12-27")[0], "2026-12-21")
        self.assertEqual(magan._honap("2026-12-31"), ("2026-12-01", "2027-01-01"))
        self.assertEqual(magan._eltol("2026-03-28", 2), "2026-03-30", "óraátállításnál is egy nap az egy nap")
        self.assertEqual(magan.napnev(date(2026, 12, 25).isoformat()), "december 25., péntek")
