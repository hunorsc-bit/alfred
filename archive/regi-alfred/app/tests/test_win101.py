import os
import tempfile
import unittest
from unittest import mock

from alfred import plat
from alfred.router import PATH_RE


class PlatTests(unittest.TestCase):
    def test_too_open_follows_platform(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "k.env")
        open(p, "w").write("x")
        with mock.patch.object(plat, "POSIX_PERMS", False):
            self.assertFalse(plat.too_open(p, 0o077))
        if os.name == "nt":
            return                      # win-2.02: Windowson a chmod nem állít POSIX-módot, a POSIX-ág nem ellenőrizhető
        with mock.patch.object(plat, "POSIX_PERMS", True):
            os.chmod(p, 0o644)
            self.assertTrue(plat.too_open(p, 0o077))
            os.chmod(p, 0o600)
            self.assertFalse(plat.too_open(p, 0o077))

    def test_key_files_load_when_modes_not_meaningful(self):
        from alfred.oracle import OracleToolkit
        d = tempfile.mkdtemp()
        p = os.path.join(d, "oracle.env")
        with open(p, "w") as f:
            f.write("ANTHROPIC_API_KEY=sk-ant-fajl0123456789abc\n")
        os.chmod(p, 0o644)
        with mock.patch.object(plat, "POSIX_PERMS", False):
            self.assertEqual(OracleToolkit(env={}, key_file=p).key("claude"), "sk-ant-fajl0123456789abc")


class WinPathTests(unittest.TestCase):
    def _m(self, text):
        m = PATH_RE.search(text)
        return (m.group(1) or m.group(2)) if m else None

    def test_windows_drive_paths(self):
        self.assertEqual(self._m(r"importáld a dokumentumok közé: C:\Users\x\Temp\szerzodes.txt"), r"C:\Users\x\Temp\szerzodes.txt")
        self.assertEqual(self._m('importáld: "D:/Mappa nev/szamla.pdf"'), "D:/Mappa nev/szamla.pdf")

    def test_posix_paths_still_match(self):
        self.assertEqual(self._m("importáld: /home/tom/a.pdf"), "/home/tom/a.pdf")
        self.assertEqual(self._m("importáld: ~/Letöltések/a.pdf"), "~/Letöltések/a.pdf")

    def test_plain_words_not_paths(self):
        self.assertIsNone(self._m("nézd meg a c: meghajtót"))


if __name__ == "__main__":
    unittest.main()
