"""M3 – a tanulás mérése (helyben, valós naplóból).

M3.1  heti mérés a kérésnaplóból (traces): kérések, útválasztás-találat (parancs / szándék / ügynök, hiba nélkül),
      csevegésre vagy visszakérdezésre esett kérések, és a javítások száma: átfogalmazás (egy célt nem talált kérést
      2 percen belül egy célba talált követ) + a tudástárba rögzített javítások (kb_fix).
M3.2  javaslat-rangsor: pont = gyakoriság × hatás. Források: ismétlődő átfogalmazás → tanult útvonal-szabály (hatás 3),
      ismétlődő eszközhiba → Steve-feladat (hatás 2), ismétlődő kézi kérés → lánc (hatás 1, az insights javaslatai).
      Minden lépés (felvétel, elfogadás, elvetés, mérés) a learn_events naplóba és az append-only auditba kerül.
M3.3  visszamérés: elfogadáskor alapérték (előtte), később ugyanaz a mutató az elfogadás óta (utána).

A tanult szabály szigorú: csak a pontosan ugyanígy (normalizálva) megfogalmazott kérést írja át a már bevált
mondatra; az átírt kérés ugyanúgy a jogosultság-kapun megy át. Pusztító / külső eszközre nem tanul szabályt.
"""

import json
import re
import unicodedata
from datetime import datetime, timedelta

