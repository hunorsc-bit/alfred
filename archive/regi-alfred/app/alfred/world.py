"""Világ v1 (W3W, A33): saját, kulcs nélküli „világállapot": földrengések, természeti események, katasztrófa-riasztások.

- Forrás (mind nyilvános, kulcs nélküli, csak HTTPS GET, rögzített címek): USGS földrengések, NASA EONET, GDACS.
- Megbízhatósági címke minden tételen: honnan jön és milyen jellegű (műszeres mérés / intézményi adat / intézményi riasztás);
  a friss­ség külön (életkor). Hír-alapú tétel ebben a változatban NINCS (nem találunk ki megbízhatóságot).
- Offline mód: az utolsó sikeres lekérdezés lemezen marad („gyorsítótárból, N órája"); nincs hálózati hívás, ha tiltott.
- Nincs külső kód (World Monitor kódot nem veszünk át, A33); a térkép a felületen beágyazott, külső betöltés nélküli SVG.
- Alapból KÉZI frissítés (a felhasználó kérésére); az automatikus (`world.auto`) a Power Manager háttér-engedélyét tiszteli.
"""
import json
import os
import re
import threading
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

SOURCES = {
    "usgs": {"label": "USGS földrengések (M4.5+, 24 óra)", "kind": "Műszeres mérés", "rel": "high",
             "url": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson"},
    "eonet": {"label": "NASA EONET természeti események", "kind": "Intézményi adat", "rel": "medium",
              "url": "https://eonet.gsfc.nasa.gov/api/v3/events?status=open&limit=60"},
    "gdacs": {"label": "GDACS katasztrófa-riasztások", "kind": "Intézményi riasztás (ENSZ/EU)", "rel": "medium",
              "url": "https://www.gdacs.org/xml/rss.xml"},
}
MAX_BYTES = 3 * 1024 * 1024
MAX_ITEMS = 250
STALE_HOURS = 6
EONET_CAT = {"wildfires": "tűz", "severeStorms": "vihar", "volcanoes": "vulkán", "floods": "árvíz", "seaLakeIce": "jég",
             "earthquakes": "földrengés", "drought": "aszály", "landslides": "földcsuszamlás", "dustHaze": "porfelhő",
             "snow": "hó", "tempExtremes": "szélsőséges hőmérséklet", "manmade": "emberi eredetű", "waterColor": "vízszín"}
GDACS_TYPE = {"EQ": "földrengés", "TC": "trópusi ciklon", "FL": "árvíz", "VO": "vulkán", "DR": "aszály", "WF": "tűz"}


class WorldError(Exception):
    pass


def _default_get(url: str, timeout: float = 10.0) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Alfred/2 (+local)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:     # noqa: S310 – rögzített https címek
        data = r.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise WorldError("túl nagy válasz")
    return data


def _ok_geo(lat, lon):
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return None
    return (lat, lon) if -90 <= lat <= 90 and -180 <= lon <= 180 else None


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_usgs(raw: bytes) -> list:
    d = json.loads(raw.decode("utf-8"))
    out = []
    for f in d.get("features", []):
        p, g = f.get("properties") or {}, (f.get("geometry") or {}).get("coordinates") or []
        if len(g) < 2:
            continue
        geo = _ok_geo(g[1], g[0])
        if not geo or p.get("time") is None:
            continue
        mag = p.get("mag")
        sev = "high" if (mag or 0) >= 6 else "medium" if (mag or 0) >= 5 else "low"
        out.append({"id": "usgs:" + str(f.get("id")), "source": "usgs", "type": "földrengés",
                    "title": f"M{mag} – {p.get('place', 'ismeretlen hely')}", "lat": geo[0], "lon": geo[1],
                    "ts": _iso(datetime.fromtimestamp(p["time"] / 1000, timezone.utc)), "sev": sev,
                    "detail": f"mélység {g[2]} km" if len(g) > 2 and g[2] is not None else "",
                    "url": p.get("url") or ""})
    return out


def _centroid(coords):
    pts = []

    def walk(c):
        if c and isinstance(c[0], (int, float)):
            pts.append(c)
        else:
            for x in c:
                walk(x)
    walk(coords)
    if not pts:
        return None
    return _ok_geo(sum(p[1] for p in pts) / len(pts), sum(p[0] for p in pts) / len(pts))


def parse_eonet(raw: bytes) -> list:
    d = json.loads(raw.decode("utf-8"))
    out = []
    for e in d.get("events", []):
        geos = e.get("geometry") or []
        if not geos:
            continue
        g = geos[-1]
        geo = _centroid(g.get("coordinates"))
        if not geo:
            continue
        cat = ((e.get("categories") or [{}])[0] or {}).get("id", "")
        try:
            ts = _iso(datetime.fromisoformat(str(g.get("date", "")).replace("Z", "+00:00")))
        except ValueError:
            continue
        src = ((e.get("sources") or [{}])[0] or {}).get("url") or e.get("link") or ""
        out.append({"id": "eonet:" + str(e.get("id")), "source": "eonet", "type": EONET_CAT.get(cat, cat or "esemény"),
                    "title": str(e.get("title", ""))[:140], "lat": geo[0], "lon": geo[1], "ts": ts, "sev": "info",
                    "detail": "", "url": src})
    return out


def parse_gdacs(raw: bytes) -> list:
    if re.search(rb"<!DOCTYPE|<!ENTITY", raw, re.I):         # XML-bomba / külső entitás ellen
        raise WorldError("gyanús XML")
    root = ET.fromstring(raw)
    ns = {"gdacs": "http://www.gdacs.org", "geo": "http://www.w3.org/2003/01/geo/wgs84_pos#"}
    out = []
    for it in root.iter("item"):
        lat = it.findtext("geo:Point/geo:lat", namespaces=ns)
        lon = it.findtext("geo:Point/geo:long", namespaces=ns)
        geo = _ok_geo(lat, lon)
        if not geo:
            continue
        typ = (it.findtext("gdacs:eventtype", namespaces=ns) or "").strip()
        lvl = (it.findtext("gdacs:alertlevel", namespaces=ns) or "").strip().lower()
        sev = {"red": "high", "orange": "medium", "green": "low"}.get(lvl, "info")
        pub = (it.findtext("pubDate") or "").strip()
        try:
            from email.utils import parsedate_to_datetime
            ts = _iso(parsedate_to_datetime(pub))
        except (TypeError, ValueError):
            continue
        out.append({"id": "gdacs:" + (it.findtext("gdacs:eventid", namespaces=ns) or it.findtext("guid") or pub),
                    "source": "gdacs", "type": GDACS_TYPE.get(typ, typ.lower() or "esemény"),
                    "title": (it.findtext("title") or "")[:140], "lat": geo[0], "lon": geo[1], "ts": ts, "sev": sev,
                    "detail": ("riasztási szint: " + lvl) if lvl else "", "url": it.findtext("link") or ""})
    return out


PARSERS = {"usgs": parse_usgs, "eonet": parse_eonet, "gdacs": parse_gdacs}


class World:
    def __init__(self, cache_path=None, clock=datetime.now, http_get=None, allowed=None):
        self.cache_path, self.clock = cache_path, clock
        self.http_get = http_get or _default_get
        self.allowed = allowed or (lambda: True)           # fn() -> bool: lehet-e most hálózatot használni
        self.lock = threading.Lock()
        self.items, self.status, self.fetched = [], {}, None
        self._load()

    # ---- lemezes gyorsítótár
    def _load(self):
        if not self.cache_path or not os.path.exists(self.cache_path):
            return
        try:
            with open(self.cache_path, encoding="utf-8") as f:
                d = json.load(f)
            self.items = [i for i in d.get("items", []) if isinstance(i, dict)][:MAX_ITEMS]
            self.status = d.get("status", {})
            self.fetched = d.get("fetched")
        except (OSError, ValueError):
            pass

    def _save(self):
        if not self.cache_path:
            return
        try:
            os.makedirs(os.path.dirname(self.cache_path), exist_ok=True)
            tmp = self.cache_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"items": self.items, "status": self.status, "fetched": self.fetched}, f, ensure_ascii=False)
            os.replace(tmp, self.cache_path)
        except OSError:
            pass

    # ---- frissítés
    def refresh(self, force: bool = False) -> dict:
        """Forrásonként független lekérdezés; egy hiba nem viszi el a többit. A régi adat marad, ha a forrás most nem ér el."""
        if not self.allowed():
            return {"ok": False, "offline": True, "text": "Offline mód: nincs hálózati lekérdezés, a gyorsítótár látszik."}
        now = self.clock()
        new_items, status = [], {}
        with self.lock:
            old_by_src = {}
            for i in self.items:
                old_by_src.setdefault(i["source"], []).append(i)
            for sid, src in SOURCES.items():
                try:
                    raw = self.http_get(src["url"])
                    items = PARSERS[sid](raw)
                    status[sid] = {"ok": True, "n": len(items), "at": now.strftime("%Y-%m-%dT%H:%M:%S"), "err": ""}
                    new_items += items
                except Exception as e:                       # noqa: BLE001 – forrásonkénti elszigetelés
                    prev = self.status.get(sid, {})
                    status[sid] = {"ok": False, "n": len(old_by_src.get(sid, [])), "at": prev.get("at", ""),
                                   "err": str(e)[:120]}
                    new_items += old_by_src.get(sid, [])      # a régi adat marad, jelölve (status.ok=False)
            new_items.sort(key=lambda i: i["ts"], reverse=True)
            self.items, self.status = new_items[:MAX_ITEMS], status
            if any(s["ok"] for s in status.values()):
                self.fetched = now.strftime("%Y-%m-%dT%H:%M:%S")
            self._save()
        okn = sum(1 for s in status.values() if s["ok"])
        return {"ok": okn > 0, "offline": False, "sources_ok": okn, "sources": len(SOURCES),
                "text": f"Világ: {okn}/{len(SOURCES)} forrás frissült, {len(self.items)} tétel."}

    # ---- nézet
    def age_hours(self):
        if not self.fetched:
            return None
        return max(0.0, (self.clock() - datetime.fromisoformat(self.fetched)).total_seconds() / 3600)

    def view(self, kind: str = "", sev: str = "", limit: int = 120) -> dict:
        age = self.age_hours()
        items = []
        for i in self.items:
            if kind and i["type"] != kind:
                continue
            if sev and i["sev"] != sev:
                continue
            s = SOURCES.get(i["source"], {})
            items.append(dict(i, reliability=s.get("rel", "low"), rel_label=s.get("kind", "ismeretlen"),
                              stale=not self.status.get(i["source"], {}).get("ok", False)))
        srcs = [{"id": sid, "label": s["label"], "kind": s["kind"], "rel": s["rel"],
                 **{k: self.status.get(sid, {}).get(k) for k in ("ok", "n", "at", "err")}} for sid, s in SOURCES.items()]
        types = sorted({i["type"] for i in self.items})
        return {"items": items[:limit], "total": len(self.items), "sources": srcs, "types": types,
                "fetched": self.fetched, "age_hours": None if age is None else round(age, 1),
                "stale": age is None or age > STALE_HOURS, "offline": not self.allowed(),
                "empty": not self.items}

    def text(self, n: int = 8) -> str:
        v = self.view(limit=n)
        if v["empty"]:
            return "A Világ nézet még üres. Frissítés kérésre: „világ frissítés”."
        head = ("(gyorsítótárból" + (f", {v['age_hours']} órája)" if v["age_hours"] is not None else ")")) if v["stale"] or v["offline"] else ""
        lines = [f"{i['type']}: {i['title']} [{i['rel_label']}]" for i in v["items"][:n]]
        return ("Világ " + head).strip() + "\n" + "\n".join(lines)
