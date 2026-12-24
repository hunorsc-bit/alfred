"""7.1-C3: Piaci figyelőlista – Gecko (kassza). Tőzsde és kripto, csak nyilvános, kulcs nélküli árakkal, helyben.

- Források (rögzített címek, más nem hívható): kripto – CoinGecko „simple price” (USD, HUF, 24 órás változás);
  részvény/ETF/index – Stooq CSV (utolsó ár és a napi nyitó; a változás a NYITÓHOZ képest, ezt ki is írjuk).
- A lekérés csak a jel(ek)et viszi ki (pl. „aapl.us”, „bitcoin”) – mennyiség, vételár, összeg SOHA. A figyelőlista
  a gépen marad (piac.json); külső AI-hoz és Telegramra nem kerül (az eszközök érzékenyek).
- Nem befektetési tanács; az árak késleltetettek lehetnek – a válasz ezt kimondja, és mindig írja az adat korát.
- Offline módban (world.offline) és internet nélkül csak a tárolt utolsó ár látszik, KORLÁTOZVA jelzéssel.
"""
import csv
import io
import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request

MAX_WATCH = 20
STALE_S = 15 * 60
CG_URL = "https://api.coingecko.com/api/v3/simple/price"
STOOQ_URL = "https://stooq.com/q/l/"
CRYPTO = {"btc": "bitcoin", "bitcoin": "bitcoin", "eth": "ethereum", "ether": "ethereum", "ethereum": "ethereum",
          "sol": "solana", "solana": "solana", "ada": "cardano", "cardano": "cardano", "xrp": "ripple", "ripple": "ripple",
          "doge": "dogecoin", "dogecoin": "dogecoin", "dot": "polkadot", "ltc": "litecoin", "bnb": "binancecoin",
          "usdt": "tether", "usdc": "usd-coin", "trx": "tron", "avax": "avalanche-2", "link": "chainlink"}
ALIAS = {"otp": "otp.hu", "mol": "mol.hu", "richter": "rchter.hu", "magyar telekom": "mtelekom.hu", "telekom": "mtelekom.hu",
         "4ig": "4ig.hu", "opus": "opus.hu", "apple": "aapl.us", "microsoft": "msft.us", "nvidia": "nvda.us", "tesla": "tsla.us",
         "google": "googl.us", "alphabet": "googl.us", "amazon": "amzn.us", "meta": "meta.us", "s&p 500": "^spx", "sp500": "^spx",
         "nasdaq": "^ndq", "dax": "^dax", "bux": "^bux"}
SYM_RE = re.compile(r"^\^?[a-z0-9][a-z0-9.\-]{0,14}$")


class MarketError(Exception):
    pass


def _get(url: str, timeout=10) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Alfred-piac/1", "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(300_000)


def resolve(sym: str) -> dict:
    """„BTC” → kripto bitcoin; „OTP” → otp.hu; „aapl.us” → részvény. -> {sym, kind, label}"""
    s = " ".join(str(sym or "").strip().lower().split())
    if not s:
        raise MarketError("melyik jel? (pl. BTC, OTP, aapl.us)")
    if s in CRYPTO:
        return {"sym": CRYPTO[s], "kind": "crypto", "label": s.upper() if len(s) <= 5 else s.capitalize()}
    s = ALIAS.get(s, s)
    if not SYM_RE.match(s):
        raise MarketError("érvénytelen jel (betű, szám, pont, kötőjel; pl. aapl.us, otp.hu, ^spx)")
    if "." not in s and not s.startswith("^"):
        s += ".us"                                               # Stooq: a piac utótagja kell (amerikai az alap)
    return {"sym": s, "kind": "stock", "label": s.upper()}


def parse_stooq(body: bytes) -> dict:
    rows = list(csv.DictReader(io.StringIO(body.decode("utf-8", "replace"))))
    out = {}
    for r in rows:
        try:
            c, o = float(r.get("Close", "")), float(r.get("Open", ""))
        except (TypeError, ValueError):
            continue                                             # „N/D”: nincs ilyen jel
        s = (r.get("Symbol") or "").lower()
        out[s] = {"price": c, "chg": round((c - o) / o * 100, 2) if o else 0.0, "basis": "nyitó",
                  "cur": {"hu": "Ft", "us": "USD", "de": "EUR", "uk": "GBX", "jp": "JPY"}.get(s.rsplit(".", 1)[-1], "") if "." in s else "",
                  "day": r.get("Date", "")}
    return out


