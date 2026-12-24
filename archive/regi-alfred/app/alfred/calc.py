"""Közös számolók és ellenőrzők (W11): MNB-árfolyam, átváltás, ÁFA, mértékegység, munkanap (magyar ünnepek),
adószám / IBAN / bankszámlaszám formai ellenőrzése, Incoterms 2020 magyarázó.

- Minden számítás KÓDDAL történik (Decimal), a modell számot nem számol.
- MNB: a hivatalos SOAP-szolgáltatás (https://www.mnb.hu/arfolyamok.asmx), naponta egyszer; az árfolyamok helyben
  tárolódnak (fx_rates), így internet nélkül a legutolsó ismert árfolyammal számol – és ezt meg is mondja.
- Munkanap: hétvége + törvényes ünnepek (húsvét-függők is). A kormányrendeletben áthelyezett munkanapokat a
  `calendar.workday_swaps` beállítással lehet megadni (+ÉÉÉÉ-HH-NN = munkanap, -ÉÉÉÉ-HH-NN = pihenőnap).
- Az ellenőrzők FORMAI ellenőrzést végeznek (ellenőrzőszám), nem azt, hogy az adószám/számla létezik-e.
"""
import re
import urllib.request
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from html import unescape

SCHEMA = """
CREATE TABLE IF NOT EXISTS fx_rates(day TEXT NOT NULL, curr TEXT NOT NULL, rate TEXT NOT NULL, unit INTEGER NOT NULL DEFAULT 1,
  PRIMARY KEY(day, curr));
"""
MNB_URL = "https://www.mnb.hu/arfolyamok.asmx"
MNB_NS = "http://www.mnb.hu/webservices/"
CURR_ALIASES = {"ft": "HUF", "forint": "HUF", "huf": "HUF", "eur": "EUR", "euro": "EUR", "euró": "EUR", "€": "EUR",
                "usd": "USD", "dollár": "USD", "dollar": "USD", "$": "USD", "chf": "CHF", "frank": "CHF", "gbp": "GBP",
                "font": "GBP", "£": "GBP", "czk": "CZK", "korona": "CZK", "pln": "PLN", "zloty": "PLN", "ron": "RON",
                "lej": "RON", "cny": "CNY", "jüan": "CNY", "yuan": "CNY", "jpy": "JPY", "jen": "JPY"}


class CalcError(Exception):
    pass


def dec(x) -> Decimal:
    s = str(x).strip().replace(" ", "").replace(" ", "")
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", s):          # 1.234.567,89 (magyar ezres pont)
        s = s.replace(".", "")
    s = s.replace(",", ".")
    try:
        return Decimal(s)
    except (InvalidOperation, ValueError):
        raise CalcError(f"nem szám: {x!r}")


def fmt(d: Decimal, places=2) -> str:
    q = Decimal(1).scaleb(-places) if places else Decimal(1)
    d = d.quantize(q, rounding=ROUND_HALF_UP)
    s = f"{d:,.{places}f}".replace(",", " ").replace(".", ",")
    return s[:-places - 1] if places and s.endswith("," + "0" * places) else s


def curr(code: str) -> str:
    c = str(code or "").strip()
    k = CURR_ALIASES.get(c.lower())
    if k:
        return k
    if re.fullmatch(r"[A-Za-z]{3}", c):
        return c.upper()
    raise CalcError(f"ismeretlen pénznem: {code!r}")


# ------------------------------------------------------------------ MNB-árfolyam
def parse_mnb(xml_text: str) -> dict:
    """A SOAP-válasz (benne escape-elt MNBExchangeRates XML) -> {nap: {pénznem: (Decimal árfolyam 1 egységre)}}"""
    inner = unescape(xml_text)
    out = {}
    for dm in re.finditer(r'<Day date="(\d{4}-\d{2}-\d{2})">(.*?)</Day>', inner, re.S):
        day = {}
        for rm in re.finditer(r'<Rate unit="(\d+)" curr="([A-Z]{3})">([\d.,]+)</Rate>', dm.group(2)):
            unit = int(rm.group(1)) or 1
            day[rm.group(2)] = dec(rm.group(3)) / unit
        if day:
            out[dm.group(1)] = day
    return out


