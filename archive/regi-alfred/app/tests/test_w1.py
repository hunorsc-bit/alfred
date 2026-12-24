"""W1 (gerinc): platform-réteg, beállítások/titkok, események, postaláda/értesítő, Power Manager, migráció, letöltés, csak olvasás."""
import hashlib
import http.server
import os
import shutil
import sqlite3
import tempfile
import threading
import unittest
from datetime import datetime, timedelta

from alfred import bootcheck, fetcher, winport
from alfred.events import EventBus
from alfred.postbox import Notifier
from alfred.power import PowerManager, BIG_MODEL_MIN_FREE
from alfred.settings import Settings, Secrets, SettingError, SCHEMA
from alfred.store import Store
from tests.helpers import make, Clock

GIB = 1024 ** 3


class FakePort(winport.Port):
    name = "fake"

    def __init__(self, ac=True, pct=80, state="normal", free=8 * GIB):
        self._ac, self._pct, self._state, self._free = ac, pct, state, free

    def protect(self, data):
        return b"ENC:" + data[::-1]

    def unprotect(self, blob):
        assert blob.startswith(b"ENC:")
        return blob[4:][::-1]

    def power(self):
        return {"ac": self._ac, "battery_pct": self._pct}

    def user_state(self):
        return self._state

    def memory(self):
        return {"total": 12 * GIB, "available": self._free}


def mk(clock=None, port=None):
    clock = clock or Clock(datetime(2026, 11, 30, 12, 0))
    st = Store(":memory:", clock)
    s = Settings(st)
    bus = EventBus(clock=clock)
    return st, s, Notifier(st, s, port or FakePort(), clock, bus), bus, clock


class PortTests(unittest.TestCase):
    def test_posix_selftest(self):
        winport.set_port(None)
        self.assertIn("rendben", winport.selftest_report())

    def test_retry_gives_up_after_permission_errors(self):
        n = {"c": 0}

        def f():
            n["c"] += 1
            raise PermissionError("zárolt")
        with self.assertRaises(PermissionError):
            winport.PosixPort().retry(f, tries=3, delay=0)
        self.assertEqual(n["c"], 3)

    def test_retry_succeeds_later(self):
        n = {"c": 0}

        def f():
            n["c"] += 1
            if n["c"] < 3:
                raise PermissionError
            return "ok"
        self.assertEqual(winport.PosixPort().retry(f, tries=5, delay=0), "ok")

    def test_memory_shape(self):
        m = winport.PosixPort().memory()
        self.assertTrue(m is None or m["total"] >= m["available"] >= 0)


class SettingsTests(unittest.TestCase):
    def test_defaults_and_validation(self):
        st, s, *_ = mk()
        self.assertEqual(s.get("digest.time"), "08:00")
        self.assertTrue(s.flag("notify.quiet.enabled"))
        self.assertEqual(s.set("digest.time", "7:30" if False else "07:30"), "07:30")
        for k, v in [("digest.time", "25:00"), ("ui.lang", "de"), ("ui.scale", "10"), ("notify.dnd", "talán")]:
            with self.assertRaises(SettingError):
                s.set(k, v)
        with self.assertRaises(SettingError):
            s.set("nincs.ilyen", "1")
        with self.assertRaises(SettingError):
            s.get("nincs.ilyen")

    def test_bool_words_hungarian(self):
        st, s, *_ = mk()
        self.assertEqual(s.set("notify.dnd", "igen"), "1")
        self.assertEqual(s.set("notify.dnd", "ki"), "0")

    def test_every_schema_default_passes_its_own_validator(self):
        for k, (d, fn, _) in SCHEMA.items():
            self.assertEqual(fn(d), d, k)

    def test_secrets_roundtrip_protected_and_private(self):
        d = tempfile.mkdtemp()
        sc = Secrets(d, FakePort())
        self.assertFalse(sc.has("telegram.token"))
        sc.set("telegram.token", "123:ABC-titok")
        raw = open(os.path.join(d, "secrets", "telegram.token.bin"), "rb").read()
        self.assertNotIn(b"123:ABC", raw)                          # a lemezen védett (DPAPI helyettesítő)
        self.assertEqual(sc.get("telegram.token"), "123:ABC-titok")
        self.assertEqual(sc.status()["telegram.token"], True)
        self.assertNotIn("123:ABC", str(sc.status()))               # az állapot érték nélküli
        if os.name != "nt":
            self.assertEqual(os.stat(os.path.join(d, "secrets", "telegram.token.bin")).st_mode & 0o077, 0)
        self.assertTrue(sc.delete("telegram.token"))
        self.assertFalse(sc.has("telegram.token"))
        with self.assertRaises(SettingError):
            sc.set("ismeretlen", "x")


