import os
import stat
import tempfile
import unittest
from datetime import datetime, timedelta

from alfred import health
from alfred.store import Store
from alfred.tools import build_toolbox
from alfred.registry import Registry
from alfred.core import Alfred
from alfred.llm import FakeLLM
from tests.helpers import make, Clock, NOW


def lv(checks, name):
    return next(c.level for c in checks if c.name.startswith(name))


class Health(unittest.TestCase):
    def test_all_ok(self):
        a, *_ = make(["ok"])
        a.home = tempfile.mkdtemp()
        p = os.path.join(a.home, "secret.key")
        with open(p, "wb") as f:
            f.write(b"x")
        os.chmod(p, 0o600)
        a.data = tempfile.mkdtemp()
        checks = health.run_checks(a, optional=False)
        self.assertEqual(health.summary(checks)[0], "ok", health.format_report(checks))
        self.assertEqual(lv(checks, "Modell-teszt"), "ok")

    def test_llm_down_is_warning_not_failure(self):
        a, *_ = make(fail=True)
        checks = health.run_checks(a, optional=False)
        self.assertEqual(lv(checks, "Modell"), "warn")
        self.assertEqual(health.summary(checks)[0], "warn")

    def test_tampered_audit_fails(self):
        a, llm, st, _ = make(["ok"])
        a.handle("jegyezd meg, hogy egy")
        st.db.execute("DROP TRIGGER audit_no_update")
        st.db.execute("UPDATE audit SET detail='{}' WHERE id=1")
        checks = health.run_checks(a, optional=False)
        self.assertEqual(lv(checks, "Napló"), "fail")
        self.assertEqual(health.summary(checks)[0], "fail")

    def test_open_secret_permissions_warn_and_missing_fail(self):
        a, *_ = make(["ok"])
        a.home = tempfile.mkdtemp()
        self.assertEqual(lv(health.run_checks(a, optional=False), "Jóváhagyási"), "fail")
        if os.name == "nt":
            return                      # win-2.02: a „túl nyitott mód" Windowson nem értelmezhető (plat.POSIX_PERMS)
        p = os.path.join(a.home, "secret.key")
        open(p, "wb").close()
        os.chmod(p, 0o644)
        self.assertEqual(lv(health.run_checks(a, optional=False), "Jóváhagyási"), "warn")

    def test_broken_agent_file_warns(self):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "x.toml"), "w") as f:
            f.write("name = [[[")
        a, *_ = make(["ok"], agents_dir=d)
        self.assertEqual(lv(health.run_checks(a, optional=False), "Ügynökök"), "warn")

    def test_missed_reminders_reported(self):
        a, llm, st, clock = make(["ok"])
        a.handle("emlékeztess holnap 9-kor, hogy teszt")
        clock.t = NOW + timedelta(days=2)
        c = health.run_checks(a, optional=False)
        self.assertEqual(lv(c, "Emlékeztetők"), "warn")
        self.assertEqual(len(a.poll_reminders()), 1)

    def test_command_and_phrases(self):
        a, *_ = make(["ok"])
        self.assertIn("Rendszerellenőrzés", a.handle("/ellenorzes").text)
        self.assertIn("Rendszerellenőrzés", a.handle("ellenőrizd a rendszert").text)
        self.assertIn("Ébren", a.handle("ebredj").text)


class Shutdown(unittest.TestCase):
    def _file_alfred(self):
        d = tempfile.mkdtemp()
        clock = Clock()
        st = Store(os.path.join(d, "a.db"), clock)
        tb = build_toolbox(st, clock)
        a = Alfred(st, FakeLLM(), tb, Registry(os.path.join(d, "ag"), tb), b"k" * 32, clock)
        a.backup_dir = os.path.join(d, "backup")
        return a, d, clock

    def test_end_saves_backup_and_closes(self):
        a, d, clock = self._file_alfred()
        a.handle("jegyezd meg, hogy fontos adat")
        r = a.handle("end")
        self.assertEqual(r.kind, "exit")
        self.assertIn("Adatok elmentve", r.text)
        files = os.listdir(os.path.join(d, "backup"))
        self.assertEqual(len(files), 1)
        import sqlite3
        c = sqlite3.connect(os.path.join(d, "backup", files[0]))
        self.assertEqual(c.execute("SELECT text FROM notes").fetchone()[0], "fontos adat")
        c.close()
        # az eredeti adat is megvan újranyitva
        self.assertEqual(Store(os.path.join(d, "a.db")).list_notes()[0]["text"], "fontos adat")
        self.assertEqual(Store(os.path.join(d, "a.db")).audit_verify(), (True, None))

    def test_end_uppercase_and_idempotent(self):
        a, d, _ = self._file_alfred()
        self.assertEqual(a.handle("END").kind, "exit")
        self.assertEqual(a.shutdown(), "")
        self.assertEqual(a.handle("szia").kind, "exit")  # már zárva, nem omlik össze

    def test_pending_dropped_on_end(self):
        a, d, _ = self._file_alfred()
        a.handle("jegyezd meg, hogy x")
        a.handle("töröld az 1. jegyzetet")
        r = a.handle("end")
        self.assertEqual(r.kind, "exit")
        self.assertEqual(len(Store(os.path.join(d, "a.db")).list_notes()), 1)

    def test_backup_rotation_keeps_seven(self):
        a, d, clock = self._file_alfred()
        for i in range(10):
            clock.t = NOW + timedelta(seconds=i)
            a.store.backup(a.backup_dir, keep=7)
        self.assertEqual(len(os.listdir(a.backup_dir)), 7)

    def test_memory_store_no_backup(self):
        a, *_ = make()
        self.assertIn("Adatok elmentve", a.handle("end").text)


if __name__ == "__main__":
    unittest.main()
