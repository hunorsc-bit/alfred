"""7.1-C1: Olvasólista (saját RSS/Atom csatornák) és világhírek – Vision (sherlock), helyben.

- `rss.add`: saját csatorna (blog, szakmai oldal, YouTube-csatorna RSS-e) – nem hírportál, ezért nem keveredik a
  magyar hírek rangsorába; jóváhagyással, csak publikus http/https cím (a Sherlock webolvasó-ellenőrzésével).
- `rss.list` / `rss.search`: a már letöltött tételekből, hálózat nélkül.
- `news.world`: néhány nagy nemzetközi hírforrás (angolul) csatornái – szintén a már letöltött tételekből.
- Letöltés csak a jóváhagyott hírfrissítéssel (news.refresh / news.follow) együtt: új hálózati út nincs,
  ugyanaz a letöltő (méret- és időkorlát, publikus IP, XML-entitás tiltva).
- Minden letöltött szöveg idegen tartalom: csak szövegként jelenik meg, a linkek csak http/https.
"""
import json
import os
import threading
import urllib.parse

from .sherlock import FeedError, ago, clean_text, fold, norm_link, parse_feed

MAX_FEEDS = 40
MAX_ITEMS = 400
KEEP_DAYS = 30
WORLD = [  # (url, forrás) – nyilvános, kulcs nélküli csatornák
    ("https://feeds.bbci.co.uk/news/world/rss.xml", "BBC World"),
    ("https://www.theguardian.com/world/rss", "The Guardian"),
    ("https://rss.dw.com/rdf/rss-en-world", "DW"),
    ("https://www.aljazeera.com/xml/rss/all.xml", "Al Jazeera"),
    ("https://feeds.npr.org/1004/rss.xml", "NPR World"),
    ("https://www.france24.com/en/rss", "France 24"),
]


class ReadError(Exception):
    pass


class Reading:
    def __init__(self, news, path=None, clock=None):
        self.news, self.path = news, path
        self.clock = clock or news.clock
        self.lock = threading.RLock()
        self.feeds = []          # [{url, name}]
        self.items = {}          # link -> {title, link, ts, summary, feed, group}
        self.fstat = {}          # url -> {ok, err, last}
        self.last = None
        self._load()

    # ---------------------------------------------------------------- tárolás
    def _load(self):
        if not self.path or not os.path.isfile(self.path):
            return
        try:
            with open(self.path, encoding="utf-8") as f:
                d = json.load(f)
            self.feeds = [{"url": u, "name": clean_text(x.get("name", ""), 60) or u}
                          for x in d.get("feeds", [])[:MAX_FEEDS] if (u := norm_link(x.get("url", "")))]
            for it in d.get("items", [])[:MAX_ITEMS]:
                if norm_link(it.get("link", "")) == it.get("link") and it.get("group") in ("own", "world"):
                    self.items[it["link"]] = {k: it.get(k) for k in ("title", "link", "ts", "summary", "feed", "group")}
            self.last = d.get("last")
        except (OSError, ValueError, TypeError, AttributeError):
            self.feeds, self.items, self.last = [], {}, None

    def _save(self):
        if not self.path:
            return
        with self.lock:
            items = sorted(self.items.values(), key=lambda i: -(i["ts"] or 0))[:MAX_ITEMS]
            data = {"feeds": self.feeds, "items": items, "last": self.last}
        tmp = self.path + ".tmp"
        try:
            os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            os.replace(tmp, self.path)
        except OSError:
            pass

    # ---------------------------------------------------------------- csatornák
    def check(self, url: str) -> str:
        from .webread import WebReadError
        u = norm_link(url)
        if not u:
            raise ReadError("érvénytelen csatornacím (csak http/https)")
        try:
            self.news.reader.check(u)
        except WebReadError as e:
            raise ReadError(str(e))
        return u

    def add(self, url: str, name: str = "") -> dict:
        u = self.check(url)
        with self.lock:
            if any(f["url"] == u for f in self.feeds) or any(w[0] == u for w in WORLD):
                raise ReadError("ez a csatorna már szerepel")
            if len(self.feeds) >= MAX_FEEDS:
                raise ReadError(f"legfeljebb {MAX_FEEDS} saját csatorna vehető fel")
            f = {"url": u, "name": clean_text(name, 60) or (urllib.parse.urlsplit(u).hostname or u)}
            self.feeds.append(f)
        n = self._fetch_one(u, f["name"], "own")
        self._save()
        return {**f, "items": n, "error": self.fstat.get(u, {}).get("err", "")}

    def _fetch_one(self, url, name, group) -> int:
        now = self.clock().timestamp()
        try:
            got = parse_feed(self.news.fetch_url(url), now)
        except FeedError as e:
            self.fstat[url] = {"ok": False, "err": str(e)[:120], "last": now}
            return 0
        except Exception as e:                       # hálózati / webolvasó-hiba
            self.fstat[url] = {"ok": False, "err": (str(e) or type(e).__name__)[:120], "last": now}
            return 0
        with self.lock:
            for it in got:
                self.items.setdefault(it["link"], {**it, "feed": name, "group": group})
            self.fstat[url] = {"ok": True, "err": "", "last": now, "n": len(got)}
        return len(got)

    def refresh(self) -> dict:
        """A jóváhagyott hírfrissítéssel együtt fut (saját + világ-csatornák)."""
        jobs = [(f["url"], f["name"], "own") for f in list(self.feeds)] + [(u, name, "world") for u, name in WORLD]
        for u, name, g in jobs:
            self._fetch_one(u, name, g)
        ok = sum(1 for u, _, _ in jobs if self.fstat.get(u, {}).get("ok"))
        bad = len(jobs) - ok
        now = self.clock().timestamp()
        with self.lock:
            cut = now - KEEP_DAYS * 86400
            self.items = {k: v for k, v in self.items.items() if (v["ts"] or now) >= cut}
            self.last = now
        self._save()
        return {"ok": ok, "failed": bad}

    # ---------------------------------------------------------------- olvasás
    def list_items(self, group="own", query="", n=10) -> list:
        q = [w for w in fold(query or "").split() if len(w) > 1]
        with self.lock:
            its = [i for i in self.items.values() if i["group"] == group]
        if q:
            its = [i for i in its if all(w in fold(i["title"] + " " + (i.get("summary") or "") + " " + i["feed"]) for w in q)]
        its.sort(key=lambda i: -(i["ts"] or 0))
        now = self.clock().timestamp()
        return [{**i, "ago": ago(now - (i["ts"] or now))} for i in its[:max(1, min(int(n or 10), 30))]]

    def _lines(self, its) -> str:
        return "\n".join(f"{k}. {i['title']} ({i['feed']}, {i['ago']})\n   {i['link']}" for k, i in enumerate(its, 1))

    def text_list(self, n=10) -> str:
        if not self.feeds:
            return "Még nincs saját csatornád. Felvétel: „rss: https://pelda.hu/feed” (jóváhagyással)."
        head = "Saját csatornák (" + str(len(self.feeds)) + "): " + ", ".join(
            f["name"] + ("" if self.fstat.get(f["url"], {}).get("ok", True) else " ⚠") for f in self.feeds)
        its = self.list_items("own", "", n)
        if not its:
            return head + "\n\nMég nincs letöltött tétel – „frissítsd a híreket” (jóváhagyással) a saját csatornákat is hozza."
        return head + "\n\nLegújabb:\n" + self._lines(its)

    def text_search(self, query, n=10) -> str:
        its = self.list_items("own", query, n)
        if not its:
            return f"Nincs találat a saját csatornáidban erre: „{query}”."
        return f"Találatok a saját csatornáidban („{query}”):\n" + self._lines(its)

    def text_world(self, n=10, query="") -> str:
        its = self.list_items("world", query, n)
        if not its:
            if query:
                return f"Nincs világhír erre: „{query}”."
            return ("Még nincs letöltött világhír. „frissítsd a híreket” (jóváhagyással) a nemzetközi forrásokat is hozza: "
                    + ", ".join(w[1] for w in WORLD) + ".")
        return "Világhírek (angol nyelvű források):\n" + self._lines(its)

    def tile(self) -> dict:
        its = self.list_items("own", "", 5)
        return {"feeds": len(self.feeds), "failed": sum(1 for f in self.feeds if not self.fstat.get(f["url"], {}).get("ok", True)),
                "items": [{k: i[k] for k in ("title", "link", "feed", "ago")} for i in its],
                "last_age": ago(self.clock().timestamp() - self.last) if self.last else ""}


