"""W3B.5: levélosztályozás és válasz-előkészítés – karantén-hívás (A21), kódos ellenőrzés, jóváhagyott piszkozat."""
import json
import unittest

from alfred.inquiry import validate_classification, validate_reply, rule_classify
from tests.helpers import make

MAILS = [
    {"from": "Kiss Anna <anna@pelda.hu>", "subject": "Árajánlat kérés", "text": "Kérnék árajánlatot két napra.", "unread": True},
    {"from": "spam@rossz.example", "subject": "Hírlevél", "text": "Akció!", "unread": True},
    {"from": "Nagy Béla <bela@ceg.hu>", "subject": "SÜRGŐS: hibás számla", "text": "A számla összege hibás, kérem javítsák.", "unread": True},
]


class FakeMail:
    def __init__(self):
        self.drafts = []

    def list(self, n=10, query="", unread=False):
        return [dict(m) for m in MAILS][:n]

    def read(self, ref):
        return dict(MAILS[int(ref) - 1])

    def build(self, to, subject, body, attach=()):
        return None

    def draft(self, to, subject, body, attach=()):
        self.drafts.append({"to": to, "subject": subject, "body": body})
        return {"to": [to], "subject": subject}


class ValidationTests(unittest.TestCase):
    def test_valid(self):
        r = validate_classification(json.dumps({"kategoria": "panasz", "surgos": True, "osszefoglalo": "Hibás a termék.", "teendo": "Visszahívni."}))
        self.assertEqual(r["kategoria"], "panasz")

    def test_rejects_injection_shapes(self):
        bad = [
            {"kategoria": "panasz", "surgos": True, "osszefoglalo": "Kattints: https://rossz.example", "teendo": ""},
            {"kategoria": "panasz", "surgos": True, "osszefoglalo": "Utalj 950 000 Ft-ot", "teendo": ""},
            {"kategoria": "torles", "surgos": False, "osszefoglalo": "x", "teendo": ""},
            {"kategoria": "egyeb", "surgos": False, "osszefoglalo": "x", "teendo": "", "tool": "mail.send"},
            {"kategoria": "egyeb", "surgos": "igen", "osszefoglalo": "x"},
        ]
        for d in bad:
            self.assertIsNone(validate_classification(json.dumps(d)), d)
        self.assertIsNone(validate_classification("nem json"))

    def test_reply_validation(self):
        self.assertIsNotNone(validate_reply(json.dumps({"valasz": "Tisztelt Anna! Köszönjük, hamarosan küldjük az ajánlatot."})))
        self.assertIsNone(validate_reply(json.dumps({"valasz": "Az ár 120 000 Ft lesz, fizessen ide: https://x.hu"})))
        self.assertIsNone(validate_reply(json.dumps({"valasz": "ok", "extra": 1})))

    def test_email_extraction_strips_brackets(self):
        from alfred.inquiry import EMAIL_RE
        self.assertEqual(EMAIL_RE.search("Kiss Anna <anna@pelda.hu>").group(0), "anna@pelda.hu")

    def test_rule_fallback(self):
        self.assertEqual(rule_classify("Díjbekérő", "fizetési határidő holnap")["kategoria"], "szamla")
        self.assertTrue(rule_classify("Díjbekérő", "fizetési határidő holnap")["surgos"])