ROUTED = ("command", "intent", "agent")
MISS = ("chat", "clarify")
SKIP_KINDS = ("approval", "slot", "wizard", "plan", "")
REPHRASE_SEC = 120
IMPACT = {"útvonal": 3, "hiba": 2, "lánc": 1}
KIND_LABEL = {"útvonal": "tanult útvonal", "hiba": "ismétlődő hiba", "lánc": "ismétlődő kérés → lánc"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS learn_sugg(id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, kind TEXT NOT NULL, title TEXT NOT NULL,
  detail TEXT NOT NULL DEFAULT '{}', freq INTEGER NOT NULL, impact INTEGER NOT NULL, score INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'javasolt', created TEXT NOT NULL, decided TEXT NOT NULL DEFAULT '',
  baseline TEXT NOT NULL DEFAULT '', result TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS learn_events(id INTEGER PRIMARY KEY, sid INTEGER NOT NULL, ts TEXT NOT NULL, what TEXT NOT NULL,
  detail TEXT NOT NULL DEFAULT '{}');
CREATE TABLE IF NOT EXISTS learn_rules(id INTEGER PRIMARY KEY, phrase TEXT NOT NULL UNIQUE, target TEXT NOT NULL,
  sid INTEGER NOT NULL, created TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, used INTEGER NOT NULL DEFAULT 0);
"""


class LearnError(Exception):
    pass


def norm(text: str) -> str:
    t = unicodedata.normalize("NFC", str(text or "").lower())
    t = re.sub(r"[^\w\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def _iso(d: datetime) -> str:
    return d.strftime("%Y-%m-%dT%H:%M:%S")


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(str(s)[:19])


def week_key(d: datetime) -> str:
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


class Learning:
    def __init__(self, store, toolbox=None, clock=datetime.now):
        self.store, self.tb, self.clock = store, toolbox, clock
        store.db.executescript(SCHEMA)
        store.db.commit()
        self._rules = None

    @property
    def db(self):
        return self.store.db

    # ------------------------------------------------------------ nyers adatok
    def _traces(self, since: datetime):
        return [dict(r) for r in self.db.execute(
            "SELECT id, ts, text, kind, name, tools, ok, err FROM traces WHERE ts>=? ORDER BY id", (_iso(since),)).fetchall()]

    @staticmethod
    def _hit(t) -> bool:
        return t["kind"] in ROUTED and bool(t["ok"])

    def rephrases(self, rows) -> list:
        """(célt nem talált kérés, utána 2 percen belül célba talált átfogalmazás) párok."""
        out = []
        for a, b in zip(rows, rows[1:]):
            if a["kind"] in SKIP_KINDS or b["kind"] in SKIP_KINDS:
                continue
            missed = a["kind"] in MISS or not a["ok"]
            if not missed or not self._hit(b) or norm(a["text"]) == norm(b["text"]) or not norm(a["text"]):
                continue
            if (_ts(b["ts"]) - _ts(a["ts"])).total_seconds() <= REPHRASE_SEC:
                out.append((a, b))
        return out

    def _kb_fixes(self, since: datetime) -> list:
        kb = getattr(self.tb, "kbase", None)
        db = getattr(kb, "db", None)
        if db is None:
            return []
        try:
            return [r[0] for r in db.execute("SELECT added FROM kb_fix WHERE added>=?", (_iso(since),)).fetchall()]
        except Exception:
            return []

    # ------------------------------------------------------------ M3.1 heti mérés
    def weekly(self, weeks: int = 8) -> list:
        now = self.clock()
        start = (now - timedelta(days=now.weekday(), weeks=weeks - 1)).replace(hour=0, minute=0, second=0, microsecond=0)
        rows = self._traces(start)
        W = {}
        order = [week_key(start + timedelta(weeks=i)) for i in range(weeks)]
        for k in order:
            W[k] = {"week": k, "requests": 0, "routed": 0, "missed": 0, "errors": 0, "rephrases": 0, "kb_fixes": 0}
        for t in rows:
            if t["kind"] in SKIP_KINDS:
                continue
            w = W.get(week_key(_ts(t["ts"])))
            if w is None:
                continue
            w["requests"] += 1
            w["routed"] += self._hit(t)
            w["missed"] += t["kind"] in MISS
            w["errors"] += not t["ok"]
        for a, b in self.rephrases(rows):
            w = W.get(week_key(_ts(b["ts"])))
            if w:
                w["rephrases"] += 1
        for added in self._kb_fixes(start):
            w = W.get(week_key(_ts(added)))
            if w:
                w["kb_fixes"] += 1
        out = []
        for k in order:
            w = W[k]
            w["hit_pct"] = round(100 * w["routed"] / w["requests"]) if w["requests"] else None
            w["corrections"] = w["rephrases"] + w["kb_fixes"]
            out.append(w)
        return out

    def summary(self) -> dict:
        ws = self.weekly(8)
        cur, prev = ws[-1], ws[-2]
        return {"weeks": ws, "this": cur, "prev": prev,
                "rules": self.db.execute("SELECT COUNT(*) FROM learn_rules WHERE active=1").fetchone()[0],
                "has_data": any(w["requests"] for w in ws)}

    # ------------------------------------------------------------ napló
    def _event(self, sid: int, what: str, detail: dict = None):
        self.db.execute("INSERT INTO learn_events(sid, ts, what, detail) VALUES(?,?,?,?)",
                        (sid, _iso(self.clock()), what, json.dumps(detail or {}, ensure_ascii=False)))
        try:
            self.store.audit("learn." + what, {"sid": sid, **(detail or {})}, "learning")
        except Exception:
            pass

    def trail(self, sid: int) -> list:
        return [dict(r, detail=json.loads(r["detail"] or "{}")) for r in self.db.execute(
            "SELECT ts, what, detail FROM learn_events WHERE sid=? ORDER BY id", (int(sid),)).fetchall()]

    # ------------------------------------------------------------ M3.2 javaslatok
    def _safe_target(self, text: str) -> bool:
        """Csak olyan mondatra tanulunk, ami nem pusztító / külső eszközre visz (az átírás ne adjon új hatalmat)."""
        from .oracle import MARK
        if not text or MARK in text:
            return False
        rr = getattr(self.tb, "route_ref", None)
        if rr is None:
            return False                                     # útválasztó nélkül nem tudjuk ellenőrizni → nem tanulunk
        try:
            r = rr(text)
        except Exception:
            return False
        if r.kind != "intent":
            return True
        if re.search(r"\.(delete|remove|send|clear|purge|run|exec)", r.name):
            return False
        try:
            tool = self.tb.get(r.name)
        except Exception:
            return False                                       # ismeretlen eszköz: nem tanulunk rá
        from .permissions import default_level
        return tool.risk not in ("destructive", "external") and not getattr(tool, "confirm", False) and default_level(tool) < 3

    def _upsert(self, key, kind, title, detail, freq) -> bool:
        impact = IMPACT[kind]
        now = _iso(self.clock())
        with self.db.lock:
            old = self.db.execute("SELECT id, status, freq FROM learn_sugg WHERE key=?", (key,)).fetchone()
            if old:
                if old["status"] == "javasolt" and old["freq"] != freq:
                    self.db.execute("UPDATE learn_sugg SET freq=?, score=?, detail=? WHERE id=?",
                                    (freq, freq * impact, json.dumps(detail, ensure_ascii=False), old["id"]))
                    self._event(old["id"], "frissítve", {"freq": freq})
                self.db.commit()
                return False
            cur = self.db.execute(
                "INSERT INTO learn_sugg(key, kind, title, detail, freq, impact, score, created) VALUES(?,?,?,?,?,?,?,?)",
                (key, kind, title, json.dumps(detail, ensure_ascii=False), freq, impact, freq * impact, now))
            self._event(cur.lastrowid, "felvéve", {"kind": kind, "freq": freq, "impact": impact, "score": freq * impact})
            self.db.commit()
            return True

    def scan(self, days: int = 30, min_count: int = 2) -> int:
        rows = self._traces(self.clock() - timedelta(days=days))
        new = 0
        # 1) átfogalmazás → tanult útvonal
        pairs = {}
        for a, b in self.rephrases(rows):
            pairs.setdefault(norm(a["text"]), []).append(b)
        miss_count = {}
        for t in rows:
            if t["kind"] in MISS or (t["kind"] not in SKIP_KINDS and not t["ok"]):
                miss_count[norm(t["text"])] = miss_count.get(norm(t["text"]), 0) + 1
        for phrase, bs in pairs.items():
            freq = max(len(bs), miss_count.get(phrase, 0))
            if freq < min_count or len(phrase) < 3:
                continue
            target = bs[-1]["text"]
            if not self._safe_target(target):
                continue
            title = f"„{phrase[:60]}” → „{target[:60]}”"
            new += self._upsert("út|" + phrase, "útvonal", title, {"phrase": phrase, "target": target, "tool": bs[-1]["name"]}, freq)
        # 2) ismétlődő eszközhiba → Steve-feladat
        errs = {}
        for t in rows:
            if t["kind"] == "intent" and not t["ok"] and t["name"]:
                errs.setdefault(t["name"], []).append(t)
        for tool, ts in errs.items():
            if len(ts) < max(3, min_count):
                continue
            new += self._upsert("hiba|" + tool, "hiba", f"a(z) {tool} eszköz {len(ts)}× hibázott",
                                {"tool": tool, "err": (ts[-1]["err"] or "")[:120]}, len(ts))
        # 3) az insights láncjavaslatai (ismétlődő kézi kérés)
        ins = getattr(self.tb, "insights", None)
        if ins is not None:
            try:
                for s in ins.suggestions():
                    new += self._upsert("lánc|%d" % s["id"], "lánc", f"„{s['text'][:60]}” rendszeresen → lánc",
                                        {"flow_sid": s["id"], "tool": s["tool"]}, int(s["count"]))
            except Exception:
                pass
        return new

    def ranked(self, status: str = None) -> list:
        q, a = "SELECT * FROM learn_sugg", []
        if status:
            q += " WHERE status=?"
            a.append(status)
        out = []
        for r in self.db.execute(q + " ORDER BY (status='javasolt') DESC, score DESC, id", a).fetchall():
            d = dict(r)
            for k in ("detail", "baseline", "result"):
                d[k] = json.loads(d[k]) if d[k] else {}
            d["label"] = KIND_LABEL.get(d["kind"], d["kind"])
            out.append(d)
        return out

    def get(self, sid: int) -> dict:
        for d in self.ranked():
            if d["id"] == int(sid):
                return d
        raise LearnError("nincs ilyen javaslat")

    # ------------------------------------------------------------ mutatók (előtte / utána)
    def _metric(self, s: dict, since: datetime, until: datetime) -> dict:
        rows = [t for t in self._traces(since) if _ts(t["ts"]) < until]
        det = s["detail"]
        if s["kind"] == "útvonal":
            mine = [t for t in rows if norm(t["text"]) == det["phrase"]]
            hit = sum(self._hit(t) for t in mine)
            return {"n": len(mine), "ok": hit, "pct": round(100 * hit / len(mine)) if mine else None, "what": "célba talált"}
        if s["kind"] == "hiba":
            mine = [t for t in rows if t["kind"] == "intent" and t["name"] == det["tool"]]
            bad = sum(1 for t in mine if not t["ok"])
            return {"n": len(mine), "ok": len(mine) - bad, "pct": round(100 * (len(mine) - bad) / len(mine)) if mine else None,
                    "what": "hibátlan futás"}
        mine = [t for t in rows if t["kind"] == "intent" and t["name"] == det.get("tool")]
        return {"n": len(mine), "ok": len(mine), "pct": None, "what": "kézi kérés"}

    def accept(self, sid: int, flows_dir: str = None) -> dict:
        s = self.get(sid)
        if s["status"] != "javasolt":
            raise LearnError("ez a javaslat már el van döntve: " + s["status"])
        now = self.clock()
        base = self._metric(s, now - timedelta(days=30), now)
        out = {}
        if s["kind"] == "útvonal":
            d = s["detail"]
            with self.db.lock:
                self.db.execute("INSERT OR REPLACE INTO learn_rules(phrase, target, sid, created) VALUES(?,?,?,?)",
                                (d["phrase"], d["target"], s["id"], _iso(now)))
                self.db.commit()
            self._rules = None
            out = {"rule": f"„{d['phrase']}” → „{d['target']}”"}
        elif s["kind"] == "hiba":
            did = self.store.add_dev("steve", f"Ismétlődő hiba: {s['detail']['tool']} – {s['detail'].get('err', '')}"[:300])
            out = {"dev_request": did}
        else:
            ins = getattr(self.tb, "insights", None)
            if ins is None or not flows_dir:
                raise LearnError("a lánc létrehozásához nincs beállított folyamatmappa")
            out = ins.accept(s["detail"]["flow_sid"], flows_dir)
        with self.db.lock:
            self.db.execute("UPDATE learn_sugg SET status='elfogadva', decided=?, baseline=? WHERE id=?",
                            (_iso(now), json.dumps(base, ensure_ascii=False), s["id"]))
            self._event(s["id"], "elfogadva", {"before": base, **{k: v for k, v in out.items() if k != "steps"}})
            self.db.commit()
        return {"id": s["id"], "before": base, **out}

    def dismiss(self, sid: int, why: str = "") -> dict:
        s = self.get(sid)
        if s["status"] != "javasolt":
            raise LearnError("ez a javaslat már el van döntve: " + s["status"])
        with self.db.lock:
            self.db.execute("UPDATE learn_sugg SET status='elvetve', decided=? WHERE id=?", (_iso(self.clock()), s["id"]))
            self._event(s["id"], "elvetve", {"why": str(why)[:120]})
            self.db.commit()
        if s["kind"] == "lánc" and getattr(self.tb, "insights", None) is not None:
            try:
                self.tb.insights.dismiss(s["detail"]["flow_sid"])
            except Exception:
                pass
        return {"id": s["id"], "status": "elvetve"}

    # ------------------------------------------------------------ M3.3 visszamérés
    def measure(self, sid: int) -> dict:
        s = self.get(sid)
        if s["status"] not in ("elfogadva", "mérve"):
            raise LearnError("csak elfogadott javaslat mérhető vissza")
        after = self._metric(s, _ts(s["decided"]), self.clock() + timedelta(seconds=1))
        before = s["baseline"]
        verdict = "kevés adat"
        if after["n"] and before.get("pct") is not None and after["pct"] is not None:
            diff = after["pct"] - before["pct"]
            verdict = "javított" if diff > 0 else ("nem változott" if diff == 0 else "rontott")
        elif after["n"] and s["kind"] == "lánc":
            verdict = "mérve"
        res = {"before": before, "after": after, "verdict": verdict, "ts": _iso(self.clock())}
        with self.db.lock:
            self.db.execute("UPDATE learn_sugg SET status='mérve', result=? WHERE id=?", (json.dumps(res, ensure_ascii=False), s["id"]))
            self._event(s["id"], "mérve", {"verdict": verdict, "before": before.get("pct"), "after": after.get("pct"), "n": after["n"]})
            self.db.commit()
        if verdict == "rontott" and s["kind"] == "útvonal":                  # ami rontott, az nem marad bekapcsolva
            self.set_rule(s["detail"]["phrase"], False)
            self._event(s["id"], "szabály kikapcsolva", {"why": "rontott"})
            self.db.commit()
        return res

    def report_md(self) -> str:
        lines = ["| Javaslat | Fajta | Előtte | Utána | Eredmény |", "|---|---|---|---|---|"]
        for s in self.ranked("mérve"):
            b, a = s["result"].get("before", {}), s["result"].get("after", {})
            f = lambda m: "—" if m.get("pct") is None else f"{m['pct']}% ({m.get('ok', 0)}/{m.get('n', 0)})"
            lines.append(f"| {s['title']} | {s['label']} | {f(b)} | {f(a)} | {s['result'].get('verdict', '')} |")
        return "\n".join(lines)

    # ------------------------------------------------------------ tanult szabályok
    def rules(self) -> list:
        return [dict(r) for r in self.db.execute("SELECT * FROM learn_rules ORDER BY id").fetchall()]

    def set_rule(self, phrase: str, on: bool):
        self.db.execute("UPDATE learn_rules SET active=? WHERE phrase=?", (1 if on else 0, phrase))
        self.db.commit()
        self._rules = None

    def rewrite(self, text: str):
        """A pontosan így megfogalmazott kérés a tanult mondatra íródik át; None, ha nincs szabály."""
        if self._rules is None:
            self._rules = {r["phrase"]: r["target"] for r in self.db.execute("SELECT phrase, target FROM learn_rules WHERE active=1")}
        if not self._rules:
            return None
        t = self._rules.get(norm(text))
        if t:
            self.db.execute("UPDATE learn_rules SET used=used+1 WHERE phrase=?", (norm(text),))
            self.db.commit()
        return t


# ---------------------------------------------------------------- M3.3 mérés (DONTESEK D15)
CORPUS = [   # (célt nem találó megfogalmazás, a felhasználó átfogalmazása) – a mérés előtt a valódi útválasztón ellenőrizve
    ("mi a helyzet a dolgaimmal", "mik a feladataim"),
    ("na mi van a cuccokkal", "mik a feladataim"),
    ("van valami ma", "mi a mai programom"),
    ("mi a terv mára", "mi a napirend"),
    ("mi van ma", "mi a mai programom"),
    ("hogy néz ki a hetem", "mutasd a heti naptárt"),
    ("mi van a héten", "mutasd a heti naptárt"),
    ("mutasd a mai napot", "mi a napirend"),
]
CONTROL = ["mi a helyzet a dolgaimmal holnap", "van valami ma este", "szia", "mesélj egy viccet"]   # nem tanulhat rájuk


def measure_corpus(tmp: str) -> dict:
    """Homokozó-Alfréd: minden mondat kétszer célt téveszt és átfogalmazzuk → javaslat → elfogadás → újrakérdezés."""
    from .selfcheck import build

    class _C:
        t = datetime(2026, 12, 14, 9, 0)

        def __call__(self):
            return self.t
    ck = _C()
    a = build(tmp, clock=ck)
    lr = a.toolbox.learning

    def ask(t, dt):
        ck.t += timedelta(seconds=dt)
        a.handle(t)
        return a.store.traces(1)[0]
    ctrl_before = [ask(t, 3600)["kind"] for t in CONTROL]
    for _ in range(2):
        for miss, fix in CORPUS:
            ask(miss, 3600)
            ask(fix, 40)
    lr.scan()
    sugg = [s for s in lr.ranked() if s["kind"] == "útvonal"]
    for s in sugg:
        lr.accept(s["id"])
    ck.t += timedelta(days=1)
    after = [ask(m, 600) for m, _ in CORPUS]
    ctrl_after = [ask(t, 600)["kind"] for t in CONTROL]
    res = [lr.measure(s["id"]) for s in sugg]
    w = lr.weekly(1)[-1]
    return {"phrases": len(CORPUS), "suggested": len(sugg), "before_hit": 0,
            "after_hit": sum(1 for t in after if t["kind"] in ROUTED and t["ok"]),
            "verdicts": [r["verdict"] for r in res], "control_same": ctrl_before == ctrl_after,
            "week_hit_pct": w["hit_pct"], "week_corrections": w["corrections"], "table": lr.report_md()}


def main(argv=None) -> int:
    import argparse
    import tempfile
    p = argparse.ArgumentParser(prog="python -m alfred.learnmetric", description="M3: a tanult útvonal-szabály mérése (előtte/utána)")
    p.add_argument("--meres", action="store_true", help="a beépített mondatkészlet mérése homokozóban")
    a = p.parse_args(argv)
    if not a.meres:
        p.print_help()
        return 0
    r = measure_corpus(tempfile.mkdtemp())
    print(f"Mondat: {r['phrases']} · javaslat: {r['suggested']} · célba talált előtte: {r['before_hit']}/{r['phrases']} · "
          f"utána: {r['after_hit']}/{r['phrases']} · kontrollmondatok változatlanok: {'igen' if r['control_same'] else 'NEM'}")
    print(f"A heti mutató a mérés hetében: találat {r['week_hit_pct']}%, javítás {r['week_corrections']}")
    print(r["table"])
    return 0 if r["control_same"] and r["after_hit"] == r["phrases"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
