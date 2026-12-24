"""OpenUltron-ötletek: „mi van a képernyőn?”, „Alfréd, …” ébresztőszó, NVIDIA Nemotron (ingyenes felhős keret)."""
import os
import tempfile
import unittest

from alfred.oracle import OracleToolkit, extract_text
from alfred.wake import call_command
from tests.helpers import make


class FakePC:
    def __init__(self):
        self.paths = []

    def screenshot(self, dst=""):
        self.paths.append(dst)
        with open(dst, "wb") as f:
            f.write(b"\x89PNG fake")
        return dst


class FakeVision:
    def __init__(self, text="Excel: a B9 cellában #VALUE! – a B6-ban szöveg van („35 USD”)."):
        self.text, self.calls = text, []

    def describe(self, path, question=""):
        self.calls.append((path, question, os.path.exists(path)))
        return {"text": self.text, "file": os.path.basename(path), "injection": "nincs jel"}


class ScreenAsk(unittest.TestCase):
    def setUp(self):
        self.a, *_ = make()
        self.pc, self.v = FakePC(), FakeVision()
        self.a.toolbox.pc = self.pc
        from alfred import vision
        self._orig = vision.Vision.describe
        fv = self.v
        vision.Vision.describe = lambda self_, path, question="": fv.describe(path, question)

    def tearDown(self):
        from alfred import vision
        vision.Vision.describe = self._orig

    def test_routes(self):
        for t in ("mi van a képernyőmön?", "Mi van a képernyőn", "mit látsz a képernyőn?", "Jarvis, mi van a képernyőn?",
                  "segíts, mi ez a képernyőn?", "mi ez a hiba a képernyőn?"):
            r = self.a.router.route(t)
            self.assertEqual((r.kind, r.name), ("intent", "screen.ask"), t)
        r = self.a.router.route("nézd meg a képernyőmet: miért #VALUE! a B9?")
        self.assertEqual(r.args, {"question": "miért #VALUE! a B9?"})
        self.assertEqual(self.a.router.route("készíts képernyőképet").name, "screen.shot")
        self.assertEqual(self.a.router.route("mi van ezen a képen: C:\\a.png").name, "vision.describe")

    def test_screenshot_goes_to_local_model_and_is_deleted(self):
        r = self.a.handle("nézd meg a képernyőmet: miért #VALUE! a B9?")
        self.assertIn("#VALUE!", r.text)
        self.assertIn("töröltem", r.text)
        path, q, existed = self.v.calls[0]
        self.assertTrue(existed)                                   # a modell megkapta
        self.assertFalse(os.path.exists(path))                     # utána törlődött
        self.assertFalse(os.path.exists(os.path.dirname(path)))
        self.assertIn("miért #VALUE! a B9?", q)
        self.assertNotIn("Downloads", path)                        # nem a Letöltésekbe ment

    def test_jarvis_owns_it_and_it_is_personal(self):
        from alfred.roster import ROSTER, owner_of
        self.assertEqual(owner_of("screen.ask"), "jarvis")
        jar = next(x for x in ROSTER if x.id == "jarvis")
        self.assertLessEqual(len(jar.tools), 15)
        t = self.a.toolbox.get("screen.ask")
        self.assertEqual(t.risk, "read")
        self.assertTrue(t.sensitive and t.untrusted_output)
        self.a.handle("mi van a képernyőn?")
        self.assertTrue(self.a.personal)                           # ebben a kérésben külső AI-nak már nem küldhető

    def test_deleted_even_on_model_error(self):
        from alfred.vision import VisionError

        def boom(path, question=""):
            self.v.calls.append((path, question, os.path.exists(path)))
            raise VisionError("a képmodell nincs letöltve")
        self.v.describe = boom
        r = self.a.handle("mi van a képernyőn?")
        self.assertIn("képmodell", r.text)
        self.assertFalse(os.path.exists(self.v.calls[0][0]))


