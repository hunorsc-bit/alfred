"""Irányítópult-adatok a böngészős felülethez (2.3): csak olvasó nézet.

Az adatok külön, csak olvasható SQLite-kapcsolaton át jönnek, így egy hosszú generálás közben sem
akadnak el (és nem versenyeznek az Alfred saját kapcsolatával). Minden módosítás továbbra is az
Alfred parancsain és a jóváhagyási kapun át megy – ez a modul nem ír semmit.
"""

import json
import os
import re
import sqlite3
import time
from datetime import datetime, timedelta
from pathlib import Path

from .commands import entries as catalog_entries
from .store import GENESIS

HU_DAYS = ["hétfő", "kedd", "szerda", "csütörtök", "péntek", "szombat", "vasárnap"]
HU_DOW = ["H", "K", "Sze", "Cs", "P", "Szo", "V"]
HU_MONTHS = ["január", "február", "március", "április", "május", "június", "július",
             "augusztus", "szeptember", "október", "november", "december"]
REPORT_RE = re.compile(r"^[0-9]{8}-[0-9]{4}-[a-z0-9-]{0,40}\.md$")
MAX_REPORT_BYTES = 200_000

AGENT_LABELS = {"alfred": "Alfréd", "chronos": "Chronos", "jegyzet": "Jegyzet", "oracle": "Oracle", "rose": "Rose",
                "szerkeszto": "Szerkesztő", "sherlock": "Sherlock", "pepper": "Pepper", "banner": "Banner",
                "hawkeye": "Hawkeye", "rocket": "Rocket", "shuri": "Shuri", "jarvis": "Jarvis",
                "steve": "Steve", "atlas": "Atlas", "spectre": "Spectre",
                "docops": "DocOps", "sentinel": "Sentinel", "scout": "Scout", "forge": "Forge", "ultron": "Ultron", "jerome": "Jerome",
                "hercules": "Hercules", "storm": "Storm", "fury": "Fury", "thor": "Thor",
                "quicksilver": "Quicksilver", "falcon": "Falcon", "wong": "Wong", "antman": "Ant-Man"}
# Mit írjon a beviteli mezőbe, ha az ügynökre kattintanak (a router ezekre a nyitószavakra figyel).
AGENT_PREFIX = {"alfred": "", "chronos": "", "jegyzet": "jegyezd meg: ", "oracle": "Oracle, ", "rose": "Rose, nézz utána: ",
                "szerkeszto": "humanizáld: ", "sherlock": "keress a hírek között: ", "pepper": "mutasd a leveleimet", "banner": "rendszerállapot",
                "hawkeye": "rendelések", "rocket": "mennyit költöttünk idén?", "shuri": "angol kvíz", "jarvis": "nyisd meg az Excelt",
                "steve": "írj Python-szkriptet, ami ", "atlas": "heti trend-összefoglaló", "spectre": "nézd át az ÁSZF-et: ",
                "docops": "tudástár", "sentinel": "biztonsági szabály: ", "scout": "olvasd el az oldalt: https://", "forge": "ütemezett feladatok", "ultron": "ultron állapot", "jerome": "játssz valami nyugodtat",
                "hercules": "szokásaim", "storm": "milyen idő van", "fury": "kit kéne felhívni?", "thor": "ötlet: ",
                "quicksilver": "levélfigyelő állapota", "falcon": "árfolyamfigyelő állapota", "wong": "naptár-szinkron állapota", "antman": "beérkező-figyelő állapota"}
