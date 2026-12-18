"""D4 – Home Assistant (Jarvis: `home.state`), csak olvasva, a helyi hálózaton.

- Beállítás: Gépház → Integrációk → Home Assistant: cím (url), figyelt entitások (entities, vesszővel), hosszú élettartamú
  hozzáférési token (titoktár, a repóba soha). Csak bekapcsolva működik.
- Cím: https bármilyen hoszttal; http csak helyi címre (localhost, 127.x, 10.x, 172.16–31.x, 192.168.x, *.local, *.lan,
  homeassistant) – a token így nem megy titkosítatlanul a nyílt interneten.
- Csak GET /api/states/<entitás> (és /api/ a próbához). Kapcsolás (service hívás) NINCS – ha valaha lesz, külön
  jóváhagyással és hangból soha.
- A válasz megbízhatatlan (az entitásnevek a HA-ból jönnek): a felület textContent-tel írja ki; 60 mp-es gyorsítótár.
"""
import ipaddress
import json
import re
import time
import urllib.parse

MAX_ENTITIES = 12
TTL = 60
ENTITY_RE = re.compile(r"^[a-z_]+\.[a-z0-9_]+$")


class HAError(Exception):
    pass


def local_host(host: str) -> bool:
    h = (host or "").lower().strip("[]")
    if h in ("localhost", "homeassistant") or h.endswith((".local", ".lan", ".home", ".internal")):
        return True
    try:
        ip = ipaddress.ip_address(h)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback


def check_url(u: str) -> str:
    u = str(u or "").strip().rstrip("/")
    p = urllib.parse.urlparse(u)
    if not p.hostname:
        raise HAError("érvénytelen cím (pl. http://homeassistant.local:8123)")
    if p.scheme == "https":
        return u
    if p.scheme == "http" and local_host(p.hostname):
        return u
    raise HAError("http csak helyi hálózati címmel; távoli Home Assistanthoz https kell")


def parse_entities(s: str) -> list:
    out = []
    for e in re.split(r"[\s,;]+", str(s or "").strip().lower()):
        if e and ENTITY_RE.match(e) and e not in out:
            out.append(e)
    return out[:MAX_ENTITIES]


class HomeAssistant:
    def __init__(self, integ):
        self.ig = integ
        self._cache = {}
        self.last_error = ""

    def _cfg(self) -> dict:
        return self.ig.config("homeassistant") if self.ig is not None else {}

    def enabled(self) -> bool:
        return bool(self.ig is not None and self.ig._row("homeassistant")["enabled"])

    def configured(self) -> bool:
        return bool(self._cfg().get("url") and self.ig._secret("ha.token"))

    def entities(self) -> list:
        return parse_entities(self._cfg().get("entities", ""))

    def state(self) -> tuple:
        if not self.enabled():
            return "ALSZIK", "Home Assistant kikapcsolva (Gépház → Integrációk)"
        if not self.configured():
            return "KORLÁTOZVA", "hiányzik a cím vagy a token"
        if self.last_error:
            return "KORLÁTOZVA", self.last_error
        return "KÉSZ", "helyi hálózat, csak olvasva"

    def _get(self, path: str, force: bool = False) -> dict:
        if not self.configured() or not (force or self.enabled()):
            raise HAError(self.state()[1] if not force else "hiányzik a cím vagy a token")
        url = check_url(self._cfg()["url"]) + path
        code, body = self.ig._http(url, headers={"Authorization": "Bearer " + self.ig._secret("ha.token"),
                                                 "Content-Type": "application/json"}, timeout=8)
        if code == 401:
            raise HAError("a token érvénytelen (401)")
        if code == 404:
            raise HAError("nincs ilyen entitás")
        if code != 200:
            raise HAError(f"a Home Assistant {code} hibát adott")
        try:
            return json.loads(body.decode("utf-8", "replace"))
        except ValueError:
            raise HAError("érthetetlen válasz")

    def ping(self, force: bool = False) -> str:
        d = self._get("/api/", force)
        return str(d.get("message") or "kapcsolat rendben")[:80]

    def read(self, entity: str) -> dict:
        entity = (entity or "").strip().lower()
        if not ENTITY_RE.match(entity):
            raise HAError("entitás-azonosító kell, pl. sensor.nappali_homerseklet")
        now = time.monotonic()
        c = self._cache.get(entity)
        if c and now - c[0] < TTL:
            return c[1]
        try:
            d = self._get("/api/states/" + urllib.parse.quote(entity))
            self.last_error = ""
        except Exception as e:
            self.last_error = str(e)[:160]
            raise
        a = d.get("attributes") or {}
        r = {"entity": entity, "name": " ".join(str(a.get("friendly_name") or entity).split())[:60],
             "state": " ".join(str(d.get("state", "?")).split())[:40], "unit": str(a.get("unit_of_measurement") or "")[:10],
             "changed": str(d.get("last_changed") or "")[:16].replace("T", " ")}
        self._cache[entity] = (now, r)
        return r

    def summary(self) -> list:
        out = []
        for e in self.entities():
            try:
                out.append(self.read(e))
            except HAError as x:
                out.append({"entity": e, "name": e, "state": "?", "unit": "", "error": str(x)})
        return out


def fmt(r: dict) -> str:
    v = r["state"] + (" " + r["unit"] if r.get("unit") else "")
    return f"{r['name']}: {v}" + (f" ({r['error']})" if r.get("error") else "")


def add_tools(tb, ha: HomeAssistant):
    from .tools import Tool, ToolError

    def t_state(entity=""):
        st, why = ha.state()
        if st == "ALSZIK" or not ha.configured():
            return f"nem végezhető el: {why}. Beállítás: Gépház → Integrációk → Home Assistant (cím, token, figyelt entitások)."
        try:
            if entity:
                return {"text": "Home Assistant – " + fmt(ha.read(entity))}
            if not ha.entities():
                st, why = ha.state()
                if st != "KÉSZ":
                    raise HAError(why)
                return {"text": "Nincs figyelt entitás. Gépház → Integrációk → Home Assistant → entities (pl. sensor.nappali_homerseklet)."}
            rows = ha.summary()
            return {"text": "Otthon (Home Assistant, csak olvasva):\n" + "\n".join("• " + fmt(r) for r in rows)}
        except HAError as e:
            raise ToolError(f"Home Assistant: {e}")

    tb.add(Tool("home.state", "Home Assistant állapot a helyi hálózatról, csak olvasva – egy entitás vagy a figyelt lista (entity?)",
                "read", {"entity": (str, False)}, t_state, untrusted_output=True, sensitive=True))
