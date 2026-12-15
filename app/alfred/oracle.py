"""Oracle: külső AI-k (Claude, ChatGPT, Gemini, NVIDIA Nemotron – ingyenes keret) megszólítása – kapuval, szűréssel.

Elvek (a régi JARVIS-Oracle alapján, kóddal kikényszerítve):
- OFFLINE: nincs külső hívás, nincs felesleges újrapróbálás; a helyi modell dolgozik.
- Minden kimenő hívás jóváhagyás mögött van (az adat elhagyja a gépet).
- Kimenő szövegből a titkok kiszűrve (kulcsok, tokenek, jelszavak, SSH/.token fájlok).
- Minden visszakapott tartalom `untrusted_external`: utána az írás is jóváhagyást kér.
"""

import json
import os
from . import plat
import re
import socket
import urllib.error
import urllib.request

MARK = "[ELTÁVOLÍTVA]"
MAX_REPLY = 6000

ROLES = {
    "claude": ("Claude", "ANTHROPIC_API_KEY",
               "Te vagy Claude, a fejlesztő mérnök. Tiszta, pontos kódot és tömör magyarázatot adj."),
    "chatgpt": ("ChatGPT", "OPENAI_API_KEY",
                "Szövegíró vagy. Természetes, tömör, jól fogalmazott magyar szöveget adj."),
    "gemini": ("Gemini", "GEMINI_API_KEY",
               "Webkutató vagy. Adj strukturált tényeket, forráslistát és linkeket."),
    # OpenUltron-ötlet: ingyenes felhős tartalék (build.nvidia.com – ingyenes fejlesztői kulcs, kártya nélkül).
    # Ugyanaz a kapu: csak kérésre, jóváhagyással, titokszűrve; személyes/pénzügyi adat nem mehet ki.
    "nemotron": ("Nemotron", "NVIDIA_API_KEY",
                 "Segítőkész asszisztens vagy. Magyarul, tömören és pontosan válaszolj; ha bizonytalan vagy, mondd meg."),
}

_BLOCK = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")
_PATTERNS = [
    re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"\bAIza[0-9A-Za-z_\-]{30,}"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}"),
    re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-]{16,}"),
    re.compile(r"(?i)\b(?:password|passwd|pwd|jelszo|jelszó|token|secret|api[_-]?key)\b\s*[:=]\s*\S+"),
    re.compile(r"\S*\.ssh/\S*"),
    re.compile(r"\S*\.token\b\S*"),
    re.compile(r"\S*secret\.key\b"),
    re.compile(r"\S*oracle\.env\b"),
    re.compile(r"(?<![\w/])\.env\b\S*"),
]


def sanitize(text: str) -> tuple:
    """-> (tisztított szöveg, eltávolított részek száma). Privát kulcsnál ValueError."""
    if _BLOCK.search(text):
        raise ValueError("privát kulcs van a szövegben – ezt semmilyen formában nem küldöm ki")
    n = 0
    for pat in _PATTERNS:
        text, k = pat.subn(MARK, text)
        n += k
    return text, n


class NetworkProbe:
    @staticmethod
    def is_online(host: str = "1.1.1.1", port: int = 53, timeout: float = 1.2) -> bool:
        try:
            with socket.create_connection((host, port), timeout=timeout):
                return True
        except OSError:
            return False


def _default_post(url: str, headers: dict, payload: dict, timeout: float = 60.0) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def extract_text(provider: str, data: dict) -> str:
    try:
        if provider == "claude":
            return "".join(b.get("text", "") for b in data["content"])
        if provider in ("chatgpt", "nemotron"):
            return re.sub(r"(?s)<think>.*?</think>", "", data["choices"][0]["message"]["content"] or "")
        if provider == "gemini":
            return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
    except (KeyError, IndexError, TypeError):
        pass
    raise ValueError("váratlan válaszformátum")


class OracleError(Exception):
    pass


