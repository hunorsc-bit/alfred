import json
from datetime import datetime

from alfred import ics, napi
from alfred.ertelmezo import ert, hajt
from alfred.idopont import Elmult, ertelmez, kiemel
from tesztek.segitseg import Alap

MOST = datetime(2026, 12, 24, 14, 0)  # csütörtök


class Idopont(Alap):
    def test_magyar_idopontok(self):
        for s, vart, mi in [
            ("holnap 9-kor hogy hívjam fel az üvegest", "12-25 09:00", "hívjam fel az üvegest"),
            ("ma 5-kor indulás", "12-24 17:00", "indulás"),
            ("pénteken délután fél 4-kor felmérés", "12-25 15:30", "felmérés"),
            ("20 perc múlva tea", "12-24 14:20", "tea"),
            ("másfél óra múlva kávé", "12-24 15:30", "kávé"),
            ("jan. 5-én 8:30-kor fogorvos", "01-05 08:30", "fogorvos"),
            ("jövő kedden 10-kor Rehau", "12-29 10:00", "Rehau"),
            ("csütörtökön 10-kor próba", "12-31 10:00", "próba"),
            ("háromnegyed 5-kor hívás", "12-24 16:45", "hívás"),
            ("hajnali 4-kor indulás", "12-25 04:00", "indulás"),
            ("holnap délben ebéd", "12-25 12:00", "ebéd"),
            ("2027. február 3-án 14:00 átadás", "02-03 14:00", "átadás"),
            ("holnapután este vacsora", "12-26 19:00", "vacsora"),
            ("december 28-án számla", "12-28 09:00", "számla"),
        ]:
            with self.subTest(s):
                h = hajt(s)
                t, reszek, _ = ertelmez(h, MOST)
                self.assertEqual((t.strftime("%m-%d %H:%M"), kiemel(s, h, reszek)), (vart, mi))

    def test_ami_nem_idopont_vagy_elmult(self):
        for s in ("az 5 ablak ára", "vegyél 3 csavart", "március 5-i számla", "a 9 méteres gerenda"):
            self.assertIsNone(ertelmez(hajt(s), MOST), s)
        with self.assertRaises(Elmult):
            ertelmez(hajt("ma 10:00-kor"), MOST)


class Napi(Alap):
    def setUp(self):
        super().setUp()
        self.ora.t = MOST.timestamp()

    def test_parancsok(self):
        for s, e in [("emlékeztess holnap 9-kor: üveges", "emlekezteto.uj"), ("szólj holnap 8-kor, hogy induljak", "emlekezteto.uj"),
                     ("emlékeztetőim", "emlekezteto.lista"), ("töröld az 1. emlékeztetőt", "emlekezteto.torol"), ("mi van ma?", "naptar.mutat"),
                     ("mi lesz pénteken", "naptar.mutat"), ("naptár a héten", "naptar.mutat"), ("írd be a naptárba: pénteken 10-kor felmérés", "naptar.uj"),
                     ("reggeli lap", "lap.reggeli"), ("napzáró", "lap.napzaro"), ("levelek", "level.lista"), ("új leveleim", "level.lista")]:
            self.assertEqual(getattr(ert(s), "eszkoz", None), e, s)
        for s in ("szólj, ha kész vagy", "mi van az üveggel?", "írj egy levelet Péternek", "emlékszel Péterre?", "milyen levelek kellenek a pályázathoz"):
            self.assertIsNone(ert(s), s)

    def test_emlekezteto_szol_egyszer_es_potolja(self):
        m = self.mag()
        self.assertIn("holnap 9:00-kor: Üveges visszahívása", self.kerdez(m, "emlékeztess holnap 9-kor: üveges visszahívása")["szoveg"])
        napi.esedekes(m)
        self.assertNotIn("Emlékeztető:", str(m.tar.sorok("SELECT szoveg FROM uzenet WHERE ki='alfred'")))
        self.ora.t = datetime(2026, 12, 25, 12, 30).timestamp()  # a gép délig aludt
        napi.esedekes(m)
        napi.esedekes(m)
        s = [x["szoveg"] for x in m.tar.sorok("SELECT szoveg FROM uzenet WHERE szoveg LIKE 'Emlékeztető:%'")]
        self.assertEqual(s, ["Emlékeztető: Üveges visszahívása (ennek ma 9:00-kor volt az ideje)"])

    def test_hianyzo_vagy_elmult_idopont_erthetoen(self):
        m = self.mag()
        self.assertIn("Mikor?", self.kerdez(m, "emlékeztess: üveges")["szoveg"])
        self.assertIn("már elmúlt", self.kerdez(m, "emlékeztess ma 10:00-kor: üveges")["szoveg"])
        self.assertEqual(m.tar.sorok("SELECT * FROM emlekezteto"), [])

    def test_emlekezteto_torlese_jovahagyassal(self):
        m = self.mag()
        self.kerdez(m, "emlékeztess holnap 9-kor: üveges")
        v = self.kerdez(m, "töröld az 1. emlékeztetőt")
        self.assertEqual(len(napi.emlekeztetok(m)), 1)
        self.assertTrue(m.engedelyez(v["engedely"])[0])
        self.assertEqual(napi.emlekeztetok(m), [])
        self.assertIn("Törölni hangból nem lehet", self.kerdez(m, "töröld az 1. emlékeztetőt", csatorna="hang")["szoveg"])

    def test_reggeli_lap_es_napzaro_naponta_egyszer(self):
        m = self.mag()
        self.kerdez(m, "új teendő: régi ügy")
        self.ora.t = datetime(2027, 1, 4, 8, 1).timestamp()
        napi.esedekes(m)
        napi.esedekes(m)
        self.assertEqual(len(m.tar.sorok("SELECT 1 FROM uzenet WHERE szoveg LIKE 'Mai napod:%'")), 1)
        self.kerdez(m, "új teendő: friss ügy")
        self.kerdez(m, "kész a 2")
        self.ora.t = datetime(2027, 1, 4, 17, 0).timestamp()
        napi.esedekes(m)
        z = m.tar.sorok("SELECT szoveg FROM uzenet WHERE szoveg LIKE 'Ma elkészült:%'")
        self.assertEqual(z[0]["szoveg"], "Ma elkészült:\nfriss ügy\n\nEgy hete áll:\n1. régi ügy\n\nHolnapra marad:\n1. régi ügy")

    def test_naptar_nelkul_megmondja(self):
        m = self.mag()
        self.assertIn("nincs bekötve", self.kerdez(m, "mi van ma")["szoveg"])
        self.assertIn("nincs bekötve", self.kerdez(m, "írd be a naptárba: pénteken 10-kor felmérés")["szoveg"])
        self.assertEqual(m.kapu.varok(), [])


