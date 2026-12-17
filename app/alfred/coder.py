"""Steve – Kódolás (W11): Python-szkript írása helyi kódmodellel, futtatás CSAK jóváhagyással, korlátozott környezetben.

Munkamenet (a karpathy-/agent-skills-szabályok szerint): rövid TERV → egyszerű KÓD → beépített TESZT → futtatás.
Védelem (több réteg, nem teljes homokozó – ezt a felület is megmondja):
1. Statikus ellenőrzés (AST): csak engedélyezett modulok (csv, json, math, datetime, re, statistics, pathlib, glob …
   + `alfred_kit` az Excel/CSV olvasásához-írásához); tiltott: os, subprocess, socket, urllib, ctypes, eval/exec, __import__.
2. Futás közben auditkampó: hálózat, folyamatindítás, törlés, fájlírás a munkamappán kívül → azonnali leállítás.
3. Külön folyamat, `python -I`, 60 mp időkorlát, a kimenet levágva; írni csak a szkript `kimenet` mappájába lehet.
A futtatás `write` kockázatú és MINDIG jóváhagyást kér (confirm), a jóváhagyás előtt a kód összefoglalója látszik.
"""
import ast
import json
import os
import re
import subprocess
from . import spawn
import sys
from datetime import datetime

ALLOWED = {"csv", "json", "math", "statistics", "datetime", "re", "collections", "itertools", "functools", "decimal", "fractions",
           "string", "textwrap", "pathlib", "glob", "typing", "dataclasses", "heapq", "bisect", "unicodedata", "random", "time",
           "calendar", "zipfile", "io", "operator", "copy", "pprint", "alfred_kit"}
BANNED_CALLS = {"eval", "exec", "compile", "__import__", "globals", "locals", "vars", "getattr", "setattr", "delattr", "breakpoint", "input"}
RULES = ("Szabályok: 1) Előbb TERV: 3–5 rövid pont magyarul. 2) Aztán a legegyszerűbb működő Python 3 kód EGY ```python blokkban. "
         "3) Csak ezek a modulok: csv, json, math, statistics, datetime, re, collections, itertools, decimal, pathlib, glob, "
         "és az `alfred_kit` (read_table(path) -> sorok listája xlsx/csv-ből; write_xlsx(name, rows) -> a kimenet mappába ír). "
         "os, subprocess, hálózat TILOS. 4) A bemeneti mappát/fájlt a feladatból vedd, ne találj ki fájlnevet. 5) A kód végén "
         "`if __name__ == '__main__':` alatt fusson a feladat, és írja ki röviden, mit csinált. 6) Legyen egy `def _teszt():` "
         "assert-ekkel a saját függvényeidre (valódi fájl nélkül), és a fő rész előtt hívd meg.")

KIT = r'''"""alfred_kit – a Steve-szkriptek segédje: táblázat olvasása (xlsx/csv) és írása a kimenet mappába."""
import csv, io, os, sys
_APP = os.environ.get("ALFRED_APP_DIR", "")
if _APP and _APP not in sys.path:
    sys.path.insert(0, _APP)
from alfred import office as _office

OUT = os.environ.get("ALFRED_OUT", "kimenet")


def read_table(path):
    p = str(path)
    if p.lower().endswith(".xlsx"):
        sh = _office.read_xlsx(p)["sheets"]
        return [["" if c is None else c for c in r] for r in (sh[0]["rows"] if sh else [])]
    raw = open(p, "rb").read()
    for enc in ("utf-8-sig", "cp1250", "latin-1"):
        try:
            s = raw.decode(enc); break
        except UnicodeDecodeError:
            continue
    d = csv.Sniffer().sniff(s[:4000], delimiters=";,\t") if s.strip() else csv.excel
    return [r for r in csv.reader(io.StringIO(s), d)]


def write_xlsx(name, rows, sheet="Munkalap1"):
    os.makedirs(OUT, exist_ok=True)
    dst = os.path.join(OUT, os.path.basename(str(name)) if str(name).lower().endswith(".xlsx") else os.path.basename(str(name)) + ".xlsx")
    _office.write_xlsx(dst, [(sheet, rows)])
    return dst
'''

