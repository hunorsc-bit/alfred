"""LLM-kliens (Ollama) + tesztelhető hamis kliens. Csak standard könyvtár."""

import json
import time
import os
import threading
import urllib.error
import urllib.request
from datetime import datetime

from .sysmon import LoopGuard

HU_DAYS = ["hétfő", "kedd", "szerda", "csütörtök", "péntek", "szombat", "vasárnap"]


class LLMError(Exception):
    pass


class EmergencyStop(LLMError):
    """A BANNER leállította a generálást (végtelen ciklus, időkorlát, hőség, kézi)."""

    def __init__(self, reason: str):
        super().__init__("VÉSZLEÁLLÍTÁS: " + reason)
        self.reason = reason


def date_line(now: datetime) -> str:
    return (f"Mai dátum: {now:%Y. %m. %d.}, {HU_DAYS[now.weekday()]}, "
            f"pontos idő: {now:%H:%M}. ")


def with_date(messages: list, now: datetime) -> list:
    msgs = [dict(m) for m in messages]
    line = date_line(now)
    if msgs and msgs[0]["role"] == "system":
        msgs[0]["content"] = line + msgs[0]["content"]
    else:
        msgs.insert(0, {"role": "system", "content": line})
    return msgs


# Kontextusablak (num_ctx): enélkül az Ollama kis alapértéke érvényes, és hosszú beszélgetésnél / tudástár-
# találatoknál a prompt eleje csendben levágódik. Állítható: ALFRED_NUM_CTX (2048–65536); hibás érték → alap.
DEFAULT_NUM_CTX = 8192
NUM_CTX_MIN, NUM_CTX_MAX = 2048, 65536


def num_ctx_from_env(env=None) -> int:
    raw = str((os.environ if env is None else env).get("ALFRED_NUM_CTX", "")).strip()
    try:
        v = int(raw)
    except ValueError:
        return DEFAULT_NUM_CTX
    return max(NUM_CTX_MIN, min(NUM_CTX_MAX, v))


class OllamaLLM:
    def __init__(self, model=None, host=None, clock=datetime.now, timeout=180, num_ctx=None):
        self.model = model or os.environ.get("ALFRED_MODEL", "qwen3:8b")
        self.num_ctx = int(num_ctx) if num_ctx else num_ctx_from_env()
        self.host = (host or os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")).rstrip("/")
        if not self.host.startswith("http"):
            self.host = "http://" + self.host
        self.clock = clock
        self.timeout = timeout
        self.keep_alive = None                  # W1.6: a Power Manager állítja (pl. "10m"); None = az Ollama alapja
        self.stop_event = threading.Event()     # kívülről kérhető leállítás (BANNER / Ctrl-C)
        self.on_emergency = None                # fn(reason) – a mag köti be
        self.stats = {"calls": 0, "ms": 0, "tokens": 0}     # mérőszámok (az Alfréd kérésenként különbséget képez)

    def running_models(self):
        try:
            d = json.load(urllib.request.urlopen(self.host + "/api/ps", timeout=3))
            return d.get("models", [])
        except Exception:
            return None

    def unload(self) -> bool:
        """A modell kiürítése a memóriából (keep_alive=0)."""
        try:
            req = urllib.request.Request(self.host + "/api/generate", method="POST",
                                         data=json.dumps({"model": self.model, "keep_alive": 0}).encode(),
                                         headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=10).read()
            return True
        except Exception:
            return False

    def _open(self, body: dict):
        req = urllib.request.Request(self.host + "/api/chat", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        return urllib.request.urlopen(req, timeout=self.timeout)

    def available(self) -> bool:
        try:
            urllib.request.urlopen(self.host + "/api/tags", timeout=3).read()
            return True
        except Exception:
            return False

    def models(self):
        try:
            tags = json.load(urllib.request.urlopen(self.host + "/api/tags", timeout=3))
            return [m["name"] for m in tags.get("models", [])]
        except Exception:
            return None

    def chat(self, messages: list, json_mode: bool = False, on_token=None, max_tokens=None) -> str:
        t0 = time.monotonic()
        self._ntok = 0
        try:
            return self._chat_impl(messages, json_mode, on_token, max_tokens)
        finally:
            self.stats["calls"] += 1
            self.stats["ms"] += int((time.monotonic() - t0) * 1000)
            self.stats["tokens"] += self._ntok

    def _chat_impl(self, messages: list, json_mode: bool = False, on_token=None, max_tokens=None) -> str:
        body = {"model": self.model, "messages": with_date(messages, self.clock()),
                "stream": True, "think": False,
                "options": {"temperature": 0.2 if json_mode else 0.6, "num_ctx": self.num_ctx}}
        if max_tokens:
            body["options"]["num_predict"] = int(max_tokens)
        if json_mode:
            body["format"] = "json"
        if self.keep_alive is not None:
            body["keep_alive"] = self.keep_alive
        try:
            try:
                resp = self._open(body)
            except urllib.error.HTTPError as e:
                if e.code != 400:
                    raise
                body.pop("think", None)
                resp = self._open(body)
            out = []
            guard = LoopGuard()
            self.stop_event.clear()
            reason = None
            with resp:
                for line in resp:
                    if self.stop_event.is_set():
                        reason = "kézi leállítás"
                        break
                    if not line.strip():
                        continue
                    d = json.loads(line)
                    tok = d.get("message", {}).get("content", "")
                    if tok:
                        out.append(tok)
                        self._ntok += 1
                        if on_token:
                            on_token(tok)
                        reason = guard.feed(tok)
                        if reason:
                            break
                    if d.get("done"):
                        if d.get("eval_count"):
                            self._ntok = int(d["eval_count"])      # a pontos szám, ha az Ollama megadja
                        break
            if reason:
                self.unload()
                if self.on_emergency:
                    self.on_emergency(reason)
                raise EmergencyStop(reason)
            return "".join(out).strip()
        except EmergencyStop:
            raise
        except (urllib.error.URLError, OSError, ValueError) as e:
            raise LLMError(f"Az Ollama nem érhető el ({self.host}): {e}")


class FakeLLM:
    """Teszthez: előre megadott válaszok sorban; rögzíti a kéréseket."""

    def __init__(self, replies=None, fail=False):
        self.model = "qwen3:8b"
        self.stop_event = threading.Event()
        self.on_emergency = None
        self.unloaded = 0
        self.models_running = []
        self.replies = list(replies or [])
        self.calls = []
        self.fail = fail
        self.stats = {"calls": 0, "ms": 0, "tokens": 0}

    def available(self) -> bool:
        return not self.fail

    def models(self):
        return ["qwen3:8b"]

    def running_models(self):
        return None if self.fail else list(self.models_running)

    def unload(self):
        self.unloaded += 1
        return True

    def chat(self, messages, json_mode=False, on_token=None, max_tokens=None):
        self.calls.append({"messages": messages, "json": json_mode, "max_tokens": max_tokens})
        self.stats["calls"] += 1
        if self.fail:
            raise LLMError("nincs kapcsolat")
        r = self.replies.pop(0) if self.replies else "(nincs több hamis válasz)"
        if isinstance(r, Exception):
            if isinstance(r, EmergencyStop):
                self.unload()
                if self.on_emergency:
                    self.on_emergency(r.reason)
            raise r
        if on_token:
            on_token(r)
        return r