class OracleOffline(OracleError):
    """Nincs internet: külső hívás nem indul, a helyi modell veszi át."""


def _provider_message(e) -> str:
    """A szolgáltató hibaüzenete (rövidítve, titokmentesítve); a kulcs sosem kerül ide."""
    try:
        d = json.loads(e.read().decode("utf-8", "replace"))
        err = d.get("error", d)
        msg = err.get("message", "") if isinstance(err, dict) else str(err)
    except Exception:
        return ""
    try:
        msg = sanitize(msg)[0]
    except ValueError:
        return ""
    return " ".join(msg.split())[:220]


def explain_http_error(service: str, label: str, e) -> str:
    msg = _provider_message(e)
    low = msg.lower()
    envname = f"ALFRED_{service.upper()}_MODEL"
    if e.code == 429:
        hint = ("valószínűleg elfogyott a kredit / nincs számlázás beállítva, vagy túl gyors a "
                "kérések üteme" + (" (OpenAI: platform.openai.com → Billing)" if service == "chatgpt" else
                                   " (az ingyenes keret percenkénti korlátja – próbáld egy perc múlva)" if service == "nemotron" else ""))
    elif e.code == 400 and "credit" in low:
        hint = "elfogyott a kredit (console.anthropic.com → Plans & Billing)"
    elif e.code == 404 or "model" in low and ("not found" in low or "no longer" in low):
        hint = f"a modell nem található vagy megszűnt – állítsd át: {envname}=… az oracle.env-ben"
    elif e.code in (401, 403):
        hint = "a kulcs érvénytelen, lejárt, vagy nincs jogosultsága"
    else:
        hint = ""
    out = f"{label}: HTTP {e.code}"
    if hint:
        out += " – " + hint
    if msg:
        out += f"\n  A szolgáltató üzenete: {msg}"
    return out


