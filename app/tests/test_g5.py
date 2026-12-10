"""6.0 (G5): hang – szabad időpont, foglalás koppintásos jóváhagyással (hangból nem), félbeszakítás csak gombbal,
visszakérdezés bizonytalan felismerésnél, whisper-bizonyosság, web, felület. Hamis eszközökkel, hálózat nélkül."""
import json
import os
import tempfile
import threading
import time
import unittest
from datetime import datetime, date

from alfred.router_w60 import rewrite
from alfred.text import fold
from alfred.voice60 import free_slots, assess, parse_minutes, Calendar60, CONF_MIN
from alfred.voice import Voice, token_confidence
from alfred.headset import VoiceMode, to_wav
from tests.helpers import make, Clock
from tests import test_w12_wake as W12
from tests import test_w2 as _t2

NOW = datetime(2026, 12, 10, 9, 0)          # csütörtök → „kedden” = 2026-12-15
TUE = "2026-12-15"


def setup():
    a, llm, st, clock = make(clock=Clock(NOW))
    return a, a.toolbox


def ev(start, end, kind="meeting", allday=False):
    return {"start": start, "end": end, "kind": kind, "allday": allday}


class Slots(unittest.TestCase):
    def test_free_slots_union_minlen_now(self):
        items = [ev("09:00", "10:00"), ev("09:30", "11:00"), ev("13:00", "13:20"), ev("12:00", "12:10", kind="reminder"),
                 ev("00:00", "23:59", allday=True)]
        self.assertEqual(free_slots(items), [(480, 540), (660, 780), (800, 1080)])
        self.assertEqual(free_slots(items, min_len=90), [(660, 780), (800, 1080)])
        self.assertEqual(free_slots(items, not_before=11 * 60 + 7), [(675, 780), (800, 1080)])   # következő negyedóra
        self.assertEqual(free_slots([ev("07:00", "19:00")]), [])

    def test_calendar_sources_and_text(self):
        a, tb = setup()
        tb.planner.add_event("Ügyfél", TUE, "09:00", "10:30")
        a.store.add_event("Fogorvos", datetime(2026, 12, 15, 14, 0))
        tb.planner.db.execute("INSERT INTO plan_blocks(title, day, start, end, created, updated) VALUES(?,?,?,?,?,?)",
                              ("Fókusz", TUE, "11:00", "12:00", "x", "x"))
        tb.integrations.db.execute("INSERT INTO ext_events(source, uid, title, day, start, end, allday, updated) VALUES(?,?,?,?,?,?,?,?)",
                                   ("ical", "x1", "Edzés", TUE, "16:30", "17:30", 0, "x"))
        r = tb.get("calendar.free").fn(day="kedden")
        self.assertEqual(r["slots"], [["08:00", "09:00"], ["10:30", "11:00"], ["12:00", "14:00"], ["15:00", "16:30"], ["17:30", "18:00"]])
        self.assertTrue(r["text"].startswith("Kedd (december 15.) szabad vagy: 8:00–9:00, 10:30–11:00"))
        r = tb.get("calendar.free").fn(day=TUE, minutes=60)
        self.assertEqual(r["slots"], [["08:00", "09:00"], ["12:00", "14:00"], ["15:00", "16:30"]])
        r = tb.get("calendar.free").fn(day=TUE, minutes=90)
        self.assertEqual(r["slots"], [["12:00", "14:00"], ["15:00", "16:30"]])
        r = tb.get("calendar.free").fn(day=TUE, part="delelott")
        self.assertEqual(r["slots"], [["08:00", "09:00"], ["10:30", "11:00"]])

    def test_today_starts_from_now_and_past_day_empty(self):
        a, tb = setup()
        r = tb.get("calendar.free").fn(day="ma")
        self.assertEqual(r["slots"][0][0], "09:00")
        self.assertTrue(r["text"].startswith("Ma, csütörtök"))
        r = tb.get("calendar.free").fn(day="2026-12-01")
        self.assertEqual(r["slots"], [])
        self.assertIn("nincs", r["text"])


