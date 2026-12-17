"""Scout – böngészés CSAK OLVASÁSRA (W13). Kattintás, űrlapkitöltés, bejelentkezés, vásárlás NINCS.

- A letöltés a meglévő biztonságos webolvasón át megy (csak http/https, csak publikus cím, átirányítás újraellenőrizve,
  titkot tartalmazó URL tilos). Opcionális domain-engedélylista: Gépház → scout.domains (üres = minden publikus oldal).
- JavaScriptes oldalhoz (js=1) és képernyőképhez a gépen lévő Microsoft Edge fut fej nélkül, KÜLÖN profillal
  (a felhasználó sütijei, bejelentkezései nélkül).
- A weboldal tartalma IDEGEN TARTALOM: eszközt nem indíthat (untrusted_output), modell csak karanténban dolgozza fel.
- Változásfigyelés: a figyelt oldal szövegének lenyomata; változáskor a Postaládába jelez (helyben).
"""
import hashlib
import html as _html
import os
import re
import shutil
import subprocess
from . import spawn
import sys
import urllib.parse
from datetime import datetime
from html.parser import HTMLParser

SCHEMA = """
CREATE TABLE IF NOT EXISTS scout_watch(id INTEGER PRIMARY KEY, url TEXT NOT NULL UNIQUE, label TEXT NOT NULL DEFAULT '',
  hash TEXT NOT NULL DEFAULT '', excerpt TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, checked TEXT NOT NULL DEFAULT '',
  changed TEXT NOT NULL DEFAULT '', errors INTEGER NOT NULL DEFAULT 0);
"""
EDGE_PATHS = (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")
MAX_WATCH = 30
MONEY = re.compile(r"(?:(?:€|\$|EUR|USD|HUF)\s?\d[\d .,\u00a0]*\d|\d[\d .,\u00a0]*\d\s?(?:Ft|HUF|EUR|€|USD|\$|forint))", re.I)


class ScoutError(Exception):
    pass


class _Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self.links, self.heads = [], [], []
        self._t, self._row, self._cell, self._a, self._h = [], None, None, None, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "table":
            self._t.append([])
        elif tag == "tr" and self._t:
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []
        elif tag == "a" and a.get("href"):
            self._a = [a["href"], []]
        elif tag in ("h1", "h2", "h3"):
            self._h = [tag, []]

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._cell is not None and self._row is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None and self._t:
            if any(c for c in self._row):
                self._t[-1].append(self._row)
            self._row = None
        elif tag == "table" and self._t:
            t = self._t.pop()
            if len(t) >= 2:
                self.tables.append(t)
        elif tag == "a" and self._a:
            self.links.append((self._a[0], " ".join("".join(self._a[1]).split())))
            self._a = None
        elif tag in ("h1", "h2", "h3") and self._h:
            txt = " ".join("".join(self._h[1]).split())
            if txt:
                self.heads.append((self._h[0], txt))
            self._h = None

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)
        if self._a is not None:
            self._a[1].append(data)
        if self._h is not None:
            self._h[1].append(data)


def parse(html_text: str) -> _Tables:
    p = _Tables()
    try:
        p.feed(html_text or "")
        p.close()
    except Exception:
        pass
    return p


