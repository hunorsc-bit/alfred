"""7.1-C6 – Steve: code.symbols, code.refs · Scout: page.snapshot · Banner: uptime.watch.

- code.symbols / code.refs: CSAK OLVAS. Python-fájlt az ast modullal elemez (pontos sor, paraméterek),
  más forrást (JS/TS, PowerShell, cmd) egyszerű mintákkal. Kulcs- és beállítás-mappákba nem néz be.
- page.snapshot: egy https-oldal olvasható szöveges pillanatképe Markdownként a Kimenet mappába (a Scout biztonságos
  olvasóján át); ha ugyanarról az oldalról már van pillanatkép, megmondja, változott-e. Az oldal idegen tartalom.
- uptime.watch: https-címek elérhetőségének figyelése (legfeljebb 10). A háttér 5 percenként néz rá (csak a teljes
  Alfrédban, offline módban soha); állapotváltáskor értesít. Az állapot helyben, JSON-ban.
"""
import ast
import hashlib
import json
import os
import re
import threading
import time
from datetime import datetime

from .stark import BLOCKED

CODE_EXT = (".py", ".pyw", ".js", ".mjs", ".ts", ".tsx", ".jsx", ".ps1", ".psm1", ".cmd", ".bat")
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "_vendor", "dist", "build", ".mypy_cache", ".pytest_cache"}
MAX_FILES = 3000
MAX_BYTES = 2_000_000
MAX_UPTIME = 10


class C6Error(Exception):
    pass


# ------------------------------------------------------------------ kód: szimbólumok és hivatkozások
def _check_path(path: str) -> str:
    p = os.path.realpath(os.path.expanduser(str(path or "").strip().strip("„”\"'")))
    if not p or not os.path.exists(p):
        raise C6Error("nincs ilyen fájl vagy mappa")
    if {x.lower() for x in re.split(r"[\\/]", p)} & BLOCKED:
        raise C6Error("ebbe a mappába nem nézek bele (kulcsok/beállítások helye)")
    return p


def code_files(root: str) -> list:
    if os.path.isfile(root):
        return [root] if root.lower().endswith(CODE_EXT) else []
    out = []
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not x.startswith(".") and x.lower() not in BLOCKED)
        for f in sorted(files):
            if f.lower().endswith(CODE_EXT):
                out.append(os.path.join(d, f))
                if len(out) >= MAX_FILES:
                    return out
    return out


def _read(p):
    try:
        if os.path.getsize(p) > MAX_BYTES:
            return None
        with open(p, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def _py_symbols(src: str) -> list:
    out = []
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError):
        return None

    def args(a):
        names = [x.arg for x in a.posonlyargs + a.args]
        if a.vararg:
            names.append("*" + a.vararg.arg)
        names += [x.arg for x in a.kwonlyargs]
        if a.kwarg:
            names.append("**" + a.kwarg.arg)
        return ", ".join(names)

    def walk(nodes, prefix=""):
        for n in nodes:
            if isinstance(n, ast.ClassDef):
                out.append({"kind": "osztály", "name": prefix + n.name, "line": n.lineno, "sig": ""})
                walk(n.body, prefix + n.name + ".")
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                out.append({"kind": "metódus" if prefix else "függvény", "name": prefix + n.name, "line": n.lineno,
                            "sig": f"({args(n.args)})"})
            elif isinstance(n, ast.Assign) and not prefix:
                for t in n.targets:
                    if isinstance(t, ast.Name) and t.id.isupper():
                        out.append({"kind": "konstans", "name": t.id, "line": n.lineno, "sig": ""})
    walk(tree.body)
    return out


OTHER = [(re.compile(r"^\s*(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(([^)]*)\)", re.M), "függvény"),
         (re.compile(r"^\s*(?:export\s+)?class\s+([A-Za-z_$][\w$]*)", re.M), "osztály"),
         (re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:function\b|\([^)]*\)\s*=>|[A-Za-z_$][\w$]*\s*=>)", re.M), "függvény"),
         (re.compile(r"^\s*function\s+([A-Za-z][\w-]*)\s*(?:\(([^)]*)\))?\s*\{", re.M | re.I), "függvény"),     # PowerShell
         (re.compile(r"^:([A-Za-z_][\w-]*)\s*$", re.M), "címke")]                                             # cmd


