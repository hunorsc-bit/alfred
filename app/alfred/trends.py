"""Atlas – Trendek (W11, a last30days mintájára, helyben): követett témák említései a hírforrásokban, heti összegzés.

- Forrás: a Vision (Sherlock) által már letöltött RSS-hírek (új hálózati forrás nincs). A találatokat naponta eltárolja
  (trend_hits), így a 7 napos összevetés akkor is működik, ha a hírgyorsítótár csak 2 napot tart.
- A hírcím IDEGEN TARTALOM: a modell nem kap belőle eszközt; a számokat a kód számolja; link csak https.
"""
import json
import re
from datetime import datetime, timedelta

SCHEMA = """
CREATE TABLE IF NOT EXISTS trend_topics(topic TEXT PRIMARY KEY, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS trend_hits(day TEXT NOT NULL, topic TEXT NOT NULL, link TEXT NOT NULL, title TEXT NOT NULL, portal TEXT DEFAULT '',
  PRIMARY KEY(topic, link));
"""


def _fold(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _stem(topic: str) -> list:
    """„alumíniumár” -> [„aluminium”, „ar”]-szerű keresőtöredékek (ragozott alakokra is talál)."""
    words = [w for w in re.split(r"[\s,;/]+", _fold(topic)) if len(w) > 1]
    out = []
    for w in words:
        w = re.sub(r"(ar|arak|arai|arat)$", "", w) if len(w) > 6 and re.search(r"(ar|arak|arai|arat)$", w) else w
        out.append(w[:max(4, len(w) - 2)] if len(w) > 6 else w)
    return out


class TrendError(Exception):
    pass


class Trends:
    def __init__(self, store, news=None, clock=datetime.now):
        self.store, self.news, self.clock = store, news, clock
        store.db.executescript(SCHEMA)
        store.db.commit()

    @property
    def db(self):
        return self.store.db

    def topics(self) -> list:
        return [r[0] for r in self.db.execute("SELECT topic FROM trend_topics ORDER BY topic").fetchall()]

    def add(self, topic: str) -> bool:
        t = " ".join(str(topic or "").split())[:60]
        if not t:
            raise TrendError("melyik témát kövessem?")
        if len(self.topics()) >= 20:
            raise TrendError("legfeljebb 20 téma követhető")
        with self.db.lock:
            n = self.db.execute("INSERT OR IGNORE INTO trend_topics(topic,created) VALUES(?,?)", (t, self.clock().isoformat())).rowcount
            self.db.commit()
        return bool(n)

    def remove(self, topic: str) -> bool:
        with self.db.lock:
            n = self.db.execute("DELETE FROM trend_topics WHERE topic=? COLLATE NOCASE", (topic.strip(),)).rowcount
            self.db.execute("DELETE FROM trend_hits WHERE topic=? COLLATE NOCASE", (topic.strip(),))
            self.db.commit()
        return bool(n)

    def scan(self) -> int:
        """A hírgyorsítótár átnézése a követett témákra; új találatok mentése. -> új találatok száma"""
        items = []
        if self.news is not None:
            try:
                with self.news.lock:
                    items = list(self.news.items.values())
            except Exception:
                items = []
        new = 0
        tps = self.topics()
        with self.db.lock:
            for it in items:
                hay = _fold(it.get("title", "") + " " + it.get("summary", ""))
                for t in tps:
                    if all(s in hay for s in _stem(t)):
                        day = datetime.fromtimestamp(it.get("ts") or self.clock().timestamp()).date().isoformat()
                        link = it.get("link", "")
                        n = self.db.execute("INSERT OR IGNORE INTO trend_hits(day,topic,link,title,portal) VALUES(?,?,?,?,?)",
                                            (day, t, link, str(it.get("title", ""))[:200], str(it.get("portal", ""))[:60])).rowcount
                        new += n
            self.db.commit()
        return new

    def digest(self, days=7) -> list:
        self.scan()
        today = self.clock().date()
        a, b = (today - timedelta(days=days)).isoformat(), (today - timedelta(days=2 * days)).isoformat()
        out = []
        for t in self.topics():
            cur = self.db.execute("SELECT title, link, portal, day FROM trend_hits WHERE topic=? AND day>? ORDER BY day DESC", (t, a)).fetchall()
            prev = self.db.execute("SELECT COUNT(*) FROM trend_hits WHERE topic=? AND day>? AND day<=?", (t, b, a)).fetchone()[0]
            out.append({"topic": t, "count": len(cur), "prev": prev,
                        "items": [{"title": r[0], "link": r[1] if str(r[1]).startswith("https://") else "", "portal": r[2], "day": r[3]} for r in cur[:5]]})
        return sorted(out, key=lambda x: -x["count"])


def add_tools(tb, tr: Trends):
    from .tools import Tool, ToolError
    tb.trends = tr

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except TrendError as e:
                raise ToolError(str(e))
        return w

    def t_topics(action="list", topic=""):
        a = _fold(action)
        if a.startswith(("add", "kov", "uj", "fel")):
            names = [x.strip() for x in re.split(r",|;|\bés\b", topic) if x.strip()]
            added = [n for n in names if tr.add(n)]
            return {"text": ("Követem: " + ", ".join(added)) if added else "Ezeket már követem."}
        if a.startswith(("rem", "tor", "ne ", "leall")):
            return {"text": "Nem követem tovább: " + topic if tr.remove(topic) else "Nincs ilyen követett téma."}
        ts = tr.topics()
        return {"text": ("Követett témák: " + ", ".join(ts)) if ts else "Még nem követek témát. („kövesd a témát: alumíniumár”)"}

    def t_digest(topics="", days=7):
        for n in [x.strip() for x in re.split(r",|;|\bés\b", topics or "") if x.strip()]:
            try:
                tr.add(n)
            except TrendError:
                pass
        rows = tr.digest(int(days or 7))
        if not rows:
            return {"text": "Nincs követett téma. Mondd: „heti trend-összefoglaló ezekről a témákról: alumíniumár, acélár”."}
        out = [f"Trend-összefoglaló – utolsó {days} nap (forrás: a Hírek RSS-csatornái):"]
        for r in rows:
            arrow = "↑" if r["count"] > r["prev"] else ("↓" if r["count"] < r["prev"] else "→")
            out.append(f"\n• {r['topic']}: {r['count']} említés {arrow} (előző {days} nap: {r['prev']})")
            for it in r["items"][:3]:
                out.append(f"   – {it['day']} {it['portal']}: {it['title']}" + (f" ({it['link']})" if it["link"] else ""))
        if all(r["count"] == 0 for r in rows):
            out.append("\nMég nincs találat: a hírek frissítése után (Hírek oldal) és napok alatt gyűlnek az adatok.")
        return {"text": "\n".join(out)}

    tb.add(Tool("trend.topics", "követett trend-témák (action: list | add | remove, topic?)", "write",
                {"action": (str, False), "topic": (str, False)}, guard(t_topics)))
    tb.add(Tool("trend.digest", "heti trend-összefoglaló a követett témákról a hírekből (topics?: új témák vesszővel, days?=7)", "read",
                {"topics": (str, False), "days": (int, False)}, guard(t_digest), untrusted_output=True))