class Booking(unittest.TestCase):
    def test_text_booking_needs_approval_and_checks_conflict(self):
        a, tb = setup()
        r = a.handle("foglald le kedden 10-re: megbeszélés Péterrel")
        self.assertEqual(r.kind, "approval")
        self.assertIn("kedd (december 15.) 10:00–11:00 – „Megbeszélés Péterrel”", r.text)
        self.assertEqual(a.store.list_events(), [])
        r = a.handle("igen")
        self.assertIn("Lefoglaltam", r.text)
        evs = a.store.list_events()
        self.assertEqual((evs[0]["title"], evs[0]["due"][:16]), ("Megbeszélés Péterrel", "2026-12-15T10:00"))
        r = a.handle("foglalj kedden 10:30-kor fél órára hívás")
        self.assertIn("Ütközik: Megbeszélés Péterrel", r.text)
        self.assertIn("Legközelebbi szabad sáv: 8:00–8:30", r.text)
        r = a.handle("igen")
        self.assertIn("ütközik", r.text)
        self.assertEqual(len(a.store.list_events()), 1)

    def test_voice_cannot_approve_tap_can(self):
        a, tb = setup()
        r = a.handle("foglalj pénteken 9-11 között műhelymunka", channel="voice")
        self.assertEqual(r.kind, "approval")
        self.assertIn("9:00–11:00", r.text)
        r = a.handle("igen", channel="voice")
        self.assertIn("Hangból nem hagyok jóvá", r.text)
        self.assertEqual(a.store.list_events(), [])
        r = a.handle("igen")                                  # koppintás a felületen = szöveges igen
        self.assertIn("Lefoglaltam", r.text)
        self.assertEqual(a.store.list_events()[0]["title"], "Műhelymunka")

    def test_past_and_bad_input(self):
        a, tb = setup()
        self.assertIn("elmúlt", tb.get("calendar.book").preview(title="x", day="2026-12-09", start="10:00"))
        with self.assertRaises(Exception):
            tb.get("calendar.book").fn(title="x", day=TUE, start="11:00", end="10:00")
        self.assertTrue(tb.get("calendar.book").confirm)


class Routing(unittest.TestCase):
    def r(self, t):
        return rewrite(t, fold(t), NOW)

    def test_free_phrases(self):
        self.assertEqual(self.r("van szabad időpontom kedden?").args, {"day": TUE})
        self.assertEqual(self.r("Mikor vagyok szabad holnap délután?").args, {"day": "2026-12-11", "part": "delutan"})
        self.assertEqual(self.r("van egy szabad órám pénteken?").args, {"day": "2026-12-11", "minutes": 60})
        self.assertEqual(self.r("ráérek kedden?").name, "calendar.free")
        self.assertIsNone(self.r("szabadítsd fel a memóriát"))

    def test_book_phrases(self):
        x = self.r("foglald le kedden 10-re: megbeszélés Péterrel")
        self.assertEqual((x.name, x.args), ("calendar.book", {"day": TUE, "start": "10:00", "title": "Megbeszélés Péterrel"}))
        x = self.r("foglalj kedden 14:30-kor egy órára fogorvos")
        self.assertEqual(x.args, {"day": TUE, "start": "14:30", "minutes": 60, "title": "Fogorvos"})
        x = self.r("foglalj pénteken 9-11 között műhelymunka")
        self.assertEqual(x.args, {"day": "2026-12-11", "start": "09:00", "end": "11:00", "title": "Műhelymunka"})
        self.assertIsNone(self.r("foglalj le valamit"))                  # idő nélkül: a régi útvonal kérdez

    def test_minutes(self):
        for t, m in (("fél órára", 30), ("másfél órára", 90), ("2 órára", 120), ("45 percre", 45), ("egy szabad órám", 60), ("", 0)):
            self.assertEqual(parse_minutes(fold(t)), m, t)


class Recognition(unittest.TestCase):
    def test_assess(self):
        self.assertEqual(assess("van szabad időpontom kedden", 0.91), (False, ""))
        self.assertTrue(assess("van szabad időpontom kedden", CONF_MIN - 0.1)[0])
        self.assertTrue(assess("Feliratok: Amara.org közösség")[0])
        self.assertTrue(assess("[ZENE]")[0])
        self.assertTrue(assess("ö")[0])
        self.assertTrue(assess("igen igen igen igen igen igen igen")[0])
        self.assertFalse(assess("igen")[0])

    def test_token_confidence(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "ki.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"transcription": [{"tokens": [{"text": "[_BEG_]", "p": 0.1}, {"text": " van", "p": 0.9},
                                                     {"text": " szabad", "p": 0.7}, {"text": "[_TT_50]", "p": 0.01}]}]}, f)
        self.assertEqual(token_confidence(p), 0.8)
        self.assertIsNone(token_confidence(os.path.join(d, "nincs.json")))

    def test_transcribe_ex_and_fallback(self):
        d = tempfile.mkdtemp()
        for n in ("whisper-cli.exe", "ggml-small.bin"):
            open(os.path.join(d, n), "wb").close()
        wav = to_wav(b"\x10\x00" * 16000)
        calls = []

        class R:
            def __init__(self, code, out=b"van szabad idopontom"):
                self.returncode, self.stdout, self.stderr = code, out, b""

        def run_ok(cmd, **k):
            calls.append(cmd)
            if "-ojf" in cmd:
                with open(cmd[cmd.index("-of") + 1] + ".json", "w", encoding="utf-8") as f:
                    json.dump({"transcription": [{"tokens": [{"text": " van", "p": 0.4}, {"text": " x", "p": 0.5}]}]}, f)
            return R(0)
        v = Voice(d, run=run_ok)
        v.whisper = lambda: os.path.join(d, "whisper-cli.exe")
        v.model = lambda: os.path.join(d, "ggml-small.bin")
        r = v.transcribe_ex(wav)
        self.assertEqual((r["text"], r["conf"]), ("van szabad idopontom", 0.45))

        def run_old(cmd, **k):
            calls.append(cmd)
            return R(1) if "-ojf" in cmd else R(0)
        v2 = Voice(d, run=run_old)
        v2.whisper, v2.model = v.whisper, v.model
        r = v2.transcribe_ex(wav)
        self.assertEqual((r["text"], r["conf"]), ("van szabad idopontom", None))
        self.assertFalse(v2.json_ok)
        self.assertTrue(Voice.json_ok)                       # osztályszinten nem romlik el