def symbols(path: str) -> dict:
    root = _check_path(path)
    files = code_files(root)
    if not files:
        raise C6Error("nem találtam forráskódot (py, js, ts, ps1, cmd)")
    res, bad = [], []
    for p in files:
        src = _read(p)
        if src is None:
            continue
        if p.lower().endswith((".py", ".pyw")):
            syms = _py_symbols(src)
            if syms is None:
                bad.append(p)
                continue
        else:
            syms = []
            for rx, kind in OTHER:
                for m in rx.finditer(src):
                    sig = f"({' '.join(m.group(2).split())})" if m.lastindex and m.lastindex >= 2 and m.group(2) is not None else ""
                    syms.append({"kind": kind, "name": m.group(1), "line": src.count("\n", 0, m.start(1)) + 1, "sig": sig})
            syms.sort(key=lambda s: s["line"])
        if syms:
            res.append({"file": p, "symbols": syms})
    return {"root": root, "files": res, "scanned": len(files), "syntax_errors": bad}


def refs(name: str, path: str) -> dict:
    name = str(name or "").strip().strip("„”\"'()")
    if not re.fullmatch(r"[A-Za-z_$][\w$.-]{0,80}", name):
        raise C6Error("adj meg egy azonosítót (függvény, osztály vagy változó neve)")
    root = _check_path(path)
    files = code_files(root)
    short = name.split(".")[-1]
    rx = re.compile(r"(?<![\w$])" + re.escape(short) + r"(?![\w$])")
    defs = re.compile(r"^\s*(?:async\s+)?(?:def|class|function)\s+" + re.escape(short) + r"\b|^\s*(?:export\s+)?(?:const|let|var)\s+"
                      + re.escape(short) + r"\s*=")
    hits, total = [], 0
    for p in files:
        src = _read(p)
        if src is None:
            continue
        for i, line in enumerate(src.splitlines(), 1):
            if rx.search(line):
                total += 1
                if len(hits) < 200:
                    hits.append({"file": p, "line": i, "def": bool(defs.search(line)), "text": line.strip()[:160]})
    return {"name": name, "root": root, "hits": hits, "total": total, "files": len({h["file"] for h in hits}), "scanned": len(files)}


def _rel(p, root):
    try:
        r = os.path.relpath(p, root if os.path.isdir(root) else os.path.dirname(root))
    except ValueError:
        r = p
    return r.replace("\\", "/")


# ------------------------------------------------------------------ elérhetőség-figyelés
class Uptime:
    def __init__(self, path, probe, clock=datetime.now, offline=lambda: False, notify=None):
        self.path, self.probe, self.clock, self.offline, self.notify = path, probe, clock, offline, notify
        self.lock = threading.Lock()
        self.items = []
        if path and os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    self.items = [x for x in json.load(f).get("items", []) if isinstance(x, dict) and x.get("url")][:MAX_UPTIME]
            except (OSError, ValueError):
                self.items = []

    def _save(self):
        if not self.path:
            return
        tmp = self.path + ".part"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"items": self.items}, f, ensure_ascii=False, indent=1)
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, self.path)

    def find(self, key: str):
        k = str(key or "").strip().lower()
        return next((x for x in self.items if x["url"].lower() == k or x["label"].lower() == k), None)

    def check_one(self, it: dict) -> dict:
        now = self.clock().isoformat(timespec="seconds")
        t0 = time.monotonic()
        try:
            self.probe(it["url"])
            up, err = True, ""
        except Exception as e:
            up, err = False, str(e)[:160]
        ms = int((time.monotonic() - t0) * 1000)
        prev = it.get("up")
        it.update(checked=now, ms=ms if up else None, err=err)
        it["checks"] = int(it.get("checks", 0)) + 1
        it["ok"] = int(it.get("ok", 0)) + (1 if up else 0)
        if prev is None or bool(prev) != up:
            it["since"] = now
        it["up"] = up
        it["changed"] = prev is not None and bool(prev) != up
        return it

    def add(self, url: str, label: str = "") -> dict:
        if not url.startswith("https://"):
            raise C6Error("csak https címet figyelek")
        if self.offline():
            raise C6Error("offline mód (Gépház → world.offline) – most nem tudom ellenőrizni")
        with self.lock:
            it = self.find(url)
            if it is None:
                if len(self.items) >= MAX_UPTIME:
                    raise C6Error(f"legfeljebb {MAX_UPTIME} címet figyelek – előbb állíts le egyet")
                host = re.sub(r"^https://", "", url).split("/")[0]
                it = {"url": url, "label": (label or host)[:60], "created": self.clock().isoformat(timespec="seconds")}
                self.items.append(it)
            elif label:
                it["label"] = label[:60]
            self.check_one(it)
            self._save()
            return dict(it)

    def remove(self, key: str) -> bool:
        with self.lock:
            it = self.find(key)
            if it is None:
                return False
            self.items.remove(it)
            self._save()
            return True

    def check_all(self) -> list:
        """Háttérből (5 percenként). -> az állapotot váltott elemek."""
        if self.offline() or not self.items:
            return []
        changed = []
        with self.lock:
            for it in self.items:
                self.check_one(it)
                if it.get("changed"):
                    changed.append(dict(it))
            self._save()
        for it in changed:
            if self.notify:
                try:
                    self.notify(f"{'✓ Újra elérhető' if it['up'] else '✗ Nem elérhető'}: {it['label']}",
                                it["url"] + ("" if it["up"] else f" – {it.get('err') or 'nem válaszol'}"))
                except Exception:
                    pass
        return changed


