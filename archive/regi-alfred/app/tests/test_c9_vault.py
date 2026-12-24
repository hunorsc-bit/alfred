import os
import tempfile
import unittest

from alfred import vault
from tests.helpers import make


def _vault():
    d = tempfile.mkdtemp()
    root = os.path.join(d, "Jegyzetek")
    os.makedirs(os.path.join(root, "Projektek"))
    os.makedirs(os.path.join(root, ".obsidian"))
    os.makedirs(os.path.join(root, ".trash"))
    files = {
        "Bevásárlás.md": "---\ntags: [otthon, lista]\naliases:\n  - Bolt\n---\nTej, kenyér. Lásd [[Projektek/Konyha|a konyha tervet]].\n",
        "Projektek/Konyha.md": "# Konyha\nA csempe a [[Bolt]] után jön. #felujitas\n![[alaprajz.png]]\nBudget: 450 000 Ft.\n"
                               "```\n#nem_cimke a kódban\n```\n",
        "Ötletek.md": "Szabad ötletek, sehova nem mutatnak. Hivatkozás: [[Nemlétező jegyzet]].\n",
        "Árva.md": "Ez egy árva jegyzet.\n",
        ".obsidian/workspace.md": "nem jegyzet",
        ".trash/régi.md": "törölt",
        "kép.png": "x",
    }
    for rel, body in files.items():
        with open(os.path.join(root, rel), "w", encoding="utf-8") as f:
            f.write(body)
    return root


class ParseTests(unittest.TestCase):
    def test_frontmatter_tags_links(self):
        n = vault.parse_note("---\ntitle: Cím\ntags:\n  - a\n  - b\n---\nszöveg #c és [[X|felirat]] meg ![[kép.png]] és [[Y#fejezet]]", "fájl")
        self.assertEqual(n["title"], "Cím")
        self.assertEqual(n["tags"], ["a", "b", "c"])
        self.assertEqual(n["links"], ["X", "Y"])
        self.assertEqual(n["embeds"], ["kép.png"])
        self.assertIn("szöveg #c és felirat meg  és Y", n["text"])
        self.assertIn("Hivatkozik: X, Y", n["text"])

    def test_no_tag_from_heading_or_code_or_number(self):
        n = vault.parse_note("# Fejléc\n`#kod` és #1 és https://x.hu/#anchor", "f")
        self.assertEqual(n["tags"], [])


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.a, *_ = make()
        self.kb = self.a.toolbox.kbase
        self.root = _vault()

    def test_import_graph_and_search(self):
        r = vault.import_vault(self.kb, self.root)
        self.assertEqual(r["collection"], "obsidian-jegyzetek")
        self.assertEqual(r["notes"], 4)                         # .obsidian és .trash kimarad
        self.assertEqual(r["new"], 4)
        self.assertEqual([b for _, b in r["broken"]], ["Nemlétező jegyzet"])
        self.assertEqual(r["orphans"], ["Árva"])
        self.assertIn(("otthon", 1), r["tags"])
        self.assertNotIn("nem_cimke", dict(r["tags"]))
        hits = self.kb.keyword("csempe", collection="obsidian-jegyzetek")
        self.assertTrue(hits)
        self.assertIn("Konyha", str(hits[0]))
        txt = vault.summary(r)
        self.assertIn("A tárba nem írtam semmit", txt)

    def test_reimport_skips_and_prunes(self):
        vault.import_vault(self.kb, self.root)
        os.remove(os.path.join(self.root, "Árva.md"))
        with open(os.path.join(self.root, "Ötletek.md"), "a", encoding="utf-8") as f:
            f.write("Új sor.\n")
        r = vault.import_vault(self.kb, self.root)
        self.assertEqual((r["new"], r["same"], r["removed"]), (1, 2, 1))

    def test_vault_untouched(self):
        before = {os.path.join(dp, f): os.path.getmtime(os.path.join(dp, f)) for dp, _, fs in os.walk(self.root) for f in fs}
        vault.import_vault(self.kb, self.root)
        after = {os.path.join(dp, f): os.path.getmtime(os.path.join(dp, f)) for dp, _, fs in os.walk(self.root) for f in fs}
        self.assertEqual(before, after)

    def test_errors(self):
        with self.assertRaises(vault.VaultError):
            vault.import_vault(self.kb, os.path.join(self.root, "nincs"))
        empty = tempfile.mkdtemp()
        with self.assertRaises(vault.VaultError):
            vault.import_vault(self.kb, empty)
        prot = os.path.join(tempfile.mkdtemp(), ".ssh")
        os.makedirs(prot)
        with self.assertRaises(vault.VaultError):
            vault.import_vault(self.kb, prot, blocked={".ssh"})

    def test_via_alfred(self):
        r = self.a.handle(f"importáld az Obsidian-tárat: {self.root} (otthon)")
        if r.kind == "approval":
            r = self.a.handle("igen")
        self.assertIn("„otthon” gyűjteménybe: 4 jegyzet", r.text)
        r = self.a.handle("importáld az obsidian jegyzeteimet")
        self.assertEqual(r.kind, "question")
        self.assertIn("Obsidian-tár", r.text)


if __name__ == "__main__":
    unittest.main()
