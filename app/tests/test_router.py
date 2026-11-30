import json
import unittest

from alfred.llm import FakeLLM
from alfred.registry import AgentSpec
from alfred.router import Router
from tests.helpers import make, NOW, Clock

GOLDEN = [
    # (szöveg, kind, név)
    ("Emlékeztess holnap 9-kor, hogy hívjam fel Pétert", "intent", "reminder.add"),
    ("emlekeztes holnap reggel hogy vigyem el a szemetet", "intent", "reminder.add"),
    ("emlékeztess 15 perc múlva a tojásra", "intent", "reminder.add"),
    ("állíts be emlékeztetőt péntekre 10 órára: számla", "intent", "reminder.add"),
    ("mik az emlékeztetőim", "intent", "reminder.list"),
    ("emlékeztetők", "intent", "reminder.list"),
    ("Vegyél fel a naptárba hétfőn 14:00 fogorvos", "intent", "calendar.add"),
    ("írd be a naptáramba holnap 10-re: megbeszélés Annával", "intent", "calendar.add"),
    ("foglalj egy találkozót csütörtökön 16:30-ra", "intent", "calendar.add"),
    ("vegyel fel egy esemenyt november 25-en 18:00 vacsora", "intent", "calendar.add"),
    ("Mi van holnap a naptáramban?", "intent", "calendar.list"),
    ("mutasd a naptáramat", "intent", "calendar.list"),
    ("mi van ma a naptaramban", "intent", "calendar.list"),
    ("mikor van a következő találkozóm", "intent", "calendar.list"),
    ("Mit kell ma csinálnom?", "intent", "calendar.list"),
    ("jegyezd meg, hogy a wifi jelszó a hűtőn van", "intent", "note.add"),
    ("írj egy új jegyzetet: tej, kenyér, tojás", "intent", "note.add"),
    ("jegyezz fel valamit: könyv vásárlás", "intent", "note.add"),
    ("írd fel, hogy kedden orvoshoz kell menni", "intent", "note.add"),
    ("mutasd a jegyzeteimet", "intent", "note.list"),
    ("jegyzetek", "intent", "note.list"),
    ("új feladat: számla befizetése", "intent", "task.add"),
    ("vegyél fel egy feladatot: autó szerviz", "intent", "task.add"),
    ("mik a teendőim", "intent", "task.list"),
    ("feladatok", "intent", "task.list"),
    ("a 3-as feladat kész", "intent", "task.done"),
    ("töröld az 5. eseményt", "intent", "calendar.delete"),
    ("töröld a 2-es jegyzetet", "intent", "note.delete"),
    ("hozz létre egy új ügynököt", "intent", "agent.create"),
    ("szeretnék egy új ügynököt", "intent", "agent.create"),
    ("milyen ügynökök vannak", "intent", "agent.list"),
    ("töröld a recept ügynököt", "intent", "agent.delete"),
    ("/feladatok", "command", "feladatok"),
    ("/sugo", "command", "sugo"),
    ("segítség", "command", "help"),
    ("viszlát", "command", "exit"),
    # a fejlesztés közben utólag felfedezett, külön "held-out" esetek
    ("Kérlek jegyezd fel, hogy holnap hozzak tejet", "intent", "note.add"),
    ("Szólj nekem fél óra múlva hogy vegyem ki a sütit", "intent", "reminder.add"),
    ("Mi lesz a heti programom?", "intent", "calendar.list"),
    ("tedd be a naptárba pénteken 18:00 mozi", "intent", "calendar.add"),
    ("írd be a feladatok közé hogy mosogatás", "intent", "task.add"),
    ("kérek egy emlékeztetőt holnap reggelre: gyógyszer", "intent", "reminder.add"),
    ("mit jegyeztem fel tegnap", "intent", "note.list"),
    ("Hány óra van?", "command", "ido"),
    ("Ki volt Petőfi Sándor?", "chat", ""),
    ("Szia, hogy vagy?", "chat", ""),
    ("Mi a főváros Franciaországban?", "chat", ""),
    ("mesélj egy viccet", "chat", ""),
    ("hány órakor kel fel a nap?", "chat", ""),
]


