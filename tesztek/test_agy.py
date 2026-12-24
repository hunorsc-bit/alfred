import os
import unittest
from unittest import mock

from alfred.agy import nehez
from alfred.szuro import Kitakaro
from tesztek.segitseg import Alap, al_claude


class Szuro(unittest.TestCase):
    TITKOS = {
        "utalj 1 250 000 Ft-ot": "1 250 000", "ára 2,5 millió forint": "2,5 millió", "45 EUR/m2 az ár": "45 EUR", "€ 1200 volt": "1200",
        "12500 forintba kerül": "12500", "számla: 11773016-01234567-00000000": "11773016-01234567",
        "HU42 1177 3016 1111 1018 0000 0000": "1177 3016", "kártya 4111 1111 1111 1111": "4111 1111",
        "Jelszó: Titok123!": "Titok123", "jelszó = alma": "alma", "a jelszavam: xY9-a": "xY9", "a jelszó az, hogy szezám": "szezám",
        "a PIN kód 1234": "1234", "kulcs sk-ant-abcdefghijklmnop1234": "sk-ant", "TAJ: 123 456 788": "123 456 788", "TAJ szám 123456788": "123456788",
        "adóazonosító jel: 8123456789": "8123456789", "személyi: 123456AB": "123456AB", "adószám 12345678-2-10": "12345678-2-10",
        "hívd: +36 30 123 4567": "123 4567", "hívd: 06-20/555-1234": "555-1234", "peter@pelda.hu": "peter@",
        "3000 Hatvan, Kossuth tér 5. alatt": "Kossuth", "a Petőfi utca 12-ben": "Petőfi",
    }
    SZABAD = ["3 db ablak 120x140 cm", "2027. 01. 15-én 10:30-kor", "a ház 125 m2, 3 szobás", "Új jelszó kell a wifihez",
              "6 hét a szállítás, 14 napig érvényes", "a 2026-os terv 4. pontja", "0,8 W/m2K a hőátbocsátás"]

    def test_titkos_nem_megy_ki(self):
        for mondat, tilos in self.TITKOS.items():
            with self.subTest(mondat):
                self.assertNotIn(tilos, Kitakaro().takar(mondat))

    def test_hetkoznapi_szoveg_marad(self):
        for mondat in self.SZABAD:
            with self.subTest(mondat):
                self.assertEqual(Kitakaro().takar(mondat), mondat)

    def test_visszairas(self):
        k = Kitakaro(["Kovács Péter"])
        s = "Kovács Péternek 1 250 000 Ft, +36 30 123 4567"
        t = k.takar(s)
        self.assertNotIn("Kovács", t)
        self.assertEqual(k.vissza(t), s)
        self.assertEqual(k.vissza("[ÖSSZEG_1] rendben"), "1 250 000 Ft rendben")

    def test_jelszo_nem_kerul_vissza(self):
        k = Kitakaro()
        self.assertNotIn("Titok1", k.vissza(k.takar("Jelszó: Titok1")))

    def test_azonos_adat_azonos_jelolo(self):
        t = Kitakaro().takar("500 Ft, aztán 500 Ft, végül 600 Ft")
        self.assertEqual(t, "[ÖSSZEG_1], aztán [ÖSSZEG_1], végül [ÖSSZEG_2]")