AGENT_HINT = {"alfred": "pl. napi lista, vagy bármi, amit kérdeznél", "chronos": "pl. holnap 9-kor emlékeztess, hogy hívjam Pétert", "jegyzet": "pl. a wifi jelszó a hűtőn van",
              "oracle": "pl. fejleszd le ezt a szkriptet…", "rose": "pl. a Duna hossza",
              "szerkeszto": "illeszd be a szöveget", "sherlock": "pl. benzinár", "pepper": "pl. olvasatlan levelek · töltsd le ezt a dokumentumot: https://…", "banner": "",
              "hawkeye": "pl. kérj ajánlatot 200 db lemez a Fém Kft., Acme GmbH cégektől",
              "rocket": "pl. ABC-elemzés idén", "shuri": "pl. hogyan kérjek angolul határidő-módosítást?", "jarvis": "pl. keresd meg az árlista fájlt",
              "docops": "pl. mit ír a Szabványok a betonfedésről?", "sentinel": "pl. biztonsági szabály: mail.send",
              "scout": "pl. figyeld ezt az oldalt: https://…", "forge": "pl. ütemezd naponta 7:30-ra: hírek – news.top",
              "ultron": "pl. van új frissítés?", "jerome": "pl. játssz valami nyugodtat",
              "hercules": "pl. megvolt: séta · napló: jó nap volt · hangulat: 4",
              "storm": "pl. milyen idő lesz holnap · mit vegyek fel",
              "fury": "pl. Kati születésnapja május 3 · beszéltem Katival",
              "thor": "pl. ötlet: helyi sajtbolt webshoppal #üzlet · ötleteim",
              "quicksilver": "pl. levélfigyelő állapota", "falcon": "pl. hogyan alakult az euró?", "wong": "pl. naptár-szinkron állapota",
              "antman": "pl. beérkező-figyelő állapota"}


STATE_RUN, STATE_WAIT, STATE_WATCH = "running", "waiting", "watching"
KIND_AGENT = {"emergency_stop": "banner", "banner_critical": "banner", "banner_level": "banner",
              "emergency_handled": "banner", "reminder_fired": "chronos", "offline_fallback": "oracle",
              "approval_requested": "alfred", "approval_granted": "alfred", "approval_denied": "alfred",
              "personal_blocked": "alfred", "agent_created": "alfred", "agent_deleted": "alfred",
              "news_refresh": "sherlock", "news_follow": "sherlock"}
KIND_TEXT = {"emergency_stop": "vészleállítás", "banner_critical": "kritikus rendszerállapot",
             "banner_level": "szintváltás", "emergency_handled": "vészleállított kérés",
             "reminder_fired": "emlékeztető elsült", "offline_fallback": "offline tartalék válasz",
             "approval_requested": "jóváhagyást kért", "approval_granted": "jóváhagyva",
             "approval_denied": "elutasítva", "personal_blocked": "külső hívás blokkolva (személyes adat)",
             "agent_created": "ügynök létrehozva", "agent_deleted": "ügynök törölve",
             "news_refresh": "hírek frissítve", "news_follow": "hírkövetés be/ki"}


def hu_date(d) -> str:
    return f"{d.year}. {HU_MONTHS[d.month - 1]} {d.day}., {HU_DAYS[d.weekday()]}"


def greeting(now: datetime) -> str:
    h = now.hour
    return "Jó reggelt" if h < 10 else "Jó napot" if h < 18 else "Jó estét"