def add_tools(tb, path=None):
    from .tools import Tool, ToolError, ToolOffline

    news = tb.news
    if not hasattr(news, "fetch_url") or not hasattr(news, "reader"):
        return None
    if path is None and getattr(news, "cache_path", None):
        path = os.path.join(os.path.dirname(news.cache_path), "olvasolista.json")
    rd = tb.reading = Reading(news, path)

    orig = news.refresh                                      # a jóváhagyott hírfrissítés a saját és világ-csatornákat is hozza

    def refresh_all(*a, **k):
        r = orig(*a, **k)
        try:
            rd.refresh()
        except Exception:
            pass
        return r
    news.refresh = refresh_all

    def online():
        if not tb.oracle.online():
            raise ToolOffline("offline vagyok, csatornát most nem tudok felvenni.")

    def prep(args):
        online()
        try:
            rd.check(args["url"])
        except ReadError as e:
            raise ToolError(str(e))
        return args

    def t_add(url, name=None):
        try:
            f = rd.add(url, name or "")
        except ReadError as e:
            raise ToolError(str(e))
        tail = (f"{f['items']} tétel letöltve." if f["items"] else f"Letölteni most nem sikerült ({f['error'] or 'nincs tétel'}); "
                "a következő hírfrissítésnél újrapróbálom.")
        return {"text": f"Olvasólistához adva: {f['name']} ({f['url']}). {tail}", "untrusted_external": True}

    tb.add(Tool("rss.add", "saját RSS/Atom csatorna az Olvasólistára (blog, szakmai oldal; url, name?; jóváhagyás kell)",
                "external", {"url": (str, True), "name": (str, False)}, t_add, prepare=prep))
    tb.add(Tool("rss.list", "az Olvasólista: saját csatornák és a legújabb tételek (n?) – a már letöltöttekből", "read",
                {"n": (int, False)}, lambda n=None: {"text": rd.text_list(n or 10), "untrusted_external": True}, untrusted_output=True))
    tb.add(Tool("rss.search", "keresés a saját csatornák tételei között (query, n?)", "read",
                {"query": (str, True), "n": (int, False)},
                lambda query, n=None: {"text": rd.text_search(query, n or 10), "untrusted_external": True}, untrusted_output=True))
    tb.add(Tool("news.world", "világhírek nemzetközi forrásokból (BBC, Guardian, DW …; n?, query?) – a már letöltöttekből",
                "read", {"n": (int, False), "query": (str, False)},
                lambda n=None, query=None: {"text": rd.text_world(n or 10, query or ""), "untrusted_external": True},
                untrusted_output=True))
    return rd
