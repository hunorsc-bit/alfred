"""7.0-A: csempe-keret az Áttekintéshez.

Egy csempe = egy szerződés: azonosító, cím (hu/en), gazda-ügynök, forrás (helyi / nyilvános / fiókos),
frissítési idő, megengedett méretek és egy `fetch(ctx)` függvény, amely az adatot adja.

Állapotok (valósak, nincs hamis adat):
  ok        KÉSZ        – van friss adat
  limited   KORLÁTOZVA  – a csempe fut, de hiányzik valami (nincs beállítva, nincs adat) – az ok a `reason`-ben
  sleeping  ALSZIK      – a gazda-ügynök alszik: a csempe nem kér le semmit
  error     HIBA        – a lekérés kivételt dobott; a többi csempét nem érinti

A `TileHub` gyorsítótáraz (csempénként `refresh` másodpercig, hibánál rövidebben), és kezeli
az elrendezést (sorrend, méret, be/ki), amely a gépen, a `ui.tiles` beállításban él.
"""

import json
import os
import threading
import time
from dataclasses import dataclass, field
from typing import Callable

from .roster import BY_ID

SOURCES = ("helyi", "nyilvános", "fiókos")
SIZES = ("1x1", "2x1", "2x2")
STATES = {"ok": "KÉSZ", "limited": "KORLÁTOZVA", "sleeping": "ALSZIK", "error": "HIBA"}
ERROR_RETRY_S = 30


class TileLimited(Exception):
    """A csempe működik, de csak korlátozottan: `reason` mondja meg, miért; `data` lehet részleges adat."""

    def __init__(self, reason: str, data=None):
        super().__init__(reason)
        self.reason, self.data = reason, data


@dataclass
class Tile:
    id: str
    title: str
    title_en: str
    agent: str                      # gazda-ügynök (roster azonosító)
    source: str                     # helyi | nyilvános | fiókos
    refresh: int                    # másodperc
    fetch: Callable                 # fetch(ctx) -> dict; TileLimited = korlátozott; más kivétel = hiba
    sizes: tuple = ("1x1",)
    size: str = "1x1"               # alapméret
    on: bool = True                 # alapból látszik-e
    sleep_reason: str = ""          # saját alvás (pl. még nincs megvalósítva) – a gazda alvásán túl
    agent_label: str = ""           # UI-80: a rosterben még nem szereplő (9.x) ügynök neve és színe
    agent_color: str = ""

    def __post_init__(self):
        if self.source not in SOURCES:
            raise ValueError(f"{self.id}: ismeretlen forrás: {self.source}")
        if not self.sizes or any(s not in SIZES for s in self.sizes) or self.size not in self.sizes:
            raise ValueError(f"{self.id}: érvénytelen méret")
        if self.refresh < 5:
            raise ValueError(f"{self.id}: a frissítés legalább 5 másodperc")

    def asleep(self) -> str:
        """Az alvás oka, vagy üres szöveg, ha a csempe ébren van."""
        if self.sleep_reason:
            return self.sleep_reason
        ag = BY_ID.get(self.agent)
        if ag is not None and not ag.active:
            return f"{ag.team} alszik: {ag.sleep_reason}" if ag.sleep_reason else f"{ag.team} alszik"
        return ""

    def meta(self) -> dict:
        ag = BY_ID.get(self.agent)
        return {"id": self.id, "title": self.title, "title_en": self.title_en, "agent": self.agent,
                "agent_name": ag.team if ag else (self.agent_label or self.agent), "color": ag.color if ag else self.agent_color,
                "source": self.source, "refresh": self.refresh, "sizes": list(self.sizes), "size": self.size}


