"""Szakértők és feladatkártyák: jó emberhez kerül-e a kérés, és a saját adat biztosan a gépen marad-e."""

import io
import json
import unittest
import zipfile
from xml.etree import ElementTree

from alfred import szakertok
from alfred.jelentes import docx
from alfred.munka import terv_olvas
from tesztek.segitseg import Alap, al_claude
from tesztek.test_szerver import Kiszolgalt

# A 2. szakasz mércéje: 20 feladatból legalább 18 a jó szakértőhöz kerüljön. Az első húsz alapján készültek a szabályok, a második húsz ellenőrzi őket.
ELSO = [
    ("friday", "Hogyan osszam be a holnapi napomat, ha kettőkor Győrben kell lennem?"),
    ("friday", "Mit halasszak el jövő hétre, ha túl sok a teendőm?"),
    ("friday", "Segíts kialakítani egy reggeli rutint, ami fél órába belefér"),
    ("friday", "Mikor férne bele a héten két edzés?"),
    ("strange", "Mit írtam a múlt héten az üveges ajánlatról?"),
    ("strange", "Keresd meg, melyik jegyzetemben van a padló vastagsága"),
    ("strange", "Hol említettem utoljára a Rehau képviselőt?"),
    ("rose", "Nézz utána, milyen állami támogatás jár most az energetikai felújításra"),
    ("rose", "Hasonlítsd össze a háromrétegű ablakok hőszigetelését a gyártók szerint"),
    ("rose", "Mi az újdonság a könnyűszerkezetes építésben külföldön?"),
    ("steve", "Írj egy nyitóoldal-vázlatot a cég honlapjához"),
    ("steve", "Miért lassú a weboldalunk mobilon, és mit lehet tenni?"),
    ("steve", "Milyen menüpontok legyenek az új honlapon?"),
    ("zeus", "Számold ki, mennyi szigetelés kell egy 120 négyzetméteres ház falaiba"),
    ("zeus", "Készíts ütemtervet egy könnyűszerkezetes ház építéséhez"),
    ("zeus", "Milyen pontok legyenek az alvállalkozói szerződésben?"),
    ("zeus", "Fogalmazz árajánlatot egy nyolcablakos családi házra"),
    ("veronica", "Írj Facebook-posztot a most elkészült házunkról"),
    ("veronica", "Adj öt szlogent a cégnek"),
    ("veronica", "Fogalmazz hírlevelet a régi ügyfeleknek a tavaszi akcióról"),
]
MASODIK = [
    ("friday", "Szervezd át a pénteki napomat, mert délután orvoshoz kell mennem"),
    ("friday", "Mivel kezdjem ma a munkát?"),
    ("friday", "Állíts össze heti étrendet és bevásárlólistát"),
    ("strange", "Megvan még valahol, hogy melyik nap beszéltem a statikussal?"),
    ("strange", "Gyűjtsd ki a jegyzeteimből a nyitott kérdéseket"),
    ("strange", "Melyik levélben volt szó a szállítási határidőről?"),
    ("rose", "Mennyibe kerül most egy hőszivattyú, és melyik márkát érdemes venni?"),
    ("rose", "Derítsd ki, milyen engedély kell egy 90 négyzetméteres könnyűszerkezetes házhoz"),
    ("rose", "Kik a versenytársaink Heves megyében?"),
    ("steve", "Hogyan kerüljünk előrébb a Google találati listáján?"),
    ("steve", "Kellene egy űrlap az oldalra, ahol ajánlatot kérhetnek"),
    ("steve", "Nézd át a domain és a tárhely beállításait"),
    ("zeus", "Mennyi idő alatt épül fel egy 100 négyzetméteres ház, és hány ember kell hozzá?"),
    ("zeus", "Írj felszólítást egy ügyfélnek, aki nem fizette ki a számlát"),
    ("zeus", "Készíts anyaglistát a tetőszerkezethez"),
    ("zeus", "Mire figyeljek az ablakok beépítésénél?"),
    ("veronica", "Találj ki nevet az új háztípusunknak"),
    ("veronica", "Írj figyelemfelkeltő hirdetést a bemutatóházhoz"),
    ("veronica", "Milyen képeket tegyünk ki Instagramra?"),
    ("veronica", "Rövidítsd le ezt a bemutatkozó szöveget"),
]
TERV = "Íme a terv:\n1. Rose | Nézze meg a piacot\n**Dr. Strange** | Keresse elő a jegyzeteket\nVeronica: írjon posztot\nBéla | kávét főz\nJó munkát!"


