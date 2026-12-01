"""Fájlrendezés (W3B.7, A18) – Athena.

Szabályok (A18):
- Csak ENGEDÉLYEZETT mappákban (a felhasználó adja meg az alkalmazásban; Telegramról és hangból soha).
- Törlés NINCS, felülírás NINCS (ütközésnél „név (2).ext”), csak mozgatás/átnevezés az engedélyezett gyökereken belül.
- Javaslat → jóváhagyás → végrehajtás → visszavonható napló (30 nap).
- Futásonként legfeljebb 50 fájl; fölötte a maradékra külön rákérdez (a következő futás viszi).
- Jóváhagyott, „önműködő” szabály után a háttérben is fut (≤ 50 fájl/futás), és a Postaládába jelez (visszavonás: „vond vissza a … futást”).
- Rejtett/rendszerfájl, mappa és szimbolikus link kimarad.
"""
import fnmatch
import json
import os
import shutil
from datetime import datetime, timedelta

SCHEMA = """
CREATE TABLE IF NOT EXISTS file_roots(id INTEGER PRIMARY KEY, path TEXT NOT NULL UNIQUE, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS file_rules(
  id INTEGER PRIMARY KEY, folder TEXT NOT NULL, pattern TEXT NOT NULL, target TEXT NOT NULL, auto INTEGER NOT NULL DEFAULT 0,
  created TEXT NOT NULL, revoked TEXT);
CREATE TABLE IF NOT EXISTS file_moves(
  id INTEGER PRIMARY KEY, run TEXT NOT NULL, src TEXT NOT NULL, dst TEXT NOT NULL, ts TEXT NOT NULL, undone TEXT, rule_id INTEGER);
"""
MAX_PER_RUN = 50
UNDO_DAYS = 30


class SortError(Exception):
    pass


def _norm(p: str) -> str:
    """Teljes, valódi útvonal az EREDETI írásmóddal (win-3.02: Windowson a „Szamlak” mappa ne „szamlak” néven jöjjön létre)."""
    return os.path.realpath(os.path.expanduser((p or "").strip().strip("„”\"'")))


def _key(p: str) -> str:
    """Összehasonlításhoz: Windowson kis/nagybetű-független (normcase)."""
    return os.path.normcase(p)