class EventTests(unittest.TestCase):
    def test_ids_increase_and_since_replays(self):
        bus = EventBus(keep=5)
        for i in range(3):
            bus.publish("a.b", n=i)
        evs, complete = bus.since(1)
        self.assertEqual([e["id"] for e in evs], [2, 3])
        self.assertTrue(complete)

    def test_since_reports_gap_when_ring_overflowed(self):
        bus = EventBus(keep=3)
        for i in range(10):
            bus.publish("x", n=i)
        evs, complete = bus.since(2)
        self.assertFalse(complete)                                  # a kliensnek teljes állapotot kell kérnie
        self.assertEqual([e["id"] for e in evs], [8, 9, 10])
        self.assertEqual(bus.last_id, 10)

    def test_prefix_filter(self):
        bus = EventBus()
        bus.publish("inbox.new"); bus.publish("power.state")
        self.assertEqual([e["topic"] for e in bus.since(0, "power")[0]], ["power.state"])


class NotifierTests(unittest.TestCase):
    def setUp(self):
        self.sent = []

    def _drv(self, n):
        n.drivers["windows"] = self.sent.append

    def test_inbox_always_records_even_without_channel(self):
        st, s, n, bus, clock = mk()
        n.notify("normal", "chronos", "Emlékeztető: gyógyszer")
        self.assertEqual(n.unread_count(), 1)
        self.assertEqual(n.flush()["sent"], 0)                      # nincs meghajtó: nem jelöljük „elküldöttnek”
        self.assertEqual(n.db.execute("SELECT COUNT(*) FROM outbox").fetchone()[0], 0)

    def test_dedupe_merges_into_one_row_with_count(self):
        st, s, n, bus, clock = mk()
        self._drv(n)
        a = n.notify("normal", "sherlock", "Hír", dedupe_key="h1")
        b = n.notify("normal", "sherlock", "Hír", dedupe_key="h1")
        self.assertEqual(a, b)
        self.assertEqual(n.inbox()[0]["count"], 2)
        self.assertEqual(n.db.execute("SELECT COUNT(*) FROM outbox").fetchone()[0], 1)   # külsőleg nem ismétlődik

    def test_quiet_hours_hold_then_release(self):
        clock = Clock(datetime(2026, 11, 30, 23, 30))
        st, s, n, bus, _ = mk(clock)
        self._drv(n)
        n.notify("normal", "chronos", "Éjjeli", ttl_min=600)
        self.assertEqual(n.flush(), {"sent": 0, "failed": 0, "expired": 0, "held": 1})
        self.assertEqual(n.unread_count(), 1)                       # a postaládában megvan
        clock.t = datetime(2026, 12, 1, 7, 5)
        r = n.flush()
        self.assertEqual(r["sent"], 1)
        self.assertEqual(self.sent, ["Éjjeli"])

    def test_quiet_hours_window_edges(self):
        st, s, n, bus, clock = mk()
        for h, m, exp in [(21, 59, False), (22, 0, True), (3, 0, True), (6, 59, True), (7, 0, False), (12, 0, False)]:
            self.assertEqual(n.in_quiet_hours(datetime(2026, 11, 30, h, m)), exp, (h, m))

    def test_dnd_holds_and_critical_marked_source_passes(self):
        st, s, n, bus, clock = mk()
        self._drv(n)
        s.set("notify.dnd", "1")
        n.notify("important", "chronos", "Fontos")
        n.critical_sources.add("hulk")
        n.notify("critical", "hulk", "Mentés hiba")
        n.notify("critical", "friday", "Nem jelölt osztály")
        r = n.flush()
        self.assertEqual((r["sent"], r["held"]), (1, 2))
        self.assertEqual(self.sent, ["Mentés hiba"])

    def test_game_mode_holds_notifications(self):
        port = FakePort(state="game")
        st, s, n, bus, clock = mk(port=port)
        self._drv(n)
        n.notify("important", "chronos", "Játék közben")
        self.assertEqual(n.flush()["held"], 1)
        port._state = "normal"
        self.assertEqual(n.flush()["sent"], 1)

    def test_expired_items_are_dropped_not_sent(self):
        clock = Clock(datetime(2026, 11, 30, 12, 0))
        st, s, n, bus, _ = mk(clock)
        self._drv(n)
        s.set("notify.dnd", "1")
        n.notify("normal", "chronos", "Régi", ttl_min=15)
        n.flush()
        s.set("notify.dnd", "0")
        clock.t += timedelta(minutes=20)
        r = n.flush()
        self.assertEqual((r["sent"], r["expired"]), (0, 1))
        self.assertEqual(self.sent, [])

    def test_failed_driver_retries_with_backoff_then_fails(self):
        clock = Clock(datetime(2026, 11, 30, 12, 0))
        st, s, n, bus, _ = mk(clock)
        n.drivers["windows"] = lambda t: (_ for _ in ()).throw(OSError("nincs hálózat"))
        n.notify("normal", "chronos", "Próba", ttl_min=24 * 60)
        for _ in range(8):
            n.flush()
            clock.t += timedelta(hours=1)
        row = n.db.execute("SELECT status, attempts FROM outbox").fetchone()
        self.assertEqual((row["status"], row["attempts"]), ("failed", 5))

    def test_external_text_is_minimal_and_sensitive_is_generic(self):
        st, s, n, bus, clock = mk()
        self._drv(n)
        n.notify("normal", "kassza", "Kiadás: 125 000 Ft számla", body="részletek", sensitive=True)
        n.flush()
        self.assertEqual(self.sent, ["Új értesítés az Alfrédban."])
        self.assertNotIn("125", str(self.sent))
        self.assertIn("125", n.inbox()[0]["title"])                 # az alkalmazásban megvan

    def test_info_level_never_goes_external(self):
        st, s, n, bus, clock = mk()
        self._drv(n)
        n.notify("info", "banner", "Csak a postaládába")
        self.assertEqual(n.db.execute("SELECT COUNT(*) FROM outbox").fetchone()[0], 0)

    def test_mark_read_and_missed_since(self):
        clock = Clock(datetime(2026, 11, 30, 8, 0))
        st, s, n, bus, _ = mk(clock)
        n.notify("normal", "a", "korai")
        clock.t = datetime(2026, 11, 30, 11, 0)
        i = n.notify("normal", "a", "késői")
        self.assertEqual([x["title"] for x in n.missed_since(datetime(2026, 11, 30, 10, 0))], ["késői"])
        n.mark_read(i)
        self.assertEqual(n.unread_count(), 1)
        n.mark_read()
        self.assertEqual(n.unread_count(), 0)

    def test_bus_events_published(self):
        st, s, n, bus, clock = mk()
        n.notify("normal", "a", "x")
        self.assertEqual(bus.recent(5, "inbox")[0]["topic"], "inbox.new")


