"""Storm – időjárás (7.0-B2). A 6.3-as `weather.py`-ra épül; Open-Meteo, kulcs nélkül, rögzített https címekre.

- Ami elhagyja a gépet: a hely neve (helynév-keresés) és a koordináták. Személyes adat, kulcs, süti nincs a kérésben.
  Négy rögzített cím: helynév-keresés, előrejelzés, levegőminőség, archívum („milyen idő volt tavaly”).
- Offline módban (Gépház → world.offline) nincs lekérés; ha van gyorsítótár, azt mutatja a korával, különben megmondja.
- Figyelmeztetés: az Open-Meteo nem ad hivatalos riasztást. A `weather.alerts` az előrejelzésből SAJÁT küszöbökkel
  számol (hőség, fagy, szél, csapadék, zivatar, havazás), és ezt ki is mondja – a hivatalos forrás a HungaroMet.
- Öltözködési tanács: helyi szabályok a napi előrejelzésből, modell nélkül.
"""
import json
import os
import threading
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta

from .weather import net_error_text
from .weather import DOW as SHORT_DOW, FC_URL, GEO_URL, MAX_BYTES, Weather, WeatherError, _num, code_kind, code_text

AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
ALLOWED = (GEO_URL, FC_URL, AIR_URL, ARCHIVE_URL)
TTL = timedelta(minutes=60)
DOW = ("hétfő", "kedd", "szerda", "csütörtök", "péntek", "szombat", "vasárnap")
AQI = ((20, "nagyon jó"), (40, "jó"), (60, "közepes"), (80, "rossz"), (100, "nagyon rossz"), (10 ** 9, "rendkívül rossz"))
POLLEN = {"birch_pollen": "nyír", "grass_pollen": "fű", "ragweed_pollen": "parlagfű", "alder_pollen": "éger"}
DAILY = ("weather_code,temperature_2m_max,temperature_2m_min,apparent_temperature_max,apparent_temperature_min,"
         "precipitation_sum,precipitation_probability_max,snowfall_sum,wind_speed_10m_max,wind_gusts_10m_max,uv_index_max")


