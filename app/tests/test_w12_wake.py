"""W12 „megjött apu”: alvó indulás, ébresztés fázisokkal, hangmód fülhallgatón (hamis eszközökkel)."""
import io
import json
import math
import struct
import tempfile
import time
import unittest
import urllib.request
from datetime import date

from alfred.headset import CUES, END, Headset, VoiceMode, device_names, pick_device, segment, to_wav
from alfred.wake import Wake, is_wake_phrase, zim_age
from tests.helpers import make

DSHOW = '''[dshow @ 0000020] "Integrated Camera" (video)
[dshow @ 0000020]   Alternative name "@device_pnp_\\\\?\\usb"
[dshow @ 0000020] "Mikrofontömb (Realtek(R) Audio)" (audio)
[dshow @ 0000020] "Headset (AirPods Pro (Peter))" (audio)
[dshow @ 0000020]   Alternative name "@device_cm_{33D9A762}\\wave_{1}"'''


def pcm(spec):
    """spec: [(mp, amplitúdó)] → 16 bites mono PCM 16 kHz"""
    out = bytearray()
    for sec, amp in spec:
        for i in range(int(16000 * sec)):
            out += struct.pack("<h", int(amp * math.sin(2 * math.pi * 300 * i / 16000)))
    return bytes(out)


class FakeVoice:
    def __init__(self, heard="mennyi a beszállítói tartozás"):
        self.heard, self.spoken, self.preferred = heard, [], ""

    def ffmpeg(self):
        return "ffmpeg"

    def transcribe(self, wav, **k):
        return self.heard

    def speak(self, text, **k):
        self.spoken.append(text)
        return to_wav(b"\0\0" * 160)


class FakeHS:
    def __init__(self, dev="Headset (AirPods Pro (Peter))", wav=b"RIFFxx"):
        self.dev, self.wav, self.played = dev, wav, []

    def find(self, wanted):
        return self.dev

    def record(self, dev, **k):
        return self.wav

    def play(self, wav):
        self.played.append(wav)


class Clk:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def app_for(a):
    from alfred.web import WebApp
    from alfred.settings import Settings
    a.home = tempfile.mkdtemp()
    a.settings = Settings(a.store)
    return WebApp(a, "tok")


class PhraseTests(unittest.TestCase):
    def test_wake_phrase_variants(self):
        for t in ("megjött apu", "Megjött apu!", "megjottapu", "Megjöttem", "megjött apa", "Meg jött apu.", "megjöt apu"):
            self.assertTrue(is_wake_phrase(t), t)
        for t in ("", "mennyi a tartozás", "megjött a csomag", "apu", "jövök apu " * 6):
            self.assertFalse(is_wake_phrase(t), t)

    def test_zim_age(self):
        self.assertEqual(zim_age("wikipedia_hu_all_nopic_2026-10.zim", date(2026, 12, 2))[:2], ("2026-10", 2))
        self.assertIn("régi", zim_age("x_2025-01.zim", date(2026, 12, 2))[2])
        self.assertEqual(zim_age("sajat.zim", date(2026, 12, 2))[1], None)

    def test_end_phrases(self):
        from alfred.wake import _fold
        for t in ("hangmód vége", "Köszönöm, elég", "elég lesz", "Kapcsold hangszóróra"):
            self.assertTrue(END.search(_fold(t)), t)
        self.assertFalse(END.search(_fold("mennyi a vége a hónapnak")))