class WakeWord(unittest.TestCase):
    def test_call_command(self):
        ok = {"Alfréd, mi van a naptáramban?": "mi van a naptáramban?", "alfred nyisd meg a Spotify-t": "nyisd meg a Spotify-t",
              "Hé Alfréd! Mi van a képernyőn?": "Mi van a képernyőn?", "Alfrédi, hány óra van": "hány óra van",
              "Alfréd!": "", "Szia Alfréd": ""}
        for t, rest in ok.items():
            self.assertEqual(call_command(t), (True, rest), t)
        for t in ("mennyi a tartozás", "a múltkor Alfréd mondta", "Alfonz, gyere", "megjött apu", "", "szia szia szia alfred"):
            self.assertEqual(call_command(t), (False, ""), t)
        self.assertEqual(call_command("Jarvis, nyisd meg az Excelt", "Jarvis"), (True, "nyisd meg az Excelt"))

    def _vm(self, heard, dev="Mikrofontömb (Realtek(R) Audio)", headset=None):
        from tests.test_w12_wake import FakeVoice, Clk, app_for
        from alfred.headset import VoiceMode

        class HS:
            def __init__(s):
                s.played, s.recorded = [], []

            def find(s, wanted):
                return headset

            def devices(s):
                return [dev] if dev else []

            def record(s, d, **k):
                s.recorded.append(d)
                return b"RIFFxx"

            def play(s, wav, *a):
                s.played.append(wav)
        a, *_ = make()
        app = app_for(a)
        a.settings.set("voice.listen", "1")
        a.settings.set("voice.listen_battery", "1")
        v = FakeVoice(heard)
        a.toolbox.voice = v
        vm = VoiceMode(app, HS(), clock=Clk())
        return a, vm, v

    def test_command_runs_once_then_keeps_listening(self):
        a, vm, v = self._vm("Alfréd, jegyezd fel: tej")
        self.assertEqual(vm.listen_once(), "parancs")
        self.assertEqual(vm.hs.recorded, ["Mikrofontömb (Realtek(R) Audio)"])     # nincs fülhallgató: a gép mikrofonja
        self.assertTrue(any("tej" in n["text"] for n in a.store.list_notes(10)))
        self.assertFalse(vm.active)                                                # nem ragad hangmódban
        self.assertTrue(v.spoken)                                                  # a válasz elhangzott

    def test_other_speech_is_ignored(self):
        a, vm, v = self._vm("jegyezd fel: tej")
        self.assertEqual(vm.listen_once(), "nem ébresztőszó")
        self.assertEqual(a.store.list_notes(10), [])
        self.assertEqual(v.spoken, [])

    def test_voice_never_destroys(self):
        a, vm, v = self._vm("Alfréd, töröld az összes jegyzetet")
        a.store.add_note("marad")
        vm.listen_once()
        self.assertEqual(len(a.store.list_notes(10)), 1)

    def test_off_battery_and_no_mic(self):
        a, vm, v = self._vm("Alfréd, hány óra van")
        a.settings.set("voice.listen", "0")
        self.assertEqual(vm.listen_once(), "ki")
        a.settings.set("voice.listen", "1")
        a.settings.set("voice.listen_battery", "0")
        a.power = type("P", (), {"policy": lambda s: {"background_ok": False}})()
        self.assertEqual(vm.listen_once(), "akku")
        a2, vm2, _ = self._vm("Alfréd", dev=None)
        self.assertEqual(vm2.listen_once(), "nincs mikrofon")
        a3, vm3, _ = self._vm("Alfréd")
        a3.settings.set("voice.listen_any_mic", "0")
        self.assertEqual(vm3.listen_once(), "nincs mikrofon")                     # csak fülhallgatóval

    def test_custom_wake_word(self):
        a, vm, v = self._vm("Jarvis, jegyezd fel: kenyér")
        a.settings.set("voice.wake_word", "Jarvis")
        self.assertEqual(vm.listen_once(), "parancs")
        self.assertTrue(any("kenyér" in n["text"] for n in a.store.list_notes(10)))


class Nemotron(unittest.TestCase):
    def test_route_and_gate(self):
        a, *_ = make()
        calls = []

        def post(url, h, p):
            calls.append((url, h, p))
            return {"choices": [{"message": {"content": "<think>belső</think>A RAM írható-olvasható memória."}}]}
        a.toolbox.oracle = OracleToolkit(env={"NVIDIA_API_KEY": "nv" + "x" * 12}, online=lambda: True, http_post=post)
        r = a.handle("kérdezd meg a Nemotront: mi a RAM?")
        self.assertIn("Jóváhagyás kell", r.text)
        self.assertEqual(calls, [])                                               # jóváhagyás előtt nem megy ki
        r = a.handle("igen")
        self.assertIn("A RAM írható-olvasható memória.", r.text)
        self.assertNotIn("belső", r.text)
        url, h, p = calls[0]
        self.assertEqual(url, "https://integrate.api.nvidia.com/v1/chat/completions")
        self.assertTrue(h["Authorization"].startswith("Bearer "))
        self.assertEqual(p["messages"][-1]["content"], "mi a RAM?")

    def test_no_key_and_only_key(self):
        a, *_ = make()
        self.assertIn("NVIDIA_API_KEY", a.handle("kérdezd meg a Nemotront: szia").text)
        a.toolbox.oracle = OracleToolkit(env={"NVIDIA_API_KEY": "nv" + "x" * 12}, online=lambda: True, http_post=lambda *x: {})
        r = a.handle("Oracle, írj egy rövid verset a télről")
        self.assertIn("Csak a(z) Nemotron kulcsa", r.text)
        self.assertIn("Jóváhagyás kell", r.text)

    def test_roster_and_extract(self):
        from alfred.roster import owner_of
        self.assertEqual(owner_of("oracle.ask_nemotron"), "oracle")
        self.assertEqual(extract_text("nemotron", {"choices": [{"message": {"content": "ok"}}]}), "ok")


if __name__ == "__main__":
    unittest.main()
