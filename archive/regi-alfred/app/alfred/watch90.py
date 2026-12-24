"""E3 (#68): négy állandó figyelő – Quicksilver (levél), Falcon (árfolyam), Wong (naptár-szinkron), Ant-Man (beérkező számlák).

Szabályok (D14):
- Csak olvasnak. Írni egyedül Ant-Man ír: a számlasorba tesz, ahol minden számla jóváhagyásra vár (ugyanaz, mint eddig a 10 perces
  háttérszkennelés). Küldés, törlés soha.
- Ütem: 30 perc; akkun 60 perc; játék / alacsony akku alatt a háttér egyáltalán nem fut (a hívó, web._w13_tick dönti el).
- Csendes órákban a levélfigyelő szünetel.
- Külső forráshoz (IMAP, MNB, külső naptár) forrásonként egyszeri jóváhagyás kell: amíg nincs, az állapot KORLÁTOZVA.
- Ha döntés kell, kártya a Rád vár sorba (watch_cards). A kártya szövegében csak feladó/tárgy/szám van – a felület textContent-tel írja ki.
"""
import json
from datetime import datetime, timedelta

SCHEMA = """
CREATE TABLE IF NOT EXISTS watch_state(agent TEXT PRIMARY KEY, last_run TEXT NOT NULL DEFAULT '', last_ok INTEGER,
  last_text TEXT NOT NULL DEFAULT '', next_run TEXT NOT NULL DEFAULT '', seen TEXT NOT NULL DEFAULT '[]');
CREATE TABLE IF NOT EXISTS watch_cards(id INTEGER PRIMARY KEY, agent TEXT NOT NULL, key TEXT NOT NULL UNIQUE, ts TEXT NOT NULL,
  kind TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL DEFAULT '', view TEXT NOT NULL DEFAULT '', done INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS watch_cards_open ON watch_cards(done, id);
"""

INTERVAL, INTERVAL_BATTERY = 30, 60
SEEN_MAX = 300

# id: (név, szerep, külső forrás neve vagy "", hová ír)
WATCHERS = {
    "quicksilver": ("Quicksilver", "Levélfigyelő", "a postafiókod (IMAP)", "Levelezés, Rád vár"),
    "falcon": ("Falcon", "Árfolyamfigyelő", "az MNB árfolyam-szolgáltatása", "Árfolyam csempe, Rád vár"),
    "wong": ("Wong", "Naptár-szinkron", "a külső naptáraid (iCal, CalDAV, Google)", "Naptár, Rád vár"),
    "antman": ("Ant-Man", "Beérkező-figyelő", "", "Számlasor, Rád vár"),
}
FX_DEFAULT = ("EUR", "USD", "CHF")


def _iso(d):
    return d.isoformat(timespec="seconds")


class WatchError(Exception):
    pass


