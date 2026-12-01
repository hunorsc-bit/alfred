"""Karbantartás (W8): adatmegtartás, adatbázis-optimalizálás, forgó naplók, kliens-hibanapló.

Megtartás (naponta egyszer, csak ha az Alfréd szabad):
- traces (nyomkövetés): 90 napnál régebbi törlés, legfeljebb 20 000 sor;
- outbox: az elküldött / elévült / sikertelen sorok 30 nap után;
- inbox (Postaláda): az OLVASOTT értesítések 180 nap után (az olvasatlanok maradnak);
- integ_queue: a kész külső műveletek 30 nap után; flow_runs: 365 nap után.
Az AUDIT-napló NEM törlődik (hash-lánc: az ellenőrizhetőség része).
Optimalizálás: PRAGMA optimize naponta; VACUUM hetente, ha a szabad lapok aránya > 20%.
"""
import os
import re
from datetime import datetime, timedelta

RULES = [  # tábla, feltétel (paraméter: határidő ISO), leírás
    ("traces", "ts < ?", 90, "nyomkövetés"),
    ("outbox", "status IN ('sent','expired','failed') AND ts < ?", 30, "kimenő sor"),
    ("inbox", "read=1 AND ts < ?", 180, "olvasott értesítés"),
    ("integ_queue", "status='done' AND created < ?", 30, "kész külső művelet"),
    ("flow_runs", "started < ?", 365, "láncfuttatás"),
]
MAX_TRACES = 20000


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def run(store, now=None, vacuum=False) -> dict:
    now = now or datetime.now()
    db = store.db
    out = {}
    with db.lock:
        for table, cond, days, label in RULES:
            if not _has(db, table):
                continue
            cut = (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S")
            n = db.execute(f"DELETE FROM {table} WHERE {cond}", (cut,)).rowcount
            if n:
                out[label] = n
        if _has(db, "traces"):
            extra = db.execute("SELECT COUNT(*) FROM traces").fetchone()[0] - MAX_TRACES
            if extra > 0:
                db.execute("DELETE FROM traces WHERE id IN (SELECT id FROM traces ORDER BY id LIMIT ?)", (extra,))
                out["nyomkövetés (felső korlát)"] = extra
        db.commit()
        try:
            db.execute("PRAGMA optimize")
        except Exception:
            pass
        if vacuum:
            pages = db.execute("PRAGMA page_count").fetchone()[0] or 1
            free = db.execute("PRAGMA freelist_count").fetchone()[0]
            if free / pages > 0.20:
                db.commit()
                db.execute("VACUUM")
                out["vacuum"] = f"{free}/{pages} szabad lap felszabadítva"
    if out:
        store.audit("maintenance", out, "system")
    return out


class RotatingLog:
    """pythonw háttérnapló: futás közben is forog (legfeljebb ~1 MB + 1 régi)."""
    def __init__(self, path, limit=1_000_000):
        self.path, self.limit = path, limit
        self.f = open(path, "a", encoding="utf-8", buffering=1)

    def write(self, s):
        try:
            self.f.write(s)
            if self.f.tell() > self.limit:
                self.f.close()
                os.replace(self.path, self.path + ".1")
                self.f = open(self.path, "a", encoding="utf-8", buffering=1)
        except Exception:
            pass
        return len(s)

    def flush(self):
        try:
            self.f.flush()
        except Exception:
            pass

    def isatty(self):
        return False


_MASK = [(re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "<email>"),
         (re.compile(r"\b[A-Za-z0-9_\-]{24,}\b"), "<token>"), (re.compile(r"(?i)t=[^&\s]+"), "t=<token>")]


def client_error(data_dir: str, msg: str, src: str = "", line=0, limit=200_000) -> None:
    """A felület (böngésző) hibái – maszkolva, rövidítve, forgó fájlba (a diagnosztikai csomag része)."""
    text = f"{datetime.now():%Y-%m-%d %H:%M:%S} {str(src)[-80:]}:{int(line or 0)} {str(msg)[:300]}"
    for rx, rep in _MASK:
        text = rx.sub(rep, text)
    text = " ".join(text.split())
    os.makedirs(data_dir, exist_ok=True)
    p = os.path.join(data_dir, "felulet-hibak.log")
    try:
        if os.path.getsize(p) > limit:
            os.replace(p, p + ".1")
    except OSError:
        pass
    with open(p, "a", encoding="utf-8") as f:
        f.write(text + "\n")