class AgyTeszt(Alap):
    def test_alapbol_helyi(self):
        o = self.ollama(valasz="<think>töpreng</think>Mert szóródik a fény.")
        m = self.mag(ollama_cim=o.cim, claude_parancs=al_claude(self.mappa))
        v = self.kerdez(m, "miért kék az ég?")
        self.assertEqual((v["szoveg"], v["forras"]), ("Mert szóródik a fény.", "helyi"))
        self.assertIsNone(self.claude_hivas(), "a Claude-ot nem hívtuk")
        self.assertFalse(o.kapott[0]["think"])

    def test_nehez_feladat_a_claudehoz_megy_kitakarva(self):
        o = self.ollama()
        m = self.mag(ollama_cim=o.cim, claude_parancs=al_claude(self.mappa, "Kész levél, ár: [ÖSSZEG_1]"))
        v = self.kerdez(m, "Fogalmazz levelet: az ablak 250 000 Ft, a számla 11773016-01234567")
        h = self.claude_hivas()
        self.assertEqual((v["szoveg"], v["forras"]), ("Kész levél, ár: 250 000 Ft", "claude"))
        self.assertNotIn("250 000", h["be"])
        self.assertNotIn("11773016", h["be"])
        self.assertEqual(o.kapott, [])
        k = m.tar.sor("SELECT * FROM kimeno")
        self.assertEqual((k["szoveg"], k["kitakart"], k["eredmeny"]), (h["be"], 2, "válasz"))

    def test_claude_hivas_eszkoz_es_kulcs_nelkul(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-tilos"}):
            m = self.mag(claude_parancs=al_claude(self.mappa))
            self.kerdez(m, "Claude, miért kék az ég?")
        h = self.claude_hivas()
        self.assertNotIn("ANTHROPIC_API_KEY", h["env"])
        self.assertEqual(h["arg"][h["arg"].index("--tools") + 1], "")
        self.assertNotIn("--bare", h["arg"])
        self.assertNotIn("kék", " ".join(h["arg"]), "a kérdés a bemeneten megy, nem a parancssorban")
        self.assertNotEqual(h["cwd"], os.getcwd())

    def test_csak_a_gepen_soha_nem_megy_ki(self):
        m = self.mag(claude_parancs=al_claude(self.mappa))
        for s in ("Claude, fogalmazz levelet", "x" * 3000, "miért kék az ég?"):
            self.assertEqual(self.kerdez(m, s, agy="helyi")["allapot"], "hiba")
        self.assertIsNone(self.claude_hivas())

    def test_keret_elfogyott(self):
        o = self.ollama(valasz="helyi levél")
        m = self.mag(ollama_cim=o.cim, claude_parancs=al_claude(self.mappa, "You've hit your session limit · resets 3pm", hiba=True, kod=1))
        v = self.kerdez(m, "fogalmazz egy levelet")
        self.assertEqual(v["forras"], "helyi")
        self.assertIn("keret", v["szoveg"])
        (self.mappa / "claude-hivas.json").unlink()
        self.kerdez(m, "fogalmazz egy másik levelet")
        self.assertIsNone(self.claude_hivas(), "szünetben nem próbálkozik")
        self.ora.t += 31 * 60
        self.kerdez(m, "fogalmazz egy harmadik levelet")
        self.assertIsNotNone(self.claude_hivas())

    def test_nincs_bejelentkezve(self):
        m = self.mag(claude_parancs=al_claude(self.mappa, "Not logged in · Please run /login", hiba=True, kod=1))
        self.assertIn("nincs bejelentkezve", self.kerdez(m, "Claude, szia uram")["szoveg"])

    def test_egyik_sem_erheto_el(self):
        v = self.kerdez(self.mag(), "miért kék az ég?")
        self.assertEqual(v["allapot"], "hiba")
        self.assertIn("egyik agy sem", v["szoveg"])

    def test_hianyzo_modell(self):
        o = self.ollama(kod=404)
        self.assertIn("ollama pull", self.kerdez(self.mag(ollama_cim=o.cim), "szia", agy="helyi")["szoveg"])

    def test_teendoparancs_nem_megy_ki_elozmenykent(self):
        m = self.mag(claude_parancs=al_claude(self.mappa))
        self.kerdez(m, "új teendő: titkos ügy")
        self.kerdez(m, "Claude, első kérdés")
        self.kerdez(m, "Claude, második kérdés")
        be = self.claude_hivas()["be"]
        self.assertNotIn("titkos ügy", be)
        self.assertIn("első kérdés", be)
        self.assertIn("Claude válasza", be)

    def test_nehez(self):
        self.assertTrue(nehez("Írj egy levelet a beszállítónak"))
        self.assertTrue(nehez("foglald össze ezt"))
        self.assertFalse(nehez("mennyi 12 meg 30?"))
