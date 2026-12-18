"""SQLite tároló: naptár/emlékeztető, jegyzetek, feladatok, napló (append-only)."""

import hashlib
import json
import os
import sqlite3
import threading
from datetime import datetime
from typing import Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS events(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  kind TEXT NOT NULL,            -- event | reminder
  title TEXT NOT NULL,
  due TEXT NOT NULL,             -- ISO
  has_time INTEGER NOT NULL DEFAULT 1,
  fired INTEGER NOT NULL DEFAULT 0,
  created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notes(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  text TEXT NOT NULL,
  created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tasks(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open',
  agent TEXT,
  due TEXT,
  steps TEXT NOT NULL DEFAULT '[]',
  source TEXT NOT NULL DEFAULT 'user',
  result TEXT,
  created TEXT NOT NULL,
  updated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL,
  actor TEXT NOT NULL,
  kind TEXT NOT NULL,
  detail TEXT NOT NULL,
  prev TEXT NOT NULL,
  hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS dev_requests(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  agent TEXT NOT NULL,           -- ügynök neve (alfred, chronos, rose, ...)
  text TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open',   -- open | done
  created TEXT NOT NULL,
  updated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS settings(
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL,
  updated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS traces(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL,
  text TEXT NOT NULL,            -- titokszűrt kérés
  kind TEXT NOT NULL,            -- command | intent | agent | chat | clarify | approval | slot | wizard
  name TEXT NOT NULL DEFAULT '',
  tier INTEGER,
  tools TEXT NOT NULL DEFAULT '[]',   -- [{tool, ok}]
  approval TEXT NOT NULL DEFAULT '',  -- '' | requested | granted | denied
  ms INTEGER NOT NULL DEFAULT 0,
  llm_calls INTEGER NOT NULL DEFAULT 0,
  llm_ms INTEGER NOT NULL DEFAULT 0,
  tokens INTEGER NOT NULL DEFAULT 0,
  ok INTEGER NOT NULL DEFAULT 1,
  err TEXT NOT NULL DEFAULT '');
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit
BEGIN SELECT RAISE(ABORT, 'audit: append-only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit
BEGIN SELECT RAISE(ABORT, 'audit: append-only'); END;
"""

TASK_STATUSES = ("open", "running", "waiting_approval", "waiting_network",
                 "done", "failed", "cancelled")
GENESIS = "0" * 64


def _iso(d: datetime) -> str:
    return d.strftime("%Y-%m-%dT%H:%M:%S")


class _LockedCursor:
    """A kurzor léptetése is a kapcsolat zárja alatt fut (win-2.04)."""
    __slots__ = ("_c", "_l")

    def __init__(self, cur, lock):
        self._c, self._l = cur, lock

    def fetchone(self):
        with self._l:
            return self._c.fetchone()

    def fetchall(self):
        with self._l:
            return self._c.fetchall()

    def fetchmany(self, *a):
        with self._l:
            return self._c.fetchmany(*a)

    def __iter__(self):
        return iter(self.fetchall())

    def __getattr__(self, name):              # lastrowid, rowcount, description, close …
        return getattr(self._c, name)


class LockedConnection:
    """Szálbiztos burok egyetlen sqlite3-kapcsolat köré (win-2.04).

    A webes kérések, a háttérfigyelő, a Telegram és az ütemező szálai ugyanazt a kapcsolatot használják
    (check_same_thread=False); zár nélkül az egyidejű hívás „bad parameter or other API misuse” hibát ad
    (a Legion Go-n a Telegram-szál így állt le). Minden hívás egy közös RLock alatt fut.
    """

    def __init__(self, conn):
        object.__setattr__(self, "_conn", conn)
        object.__setattr__(self, "lock", threading.RLock())

    def execute(self, *a, **k):
        with self.lock:
            return _LockedCursor(self._conn.execute(*a, **k), self.lock)

    def executemany(self, *a, **k):
        with self.lock:
            return _LockedCursor(self._conn.executemany(*a, **k), self.lock)

    def executescript(self, *a, **k):
        with self.lock:
            return _LockedCursor(self._conn.executescript(*a, **k), self.lock)

    def commit(self):
        with self.lock:
            return self._conn.commit()

    def rollback(self):
        with self.lock:
            return self._conn.rollback()

    def backup(self, target, *a, **k):
        with self.lock:
            return self._conn.backup(getattr(target, "_conn", target), *a, **k)

    def close(self):
        with self.lock:
            return self._conn.close()

    def __enter__(self):
        self.lock.acquire()
        try:
            return self._conn.__enter__() and self
        except BaseException:
            self.lock.release()
            raise

    def __exit__(self, *exc):
        try:
            return self._conn.__exit__(*exc)
        finally:
            self.lock.release()

    def __getattr__(self, name):
        return getattr(self._conn, name)

    def __setattr__(self, name, value):          # pl. row_factory
        setattr(self._conn, name, value)


class Store:
    def __init__(self, path: str = ":memory:", clock=datetime.now):
        self.clock = clock
        self.path = path
        self.box = None          # W1.12: CryptoBox (bekapcsolt titkosításnál a napló részletei titkosítva)
        self.db = LockedConnection(sqlite3.connect(path, check_same_thread=False))      # win-2.04: szálbiztos
        self.db.row_factory = sqlite3.Row
        if path != ":memory:":                       # W1.9/S2: SQLite-beállítások éles használathoz
            self.db.execute("PRAGMA busy_timeout=5000")
            self.db.execute("PRAGMA journal_mode=WAL")
            # M1.3: hordozható módban (pendrive, váratlan kihúzás) minden commit lemezre kerül
            self.db.execute("PRAGMA synchronous=" + ("FULL" if os.environ.get("ALFRED_PORTABLE") == "1" else "NORMAL"))
        self.db.executescript(SCHEMA)
        self.db.commit()

    def _now(self) -> str:
        return _iso(self.clock())

    # ---------------- naptár / emlékeztető ----------------
    def add_event(self, title: str, when: datetime, kind: str = "event",
                  has_time: bool = True) -> int:
        cur = self.db.execute(
            "INSERT INTO events(kind,title,due,has_time,created) VALUES(?,?,?,?,?)",
            (kind, title, _iso(when), int(has_time), self._now()))
        self.db.commit()
        return cur.lastrowid

    def list_events(self, start: Optional[datetime] = None, end: Optional[datetime] = None,
                    kind: Optional[str] = None, only_pending: bool = False) -> list:
        q, a = "SELECT * FROM events WHERE 1=1", []
        if start:
            q += " AND due>=?"; a.append(_iso(start))
        if end:
            q += " AND due<?"; a.append(_iso(end))
        if kind:
            q += " AND kind=?"; a.append(kind)
        if only_pending:
            q += " AND fired=0"
        return [dict(r) for r in self.db.execute(q + " ORDER BY due, id", a)]

    def get_event(self, eid: int) -> Optional[dict]:
        r = self.db.execute("SELECT * FROM events WHERE id=?", (eid,)).fetchone()
        return dict(r) if r else None

    def delete_event(self, eid: int) -> bool:
        cur = self.db.execute("DELETE FROM events WHERE id=?", (eid,))
        self.db.commit()
        return cur.rowcount > 0

    def due_reminders(self, now: datetime) -> list:
        rows = self.db.execute(
            "SELECT * FROM events WHERE kind='reminder' AND fired=0 AND due<=? ORDER BY due",
            (_iso(now),))
        return [dict(r) for r in rows]

    def mark_fired(self, eid: int) -> None:
        self.db.execute("UPDATE events SET fired=1 WHERE id=?", (eid,))
        self.db.commit()

    # ---------------- jegyzetek ----------------
    def add_note(self, text: str) -> int:
        cur = self.db.execute("INSERT INTO notes(text,created) VALUES(?,?)",
                              (text, self._now()))
        self.db.commit()
        return cur.lastrowid

    def list_notes(self, n: int = 10) -> list:
        rows = self.db.execute("SELECT * FROM notes ORDER BY id DESC LIMIT ?", (n,))
        return [dict(r) for r in rows]

    def search_notes(self, query: str) -> list:
        like = "%" + query.replace("%", "") + "%"
        rows = self.db.execute(
            "SELECT * FROM notes WHERE text LIKE ? ORDER BY id DESC LIMIT 20", (like,))
        return [dict(r) for r in rows]

    def get_note(self, nid: int) -> Optional[dict]:
        r = self.db.execute("SELECT * FROM notes WHERE id=?", (nid,)).fetchone()
        return dict(r) if r else None

    def delete_note(self, nid: int) -> bool:
        cur = self.db.execute("DELETE FROM notes WHERE id=?", (nid,))
        self.db.commit()
        return cur.rowcount > 0

    # ---------------- feladatok ----------------
    def add_task(self, title: str, agent: Optional[str] = None, due: Optional[str] = None,
                 source: str = "user", status: str = "open") -> int:
        now = self._now()
        cur = self.db.execute(
            "INSERT INTO tasks(title,status,agent,due,source,created,updated) "
            "VALUES(?,?,?,?,?,?,?)", (title, status, agent, due, source, now, now))
        self.db.commit()
        return cur.lastrowid

    def get_task(self, tid: int) -> Optional[dict]:
        r = self.db.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
        return dict(r) if r else None

    def list_tasks(self, status: Optional[str] = None, active_only: bool = False) -> list:
        q, a = "SELECT * FROM tasks WHERE 1=1", []
        if status:
            q += " AND status=?"; a.append(status)
        if active_only:
            q += " AND status NOT IN ('done','failed','cancelled')"
        return [dict(r) for r in self.db.execute(q + " ORDER BY id", a)]

    def set_task(self, tid: int, status: str, result: Optional[str] = None) -> bool:
        if status not in TASK_STATUSES:
            raise ValueError("ismeretlen státusz: " + status)
        cur = self.db.execute(
            "UPDATE tasks SET status=?, result=COALESCE(?,result), updated=? WHERE id=?",
            (status, result, self._now(), tid))
        self.db.commit()
        return cur.rowcount > 0

    def add_task_step(self, tid: int, step: str) -> None:
        t = self.get_task(tid)
        if not t:
            return
        steps = json.loads(t["steps"])
        steps.append(step)
        self.db.execute("UPDATE tasks SET steps=?, updated=? WHERE id=?",
                        (json.dumps(steps, ensure_ascii=False), self._now(), tid))
        self.db.commit()

    # ---------------- fejlesztési igények (ügynökönként) ----------------
    def add_dev(self, agent: str, text: str) -> int:
        now = self._now()
        cur = self.db.execute("INSERT INTO dev_requests(agent,text,created,updated) VALUES(?,?,?,?)",
                              (agent, text, now, now))
        self.db.commit()
        return cur.lastrowid

    def get_dev(self, did: int) -> Optional[dict]:
        r = self.db.execute("SELECT * FROM dev_requests WHERE id=?", (did,)).fetchone()
        return dict(r) if r else None

    def list_dev(self, agent: Optional[str] = None, status: Optional[str] = None) -> list:
        q, a = "SELECT * FROM dev_requests WHERE 1=1", []
        if agent:
            q += " AND agent=?"; a.append(agent)
        if status:
            q += " AND status=?"; a.append(status)
        return [dict(r) for r in self.db.execute(q + " ORDER BY id", a)]

    def set_dev(self, did: int, status: str) -> bool:
        if status not in ("open", "done"):
            raise ValueError("ismeretlen státusz: " + status)
        cur = self.db.execute("UPDATE dev_requests SET status=?, updated=? WHERE id=?",
                              (status, self._now(), did))
        self.db.commit()
        return cur.rowcount > 0

    # ---------------- beállítások (kulcs-érték) ----------------
    def get_setting(self, key: str, default=None):
        row = self.db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        self.db.execute("INSERT INTO settings(key,value,updated) VALUES(?,?,?) "
                        "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated=excluded.updated",
                        (key, str(value), self._now()))
        self.db.commit()

    # ---------------- nyomkövetés / mérőszámok ----------------
    def add_trace(self, t: dict) -> int:
        cur = self.db.execute(
            "INSERT INTO traces(ts,text,kind,name,tier,tools,approval,ms,llm_calls,llm_ms,tokens,ok,err) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (self._now(), t.get("text", "")[:200], t.get("kind", ""), t.get("name", "") or "", t.get("tier"),
             json.dumps(t.get("tools", []), ensure_ascii=False), t.get("approval", ""), int(t.get("ms", 0)),
             int(t.get("llm_calls", 0)), int(t.get("llm_ms", 0)), int(t.get("tokens", 0)),
             1 if t.get("ok", True) else 0, (t.get("err") or "")[:200]))
        self.db.execute("DELETE FROM traces WHERE id <= (SELECT MAX(id) FROM traces) - 5000")
        self.db.commit()
        return cur.lastrowid

    def traces(self, n: int = 20, since: str = None) -> list:
        q, a = "SELECT * FROM traces", []
        if since:
            q += " WHERE ts >= ?"
            a.append(since)
        rows = self.db.execute(q + " ORDER BY id DESC LIMIT ?", a + [int(n)]).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            try:
                d["tools"] = json.loads(d["tools"])
            except ValueError:
                d["tools"] = []
            out.append(d)
        return out

    # ---------------- napló (hash-lánc, append-only) ----------------
    def audit(self, kind: str, detail: dict, actor: str = "core") -> int:
        # win-2.04: az előző hash kiolvasása és az új sor beírása egy egység (különben párhuzamos írásnál a lánc elágazik)
        with self.db.lock:
            row = self.db.execute("SELECT hash FROM audit ORDER BY id DESC LIMIT 1").fetchone()
            prev = row["hash"] if row else GENESIS
            ts = self._now()
            det = json.dumps(detail, ensure_ascii=False, sort_keys=True, default=str)
            box = self.box
            if box is not None and box.enabled():              # W1.12 (A47): a hash-lánc a TÁROLT értéken számol
                det = box.encrypt(det, "audit.detail")
            h = hashlib.sha256("|".join([prev, ts, actor, kind, det]).encode()).hexdigest()
            cur = self.db.execute(
                "INSERT INTO audit(ts,actor,kind,detail,prev,hash) VALUES(?,?,?,?,?,?)",
                (ts, actor, kind, det, prev, h))
            self.db.commit()
            return cur.lastrowid

    def audit_tail(self, n: int = 10) -> list:
        rows = [dict(r) for r in self.db.execute("SELECT * FROM audit ORDER BY id DESC LIMIT ?", (n,))][::-1]
        if self.box is not None:
            for r in rows:
                try:
                    r["detail"] = self.box.decrypt(r["detail"], "audit.detail")
                except Exception:
                    r["detail"] = "[titkosítva – a kulcs nem érhető el]"
        return rows

    def audit_verify(self) -> tuple:
        """(rendben, hibás_id vagy None)"""
        prev = GENESIS
        for r in self.db.execute("SELECT * FROM audit ORDER BY id"):
            h = hashlib.sha256("|".join([prev, r["ts"], r["actor"], r["kind"],
                                         r["detail"]]).encode()).hexdigest()
            if r["prev"] != prev or r["hash"] != h:
                return False, r["id"]
            prev = r["hash"]
        return True, None

    # ---------------- mentés / zárás ----------------
    def backup(self, directory: str, keep: int = 7):
        """Konzisztens másolat a saját mentéskönyvtárba; a legrégebbiekből `keep` marad."""
        import os
        if self.path == ":memory:":
            return None
        os.makedirs(directory, exist_ok=True)
        dest = os.path.join(directory, "alfred-" + self.clock().strftime("%Y%m%d-%H%M%S") + ".db")
        dst = sqlite3.connect(dest)
        with dst:
            self.db.backup(dst)
        dst.close()
        olds = sorted(f for f in os.listdir(directory) if f.startswith("alfred-") and f.endswith(".db"))
        for f in olds[:-keep]:
            os.remove(os.path.join(directory, f))
        return dest

    def integrity(self) -> str:
        """M1.3: gyors épség-ellenőrzés (PRAGMA quick_check) – 'ok', vagy az első hiba szövege."""
        try:
            row = self.db.execute("PRAGMA quick_check").fetchone()
            return str(row[0]) if row else "ok"
        except sqlite3.DatabaseError as e:
            return str(e)

    def journal_mode(self) -> str:
        return str(self.db.execute("PRAGMA journal_mode").fetchone()[0]).lower()

    def close(self) -> None:
        self.db.commit()
        try:
            self.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        except sqlite3.DatabaseError:
            pass
        self.db.close()
