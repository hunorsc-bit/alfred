"""Forge – ütemezett ügynök-feladatok (W13). Csak OLVASÓ eszköz ütemezhető; az eredmény a Postaládába megy (helyben).

- Ütemezés: „naponta 7:30”, „hétköznap 7:30”, „hetente hétfő 8:00”, „óránként”, „3 óránként”.
- Írni, küldeni, törölni ütemezetten SOHA nem lehet (Ultron sem: ő csak figyel, javít, letölt): ha egy eredmény alapján tenni kell
  valamit, a Postaláda szól, és te indítod – jóváhagyással.
- Csak a teljes (ébresztett) Alfrédban fut; az alvás alatt kimaradt feladat ébredéskor egyszer pótlódik.
- A felhasználó tiltó szabálya (Gépház → Jogosultságok) az ütemezett futásra is érvényes. Minden futás naplózva.
"""
import json
import re
import time
from datetime import datetime, timedelta

SCHEMA = """
CREATE TABLE IF NOT EXISTS forge_jobs(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE, tool TEXT NOT NULL,
  args TEXT NOT NULL DEFAULT '{}', sched TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1, created TEXT NOT NULL,
  next_run TEXT NOT NULL, last_run TEXT NOT NULL DEFAULT '', last_ok INTEGER, last_text TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS forge_runs(id INTEGER PRIMARY KEY, job INTEGER NOT NULL, ts TEXT NOT NULL, ok INTEGER NOT NULL,
  ms INTEGER NOT NULL, text TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS forge_runs_job ON forge_runs(job);
"""
DAYS = {"hetfo": 0, "kedd": 1, "szerda": 2, "csutortok": 3, "pentek": 4, "szombat": 5, "vasarnap": 6}
MAX_JOBS = 25
FORBIDDEN_PREFIX = ("oracle.", "forge.", "banner.stop", "mode.set")


class ForgeError(Exception):
    pass


