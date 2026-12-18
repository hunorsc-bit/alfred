"""UI-80: ügynök-widgetek – minden ügynöknek legalább egy élő csempéje a Widgetek fülön.

Egységes alak (egy közös rajzoló viszi): {"big": érték, "cap": felirat, "rows": [{"t": szöveg, "v": érték}], "act": {...}}.
Csak helyi adatot olvasnak (adatbázis, beállítás, fájllista) – hálózatot nem érnek el, írni nem írnak.
Az `act` az ügynök elmúlt 24 órás valós tevékenysége a „ki mit csinált” naplóból.
A 4 figyelő (Quicksilver, Falcon, Wong, Ant-Man) a 9.0-ban (E3) élő csempét kapott: a valós állapot a watch90-ből.
"""

import os
import threading
import time

from .tiles import Tile, TileLimited, _backup_age_days

FUTURE = {}   # E3 (#68) után üres: a 4 figyelő már a rosterben van; a „hamarosan” csempe megszűnt
WATCH_TILES = (("w-quicksilver", "Levél-figyelő", "Mail watcher", "quicksilver"),
               ("w-falcon", "Árfolyam-figyelő", "Rate watcher", "falcon"),
               ("w-wong", "Naptár-szinkron", "Calendar sync", "wong"),
               ("w-antman", "Beérkező számlák", "Incoming invoices", "antman"))
SOON = "hamarosan – a 9.x-ben készül"

_ACT = {"at": -1e9, "ctx": None, "data": {}}
_ACT_LOCK = threading.Lock()


def _activity(ctx, agent):
    """Az ügynök elmúlt 24 órája a nyomkövetésből (egy oldalbetöltés alatt egyszer számolva)."""
    with _ACT_LOCK:
        fresh = _ACT["ctx"] is ctx and time.monotonic() - _ACT["at"] < 5.0
        data = _ACT["data"] if fresh else None
    if data is None:
        ins = getattr(ctx.alfred.toolbox, "insights", None)
        data = {}
        if ins is not None:
            try:
                data = {a["agent"]: a for a in ins.activity(24)["agents"]}
            except Exception:
                data = {}
        with _ACT_LOCK:
            _ACT.update(at=time.monotonic(), ctx=ctx, data=data)
    a = data.get(agent)
    if not a:
        return {"n": 0, "last": "", "tool": ""}
    top = max(a["tools"].items(), key=lambda x: x[1])[0] if a.get("tools") else ""
    return {"n": a["n"], "last": a.get("last", "")[11:16], "tool": top}


def _tb(ctx, name, who):
    o = getattr(ctx.alfred.toolbox, name, None)
    if o is None:
        raise TileLimited(f"{who} tárolója nincs bekötve")
    return o


def _w(ctx, agent, big, cap, rows=(), limited=""):
    out = {"big": big, "cap": cap, "rows": [{"t": str(t), "v": str(v)} for t, v in rows][:4], "act": _activity(ctx, agent)}
    if limited:
        raise TileLimited(limited, out)
    return out


def _yn(b):
    return "igen" if b else "nem"


# ---------------------------------------------------------------- ügynökönként

def _pepper(ctx):
    m = _tb(ctx, "mail", "Pepper")
    ok = bool(m.configured())
    st = ctx.state()
    return _w(ctx, "pepper", "bekötve" if ok else "nincs", "postafiók",
              [("Jóváhagyásra vár", _yn(st.get("pending"))), ("Küldés", "csak jóváhagyással")],
              "" if ok else "nincs bekötött postafiók (Gépház → Integrációk)")


def _archivum(ctx):
    mem = _tb(ctx, "memory", "Archívum")
    c = mem.counts()
    notes = ctx.alfred.store.db.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
    docs = getattr(ctx.alfred.toolbox, "docs", None)
    nd = len(docs.list()) if docs is not None else 0
    total = sum(v for k, v in c.items() if k != "pending")
    return _w(ctx, "archivum", total, "jóváhagyott emlék",
              [("Jegyzet", notes), ("Dokumentum", nd), ("Jóváhagyásra vár", c.get("pending", 0))])


