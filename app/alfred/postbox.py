"""Postaláda + Notifier + kimenő sor (W1.5).

- Postaláda (`inbox`): tartós, nyugtázható; minden értesítés ide kerül, tehát semmi nem vész el (játék/alvás után is megvan).
- Kimenő sor (`outbox`): a külső csatornák (Windows-értesítés, később Telegram/ntfy) elé; érvényesség, újrapróbálás, összevonás.
- Notifier: egyetlen szabályrendszer: szintek, csendes órák, ne zavarj, játék-mód, összevonás (`dedupe_key`), elévülés.
Külső csatornára SOHA nem megy teljes tartalom: csak minimális szöveg (A13/A20); `sensitive` jelzéssel még az sem.
"""
import json
import sqlite3
from datetime import datetime, timedelta

LEVELS = ("info", "normal", "important", "critical")
EXTERNAL = ("windows", "telegram", "ntfy")
HOLD_STATES = ("game", "fullscreen", "presentation")

SCHEMA = """
CREATE TABLE IF NOT EXISTS inbox(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL, level TEXT NOT NULL, source TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL DEFAULT '',
  dedupe_key TEXT, count INTEGER NOT NULL DEFAULT 1, read INTEGER NOT NULL DEFAULT 0, sensitive INTEGER NOT NULL DEFAULT 0,
  expires TEXT);
CREATE INDEX IF NOT EXISTS inbox_dedupe ON inbox(dedupe_key, read);
CREATE TABLE IF NOT EXISTS outbox(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL, channel TEXT NOT NULL, text TEXT NOT NULL, inbox_id INTEGER,
  dedupe_key TEXT, expires TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
  attempts INTEGER NOT NULL DEFAULT 0, next_try TEXT NOT NULL, last_err TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS outbox_status ON outbox(status, next_try);
"""


def _iso(d):
    return d.strftime("%Y-%m-%dT%H:%M:%S")


