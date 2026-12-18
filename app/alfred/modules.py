"""Modulrendszer (M2): `module.toml` manifest, validátor, telepítés / eltávolítás / ki-be kapcsolás, táblák migrációval
és visszagörgetéssel, biztonsági kapu (ügynökönként ≤ 15 eszköz, sha256, jogosultság-lista jóváhagyással).

Manifest (`alfred/mods/<név>/module.toml`):

    [module]
    name = "ugyfelek"                 # kisbetű, szám, kötőjel
    title = "Ügyfelek"
    version = "1.0.0"
    host = "zeus"                     # gazda-ügynök (roster-azonosító, ébren kell lennie)
    description = "…"
    entry = "alfred.clients:module_load"     # a modul kódja (beépített Python-modul) – load(ctx) / unload(ctx)?
    tools = ["client.add", …]          # a modul eszközei – a gazda összes eszköze ezekkel együtt ≤ 15
    tiles = ["ugyfelek"]
    tables = ["clients", "prices", "quotes"]
    permissions = ["db.read", "db.write", "files.write"]

    [files]                            # sha256 minden kódfájlra és migrációra (a modul mappájához vagy az alfred csomaghoz képest)
    "migrations/001_alap.sql" = "…"

A modul állapota a `modules` táblában; beépített modul sor nélkül = telepítve és bekapcsolva (a meglévő telepítések
változatlanul működnek). Eltávolításkor nem marad eszköz, csempe és útvonal; az ADAT csak külön kérésre (delete_data)
törlődik, előtte mentéssel.
"""
import hashlib
import importlib
import json
import os
import re

try:
    import tomllib
