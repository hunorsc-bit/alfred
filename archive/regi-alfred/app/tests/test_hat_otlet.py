"""„6 ötlet” (Claude-videó): Reggeli beszámoló+, körlevél (piszkozat, egyenkénti jóváhagyás), weboldal adatokból."""
import os
import tempfile
import unittest

from alfred import mailmerge, sitegen
from alfred.morning_plus import people_line, weather_line
from alfred.office import write_xlsx
from alfred.roster import owner_of
from alfred.router_w50 import w50_rules
from alfred.text import fold
from tests.helpers import make

TILE = {"configured": True, "ok": True, "place": "Debrecen", "now": {"temp": 3.4, "text": "borult"},
        "days": [{"dow": "Ma", "min": -1.2, "max": 5.6, "text": "eső", "rain_p": 70}],
        "alerts": [{"text": "ónos eső"}], "outfit": ["kabát", "esernyő"], "age_min": 30}


class MorningPlus(unittest.TestCase):
    def test_weather(self):
        s = weather_line(TILE)
        self.assertIn("Debrecen: most 3°, borult; ma -1…6°, eső, eső 70%", s)
        self.assertIn("ónos eső (nem hivatalos)", s)
        self.assertIn("Öltözet: kabát, esernyő", s)
        self.assertNotIn("tárolt adat", s)
        self.assertIn("órája frissült", weather_line(dict(TILE, age_min=300)))

    def test_weather_empty(self):
        self.assertEqual(weather_line({"configured": False}), "")
        self.assertEqual(weather_line({"configured": True, "ok": False}), "")
        self.assertEqual(weather_line({}), "")

    def test_people(self):
        s = people_line([{"name": "Béla", "since": 40}, {"name": "Kata", "never": True}],
                        [{"name": "Anna", "in_days": 0, "age": 30}, {"name": "Zoli", "in_days": 1}, {"name": "Éva", "in_days": 5}])
        self.assertIn("🎂 Anna születésnapja MA (30 éves)", s)
        self.assertIn("Zoli születésnapja holnap", s)
        self.assertIn("Éva születésnapja 5 nap múlva", s)
        self.assertIn("📞 Béla – 40 napja beszéltetek", s)
        self.assertIn("Kata – még nem beszéltetek", s)
        self.assertEqual(people_line([], []), "")

    def test_digest_has_blocks(self):
        a, *_ = make()
        tb = a.toolbox
        tb.storm.tile = lambda: TILE
        tb.fury.due = lambda: [{"name": "Béla", "since": 40}]
        tb.fury.birthdays = lambda days=7: [{"name": "Anna", "in_days": 0}]
        txt = tb.digest.build()["text"] if isinstance(tb.digest.build(), dict) else tb.digest.build()
        self.assertIn("Időjárás", txt)
        self.assertIn("Debrecen", txt)
        self.assertIn("Emberek", txt)
        self.assertIn("Anna", txt)


