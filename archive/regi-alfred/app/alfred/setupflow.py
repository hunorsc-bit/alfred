"""Egy telepítési út (M5.1) és magyar teendőlista hibánál (M5.2).

Út: pendrive → telepítő → Python → Ollama → modell → iGPU → első kérdés. A ps1 (`-Mod EgyUt`) lépésenként
ezt a modult kérdezi (`python -m alfred --elokeszites`): mi hiányzik, és mi a teendő magyarul. A felmérés csak
olvas (hálózat, hely, Ollama, modell); semmit nem telepít és nem töröl.
"""
import json
import os
import shutil
import urllib.request

GB = 1024 ** 3
MODEL_SIZES_GB = {"qwen3:4b": 2.6, "qwen3:8b": 5.2, "qwen3:1.7b": 1.4}
RESERVE_GB = 2.0                     # az adatbázisnak, mentéseknek, frissítésnek
OLLAMA_URL = "http://127.0.0.1:11434"
STEPS = (("python", "Python"), ("ollama", "Ollama"), ("model", "Modell"), ("igpu", "Integrált GPU"), ("first", "Első kérdés"))


def need_bytes(model: str) -> int:
    return int((MODEL_SIZES_GB.get(model, 5.0) + RESERVE_GB) * GB)


def _http_ok(url: str, timeout: float = 4.0) -> bool:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="GET"), timeout=timeout) as r:
            return 200 <= r.status < 500
    except urllib.error.HTTPError as e:
        return e.code < 500
    except Exception:
        return False