class Watch:
    def __init__(self, store, tb, settings, clock=datetime.now, power_ref=lambda: None):
        self.store, self.tb, self.settings, self.clock, self.power_ref = store, tb, settings, clock, power_ref
        self.running = set()
        store.db.executescript(SCHEMA)
        store.db.commit()

    @property
    def db(self):
        return self.store.db

    # ------------------------------------------------------------ beállítás
    def _s(self, key):
        try:
            return self.settings.get(key)
        except Exception:
            return ""

    def enabled(self, aid) -> bool:
        return self._s(f"watch.{aid}.enabled") != "0"

    def consented(self, aid) -> bool:
        return not WATCHERS[aid][2] or self._s(f"watch.{aid}.consent") == "1"

    def set_enabled(self, aid, on: bool):
        self._check(aid)
        self.settings.set(f"watch.{aid}.enabled", "1" if on else "0")
        if on:
            self._set_state(aid, next_run=_iso(self.clock()))
        return self.status(aid)

    def consent(self, aid, on: bool = True):
        """A felhasználó egyszeri jóváhagyása a külső forráshoz (csak a felületről hívható)."""
        self._check(aid)
        if not WATCHERS[aid][2]:
            raise WatchError("ennek a figyelőnek nincs külső forrása")
        self.settings.set(f"watch.{aid}.consent", "1" if on else "0")
        self._audit("watch.consent", {"agent": aid, "on": bool(on)})
        if on:
            self._set_state(aid, next_run=_iso(self.clock()))
        return self.status(aid)

    @staticmethod
    def _check(aid):
        if aid not in WATCHERS:
            raise WatchError("nincs ilyen figyelő: " + str(aid))

    def interval(self) -> int:
        pm = self.power_ref()
        try:
            if pm is not None and pm.policy()["state"] in ("battery", "low_battery"):
                return INTERVAL_BATTERY
        except Exception:
            pass
        return INTERVAL

    def quiet_now(self) -> bool:
        if self._s("notify.quiet.enabled") != "1":
            return False
        from .postbox import _hm
        now = self.clock()
        cur = now.hour * 60 + now.minute
        a, b = _hm(self._s("notify.quiet.from") or "22:00"), _hm(self._s("notify.quiet.to") or "07:00")
        return (a <= cur < b) if a <= b else (cur >= a or cur < b)

    # ------------------------------------------------------------ forrás kész-e
    def source(self, aid) -> str:
        """'' = van mit figyelni; különben a valós ok (KORLÁTOZVA)."""
        tb = self.tb
        if aid == "quicksilver":
            m = getattr(tb, "mail", None)
            if m is None or not _safe(m.configured, False):
                return "nincs beállított postafiók (Gépház → Integrációk)"
        elif aid == "falcon":
            if getattr(tb, "fx", None) is None:
                return "az árfolyam-modul nincs bekötve"
            if self._s("world.offline") == "1":
                return "offline mód (Gépház → world.offline)"
        elif aid == "wong":
            if getattr(tb, "planner", None) is None:
                return "a Tervező nincs bekötve"
        elif aid == "antman":
            if getattr(tb, "invoices", None) is None:
                return "a számlasor nincs bekötve"
            if not (self._s("invoice.watch_dir") or self._s("invoice.mail_folder")):
                return "nincs figyelt számlamappa (Gépház → invoice.watch_dir)"
        return ""

    # ------------------------------------------------------------ állapot
    def _state(self, aid) -> dict:
        r = self.db.execute("SELECT * FROM watch_state WHERE agent=?", (aid,)).fetchone()
        return dict(r) if r else {"agent": aid, "last_run": "", "last_ok": None, "last_text": "", "next_run": "", "seen": "[]"}

    def _set_state(self, aid, **kw):
        cur = self._state(aid)
        cur.update(kw)
        with self.db.lock:
            self.db.execute("INSERT OR REPLACE INTO watch_state(agent,last_run,last_ok,last_text,next_run,seen) VALUES(?,?,?,?,?,?)",
                            (aid, cur["last_run"], cur["last_ok"], cur["last_text"][:600], cur["next_run"], cur["seen"]))
            self.db.commit()

    def status(self, aid=None):
        if aid is None:
            return [self.status(a) for a in WATCHERS]
        self._check(aid)
        name, role, ext, writes = WATCHERS[aid]
        st = self._state(aid)
        why = self.source(aid)
        if not self.enabled(aid):
            state, reason = "paused", "kikapcsolva"
        elif not self.consented(aid):
            state, reason = "limited", f"jóváhagyásra vár: {ext}"
        elif why:
            state, reason = "limited", why
        elif aid == "quicksilver" and self.quiet_now():
            state, reason = "paused", "csendes órák – a levélfigyelés szünetel"
        elif st["last_ok"] == 0:
            state, reason = "error", st["last_text"] or "hiba"
        else:
            state, reason = "ok", ""
        n = self.db.execute("SELECT COUNT(*) FROM watch_cards WHERE agent=? AND done=0", (aid,)).fetchone()[0]
        return {"id": aid, "name": name, "role": role, "source": ext, "writes": writes, "state": state, "reason": reason,
                "enabled": self.enabled(aid), "consent": self.consented(aid), "needs_consent": bool(ext),
                "last": st["last_run"] or None, "ok": st["last_ok"], "text": st["last_text"], "next": st["next_run"] or None,
                "interval": self.interval(), "open_cards": n, "running": aid in self.running}

    def runnable(self, aid) -> str:
        """'' = futhat; különben az ok."""
        s = self.status(aid)
        return "" if s["state"] in ("ok", "error") else s["reason"]

    # ------------------------------------------------------------ futtatás
    def due(self) -> list:
        """Esedékes figyelők futtatása (a web háttérszála hívja percenként)."""
        now = _iso(self.clock())
        out = []
        for aid in WATCHERS:
            st = self._state(aid)
            if st["next_run"] and st["next_run"] > now:
                continue
            if self.runnable(aid):
                continue
            out.append(self.run(aid))
        return out

    def run(self, aid, manual=False) -> dict:
        self._check(aid)
        why = self.runnable(aid)
        if why:
            raise WatchError(f"{WATCHERS[aid][0]} most nem fut: {why}")
        if aid in self.running:
            raise WatchError(f"{WATCHERS[aid][0]} már fut")
        self.running.add(aid)
        st = self._state(aid)
        seen = list(json.loads(st["seen"] or "[]"))
        try:
            text, cards, seen = getattr(self, "_" + aid)(seen)
            ok = True
        except Exception as e:
            text, cards, ok = f"hiba: {str(e)[:200]}", [], False
        finally:
            self.running.discard(aid)
        now = self.clock()
        added = sum(self._card(aid, **c) for c in cards)
        self._set_state(aid, last_run=_iso(now), last_ok=int(ok), last_text=text,
                        next_run=_iso(now + timedelta(minutes=self.interval())), seen=json.dumps(seen[-SEEN_MAX:]))
        self._audit("watch.run", {"agent": aid, "ok": ok, "cards": added, "manual": manual})
        return {"agent": aid, "ok": ok, "text": text, "cards": added}

    # ------------------------------------------------------------ a négy figyelő
    def _quicksilver(self, seen):
        from .triage import classify, vip_list
        m = self.tb.mail
        keep = list(getattr(m, "index", []) or [])           # Pepper „2. levél” mutatója ne ugorjon el a háttérfutástól
        try:
            rows = m.list(30, "", True)
        finally:
            m.index = keep
        vips = vip_list(self._s("mail.vip"))
        new, cards, cnt = [], [], {"urgent": 0, "important": 0, "info": 0, "skip": 0}
        for r in rows:
            cat, why = classify(r, vips)
            cnt[cat] += 1
            if r["uid"] in seen:
                continue
            new.append(r["uid"])
            if cat in ("urgent", "important"):
                cards.append({"key": "mail:" + r["uid"], "kind": "LEVÉL · " + ("sürgős" if cat == "urgent" else "fontos"),
                              "title": r["subject"][:120], "body": f"{r['from'][:80]} · {why}"[:200], "view": "mail"})
        text = (f"{len(rows)} olvasatlan: sürgős {cnt['urgent']}, fontos {cnt['important']}, tájékoztató {cnt['info']}, "
                f"mellőzhető {cnt['skip']}; új: {len(new)}")
        return text, cards, seen + new

    def _falcon(self, seen):
        fx = self.tb.fx
        cur = [c.strip().upper() for c in (self._s("watch.falcon.currencies") or ",".join(FX_DEFAULT)).split(",") if c.strip()][:6]
        try:
            pct = float(self._s("watch.falcon.pct") or "1")
        except ValueError:
            pct = 1.0
        fx.refresh()
        fx.ensure_range(tuple(cur), 30)
        parts, cards = [], []
        for c in cur:
            s = fx.series(c, 10)
            if not s:
                parts.append(f"{c}: nincs adat")
                continue
            day, b = s[-1]
            a = s[-2][1] if len(s) > 1 else b
            d1 = float((b - a) / a * 100) if a else 0.0
            parts.append(f"{c} {float(b):.2f} ({d1:+.2f}%)")
            if abs(d1) >= pct:
                cards.append({"key": f"fx:{c}:{day}", "kind": "ÁRFOLYAM · helyben", "view": "home",
                              "title": f"{c} {'+' if d1 > 0 else ''}{d1:.2f}% egy nap alatt",
                              "body": f"{day}: {float(b):.2f} Ft (előző: {float(a):.2f} Ft) – küszöb: {pct:g}%"})
        return "MNB: " + ", ".join(parts), cards, seen

    def _wong(self, seen):
        from .gcal import conflicts
        pl = self.tb.planner
        items = pl.items(self.clock().date(), 7)
        cf = conflicts(items)
        ext = sum(1 for i in items if i.get("ext"))
        cards = []
        for day, x, y in cf[:20]:
            key = f"cf:{day}:{x['start']}:{x['title'][:40]}|{y['start']}:{y['title'][:40]}"
            cards.append({"key": key, "kind": "NAPTÁR · ütközés", "view": "planner",
                          "title": f"{day}: {x['title'][:50]} ↔ {y['title'][:50]}",
                          "body": f"{x['start']}–{x['end']} és {y['start']}–{y['end']}"})
        return f"7 nap: {len(items)} elem (külső: {ext}), ütközés: {len(cf)}", cards, seen

    def _antman(self, seen):
        dk = self.tb.invoices
        a, b = dk.scan_folder(), dk.scan_mail()
        n = a["new"] + b["new"]
        errs = a["errors"] + b["errors"]
        waiting = 0
        try:
            waiting = self.db.execute("SELECT COUNT(*) FROM inv_queue WHERE status='vár'").fetchone()[0]
        except Exception:
            pass
        if errs and not n:
            raise WatchError(errs[0])
        # A számlák egyenként már a Rád vár sorban vannak (Számlasor) – külön kártya nem kell, csak a darabszám.
        return f"új számla: {n}, ellenőrzésre vár: {waiting}" + (f" ({len(errs)} hiba)" if errs else ""), [], seen

    # ------------------------------------------------------------ Rád vár kártyák
    def _card(self, agent, key, kind, title, body="", view="") -> int:
        with self.db.lock:
            cur = self.db.execute("INSERT OR IGNORE INTO watch_cards(agent,key,ts,kind,title,body,view) VALUES(?,?,?,?,?,?,?)",
                                  (agent, key[:200], _iso(self.clock()), kind, title[:160], body[:300], view))
            self.db.commit()
        return cur.rowcount or 0

    def cards(self, open_only=True, n=30) -> list:
        q = "SELECT * FROM watch_cards" + (" WHERE done=0" if open_only else "") + " ORDER BY id DESC LIMIT ?"
        out = []
        for r in self.db.execute(q, (int(n),)).fetchall():
            d = dict(r)
            d["agent_name"] = WATCHERS.get(d["agent"], (d["agent"],))[0]
            out.append(d)
        return out

    def done(self, cid) -> bool:
        with self.db.lock:
            cur = self.db.execute("UPDATE watch_cards SET done=1 WHERE id=? AND done=0", (int(cid),))
            self.db.commit()
        return bool(cur.rowcount)

    def _audit(self, kind, detail):
        try:
            self.store.audit(kind, detail, actor="watch")
        except Exception:
            pass

    # ------------------------------------------------------------ szöveg az eszközöknek
    def text(self, aid) -> str:
        s = self.status(aid)
        lab = {"ok": "KÉSZ", "error": "HIBA", "limited": "KORLÁTOZVA", "paused": "SZÜNETEL"}[s["state"]]
        lines = [f"{s['name']} ({s['role']}) – {lab}" + (f": {s['reason']}" if s["reason"] else "")]
        lines.append(f"Ütem: {s['interval']} perc · utolsó futás: {s['last'] or 'még nem futott'} · következő: {s['next'] or '–'}")
        if s["text"]:
            lines.append("Legutóbb: " + s["text"])
        if s["open_cards"]:
            lines.append(f"Rád vár: {s['open_cards']} kártya.")
        if s["needs_consent"] and not s["consent"]:
            lines.append("A külső forrást a Gépház → Figyelők kártyán hagyhatod jóvá (egyszer).")
        return "\n".join(lines)


