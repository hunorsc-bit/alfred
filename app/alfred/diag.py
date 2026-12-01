"""Diagnosztikai csomag (W4.3): hibakereséshez, ADAT ÉS TITOK NÉLKÜL.

Benne: verziók, platform, a rendszerellenőrzés eredménye, a séma verziója, táblánkénti sorszám (tartalom nélkül),
a nem titkos beállítások, a háttérnapló utolsó 300 sora maszkolva, a frissítő utolsó jelentése.
NINCS benne: adatbázis, jegyzet, levél, dokumentum, napló-részlet (audit detail), token, kulcs, jelszó, PIN.
Maszkolás: e-mail-cím, hosszú hex/base64 (token, kulcs), IP-cím, Tailscale-név, felhasználónév az útvonalakban.
"""
import io
import json
import os
import platform
import re
import sys
import zipfile
from datetime import datetime

SECRET_KEYS = re.compile(r"(token|secret|key|pass|pin|jelsz|kulcs|titok)", re.I)
MASKS = [
    (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "<email>"),
    (re.compile(r"\b[0-9a-fA-F]{24,}\b"), "<hex>"),
    (re.compile(r"\b[A-Za-z0-9_\-]{32,}\b"), "<token>"),
    (re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b"), "<ip>"),
    (re.compile(r"\b[\w-]+\.[\w-]+\.ts\.net\b", re.I), "<tailnet>"),
    (re.compile(r"(?i)([A-Z]:\\Users\\|/home/|/Users/)[^\\/\s]+"), r"\1<user>"),
    (re.compile(r"(?i)\bt=[^&\s]+"), "t=<token>"),
]


def mask(text: str) -> str:
    for rx, rep in MASKS:
        text = rx.sub(rep, text)
    return text


def _tail(path: str, n: int = 300) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return "".join(f.readlines()[-n:])
    except OSError:
        return "(nincs)"


def collect(alfred) -> dict:
    from . import __version__, __build__, health
    out = {"keszult": datetime.now().isoformat(timespec="seconds"), "alfred": __version__, "csomag": __build__,
           "python": sys.version.split()[0], "platform": platform.platform(), "gep": platform.machine()}
    try:
        checks = health.run_checks(alfred, deep=False)
        out["ellenorzes"] = [{"szint": c.level, "nev": c.name, "reszlet": mask(str(c.detail))} for c in checks]
    except Exception as e:
        out["ellenorzes"] = [{"szint": "fail", "nev": "ellenőrzés", "reszlet": mask(repr(e))}]
    db = alfred.store.db
    try:
        out["sema"] = db.execute("PRAGMA user_version").fetchone()[0]
        tabs = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        out["tablak"] = {t: db.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in sorted(tabs)}
    except Exception as e:
        out["sema"] = mask(repr(e))
    st = getattr(alfred, "settings", None)
    if st is not None:
        try:
            out["beallitasok"] = {k: ("<rejtve>" if SECRET_KEYS.search(k) else mask(str(v["value"])))
                                  for k, v in st.all().items()}
        except Exception as e:
            out["beallitasok"] = mask(repr(e))
    return out


def make_package(alfred, path: str = None) -> str:
    from .terminal import data_dir
    if not path:
        desk = os.path.join(os.path.expanduser("~"), "Desktop")
        base = desk if os.path.isdir(desk) else os.getcwd()
        path = os.path.join(base, f"alfred-diagnosztika-{datetime.now():%Y%m%d-%H%M}.zip")
    info = collect(alfred)
    log = mask(_tail(os.path.join(data_dir(), "alfred-hatter.log")))
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    upd = mask(_tail(os.path.join(os.path.dirname(root), "frissites-jelentes.txt"), 80))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("alfred-diagnosztika.json", json.dumps(info, ensure_ascii=False, indent=1))
        z.writestr("hatter-naplo.txt", log)
        z.writestr("frissites-jelentes.txt", upd)
        z.writestr("felulet-hibak.txt", mask(_tail(os.path.join(data_dir(), "felulet-hibak.log"), 200)))
        z.writestr("OLVASD-EL.txt", "Ez a csomag adatot és titkot nem tartalmaz (lásd: alfred/diag.py). "
                                    "Nézd át, mielőtt elküldöd.\n")
    with open(path, "wb") as f:
        f.write(buf.getvalue())
    return path
