import json
import time

from alfred import merok
from alfred.merok import GORBE_DARAB
from tesztek.segitseg import Alap


class Hud(Alap):
    def test_csak_mert_es_megszamolt_adat(self):
        m = self.mag()
        for s in ("új teendő: ablak", "új teendő: ajtó", "kész az 1"):
            m.fogad(s)
        self.assertEqual(self.kerdez(m, "Mennyi egy raklap tégla?")["allapot"], "hiba")  # egyik agy sem él, nem számít válasznak
        d = m.hud()
        self.assertEqual(d["teendok"], {"nyitott": 1, "ma_kesz": 1})
        self.assertEqual((d["kozpont"]["gmail"], d["kozpont"]["olvasatlan"], d["kozpont"]["reggeli"]), (False, 0, "08:00"))
        self.assertEqual(d["agyak"]["szabaly"]["db"], 3)
        self.assertEqual(d["kimeno"], {"db": 0, "kitakart": 0})
        self.assertEqual(sum(d["aktivitas"]), len(m.tar.sorok("SELECT id FROM naplo")))
        json.dumps(d)

    def test_a_tegnapi_nem_szamit_mainak(self):
        m = self.mag()
        t = time.localtime(self.ora.t)
        self.ora.t = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, 23, 50, 0, 0, 0, -1))
        m.fogad("új teendő: esti")
        self.assertEqual(m.hud()["aktivitas"][47], 1)
        self.ora.t += 20 * 60
        d = m.hud()
        self.assertEqual((sum(d["aktivitas"]), d["agyak"]["szabaly"]["db"]), (0, 0))
        self.assertEqual(d["teendok"], {"nyitott": 1, "ma_kesz": 0})

    def test_a_gep_merese_valos_tartomanyban_van(self):
        m = self.mag()
        for _ in range(GORBE_DARAB + 5):
            m.merok.minta()
        time.sleep(1.1)
        g = m.hud()["gep"]
        for v in (g["cpu"], g["memoria"]["szazalek"], g["tarhely"]["szazalek"]):
            self.assertTrue(0 <= v <= 100, g)
        self.assertGreater(g["memoria"]["ossz"], .5)
        self.assertEqual(len(g["gorbe"]["memoria"]), GORBE_DARAB)
        self.assertTrue(g["akku"] is None or 0 <= g["akku"]["szazalek"] <= 100)

    def test_ami_nem_merheto_az_nem_nulla(self):
        eredeti = merok._cpu_idok
        merok._cpu_idok = lambda: None
        self.addCleanup(setattr, merok, "_cpu_idok", eredeti)
        self.assertIsNone(self.mag().hud()["gep"]["cpu"])
