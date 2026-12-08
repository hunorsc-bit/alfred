"""5.0 (F3) – bővíthetőség: eszköz egy mondatból, láncból eszköz, .alfred csomag (import/export).

Rétegek (mindegyik kötelező):
  1. Steve írja a szkriptet (helyi kódmodell) – a JÓVÁHAGYÁS ELŐTT, hogy az előnézetben lásd a kódot;
  2. statikus ellenőrzés (Steve engedélylistája: modulok, tiltott hívások) + Sentinel-titokkeresés a kódban;
  3. bekötés csak jóváhagyással (confirm); futtatáskor ugyanaz a homokozó, mint a code.run-nál (hálózat és programindítás
     tiltva, írás csak a kimenet mappába, 60 mp), és a futtatás is jóváhagyást kér.
Lánc → eszköz: egy meglévő lánc rövid néven hívható („futtasd a saját eszközt: X”); a lánc lépései továbbra is a kapun mennek át.
.alfred csomag: zip, benne `manifest.json` {format: 1, name, version, kind: script|flow, description, files: {név: sha256}}.
Importnál: méret- és névkorlát, minden fájl hash-e egyezik, Sentinel (kód + titok + injekció a leírásban), jóváhagyás.
Csomagból NEM jöhet: pusztító lépés, ismeretlen eszköz, napi indítójú jóváhagyásos lánc (a Flows.validate szabályai).
"""
import hashlib
import json
import os
import re
import zipfile

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,29}$")
MAX_PKG = 2 * 1024 * 1024
MAX_FILE = 512 * 1024
MAX_FILES = 8
SCHEMA = "CREATE TABLE IF NOT EXISTS ext_flow_tools(name TEXT PRIMARY KEY, flow TEXT NOT NULL, created TEXT NOT NULL);"


class ExtError(Exception):
    pass


def _slug(name: str) -> str:
    s = re.sub(r"[^a-z0-9-]+", "-", str(name or "").lower()).strip("-")[:30]
    if not NAME_RE.match(s):
        raise ExtError("a név: kisbetű, szám, kötőjel (2–30 karakter)")
    return s


def code_checks(code: str) -> list:
    from .coder import check_code
    from .sentinel import scan_secrets
    issues = list(check_code(code))
    sec = scan_secrets(code)
    if sec:
        issues.append("titok a kódban: " + ", ".join(sorted({h["type"] for h in sec})))
    return issues


