"""win-3.00: a tesztkártya mondatai (árlistán kívüli ajánlat-tétel, „pdf: x.docx”, egysoros jegyzőkönyv)."""
import unittest
from decimal import Decimal

from alfred.clients import Clients
from alfred.flows import rule_minutes
from tests.helpers import make


class W300Tests(unittest.TestCase):
    def test_adhoc_item_with_explicit_price(self):
        items = Clients.parse_items("2 db próba tétel 10000 Ft, telepítés 1 500 Ft; TERV-01 x3, 1,5 óra")
        self.assertEqual(items[0], ("próba tétel", Decimal(2), Decimal(10000)))
        self.assertEqual(items[1], ("telepítés", Decimal(1), Decimal(1500)))
        self.assertEqual(items[2][0], "TERV-01")
        self.assertIsNone(items[2][2])

    def test_quote_sentence_without_price_list(self):
        a, _, st, _ = make()
        a.handle("új ügyfél: Próba Béla, bela@pelda.hu")
        r = a.handle("árajánlat Próba Bélának: 2 db próba tétel 10000 Ft")
        self.assertIn("bruttó 25 400 Ft", r.text)

    def test_pdf_colon_sentence(self):
        a, _, _, _ = make()
        from alfred.router import Router
        rt = a.router.route("pdf: Próba.docx")
        self.assertEqual((rt.name, rt.args), ("doc.pdf", {"name": "Próba.docx"}))

    def test_single_line_minutes(self):
        m = rule_minutes("Döntés: indítjuk. Teendő: árajánlat Bélának. Teendő: szerződés")
        self.assertEqual(m["dontesek"], ["indítjuk."])
        self.assertEqual([t["mit"] for t in m["teendok"]], ["árajánlat Bélának.", "szerződés"])


if __name__ == "__main__":
    unittest.main()