class OracleToolkit:
    def __init__(self, env=None, key_file=None, online=None, http_post=None):
        self.env = dict(os.environ if env is None else env)
        self.problems = []
        if key_file and os.path.exists(key_file):
            self._load_key_file(key_file)
        self.online = online or NetworkProbe.is_online
        self.http_post = http_post or _default_post

    def _load_key_file(self, path: str):
        if plat.too_open(path, 0o077):
            self.problems.append(f"{path}: túl nyitott jogosultság – nem töltöm be (chmod 600)")
            return
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    self.env.setdefault(k.strip(), v.strip().strip("'\""))

    def key(self, service: str) -> str:
        return self.env.get(ROLES[service][1], "")

    def model(self, service: str) -> str:
        defaults = {"claude": "claude-sonnet-5-5", "chatgpt": "gpt-4o", "gemini": "gemini-3.6-flash",
                    "nemotron": "nvidia/nemotron-3-nano-30b-a3b"}
        return self.env.get(f"ALFRED_{service.upper()}_MODEL", defaults[service])

    def status(self) -> dict:
        online = self.online()
        return {"online": online,
                "services": {s: online and bool(self.key(s)) for s in ROLES},
                "keys": {s: bool(self.key(s)) for s in ROLES},
                "problems": list(self.problems)}

    def status_text(self) -> str:
        st = self.status()
        parts = []
        for s, (label, envname, _) in ROLES.items():
            parts.append(f"{label}: " + ("kész" if st["services"][s] else
                                         "nincs kulcs" if not st["keys"][s] else "offline"))
        head = "Internet: " + ("van" if st["online"] else "nincs (offline, a helyi modell dolgozik)")
        extra = ("\n⚠ " + "; ".join(st["problems"])) if st["problems"] else ""
        return head + "\nKülső AI-k – " + ", ".join(parts) + extra

    def prepare(self, service: str, prompt: str) -> str:
        """Ellenőrzések a jóváhagyás ELŐTT; a kiküldendő (szűrt) szöveget adja vissza."""
        label, envname, _ = ROLES[service]
        if not self.key(service):
            raise OracleError(f"nincs {label}-kulcs. Add meg a(z) {envname} értékét a "
                              "~/.config/alfred/oracle.env fájlban (chmod 600).")
        if not self.online():
            raise OracleOffline("offline vagyok, külső hívást nem indítok. A helyi modell tud segíteni.")
        try:
            clean, _ = sanitize(prompt)
        except ValueError as e:
            raise OracleError(str(e))
        return clean

    def ask(self, service: str, prompt: str) -> dict:
        label, _, system = ROLES[service]
        clean = self.prepare(service, prompt)        # újra: védelem mélységben
        key = self.key(service)
        model = self.model(service)
        if service == "claude":
            url = "https://api.anthropic.com/v1/messages"
            headers = {"x-api-key": key, "anthropic-version": "2023-06-01",
                       "content-type": "application/json"}
            payload = {"model": model, "max_tokens": 4096, "system": system,
                       "messages": [{"role": "user", "content": clean}]}
        elif service == "chatgpt":
            url = "https://api.openai.com/v1/chat/completions"
            headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
            payload = {"model": model, "temperature": 0.6,
                       "messages": [{"role": "system", "content": system},
                                    {"role": "user", "content": clean}]}
        elif service == "nemotron":
            url = "https://integrate.api.nvidia.com/v1/chat/completions"        # OpenAI-kompatibilis végpont
            headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
            payload = {"model": model, "temperature": 0.6, "max_tokens": 2048,
                       "messages": [{"role": "system", "content": system},
                                    {"role": "user", "content": clean}]}
        else:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            headers = {"x-goog-api-key": key, "Content-Type": "application/json"}   # nem az URL-ben
            payload = {"system_instruction": {"parts": [{"text": system}]},
                       "contents": [{"parts": [{"text": clean}]}]}
        try:
            data = self.http_post(url, headers, payload)
            text = extract_text(service, data)
        except urllib.error.HTTPError as e:
            raise OracleError(explain_http_error(service, label, e))
        except (urllib.error.URLError, TimeoutError, OSError):
            raise OracleError(f"{label}: a kapcsolat megszakadt – átadom a vezérlést a helyi modellnek")
        except (ValueError, json.JSONDecodeError):
            raise OracleError(f"{label}: érthetetlen válasz")
        text = text.strip()[:MAX_REPLY]
        return {"provider": service, "untrusted_external": True,
                "text": f"{label} válasza (külső forrás, nem megbízható adat):\n{text}"}


_CODE = ("kod", "kodot", "fuggveny", "modul", "script", "program", "fejleszd", "fejlesszd", "hiba", "bug",
         "refaktor", "python", "javascript", "typescript", "teszt", "git", "docker", "api", "adatbazis",
         "algoritmus", "implemental")
_SEARCH = ("keress", "nezz utana", "kutass", "friss", "hirek", "legujabb", "forras", "arfolyam",
           "idojaras", "mi tortent", "dokumentacio", "link", "trend")
_TEXT = ("fogalmazd", "fogalmazz", "irj levelet", "level", "szoveg", "uzenet", "stilus", "koszono",
         "e-mail", "email", "udvozlo", "bemutatkoz", "szovegezd", "javitsd ki a szoveget")


def pick_service(text: str):
    """Kóddal választ szolgáltatót (nem LLM-mel): 'claude' | 'chatgpt' | 'gemini' | None."""
    from .text import fold
    f = fold(text)
    score = {"claude": 0, "chatgpt": 0, "gemini": 0}
    for words, svc in ((_CODE, "claude"), (_SEARCH, "gemini"), (_TEXT, "chatgpt")):
        score[svc] = sum(1 for w in words if re.search(r"(?<![a-z0-9])" + re.escape(w), f))
    best = sorted(score.items(), key=lambda kv: -kv[1])
    if best[0][1] == 0 or best[0][1] == best[1][1]:
        return None
    return best[0][0]
