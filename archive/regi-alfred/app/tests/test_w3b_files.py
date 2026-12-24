"""W3B.7 (A18): fájlrendezés – engedélyezett mappák, törlés/felülírás nélkül, ≤ 50/futás, visszavonható, önműködő."""
import os
import shutil
import tempfile
import unittest

from alfred.filesort import SortError, MAX_PER_RUN
from tests.helpers import make


def testdir(tc):
    """Ideiglenes tesztmappa. Windowson a %TEMP% az AppData alatt van, amit a fájlrendező (helyesen) tilt,
    ezért ott a munkakönyvtárban jön létre; a teszt végén törlődik."""
    d = tempfile.mkdtemp(prefix="alfred-fs-teszt-", dir=os.getcwd() if os.name == "nt" else None)
    tc.addCleanup(shutil.rmtree, d, True)
    return d


class SortTests(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, _ = make()
        self.fs = self.a.toolbox.filesort
        self.root = testdir(self)
        self.dl = os.path.join(self.root, "Letoltesek")
        os.makedirs(self.dl)

    def touch(self, name, content="x"):
        p = os.path.join(self.dl, name)
        open(p, "w").write(content)
        return p

    def test_rule_requires_allowed_folder(self):
        with self.assertRaises(SortError):
            self.fs.add_rule(self.dl, "*.pdf", "Szamlak")
        with self.assertRaises(SortError):
            self.fs.allow(os.path.expanduser("~"))
        self.fs.allow(self.dl)
        r = self.fs.add_rule(self.dl, "*.pdf", "Szamlak")
        self.assertTrue(r["target"].endswith("Szamlak"), r["target"])        # az eredeti írásmód marad (Windowson is)
        with self.assertRaises(SortError):
            self.fs.add_rule(self.dl, "*.pdf", "/etc")               # cél csak engedélyezett mappán belül

    def test_sentence_flow_with_approval_and_undo(self):
        self.touch("szamla1.pdf")
        self.touch("kep.jpg")
        r = self.a.handle(f"engedélyezd a fájlrendezést itt: {self.dl}")
        self.assertEqual(r.kind, "approval")
        self.a.handle("igen")
        r = self.a.handle(f"szabály: *.pdf a {self.dl} mappából → Szamlak")
        self.assertEqual(r.kind, "approval")
        self.a.handle("igen")
        self.assertIn("szamla1.pdf", self.a.handle("fájlrendezési terv").text)
        r = self.a.handle("rendezd el a fájlokat")
        self.assertEqual(r.kind, "approval")
        self.assertIn("törlés és felülírás nélkül", r.text)
        self.assertTrue(os.path.exists(os.path.join(self.dl, "szamla1.pdf")))     # jóváhagyás előtt nem mozdul
        r = self.a.handle("igen")
        self.assertIn("1 fájl áthelyezve", r.text)
        self.assertTrue(os.path.exists(os.path.join(self.dl, "Szamlak", "szamla1.pdf")))
        self.assertTrue(os.path.exists(os.path.join(self.dl, "kep.jpg")))
        run = r.text.split("futás: ")[1].split(")")[0]
        r = self.a.handle(f"vond vissza a {run} futást")
        self.assertEqual(r.kind, "approval")
        self.a.handle("igen")
        self.assertTrue(os.path.exists(os.path.join(self.dl, "szamla1.pdf")))

    def test_no_overwrite_and_no_delete(self):
        self.fs.allow(self.dl)
        self.fs.add_rule(self.dl, "*.pdf", "Szamlak")
        os.makedirs(os.path.join(self.dl, "Szamlak"))
        open(os.path.join(self.dl, "Szamlak", "a.pdf"), "w").write("régi")
        self.touch("a.pdf", "új")
        r = self.fs.apply()
        self.assertEqual(r["moved"], 1)
        self.assertEqual(open(os.path.join(self.dl, "Szamlak", "a.pdf")).read(), "régi")
        self.assertEqual(open(os.path.join(self.dl, "Szamlak", "a (2).pdf")).read(), "új")

    def test_limit_per_run(self):
        self.fs.allow(self.dl)
        self.fs.add_rule(self.dl, "*.txt", "Txt")
        for i in range(MAX_PER_RUN + 7):
            self.touch(f"f{i:03d}.txt")
        r = self.fs.apply()
        self.assertEqual(r["moved"], MAX_PER_RUN)
        self.assertEqual(r["more"], 7)

    def test_hidden_and_symlink_skipped(self):
        self.fs.allow(self.dl)
        self.fs.add_rule(self.dl, "*", "Minden")
        self.touch(".rejtett")
        self.touch("desktop.ini")
        target = self.touch("valodi.txt")
        try:
            os.symlink(target, os.path.join(self.dl, "link.txt"))
        except (OSError, NotImplementedError):
            pass
        moved = {os.path.basename(m["src"]) for m in self.fs.plan()["moves"]}
        self.assertEqual(moved, {"valodi.txt"})

    def test_auto_rule_runs_in_background_and_notifies(self):
        notes = []
        self.fs.notify = lambda *a: notes.append(a)
        self.fs.allow(self.dl)
        self.fs.add_rule(self.dl, "*.pdf", "Szamlak", auto=False)
        self.touch("x.pdf")
        self.assertEqual(self.fs.auto_run()["moved"], 0)            # nem önműködő szabály: a háttér nem nyúl hozzá
        self.fs.add_rule(self.dl, "*.csv", "Tabla", auto=True)
        self.touch("y.csv")
        r = self.fs.auto_run()
        self.assertEqual(r["moved"], 1)
        self.assertTrue(os.path.exists(os.path.join(self.dl, "x.pdf")))
        self.assertIn("vond vissza", notes[0][3])

    def test_confirm_levels(self):
        p = self.a.perms
        for t in ("files.allow", "files.rule_add", "files.apply", "files.undo"):
            self.assertEqual(p.describe(t)["level"], 3, t)


if __name__ == "__main__":
    unittest.main()


class WindowsPathRuleTests(unittest.TestCase):
    def test_appdata_like_folder_refused(self):
        a, _, _, _ = make()
        d = os.path.join(tempfile.mkdtemp(), "AppData", "Local", "x")
        os.makedirs(d)
        with self.assertRaises(SortError):
            a.toolbox.filesort.allow(d)


class CaseInsensitivePathTests(unittest.TestCase):
    """Windows-viselkedés szimulálva: az összehasonlítás kis/nagybetű-független, a tárolt útvonal eredeti írásmódú."""
    def test_windows_like_case_rules(self):
        from alfred import filesort
        orig = filesort._key
        filesort._key = lambda p: p.lower()
        try:
            a, _, _, _ = make()
            fs = a.toolbox.filesort
            root = testdir(self)
            dl = os.path.join(root, "Letoltesek")
            os.makedirs(dl)
            fs.allow(dl)
            self.assertEqual(len(fs.roots()), 1)
            self.assertTrue(fs._inside(dl.swapcase()))                          # más betűmérettel is ugyanaz a mappa
            r = fs.add_rule(dl, "*.pdf", "Szamlak")
            self.assertTrue(r["target"].endswith("Szamlak"))
            open(os.path.join(dl, "a.pdf"), "w").write("x")
            res = fs.apply(dl)
            # a TÉNYLEGES mappanév a listából (Windowson az isdir("szamlak") a „Szamlak”-ra is igaz)
            names = [n for n in os.listdir(dl) if os.path.isdir(os.path.join(dl, n))]
            self.assertEqual(names, ["Szamlak"])
        finally:
            filesort._key = orig