def parse_layout(raw) -> list:
    """A `ui.tiles` formátuma: [{"id": "napom", "size": "2x1", "on": true}, …] – csak alakot ellenőriz."""
    import re
    try:
        lst = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        raise ValueError("csempék: érvénytelen formátum")
    if lst in (None, ""):
        return []
    if not isinstance(lst, list) or len(lst) > 60:
        raise ValueError("csempék: érvénytelen formátum")
    out, seen = [], set()
    for x in lst:
        if not isinstance(x, dict):
            raise ValueError("csempék: érvénytelen elem")
        tid = str(x.get("id") or "")
        if not re.fullmatch(r"[a-z0-9_-]{1,30}", tid):
            raise ValueError("csempék: érvénytelen azonosító")
        if tid in seen:
            raise ValueError("csempék: ismétlődő azonosító: " + tid)
        seen.add(tid)
        size = str(x.get("size") or "")
        if size and size not in SIZES:
            raise ValueError("csempék: érvénytelen méret: " + size)
        on = x.get("on", True)
        if not isinstance(on, bool):
            raise ValueError("csempék: az „on” igaz/hamis")
        out.append({"id": tid, "size": size, "on": on})
    return out


class TileHub:
    def __init__(self, ctx, tiles=None, settings=None, clock=time.monotonic):
        self.ctx, self._settings, self.clock = ctx, settings, clock      # settings: Settings vagy azt adó függvény
        self.tiles = {}
        self.cache = {}
        self.lock = threading.Lock()
        for t in (tiles if tiles is not None else default_tiles()):
            self.add(t)

    def add(self, tile: Tile):
        if tile.id in self.tiles:
            raise ValueError("ismétlődő csempe: " + tile.id)
        self.tiles[tile.id] = tile

    @property
    def settings(self):
        return self._settings() if callable(self._settings) else self._settings

    # ---- elrendezés
    def _saved(self) -> list:
        if self.settings is None:
            return []
        try:
            return parse_layout(self.settings.get("ui.tiles"))
        except Exception:
            return []

    def layout(self) -> list:
        """A mentett elrendezés a valós csempékre igazítva: ismeretlen elem kiesik, új csempe a végére kerül,
        a csempén nem megengedett méret az alapméretre áll vissza."""
        out, seen = [], set()
        for x in self._saved():
            t = self.tiles.get(x["id"])
            if t is None or t.id in seen:
                continue
            seen.add(t.id)
            out.append({"id": t.id, "size": x["size"] if x["size"] in t.sizes else t.size, "on": x["on"]})
        for t in self.tiles.values():
            if t.id not in seen:
                out.append({"id": t.id, "size": t.size, "on": t.on})
        return out

    def save_layout(self, raw) -> list:
        if self.settings is None:
            raise ValueError("a beállítások nem érhetők el")
        lst = parse_layout(raw)
        for x in lst:
            t = self.tiles.get(x["id"])
            if t is None:
                raise ValueError("ismeretlen csempe: " + x["id"])
            if x["size"] and x["size"] not in t.sizes:
                raise ValueError(f"{t.id}: ez a méret nem megengedett: {x['size']}")
        self.settings.set("ui.tiles", json.dumps(lst, ensure_ascii=False))
        return self.layout()

    # ---- adat
    def one(self, tid: str, force: bool = False) -> dict:
        t = self.tiles.get(tid)
        if t is None:
            raise KeyError(tid)
        why = t.asleep()
        if why:
            return self._out(t, "sleeping", why, None, None)
        now = self.clock()
        with self.lock:
            c = self.cache.get(tid)
        if c and not force:
            ttl = ERROR_RETRY_S if c["state"] in ("error", "limited") else t.refresh   # a KORLÁTOZOTT hamar újrapróbál
            if now - c["at"] < ttl:
                return self._out(t, c["state"], c["reason"], c["data"], now - c["at"])
        try:
            data, state, reason = t.fetch(self.ctx), "ok", ""
            if not isinstance(data, dict):
                raise TypeError("a csempe adata nem szótár")
        except TileLimited as e:
            data, state, reason = e.data, "limited", str(e.reason)[:200]
        except Exception as e:                       # hibaelszigetelés: csak ez a csempe lesz HIBA
            data, state, reason = None, "error", (type(e).__name__ + ": " + str(e))[:200]
        with self.lock:
            self.cache[tid] = {"at": now, "state": state, "reason": reason, "data": data}
        return self._out(t, state, reason, data, 0.0)

    def _out(self, t: Tile, state, reason, data, age):
        return {"id": t.id, "state": state, "label": STATES[state], "reason": reason, "data": data,
                "age_s": None if age is None else int(age), "refresh": t.refresh}

    def cached_state(self, tid: str):
        t = self.tiles[tid]
        if t.asleep():
            return "sleeping"
        with self.lock:
            c = self.cache.get(tid)
        return c["state"] if c else None

    def list_view(self) -> dict:
        tiles = []
        for t in self.tiles.values():
            m = t.meta()
            m["state"] = self.cached_state(t.id)
            tiles.append(m)
        return {"tiles": tiles, "layout": self.layout(), "states": STATES, "sources": list(SOURCES), "sizes": list(SIZES),
                "agents": agent_list()}