class HeadsetTests(unittest.TestCase):
    def test_device_parse_and_pick(self):
        names = device_names(DSHOW)
        self.assertEqual(names, ["Mikrofontömb (Realtek(R) Audio)", "Headset (AirPods Pro (Peter))"])
        self.assertEqual(pick_device(names, "AirPods Pro (Peter)"), "Headset (AirPods Pro (Peter))")
        self.assertEqual(pick_device(names, "airpods peter"), "Headset (AirPods Pro (Peter))")
        self.assertEqual(pick_device(names, ""), "Headset (AirPods Pro (Peter))")
        self.assertIsNone(pick_device(["Mikrofontömb (Realtek(R) Audio)"], "AirPods Pro (Peter)"))

    def test_vad_segment(self):
        data = pcm([(0.5, 20), (1.0, 6000), (1.5, 20), (2.0, 6000)])
        seg = segment(io.BytesIO(data).read)
        self.assertGreater(len(seg), 16000 * 2 * 1.0)           # a beszéd + előtét
        self.assertLess(len(seg), 16000 * 2 * 3.0)              # a második mondat már nem
        self.assertEqual(segment(io.BytesIO(pcm([(7, 20)])).read), b"")      # 6 mp csend: nincs felvétel
        long = segment(io.BytesIO(pcm([(0.3, 20), (30, 6000)])).read, max_sec=4, wait_sec=2)
        self.assertLessEqual(len(long), 16000 * 2 * 6.5)

    def test_record_uses_dshow_device(self):
        calls = []

        class P:
            def __init__(self, args, **k):
                calls.append(args)
                self.stdout = io.BytesIO(pcm([(0.3, 10), (0.8, 5000), (1.5, 10)]))

            def kill(self):
                pass
        hs = Headset(FakeVoice(), popen=P)
        wav = hs.record("Headset (AirPods Pro (Peter))")
        self.assertEqual(wav[:4], b"RIFF")
        self.assertIn("audio=Headset (AirPods Pro (Peter))", calls[0])
        self.assertIn("dshow", calls[0])
        self.assertTrue(all(c[:4] == b"RIFF" for c in CUES.values()))


class VoiceModeTests(unittest.TestCase):
    def setUp(self):
        self.a, *_ = make()
        self.app = app_for(self.a)
        self.v = FakeVoice()
        self.a.toolbox.voice = self.v
        self.hs, self.clk = FakeHS(), Clk()
        self.vm = VoiceMode(self.app, self.hs, clock=self.clk)
        self.vm.sync_check = True
        self.app.voicemode = self.vm

    def test_turn_answers_in_headset(self):
        self.vm._turn("gomb")
        self.assertTrue(self.vm.active)
        self.assertEqual(len(self.v.spoken), 1)                   # a válasz felolvasva
        self.assertGreaterEqual(len(self.hs.played), 2)          # jelzőhang + válasz
        self.assertEqual(self.vm.log[0][1], "me")
        self.assertFalse(self.vm.busy)

    def test_no_device_no_recording(self):
        self.hs.dev = None
        self.vm._turn("gomb")
        self.assertFalse(self.vm.active)
        self.assertIn("mikrofon", self.vm.reason)
        self.assertEqual(self.v.spoken, [])

    def test_end_by_phrase_idle_and_disconnect(self):
        self.vm.handle_text("mi a mai teendőm")
        self.assertTrue(self.vm.active)
        self.assertEqual(self.vm.handle_text("köszönöm, elég"), "stop")
        self.assertFalse(self.vm.active)
        self.vm.start("teszt")
        self.clk.t += 31 * 60
        self.vm.tick()
        self.assertFalse(self.vm.active)
        self.assertIn("tétlenség", self.vm.reason)
        self.vm.start("teszt")
        self.clk.t += 61
        self.hs.dev = None
        self.vm.tick()
        self.assertFalse(self.vm.active)
        self.assertIn("lecsatlakozott", self.vm.reason)

    def test_voice_never_approves_or_destroys(self):
        self.vm.start("teszt")
        self.vm.handle_text("töröld az összes jegyzetet")
        self.assertEqual(self.vm.handle_text("igen"), self.vm.log[-1][2])
        self.assertTrue(all("törölve" not in x[2].lower() for x in self.vm.log if x[1] == "bot"))

    def test_mirror_only_when_active(self):
        self.vm.mirror("szia")
        time.sleep(0.05)
        self.assertEqual(self.v.spoken, [])
        self.vm.start("teszt")
        self.vm.mirror("szia")
        for _ in range(50):
            if self.v.spoken:
                break
            time.sleep(0.02)
        self.assertEqual(self.v.spoken, ["szia"])