class PowerTests(unittest.TestCase):
    def pm(self, **kw):
        st = Store(":memory:")
        s = Settings(st)
        return PowerManager(FakePort(**kw), s), s

    def test_ac_normal(self):
        pm, _ = self.pm(ac=True)
        p = pm.policy()
        self.assertEqual((p["state"], p["keep_alive"], p["model_allowed"]), ("ac", "10m", True))

    def test_battery_short_keepalive_no_big_model(self):
        pm, s = self.pm(ac=False, pct=60, free=12 * GIB)
        s.set("power.allow_big_model", "1")
        p = pm.policy()
        self.assertEqual((p["state"], p["keep_alive"], p["big_model_allowed"], p["animation"]), ("battery", "2m", False, "eco"))

    def test_low_battery_unloads_and_blocks_model(self):
        pm, _ = self.pm(ac=False, pct=15)
        p = pm.policy()
        self.assertEqual((p["state"], p["keep_alive"], p["model_allowed"], p["background_ok"]), ("low_battery", "0", False, False))

    def test_game_blocks_model_and_background(self):
        pm, _ = self.pm(ac=True, state="game")
        p = pm.policy()
        self.assertEqual((p["state"], p["model_allowed"], p["background_ok"], p["notify"]), ("game", False, False, "held"))

    def test_game_mode_setting_off_ignores_fullscreen(self):
        pm, s = self.pm(ac=True, state="fullscreen")
        s.set("notify.game", "0")
        self.assertEqual(pm.policy()["state"], "ac")

    def test_big_model_needs_setting_and_free_ram(self):
        pm, s = self.pm(ac=True, free=int(BIG_MODEL_MIN_FREE) + GIB)
        self.assertFalse(pm.policy()["big_model_allowed"])          # alapból tiltva
        s.set("power.allow_big_model", "1")
        self.assertTrue(pm.policy()["big_model_allowed"])
        pm2, s2 = self.pm(ac=True, free=6 * GIB)                    # A49: 6,2 GB szabadnál lapozás-kockázat
        s2.set("power.allow_big_model", "1")
        self.assertFalse(pm2.policy()["big_model_allowed"])

    def test_apply_unloads_once_and_sets_keepalive(self):
        from alfred.llm import FakeLLM
        calls = []
        llm = FakeLLM()
        llm.unload = lambda: calls.append(1) or True
        port = FakePort(ac=True, state="game")
        st = Store(":memory:")
        bus = EventBus()
        pm = PowerManager(port, Settings(st), llm, bus)
        pm.apply(); pm.apply(); pm.apply()
        self.assertEqual(len(calls), 1)                             # nem ürít újra és újra
        self.assertEqual(llm.keep_alive, "0")
        port._state = "normal"
        pm.apply()
        self.assertEqual(llm.keep_alive, "10m")
        port._state = "game"
        pm.apply()
        self.assertEqual(len(calls), 2)                             # új játék: újra kiürít
        self.assertEqual([e["data"]["state"] for e in bus.recent(10, "power")], ["game", "ac", "game"])