def agent_list() -> list:
    """UI-80 Widgetek fül: az ügynökök a roster sorrendjében, valós állapottal; a végén a 9.x „hamarosan” figyelői."""
    from .roster import ROSTER
    from .tiles80 import FUTURE, SOON
    out = [{"id": a.id, "name": a.team, "func": a.func, "color": a.color, "role": a.role,
            "state": "ok" if a.active else "sleeping", "reason": "" if a.active else (a.sleep_reason or "alszik")} for a in ROSTER]
    out += [{"id": k, "name": n, "func": f, "color": c, "role": f, "state": "soon", "reason": SOON} for k, (n, f, _fe, c) in FUTURE.items()]
    return out


# ---------------------------------------------------------------- az első csempék (meglévő adatra épülnek)

_OV = {"at": -1e9, "ctx": None, "data": None}
_OV_LOCK = threading.Lock()


def _overview(ctx):
    """Az áttekintő adat – egy oldalbetöltés csempéi (2 mp-en belül) egyszer számolják."""
    with _OV_LOCK:
        if _OV["ctx"] is ctx and time.monotonic() - _OV["at"] < 2.0:
            return _OV["data"]
    d = ctx.dash.overview(ctx.state())
    with _OV_LOCK:
        _OV.update(at=time.monotonic(), ctx=ctx, data=d)
    return d


_ITEM_KEYS = ("id", "type", "title", "due", "time", "bucket")


def _items(o, pred, n):
    return [{k: i.get(k) for k in _ITEM_KEYS} for i in (o.get("items") or []) if pred(i)][:n]


def _open_tasks(o) -> list:
    """UI-80 F5: a teendőszám EGY forrása – mára esedékes és lejárt teendők (a Napom és a Teendők csempe is ezt mutatja)."""
    return _items(o, lambda i: i.get("type") == "task" and i.get("bucket") in ("today", "overdue"), 50)


def _napom(ctx):
    o = _overview(ctx)
    c = o.get("counts") or {}
    t = _open_tasks(o)
    return {"counts": {k: c.get(k, 0) for k in ("overdue", "today", "today_done", "upcoming")},
            "items": _items(o, lambda i: i.get("bucket") in ("overdue", "today"), 6),
            "tasks": {"n": len(t), "overdue": sum(1 for i in t if i["bucket"] == "overdue")},
            "date_label": o.get("date_label", ""), "greeting": o.get("greeting", ""), "life": _journal_line(ctx)}


def _life(ctx):
    lf = getattr(ctx.alfred.toolbox, "lifestyle", None)
    if lf is None:
        raise TileLimited("a szokás- és naplótároló (Hercules) nincs bekötve")
    return lf


def _journal_line(ctx):
    """A Napom-csempe napló-sora: csak számok, szöveg nem (a főoldal kijelzőn is látszhat)."""
    lf = getattr(ctx.alfred.toolbox, "lifestyle", None)
    if lf is None:
        return None
    try:
        hs = lf.habits()
        return {"journal_today": len(lf.journal_day()), "mood": lf.mood_today(),
                "habits": len(hs), "habits_done": sum(1 for h in hs if h["done_today"])}
    except Exception:
        return None


def _otletek(ctx):
    ig = getattr(ctx.alfred.toolbox, "ideas", None)
    if ig is None:
        raise TileLimited("az ötletnapló (Thor) nincs bekötve")
    by = ig.counts()
    return {"open": sum(v for k, v in by.items() if k not in ("elvetve", "kész")), "by": by,
            "items": [{"id": r["id"], "text": r["text"][:80], "status": r["status"], "tags": r["tags"][:3]} for r in ig.list(n=4)]}


