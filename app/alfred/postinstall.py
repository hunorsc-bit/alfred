"""Telepítés utáni önellenőrzés (M5.3): platform-réteg (`--winport-teszt`), modellpróba, hang – jelentés a Gépházba.

A jelentés `<ALFRED_DATA>/telepites-jelentes.json`; a Gépház „Telepítés utáni ellenőrzés” kártyája ezt mutatja.
Csak olvas és egy rövid modellkérdést tesz fel (helyben, Ollamán); semmit nem telepít.
"""
import json
import os
import time

FILE = "telepites-jelentes.json"


def _item(level, name, detail=""):
    return {"level": level, "name": name, "detail": detail}


def run(alfred, data_dir: str, port=None, clock=None) -> dict:
    from . import health, setupflow
    items = []
    try:
        if port is None:
            from . import winport
            port = winport.get_port()
        for name, ok in port.selftest():
            items.append(_item("ok" if ok else "fail", "Platform: " + name))
    except Exception as e:
        items.append(_item("fail", "Platform-réteg", str(e)[:200]))
    try:
        for c in health._model(alfred, True):
            items.append(_item(c.level, c.name, c.detail))
    except Exception as e:
        items.append(_item("warn", "Modell (Ollama)", str(e)[:200]))
    v = getattr(getattr(alfred, "toolbox", None), "voice", None)
    if v is None:
        items.append(_item("info", "Hang", "nincs hangmodul"))
    else:
        try:
            st = v.status()
            items.append(_item("ok" if st.get("stt") else "info", "Hang: beszédfelismerés",
                               "whisper.cpp kész" if st.get("stt") else "nincs telepítve (menu.cmd → 9)"))
            items.append(_item("ok" if st.get("tts") else "info", "Hang: felolvasás",
                               "Piper kész" if st.get("tts") else "nincs telepítve (menu.cmd → 9)"))
        except Exception as e:
            items.append(_item("warn", "Hang", str(e)[:200]))
    try:
        model = getattr(alfred.llm, "model", "qwen3:4b")
        for t in setupflow.todo(setupflow.probe(model, data_dir)):
            items.append(_item("fail" if t["level"] == "blokk" else "warn", "Teendő: " + t["title"], " · ".join(t["steps"][:2])))
    except Exception as e:
        items.append(_item("warn", "Felmérés", str(e)[:200]))
    fails = sum(i["level"] == "fail" for i in items)
    warns = sum(i["level"] == "warn" for i in items)
    now = (clock or alfred.clock)()
    rep = {"at": now.isoformat(timespec="seconds"), "items": items, "fails": fails, "warns": warns,
           "state": "HIBA" if fails else ("FIGYELEM" if warns else "RENDBEN")}
    os.makedirs(data_dir, exist_ok=True)
    tmp = os.path.join(data_dir, FILE + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(data_dir, FILE))
    return rep


def load(data_dir: str):
    try:
        with open(os.path.join(data_dir, FILE), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def format_report(rep: dict) -> str:
    icon = {"ok": "✓", "warn": "⚠", "fail": "✗", "info": "·"}
    lines = [f"  {icon.get(i['level'], '·')} {i['name']}" + (f": {i['detail']}" if i["detail"] else "") for i in rep["items"]]
    return "\n".join(lines + ["", f"Telepítés utáni ellenőrzés: {rep['state']} ({rep['fails']} hiba, {rep['warns']} figyelmeztetés)"])
