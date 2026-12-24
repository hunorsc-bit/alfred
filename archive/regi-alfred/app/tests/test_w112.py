"""W1.12 (A47): mezőszintű titkosítás – AES-256-GCM, DPAPI-val védett adatkulcs, helyreállítási kód."""
import json
import os
import tempfile
import time
import unittest

from alfred import cryptobox
from alfred.cryptobox import CryptoBox, CryptoError, PREFIX, enable_for, counts
from alfred.sharedmem import SharedMemory
from alfred.store import Store
from tests.helpers import make

HAVE = cryptobox.available()


class FakeDpapi:
    """A DPAPI utánzata: a védett blob csak ugyanazzal a „fiókkal” nyitható."""
    name = "fake"

    def __init__(self, user="peter"):
        self.user = user.encode()

    def protect(self, data):
        return self.user + b"|" + bytes(b ^ 0x5A for b in data)

    def unprotect(self, blob):
        u, _, d = blob.partition(b"|")
        if u != self.user:
            raise OSError("más felhasználó")
        return bytes(b ^ 0x5A for b in d)


@unittest.skipUnless(HAVE, "nincs cryptography")
class BoxTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.box = CryptoBox(self.home, FakeDpapi())
        self.code = self.box.enable()

    def test_roundtrip_and_format(self):
        c = self.box.encrypt("titkos ő ű", "x.y")
        self.assertTrue(c.startswith(PREFIX))
        self.assertNotIn("titkos", c)
        self.assertEqual(self.box.decrypt(c, "x.y"), "titkos ő ű")
        self.assertNotEqual(self.box.encrypt("a", "x.y"), self.box.encrypt("a", "x.y"))     # véletlen nonce

    def test_moved_value_rejected(self):
        c = self.box.encrypt("napló", "audit.detail")
        with self.assertRaises(CryptoError):
            self.box.decrypt(c, "shared_memory.text")                 # más mezőbe másolva: AAD eltér

    def test_tamper_rejected(self):
        c = self.box.encrypt("x", "a")
        bad = c[:-4] + ("AAAA" if not c.endswith("AAAA") else "BBBB")
        with self.assertRaises(CryptoError):
            self.box.decrypt(bad, "a")

    def test_plain_passthrough(self):
        self.assertEqual(self.box.decrypt("régi szöveg", "a"), "régi szöveg")

    def test_key_file_has_no_plain_key_and_code_not_stored(self):
        raw = open(self.box.path, encoding="utf-8").read()
        doc = json.loads(raw)
        self.assertNotIn(self.code, raw)
        self.assertNotIn(cryptobox._norm_code(self.code), raw)
        self.assertEqual(set(doc), {"v", "alg", "port", "dpapi", "rec"})
        self.assertEqual(len(cryptobox._norm_code(self.code)), 30)

    def test_other_user_cannot_open_then_recovery_works(self):
        c = self.box.encrypt("adat", "a")
        other = CryptoBox(self.home, FakeDpapi("masik"))               # új gép / új profil
        self.assertFalse(other.enabled())
        with self.assertRaises(CryptoError):
            other.decrypt(c, "a")
        with self.assertRaises(CryptoError):
            other.recover("ROSSZ-KOD00-00000-00000-00000-00000")
        self.assertTrue(other.recover(self.code.lower().replace("-", " ")))   # kis betű, szóközök: elfogadva
        self.assertEqual(other.decrypt(c, "a"), "adat")
        self.assertTrue(CryptoBox(self.home, FakeDpapi("masik")).enabled())   # újra DPAPI-zva az új fiókra

    def test_enable_twice_refused(self):
        with self.assertRaises(CryptoError):
            self.box.enable()

    def test_performance(self):
        t0 = time.perf_counter()
        vals = [self.box.encrypt(f"jegyzet {i} " * 10, "shared_memory.text") for i in range(1000)]
        t1 = time.perf_counter()
        for v in vals:
            self.box.decrypt(v, "shared_memory.text")
        t2 = time.perf_counter()
        print(f"\n[titkosítás] 1000 mező: titkosítás {1000 * (t1 - t0):.1f} ms, visszafejtés {1000 * (t2 - t1):.1f} ms")
        self.assertLess(t2 - t0, 5.0)


