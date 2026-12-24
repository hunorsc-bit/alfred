"""W12: hangmód Bluetooth-fülhallgatón (AirPods Pro) – kérdés gombnyomással, válasz a fülhallgatóban.

- Indítás: a fülhallgató lejátszás/szünet gombja (a tálca médiagomb-gyorsbillentyűje → /api/shell/voice/press), vagy
  beállítható folyamatos ébresztőszó (voice.listen). Minden kérdés előtt gombnyomás.
- Felvétel: ffmpeg DirectShow-bemenet a beállított eszközről (voice.device), 16 kHz mono; beszédfelismerés-alapú
  vágás (csend után leáll, legfeljebb 12 mp). Átírás: a helyi whisper (voice.py). Válasz: Piper → alapértelmezett
  hangkimenet (a csatlakoztatott fülhallgató).
- Vége: kimondott paranccsal („hangmód vége”, „köszönöm, elég”), a fülhallgató lecsatlakozásakor, vagy tétlenség után.
- Hangból pusztító művelet soha, jóváhagyni sem lehet (channel="voice", a core gondoskodik róla).
"""
import io
import math
import re
import struct
import subprocess
from . import spawn
import threading
import time
import wave

from .wake import _fold, call_command, is_wake_phrase

RATE = 16000
CHUNK = 3200                      # 100 ms (16 bit mono)
END = re.compile(r"\b(hangmod vege|hangmodot? (?:kikapcsol|leall)\w*|koszonom,? (?:ennyi|eleg)|eleg (?:lesz|volt)|hangszorora|vege a hangmodnak)\b")
START = re.compile(r"\b(hangmod(?: be| indul\w*| kapcsol\w*)?)\b")


def _kill(p):
    try:
        p.kill()
    except Exception:
        pass


def device_names(stderr: str) -> list:
    """`ffmpeg -list_devices true -f dshow -i dummy` kimenetéből a hangbemenetek nevei."""
    return [m.group(1) for m in re.finditer(r'"([^"]+)"\s*\(audio\)', stderr or "")]


def pick_device(names, wanted: str):
    """A beállított név (pl. „AirPods Pro”) első találata; üres beállításnál fülhallgató-szerű eszköz."""
    w = _fold(wanted).strip()
    if w:
        hit = next((n for n in names if w in _fold(n)), None)
        if hit:
            return hit
        words = [x for x in re.split(r"[^a-z0-9]+", w) if len(x) > 2]
        return next((n for n in names if words and all(x in _fold(n) for x in words)), None)
    return next((n for n in names if re.search(r"airpods|headset|hands-free|fulhallgato|bluetooth", _fold(n))), None)


def rms(chunk: bytes) -> float:
    n = len(chunk) // 2
    if not n:
        return 0.0
    s = struct.unpack("<%dh" % n, chunk[:n * 2])
    return math.sqrt(sum(x * x for x in s) / n)


def segment(read, max_sec=12.0, wait_sec=6.0, silence_sec=1.2, min_speech=0.3):
    """PCM-folyamból (read(n) -> bytes) a beszédszakasz: az első beszédtől a csendig (vagy max_sec-ig).
    -> bytes (16 bites mono PCM) vagy b"" ha nem szólalt meg senki wait_sec alatt."""
    pre, out = [], []
    floor, n0 = None, 0
    speaking, quiet, spoken, t = False, 0.0, 0.0, 0.0
    while True:
        c = read(CHUNK)
        if not c:
            break
        t += len(c) / (2 * RATE)
        r = rms(c)
        if floor is None or n0 < 3:                     # első 300 ms: zajszint
            floor = r if floor is None else (floor * n0 + r) / (n0 + 1)
            n0 += 1
        thr = max(350.0, (floor or 0) * 3.0)
        if not speaking:
            pre = (pre + [c])[-3:]                      # 300 ms előtét, hogy a szó eleje meglegyen
            if r > thr:
                speaking, out = True, list(pre)
                spoken = 0.0
            elif t > wait_sec:
                return b""
            continue
        out.append(c)
        if r > thr:
            quiet, spoken = 0.0, spoken + len(c) / (2 * RATE)
        else:
            quiet += len(c) / (2 * RATE)
        if (quiet >= silence_sec and spoken >= min_speech) or t >= wait_sec + max_sec:
            break
    return b"".join(out) if spoken >= min_speech else b""


