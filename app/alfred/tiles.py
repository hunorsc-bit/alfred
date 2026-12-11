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
                "agent_name": ag.team if ag else self.agent, "color": ag.color if ag else "",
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
            ttl = ERROR_RETRY_S if c["state"] == "error" else t.refresh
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
        return {"tiles": tiles, "layout": self.layout(), "states": STATES, "sources": list(SOURCES), "sizes": list(SIZES)}


# ---------------------------------------------------------------- az első csempék (meglévő adatra épülnek)

def _overview(ctx):
    return ctx.dash.overview(ctx.state())


def _napom(ctx):
    o = _overview(ctx)
    c = o.get("counts") or {}
    open_items = [i for i in o.get("items") or [] if i.get("bucket") in ("overdue", "today")]
    return {"counts": {k: c.get(k, 0) for k in ("overdue", "today", "today_done", "upcoming")},
            "items": [{k: i.get(k) for k in ("id", "type", "title", "time", "bucket")} for i in open_items[:6]],
            "week": o.get("week") or [], "date_label": o.get("date_label", "")}


def _radvar(ctx):
    st = ctx.state()
    o = _overview(ctx)
    c = o.get("counts") or {}
    return {"pending": bool(st.get("pending")), "pending_summary": st.get("pending_summary", ""),
            "overdue": c.get("overdue", 0), "today": c.get("today", 0)}


def _idojaras(ctx):
    w = ctx.weather()
    if not ctx.alfred.read_only():
        w.kick()
    v = w.view()
    if not v.get("configured"):
        raise TileLimited("nincs beállítva város (Gépház → weather.city)", v)
    if not v.get("ok"):
        raise TileLimited(v.get("error") or "még nincs időjárás-adat", v)
    return v


def _gep(ctx):
    s = ctx.tele.snapshot()
    n = s.get("now") or {}
    mem = n.get("mem") or {}
    ram = None
    if mem.get("total"):
        ram = round((1 - mem.get("available", 0) / mem["total"]) * 100, 1)
    disk = n.get("disk") or {}
    out = {"cpu": n.get("cpu"), "temp": n.get("temp"), "ram_pct": ram, "load_pct": n.get("load_pct"),
           "disk": disk, "uptime_s": n.get("uptime_s"), "series": {"cpu": (s.get("series") or {}).get("cpu", [])[-30:]}}
    if out["cpu"] is None and ram is None:
        raise TileLimited("ezen a gépen nincs olvasható mérőszám", out)
    return out


def _hirek(ctx):
    n = ctx.dash.news()
    if not n:
        raise TileLimited("a hírolvasó nincs bekötve")
    items = n.get("top") or []
    st = n.get("status") or {}
    out = {"items": [{k: x.get(k) for k in ("id", "title", "link", "portal", "ago")} for x in items[:5]],
           "status": {k: st.get(k) for k in ("feeds", "ok", "failed", "last_age", "items")}}
    if not items:
        raise TileLimited("még nincs hír (a hírek frissítése után jelenik meg)", out)
    return out


def default_tiles() -> list:
    return [
        Tile("napom", "Napom", "My day", "friday", "helyi", 60, _napom, ("1x1", "2x1", "2x2"), "2x1"),
        Tile("radvar", "Rád vár", "Waiting for you", "alfred", "helyi", 15, _radvar, ("1x1", "2x1")),
        Tile("idojaras", "Időjárás", "Weather", "alfred", "nyilvános", 300, _idojaras, ("1x1", "2x1")),
        Tile("gep", "Gép állapota", "Machine status", "banner", "helyi", 10, _gep, ("1x1", "2x1")),
        Tile("hirek", "Hírek", "News", "sherlock", "nyilvános", 300, _hirek, ("1x1", "2x1", "2x2"), "2x1"),
    ]