except ImportError:                       # Python < 3.11
    tomllib = None

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mods")
PKG_ROOT = os.path.dirname(os.path.abspath(__file__))
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,29}$")
VER_RE = re.compile(r"^\d+\.\d+(\.\d+)?$")
TOOL_RE = re.compile(r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$")
TABLE_RE = re.compile(r"^[a-z][a-z0-9_]{1,39}$")
ENTRY_RE = re.compile(r"^alfred\.[a-z0-9_]+:[a-z_][a-z0-9_]*$")
PERMISSIONS = {
    "db.read": "saját táblák olvasása",
    "db.write": "saját táblák írása",
    "files.write": "írás a Kimenet mappába",
    "files.read": "megadott fájl olvasása",
    "network": "hálózati hívás",
    "mail.read": "levelek olvasása",
}
MAX_TOOLS = 15
SCHEMA = """CREATE TABLE IF NOT EXISTS modules(name TEXT PRIMARY KEY, version TEXT NOT NULL, enabled INTEGER NOT NULL,
  installed INTEGER NOT NULL, granted TEXT NOT NULL DEFAULT '[]', applied TEXT NOT NULL DEFAULT '[]', updated TEXT NOT NULL);"""


class ModuleError(Exception):
    pass


# ---------------------------------------------------------------- manifest
def parse(text: str) -> dict:
    if tomllib is None:
        raise ModuleError("a module.toml olvasásához Python 3.11 kell")
    try:
        return tomllib.loads(text)
    except Exception as e:
        raise ModuleError(f"a module.toml nem érvényes TOML: {e}")


def validate(doc: dict, roster_ids=None) -> list:
    """-> hibák magyarul (üres lista = rendben)."""
    errs = []
    m = doc.get("module")
    if not isinstance(m, dict):
        return ["hiányzik a [module] szakasz"]
    for key in ("name", "title", "version", "host", "entry"):
        if not isinstance(m.get(key), str) or not m.get(key).strip():
            errs.append(f"hiányzó vagy üres mező: module.{key}")
    if isinstance(m.get("name"), str) and m["name"] and not NAME_RE.match(m["name"]):
        errs.append("module.name: kisbetű, szám, kötőjel (2–30 karakter)")
    if isinstance(m.get("version"), str) and m["version"] and not VER_RE.match(m["version"]):
        errs.append("module.version: verziószám kell, pl. 1.0.0")
    if isinstance(m.get("entry"), str) and m["entry"] and not ENTRY_RE.match(m["entry"]):
        errs.append("module.entry: „alfred.<modul>:<függvény>” alakú legyen")
    if roster_ids is not None and isinstance(m.get("host"), str) and m.get("host") and m["host"] not in roster_ids:
        errs.append(f"module.host: ismeretlen gazda-ügynök: {m['host']}")
    for key, rx, what in (("tools", TOOL_RE, "eszköznév (pl. client.add)"), ("tables", TABLE_RE, "táblanév"),
                          ("tiles", NAME_RE, "csempe-azonosító")):
        v = m.get(key, [])
        if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
            errs.append(f"module.{key}: szövegek listája kell")
            continue
        bad = [x for x in v if not rx.match(x)]
        if bad:
            errs.append(f"module.{key}: hibás {what}: {', '.join(bad)}")
        if len(set(v)) != len(v):
            errs.append(f"module.{key}: ismétlődő elem")
    tools = m.get("tools") if isinstance(m.get("tools"), list) else []
    if len(tools) > MAX_TOOLS:
        errs.append(f"module.tools: legfeljebb {MAX_TOOLS} eszköz lehet egy modulban ({len(tools)} van)")
    perms = m.get("permissions", [])
    if not isinstance(perms, list):
        errs.append("module.permissions: lista kell")
    else:
        unk = [p for p in perms if p not in PERMISSIONS]
        if unk:
            errs.append(f"module.permissions: ismeretlen jogosultság: {', '.join(map(str, unk))} "
                        f"(lehet: {', '.join(PERMISSIONS)})")
    files = doc.get("files", {})
    if not isinstance(files, dict) or not all(isinstance(v, str) and re.fullmatch(r"[0-9a-f]{64}", v) for v in files.values()):
        errs.append("[files]: minden fájlhoz 64 jegyű sha256 kell")
    else:
        for p in files:
            if p.startswith(("/", "\\")) or ".." in p.replace("\\", "/").split("/"):
                errs.append(f"[files]: tiltott útvonal: {p}")
    return errs


def load_manifest(folder: str, roster_ids=None) -> dict:
    path = os.path.join(folder, "module.toml")
    try:
        with open(path, encoding="utf-8") as f:
            doc = parse(f.read())
    except OSError:
        raise ModuleError(f"nincs module.toml: {folder}")
    errs = validate(doc, roster_ids)
    if errs:
        raise ModuleError("hibás module.toml:\n  – " + "\n  – ".join(errs))
    doc["_dir"] = folder
    return doc


def sha256(path: str) -> str:
    """Szövegfájl sorvége-független hash-e (CRLF → LF), hogy a Windows-os git-kicsekkolás ne buktassa."""
    with open(path, "rb") as f:
        data = f.read()
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def _file_path(doc, rel):
    p = os.path.join(doc["_dir"], rel)
    return p if os.path.exists(p) else os.path.join(PKG_ROOT, rel)


# ---------------------------------------------------------------- futásidő
class ModuleContext:
    """Amit a modul kódja kap: eszköztár, tár, óra – és a jogosultság-ellenőrzés."""

    def __init__(self, manager, doc, granted):
        self.mgr, self.doc, self.granted = manager, doc, set(granted)
        self.tb, self.store, self.clock = manager.tb, manager.store, manager.clock
        self.name = doc["module"]["name"]

    def require(self, perm: str):
        from .tools import ToolError
        if perm not in self.granted:
            raise ToolError(f"a(z) {self.doc['module']['title']} modulnak nincs jogosultsága: {perm} "
                            f"({PERMISSIONS.get(perm, '?')}) – Gépház → Modulok")


class ModuleManager:
    def __init__(self, store, tb, clock, base=BASE, roster=None):
        self.store, self.tb, self.clock, self.base = store, tb, clock, base
        if roster is None:
            from . import roster as roster
        self.roster = roster
        store.db.executescript(SCHEMA)
        store.db.commit()
        self.loaded = {}                     # név -> {"ctx", "tools", "tiles"}
        self.backup_dir = None

    # ---- felfedezés
    def available(self) -> dict:
        out = {}
        if not os.path.isdir(self.base):
            return out
        ids = set(self.roster.BY_ID)
        for d in sorted(os.listdir(self.base)):
            folder = os.path.join(self.base, d)
            if os.path.isfile(os.path.join(folder, "module.toml")):
                try:
                    doc = load_manifest(folder, ids)
                    out[doc["module"]["name"]] = doc
                except ModuleError as e:
                    out[d] = {"_error": str(e), "_dir": folder}
        return out

    def _row(self, name):
        r = self.store.db.execute("SELECT * FROM modules WHERE name=?", (name,)).fetchone()
        return dict(r) if r else None

    def _save(self, name, version, enabled, installed, granted, applied):
        self.store.db.execute(
            "INSERT INTO modules(name,version,enabled,installed,granted,applied,updated) VALUES(?,?,?,?,?,?,?) "
            "ON CONFLICT(name) DO UPDATE SET version=excluded.version, enabled=excluded.enabled, installed=excluded.installed, "
            "granted=excluded.granted, applied=excluded.applied, updated=excluded.updated",
            (name, version, int(enabled), int(installed), json.dumps(sorted(granted)), json.dumps(applied),
             self.clock().isoformat(timespec="seconds")))
        self.store.db.commit()

    def state(self, name) -> dict:
        """{installed, enabled, granted, applied}; beépített modulnál sor nélkül: telepítve + bekapcsolva."""
        r = self._row(name)
        if r is None:
            doc = self.available().get(name) or {}
            perms = (doc.get("module") or {}).get("permissions", [])
            return {"installed": bool(doc.get("module")), "enabled": bool(doc.get("module")), "granted": list(perms),
                    "applied": [], "implicit": True}
        return {"installed": bool(r["installed"]), "enabled": bool(r["enabled"]), "granted": json.loads(r["granted"]),
                "applied": json.loads(r["applied"]), "implicit": False}

    # ---- biztonsági kapu (M2.3)
    def gate(self, doc, approve=None) -> list:
        m = doc["module"]
        errs = []
        host = self.roster.BY_ID.get(m["host"])
        if host is None:
            errs.append(f"ismeretlen gazda-ügynök: {m['host']}")
        elif not host.active:
            errs.append(f"{host.team} alszik – alvó ügynöknek nincs eszköze")
        else:
            own = set(m.get("tools", []))
            others = {t for t in host.tools if t not in own}
            others |= {t for t, a in self.roster.EXTERNAL_OWNER.items() if a == host.id and t not in own}
            for other, ld in self.loaded.items():
                if other != m["name"] and ld["host"] == host.id:
                    others |= set(ld["tools"])
            total = len(others) + len(own)
            if total > MAX_TOOLS:
                errs.append(f"{host.team} eszközei a modullal {total} lennének – ügynökönként legfeljebb {MAX_TOOLS}")
        for t in m.get("tools", []):
            if t in self.tb.tools and t not in self._module_tools(m["name"]) and self.roster.TOOL_OWNER.get(t) != m["host"]:
                errs.append(f"az eszköz már létezik a magban: {t}")
        for rel, want in doc.get("files", {}).items():
            p = _file_path(doc, rel)
            if not os.path.isfile(p):
                errs.append(f"hiányzó fájl: {rel}")
            elif sha256(p) != want:
                errs.append(f"sha256 eltérés: {rel} (a fájl módosult – a modul nem tölthető be)")
        if approve is not None:
            missing = [p for p in m.get("permissions", []) if p not in set(approve)]
            if missing:
                errs.append("jóváhagyás kell ezekre a jogosultságokra: " +
                            ", ".join(f"{p} ({PERMISSIONS[p]})" for p in missing))
        return errs

    def _module_tools(self, name):
        return set(self.loaded.get(name, {}).get("tools", []))

    # ---- betöltés / kirakás
    def _entry(self, doc, fn_name=None):
        mod_name, _, fn = doc["module"]["entry"].partition(":")
        mod = importlib.import_module(mod_name)
        return getattr(mod, fn_name or fn, None)

    def _load(self, doc, granted):
        from .tools import Tool, ToolError
        m = doc["module"]
        ctx = ModuleContext(self, doc, granted)
        before = set(self.tb.tools)
        from . import tiles as _tiles
        tiles_before = set(_tiles.MODULE_TILES)
        self._entry(doc)(ctx)
        added = set(self.tb.tools) - before
        extra = added - set(m.get("tools", []))
        if extra:                                       # a modul csak a manifestben vállalt eszközt hozhat
            for t in added:
                self.tb.tools.pop(t, None)
            raise ModuleError("a modul a manifesten kívüli eszközt adna hozzá: " + ", ".join(sorted(extra)))
        for t in added:                                 # futásidejű jogosultság-kapu az írásra
            tool = self.tb.tools[t]
            if tool.risk != "read" and not ({"db.write", "files.write"} & ctx.granted):
                def deny(*a, _t=t, **k):
                    raise ToolError(f"{m['title']}: írási jogosultság nincs megadva ({_t})")
                tool.fn = deny
        for tid in set(_tiles.MODULE_TILES) - tiles_before - set(m.get("tiles", [])):
            _tiles.MODULE_TILES.pop(tid, None)               # csak a manifestben vállalt csempe maradhat
        new_tiles = set(_tiles.MODULE_TILES) & set(m.get("tiles", []))
        for t in added:
            if t not in self.roster.TOOL_OWNER:
                self.roster.EXTERNAL_OWNER.setdefault(t, m["host"])
        self.loaded[m["name"]] = {"ctx": ctx, "tools": sorted(added), "tiles": sorted(new_tiles),
                                  "host": m["host"], "doc": doc}

    def _unload(self, name):
        ld = self.loaded.pop(name, None)
        if not ld:
            return
        un = self._entry(ld["doc"], "module_unload")
        if un:
            try:
                un(ld["ctx"])
            except Exception:
                pass
        for t in ld["tools"]:
            self.tb.tools.pop(t, None)
            if self.roster.EXTERNAL_OWNER.get(t) == ld["host"]:
                self.roster.EXTERNAL_OWNER.pop(t, None)
        from . import tiles as _tiles
        for tid in ld["tiles"]:
            _tiles.MODULE_TILES.pop(tid, None)

    def load_all(self) -> list:
        """Indításkor: minden telepített és bekapcsolt modul (hibás modul kimarad, a mag fut tovább)."""
        problems = []
        for name, doc in self.available().items():
            if "_error" in doc:
                problems.append(doc["_error"])
                continue
            st = self.state(name)
            if not (st["installed"] and st["enabled"]):
                continue
            errs = self.gate(doc)
            if errs:
                problems.append(f"{name}: " + "; ".join(errs))
                continue
            try:
                self._migrate(doc, st["applied"], record=not st["implicit"])
                self._load(doc, st["granted"])
            except Exception as e:
                problems.append(f"{name}: {e}")
        self.problems = problems
        return problems

    # ---- migráció (M2.2)
    def _migrations(self, doc):
        d = os.path.join(doc["_dir"], "migrations")
        if not os.path.isdir(d):
            return []
        return sorted(f for f in os.listdir(d) if f.endswith(".sql"))

    def _migrate(self, doc, applied, record=True):
        """A még nem futott migrációk egy tranzakcióban; hiba esetén visszagörgetés (a tábla-állapot változatlan)."""
        todo = [f for f in self._migrations(doc) if f not in applied]
        if not todo:
            return list(applied)
        for f in todo:
            rel = "migrations/" + f
            if rel not in doc.get("files", {}):
                raise ModuleError(f"a migráció nincs a manifest fájllistájában (sha256 nélkül nem fut): {rel}")
        db = self.store.db
        try:
            db.execute("BEGIN")
            for f in todo:
                with open(os.path.join(doc["_dir"], "migrations", f), encoding="utf-8") as fh:
                    sql = fh.read()
                for stmt in [s.strip() for s in sql.split(";") if s.strip()]:
                    db.execute(stmt)
            db.execute("COMMIT")
        except Exception as e:
            try:
                db.execute("ROLLBACK")
            except Exception:
                pass
            raise ModuleError(f"a migráció nem sikerült, visszagörgetve: {e}")
        return list(applied) + todo

    # ---- műveletek
    def _doc(self, name):
        doc = self.available().get(name)
        if not doc:
            raise ModuleError(f"nincs ilyen modul: {name}")
        if "_error" in doc:
            raise ModuleError(doc["_error"])
        return doc

    def install(self, name: str, approve) -> dict:
        doc = self._doc(name)
        errs = self.gate(doc, approve=approve or [])
        if errs:
            raise ModuleError("a modul nem telepíthető:\n  – " + "\n  – ".join(errs))
        st = self.state(name)
        if self.backup_dir and self.store.path != ":memory:":
            self.store.backup(self.backup_dir)
        applied = self._migrate(doc, [] if st["implicit"] else st["applied"])
        self._unload(name)
        self._load(doc, approve)
        m = doc["module"]
        self._save(name, m["version"], True, True, approve, applied)
        self.store.audit("module_install", {"name": name, "version": m["version"], "permissions": sorted(approve)}, "user")
        return self.describe(name)

    def set_enabled(self, name: str, on: bool) -> dict:
        doc = self._doc(name)
        st = self.state(name)
        if not st["installed"]:
            raise ModuleError("előbb telepíteni kell")
        if on:
            errs = self.gate(doc)
            if errs:
                raise ModuleError("nem kapcsolható be: " + "; ".join(errs))
            if name not in self.loaded:
                self._load(doc, st["granted"])
        else:
            self._unload(name)
        self._save(name, doc["module"]["version"], on, True, st["granted"], st["applied"])
        self.store.audit("module_enable" if on else "module_disable", {"name": name}, "user")
        return self.describe(name)

    def uninstall(self, name: str, delete_data: bool = False) -> dict:
        doc = self._doc(name)
        st = self.state(name)
        self._unload(name)
        dropped = []
        if delete_data:
            if self.backup_dir and self.store.path != ":memory:":
                self.store.backup(self.backup_dir)
            for t in doc["module"].get("tables", []):
                self.store.db.execute(f"DROP TABLE IF EXISTS {t}")          # név a validátorból: [a-z0-9_]
                dropped.append(t)
            self.store.db.commit()
        self._save(name, doc["module"]["version"], False, False, [], [] if delete_data else st["applied"])
        self.store.audit("module_uninstall", {"name": name, "data_deleted": bool(delete_data)}, "user")
        return {"name": name, "installed": False, "dropped": dropped,
                "kept": [] if delete_data else doc["module"].get("tables", [])}

    # ---- leírás a felületnek
    def describe(self, name: str) -> dict:
        doc = self.available().get(name) or {}
        if "_error" in doc:
            return {"name": name, "error": doc["_error"]}
        m = doc["module"]
        st = self.state(name)
        host = self.roster.BY_ID.get(m["host"])
        return {"name": name, "title": m["title"], "version": m["version"], "description": m.get("description", ""),
                "host": m["host"], "host_name": host.team if host else m["host"], "tools": m.get("tools", []),
                "tiles": m.get("tiles", []), "tables": m.get("tables", []),
                "permissions": [{"id": p, "label": PERMISSIONS[p]} for p in m.get("permissions", [])],
                "installed": st["installed"], "enabled": st["enabled"], "loaded": name in self.loaded,
                "granted": st["granted"], "builtin": True}

    def list(self) -> list:
        return [self.describe(n) if "_error" not in d else {"name": n, "error": d["_error"]}
                for n, d in self.available().items()]

    def module_of_tool(self, tool: str):
        for name, doc in self.available().items():
            if "_error" not in doc and tool in doc["module"].get("tools", []):
                return doc["module"]
        return None


def rehash(name: str, base=BASE) -> str:
    """Fejlesztői segéd: a [files] sha256-jainak újraszámolása a manifestben."""
    path = os.path.join(base, name, "module.toml")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    doc = parse(text)
    doc["_dir"] = os.path.join(base, name)
    for rel in doc.get("files", {}):
        text = re.sub(r'("' + re.escape(rel) + r'"\s*=\s*")[0-9a-f]{64}(")',
                      lambda mm: mm.group(1) + sha256(_file_path(doc, rel)) + mm.group(2), text)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 3 and sys.argv[1] == "--hash":
        print(rehash(sys.argv[2]))