class Scout:
    def __init__(self, store, web, output=None, sget=lambda k: "", clock=datetime.now, run=spawn.run, popen=None,
                 is_windows=None, edge=None, notify=None):
        self.store, self.web, self.output, self.sget, self.clock, self.runp = store, web, output, sget, clock, run
        self.popen = popen
        self.is_windows = (sys.platform == "win32") if is_windows is None else is_windows
        self._edge = edge
        self.notify = notify                       # (cím, törzs) -> None: a Postaláda (az indítás köti be)
        store.db.executescript(SCHEMA)
        store.db.commit()

    @property
    def db(self):
        return self.store.db

    # ---- szabályok
    def allowed(self, url: str) -> dict:
        try:
            c = self.web.check(url)
        except Exception as e:
            raise ScoutError(str(e))
        doms = [d.strip().lower().lstrip(".") for d in re.split(r"[,;\s]+", self.sget("scout.domains") or "") if d.strip()]
        host = c["host"].lower()
        if doms and not any(host == d or host.endswith("." + d) for d in doms):
            raise ScoutError(f"a(z) {host} nincs a Scout engedélylistáján (Gépház → scout.domains)")
        return c

    def edge(self):
        if self._edge is not None:
            return self._edge or None
        if not self.is_windows:
            return None
        return shutil.which("msedge") or next((p for p in EDGE_PATHS if os.path.exists(p)), None)

    def _profile(self) -> str:
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        d = os.path.join(base, "Alfred", "scout-profil")
        os.makedirs(d, exist_ok=True)
        return d

    def _edge_args(self, *extra):
        exe = self.edge()
        if not exe:
            raise ScoutError("a JavaScriptes megjelenítéshez és a képernyőképhez Microsoft Edge kell (Windowson)")
        return [exe, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions",
                "--disable-sync", "--mute-audio", f"--user-data-dir={self._profile()}", *extra]

    # ---- olvasás
    def read(self, url: str, js: bool = False, max_chars=8000) -> dict:
        c = self.allowed(url)
        if not js:
            try:
                r = self.web.read(c["url"], max_chars=max_chars)
            except Exception as e:
                raise ScoutError(str(e))
            if len(r["text"].strip()) >= 200 or not self.edge():
                return dict(r, js=False)
        try:
            p = self.runp(self._edge_args("--dump-dom", "--virtual-time-budget=8000", c["url"]), capture_output=True, timeout=45,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except subprocess.TimeoutExpired:
            raise ScoutError("az oldal betöltése túl sokáig tartott")
        except OSError as e:
            raise ScoutError(f"az Edge nem indult ({type(e).__name__})")
        raw = (p.stdout or b"").decode("utf-8", "replace") if isinstance(p.stdout, bytes) else (p.stdout or "")
        if not raw.strip():
            raise ScoutError("az oldal üres választ adott")
        from .rose import html_to_text
        tm = re.search(r"(?is)<title[^>]*>(.*?)</title>", raw)
        text = html_to_text(re.sub(r"(?is)<script\b.*?</script>|<style\b.*?</style>|<head\b.*?</head>", " ", raw))
        return {"url": c["url"], "title": " ".join(_html.unescape(tm.group(1)).split())[:200] if tm else "", "text": text[:max_chars],
                "truncated": len(text) > max_chars, "html": raw[:1_500_000], "js": True}

    def extract(self, url: str, what: str = "", js=False) -> dict:
        r = self.read(url, js=js, max_chars=60000)
        p = parse(r.get("html") or "")
        from .kbase import _fold
        w = _fold(what or "")
        out = {"url": r["url"], "title": r["title"]}
        if not w or "tábl" in w or "tabl" in w or "table" in w:
            out["tables"] = p.tables[:5]
        if not w or "link" in w:
            links = []
            for href, txt in p.links:
                u = urllib.parse.urljoin(r["url"], href)
                if u.startswith("https://") and (u, txt) not in links:
                    links.append((u, txt[:80]))
            out["links"] = links[:40]
        if not w or re.search(r"\bar|price|penz|osszeg", w):
            out["prices"] = list(dict.fromkeys(" ".join(m.group(0).split()) for m in MONEY.finditer(r["text"])))[:30]
        if not w or "elerh" in w or "kapcsolat" in w or "contact" in w or "mail" in w:
            out["emails"] = list(dict.fromkeys(re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+", r["text"])))[:15]
            out["phones"] = list(dict.fromkeys(m.group(0).strip() for m in re.finditer(r"(?:\+36|06)[\s\-/]?\(?\d{1,2}\)?[\s\-/]?\d{3}[\s\-]?\d{3,4}", r["text"])))[:10]
        if not w or "cim" in w or "head" in w or "fejl" in w:
            out["headings"] = p.heads[:30]
        return out

    def screenshot(self, url: str) -> str:
        c = self.allowed(url)
        if self.output is None:
            raise ScoutError("nincs Kimenet mappa")
        host = re.sub(r"[^\w.-]", "_", c["host"])
        dst = self.output.reserve(f"Weboldal {host} {self.clock():%Y-%m-%d %H%M}.png")
        try:
            self.runp(self._edge_args("--hide-scrollbars", "--window-size=1280,2200", f"--screenshot={dst}", c["url"]),
                      capture_output=True, timeout=45, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except subprocess.TimeoutExpired:
            raise ScoutError("az oldal betöltése túl sokáig tartott")
        except OSError as e:
            raise ScoutError(f"az Edge nem indult ({type(e).__name__})")
        if not os.path.exists(dst) or os.path.getsize(dst) == 0:
            try:
                os.unlink(dst)
            except OSError:
                pass
            raise ScoutError("a képernyőkép nem készült el")
        return dst

    def open(self, url: str) -> str:
        c = self.allowed(url)
        if not c["url"].startswith("https://"):
            raise ScoutError("a böngészőben csak https oldalt nyitok meg")
        if self.popen is not None:
            self.popen(c["url"])
        elif self.is_windows:
            os.startfile(c["url"])                  # noqa: alapértelmezett böngésző
        else:
            import webbrowser
            webbrowser.open(c["url"])
        return c["url"]

    # ---- figyelés
    @staticmethod
    def _digest(text: str) -> str:
        t = re.sub(r"\d{1,2}:\d{2}(?::\d{2})?|\b\d{4}[.-]\d{2}[.-]\d{2}\b", " ", text)       # óra, dátum ne számítson változásnak
        return hashlib.sha256(" ".join(t.split()).encode()).hexdigest()

    def watch(self, url: str, label: str = "") -> dict:
        if self.db.execute("SELECT COUNT(*) FROM scout_watch").fetchone()[0] >= MAX_WATCH:
            raise ScoutError(f"legfeljebb {MAX_WATCH} oldalt figyelek – előbb állíts le egyet")
        r = self.read(url)
        now = self.clock().isoformat(timespec="seconds")
        with self.db.lock:
            self.db.execute("INSERT INTO scout_watch(url,label,hash,excerpt,created,checked) VALUES(?,?,?,?,?,?) "
                            "ON CONFLICT(url) DO UPDATE SET label=excluded.label, hash=excluded.hash, excerpt=excluded.excerpt, checked=excluded.checked",
                            (r["url"], (label or r["title"] or r["url"])[:80], self._digest(r["text"]), r["text"][:400], now, now))
            self.db.commit()
        return {"url": r["url"], "label": label or r["title"]}

    def unwatch(self, url: str) -> bool:
        with self.db.lock:
            n = self.db.execute("DELETE FROM scout_watch WHERE url=? OR label=?", (url, url)).rowcount
            self.db.commit()
        return n > 0

    def watches(self) -> list:
        return [dict(r) for r in self.db.execute("SELECT * FROM scout_watch ORDER BY id").fetchall()]

    def check_all(self) -> list:
        changed = []
        for w in self.watches():
            now = self.clock().isoformat(timespec="seconds")
            try:
                r = self.read(w["url"])
            except ScoutError:
                with self.db.lock:
                    self.db.execute("UPDATE scout_watch SET errors=errors+1, checked=? WHERE id=?", (now, w["id"]))
                    self.db.commit()
                continue
            h = self._digest(r["text"])
            if h != w["hash"]:
                with self.db.lock:
                    self.db.execute("UPDATE scout_watch SET hash=?, excerpt=?, checked=?, changed=?, errors=0 WHERE id=?",
                                    (h, r["text"][:400], now, now, w["id"]))
                    self.db.commit()
                changed.append({"url": w["url"], "label": w["label"]})
                if self.notify:
                    try:
                        self.notify(f"Változott a figyelt oldal: {w['label']}", w["url"])
                    except Exception:
                        pass
            else:
                with self.db.lock:
                    self.db.execute("UPDATE scout_watch SET checked=?, errors=0 WHERE id=?", (now, w["id"]))
                    self.db.commit()
        return changed


def add_tools(tb, scout: Scout):
    from .tools import Tool, ToolError
    tb.scout = scout

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except ScoutError as e:
                raise ToolError(str(e))
        return w

    def t_open(url):
        return {"text": f"Megnyitottam a böngészőben: {scout.open(url)}"}

    def t_read(url, js=0):
        r = scout.read(url, js=bool(js))
        more = "\n(…a szöveg folytatódik)" if r.get("truncated") else ""
        how = " · JavaScripttel (Edge)" if r.get("js") else ""
        return {"text": f"{r['title'] or r['url']}{how}\n{r['url']}\n\n{r['text']}{more}"}

    def t_extract(url, what="", js=0):
        r = scout.extract(url, what, bool(js))
        lines = [f"{r['title'] or r['url']} – kinyert adatok (idegen tartalom):"]
        for i, t in enumerate(r.get("tables") or [], 1):
            lines.append(f"\n{i}. táblázat ({len(t)} sor):")
            lines += [" | ".join(c[:40] for c in row) for row in t[:15]]
        if r.get("prices"):
            lines.append("\nÁrak: " + "; ".join(r["prices"]))
        if r.get("emails") or r.get("phones"):
            lines.append("\nElérhetőség: " + "; ".join((r.get("emails") or []) + (r.get("phones") or [])))
        if r.get("headings"):
            lines.append("\nCímsorok: " + " · ".join(t for _, t in r["headings"][:15]))
        if r.get("links"):
            lines.append("\nLinkek:\n" + "\n".join(f"• {t or '(nincs szöveg)'} – {u}" for u, t in r["links"][:20]))
        if len(lines) == 1:
            lines.append("Nem találtam ilyen adatot az oldalon.")
        return {"text": "\n".join(lines)}

    def t_shot(url):
        return {"text": f"Képernyőkép a weboldalról: {scout.screenshot(url)}"}

    def t_monitor(url="", label="", stop=0):
        if not url:
            ws = scout.watches()
            if not ws:
                return {"text": "Nem figyelek weboldalt. Példa: „figyeld ezt az oldalt: https://… (alumínium árlista)”"}
            return {"text": "Figyelt oldalak:\n" + "\n".join(
                f"• {w['label']} – {w['url']} · utolsó ellenőrzés: {w['checked'][:16].replace('T', ' ') or '–'}"
                + (f" · utolsó változás: {w['changed'][:16].replace('T', ' ')}" if w["changed"] else "")
                + (f" · {w['errors']} sikertelen próba" if w["errors"] else "") for w in ws)}
        if stop:
            return {"text": "Leállítva a figyelés." if scout.unwatch(url) else "Ezt az oldalt nem figyeltem."}
        w = scout.watch(url, label)
        return {"text": f"Figyelem: {w['label']} ({w['url']}). Óránként megnézem (ha fut a teljes Alfréd), változáskor a Postaládába jelzek."}

    tb.add(Tool("browser.open", "weboldal megnyitása a saját böngésződben (csak https, publikus oldal) (url)", "write",
                {"url": (str, True)}, guard(t_open)))
    tb.add(Tool("browser.read", "weboldal szövegének elolvasása; js=1: JavaScriptes oldal Edge-dzsel, külön profillal (url, js?)", "read",
                {"url": (str, True), "js": (int, False)}, guard(t_read), untrusted_output=True))
    tb.add(Tool("browser.extract", "adatok kinyerése weboldalról: táblázat, ár, elérhetőség, címsor, link (url, what?, js?)", "read",
                {"url": (str, True), "what": (str, False), "js": (int, False)}, guard(t_extract), untrusted_output=True))
    tb.add(Tool("browser.screenshot", "képernyőkép egy weboldalról a Kimenet mappába (Edge, külön profil) (url)", "write",
                {"url": (str, True)}, guard(t_shot)))
    tb.add(Tool("browser.monitor", "weboldal változásfigyelése (url, label?), stop=1: leállítás; url nélkül: a figyelt oldalak", "write",
                {"url": (str, False), "label": (str, False), "stop": (int, False)}, guard(t_monitor)))