class HoldPlayer:
    """Félbeszakítható lejátszó: addig „szól”, amíg a stop-esemény be nem áll (vagy 3 mp)."""
    takes_stop = True

    def __init__(self):
        self.started, self.stopped = threading.Event(), False

    def __call__(self, wav, stop=None):
        self.started.set()
        if stop is not None and stop.wait(3):
            self.stopped = True


class HeadsetG5(unittest.TestCase):
    def setUp(self):
        self.a, *_ = make(clock=Clock(NOW))
        self.app = W12.app_for(self.a)
        self.v = W12.FakeVoice()
        self.a.toolbox.voice = self.v
        self.hs = W12.FakeHS()
        self.vm = VoiceMode(self.app, self.hs, clock=W12.Clk())
        self.vm.sync_check = True
        self.app.voicemode = self.vm

    def test_button_interrupts_speech(self):
        from alfred.headset import Headset
        pl = HoldPlayer()
        self.vm.hs = Headset(self.v, player=pl)
        t = threading.Thread(target=self.vm.say, args=("hosszú válasz",))
        t0 = time.monotonic()
        t.start()
        self.assertTrue(pl.started.wait(2))
        self.assertTrue(self.vm.speaking)
        r = self.vm.press("gomb")
        t.join(2)
        self.assertEqual(r["text"], "félbeszakítva")
        self.assertTrue(pl.stopped)
        self.assertLess(time.monotonic() - t0, 2.5)
        self.assertFalse(self.vm.speaking)
        self.assertFalse(self.vm.busy)                      # a gomb nem indított új felvételt

    def test_no_voice_barge_in(self):
        self.assertFalse(self.vm.interrupt())               # csendben nincs mit félbeszakítani
        import inspect
        src = inspect.getsource(VoiceMode.listen_loop)
        self.assertIn("self.active", src)                   # hangmódban (és felolvasáskor) nincs folyamatos figyelés

    def test_unsure_asks_back_then_runs_on_yes(self):
        self.vm.start("teszt")
        out = self.vm.handle_text("van szabad időpontom kedden", conf=0.3)
        self.assertIn("Nem vagyok biztos", out)
        self.assertIn("„van szabad időpontom kedden”", out)
        out = self.vm.handle_text("igen")
        self.assertIn("Kedd (december 15.)", out)

    def test_unsure_then_no(self):
        self.vm.start("teszt")
        self.vm.handle_text("foglald le kedden 10-re", conf=0.2)
        out = self.vm.handle_text("nem")
        self.assertIn("elvetettem", out)
        self.assertIsNone(self.a.pending)

    def test_voice_booking_asks_for_tap(self):
        self.vm.start("teszt")
        out = self.vm.handle_text("foglald le kedden 10-re: megbeszélés", conf=0.95)
        self.assertIn("csak koppintással", out)
        self.assertNotIn("Jóváhagyod?", out)
        self.assertIsNotNone(self.a.pending)
        out = self.vm.handle_text("igen", conf=0.95)
        self.assertIn("Hangból nem hagyok jóvá", out)
        self.assertEqual(self.a.store.list_events(), [])


class G5Web(_t2.WebW2Tests):
    def test_team_endpoint(self):
        pass

    def test_state_has_pending_summary(self):
        self.a.handle("foglald le kedden 10-re: megbeszélés")
        code, st = self.req("/api/state")
        self.assertTrue(st["pending"])
        self.assertIn("Foglalás a naptárba", st["pending_summary"])

    def test_stt_reports_uncertainty(self):
        class V:
            def transcribe_ex(self, wav):
                return {"text": "foglald le kedden", "conf": 0.31}
        self.a.toolbox.voice = V()
        import urllib.request
        wav = to_wav(b"\x10\x00" * 16000)
        r = urllib.request.Request(self.base + "/api/voice/stt", data=wav,
                                   headers={"Authorization": "Bearer " + self.tok, "Content-Type": "audio/wav"})
        with urllib.request.urlopen(r, timeout=10) as resp:
            d = json.loads(resp.read().decode())
        self.assertEqual((d["unsure"], d["conf"]), (True, 0.31))
        self.assertIn("bizonyosság", d["why"])

    def test_ui(self):
        from alfred.uiw60 import VOX_JS
        from alfred.webui import INDEX_HTML
        self.assertNotIn("innerHTML", VOX_JS)
        self.assertIn("say('igen')", VOX_JS)
        self.assertIn("spkAudio.pause();toast('Felolvasás megszakítva.')", INDEX_HTML)    # gomb = félbeszakítás
        self.assertIn("if(j.unsure)", INDEX_HTML)


if __name__ == "__main__":
    unittest.main()