class MailMerge(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.x = os.path.join(self.d, "lista.xlsx")
        write_xlsx(self.x, [("Lap", [["Név", "Cég", "E-mail"],
                                     ["Kovács Anna", "Alfa Kft", "anna@pelda.hu"],
                                     ["Nagy Béla", "", "bela@pelda.hu"],          # üres mező
                                     ["Rossz", "Béta", "nem-email"],             # érvénytelen
                                     ["Anna 2", "Gamma", "ANNA@pelda.hu"],       # ismétlődő
                                     ["Tóth Éva", "Delta Bt", "eva@pelda.hu"]])])

    def test_prepare_xlsx(self):
        r = mailmerge.prepare(self.x, "Ajánlat – {cég}", "Kedves {Nev}!\n\nÜdv: {Cég}")
        self.assertEqual([m["to"] for m in r["letters"]], ["anna@pelda.hu", "eva@pelda.hu"])
        self.assertEqual(r["letters"][0]["subject"], "Ajánlat – Alfa Kft")
        self.assertIn("Kedves Kovács Anna!", r["letters"][0]["body"])
        self.assertEqual(len(r["skipped"]), 3)
        self.assertEqual(r["column"], "E-mail")

    def test_csv_semicolon_cp1250(self):
        p = os.path.join(self.d, "l.csv")
        with open(p, "wb") as f:
            f.write("Név;Email\nŐri Ödön;odon@pelda.hu\n".encode("cp1250"))
        r = mailmerge.prepare(p, "Szia {Név}", "Szia {Név}!")
        self.assertEqual(r["letters"][0]["subject"], "Szia Őri Ödön")

    def test_unknown_field(self):
        with self.assertRaises(mailmerge.MergeError):
            mailmerge.prepare(self.x, "Szia", "{Beosztás}")

    def test_limit(self):
        p = os.path.join(self.d, "sok.csv")
        with open(p, "w", encoding="utf-8") as f:
            f.write("email\n" + "".join(f"x{i}@pelda.hu\n" for i in range(60)))
        r = mailmerge.prepare(p, "T", "Sz")
        self.assertEqual(len(r["letters"]), mailmerge.MAX_ROWS)
        self.assertTrue(any("kimaradt" in s for s in r["skipped"]))

    def test_bad_inputs(self):
        for path in (os.path.join(self.d, "nincs.xlsx"), __file__):
            with self.assertRaises(mailmerge.MergeError):
                mailmerge.prepare(path, "T", "Sz")
        with self.assertRaises(mailmerge.MergeError):
            mailmerge.prepare(self.x, "", "Sz")

    def test_route(self):
        t = f"körlevél: {self.x}; tárgy: Ajánlat {{Cég}}; szöveg: Kedves {{Név}}!"
        x = w50_rules(t, fold(t)); name, args = x.name, x.args
        self.assertEqual(name, "mailmerge.prepare")
        self.assertEqual(args["path"], self.x)
        self.assertEqual(args["subject"], "Ajánlat {Cég}")
        self.assertEqual(owner_of("mailmerge.prepare"), "pepper")

    def test_handle_queues_without_sending(self):
        a, *_ = make()
        sent = []
        a.toolbox.tools["mail.send"].fn = lambda **k: sent.append(k) or {"text": "ok"}
        r = a.handle(f"körlevél: {self.x}; tárgy: Ajánlat {{Cég}}; szöveg: Kedves {{Név}}!")
        self.assertIn("2 piszkozat", r.text)
        self.assertIn("Még semmi nem ment el", r.text)
        self.assertEqual(len(a.outbox_letters), 2)
        self.assertEqual(sent, [])


class Site(unittest.TestCase):
    SPEC = ("Kiss Pékség; cím: Debrecen, Fő u. 1.; telefon: +36 30 123 4567; nyitvatartás: H–P 6–18; "
            "kínálat: kenyér, <script>x</script>; web: kisspekseg.hu; facebook: http://fb.com/x; szín: barna")

    def test_parse(self):
        d = sitegen.parse(self.SPEC)
        self.assertEqual(d["name"], "Kiss Pékség")
        self.assertEqual(d["phone"], "+36 30 123 4567")
        self.assertEqual(d["hours"], "H–P 6–18")
        self.assertEqual(sitegen.parse("név: Alfa; leírás: x")["name"], "Alfa")
        with self.assertRaises(sitegen.SiteError):
            sitegen.parse("  ")

    def test_render_safe(self):
        h = sitegen.render(sitegen.parse(self.SPEC))
        self.assertNotIn("<script>", h)
        self.assertIn("&lt;script&gt;", h)
        self.assertIn('href="https://kisspekseg.hu"', h)
        self.assertNotIn("http://fb.com", h)                 # csak https
        self.assertIn('href="tel:+36301234567"', h)
        self.assertIn("#7c4a2d", h)
        self.assertNotIn("<link", h)
        self.assertNotIn("src=", h)
        with self.assertRaises(sitegen.SiteError):
            sitegen.render({"name": "Üres"})

    def test_https_helper(self):
        self.assertEqual(sitegen._https("javascript:alert(1)"), "")
        self.assertEqual(sitegen._https("x.hu/a?b=1"), "https://x.hu/a?b=1")

    def test_route_and_file(self):
        t = "weboldal: " + self.SPEC
        x = w50_rules(t, fold(t)); name, args = x.name, x.args
        self.assertEqual(name, "site.make")
        self.assertEqual(owner_of("site.make"), "steve")
        t2 = "nyisd meg a weboldalt: https://x.hu"
        self.assertNotEqual(getattr(w50_rules(t2, fold(t2)), "name", None), "site.make")
        a, *_ = make()
        r = a.toolbox.tools["site.make"].fn(spec=self.SPEC)
        self.assertTrue(r["file"].endswith("Kiss Pékség.html"))
        self.assertTrue(r["file"].startswith(a.toolbox.office_out.root))
        with open(r["file"], encoding="utf-8") as f:
            self.assertIn("<h1>Kiss Pékség</h1>", f.read())