class WakeTests(unittest.TestCase):
    def setUp(self):
        self.a, *_ = make()
        self.app = app_for(self.a)
        self.ran = []

        def run(args, **k):
            self.ran.append(args)

            class R:
                returncode, stdout, stderr = 0, b"Available within your tailnet:\nhttps://legion.tail1234.ts.net/\n", b""
            return R()
        self.app.wake = Wake(self.app, run=run, sleep=lambda s: None)

    def test_light_default_and_gating(self):
        w = self.app.wake
        self.assertEqual(self.a.settings.get("startup.mode"), "light")
        self.assertTrue(w.light())
        self.assertFalse(w.awake())
        self.a.settings.set("startup.mode", "full")
        self.assertTrue(w.awake())

    def test_phases_run_and_never_stop_on_failure(self):
        w = self.app.wake
        w._p_tudas = lambda: (_ for _ in ()).throw(RuntimeError("kiwix"))
        w.start("teszt", block=True)
        self.assertEqual(w.state, "awake")
        st = {p["id"]: p for p in w.status()["phases"]}
        self.assertEqual(len(st), 9)
        self.assertEqual(st["tudas"]["status"], "fail")
        self.assertIn("RuntimeError", st["tudas"]["detail"])
        for k in ("rendszer", "ugynokok", "eszkozok", "memoria", "koszontes"):
            self.assertEqual(st[k]["status"], "ok", (k, st[k]))
        self.assertIn("aktív", st["ugynokok"]["detail"])
        self.assertTrue(st["eszkozok"]["lines"])
        self.assertTrue(w.awake())
        self.assertTrue(w.status()["speech"])

    def test_web_endpoints_and_chat_phrase(self):
        from alfred.web import WebServer
        a, *_ = make()
        a.home = tempfile.mkdtemp()
        from alfred.settings import Settings
        a.settings = Settings(a.store)
        srv = WebServer(a, "127.0.0.1", 0)
        srv.app.wake._p_modell = lambda: ("warn", "nincs", [])
        srv.app.wake._p_kapcsolat = lambda: ("warn", "teszt", [])
        srv.app.wake._p_szinkron = lambda: ("ok", "", [])
        srv.start_background()
        H = {"Authorization": "Bearer " + srv.app.token, "Content-Type": "application/json"}

        def call(path, body=None):
            req = urllib.request.Request(f"http://127.0.0.1:{srv.port}{path}", data=None if body is None else json.dumps(body).encode(),
                                         headers=H)
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.read().decode()
        try:
            st = json.loads(call("/api/wake/status"))
            self.assertEqual(st["state"], "asleep")
            self.assertTrue(st["light"])
            self.assertIn("voice", st)
            out = call("/api/say", {"text": "Megjött apu!"})
            self.assertEqual(json.loads(out.splitlines()[-1])["kind"], "wake")
            for _ in range(200):
                if json.loads(call("/api/wake/status"))["state"] == "awake":
                    break
                time.sleep(0.05)
            st = json.loads(call("/api/wake/status"))
            self.assertEqual(st["state"], "awake")
            self.assertEqual(st["source"], "chat")
            poll = json.loads(call("/api/shell/poll"))
            self.assertTrue(poll["awake"])
            self.assertIn("voice_button", poll)
            vm = json.loads(call("/api/voice/mode", {"on": True}))
            self.assertTrue(vm["active"])
            vm = json.loads(call("/api/voice/mode", {"on": False}))
            self.assertFalse(vm["active"])
            a.settings.set("mode.readonly", "1")
            with self.assertRaises(urllib.error.HTTPError) as cm:
                call("/api/wake", {"source": "felület"})
            self.assertEqual(cm.exception.code, 409)
        finally:
            srv.close()