def _soap(method: str, body: str = "") -> str:
    env = ('<?xml version="1.0" encoding="utf-8"?><soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">'
           f'<soap:Body><{method} xmlns="{MNB_NS}">{body}</{method}></soap:Body></soap:Envelope>')
    req = urllib.request.Request(MNB_URL, data=env.encode("utf-8"), headers={
        "Content-Type": "text/xml; charset=utf-8", "SOAPAction": f"{MNB_NS}MNBArfolyamServiceSoap/{method}",
        "User-Agent": "Alfred-arfolyam/1"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read(2_000_000).decode("utf-8", "replace")


class FX:
    def __init__(self, store, clock=datetime.now, fetch=_soap):
        self.store, self.clock, self.fetch = store, clock, fetch
        store.db.executescript(SCHEMA)
        store.db.commit()
        self.last_try = None
        self.range_try = None                                   # 7.0-B4: a 30 napos sor háttérlekérése
        self.range_err = ""
        self.running = False

    def _save(self, days: dict):
        db = self.store.db
        with db.lock:
            for d, rates in days.items():
                for c, r in rates.items():
                    db.execute("INSERT OR REPLACE INTO fx_rates(day,curr,rate,unit) VALUES(?,?,?,1)", (d, c, str(r)))
            db.commit()

    def refresh(self, force=False) -> bool:
        """A mai árfolyam letöltése (óránként legfeljebb egy próbálkozás). True: sikerült."""
        now = self.clock()
        if not force and self.last_try and now - self.last_try < timedelta(hours=1):
            return False
        self.last_try = now
        try:
            days = parse_mnb(self.fetch("GetCurrentExchangeRates"))
        except Exception:
            return False
        if days:
            self._save(days)
        return bool(days)

    def fetch_range(self, start: date, end: date, currs=("EUR", "USD")) -> bool:
        body = (f"<startDate>{start.isoformat()}</startDate><endDate>{end.isoformat()}</endDate>"
                f"<currencyNames>{','.join(currs)}</currencyNames>")
        try:
            days = parse_mnb(self.fetch("GetExchangeRates", body))
        except Exception:
            return False
        if days:
            self._save(days)
        return bool(days)

    # ---------------------------------------------------------------- 7.0-B4: trend (Árfolyam csempe, fx.history)
    def series(self, c: str, days: int = 30, on: date = None) -> list:
        """-> [(nap, Decimal)] a helyben tárolt árfolyamokból, [on-days, on] között, időrendben."""
        c, on = curr(c), on or self.clock().date()
        q = "SELECT day, rate FROM fx_rates WHERE curr=? AND day>=? AND day<=? ORDER BY day"
        return [(d, Decimal(r)) for d, r in self.store.db.execute(q, (c, (on - timedelta(days=days)).isoformat(), on.isoformat()))]

    @staticmethod
    def last_workday(d: date) -> date:
        while d.weekday() >= 5:
            d -= timedelta(days=1)
        return d

    def needs_range(self, currs=("EUR", "USD", "CHF"), days: int = 30) -> bool:
        today = self.clock().date()
        for c in currs:
            s = self.series(c, days)
            if len(s) < days // 3 or s[-1][0] < self.last_workday(today).isoformat():
                return True
        return False

    def ensure_range(self, currs=("EUR", "USD", "CHF"), days: int = 30, force=False) -> bool:
        """Ha hiányos a sor, egy lekérés (óránként legfeljebb egy). True: volt sikeres lekérés."""
        now = self.clock()
        if not force and self.range_try and now - self.range_try < timedelta(hours=1):
            return False
        if not self.needs_range(currs, days):
            return False
        self.range_try = now
        today = now.date()
        ok = self.fetch_range(today - timedelta(days=days + 1), today, tuple(currs))
        self.range_err = "" if ok else "az MNB nem érhető el"
        return ok

    def kick(self, currs=("EUR", "USD", "CHF"), days: int = 30):
        """Háttérben pótolja a 30 napos sort (a csempe nem vár a hálózatra)."""
        if self.running or (self.range_try and self.clock() - self.range_try < timedelta(hours=1)) or not self.needs_range(currs, days):
            return
        import threading
        self.running = True

        def bg():
            try:
                self.ensure_range(currs, days)
            finally:
                self.running = False
        threading.Thread(target=bg, daemon=True, name="fx-range").start()

    def rate(self, c: str, on: date = None) -> tuple:
        """-> (Decimal HUF/egység, nap) – a megadott napon vagy előtte utoljára közzétett árfolyam."""
        c = curr(c)
        if c == "HUF":
            return Decimal(1), (on or self.clock().date()).isoformat()
        on = on or self.clock().date()
        q = "SELECT rate, day FROM fx_rates WHERE curr=? AND day<=? ORDER BY day DESC LIMIT 1"
        row = self.store.db.execute(q, (c, on.isoformat())).fetchone()
        stale = row is None or (on - date.fromisoformat(row[1])).days > 4
        if stale:
            if on >= self.clock().date() - timedelta(days=1):
                self.refresh()
            else:
                self.fetch_range(on - timedelta(days=7), on, (c,))
            row = self.store.db.execute(q, (c, on.isoformat())).fetchone()
        if row is None:
            raise CalcError(f"nincs {c} árfolyam (az MNB most nem érhető el, és még nincs helyben tárolt adat)")
        return Decimal(row[0]), row[1]

    def convert(self, amount, frm: str, to: str = "HUF", on: date = None) -> dict:
        a = dec(amount)
        rf, df = self.rate(frm, on)
        rt, dt = self.rate(to, on)
        res = a * rf / rt
        return {"amount": a, "from": curr(frm), "to": curr(to), "result": res, "day": min(df, dt) if curr(frm) != "HUF" and curr(to) != "HUF" else (df if curr(frm) != "HUF" else dt),
                "rate": rf / rt}


# ------------------------------------------------------------------ ÁFA
def vat(amount, rate=27, gross=False) -> dict:
    a, r = dec(amount), dec(rate)
    if r < 0 or r > 100:
        raise CalcError("az ÁFA-kulcs 0–100% közötti")
    if gross:
        net = (a * 100 / (100 + r)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return {"net": net, "vat": a - net, "gross": a, "rate": r}
    v = (a * r / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {"net": a, "vat": v, "gross": a + v, "rate": r}


# ------------------------------------------------------------------ mértékegység
UNITS = {  # egység -> (dimenzió, szorzó az alapegységre)
    "mg": ("tömeg", Decimal("0.000001")), "g": ("tömeg", Decimal("0.001")), "dkg": ("tömeg", Decimal("0.01")),
    "kg": ("tömeg", Decimal(1)), "q": ("tömeg", Decimal(100)), "t": ("tömeg", Decimal(1000)), "tonna": ("tömeg", Decimal(1000)),
    "lb": ("tömeg", Decimal("0.45359237")), "oz": ("tömeg", Decimal("0.028349523125")),
    "mm": ("hossz", Decimal("0.001")), "cm": ("hossz", Decimal("0.01")), "dm": ("hossz", Decimal("0.1")), "m": ("hossz", Decimal(1)),
    "km": ("hossz", Decimal(1000)), "in": ("hossz", Decimal("0.0254")), "inch": ("hossz", Decimal("0.0254")),
    "col": ("hossz", Decimal("0.0254")), "ft": ("hossz", Decimal("0.3048")), "láb": ("hossz", Decimal("0.3048")),
    "ml": ("térfogat", Decimal("0.001")), "cl": ("térfogat", Decimal("0.01")), "dl": ("térfogat", Decimal("0.1")),
    "l": ("térfogat", Decimal(1)), "liter": ("térfogat", Decimal(1)), "hl": ("térfogat", Decimal(100)),
    "m3": ("térfogat", Decimal(1000)), "gal": ("térfogat", Decimal("3.785411784")),
    "mm2": ("terület", Decimal("0.000001")), "cm2": ("terület", Decimal("0.0001")), "m2": ("terület", Decimal(1)),
    "ha": ("terület", Decimal(10000)), "km2": ("terület", Decimal(1000000)),
    "db": ("darab", Decimal(1)), "pár": ("darab", Decimal(2)), "tucat": ("darab", Decimal(12)),
}
UNIT_ALIASES = {"gramm": "g", "kilogramm": "kg", "kiló": "kg", "kilo": "kg", "deka": "dkg", "méter": "m", "meter": "m",
                "centi": "cm", "centiméter": "cm", "milliméter": "mm", "kilométer": "km", "négyzetméter": "m2", "m²": "m2",
                "köbméter": "m3", "m³": "m3", "font": "lb", "pound": "lb", "unc": "oz", "gallon": "gal", "darab": "db", "pc": "db",
                "pcs": "db", "hüvelyk": "in", "lit": "l", "litre": "l"}


def _unit(u: str) -> str:
    u = str(u or "").strip().lower().rstrip(".")
    u = UNIT_ALIASES.get(u, u)
    if u not in UNITS:
        raise CalcError(f"ismeretlen mértékegység: {u!r}")
    return u


def convert_unit(value, frm: str, to: str) -> Decimal:
    f, t = _unit(frm), _unit(to)
    if UNITS[f][0] != UNITS[t][0]:
        raise CalcError(f"nem váltható: {UNITS[f][0]} → {UNITS[t][0]}")
    return dec(value) * UNITS[f][1] / UNITS[t][1]


# ------------------------------------------------------------------ munkanap (Magyarország)
def easter(y: int) -> date:
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return date(y, month, day)


def holidays(y: int) -> dict:
    e = easter(y)
    h = {date(y, 1, 1): "újév", date(y, 3, 15): "nemzeti ünnep", e - timedelta(days=2): "nagypéntek",
         e: "húsvét", e + timedelta(days=1): "húsvéthétfő", date(y, 5, 1): "a munka ünnepe",
         e + timedelta(days=49): "pünkösd", e + timedelta(days=50): "pünkösdhétfő", date(y, 8, 20): "államalapítás ünnepe",
         date(y, 10, 23): "nemzeti ünnep", date(y, 11, 1): "mindenszentek", date(y, 12, 25): "karácsony",
         date(y, 12, 26): "karácsony másnapja"}
    if y >= 2025:
        h[date(y, 12, 24)] = "szenteste"
    return h


def parse_swaps(raw: str) -> tuple:
    work, rest = set(), set()
    for tok in re.findall(r"([+-])\s*(\d{4}-\d{2}-\d{2})", str(raw or "")):
        (work if tok[0] == "+" else rest).add(date.fromisoformat(tok[1]))
    return work, rest


def is_workday(d: date, swaps=(set(), set())) -> bool:
    work, rest = swaps
    if d in work:
        return True
    if d in rest or d.weekday() >= 5:
        return False
    return d not in holidays(d.year)


def add_workdays(start: date, n: int, swaps=(set(), set())) -> date:
    if abs(n) > 3650:
        raise CalcError("legfeljebb 3650 munkanap")
    step = 1 if n >= 0 else -1
    d, left = start, abs(n)
    while left:
        d += timedelta(days=step)
        if is_workday(d, swaps):
            left -= 1
    return d


def workdays_between(a: date, b: date, swaps=(set(), set())) -> int:
    if b < a:
        return -workdays_between(b, a, swaps)
    n, d = 0, a
    while d < b:
        d += timedelta(days=1)
        if is_workday(d, swaps):
            n += 1
    return n


# ------------------------------------------------------------------ ellenőrzők
def check_taxid(s: str) -> dict:
    raw = re.sub(r"[\s.]", "", str(s or "")).upper()
    eu = raw.startswith("HU")
    m = re.fullmatch(r"HU(\d{8})", raw) if eu else re.fullmatch(r"(\d{8})-?(\d)?-?(\d{2})?", raw)
    if not m:
        return {"ok": False, "why": "formátum: 12345678-1-12 (vagy közösségi: HU12345678)"}
    base = m.group(1)
    w = (9, 7, 3, 1, 9, 7, 3)
    cd = (10 - sum(int(base[i]) * w[i] for i in range(7)) % 10) % 10
    if cd != int(base[7]):
        return {"ok": False, "why": "az ellenőrző számjegy (8.) nem stimmel – elírás valószínű"}
    if not eu and m.group(2) is not None:
        if m.group(2) not in "12345":
            return {"ok": False, "why": "az ÁFA-kód (9. jegy) csak 1–5 lehet"}
        area = int(m.group(3) or 0)
        if not (2 <= area <= 20 or 22 <= area <= 44 or area == 51):
            return {"ok": False, "why": "ismeretlen területi kód (utolsó két jegy)"}
    return {"ok": True, "why": "formailag helyes" + (" (közösségi adószám)" if eu else "")}


def check_iban(s: str) -> dict:
    raw = re.sub(r"[\s-]", "", str(s or "")).upper()
    if re.fullmatch(r"\d{16}|\d{24}", raw):                       # magyar belföldi számlaszám (GIRO)
        for i in range(0, len(raw), 8):
            blk = raw[i:i + 8]
            if sum(int(blk[j]) * (9, 7, 3, 1)[j % 4] for j in range(8)) % 10:
                return {"ok": False, "why": f"a {i // 8 + 1}. nyolcas blokk ellenőrző jegye hibás"}
        return {"ok": True, "why": "formailag helyes magyar bankszámlaszám"}
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", raw):
        return {"ok": False, "why": "IBAN formátum: országkód + 2 ellenőrző szám + számlaszám"}
    if raw.startswith("HU") and len(raw) != 28:
        return {"ok": False, "why": "a magyar IBAN 28 karakter"}
    num = "".join(str(int(ch, 36)) for ch in raw[4:] + raw[:4])
    if int(num) % 97 != 1:
        return {"ok": False, "why": "az IBAN ellenőrző összege hibás – elírás valószínű"}
    return {"ok": True, "why": "formailag helyes IBAN"}


INCOTERMS = {
    "EXW": ("Ex Works – telephelyen átadva", "Az eladó a saját telephelyén rendelkezésre bocsátja az árut; MINDEN költség és kockázat (rakodás, fuvar, vám) a vevőé."),
    "FCA": ("Free Carrier – fuvarozónak átadva", "Az eladó a megnevezett helyen átadja a vevő fuvarozójának, kiviteli vámkezeléssel; onnan a kockázat a vevőé."),
    "CPT": ("Carriage Paid To – fuvardíj fizetve", "Az eladó fizeti a fuvart a rendeltetési helyig, de a kockázat már az első fuvarozónak átadáskor a vevőre száll."),
    "CIP": ("Carriage and Insurance Paid To – fuvardíj és biztosítás fizetve", "Mint a CPT, de az eladó magas fedezetű (ICC A) biztosítást is köt a vevő javára."),
    "DAP": ("Delivered at Place – rendeltetési helyen kirakodatlanul", "Az eladó viseli a költséget és a kockázatot a megnevezett helyig, a kirakodás és a behozatali vám a vevőé."),
    "DPU": ("Delivered at Place Unloaded – rendeltetési helyen kirakodva", "Mint a DAP, de a kirakodás is az eladó feladata és kockázata."),
    "DDP": ("Delivered Duty Paid – vámkezelve, leszállítva", "Az eladó mindent visel a rendeltetési helyig, a behozatali vámot és adókat is; a vevőnek a legkényelmesebb."),
    "FAS": ("Free Alongside Ship – hajó mellett (tengeri)", "Az eladó a hajó mellé szállítja az árut a kikötőben; onnan a kockázat a vevőé."),
    "FOB": ("Free On Board – hajón átadva (tengeri)", "A kockázat akkor száll át, amikor az áru a hajó fedélzetére kerül; a tengeri fuvar a vevőé."),
    "CFR": ("Cost and Freight – költség és fuvar (tengeri)", "Az eladó fizeti a tengeri fuvart, de a kockázat a berakodáskor átszáll a vevőre."),
    "CIF": ("Cost, Insurance and Freight – költség, biztosítás, fuvar (tengeri)", "Mint a CFR, de az eladó minimális fedezetű (ICC C) biztosítást is köt."),
}


def incoterm(code: str) -> str:
    c = str(code or "").strip().upper()[:3]
    if c in INCOTERMS:
        t, d = INCOTERMS[c]
        return f"{c} – {t}\n{d}\n(Incoterms® 2020; a szerződés szövege az irányadó.)"
    if not c:
        return "Incoterms® 2020: " + ", ".join(INCOTERMS) + ". Kérdezz rá egyre, pl. „mit jelent a DAP?”"
    raise CalcError(f"ismeretlen Incoterms-kód: {c} (ismertek: {', '.join(INCOTERMS)})")


# ------------------------------------------------------------------ eszközök
def add_tools(tb, fx: FX, settings_get=lambda k: ""):
    from .tools import Tool, ToolError
    tb.fx = fx

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except CalcError as e:
                raise ToolError(str(e))
        return w

    def _day(s):
        if not s:
            return None
        s = str(s).strip().lower()
        today = fx.clock().date()
        if s in ("ma", "mai"):
            return today
        if s in ("tegnap",):
            return today - timedelta(days=1)
        m = re.match(r"(\d+)\s*(nap|het|hét|honap|hónap)\w*\s*(ezelott|ezelőtt|korábban|korabban)?", s)
        if m:
            n = int(m.group(1)) * {"nap": 1, "het": 7, "hét": 7, "honap": 30, "hónap": 30}[m.group(2)]
            return today - timedelta(days=n)
        try:
            return date.fromisoformat(s.replace(".", "-").strip("-")[:10])
        except ValueError:
            pass
        from .dateparse import parse as _dparse                 # 6.0: „december 1”, „jan. 15”
        p = _dparse(s, datetime.combine(today, datetime.min.time()))
        if p.has_date and not p.rest.strip(" .,"):
            return p.when.date()
        raise CalcError("dátum: ÉÉÉÉ-HH-NN, „ma”, „30 napja”, „december 1”")

    def t_rate(currency="EUR", day=""):
        on = _day(day)
        r, d = fx.rate(currency, on)
        note = "" if d == (on or fx.clock().date()).isoformat() else f" (a {d}-i, legutóbb közzétett MNB-árfolyam)"
        return {"text": f"1 {curr(currency)} = {fmt(r, 2)} Ft{note or f' (MNB, {d})'}"}

    def t_convert(amount, frm, to="HUF", day=""):
        on = _day(day)
        r = fx.convert(amount, frm, to, on)
        txt = f"{fmt(r['amount'])} {r['from']} = {fmt(r['result'], 0 if r['to'] == 'HUF' else 2)} {r['to']} (MNB {r['day']}, árfolyam {fmt(r['rate'], 4)})"
        if on is None and r["from"] != "HUF":
            try:
                past = fx.convert(amount, frm, to, fx.clock().date() - timedelta(days=30))
                diff = (r["result"] - past["result"]) / past["result"] * 100 if past["result"] else Decimal(0)
                txt += f"\n30 napja: {fmt(past['result'], 0 if r['to'] == 'HUF' else 2)} {r['to']} ({'+' if diff >= 0 else ''}{fmt(diff, 1)}%)"
            except CalcError:
                pass
        return {"text": txt}

    def t_history(currency="EUR", days=30):
        c, n = curr(currency), max(7, min(365, int(days or 30)))
        if c == "HUF":
            raise CalcError("a forint árfolyama forintban mindig 1")
        if settings_get("world.offline") != "1":
            fx.ensure_range((c,), n)
        s = fx.series(c, n)
        if not s:
            raise CalcError(f"nincs tárolt {c} árfolyam az elmúlt {n} napra (az MNB most nem érhető el, vagy offline mód)")
        (d0, a), (d1, b) = s[0], s[-1]
        lo, hi = min(s, key=lambda x: x[1]), max(s, key=lambda x: x[1])
        ch = (b - a) / a * 100 if a else Decimal(0)
        txt = (f"{c} az elmúlt {n} napban (MNB, {len(s)} közzétett nap): {d0}: {fmt(a, 2)} Ft → {d1}: {fmt(b, 2)} Ft "
               f"({'+' if ch >= 0 else ''}{fmt(ch, 1)}%). Legalacsonyabb {fmt(lo[1], 2)} ({lo[0]}), legmagasabb {fmt(hi[1], 2)} ({hi[0]}).")
        if (fx.clock().date() - date.fromisoformat(d1)).days > 4:
            txt += f" Figyelem: a legutóbbi adat {d1}-i (nem frissült)."
        return {"text": txt}

    def t_vat(amount, rate=27, gross=0):
        r = vat(amount, rate, bool(gross))
        return {"text": f"nettó {fmt(r['net'])} + ÁFA {fmt(r['rate'], 0)}% {fmt(r['vat'])} = bruttó {fmt(r['gross'])}"}

    def t_unit(value, frm, to):
        return {"text": f"{fmt(dec(value), 4)} {_unit(frm)} = {fmt(convert_unit(value, frm, to), 4)} {_unit(to)}"}

    def t_workday(days=0, start="", end=""):
        swaps = parse_swaps(settings_get("calendar.workday_swaps"))
        if end:                                                 # 6.0: két dátum közötti munkanapok
            a, b = _day(start) or fx.clock().date(), _day(end)
            if a > b and not re.match(r"\d{4}", str(start)):     # „december 1 és január 15”: a kezdet tavalyi
                a = a.replace(year=a.year - 1)
            n = workdays_between(a, b, swaps)
            return {"text": f"{a.isoformat()} és {b.isoformat()} között {n} munkanap ({(b - a).days} naptári nap, "
                            f"a kezdőnapot nem, a végnapot beleszámolva). (Áthelyezett munkanapok: Gépház → calendar.workday_swaps.)"}
        s = _day(start) or fx.clock().date()
        d = add_workdays(s, int(days), swaps)
        wd = ["hétfő", "kedd", "szerda", "csütörtök", "péntek", "szombat", "vasárnap"][d.weekday()]
        cal = (d - s).days
        skipped = [f"{k.strftime('%m.%d.')} {v}" for k, v in sorted(holidays(s.year).items()) + sorted(holidays(d.year).items())
                   if min(s, d) < k <= max(s, d) and k.weekday() < 5]
        txt = f"{s.isoformat()} + {days} munkanap = {d.isoformat()} ({wd}), {cal} naptári nap."
        if skipped:
            txt += " Kihagyott ünnep: " + ", ".join(dict.fromkeys(skipped)) + "."
        txt += " (Áthelyezett munkanapok: Gépház → calendar.workday_swaps.)"
        return {"text": txt}

    def t_tax(number):
        r = check_taxid(number)
        return {"text": ("✓ " if r["ok"] else "✗ ") + f"{number}: {r['why']}. (Csak formai ellenőrzés – a NAV-nyilvántartást nem nézi.)"}

    def t_iban(number):
        r = check_iban(number)
        return {"text": ("✓ " if r["ok"] else "✗ ") + f"{r['why']}. (Csak formai ellenőrzés.)"}

    tb.add(Tool("fx.rate", "MNB hivatalos árfolyam (currency: EUR/USD/…, day?: ÉÉÉÉ-HH-NN vagy „30 napja”)", "read",
                {"currency": (str, False), "day": (str, False)}, guard(t_rate)))
    tb.add(Tool("fx.convert", "pénznem-átváltás MNB-árfolyamon (amount, frm, to?=HUF, day?) – 30 napos összevetéssel", "read",
                {"amount": (str, True), "frm": (str, True), "to": (str, False), "day": (str, False)}, guard(t_convert)))
    tb.add(Tool("fx.history", "MNB-árfolyam alakulása (currency: EUR/USD/…, days?=30): első/utolsó, változás %, min/max – 7.0", "read",
                {"currency": (str, False), "days": (int, False)}, guard(t_history)))
    tb.add(Tool("vat.calc", "ÁFA-számítás: nettó→bruttó vagy gross=1 esetén bruttó→nettó (amount, rate?=27)", "read",
                {"amount": (str, True), "rate": (str, False), "gross": (int, False)}, guard(t_vat)))
    tb.add(Tool("unit.convert", "mértékegység-váltás (value, frm, to): tömeg, hossz, térfogat, terület, darab", "read",
                {"value": (str, True), "frm": (str, True), "to": (str, True)}, guard(t_unit)))
    tb.add(Tool("workday.calc", "munkanap-számítás magyar ünnepekkel (days: +/- munkanap, start?: dátum, alap: ma; end?: két dátum közötti munkanapok)", "read",
                {"days": (int, False), "start": (str, False), "end": (str, False)}, guard(t_workday)))
    tb.add(Tool("taxid.check", "magyar / közösségi adószám formai ellenőrzése (ellenőrző számjegy, ÁFA-kód, területi kód)", "read",
                {"number": (str, True)}, guard(t_tax)))
    tb.add(Tool("iban.check", "IBAN vagy magyar bankszámlaszám formai ellenőrzése", "read", {"number": (str, True)}, guard(t_iban)))
    tb.add(Tool("incoterms.explain", "Incoterms® 2020 szokvány magyarázata (code: EXW, FCA, DAP, DDP, FOB, CIF …)", "read",
                {"code": (str, False)}, guard(lambda code="": {"text": incoterm(code)})))
