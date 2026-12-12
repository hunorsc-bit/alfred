"""7.0-A6 + B1: Hercules – szokások, napló, hangulat; migráció 10; útválasztás; csempék."""
import os
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta

from alfred import bootcheck, roster
from alfred.lifestyle import HERCULES_TOOLS, LifeError, Lifestyle
from alfred.router import fold
from alfred.router_w70 import lifestyle_rules
from alfred.store import Store
from tests.helpers import Clock, make


class LifestyleStore(unittest.TestCase):
    def setUp(self):
        self.clock = Clock(datetime(2026, 12, 10, 20, 0))      # szerda
        self.st = Store(":memory:", self.clock)
        self.lf = Lifestyle(self.st, self.clock)

    def day(self, d):
        self.clock.t = datetime(2026, 12, d, 20, 0)

    def test_daily_streak_and_today_still_open(self):
        self.lf.add_habit("Séta")
        for d in (7, 8, 9):
            self.day(d)
            self.lf.check("séta")
        self.day(10)
        h = self.lf.habits()[0]
        self.assertEqual((h["streak"], h["done_today"]), (3, False))   # a ma még pótolható – nem törik
        self.lf.check("séta")
        self.assertEqual(self.lf.habits()[0]["streak"], 4)
        self.day(12)
        self.assertEqual(self.lf.habits()[0]["streak"], 0)              # kimaradt egy nap

    def test_weekly_goal_streak(self):
        self.lf.add_habit("Futás", 2)
        for d in (1, 3, 7, 8):                                         # dec. 1–7: 2× (hétfő 11.30 hét), dec. 7 hétfő
            self.clock.t = datetime(2026, 12, d, 9)
            self.lf.check("futás")
        self.clock.t = datetime(2026, 12, 10, 9)
        h = self.lf.habits()[0]
        self.assertEqual((h["week"], h["unit"]), (2, "hét"))
        self.assertEqual(h["streak"], 2)                               # e hét teljesítve + az előző

    def test_check_is_idempotent_and_undo(self):
        self.lf.add_habit("séta")
        self.assertTrue(self.lf.check("séta")["changed"])
        self.assertFalse(self.lf.check("séta")["changed"])
        self.assertTrue(self.lf.check("séta", undo=True)["changed"])
        self.assertFalse(self.lf.habits()[0]["done_today"])
        r = self.lf.check("séta", "tegnap")
        self.assertEqual(r["day"], "2026-12-09")
        with self.assertRaises(LifeError):
            self.lf.check("séta", "2027-01-01")                        # jövőbe nem

    def test_find_handles_article_and_accusative(self):
        self.lf.add_habit("séta")
        self.lf.add_habit("olvasás")
        self.assertEqual(self.lf.find("a sétát")["name"], "séta")
        self.assertEqual(self.lf.find("olvasást")["name"], "olvasás")
        with self.assertRaises(LifeError):
            self.lf.find("úszás")

    def test_add_validation_and_archive_restore(self):
        with self.assertRaises(LifeError):
            self.lf.add_habit("x", 9)
        with self.assertRaises(LifeError):
            self.lf.add_habit("   ")
        self.lf.add_habit("séta")
        with self.assertRaises(LifeError):
            self.lf.add_habit("Séta")
        self.lf.check("séta")
        self.lf.archive("séta")
        self.assertEqual(self.lf.habits(), [])
        self.lf.add_habit("séta", 3)                                   # visszahozás – a pipa megmarad
        h = self.lf.habits()[0]
        self.assertEqual((h["per_week"], h["done_today"]), (3, True))

    def test_journal_search_and_on_this_day(self):
        self.clock.t = datetime(2025, 12, 10, 21)
        self.lf.journal_add("Tavaly a Balatonnál voltunk.")
        self.clock.t = datetime(2026, 12, 10, 21)
        self.lf.journal_add("Ma  sokat   sétáltam.")
        self.lf.journal_add("Fáradt voltam", "tegnap")
        self.assertEqual(self.lf.journal_day()[0]["text"], "Ma sokat sétáltam.")
        self.assertEqual([r["day"] for r in self.lf.journal_search("balaton")], ["2025-12-10"])
        self.assertEqual(len(self.lf.journal_search("setaltam")), 1)  # ékezet nélkül is
        self.assertEqual([r["day"] for r in self.lf.on_this_day()], ["2025-12-10"])
        with self.assertRaises(LifeError):
            self.lf.journal_add("")
        with self.assertRaises(LifeError):
            self.lf.journal_add("x" * 2001)

    def test_journal_is_encrypted_when_box_enabled(self):
        class Box:
            def enabled(self):
                return True

            def encrypt(self, t, f):
                return "enc:v1:" + f + ":" + t[::-1]

            def decrypt(self, t, f):
                assert t.startswith("enc:v1:" + f + ":")
                return t.split(":", 3)[3][::-1]
        self.st.box = Box()
        self.lf.journal_add("titkos gondolat")
        self.lf.mood_log(2, "rossz alvás")
        raw = self.st.db.execute("SELECT text FROM journal").fetchone()[0]
        self.assertNotIn("titkos", raw)
        self.assertNotIn("alvás", self.st.db.execute("SELECT note FROM mood_log").fetchone()[0])
        self.assertEqual(self.lf.journal_search("titkos")[0]["text"], "titkos gondolat")

    def test_mood(self):
        for bad in (0, 6, "x"):
            with self.assertRaises(LifeError):
                self.lf.mood_log(bad)
        self.lf.mood_log(4)
        self.lf.mood_log(2)
        self.assertEqual(self.lf.mood_today(), 2)
        ds = self.lf.mood_days(7)
        self.assertEqual((len(ds), ds[-1]["avg"], ds[0]["avg"]), (7, 3.0, None))