def _rose(ctx):
    r = _tb(ctx, "research", "Rose")
    jobs = r.jobs(4)
    n = ctx.alfred.toolbox.research.db.execute("SELECT COUNT(*) FROM res_jobs").fetchone()[0]
    return _w(ctx, "rose", n, "kutatás összesen", [(j["query"][:60], j.get("status") or "") for j in jobs[:3]])


def _activity_only(agent, cap):
    def f(ctx):
        a = _activity(ctx, agent)
        rows = [("Leggyakoribb", a["tool"]), ("Utoljára", a["last"])] if a["n"] else [("Ma", "még nem dolgozott")]
        return _w(ctx, agent, a["n"], cap, rows)
    return f


def _oracle(ctx):
    o = _tb(ctx, "oracle", "Oracle")
    keys = {s: bool(o.key(s)) for s in ("claude", "chatgpt", "gemini")}
    n = sum(keys.values())
    return _w(ctx, "oracle", n, "beállított külső AI-kulcs",
              [(k, "kulcs megvan" if v else "nincs kulcs") for k, v in keys.items()] + [("Használat", "csak kérésre")],
              "" if n else "nincs külső AI-kulcs (Gépház → Titkok)")


def _hulk(ctx):
    ul = getattr(ctx.alfred.toolbox, "ultron", None)
    days = _backup_age_days(ul)
    rows = [("Mentés helye", "helyi mappa" if ul is not None and getattr(ul, "backup_dir", "") else "nincs beállítva")]
    if days is None or days < 0:
        return _w(ctx, "hulk", "–", "nap az utolsó mentés óta", rows, "még nincs helyi mentés")
    return _w(ctx, "hulk", days, "nap az utolsó mentés óta", rows, "a mentés 7 napnál régebbi" if days > 7 else "")


def _stark(ctx):
    out = _tb(ctx, "office_out", "Stark")
    fs = out.list()
    return _w(ctx, "stark", len(fs), "elkészült irodai fájl", [(f, "") for f in fs[:3]])


def _zeus(ctx):
    cl = _tb(ctx, "clients", "Zeus")
    db = cl.store.db
    n = db.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
    try:
        q = db.execute("SELECT COUNT(*) FROM quotes").fetchone()[0]
    except Exception:
        q = 0
    return _w(ctx, "zeus", n, "ügyfél", [("Árajánlat", q)])


def _athena(ctx):
    fin = _tb(ctx, "finance", "Athena")
    due = fin.due_items()
    inv = getattr(ctx.alfred.toolbox, "invoices", None)
    q = inv.counts() if inv is not None else {}
    rows = [(d["partner"], ("lejárt " if d["late"] else "") + d["due"]) for d in due[:3]] + [("Ellenőrzésre vár", q.get("vár", 0))]
    return _w(ctx, "athena", len(due), "esedékes számla (3 napon belül)", rows)


def _hawkeye(ctx):
    pr = _tb(ctx, "procurement", "Hawkeye")
    s = pr.status_summary(7)
    return _w(ctx, "hawkeye", len(s.get("open") or []), "nyitott rendelés",
              [("Késik", len(s.get("late") or [])), ("7 napon belül érkezik", len(s.get("coming") or [])),
               ("Megérkezett (7 nap)", len(s.get("arrived") or []))])


def _rocket(ctx):
    an = _tb(ctx, "analytics", "Rocket")
    s = an.spend("")
    top = s.get("suppliers") or []
    return _w(ctx, "rocket", f"{int(s.get('total') or 0):,}".replace(",", " ") + " Ft", s.get("label") or "költés",
              [(n, f"{int(v):,}".replace(",", " ") + " Ft") for n, v in top[:3]] + [("Tétel", s.get("lines", 0))])


def _shuri(ctx):
    en = _tb(ctx, "english", "Shuri")
    today = en.clock().date().isoformat()
    n = en.db.execute("SELECT COUNT(*) FROM vocab").fetchone()[0]
    due = en.db.execute("SELECT COUNT(*) FROM vocab WHERE due<=?", (today,)).fetchone()[0]
    return _w(ctx, "shuri", due, "szókártya esedékes ma", [("Szókártya összesen", n)])


