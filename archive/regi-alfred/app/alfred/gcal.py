"""D2 – Google Naptár (Chronos), csak olvasva, a mcp.toml-ban beállított MCP-szerveren át.

- Forrás: a `gcal_list` szabványos belső nevű MCP-eszköz (lásd chronos.SAMPLE_CONFIG). Saját OAuth-kód nincs: a hitelesítést
  a külső szerver végzi, az Alfréd nem látja a kulcsot.
- Csak a Gépházban bekapcsolva (`gcal.enabled = 1`) működik. Állapot: KÉSZ / KORLÁTOZVA (hiba, nincs gcal_list) / ALSZIK (ki).
- Az események a Tervezőbe és a szabad időpont-keresésbe (calendar.free) kerülnek, csak olvashatóként; az ütközéskereső
  (cal.conflicts) a helyi, a külső iCal- és a Google-naptárt együtt nézi.
- A kimenet megbízhatatlan (untrusted) és személyes: modellhívás eszközzel nem olvassa, külső AI-hoz nem megy.
- 5 perces gyorsítótár; hiba esetén üres lista + állapotüzenet (a mag nem áll le).
"""
import json
import re
import time
from datetime import date, datetime, timedelta

TTL = 300
MAX_EVENTS = 500


def _dt(v):
    """Google-formátum: {"dateTime": "..."} | {"date": "..."} | ISO szöveg. -> (datetime, allday) vagy (None, False)"""
    if isinstance(v, dict):
        if v.get("dateTime"):
            v = v["dateTime"]
        elif v.get("date"):
            try:
                return datetime.fromisoformat(str(v["date"])[:10]), True
            except ValueError:
                return None, False
        else:
            return None, False
    s = str(v or "").strip()
    if not s:
        return None, False
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return datetime.fromisoformat(s), True
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None, False
    if d.tzinfo is not None:
        d = d.astimezone().replace(tzinfo=None)          # helyi időre
    return d, False


def _json_part(text: str):
    t = (text or "").strip()
    for cand in (t, t[t.find("["):t.rfind("]") + 1] if "[" in t else "", t[t.find("{"):t.rfind("}") + 1] if "{" in t else ""):
        if not cand:
            continue
        try:
            return json.loads(cand)
        except ValueError:
            continue
    return None


_LINE = re.compile(r"^(?:[-*•]\s*)?(?P<title>.+?)\s*[\(\[:–-]\s*(?P<s>\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:?\d{2})?)?)"
                   r"(?:\s*(?:–|-|to|→)\s*(?P<e>\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:?\d{2})?)?|\d{2}:\d{2}))?", re.M)


def parse_events(text: str) -> list:
    """Az MCP-szerver válaszából események: JSON (Google API-formátum, items/events kulcs is) vagy soronkénti szöveg."""
    data = _json_part(text)
    raw = []
    if isinstance(data, dict):
        data = data.get("items") or data.get("events") or ([data] if "start" in data else [])
    if isinstance(data, list):
        for e in data:
            if isinstance(e, dict):
                raw.append((e.get("id") or "", e.get("summary") or e.get("title") or "(cím nélkül)", e.get("start"), e.get("end")))
    else:
        for m in _LINE.finditer(text or ""):
            e = m.group("e")
            if e and re.fullmatch(r"\d{2}:\d{2}", e):
                e = m.group("s")[:10] + "T" + e
            raw.append(("", m.group("title").strip(" -*•"), m.group("s").replace(" ", "T"), e))
    out = []
    for i, (eid, title, s, e) in enumerate(raw[:MAX_EVENTS]):
        sd, allday = _dt(s)
        if sd is None:
            continue
        ed, _ = _dt(e)
        if ed is None or ed <= sd:
            ed = sd + (timedelta(days=1) if allday else timedelta(hours=1))
        out.append({"id": str(eid or f"g{i}"), "title": " ".join(str(title).split())[:120], "start_dt": sd, "end_dt": ed,
                    "allday": allday})
    return out