class BootTests(unittest.TestCase):
    def test_check_db_ok_and_missing(self):
        d = tempfile.mkdtemp()
        self.assertEqual(bootcheck.check_db(os.path.join(d, "nincs.db"))[0], True)
        p = os.path.join(d, "a.db")
        Store(p).close()
        self.assertTrue(bootcheck.check_db(p)[0])

    def test_corrupt_db_restored_from_latest_good_backup(self):
        d = tempfile.mkdtemp()
        p, bk = os.path.join(d, "a.db"), os.path.join(d, "bk")
        st = Store(p)
        st.add_note("fontos jegyzet")
        st.backup(bk)
        st.close()
        with open(p, "wb") as f:
            f.write(b"ez nem sqlite" * 200)
        for ext in ("-wal", "-shm"):
            if os.path.exists(p + ext):
                os.remove(p + ext)
        ev = bootcheck.prepare(p, bk)
        self.assertEqual(ev[0]["code"], "db_restored")
        st2 = Store(p)
        self.assertEqual(st2.list_notes()[0]["text"], "fontos jegyzet")
        self.assertTrue([f for f in os.listdir(d) if ".serult-" in f])       # a sérült fájl megmaradt

    def test_corrupt_backup_skipped_for_older_good_one(self):
        d = tempfile.mkdtemp()
        p, bk = os.path.join(d, "a.db"), os.path.join(d, "bk")
        os.makedirs(bk)
        st = Store(p)
        st.add_note("régi jó")
        st.close()
        shutil.copyfile(p, os.path.join(bk, "alfred-20261101-000000.db"))
        with open(os.path.join(bk, "alfred-20261102-000000.db"), "wb") as f:
            f.write("sérült mentés".encode() * 100)
        with open(p, "wb") as f:
            f.write(b"x" * 500)
        ev = bootcheck.prepare(p, bk)
        self.assertEqual(ev[0]["code"], "db_restored")
        self.assertIn("20261101", ev[0]["text"])

    def test_corrupt_without_backup_is_fail(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "a.db")
        with open(p, "wb") as f:
            f.write(b"x" * 500)
        self.assertEqual(bootcheck.prepare(p, os.path.join(d, "nincs"))[0]["level"], "fail")

    def test_migrate_new_db_creates_tables_and_is_idempotent(self):
        d = tempfile.mkdtemp()
        st = Store(os.path.join(d, "a.db"))
        ev = bootcheck.migrate(st, os.path.join(d, "bk"))
        self.assertEqual(ev[0]["code"], "migrated")
        self.assertEqual(st.db.execute("PRAGMA user_version").fetchone()[0], bootcheck.SCHEMA_VERSION)
        tables = {r[0] for r in st.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertTrue({"inbox", "outbox"} <= tables)
        self.assertEqual(bootcheck.migrate(st, os.path.join(d, "bk")), [])
        self.assertTrue(os.listdir(os.path.join(d, "bk")))                    # mentéssel indult

    def test_newer_db_is_never_downgraded(self):
        d = tempfile.mkdtemp()
        st = Store(os.path.join(d, "a.db"))
        st.db.execute("PRAGMA user_version=99")
        with self.assertRaises(bootcheck.MigrationError):
            bootcheck.migrate(st)

    def test_failed_migration_rolls_back_to_backup(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "a.db")
        st = Store(p)
        st.add_note("megmarad")
        orig = bootcheck.MIGRATIONS[2]
        bootcheck.MIGRATIONS[2] = ("hibás", lambda db: db.execute("CREATE TABLE inbox(x"))
        try:
            with self.assertRaises(bootcheck.MigrationError) as cm:
                bootcheck.migrate(st, os.path.join(d, "bk"))
            self.assertIn("visszaállt", str(cm.exception))
        finally:
            bootcheck.MIGRATIONS[2] = orig
        st2 = Store(p)
        self.assertEqual(st2.list_notes()[0]["text"], "megmarad")
        self.assertEqual(st2.db.execute("PRAGMA user_version").fetchone()[0], 0)

    def test_port_busy_detected(self):
        s = __import__("socket").socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.listen(1)
        try:
            ok, why = bootcheck.port_free("127.0.0.1", port)
            self.assertFalse(ok)
            self.assertIn("foglalt", why)
        finally:
            s.close()
        self.assertTrue(bootcheck.port_free("127.0.0.1", port)[0])

    def test_file_db_uses_wal_and_busy_timeout(self):
        st = Store(os.path.join(tempfile.mkdtemp(), "a.db"))
        self.assertEqual(st.db.execute("PRAGMA journal_mode").fetchone()[0], "wal")
        self.assertEqual(st.db.execute("PRAGMA busy_timeout").fetchone()[0], 5000)


class FetchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = os.urandom(700_000)
        data = cls.data

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                rng = self.headers.get("Range")
                if rng:
                    start = int(rng.split("=")[1].rstrip("-"))
                    body = data[start:]
                    self.send_response(206)
                else:
                    body = data
                    self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}/f.bin"
        cls.sha = hashlib.sha256(data).hexdigest()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def test_download_verifies_hash(self):
        d = tempfile.mkdtemp()
        r = fetcher.fetch(self.url, os.path.join(d, "f.bin"), self.sha, allow_http=True)
        self.assertEqual(r["sha256"], self.sha)
        self.assertEqual(open(os.path.join(d, "f.bin"), "rb").read(), self.data)
        self.assertFalse(os.path.exists(os.path.join(d, "f.bin.part")))

    def test_hash_mismatch_discards_file(self):
        d = tempfile.mkdtemp()
        with self.assertRaises(fetcher.FetchError):
            fetcher.fetch(self.url, os.path.join(d, "f.bin"), "0" * 64, allow_http=True)
        self.assertEqual(os.listdir(d), [])

    def test_resume_from_partial(self):
        d = tempfile.mkdtemp()
        dest = os.path.join(d, "f.bin")
        with open(dest + ".part", "wb") as f:
            f.write(self.data[:300_000])
        r = fetcher.fetch(self.url, dest, self.sha, allow_http=True)
        self.assertTrue(r["resumed"])
        self.assertEqual(open(dest, "rb").read(), self.data)

    def test_already_complete_file_is_not_redownloaded(self):
        d = tempfile.mkdtemp()
        dest = os.path.join(d, "f.bin")
        open(dest, "wb").write(self.data)
        self.assertTrue(fetcher.fetch("http://127.0.0.1:1/x", dest, self.sha, allow_http=True)["cached"])

    def test_http_refused_by_default(self):
        with self.assertRaises(fetcher.FetchError):
            fetcher.fetch(self.url, os.path.join(tempfile.mkdtemp(), "f.bin"))

    def test_local_source_pendrive_copy_and_resume(self):
        d = tempfile.mkdtemp()
        src = os.path.join(d, "usb.bin")
        open(src, "wb").write(self.data)
        dest = os.path.join(d, "out", "f.bin")
        os.makedirs(os.path.dirname(dest))
        with open(dest + ".part", "wb") as f:
            f.write(self.data[:100_000])
        seen = []
        r = fetcher.fetch(src, dest, self.sha, progress=lambda a, b: seen.append((a, b)))
        self.assertTrue(r["resumed"])
        self.assertEqual(seen[-1], (len(self.data), len(self.data)))
        self.assertEqual(open(dest, "rb").read(), self.data)

    def test_missing_local_source(self):
        with self.assertRaises(fetcher.FetchError):
            fetcher.fetch("/nincs/ilyen/fajl", os.path.join(tempfile.mkdtemp(), "x"))


