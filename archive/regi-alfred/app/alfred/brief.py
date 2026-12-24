"""Napi vezetői brief (W2.9) + esti zárás (W2.11): sablon, modell NÉLKÜL – gyors, determinisztikus, olcsó.

Reggel (alapból 08:00): prioritások, naptár/emlékeztetők, olvasatlan postaláda, levél, top hírek, rendszerállapot.
Este (alapból 17:00): mi készült el ma, mi maradt nyitva, holnap, és a **vállalás-javaslatok** – ezek csak javaslatok:
a felhasználó jóváhagyása (kattintás a felületen) után lesz belőlük teendő / új határidő. Magától semmit nem vállal.
Késői kézbesítés: ha az Alfréd a kijelölt időpontban nem futott, a reggeli brief 11:00-ig, az esti 22:00-ig még kijön.
Kézbesítés: a postaládába (Notifier); külső csatornára csak minimális szöveg megy (érzékeny).
"""
import json
import re
from datetime import datetime, timedelta

LATE_UNTIL = {"morning": 11, "evening": 22}
KINDS = ("morning", "evening")
_WD = ["hétfő", "kedd", "szerda", "csütörtök", "péntek", "szombat", "vasárnap"]
_PROMISE_RE = re.compile(r"\b(holnap|jövő héten|majd|meg kell|kell még|vissza kell)\b", re.I)
MAX_PROPOSALS = 8


def _hm(s: str):
    h, m = s.split(":")
    return int(h), int(m)


