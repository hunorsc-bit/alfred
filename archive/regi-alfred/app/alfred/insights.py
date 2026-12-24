"""Napi beszámoló, levéltémák, „ki mit csinált”, tanuló láncjavaslat (W11, a Jarvis-videók és a Hermes mintájára).

- Napi beszámoló: KÉRÉSRE vagy a beállított időpontban (report.daily_at) – akkor is csak a Postaládába kerül és értesít;
  felolvasni a felületen a gombbal lehet (magától nem szólal meg). Számok kódból, az előző héthez mérve.
- Levéltémák: a beérkezett levelek tárgya témákba sorolva (szabályokkal; a levél idegen tartalom – modell nem kap eszközt).
- Ki mit csinált: a nyomkövetésből (traces) ügynökönként – csak átláthatóság, jogot nem ad.
- Láncjavaslat: ha valamit 14 napon belül legalább háromszor ugyanúgy kérsz, felajánlja láncnak. Csak az ELFOGADOTT
  javaslatból lesz lánc (a felhasználó kattint), és csak jóváhagyás nélküli (olvasó/író) eszközből.
"""
import json
import os
import re
from datetime import datetime, timedelta
from decimal import Decimal

THEMES = [  # téma, minta (tárgy + eleje)
    ("határidő-módosítás", r"hat[aá]rid|deadline|delivery date|halaszt|cs[uú]sz|reschedul|postpone|delay|k[eé]s[eé]s|k[eé]sik"),
    ("áremelés", r"[aá]remel|price increase|price adjustment|[aá]rv[aá]ltoz|surcharge|fel[aá]r"),
    ("visszaigazolás", r"visszaigazol|order confirmation|confirm(ation)? of order|\bOC\b|AB\b"),
    ("ajánlat", r"aj[aá]nlat|quotation|\bquote\b|offer|\bRFQ\b"),
    ("számla, fizetés", r"sz[aá]mla|invoice|payment|fizet[eé]s|d[ií]jbek[eé]r|remind"),
    ("szállítás", r"sz[aá]ll[ií]t[aá]s|shipment|tracking|dispatch|fuvar|kisz[aá]ll[ií]t|delivery note|cmr"),
    ("reklamáció", r"reklam[aá]ci|panasz|complaint|defect|hib[aá]s|s[eé]r[uü]lt|damaged"),
]


def mail_themes(mails: list) -> list:
    counts = {}
    for m in mails:
        hay = f"{m.get('subject', '')} {str(m.get('text') or m.get('snippet') or '')[:300]}"
        for name, pat in THEMES:
            if re.search(pat, hay, re.I):
                counts.setdefault(name, []).append(str(m.get("subject", ""))[:80])
                break
    return sorted(((k, v) for k, v in counts.items()), key=lambda kv: -len(kv[1]))


