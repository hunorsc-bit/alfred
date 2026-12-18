"""Hang (W6, Herald): helyi beszédfelismerés (whisper.cpp) és felolvasás (Piper) – internet és felhő nélkül.

- A böngésző beszédfelismerését NEM használjuk (felhőalapú lehet, A30): a felület 16 kHz-es mono WAV-ot rögzít,
  és azt a gépen futó whisper-cli írja át.
- A Piper (GPL) KÜLÖN FOLYAMATKÉNT fut, a kódját nem linkeljük (A50).
- A beszédfelismerés, a felolvasás és a modell-generálás SOHA nem fut egyszerre: a webes réteg ugyanazt a zárat
  használja hozzájuk, mint a chathez (foglalt Alfrédnél 409).
- Hangból pusztító művelet soha, és hangból nem lehet jóváhagyni: a jóváhagyás koppintás vagy beírt „igen” (core).
Elrendezés (a „Hang telepítése” menüpont tölti le, hash-ellenőrzéssel):
  <ALFRED_HOME>/hang/whisper/whisper-cli.exe   <ALFRED_HOME>/hang/models/ggml-*.bin
  <ALFRED_HOME>/hang/piper/piper.exe           <ALFRED_HOME>/hang/voices/hu_HU-*.onnx (+ .onnx.json)
"""
import glob
import io
import os
import re
import subprocess
from . import spawn
import tempfile
import wave

MAX_SECONDS = 60
MAX_WAV = 16000 * 2 * MAX_SECONDS + 4096          # 16 kHz, 16 bit, mono
MAX_TTS_CHARS = 600
NOISE = re.compile(r"\[(?:BLANK_AUDIO|MUSIC|NOISE|ZENE|ZAJ|SILENCE|.{0,30}?)\]|\((?:zene|nevetés|taps|music)\)", re.I)


class VoiceError(Exception):
    pass


def _first(patterns):
    for p in patterns:
        hits = sorted(glob.glob(p, recursive=True))
        if hits:
            return hits[0]
    return None


def check_wav(data: bytes, max_sec: int = None) -> float:
    """Csak 16 kHz, 16 bites, mono PCM WAV, legfeljebb 60 mp (Telegram-hangjegyzetnél 300). -> hossz másodpercben"""
    max_sec = max_sec or MAX_SECONDS
    if not data or len(data) > 16000 * 2 * max_sec + 4096 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise VoiceError("16 kHz-es mono WAV kell (legfeljebb 60 mp)")
    try:
        with wave.open(io.BytesIO(data)) as w:
            if w.getnchannels() != 1 or w.getsampwidth() != 2 or w.getframerate() != 16000 or w.getcomptype() != "NONE":
                raise VoiceError("16 kHz-es, 16 bites mono PCM WAV kell")
            secs = w.getnframes() / 16000.0
    except (wave.Error, EOFError) as e:
        raise VoiceError(f"hibás WAV: {e}")
    if secs < 0.3:
        raise VoiceError("túl rövid felvétel")
    if secs > max_sec + 0.5:
        raise VoiceError(f"legfeljebb {max_sec} mp-es felvétel")
    return secs


def clean_transcript(out: str) -> str:
    lines = []
    for l in (out or "").splitlines():
        l = re.sub(r"^\s*\[\d\d:\d\d[:.\d]*\s*-->\s*\d\d:\d\d[:.\d]*\]\s*", "", l)
        l = NOISE.sub(" ", l).strip()
        if l:
            lines.append(l)
    return " ".join(" ".join(lines).split())[:2000]


def token_confidence(path: str):
    """whisper.cpp -ojf kimenet: a szöveges tokenek átlagos valószínűsége (a [_BEG_] stb. speciális tokenek nélkül)."""
    import json
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    ps = []
    for seg in data.get("transcription") or []:
        for t in seg.get("tokens") or []:
            txt = str(t.get("text") or "")
            if txt.startswith("[_") or not txt.strip() or "p" not in t:
                continue
            try:
                ps.append(float(t["p"]))
            except (TypeError, ValueError):
                continue
    return round(sum(ps) / len(ps), 3) if ps else None