class GoogleCal:
    def __init__(self, mcp, sget, clock=datetime.now, ttl=TTL):
        self.mcp, self.sget, self.clock, self.ttl = mcp, sget, clock, ttl
        self._cache, self.last_error = None, ""

    def configured(self) -> bool:
        return bool(self.mcp and "gcal_list" in getattr(self.mcp, "specs", {}))

    def enabled(self) -> bool:
        try:
            return self.sget("gcal.enabled") == "1"
        except Exception:
            return False

    def state(self) -> tuple:
        if not self.enabled():
            return "ALSZIK", "Google Naptár kikapcsolva (Gépház → Beállítások: gcal.enabled)"
        if not self.configured():
            return "KORLÁTOZVA", "bekapcsolva, de a mcp.toml-ban nincs gcal_list eszköz"
        if self.last_error:
            return "KORLÁTOZVA", "hiba: " + self.last_error
        return "KÉSZ", "Google Naptár olvasása a mcp.toml szerverén át"

    def _fetch(self, days: int) -> list:
        sp = self.mcp.specs["gcal_list"]
        args = {"days": int(days)} if "days" in sp.get("params", {}) else {}
        return parse_events(self.mcp.call("gcal_list", args))

    def events(self, d0: date, days: int) -> list:
        """A Tervező formátumában: id, title, day, start, end, allday, source."""
        if not (self.enabled() and self.configured()):
            return []
        now = time.monotonic()
        horizon = max(int(days) + (d0 - self.clock().date()).days, 1)
        c = self._cache
        if not c or now - c[0] > self.ttl or c[1] < horizon:
            try:
                evs = self._fetch(min(max(horizon, 7), 60))
                self._cache, self.last_error = (now, max(horizon, 7), evs), ""
            except Exception as e:
                self.last_error = str(e)[:160]
                return []
        evs = self._cache[2]
        d1 = d0 + timedelta(days=days)
        out = []
        for e in evs:
            day = e["start_dt"].date()
            if not (d0 <= day < d1):
                continue
            end = e["end_dt"] if e["end_dt"].date() == day else datetime.combine(day, datetime.min.time()) + timedelta(hours=23, minutes=59)
            out.append({"id": "g:" + e["id"], "title": e["title"], "day": day.isoformat(),
                        "start": e["start_dt"].strftime("%H:%M"), "end": end.strftime("%H:%M"),
                        "allday": e["allday"], "source": "Google"})
        return out


def _m(hm: str) -> int:
    return int(hm[:2]) * 60 + int(hm[3:5])


def conflicts(items: list) -> list:
    """Egymást átfedő, időponthoz kötött elemek párjai (emlékeztető és egész napos nem számít)."""
    by = {}
    for i in items:
        if i.get("allday") or i.get("kind") == "reminder":
            continue
        by.setdefault(i["day"], []).append(i)
    out = []
    for day in sorted(by):
        xs = sorted(by[day], key=lambda i: (i["start"], i["end"]))
        for a in range(len(xs)):
            for b in range(a + 1, len(xs)):
                x, y = xs[a], xs[b]
                if _m(y["start"]) >= _m(x["end"]):
                    break
                if x["title"] == y["title"] and x["start"] == y["start"]:
                    continue                              # ugyanaz az esemény két forrásból (pl. iCal és Google)
                out.append((day, x, y))
    return out


def add_tools(tb, gcal: GoogleCal, clock=datetime.now):
    from .tools import Tool

    def src(i):
        return i.get("ext") or ("Tervező" if str(i.get("ref", "")).startswith("p:") else "naptár")

    def t_conflicts(days=7):
        days = max(1, min(int(days or 7), 31))
        pl = getattr(tb, "planner", None)
        if pl is None:
            return {"text": "A Tervező nincs bekötve – ütközést nem tudok nézni."}
        items = pl.items(clock().date(), days)
        cf = conflicts(items)
        st, why = gcal.state()
        tail = f"\n(Google Naptár: {st} – {why})" if gcal.enabled() and st != "KÉSZ" else ""
        if not cf:
            return {"text": f"Nincs ütközés a következő {days} napban." + tail}
        lines = [f"{len(cf)} ütközés a következő {days} napban:"]
        for day, x, y in cf[:15]:
            lines.append(f"• {day}: {x['start']}–{x['end']} {x['title']} ({src(x)}) ↔ {y['start']}–{y['end']} {y['title']} ({src(y)})")
        return {"text": "\n".join(lines) + tail}

    tb.add(Tool("cal.conflicts", "naptár-ütközések a következő napokban – helyi naptár, Tervező, külső iCal és Google Naptár együtt (days? 7)",
                "read", {"days": (int, False)}, t_conflicts, untrusted_output=True, sensitive=True))
