"""Sherlock: magyar hírek gyűjtése, követése és rangsorolása (hírolvasó, helyben).

Mit csinál
- 25 magyar hírportál RSS/Atom csatornáit olvassa (egy portálhoz több csatorna is tartozhat; saját csatorna is felvehető);
- a híreket portálok között csoportosítja (ugyanarról a történetről több portál is ír), és pontozza;
- a „top 50 hír” listát a becsült népszerűség szerint rendezi.

Őszinteség a „népszerűségről”: a portálok közül nem adnak ki hírenkénti olvasottságot. A rangsor becslés:
a portál olvasottsági súlya (az alább megadott, publikált mérésekből) × frissesség + az, hogy hány különböző portál
közölte ugyanazt a történetet. Valódi kattintásszám nincs benne.

Biztonság
- csak http/https, 80/443-as port, csak publikus IP (a webolvasó ellenőrzése; DNS-rebinding és átirányítás ellen is);
- a letöltött tartalom nem megbízható adat: soha nem HTML-ként jelenik meg, a linkek csak http/https lehetnek;
- XML: az entitás-deklarációt (<!ENTITY) tartalmazó csatornát elutasítjuk; méret- és időkorlát;
- a lekérés semmilyen személyes adatot nem visz ki (csak a csatorna címét látja a kiszolgáló).
"""

import hashlib
import html
import json
import math
import os
import re
import threading
import unicodedata
import urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

MAX_ITEMS_PER_FEED = 60
MAX_CACHE_ITEMS = 700
MAX_AGE_H = 36                  # a toplistába csak ennél frissebb hír kerül
KEEP_AGE_H = 72                 # a gyorsítótárban ennyi ideig marad meg
MAX_FEED_BYTES = 1_500_000
MAX_EXTRA_FEEDS = 60
MIN_INTERVAL, MAX_INTERVAL, DEFAULT_INTERVAL = 300, 3600, 900
FAIL_BACKOFF = 3600             # 3 egymás utáni hiba után ennyi másodpercig nem próbálkozunk újra
UA = "Alfred-Sherlock/2.5 (+helyi hirolvaso)"

