"""Közös ügynökmemória (W2.12, A41): névterek + jogosultság, az Archívumra épül (nincs új ügynök, nincs migráció).

- `general`: mindenkinek olvasható; írni csak a kijelölt ügynökök.
- `work`: iroda/ügyfél (Stark, Zeus, Athena, Archívum, Friday).
- `finance`: CSAK a Kassza (és a felhasználó) látja; külső AI-hoz és Telegramra SOHA (export-szűrő kikényszeríti).
- Idegen (külső) tartalomból származó „tény" `pending` – csak a felhasználó jóváhagyásával kerül a közösbe (A21).
- A felhasználó mindent láthat/szerkeszthet; törlés a felületen megerősítéssel; hangból és Telegramról soha.
A tábla additív (CREATE IF NOT EXISTS): meglévő adat nem módosul.
"""
from datetime import datetime

NAMESPACES = ("general", "work", "finance", "rolam", "agent", "decision")   # W11: Rólam, ügynökönkénti emlékek, döntések
PRIVATE_NS = ("agent", "decision")      # W11: csak a tulajdonos ügynök (és az Alfréd) olvassa
REVIEW_NS = ("rolam", "agent", "decision")   # W11: ügynök által javasolt emlék csak a felhasználó jóváhagyásával él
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
        self.store, self.db, self.clock = store, store.db, clock
        self.db.executescript(SCHEMA)
        for col in ("kind TEXT DEFAULT ''", "replaces INTEGER"):                  # W11: additív oszlopok
            try:
                self.db.execute(f"ALTER TABLE shared_memory ADD COLUMN {col}")
            except Exception:
                pass
        self.db.commit()

    def _now(self):
        return self.clock().strftime("%Y-%m-%dT%H:%M:%S")

    # ---- W1.12 (A47): mezőszintű titkosítás
    def _box(self):
        b = getattr(self.store, "box", None)
        return b if (b is not None and b.enabled()) else None

    def _enc(self, text: str) -> str:
        b = self._box()
        return b.encrypt(text, "shared_memory.text") if b else text

    def _dec_rows(self, rows: list) -> list:
        b = getattr(self.store, "box", None)
        if b is None:
            return rows
        for r in rows:
            try:
                r["text"] = b.decrypt(r["text"], "shared_memory.text")
            except Exception:
                r["text"] = "[titkosítva – a kulcs nem érhető el]"
        return rows

    def encrypt_existing(self) -> int:
        """A titkosítatlan sorok átalakítása (a bekapcsoláskor, mentés UTÁN). -> átalakított sorok száma"""
        b = self._box()
        if not b:
            return 0
        from .cryptobox import is_encrypted
        n = 0
        with self.db.lock:
            for r in list(self.db.execute("SELECT id, text FROM shared_memory")):
                if not is_encrypted(r["text"]):
                    self.db.execute("UPDATE shared_memory SET text=? WHERE id=?", (b.encrypt(r["text"], "shared_memory.text"), r["id"]))
                    n += 1
            self.db.commit()
        return n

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
        if origin != "user" and ns not in REVIEW_NS and agent not in ACL["write"][ns]:
            raise MemoryError_(f"{agent} nem írhat a(z) {ns} névtérbe")
        status = "pending" if origin == "external" or (origin == "agent" and ns in REVIEW_NS) else "approved"
        verdict = self.compare(ns, agent, text)                # W11 (mem0-minta): új / frissít / ellentmond / felesleges
        if verdict["kind"] == "felesleges" and origin == "user":
            return {"id": verdict["id"], "status": "approved", "kind": "felesleges", "text": verdict["text"]}
        with self.db.lock:
            cur = self.db.execute("INSERT INTO shared_memory(ts,ns,agent,origin,text,status,kind,replaces) VALUES(?,?,?,?,?,?,?,?)",
                                  (self._now(), ns, agent, origin, self._enc(text), status, verdict["kind"], verdict.get("id")))
            if status == "approved" and verdict["kind"] == "frissítés" and verdict.get("id"):
                self.db.execute("DELETE FROM shared_memory WHERE id=?", (verdict["id"],))    # a felhasználó új szava felülírja a régit
            self.db.commit()
        return {"id": cur.lastrowid, "status": status, "kind": verdict["kind"], "old": verdict.get("text")}

    # ---- W11: összevetés a meglévő emlékekkel (szabály-alapú, modell nélkül)
    @staticmethod
    def _tok(s):
        import re as _re
        import unicodedata as _u
        s = "".join(c for c in _u.normalize("NFKD", str(s).lower()) if not _u.combining(c))
        stop = {"a", "az", "es", "is", "hogy", "nem", "ne", "soha", "egy", "van", "vagyok", "mindig", "en", "o", "the", "and"}
        return {w for w in _re.findall(r"[a-z0-9]+", s) if w not in stop and len(w) > 1}

    @staticmethod
    def _neg(s):
        import re as _re
        return bool(_re.search(r"(?i)\b(nem|ne|soha|semmiképp|never|don't|not)\b", s))

    def compare(self, ns: str, agent: str, text: str) -> dict:
        q, a = "SELECT id, text, agent FROM shared_memory WHERE ns=?", [ns]
        if ns in PRIVATE_NS:
            q += " AND agent=?"
            a.append(agent)
        rows = self._dec_rows([dict(r) for r in self.db.execute(q + " ORDER BY id DESC LIMIT 400", a)])
        new = self._tok(text)
        if not new:
            return {"kind": "új"}
        best, score = None, 0.0
        for r in rows:
            old = self._tok(r["text"])
            if not old:
                continue
            j = len(new & old) / len(new | old)
            if j > score:
                best, score = r, j
        if best is None or score < 0.34:
            return {"kind": "új"}
        import re as _re
        nums_new, nums_old = set(_re.findall(r"\d+", text)), set(_re.findall(r"\d+", best["text"]))
        if self._neg(text) != self._neg(best["text"]) or (nums_new and nums_old and nums_new != nums_old):
            return {"kind": "ellentmondás", "id": best["id"], "text": best["text"]}
        if score >= 0.8:
            return {"kind": "felesleges", "id": best["id"], "text": best["text"]}
        return {"kind": "frissítés", "id": best["id"], "text": best["text"]}

    def style_hints(self) -> list:
        """A Rólam-emlékek közül a válaszok stílusára vonatkozók (tegezés, hossz, munkaidő) – a rendszerprompthoz."""
        import re as _re
        rows = self._dec_rows([dict(r) for r in self.db.execute(
            "SELECT text FROM shared_memory WHERE ns='rolam' AND status='approved' ORDER BY id DESC LIMIT 100")])
        return [r["text"][:120] for r in rows if _re.search(r"(?i)tegez|magáz|röviden|tömör|részletes|hosszabb|munkaid|szólíts|stílus", r["text"])][:5]

    def decisions_about(self, name: str) -> list:
        n = self._tok(name)
        rows = self._dec_rows([dict(r) for r in self.db.execute(
            "SELECT * FROM shared_memory WHERE ns='decision' AND status='approved' ORDER BY id DESC LIMIT 200")])
        return [r for r in rows if n and n <= self._tok(r["text"])]

    # ---- olvasás
    def recall(self, agent: str, ns: str = None, query: str = "", limit: int = 20) -> list:
        spaces = [ns] if ns else list(NAMESPACES)
        out = []
        for s in spaces:
            if s not in NAMESPACES:
                continue
            if s in PRIVATE_NS:
                q, a = "SELECT * FROM shared_memory WHERE ns=? AND status='approved'" + ("" if agent == "alfred" else " AND agent=?"), \
                    [s] + ([] if agent == "alfred" else [agent])
            elif s == "rolam":
                q, a = "SELECT * FROM shared_memory WHERE ns=? AND status='approved'", [s]
            elif agent not in ACL["read"][s]:
                continue
            else:
                q, a = "SELECT * FROM shared_memory WHERE ns=? AND status='approved'", [s]
            if getattr(self.store, "box", None) is not None:
                # titkosított szövegen SQL-ben nem lehet keresni: visszafejtés után, Pythonban szűrünk
                rows = self._dec_rows([dict(r) for r in self.db.execute(q + " ORDER BY id DESC LIMIT 2000", a)])
                if query:
                    ql = query.casefold()
                    rows = [r for r in rows if ql in r["text"].casefold()]
                out += rows[:int(limit)]
                continue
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
        return self._dec_rows([dict(r) for r in self.db.execute(q + " ORDER BY id DESC LIMIT 200", a)])

    def pending(self) -> list:
        return self.listing(status="pending")

    # ---- a felhasználó műveletei (a web végpont hívja, megerősítéssel)
    def approve(self, mid: int) -> bool:
        with self.db.lock:
            row = self.db.execute("SELECT kind, replaces FROM shared_memory WHERE id=? AND status='pending'", (int(mid),)).fetchone()
            cur = self.db.execute("UPDATE shared_memory SET status='approved' WHERE id=? AND status='pending'", (int(mid),))
            if row is not None and row["replaces"] and row["kind"] in ("frissítés", "ellentmondás"):
                self.db.execute("DELETE FROM shared_memory WHERE id=?", (row["replaces"],))   # a jóváhagyott új változat felváltja a régit
            self.db.commit()
        return cur.rowcount > 0

    def export_markdown(self, labels=None) -> str:
        labels = labels or {}
        rows = self._dec_rows([dict(r) for r in self.db.execute(
            "SELECT * FROM shared_memory WHERE status='approved' AND ns!='finance' ORDER BY ns, agent, id")])
        out = ["# Az Alfréd emlékei", "", f"Exportálva: {self._now()[:16].replace('T', ' ')} (a pénzügyi névtér nem kerül bele)", ""]
        title = {"rolam": "Rólam", "general": "Általános", "work": "Munka", "agent": "Ügynökök emlékei", "decision": "Döntések"}
        for ns in ("rolam", "general", "work", "decision", "agent"):
            grp = [r for r in rows if r["ns"] == ns]
            if not grp:
                continue
            out += [f"## {title[ns]}", ""]
            for r in grp:
                who = f"**{labels.get(r['agent'], r['agent'])}**: " if ns in PRIVATE_NS else ""
                out.append(f"- {who}{r['text']}  _(#{r['id']}, {r['ts'][:10]})_")
            out.append("")
        return "\n".join(out)

    def update(self, mid: int, text: str) -> bool:
        text = " ".join(str(text or "").split())[:MAX_TEXT]
        if not text:
            raise ValueError("üres szöveg")
        cur = self.db.execute("UPDATE shared_memory SET text=? WHERE id=?", (self._enc(text), int(mid)))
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
