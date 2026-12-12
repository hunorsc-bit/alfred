"""7.0-B3: Fury – kapcsolatok (helyben, jóváhagyással; tartozás pénzügyi adat; import nincs)."""
import os
import tempfile
import unittest
from datetime import date, datetime, timedelta

from alfred import bootcheck, roster
from alfred.fury import FURY_TOOLS, Fury, FuryError, birthday_text, next_birthday, parse_amount, parse_birthday, stems
from alfred.permissions import default_level, is_financial, min_level
from alfred.store import Store
from tests.helpers import Clock, make

NOW = datetime(2026, 12, 10, 18, 0)


class FuryCore(unittest.TestCase):
    def setUp(self):
        self.clock = Clock(NOW)
        self.st = Store(":memory:", self.clock)
        self.f = Fury(self.st, self.clock)

    def test_birthday_parsing(self):
        self.assertEqual(parse_birthday("május 3"), "--05-03")
        self.assertEqual(parse_birthday("máj. 3."), "--05-03")
        self.assertEqual(parse_birthday("1990-05-03"), "1990-05-03")
        self.assertEqual(parse_birthday("1990. május 3-án"), "1990-05-03")
        self.assertEqual(parse_birthday("12-24"), "--12-24")
        self.assertEqual(parse_birthday("február 29"), "--02-29")
        for bad in ("február 30", "holnap", "13-01", "1850-01-01"):
            with self.assertRaises(FuryError, msg=bad):
                parse_birthday(bad)
        self.assertEqual(birthday_text("--05-03"), "május 3.")
        self.assertEqual(next_birthday("--02-29", date(2027, 1, 1)), date(2027, 2, 28))

    def test_name_stems(self):
        self.assertIn("kati", stems("Katival"))
        self.assertIn("peter", stems("Péterrel"))
        self.assertIn("anna", stems("Annának"))
        self.assertIn("kati", stems("Katiról"))
        self.assertIn("peter", stems("Pétert"))

    def test_find_with_suffixes_and_ambiguity(self):
        self.f.add("Kati", "barát")
        self.f.add("Nagy Péter")
        self.assertEqual(self.f.find_one("Katival")["name"], "Kati")
        self.assertEqual(self.f.find_one("Nagy Pétert")["name"], "Nagy Péter")
        self.f.add("Katalin")
        self.assertEqual(self.f.find_one("Kati")["name"], "Kati")             # pontos egyezés nyer
        with self.assertRaises(FuryError):
            self.f.find_one("Kat")
        with self.assertRaises(FuryError):
            self.f.find_one("Zoli")

    def test_due_and_birthdays(self):
        self.clock.t = datetime(2026, 11, 1, 9)
        self.f.add("Kati", every="havonta")
        self.f.add("Zoli", every="hetente", birthday="december 12")
        self.f.add("Anna", birthday="1990-12-24")
        self.clock.t = NOW
        self.f.log("Zoli", "contacted")
        d = self.f.due()
        self.assertEqual([x["name"] for x in d], ["Kati"])
        self.assertTrue(d[0]["never"])
        self.clock.t = NOW + timedelta(days=8)
        self.assertEqual({x["name"] for x in self.f.due()}, {"Kati", "Zoli"})
        self.clock.t = NOW
        b = self.f.birthdays(14)
        self.assertEqual([(x["name"], x["in_days"], x["age"]) for x in b], [("Zoli", 2, None), ("Anna", 14, 36)])

    def test_debts_and_settle(self):
        self.f.add("Kati")
        self.f.log("Kati", "debt", "mozi", 5000, "owe_me")
        self.f.log("Kati", "debt", "", 1200, "i_owe")
        d = self.f.debts()
        self.assertEqual((d["owe_me"], d["i_owe"]), (5000, 1200))
        self.assertEqual(self.f.settle("Kati"), 2)
        self.assertEqual(self.f.debts()["rows"], [])
        self.assertEqual(parse_amount("3 000 Ft-tal"), 3000)
        with self.assertRaises(FuryError):
            parse_amount("-5")

    def test_merge(self):
        self.f.add("Kati", every="havonta")
        self.f.add("Katalin", "kolléga", birthday="május 3")
        self.f.log("Katalin", "note", "új munkahely")
        r = self.f.merge("Kati", "Katalin")
        self.assertEqual(r, {"keep": "Kati", "drop": "Katalin"})
        k = self.f.find_one("Kati")
        self.assertEqual((k["relation"], k["birthday"], k["every_days"]), ("kolléga", "--05-03", 30))
        self.assertEqual(len(self.f.entries(k["id"])), 1)
        self.assertEqual(len(self.f.contacts()), 1)

    def test_texts_encrypted_with_box(self):
        class Box:
            def enabled(self):
                return True

            def encrypt(self, t, f):
                return "enc:v1:" + t[::-1]

            def decrypt(self, t, f):
                return t[7:][::-1]
        self.st.box = Box()
        self.f.add("Kati")
        self.f.log("Kati", "note", "titkos megjegyzés")
        self.assertNotIn("titkos", self.st.db.execute("SELECT text FROM fury_log").fetchone()[0])
        self.assertEqual(self.f.entries()[0]["text"], "titkos megjegyzés")
        self.assertEqual([c["name"] for c in self.f.search("titkos")], ["Kati"])

    def test_separate_from_zeus(self):
        names = {r[0] for r in self.st.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertTrue({"fury_contacts", "fury_log"} <= names)
        self.f.add("Kati")
        if "clients" in names:
            self.assertEqual(self.st.db.execute("SELECT COUNT(*) FROM clients").fetchone()[0], 0)


class Migration11(unittest.TestCase):
    def test_v10_to_v11(self):
        d = tempfile.mkdtemp()
        st = Store(os.path.join(d, "alfred.db"))
        bootcheck.migrate(st, os.path.join(d, "bk"))
        st.db.execute("DROP TABLE IF EXISTS fury_contacts")
        st.db.execute("PRAGMA user_version=10")
        st.db.commit()
        bootcheck.migrate(st, os.path.join(d, "bk"))
        self.assertEqual(st.db.execute("PRAGMA user_version").fetchone()[0], bootcheck.SCHEMA_VERSION)
        self.assertTrue(st.db.execute("SELECT 1 FROM sqlite_master WHERE name='fury_contacts'").fetchone())


class FuryWiring(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, self.clock = make()
        self.tb = self.a.toolbox

    def test_agent_tools_and_levels(self):
        ag = roster.BY_ID["fury"]
        self.assertEqual((ag.active, ag.tools), (True, FURY_TOOLS))
        self.assertEqual(len(ag.tools), 15)
        self.assertEqual(roster.validate_roster(tool_names=set(self.tb.tools)), [])
        for t in FURY_TOOLS:
            self.assertEqual(roster.owner_of(t), "fury")
        for t in ("contact.add", "birthday.set", "debt.note", "debt.settle", "contact.merge"):
            self.assertTrue(self.tb.tools[t].confirm, t)                        # jóváhagyás nélkül nem ment
        for t in ("debt.note", "debt.settle"):
            self.assertTrue(is_financial(self.tb.tools[t]))
            self.assertEqual((default_level(self.tb.tools[t]), min_level(self.tb.tools[t])), (3, 3))
        for t in ("contact.find", "contact.timeline", "contact.due", "birthday.upcoming", "gift.list", "debt.list", "debt.note"):
            self.assertTrue(self.tb.tools[t].sensitive, t)                      # külső AI-hoz nem mehet
        self.assertNotIn("contact.import", self.tb.tools)                       # D: import nincs

    def test_chat_flow_with_approval(self):
        h = self.a.handle
        r = h("új kapcsolat: Kati (barát)")
        self.assertIn("Jóváhagyás kell", r.text)
        self.assertEqual(self.tb.fury.contacts(), [])                           # jóváhagyás előtt nincs mentés
        self.assertIn("Felvéve: Kati (barát)", h("igen").text)
        r = h("Kati születésnapja május 3")
        self.assertIn("Jóváhagyás kell", r.text)
        self.assertIn("május 3.", h("igen").text)
        self.assertIn("Rögzítve", h("beszéltem Katival").text)
        self.assertIn("Feljegyezve", h("jegyzet Katiról: új munkahelye van").text)
        self.assertIn("új munkahelye van", h("mit tudok Katiról?").text)
        self.assertIn("Jóváhagyás kell", h("Kati tartozik 5000 Ft-tal").text)
        self.assertIn("5 000 Ft", h("igen").text)
        self.assertIn("neked tartoznak 5 000 Ft", h("tartozások").text)
        self.assertEqual(self.llm.calls if hasattr(self.llm, "calls") else [], [])

    def test_bad_request_asks_no_approval(self):
        r = self.a.handle("Kati tartozik 5000 Ft-tal")                          # nincs ilyen kapcsolat
        self.assertNotIn("Jóváhagyás kell", r.text)
        self.assertIn("nincs ilyen kapcsolat", r.text)
        self.assertNotIn("Jóváhagyás kell", self.a.handle("Kati születésnapja február 30").text)

    def test_personal_data_blocks_external_ai(self):
        self.tb.fury.add("Kati")
        self.a.handle("kapcsolataim")
        self.assertTrue(self.a.personal)

    def test_tile(self):
        from types import SimpleNamespace
        from alfred import tiles
        self.assertIn("kihivni", [t.id for t in tiles.default_tiles()])   # UI-80 F5 (terv 6.6): alapból ki, a szerkesztőben bekapcsolható
        ctx = SimpleNamespace(alfred=self.a)
        self.assertEqual(tiles._kihivni(ctx)["contacts"], 0)
        self.tb.fury.add("Kati", every="hetente", birthday="november 29")      # a teszt órája: 2026-11-20
        self.clock.t += timedelta(days=8)
        d = tiles._kihivni(ctx)
        self.assertEqual((d["n_due"], d["due"][0]["name"], d["birthdays"][0]["in_days"]), (1, "Kati", 1))


if __name__ == "__main__":
    unittest.main()


class FuryTeamTile(unittest.TestCase):
    def test_team_summary_with_contacts(self):
        """Regresszió: a Fury-csempe sora nem írhatja felül a csempe szótárát (/api/team 500 volt kapcsolattal)."""
        a, _, _, _ = make(clock=Clock(NOW))
        a.toolbox.fury.add("Kati", birthday="december 12")
        tm = roster.Team(a)
        t = next(x for x in tm.tiles() if x["id"] == "fury")
        self.assertEqual(t["state"], "ok")
        self.assertIn("1 kapcsolat", t["line"])
        self.assertIn("1 születésnap 14 napon belül", t["line"])
        self.assertIsInstance(tm.summary(), dict)