class ReadOnlyTests(unittest.TestCase):
    def mk(self):
        a, llm, st, clock = make()
        a.settings = Settings(st)
        a.notifier = Notifier(st, a.settings, FakePort(), clock, a.bus)
        return a, st

    def test_toggle_by_sentence_and_state(self):
        a, st = self.mk()
        self.assertIn("KI", a.handle("csak olvasás mód").text)
        self.assertIn("BEkapcsolva", a.handle("csak olvasás mód be").text)
        self.assertTrue(a.settings.flag("mode.readonly"))
        self.assertIn("BE", a.handle("/csakolvas").text)
        self.assertIn("KIkapcsolva", a.handle("csak olvasás mód ki").text)
        self.assertFalse(a.settings.flag("mode.readonly"))

    def test_write_tools_blocked_with_dry_run_text(self):
        a, st = self.mk()
        a.handle("csak olvasás mód be")
        r = a.handle("jegyezd fel: bevásárlás")
        self.assertIn("csak olvasás", r.text.lower())
        self.assertEqual(st.list_notes(), [])                       # semmi nem íródott
        self.assertTrue(any(x["kind"] == "readonly_blocked" for x in st.db.execute("SELECT kind FROM audit")))

    def test_read_tools_still_work(self):
        a, st = self.mk()
        st.add_note("régi jegyzet")
        a.handle("csak olvasás mód be")
        self.assertIn("régi jegyzet", a.handle("mutasd a jegyzeteimet").text)

    def test_normal_rules_return_after_switch_off(self):
        a, st = self.mk()
        a.handle("csak olvasás mód be")
        a.handle("csak olvasás mód ki")
        a.handle("jegyezd fel: tej")
        self.assertEqual(len(st.list_notes()), 1)

    def test_inbox_sentence(self):
        a, st = self.mk()
        self.assertIn("üres", a.handle("postaláda").text)
        a.notifier.notify("normal", "chronos", "Ebéd 12:00")
        self.assertIn("Ebéd 12:00", a.handle("postaláda").text)