def uptime_text(items) -> str:
    if not items:
        return "Nem figyelek elérhetőséget. Példa: „figyeld az elérhetőségét: https://pelda.hu”"
    lines = []
    for it in items:
        pct = f"{100 * it.get('ok', 0) / it['checks']:.0f}%" if it.get("checks") else "–"
        st = "✓ elérhető" if it.get("up") else ("✗ NEM elérhető" if it.get("up") is False else "még nem néztem")
        lines.append(f"• {it['label']} – {st}" + (f" ({it['ms']} ms)" if it.get("up") and it.get("ms") is not None else "")
                     + f" · {pct} sikeres · utoljára: {(it.get('checked') or '–')[:16].replace('T', ' ')}"
                     + (f" · {it['err']}" if it.get("up") is False and it.get("err") else ""))
    return "Elérhetőség-figyelés:\n" + "\n".join(lines)


# ------------------------------------------------------------------ eszközök
def add_tools(tb, uptime_path=None):
    from .tools import Tool, ToolError

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except C6Error as e:
                raise ToolError(str(e))
            except Exception as e:
                if type(e).__name__ in ("ScoutError", "StarkError"):
                    raise ToolError(str(e))
                raise
        return w

    def default_root():
        c = getattr(tb, "coder", None)
        return getattr(c, "dir", "") or ""

    def t_symbols(path=""):
        r = symbols(path or default_root())
        if not r["files"]:
            return {"text": f"Nem találtam függvényt vagy osztályt ({r['scanned']} fájl)."}
        lines, n = [], 0
        for f in r["files"]:
            lines.append(f"\n{_rel(f['file'], r['root'])}")
            for s in f["symbols"][:60]:
                lines.append(f"  {s['line']:>5}  {s['kind']:<9} {s['name']}{s['sig']}")
                n += 1
            if len(lines) > 400:
                lines.append("  … (a lista rövidítve)")
                break
        tail = f"\nSzintaxishibás fájl: {', '.join(_rel(p, r['root']) for p in r['syntax_errors'][:5])}" if r["syntax_errors"] else ""
        return {"text": f"Szimbólumok – {r['root']} ({len(r['files'])} fájl, {sum(len(f['symbols']) for f in r['files'])} elem):"
                        + "\n".join(lines) + tail}

    def t_refs(name, path=""):
        r = refs(name, path or default_root())
        if not r["hits"]:
            return {"text": f"„{r['name']}” sehol nem szerepel ({r['scanned']} fájl)."}
        d = [h for h in r["hits"] if h["def"]]
        lines = [f"„{r['name']}” – {r['total']} előfordulás {r['files']} fájlban" + (f" (definíció: {_rel(d[0]['file'], r['root'])}:{d[0]['line']})" if d else "") + ":"]
        for h in r["hits"][:60]:
            lines.append(f"  {_rel(h['file'], r['root'])}:{h['line']}{'  [def]' if h['def'] else ''}  {h['text']}")
        if r["total"] > 60:
            lines.append(f"  … és még {r['total'] - 60}")
        return {"text": "\n".join(lines)}

    tb.add(Tool("code.symbols", "függvények, osztályok, konstansok listája egy forrásfájlban vagy mappában (path?: alapból Steve mappája) – csak olvas",
                "read", {"path": (str, False)}, guard(t_symbols)))
    tb.add(Tool("code.refs", "egy azonosító összes előfordulása a kódban, a definícióval (name, path?) – csak olvas",
                "read", {"name": (str, True), "path": (str, False)}, guard(t_refs)))

    # ---- Scout: page.snapshot
    sc = getattr(tb, "scout", None)

    def t_snapshot(url):
        if sc is None or getattr(sc, "output", None) is None:
            raise ToolError("a Scout vagy a Kimenet mappa nincs bekötve")
        r = sc.read(url, max_chars=200_000)
        host = re.sub(r"[^\w.-]", "_", re.sub(r"^https?://", "", r["url"]).split("/")[0])
        now = datetime.now()
        digest = hashlib.sha256(" ".join(r["text"].split()).encode()).hexdigest()
        idx_path = os.path.join(sc.output.root, ".pillanatkepek.json")
        try:
            with open(idx_path, encoding="utf-8") as f:
                idx = json.load(f)
        except (OSError, ValueError):
            idx = {}
        prev = idx.get(r["url"])
        dst = sc.output.reserve(f"Pillanatkép {host} {now:%Y-%m-%d %H%M}.md")
        body = (f"# {r['title'] or r['url']}\n\n- Forrás: {r['url']}\n- Mentve: {now:%Y-%m-%d %H:%M}\n"
                f"- Ujjlenyomat: {digest[:16]}\n\n> Idegen tartalom: a weboldal szövege, változtatás nélkül.\n\n{r['text']}\n")
        with open(dst, "w", encoding="utf-8") as f:
            f.write(body)
        idx[r["url"]] = {"hash": digest, "file": dst, "at": now.isoformat(timespec="seconds")}
        try:
            with open(idx_path, "w", encoding="utf-8") as f:
                json.dump(dict(list(idx.items())[-200:]), f, ensure_ascii=False)
        except OSError:
            pass
        cmp = "" if not prev else (" · az előző pillanatkép óta NEM változott" if prev.get("hash") == digest
                                   else f" · VÁLTOZOTT az előző ({prev.get('at', '')[:16].replace('T', ' ')}) óta")
        return {"text": f"Pillanatkép mentve: {dst}\n{r['title'] or r['url']} – {len(r['text'])} karakter{cmp}.", "file": dst}

    if sc is not None:
        tb.add(Tool("page.snapshot", "weboldal szöveges pillanatképe Markdownként a Kimenet mappába, összevetve az előzővel (url) – csak https",
                    "write", {"url": (str, True)}, guard(t_snapshot), untrusted_output=True))

    # ---- Banner: uptime.watch
    def probe(url):
        if sc is not None:
            sc.read(url, max_chars=2000)              # a Scout biztonságos olvasója: publikus cím, átirányítás újraellenőrizve
        else:
            raise C6Error("nincs webolvasó")

    def offline():
        w = getattr(tb, "world", None)
        return bool(getattr(w, "offline", False)) or (callable(getattr(tb, "sget", None)) and tb.sget("world.offline") == "1")

    def notify(title, body):
        ref = getattr(tb, "notify_ref", None)
        nt = ref() if callable(ref) else None
        if nt is not None:
            nt.notify("normal", "banner", title, body, dedupe_key=None, ttl_min=60, channels=("windows",))

    up = Uptime(uptime_path, probe, offline=offline, notify=notify)
    tb.uptime = up

    def t_uptime(url="", label="", stop=0):
        if not url:
            return {"text": uptime_text(up.items)}
        if stop:
            return {"text": "Leállítva." if up.remove(url) else "Ezt nem figyeltem."}
        it = up.add(url.strip(), label)
        st = f"most elérhető ({it['ms']} ms)" if it["up"] else f"most NEM elérhető – {it.get('err') or 'nem válaszol'}"
        return {"text": f"Figyelem: {it['label']} ({it['url']}) – {st}. 5 percenként ránézek (ha fut a teljes Alfréd), "
                        "állapotváltáskor értesítelek."}

    tb.add(Tool("uptime.watch", "https-cím elérhetőségének figyelése (url, label?), stop=1: leállítás; url nélkül: az állapotlista",
                "write", {"url": (str, False), "label": (str, False), "stop": (int, False)}, guard(t_uptime)))