# ---------------------------------------------------------------------------------------------------------------
# Portálok. A rangsor 1–9. helye a DKT–Gemius 2026. januári mérése (napi átlagos valós felhasználók, ezer;
# forrás: Médiapiac / MediaFuture, 2026. február 11.; a lista 10. helyén a Femina női magazin állt, ez nem hírportál,
# ezért kimarad). A 10–25. hely SZERKESZTŐI BECSLÉS (nem mért adat) – a mérés alapján frissíthető.
# A csatornák közül az Index, az Origo és a Blikk címét harmadik fél (Feeder, Liferea) működőnek jelzi; a többi
# ismert URL-minta, amelyet az első lekérés igazol vagy elvet (a felületen „ellenőrizetlen” / „működik” / „hiba”).
# ---------------------------------------------------------------------------------------------------------------
PORTALS = [
    # id, név, hely, alap, napi olvasó (ezer) vagy None, csatornák [(url, címke)]
    ("index", "Index", 1, "gemius", 717, [("https://index.hu/24ora/rss/", "24 óra")]),
    ("telex", "Telex", 2, "gemius", 595, [("https://telex.hu/rss", "főoldal")]),
    ("blikk", "Blikk", 3, "gemius", 584, [("https://www.blikk.hu/rss/blikk", "főoldal")]),
    ("24hu", "24.hu", 4, "gemius", 582, [("https://24.hu/feed/", "főoldal")]),
    ("origo", "Origo", 5, "gemius", 571, [("https://www.origo.hu/contentpartner/rss/origoall/origo.xml", "összes"),
                                          ("https://www.origo.hu/publicapi/hu/rss/origo/articles", "cikkek")]),
    ("hvg", "HVG", 6, "gemius", 456, [("https://hvg.hu/rss", "főoldal")]),
    ("portfolio", "Portfolio", 7, "gemius", 431, [("https://www.portfolio.hu/rss/all.xml", "összes")]),
    ("444", "444", 8, "gemius", 364, [("https://444.hu/feed", "főoldal")]),
    ("bors", "Borsonline", 9, "gemius", 297, [("https://www.borsonline.hu/publicapi/hu/rss/bors/articles", "cikkek")]),
    ("magyarnemzet", "Magyar Nemzet", 10, "becsült", None, [("https://magyarnemzet.hu/feed", "főoldal")]),
    ("mandiner", "Mandiner", 11, "becsült", None, [("https://mandiner.hu/rss", "főoldal")]),
    ("nepszava", "Népszava", 12, "becsült", None, [("https://nepszava.hu/feed", "főoldal")]),
    ("hirado", "Híradó (MTVA)", 13, "becsült", None, [("https://hirado.hu/feed", "főoldal")]),
    ("rtl", "RTL Híradó", 14, "becsült", None, [("https://rtl.hu/rss", "főoldal")]),
    ("ripost", "Ripost", 15, "becsült", None, [("https://www.ripost.hu/publicapi/hu/rss/ripost/articles", "cikkek")]),
    ("vg", "Világgazdaság", 16, "becsült", None, [("https://www.vg.hu/rss", "főoldal")]),
    ("szabadeuropa", "Szabad Európa", 17, "becsült", None, [("https://www.szabadeuropa.hu/rss", "főoldal")]),
    ("atlatszo", "Átlátszó", 18, "becsült", None, [("https://atlatszo.hu/feed/", "főoldal")]),
    ("infostart", "Infostart", 19, "becsült", None, [("https://infostart.hu/rss", "főoldal")]),
    ("hirtv", "Hír TV", 20, "becsült", None, [("https://hirtv.hu/rss", "főoldal")]),
    ("atv", "ATV", 21, "becsült", None, [("https://www.atv.hu/rss", "főoldal")]),
    ("pestisracok", "PestiSrácok", 22, "becsült", None, [("https://pestisracok.hu/feed/", "főoldal")]),
    ("hang", "Magyar Hang", 23, "becsült", None, [("https://hang.hu/feed", "főoldal")]),
    ("napi", "Napi.hu", 24, "becsült", None, [("https://www.napi.hu/rss", "főoldal")]),
    ("narancs", "Magyar Narancs", 25, "becsült", None, [("https://magyarnarancs.hu/rss", "főoldal")]),
]
THIRD_PARTY_OK = {"https://index.hu/24ora/rss/", "https://www.origo.hu/contentpartner/rss/origoall/origo.xml",
                  "https://www.blikk.hu/rss/blikk", "https://www.origo.hu/publicapi/hu/rss/origo/articles"}

STOP = set("""hogy volt vannak nincs nincsen egy ezt azt amit mint után előtt miatt több lesz lett még csak meg már vagy
ahol kell lehet ebben abban erre arra szerint egyik másik minden mindig akkor mert mellett között ellen helyett
után által amely amelyek ennek annak lehet voltak""".split())
TAG_RE = re.compile(r"<[^>]+>")


def fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def tokens(title: str) -> set:
    return {w for w in re.findall(r"[a-z0-9]{4,}", fold(title)) if w not in STOP and w not in STOP_FOLDED}


STOP_FOLDED = {fold(w) for w in STOP}