def _szokasok(ctx):
    hs = _life(ctx).habits()
    hs.sort(key=lambda h: (h["done_today"], -h["streak"]))           # a még hátralévők elöl
    return {"habits": [{k: h[k] for k in ("name", "done_today", "streak", "unit", "week", "per_week")} for h in hs[:6]],
            "total": len(hs), "done": sum(1 for h in hs if h["done_today"]),
            "best": max((h["streak"] for h in hs), default=0)}


def _naplo(ctx):
    lf = _life(ctx)
    last = lf.journal_recent(1)
    return {"today": len(lf.journal_day()), "total": lf.journal_count(), "last_day": last[0]["day"] if last else "",
            "onthisday": len(lf.on_this_day()), "mood": lf.mood_today(), "mood7": [d["avg"] for d in lf.mood_days(7)]}


def _naptar(ctx):
    o = _overview(ctx)
    return {"week": o.get("week") or [], "date_label": o.get("date_label", ""),
            "items": _items(o, lambda i: i.get("bucket") == "today" and i.get("type") not in ("task", "reminder"), 4)}


def _teendok(ctx):
    o = _overview(ctx)
    t = _open_tasks(o)
    return {"n": len(t), "overdue": sum(1 for i in t if i["bucket"] == "overdue"), "items": t[:4]}


def _emlekeztetok(ctx):
    o = _overview(ctx)
    r = _items(o, lambda i: i.get("type") == "reminder" and i.get("bucket") != "done", 200)
    r.sort(key=lambda i: i.get("due") or "9")
    return {"n": len(r), "items": r[:3]}


def _radvar(ctx):
    st = ctx.state()
    c = _overview(ctx).get("counts") or {}
    return {"pending": bool(st.get("pending")), "pending_summary": st.get("pending_summary", ""),
            "overdue": c.get("overdue", 0), "today": c.get("today", 0)}


def _ugynokok(ctx):
    """Összesítő + „Ügynökök most” (UI-80 F5): ki dolgozik épp – a futó kérésből, kitalált haladás nélkül."""
    from .ui80_agents import AGENTS80, _now
    d = dict(ctx.team().summary())
    names = {a["id"]: a["name"] for a in AGENTS80}
    d["now"] = [{"id": k, "name": names.get(k, k), "title": v["title"], "since": v["since"]} for k, v in _now(ctx.alfred).items()]
    return d


def _levelek(ctx):
    """Levelek (Quicksilver, UI-80 F5): a levélfigyelő a 9.x-ben készül – addig csak a postafiók valós állapota."""
    m = getattr(ctx.alfred.toolbox, "mail", None)
    ok = bool(m is not None and _safe_call(m.configured))
    if not ok:
        raise TileLimited("nincs bekötött postafiók (Gépház → Integrációk)", {"configured": False})
    raise TileLimited("a levélfigyelő (Quicksilver) hamarosan – addig a Levelezés oldalon olvashatsz", {"configured": True})


def _figyelok(ctx):
    """Figyelők (Forge, UI-80 F5): a 10 állandó ügynök frissessége a valós ütemezésből."""
    from .ui80_agents import watchers
    return {"items": watchers(ctx.alfred)}


def _safe_call(fn, default=False):
    try:
        return fn()
    except Exception:
        return default


def _idojaras(ctx):
    w = ctx.weather()
    if not ctx.alfred.read_only():
        w.kick()
    v = w.view()
    if not v.get("configured"):
        raise TileLimited("nincs beállítva város", v)
    if not v.get("ok"):
        raise TileLimited(v.get("error") or ("lekérés folyamatban" if v.get("refreshing") else "még nincs időjárás-adat"), v)
    return v


def _kihivni(ctx):
    fu = getattr(ctx.alfred.toolbox, "fury", None)
    if fu is None:
        raise TileLimited("a kapcsolat-tároló (Fury) nincs bekötve")
    d, b = fu.due(), fu.birthdays(14)
    return {"contacts": len(fu.contacts()), "due": [{k: x[k] for k in ("name", "since", "never")} for x in d[:4]], "n_due": len(d),
            "birthdays": [{k: x[k] for k in ("name", "date", "in_days", "age")} for x in b[:3]]}