def to_wav(pcm: bytes) -> bytes:
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm)
    return b.getvalue()


def tone(freqs=(880,), ms=110, vol=0.25) -> bytes:
    pcm = bytearray()
    for f in freqs:
        n = int(RATE * ms / 1000)
        for i in range(n):
            env = min(1.0, i / 160, (n - i) / 160)
            pcm += struct.pack("<h", int(32767 * vol * env * math.sin(2 * math.pi * f * i / RATE)))
    return to_wav(bytes(pcm))


def wav_seconds(wav: bytes) -> float:
    try:
        with wave.open(io.BytesIO(wav)) as w:
            return w.getnframes() / float(w.getframerate() or RATE)
    except Exception:
        return 0.0


CUES = {"listen": tone((660, 990)), "ok": tone((990,), 70), "error": tone((440, 330)), "end": tone((990, 660, 440), 90)}


class Headset:
    """Eszközkeresés, felvétel és lejátszás (Windows: ffmpeg/dshow + winsound). A tesztek mindent kicserélnek."""

    def __init__(self, voice, popen=spawn.popen, run=spawn.run, player=None):
        self.voice, self.popen, self.runp = voice, popen, run
        self.player = player

    def _ff(self):
        return self.voice.ffmpeg() if self.voice is not None else None

    def devices(self) -> list:
        ff = self._ff()
        if not ff:
            return []
        try:
            r = self.runp([ff, "-hide_banner", "-list_devices", "true", "-f", "dshow", "-i", "dummy"], capture_output=True, timeout=15,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except Exception:
            return []
        return device_names((r.stderr or b"").decode("utf-8", "replace") + (r.stdout or b"").decode("utf-8", "replace"))

    def find(self, wanted: str):
        return pick_device(self.devices(), wanted)

    def record(self, device: str, max_sec=12.0, wait_sec=6.0) -> bytes:
        ff = self._ff()
        if not ff:
            raise RuntimeError("az ffmpeg nincs telepítve (menu.cmd → 9: Hang)")
        p = self.popen([ff, "-hide_banner", "-loglevel", "error", "-f", "dshow", "-audio_buffer_size", "50", "-i", "audio=" + device,
                        "-ac", "1", "-ar", str(RATE), "-f", "s16le", "pipe:1"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                       stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        guard = threading.Timer(wait_sec + max_sec + 5, lambda: _kill(p))     # beragadt eszköz: a read b""-t kap
        guard.daemon = True
        guard.start()
        try:
            pcm = segment(p.stdout.read, max_sec=max_sec, wait_sec=wait_sec)
        finally:
            guard.cancel()
            try:
                p.kill()
            except Exception:
                pass
        return to_wav(pcm) if pcm else b""

    def play(self, wav: bytes, stop=None):
        """Lejátszás; `stop` (threading.Event) beállításakor azonnal elhallgat (6.0 G5: félbeszakítás gombbal)."""
        if self.player is not None:
            return self.player(wav, stop) if stop is not None and getattr(self.player, "takes_stop", False) else self.player(wav)
        try:
            import winsound
        except ImportError:
            return None
        if stop is None:
            winsound.PlaySound(wav, winsound.SND_MEMORY)
            return None
        import os
        import tempfile
        fd, path = tempfile.mkstemp(prefix="alfred-hang-", suffix=".wav")     # SND_ASYNC csak fájlból megy
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(wav)
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
            end = time.monotonic() + wav_seconds(wav) + 0.2
            while time.monotonic() < end:
                if stop.wait(0.05):
                    winsound.PlaySound(None, 0)                  # azonnali elhallgatás
                    break
        finally:
            try:
                os.remove(path)
            except OSError:
                pass


class VoiceMode:
    """A hangmód állapota és menete. press() a gombnyomás; tick() a webes őrszálból 5 mp-enként."""

    def __init__(self, app, headset: Headset, clock=time.monotonic):
        self.app, self.hs, self.clock = app, headset, clock
        self.active = False
        self.busy = False
        self.last = 0.0
        self.last_check = 0.0
        self.device = None
        self.log = []                  # [(idő, ki, szöveg)] – a felületnek, az utolsó 20
        self.reason = ""
        self.listen_thread = None
        self._lock = threading.Lock()
        self.speaking = False              # 6.0 (G5): felolvasás közben a gomb félbeszakít
        self._stop_speech = threading.Event()
        self.unsure = None                 # 6.0 (G5): bizonytalanul felismert mondat – visszakérdezés után fut

    @property
    def a(self):
        return self.app.alfred

    def _set(self, key, default=None):
        st = getattr(self.a, "settings", None)
        try:
            return st.get(key) if st is not None else default
        except Exception:
            return default

    def _flag(self, key, default=False):
        st = getattr(self.a, "settings", None)
        try:
            return st.flag(key) if st is not None else default
        except Exception:
            return default

    def _note(self, who, text):
        self.log = (self.log + [(time.strftime("%H:%M:%S"), who, str(text)[:400])])[-20:]
        try:
            self.app.push({"topic": "voice.mode", "ts": "", "data": {"who": who, "active": self.active}})
        except Exception:
            pass

    def status(self) -> dict:
        return {"active": self.active, "busy": self.busy, "device": self.device or "", "wanted": self._set("voice.device", "") or "",
                "button": self._flag("voice.button", True), "listen": self._flag("voice.listen", False),
                "idle_min": int(self._set("voice.idle_min", 30) or 30), "reason": self.reason,
                "idle_left": (max(0, int(int(self._set("voice.idle_min", 30) or 30) * 60 - (self.clock() - self.last))) if self.active else None),
                "log": [{"ts": t, "who": w, "text": x} for t, w, x in self.log]}

    def start(self, why="kérésre"):
        self.active, self.last, self.reason = True, self.clock(), ""
        self.a.store.audit("voice_mode", {"on": True, "why": why}, "user")
        self._note("sys", f"Hangmód bekapcsolva ({why}).")

    def stop(self, why: str, cue=True):
        if not self.active:
            return
        self.active, self.reason = False, why
        self.a.store.audit("voice_mode", {"on": False, "why": why}, "user")
        self._note("sys", f"Hangmód vége: {why}.")
        if cue:
            self._play(CUES["end"])

    def _play(self, wav):
        try:
            self.hs.play(wav)
        except Exception:
            pass

    def say(self, text: str):
        """Felolvasás a fülhallgatóba (Piper). A modellel nem fut egyszerre (a webes zár)."""
        v = getattr(self.a.toolbox, "voice", None)
        if v is None or not str(text or "").strip():
            return False
        if not self.app.lock.acquire(timeout=90):
            return False
        try:
            if hasattr(v, "preferred"):
                v.preferred = self._set("voice.piper_voice", "") or ""
            wav = v.speak(text)
        except Exception:
            return False
        finally:
            self.app.lock.release()
        self._stop_speech.clear()
        self.speaking = True
        try:
            try:
                self.hs.play(wav, self._stop_speech)
            except TypeError:                              # régi lejátszó: nem félbeszakítható
                self.hs.play(wav)
        except Exception:
            pass
        finally:
            self.speaking = False
        return True

    def interrupt(self, source="gomb") -> bool:
        """Félbeszakítás – CSAK gombbal (fülhallgató-gomb, koppintás); hangra figyelés felolvasás közben nincs."""
        if not self.speaking:
            return False
        self._stop_speech.set()
        self.a.store.audit("voice_interrupt", {"source": source}, "user")
        self._note("sys", "Félbeszakítva (gomb).")
        return True

    def press(self, source="gomb") -> dict:
        """Gombnyomás: felvétel → átírás → válasz a fülhallgatóban. Háttérszálon; azonnal visszatér."""
        if self.interrupt(source):
            return {"ok": True, "text": "félbeszakítva"}
        with self._lock:
            if self.busy:
                return {"ok": False, "text": "már figyelek / dolgozom"}
            self.busy = True
        threading.Thread(target=self._turn, args=(source,), daemon=True, name="alfred-hangmod").start()
        return {"ok": True, "text": "figyelek"}

    def _device(self):
        if not self.device:
            self.device = self.hs.find(self._set("voice.device", "") or "")
        return self.device

    def _turn(self, source):
        try:
            dev = self._device()
            if not dev:
                self.reason = "nem találom a fülhallgató mikrofonját (Gépház → Hang → Fülhallgató)"
                self._note("sys", self.reason)
                self._play(CUES["error"])
                return
            self._play(CUES["listen"])
            wav = self.hs.record(dev)
            if not wav:
                self._play(CUES["error"])
                self._note("sys", "nem hallottam semmit")
                return
            v = getattr(self.a.toolbox, "voice", None)
            if v is None:
                return
            if not self.app.lock.acquire(timeout=60):
                self._play(CUES["error"])
                return
            conf = None
            try:
                if hasattr(v, "transcribe_ex"):
                    r = v.transcribe_ex(wav)
                    text, conf = r["text"], r.get("conf")
                else:
                    text = v.transcribe(wav)
            except Exception as e:
                self._note("sys", f"beszédfelismerés: {e}")
                self._play(CUES["error"])
                return
            finally:
                self.app.lock.release()
            self.handle_text(text, source, conf=conf)
        finally:
            self.busy = False

    def handle_text(self, text: str, source="gomb", conf=None) -> str:
        """Az átírt mondat feldolgozása (külön is hívható: tesztek, folyamatos figyelés)."""
        text = (text or "").strip()
        if not text:
            return ""
        self._note("me", text)
        self.last = self.clock()
        f = re.sub(r"[^a-z ,]", "", _fold(text))
        # 6.0 (G5): visszakérdezés – a bizonytalanul hallott mondat csak megerősítés után fut
        if self.unsure is not None:
            prev, self.unsure = self.unsure, None
            if f.strip(" ,") in ("igen", "igen jo", "jo", "pontosan", "igen pontosan", "aha", "persze", "jol"):
                text, f, conf = prev, re.sub(r"[^a-z ,]", "", _fold(prev)), None
            elif f.strip(" ,") in ("nem", "nem jo", "megse", "hagyd", "rossz"):
                out = "Rendben, elvetettem. Nyomd meg a gombot, és mondd újra."
                self._reply(out)
                return out
        from .voice60 import assess
        bad, why = assess(text, conf)
        if bad and not is_wake_phrase(text) and not END.search(f):
            self.unsure = text if len(re.sub(r"[^a-z]", "", _fold(text))) >= 3 else None
            out = (f"Nem vagyok biztos benne, hogy jól értettem ({why}): „{text[:160]}”. Ha így van, nyomd meg a gombot és mondd: "
                   "igen. Ha nem, mondd újra." if self.unsure else "Nem értettem. Nyomd meg a gombot, és mondd újra.")
            self.a.store.audit("voice_unsure", {"why": why}, "user")
            self._reply(out)
            return out
        wk = getattr(self.app, "wake", None)
        if is_wake_phrase(text):
            if not self.active:
                self.start("megjött apu")
            if wk is not None and not wk.awake():
                wk.start(source="voice")
                out = "Szia, itthon vagy! Indítom a rendszert, a végén beszámolok."
            else:
                out = "Szia, itthon vagy! Minden fut. Miben segíthetek?"
            self._reply(out)
            return out
        if END.search(f):
            self._reply("Rendben, a hangmód kikapcsolva. Ha kellek, nyomd meg a gombot.")
            self.stop("kimondott paranccsal", cue=False)
            return "stop"
        if not self.active:
            self.start(source)
        if START.fullmatch(f.strip(" ,")):
            out = "Hangmód bekapcsolva. Gombnyomás után kérdezz."
            self._reply(out)
            return out
        if not self.app.lock.acquire(timeout=90):
            self._reply("Most éppen dolgozom, kérlek, próbáld újra egy kicsit később.")
            return ""
        try:
            r = self.a.handle(text[:2000], channel="voice")
            out = r.text
            if getattr(r, "kind", "") == "approval":       # 6.0 (G5): jóváhagyás csak koppintással – jelzés a felületre/telefonra
                out = out.split("Jóváhagyod?")[0].rstrip() + ("\nJóváhagyni csak koppintással lehet: a felületen és a "
                                                              "telefonon megjelent az „Igen, jóváhagyom” gomb.")
                nt = getattr(self.a, "notifier", None)
                if nt is not None:
                    try:
                        nt.notify("info", "herald", "Jóváhagyásra vár (hangmód)", "Koppints az Alfréd felületén: Igen / Nem.",
                                  dedupe_key="voice-approval", ttl_min=10)
                    except Exception:
                        pass
        except Exception as e:
            out = f"Hiba történt: {type(e).__name__}."
        finally:
            self.app.lock.release()
        self._reply(out)
        return out

    def _reply(self, text):
        self._note("bot", text)
        if not self.say(text):
            self._play(CUES["ok"])

    def mirror(self, text: str):
        """Hangmódban a beírt kérdésekre adott válasz is a fülhallgatóba megy (más utasításig)."""
        if self.active and text:
            self.last = self.clock()
            threading.Thread(target=self.say, args=(text,), daemon=True).start()

    def tick(self):
        if not self.active:
            return
        idle = int(self._set("voice.idle_min", 30) or 30)
        if not self.busy and self.clock() - self.last > idle * 60:
            self.stop(f"{idle} perc tétlenség")
            return
        if self.clock() - self.last_check >= 60 and not self.busy and not getattr(self, "_checking", False):
            self.last_check = self.clock()
            if self.sync_check:
                self._check()
            else:
                self._checking = True
                threading.Thread(target=self._check, daemon=True).start()

    sync_check = False                   # tesztekben: azonnal

    def _check(self):
        try:
            dev = self.hs.find(self._set("voice.device", "") or "")
            if not self.active:
                return
            if not dev:
                self.device = None
                self.stop("a fülhallgató lecsatlakozott", cue=False)
                nt = getattr(self.a, "notifier", None)
                if nt:
                    try:
                        nt.notify("info", "herald", "Hangmód vége: a fülhallgató lecsatlakozott.", dedupe_key="hs-off", ttl_min=30, channels=())
                    except Exception:
                        pass
            else:
                self.device = dev
        finally:
            self._checking = False

    # ---- folyamatos ébresztőszó (beállítás; alapból ki)
    def listen_loop(self, stop: threading.Event):
        """Folyamatos figyelés: „megjött apu” (ébresztés) vagy „Alfréd, …” (egyszeri parancs). Hangmódban (self.active) és
        felolvasás közben nem figyel; csak a beszédszakaszokat írja át, és csak az ébresztőszóval kezdődő mondat fut."""
        while not stop.wait(2):
            st = self.listen_once()
            if st in ("nincs mikrofon", "felvételi hiba"):
                stop.wait(58 if st == "nincs mikrofon" else 30)

    def _listen_device(self):
        """A fülhallgató mikrofonja; ha nincs, és engedett (voice.listen_any_mic), a gép első mikrofonja (pl. a Legion Go-é)."""
        dev = self._device()
        if dev or not self._flag("voice.listen_any_mic", True):
            return dev
        if self._mic is None:
            try:
                names = self.hs.devices() if hasattr(self.hs, "devices") else []
            except Exception:
                names = []
            self._mic = names[0] if names else ""
        return self._mic or None

    _mic = None

    def listen_once(self) -> str:
        """Egy figyelési kör (a ciklusból és a tesztekből). -> állapot: ki | foglalt | akku | nincs mikrofon | felvételi hiba |
        csend | nem ébresztőszó | ébresztés | parancs"""
        if not self._flag("voice.listen", False):
            return "ki"
        if self.busy or self.active or self.speaking:
            return "foglalt"
        pm = getattr(self.a, "power", None)
        try:
            if pm is not None and not pm.policy()["background_ok"] and not self._flag("voice.listen_battery", False):
                return "akku"
        except Exception:
            pass
        dev = self._listen_device()
        if not dev:
            return "nincs mikrofon"
        try:
            wav = self.hs.record(dev, max_sec=8, wait_sec=30)
        except Exception:
            return "felvételi hiba"
        if not wav:
            return "csend"
        v = getattr(self.a.toolbox, "voice", None)
        if v is None or not self.app.lock.acquire(blocking=False):
            return "foglalt"
        try:
            text = v.transcribe(wav)
        except Exception:
            text = ""
        finally:
            self.app.lock.release()
        if is_wake_phrase(text):
            self.busy = True
            try:
                self.handle_text(text, "ébresztőszó")
            finally:
                self.busy = False
            return "ébresztés"
        hit, rest = call_command(text, self._set("voice.wake_word", "Alfréd") or "Alfréd")
        if not hit:
            return "nem ébresztőszó"                     # a többi beszédet nem tároljuk, nem naplózzuk
        self.a.store.audit("voice_wake_word", {"with_command": bool(rest)}, "user")
        self.busy = True
        try:
            if rest:
                self.handle_text(rest, "ébresztőszó")
            else:
                self._turn("ébresztőszó")                  # „Alfréd!” → jelzőhang, és meghallgatja a kérdést
        finally:
            self.busy = False
            if self.active:                                # egyszeri parancs: utána tovább figyel (nem marad hangmódban)
                self.active = False
                self._note("sys", "Kész – tovább figyelem az ébresztőszót.")
        return "parancs"