RUNNER = r'''import builtins, os, sys, runpy
for _s in (sys.stdout, sys.stderr):        # a -I miatt a PYTHONIOENCODING nem hat: a kimenet itt lesz UTF-8 (Windowson ékezetek)
    try:
        _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
work = os.path.realpath(os.environ["ALFRED_WORK"]); out = os.path.realpath(os.environ["ALFRED_OUT"])
appdir = os.path.realpath(os.environ.get("ALFRED_APP_DIR", work))
deny = [os.path.realpath(d) for d in os.environ.get("ALFRED_DENY", "").split(os.pathsep) if d]
def _inside(p, root):
    p = os.path.realpath(p); return p == root or p.startswith(root + os.sep)
def hook(event, args):
    if event.startswith(("socket.", "subprocess.", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "ctypes.", "winreg.",
                         "urllib.", "http.", "shutil.rmtree", "os.startfile", "webbrowser.")):
        raise PermissionError("Steve-szkript: tiltott művelet: " + event)
    if event in ("os.link", "os.symlink"):
        raise PermissionError("Steve-szkript: tiltott művelet: " + event)
    if event in ("os.remove", "os.unlink", "os.rmdir", "os.rename", "os.replace", "os.mkdir", "os.chmod", "os.truncate") and args:
        _ps = [args[0]] + ([args[1]] if event in ("os.rename", "os.replace") and len(args) > 1 else [])
        if not all(isinstance(_x, (str, bytes)) and _inside(os.fsdecode(_x), out) for _x in _ps):
            raise PermissionError("Steve-szkript: csak a kimenet mappában módosíthat")
    if event == "open" and args and isinstance(args[0], (str, bytes)):
        _p = os.path.realpath(os.fsdecode(args[0]))
        for _d in deny:
            if _inside(_p, _d) and not _inside(_p, work) and not _inside(_p, appdir):
                raise PermissionError("Steve-szkript: az Alfréd saját adatait (token, titkok, adatbázis) nem olvashatja")
    if event == "open" and args:
        path, mode = args[0], (args[1] if len(args) > 1 else "r")
        if isinstance(path, (str, bytes)) and isinstance(mode, str) and any(c in mode for c in "wax+"):
            if not _inside(os.fsdecode(path), out):
                raise PermissionError("Steve-szkript: írni csak a kimenet mappába lehet")
sys.addaudithook(hook)
sys.path.insert(0, work)
sys.argv = [sys.argv[1]]
runpy.run_path(sys.argv[0], run_name="__main__")
'''


class CoderError(Exception):
    pass


def extract_code(text: str) -> tuple:
    """A modell válaszából: (terv, kód)."""
    m = re.search(r"```(?:python|py)?\s*\n(.*?)```", text or "", re.S)
    code = m.group(1).strip() if m else ""
    plan = (text[:m.start()] if m else text or "").strip()
    plan = re.sub(r"(?im)^\s*(terv|plan)\s*:?\s*$", "", plan).strip()
    return plan[:1500], code


def check_code(code: str) -> list:
    """Statikus ellenőrzés -> hibák listája (üres = mehet)."""
    if not code.strip():
        return ["nincs kód"]
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return [f"szintaktikai hiba a {e.lineno}. sorban: {e.msg}"]
    errs = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] not in ALLOWED:
                    errs.append(f"tiltott modul: {a.name}")
        elif isinstance(n, ast.ImportFrom):
            if (n.module or "").split(".")[0] not in ALLOWED or n.level:
                errs.append(f"tiltott modul: {n.module}")
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in BANNED_CALLS:
            errs.append(f"tiltott hívás: {n.func.id}()")
        elif isinstance(n, ast.Attribute) and n.attr.startswith("__") and n.attr not in ("__name__", "__main__", "__init__"):
            errs.append(f"tiltott dunder-attribútum: {n.attr}")
    return sorted(set(errs))


def summarize(code: str) -> str:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return "(hibás kód)"
    imps = sorted({a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} |
                  {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module})
    funcs = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    opens = len([n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "open"])
    return f"{len(code.splitlines())} sor · modulok: {', '.join(imps) or '–'} · függvények: {', '.join(funcs) or '–'} · open() hívás: {opens}"


