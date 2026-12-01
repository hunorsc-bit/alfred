"""W3B.2–3: Iroda (Stark) – új fájlba, előnézet + jóváhagyás, képletes lap védelme, PDF, diasor."""
import hashlib
import os
import tempfile
import unittest

from alfred import office
from alfred.stark import StarkError
from tests.helpers import make

try:
    import openpyxl
except ImportError:
    openpyxl = None
try:
    import pptx
except ImportError:
    pptx = None


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


class StarkTests(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, _ = make()
        self.s = self.a.toolbox.stark
        self.out = self.a.toolbox.office_out.root

    def test_make_doc_from_text(self):
        r = self.a.handle("dokumentum Heti jelentés: # Összefoglaló\nMinden rendben.\n| Tétel | Állapot |\n|---|---|\n| Ajánlat | kész |")
        self.assertIn("Elkészült", r.text)
        p = r.text.split("Elkészült: ")[1].strip()
        d = office.read_docx(p)
        self.assertEqual(d["paragraphs"][0], "Heti jelentés")
        self.assertEqual(d["tables"][0], [["Tétel", "Állapot"], ["Ajánlat", "kész"]])

    def test_template_fill(self):
        tpl_dir = self.s.templates
        os.makedirs(tpl_dir, exist_ok=True)
        office.write_docx(os.path.join(tpl_dir, "megbízás.docx"), [("h1", "Megbízás"), ("p", "Megbízó: {{név}}, összeg: {{ összeg }}")])
        r = self.a.handle("töltsd ki a megbízás sablont: név=Kiss Anna; összeg=120 000 Ft")
        self.assertIn("Kitöltve", r.text)
        p = r.text.split("Kitöltve: ")[1].strip()
        self.assertIn("Megbízó: Kiss Anna, összeg: 120 000 Ft", office.read_docx(p)["paragraphs"][1])
        with self.assertRaises(StarkError):
            self.s.fill("megbízás", {"név": "x"})                      # hiányzó mező

    def test_edit_needs_preview_and_approval_and_keeps_original(self):
        src = os.path.join(self.out, "szerződés.docx")
        office.write_docx(src, [("p", "Érvényes 2025. december 31-ig."), ("p", "Kelt: 2025.")])
        before = sha(src)
        r = self.a.handle("cseréld a szerződés.docx-ben: 2025 → 2026")
        self.assertEqual(r.kind, "approval")
        self.assertIn("2 előfordulás", r.text)
        self.assertIn("eredeti változatlan", r.text)
        self.assertEqual(len(os.listdir(self.out)), 1)                 # jóváhagyás előtt nincs új fájl
        r = self.a.handle("igen")
        self.assertIn("2 helyen", r.text)
        self.assertEqual(sha(src), before)                            # az eredeti nem változott
        new = [f for f in os.listdir(self.out) if "szerkesztett" in f][0]
        self.assertIn("2026", office.read_docx(os.path.join(self.out, new))["paragraphs"][0])

    def test_confirm_tools_cannot_be_loosened(self):
        from alfred.permissions import PermissionError_
        self.assertEqual(self.a.perms.describe("doc.edit")["level"], 3)
        with self.assertRaises(PermissionError_):
            self.a.perms.set_rule("doc.edit", "allow")

    def test_sheet_update_and_sort(self):
        src = os.path.join(self.out, "árak.xlsx")
        office.write_xlsx(src, [("Árlista", [["Név", "Nettó"], ["B termék", 300], ["A termék", 1500], ["Üres", None], ["C", 50]])])
        r = self.a.handle("árak.xlsx B3 legyen 1600")
        self.assertEqual(r.kind, "approval")
        self.assertIn("1500 → 1600", r.text)
        self.a.handle("igen")
        upd = [f for f in os.listdir(self.out) if "frissítve" in f][0]
        self.assertEqual(office.read_xlsx(os.path.join(self.out, upd))["sheets"][0]["rows"][2][1], 1600)
        r = self.a.handle("rendezd az árak.xlsx Nettó szerint csökkenő")
        self.assertEqual(r.kind, "approval")
        self.a.handle("igen")
        srt = [f for f in os.listdir(self.out) if "rendezve" in f][0]
        rows = office.read_xlsx(os.path.join(self.out, srt))["sheets"][0]["rows"]
        self.assertEqual([r[0] for r in rows], ["Név", "A termék", "B termék", "C", "Üres"])

    @unittest.skipUnless(openpyxl, "nincs openpyxl")
    def test_formula_workbook_refused(self):
        src = os.path.join(self.out, "képletes.xlsx")
        wb = openpyxl.Workbook()
        wb.active.append(["a", 1, "=B1*2"])
        wb.save(src)
        r = self.a.handle("képletes.xlsx B1 legyen 5")
        self.assertIn("képlet", r.text)
        self.assertNotEqual(r.kind, "approval")
        with self.assertRaises(StarkError):
            self.s.sort_sheet("képletes.xlsx", "B")

    def test_blocked_dirs(self):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, ".SSH"))
        p = os.path.join(d, ".SSH", "kulcs.docx")
        office.write_docx(p, [("p", "x")])
        with self.assertRaises(StarkError):
            self.s.resolve(p)

    def test_pdf_from_docx(self):
        kind, _ = office.find_pdf_engine()
        if not kind:
            self.skipTest("nincs PDF-motor")
        office.write_docx(os.path.join(self.out, "ajánlat.docx"), [("h1", "Árajánlat"), ("table", [["Tétel", "Ár"], ["x", "1 000 Ft"]])])
        r = self.a.handle("pdf az ajánlat.docx")
        self.assertIn("PDF elkészült", r.text)
        pdf = [f for f in os.listdir(self.out) if f.endswith(".pdf")][0]
        self.assertTrue(open(os.path.join(self.out, pdf), "rb").read(5).startswith(b"%PDF"))

    def test_deck(self):
        r = self.a.handle("diasor Negyedéves riport: Eredmények: bevétel nőtt; két új ügyfél | Teendők: számlák")
        self.assertIn("Diasor elkészült", r.text)
        p = r.text.split(": ", 1)[1].strip()
        self.assertTrue(p.endswith(".pptx"))
        if pptx:
            pr = pptx.Presentation(p)
            self.assertEqual(len(pr.slides), 3)
            texts = [sh.text_frame.text for sh in pr.slides[1].shapes]
            self.assertIn("Eredmények", texts)

    def test_parse_slides_markdown(self):
        s = self.s.parse_slides("# Első\n- egy\n- kettő\n# Második\n- három")
        self.assertEqual(s, [("Első", ["egy", "kettő"]), ("Második", ["három"])])


if __name__ == "__main__":
    unittest.main()