class Ics(Alap):
    ZONA = ("BEGIN:VTIMEZONE\nTZID:Sajat\nBEGIN:DAYLIGHT\nRRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU\nDTSTART:19810329T020000\nTZOFFSETTO:+0200\nEND:DAYLIGHT\n"
            "BEGIN:STANDARD\nRRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU\nDTSTART:19961027T030000\nTZOFFSETTO:+0100\nEND:STANDARD\nEND:VTIMEZONE\n")

    @staticmethod
    def utc(e):
        from datetime import timezone
        return datetime.fromtimestamp(e["kezd"], timezone.utc).strftime("%m-%d %H:%M")

    def test_ismetlodes_kivetel_athelyezes_es_nyari_ido(self):
        t = ("BEGIN:VCALENDAR\n" + self.ZONA + "BEGIN:VEVENT\nUID:a\nDTSTART;TZID=Sajat:20270323T090000\nDTEND;TZID=Sajat:20270323T093000\n"
             "RRULE:FREQ=WEEKLY;BYDAY=TU,TH;COUNT=5\nEXDATE;TZID=Sajat:20270325T090000\nSUMMARY:Heti\\, közös\nBEGIN:VALARM\nSUMMARY:nem ez\nEND:VALARM\nEND:VEVENT\n"
             "BEGIN:VEVENT\nUID:a\nRECURRENCE-ID;TZID=Sajat:20270401T090000\nDTSTART;TZID=Sajat:20270401T140000\nDURATION:PT1H\nSUMMARY:Áttéve\nEND:VEVENT\nEND:VCALENDAR\n")
        e = ics.esemenyek(t, datetime(2027, 3, 1).timestamp(), datetime(2027, 5, 1).timestamp())
        # márc. 28-án áttér az óra: a 9 óra UTC-ben 8-ról 7-re változik
        self.assertEqual([(self.utc(x), x["cim"]) for x in e], [("03-23 08:00", "Heti, közös"), ("03-30 07:00", "Heti, közös"),
                                                               ("04-01 12:00", "Áttéve"), ("04-06 07:00", "Heti, közös")])

    def test_havi_utolso_munkanap(self):
        r = ics.szabaly("FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-1;COUNT=3")
        self.assertEqual([x.day for x in ics.ismetlodesek(datetime(2026, 1, 1, 8), r, datetime(2030, 1, 1))], [30, 27, 31])

    def test_sajat_esemeny_visszaolvashato_es_tordelt(self):
        k = ics.keszit("u", "Üveges; visszahívása, " * 6, 1_798_185_600, 1_798_187_400, 1_798_100_000, 15, "Hatvan")
        self.assertLessEqual(max(len(s.encode()) for s in k.split("\r\n")), 75)
        e = ics.esemenyek(k, 1_798_185_600, 1_798_190_000)[0]
        self.assertEqual((e["cim"], e["hely"], e["kezd"]), (("Üveges; visszahívása, " * 6).strip(), "Hatvan", 1_798_185_600))
        json.dumps(e)
