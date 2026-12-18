"""7.1-C4: Stark – kimutatás (xlsx.pivot) és diagram (xlsx.chart); az eredeti fájl változatlan, az eredmény új XLSX."""
import os
import unittest
import zipfile
import xml.etree.ElementTree as ET

from alfred import office
from alfred import xlsxplus as X
from alfred.roster import BY_ID, owner_of
from alfred.router_w50 import w50_rules
from alfred.text import fold
from tests.helpers import make

ROWS = [["Beszállító", "Termék", "Hónap", "Nettó"],
        ["Fémker Kft", "csavar", "jan", 100], ["Fémker Kft", "anya", "feb", "1 200,5 Ft"],
        ["Acél Bt", "csavar", "jan", 50], ["Acél Bt", "alátét", "jan", "n/a"], ["Fémker Kft", "csavar", "feb", 300]]


def _bytes(p):
    with open(p, "rb") as f:
        return f.read()


def route(t):
    return w50_rules(t, fold(t))


class Unit(unittest.TestCase):
    T = {"name": "x", "sheet": "A", "head": ROWS[0], "rows": [list(r) for r in ROWS[1:]]}

    def test_numbers(self):
        self.assertEqual(X.to_number("1 200,5 Ft"), 1200.5)
        self.assertEqual(X.to_number("1.200"), 1200)
        self.assertIsNone(X.to_number("A-100"))
        self.assertIsNone(X.to_number(True))
        self.assertEqual(X.to_number(7), 7)

    def test_pivot_sum_guesses_columns_and_skips_text(self):
        p = X.pivot(self.T)
        self.assertEqual(p["head"], ["Beszállító", "Összeg – Nettó"])
        self.assertEqual(p["rows"], [["Acél Bt", 50], ["Fémker Kft", 1600.5]])
        self.assertEqual(p["total"], ["Összesen", 1650.5])
        self.assertEqual(p["skipped"], 1)

    def test_pivot_avg_count_and_cols(self):
        self.assertEqual(X.pivot(self.T, "Termék", "Nettó", "avg")["rows"][1], ["csavar", 150])
        self.assertEqual(X.pivot(self.T, "Termék", agg="count")["total"], ["Összesen", 5])
        p = X.pivot(self.T, "Beszállító", "Nettó", "sum", "Hónap")
        self.assertEqual(p["head"], ["Beszállító", "jan", "feb", "Összesen"])
        self.assertEqual(p["rows"][1], ["Fémker Kft", 100, 1500.5, 1600.5])
        with self.assertRaises(X.XlsxError):
            X.pivot(self.T, "Nincsilyen")

    def test_series_merges_duplicates(self):
        s = X.series(self.T, "Termék", "Nettó")
        self.assertEqual(s["points"], [("csavar", 450), ("anya", 1200.5)])

    def test_chart_file_is_valid_ooxml(self):
        d = make()[0].toolbox.stark.out.root
        dst = X.write_chart_xlsx(os.path.join(d, "d.xlsx"), "Diagram", ["Termék", "Nettó"], [("csavar", 450), ("anya", 1200.5)],
                                 "pie", "Nettó Termék szerint")
        with zipfile.ZipFile(dst) as z:
            names = set(z.namelist())
            for n in ("xl/drawings/drawing1.xml", "xl/charts/chart1.xml", "xl/worksheets/_rels/sheet1.xml.rels"):
                self.assertIn(n, names)
            for n in names:
                if n.endswith((".xml", ".rels")):
                    ET.fromstring(z.read(n))               # minden rész jól formált XML
            c = z.read("xl/charts/chart1.xml").decode()
            self.assertIn("<c:pieChart>", c)
            self.assertEqual(c.count("<c:dPt>"), 2)                  # színezett körcikkek (LibreOffice-ban is látszik)
            self.assertIn("'Diagram'!$A$2:$A$3", c)
            self.assertIn('<drawing r:id="rId1"/>', z.read("xl/worksheets/sheet1.xml").decode())
            self.assertIn("drawingml.chart+xml", z.read("[Content_Types].xml").decode())
        self.assertEqual(office.read_xlsx(dst)["sheets"][0]["rows"][2], ["anya", 1200.5])


class Routing(unittest.TestCase):
    def test_sentences(self):
        r = route("készíts kimutatást az árak.xlsx-ből Termék szerint")
        self.assertEqual((r.name, r.args), ("xlsx.pivot", {"name": "árak.xlsx", "group": "Termék"}))
        r = route("kimutatás: C:\\Adat\\rendelések 2026.xlsx Beszállító szerint, érték: Nettó ár, átlag")
        self.assertEqual(r.args, {"name": "C:\\Adat\\rendelések 2026.xlsx", "value": "Nettó ár", "group": "Beszállító", "agg": "atlag"})
        r = route("készíts kördiagramot az árak.xlsx-ből")
        self.assertEqual((r.name, r.args), ("xlsx.chart", {"name": "árak.xlsx", "kind": "kor"}))
        r = route("diagram: árak.xlsx Termék szerint, érték: Nettó, vonal")
        self.assertEqual(r.args, {"name": "árak.xlsx", "value": "Nettó", "label": "Termék", "kind": "vonal"})

    def test_no_false_hits(self):
        for t in ("rendezd az árak.xlsx Nettó szerint csökkenő", "diagramot rajzolj", "kimutatás", "árak.xlsx B3 legyen 1500"):
            r = route(t)
            self.assertFalse(r and r.name.startswith("xlsx."), t)

    def test_owner_and_limit(self):
        self.assertEqual(owner_of("xlsx.pivot"), "stark")
        self.assertIn("xlsx.chart", BY_ID["stark"].tools)
        self.assertLessEqual(len(BY_ID["stark"].tools), 15)


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.a = make()[0]
        self.root = self.a.toolbox.stark.out.root
        self.src = os.path.join(self.root, "rendelések.xlsx")
        office.write_xlsx(self.src, [("R", ROWS)])
        self.before = _bytes(self.src)

    def test_pivot_through_handle(self):
        r = self.a.handle("készíts kimutatást a rendelések.xlsx-ből Beszállító szerint")
        self.assertIn("Fémker Kft: 1 600.5", r.text)
        self.assertIn("1 sort kihagytam", r.text)
        out = [f for f in os.listdir(self.root) if "kimutatás" in f]
        self.assertEqual(len(out), 1)
        wb = office.read_xlsx(os.path.join(self.root, out[0]))
        self.assertEqual([s["name"] for s in wb["sheets"]], ["Kimutatás", "Adatok"])
        self.assertEqual(wb["sheets"][0]["rows"][-1], ["Összesen", 1650.5])
        self.assertEqual(_bytes(self.src), self.before)          # az eredeti változatlan

    def test_chart_through_handle_and_errors(self):
        r = self.a.handle("készíts vonaldiagramot a rendelések.xlsx-ből Termék szerint")
        self.assertIn("Vonaldiagram", r.text)
        self.assertTrue(any("vonaldiagram" in f for f in os.listdir(self.root)))
        r = self.a.handle("diagram: rendelések.xlsx Nincs szerint")
        self.assertIn("nincs ilyen", r.text)
        r = self.a.handle("kimutatás: nemletezo.xlsx")
        self.assertIn("nem találom", r.text)
        self.assertEqual(_bytes(self.src), self.before)


if __name__ == "__main__":
    unittest.main()