@unittest.skipUnless(HAVE, "nincs cryptography")
class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, _ = make()
        self.home = tempfile.mkdtemp()
        self.st.box = CryptoBox(self.home, FakeDpapi())
        self.sm = SharedMemory(self.st)
        self.a.sharedmem = self.sm

    def test_enable_converts_existing_memory_and_keeps_chain(self):
        self.sm.remember("alfred", "general", "a kedvenc kávém a ristretto", "user")
        self.st.audit("tool", {"tool": "note.add", "args": {"text": "titok"}}, "user")
        r = enable_for(self.a)
        self.assertEqual(r["converted"], 1)
        self.assertEqual(len(cryptobox._norm_code(r["code"])), 30)
        raw = self.st.db.execute("SELECT text FROM shared_memory").fetchone()[0]
        self.assertTrue(raw.startswith(PREFIX))
        self.assertEqual(self.sm.listing()[0]["text"], "a kedvenc kávém a ristretto")
        self.st.audit("tool", {"tool": "note.add", "args": {"text": "új titok"}}, "user")
        rawd = self.st.db.execute("SELECT detail FROM audit ORDER BY id DESC LIMIT 1").fetchone()[0]
        self.assertTrue(rawd.startswith(PREFIX))
        self.assertNotIn("új titok", rawd)
        self.assertIn("új titok", self.st.audit_tail(1)[0]["detail"])
        self.assertTrue(self.st.audit_verify()[0])                        # a lánc a régi és új sorokon is ép
        c = counts(self.st)
        self.assertEqual(c["shared_memory"]["plain"], 0)

    def test_search_works_on_encrypted_memory(self):
        enable_for(self.a)
        self.sm.remember("alfred", "general", "Anna születésnapja március 3.", "user")
        self.sm.remember("alfred", "general", "a garázskód nem ide való", "user")
        hits = self.sm.recall("alfred", "general", "SZÜLETÉSNAP")
        self.assertEqual(len(hits), 1)
        self.assertIn("Anna", hits[0]["text"])
        self.sm.update(hits[0]["id"], "Anna születésnapja március 4.")
        self.assertTrue(self.st.db.execute("SELECT text FROM shared_memory WHERE id=?", (hits[0]["id"],)).fetchone()[0].startswith(PREFIX))

    def test_dashboard_reads_encrypted_audit(self):
        enable_for(self.a)
        self.st.audit("tool", {"tool": "note.add"}, "user")
        from alfred.dashboard import _Db
        rows = _Db(self.st).rows("SELECT detail FROM audit WHERE kind='tool'")
        self.assertEqual(json.loads(rows[-1]["detail"])["tool"], "note.add")

    def test_unusable_key_does_not_crash_and_health_fails(self):
        enable_for(self.a)
        self.sm.remember("alfred", "general", "valami", "user")
        self.st.box = CryptoBox(self.home, FakeDpapi("masik"))
        self.assertIn("titkosítva", self.sm.listing()[0]["text"])
        from alfred import health
        chk = [c for c in health.run_checks(self.a, optional=False) if c.name == "Titkosítás"]
        self.assertEqual(chk[0].level, "fail")
        self.assertIn("helyreallitas", chk[0].detail)

    def test_off_by_default(self):
        self.sm.remember("alfred", "general", "nyílt", "user")
        self.assertEqual(self.st.db.execute("SELECT text FROM shared_memory").fetchone()[0], "nyílt")


@unittest.skipUnless(HAVE, "nincs cryptography")
class WebSecurityTests(unittest.TestCase):
    def setUp(self):
        from alfred.settings import Settings
        from alfred.web import WebServer
        self.a, self.llm, self.st, _ = make()
        self.a.home = tempfile.mkdtemp()
        self.a.settings = Settings(self.st)
        self.st.box = CryptoBox(tempfile.mkdtemp(), FakeDpapi())
        self.a.sharedmem = SharedMemory(self.st)
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()

    def tearDown(self):
        self.srv.close()

    def req(self, path, data=None):
        import urllib.error
        import urllib.request
        h = {"Authorization": "Bearer " + self.srv.app.token}
        if data is not None:
            h["Content-Type"] = "application/json"
            data = json.dumps(data).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{self.srv.port}{path}", data=data, headers=h), timeout=10) as r:
                return r.status, json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode())

    def test_enable_needs_confirm_and_returns_code_once(self):
        c, b = self.req("/api/security/enable", {})
        self.assertEqual(c, 400)
        c, b = self.req("/api/security/enable", {"confirm": True})
        self.assertEqual(c, 200)
        self.assertIn("code", b)
        c, st = self.req("/api/security")
        self.assertTrue(st["status"]["usable"])
        self.assertNotIn(b["code"], json.dumps(st))                        # a kód soha nem kérdezhető le újra
        c, b2 = self.req("/api/security/enable", {"confirm": True})
        self.assertEqual(c, 400)

    def test_readonly_blocks_enable(self):
        self.a.settings.set("mode.readonly", "1")
        c, _ = self.req("/api/security/enable", {"confirm": True})
        self.assertEqual(c, 409)
        self.assertFalse(self.st.box.has_key_file())


if __name__ == "__main__":
    unittest.main()