class Brief:
    def __init__(self, store, clock, digest=None, inbox_unread=None):
        """digest: a meglévő Digest (reggeli blokkok újrahasznosítása); inbox_unread: fn() -> int."""
        self.store, self.clock, self.digest, self.inbox_unread = store, clock, digest, inbox_unread
        self.deliver = None          # fn(kind, title, text) – az Alfred köti be (Notifier); None = csak visszaadja
        self.client_mail = None      # W3B.11: fn() -> [{"ref","ugyfel","targy","kategoria","surgos"}] (Zeus, modell nélkül)
        self.invoices_due = None     # W3B.11: fn() -> [{"id","partner","due","late"}] (Athena, W3B.6)
        self.scheduler = False       # csak éles futásnál (terminal.build); a tesztek csendben maradnak

    # ------------------------------------------------------------ beállítások
    def enabled(self, kind: str) -> bool:
        key = "digest.enabled" if kind == "morning" else "evening.enabled"
        return self.store.get_setting(key, "1") == "1"

    def time(self, kind: str) -> str:
        if kind == "morning":
            return self.store.get_setting("digest.time", "08:00")
        return self.store.get_setting("evening.time", "17:00")

    def last(self, kind: str) -> str:
        return self.store.get_setting(f"brief.{kind}.last", "")

    def status(self) -> dict:
        return {k: {"enabled": self.enabled(k), "time": self.time(k), "last": self.last(k)} for k in KINDS}

    # ------------------------------------------------------------ szakaszok
    def _tasks(self):
        return [t for t in self.store.list_tasks(active_only=True) if not t.get("agent")]

    def _sec(self, key, title, text):
        text = (text or "").strip()
        return {"key": key, "title": title, "text": text} if text else None

    def _digest_block(self, key):
        fn = (self.digest.sections or {}).get(key) if self.digest else None
        if not fn:
            return ""
        try:
            return (fn() or "").strip()
        except Exception as e:
            return f"(nem sikerült: {str(e)[:100]})"

    def _provider(self, fn):
        if not fn:
            return []
        try:
            return list(fn() or [])
        except Exception:
            return []

    def priorities(self, now=None, limit=5) -> list:
        """Kódalapú sorrend (A20): sürgős ügyfél-levél (W3B.11), késedelmes számla, lejárt, mára esedékes, majd a
        legrégebben nyitva álló teendők."""
        now = now or self.clock()
        head = []
        for m in self._provider(self.client_mail):
            if m.get("surgos") and m.get("ugyfel"):
                head.append({"id": f"levél {m['ref']}", "title": f"{m['ugyfel']}: {m['targy']}", "tag": "sürgős ügyfél-levél"})
        for inv in self._provider(self.invoices_due):
            if inv.get("late"):
                head.append({"id": f"számla {inv['id']}", "title": f"{inv.get('partner', '')} – esedékes {inv.get('due', '')}",
                             "tag": "késedelmes számla"})
        head = head[:2]
        today = now.date().isoformat()
        ts = self._tasks()
        over = [t for t in ts if t.get("due") and str(t["due"])[:10] < today]
        due = [t for t in ts if t.get("due") and str(t["due"])[:10] == today]
        rest = [t for t in ts if not t.get("due")]
        out = list(head)
        for lab, grp in (("lejárt", over), ("ma", due), ("", rest)):
            for t in grp:
                out.append({"id": t["id"], "title": t["title"], "tag": lab})
        return out[:limit]

    # ------------------------------------------------------------ reggeli
    def morning(self, now=None) -> dict:
        now = now or self.clock()
        secs = []
        pr = self.priorities(now)
        if pr:
            secs.append(self._sec("priority", "Mai prioritások",
                                  "\n".join(f"{i}. " + (f"#{p['id']}" if isinstance(p["id"], int) else p["id"]) + f" {p['title']}"
                                            + (f" ({p['tag']})" if p["tag"] else "") for i, p in enumerate(pr, 1))))
        cm = self._provider(self.client_mail)
        if cm:
            secs.append(self._sec("clients", "Ügyfél-levelek",
                                  "\n".join(("‼ " if m["surgos"] else "") + (m["ugyfel"] or "ismeretlen feladó") + f" – {m['targy']} "
                                            f"(levél {m['ref']})" for m in cm[:6])))
        secs.append(self._sec("weather", "Időjárás", self._digest_block("weather")))
        secs.append(self._sec("today", "Mai nap", self._digest_block("today")))
        secs.append(self._sec("people", "Emberek", self._digest_block("people")))
        if now.weekday() == 0:
            secs.append(self._sec("week", "Heti terv", self._digest_block("week")))
        if self.inbox_unread:
            try:
                n = int(self.inbox_unread())
            except Exception:
                n = 0
            if n:
                secs.append(self._sec("inbox", "Postaláda", f"{n} olvasatlan értesítés."))
        secs.append(self._sec("mail", "Olvasatlan levelek", self._digest_block("mail")))
        secs.append(self._sec("news", "Top hírek", self._digest_block("news")))
        secs.append(self._sec("status", "Rendszer", self._digest_block("status")))
        return self._pack("morning", f"☀ Jó reggelt! {now:%Y. %m. %d.}, {_WD[now.weekday()]}", [s for s in secs if s], now)

    # ------------------------------------------------------------ esti zárás
    def _done_today(self, now):
        d = now.date().isoformat()
        return [t for t in self.store.list_tasks(status="done") if str(t.get("updated", ""))[:10] == d and not t.get("agent")]

    def _tomorrow(self, now):
        d1 = datetime.combine(now.date(), datetime.min.time()) + timedelta(days=1)
        d2 = d1 + timedelta(days=1)
        rows = [e for e in self.store.list_events(d1, d2) if not (e["kind"] == "reminder" and e["fired"])]
        lines = []
        for e in rows:
            t = e["due"][11:16] if e.get("has_time") else "egész nap"
            lines.append(f"{t} {'⏰ ' if e['kind'] == 'reminder' else ''}{e['title']}")
        d1s = d1.date().isoformat()
        for t in self._tasks():
            if t.get("due") and str(t["due"])[:10] == d1s:
                lines.append(f"határidő: #{t['id']} {t['title']}")
        return lines

    def proposals(self, now=None) -> list:
        """Vállalás-javaslatok (SOHA nem hajtódnak végre magukban): lejárt/ma esedékes nyitott teendők áttolása holnapra,
        és a mai jegyzetekből a „holnap/majd/meg kell” jellegű sorok új teendőnek."""
        now = now or self.clock()
        today = now.date().isoformat()
        tomorrow = (now.date() + timedelta(days=1)).isoformat()
        out, seen = [], set()
        for t in self._tasks():
            if t.get("due") and str(t["due"])[:10] <= today:
                out.append({"kind": "reschedule", "task": t["id"], "title": t["title"], "due": tomorrow,
                            "text": f"#{t['id']} {t['title']} → holnapra tolom"})
                seen.add(t["title"].lower())
        try:
            notes = [n for n in self.store.list_notes(50) if str(n.get("created", ""))[:10] == today]
        except Exception:
            notes = []
        for n in notes:
            for line in str(n.get("text", "")).splitlines():
                line = line.strip(" -•*\t")
                if 6 <= len(line) <= 140 and _PROMISE_RE.search(line) and line.lower() not in seen:
                    seen.add(line.lower())
                    out.append({"kind": "new", "title": line, "due": tomorrow, "text": f"új teendő holnapra: {line}"})
        out = out[:MAX_PROPOSALS]
        for i, p in enumerate(out, 1):
            p["id"] = i
        return out

    def evening(self, now=None) -> dict:
        now = now or self.clock()
        secs = []
        done = self._done_today(now)
        secs.append(self._sec("done", "Ma elkészült", "\n".join(f"✓ #{t['id']} {t['title']}" for t in done[:10])
                              or "Ma nem zártál le teendőt."))
        left = self.priorities(now, 8)
        left = [p for p in left if p["tag"] in ("lejárt", "ma")]
        secs.append(self._sec("open", "Nyitva maradt",
                              "\n".join(f"• #{p['id']} {p['title']} ({p['tag']})" for p in left) or "Nincs lejárt vagy mai nyitott teendő."))
        tm = self._tomorrow(now)
        secs.append(self._sec("tomorrow", "Holnap", "\n".join(tm) if tm else "Holnapra nincs felvéve semmi."))
        props = self.proposals(now)
        self.store.set_setting("brief.proposals", json.dumps({"day": now.date().isoformat(), "items": props}, ensure_ascii=False))
        if props:
            secs.append(self._sec("promises", "Vállalás-javaslatok (jóváhagyás kell)",
                                  "\n".join(f"{p['id']}. {p['text']}" for p in props)))
        return self._pack("evening", f"🌙 Esti zárás – {now:%m. %d.}, {_WD[now.weekday()]}", [s for s in secs if s], now,
                          proposals=props)

    @staticmethod
    def _pack(kind, title, secs, now, **extra):
        text = "\n\n".join([title] + [f"— {s['title']} —\n{s['text']}" for s in secs])
        d = {"kind": kind, "title": title, "ts": now.strftime("%Y-%m-%dT%H:%M:%S"), "sections": secs, "text": text}
        d.update(extra)
        return d

    def build(self, kind: str, now=None) -> dict:
        if kind not in KINDS:
            raise ValueError("a brief fajtája: morning | evening")
        return self.morning(now) if kind == "morning" else self.evening(now)

    # ------------------------------------------------------------ vállalás jóváhagyása
    def pending_proposals(self, now=None) -> list:
        raw = self.store.get_setting("brief.proposals", "")
        try:
            d = json.loads(raw) if raw else {}
        except ValueError:
            return []
        now = now or self.clock()
        if d.get("day") not in (now.date().isoformat(), (now.date() - timedelta(days=1)).isoformat()):
            return []
        return list(d.get("items") or [])

    def approve(self, pid: int, now=None) -> str:
        """Egyetlen javaslat végrehajtása – CSAK a felhasználó kifejezett jóváhagyására hívható (a web végpont adja)."""
        items = self.pending_proposals(now)
        p = next((x for x in items if x.get("id") == pid), None)
        if not p:
            raise KeyError("nincs ilyen javaslat (lehet, hogy már elfogadtad)")
        if p["kind"] == "reschedule":
            t = self.store.get_task(int(p["task"]))
            if not t or t["status"] in ("done", "cancelled", "failed"):
                msg = "A teendő közben lezárult, nincs mit áttolni."
            else:
                self.store.db.execute("UPDATE tasks SET due=?, updated=? WHERE id=?",
                                      (p["due"], self.clock().strftime("%Y-%m-%dT%H:%M:%S"), t["id"]))
                self.store.db.commit()
                msg = f"#{t['id']} {t['title']}: új határidő {p['due']}."
        else:
            tid = self.store.add_task(p["title"], due=p["due"], source="esti-zárás")
            msg = f"Új teendő #{tid}: {p['title']} ({p['due']})."
        rest = [x for x in items if x.get("id") != pid]
        self.store.set_setting("brief.proposals", json.dumps(
            {"day": (now or self.clock()).date().isoformat(), "items": rest}, ensure_ascii=False))
        self.store.audit("brief_approved", {"kind": p["kind"], "id": pid}, "user")
        return msg

    def dismiss(self, pid: int) -> bool:
        items = self.pending_proposals()
        rest = [x for x in items if x.get("id") != pid]
        if len(rest) == len(items):
            return False
        self.store.set_setting("brief.proposals", json.dumps(
            {"day": self.clock().date().isoformat(), "items": rest}, ensure_ascii=False))
        return True

    # ------------------------------------------------------------ ütemezés
    def due(self, kind: str, now=None) -> bool:
        now = now or self.clock()
        if not self.enabled(kind) or self.last(kind) == now.strftime("%Y-%m-%d"):
            return False
        h, m = _hm(self.time(kind))
        start = now.replace(hour=h, minute=m, second=0, microsecond=0)
        return now >= start and now.hour < max(LATE_UNTIL[kind], h + 1)

    def tick(self) -> list:
        """Esedékes briefek kézbesítése. Visszatér: a nem kézbesített (nincs Notifier) szövegek listája. Hibára sem dob."""
        out = []
        if not self.scheduler:
            return out
        for kind in KINDS:
            try:
                now = self.clock()
                if not self.due(kind, now):
                    continue
                self.store.set_setting(f"brief.{kind}.last", now.strftime("%Y-%m-%d"))
                b = self.build(kind, now)
                self.store.audit("brief_sent", {"kind": kind}, "scheduler")
                if self.deliver:
                    self.deliver(kind, b["title"], b["text"])
                else:
                    out.append(b["text"])
            except Exception:
                continue
        return out
