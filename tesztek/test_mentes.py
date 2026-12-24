import json
import zipfile

from alfred import mentes
from alfred.beallitas import Beallitas
from alfred.mag import Mag
from tesztek.segitseg import Alap


class Mentes(Alap):
    def test_oda_vissza(self):
        m = self.mag()
        self.kerdez(m, "új teendő: fontos")
        ut = mentes.keszit(m.tar, self.mappa)
        self.kerdez(m, "új teendő: mentés után jött")
        m.tar.bezar()
        self.assertEqual(mentes.visszatolt(ut, self.mappa)["teendo"], 1)
        uj = Mag(self.mappa, Beallitas(), self.ora)
        self.addCleanup(uj.tar.bezar)
        self.assertEqual([s["szoveg"] for s in uj.tar.sorok("SELECT szoveg FROM teendo")], ["fontos"])
        self.assertTrue(uj.tar.naplo_ep())
        self.assertEqual(len(list(self.mappa.glob("elozo-*/alfred.db"))), 1, "a korábbi adat is megmaradt")

    def test_serult_mentes_nem_toltheto(self):
        m = self.mag()
        ut = mentes.keszit(m.tar, self.mappa)
        rossz = self.mappa / "rossz.zip"
        with zipfile.ZipFile(ut) as be, zipfile.ZipFile(rossz, "w") as ki:
            for n in be.namelist():
                ki.writestr(n, be.read(n)[:-10] if n == "alfred.db" else be.read(n))
        for zipf in (rossz, self.mappa / "nincs.zip"):
            with self.assertRaises(mentes.MentesHiba):
                mentes.visszatolt(zipf, self.mappa)
        self.assertTrue(m.tar.ep())
        (self.mappa / "szemet.zip").write_bytes(b"nem zip")
        with self.assertRaises(mentes.MentesHiba):
            mentes.ellenoriz(self.mappa / "szemet.zip")

    def test_kilepo_fajlnev_tiltott(self):
        ut = self.mappa / "gonosz.zip"
        with zipfile.ZipFile(ut, "w") as z:
            z.writestr("../ki.txt", "x")
            z.writestr("lista.json", json.dumps({"fajlok": {"../ki.txt": "x"}}))
        with self.assertRaises(mentes.MentesHiba):
            mentes.ellenoriz(ut)

    def test_napi_mentes_es_ritkitas(self):
        m = self.mag(mentes_darab=3)
        for _ in range(5):
            m.karbantart()
            m.karbantart()
            self.ora.t += 86400
        self.assertEqual(len(mentes.mentesek(self.mappa)), 3)

    def test_serult_beallitas_nem_akadaly(self):
        (self.mappa / "beallitas.json").write_text("{hibás", encoding="utf-8")
        self.assertEqual(Beallitas.betolt(self.mappa), Beallitas())
        (self.mappa / "beallitas.json").write_text('{"port": "x", "claude_be": 1, "nev": "Teszt", "ismeretlen": 2}', encoding="utf-8")
        b = Beallitas.betolt(self.mappa)
        self.assertEqual((b.port, b.claude_be, b.nev), (8790, True, "Teszt"))