class Migration10(unittest.TestCase):
    def test_v9_database_gets_lifestyle_tables(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "alfred.db")
        st = Store(p)
        bootcheck.migrate(st, os.path.join(d, "bk"))
        st.db.execute("DROP TABLE IF EXISTS habits")
        st.db.execute("PRAGMA user_version=9")
        st.db.commit()
        bootcheck.migrate(st, os.path.join(d, "bk"))
        self.assertEqual(st.db.execute("PRAGMA user_version").fetchone()[0], bootcheck.SCHEMA_VERSION)
        names = {r[0] for r in st.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertTrue({"habits", "habit_checks", "journal", "mood_log"} <= names)
        self.assertTrue(any(b.startswith("alfred-migracio-v9-") for b in os.listdir(os.path.join(d, "bk"))))
        st.db.close()
        self.assertEqual(sqlite3.connect(p).execute("PRAGMA integrity_check").fetchone()[0], "ok")


class HerculesWiring(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, self.clock = make()

    def test_hercules_awake_with_tools(self):
        h = roster.BY_ID["hercules"]
        self.assertTrue(h.active)
        self.assertEqual(h.tools, HERCULES_TOOLS)
        self.assertLessEqual(len(h.tools), 15)
        self.assertFalse(roster.BY_ID["thor"].active)
        self.assertEqual(roster.validate_roster(tool_names=set(self.a.toolbox.tools)), [])
        for t in HERCULES_TOOLS:
            self.assertEqual(roster.owner_of(t), "hercules")
        for t in ("habit.list", "journal.search", "journal.recent", "journal.onthisday", "mood.week", "checkin.evening"):
            self.assertTrue(self.a.toolbox.tools[t].sensitive, t)      # külső modellnek nem mehet
        self.assertTrue(all(self.a.toolbox.tools[t].risk in ("read", "write") for t in HERCULES_TOOLS))

    def test_end_to_end_chat(self):
        h = self.a.handle
        self.assertIn("Új szokás", h("új szokás: séta").text)
        self.assertIn("Pipa: séta", h("kipipálom a sétát").text)
        self.assertIn("Naplóba írva", h("napló: jó nap volt, sokat sétáltam").text)
        self.assertIn("4/5", h("hangulat: 4").text)
        t = h("esti áttekintés").text
        self.assertIn("1 kész (séta)", t)
        self.assertIn("ma 1 bejegyzés", t)
        self.assertIn("sokat sétáltam", h("keress a naplómban: sétáltam").text)
        self.assertIn("✓ séta", h("szokásaim").text)
        self.assertEqual(self.llm.calls if hasattr(self.llm, "calls") else [], [])

    def test_routes_and_sentinel_keeps_its_log(self):
        cases = {"új szokás: futás heti 3": ("habit.add", {"name": "futás", "per_week": 3}),
                 "tegnap megvolt: futás": ("habit.check", {"name": "futás", "day": "tegnap"}),
                 "tegnapi napló: fáradt voltam": ("journal.add", {"text": "fáradt voltam", "day": "tegnap"}),
                 "hangulatom: 2 – fáradt": ("mood.log", {"score": 2, "note": "fáradt"}),
                 "ma 4-es a hangulatom": ("mood.log", {"score": 4}),
                 "mi volt ezen a napon?": ("journal.onthisday", {}),
                 "milyen volt a napom?": ("checkin.evening", {})}
        for t, (name, args) in cases.items():
            r = self.a.router.route(t)
            self.assertEqual((r.name, r.args), (name, args), t)
        self.assertIsNone(lifestyle_rules("keress a naplóban: mail.send", fold("keress a naplóban: mail.send")))
        self.assertNotEqual(self.a.router.route("napló").name, "journal.add")

    def test_evening_never_scheduled_by_itself(self):
        self.assertFalse(any("checkin" in str(r) for r in self.st.db.execute("SELECT tool FROM forge_jobs").fetchall()))


class LifeTiles(unittest.TestCase):
    def setUp(self):
        from alfred.settings import Settings
        from alfred.web import WebServer
        self.a = make([])[0]
        self.a.home = tempfile.mkdtemp()
        self.a.settings = Settings(self.a.store)
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()
        self.app = self.srv.app

    def tearDown(self):
        self.srv.close()

    def tile(self, tid):
        self.app.tilehub.cache.clear()
        return self.app.tilehub.one(tid)

    def test_tiles_empty_then_real(self):
        t = self.tile("szokasok")
        self.assertEqual((t["state"], t["data"]["total"]), ("ok", 0))
        lf = self.a.toolbox.lifestyle
        lf.add_habit("séta")
        lf.add_habit("olvasás")
        lf.check("séta")
        lf.journal_add("privát gondolat")
        lf.mood_log(5)
        d = self.tile("szokasok")["data"]
        self.assertEqual((d["done"], d["total"], d["habits"][0]["name"]), (1, 2, "olvasás"))  # a hátralévő elöl
        n = self.tile("naplo")["data"]
        self.assertEqual((n["today"], n["mood"], len(n["mood7"])), (1, 5, 7))
        self.assertNotIn("privát", str(n))                              # a főoldalon szöveg nem látszik
        life = self.tile("napom")["data"]["life"]
        self.assertEqual(life, {"journal_today": 1, "mood": 5, "habits": 2, "habits_done": 1})


if __name__ == "__main__":
    unittest.main()
