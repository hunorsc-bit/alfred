"""Közös ügynökmemória (W2.12, A41): névterek + jogosultság, az Archívumra épül (nincs új ügynök, nincs migráció).

- `general`: mindenkinek olvasható; írni csak a kijelölt ügynökök.
- `work`: iroda/ügyfél (Stark, Zeus, Athena, Archívum, Friday).
- `finance`: CSAK a Kassza (és a felhasználó) látja; külső AI-hoz és Telegramra SOHA (export-szűrő kikényszeríti).
- Idegen (külső) tartalomból származó „tény" `pending` – csak a felhasználó jóváhagyásával kerül a közösbe (A21).
- A felhasználó mindent láthat/szerkeszthet; törlés a felületen megerősítéssel; hangból és Telegramról soha.
A tábla additív (CREATE IF NOT EXISTS): meglévő adat nem módosul.
"""
from datetime import datetime

NAMESPACES = ("general", "work", "finance")
ORIGINS = ("user", "agent", "external")
SCHEMA = """
CREATE TABLE IF NOT EXISTS shared_memory(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL, ns TEXT NOT NULL, agent TEXT NOT NULL, origin TEXT NOT NULL,
  text TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'approved');
CREATE INDEX IF NOT EXISTS shared_memory_ns ON shared_memory(ns, status);
"""
ALL = ("alfred", "friday", "chronos", "kassza", "pepper", "archivum", "rose", "sherlock", "szerkeszto",
       "oracle", "banner", "hulk", "stark", "zeus", "athena", "jegyzet")
ACL = {
    "read": {"general": set(ALL), "work": {"alfred", "archivum", "friday", "stark", "zeus", "athena", "pepper", "chronos"},
             "finance": {"alfred", "kassza"}},
    "write": {"general": {"alfred", "archivum", "friday", "chronos", "rose", "sherlock", "szerkeszto", "jegyzet", "pepper"},
              "work": {"alfred", "archivum", "stark", "zeus", "athena"},
              "finance": {"alfred", "kassza"}},
}
EXTERNAL_AGENTS = ("oracle",)           # külső AI-hídhoz tartozó ügynökök: sosem látnak finance-t (a tábla szerint amúgy sem)
MAX_TEXT = 600


class MemoryError_(PermissionError):
    pass


class SharedMemory:
    def __init__(self, store, clock=datetime.now):
        self.db, self.clock = store.db, clock
        self.db.executescript(SCHEMA)
        self.db.commit()

    def _now(self):
        return self.clock().strftime("%Y-%m-%dT%H:%M:%S")

    # ---- írás
    def remember(self, agent: str, ns: str, text: str, origin: str = "agent") -> dict:
        if ns not in NAMESPACES:
            raise ValueError("névtér: " + "/".join(NAMESPACES))
        if origin not in ORIGINS:
            raise ValueError("eredet: " + "/".join(ORIGINS))
        text = " ".join(str(text or "").split())
        if not text:
            raise ValueError("üres szöveg")
        if len(text) > MAX_TEXT:
            raise ValueError(f"legfeljebb {MAX_TEXT} karakter")
        if origin != "user" and agent not in ACL["write"][ns]:
            raise MemoryError_(f"{agent} nem írhat a(z) {ns} névtérbe")
        status = "pending" if origin == "external" else "approved"     # idegen tartalom csak jóváhagyással
        cur = self.db.execute("INSERT INTO shared_memory(ts,ns,agent,origin,text,status) VALUES(?,?,?,?,?,?)",
                              (self._now(), ns, agent, origin, text, status))
        self.db.commit()
        return {"id": cur.lastrowid, "status": status}

    # ---- olvasás
    def recall(self, agent: str, ns: str = None, query: str = "", limit: int = 20) -> list:
        spaces = [ns] if ns else list(NAMESPACES)
        out = []
        for s in spaces:
            if s not in NAMESPACES or agent not in ACL["read"][s]:
                continue
            q, a = "SELECT * FROM shared_memory WHERE ns=? AND status='approved'", [s]
            if query:
                q += " AND text LIKE ?"
                a.append(f"%{query}%")
            out += [dict(r) for r in self.db.execute(q + " ORDER BY id DESC LIMIT ?", a + [int(limit)])]
        out.sort(key=lambda r: r["id"], reverse=True)
        return out[:int(limit)]

    def listing(self, ns: str = None, status: str = None) -> list:
        """A felhasználó teljes nézete (minden névtér, minden állapot)."""
        q, a = "SELECT * FROM shared_memory WHERE 1=1", []
        if ns:
            q += " AND ns=?"; a.append(ns)
        if status:
            q += " AND status=?"; a.append(status)
        return [dict(r) for r in self.db.execute(q + " ORDER BY id DESC LIMIT 200", a)]

    def pending(self) -> list:
        return self.listing(status="pending")

    # ---- a felhasználó műveletei (a web végpont hívja, megerősítéssel)
    def approve(self, mid: int) -> bool:
        cur = self.db.execute("UPDATE shared_memory SET status='approved' WHERE id=? AND status='pending'", (int(mid),))
        self.db.commit()
        return cur.rowcount > 0

    def update(self, mid: int, text: str) -> bool:
        text = " ".join(str(text or "").split())[:MAX_TEXT]
        if not text:
            raise ValueError("üres szöveg")
        cur = self.db.execute("UPDATE shared_memory SET text=? WHERE id=?", (text, int(mid)))
        self.db.commit()
        return cur.rowcount > 0

    def delete(self, mid: int) -> bool:
        cur = self.db.execute("DELETE FROM shared_memory WHERE id=?", (int(mid),))
        self.db.commit()
        return cur.rowcount > 0

    # ---- kimenő szűrő
    @staticmethod
    def external_safe(rows: list) -> list:
        """Külső AI-nak / Telegramnak szánt tartalomból a pénzügyi névtér KIKERÜL (A41, a pénzügyi adat szabály)."""
        return [r for r in rows if r.get("ns") != "finance"]

    def counts(self) -> dict:
        d = {n: 0 for n in NAMESPACES}
        for r in self.db.execute("SELECT ns, COUNT(*) c FROM shared_memory WHERE status='approved' GROUP BY ns"):
            d[r["ns"]] = r["c"]
        d["pending"] = self.db.execute("SELECT COUNT(*) FROM shared_memory WHERE status='pending'").fetchone()[0]
        return d