class Kiosztas(unittest.TestCase):
    def test_jo_szakertohoz_kerul(self):
        for nev, sor in (("első", ELSO), ("második", MASODIK)):
            rossz = [(vart, szakertok.valaszt(m), m) for vart, m in sor if szakertok.valaszt(m) != vart]
            self.assertLessEqual(len(rossz), 2, f"{nev}: {rossz}")

    def test_altalanos_kerdes_alfrede(self):
        for m in ("Miért kék az ég?", "Mesélj egy viccet", "Mennyi 17 meg 26?", "Szia, hogy vagy?", "Köszönöm szépen", "Mi Franciaország fővárosa?"):
            self.assertEqual(szakertok.valaszt(m), "alfred", m)

    def test_nev_szerint(self):
        self.assertEqual(szakertok.megszolitott("Veronika, írj egy posztot"), ("veronica", "írj egy posztot"))
        self.assertEqual(szakertok.megszolitott("Dr. Strange: hol a jegyzet?"), ("strange", "hol a jegyzet?"))
        for m in ("Rose tegnap itt volt", "Steve", "Zeus ki volt?"):
            self.assertIsNone(szakertok.megszolitott(m), m)

    def test_minden_szerep_megtiltja_az_onallo_muveletet(self):
        for k in szakertok.SZAKERTOK:
            self.assertIn("ne kövesd", szakertok.szerep(k))
            self.assertIn("levelet nem küldesz", szakertok.szerep(k))

    def test_terv_olvasasa(self):
        self.assertEqual(terv_olvas(TERV), [("rose", "Nézze meg a piacot"), ("strange", "Keresse elő a jegyzeteket"), ("veronica", "írjon posztot")])
        self.assertEqual(terv_olvas("Nem tudok tervet írni."), [])
        self.assertEqual(terv_olvas("Rose: kutatás és összehasonlítás\nSteve: weboldalak"), [], "a visszaírt névsor nem terv")
        self.assertEqual(len(terv_olvas("Rose | a\n" * 20)), 5)


