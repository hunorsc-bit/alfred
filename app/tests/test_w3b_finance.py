"""W3B.6: Pénz (Gecko) és számlák (Athena) – kódos ellenőrzés, jóváhagyás, emlékeztető, brief."""
import os
import tempfile
import unittest
from datetime import datetime, timedelta
from decimal import Decimal

from alfred.finance import check_tax_id, check_iban, check_hu_account, parse_invoice, check_invoice, FinanceError
from tests.helpers import make


def tax(base7="1234567", kind="2", county="42"):
    d = [int(c) for c in base7]
    s = sum(a * b for a, b in zip(d, (9, 7, 3, 1, 9, 7, 3)))
    return f"{base7}{(10 - s % 10) % 10}-{kind}-{county}"


GOOD_TAX = tax()
INVOICE = f"""SZÁMLA
Számlaszám: NY-2026-450
Eladó: Nyomda Minta Kft.
Adószám: {GOOD_TAX}
Bankszámla: 11773016-11111018-00000000
Számla kelte: 2026.11.25
Fizetési határidő: 2026.12.05
Nettó összesen: 18 000 Ft
ÁFA (27%): 4 860 Ft
Bruttó fizetendő: 22 860 Ft
"""


class CheckTests(unittest.TestCase):
    def test_tax_id(self):
        self.assertTrue(check_tax_id(GOOD_TAX))
        bad = GOOD_TAX[:7] + str((int(GOOD_TAX[7]) + 1) % 10) + GOOD_TAX[8:]
        self.assertFalse(check_tax_id(bad))
        self.assertFalse(check_tax_id("123"))

    def test_iban_and_account(self):
        self.assertTrue(check_iban("HU42 1177 3016 1111 1018 0000 0000"))
        self.assertFalse(check_iban("HU43 1177 3016 1111 1018 0000 0000"))
        self.assertTrue(check_hu_account("11773016-11111018-00000000"))
        self.assertFalse(check_hu_account("11773016-11111019-00000000"))

    def test_parse_and_check(self):
        f = parse_invoice(INVOICE)
        self.assertEqual(f["number"], "NY-2026-450")
        self.assertEqual(f["partner"], "Nyomda Minta Kft.")
        self.assertEqual((f["net"], f["vat"], f["gross"]), (Decimal(18000), Decimal(4860), Decimal(22860)))
        self.assertEqual(f["due"], "2026-12-05")
        levels = [lv for lv, _ in check_invoice(f)]
        self.assertNotIn("fail", levels)

    def test_wrong_gross_detected(self):
        f = parse_invoice(INVOICE.replace("22 860 Ft", "23 760 Ft"))
        self.assertIn("fail", [lv for lv, _ in check_invoice(f)])


class FlowTests(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, self.clock = make()
        self.d = tempfile.mkdtemp()
        self.p = os.path.join(self.d, "szamla.txt")
        open(self.p, "w", encoding="utf-8").write(INVOICE)

    def test_register_needs_approval_creates_reminder(self):
        r = self.a.handle(f"vedd fel a számlát: {self.p}")
        self.assertEqual(r.kind, "approval")
        self.assertIn("22 860 Ft", r.text)
        self.assertIn("adószám ellenőrző jegye rendben", r.text)
        self.assertEqual(self.a.toolbox.finance.invoices(), [])
        r = self.a.handle("igen")
        self.assertIn("Nyilvántartásba vettem", r.text)
        inv = self.a.toolbox.finance.invoices()
        self.assertEqual(len(inv), 1)
        evs = self.st.list_events(datetime(2026, 1, 1), datetime(2027, 12, 31))
        self.assertTrue(any("Számla esedékes" in e["title"] for e in evs))
        r = self.a.handle(f"vedd fel a számlát: {self.p}")          # duplikátum
        self.a.handle("igen") if r.kind == "approval" else None
        self.assertEqual(len(self.a.toolbox.finance.invoices()), 1)

    def test_bad_invoice_refused(self):
        bad = os.path.join(self.d, "rossz.txt")
        open(bad, "w", encoding="utf-8").write(INVOICE.replace("22 860 Ft", "23 760 Ft"))
        r = self.a.handle(f"ellenőrizd a számlát: {bad}")
        self.assertIn("✗ nettó + ÁFA ≠ bruttó", r.text)
        with self.assertRaises(FinanceError):
            self.a.toolbox.finance.register(bad)

    def test_financial_ops_always_approval(self):
        p = self.a.perms
        for t in ("kassza.add", "invoice.register", "invoice.paid"):
            self.assertEqual(p.describe(t)["level"], 3, t)
        for t in ("kassza.month", "invoice.list", "invoice.due"):
            self.assertEqual(p.describe(t)["level"], 1, t)
            self.assertTrue(self.a.toolbox.get(t).sensitive)

    def test_due_items_and_brief(self):
        fin = self.a.toolbox.finance
        fin.register(self.p)
        fin.clock = lambda: datetime(2026, 12, 7, 8, 0)
        items = fin.due_items()
        self.assertTrue(items[0]["late"])
        self.assertNotIn("gross", items[0])                         # összeg nincs a brief-forrásban (A20)
        self.a.toolbox.brief.clock = lambda: datetime(2026, 12, 7, 8, 0)
        b = self.a.toolbox.brief.morning(datetime(2026, 12, 7, 8, 0))
        pr = [s for s in b["sections"] if s["key"] == "priority"][0]["text"]
        self.assertIn("késedelmes számla", pr)
        self.assertNotIn("22 860", b["text"])

    def test_mark_paid_and_expense(self):
        fin = self.a.toolbox.finance
        r = fin.register(self.p, add_expense=True)
        self.assertEqual(r["expense"]["amount"], Decimal(22860))
        self.assertEqual(self.a.handle(f"kifizettem a {r['id']}. számlát").kind, "approval")
        self.a.handle("igen")
        self.assertEqual(fin.invoices()[0]["status"], "fizetve")

    def test_kassza_sentence(self):
        r = self.a.handle("kiadás 4500 Ft étterem vacsora")
        self.assertEqual(r.kind, "approval")
        self.a.handle("igen")
        r = self.a.handle("mennyit költöttem")
        self.assertIn("4 500 Ft", r.text)
        self.assertIn("étterem", r.text)


if __name__ == "__main__":
    unittest.main()