def _hirterkep(ctx):
    """7.0-B5: Hírtérkép-mini – a 6.3 hírtérkép adatából (24 óra) a 3 leggyakoribb helyszín, mindhez a legtöbbet írt cím.
    Nem tölt le semmit: a már betöltött hírekből számol (a letöltés a Hírek oldalon, jóváhagyással)."""
    ns = getattr(ctx.alfred.toolbox, "news", None)
    if ns is None:
        raise TileLimited("a hírolvasó (Sherlock) nincs bekötve")
    from .newsintel import NewsIntel
    v = NewsIntel(ns).view(24)
    items = {i["id"]: i for i in v["items"]}
    cats = {c["id"]: c for c in v["cats"]}
    top = []
    for p in v["places"][:3]:
        its = sorted((i for i in items.values() if p["id"] in i["places"]), key=lambda i: (-(i.get("coverage") or 1), i.get("age_min") or 0))
        h = its[0] if its else {}
        c = cats.get(p["top"], {})
        top.append({"id": p["id"], "name": p["name"], "country": p["country"], "hu": p["hu"], "n": p["n"],
                    "cat": c.get("label", ""), "color": c.get("color", "#888"),
                    "title": h.get("title", ""), "link": h.get("link", ""), "source": h.get("source", "")})
    out = {"top": top, "items": len(items), "placed": v["placed"], "places": len(v["places"]),
           "cats": [{k: c[k] for k in ("id", "label", "color", "n")} for c in v["cats"] if c["n"]][:4]}
    if not items:
        raise TileLimited("még nincs betöltött hír", out)
    if not top:
        raise TileLimited("a mai hírek nem köthetők helyszínhez", out)
    return out


FX_TILE = ("EUR", "USD", "CHF")


def _arfolyam(ctx):
    """7.0-B4: MNB-árfolyam 30 napos trenddel (9.0-tól Falcon, előtte Gecko). Csak a helyben tárolt sorból rajzol; a hiányt háttérben pótolja."""
    fx = getattr(ctx.alfred.toolbox, "fx", None)
    if fx is None:
        raise TileLimited("az árfolyam-modul nincs bekötve")
    sget = getattr(ctx.alfred, "_sget", lambda k: "")
    offline = sget("world.offline") == "1"
    if not offline and not ctx.alfred.read_only():
        fx.kick(FX_TILE)
    rows, last = [], ""
    for c in FX_TILE:
        s = fx.series(c, 30)
        if not s:
            continue
        a, b = s[0][1], s[-1][1]
        prev = s[-2][1] if len(s) > 1 else b
        rows.append({"curr": c, "rate": round(float(b), 2), "day": s[-1][0],
                     "d1": round(float((b - prev) / prev * 100), 2) if prev else 0.0,
                     "d30": round(float((b - a) / a * 100), 2) if a else 0.0,
                     "series": [round(float(r), 3) for _, r in s]})
        last = max(last, s[-1][0])
    today = fx.clock().date()
    out = {"rows": rows, "last": last, "source": "MNB", "refreshing": bool(fx.running)}
    if not rows:
        raise TileLimited("offline mód, nincs tárolt árfolyam (Gépház → world.offline)" if offline else
                          ("lekérés folyamatban" if fx.running else (fx.range_err or "még nincs árfolyam-adat")), out)
    from datetime import date as _date
    old = (today - _date.fromisoformat(last)).days > 4
    if offline:
        raise TileLimited(f"offline mód – utolsó adat: {last}", out)
    if old:
        raise TileLimited(f"{fx.range_err or 'nem frissült'} – utolsó adat: {last}", out)
    return out


def _idojaras_plusz(ctx):
    sm = getattr(ctx.alfred.toolbox, "storm", None)
    if sm is None:
        raise TileLimited("az időjárás-ügynök (Storm) nincs bekötve")
    if not ctx.alfred.read_only():
        sm.kick()
    t = sm.tile()
    if not t.get("configured"):
        raise TileLimited("nincs beállítva város (Gépház → weather.city, vagy az Időjárás csempe ceruzája)", t)
    if not t.get("ok"):
        raise TileLimited("lekérés folyamatban" if t.get("refreshing") else
                          ("offline mód, nincs tárolt adat" if not sm.allowed() else "még nincs előrejelzés"), t)
    if not sm.allowed():
        raise TileLimited("offline mód – tárolt adat", t)
    return t