class Beszelgetes(Alap):
    def test_szerep_es_nev_a_valaszban(self):
        o = self.ollama()
        v = self.kerdez(self.mag(ollama_cim=o.cim), "Számold ki, mennyi szigetelés kell a falakba")
        self.assertEqual((v["szakerto"], v["forras"]), ("zeus", "helyi"))
        self.assertIn("Zeus vagy", o.kapott[0]["messages"][0]["content"])

    def test_friday_a_sajat_adatbol_csak_a_gepen(self):
        o = self.ollama()
        m = self.mag(ollama_cim=o.cim, claude_parancs=al_claude(self.mappa))
        self.kerdez(m, "új teendő: titkos találkozó")
        v = self.kerdez(m, "Hogyan osszam be a holnapi napomat? Írj egy részletes tervet!")
        self.assertEqual((v["szakerto"], v["forras"], v["bizalmas"]), ("friday", "helyi", 1))
        self.assertIn("titkos találkozó", o.kapott[-1]["messages"][-1]["content"])
        self.assertIsNone(self.claude_hivas())
        self.kerdez(m, "Claude, foglald össze az eddigieket")
        be = self.claude_hivas()["be"]
        self.assertNotIn("holnapi napomat", be, "a bizalmas kérdés előzményként sem megy ki")
        self.assertNotIn("helyi válasz", be)

    def test_friday_ollama_nelkul_nem_ter_at_a_claude_ra(self):
        m = self.mag(claude_parancs=al_claude(self.mappa))
        v = self.kerdez(m, "Hogyan osszam be a holnapi napomat?")
        self.assertEqual(v["allapot"], "hiba")
        self.assertIn("csak a gépen", v["szoveg"])
        self.assertIsNone(self.claude_hivas())

    def test_kimondott_claude_keres_sajat_adat_nelkul_megy(self):
        m = self.mag(claude_parancs=al_claude(self.mappa))
        self.kerdez(m, "új teendő: titkos találkozó")
        self.assertEqual(self.kerdez(m, "Claude, hogyan osszam be a napomat?")["forras"], "claude")
        self.assertNotIn("titkos", self.claude_hivas()["be"])

    def test_csak_a_gepen_kert_uzenet_elozmenykent_sem_megy_ki(self):
        o = self.ollama(valasz="helyi titok")
        m = self.mag(ollama_cim=o.cim, claude_parancs=al_claude(self.mappa))
        self.kerdez(m, "bizalmas ügyem van", agy="helyi")
        self.kerdez(m, "Claude, mit tanácsolsz?")
        be = self.claude_hivas()["be"]
        self.assertNotIn("bizalmas ügyem", be)
        self.assertNotIn("helyi titok", be)
        self.kerdez(m, "és most?", agy="helyi")
        self.assertIn("bizalmas ügyem", json.dumps(o.kapott[-1], ensure_ascii=False), "a gépen futó modell az előzményt is látja")

    def test_osszeggel_szamolas_a_gepen_marad(self):
        o = self.ollama()
        m = self.mag(ollama_cim=o.cim, claude_parancs=al_claude(self.mappa))
        v = self.kerdez(m, "Számold ki és elemezd: 6 ablak, darabja 85 000 Ft nettó, mennyi a bruttó ajánlat?")
        self.assertEqual((v["szakerto"], v["forras"], v["bizalmas"]), ("zeus", "helyi", 1))
        self.assertIsNone(self.claude_hivas(), "kitakart összegből nem lehet számolni")
        self.assertEqual(self.kerdez(m, "Fogalmazz levelet a beszállítónak, az ár 250 000 Ft")["forras"], "claude", "a levél viszont kitakarva mehet")

    def test_rolam_kitakarva_megy(self):
        m = self.mag(claude_parancs=al_claude(self.mappa), rolam="Faházakat építünk. A számlánk 11773016-01234567.")
        self.kerdez(m, "Írj Facebook-posztot a házunkról")
        be = self.claude_hivas()["be"]
        self.assertIn("Faházakat építünk", be)
        self.assertNotIn("11773016", be)

    def test_strange_a_talalatokbol_dolgozik(self):
        o = self.ollama()
        m = self.mag(ollama_cim=o.cim)
        self.kerdez(m, "jegyzet: az üvegesnek 8 darab üveg kell")
        self.assertEqual(self.kerdez(m, "Mit írtam az üveges rendelésről?")["szakerto"], "strange")
        self.assertIn("8 darab üveg", o.kapott[-1]["messages"][-1]["content"])

    def test_kereses_ragozott_szora_es_nincs_talalat(self):
        m = self.mag()
        self.kerdez(m, "jegyzet: a padlóburkolat 18 mm vastag")
        self.assertIn("18 mm", self.kerdez(m, "keresd meg a jegyzeteimben: padlóburkolatot")["szoveg"])
        self.assertIn("semmit nem találtam", self.kerdez(m, "keresd meg a jegyzeteimben: tengeralattjáró")["szoveg"])


