"""Automatikus nyelvi ellenőrzés (M6.1): angol szó a magyar feliratban, hibaüzenetben, naplóban.

Nem fordító: egy válogatott, gyakori ANGOL felületi szólistát keres (error, loading, save, failed …), amely
magyar szóként nem fordul elő. Az engedélylista (ALLOW) a szándékos idegen szavakat (Ollama, CPU, Telegram …) és
a kódrészleteket engedi. A forrásból három helyet néz:
  - felület: a ui*.py JS-szövegeiben az ékezetes (tehát emberi, magyar) szövegliterálok,
  - hibaüzenet: `raise …("…")` és `{"error": "…"}`,
  - napló: `print(…)` és `log…(…)` szövegei.
"""
import ast
import os
import re

# gyakori angol felületi szavak, amelyek magyar szóként NEM léteznek (a „most”, „is”, „fog”, „test”, „mind” stb. kimarad)
ENGLISH = set("""
error errors failed failure loading loaded save saved cancel cancelled canceled settings setting warning warnings success
successful please click clicked download downloading downloaded upload uploading uploaded delete deleted remove removed
the and or not found missing invalid unknown available unavailable enabled disabled enable disable open close closed
start started stop stopped running finished done ready waiting pending retry try again later yes no none empty
file files folder folders search results result update updated updating version install installed installing
user username password login logout sign account email message messages send sent receive received reply
today tomorrow yesterday week month year hour hours minute minutes second seconds day days time
new old next previous back home help about more less show hide view edit added create created
name title description status state progress complete completed incomplete total count size
connect connected connection disconnected network offline online server timeout
please thanks thank you welcome hello goodbye sorry unable cannot could would should must
""".split())

# szándékos idegen szavak / nevek / rövidítések (az ügynöknevek, termékek, protokollok; Start menü, View gomb,
# Python None, Brave Search, CSV-fejléc „Email”)
ALLOW = set("""
ollama cpu gpu igpu ram ssd usb wifi wi-fi pin api url http https json csv pdf zip rss ical caldav imap smtp
telegram whatsapp gmail google drive todoist trello tailscale edge windows linux python piper whisper
home assistant homeassistant ok online offline status
start none view next search email
""".split())

_WORD = re.compile(r"[A-Za-zÁÉÍÓÖŐÚÜŰáéíóöőúüű]+(?:-[A-Za-z]+)?")
_HU = re.compile(r"[áéíóöőúüűÁÉÍÓÖŐÚÜŰ]")
_CODE = re.compile(r"`[^`]*`|„[\w.]+”|sudo [^\n,;)]*|\b\w+_\w+\b|\b[\w-]+(?:\.[\w-]+)+\b|--?[a-z][\w-]*|https?://\S+|\b[\w.-]+\.(?:py|cmd|ps1|exe|json|txt|md|toml|zip|db)\b|\{[^}]*\}|%\w|<[^>]*>|/[a-z][\w/.-]*")


def english_words(text: str, allow=None) -> list:
    """A szövegben talált angol szavak (kisbetűvel, sorrendben, ismétlés nélkül)."""
    allow = ALLOW | set(allow or ())
    t = _CODE.sub(" ", text or "")
    out = []
    for w in _WORD.findall(t):
        lw = w.lower()
        if lw in ENGLISH and lw not in allow and lw not in out:
            if w.isupper() and len(w) > 1:              # rövidítés (OK, PDF…)
                continue
            out.append(lw)
    return out


# ---------------------------------------------------------------- forrás-szkennelés
_JS_STR = re.compile(r"'((?:[^'\\\n]|\\.){3,})'|\"((?:[^\"\\\n]|\\.){3,})\"")


_LABEL = re.compile(r"xBtn\('([^'\\\n]{2,})'|h\('[a-z0-9]+',\{[^{}]*\},'([^'\\\n]{2,})'|(?:title|placeholder|'aria-label'):'([^'\\\n]{2,})'")


def _drop_en(src: str) -> str:
    """Az `en:{…}` blokkok kivágása (zárójel-számlálással, a {d}-szerű helyőrzők miatt)."""
    out, i = [], 0
    for m in re.finditer(r"\ben:\{", src):
        if m.start() < i:
            continue
        out.append(src[i:m.start()])
        depth, j = 0, m.end() - 1
        while j < len(src):
            depth += {"{": 1, "}": -1}.get(src[j], 0)
            j += 1
            if depth == 0:
                break
        i = j
    out.append(src[i:])
    return " ".join(out)


def ui_strings(src: str) -> list:
    """JS-szövegliterálok közül az emberi szövegek: ékezetesek, valamint gomb-, cím- és helykitöltő-feliratok."""
    src = _drop_en(src)                                  # angol nyelvi csomag (hu/en váltás) – szándékosan angol
    out = [next(g for g in m.groups() if g) for m in _LABEL.finditer(src)]
    for m in _JS_STR.finditer(src):
        s = m.group(1) or m.group(2) or ""
        if _HU.search(s) and " " in s:
            out.append(s)
    return out


def _const(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return " ".join(v.value for v in node.values if isinstance(v, ast.Constant) and isinstance(v.value, str))
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return " ".join(x for x in (_const(node.left), _const(node.right)) if x)
    return None


def py_messages(src: str) -> list:
    """(fajta, szöveg) párok: hibaüzenet (raise, "error" kulcs) és napló (print, log…)."""
    out = []
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return out
    for n in ast.walk(tree):
        if isinstance(n, ast.Raise) and isinstance(n.exc, ast.Call):
            for a in n.exc.args[:1]:
                s = _const(a)
                if s:
                    out.append(("hiba", s))
        elif isinstance(n, ast.Dict):
            for k, v in zip(n.keys, n.values):
                if isinstance(k, ast.Constant) and k.value == "error":
                    s = _const(v)
                    if s:
                        out.append(("hiba", s))
        elif isinstance(n, ast.Call):
            f = n.func
            name = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else "")
            if name == "print" or name.startswith("log") or name in ("warning", "info", "error", "debug"):
                for a in n.args[:1]:
                    s = _const(a)
                    if s:
                        out.append(("napló", s))
    return out


def scan(pkg_dir: str, allow=None) -> list:
    """[(fájl, fajta, szöveg, [angol szavak])] – a teljes csomagra."""
    found = []
    for fn in sorted(os.listdir(pkg_dir)):
        if not fn.endswith(".py") or fn in ("langcheck.py", "ui_en.py", "english.py"):
            continue
        with open(os.path.join(pkg_dir, fn), encoding="utf-8") as f:
            src = f.read()
        items = py_messages(src)
        if fn.startswith("ui"):
            items += [("felület", s) for s in ui_strings(src)]
        for kind, s in items:
            if kind != "felület" and not _HU.search(s):
                continue                                  # angol nyelvű belső/fejlesztői üzenet (pl. teszt-segéd) – nem felhasználói
            w = english_words(s, allow)
            if w:
                found.append((fn, kind, s, w))
    return found