class WebW1Tests(unittest.TestCase):
    def setUp(self):
        from alfred.web import WebServer
        a, llm, st, clock = make(["ok"])
        a.home = tempfile.mkdtemp()
        a.settings = Settings(st)
        a.secrets = Secrets(a.home, FakePort())
        a.notifier = Notifier(st, a.settings, FakePort(), clock, a.bus)
        a.power = PowerManager(FakePort(), a.settings, None, a.bus)
        a.boot = [{"level": "warn", "code": "db_restored", "text": "visszaállítva"}]
        self.a = a
        self.srv = WebServer(a, "127.0.0.1", 0)
        self.srv.start_background()
        self.base = f"http://127.0.0.1:{self.srv.port}"
        self.tok = self.srv.app.token

    def tearDown(self):
        self.srv.close()

    def req(self, path, data=None, token=True, headers=None):
        import json
        import urllib.error
        import urllib.request
        h = dict(headers or {})
        if token:
            h["Authorization"] = "Bearer " + self.tok
        if data is not None:
            h["Content-Type"] = "application/json"
            data = json.dumps(data).encode()
        r = urllib.request.Request(self.base + path, data=data, headers=h)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_boot_info_shows_events_and_needs_auth(self):
        import json
        self.assertEqual(self.req("/api/boot", token=False)[0], 401)
        code, body = self.req("/api/boot")
        d = json.loads(body)
        self.assertEqual((code, d["level"], d["ready"]), (200, "warn", True))
        self.assertEqual(d["events"][0]["code"], "db_restored")

    def test_boot_fail_level_not_ready(self):
        import json
        self.a.boot = [{"level": "fail", "code": "db_corrupt", "text": "sérült"}]
        d = json.loads(self.req("/api/boot")[1])
        self.assertEqual((d["level"], d["ready"]), ("fail", False))

    def test_inbox_list_and_mark_read(self):
        import json
        self.a.notifier.notify("normal", "chronos", "Teszt")
        d = json.loads(self.req("/api/inbox?unread=1")[1])
        self.assertEqual((d["unread"], d["items"][0]["title"]), (1, "Teszt"))
        self.assertEqual(json.loads(self.req("/api/inbox/read", {})[1])["marked"], 1)
        self.assertEqual(json.loads(self.req("/api/inbox")[1])["unread"], 0)

    def test_settings_get_set_and_validation(self):
        import json
        d = json.loads(self.req("/api/settings")[1])
        self.assertEqual(d["settings"]["digest.time"]["value"], "08:00")
        self.assertEqual(self.req("/api/settings", {"key": "digest.time", "value": "07:15"})[0], 200)
        self.assertEqual(self.a.settings.get("digest.time"), "07:15")
        self.assertEqual(self.req("/api/settings", {"key": "digest.time", "value": "xx"})[0], 400)
        self.assertEqual(self.req("/api/settings", {"key": "nincs", "value": "1"})[0], 400)

    def test_secret_is_write_only_through_api(self):
        import json
        code, _ = self.req("/api/secret", {"name": "telegram.token", "value": "123:TITOKSZO"})
        self.assertEqual(code, 200)
        self.assertEqual(self.a.secrets.get("telegram.token"), "123:TITOKSZO")
        body = self.req("/api/settings")[1]
        self.assertNotIn("TITOKSZO", body)
        self.assertTrue(json.loads(body)["secrets"]["telegram.token"])
        self.assertEqual(self.req("/api/secret", {"name": "ismeretlen", "value": "x"})[0], 400)
        self.assertEqual(self.req("/api/secret", {"name": "telegram.token", "value": " "})[0], 400)
        self.assertTrue(json.loads(self.req("/api/secret", {"name": "telegram.token", "delete": True})[1])["deleted"])

    def test_secret_endpoint_needs_auth(self):
        self.assertEqual(self.req("/api/secret", {"name": "telegram.token", "value": "x"}, token=False)[0], 401)

    def test_power_endpoint(self):
        import json
        self.assertEqual(json.loads(self.req("/api/power")[1])["state"], "ac")

    def test_sse_replays_missed_events_with_last_event_id(self):
        import urllib.request
        for i in range(3):
            self.a.bus.publish("demo.event", n=i)
        r = urllib.request.Request(self.base + "/api/events", headers={"Authorization": "Bearer " + self.tok, "Last-Event-ID": "1"})
        resp = urllib.request.urlopen(r, timeout=5)
        got = b""
        while b"demo.event" not in got or got.count(b"demo.event") < 2:
            got += resp.readline()
        resp.close()
        self.assertEqual(got.count(b"demo.event"), 2)           # az 1-es azonosító utáni kettő
        self.assertIn(b"id: ", got)

    def test_tick_flushes_outbox_and_applies_power(self):
        sent = []
        self.a.notifier.drivers["windows"] = sent.append
        self.a.notifier.notify("important", "chronos", "Tick teszt")
        self.srv.app.tick(False)
        self.assertEqual(sent, ["Tick teszt"])


if __name__ == "__main__":
    unittest.main()