def clean_text(s: str, limit: int) -> str:
    s = html.unescape(TAG_RE.sub(" ", s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s[:limit]


def norm_link(url: str) -> str:
    """Csak http/https; a követő (utm_*, fbclid…) paraméterek és a #töredék nélkül; különben ''."""
    url = (url or "").strip()
    if not url or len(url) > 600 or re.search(r"[\s<>\"']", url):
        return ""
    u = urllib.parse.urlsplit(url)
    if u.scheme not in ("http", "https") or not u.hostname or u.username or u.password:
        return ""
    q = [(k, v) for k, v in urllib.parse.parse_qsl(u.query, keep_blank_values=True)
         if not (k.lower().startswith("utm_") or k.lower() in ("fbclid", "gclid", "ref", "mc_cid", "mc_eid"))]
    return urllib.parse.urlunsplit((u.scheme, u.netloc, u.path or "/", urllib.parse.urlencode(q), ""))


def _ln(tag) -> str:
    return tag.rsplit("}", 1)[-1].lower() if isinstance(tag, str) else ""


def _child_text(el, *names) -> str:
    for c in el:
        if _ln(c.tag) in names and (c.text or "").strip():
            return c.text.strip()
    return ""


def parse_date(s: str):
    """-> epoch másodperc vagy None (RFC 822 és ISO 8601)."""
    s = (s or "").strip()
    if not s:
        return None
    try:
        d = parsedate_to_datetime(s)
    except (TypeError, ValueError, IndexError):
        d = None
    if d is None:
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.timestamp()


class FeedError(Exception):
    pass


def parse_feed(body: bytes, now: float) -> list:
    """RSS 2.0 / RSS 1.0 (RDF) / Atom -> [{title, link, ts, summary}] (újabb elöl, legfeljebb MAX_ITEMS_PER_FEED)."""
    if b"<!ENTITY" in body.upper():
        raise FeedError("a csatorna entitás-deklarációt tartalmaz – biztonsági okból elutasítva")
    try:
        root = ET.fromstring(body.lstrip(b"\xef\xbb\xbf \t\r\n"))
    except ET.ParseError as e:
        raise FeedError(f"nem érvényes XML ({str(e)[:60]})")
    kind = _ln(root.tag)
    if kind not in ("rss", "rdf", "feed"):
        raise FeedError("nem RSS/Atom csatorna")
    out = []
    for el in root.iter():
        if _ln(el.tag) not in ("item", "entry"):
            continue
        title = clean_text(_child_text(el, "title"), 220)
        link = ""
        for c in el:
            if _ln(c.tag) == "link":
                if c.get("href"):
                    if c.get("rel", "alternate") == "alternate" and not link:
                        link = c.get("href")
                elif (c.text or "").strip() and not link:
                    link = c.text.strip()
        link = norm_link(link)
        if not link:
            link = norm_link(_child_text(el, "guid", "id")) if _child_text(el, "guid", "id").startswith("http") else ""
        if not title or not link:
            continue
        ts = parse_date(_child_text(el, "pubdate", "published", "date", "updated"))
        if ts is None or ts > now + 600:         # hiányzó vagy jövőbeli dátum: a lekérés ideje
            ts = now
        summary = clean_text(_child_text(el, "description", "summary", "encoded", "content"), 260)
        out.append({"title": title, "link": link, "ts": ts, "summary": summary})
        if len(out) >= MAX_ITEMS_PER_FEED:
            break
    return out


def similar(a: set, b: set) -> bool:
    if not a or not b:
        return False
    inter = len(a & b)
    if inter < 2:
        return False
    return inter / len(a | b) >= 0.5 or (inter >= 4 and inter / min(len(a), len(b)) >= 0.7)


def ago(sec: float) -> str:
    m = int(max(0, sec) // 60)
    if m < 1:
        return "most"
    if m < 60:
        return f"{m} perce"
    h = m // 60
    return f"{h} órája" if h < 48 else f"{h // 24} napja"


class Sherlock:
    def __init__(self, reader=None, clock=datetime.now, bus=None, cache_path=None, feeds_file=None,
                 portals=None, fetch=None, interval=DEFAULT_INTERVAL, workers=6, timeout=8.0):
        from .webread import WebReader
        self.reader = reader or WebReader(timeout=timeout, max_bytes=MAX_FEED_BYTES)
        self.clock, self.bus = clock, bus
        self.cache_path, self.feeds_file = cache_path, feeds_file
        self.fetch_url = fetch or self._fetch_real           # (url) -> bytes; teszthez kiváltható
        self.interval = min(MAX_INTERVAL, max(MIN_INTERVAL, int(interval)))
        self.workers = workers
        self.lock = threading.RLock()
        self.portals = {}
        self.feeds = []                                       # {url, portal, label, extra}
        for pid, name, rank, basis, readers, feeds in (portals or PORTALS):
            self.portals[pid] = {"id": pid, "name": name, "rank": rank, "basis": basis, "readers": readers}
            for url, label in feeds:
                self.feeds.append({"url": url, "portal": pid, "label": label, "extra": False})
        self.n_portals = len(self.portals)
        self.items = {}                                       # id -> {title, link, portal, ts, summary}
        self.fstat = {}                                       # url -> {ok, err, last, n, fails}
        self.last_refresh = None
        self.refreshing = False
        self.following = False
        self._stop = threading.Event()
        self._thread = None
        self._topcache = None
        self.load_extra()
        self.load_cache()

    # ------------------------------------------------------------------ saját csatornák és gyorsítótár
    def load_extra(self):
        if not self.feeds_file or not os.path.isfile(self.feeds_file):
            return
        try:
            with open(self.feeds_file, encoding="utf-8") as f:
                lines = f.read().splitlines()
        except OSError:
            return
        known = {f["url"] for f in self.feeds}
        for ln in lines[:MAX_EXTRA_FEEDS * 2]:
            ln = ln.strip()
            if not ln or ln.startswith("#"):
                continue
            parts = [p.strip() for p in ln.split("|")]
            url = norm_link(parts[0])
            if not url or url in known or sum(1 for f in self.feeds if f["extra"]) >= MAX_EXTRA_FEEDS:
                continue
            pid = parts[2] if len(parts) > 2 and parts[2] in self.portals else "extra"
            if pid == "extra" and "extra" not in self.portals:
                self.portals["extra"] = {"id": "extra", "name": "Saját források", "rank": self.n_portals + 1,
                                         "basis": "saját", "readers": None}
            self.feeds.append({"url": url, "portal": pid, "label": (parts[1] if len(parts) > 1 and parts[1] else url)[:60],
                               "extra": True})
            known.add(url)

    def add_feed(self, url: str, name: str = "", portal: str = "") -> dict:
        """Új saját csatorna (a hívó előtte jóváhagyást kért). Csak publikus http/https cím."""
        from .webread import WebReadError
        u = norm_link(url)
        if not u:
            raise FeedError("érvénytelen csatornacím (csak http/https)")
        try:
            self.reader.check(u)
        except WebReadError as e:
            raise FeedError(str(e))
        with self.lock:
            if any(f["url"] == u for f in self.feeds):
                raise FeedError("ez a csatorna már szerepel a listában")
            if sum(1 for f in self.feeds if f["extra"]) >= MAX_EXTRA_FEEDS:
                raise FeedError(f"legfeljebb {MAX_EXTRA_FEEDS} saját csatorna vehető fel")
            line = " | ".join([u, clean_text(name, 60) or u, portal if portal in self.portals else ""]).rstrip(" |")
            if self.feeds_file:
                os.makedirs(os.path.dirname(self.feeds_file) or ".", exist_ok=True)
                fd = os.open(self.feeds_file, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
                with os.fdopen(fd, "a", encoding="utf-8") as f:
                    f.write(line + "\n")
            pid = portal if portal in self.portals else "extra"
            if pid == "extra" and "extra" not in self.portals:
                self.portals["extra"] = {"id": "extra", "name": "Saját források", "rank": self.n_portals + 1,
                                         "basis": "saját", "readers": None}
            f = {"url": u, "portal": pid, "label": clean_text(name, 60) or u, "extra": True}
            self.feeds.append(f)
            self._topcache = None
        return f

    def load_cache(self):
        if not self.cache_path or not os.path.isfile(self.cache_path):
            return
        try:
            with open(self.cache_path, encoding="utf-8") as f:
                d = json.load(f)
            for it in d.get("items", []):
                if it.get("portal") in self.portals and norm_link(it.get("link", "")) == it.get("link"):
                    self.items[self._id(it["link"])] = {k: it[k] for k in ("title", "link", "portal", "ts", "summary")}
            self.fstat = {u: s for u, s in d.get("fstat", {}).items() if isinstance(s, dict)}
            self.last_refresh = d.get("last_refresh")
        except (OSError, ValueError, KeyError, TypeError):
            self.items, self.fstat, self.last_refresh = {}, {}, None

    def save_cache(self):
        if not self.cache_path:
            return
        with self.lock:
            newest = sorted(self.items.values(), key=lambda i: -i["ts"])[:MAX_CACHE_ITEMS]
            data = {"items": newest, "fstat": self.fstat, "last_refresh": self.last_refresh}
        tmp = self.cache_path + ".tmp"
        try:
            os.makedirs(os.path.dirname(self.cache_path) or ".", exist_ok=True)
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            os.replace(tmp, self.cache_path)
        except OSError:
            pass

    @staticmethod
    def _id(link: str) -> str:
        return hashlib.sha1(link.encode()).hexdigest()[:12]

    # ------------------------------------------------------------------ letöltés
    def _fetch_real(self, url: str) -> bytes:
        from .webread import WebReadError, MAX_REDIRECTS
        import http.client
        for _ in range(MAX_REDIRECTS + 1):
            c = self.reader.check(url)
            try:
                status, hdr, body = self.reader.fetch(c["scheme"], c["host"], c["port"], c["ip"], c["target"],
                                                      self.reader.timeout, MAX_FEED_BYTES)
            except (OSError, http.client.HTTPException) as e:
                raise FeedError(f"nem érhető el ({type(e).__name__})")
            if status in (301, 302, 303, 307, 308) and hdr.get("location"):
                url = urllib.parse.urljoin(c["url"], hdr["location"])
                continue
            if status != 200:
                raise FeedError(f"HTTP {status}")
            if len(body) > MAX_FEED_BYTES:
                raise FeedError("túl nagy csatorna")
            return body
        raise FeedError("túl sok átirányítás")

    def preview(self) -> dict:
        """A jóváhagyás előtt: mit fogunk lekérni (csak címek, semmi személyes)."""
        with self.lock:
            hosts = []
            for f in self.feeds:                                  # rangsor szerint (a legolvasottabb elöl)
                h = urllib.parse.urlsplit(f["url"]).hostname
                if h not in hosts:
                    hosts.append(h)
            return {"feeds": len(self.feeds), "hosts": hosts, "portals": len({f["portal"] for f in self.feeds})}

    def _one(self, f: dict, now: float):
        url = f["url"]
        st = self.fstat.get(url, {})
        if st.get("fails", 0) >= 3 and now - st.get("last", 0) < FAIL_BACKOFF:
            return url, None, "kihagyva (3 egymás utáni hiba után 1 órát vár)"
        try:
            items = parse_feed(self.fetch_url(url), now)
            return url, items, None
        except FeedError as e:
            return url, None, str(e)
        except Exception as e:                      # WebReadError, hálózati hiba stb.
            return url, None, str(e)[:120] or type(e).__name__

    def refresh(self) -> dict:
        """Az összes csatorna lekérése. -> {ok, failed, skipped, new, total_items}"""
        with self.lock:
            if self.refreshing:
                return {"busy": True, "ok": 0, "failed": 0, "skipped": 0, "new": 0, "total_items": len(self.items)}
            self.refreshing = True
            feeds = list(self.feeds)
        now = self.clock().timestamp()
        ok = failed = skipped = new = 0
        try:
            with ThreadPoolExecutor(max_workers=self.workers) as ex:
                results = list(ex.map(lambda f: (f, self._one(f, now)), feeds))
            with self.lock:
                for f, (url, items, err) in results:
                    st = self.fstat.setdefault(url, {"ok": None, "err": "", "last": 0, "n": 0, "fails": 0})
                    if items is None and err and err.startswith("kihagyva"):
                        skipped += 1
                        continue
                    st["last"] = now
                    if items is None:
                        st.update(ok=False, err=err or "hiba", fails=st.get("fails", 0) + 1)
                        failed += 1
                        continue
                    st.update(ok=True, err="", fails=0, n=len(items))
                    ok += 1
                    for it in items:
                        iid = self._id(it["link"])
                        if iid not in self.items:
                            new += 1
                            self.items[iid] = {"title": it["title"], "link": it["link"], "portal": f["portal"],
                                               "ts": it["ts"], "summary": it["summary"]}
                cutoff = now - KEEP_AGE_H * 3600
                self.items = {k: v for k, v in self.items.items() if v["ts"] >= cutoff}
                if len(self.items) > MAX_CACHE_ITEMS:
                    keep = sorted(self.items.items(), key=lambda kv: -kv[1]["ts"])[:MAX_CACHE_ITEMS]
                    self.items = dict(keep)
                self.last_refresh = now
                self._topcache = None
        finally:
            with self.lock:
                self.refreshing = False
        self.save_cache()
        res = {"ok": ok, "failed": failed, "skipped": skipped, "new": new, "total_items": len(self.items),
               "feeds": len(feeds)}
        if self.bus:
            self.bus.publish("news.updated", **{k: res[k] for k in ("ok", "failed", "new", "feeds")})
        return res

    # ------------------------------------------------------------------ követés (háttérszál)
    def follow(self, interval: int = None) -> str:
        with self.lock:
            if interval:
                self.interval = min(MAX_INTERVAL, max(MIN_INTERVAL, int(interval)))
            if self.following:
                return f"A követés már fut ({self.interval // 60} percenként)."
            self.following = True
            self._stop.clear()
            self._thread = threading.Thread(target=self._loop, daemon=True, name="sherlock")
            self._thread.start()
        if self.bus:
            self.bus.publish("news.follow", on=True, minutes=self.interval // 60)
        return f"Követés elindítva: {self.interval // 60} percenként frissítem a híreket."

    def _loop(self):
        while not self._stop.is_set():
            try:
                self.refresh()
            except Exception:
                pass
            if self._stop.wait(self.interval):
                break

    def unfollow(self) -> str:
        with self.lock:
            was = self.following
            self.following = False
            self._stop.set()
        if was and self.bus:
            self.bus.publish("news.follow", on=False, minutes=0)
        return "A követést leállítottam." if was else "A követés nem futott."

    def close(self):
        self.unfollow()
        t = self._thread
        if t and t.is_alive() and t is not threading.current_thread():
            t.join(2)

    # ------------------------------------------------------------------ rangsor
    def _weight(self, pid: str) -> float:
        p = self.portals.get(pid)
        rank = p["rank"] if p else self.n_portals + 1
        return 1.0 + max(0, self.n_portals + 1 - rank) / self.n_portals

    def _ranked(self) -> list:
        """Csoportosított, pontozott hírek (pontszám szerint csökkenő). Gyorsítótárazott a következő frissítésig."""
        with self.lock:
            if self._topcache is not None:
                return self._topcache
            self._topcache = self._group(MAX_AGE_H)
            return self._topcache

    def ranked_window(self, hours: int) -> list:
        """6.3 hírtérkép: ugyanaz a csoportosítás tetszőleges ablakra (legfeljebb a tár KEEP_AGE_H órája)."""
        hours = max(1, min(int(hours), KEEP_AGE_H))
        if hours == MAX_AGE_H:
            return self._ranked()
        with self.lock:
            if self._topcache is None:                    # a frissítés ezt nullázza -> az ablak-tár is érvénytelen
                self._topcache = self._group(MAX_AGE_H)
            c = getattr(self, "_wcache", None)
            if c and c[0] == hours and c[2] is self._topcache:
                return c[1]
            out = self._group(hours)
            self._wcache = (hours, out, self._topcache)
            return out

    def _group(self, max_age_h: float) -> list:
        with self.lock:
            now = self.clock().timestamp()
            pool = [dict(v, id=k) for k, v in self.items.items() if now - v["ts"] <= max_age_h * 3600]
            pool.sort(key=lambda i: -i["ts"])
            for it in pool:
                it["tok"] = tokens(it["title"])
            parent = list(range(len(pool)))

            def find(x):
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                return x
            for i in range(len(pool)):
                for j in range(i + 1, len(pool)):
                    if pool[i]["portal"] != pool[j]["portal"] and similar(pool[i]["tok"], pool[j]["tok"]):
                        a, b = find(i), find(j)
                        if a != b:
                            parent[b] = a
            groups = {}
            for i in range(len(pool)):
                groups.setdefault(find(i), []).append(pool[i])
            out = []
            for g in groups.values():
                best = max(g, key=lambda i: (self._weight(i["portal"]), i["ts"]))
                newest = max(i["ts"] for i in g)
                portals = []
                for i in sorted(g, key=lambda i: -self._weight(i["portal"])):
                    n = self.portals.get(i["portal"], {}).get("name", i["portal"])
                    if n not in portals:
                        portals.append(n)
                age_h = max(0.0, (now - newest) / 3600)
                rec = 0.5 ** (age_h / 6)
                cov = len(portals)
                score = (self._weight(best["portal"]) + min(cov - 1, 5) * 0.6) * rec
                out.append({"id": best["id"], "title": best["title"], "link": best["link"], "portal": best["portal"],
                            "source": self.portals.get(best["portal"], {}).get("name", best["portal"]),
                            "ts": newest, "age_min": int((now - newest) // 60), "coverage": cov,
                            "portals": portals[:8], "summary": best["summary"], "score": round(score, 3)})
            out.sort(key=lambda x: (-x["score"], -x["ts"]))
            return out

    def top(self, n: int = 50, portal: str = "", query: str = "") -> list:
        rows = self._ranked()
        if portal:
            p = fold(portal)
            keep = []
            for r in rows:
                names = [fold(x) for x in r["portals"]] + [fold(r["portal"])]
                if any(p == x or p in x for x in names):
                    keep.append(r)
            rows = keep
        if query:
            q = fold(query)
            rows = [r for r in rows if q in fold(r["title"]) or q in fold(r["summary"])]
        return rows[:max(1, min(int(n), 100))]

    # ------------------------------------------------------------------ nézetek
    def feed_state(self, f: dict) -> str:
        st = self.fstat.get(f["url"])
        if not st or st.get("ok") is None:
            return "ellenőrizetlen"
        return "működik" if st["ok"] else "hiba"

    def portals_view(self) -> list:
        now = self.clock().timestamp()
        with self.lock:
            counts = {}
            for v in self.items.values():
                if now - v["ts"] <= MAX_AGE_H * 3600:
                    counts[v["portal"]] = counts.get(v["portal"], 0) + 1
            out = []
            for pid, p in sorted(self.portals.items(), key=lambda kv: kv[1]["rank"]):
                fs = [f for f in self.feeds if f["portal"] == pid]
                states = [self.feed_state(f) for f in fs]
                state = "működik" if "működik" in states else "hiba" if "hiba" in states else "ellenőrizetlen"
                errs = [self.fstat[f["url"]]["err"] for f in fs
                        if self.fstat.get(f["url"], {}).get("ok") is False and self.fstat[f["url"]].get("err")]
                out.append({"id": pid, "name": p["name"], "rank": p["rank"], "basis": p["basis"],
                            "readers": p["readers"], "feeds": len(fs), "state": state,
                            "items": counts.get(pid, 0), "error": errs[0] if errs else ""})
            return out

    def status(self) -> dict:
        now = self.clock().timestamp()
        with self.lock:
            fs = list(self.feeds)
            ok = sum(1 for f in fs if self.fstat.get(f["url"], {}).get("ok") is True)
            bad = sum(1 for f in fs if self.fstat.get(f["url"], {}).get("ok") is False)
            return {"following": self.following, "interval_min": self.interval // 60, "refreshing": self.refreshing,
                    "feeds": len(fs), "ok": ok, "failed": bad, "unchecked": len(fs) - ok - bad,
                    "last_refresh": datetime.fromtimestamp(self.last_refresh).isoformat(timespec="seconds")
                    if self.last_refresh else None,
                    "last_age": ago(now - self.last_refresh) if self.last_refresh else None,
                    "items": len(self.items)}

    def view(self, n: int = 50) -> dict:
        now = self.clock().timestamp()
        top = self.top(n)
        return {"status": self.status(), "portals": self.portals_view(),
                "top": [dict(t, ago=ago(now - t["ts"])) for t in top]}

    # ------------------------------------------------------------------ szöveges kimenet (chat)
    def text_top(self, n: int = 10, portal: str = "", query: str = "") -> str:
        rows = self.top(n, portal, query)
        st = self.status()
        if not rows:
            if not st["last_refresh"]:
                return ("Még nincs betöltött hír. Írd: „sherlock, frissítsd a híreket” (egyszeri lekérés), vagy "
                        "„kövesd a híreket” (folyamatos követés) – mindkettőhöz jóváhagyás kell.")
            return "Nincs találat ebben a szűrésben."
        now = self.clock().timestamp()
        lines = [f"Top {len(rows)} hír (becsült népszerűség; utolsó frissítés: {st['last_age']}):"]
        for i, r in enumerate(rows, 1):
            more = f", {r['coverage']} portál írja" if r["coverage"] > 1 else ""
            lines.append(f"{i}. {r['title']} – {r['source']} ({ago(now - r['ts'])}{more})\n   {r['link']}")
        return "\n".join(lines)

    def text_portals(self) -> str:
        rows = self.portals_view()
        lines = ["Top 25 magyar hírportál (olvasottság szerint; 1–9: DKT–Gemius 2026. január, napi valós felhasználók; "
                 "10–25: szerkesztői becslés):"]
        for r in rows:
            reach = f"{r['readers']} ezer/nap" if r["readers"] else "becsült hely"
            lines.append(f"{r['rank']}. {r['name']} – {reach} · csatorna: {r['state']}"
                         + (f" ({r['error']})" if r["error"] else ""))
        return "\n".join(lines)

    def text_status(self) -> str:
        s = self.status()
        t = [f"Sherlock: {s['feeds']} csatorna ({s['ok']} működik, {s['failed']} hibás, {s['unchecked']} még ellenőrizetlen), "
             f"{s['items']} hír a tárban."]
        t.append(f"Követés: {'be, ' + str(s['interval_min']) + ' percenként' if s['following'] else 'ki'}."
                 + (f" Utolsó frissítés: {s['last_age']}." if s["last_age"] else " Még nem frissült."))
        return " ".join(t)

    def text_refresh(self, r: dict) -> str:
        if r.get("busy"):
            return "A frissítés már fut."
        bad = [f"{self.portals[f['portal']]['name']}" + (f" ({f['label']})" if f["label"] not in ("főoldal",) else "")
               for f in self.feeds if self.fstat.get(f["url"], {}).get("ok") is False]
        t = (f"Frissítve: {r['ok']}/{r['feeds']} csatorna működött, {r['new']} új hír, {r['total_items']} hír a tárban.")
        if bad:
            t += "\nNem érhető el: " + ", ".join(sorted(set(bad))[:12]) + (" …" if len(set(bad)) > 12 else "")
        return t
