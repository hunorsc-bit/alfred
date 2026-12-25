"""Projektközpont és Tervezőműhely: projektek, munkalapok és órák, határidők egy listában, rajzok és dokumentumok projektenként, parancsok, felület."""

from datetime import datetime

from alfred import projekt
from alfred.ertelmezo import ert
from tesztek.segitseg import Alap
from tesztek.test_szerver import Kiszolgalt


class Projekt(Alap):
    def setUp(self):
        super().setUp()
        self.ora.t = datetime(2026, 12, 25, 10, 0).timestamp()
        self.m = self.mag()

    def uj(self, fajta, **k) -> int:
        v = self.m.gombbol("projekt.uj", {"fajta": fajta, **k}, "gep")
        self.assertTrue(v["jo"], v)
        return int(v["szoveg"])

    def test_munkalapok_orai_projektenkent_es_kinkent(self):
        h = self.uj("projekt", cim="Kovács-ház", tipus="Építkezés", allapot="Folyamatban")
        w = self.uj("projekt", cim="pekseg.hu", tipus="Weboldal")
        self.uj("munkalap", szulo=h, cim="Zsaluzás", ki="Feri", ora="8", nap="2026-12-22")
        self.uj("munkalap", szulo=h, cim="Betonozás", ki="Feri", ora="2,5", nap="2026-12-23")
        self.uj("munkalap", szulo=w, cim="Nyitólap", ki="Anna", ora="3", nap="2026-12-23")
        self.uj("munkalap", szulo=h, cim="Kitűzés", ki="Feri", ora="4", nap="2026-11-30")   # előző hónap
        d = projekt.lap(self.m, "munkalapok")
        self.assertEqual((d["db"], d["havi"]["ora"], d["havi"]["db"]), (4, 13.5, 3))
        self.assertEqual(d["havi"]["projektenkent"], [{"nev": "Kovács-ház", "ora": 10.5, "db": 2}, {"nev": "pekseg.hu", "ora": 3, "db": 1}])
        self.assertEqual(d["havi"]["kinkent"][0], {"nev": "Feri", "ora": 10.5, "db": 2})
        p = next(x for x in projekt.lap(self.m, "projektek")["projektek"] if x["id"] == h)
        self.assertEqual((p["ora"], p["munkalap_db"], p["utolso"]), (14.5, 3, "2026-12-23"))

    def test_hibas_ora_es_projekt_nelkuli_munkalap(self):
        h = self.uj("projekt", cim="Kovács-ház")
        self.assertFalse(self.m.gombbol("projekt.uj", {"fajta": "munkalap", "szulo": h, "cim": "x", "ora": "30"}, "gep")["jo"])
        self.assertFalse(self.m.gombbol("projekt.uj", {"fajta": "munkalap", "szulo": 0, "cim": "x"}, "gep")["jo"])
        self.assertFalse(self.m.gombbol("projekt.uj", {"fajta": "projekt", "cim": "kovács-HÁZ"}, "gep")["jo"], "két azonos nevű projekt")
        self.assertFalse(self.m.gombbol("projekt.uj", {"fajta": "projekt", "cim": ""}, "gep")["jo"])

    def test_hataridok_egy_listaban(self):
        h = self.uj("projekt", cim="Kovács-ház", hatarido="2027-03-31")
        w = self.uj("projekt", cim="pekseg.hu", tipus="Weboldal", web="pekseg.hu", domain_lejar="2026-12-30")
        k = self.uj("projekt", cim="Régi ház", allapot="Kész", hatarido="2026-01-01")
        r = self.uj("hatarido", szulo=h, cim="Födém betonozása", nap="2026-12-20")
        self.uj("dokumentum", szulo=h, cim="Építési engedély", tipus="Engedély", hatarido="2027-01-05")
        self.uj("hatarido", szulo=k, cim="Elfelejtett", nap="2026-01-01")
        l = projekt.hataridok(self.m)
        self.assertEqual([(x["cim"], x["hatra"]) for x in l], [("Födém betonozása", -5), ("Lejár a domain: pekseg.hu", 5), ("Engedély: Építési engedély", 11), ("A projekt határideje", 96)])
        self.assertEqual(projekt.allas(self.m)["lejart"], 1)
        self.assertEqual(projekt.allas(self.m)["heten"], 1)
        self.assertIn("határidő: Kovács-ház, Födém betonozása, 5 napja lejárt", projekt.reggeli(self.m))
        # teljesítve: eltűnik a nyitottak közül; a pipa újbóli megnyomására visszajön
        self.assertEqual(self.m.gombbol("projekt.kesz", {"id": r}, "gep")["szoveg"], "Kész: Födém betonozása")
        self.assertNotIn("Födém betonozása", [x["cim"] for x in projekt.hataridok(self.m)])
        self.assertEqual(projekt.lap(self.m, "hataridok")["kesz"][0]["cim"], "Födém betonozása")
        self.assertEqual(self.m.gombbol("projekt.kesz", {"id": r}, "gep")["szoveg"], "Újra nyitott: Födém betonozása")
        self.assertIn("Födém betonozása", [x["cim"] for x in projekt.hataridok(self.m)])
        del w

    def test_rajzok_projektenkent_es_kepek(self):
        h = self.uj("projekt", cim="Kovács-ház")
        v = self.m.iratok.feltolt("foldszint.png", b"\x89PNG\r\n\x1a\n" + b"0" * 100)
        self.uj("rajz", szulo=h, cim="Földszinti alaprajz", tipus="Alaprajz", fajl=v["nev"])
        self.uj("rajz", szulo=h, cim="Metszet A-A", tipus="Metszet", fajl="nincs-ilyen.pdf")
        d = projekt.lap(self.m, "rajzok")
        self.assertEqual(len(d["csoportok"]), 1)
        t = {x["cim"]: x for x in d["csoportok"][0]["tetelek"]}
        self.assertTrue(t["Földszinti alaprajz"]["irat"] and t["Földszinti alaprajz"]["kep"])
        self.assertEqual((t["Metszet A-A"]["irat"], t["Metszet A-A"]["kep"]), (0, False))
        self.assertEqual([x["cim"] for x in projekt.lap(self.m, "haromd")["csoportok"][0]["tetelek"]], ["Földszinti alaprajz"])

    def test_atsorolas_masik_projekthez_es_torles_a_kapun(self):
        h, g = self.uj("projekt", cim="Kovács-ház"), self.uj("projekt", cim="Nagy-ház")
        r = self.uj("rajz", szulo=h, cim="Homlokzat")
        self.assertTrue(self.m.gombbol("projekt.modosit", {"id": r, "szulo": g, "cim": "Homlokzat"}, "gep")["jo"])
        self.assertEqual(projekt.lap(self.m, "rajzok")["csoportok"][0]["cim"], "Nagy-ház")
        self.assertFalse(self.m.gombbol("projekt.modosit", {"id": r, "szulo": r}, "gep")["jo"], "rajz alá nem sorolható")
        v = self.m.gombbol("projekt.torol", {"id": g}, "gep")
        self.assertTrue(v["engedely"], "törlés csak jóváhagyással")
        self.assertIn("Vele együtt 1 tétel", self.m.tar.sor("SELECT leiras FROM engedely ORDER BY rowid DESC LIMIT 1")["leiras"])

    def test_parancsok(self):
        jo = {"új projekt: Kovács-ház, Szeged": ("projekt.mondat", {"szoveg": "Kovács-ház, Szeged", "web": False}),
              "Alfréd, új weboldal projekt: pekseg.hu": ("projekt.mondat", {"szoveg": "pekseg.hu", "web": True}),
              "munkalap, Kovács-ház: 8 óra zsaluzás, Feri": ("projekt.munkalap", {"szoveg": "8 óra zsaluzás, Feri", "projekt": "Kovács-ház"}),
              "projektjeim": ("projekt.lista", {}), "hogy állnak a projektek?": ("projekt.lista", {}),
              "projekthatáridők": ("projekt.hataridok", {}), "milyen határidők vannak a projekteknél?": ("projekt.hataridok", {})}
        for mondat, (eszkoz, p) in jo.items():
            with self.subTest(mondat):
                s = ert(mondat)
                self.assertEqual((s.eszkoz, s.parameterek), (eszkoz, p))
        for mondat in ("munkalapok", "munkalap: 8 óra", "projekt", "új projektor kell", "a projektek jók", "mi az a projekt?", "határidő", "milyen projektet ajánlasz?", "mik a határidők?",
                       "új projekt, hogyan kezdjem?", "új projekt: hogyan kezdjem?", "munkalap kitöltése: hogy kell?"):
            with self.subTest(mondat):
                s = ert(mondat)
                self.assertFalse(s and s.eszkoz.startswith("projekt"), mondat)

    def test_mondatbol(self):
        self.assertIn("Felvettem a projektek közé: Kovács-ház.", self.kerdez(self.m, "új projekt: Kovács-ház, Szeged")["szoveg"])
        self.assertIn("(weboldal)", self.kerdez(self.m, "új weboldal projekt: pekseg.hu")["szoveg"])
        p = {x["cim"]: x for x in projekt.lap(self.m, "projektek")["projektek"]}
        self.assertEqual((p["Kovács-ház"]["hely"], p["Kovács-ház"]["tipus"], p["pekseg.hu"]["tipus"], p["pekseg.hu"]["web"]), ("Szeged", "Egyéb", "Weboldal", "pekseg.hu"))
        self.assertIn("Már van ilyen nevű projekt", self.kerdez(self.m, "új projekt: kovács-ház")["szoveg"])
        self.kerdez(self.m, "munkalap, kovács: 1 óra rossz")
        self.kerdez(self.m, "stop")
        self.assertEqual(projekt.lap(self.m, "munkalapok")["db"], 0, "a „stop” visszavonja a munkalapot")
        v = self.kerdez(self.m, "munkalap, kovács: 7,5 óra falazás, Feri")
        self.assertEqual(v["szoveg"], "Munkalap felvéve, Kovács-ház: falazás, 7,5 óra, Feri.")
        self.assertIn("Nem találom ezt a projektet", self.kerdez(self.m, "munkalap, Szabó-ház: 2 óra takarítás")["szoveg"])
        self.assertIn("Kovács-ház (egyéb, előkészítés), 7,5 óra munka", self.kerdez(self.m, "projektjeim")["szoveg"])
        self.assertIn("nincs projekthatáridő", self.kerdez(self.m, "projekthatáridők")["szoveg"])

    def test_kezdolap_es_kuka(self):
        h = self.uj("projekt", cim="Kovács-ház", allapot="Folyamatban")
        self.assertEqual(self.m.hud()["kozpont"]["projekt"]["fut"], 1)
        projekt.TAR.kidob(self.m, h)
        self.assertEqual(projekt.lap(self.m, "projektek")["kuka"][0]["id"], h)
        self.assertTrue(self.m.gombbol("projekt.visszahoz", {"id": h}, "gep")["jo"])


    def test_orak_a_mondatbol(self):
        self.uj("projekt", cim="Kovács-ház")
        for mondat, varas in (("munkalap, kovács: 8 órát zsaluztunk, Feri", "Munkalap felvéve, Kovács-ház: zsaluztunk, 8 óra, Feri."),
                              ("munkalap, kovács: 2,5 órán át falazás", "Munkalap felvéve, Kovács-ház: falazás, 2,5 óra."),
                              ("munkalap, kovács: 18 órakor kész a zsaluzás", "Munkalap felvéve, Kovács-ház: 18 órakor kész a zsaluzás.")):
            with self.subTest(mondat):
                self.assertEqual(self.kerdez(self.m, mondat)["szoveg"], varas)

    def test_atsorolas_hibanal_nem_marad_felig(self):
        h, g = self.uj("projekt", cim="Kovács-ház"), self.uj("projekt", cim="Nagy-ház")
        ml = self.uj("munkalap", szulo=h, cim="Zsaluzás", ora="8")
        self.assertFalse(self.m.gombbol("projekt.modosit", {"id": ml, "szulo": g, "ora": "30"}, "gep")["jo"])
        self.assertEqual(projekt.TAR.egy(self.m, ml)["szulo"], h)

    def test_torolt_projekt_reszei(self):
        h = self.uj("projekt", cim="Kovács-ház")
        r = self.uj("rajz", szulo=h, cim="Homlokzat")
        projekt.TAR.kidob(self.m, r)
        projekt.TAR.kidob(self.m, h)
        self.assertEqual((projekt.lap(self.m, "rajzok")["csoportok"], projekt.allas(self.m)["rajz"]), ([], 0))
        v = self.m.gombbol("projekt.visszahoz", {"id": r}, "gep")
        self.assertEqual((v["jo"], v["szoveg"]), (False, "Előbb a projektet hozd vissza, ehhez tartozik."))
        self.assertTrue(self.m.gombbol("projekt.visszahoz", {"id": h}, "gep")["jo"])
        self.assertTrue(self.m.gombbol("projekt.visszahoz", {"id": r}, "gep")["jo"])
        self.assertFalse(self.m.gombbol("projekt.munkalap", {"szoveg": "x"}, "gep")["jo"], "hiányzó projektnév: érthető hiba, nem 500")


class ProjektVegpont(Kiszolgalt):
    def test_lapok_es_iras(self):
        from tesztek.test_szerver import Szerver
        self.assertEqual(self.hiv("/api/projekt/projektek")[0], 401)
        Szerver.belep(self)
        for lap in projekt.LAPOK:
            self.assertEqual(self.hiv(f"/api/projekt/{lap}")[0], 200, lap)
        self.assertEqual(self.hiv("/api/projekt/ismeretlen")[0], 404)
        kod, v, _ = self.hiv("/api/projekt/uj", {"fajta": "projekt", "cim": "Kovács-ház"})
        self.assertTrue(v["jo"], v)
        self.assertEqual(self.hiv("/api/projekt/uj", {"fajta": "munkalap", "szulo": "1", "cim": "x"})[0], 400)
        self.assertEqual(self.hiv("/api/projekt/projektek")[1]["projektek"][0]["cim"], "Kovács-ház")
