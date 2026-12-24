"""7.1-C3: piaci figyelőlista (Gecko) – nyilvános árak, csak a jel megy ki."""
import json
import os
import tempfile
import unittest

from alfred import market as M
from alfred.roster import BY_ID, owner_of
from alfred.router_w50 import w50_rules
from alfred.text import fold
from tests.helpers import make

CG = json.dumps({"bitcoin": {"usd": 97123.4, "huf": 35500000, "usd_24h_change": -1.234},
                 "ethereum": {"usd": 3456.7, "huf": 1263000, "usd_24h_change": 2.5}}).encode()


def stooq(sym, o, c):
    return f"Symbol,Date,Time,Open,High,Low,Close\n{sym.upper()},2026-12-17,17:00:00,{o},{c},{o},{c}\n".encode()


class Fake:
    def __init__(self):
        self.urls = []

    def __call__(self, url, timeout=10):
        self.urls.append(url)
        if url.startswith(M.CG_URL):
            return CG
        if "otp.hu" in url:
            return stooq("otp.hu", 30000, 30600)
        if "nincs.us" in url:
            return b"Symbol,Date,Time,Open,High,Low,Close\nNINCS.US,N/D,N/D,N/D,N/D,N/D,N/D\n"
        raise OSError("nincs hálózat")


class Unit(unittest.TestCase):
    def test_resolve(self):
        self.assertEqual(M.resolve("BTC"), {"sym": "bitcoin", "kind": "crypto", "label": "BTC"})
        self.assertEqual(M.resolve("OTP")["sym"], "otp.hu")
        self.assertEqual(M.resolve("msft")["sym"], "msft.us")
        self.assertEqual(M.resolve("^spx")["sym"], "^spx")
        for bad in ("", "a b c d e f g h i j k l m n o p q", "x;rm", "../x"):
            with self.assertRaises(M.MarketError):
                M.resolve(bad)

    def test_parse(self):
        q = M.parse_stooq(stooq("otp.hu", 30000, 30600))["otp.hu"]
        self.assertEqual((q["price"], q["chg"], q["basis"]), (30600.0, 2.0, "nyitó"))
        self.assertEqual(M.parse_stooq(b"Symbol,Date,Time,Open,High,Low,Close\nX,N/D,N/D,N/D,N/D,N/D,N/D\n"), {})
        c = M.parse_cg(CG)
        self.assertEqual(c["bitcoin"]["chg"], -1.23)
        self.assertEqual(c["bitcoin"]["cur"], "USD")

    def test_only_symbols_leave(self):
        f = Fake()
        mk = M.Market(get=f)
        mk.add("BTC"); mk.add("ETH"); mk.add("OTP")
        mk.fetch(mk.watch)
        self.assertEqual(len(f.urls), 2)
        for u in f.urls:
            self.assertTrue(u.startswith((M.CG_URL, M.STOOQ_URL)), u)
        self.assertIn("ids=bitcoin%2Cethereum", f.urls[0])
        rows = {r["label"]: r for r in mk.rows()}
        self.assertEqual(rows["OTP.HU"]["price"], 30600.0)
        self.assertIn("BTC: 97 123 USD (≈ 35 500 000 Ft) · -1,23% (24 óra)", M.line(rows["BTC"]))

    def test_limits_and_dupes(self):
        mk = M.Market(get=Fake())
        mk.add("btc")
        with self.assertRaises(M.MarketError):
            mk.add("bitcoin")
        for i in range(M.MAX_WATCH - 1):
            mk.add(f"x{i}.us")
        with self.assertRaises(M.MarketError):
            mk.add("y.us")
        mk.remove("BTC")
        with self.assertRaises(M.MarketError):
            mk.remove("BTC")

    def test_offline_no_network(self):
        f = Fake()
        mk = M.Market(get=f, offline=lambda: True)
        mk.add("BTC")
        with self.assertRaises(M.MarketError):
            mk.fetch(mk.watch)
        mk.kick()
        self.assertEqual(f.urls, [])

    def test_persist(self):
        p = os.path.join(tempfile.mkdtemp(), "piac.json")
        mk = M.Market(p, get=Fake())
        mk.add("OTP")
        mk.fetch(mk.watch)
        mk2 = M.Market(p, get=Fake())
        self.assertEqual(mk2.watch[0]["sym"], "otp.hu")
        self.assertEqual(mk2.quotes["otp.hu"]["price"], 30600.0)


class Flow(unittest.TestCase):
    def setUp(self):
        self.a, *_ = make()
        self.f = Fake()
        self.a.toolbox.market.get = self.f
        self.a.toolbox.oracle.online = lambda: True

    def test_watch_quote(self):
        r = self.a.handle("figyeld a BTC-t")
        self.assertIn("Figyelőlistára téve: BTC", r.text)
        self.assertIn("97 123 USD", r.text)
        self.a.handle("figyeld az OTP-t")
        t = self.a.handle("mi van a piacon?").text
        self.assertIn("OTP.HU: 30 600 Ft", t)
        self.assertIn("+2,0% (nyitó)", t)
        self.assertIn("nem befektetési tanács", t)
        self.assertIn("Ethereum: 3 456,70 USD", self.a.handle("mennyi az ethereum?").text)
        self.assertIn("Levettem", self.a.handle("vedd le a figyelőlistáról: OTP").text)

    def test_unknown_symbol(self):
        t = self.a.handle("árfolyam: nincs.us").text
        self.assertIn("nincs adat", t)

    def test_tile(self):
        from alfred.tiles import TileLimited, _piac

        class Ctx:
            alfred = self.a
        with self.assertRaises(TileLimited):
            _piac(Ctx)
        self.a.handle("figyeld a BTC-t")
        d = _piac(Ctx)
        self.assertEqual(d["rows"][0]["label"], "BTC")
        self.a.toolbox.oracle.online = lambda: False
        with self.assertRaises(TileLimited) as c:
            _piac(Ctx)
        self.assertIn("offline", c.exception.reason)


class Wiring(unittest.TestCase):
    def test_routes(self):
        for t, (n, args) in {"figyeld a BTC-t": ("market.watch", {"action": "add", "symbol": "BTC"}),
                             "tedd figyelőlistára: aapl.us": ("market.watch", {"action": "add", "symbol": "aapl.us"}),
                             "mennyi a bitcoin?": ("market.quote", {"symbol": "bitcoin"}),
                             "mi van a piacon?": ("market.quote", {})}.items():
            r = w50_rules(t, fold(t))
            self.assertEqual((r.name, r.args), (n, args), t)
        for t in ("EUR árfolyam", "mennyi 100 EUR forintban?", "figyeld a híreket", "kövesd a híreket"):
            r = w50_rules(t, fold(t))
            self.assertFalse(r and r.name.startswith("market."), t)
        self.assertEqual(owner_of("market.quote"), "falcon")                   # 9.0 (E3): Falcon átvette Geckótól
        self.assertLessEqual(len(BY_ID["falcon"].tools), 15)
        a, *_ = make()
        self.assertTrue(a.toolbox.tools["market.watch"].sensitive and a.toolbox.tools["market.quote"].sensitive)