def _jarvis(ctx):
    pc = _tb(ctx, "pc", "Jarvis")
    sc, roots = pc.shortcuts(), pc.roots()
    return _w(ctx, "jarvis", len(sc), "megnyitható program",
              [("Keresési hely", len(roots)), ("Szint", "1 – megnyitás, keresés, hangerő")])


def _steve(ctx):
    co = _tb(ctx, "coder", "Steve")
    return _w(ctx, "steve", len(co.scripts()), "szkript a munkamappában",
              [("Saját eszköz", len(co.custom_tools())), ("Futtatás", "csak jóváhagyással")])


def _atlas(ctx):
    tr = _tb(ctx, "trends", "Atlas")
    t = tr.topics()
    return _w(ctx, "atlas", len(t), "követett téma", [(x, "") for x in t[:3]], "" if t else "még nincs követett téma")


def _docops(ctx):
    kb = _tb(ctx, "kbase", "DocOps")
    cs = kb.collections()
    ocr = getattr(ctx.alfred.toolbox, "ocr", None)
    rows = [(c["name"], f"{c['docs']} dok.") for c in cs[:3]]
    try:
        rows.append(("OCR", "elérhető" if ocr is not None and ocr.available() else "nincs"))
    except Exception:
        rows.append(("OCR", "nincs"))
    return _w(ctx, "docops", len(cs), "tudástár-gyűjtemény", rows)


def _mimir(ctx):
    m = _tb(ctx, "mimir", "Mímir")
    rows = [(r[0][:50], r[1]) for r in m.db.execute("SELECT title, category FROM mimir_items ORDER BY id DESC LIMIT 3")]
    n = m.db.execute("SELECT COUNT(*) FROM mimir_items").fetchone()[0]
    return _w(ctx, "mimir", n, "bejegyzés a nagy tudástárban", rows or [("Mentés", "„tudástárba vele”")])


def _sentinel(ctx):
    st = ctx.alfred.store
    ok, bad = st.audit_verify()
    n = st.db.execute("SELECT COUNT(*) FROM audit").fetchone()[0]
    return _w(ctx, "sentinel", "ép" if ok else "SÉRÜLT", "napló hash-lánca",
              [("Naplóbejegyzés", n), ("Olvasás mód", _yn(ctx.alfred.read_only()))],
              "" if ok else f"a napló hash-lánca a(z) #{bad} bejegyzésnél sérült")


def _scout(ctx):
    sc = _tb(ctx, "scout", "Scout")
    ws = sc.watches()
    from urllib.parse import urlsplit
    rows = [(w.get("label") or urlsplit(w["url"]).hostname or w["url"], ("változott " + w["changed"][:10]) if w.get("changed") else "")
            for w in ws[:3]]
    return _w(ctx, "scout", len(ws), "figyelt oldal", rows)


def _ultron(ctx):
    ul = _tb(ctx, "ultron", "Ultron")
    ws = ul.watch()
    bad = [w for w in ws if w.get("level") != "ok"]
    return _w(ctx, "ultron", len(bad), "figyelmeztetés", [(w.get("area", ""), w.get("text", "")[:60]) for w in (bad or ws)[:3]])


def _jerome(ctx):
    j = _tb(ctx, "jerome", "Jerome")
    r = j.radios()
    has = os.path.isdir(j.music_dir())
    return _w(ctx, "jerome", len(r), "rádió a listán", [("Zenemappa", "megvan" if has else "nincs")],
              "" if has or r else "nincs zenemappa és rádió (Gépház → jerome.music_dir)")


def _herald(ctx):
    v = _tb(ctx, "voice", "Herald")
    s = v.status()
    ready = int(bool(s["stt"])) + int(bool(s["tts"]))
    return _w(ctx, "herald", f"{ready}/2", "hangmodul kész",
              [("Beszédfelismerés", s["model"] or "nincs telepítve"), ("Felolvasás", s["voice"] or "nincs telepítve")],
              "" if ready == 2 else "a hang nincs teljesen telepítve (menu.cmd → Hang telepítése)")


