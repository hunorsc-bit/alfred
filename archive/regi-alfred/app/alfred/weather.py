"""6.3: időjárás az Áttekintés kártyájához (Open-Meteo, kulcs nélkül).

- Csak akkor kér le bármit, ha a Gépházban van beállított város (`weather.city`); üresen a kártya ezt mondja, nem mutat
  kitalált adatot.
- Ami elhagyja a gépet: a város neve (helynév-keresés) és a koordináták (előrejelzés), két rögzített https címre.
  Személyes adat, kulcs, süti nincs a kérésben.
- 30 percenként frissül a háttérben; a kérés soha nem vár a hálózatra – a gyorsítótár látszik, a kora jelölve.
- Hiba vagy offline esetén a régi adat marad a korával; ha nincs régi adat, a hiba szövege látszik.
"""
import json
import os
import threading
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FC_URL = "https://api.open-meteo.com/v1/forecast"
MAX_BYTES = 200_000
STALE = timedelta(minutes=30)
RETRY = timedelta(minutes=5)
DOW = ("H", "K", "Sze", "Cs", "P", "Szo", "V")

# WMO időjáráskódok (Open-Meteo dokumentáció) → rövid magyar szöveg
WMO = {0: "derült", 1: "többnyire derült", 2: "részben felhős", 3: "borult", 45: "köd", 48: "zúzmarás köd",
       51: "gyenge szitálás", 53: "szitálás", 55: "erős szitálás", 56: "ónos szitálás", 57: "erős ónos szitálás",
       61: "gyenge eső", 63: "eső", 65: "erős eső", 66: "ónos eső", 67: "erős ónos eső",
       71: "gyenge havazás", 73: "havazás", 75: "erős havazás", 77: "hószemcse",
       80: "gyenge zápor", 81: "zápor", 82: "heves zápor", 85: "hózápor", 86: "erős hózápor",
       95: "zivatar", 96: "zivatar jégesővel", 99: "erős zivatar jégesővel"}


def net_error_text(e) -> str:
    """A hálózati hiba magyarul (a nyers `<urlopen error …>` szöveg nem kerül a felhasználó elé)."""
    import socket
    import urllib.error
    if isinstance(e, urllib.error.HTTPError):
        return f"a szolgáltatás hibát adott ({e.code}) – próbáld később"
    r = getattr(e, "reason", e)
    if isinstance(r, (socket.timeout, TimeoutError)) or "timed out" in str(r):
        return "a szolgáltatás nem válaszolt időben – próbáld később"
    if isinstance(r, socket.gaierror) or "getaddrinfo" in str(r) or "Name or service" in str(r):
        return "nincs internet (a szolgáltatás címe nem érhető el)"
    if isinstance(e, (urllib.error.URLError, OSError)):
        return "a szolgáltatás most nem érhető el (hálózati hiba)"
    if isinstance(e, ValueError):
        return "hibás válasz"
    return "a szolgáltatás most nem érhető el"


class WeatherError(Exception):
    pass


def code_text(c) -> str:
    try:
        return WMO.get(int(c), "ismeretlen")
    except (TypeError, ValueError):
        return "ismeretlen"


def code_kind(c) -> str:
    """Ikoncsoport a felületnek: sun / cloud / fog / rain / snow / storm."""
    try:
        c = int(c)
    except (TypeError, ValueError):
        return "cloud"
    if c in (0, 1):
        return "sun"
    if c in (2, 3):
        return "cloud"
    if c in (45, 48):
        return "fog"
    if c in (71, 73, 75, 77, 85, 86):
        return "snow"
    if c >= 95:
        return "storm"
    return "rain"