class RouterGolden(unittest.TestCase):
    def setUp(self):
        a, llm, store, clock = make()
        self.router = Router(a.registry, None, clock)

    def test_golden_accuracy(self):
        bad = []
        for text, kind, name in GOLDEN:
            r = self.router.route(text)
            if (r.kind, r.name) != (kind, name):
                bad.append((text, kind, name, r.kind, r.name))
        acc = 1 - len(bad) / len(GOLDEN)
        print(f"\n[router] pontosság: {acc:.0%} ({len(GOLDEN) - len(bad)}/{len(GOLDEN)})")
        for b in bad:
            print("   ELTÉRÉS:", b)
        self.assertGreaterEqual(acc, 0.90)

    def test_noisy_variants(self):
        """Ékezet nélkül és nagybetűkkel is ugyanoda irányítson."""
        import unicodedata
        def strip(s):
            return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
        bad = 0
        n = 0
        for text, kind, name in GOLDEN:
            for variant in (strip(text), text.upper()):
                n += 1
                r = self.router.route(variant)
                if (r.kind, r.name) != (kind, name):
                    bad += 1
                    print("   ZAJOS ELTÉRÉS:", variant, "->", r.kind, r.name)
        print(f"[router] zajos változatok: {1 - bad / n:.0%}")
        self.assertGreaterEqual(1 - bad / n, 0.85)

    def test_slots(self):
        r = self.router.route("Emlékeztess holnap 9-kor, hogy hívjam fel Pétert")
        self.assertEqual(r.args["title"], "hívjam fel Pétert")
        self.assertEqual(r.args["when"], "2026-11-21T09:00:00")
        r = self.router.route("töröld az 5. eseményt")
        self.assertEqual(r.args["id"], 5)
        r = self.router.route("Mi van holnap a naptáramban?")
        self.assertEqual(r.args["date"], "2026-11-21")

    def test_ambiguous_clarify(self):
        r = self.router.route("naptár jegyzet")
        self.assertEqual(r.kind, "clarify")


class CustomAgentRouting(unittest.TestCase):
    def _router(self, replies):
        a, llm, store, clock = make(replies)
        a.registry.agents["recept"] = AgentSpec("recept", "receptek keresése", ["recept", "főzés"])
        a.registry.agents["utazas"] = AgentSpec("utazas", "utazás tervezése", ["utazás", "szállás"])
        return Router(a.registry, llm, clock), llm

    def test_keyword_tier1_no_llm(self):
        r, llm = self._router([])
        x = r.route("keress egy receptet vacsorára")
        self.assertEqual((x.kind, x.name, x.tier), ("agent", "recept", 1))
        self.assertEqual(llm.calls, [])

    def test_llm_router_tier3(self):
        r, llm = self._router([json.dumps({"agent": "utazas", "confidence": 0.9})])
        x = r.route("Hol aludjak Prágában?")
        self.assertEqual((x.kind, x.name, x.tier), ("agent", "utazas", 3))

    def test_low_confidence_clarifies(self):
        r, llm = self._router([json.dumps({"agent": "utazas", "confidence": 0.3})])
        self.assertEqual(r.route("Hol aludjak Prágában?").kind, "clarify")

    def test_bad_json_falls_back_to_chat(self):
        r, llm = self._router(["ez nem json"])
        self.assertEqual(r.route("Hol aludjak Prágában?").kind, "chat")

    def test_unknown_agent_from_llm_rejected(self):
        r, llm = self._router([json.dumps({"agent": "hacker", "confidence": 1})])
        self.assertEqual(r.route("Hol aludjak Prágában?").kind, "chat")

    def test_chat_when_llm_says_chat(self):
        r, llm = self._router([json.dumps({"agent": "chat", "confidence": 0.9})])
        self.assertEqual(r.route("Szia!").kind, "chat")


if __name__ == "__main__":
    unittest.main()