def tts_text(text: str) -> str:
    """Felolvasható szöveg: jelölések, URL-ek, emojik nélkül, számok/dátumok betűvel (M6.2), legfeljebb 600 karakter, mondathatáron vágva."""
    t = re.sub(r"https?://\S+", " link ", str(text or ""))
    t = re.sub(r"[`*_#>|•✓✗⚠→←]+", " ", t)
    from .hufmt import speakable
    t = speakable(t)                                  # M6.2: dátum, idő, összeg, szám betűvel (a Piper így ejti jól)
    t = re.sub(r"[^\w\s.,;:!?()'\"%/+\-–—„”€$]", " ", t)
    t = " ".join(t.split())
    if len(t) > MAX_TTS_CHARS:
        cut = t[:MAX_TTS_CHARS]
        p = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
        t = cut[:p + 1] if p > 200 else cut
    return t


class Voice:
    def __init__(self, base_dir: str, run=spawn.run, threads: int = 4):
        self.base, self.run, self.threads = base_dir, run, threads

    # ---- összetevők
    def whisper(self):
        b = self.base
        return _first([os.path.join(b, "whisper", "whisper-cli.exe"), os.path.join(b, "whisper", "**", "whisper-cli.exe"),
                       os.path.join(b, "whisper", "whisper-cli"), os.path.join(b, "whisper", "main.exe")])

    def model(self):
        return _first([os.path.join(self.base, "models", "ggml-*.bin")])

    def piper(self):
        b = self.base
        return _first([os.path.join(b, "piper", "piper.exe"), os.path.join(b, "piper", "piper", "piper.exe"),
                       os.path.join(b, "piper", "piper")])

    preferred = ""                                   # W11: a Gépházban választott hang (fájlnév töredéke, pl. „berta”)

    def voices(self) -> list:
        return sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(self.base, "voices", "*.onnx"))
                      if os.path.exists(p + ".json"))

    def voice(self):
        if self.preferred:
            hit = _first([os.path.join(self.base, "voices", f"*{self.preferred}*.onnx")])
            if hit:
                return hit
        return _first([os.path.join(self.base, "voices", "hu_HU-*.onnx"), os.path.join(self.base, "voices", "*.onnx")])

    def ffmpeg(self):
        return _first([os.path.join(self.base, "ffmpeg", "**", "ffmpeg.exe"), os.path.join(self.base, "ffmpeg", "ffmpeg")])

    def to_wav(self, data: bytes, timeout: int = 60) -> bytes:
        """W11: Telegram-hangjegyzet (OGG/Opus) → 16 kHz mono WAV az ffmpeggel (külön folyamat, fix paranccsal)."""
        ff = self.ffmpeg()
        if not ff:
            raise VoiceError("a hangjegyzethez ffmpeg kell (menu.cmd → H: Hang telepítése)")
        if not data or len(data) > 20 * 1024 * 1024:
            raise VoiceError("túl nagy hangfájl")
        try:
            r = self.run([ff, "-hide_banner", "-loglevel", "error", "-i", "pipe:0", "-t", "300", "-ac", "1", "-ar", "16000",
                          "-sample_fmt", "s16", "-f", "wav", "pipe:1"], input=data, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            raise VoiceError("az átalakítás túl sokáig tartott")
        if r.returncode != 0 or not r.stdout:
            raise VoiceError("a hangfájl nem alakítható át")
        out = r.stdout
        if out[:4] == b"RIFF" and len(out) > 44:                # pipe-os WAV: a méretmezők 0xFFFFFFFF-ek → javítjuk
            import struct
            out = out[:4] + struct.pack("<I", len(out) - 8) + out[8:40] + struct.pack("<I", len(out) - 44) + out[44:]
        return out

    def status(self) -> dict:
        w, m, p, v = self.whisper(), self.model(), self.piper(), self.voice()
        return {"stt": bool(w and m), "tts": bool(p and v and os.path.exists((v or "") + ".json")),
                "whisper": w, "model": os.path.basename(m) if m else None, "piper": p, "voice": os.path.basename(v) if v else None,
                "dir": self.base}

    def status_text(self) -> str:
        s = self.status()
        a = f"Beszédfelismerés: {'kész (' + s['model'] + ')' if s['stt'] else 'nincs telepítve'}"
        b = f"Felolvasás: {'kész (' + s['voice'] + ')' if s['tts'] else 'nincs telepítve'}"
        tail = "" if s["stt"] and s["tts"] else "\nTelepítés: menu.cmd → „Hang telepítése” (internet kell, ellenőrzött letöltés)."
        return f"{a}\n{b}{tail}"

    # ---- beszéd → szöveg
    def transcribe(self, wav: bytes, timeout: int = 120, max_sec: int = None) -> str:
        w, m = self.whisper(), self.model()
        if not (w and m):
            raise VoiceError("a beszédfelismerés nincs telepítve (menu.cmd → Hang telepítése)")
        check_wav(wav, max_sec)
        d = tempfile.mkdtemp(prefix="alfred-hang-")
        p = os.path.join(d, "be.wav")
        try:
            with open(p, "wb") as f:
                f.write(wav)
            r = self.run([w, "-m", m, "-f", p, "-l", "hu", "-nt", "-np", "-t", str(self.threads)],
                         capture_output=True, timeout=timeout)
            if r.returncode != 0:
                raise VoiceError(f"a beszédfelismerés hibával állt le (kód {r.returncode})")
            return clean_transcript(r.stdout.decode("utf-8", "replace"))
        except subprocess.TimeoutExpired:
            raise VoiceError("a beszédfelismerés túl sokáig tartott")
        finally:
            for x in os.listdir(d):
                try:
                    os.remove(os.path.join(d, x))
                except OSError:
                    pass
            try:
                os.rmdir(d)
            except OSError:
                pass

    json_ok = True                      # 6.0 (G5): a whisper tud-e token-valószínűséget adni (-ojf); hibánál kikapcsol

    def transcribe_ex(self, wav: bytes, timeout: int = 120, max_sec: int = None) -> dict:
        """Átírás + felismerési bizonyosság (a tokenek átlagos valószínűsége, 0–1; None, ha a whisper nem adja)."""
        w, m = self.whisper(), self.model()
        if not (w and m):
            raise VoiceError("a beszédfelismerés nincs telepítve (menu.cmd → Hang telepítése)")
        if not self.json_ok:
            return {"text": self.transcribe(wav, timeout, max_sec), "conf": None}
        check_wav(wav, max_sec)
        d = tempfile.mkdtemp(prefix="alfred-hang-")
        p = os.path.join(d, "be.wav")
        base = os.path.join(d, "ki")
        try:
            with open(p, "wb") as f:
                f.write(wav)
            r = self.run([w, "-m", m, "-f", p, "-l", "hu", "-nt", "-np", "-t", str(self.threads), "-ojf", "-of", base],
                         capture_output=True, timeout=timeout)
            if r.returncode != 0:
                self.json_ok = False            # régebbi whisper: nincs -ojf → a sima átírás
                return {"text": self.transcribe(wav, timeout, max_sec), "conf": None}
            text = clean_transcript(r.stdout.decode("utf-8", "replace"))
            return {"text": text, "conf": token_confidence(base + ".json")}
        except subprocess.TimeoutExpired:
            raise VoiceError("a beszédfelismerés túl sokáig tartott")
        finally:
            for x in os.listdir(d):
                try:
                    os.remove(os.path.join(d, x))
                except OSError:
                    pass
            try:
                os.rmdir(d)
            except OSError:
                pass

    # ---- szöveg → beszéd
    def speak(self, text: str, timeout: int = 60) -> bytes:
        p, v = self.piper(), self.voice()
        if not (p and v):
            raise VoiceError("a felolvasás nincs telepítve (menu.cmd → Hang telepítése)")
        t = tts_text(text)
        if not t:
            raise VoiceError("nincs felolvasható szöveg")
        d = tempfile.mkdtemp(prefix="alfred-hang-")
        out = os.path.join(d, "ki.wav")
        try:
            r = self.run([p, "--model", v, "--output_file", out], input=t.encode("utf-8"), capture_output=True, timeout=timeout)
            if r.returncode != 0 or not os.path.exists(out):
                raise VoiceError(f"a felolvasás hibával állt le (kód {r.returncode})")
            data = open(out, "rb").read()
            if data[:4] != b"RIFF":
                raise VoiceError("a felolvasó nem WAV-ot adott")
            return data
        except subprocess.TimeoutExpired:
            raise VoiceError("a felolvasás túl sokáig tartott")
        finally:
            try:
                os.remove(out)
            except OSError:
                pass
            try:
                os.rmdir(d)
            except OSError:
                pass


def add_tools(tb, voice: "Voice"):
    from .tools import Tool
    tb.add(Tool("voice.status", "a hang állapota: beszédfelismerés (whisper.cpp) és felolvasás (Piper) telepítve van-e",
                "read", {}, lambda: {"text": voice.status_text()}))
    tb.voice = voice