def http_get(url: str, timeout: float = 8.0) -> bytes:
    if not any(url.startswith(u + "?") for u in ALLOWED):
        raise WeatherError("nem engedélyezett cím")
    req = urllib.request.Request(url, headers={"User-Agent": "Alfred/7 (+local)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:     # noqa: S310 – rögzített https címek
        data = r.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise WeatherError("túl nagy válasz")
    return data


def aqi_text(v) -> str:
    for lim, t in AQI:
        if v is not None and v <= lim:
            return t
    return "nincs adat"


def _opt(v):
    return None if v is None else _num(v)


class Storm:
    def __init__(self, sget=lambda k: "", clock=datetime.now, cache_path=None, http=None, allowed=None):
        self.sget, self.clock, self.cache_path = sget, clock, cache_path
        self.http = http or http_get
        self.allowed = allowed or (lambda: sget("world.offline") != "1")
        self.lock = threading.Lock()
        self.geo, self.fc, self.aq, self.hist = {}, {}, {}, {}      # gyorsítótárak helyenként / dátumonként
        self.running = False
        # a 6.3-as Áttekintés-kártya ugyanezt a lekérőt és engedélylistát használja
        self.w = Weather(city=self.city, clock=clock, http_get=lambda u, timeout=8.0: self.http(u),
                         allowed=self.allowed,
                         cache_path=os.path.join(os.path.dirname(cache_path), "weather.json") if cache_path else None)
        self._load()

    def city(self) -> str:
        return (self.sget("weather.city") or "").strip()

    # ---- gyorsítótár
    def _load(self):
        if not self.cache_path or not os.path.exists(self.cache_path):
            return
        try:
            with open(self.cache_path, encoding="utf-8") as f:
                d = json.load(f)
            for k, attr in (("geo", "geo"), ("fc", "fc"), ("air", "aq"), ("hist", "hist")):
                if isinstance(d.get(k), dict):
                    setattr(self, attr, d[k])
        except (OSError, ValueError, AttributeError):
            pass

    def _save(self):
        if not self.cache_path:
            return
        try:
            os.makedirs(os.path.dirname(self.cache_path), exist_ok=True)
            tmp = self.cache_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"geo": self.geo, "fc": self.fc, "air": self.aq, "hist": self.hist}, f, ensure_ascii=False)
            os.replace(tmp, self.cache_path)
        except OSError:
            pass

    def _json(self, url: str) -> dict:
        try:
            d = json.loads(self.http(url).decode("utf-8"))
        except WeatherError:
            raise
        except Exception as e:                                   # noqa: BLE001 – hálózat/formátum
            raise WeatherError(net_error_text(e))
        if not isinstance(d, dict):
            raise WeatherError("hibás válasz")
        return d

    def _age_ok(self, rec, ttl=TTL) -> bool:
        try:
            return self.clock() - datetime.fromisoformat(rec["fetched"]) < ttl
        except (KeyError, TypeError, ValueError):
            return False

    def _age_min(self, rec):
        try:
            return int((self.clock() - datetime.fromisoformat(rec["fetched"])).total_seconds() // 60)
        except (KeyError, TypeError, ValueError):
            return None

    # ---- hely
    def place(self, q="") -> dict:
        q = " ".join(str(q or "").split())[:60] or self.city()
        if not q:
            raise WeatherError("nincs beállított város – Gépház → weather.city, vagy mondd: „időjárás Debrecenben”")
        key = q.lower()
        if key in self.geo:
            return self.geo[key]
        if not self.allowed():
            raise WeatherError("offline mód: új helyet nem keresek (Gépház → world.offline)")
        url = GEO_URL + "?" + urllib.parse.urlencode({"name": q, "count": 1, "language": "hu", "format": "json"})
        res = self._json(url).get("results") or []
        if not res or not isinstance(res[0], dict):
            raise WeatherError(f"nem találom ezt a helyet: {q}")
        r = res[0]
        lat, lon = _num(r.get("latitude")), _num(r.get("longitude"))
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise WeatherError("hibás koordináta")
        p = {"query": q, "place": str(r.get("name") or q)[:60], "lat": round(lat, 3), "lon": round(lon, 3)}
        with self.lock:
            if len(self.geo) >= 50:
                self.geo.pop(next(iter(self.geo)))
            self.geo[key] = p
        return p

    def _cached(self, store, key, fetch, ttl=TTL):
        """Friss gyorsítótár → az; különben lekérés; hálózati hibánál / offline a régi adat (stale jelzéssel)."""
        rec = store.get(key)
        if rec and self._age_ok(rec, ttl):
            return dict(rec, stale=False)
        if not self.allowed():
            if rec:
                return dict(rec, stale=True, why="offline mód")
            raise WeatherError("offline mód és nincs tárolt adat (Gépház → world.offline)")
        try:
            data = fetch()
        except (WeatherError, KeyError, IndexError, TypeError, ValueError) as e:
            if rec:
                return dict(rec, stale=True, why=str(e)[:80])
            raise WeatherError(str(e)[:120] or "hiba")
        data["fetched"] = self.clock().strftime("%Y-%m-%dT%H:%M:%S")
        with self.lock:
            if len(store) >= 50 and key not in store:
                store.pop(next(iter(store)))
            store[key] = data
            self._save()
        return dict(data, stale=False)

    # ---- előrejelzés (most + 7 nap)
    def forecast(self, q="") -> dict:
        p = self.place(q)

        def fetch():
            fc = self._json(FC_URL + "?" + urllib.parse.urlencode({
                "latitude": p["lat"], "longitude": p["lon"], "timezone": "auto", "forecast_days": 7, "wind_speed_unit": "kmh",
                "current": "temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,weather_code,"
                           "wind_speed_10m,wind_gusts_10m", "daily": DAILY}))
            c, dl = fc.get("current") or {}, fc.get("daily") or {}
            now = {"temp": round(_num(c.get("temperature_2m"))), "feels": round(_num(c.get("apparent_temperature"))),
                   "hum": _opt(c.get("relative_humidity_2m")), "rain": _opt(c.get("precipitation")),
                   "code": int(_num(c.get("weather_code"))), "wind": round(_num(c.get("wind_speed_10m"))),
                   "gust": _opt(c.get("wind_gusts_10m"))}
            days = []
            for i, ds in enumerate((dl.get("time") or [])[:7]):
                g = lambda k: _opt((dl.get(k) or [None] * 7)[i])     # noqa: E731
                days.append({"date": str(ds)[:10], "code": int(_num(dl["weather_code"][i])),
                             "max": round(_num(dl["temperature_2m_max"][i])), "min": round(_num(dl["temperature_2m_min"][i])),
                             "feels_max": g("apparent_temperature_max"), "feels_min": g("apparent_temperature_min"),
                             "rain": g("precipitation_sum"), "rain_p": g("precipitation_probability_max"),
                             "snow": g("snowfall_sum"), "wind": g("wind_speed_10m_max"), "gust": g("wind_gusts_10m_max"),
                             "uv": g("uv_index_max")})
            if not days:
                raise WeatherError("hiányzó előrejelzés")
            return {"place": p["place"], "now": now, "days": days}
        return self._cached(self.fc, p["place"].lower(), fetch)

    def air(self, q="") -> dict:
        p = self.place(q)

        def fetch():
            d = self._json(AIR_URL + "?" + urllib.parse.urlencode({
                "latitude": p["lat"], "longitude": p["lon"], "timezone": "auto",
                "current": "european_aqi,pm10,pm2_5,ozone,nitrogen_dioxide," + ",".join(POLLEN)}))
            c = d.get("current") or {}
            if c.get("european_aqi") is None:
                raise WeatherError("nincs levegőminőségi adat erre a helyre")
            return {"place": p["place"], "aqi": round(_num(c["european_aqi"])), "pm10": _opt(c.get("pm10")),
                    "pm25": _opt(c.get("pm2_5")), "o3": _opt(c.get("ozone")), "no2": _opt(c.get("nitrogen_dioxide")),
                    "pollen": {k: _opt(c.get(k)) for k in POLLEN}}
        return self._cached(self.aq, p["place"].lower(), fetch)

    def history(self, day="", q="") -> dict:
        """Egy múltbeli nap (alap: tavaly ugyanezen a napon) – az archívum kb. 5 napos késéssel teljes."""
        today = self.clock().date()
        if day:
            try:
                d = date.fromisoformat(str(day)[:10])
            except ValueError:
                raise WeatherError("a dátum ÉÉÉÉ-HH-NN alakú legyen")
        else:
            try:
                d = today.replace(year=today.year - 1)
            except ValueError:                                  # febr. 29.
                d = today.replace(year=today.year - 1, day=28)
        if d > today - timedelta(days=6):
            raise WeatherError("az archívumban csak a 6 napnál régebbi napok vannak – a mai időhöz: „milyen idő van”")
        if d < date(1940, 1, 1):
            raise WeatherError("az archívum 1940-től tart")
        p = self.place(q)

        def fetch():
            r = self._json(ARCHIVE_URL + "?" + urllib.parse.urlencode({
                "latitude": p["lat"], "longitude": p["lon"], "timezone": "auto", "start_date": d.isoformat(),
                "end_date": d.isoformat(), "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum"}))
            dl = r.get("daily") or {}
            if not dl.get("time"):
                raise WeatherError("nincs archív adat erre a napra")
            return {"place": p["place"], "date": d.isoformat(), "code": int(_num(dl["weather_code"][0])),
                    "max": round(_num(dl["temperature_2m_max"][0])), "min": round(_num(dl["temperature_2m_min"][0])),
                    "rain": _opt(dl["precipitation_sum"][0])}
        return self._cached(self.hist, p["place"].lower() + "|" + d.isoformat(), fetch, ttl=timedelta(days=3650))

    # ---- helyi szabályok
    @staticmethod
    def alerts_for(days: list) -> list:
        """Saját küszöbök az előrejelzésből (NEM hivatalos riasztás): [{date, level 1|2, kind, text}]."""
        out = []
        for d in days:
            def add(level, kind, text):
                out.append({"date": d["date"], "level": level, "kind": kind, "text": text})
            if d["max"] >= 35:
                add(2, "hőség", f"erős hőség, {d['max']} °C")
            elif d["max"] >= 30:
                add(1, "hőség", f"hőség, {d['max']} °C")
            if d["min"] <= -10:
                add(2, "fagy", f"erős fagy, {d['min']} °C")
            elif d["min"] <= -5:
                add(1, "fagy", f"fagy, {d['min']} °C")
            g = d.get("gust") or 0
            if g >= 90:
                add(2, "szél", f"viharos széllökések, {round(g)} km/h")
            elif g >= 60:
                add(1, "szél", f"erős széllökések, {round(g)} km/h")
            r = d.get("rain") or 0
            if r >= 40:
                add(2, "csapadék", f"nagy mennyiségű csapadék, {round(r)} mm")
            elif r >= 20:
                add(1, "csapadék", f"sok csapadék, {round(r)} mm")
            if d["code"] >= 95:
                add(2 if d["code"] >= 96 else 1, "zivatar", code_text(d["code"]))
            s = d.get("snow") or 0
            if s >= 10:
                add(2, "havazás", f"jelentős havazás, {round(s)} cm")
            elif s >= 3:
                add(1, "havazás", f"havazás, {round(s)} cm")
            if (d.get("uv") or 0) >= 8:
                add(1, "UV", f"nagyon erős UV-sugárzás ({round(d['uv'])})")
        return out

    @staticmethod
    def outfit_for(d: dict) -> list:
        """Öltözködési tanács egy napra (helyi szabályok)."""
        lo, hi = d.get("feels_min", d["min"]), d.get("feels_max", d["max"])
        lo = d["min"] if lo is None else lo
        hi = d["max"] if hi is None else hi
        tips = []
        if hi <= 0:
            tips.append("téli kabát, sapka, sál, kesztyű")
        elif hi <= 8:
            tips.append("meleg kabát" + (", sapka és kesztyű reggelre" if lo <= 0 else ""))
        elif hi <= 15:
            tips.append("átmeneti kabát vagy vastag pulóver")
        elif hi <= 22:
            tips.append("könnyű dzseki vagy pulóver" + (" – reggel hűvös" if lo <= 10 else ""))
        elif hi <= 28:
            tips.append("rövid ujjú, könnyű ruha")
        else:
            tips.append("nagyon könnyű, világos ruha, sok víz")
        if hi - lo >= 10 and hi > 8:
            tips.append(f"réteges öltözet ({round(lo)}–{round(hi)} °C között változik)")
        rp, r = d.get("rain_p") or 0, d.get("rain") or 0
        if (d.get("snow") or 0) >= 1:
            tips.append("csúszásmentes, vízálló cipő")
        elif rp >= 50 or r >= 2 or code_kind(d["code"]) in ("rain", "storm"):
            tips.append("esernyő vagy esőkabát")
        elif rp >= 30:
            tips.append("esernyő a táskába (kis esély az esőre)")
        if (d.get("gust") or 0) >= 50:
            tips.append("szélálló réteg – az esernyő helyett inkább kapucni")
        if (d.get("uv") or 0) >= 6:
            tips.append("napszemüveg, naptej")
        return tips

    # ---- csempe (háttérfrissítés, a kérés nem vár a hálózatra)
    def kick(self):
        if not self.city() or not self.allowed():
            return
        key = self.city().lower()
        p = self.geo.get(key)
        rec = self.fc.get(p["place"].lower()) if p else None
        if rec and self._age_ok(rec):
            return
        with self.lock:
            if self.running:
                return
            self.running = True

        def bg():
            try:
                self.forecast()
                try:
                    self.air()
                except WeatherError:
                    pass
            except WeatherError:
                pass
            finally:
                self.running = False
        threading.Thread(target=bg, daemon=True, name="storm").start()

    def tile(self) -> dict:
        """Az Időjárás+ csempe adata a gyorsítótárból (hálózat nélkül)."""
        c = self.city()
        if not c:
            return {"configured": False}
        p = self.geo.get(c.lower())
        f = self.fc.get(p["place"].lower()) if p else None
        if not f:
            return {"configured": True, "city": c, "ok": False, "refreshing": self.running}
        a = self.aq.get(p["place"].lower())
        today = self.clock().date()
        days = []
        for x in f["days"]:
            try:
                dt = date.fromisoformat(x["date"])
            except ValueError:
                continue
            if dt < today:
                continue
            days.append({"date": x["date"], "dow": "Ma" if dt == today else SHORT_DOW[dt.weekday()],
                         "max": x["max"], "min": x["min"], "kind": code_kind(x["code"]), "text": code_text(x["code"]),
                         "rain_p": x.get("rain_p")})
        return {"configured": True, "city": c, "ok": True, "place": f["place"], "age_min": self._age_min(f),
                "now": dict(f["now"], text=code_text(f["now"]["code"]), kind=code_kind(f["now"]["code"])),
                "days": days[:7], "alerts": [x for x in self.alerts_for(f["days"]) if x["date"] >= today.isoformat()][:3],
                "outfit": self.outfit_for(f["days"][0]) if f["days"] and f["days"][0]["date"] == today.isoformat() else [],
                "air": {"aqi": a["aqi"], "text": aqi_text(a["aqi"])} if a else None, "refreshing": self.running}


# --------------------------------------------------------------------------- eszközök (Storm)
def _when(rec) -> str:
    if rec.get("stale"):
        return f" (tárolt adat, {rec.get('why') or 'nem frissíthető'}; lekérve: {rec['fetched'][:16].replace('T', ' ')})"
    return ""


def _day_label(ds: str, today: date) -> str:
    d = date.fromisoformat(ds)
    if d == today:
        return "ma"
    if d == today + timedelta(days=1):
        return "holnap"
    return f"{DOW[d.weekday()]} ({d.month:02d}. {d.day:02d}.)"


def _pick_days(days: list, when: str, today: date) -> list:
    w = (when or "").strip().lower()
    if w in ("", "het", "hét", "7", "heti"):
        return days
    if w == "ma":
        return [d for d in days if d["date"] == today.isoformat()]
    if w == "holnap":
        return [d for d in days if d["date"] == (today + timedelta(days=1)).isoformat()]
    if w in ("hetvege", "hétvége"):
        return [d for d in days if date.fromisoformat(d["date"]).weekday() >= 5]
    if w.isdigit():
        return days[:max(1, min(int(w), 7))]
    raise WeatherError("mikor: ma, holnap, hétvége vagy a napok száma (1–7)")


def add_tools(tb, storm: Storm):
    from .tools import Tool, ToolError
    tb.storm = storm

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except WeatherError as e:
                raise ToolError("időjárás: " + str(e))
        return w

    def today():
        return storm.clock().date()

    def t_now(place=""):
        f = storm.forecast(place)
        n = f["now"]
        s = (f"{f['place']}: {n['temp']} °C (hőérzet {n['feels']} °C), {code_text(n['code'])}, szél {n['wind']} km/h"
             + (f", lökés {round(n['gust'])} km/h" if n.get("gust") else "")
             + (f", páratartalom {round(n['hum'])}%" if n.get("hum") is not None else "") + ".")
        d0 = next((d for d in f["days"] if d["date"] == today().isoformat()), None)
        if d0:
            s += f"\nMa: {d0['min']}…{d0['max']} °C" + (f", eső esélye {round(d0['rain_p'])}%" if d0.get("rain_p") is not None else "") + "."
        return {"text": s + _when(f) + "\nForrás: Open-Meteo.", "untrusted_external": True}

    def t_forecast(place="", when=""):
        f = storm.forecast(place)
        ds = _pick_days(f["days"], when, today())
        if not ds:
            return {"text": "Erre a napra nincs előrejelzés."}
        lines = [f"• {_day_label(d['date'], today())}: {d['min']}…{d['max']} °C, {code_text(d['code'])}"
                 + (f", eső {round(d['rain_p'])}%" if d.get("rain_p") else "")
                 + (f" ({d['rain']:.0f} mm)" if (d.get("rain") or 0) >= 1 else "")
                 + (f", szél {round(d['wind'])} km/h" if (d.get("wind") or 0) >= 30 else "") for d in ds]
        return {"text": f"Előrejelzés – {f['place']}:\n" + "\n".join(lines) + _when(f) + "\nForrás: Open-Meteo.",
                "untrusted_external": True}

    def t_air(place=""):
        a = storm.air(place)
        pol = [f"{POLLEN[k]} {round(v)}" for k, v in a["pollen"].items() if v]
        s = (f"Levegőminőség – {a['place']}: {aqi_text(a['aqi'])} (európai index {a['aqi']})"
             + (f"; PM2.5 {a['pm25']:.0f}, PM10 {a['pm10']:.0f} µg/m³" if a.get("pm25") is not None and a.get("pm10") is not None else "")
             + "." + ("\nPollen (szem/m³): " + ", ".join(pol) + "." if pol else "\nPollen: most nincs mérhető érték."))
        return {"text": s + _when(a) + "\nForrás: Open-Meteo (CAMS modell, nem mérőállomás).", "untrusted_external": True}

    def t_alerts(place=""):
        f = storm.forecast(place)
        al = [x for x in storm.alerts_for(f["days"]) if x["date"] >= today().isoformat()]
        head = f"Időjárási figyelmeztetés – {f['place']}, 7 nap (saját küszöbök az előrejelzésből, NEM hivatalos riasztás):\n"
        if not al:
            return {"text": head + "Nincs figyelmeztetésre okot adó érték." + _when(f) + "\nHivatalos riasztás: HungaroMet.",
                    "untrusted_external": True}
        return {"text": head + "\n".join(f"• {_day_label(x['date'], today())}: {'⚠⚠' if x['level'] == 2 else '⚠'} {x['text']}" for x in al)
                + _when(f) + "\nHivatalos riasztás: HungaroMet.", "untrusted_external": True}

    def t_history(date="", place=""):
        h = storm.history(date, place)
        s = (f"{h['place']}, {h['date']}: {h['min']}…{h['max']} °C, {code_text(h['code'])}"
             + (f", {h['rain']:.0f} mm csapadék" if (h.get("rain") or 0) >= 1 else ", csapadék nélkül") + ".")
        try:
            f = storm.forecast(place)
            d0 = next((d for d in f["days"] if d["date"] == today().isoformat()), None)
            if d0 and not date:
                diff = d0["max"] - h["max"]
                s += f"\nMa: {d0['min']}…{d0['max']} °C – " + ("ugyanolyan meleg." if abs(diff) < 1 else
                                                                  f"{abs(diff)} fokkal {'melegebb' if diff > 0 else 'hidegebb'}, mint tavaly.")
        except WeatherError:
            pass
        return {"text": s + "\nForrás: Open-Meteo archívum.", "untrusted_external": True}

    def t_outfit(when="", place=""):
        f = storm.forecast(place)
        w = (when or "ma").strip().lower()
        if w not in ("ma", "holnap"):
            raise WeatherError("mikorra: ma vagy holnap")
        ds = _pick_days(f["days"], w, today())
        if not ds:
            raise WeatherError("erre a napra nincs előrejelzés")
        d = ds[0]
        return {"text": f"Mit vegyél fel {w} ({f['place']}, {d['min']}…{d['max']} °C, {code_text(d['code'])}):\n"
                        + "\n".join("• " + t for t in storm.outfit_for(d)) + _when(f), "untrusted_external": True}

    P = {"place": (str, False)}
    tb.add(Tool("weather.now", "időjárás most (place?: alapból a beállított város)", "read", P, guard(t_now), untrusted_output=True))
    tb.add(Tool("weather.forecast", "előrejelzés 7 napra (place?, when?: ma/holnap/hétvége/1–7)", "read",
                {**P, "when": (str, False)}, guard(t_forecast), untrusted_output=True))
    tb.add(Tool("weather.air", "levegőminőség és pollen (place?)", "read", P, guard(t_air), untrusted_output=True))
    tb.add(Tool("weather.alerts", "figyelmeztetés az előrejelzésből saját küszöbökkel – nem hivatalos (place?)", "read", P,
                guard(t_alerts), untrusted_output=True))
    tb.add(Tool("weather.history", "múltbeli nap időjárása (date?: ÉÉÉÉ-HH-NN, alap: tavaly ma; place?)", "read",
                {"date": (str, False), **P}, guard(t_history), untrusted_output=True))
    tb.add(Tool("weather.outfit", "öltözködési tanács az előrejelzésből (when?: ma/holnap, place?)", "read",
                {"when": (str, False), **P}, guard(t_outfit), untrusted_output=True))


STORM_TOOLS = ["weather.now", "weather.forecast", "weather.air", "weather.alerts", "weather.history", "weather.outfit", "weather.plan"]