def _thor(ctx):
    ig = _tb(ctx, "ideas", "Thor")
    by = ig.counts()
    rows = [(r[0][:50], r[1]) for r in ig.db.execute(
        "SELECT text, status FROM ideas WHERE status NOT IN ('elvetve','kész') ORDER BY id DESC LIMIT 3")]
    n = sum(v for k, v in by.items() if k not in ("elvetve", "kész"))
    return _w(ctx, "thor", n, "nyitott ötlet", rows or [("Új ötlet", "„ötlet: …”")])


def _watcher(aid):
    def fetch(ctx):
        wt = _tb(ctx, "watch", "A figyelő")
        st = wt.status(aid)
        rows = [("Utolsó futás", (st["last"] or "még nem")[:16].replace("T", " ")), ("Ütem", f"{st['interval']} perc")]
        if st["text"]:
            rows.append(("Legutóbb", st["text"][:60]))
        lim = st["reason"] if st["state"] in ("limited", "paused", "error") else ""
        return _w(ctx, aid, st["open_cards"], "kártya a Rád vár sorban", rows, lim)
    return fetch


def _never(ctx):                      # alvó vagy „hamarosan” csempe: a hub nem hívja meg
    raise TileLimited("nincs adat")


SPEC = (   # id, cím, angol cím, ügynök, frissítés (mp), fetch
    ("w-pepper", "Levelek", "Mail", "pepper", 60, _pepper),
    ("w-archivum", "Emlékezet", "Memory", "archivum", 120, _archivum),
    ("w-rose", "Kutatások", "Research", "rose", 120, _rose),
    ("w-szerkeszto", "Szövegcsiszoló", "Text polish", "szerkeszto", 120, _activity_only("szerkeszto", "csiszolás (24 óra)")),
    ("w-oracle", "Külső AI", "External AI", "oracle", 300, _oracle),
    ("w-hulk", "Mentés", "Backup", "hulk", 300, _hulk),
    ("w-stark", "Irodai fájlok", "Office files", "stark", 120, _stark),
    ("w-zeus", "Ügyfelek", "Clients", "zeus", 120, _zeus),
    ("w-athena", "Számlák", "Invoices", "athena", 120, _athena),
    ("w-hawkeye", "Beszerzés", "Purchasing", "hawkeye", 120, _hawkeye),
    ("w-rocket", "Költés", "Spend", "rocket", 300, _rocket),
    ("w-shuri", "Angol", "English", "shuri", 300, _shuri),
    ("w-jarvis", "PC-vezérlés", "PC control", "jarvis", 300, _jarvis),
    ("w-steve", "Kód", "Code", "steve", 120, _steve),
    ("w-atlas", "Trendek", "Trends", "atlas", 300, _atlas),
    ("w-spectre", "ÁSZF-ellenőrzés", "Terms check", "spectre", 300, _activity_only("spectre", "ellenőrzés (24 óra)")),
    ("w-docops", "Tudástár", "Knowledge base", "docops", 300, _docops),
    ("w-mimir", "Nagy tudástár", "Big knowledge base", "mimir", 120, _mimir),
    ("w-sentinel", "Biztonság", "Security", "sentinel", 120, _sentinel),
    ("w-scout", "Figyelt oldalak", "Watched pages", "scout", 120, _scout),
    ("w-ultron", "Felügyelet", "Supervision", "ultron", 60, _ultron),
    ("w-jerome", "Zene", "Music", "jerome", 300, _jerome),
    ("w-herald", "Hang", "Voice", "herald", 300, _herald),
    ("w-thor", "Ötletek", "Ideas", "thor", 120, _thor),
)


def agent_tiles() -> list:
    out = [Tile(i, t, te, ag, "helyi", r, f, ("1x1", "2x1"), "1x1", on=False) for i, t, te, ag, r, f in SPEC]
    out += [Tile(i, t, te, ag, "helyi", 120, _watcher(ag), ("1x1", "2x1"), "1x1", on=False) for i, t, te, ag in WATCH_TILES]
    for aid, (name, t, te, col) in FUTURE.items():
        out.append(Tile("w-" + aid, t, te, aid, "helyi", 300, _never, ("1x1",), "1x1", on=False, sleep_reason=SOON,
                        agent_label=name, agent_color=col))
    return out