class PhoneHostTests(unittest.TestCase):
    """4.01: a tálcás (háttér) mag Tailscale Serve mögött – „ismeretlen Host” helyett PIN-es belépés."""

    def setUp(self):
        from alfred.web import WebServer
        from alfred.settings import Settings
        self.a, *_ = make()
        self.a.home = tempfile.mkdtemp()
        self.a.settings = Settings(self.a.store)
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()
        self.addCleanup(self.srv.close)

    def req(self, path, host="legion.tail1234.ts.net", data=None, fwd=True, auth=False):
        import http.client
        c = http.client.HTTPConnection("127.0.0.1", self.srv.port, timeout=10)
        h = {"Host": host}
        if fwd:
            h["X-Forwarded-For"] = "100.64.0.7"
        if auth:
            h["Authorization"] = "Bearer " + self.srv.app.token
        if data is not None:
            h["Content-Type"] = "application/x-www-form-urlencoded"
        c.request("POST" if data is not None else "GET", path, body=data, headers=h)
        r = c.getresponse()
        out = (r.status, r.getheader("Set-Cookie") or "", r.read().decode("utf-8", "replace"))
        c.close()
        return out

    def test_unknown_host_until_enabled_then_pin(self):
        app = self.srv.app
        self.assertEqual(self.req("/")[0], 421)
        self.assertIsNone(app.pin)
        from alfred.web import _phone_names
        self.assertTrue(_phone_names(app, {"ip": "100.1.2.3", "names": ["legion", "Legion.tail1234.ts.net"]}))
        pin = app.pin
        self.assertRegex(pin, r"^\d{6}$")
        st, _, body = self.req("/")
        self.assertEqual(st, 401)                                   # belépő oldal, nem 421
        self.assertIn("PIN", body)
        self.assertEqual(self.req("/api/state")[0], 401)            # PIN nélkül semmi
        self.assertEqual(self.req("/login", data="pin=000000" if pin != "000000" else "pin=111111")[0], 403)
        st, cookie, _ = self.req("/login", data="pin=" + pin)
        self.assertEqual(st, 302)
        self.assertIn("HttpOnly", cookie)
        self.assertTrue(app.enable_phone(["legion.tail1234.ts.net"]))
        self.assertEqual(app.pin, pin)                              # nem cserélődik futás közben
        self.assertEqual(app.phone_url, "https://legion.tail1234.ts.net")

    def test_pin_only_on_local_machine(self):
        app = self.srv.app
        app.enable_phone(["legion.tail1234.ts.net"])
        _, _, body = self.req("/api/wake/status", auth=True)        # telefonról (továbbítva): nincs PIN
        self.assertIsNone(json.loads(body)["phone"]["pin"])
        _, _, body = self.req("/api/wake/status", host="127.0.0.1", fwd=False, auth=True)
        self.assertEqual(json.loads(body)["phone"]["pin"], app.pin)
        self.assertEqual(self.req("/api/shell/poll", auth=True)[0], 403)
        _, _, body = self.req("/api/shell/poll", host="127.0.0.1", fwd=False, auth=True)
        self.assertEqual(json.loads(body)["phone"]["pin"], app.pin)

    def test_no_names_no_pin(self):
        from alfred.web import _phone_names
        self.assertFalse(_phone_names(self.srv.app, {"ip": "1", "names": []}))
        import alfred.phone as ph                     # a gépen futó valódi Tailscale-t a teszt nem kérdezheti le
        orig = ph.find_exe
        ph.find_exe = lambda *a, **k: None
        self.addCleanup(setattr, ph, "find_exe", orig)
        self.assertFalse(_phone_names(self.srv.app, None))
        self.assertIsNone(self.srv.app.pin)
        self.assertFalse(self.srv.app.phone_status(True)["enabled"])

    def test_wake_phase_enables_phone(self):
        app = self.srv.app
        import alfred.wake as wk
        orig = wk.shutil.which
        wk.shutil.which = lambda n: "tailscale" if n == "tailscale" else orig(n)
        self.addCleanup(setattr, wk.shutil, "which", orig)

        def run(args, **k):
            class R:
                returncode, stderr = 0, b""
                stdout = b"Available within your tailnet:\nhttps://legion.tail1234.ts.net/\n" if "serve" in args else ""
            if "ip" in args:
                R.stdout = "100.1.2.3\n"
            if "status" in args:
                R.stdout = json.dumps({"Self": {"DNSName": "legion.tail1234.ts.net.", "HostName": "Legion"}})
            return R()
        app.wake = Wake(app, run=run, sleep=lambda s: None)
        stt, detail, lines = app.wake._p_kapcsolat()
        self.assertTrue(any("PIN" in l for l in lines), lines)
        self.assertNotIn(app.pin, " ".join(lines))                  # a PIN maga nem kerül a fázis szövegébe
        self.assertIn("legion.tail1234.ts.net", app.allowed_hosts)
        self.assertEqual(self.req("/")[0], 401)


if __name__ == "__main__":
    unittest.main()