def _safe(fn, default):
    try:
        return fn()
    except Exception:
        return default


WATCH_TOOLS = {"quicksilver": "watch.mail", "falcon": "watch.fx", "wong": "watch.calendar", "antman": "watch.inbox"}


def add_tools(tb, watch: Watch):
    from .tools import Tool, ToolError

    def make(aid):
        def fn(now=None):
            if str(now or "") in ("1", "igen", "true"):
                if aid == "antman":                          # a szkennelés a számlasorba ír – azt az invoice.scan viszi, jóváhagyással
                    raise ToolError("az azonnali szkennelés: „nézd át a számlamappát” (invoice.scan)")
                try:
                    watch.run(aid, manual=True)
                except WatchError as e:
                    return {"text": f"Most nem futtattam – {e}.\n" + watch.text(aid)}
            return {"text": watch.text(aid)}
        return fn

    desc = {"quicksilver": "Quicksilver levélfigyelő: állapot és legutóbbi eredmény (now?=1: futtasd most) – csak feladó és tárgy",
            "falcon": "Falcon árfolyamfigyelő (MNB): állapot, legutóbbi árfolyamok, küszöb (now?=1: futtasd most)",
            "wong": "Wong naptár-szinkron: külső naptárak beolvasása, ütközések (now?=1: futtasd most)",
            "antman": "Ant-Man beérkező-figyelő: figyelt számlamappa és számla-levélmappa (now?=1: futtasd most)"}
    for aid, name in WATCH_TOOLS.items():
        tb.add(Tool(name, desc[aid], "read", {"now": (str, False)}, make(aid),
                    untrusted_output=aid in ("quicksilver", "wong"), sensitive=aid in ("quicksilver", "wong", "antman")))

    def t_status():
        rows = watch.status()
        lab = {"ok": "KÉSZ", "error": "HIBA", "limited": "KORLÁTOZVA", "paused": "SZÜNETEL"}
        out = ["Figyelők:"]
        for s in rows:
            out.append(f"• {s['name']} ({s['role']}): {lab[s['state']]}" + (f" – {s['reason']}" if s["reason"] else "")
                       + f" · utolsó: {s['last'] or 'még nem futott'}")
        n = len(watch.cards())
        if n:
            out.append(f"Rád vár: {n} figyelő-kártya.")
        return {"text": "\n".join(out)}

    tb.add(Tool("watch.status", "a négy figyelő (Quicksilver, Falcon, Wong, Ant-Man) állapota egy listában", "read", {}, t_status))
    tb.watch = watch