def parse_cg(body: bytes) -> dict:
    d = json.loads(body.decode("utf-8", "replace"))
    out = {}
    for k, v in (d or {}).items():
        if isinstance(v, dict) and isinstance(v.get("usd"), (int, float)):
            out[k] = {"price": float(v["usd"]), "huf": float(v["huf"]) if isinstance(v.get("huf"), (int, float)) else None,
                      "chg": round(float(v.get("usd_24h_change") or 0), 2), "basis": "24 óra", "cur": "USD", "day": ""}
    return out


class Market:
    def __init__(self, path=None, get=_get, clock=time.time, offline=lambda: False):
        self.path, self.get, self.clock, self.offline = path, get, clock, offline
        self.lock = threading.RLock()
        self.watch, self.quotes, self.err, self.last = [], {}, "", 0.0
        self.running = False
        self._load()

    def _load(self):
        if not self.path or not os.path.isfile(self.path):
            return
        try:
            with open(self.path, encoding="utf-8") as f:
                d = json.load(f)
            self.watch = [w for w in d.get("watch", []) if isinstance(w, dict) and w.get("kind") in ("crypto", "stock")
                          and SYM_RE.match(str(w.get("sym", "")))][:MAX_WATCH]
            self.quotes = {k: v for k, v in (d.get("quotes") or {}).items() if isinstance(v, dict)}
            self.last = float(d.get("last") or 0)
        except (OSError, ValueError, TypeError, AttributeError):
            self.watch, self.quotes, self.last = [], {}, 0.0

    def _save(self):
        if not self.path:
            return
        try:
            os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
            tmp = self.path + ".tmp"
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump({"watch": self.watch, "quotes": self.quotes, "last": self.last}, f, ensure_ascii=False)
            os.replace(tmp, self.path)
        except OSError:
            pass

    # ---------------------------------------------------------------- lista
    def add(self, sym: str) -> dict:
        w = resolve(sym)
        with self.lock:
            if any(x["sym"] == w["sym"] for x in self.watch):
                raise MarketError(f"{w['label']} már a figyelőlistán van")
            if len(self.watch) >= MAX_WATCH:
                raise MarketError(f"legfeljebb {MAX_WATCH} jel figyelhető")
            self.watch.append(w)
        self._save()
        return w

    def remove(self, sym: str) -> dict:
        w = resolve(sym)
        with self.lock:
            hit = [x for x in self.watch if x["sym"] == w["sym"]]
            if not hit:
                raise MarketError(f"{w['label']} nincs a figyelőlistán")
            self.watch = [x for x in self.watch if x["sym"] != w["sym"]]
        self._save()
        return hit[0]

    # ---------------------------------------------------------------- lekérés
    def fetch(self, items: list) -> dict:
        """Csak a jeleket küldi ki. -> {sym: quote}"""
        if self.offline():
            raise MarketError("offline mód (Gépház → world.offline)")
        got, errs = {}, []
        cr = sorted({w["sym"] for w in items if w["kind"] == "crypto"})
        if cr:
            q = urllib.parse.urlencode({"ids": ",".join(cr), "vs_currencies": "usd,huf", "include_24hr_change": "true"})
            try:
                got.update(parse_cg(self.get(CG_URL + "?" + q)))
            except Exception as e:
                errs.append(f"CoinGecko: {type(e).__name__}")
        for w in items:
            if w["kind"] != "stock":
                continue
            q = urllib.parse.urlencode({"s": w["sym"], "f": "sd2t2ohlc", "h": "", "e": "csv"})
            try:
                got.update(parse_stooq(self.get(STOOQ_URL + "?" + q)))
            except Exception as e:
                errs.append(f"Stooq ({w['label']}): {type(e).__name__}")
        now = self.clock()
        with self.lock:
            for k, v in got.items():
                self.quotes[k] = {**v, "ts": now}
            self.err = "; ".join(errs)[:200]
            if got:
                self.last = now
        self._save()
        return got

    def kick(self):
        """Háttérben frissít, ha az adat régebbi 15 percnél (a csempe nem vár a hálózatra)."""
        if self.running or not self.watch or self.offline() or self.clock() - self.last < STALE_S:
            return
        self.running = True

        def bg():
            try:
                self.fetch(list(self.watch))
            except Exception:
                pass
            finally:
                self.running = False
        threading.Thread(target=bg, daemon=True, name="piac").start()

    # ---------------------------------------------------------------- nézet
    def rows(self) -> list:
        now = self.clock()
        out = []
        for w in self.watch:
            q = self.quotes.get(w["sym"])
            out.append({"label": w["label"], "sym": w["sym"], "kind": w["kind"],
                        **({"price": q["price"], "huf": q.get("huf"), "chg": q["chg"], "basis": q["basis"], "cur": q.get("cur", ""),
                            "age_min": int((now - q["ts"]) // 60)} if q else {"price": None})})
        return out


def fmt_price(x: float) -> str:
    if x is None:
        return "–"
    s = f"{x:,.2f}" if x < 10000 else f"{x:,.0f}"
    return s.replace(",", " ").replace(".", ",")


def line(r: dict) -> str:
    if r.get("price") is None:
        return f"{r['label']}: nincs adat"
    pc = f"{'+' if r['chg'] > 0 else ''}{str(r['chg']).replace('.', ',')}%"
    huf = f" (≈ {fmt_price(r['huf'])} Ft)" if r.get("huf") else ""
    return f"{r['label']}: {fmt_price(r['price'])}{(' ' + r['cur']) if r['cur'] else ''}{huf} · {pc} ({r['basis']}) · {r['age_min']} perce"


NOTE = "Nyilvános, késleltetett lehet; nem befektetési tanács."


def add_tools(tb, path=None):
    from .tools import Tool, ToolError

    def offline():
        try:
            return tb.sget("world.offline") == "1" or not tb.oracle.online()
        except Exception:
            return False
    mk = tb.market = Market(path, offline=offline)

    def t_watch(action=None, symbol=None):
        act = (action or ("add" if symbol else "list")).lower()
        try:
            if act in ("add", "hozzaad", "figyeld"):
                w = mk.add(symbol or "")
                try:
                    mk.fetch([w])
                except MarketError:
                    pass
                r = next((x for x in mk.rows() if x["sym"] == w["sym"]), None)
                return {"text": f"Figyelőlistára téve: {w['label']}." + (f"\n{line(r)}" if r and r.get("price") is not None else
                                                                          " Árat most nem tudtam lekérni; a Piac csempe később pótolja.")}
            if act in ("remove", "torol", "levesz"):
                w = mk.remove(symbol or "")
                return {"text": f"Levettem a figyelőlistáról: {w['label']}."}
        except MarketError as e:
            raise ToolError(str(e))
        rs = mk.rows()
        if not rs:
            return {"text": "A figyelőlista üres. Felvétel: „figyeld a BTC-t”, „figyeld az OTP-t”, „figyeld: aapl.us”."}
        return {"text": "Figyelőlista:\n" + "\n".join("• " + line(r) for r in rs) + "\n" + NOTE}

    def t_quote(symbol=None):
        items = [resolve(symbol)] if symbol else list(mk.watch)
        if not items:
            return {"text": "Melyik árfolyam? (pl. „mennyi a bitcoin?”, „OTP árfolyam”) – vagy tegyél jeleket a figyelőlistára."}
        try:
            mk.fetch(items)
        except MarketError as e:
            if not any(mk.quotes.get(w["sym"]) for w in items):
                raise ToolError(f"most nem érem el az árakat ({e})")
        now = mk.clock()
        rs = []
        for w in items:
            q = mk.quotes.get(w["sym"])
            rs.append({**w, **({"price": q["price"], "huf": q.get("huf"), "chg": q["chg"], "basis": q["basis"],
                                "cur": q.get("cur", ""), "age_min": int((now - q["ts"]) // 60)} if q else {"price": None})})
        return {"text": "\n".join(line(r) for r in rs) + (f"\n(Hiba: {mk.err})" if mk.err else "") + "\n" + NOTE}

    def t_quote_safe(symbol=None):
        try:
            return t_quote(symbol)
        except MarketError as e:
            raise ToolError(str(e))

    tb.add(Tool("market.watch", "piaci figyelőlista (action? add|remove|list, symbol? pl. BTC, OTP, aapl.us) – helyben",
                "write", {"action": (str, False), "symbol": (str, False)}, t_watch, sensitive=True))
    tb.add(Tool("market.quote", "nyilvános tőzsdei/kripto ár (symbol? – üresen a figyelőlista); csak a jelet küldi ki",
                "read", {"symbol": (str, False)}, t_quote_safe, sensitive=True))
    return mk