class Insights:
    def __init__(self, store, toolbox, clock=datetime.now):
        self.store, self.tb, self.clock = store, toolbox, clock
        store.db.executescript("""CREATE TABLE IF NOT EXISTS flow_suggestions(
            id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, tool TEXT NOT NULL, text TEXT NOT NULL, count INTEGER NOT NULL,
            weekday INTEGER, hour INTEGER, status TEXT NOT NULL DEFAULT 'javasolt', created TEXT NOT NULL);""")
        store.db.commit()

    @property
    def db(self):
        return self.store.db

    # ---- ki mit csinált
    def activity(self, hours=24) -> dict:
        from .roster import owner_of, BY_ID
        since = (self.clock() - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%S")
        per = {}
        for r in self.db.execute("SELECT name, tools, ts, ok FROM traces WHERE ts>=? ORDER BY id", (since,)).fetchall():
            tools = json.loads(r["tools"] or "[]") or ([r["name"]] if r["name"] and "." in r["name"] else [])
            tools = [(t.get("tool") or t.get("name") or "") if isinstance(t, dict) else str(t) for t in tools]
            for t in [x for x in tools if x]:
                ag = owner_of(t)
                d = per.setdefault(ag, {"agent": ag, "name": BY_ID[ag].team if ag in BY_ID else ag, "n": 0, "tools": {}, "last": ""})
                d["n"] += 1
                d["tools"][t] = d["tools"].get(t, 0) + 1
                d["last"] = r["ts"]
        return {"agents": sorted(per.values(), key=lambda d: -d["n"]), "since": since}

    # ---- levéltémák
    def themes(self, days=7) -> list:
        mail = getattr(self.tb, "mail", None)
        if mail is None:
            return []
        try:
            if not mail.configured():
                return []
            rows = mail.list(n=60)
        except Exception:
            return []
        since = (self.clock() - timedelta(days=days)).date().isoformat()
        rows = [m for m in rows if not m.get("date") or str(m.get("date"))[:10] >= since]
        return mail_themes(rows)

    # ---- napi beszámoló
    def daily(self, address="") -> dict:
        now = self.clock()
        sec = []
        greet = ("Jó reggelt" if now.hour < 10 else "Jó napot" if now.hour < 18 else "Jó estét") + (f", {address}" if address else "") + "!"
        pr = getattr(self.tb, "procurement", None)
        if pr is not None:
            st = pr.status_summary(7)
            prev = self._spend_prev(pr)
            diff = ""
            if prev:
                ch = ((st["spend"] - prev) / prev * 100).quantize(Decimal("1"))
                diff = f" ({'+' if ch >= 0 else ''}{ch}% az előző héthez)"
            if st["open"] or st["created"] or st["arrived"]:
                lines = [f"{len(st['open'])} nyitott rendelés, ebből {len(st['late'])} késik; ezen a héten {len(st['coming'])} érkezik, "
                         f"az elmúlt 7 napban {len(st['arrived'])} megérkezett.",
                         f"Új rendelések 7 nap alatt: {len(st['created'])}, kb. {self._ft(st['spend'])}{diff}."]
                if st["late"]:
                    o = st["late"][0]
                    lines.append(f"A legrégebben késő: {o['number']} ({o['supplier']}), {o['late_days']} napja.")
                sec.append(("Beszerzés (Hawkeye)", lines))
        th = self.themes(7)
        if th:
            sec.append(("Levelek (Pepper)", [f"{k}: {len(v)} levél" for k, v in th[:4]]))
        act = self.activity(24)["agents"]
        if act:
            sec.append(("Ki mit csinált (24 óra)", [f"{a['name']}: {a['n']} művelet ({', '.join(t for t, _ in sorted(a['tools'].items(), key=lambda x: -x[1])[:3])})" for a in act[:6]]))
        wait = []
        mem = getattr(self.tb, "memory", None)
        if mem is not None:
            try:
                n = len(mem.pending())
                if n:
                    wait.append(f"{n} javasolt emlék az Emlékek oldalon")
            except Exception:
                pass
        sug = self.suggestions()
        if sug:
            wait.append(f"{len(sug)} láncjavaslat („láncjavaslatok”)")
        if wait:
            sec.append(("Döntésre vár", wait))
        try:
            today = self.tb.get("brief.today").fn()["text"]
            if today:
                sec.append(("Mai napirend", [l for l in today.splitlines() if l.strip()][:6]))
        except Exception:
            pass
        text = greet + "\n" + "\n".join(f"\n{t}:\n" + "\n".join(f"• {l}" for l in ls) for t, ls in sec) if sec else greet + " Nincs új jelentenivaló."
        speech = greet + " " + " ".join(f"{t.split(' (')[0]}: " + " ".join(ls[:3]) for t, ls in sec[:4])
        return {"text": text, "speech": speech[:1200], "sections": sec}

    @staticmethod
    def _ft(d) -> str:
        return f"{int(d):,}".replace(",", " ") + " Ft"

    def _spend_prev(self, pr):
        a = (self.clock() - timedelta(days=14)).strftime("%Y-%m-%d")
        b = (self.clock() - timedelta(days=7)).strftime("%Y-%m-%d")
        tot = Decimal(0)
        for o in pr.orders("mind"):
            if a <= o["created"][:10] < b:
                try:
                    tot += pr.fx.convert(o["total"], o["currency"], "HUF")["result"] if pr.fx and o["currency"] != "HUF" else Decimal(o["total"])
                except Exception:
                    pass
        return tot

    # ---- tanuló láncjavaslat
    SKIP = {"approval", "flow.run", "flow.list", "mode.set", "trace.list"}

    def scan_suggestions(self, days=14, min_count=3) -> int:
        since = (self.clock() - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S")
        groups = {}
        for r in self.db.execute("SELECT ts, text, kind, name, tools FROM traces WHERE ts>=? AND kind='intent' AND ok=1", (since,)).fetchall():
            if not r["name"] or r["name"] in self.SKIP:
                continue
            try:
                tool = self.tb.get(r["name"])
            except Exception:
                continue
            from .permissions import default_level
            if tool.risk in ("destructive", "external") or tool.confirm or default_level(tool) >= 3:
                continue
            norm = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", r["text"].lower())).strip()
            key = f"{r['name']}|{norm}"
            groups.setdefault(key, []).append(r)
        new = 0
        for key, rs in groups.items():
            if len(rs) < min_count:
                continue
            ts = [datetime.fromisoformat(r["ts"]) for r in rs]
            wd = max(set(t.weekday() for t in ts), key=lambda d: sum(1 for t in ts if t.weekday() == d))
            same_wd = sum(1 for t in ts if t.weekday() == wd) >= 2 and len({t.weekday() for t in ts}) <= 2
            hour = sorted(t.hour for t in ts)[len(ts) // 2]
            with self.db.lock:
                n = self.db.execute("INSERT OR IGNORE INTO flow_suggestions(key,tool,text,count,weekday,hour,created) VALUES(?,?,?,?,?,?,?)",
                                    (key, rs[0]["name"], rs[-1]["text"][:200], len(rs), wd if same_wd else None, hour,
                                     self.clock().strftime("%Y-%m-%dT%H:%M:%S"))).rowcount
                if not n:
                    self.db.execute("UPDATE flow_suggestions SET count=? WHERE key=? AND status='javasolt'", (len(rs), key))
                self.db.commit()
            new += n
        return new

    def suggestions(self) -> list:
        return [dict(r) for r in self.db.execute("SELECT * FROM flow_suggestions WHERE status='javasolt' ORDER BY count DESC").fetchall()]

    def accept(self, sid: int, flows_dir: str) -> dict:
        r = self.db.execute("SELECT * FROM flow_suggestions WHERE id=? AND status='javasolt'", (int(sid),)).fetchone()
        if not r:
            raise ValueError("nincs ilyen javaslat")
        r = dict(r)
        name = re.sub(r"[^a-z0-9-]+", "-", r["tool"].replace(".", "-"))[:30].strip("-") + f"-{r['id']}"
        at = f"{(r['hour'] or 8):02d}:00"
        spec = {"name": name, "title": f"Javasolt lánc: „{r['text'][:60]}”", "trigger": {"type": "daily", "at": at},
                "steps": [{"tool": r["tool"], "args": self._args_for(r)}]}
        if r["weekday"] is not None:
            spec["trigger"]["weekdays"] = [r["weekday"]]
        fl = getattr(self.tb, "flows", None)
        if fl is not None:
            fl.validate(spec)
        os.makedirs(flows_dir, exist_ok=True)
        with open(os.path.join(flows_dir, name + ".json"), "w", encoding="utf-8") as f:
            json.dump(spec, f, ensure_ascii=False, indent=2)
        with self.db.lock:
            self.db.execute("UPDATE flow_suggestions SET status='elfogadva' WHERE id=?", (r["id"],))
            self.db.commit()
        return {"name": name, "at": at, "weekday": r["weekday"]}

    def dismiss(self, sid: int) -> bool:
        with self.db.lock:
            n = self.db.execute("UPDATE flow_suggestions SET status='elutasítva' WHERE id=?", (int(sid),)).rowcount
            self.db.commit()
        return bool(n)

    def _args_for(self, r: dict) -> dict:
        """A javasolt lépés argumentumai: az útválasztó újra értelmezi a mondatot (ugyanaz, mint kézzel)."""
        try:
            from .router import Router
            rt = Router(None).route(r["text"])
            if rt.kind == "intent" and rt.name == r["tool"]:
                return {k: v for k, v in (rt.args or {}).items() if v not in (None, "")}
        except Exception:
            pass
        return {}


def add_tools(tb, ins: Insights, settings_get=lambda k: ""):
    from .tools import Tool, ToolError
    tb.insights = ins
    WD = ["hétfőnként", "keddenként", "szerdánként", "csütörtökönként", "péntekenként", "szombatonként", "vasárnaponként"]

    def t_daily():
        r = ins.daily(settings_get("user.address") or settings_get("user.name"))
        return {"text": r["text"], "speech": r["speech"]}

    def t_activity(hours=24):
        a = ins.activity(int(hours or 24))["agents"]
        if not a:
            return {"text": "Az elmúlt időszakban egyik ügynök sem dolgozott."}
        return {"text": f"Ki mit csinált ({hours} óra):\n" + "\n".join(
            f"• {x['name']}: {x['n']} művelet – " + ", ".join(f"{t} ×{n}" for t, n in sorted(x["tools"].items(), key=lambda kv: -kv[1])[:4]) for x in a)}

    def t_themes(days=7):
        th = ins.themes(int(days or 7))
        if not th:
            return {"text": "Nincs témába sorolható levél (vagy a levelezés nincs bekötve: Gépház → Integrációk)."}
        return {"text": f"Visszatérő levéltémák ({days} nap):\n" + "\n".join(f"• {k}: {len(v)} levél – pl. „{v[0]}”" for k, v in th)}

    def t_suggest():
        ins.scan_suggestions()
        s = ins.suggestions()
        if not s:
            return {"text": "Most nincs láncjavaslatom. (Akkor ajánlok, ha valamit 14 napon belül legalább háromszor ugyanúgy kérsz.)"}
        return {"text": "Láncjavaslatok (elfogadás a Főoldalon vagy az Emlékek oldalon – csak a te kattintásodra lesz belőle lánc):\n" + "\n".join(
            f"#{x['id']} „{x['text']}” – {x['count']}× kérted; javaslat: {WD[x['weekday']] if x['weekday'] is not None else 'naponta'} {x['hour'] or 8}:00-kor" for x in s)}

    tb.add(Tool("report.daily", "napi beszámoló: beszerzés, levéltémák, ki mit csinált, döntésre vár, napirend (szöveg + felolvasható változat)",
                "read", {}, t_daily, sensitive=True))
    tb.add(Tool("activity.today", "ki mit csinált: ügynökönkénti műveletek a nyomkövetésből (hours?=24)", "read", {"hours": (int, False)}, t_activity))
    tb.add(Tool("mail.themes", "visszatérő témák a beérkezett levelekben (days?=7)", "read", {"days": (int, False)}, t_themes, sensitive=True))
    tb.add(Tool("flow.suggest", "tanuló láncjavaslatok: ismétlődő kérések, amikből lánc lehetne", "read", {}, t_suggest))
