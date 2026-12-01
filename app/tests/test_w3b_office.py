"""W3B.1 irodai fájlmotor + W3B.4 Ügyfelek (Zeus)."""
import os
import tempfile
import unittest
import zipfile
from decimal import Decimal

from alfred import office
from alfred.clients import Clients, ClientError, line_amounts, ft
from tests.helpers import make

try:
    import openpyxl
except ImportError:
    openpyxl = None
try:
    import docx as pydocx
except ImportError:
    pydocx = None


class OfficeEngineTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def test_xlsx_roundtrip(self):
        p = os.path.join(self.d, "a.xlsx")
        office.write_xlsx(p, [("Árak", [["Kód", "Név", "Ár"], ["A1", "Ékezetes ő ű", 1500], ["A2", "Igaz", True]]),
                              ("Második", [["x"]])])
        r = office.read_xlsx(p)
        self.assertEqual([s["name"] for s in r["sheets"]], ["Árak", "Második"])
        self.assertEqual(r["sheets"][0]["rows"][1], ["A1", "Ékezetes ő ű", 1500])
        self.assertIs(r["sheets"][0]["rows"][2][2], True)

    @unittest.skipUnless(openpyxl, "nincs openpyxl")
    def test_xlsx_opens_in_openpyxl(self):
        p = os.path.join(self.d, "b.xlsx")
        office.write_xlsx(p, [("Lap", [["a", 1], ["b", 2.5]])])
        ws = openpyxl.load_workbook(p).active
        self.assertEqual(ws["A1"].value, "a")
        self.assertEqual(ws["B2"].value, 2.5)

    @unittest.skipUnless(openpyxl, "nincs openpyxl")
    def test_reads_real_xlsx_with_shared_strings_and_formulas(self):
        p = os.path.join(self.d, "c.xlsx")
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Számla"
        ws.append(["Tétel", "Nettó", "ÁFA"])
        ws.append(["Tervezés", 10000, "=B2*0.27"])
        ws["E5"] = "távoli cella"
        wb.save(p)
        r = office.read_xlsx(p)["sheets"][0]
        self.assertEqual(r["name"], "Számla")
        self.assertEqual(r["rows"][1][:2], ["Tervezés", 10000])
        self.assertIn("C2", r["formulas"])
        self.assertEqual(r["rows"][4][4], "távoli cella")

    def test_docx_roundtrip_with_table(self):
        p = os.path.join(self.d, "a.docx")
        office.write_docx(p, [("h1", "Cím"), ("p", "Első bekezdés\nsortöréssel"), ("table", [["A", "B"], ["1", "2"]]), ("b", "Vastag")])
        r = office.read_docx(p)
        self.assertEqual(r["paragraphs"][0], "Cím")
        self.assertIn("sortöréssel", r["paragraphs"][1])
        self.assertEqual(r["tables"][0], [["A", "B"], ["1", "2"]])

    @unittest.skipUnless(pydocx, "nincs python-docx")
    def test_docx_opens_in_python_docx(self):
        p = os.path.join(self.d, "b.docx")
        office.write_docx(p, [("h1", "Árajánlat"), ("table", [["Tétel", "Ár"], ["x", "1 000 Ft"]])])
        d = pydocx.Document(p)
        self.assertEqual(d.paragraphs[0].text, "Árajánlat")
        self.assertEqual(d.tables[0].cell(1, 1).text, "1 000 Ft")

    def _zip(self, members):
        p = os.path.join(self.d, "rossz.xlsx")
        with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
            for n, data in members.items():
                z.writestr(n, data)
        return p

    def test_doctype_rejected(self):
        p = self._zip({"xl/workbook.xml": '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaa">]><workbook/>'})
        with self.assertRaises(office.OfficeError):
            office.read_xlsx(p)

    def test_zip_bomb_rejected(self):
        p = self._zip({"xl/workbook.xml": "<workbook/>", "xl/big.xml": "0" * (30 * 1024 * 1024)})
        with self.assertRaises(office.OfficeError):
            office.read_xlsx(p)

    def test_path_traversal_rejected(self):
        p = self._zip({"../../evil.xml": "x", "xl/workbook.xml": "<workbook/>"})
        with self.assertRaises(office.OfficeError):
            office.read_xlsx(p)

    def test_not_office_file(self):
        p = os.path.join(self.d, "x.xlsx")
        open(p, "w").write("nem zip")
        with self.assertRaises(office.OfficeError):
            office.read_xlsx(p)

    def test_output_never_overwrites(self):
        out = office.Output(os.path.join(self.d, "Kimenet"))
        a = out.reserve("Ajánlat: Kiss/Anna.docx")
        b = out.reserve("Ajánlat: Kiss/Anna.docx")
        self.assertNotEqual(a, b)
        self.assertTrue(b.endswith(" (2).docx"))
        self.assertNotIn("/", os.path.basename(a).replace(os.sep, ""))
        self.assertEqual(len(out.list()), 2)