def _gep(ctx):
    s = ctx.tele.snapshot()
    n = s.get("now") or {}
    mem = n.get("mem") or {}
    ram = None
    if mem.get("total"):
        ram = round((1 - mem.get("available", 0) / mem["total"]) * 100, 1)
    b = ctx.state().get("banner") or {}
    out = {"level": b.get("level"), "why": b.get("why", ""), "model": b.get("model"),
           "temp": b.get("temp") if b.get("temp") is not None else n.get("temp"),
           "ram_free_gb": b.get("ram_free_gb"), "ram_total_gb": b.get("ram_total_gb"),
           "cpu": n.get("cpu"), "ram_pct": ram, "load_pct": n.get("load_pct"), "disk": n.get("disk") or {},
           "uptime_s": n.get("uptime_s"), "series": {"cpu": (s.get("series") or {}).get("cpu", [])[-30:]}}
    if not b and out["cpu"] is None and ram is None:
        raise TileLimited("ezen a gépen nincs olvasható mérőszám", out)
    return out


def _hirek(ctx):
    n = ctx.dash.news()
    if not n:
        raise TileLimited("a hírolvasó (Sherlock) nincs bekötve")
    items = n.get("top") or []
    st = n.get("status") or {}
    out = {"items": [{k: x.get(k) for k in ("id", "title", "link", "source", "ago", "coverage")} for x in items[:5]],
           "status": {k: st.get(k) for k in ("feeds", "ok", "failed", "last_age", "items", "following")}}
    if not items:
        raise TileLimited("még nincs betöltött hír", out)
    return out


def _piac(ctx):
    """7.1-C3: Piac – a figyelőlista nyilvános árai (Gecko). A tárolt adatot mutatja, a frissítést háttérben kéri."""
    mk = getattr(ctx.alfred.toolbox, "market", None)
    if mk is None:
        raise TileLimited("a piaci modul nincs bekötve")
    if not ctx.alfred.read_only():
        mk.kick()
    rows = mk.rows()
    out = {"rows": rows, "err": mk.err, "refreshing": bool(mk.running)}
    if not rows:
        raise TileLimited("üres a figyelőlista", out)
    if mk.offline():
        raise TileLimited("offline – tárolt árak", out)
    if all(r.get("price") is None for r in rows):
        raise TileLimited("lekérés folyamatban" if mk.running else (mk.err or "még nincs ár"), out)
    if any(r.get("price") is not None and r["age_min"] > 60 for r in rows):
        raise TileLimited(mk.err or "az árak egy óránál régebbiek", out)
    return out


def _olvasolista(ctx):
    """7.1-C1: Olvasólista – a saját RSS-csatornák legújabb tételei (Vision), a már letöltöttekből; hálózat nincs."""
    rd = getattr(ctx.alfred.toolbox, "reading", None)
    if rd is None:
        raise TileLimited("az olvasólista nincs bekötve")
    out = rd.tile()
    if not out["feeds"]:
        raise TileLimited("még nincs saját csatornád", out)
    if not out["items"]:
        raise TileLimited("még nincs letöltött tétel – a hírfrissítés hozza", out)
    return out