def _dt(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(str(s).strip()[:19])
    except ValueError:
        return None


class _Db:
    """Csak olvasható kapcsolat (memóriás tesztadatbázisnál a tároló saját kapcsolata)."""

    def __init__(self, store):
        self.store, self.con = store, None
        if store.path != ":memory:":
            uri = Path(store.path).resolve().as_uri() + "?mode=ro"
            self.con = sqlite3.connect(uri, uri=True, timeout=1.5)
            self.con.row_factory = sqlite3.Row

    def rows(self, sql, args=(), raw=False):
        cur = (self.con or self.store.db).execute(sql, args)
        out = [dict(r) for r in cur]
        box = getattr(self.store, "box", None)
        if not raw and box is not None and out and "detail" in out[0] and "FROM audit" in sql:      # W1.12: titkosított napló
            for r in out:
                try:
                    r["detail"] = box.decrypt(r["detail"], "audit.detail")
                except Exception:
                    r["detail"] = "{}"
        return out

    def close(self):
        if self.con:
            self.con.close()


class Dashboard:
    def __init__(self, alfred, slow_ttl: float = 45.0):
        self.a = alfred
        self.slow_ttl = slow_ttl
        self._slow = {}
        self._last = None
        self.live = {}                                   # busz-események: Rose-kutatás, hálózatváltás, utolsó leállítás
        if getattr(alfred, "bus", None):
            alfred.bus.subscribe(self._on_event)

    def _on_event(self, ev):
        t, d, ts = ev["topic"], ev.get("data") or {}, ev.get("ts", "")
        if t == "rose.start":
            self.live["rose"] = {"query": str(d.get("query", ""))[:120], "phase": "indul", "since": ts}
        elif t == "rose.phase" and "rose" in self.live:
            self.live["rose"]["phase"] = d.get("phase", "") + (f" ({d['sources']} forrás)" if d.get("sources") else "")
        elif t == "rose.done":
            self.live.pop("rose", None)
        elif t == "oracle.network":
            self.live["net"] = {"online": d.get("online"), "ts": ts}
        elif t == "banner.emergency_stop":
            self.live["stop"] = {"reason": str(d.get("reason", ""))[:120], "ts": ts}

    # ---------------------------------------------------------------- lassú (hálózati) állapotok gyorsítótára
    def _cached(self, key, fn):
        hit = self._slow.get(key)
        if hit and time.monotonic() - hit[0] < self.slow_ttl:
            return hit[1]
        try:
            val = fn()
        except Exception:
            val = None
        self._slow[key] = (time.monotonic(), val)
        return val

    @property
    def reports_dir(self):
        return getattr(getattr(self.a.toolbox, "rose", None), "reports_dir", None)

    # ---------------------------------------------------------------- áttekintés
    def overview(self, state: dict = None) -> dict:
        try:
            data = self._build(state or {})
            self._last = data
            return data
        except sqlite3.OperationalError:               # pl. épp ír az Alfred: az utolsó jó állapot
            if self._last:
                return dict(self._last, stale=True)
            raise

    def _build(self, state: dict) -> dict:
        a = self.a
        now = a.clock()
        today = now.date()
        db = _Db(a.store)
        try:
            lo, hi = (today - timedelta(days=7)).isoformat(), (today + timedelta(days=61)).isoformat()
            events = db.rows("SELECT id,kind,title,due,has_time,fired FROM events "
                             "WHERE due>=? AND due<? ORDER BY due,id", (lo, hi))
            events += db.rows("SELECT id,kind,title,due,has_time,fired FROM events "
                              "WHERE kind='reminder' AND fired=0 AND due<? ORDER BY due,id", (lo,))
            tasks = db.rows("SELECT id,title,status,agent,due,source,updated FROM tasks "
                            "WHERE status NOT IN ('failed','cancelled') ORDER BY id")
            notes = db.rows("SELECT id,text,created FROM notes ORDER BY id DESC LIMIT 40")
            n_notes = db.rows("SELECT COUNT(*) AS c FROM notes")[0]["c"]
            audit_all = db.rows("SELECT id,ts,actor,kind,detail FROM audit ORDER BY id DESC LIMIT 400")
            dev = db.rows("SELECT id,agent,text,status,created FROM dev_requests ORDER BY id DESC LIMIT 300")
        finally:
            db.close()

        items = []

        def add(type_, row, d, bucket, has_time, **extra):
            items.append({"id": row["id"], "type": type_, "title": row["title"],
                          "due": d.isoformat(timespec="minutes") if d else None,
                          "time": d.strftime("%H:%M") if d and has_time else None,
                          "bucket": bucket, **extra})

        today_done = 0
        for r in events:
            d = _dt(r["due"])
            if not d:
                continue
            day = d.date()
            if r["kind"] == "reminder" and r["fired"]:
                if day >= today - timedelta(days=7):
                    add("reminder", r, d, "done", bool(r["has_time"]))
                    today_done += day == today
            elif r["kind"] == "reminder" and day < today:
                add("reminder", r, d, "overdue", bool(r["has_time"]))
            elif day == today:
                add(r["kind"], r, d, "today", bool(r["has_time"]))
            elif day > today:
                add(r["kind"], r, d, "upcoming", bool(r["has_time"]))
        for r in tasks:
            d = _dt(r["due"])
            has_t = bool(r["due"]) and len(str(r["due"]).strip()) > 10
            extra = {"agent": r["agent"], "source": r["source"], "status": r["status"]}
            if r["status"] == "done":
                u = _dt(r["updated"])
                if u and u.date() >= today - timedelta(days=7):
                    add("task", r, d, "done", has_t, **extra)
                    today_done += u.date() == today
                continue
            if not d:
                add("task", r, None, "open", False, **extra)
            elif d.date() < today:
                add("task", r, d, "overdue", has_t, **extra)
            elif d.date() == today:
                add("task", r, d, "today", has_t, **extra)
            else:
                add("task", r, d, "upcoming", has_t, **extra)

        def n(b):
            return sum(1 for i in items if i["bucket"] == b)

        counts = {"overdue": n("overdue"), "today": n("today"), "today_done": today_done,
                  "upcoming": n("upcoming") + n("open"), "done": n("done"), "notes": n_notes}
        monday = today - timedelta(days=today.weekday())
        week = []
        for k in range(7):
            day = monday + timedelta(days=k)
            cnt = sum(1 for i in items if i["bucket"] != "done" and i["due"] and i["due"][:10] == day.isoformat())
            week.append({"date": day.isoformat(), "dow": HU_DOW[k], "day": day.day,
                         "today": day == today, "n": cnt})
        order = {"overdue": 0, "today": 1, "upcoming": 2, "open": 3, "done": 4}
        items.sort(key=lambda i: (order[i["bucket"]], i["due"] or "9999", i["id"]))

        reports = self.reports()
        counts["reports"] = len(reports)
        return {
            "now": now.isoformat(timespec="seconds"),
            "date_label": hu_date(today),
            "greeting": greeting(now),
            "name": (os.environ.get("ALFRED_NAME") or "").strip()[:30],
            "counts": counts, "week": week, "items": items,
            "notes": [{"id": r["id"], "text": r["text"], "created": r["created"]} for r in notes],
            "reports": reports[:30],
            "agents": self.agents(state, counts, items, audit_all, dev, now),
            "activity": [{"id": r["id"], "ts": r["ts"], "actor": r["actor"], "kind": r["kind"]} for r in audit_all[:12]],
            "dev": dev,
            "news": self.news(),
            "pending": bool(a.pending),
            "state": state,
        }

    # ---------------------------------------------------------------- HUD: az Alfréd saját élő számai (2.6)
    def hud(self, state: dict = None) -> dict:
        """A HUD-nézet Alfréd-oldali mérőszámai. Csak olvas; a láncellenőrzés 2 percig gyorsítótárban."""
        a = self.a
        now = a.clock()
        db = _Db(a.store)
        try:
            since1 = (now - timedelta(hours=1)).isoformat(timespec="seconds")
            since24 = (now - timedelta(hours=24)).isoformat(timespec="seconds")
            tot = db.rows("SELECT COUNT(*) AS c FROM audit")[0]["c"]
            c1 = db.rows("SELECT COUNT(*) AS c FROM audit WHERE ts>=?", (since1,))[0]["c"]
            t1 = db.rows("SELECT COUNT(*) AS c FROM audit WHERE kind='tool' AND ts>=?", (since1,))[0]["c"]
            t24 = db.rows("SELECT COUNT(*) AS c FROM audit WHERE kind='tool' AND ts>=?", (since24,))[0]["c"]
            ap = db.rows("SELECT COUNT(*) AS c FROM audit WHERE kind='approval_granted' AND ts>=?", (since24,))[0]["c"]
            den = db.rows("SELECT COUNT(*) AS c FROM audit WHERE kind='approval_denied' AND ts>=?", (since24,))[0]["c"]
            by_agent = {}
            for r in db.rows("SELECT detail FROM audit WHERE kind='tool' AND ts>=? ORDER BY id DESC LIMIT 400", (since24,)):
                try:
                    tn = json.loads(r["detail"] or "{}").get("tool", "")
                except (ValueError, TypeError):
                    continue
                k = tn.split(".")[0] or "?"
                by_agent[k] = by_agent.get(k, 0) + 1
        finally:
            db.close()

        def chain():
            d2 = _Db(a.store)
            try:
                prev = GENESIS
                import hashlib
                for r in d2.rows("SELECT id,ts,actor,kind,detail,prev,hash FROM audit ORDER BY id", raw=True):      # W1.12: a tárolt értéken
                    h = hashlib.sha256("|".join([prev, r["ts"], r["actor"], r["kind"], r["detail"]]).encode()).hexdigest()
                    if r["prev"] != prev or r["hash"] != h:
                        return {"ok": False, "bad": r["id"]}
                    prev = r["hash"]
                return {"ok": True, "bad": None}
            finally:
                d2.close()
        ch = self._cached("chain", chain) or {"ok": None, "bad": None}

        db_kb = None
        try:
            if a.store.path != ":memory:":
                db_kb = round(os.path.getsize(a.store.path) / 1024)
        except OSError:
            pass
        backups, last_backup = 0, None
        bd = getattr(a, "backup_dir", None)
        if bd and os.path.isdir(bd):
            try:
                files = sorted(f for f in os.listdir(bd) if f.startswith("alfred-") and f.endswith(".db"))
                backups = len(files)
                if files:
                    last_backup = datetime.fromtimestamp(os.path.getmtime(os.path.join(bd, files[-1]))).isoformat(timespec="minutes")
            except OSError:
                pass
        tb = a.toolbox
        try:
            from . import metrics as _m
            pf = _m.summary(a.store, a.clock, 1)
            perf = {"n": pf["count"], "rule_ms": pf["rules"]["median"], "model_ms": pf["model"]["median"],
                    "tps": pf["model"]["tps"], "errors": pf["errors"]}
        except Exception:
            perf = None
        return {"perf": perf, "audit_total": tot, "audit_1h": c1, "tools_1h": t1, "tools_24h": t24,
                "approved_24h": ap, "denied_24h": den, "by_agent": by_agent,
                "chain_ok": ch["ok"], "chain_bad": ch["bad"], "db_kb": db_kb,
                "backups": backups, "last_backup": last_backup,
                "tools_total": len(tb.tools), "agents_total": len(a.registry.agents) + 1,
                "pending": bool(a.pending), "busy": bool(a.busy)}

    # ---------------------------------------------------------------- Sherlock: hírek (memóriából, hálózat nélkül)
    def news(self):
        n = getattr(self.a.toolbox, "news", None)
        if not n:
            return None
        try:
            return n.view(50)
        except Exception:
            return None

    # ---------------------------------------------------------------- Rose jelentések
    def reports(self) -> list:
        d = self.reports_dir
        if not d or not os.path.isdir(d):
            return []
        out = []
        for fn in sorted(os.listdir(d), reverse=True):
            if not REPORT_RE.match(fn):
                continue
            path = os.path.join(d, fn)
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    head = f.read(1200)
                size = os.path.getsize(path)
            except OSError:
                continue
            lines = [l.strip() for l in head.splitlines() if l.strip()]
            title = re.sub(r"^#+\s*", "", lines[0])[:90] if lines else fn
            body = " ".join(l for l in lines[1:] if not l.startswith("#"))
            out.append({"name": fn, "title": title, "snippet": body[:170], "size": size,
                        "date": f"{fn[0:4]}-{fn[4:6]}-{fn[6:8]} {fn[9:11]}:{fn[11:13]}"})
        return out

    def report_text(self, name: str):
        d = self.reports_dir
        if not d or not REPORT_RE.match(name or ""):
            return None
        path = os.path.realpath(os.path.join(d, name))
        if os.path.dirname(path) != os.path.realpath(d) or not os.path.isfile(path):
            return None
        with open(path, "rb") as f:
            return f.read(MAX_REPORT_BYTES).decode("utf-8", errors="replace")

    # ---------------------------------------------------------------- ügynökök
    def _status_detail(self, n, state, counts):
        tb = self.a.toolbox
        banner, online = state.get("banner"), state.get("online")
        status, detail = "ok", ""
        if n == "alfred":
            detail = "automatikus"
        elif n == "chronos":
            has_google = any(t.startswith("chronos.") for t in tb.tools)
            detail = f"{counts['today'] + counts['overdue']} mai/lejárt tétel · Google: " + ("beállítva" if has_google else "nincs")
        elif n == "jegyzet":
            detail = f"{counts['notes']} jegyzet"
        elif n == "oracle":
            o = getattr(tb, "oracle", None)
            keys = sum(1 for v in (o.status()["keys"].values() if o else []) if v) if o else 0
            detail = f"{keys} kulcs · " + ("online" if online else "offline" if online is False else "?")
            status = "ok" if online else "warn"
        elif n == "rose":
            kw = getattr(getattr(tb, "rose", None), "kiwix", None)
            up = self._cached("kiwix", kw.available) if kw else False
            books = len(getattr(kw, "books", []) or []) if kw else 0
            detail = "Kiwix: " + (f"fut ({books} könyv)" if up and books else "fut" if up else "nem érhető el")
            status = "ok" if up else "warn"
        elif n == "banner":
            if banner:
                lvl = banner.get("level", "ok")
                status = "ok" if lvl == "ok" else "warn" if lvl == "warn" else "crit"
                detail = (f"{round(banner['temp'])} °C · " if banner.get("temp") is not None else "") + \
                         (f"{banner['ram_free_gb']} GB szabad" if banner.get("ram_free_gb") is not None else "")
            else:
                detail, status = "nincs szenzor", "warn"
        elif n == "szerkeszto":
            detail = "helyi, szabályalapú + modell"
        elif n == "pepper":
            ml = getattr(tb, "mail", None)
            dc = getattr(tb, "docs", None)
            ok = bool(ml and ml.configured())
            nd = len(dc.list()) if dc else 0
            detail = (f"{nd} dokumentum · " + ("Gmail bekötve" if ok else "Gmail nincs beállítva (mail.env)"))
            if not ok:
                status = "warn"
        elif n == "sherlock":
            ns = getattr(tb, "news", None)
            s = ns.status() if ns else None
            if not s:
                detail, status = "nincs bekötve", "warn"
            else:
                detail = (f"{s['items']} hír · " if s["items"] else "még nincs hír · ") + \
                         ("követés be" if s["following"] else "követés ki")
                if s["failed"] and s["ok"] == 0:
                    status = "warn"
        else:
            detail = "egyéni ügynök"
        return status, detail.strip(" ·")

    @staticmethod
    def _short(v, n=70):
        s = " ".join(str(v).split())
        return s if len(s) <= n else s[:n - 1] + "…"

    def _args_text(self, args) -> str:
        if not isinstance(args, dict):
            return ""
        return self._short(", ".join(f"{k}={v}" for k, v in args.items()), 70)

    def agents(self, state: dict, counts: dict, items=None, audit=None, dev=None, now=None) -> list:
        a, tb = self.a, self.a.toolbox
        items, audit, dev = items or [], audit or [], dev or []
        now = now or a.clock()
        specs = [None] + list(a.registry.agents.values())          # None = Alfréd
        tool_agent = {}
        for sp in specs[1:]:
            for t in sp.tools:
                tool_agent.setdefault(t, sp.name)
        from .roster import EXTERNAL_OWNER, BY_ID as _RB                # D1: külső (MCP) eszköz a megadott ügynöknél
        ext_by = {}
        for t, o in EXTERNAL_OWNER.items():
            if t in tb.tools:
                rn = (_RB[o].runtime or o) if o in _RB else o
                tool_agent.setdefault(t, rn)
                ext_by.setdefault(rn, []).append(t)
        agent_names = set(a.registry.agents)

        # --- futó kérés: melyik ügynökhöz tartozik
        procs = {}
        act = a.activity if a.busy else None
        if act:
            owner = tool_agent.get(act.get("tool") or "")
            if not owner and act.get("route") in agent_names:
                owner = act["route"]
            owner = owner or "alfred"
            what = "Kérés feldolgozása" + (f" – eszköz: {act['tool']}" if act.get("tool") else "")
            procs.setdefault(owner, []).append({"state": STATE_RUN, "title": what,
                                                "detail": self._short(act.get("text", ""), 100),
                                                "since": (act.get("started") or "")[11:19]})
        if a.pending:
            procs.setdefault("alfred", []).append({
                "state": STATE_WAIT, "title": "Jóváhagyásra vár",
                "detail": self._short(a.pending.get("summary", ""), 120), "since": ""})
        rose = self.live.get("rose")
        if rose and a.busy:
            procs.setdefault("rose", []).append({"state": STATE_RUN, "title": "Kutatás: " + rose["phase"],
                                                 "detail": rose["query"], "since": rose.get("since", "")})
        # Chronos: figyelt emlékeztetők és élő feladatok
        pend = [i for i in items if i["type"] == "reminder" and i["bucket"] in ("today", "upcoming", "overdue")]
        if pend:
            nxt = sorted(pend, key=lambda i: i["due"] or "9999")[0]
            procs.setdefault("chronos", []).append({
                "state": STATE_WATCH, "title": f"{len(pend)} emlékeztetőt figyel",
                "detail": "következő: " + self._short(nxt["title"], 60) + (f" ({nxt['due'][:16].replace('T', ' ')})" if nxt["due"] else ""),
                "since": ""})
        live_status = {"running": STATE_RUN, "waiting_approval": STATE_WAIT, "waiting_network": STATE_WAIT,
                       "waiting_input": STATE_WAIT}
        for i in items:
            if i["type"] == "task" and i.get("status") in live_status:
                procs.setdefault(i.get("agent") or "chronos", []).append({
                    "state": live_status[i["status"]], "title": f"Feladat #{i['id']}: {self._short(i['title'], 60)}",
                    "detail": i["status"].replace("_", " "), "since": ""})
        ns = getattr(tb, "news", None)
        if ns:
            s = ns.status()
            if s["refreshing"]:
                procs.setdefault("sherlock", []).append({"state": STATE_RUN, "title": "Hírek frissítése",
                                                         "detail": f"{s['feeds']} csatorna", "since": ""})
            if s["following"]:
                procs.setdefault("sherlock", []).append({
                    "state": STATE_WATCH, "title": f"Hírkövetés ({s['interval_min']} percenként)",
                    "detail": f"{s['ok']} csatorna működik, {s['failed']} hibás"
                              + (f" · utolsó frissítés {s['last_age']}" if s["last_age"] else ""), "since": ""})
            elif s["last_refresh"]:
                procs.setdefault("sherlock", []).append({
                    "state": STATE_WAIT, "title": "Hírkövetés kikapcsolva",
                    "detail": f"utolsó frissítés {s['last_age']} · bekapcsolás: „kövesd a híreket” (jóváhagyással)",
                    "since": ""})
        banner = state.get("banner")
        if banner:
            lvl = banner.get("level", "ok")
            procs.setdefault("banner", []).append({
                "state": STATE_WATCH, "title": "Rendszerfigyelés",
                "detail": {"ok": "minden rendben", "warn": "figyelmeztetés szinten", "critical": "KRITIKUS szinten"}.get(lvl, lvl)
                          + (f" · {round(banner['temp'])} °C" if banner.get("temp") is not None else ""), "since": ""})
        if self.live.get("stop"):
            st = self.live["stop"]
            procs.setdefault("banner", []).append({"state": STATE_WAIT, "title": "Utolsó vészleállítás",
                                                   "detail": st["reason"], "since": st["ts"]})
        net = self.live.get("net")
        online = state.get("online")
        procs.setdefault("oracle", []).append({
            "state": STATE_WATCH, "title": "Hálózat-ellenőrzés",
            "detail": ("online" if online else "offline" if online is False else "még nincs adat")
                      + (f" · utolsó váltás {net['ts']}" if net else ""), "since": ""})

        # --- utolsó tevékenység az audit naplóból
        acts = {}
        for r in audit:                               # id szerint csökkenő
            k, ag, text = r["kind"], None, None
            if k == "tool":
                try:
                    d = json.loads(r["detail"] or "{}")
                except (ValueError, TypeError):
                    d = {}
                tn = d.get("tool", "")
                ag = tool_agent.get(tn, "alfred")
                text = tn + (f"({self._args_text(d.get('args'))})" if d.get("args") else "") + ("" if d.get("ok", True) else " – hiba")
            elif k in KIND_AGENT:
                ag, text = KIND_AGENT[k], KIND_TEXT.get(k, k)
            if ag and len(acts.setdefault(ag, [])) < 8:
                acts[ag].append({"id": r["id"], "ts": r["ts"], "text": text})

        out = []
        for sp in specs:
            n = "alfred" if sp is None else sp.name
            status, detail = self._status_detail(n, state, counts)
            names = sorted(t for t, o in tool_agent.items() if o == n) if sp else sorted(
                t for t in tb.tools if t not in tool_agent)
            tools = []
            for t in (list(sp.tools) + sorted(ext_by.get(n, [])) if sp else names):
                tool = tb.tools.get(t)
                tools.append({"name": t, "description": tool.description if tool else "(nem elérhető ebben a példányban)",
                              "risk": tool.risk if tool else "?", "available": bool(tool)})
            if sp is None:
                from .profiles import profile_for as _pf
                prof = _pf(type("S", (), {"name": "alfred", "keywords": [], "description": ""}), tools)
            else:
                from .profiles import profile_for as _pf
                prof = _pf(sp, tools)
            prof = {"role": prof["role"], "mission": prof["mission"],
                    "duties": [list(x) for x in prof["duties"]], "steps": list(prof["steps"]),
                    "limits": list(prof["limits"]), "examples": list(prof["examples"])}
            mine = [d for d in dev if d["agent"] == n]
            out.append({"name": n, "label": AGENT_LABELS.get(n, n.capitalize()),
                        "description": sp.description if sp else "a főszervező: értelmezi a kérést és elosztja az ügynökök között",
                        "builtin": True if sp is None else sp.builtin, "tools": tools,
                        "status": status, "detail": detail,
                        "prefix": AGENT_PREFIX.get(n, n + ", "), "hint": AGENT_HINT.get(n, ""),
                        "profile": prof, "catalog": catalog_entries(n),
                        "processes": procs.get(n, []), "activity": acts.get(n, []),
                        "dev_open": sum(1 for d in mine if d["status"] == "open"),
                        "dev_done": sum(1 for d in mine if d["status"] == "done")})
        return out