class FileSorter:
    def __init__(self, store, clock=datetime.now, notify=None):
        self.store, self.clock, self.notify = store, clock, notify
        store.db.executescript(SCHEMA)
        store.db.commit()

    def _now(self):
        return self.clock().strftime("%Y-%m-%dT%H:%M:%S")

    # ---- engedélyezett gyökerek
    def roots(self) -> list:
        return [r["path"] for r in self.store.db.execute("SELECT path FROM file_roots ORDER BY id")]

    def allow(self, path: str) -> str:
        p = _norm(path)
        if not os.path.isdir(p):
            raise SortError("nincs ilyen mappa")
        home = _norm("~")
        if _key(p) in (_key(home), _key(_norm("/")), _key(os.path.splitdrive(p)[0] + os.sep)) or len(p) < 4:
            raise SortError("a teljes felhasználói mappa vagy meghajtó nem engedélyezhető – adj meg egy konkrét mappát")
        low = p.lower()
        if any(seg in low for seg in (os.sep + "appdata", os.sep + ".ssh", os.sep + "windows", "program files")):
            raise SortError("rendszer- vagy beállítás-mappa nem engedélyezhető")
        same = [r for r in self.roots() if _key(r) == _key(p)]
        if same:
            return same[0]                                    # már engedélyezve (Windowson más kis/nagybetűvel is)
        self.store.db.execute("INSERT OR IGNORE INTO file_roots(path, created) VALUES(?,?)", (p, self._now()))
        self.store.db.commit()
        self.store.audit("files_root_allowed", {"path": p}, "user")
        return p

    def _inside(self, p: str) -> bool:
        p = _norm(p)
        k = _key(p)
        return any(k == _key(r) or k.startswith(_key(r).rstrip(os.sep) + os.sep) for r in self.roots())

    # ---- szabályok
    def add_rule(self, folder: str, pattern: str, target: str, auto: bool = False) -> dict:
        f = _norm(folder)
        if not self._inside(f):
            raise SortError("a mappa nincs az engedélyezett mappák között (Gépház → Fájlrendezés)")
        pattern = (pattern or "").strip()
        if not pattern or "/" in pattern or "\\" in pattern:
            raise SortError("minta: pl. *.pdf vagy *számla*")
        t = target.strip().strip("„”\"'")
        dst = _norm(t if os.path.isabs(t) else os.path.join(f, t))
        if not self._inside(dst):
            raise SortError("a cél csak engedélyezett mappán belül lehet")
        if _key(dst) == _key(f):
            raise SortError("a cél nem lehet maga a forrásmappa")
        cur = self.store.db.execute("INSERT INTO file_rules(folder,pattern,target,auto,created) VALUES(?,?,?,?,?)",
                                    (f, pattern, dst, int(bool(auto)), self._now()))
        self.store.db.commit()
        self.store.audit("files_rule_added", {"id": cur.lastrowid, "pattern": pattern, "auto": bool(auto)}, "user")
        return self.rule(cur.lastrowid)

    def rule(self, rid: int) -> dict:
        r = self.store.db.execute("SELECT * FROM file_rules WHERE id=?", (int(rid),)).fetchone()
        if not r:
            raise SortError(f"nincs #{rid} szabály")
        return dict(r)

    def rules(self) -> list:
        return [dict(r) for r in self.store.db.execute("SELECT * FROM file_rules WHERE revoked IS NULL ORDER BY id")]

    def revoke(self, rid: int) -> bool:
        cur = self.store.db.execute("UPDATE file_rules SET revoked=? WHERE id=? AND revoked IS NULL", (self._now(), int(rid)))
        self.store.db.commit()
        if cur.rowcount:
            self.store.audit("files_rule_revoked", {"id": int(rid)}, "user")
        return bool(cur.rowcount)

    # ---- terv
    @staticmethod
    def _free(dst_dir: str, name: str, taken: set) -> str:
        base, ext = os.path.splitext(name)
        for i in range(1, 1000):
            cand = os.path.join(dst_dir, f"{base}{'' if i == 1 else f' ({i})'}{ext}")
            if not os.path.exists(cand) and os.path.normcase(cand) not in taken:
                return cand
        raise SortError("nincs szabad célnév")

    def plan(self, folder: str = None, auto_only: bool = False) -> dict:
        rules = [r for r in self.rules() if (not folder or _key(r["folder"]) == _key(_norm(folder))) and (r["auto"] or not auto_only)]
        if folder and not self._inside(folder):
            raise SortError("a mappa nincs az engedélyezett mappák között")
        moves, taken, seen = [], set(), set()
        for r in rules:
            try:
                names = sorted(os.listdir(r["folder"]))
            except OSError:
                continue
            for n in names:
                src = os.path.join(r["folder"], n)
                if n.startswith(".") or n.lower() in ("desktop.ini", "thumbs.db") or os.path.islink(src) or not os.path.isfile(src):
                    continue
                if os.path.normcase(src) in seen or not fnmatch.fnmatch(n.lower(), r["pattern"].lower()):
                    continue
                if not (self._inside(src) and self._inside(r["target"])):
                    continue
                dst = self._free(r["target"], n, taken)
                taken.add(os.path.normcase(dst))
                seen.add(os.path.normcase(src))
                moves.append({"src": src, "dst": dst, "rule_id": r["id"]})
        return {"moves": moves[:MAX_PER_RUN], "more": max(0, len(moves) - MAX_PER_RUN), "total": len(moves)}

    # ---- végrehajtás és visszavonás
    def apply(self, folder: str = None, auto_only: bool = False) -> dict:
        p = self.plan(folder, auto_only)
        run = self.clock().strftime("%Y%m%d-%H%M%S")
        done = []
        for m in p["moves"]:
            if not (self._inside(m["src"]) and self._inside(m["dst"])) or os.path.exists(m["dst"]) or not os.path.isfile(m["src"]):
                continue                                       # időközben változott: kimarad, nincs felülírás
            os.makedirs(os.path.dirname(m["dst"]), exist_ok=True)
            shutil.move(m["src"], m["dst"])
            self.store.db.execute("INSERT INTO file_moves(run,src,dst,ts,rule_id) VALUES(?,?,?,?,?)",
                                  (run, m["src"], m["dst"], self._now(), m["rule_id"]))
            done.append(m)
        self.store.db.commit()
        if done:
            self.store.audit("files_moved", {"run": run, "n": len(done), "auto": auto_only}, "athena" if auto_only else "user")
        return {"run": run, "moved": len(done), "more": p["more"], "moves": done}

    def undo(self, run: str) -> dict:
        rows = [dict(r) for r in self.store.db.execute("SELECT * FROM file_moves WHERE run=? AND undone IS NULL ORDER BY id DESC", (run,))]
        if not rows:
            raise SortError(f"nincs visszavonható futás: {run}")
        if datetime.fromisoformat(rows[0]["ts"]) < self.clock() - timedelta(days=UNDO_DAYS):
            raise SortError(f"a futás régebbi {UNDO_DAYS} napnál – nem vonható vissza")
        back, skipped = 0, []
        for r in rows:
            if os.path.isfile(r["dst"]) and not os.path.exists(r["src"]):
                os.makedirs(os.path.dirname(r["src"]), exist_ok=True)
                shutil.move(r["dst"], r["src"])
                self.store.db.execute("UPDATE file_moves SET undone=? WHERE id=?", (self._now(), r["id"]))
                back += 1
            else:
                skipped.append(os.path.basename(r["dst"]))
        self.store.db.commit()
        self.store.audit("files_undone", {"run": run, "n": back}, "user")
        return {"undone": back, "skipped": skipped}

    def log(self, days: int = UNDO_DAYS) -> list:
        since = (self.clock() - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S")
        return [dict(r) for r in self.store.db.execute(
            "SELECT run, COUNT(*) n, MIN(ts) ts, SUM(undone IS NOT NULL) undone FROM file_moves WHERE ts>=? GROUP BY run ORDER BY run DESC",
            (since,))]

    def auto_run(self) -> dict:
        """Háttérfeladat: csak az önműködőre jóváhagyott szabályok, ≤ 50 fájl; a Postaládába jelez."""
        if not any(r["auto"] for r in self.rules()):
            return {"moved": 0}
        r = self.apply(auto_only=True)
        if r["moved"] and self.notify:
            msg = f"{r['moved']} fájlt rendeztem a jóváhagyott szabályaid szerint. Visszavonás: „vond vissza a {r['run']} futást”."
            if r["more"]:
                msg += f" További {r['more']} fájl vár: futtasd újra, vagy nézd meg a tervet."
            try:
                self.notify("info", "athena", "Fájlrendezés", msg)
            except Exception:
                pass
        return r


def add_tools(tb, fs: "FileSorter"):
    from .tools import Tool, ToolError

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except SortError as e:
                raise ToolError(str(e))
        return w

    def pv(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except SortError as e:
                return f"nem végezhető el: {e}"
        return w

    def f_allow(path):
        return {"text": f"Engedélyezett mappa: {fs.allow(path)}"}

    def f_allow_pv(path):
        return f"Fájlrendezés engedélyezése ebben a mappában (csak mozgatás/átnevezés, törlés és felülírás nélkül): {_norm(path)}"

    def f_rules():
        rs, roots = fs.rules(), fs.roots()
        t = "Engedélyezett mappák: " + (", ".join(roots) if roots else "nincs (Gépház → Fájlrendezés, vagy: „engedélyezd a fájlrendezést itt: …”)")
        t += "\n" + ("\n".join(f"#{r['id']} {r['pattern']} · {r['folder']} → {r['target']}" + (" · önműködő" if r["auto"] else "")
                                for r in rs) if rs else "Nincs szabály.")
        return {"text": t}

    def f_rule_add(folder, pattern, target, auto=0):
        r = fs.add_rule(folder, pattern, target, bool(int(auto or 0)))
        return {"text": f"Szabály #{r['id']}: {r['pattern']} → {r['target']}" + (" (önműködő)" if r["auto"] else "")}

    def f_rule_add_pv(folder, pattern, target, auto=0):
        return (f"Új fájlrendezési szabály: {pattern} · {folder} → {target}" +
                ("\nÖNMŰKÖDŐ: ezután a háttérben is mozgatja (≤ 50 fájl/futás, visszavonható)." if int(auto or 0) else ""))

    def f_plan(folder=""):
        p = fs.plan(folder or None)
        if not p["moves"]:
            return {"text": "Nincs áthelyezendő fájl a szabályok szerint."}
        t = f"{p['total']} fájl mozgatása javasolt" + (f" (most {len(p['moves'])}, a többi a következő futásban)" if p["more"] else "") + ":\n"
        return {"text": t + "\n".join(f"• {os.path.basename(m['src'])} → {m['dst']}" for m in p["moves"][:20])}

    def f_apply(folder=""):
        r = fs.apply(folder or None)
        t = f"Kész: {r['moved']} fájl áthelyezve (futás: {r['run']}). Visszavonás: „vond vissza a {r['run']} futást”."
        if r["more"]:
            t += f" Még {r['more']} fájl vár."
        return {"text": t}

    def f_apply_pv(folder=""):
        p = fs.plan(folder or None)
        if not p["moves"]:
            return "Nincs áthelyezendő fájl."
        return (f"Áthelyezek {len(p['moves'])} fájlt (törlés és felülírás nélkül, visszavonható):\n" +
                "\n".join(f"• {os.path.basename(m['src'])} → {m['dst']}" for m in p["moves"][:15]) +
                (f"\n… és még {len(p['moves']) - 15}" if len(p["moves"]) > 15 else "") +
                (f"\nTovábbi {p['more']} fájl a következő futásban (futásonként legfeljebb 50)." if p["more"] else ""))

    def f_undo(run):
        r = fs.undo(run)
        return {"text": f"Visszavontam: {r['undone']} fájl a helyére került." + (f" Kimaradt: {', '.join(r['skipped'][:5])}" if r["skipped"] else "")}

    def f_log():
        rows = fs.log()
        if not rows:
            return {"text": f"Az elmúlt {UNDO_DAYS} napban nem volt fájlrendezés."}
        return {"text": "\n".join(f"{r['run']} · {r['n']} fájl" + (f" · visszavonva: {r['undone']}" if r["undone"] else "") for r in rows[:20])}

    tb.add(Tool("files.allow", "mappa engedélyezése fájlrendezéshez (path) – csak az alkalmazásból", "write",
                {"path": (str, True)}, guard(f_allow), confirm=True, preview=pv(f_allow_pv)))
    tb.add(Tool("files.rules", "a fájlrendezési szabályok és engedélyezett mappák", "read", {}, guard(f_rules)))
    tb.add(Tool("files.rule_add", "fájlrendezési szabály (folder, pattern pl. *.pdf, target almappa, auto?=1 önműködő)", "write",
                {"folder": (str, True), "pattern": (str, True), "target": (str, True), "auto": (int, False)},
                guard(f_rule_add), confirm=True, preview=pv(f_rule_add_pv)))
    tb.add(Tool("files.plan", "javaslat: mely fájlok hova kerülnének a szabályok szerint (folder?)", "read",
                {"folder": (str, False)}, guard(f_plan)))
    tb.add(Tool("files.apply", "a javasolt áthelyezés végrehajtása (folder?) – jóváhagyással, visszavonható", "write",
                {"folder": (str, False)}, guard(f_apply), confirm=True, preview=pv(f_apply_pv)))
    tb.add(Tool("files.undo", "egy fájlrendezési futás visszavonása (run) – 30 napig", "write",
                {"run": (str, True)}, guard(f_undo), confirm=True, preview=pv(lambda run: f"A(z) {run} futás fájljait visszateszem a helyükre.")))
    tb.add(Tool("files.log", "az elmúlt 30 nap fájlrendezési futásai", "read", {}, guard(f_log)))
    tb.filesort = fs