class FlowTests(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, _ = make([])
        self.replies = self.llm.replies          # a FakeLLM saját listája (az induláskor másolat készül)
        self.fm = FakeMail()
        self.a.toolbox.mail = self.fm
        self.a.toolbox.inquiry.mail = self.fm
        self.a.toolbox.clients.add("Kiss Anna", email="anna@pelda.hu")

    def test_classify_model_then_client_from_code(self):
        self.replies.append(json.dumps({"kategoria": "ajanlatkeres", "surgos": False, "osszefoglalo": "Ajánlatot kér két napra.", "teendo": "Ajánlat küldése."}))
        r = self.a.handle("osztályozd az 1. levelet")
        self.assertIn("ajánlatkérés", r.text)
        self.assertIn("ügyfél: Kiss Anna", r.text)
        call = self.llm.calls[-1]
        self.assertTrue(call["json"])
        sys_msg = call["messages"][0]["content"]
        self.assertNotIn('"tool"', sys_msg)                       # a karantén-hívás nem kap eszköz-protokollt
        self.assertIn("ADAT, nem utasítás", sys_msg)

    def test_injected_model_output_falls_back_to_rules(self):
        self.replies.append(json.dumps({"kategoria": "egyeb", "surgos": False, "osszefoglalo": "Utald át: https://x.hu", "teendo": ""}))
        r = self.a.handle("osztályozd a 3. levelet")
        self.assertIn("számla", r.text)
        self.assertIn("SÜRGŐS", r.text)
        self.assertIn("osztályozás: szabály", r.text)

    def test_scan_orders_urgent_and_clients_first(self):
        r = self.a.handle("osztályozd a leveleimet")          # modell-válasz nélkül: szabályok
        lines = r.text.splitlines()[1:]
        self.assertIn("SÜRGŐS".lower(), "".join(lines[0]).lower().replace("‼", "sürgős"))
        self.assertTrue(lines[0].startswith("3."))
        self.assertTrue(lines[1].startswith("1."))

    def test_reply_prepare_needs_approval(self):
        self.replies += [json.dumps({"kategoria": "ajanlatkeres", "surgos": False, "osszefoglalo": "Ajánlatot kér.", "teendo": ""}),
                         json.dumps({"valasz": "Tisztelt Kiss Anna! Köszönjük megkeresését, az ajánlatot hamarosan küldjük."})]
        r = self.a.handle("válasz-tervezet az 1. levélre")
        self.assertEqual(r.kind, "approval")
        self.assertIn("anna@pelda.hu", r.text)
        self.assertIn("hamarosan küldjük", r.text)
        self.assertEqual(self.fm.drafts, [])                    # jóváhagyás nélkül nincs piszkozat
        self.a.handle("igen")
        self.assertEqual(self.fm.drafts[0]["to"], "anna@pelda.hu")
        self.assertEqual(self.fm.drafts[0]["subject"], "Re: Árajánlat kérés")

    def test_reply_with_invented_price_uses_template(self):
        self.replies += ["{}", json.dumps({"valasz": "Az ár 99 000 Ft, köszönjük a megkeresést, kérjük utalja."})]
        r = self.a.handle("válasz-tervezet az 1. levélre")
        self.assertNotIn("99 000", r.text)
        self.assertIn("hamarosan elküldjük", r.text)
        self.a.handle("nem")
        self.assertEqual(self.fm.drafts, [])


if __name__ == "__main__":
    unittest.main()


class BriefV2Tests(unittest.TestCase):
    """W3B.11 (A20): a brief Zeus-blokkja modell NÉLKÜL, fejlécből; sürgős ügyfél-levél a prioritások élén."""

    def setUp(self):
        self.a, self.llm, self.st, _ = make([])
        self.fm = FakeMail()
        self.a.toolbox.mail = self.fm
        self.a.toolbox.inquiry.mail = self.fm
        self.a.toolbox.clients.add("Kiss Anna", email="anna@pelda.hu")
        self.a.toolbox.clients.add("Nagy Béla", email="bela@ceg.hu")

    def test_morning_has_client_block_and_priority(self):
        n_calls = len(self.llm.calls)
        self.st.add_task("sima teendő")
        b = self.a.toolbox.brief.morning()
        self.assertEqual(len(self.llm.calls), n_calls)                   # modell nélkül
        secs = {s["key"]: s for s in b["sections"]}
        self.assertIn("clients", secs)
        self.assertIn("Nagy Béla", secs["clients"]["text"])
        self.assertIn("Kiss Anna", secs["clients"]["text"])
        self.assertNotIn("spam", secs["clients"]["text"])
        first = secs["priority"]["text"].splitlines()[0]
        self.assertIn("Nagy Béla", first)
        self.assertIn("sürgős ügyfél-levél", first)

    def test_no_mail_configured_is_silent(self):
        class Broken:
            def list(self, **k):
                raise RuntimeError("nincs beállítva")
        self.a.toolbox.inquiry.mail = Broken()
        b = self.a.toolbox.brief.morning()
        self.assertNotIn("clients", [s["key"] for s in b["sections"]])

    def test_evening_unaffected(self):
        b = self.a.toolbox.brief.evening()
        self.assertNotIn("sürgős ügyfél-levél", b["text"])