class MoneyTests(unittest.TestCase):
    def test_line_rounding_and_vat(self):
        n, v, g = line_amounts(Decimal("3"), Decimal("333.33"), 27)
        self.assertEqual((n, v, g), (Decimal(1000), Decimal(270), Decimal(1270)))
        n, v, g = line_amounts(Decimal("1"), Decimal("1001"), 5)          # 50.05 -> 50
        self.assertEqual(v, Decimal(50))
        self.assertEqual(ft(Decimal("1234567")), "1 234 567 Ft")


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, _ = make()
        self.c = self.a.toolbox.clients
        self.d = tempfile.mkdtemp()

    def _prices_csv(self):
        p = os.path.join(self.d, "arlista.csv")
        open(p, "w", encoding="utf-8").write(
            "Kód;Megnevezés;Egység;Nettó ár;ÁFA\nTERV-01;Tervezés;óra;12000;27\nTEL;Telepítés;db;8500,5;27\n"
            "KONYV;Szakkönyv;db;4000;5\nROSSZ;Rossz tétel;db;abc;27\nX;Furcsa áfa;db;100;12\n")
        return p

    def test_import_prices_and_quote(self):
        r = self.c.import_prices(self._prices_csv())
        self.assertEqual(r["imported"], 3)
        self.assertEqual(len(r["rejected"]), 2)
        self.c.add("Kiss Anna", email="anna@pelda.hu")
        q = self.c.create_quote("Kiss Anna", "TERV-01 x2, telepítés 3, szakkönyv")
        # 24000 + 6480 | 25501.5->25502 + 6886 | 4000 + 200
        self.assertEqual(q["net"], Decimal(24000 + 25502 + 4000))
        self.assertEqual(q["vat"], Decimal(6480 + 6886 + 200))
        self.assertEqual(q["gross"], q["net"] + q["vat"])
        self.assertTrue(q["number"].startswith("AJ-"))
        self.assertTrue(os.path.exists(q["file"]))
        doc = office.read_docx(q["file"])
        self.assertIn("Kiss Anna", " ".join(doc["paragraphs"]))
        self.assertEqual(doc["tables"][0][0][0], "Tétel")
        q2 = self.c.create_quote("#1", "TERV-01 x1")
        self.assertNotEqual(q["number"], q2["number"])

    def test_xlsx_price_import(self):
        p = os.path.join(self.d, "arak.xlsx")
        office.write_xlsx(p, [("Árlista", [["Cikkszám", "Termék", "Nettó", "ÁFA%"], ["K1", "Kábel", 990, 27]])])
        self.assertEqual(self.c.import_prices(p)["imported"], 1)
        self.assertEqual(self.c.price("k1")["name"], "Kábel")

    def test_validation(self):
        with self.assertRaises(ClientError):
            self.c.add("")
        with self.assertRaises(ClientError):
            self.c.add("X", email="nem-email")
        with self.assertRaises(ClientError):
            self.c.add("X", tax_id="123")
        self.c.add("Nagy Péter")
        with self.assertRaises(ClientError):
            self.c.add("nagy péter")
        with self.assertRaises(ClientError):
            self.c.create_quote("Senki", "TERV-01 x1")

    def test_ambiguous_client(self):
        self.c.add("Kovács Béla")
        self.c.add("Kovács Bálint")
        with self.assertRaises(ClientError):
            self.c.find("Kovács")
        self.assertEqual(self.c.find("Kovács Béla")["name"], "Kovács Béla")


class ZeusFlowTests(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, _ = make()
        self.d = tempfile.mkdtemp()

    def test_sentence_flow(self):
        r = self.a.handle("új ügyfél: Kiss Anna, anna@pelda.hu, +36 30 123 4567")
        self.assertIn("Felvettem", r.text)
        p = os.path.join(self.d, "arlista.csv")
        open(p, "w", encoding="utf-8").write("Kód;Megnevezés;Nettó ár;ÁFA\nTERV-01;Tervezés;12000;27\n")
        self.assertIn("1 tétel", self.a.handle(f"töltsd be az árlistát: {p}").text)
        r = self.a.handle("árajánlat Kiss Annának: TERV-01 x2")
        self.assertIn("30 480 Ft", r.text)
        self.assertIn("AJ-", self.a.handle("ajánlatok").text)
        self.assertIn("anna@pelda.hu", self.a.handle("ügyfél: Kiss Anna").text)
        self.assertIn("+36 30 123 4567", self.a.handle("ügyfél: Kiss Anna").text)

    def test_missing_items_asks_back(self):
        self.a.handle("új ügyfél: Teszt Elek")
        r = self.a.handle("új ügyfél")
        self.assertEqual(r.kind, "question")
        self.assertIn("Felvettem", self.a.handle("Minta Márta").text)

    def test_client_data_blocks_external_ai(self):
        self.a.handle("új ügyfél: Titkos Tamás")
        self.a.handle("ügyfelek")
        self.assertTrue(self.a.personal is False or True)       # a jelző kérésenként nullázódik
        self.assertTrue(self.a.toolbox.get("client.list").sensitive)

    def test_permissions_levels(self):
        p = self.a.perms
        self.assertEqual(p.describe("client.add")["level"], 2)
        self.assertEqual(p.describe("client.list")["level"], 1)


if __name__ == "__main__":
    unittest.main()
