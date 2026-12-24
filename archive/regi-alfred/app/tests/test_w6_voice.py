"""W6 (Herald): helyi beszédfelismerés/felolvasás – WAV-ellenőrzés, külső folyamat, zár, hangcsatorna-szabályok."""
import io
import json
import os
import subprocess
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import wave

from alfred.voice import Voice, VoiceError, check_wav, clean_transcript, tts_text
from alfred.web import WebServer
from tests.helpers import make


def wav(secs=1.0, rate=16000, ch=1, width=2):
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(width)
        w.setframerate(rate)
        w.writeframes(b"\x00\x01" * int(rate * secs) * ch)
    return b.getvalue()


def install(base, stt=True, tts=True):
    if stt:
        os.makedirs(os.path.join(base, "whisper"), exist_ok=True)
        os.makedirs(os.path.join(base, "models"), exist_ok=True)
        open(os.path.join(base, "whisper", "whisper-cli.exe"), "w").close()
        open(os.path.join(base, "models", "ggml-small-q5_1.bin"), "w").close()
    if tts:
        os.makedirs(os.path.join(base, "piper"), exist_ok=True)
        os.makedirs(os.path.join(base, "voices"), exist_ok=True)
        open(os.path.join(base, "piper", "piper.exe"), "w").close()
        open(os.path.join(base, "voices", "hu_HU-anna-medium.onnx"), "w").close()
        open(os.path.join(base, "voices", "hu_HU-anna-medium.onnx.json"), "w").close()


class FakeRun:
    def __init__(self, text="Mi a mai teendőm?"):
        self.calls, self.text = [], text

    def __call__(self, cmd, input=None, capture_output=True, timeout=None):
        self.calls.append((list(cmd), input))
        if "--output_file" in cmd:
            open(cmd[cmd.index("--output_file") + 1], "wb").write(wav(0.5))
            return subprocess.CompletedProcess(cmd, 0, b"", b"")
        assert open(cmd[cmd.index("-f") + 1], "rb").read()[:4] == b"RIFF"
        return subprocess.CompletedProcess(cmd, 0, (" [BLANK_AUDIO]\n " + self.text + "\n").encode(), b"")


class VoiceUnitTests(unittest.TestCase):
    def test_wav_validation(self):
        self.assertAlmostEqual(check_wav(wav(1.0)), 1.0, places=2)
        for bad in (b"", b"RIFFxxxxWAVEjunk", wav(1.0, rate=44100), wav(1.0, ch=2), wav(0.1), wav(61)):
            with self.assertRaises(VoiceError):
                check_wav(bad)

    def test_transcript_and_tts_cleanup(self):
        self.assertEqual(clean_transcript("[00:00:00.000 --> 00:00:02.000]  Szia [BLANK_AUDIO]\n(zene) Alfréd"), "Szia Alfréd")
        t = tts_text("**Kész** ✓ https://pelda.hu/x " + "Mondat. " * 200)
        self.assertNotIn("http", t)
        self.assertNotIn("*", t)
        self.assertLessEqual(len(t), 600)

    def test_not_installed(self):
        v = Voice(tempfile.mkdtemp(), run=FakeRun())
        self.assertFalse(v.status()["stt"])
        self.assertIn("nincs telepítve", v.status_text())
        with self.assertRaises(VoiceError):
            v.transcribe(wav())
        with self.assertRaises(VoiceError):
            v.speak("szia")

    def test_transcribe_and_speak_with_fixed_args(self):
        base = tempfile.mkdtemp()
        install(base)
        fr = FakeRun()
        v = Voice(base, run=fr)
        self.assertTrue(v.status()["stt"] and v.status()["tts"])
        self.assertEqual(v.transcribe(wav()), "Mi a mai teendőm?")
        cmd = fr.calls[0][0]
        self.assertEqual(cmd[cmd.index("-l") + 1], "hu")                    # magyar, fix argumentumlista, shell nélkül
        out = v.speak("Szia, **itt** vagyok.")
        self.assertEqual(out[:4], b"RIFF")
        self.assertEqual(fr.calls[1][1], "Szia, itt vagyok.".encode())      # a szöveg stdin-en, nem parancssorban
        self.assertEqual(os.listdir(tempfile.gettempdir()).count("ki.wav"), 0)


