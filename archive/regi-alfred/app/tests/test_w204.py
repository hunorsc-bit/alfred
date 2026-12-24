"""win-2.04: a közös SQLite-kapcsolat szálbiztos (a Legion Go-n a Telegram-szál „API misuse” hibával állt le)."""
import os
import tempfile
import threading
import unittest

from alfred.store import Store, LockedConnection


class LockedStoreTests(unittest.TestCase):
    def _hammer(self, st, n_threads=8, n_ops=150):
        errors = []

        def work(i):
            try:
                for k in range(n_ops):
                    st.set_setting(f"t{i}", str(k))
                    st.get_setting(f"t{i}")
                    st.audit("teszt", {"i": i, "k": k}, "test")
                    st.db.execute("SELECT COUNT(*) FROM audit").fetchone()
            except Exception as e:          # noqa: BLE001 – minden hibát gyűjtünk
                errors.append(repr(e))

        ts = [threading.Thread(target=work, args=(i,)) for i in range(n_threads)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        return errors

    def test_concurrent_file_db_no_errors(self):
        st = Store(os.path.join(tempfile.mkdtemp(), "a.db"))
        self.assertEqual(self._hammer(st), [])
        self.assertTrue(st.audit_verify()[0])         # a hash-lánc is ép maradt

    def test_concurrent_memory_db_no_errors(self):
        self.assertEqual(self._hammer(Store(":memory:")), [])

    def test_wrapper_passthrough(self):
        st = Store(":memory:")
        self.assertIsInstance(st.db, LockedConnection)
        cur = st.db.execute("SELECT 1 AS x")
        self.assertEqual(cur.fetchone()["x"], 1)      # row_factory (sqlite3.Row) átmegy
        with st.db:                                   # tranzakció-kontextus
            st.db.execute("CREATE TABLE IF NOT EXISTS z (a)")
        self.assertEqual(list(st.db.execute("SELECT name FROM sqlite_master WHERE name='z'"))[0][0], "z")


if __name__ == "__main__":
    unittest.main()


class QunsMappingTests(unittest.TestCase):
    """win-2.04: a Windows értesítési állapot (SHQueryUserNotificationState) helyes leképezése."""

    def test_documented_values(self):
        from alfred.winport import quns_state
        self.assertEqual(quns_state(5), "normal")          # QUNS_ACCEPTS_NOTIFICATIONS – a Legion Go normál asztala
        self.assertEqual(quns_state(3), "game")            # QUNS_RUNNING_D3D_FULL_SCREEN
        self.assertEqual(quns_state(2), "fullscreen")      # QUNS_BUSY
        self.assertEqual(quns_state(4), "presentation")    # QUNS_PRESENTATION_MODE
        self.assertEqual(quns_state(1), "normal")
        self.assertEqual(quns_state(6), "normal")
        self.assertEqual(quns_state(7), "normal")
        self.assertEqual(quns_state(99), "unknown")

    def test_normal_desktop_allows_model(self):
        from alfred.winport import quns_state
        from alfred.power import PowerManager

        class Port:
            def power(self):
                return {"ac": True, "battery_pct": 100}

            def user_state(self):
                return quns_state(5)

            def memory(self):
                return {"total": 16 << 30, "available": 6 << 30}

        class Settings:
            def get(self, k):
                return {"power.low_battery": 20, "power.keepalive.ac": 30, "power.keepalive.battery": 5}[k]

            def flag(self, k):
                return k == "notify.game"

        p = PowerManager(Port(), Settings()).policy()
        self.assertTrue(p["model_allowed"])
        self.assertNotEqual(p["state"], "game")
        self.assertEqual(p["keep_alive"], "30m")