def _fold(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def parse_sched(text: str) -> dict:
    """-> {"kind": daily|weekdays|weekly|hourly, "at": "HH:MM", "day": 0-6, "every": n, "text": emberi alak}"""
    f = " ".join(_fold(text).replace(".", ":").split())
    m = re.search(r"(\d{1,2})(?::(\d{2}))?\s*(?:ora(?:kor)?|kor)?\b", f)
    at = f"{int(m.group(1)):02d}:{int(m.group(2) or 0):02d}" if m and "orankent" not in f else ""
    if at and (int(at[:2]) > 23 or int(at[3:]) > 59):
        raise ForgeError("érvénytelen időpont")
    m = re.search(r"(\d{1,2})\s*orankent", f)
    if "orankent" in f:
        n = int(m.group(1)) if m else 1
        if not 1 <= n <= 24:
            raise ForgeError("óránként 1–24")
        return {"kind": "hourly", "every": n, "text": f"{n} óránként" if n > 1 else "óránként"}
    if not at:
        raise ForgeError("időpont kell (pl. „naponta 7:30”, „hétköznap 8:00”, „hetente hétfő 8:00”, „óránként”)")
    for d, i in DAYS.items():
        if d in f:
            names = ["hétfő", "kedd", "szerda", "csütörtök", "péntek", "szombat", "vasárnap"]
            return {"kind": "weekly", "day": i, "at": at, "text": f"hetente {names[i]} {at}"}
    if "hetkoznap" in f or "munkanap" in f:
        return {"kind": "weekdays", "at": at, "text": f"hétköznap {at}"}
    if any(w in f for w in ("naponta", "minden nap", "napi", "mindennap", "reggel", "este")) or re.fullmatch(r"\d{1,2}(:\d{2})?", f):
        return {"kind": "daily", "at": at, "text": f"naponta {at}"}
    raise ForgeError("nem értem az ütemezést (pl. „naponta 7:30”, „hétköznap 8:00”, „hetente hétfő 8:00”, „óránként”)")


def next_run(s: dict, after: datetime) -> datetime:
    if s["kind"] == "hourly":
        return after.replace(minute=0, second=0, microsecond=0) + timedelta(hours=s["every"])
    hh, mm = int(s["at"][:2]), int(s["at"][3:])
    cand = after.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if cand <= after:
        cand += timedelta(days=1)
    for _ in range(8):
        if s["kind"] == "daily" or (s["kind"] == "weekdays" and cand.weekday() < 5) or (s["kind"] == "weekly" and cand.weekday() == s["day"]):
            return cand
        cand += timedelta(days=1)
    return cand


def parse_args(text: str) -> dict:
    t = (text or "").strip()
    if not t:
        return {}
    if t.startswith("{"):
        try:
            d = json.loads(t)
        except ValueError:
            raise ForgeError("az argumentumok JSON-ja hibás")
        if not isinstance(d, dict):
            raise ForgeError("az argumentum objektum kell")
        return d
    out = {}
    for part in re.split(r"[;\n]", t):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    if not out:
        raise ForgeError("argumentum: kulcs=érték; kulcs=érték (vagy JSON)")
    return out


class Forge:
    def __init__(self, store, toolbox, clock=datetime.now, perms_ref=lambda: None, notify=None):
        self.store, self.tb, self.clock, self.perms_ref, self.notify = store, toolbox, clock, perms_ref, notify
        self.running = set()                     # C5: a feladattábla „Fut” sávja
        store.db.executescript(SCHEMA)
        store.db.commit()

    @property
    def db(self):
        return self.store.db

    def check_tool(self, name: str, args: dict):
        if name not in self.tb.tools:
            raise ForgeError("nincs ilyen eszköz: " + name)
        t = self.tb.get(name)
        if t.risk != "read" or getattr(t, "confirm", False) or name.startswith(FORBIDDEN_PREFIX):
            raise ForgeError(f"{name} nem olvasó eszköz – ütemezetten csak olvasó feladat futhat (írni, küldeni, törölni nem)")
        p = self.perms_ref()
        if p is not None and p.decide(t) == "deny":
            raise ForgeError(f"{name} tiltva van a jogosultságok között")
        try:
            return t.validate(args)
        except Exception as e:
            raise ForgeError(f"{name}: {e}")

    def get(self, name: str) -> dict:
        r = self.db.execute("SELECT * FROM forge_jobs WHERE name=?", (" ".join(str(name or "").split()),)).fetchone()
        if not r:
            raise ForgeError(f"nincs ilyen ütemezett feladat: {name}")
        return dict(r)

    def add(self, name: str, tool: str, sched: str, args: str = "") -> dict:
        name = " ".join(str(name or "").split())[:60]
        if not name:
            raise ForgeError("a feladat neve kell")
        if self.db.execute("SELECT COUNT(*) FROM forge_jobs").fetchone()[0] >= MAX_JOBS:
            raise ForgeError(f"legfeljebb {MAX_JOBS} ütemezett feladat lehet")
        if self.db.execute("SELECT 1 FROM forge_jobs WHERE name=?", (name,)).fetchone():
            raise ForgeError("már van ilyen nevű feladat")
        a = self.check_tool(tool.strip(), parse_args(args))
        s = parse_sched(sched)
        nxt = next_run(s, self.clock())
        with self.db.lock:
            self.db.execute("INSERT INTO forge_jobs(name,tool,args,sched,created,next_run) VALUES(?,?,?,?,?,?)",
                            (name, tool.strip(), json.dumps(a, ensure_ascii=False), json.dumps(s, ensure_ascii=False),
                             self.clock().isoformat(timespec="seconds"), nxt.isoformat(timespec="seconds")))
            self.db.commit()
        self._audit("forge.add", {"name": name, "tool": tool, "sched": s["text"]})
        return {"name": name, "tool": tool, "sched": s["text"], "next": nxt}

    def jobs(self) -> list:
        out = []
        for r in self.db.execute("SELECT * FROM forge_jobs ORDER BY next_run").fetchall():
            d = dict(r)
            d["sched_text"] = json.loads(d["sched"]).get("text", "")
            out.append(d)
        return out

    def set_enabled(self, name: str, on: bool) -> dict:
        j = self.get(name)
        nxt = next_run(json.loads(j["sched"]), self.clock()).isoformat(timespec="seconds")
        with self.db.lock:
            self.db.execute("UPDATE forge_jobs SET enabled=?, next_run=? WHERE id=?", (int(on), nxt, j["id"]))
            self.db.commit()
        self._audit("forge.resume" if on else "forge.pause", {"name": j["name"]})
        return dict(j, enabled=int(on), next_run=nxt)

    def delete(self, name: str) -> bool:
        j = self.get(name)
        with self.db.lock:
            self.db.execute("DELETE FROM forge_jobs WHERE id=?", (j["id"],))
            self.db.execute("DELETE FROM forge_runs WHERE job=?", (j["id"],))
            self.db.commit()
        self._audit("forge.delete", {"name": j["name"]})
        return True

    def history(self, name: str = "", n: int = 10) -> list:
        if name:
            j = self.get(name)
            rows = self.db.execute("SELECT r.*, ? name FROM forge_runs r WHERE job=? ORDER BY id DESC LIMIT ?", (j["name"], j["id"], n))
        else:
            rows = self.db.execute("SELECT r.*, j.name FROM forge_runs r LEFT JOIN forge_jobs j ON j.id=r.job ORDER BY r.id DESC LIMIT ?", (n,))
        return [dict(r) for r in rows.fetchall()]

    def run(self, name: str, manual=True) -> dict:
        j = self.get(name)
        t0 = time.monotonic()
        self.running.add(j["name"])
        try:
            a = self.check_tool(j["tool"], json.loads(j["args"] or "{}"))
            res = self.tb.get(j["tool"]).fn(**a)
            text, ok = str((res or {}).get("text", "") if isinstance(res, dict) else res or "")[:6000], True
        except Exception as e:
            text, ok = f"hiba: {e}"[:600], False
        finally:
            self.running.discard(j["name"])
        ms = int((time.monotonic() - t0) * 1000)
        now = self.clock()
        nxt = next_run(json.loads(j["sched"]), now).isoformat(timespec="seconds")
        with self.db.lock:
            self.db.execute("INSERT INTO forge_runs(job,ts,ok,ms,text) VALUES(?,?,?,?,?)", (j["id"], now.isoformat(timespec="seconds"), int(ok), ms, text))
            self.db.execute("DELETE FROM forge_runs WHERE job=? AND id NOT IN (SELECT id FROM forge_runs WHERE job=? ORDER BY id DESC LIMIT 30)",
                            (j["id"], j["id"]))
            self.db.execute("UPDATE forge_jobs SET last_run=?, last_ok=?, last_text=?" + ("" if manual else ", next_run=?") + " WHERE id=?",
                            (now.isoformat(timespec="seconds"), int(ok), text[:400]) + (() if manual else (nxt,)) + (j["id"],))
            self.db.commit()
        self._audit("forge.run", {"name": j["name"], "tool": j["tool"], "ok": ok, "manual": manual})
        if not manual and self.notify:
            try:
                t = self.tb.get(j["tool"])
                self.notify(f"{'✓' if ok else '✗'} Ütemezett: {j['name']}", text, bool(getattr(t, "sensitive", False)))
            except Exception:
                pass
        return {"name": j["name"], "ok": ok, "ms": ms, "text": text}

    def due(self) -> list:
        now = self.clock().isoformat(timespec="seconds")
        names = [r[0] for r in self.db.execute("SELECT name FROM forge_jobs WHERE enabled=1 AND next_run<=? ORDER BY next_run", (now,)).fetchall()]
        return [self.run(n, manual=False) for n in names]

    def _audit(self, kind, detail):
        try:
            self.store.audit(kind, detail, actor="forge")
        except Exception:
            pass


def add_tools(tb, forge: Forge):
    from .tools import Tool, ToolError
    tb.forge = forge

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except ForgeError as e:
                raise ToolError(str(e))
        return w

    def pv_add(**kw):
        try:
            a = forge.check_tool(str(kw.get("tool", "")).strip(), parse_args(kw.get("args", "")))
            s = parse_sched(kw.get("schedule", ""))
            t = tb.get(kw["tool"].strip())
            return (f"Új ütemezett feladat: „{kw.get('name')}” – {s['text']}\nEszköz: {kw['tool']} ({t.description})"
                    + (f"\nArgumentumok: {json.dumps(a, ensure_ascii=False)}" if a else "")
                    + f"\nElső futás: {next_run(s, forge.clock()):%Y-%m-%d %H:%M}. Csak olvas; az eredmény a Postaládába megy.")
        except (ForgeError, KeyError) as e:
            return f"nem végezhető el: {e}"

    def prep_add(args):                       # jóváhagyás ELŐTT: hibás/nem olvasó feladatra ne kérjen jóváhagyást
        try:
            forge.check_tool(str(args.get("tool", "")).strip(), parse_args(args.get("args", "")))
            parse_sched(args.get("schedule", ""))
        except ForgeError as e:
            raise ToolError(str(e))
        return args

    def t_add(name, tool, schedule, args=""):
        r = forge.add(name, tool, schedule, args)
        return {"text": f"Ütemezve: „{r['name']}” – {r['sched']} ({r['tool']}). Első futás: {r['next']:%Y-%m-%d %H:%M}."}

    def t_list():
        js = forge.jobs()
        if not js:
            return {"text": "Nincs ütemezett feladat. Példa: „ütemezd naponta 7:30-ra: hírek – news.top”"}
        return {"text": "Ütemezett feladatok (csak olvasó):\n" + "\n".join(
            f"• {j['name']} – {j['sched_text']} · {j['tool']}" + ("" if j["enabled"] else " · SZÜNETEL")
            + f" · következő: {j['next_run'][:16].replace('T', ' ')}"
            + (f" · utoljára: {j['last_run'][:16].replace('T', ' ')} {'✓' if j['last_ok'] else '✗'}" if j["last_run"] else "") for j in js)}

    def t_run(name):
        r = forge.run(name)
        return {"text": f"„{r['name']}” lefutott ({r['ms']} ms){'' if r['ok'] else ' – HIBÁVAL'}:\n{r['text']}"}

    def t_hist(name="", n=10):
        hs = forge.history(name, max(1, min(int(n or 10), 30)))
        if not hs:
            return {"text": "Még nem futott ütemezett feladat."}
        return {"text": "Futások:\n" + "\n".join(f"• {h['ts'][:16].replace('T', ' ')} {h['name'] or '?'} {'✓' if h['ok'] else '✗'} ({h['ms']} ms) – "
                                                  f"{' '.join(h['text'].split())[:120]}" for h in hs)}

    tb.add(Tool("forge.add", "csak olvasó eszköz ütemezése (name, tool, schedule: „naponta 7:30” / „hétköznap 8:00” / „hetente hétfő 8:00” / „óránként”, args?)",
                "write", {"name": (str, True), "tool": (str, True), "schedule": (str, True), "args": (str, False)}, guard(t_add),
                confirm=True, preview=pv_add, prepare=prep_add))
    tb.add(Tool("forge.list", "ütemezett feladatok listája", "read", {}, guard(t_list)))
    tb.add(Tool("forge.run", "ütemezett feladat futtatása most (name)", "read", {"name": (str, True)}, guard(t_run), untrusted_output=True, sensitive=True))
    tb.add(Tool("forge.pause", "ütemezett feladat szüneteltetése (name)", "write", {"name": (str, True)},
                guard(lambda name: {"text": f"Szünetel: {forge.set_enabled(name, False)['name']}"})))
    tb.add(Tool("forge.resume", "szüneteltetett feladat folytatása (name)", "write", {"name": (str, True)},
                guard(lambda name: (lambda j: {"text": f"Folytatva: {j['name']}, következő futás: {j['next_run'][:16].replace('T', ' ')}"})(forge.set_enabled(name, True)))))
    tb.add(Tool("forge.delete", "ütemezett feladat törlése (name)", "destructive", {"name": (str, True)},
                guard(lambda name: {"text": "Törölve." if forge.delete(name) else "Nincs ilyen."})))
    tb.add(Tool("forge.history", "ütemezett futások előzménye (name?, n?)", "read", {"name": (str, False), "n": (int, False)}, guard(t_hist),
                untrusted_output=True, sensitive=True))