class VoiceChannelTests(unittest.TestCase):
    def test_voice_cannot_approve(self):
        a, llm, st, _ = make()
        nid = st.add_note("titkos jegyzet")
        r = a.handle(f"töröld a {nid}. jegyzetet")
        self.assertEqual(r.kind, "approval")
        r = a.handle("igen", channel="voice")
        self.assertEqual(r.kind, "approval")
        self.assertIn("Hangból nem hagyok jóvá", r.text)
        self.assertEqual(len(st.list_notes(100)), 1)
        r = a.handle("igen")                                                # beírt igen: működik
        self.assertEqual(len(st.list_notes(100)), 0)

    def test_voice_can_cancel(self):
        a, llm, st, _ = make()
        nid = st.add_note("x")
        a.handle(f"töröld a {nid}. jegyzetet")
        self.assertIn("nem csináltam", a.handle("nem", channel="voice").text)

    def test_no_destructive_from_voice(self):
        a, llm, st, _ = make()
        nid = st.add_note("x")
        r = a.handle(f"töröld a {nid}. jegyzetet", channel="voice")
        self.assertNotEqual(r.kind, "approval")
        self.assertIn("hangból pusztító", r.text.lower())
        self.assertEqual(len(st.list_notes(100)), 1)
        kinds = [x["kind"] for x in st.audit_tail(20)]
        self.assertIn("voice_blocked", kinds)

    def test_voice_read_and_write_work(self):
        a, llm, st, _ = make()
        r = a.handle("jegyezd fel: tej", channel="voice")
        self.assertEqual(len(st.list_notes(100)), 1, r.text)
        self.assertEqual(a.channel, "voice")
        a.handle("teendőim")
        self.assertEqual(a.channel, "text")


class VoiceWebTests(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, _ = make(["Szia!"])
        self.a.home = tempfile.mkdtemp()
        self.base_dir = tempfile.mkdtemp()
        self.a.toolbox.voice.base = self.base_dir
        self.fr = FakeRun("jegyezd fel: kenyér")
        self.a.toolbox.voice.run = self.fr
        self.srv = WebServer(self.a, "127.0.0.1", 0)
        self.srv.start_background()
        self.url = f"http://127.0.0.1:{self.srv.port}"
        self.tok = self.srv.app.token

    def tearDown(self):
        self.srv.close()

    def req(self, path, data=None, ctype="application/json"):
        h = {"Authorization": "Bearer " + self.tok}
        if data is not None:
            h["Content-Type"] = ctype
            if ctype == "application/json":
                data = json.dumps(data).encode()
        r = urllib.request.Request(self.url + path, data=data, headers=h)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, resp.read(), resp.headers.get("Content-Type")
        except urllib.error.HTTPError as e:
            return e.code, e.read(), None

    def test_status_and_not_installed(self):
        code, body, _ = self.req("/api/voice")
        self.assertEqual(json.loads(body), {"stt": False, "tts": False, "model": None, "voice": None, "voices": []})
        code, body, _ = self.req("/api/voice/stt", wav(), "audio/wav")
        self.assertEqual(code, 422)

    def test_stt_then_say_with_voice_channel(self):
        install(self.base_dir)
        code, body, _ = self.req("/api/voice/stt", wav(), "audio/wav")
        self.assertEqual(code, 200)
        text = json.loads(body)["text"]
        self.assertEqual(text, "jegyezd fel: kenyér")
        code, body, _ = self.req("/api/say", {"text": text, "voice": True})
        self.assertEqual(code, 200)
        self.assertEqual(len(self.st.list_notes(10)), 1)
        ev = [x for x in self.st.audit_tail(30) if x["kind"] == "input"]
        self.assertIn("voice", ev[-1]["detail"])

    def test_stt_too_big_and_bad(self):
        install(self.base_dir)
        self.assertEqual(self.req("/api/voice/stt", wav(1.0, rate=44100), "audio/wav")[0], 422)
        self.assertEqual(self.req("/api/voice/stt", b"x" * (16000 * 2 * 62 + 5000), "audio/wav")[0], 413)

    def test_busy_lock_blocks_stt_and_tts(self):
        install(self.base_dir)
        self.srv.app.lock.acquire()
        try:
            self.assertEqual(self.req("/api/voice/stt", wav(), "audio/wav")[0], 409)
            self.assertEqual(self.req("/api/voice/tts", {"text": "szia"})[0], 409)
        finally:
            self.srv.app.lock.release()

    def test_tts_returns_wav(self):
        install(self.base_dir)
        code, body, ct = self.req("/api/voice/tts", {"text": "Szia!"})
        self.assertEqual(code, 200)
        self.assertEqual(ct, "audio/wav")
        self.assertEqual(body[:4], b"RIFF")

    def test_ui_has_mic_without_browser_speech_api(self):
        code, html, _ = self.req("/")
        html = html.decode()
        self.assertIn("/api/voice/stt", html)
        self.assertNotIn("SpeechRecognition", html)                         # a böngésző (felhős) felismerése tilos (A30)


if __name__ == "__main__":
    unittest.main()
