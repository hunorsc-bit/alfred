"""W2.5: adatmigráció mentéssel, utóellenőrzéssel és visszagörgetéssel (valódi, 2.10-es alakú adatbázison)."""
import hashlib
import os
import sqlite3
import tempfile
import unittest
from unittest import mock

from alfred import bootcheck
from alfred.store import Store


def old_db():
    """2.10-es állapot: user_version 0, valódi adatokkal és ép napló-lánccal."""
    d = tempfile.mkdtemp()
    p = os.path.join(d, "alfred.db")
    st = Store(p)
    for i in range(25):
        st.add_note(f"jegyzet {i} – ékezetes ő ű")
    st.add_task("feladat egy")
    st.audit("input", {"text": "szia"}, "user")
    st.audit("tool", {"tool": "note.add"}, "user")
    st.db.commit()
    assert st.db.execute("PRAGMA user_version").fetchone()[0] == 0
    return d, p, st


def notes(st):
    return st.db.execute("SELECT COUNT(*) FROM notes").fetchone()[0]


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


class MigrationTests(unittest.TestCase):
    def test_real_data_migrates_without_loss(self):
        d, p, st = old_db()
        before = bootcheck._table_counts(st.db)
        ev = bootcheck.migrate(st, os.path.join(d, "bk"))
        self.assertEqual(st.db.execute("PRAGMA user_version").fetchone()[0], bootcheck.SCHEMA_VERSION)
        after = bootcheck._table_counts(st.db)
        for t, n in before.items():
            self.assertGreaterEqual(after[t], n, t)
        self.assertEqual(notes(st), 25)
        self.assertIn("perm_rules", after)
        self.assertIn("migration_verified", [e["code"] for e in ev])
        self.assertTrue(st.audit_verify()[0])
        self.assertIn("migration", [x["kind"] for x in st.audit_tail(5)])
        bks = os.listdir(os.path.join(d, "bk"))
        self.assertTrue(any(b.startswith("alfred-migracio-v0-") for b in bks), bks)

    def test_failure_restores_exact_backup(self):
        d, p, st = old_db()
        orig = bootcheck.MIGRATIONS[3]

        def bad(db):
            db.execute("DELETE FROM notes")          # részleges írás, majd hiba
            raise RuntimeError("szándékos hiba")
        bootcheck.MIGRATIONS[3] = ("hibás", bad)
        try:
            with self.assertRaises(bootcheck.MigrationError) as cm:
                bootcheck.migrate(st, os.path.join(d, "bk"))
            self.assertIn("visszaállt", str(cm.exception))
        finally:
            bootcheck.MIGRATIONS[3] = orig
        st2 = Store(p)
        self.assertEqual(notes(st2), 25)
        self.assertEqual(st2.db.execute("PRAGMA user_version").fetchone()[0], 0)
        self.assertEqual(st2.db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        self.assertTrue(st2.audit_verify()[0])

    def test_silent_data_loss_detected_and_rolled_back(self):
        d, p, st = old_db()
        orig = bootcheck.MIGRATIONS[3]
        bootcheck.MIGRATIONS[3] = ("adatvesztő", lambda db: db.execute("DELETE FROM notes WHERE id > 20"))
        try:
            with self.assertRaises(bootcheck.MigrationError) as cm:
                bootcheck.migrate(st, os.path.join(d, "bk"))
            self.assertIn("adatvesztés", str(cm.exception))
        finally:
            bootcheck.MIGRATIONS[3] = orig
        self.assertEqual(notes(Store(p)), 25)

    def test_bad_backup_aborts_before_any_change(self):
        d, p, st = old_db()
        with mock.patch.object(bootcheck, "check_db", return_value=(False, "szándékos")):
            with self.assertRaises(bootcheck.MigrationError) as cm:
                bootcheck.migrate(st, os.path.join(d, "bk"))
        self.assertIn("el sem kezdtem", str(cm.exception))
        self.assertEqual(st.db.execute("PRAGMA user_version").fetchone()[0], 0)
        self.assertEqual(notes(st), 25)

    def test_migration_backup_not_pruned_by_rotation(self):
        d, p, st = old_db()
        bk = os.path.join(d, "bk")
        bootcheck.migrate(st, bk)
        for _ in range(9):
            st.backup(bk)                                 # forgó mentések (7 marad)
        self.assertTrue(any(b.startswith("alfred-migracio-") for b in os.listdir(bk)))

    def test_wal_leftover_does_not_corrupt_restore(self):
        d, p, st = old_db()
        st.add_note("csak a WAL-ban")                     # friss írás a WAL-ba
        orig = bootcheck.MIGRATIONS[3]
        bootcheck.MIGRATIONS[3] = ("hibás", lambda db: (_ for _ in ()).throw(RuntimeError("x")))
        try:
            with self.assertRaises(bootcheck.MigrationError):
                bootcheck.migrate(st, os.path.join(d, "bk"))
        finally:
            bootcheck.MIGRATIONS[3] = orig
        st2 = Store(p)
        self.assertEqual(st2.db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        self.assertEqual(notes(st2), 26)       # a mentés a WAL-tartalmat is tartalmazta


if __name__ == "__main__":
    unittest.main()