class Extender:
    def __init__(self, store, toolbox, clock):
        self.store, self.tb, self.clock = store, toolbox, clock
        store.db.executescript(SCHEMA)
        store.db.commit()

    @property
    def coder(self):
        c = getattr(self.tb, "coder", None)
        if c is None:
            raise ExtError("Steve (kódoló) nincs bekötve")
        return c

    # ---------------------------------------------------------------- eszköz mondatból
    def draft_tool(self, name: str, task: str) -> dict:
        """A jóváhagyás ELŐTT fut: Steve megírja, a kód ellenőrzésen megy át. -> {name, script, summary}"""
        from .coder import CoderError, summarize
        name = _slug(name)
        if len(str(task or "").strip()) < 8:
            raise ExtError("írd le egy mondatban, mit csináljon az eszköz")
        try:
            r = self.coder.write(f"Saját eszköz „{name}”: {task}")
        except CoderError as e:
            raise ExtError(str(e))
        iss = code_checks(r["code"])
        if iss:
            raise ExtError("a megírt kód nem köthető be – " + "; ".join(iss) + ". Fogalmazd meg pontosabban, és kérd újra.")
        return {"name": name, "script": r["name"], "summary": summarize(r["code"]), "plan": r["plan"]}

    def bind_script(self, name: str, script: str, description: str = "") -> dict:
        from .coder import CoderError
        p = self.coder.resolve(script)
        iss = code_checks(open(p, encoding="utf-8").read())
        if iss:
            raise ExtError("nem köthető be – " + "; ".join(iss))
        try:
            return self.coder.add_tool(name, script, description)
        except CoderError as e:
            raise ExtError(str(e))

    # ---------------------------------------------------------------- lánc → eszköz
    def flows(self):
        fl = getattr(self.tb, "flows", None)
        if fl is None:
            raise ExtError("a láncmotor nincs bekötve")
        return fl

    def flow_tool(self, name: str, flow: str) -> dict:
        name = _slug(name)
        all_ = self.flows().all()
        f = str(flow or "").strip().lower()
        if f not in all_ or all_[f].get("error"):
            raise ExtError(f"nincs ilyen (hibátlan) lánc: {flow} – a láncaid: „láncok”")
        if self.store.db.execute("SELECT 1 FROM custom_tools WHERE name=?", (name,)).fetchone():
            raise ExtError("ilyen nevű saját (szkript-)eszköz már van")
        self.store.db.execute("INSERT OR REPLACE INTO ext_flow_tools(name, flow, created) VALUES(?,?,?)",
                              (name, f, self.clock().isoformat(timespec="seconds")))
        self.store.db.commit()
        self.store.audit("ext.flow_tool", {"name": name, "flow": f}, "user")
        return {"name": name, "flow": f, "approval": bool(all_[f].get("needs_approval"))}

    def resolve(self, name: str) -> dict:
        n = str(name or "").strip().lower()
        r = self.store.db.execute("SELECT flow FROM ext_flow_tools WHERE name=?", (n,)).fetchone()
        if r:
            return {"kind": "flow", "name": n, "flow": r["flow"]}
        r = self.store.db.execute("SELECT file FROM custom_tools WHERE name=?", (n,)).fetchone()
        if r:
            return {"kind": "script", "name": n, "file": r["file"]}
        raise ExtError(f"nincs ilyen saját eszköz: {name} – lista: „saját eszközeim”")

    def list(self) -> list:
        out = [{"kind": "script", "name": r["name"], "target": r["file"], "description": r["description"]}
               for r in self.store.db.execute("SELECT * FROM custom_tools ORDER BY name").fetchall()] if self._has_custom() else []
        out += [{"kind": "flow", "name": r["name"], "target": r["flow"], "description": "lánc"}
                for r in self.store.db.execute("SELECT * FROM ext_flow_tools ORDER BY name").fetchall()]
        return out

    def _has_custom(self):
        return bool(self.store.db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='custom_tools'").fetchone())

    # ---------------------------------------------------------------- .alfred csomag
    def read_package(self, path: str) -> dict:
        """Teljes ellenőrzés, írás nélkül (a jóváhagyás előtt fut). -> {manifest, files: {név: bájtok}, issues: []}"""
        from .sentinel import scan_injection
        path = os.path.abspath(os.path.expanduser(str(path or "").strip().strip("„”\"'")))
        if not path.lower().endswith(".alfred") or not os.path.isfile(path):
            raise ExtError("nincs ilyen .alfred csomag (teljes útvonal kell)")
        if os.path.getsize(path) > MAX_PKG:
            raise ExtError("a csomag nagyobb 2 MB-nál")
        try:
            z = zipfile.ZipFile(path)
        except zipfile.BadZipFile:
            raise ExtError("a csomag sérült (nem zip)")
        with z:
            names = z.namelist()
            if "manifest.json" not in names or len(names) > MAX_FILES + 1:
                raise ExtError("a csomagban manifest.json kell, és legfeljebb 8 fájl")
            for n in names:
                if n != os.path.basename(n) or n.startswith(".") or "\\" in n:
                    raise ExtError(f"tiltott fájlnév a csomagban: {n[:60]}")
                if z.getinfo(n).file_size > MAX_FILE:
                    raise ExtError(f"túl nagy fájl a csomagban: {n}")
            try:
                man = json.loads(z.read("manifest.json").decode("utf-8"))
            except ValueError:
                raise ExtError("a manifest.json nem érvényes JSON")
            if not isinstance(man, dict) or man.get("format") != 1 or man.get("kind") not in ("script", "flow"):
                raise ExtError("ismeretlen csomagformátum (format: 1, kind: script|flow kell)")
            name = _slug(man.get("name"))
            files = man.get("files")
            if not isinstance(files, dict) or not files or set(files) != set(names) - {"manifest.json"}:
                raise ExtError("a manifest files listája nem egyezik a csomag tartalmával")
            data = {}
            for n, want in files.items():
                b = z.read(n)
                if hashlib.sha256(b).hexdigest() != str(want).lower():
                    raise ExtError(f"a(z) {n} hash-e nem egyezik a manifesttel – a csomag módosult")
                data[n] = b
        issues = []
        desc = str(man.get("description") or "")[:500]
        if scan_injection(desc)["level"] != "nincs jel":
            issues.append("a leírásban utasításnak látszó szöveg van")
        if man["kind"] == "script":
            pys = [n for n in data if n.endswith(".py")]
            if len(pys) != 1:
                raise ExtError("szkript-csomagban pontosan egy .py fájl kell")
            issues += code_checks(data[pys[0]].decode("utf-8", "replace"))
        else:
            js = [n for n in data if n.endswith(".json")]
            if len(js) != 1:
                raise ExtError("lánc-csomagban pontosan egy .json fájl kell")
            try:
                spec = json.loads(data[js[0]].decode("utf-8"))
                self.flows().validate(spec)
            except ValueError:
                raise ExtError("a lánc JSON-ja hibás")
            except Exception as e:
                raise ExtError(f"a lánc nem érvényes: {e}")
            if spec.get("name") != name:
                raise ExtError("a lánc neve nem egyezik a csomag nevével")
        return {"manifest": dict(man, name=name, description=desc), "files": data, "issues": issues}

    def install_package(self, path: str) -> dict:
        p = self.read_package(path)
        if p["issues"]:
            raise ExtError("nem telepítem – " + "; ".join(p["issues"]))
        man = p["manifest"]
        if man["kind"] == "script":
            fn, b = next((n, b) for n, b in p["files"].items() if n.endswith(".py"))
            os.makedirs(self.coder.dir, exist_ok=True)
            target = f"csomag-{man['name']}.py"
            with open(os.path.join(self.coder.dir, target), "wb") as f:
                f.write(b)
            r = self.bind_script(man["name"], target, man["description"][:200])
            res = {"kind": "script", "name": r["name"], "file": target}
        else:
            fl = self.flows()
            d = fl.dir
            if not d:
                raise ExtError("nincs láncmappa (flows.d)")
            os.makedirs(d, exist_ok=True)
            b = next(b for n, b in p["files"].items() if n.endswith(".json"))
            with open(os.path.join(d, man["name"] + ".json"), "wb") as f:
                f.write(b)
            res = {"kind": "flow", "name": man["name"], "file": man["name"] + ".json"}
        self.store.audit("ext.package_import", {"name": man["name"], "kind": man["kind"], "version": str(man.get("version", ""))[:20]}, "user")
        return res

    def export_package(self, name: str, out_dir: str) -> str:
        it = self.resolve(name)
        if it["kind"] == "script":
            src = self.coder.resolve(it["file"])
            files = {os.path.basename(src): open(src, "rb").read()}
            kind = "script"
            desc = next((x["description"] for x in self.list() if x["name"] == it["name"]), "")
        else:
            spec = self.flows().all()[it["flow"]]
            clean = {k: v for k, v in spec.items() if k not in ("needs_approval", "builtin")}
            clean["name"] = it["name"]
            files = {it["name"] + ".json": json.dumps(clean, ensure_ascii=False, indent=1).encode("utf-8")}
            kind, desc = "flow", f"lánc: {it['flow']}"
        man = {"format": 1, "name": it["name"], "version": self.clock().strftime("%Y.%m.%d"), "kind": kind, "description": desc,
               "files": {n: hashlib.sha256(b).hexdigest() for n, b in files.items()}}
        os.makedirs(out_dir, exist_ok=True)
        dest = os.path.join(out_dir, it["name"] + ".alfred")
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("manifest.json", json.dumps(man, ensure_ascii=False, indent=1))
            for n, b in files.items():
                z.writestr(n, b)
        return dest


def add_tools(tb, ex: Extender):
    from .tools import Tool, ToolError
    tb.extender = ex

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except ExtError as e:
                raise ToolError(str(e))
        return w

    def prep_make(args):                       # a jóváhagyás ELŐTT: Steve megírja + ellenőrzés
        try:
            d = ex.draft_tool(args.get("name", ""), args.get("task", ""))
        except ExtError as e:
            raise ToolError(str(e))
        return dict(args, name=d["name"], script=d["script"])           # a script-et MINDIG a prepare adja (felülírja)

    def pv_make(name="", task="", script=""):
        from .coder import summarize
        code = open(ex.coder.resolve(script), encoding="utf-8").read()
        return (f"Új saját eszköz: {name} → {script}\nFeladat: {task}\n{summarize(code)}\n"
                "Ellenőrzés: Steve engedélylistája (modulok, tiltott hívások) + Sentinel-titokkeresés: rendben.\n"
                "Futtatáskor homokozó (hálózat és programindítás tiltva, írás csak a kimenet mappába), és külön jóváhagyás.")

    def t_make(name, task, script=""):
        r = ex.bind_script(name, script, task[:200])
        return {"text": f"Saját eszköz kész: {r['name']} ({r['file']}). Futtatás: „futtasd a saját eszközt: {r['name']}” (jóváhagyással)."}

    def t_flow_tool(name, flow):
        r = ex.flow_tool(name, flow)
        return {"text": f"A(z) „{r['flow']}” lánc mostantól így is indítható: „futtasd a saját eszközt: {r['name']}”"
                        + (" (a jóváhagyást kérő lépéseknél megáll)." if r["approval"] else ".")}

    def pv_run(name=""):
        it = ex.resolve(name)
        if it["kind"] == "flow":
            return f"Saját eszköz: {it['name']} → a(z) {it['flow']} lánc indítása (a lépések a jóváhagyási kapun mennek át)."
        from .coder import summarize
        p = ex.coder.resolve(it["file"])
        return (f"Saját eszköz: {it['name']} → {it['file']}\n{summarize(open(p, encoding='utf-8').read())}\n"
                "Homokozóban fut: hálózat és programindítás tiltva, írás csak a kimenet mappába, 60 mp.")

    def t_run(name):
        it = ex.resolve(name)
        if it["kind"] == "flow":
            raise ExtError("a lánc-eszközt az Alfréd indítja – írd: „futtasd a saját eszközt: " + it["name"] + "”")
        r = ex.coder.run(it["file"])
        txt = ("✓ Lefutott." if r["ok"] else "✗ Hibával állt le.") + (f"\nKimenet:\n{r['stdout'].strip()}" if r["stdout"].strip() else "")
        if r["stderr"].strip():
            txt += f"\nHiba:\n{r['stderr'].strip()[-1500:]}"
        if r["files"]:
            txt += "\nÚj fájl(ok): " + ", ".join(r["files"])
        return {"text": txt}

    def t_list():
        xs = ex.list()
        if not xs:
            return {"text": "Még nincs saját eszközöd. Példa: „készíts eszközt: összeg – adja össze egy xlsx B oszlopát”"}
        return {"text": "Saját eszközök:\n" + "\n".join(f"• {x['name']} ({'szkript' if x['kind'] == 'script' else 'lánc'}: {x['target']})"
                                                         + (f" – {x['description']}" if x["description"] and x["kind"] == "script" else "")
                                                         for x in xs)}

    def prep_import(args):
        try:
            p = ex.read_package(args.get("path", ""))
        except ExtError as e:
            raise ToolError(str(e))
        if p["issues"]:
            raise ToolError("nem telepíthető – " + "; ".join(p["issues"]))
        return args

    def pv_import(path=""):
        m = ex.read_package(path)["manifest"]
        return (f".alfred csomag telepítése: {m['name']} {m.get('version', '')} ({'szkript' if m['kind'] == 'script' else 'lánc'}): "
                f"{m['description'][:200]}\nEllenőrizve: manifest, fájl-hashek, kód és titok (Sentinel), lánc-szabályok.")

    def t_import(path):
        r = ex.install_package(path)
        if r["kind"] == "script":
            return {"text": f"Csomag telepítve: {r['name']} (szkript, {r['file']}). Futtatás: „futtasd a saját eszközt: {r['name']}”."}
        return {"text": f"Csomag telepítve: {r['name']} lánc. Indítás: „futtasd a(z) {r['name']} láncot”."}

    def t_export(name):
        out = getattr(tb, "office_out", None) or os.path.join(os.path.expanduser("~"), "Documents", "Alfred", "Kimenet")
        p = ex.export_package(name, out)
        return {"text": f"Csomag kész: {p}\nMásik gépen: „telepítsd a csomagot: <útvonal>” (ellenőrzéssel és jóváhagyással)."}

    tb.add(Tool("tool.make", "saját eszköz egy mondatból: Steve megírja, Sentinel ellenőrzi, jóváhagyással bekötöm (name, task)", "write",
                {"name": (str, True), "task": (str, True), "script": (str, False)}, guard(t_make), confirm=True, prepare=prep_make, preview=pv_make))
    tb.add(Tool("tool.from_flow", "meglévő lánc saját eszközként, rövid néven (name, flow)", "write",
                {"name": (str, True), "flow": (str, True)}, guard(t_flow_tool)))
    tb.add(Tool("tool.run", "saját eszköz futtatása homokozóban (name) – mindig jóváhagyással", "write", {"name": (str, True)},
                guard(t_run), confirm=True, preview=lambda name="": pv_run(name)))
    tb.add(Tool("tool.list", "saját eszközök (szkriptek és lánc-eszközök)", "read", {}, guard(t_list)))
    tb.add(Tool("pkg.import", ".alfred csomag telepítése ellenőrzéssel: hash, Sentinel, jóváhagyás (path)", "write", {"path": (str, True)},
                guard(t_import), confirm=True, prepare=prep_import, preview=pv_import))
    tb.add(Tool("pkg.export", "saját eszköz kiírása .alfred csomagba a Kimenet mappába (name)", "write", {"name": (str, True)}, guard(t_export)))