def _hm(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


class Notifier:
    def __init__(self, store, settings, port=None, clock=datetime.now, bus=None):
        self.db, self.settings, self.clock, self.bus = store.db, settings, clock, bus
        self.port = port
        self.drivers = {}                 # csatorna -> fn(text) -> None (hiba: kivétel)
        self.critical_sources = set()     # A45: csak a felhasználó által kritikusnak jelölt osztály üt át a csendes órán
        self.db.executescript(SCHEMA)
        self.db.commit()

    # ---------- szabályok ----------
    def in_quiet_hours(self, now=None) -> bool:
        if not self.settings.flag("notify.quiet.enabled"):
            return False
        now = now or self.clock()
        cur = now.hour * 60 + now.minute
        a, b = _hm(self.settings.get("notify.quiet.from")), _hm(self.settings.get("notify.quiet.to"))
        return (a <= cur < b) if a <= b else (cur >= a or cur < b)

    def hold_reason(self, level: str, source: str) -> str:
        """'' = most küldhető külsőleg; különben a visszatartás oka."""
        crit = level == "critical" and source in self.critical_sources
        if self.settings.flag("notify.dnd") and not crit:
            return "ne zavarj"
        if self.in_quiet_hours() and not crit:
            return "csendes órák"
        if self.settings.flag("notify.game") and self.port is not None and not crit:
            st = self.port.user_state()
            if st in HOLD_STATES:
                return "játék/teljes képernyő"
        return ""

    # ---------- küldés ----------
    def notify(self, level: str, source: str, title: str, body: str = "", dedupe_key: str = None,
               ttl_min: int = 60, sensitive: bool = False, channels=("windows", "telegram")) -> int:
        if level not in LEVELS:
            raise ValueError("szint: " + "/".join(LEVELS))
        now = self.clock()
        exp = _iso(now + timedelta(minutes=ttl_min))
        row = None
        if dedupe_key:
            row = self.db.execute("SELECT id,count FROM inbox WHERE dedupe_key=? AND read=0 ORDER BY id DESC LIMIT 1",
                                  (dedupe_key,)).fetchone()
        if row:                                     # összevonás: nem új sor, hanem számláló + frissítés
            iid = row["id"]
            self.db.execute("UPDATE inbox SET count=count+1, ts=?, title=?, body=?, expires=? WHERE id=?",
                            (_iso(now), title, body, exp, iid))
            self.db.commit()
            if self.bus:
                self.bus.publish("inbox.updated", id=iid, level=level)
            return iid                              # összevont értesítés külsőleg nem ismétlődik
        cur = self.db.execute(
            "INSERT INTO inbox(ts,level,source,title,body,dedupe_key,sensitive,expires) VALUES(?,?,?,?,?,?,?,?)",
            (_iso(now), level, source, title, body, dedupe_key, int(sensitive), exp))
        iid = cur.lastrowid
        if level != "info":
            for ch in channels:
                if ch in EXTERNAL and self._channel_on(ch):
                    self.db.execute(
                        "INSERT INTO outbox(ts,channel,text,inbox_id,dedupe_key,expires,status,next_try) VALUES(?,?,?,?,?,?,?,?)",
                        (_iso(now), ch, self.external_text(level, source, title, sensitive), iid, dedupe_key, exp,
                         "held" if self.hold_reason(level, source) else "pending", _iso(now)))
        self.db.commit()
        if self.bus:
            self.bus.publish("inbox.new", id=iid, level=level, source=source)
        return iid

    def _channel_on(self, ch: str) -> bool:
        if ch == "windows" and not self.settings.flag("notify.windows"):
            return False
        if ch == "telegram" and not self.settings.flag("notify.telegram"):
            return False
        return ch in self.drivers          # Windows-értesítés (W4 héj), Telegram/ntfy (W5): csak bekötött meghajtóval

    @staticmethod
    def external_text(level: str, source: str, title: str, sensitive: bool) -> str:
        if sensitive:
            return "Új értesítés az Alfrédban."
        return title[:120]

    # ---------- kimenő sor ----------
    def flush(self, now=None) -> dict:
        """Elévült elemek lezárása, visszatartottak felszabadítása, a küldhetők kiküldése. -> összesítés"""
        now = now or self.clock()
        n = {"sent": 0, "failed": 0, "expired": 0, "held": 0}
        cur_iso = _iso(now)
        n["expired"] = self.db.execute(
            "UPDATE outbox SET status='expired' WHERE status IN ('pending','held') AND expires<?", (cur_iso,)).rowcount
        rows = self.db.execute("SELECT o.*, i.level AS lvl, i.source AS src FROM outbox o LEFT JOIN inbox i ON i.id=o.inbox_id "
                               "WHERE o.status IN ('pending','held') AND o.next_try<=? ORDER BY o.id", (cur_iso,)).fetchall()
        for r in rows:
            if self.hold_reason(r["lvl"] or "normal", r["src"] or ""):
                self.db.execute("UPDATE outbox SET status='held' WHERE id=?", (r["id"],))
                n["held"] += 1
                continue
            drv = self.drivers.get(r["channel"])
            if drv is None:
                continue                      # nincs bekötött meghajtó: a sor vár (vagy elévül), „elküldöttnek” nem jelöljük
            try:
                drv(r["text"])
                self.db.execute("UPDATE outbox SET status='sent', attempts=attempts+1 WHERE id=?", (r["id"],))
                n["sent"] += 1
            except Exception as e:
                att = r["attempts"] + 1
                if att >= 5:
                    self.db.execute("UPDATE outbox SET status='failed', attempts=?, last_err=? WHERE id=?",
                                    (att, str(e)[:200], r["id"]))
                else:
                    back = _iso(now + timedelta(seconds=30 * 2 ** att))
                    self.db.execute("UPDATE outbox SET status='pending', attempts=?, next_try=?, last_err=? WHERE id=?",
                                    (att, back, str(e)[:200], r["id"]))
                n["failed"] += 1
        self.db.commit()
        return n

    # ---------- postaláda ----------
    def inbox(self, unread_only: bool = False, limit: int = 50) -> list:
        q = "SELECT * FROM inbox" + (" WHERE read=0" if unread_only else "") + " ORDER BY id DESC LIMIT ?"
        return [dict(r) for r in self.db.execute(q, (limit,))]

    def unread_count(self) -> int:
        return self.db.execute("SELECT COUNT(*) FROM inbox WHERE read=0").fetchone()[0]

    def mark_read(self, iid=None) -> int:
        if iid is None:
            c = self.db.execute("UPDATE inbox SET read=1 WHERE read=0").rowcount
        else:
            c = self.db.execute("UPDATE inbox SET read=1 WHERE id=?", (iid,)).rowcount
        self.db.commit()
        return c

    def missed_since(self, since: datetime) -> list:
        """„Elmulasztott emlékeztetők” ébredéskor / indításkor: a megadott időpont óta érkezett olvasatlan tételek."""
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM inbox WHERE read=0 AND ts>=? ORDER BY id", (_iso(since),))]