class Coder:
    def __init__(self, store, work_dir: str, llm_factory=None, app_dir: str = None, clock=datetime.now, run=spawn.run,
                 python=None):
        self.store, self.dir, self.llm_factory, self.clock, self.runp = store, work_dir, llm_factory, clock, run
        self.app_dir = app_dir or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        exe = python or sys.executable
        cand = os.path.join(os.path.dirname(exe), "python.exe")
        self.python = cand if exe.lower().endswith("pythonw.exe") and os.path.exists(cand) else exe
        self.deny_dirs = []
        store.db.executescript("CREATE TABLE IF NOT EXISTS custom_tools(name TEXT PRIMARY KEY, file TEXT NOT NULL, description TEXT DEFAULT '', created TEXT NOT NULL);")
        store.db.commit()

    def _llm(self):
        llm = self.llm_factory() if self.llm_factory else None
        if llm is None:
            raise CoderError("a kódoláshoz helyi kódmodell kell (menu.cmd → C: qwen2.5-coder:3b)")
        return llm

    def write(self, task: str) -> dict:
        llm = self._llm()
        try:
            ans = llm.chat([{"role": "system", "content": "Te Steve vagy, egy gondos Python-fejlesztő. " + RULES},
                            {"role": "user", "content": str(task)[:2000]}], max_tokens=1600)
        except Exception as e:
            raise CoderError(f"a kódmodell nem válaszolt ({type(e).__name__})")
        plan, code = extract_code(ans)
        if not code:
            raise CoderError("a modell nem adott kódot – fogalmazd meg pontosabban a feladatot")
        os.makedirs(self.dir, exist_ok=True)
        slug = re.sub(r"[^a-z0-9]+", "-", re.sub(r"[áä]", "a", re.sub(r"[éë]", "e", task.lower())))[:40].strip("-") or "szkript"
        name = f"{self.clock():%Y%m%d-%H%M}-{slug}.py"
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"# Steve – {task[:200]}\n# TERV:\n" + "".join(f"#  {l}\n" for l in plan.splitlines()[:12]) + "\n" + code + "\n")
        return {"name": name, "path": path, "plan": plan, "code": code, "issues": check_code(code)}

    def scripts(self) -> list:
        try:
            return sorted((f for f in os.listdir(self.dir) if f.endswith(".py")), reverse=True)
        except OSError:
            return []

    def resolve(self, name: str) -> str:
        name = os.path.basename(str(name or "").strip())
        row = self.store.db.execute("SELECT file FROM custom_tools WHERE name=?", (name,)).fetchone()
        if row:
            name = row[0]
        if not name:
            ss = self.scripts()
            if not ss:
                raise CoderError("még nincs szkript („írj Python-szkriptet, ami …”)")
            name = ss[0]
        p = os.path.join(self.dir, name if name.endswith(".py") else name + ".py")
        if not os.path.isfile(p):
            raise CoderError(f"nincs ilyen szkript: {name}")
        return p

    def run(self, name: str = "", timeout: int = 60) -> dict:
        path = self.resolve(name)
        code = open(path, encoding="utf-8").read()
        issues = check_code(code)
        if issues:
            raise CoderError("nem futtatom – " + "; ".join(issues))
        out = os.path.join(self.dir, "kimenet")
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(self.dir, "alfred_kit.py"), "w", encoding="utf-8") as f:
            f.write(KIT)
        runner = os.path.join(self.dir, "_futtato.py")
        with open(runner, "w", encoding="utf-8") as f:
            f.write(RUNNER)
        before = set(os.listdir(out))
        env = {k: v for k, v in os.environ.items() if k.upper() in ("SYSTEMROOT", "PATH", "TEMP", "TMP", "USERPROFILE", "HOME", "LANG")}
        deny = []
        try:
            from .terminal import home_dir, data_dir
            deny = [home_dir(), data_dir()]
        except Exception:
            pass
        deny += list(self.deny_dirs)
        env.update(ALFRED_WORK=self.dir, ALFRED_OUT=out, ALFRED_APP_DIR=self.app_dir, PYTHONIOENCODING="utf-8",
                   ALFRED_DENY=os.pathsep.join(deny),
                   HTTP_PROXY="http://127.0.0.1:9", HTTPS_PROXY="http://127.0.0.1:9", NO_PROXY="")
        try:
            r = self.runp([self.python, "-I", "-X", "utf8", runner, path], cwd=out, env=env, capture_output=True, timeout=timeout,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except subprocess.TimeoutExpired:
            return {"ok": False, "stdout": "", "stderr": f"időtúllépés ({timeout} mp) – leállítva", "files": []}
        files = sorted(set(os.listdir(out)) - before)
        dec = lambda b: (b or b"").decode("utf-8", "replace") if isinstance(b, bytes) else (b or "")
        return {"ok": r.returncode == 0, "stdout": dec(r.stdout)[-4000:], "stderr": dec(r.stderr)[-2000:],
                "files": [os.path.join(out, f) for f in files]}

    def explain(self, text: str) -> str:
        llm = self._llm()
        try:
            return (llm.chat([{"role": "system", "content": "Te Steve vagy. Magyarázd el magyarul, röviden, mit jelent a hiba vagy a kód, "
                                                             "mi a valószínű ok, és adj konkrét javítást (kódrészlettel, ha kell)."},
                              {"role": "user", "content": str(text)[:4000]}], max_tokens=900) or "").strip()
        except Exception as e:
            raise CoderError(f"a kódmodell nem válaszolt ({type(e).__name__})")

    def add_tool(self, name: str, script: str, description: str = "") -> dict:
        name = re.sub(r"[^a-z0-9-]+", "-", str(name or "").lower()).strip("-")[:30]
        if not name:
            raise CoderError("a saját eszköz neve kell (kisbetű, szám, kötőjel)")
        path = self.resolve(script)
        issues = check_code(open(path, encoding="utf-8").read())
        if issues:
            raise CoderError("nem köthető be – " + "; ".join(issues))
        with self.store.db.lock:
            self.store.db.execute("INSERT OR REPLACE INTO custom_tools(name,file,description,created) VALUES(?,?,?,?)",
                                  (name, os.path.basename(path), description[:200], self.clock().strftime("%Y-%m-%dT%H:%M:%S")))
            self.store.db.commit()
        return {"name": name, "file": os.path.basename(path)}

    def custom_tools(self) -> list:
        return [dict(r) for r in self.store.db.execute("SELECT * FROM custom_tools ORDER BY name").fetchall()]


def add_tools(tb, coder: Coder):
    from .tools import Tool, ToolError
    tb.coder = coder

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except CoderError as e:
                raise ToolError(str(e))
        return w

    def t_write(task):
        r = coder.write(task)
        txt = f"Szkript: {r['name']}\n\nTERV:\n{r['plan'] or '(nincs)'}\n\n```python\n{r['code'][:3500]}\n```\n"
        if r["issues"]:
            txt += "\n⚠ Nem futtatható, mert: " + "; ".join(r["issues"]) + ". Kérd újra pontosabban."
        else:
            txt += "\nFuttatás: „futtasd a szkriptet” (jóváhagyással; csak a kimenet mappába írhat, hálózat nélkül)."
        return {"text": txt}

    def run_preview(name=""):
        p = coder.resolve(name)
        code = open(p, encoding="utf-8").read()
        iss = check_code(code)
        return (f"Steve-szkript futtatása: {os.path.basename(p)}\n{summarize(code)}\n"
                + ("⚠ " + "; ".join(iss) if iss else "Statikus ellenőrzés: rendben.") +
                "\nKorlátok: hálózat és programindítás tiltva, írás csak a kimenet mappába, 60 mp. (Nem teljes homokozó.)")

    def t_run(name=""):
        r = coder.run(name)
        txt = ("✓ Lefutott." if r["ok"] else "✗ Hibával állt le.") + (f"\nKimenet:\n{r['stdout'].strip()}" if r["stdout"].strip() else "")
        if r["stderr"].strip():
            txt += f"\nHiba:\n{r['stderr'].strip()[-1500:]}\n(Magyarázat: „magyarázd el ezt a hibaüzenetet: …”)"
        if r["files"]:
            txt += "\nÚj fájl(ok): " + ", ".join(r["files"])
        return {"text": txt}

    def t_list():
        ss = coder.scripts()
        ct = coder.custom_tools()
        if not ss:
            return {"text": "Még nincs szkript."}
        return {"text": f"{len(ss)} szkript (legújabb elöl):\n" + "\n".join(ss[:20]) +
                        (("\n\nSaját eszközök: " + ", ".join(f"{c['name']} ({c['file']})" for c in ct)) if ct else "")}

    tb.add(Tool("code.write", "Python-szkript írása helyi kódmodellel: terv + kód + teszt (task) – nem futtat", "write",
                {"task": (str, True)}, guard(t_write)))
    tb.add(Tool("code.run", "szkript futtatása korlátozott környezetben (name?: alapból a legutóbbi) – mindig jóváhagyással", "write",
                {"name": (str, False)}, guard(t_run), confirm=True, preview=lambda **kw: run_preview(**kw)))
    tb.add(Tool("code.explain", "hibaüzenet vagy kód magyarázata és javítási javaslat (text)", "read", {"text": (str, True)}, guard(lambda text: {"text": coder.explain(text)})))
    tb.add(Tool("code.list", "Steve szkriptjei és a saját eszközök", "read", {}, guard(t_list)))
    tb.add(Tool("code.tool_add", "szkript bekötése saját eszközként (name, script, description?) – jóváhagyással", "write",
                {"name": (str, True), "script": (str, True), "description": (str, False)},
                guard(lambda name, script, description="": {"text": "Saját eszköz bekötve: {name} → {file}. Futtatás: „futtasd a(z) {name} eszközt”.".format(**coder.add_tool(name, script, description))}),
                confirm=True, preview=lambda name, script, description="": f"Saját eszköz bekötése: {name} → {script}\n{summarize(open(coder.resolve(script), encoding='utf-8').read())}"))