def _backup_age_days(ul):
    d = getattr(ul, "backup_dir", "") if ul else ""
    try:
        fs = sorted(f for f in os.listdir(d) if f.startswith("alfred-") and f.endswith(".db")) if d else []
    except OSError:
        return None
    if not fs:
        return -1
    return max(0, int((time.time() - os.path.getmtime(os.path.join(d, fs[-1]))) // 86400))


def _hatter(ctx):
    """Háttérmunkák (7.0-A5): a Forge ütemezett feladatai és az Ultron felügyelet – csak olvas."""
    tb = ctx.alfred.toolbox
    fg, ul = getattr(tb, "forge", None), getattr(tb, "ultron", None)
    sget = getattr(ctx.alfred, "_sget", lambda k: "")
    if fg is None and ul is None:
        raise TileLimited("a háttérmunkák (Forge, Ultron) nincsenek bekötve")
    jobs = fg.jobs() if fg is not None else []
    keep = ("name", "tool", "sched_text", "enabled", "next_run", "last_run", "last_ok")
    failed = [j for j in jobs if j.get("enabled") and j.get("last_run") and j.get("last_ok") == 0]
    nxt = [j for j in jobs if j.get("enabled") and j not in failed]
    out = {"jobs": [{k: j.get(k) for k in keep} for j in (failed + nxt)[:4]],
           "counts": {"all": len(jobs), "enabled": sum(1 for j in jobs if j.get("enabled")), "failed": len(failed),
                      "paused": sum(1 for j in jobs if not j.get("enabled"))},
           "forge_on": fg is not None and sget("forge.enabled") != "0",
           "ultron_on": ul is not None and sget("ultron.enabled") != "0",
           "backup_days": _backup_age_days(ul)}
    if fg is not None and sget("forge.enabled") == "0":
        raise TileLimited("az ütemező ki van kapcsolva (Gépház → forge.enabled)", out)
    return out


def _feladattabla(ctx):
    """Feladattábla (7.1-C5): Ütemezve / Fut / Jóváhagyásra vár / Kész – a Forge valós adataiból, csak olvas."""
    from .jobboard import board
    fg = getattr(ctx.alfred.toolbox, "forge", None)
    if fg is None:
        raise TileLimited("az ütemező (Forge) nincs bekötve")
    return board(fg, getattr(ctx.alfred, "pending", None), limit=4)


def _todoist(ctx):
    """7.2-D4: Todoist (Friday) – a meglévő integráció szinkronizált feladatai, csak olvas (hálózat itt nincs)."""
    ig = getattr(ctx.alfred.toolbox, "integrations", None)
    if ig is None:
        raise TileLimited("az integrációk nincsenek bekötve")
    row = _safe_call(lambda: ig._row("todoist"), {}) or {}
    if not row.get("enabled"):
        raise TileLimited("a Todoist nincs bekapcsolva (Gépház → Integrációk)", {"configured": False})
    today = ctx.alfred.clock().date().isoformat()
    ts = [t for t in (_safe_call(ig.tasks, []) or []) if t.get("source") == "todoist"]
    items = [{"title": t["title"], "due": (t.get("due") or "")[:10], "url": t.get("url") or ""} for t in ts]
    out = {"configured": True, "n": len(items), "overdue": sum(1 for i in items if i["due"] and i["due"] < today),
           "today": sum(1 for i in items if i["due"] == today), "items": items[:5],
           "last_sync": (row.get("last_sync") or "")[:16].replace("T", " ")}
    if not row.get("last_ok") and row.get("last_sync"):
        raise TileLimited("az utolsó szinkron nem sikerült: " + str(row.get("last_status") or "")[:80], out)
    return out


def _otthon(ctx):
    """7.2-D4: Otthon (Jarvis) – a Home Assistant figyelt entitásai a helyi hálózatról, csak olvasva."""
    ha = getattr(ctx.alfred.toolbox, "homeassist", None)
    if ha is None:
        raise TileLimited("a Home Assistant nincs bekötve")
    st, why = ha.state()
    if st == "ALSZIK" or not ha.configured():
        raise TileLimited(why, {"configured": False})
    if not ha.entities():
        raise TileLimited("nincs figyelt entitás (Gépház → Integrációk → Home Assistant)", {"configured": True, "items": []})
    rows = ha.summary()
    out = {"configured": True, "items": [{k: r.get(k, "") for k in ("name", "state", "unit", "error")} for r in rows]}
    bad = [r for r in rows if r.get("error")]
    if bad and len(bad) == len(rows):
        raise TileLimited(bad[0]["error"], out)
    return out


MODULE_TILES = {}                   # M2: a modulok csempéi (id -> Tile); eltávolításkor a modulkezelő kiveszi


def default_tiles() -> list:
    """Alapsorrend (UI-80 F5, terv 6.6): Rád vár 2×2, Ügynökök most 2×1, Napom, Időjárás, Árfolyam, Levelek, Figyelők 2×1,
    majd a gépállapot és a hírek (UI-80 élő alapcsempék), utána a többi; a végén az ügynök-widgetek (tiles80), alapból kikapcsolva."""
    from .tiles80 import agent_tiles
    return [
        Tile("radvar", "Rád vár", "Waiting for you", "alfred", "helyi", 15, _radvar, ("1x1", "2x1", "2x2"), "2x2"),
        Tile("ugynokok", "Ügynökök most", "Agents now", "alfred", "helyi", 60, _ugynokok, ("1x1", "2x1"), "2x1"),
        Tile("napom", "Napom", "My day", "friday", "helyi", 60, _napom, ("1x1", "2x1", "2x2"), "1x1"),
        Tile("idojaras", "Időjárás", "Weather", "alfred", "nyilvános", 300, _idojaras, ("1x1", "2x1")),
        Tile("arfolyam", "Árfolyam", "Exchange rates", "falcon", "nyilvános", 600, _arfolyam, ("1x1", "2x1"), "1x1"),
        Tile("levelek", "Levelek", "Mail", "pepper", "fiókos", 60, _levelek, ("1x1", "2x1")),   # Quicksilver (levélfigyelő) még nincs: addig Pepperé
        Tile("figyelok", "Figyelők", "Watchers", "forge", "helyi", 60, _figyelok, ("2x1", "1x1"), "2x1"),
        Tile("gep", "Gép állapota", "Machine status", "banner", "helyi", 10, _gep, ("1x1", "2x1")),
        Tile("hirek", "Hírek", "News", "sherlock", "nyilvános", 300, _hirek, ("1x1", "2x1", "2x2"), "2x1"),
        Tile("naptar", "Naptár", "Calendar", "chronos", "helyi", 120, _naptar, ("1x1", "2x1"), on=False),
        Tile("idojarasplusz", "Időjárás+", "Weather+", "storm", "nyilvános", 300, _idojaras_plusz, ("2x1", "2x2"), "2x1", on=False),
        Tile("teendok", "Teendők ma", "Tasks today", "friday", "helyi", 30, _teendok, ("1x1", "2x1"), on=False),
        Tile("emlekeztetok", "Emlékeztetők", "Reminders", "chronos", "helyi", 30, _emlekeztetok, ("1x1", "2x1"), on=False),
        Tile("szokasok", "Szokások", "Habits", "hercules", "helyi", 60, _szokasok, ("1x1", "2x1"), on=False),
        Tile("naplo", "Napló", "Journal", "hercules", "helyi", 60, _naplo, ("1x1", "2x1"), on=False),
        Tile("otletek", "Ötletek", "Ideas", "thor", "helyi", 60, _otletek, ("1x1", "2x1"), on=False),
        Tile("kihivni", "Ki kell hívni", "Who to call", "fury", "helyi", 60, _kihivni, ("1x1", "2x1"), on=False),
        Tile("hatter", "Háttérmunkák", "Background jobs", "forge", "helyi", 60, _hatter, ("1x1", "2x1"), on=False),
        Tile("feladattabla", "Feladattábla", "Job board", "forge", "helyi", 30, _feladattabla, ("2x1", "2x2"), "2x2", on=False),
        Tile("piac", "Piac", "Markets", "kassza", "nyilvános", 300, _piac, ("1x1", "2x1"), "2x1", on=False),
        Tile("olvasolista", "Olvasólista", "Reading list", "sherlock", "nyilvános", 300, _olvasolista, ("1x1", "2x1", "2x2"), "2x1", on=False),
        Tile("hirterkep", "Hírtérkép", "News map", "sherlock", "nyilvános", 300, _hirterkep, ("1x1", "2x1"), "2x1", on=False),
        Tile("todoist", "Todoist", "Todoist", "friday", "fiókos", 120, _todoist, ("1x1", "2x1"), "2x1", on=False),
        Tile("otthon", "Otthon", "Home", "jarvis", "fiókos", 60, _otthon, ("1x1", "2x1"), "2x1", on=False),
    ] + list(MODULE_TILES.values()) + agent_tiles()