def find_ollama(environ=None) -> str:
    env = os.environ if environ is None else environ
    hit = shutil.which("ollama")
    if hit:
        return hit
    cands = [os.path.join(env.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama.exe")]
    if env.get("ALFRED_PORTABLE") == "1":
        from .portable import program_dir
        cands.insert(0, os.path.join(program_dir(), "ollama", "ollama.exe"))
    return next((c for c in cands if c and os.path.isfile(c)), "")


def ollama_models(get=None) -> list:
    """A letöltött modellek nevei – None, ha az Ollama nem válaszol."""
    try:
        if get:
            data = get(OLLAMA_URL + "/api/tags")
        else:
            with urllib.request.urlopen(OLLAMA_URL + "/api/tags", timeout=4) as r:
                data = json.loads(r.read())
        return [m.get("name", "") for m in (data or {}).get("models", [])]
    except Exception:
        return None


def probe(model: str, data_dir: str, environ=None) -> dict:
    """A valódi gép állapota (csak olvas)."""
    env = os.environ if environ is None else environ
    os.makedirs(data_dir, exist_ok=True)
    models = ollama_models()
    return {"model": model, "net": _http_ok("https://ollama.com/"),
            "free_bytes": shutil.disk_usage(data_dir).free, "need_bytes": need_bytes(model),
            "ollama": bool(find_ollama(env)), "ollama_running": models is not None,
            "model_ok": bool(models) and any(m == model or m.startswith(model + ":") or m.split(":")[0] == model for m in models),
            "igpu": env.get("OLLAMA_VULKAN") == "1" or env.get("OLLAMA_IGPU_ENABLE") == "1",
            "portable": env.get("ALFRED_PORTABLE") == "1"}


def todo(st: dict) -> list:
    """Magyar teendőlista (M5.2). Elem: {"step", "level": blokk|figyelem, "title", "steps": [...]}"""
    out = []
    gb = lambda b: f"{b / GB:.1f}".replace(".", ",")
    model = st.get("model", "qwen3:4b")
    if st.get("free_bytes", 0) < st.get("need_bytes", 0):
        out.append({"step": "model", "level": "blokk", "title": f"Kevés a szabad hely: {gb(st['free_bytes'])} GB van, {gb(st['need_bytes'])} GB kell",
                    "steps": ["Gépház → Karbantartás, vagy Windows: Beállítások → Rendszer → Tárhely → Ideiglenes fájlok törlése",
                              "Ürítsd a Letöltések mappát és a Lomtárat",
                              "Vagy használd a hordozható módot egy nagyobb pendrive-ról (Alfred-hordozhato.cmd)" if not st.get("portable") else
                              "Hordozható módban: nagyobb (legalább 16 GB-os) pendrive kell",
                              "Utána futtasd újra ezt a lépést"]})
    if not st.get("ollama"):
        if st.get("net"):
            out.append({"step": "ollama", "level": "blokk", "title": "Nincs Ollama ezen a gépen",
                        "steps": ["A telepítő most letölti az ollama.com-ról (OllamaSetup.exe), és ellenőrzi az aláírását",
                                  "Ha a letöltés elakad: böngészőben ollama.com/download → Windows → telepítés, majd futtasd újra"]})
        else:
            out.append({"step": "ollama", "level": "blokk", "title": "Nincs Ollama, és nincs internet",
                        "steps": ["Csatlakozz Wi-Fi-hez vagy kábeles hálózathoz, majd futtasd újra",
                                  "Internet nélkül: egy másik gépen töltsd le az ollama-windows-amd64.zip-et (ollama.com/download, Standalone CLI),",
                                  "és csomagold ki a pendrive Alfred\\program\\ollama mappájába – a hordozható mód onnan indítja"]})
    elif not st.get("ollama_running"):
        out.append({"step": "ollama", "level": "figyelem", "title": "Az Ollama telepítve van, de nem fut",
                    "steps": ["Start menü → Ollama (a tálcán megjelenik a láma ikon)", "Vagy a menüből: 7 (iGPU) – ez újra is indítja"]})
    if st.get("ollama") and not st.get("model_ok"):
        if st.get("net"):
            out.append({"step": "model", "level": "figyelem", "title": f"A(z) {model} modell még nincs letöltve",
                        "steps": [f"A telepítő most letölti: ollama pull {model} (kb. {gb(int(MODEL_SIZES_GB.get(model, 5.0) * GB))} GB)"]})
        else:
            out.append({"step": "model", "level": "blokk", "title": f"A(z) {model} modell hiányzik, és nincs internet",
                        "steps": ["Ha a pendrive-on van ollama-modellek mappa: ellenorzes.cmd bemásolja",
                                  "Különben csatlakozz a hálózathoz, és futtasd újra",
                                  "Addig az Alfréd modell nélkül is indul: emlékeztetők, jegyzetek, teendők mennek"]})
    if st.get("ollama") and not st.get("igpu"):
        out.append({"step": "igpu", "level": "figyelem", "title": "Az integrált GPU még nincs bekapcsolva",
                    "steps": ["A telepítő beállítja: OLLAMA_VULKAN=1, OLLAMA_IGPU_ENABLE=1 (kb. másfélszer gyorsabb válasz)"]})
    if not st.get("net") and not out:
        out.append({"step": "first", "level": "figyelem", "title": "Nincs internet",
                    "steps": ["Az Alfréd helyben működik; a hírek, az időjárás és a frissítés hálózat nélkül nem megy"]})
    return out


def blocked(items: list) -> bool:
    return any(i["level"] == "blokk" for i in items)


def format_todo(items: list) -> str:
    if not items:
        return "✓ Minden megvan: Python, Ollama, modell, integrált GPU. Jöhet az első kérdés."
    lines = []
    for n, i in enumerate(items, 1):
        lines.append(f"{n}. {'✗' if i['level'] == 'blokk' else '!'} {i['title']}")
        lines += [f"   – {s}" for s in i["steps"]]
    lines.append("")
    lines.append("Elakadás: a fenti teendő után futtasd újra ugyanezt a menüpontot." if blocked(items)
                 else "Nem blokkoló: a telepítő ezeket most elvégzi.")
    return "\n".join(lines)