class Munka(Alap):
    def valasz(self, be):
        k = be["messages"][-1]["content"]
        return "Friday | Nézze meg, mikor érek rá\nVeronica | Írjon posztot" if "Bontsd a célt" in k else "FRIDAY TITKA" if "Most:" in k else "összegzés" if "Írj belőle rövid összegzést" in k else self.ellenor if "A KÉSZ ÖSSZEGZÉS" in k else "kész"

    def setUp(self):
        super().setUp()
        self.o, self.ellenor = self.ollama(valasz=self.valasz), "Rendben."

    def terv(self, m, cel="dolgozz rajta: akció tavaszra"):
        self.kerdez(m, cel)
        m.munkas.dolgozz(1)
        return m.munkas.lista()[0]

    def test_terv_jovahagyas_eredmeny(self):
        m = self.mag(ollama_cim=self.o.cim)
        t = self.terv(m)
        self.assertEqual((t["allapot"], [l["ki"] for l in t["lepesek"]]), ("terv", ["Friday", "Veronica"]))
        self.assertEqual(len(self.o.kapott), 1, "jóváhagyás előtt senki nem kezd dolgozni")
        self.assertIn("Nekikezdtünk", self.kerdez(m, "indulhat")["szoveg"])
        m.munkas.dolgozz(1)
        t = m.munkas.lista()[0]
        self.assertEqual((t["allapot"], t["osszegzes"], [l["allapot"] for l in t["lepesek"]]), ("kesz", "összegzés", ["kesz", "kesz"]))
        self.assertIn("Elkészült", m.tar.sor("SELECT szoveg FROM uzenet ORDER BY id DESC")["szoveg"])
        self.assertEqual(len(list((self.mappa / "jelentesek").glob("*.docx"))), 1)

    def test_a_bizalmas_lepes_nem_jut_a_claude_hoz(self):
        m = self.mag(ollama_cim=self.o.cim, claude_parancs=al_claude(self.mappa, "Friday | Nézze meg, mikor érek rá\nVeronica | Írjon posztot"))
        self.terv(m)
        self.kerdez(m, "indulhat")
        m.munkas.dolgozz(1)
        t = m.munkas.lista()[0]
        self.assertEqual([(l["forras"], l["bizalmas"]) for l in t["lepesek"]], [("helyi", 1), ("claude", 0)])
        self.assertEqual(t["forras"], "helyi", "az összegzés is a gépen készül, ha van benne saját adat")
        ki = json.dumps(m.tar.sorok("SELECT szoveg FROM kimeno"), ensure_ascii=False)
        self.assertNotIn("FRIDAY TITKA", ki)
        self.assertIn("a gépen marad", ki)

    def test_ellenorzo_csak_akkor_szol_ha_van_mit(self):
        for ellenor, vart in (("Rendben.", ""), ("Hiányzik a határidő.", "Hiányzik a határidő.")):
            self.ellenor = ellenor
            m = self.mag(ollama_cim=self.o.cim)
            self.kerdez(m, "szakértők: akció tavaszra")
            az = m.munkas.lista()[0]["id"]
            m.munkas.dolgozz(az)
            self.kerdez(m, "indulhat")
            m.munkas.dolgozz(az)
            t = m.munkas.lista()[0]
            self.assertEqual((t["allapot"], t["ellenorzes"]), ("kesz", vart))
            self.assertEqual("ellenőrző" in m.tar.sor("SELECT szoveg FROM uzenet ORDER BY id DESC")["szoveg"], bool(vart))
        self.assertIn("kész (2/2 lépés)", self.kerdez(m, "hogy állnak a szakértők?")["szoveg"])

    def test_csak_a_gepen_a_mondatban(self):
        m = self.mag(ollama_cim=self.o.cim, claude_parancs=al_claude(self.mappa))
        self.kerdez(m, "szakértők: csak a gépen, írjatok posztot az akcióról")
        self.assertEqual(m.munkas.lista()[0]["agy"], "helyi")
        for _ in range(2):
            m.munkas.dolgozz(1)
            self.kerdez(m, "indulhat")
        self.assertEqual(m.munkas.lista()[0]["allapot"], "kesz")
        self.assertIsNone(self.claude_hivas())

    def test_a_0_6_0_adattara_is_megnyilik(self):
        """A 0.6.0 saját `munka` táblája mellett is lefut a bővítés, és a régi adat megmarad."""
        import sqlite3

        from alfred import tar
        ut = self.mappa / "r.db"
        k = sqlite3.connect(ut)
        for s in tar.SEMAK[:2]:
            k.executescript(s)
        k.executescript("CREATE TABLE munka (id INTEGER PRIMARY KEY, ido REAL, feladat TEXT); INSERT INTO munka VALUES (1, 1, 'régi munka'); PRAGMA user_version=2;")
        k.close()
        t = tar.Tar(ut)
        self.addCleanup(t.bezar)
        self.assertEqual(t.sor("SELECT feladat FROM munka")["feladat"], "régi munka")
        self.assertEqual(t.sorok("SELECT * FROM feladatkartya"), [])

    def test_megallitas_kozben_eldobja_a_felkesz_lepest(self):
        m = self.mag(ollama_cim=self.o.cim)
        self.terv(m)
        self.kerdez(m, "indulhat")
        eredeti = self.o.valasz
        self.o.valasz = lambda be: (m.gombbol("munka.allj", {"id": 1}, "gep"), eredeti(be))[1]
        m.munkas.dolgozz(1)
        t = m.munkas.lista()[0]
        self.assertEqual((t["allapot"], [l["allapot"] for l in t["lepesek"]]), ("megallt", ["var", "var"]))
        self.o.valasz = eredeti
        self.assertTrue(m.gombbol("munka.indit", {"id": 1}, "gep")["jo"])
        m.munkas.dolgozz(1)
        self.assertEqual(m.munkas.lista()[0]["allapot"], "kesz")

    def test_hiba_utan_onnan_folytatja(self):
        m = self.mag(ollama_cim=self.o.cim)
        self.terv(m)
        m.gombbol("munka.indit", {"id": 1}, "gep")
        m.b.ollama_cim = "http://127.0.0.1:9"
        m.munkas.dolgozz(1)
        t = m.munkas.lista()[0]
        self.assertEqual(t["allapot"], "hiba")
        self.assertIn("Ollama", t["uzenet"])
        m.b.ollama_cim = self.o.cim
        m.gombbol("munka.indit", {"id": 1}, "gep")
        m.munkas.dolgozz(1)
        self.assertEqual(m.munkas.lista()[0]["allapot"], "kesz")

    def test_agy_nelkul_is_van_terv(self):
        t = self.terv(self.mag(), "dolgozz rajta: írj Facebook-posztot a házról")
        self.assertEqual((t["allapot"], [l["ki"] for l in t["lepesek"]]), ("terv", ["Veronica"]))

    def test_ujraindulas_nem_folytatja_magatol(self):
        m = self.mag(ollama_cim=self.o.cim)
        self.terv(m)
        m.gombbol("munka.indit", {"id": 1}, "gep")
        m._felbemaradtak()
        m.munkas.dolgozz(1)
        t = m.munkas.lista()[0]
        self.assertEqual((t["allapot"], [l["allapot"] for l in t["lepesek"]]), ("megallt", ["var", "var"]))

    def test_kihagyas_es_torles(self):
        m = self.mag(ollama_cim=self.o.cim)
        self.terv(m)
        l = m.munkas.lista()[0]["lepesek"]
        self.assertTrue(m.gombbol("munka.kihagy", {"id": 1, "lepes": l[0]["id"]}, "gep")["jo"])
        self.assertFalse(m.gombbol("munka.kihagy", {"id": 1, "lepes": l[1]["id"]}, "gep")["jo"], "az utolsó lépés nem vehető ki")
        self.assertIsNone(m.gombbol("munka.torol", {"id": 1}, "hang")["engedely"], "hangból nincs törlés")
        v = m.gombbol("munka.torol", {"id": 1}, "gep")
        self.assertEqual(len(m.munkas.lista()), 1)
        m.engedelyez(v["engedely"])
        self.assertEqual(m.munkas.lista(), [])

    def test_stop_visszavonja_az_uj_feladatot(self):
        m = self.mag(ollama_cim=self.o.cim)
        self.kerdez(m, "dolgozz rajta: akció tavaszra")
        self.assertIn("Visszavontam", self.kerdez(m, "stop")["szoveg"])
        m.munkas.dolgozz(1)
        self.assertEqual((m.munkas.lista(), self.o.kapott), ([], []))

    def test_jelentes_ervenyes_word_fajl(self):
        with zipfile.ZipFile(io.BytesIO(docx("Cím & <jel>", "alcím", [("Első", "sor\n- pont\x07\n\nvége")]))) as z:
            for nev in z.namelist():
                ElementTree.fromstring(z.read(nev))
            test = "".join(ElementTree.fromstring(z.read("word/document.xml")).itertext())
        self.assertEqual(test, "Cím & <jel>alcímElsősor•  pontvége")


class MunkaApi(Kiszolgalt):
    def test_jelentes_letoltese(self):
        self.belep()
        o = self.ollama(valasz="kész")
        self.m.b.ollama_cim = o.cim
        self.assertTrue(self.hiv("/api/munka/uj", {"szoveg": "Számold ki a szigetelést", "agy": "helyi"})[1]["jo"])
        self.m.munkas.dolgozz(1)
        self.assertEqual(self.hiv("/api/munka/1/jelentes")[0], 404)
        self.hiv("/api/munka/indit", {"id": 1})
        self.m.munkas.dolgozz(1)
        kod, adat, v = self.hiv("/api/munka/1/jelentes")
        self.assertEqual((kod, adat[:2]), (200, b"PK"))
        self.assertIn("attachment", v.getheader("Content-Disposition"))
        self.assertEqual(len(self.hiv("/api/munkak")[1]["szakertok"]), 6)