def _default_get(url: str, timeout: float = 8.0) -> bytes:
    if not url.startswith((GEO_URL + "?", FC_URL + "?")):
        raise WeatherError("nem engedélyezett cím")
    req = urllib.request.Request(url, headers={"User-Agent": "Alfred/6 (+local)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:     # noqa: S310 – rögzített https címek
        data = r.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise WeatherError("túl nagy válasz")
    return data


def _num(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise WeatherError("hibás válasz")
    return v


class Weather:
    def __init__(self, city=lambda: "", cache_path=None, clock=datetime.now, http_get=None, allowed=None):
        self.city = city                                    # fn() -> str: a beállított város
        self.cache_path, self.clock = cache_path, clock
        self.http_get = http_get or _default_get
        self.allowed = allowed or (lambda: True)
        self.lock = threading.Lock()
        self.d = {}                                         # {query, place, lat, lon, now, days, fetched}
        self.err, self.tried, self.tried_q, self.running = "", None, "", False
        self._load()

    # ---- gyorsítótár
    def _load(self):
        if not self.cache_path or not os.path.exists(self.cache_path):
            return
        try:
            with open(self.cache_path, encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                self.d = d
        except (OSError, ValueError):
            pass

    def _save(self):
        if not self.cache_path:
            return
        try:
            os.makedirs(os.path.dirname(self.cache_path), exist_ok=True)
            tmp = self.cache_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.d, f, ensure_ascii=False)
            os.replace(tmp, self.cache_path)
        except OSError:
            pass

    # ---- lekérés
    def _json(self, url: str) -> dict:
        try:
            d = json.loads(self.http_get(url).decode("utf-8"))
        except WeatherError:
            raise
        except Exception as e:                               # noqa: BLE001 – hálózat/formátum
            raise WeatherError(net_error_text(e))
        if not isinstance(d, dict):
            raise WeatherError("hibás válasz")
        return d

    def _geocode(self, q: str) -> dict:
        url = GEO_URL + "?" + urllib.parse.urlencode({"name": q, "count": 1, "language": "hu", "format": "json"})
        res = self._json(url).get("results") or []
        if not res or not isinstance(res[0], dict):
            raise WeatherError(f"nem találom ezt a helyet: {q}")
        r = res[0]
        lat, lon = _num(r.get("latitude")), _num(r.get("longitude"))
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise WeatherError("hibás koordináta")
        name = str(r.get("name") or q)[:60]
        return {"place": name, "lat": round(lat, 3), "lon": round(lon, 3)}

    def refresh(self) -> dict:
        q = (self.city() or "").strip()
        if not q:
            return {"ok": False, "text": "Nincs beállított város (Gépház → Megjelenés)."}
        if not self.allowed():
            return {"ok": False, "text": "Offline mód: nincs időjárás-lekérés."}
        now = self.clock()
        self.tried, self.tried_q = now, q
        try:
            d = dict(self.d)
            if d.get("query") != q or "lat" not in d:
                d = {"query": q, **self._geocode(q)}
            url = FC_URL + "?" + urllib.parse.urlencode({
                "latitude": d["lat"], "longitude": d["lon"],
                "current": "temperature_2m,weather_code,wind_speed_10m",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min",
                "timezone": "auto", "forecast_days": 4})
            fc = self._json(url)
            cur, dl = fc.get("current") or {}, fc.get("daily") or {}
            d["now"] = {"temp": round(_num(cur.get("temperature_2m"))), "code": int(_num(cur.get("weather_code"))),
                        "wind": round(_num(cur.get("wind_speed_10m"))) if cur.get("wind_speed_10m") is not None else None}
            days = []
            for i, ds in enumerate((dl.get("time") or [])[:4]):
                days.append({"date": str(ds)[:10], "code": int(_num(dl["weather_code"][i])),
                             "max": round(_num(dl["temperature_2m_max"][i])), "min": round(_num(dl["temperature_2m_min"][i]))})
            if not days:
                raise WeatherError("hiányzó előrejelzés")
            d["days"], d["fetched"] = days, now.strftime("%Y-%m-%dT%H:%M:%S")
            with self.lock:
                self.d, self.err = d, ""
                self._save()
            return {"ok": True, "text": f"Időjárás frissítve: {d['place']}."}
        except (WeatherError, KeyError, IndexError, TypeError, ValueError) as e:
            self.err = str(e)[:120] or "hiba"
            return {"ok": False, "text": "Az időjárás most nem érhető el: " + self.err}

    def _bg(self):
        try:
            self.refresh()
        finally:
            self.running = False

    def kick(self, sync: bool = False):
        """Frissítés, ha elavult (30 perc) és nem próbáltuk az utolsó 5 percben. Alapból háttérszálon."""
        q = (self.city() or "").strip()
        if not q:
            return
        now = self.clock()
        try:
            fresh = self.d.get("query") == q and bool(self.d.get("fetched")) and \
                now - datetime.fromisoformat(self.d["fetched"]) < STALE
        except (ValueError, TypeError):            # sérült gyorsítótár: elavultnak vesszük
            fresh = False
        with self.lock:                            # két párhuzamos kérés ne indítson két frissítést
            if self.running or fresh or (self.tried and self.tried_q == q and now - self.tried < RETRY):
                return
            self.running = True
        if sync:
            self._bg()
        else:
            threading.Thread(target=self._bg, daemon=True, name="weather").start()

    # ---- nézet
    def view(self) -> dict:
        q = (self.city() or "").strip()
        if not q:
            return {"configured": False, "ok": False, "source": "Open-Meteo"}
        d = self.d if self.d.get("query") == q else {}
        out = {"configured": True, "city": q, "source": "Open-Meteo", "error": self.err if self.tried_q == q else "", "refreshing": self.running,
               "ok": bool(d.get("now"))}
        if not d.get("now"):
            return out
        now = self.clock()
        try:
            age = int((now - datetime.fromisoformat(d["fetched"])).total_seconds() // 60)
        except (KeyError, ValueError):
            age = None
        days = []
        for x in d.get("days", []):
            try:
                dt = datetime.fromisoformat(x["date"])
            except ValueError:
                continue
            days.append({"date": x["date"], "dow": "Ma" if dt.date() == now.date() else DOW[dt.weekday()],
                         "max": x["max"], "min": x["min"], "text": code_text(x["code"]), "kind": code_kind(x["code"])})
        n = d["now"]
        out.update(place=d.get("place", q), age_min=age, stale=age is None or age > 90,
                   now={"temp": n["temp"], "text": code_text(n["code"]), "kind": code_kind(n["code"]), "wind": n.get("wind")},
                   days=days)
        return out
