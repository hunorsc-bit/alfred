"""Rocket – Elemzések (W11): költés beszállító/kategória szerint, árelőzmény, ABC-elemzés, megtakarítás-kimutatás.

Forrás: a Hawkeye rendelései (saját Excelből betöltve vagy rögzítve). Minden szám KÓDBÓL (Decimal), a deviza a
rendelés napján érvényes MNB-árfolyamon forintosítva (ha az nem érhető el, a legutóbbi tárolton – ezt jelzi).
Üzleti pénzügyi adat: az eszközök `sensitive`-k (külső AI-nak, Telegramra soha).
"""
import re
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from . import office
from .calc import CalcError, dec, fmt


class AnalyticsError(Exception):
    pass


def _fold(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def period(text: str, today: date) -> tuple:
    """„az elmúlt 30 napban”, „negyedév”, „idén”, „12 hónap”, „2026”, „november” -> (kezdet, vég, címke)"""
    f = _fold(text)
    if not f.strip():
        return today - timedelta(days=30), today, "az elmúlt 30 nap"
    m = re.search(r"(\d+)\s*(nap|het|honap|ev)", f)
    if m:
        n, u = int(m.group(1)), m.group(2)
        days = n * {"nap": 1, "het": 7, "honap": 30, "ev": 365}[u]
        return today - timedelta(days=days), today, f"az elmúlt {n} {['nap','hét','hónap','év'][['nap','het','honap','ev'].index(u)]}"
    if "negyedev" in f:
        return today - timedelta(days=91), today, "az elmúlt negyedév"
    if re.search(r"\b(iden|ebben az evben|ev eleje)", f):
        return date(today.year, 1, 1), today, f"{today.year} eleje óta"
    if "tavaly" in f:
        return date(today.year - 1, 1, 1), date(today.year - 1, 12, 31), str(today.year - 1)
    m = re.search(r"\b(20\d\d)\b", f)
    if m:
        y = int(m.group(1))
        return date(y, 1, 1), min(date(y, 12, 31), today), str(y)
    months = ["januar", "februar", "marcius", "aprilis", "majus", "junius", "julius", "augusztus", "szeptember", "oktober", "november", "december"]
    for i, mn in enumerate(months, 1):
        if mn in f:
            y = today.year if i <= today.month else today.year - 1
            end = date(y + (i == 12), 1 if i == 12 else i + 1, 1) - timedelta(days=1)
            return date(y, i, 1), min(end, today), f"{y}. {mn}"
    if "honap" in f:
        return today - timedelta(days=30), today, "az elmúlt hónap"
    return today - timedelta(days=30), today, "az elmúlt 30 nap"


class Analytics:
    def __init__(self, procurement, fx=None, output=None):
        self.pr, self.fx, self.out = procurement, fx, output

    def lines(self, start: date, end: date) -> list:
        """A rendelések tételsorai forintosítva: [{date, supplier, code, name, category, qty, unit_price, huf, currency}]"""
        out = []
        for o in self.pr.orders("mind"):
            if o["status"] == "törölve":
                continue
            d = date.fromisoformat(o["created"][:10])
            if not (start <= d <= end):
                continue
            for it in o["items"]:
                if not it.get("price"):
                    continue
                qty, price = dec(it["qty"]), dec(it["price"])
                cur = it.get("currency") or o["currency"] or "HUF"
                rate = Decimal(1)
                if cur != "HUF" and self.fx is not None:
                    try:
                        rate = self.fx.rate(cur, d)[0]
                    except CalcError:
                        rate = None
                out.append({"date": d, "ts": (o["created"], o["id"]), "order": o["number"], "supplier": o["supplier"], "code": it.get("code", ""), "name": it["name"],
                            "category": it.get("category") or "(nincs kategória)", "qty": qty, "unit_price": price, "currency": cur,
                            "huf": (qty * price * rate).quantize(Decimal("1"), rounding=ROUND_HALF_UP) if rate is not None else None})
        out.sort(key=lambda l: l["ts"])
        return out

    def spend(self, text="") -> dict:
        s, e, label = period(text, self.pr.today())
        ls = self.lines(s, e)
        by_s, by_c = {}, {}
        for l in ls:
            if l["huf"] is None:
                continue
            by_s[l["supplier"]] = by_s.get(l["supplier"], 0) + l["huf"]
            by_c[l["category"]] = by_c.get(l["category"], 0) + l["huf"]
        total = sum(by_s.values(), Decimal(0))
        return {"label": label, "total": total, "suppliers": sorted(by_s.items(), key=lambda x: -x[1]),
                "categories": sorted(by_c.items(), key=lambda x: -x[1]), "lines": len(ls),
                "missing_fx": sum(1 for l in ls if l["huf"] is None)}

    def history(self, item: str) -> list:
        f = _fold(item).strip()
        if not f:
            raise AnalyticsError("melyik tétel?")
        ls = self.lines(date(2000, 1, 1), self.pr.today())
        hits = [l for l in ls if f in _fold(l["name"]) or (l["code"] and f in _fold(l["code"]))]
        return sorted(hits, key=lambda l: l["date"])

    def abc(self, text="") -> dict:
        sp = self.spend(text)
        total = sp["total"] or Decimal(1)
        rows, cum = [], Decimal(0)
        for name, v in sp["suppliers"]:
            cum += v
            share = cum / total * 100
            cls = "A" if share <= 80 or not rows else ("B" if share <= 95 else "C")
            rows.append({"supplier": name, "huf": v, "pct": (v / total * 100).quantize(Decimal("0.1")), "cum": share.quantize(Decimal("0.1")), "cls": cls})
        return {"label": sp["label"], "rows": rows, "total": sp["total"]}

    def savings(self, text="") -> dict:
        s, e, label = period(text, self.pr.today())
        all_lines = self.lines(date(2000, 1, 1), e)
        rows, total = [], Decimal(0)
        for l in all_lines:
            if not (s <= l["date"] <= e):
                continue
            key = _fold(l["code"] or l["name"])
            prev = [p for p in all_lines if _fold(p["code"] or p["name"]) == key and p["ts"] < l["ts"] and p["currency"] == l["currency"]]
            if not prev:
                continue
            last = prev[-1]
            diff = (last["unit_price"] - l["unit_price"]) * l["qty"]
            if diff == 0:
                continue
            huf = diff if l["currency"] == "HUF" else (diff * (l["huf"] / (l["qty"] * l["unit_price"])) if l["huf"] else diff)
            huf = huf.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
            total += huf
            rows.append({"name": l["name"], "supplier": l["supplier"], "prev": last["unit_price"], "now": l["unit_price"],
                         "currency": l["currency"], "qty": l["qty"], "huf": huf})
        return {"label": label, "rows": sorted(rows, key=lambda r: -r["huf"]), "total": total}

    def xlsx(self, name: str, header: list, rows: list) -> str:
        if self.out is None:
            return ""
        dst = self.out.reserve(name)
        office.write_xlsx(dst, [("Elemzés", [header] + rows)])
        return dst


def add_tools(tb, an: Analytics):
    from .tools import Tool, ToolError
    tb.analytics = an
    ft = lambda d: fmt(d, 0) + " Ft"

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except (AnalyticsError, CalcError) as e:
                raise ToolError(str(e))
        return w

    def t_spend(period="", by=""):
        r = an.spend(period)
        if not r["lines"]:
            return {"text": f"{r['label']}: nincs áras rendelési tétel. (Töltsd be a rendeléseket: „töltsd be a rendeléseket: …xlsx”.)"}
        out = [f"Költés – {r['label']}: összesen {ft(r['total'])} ({r['lines']} tételsor)"]
        if _fold(by) != "kategoria":
            out.append("Beszállítónként:\n" + "\n".join(f"  {n}: {ft(v)} ({(v / r['total'] * 100).quantize(Decimal('0.1')) if r['total'] else 0}%)" for n, v in r["suppliers"][:10]))
        if _fold(by) != "beszallito":
            out.append("Kategóriánként:\n" + "\n".join(f"  {n}: {ft(v)}" for n, v in r["categories"][:10]))
        if r["missing_fx"]:
            out.append(f"({r['missing_fx']} devizás tétel árfolyam hiányában kimaradt.)")
        f = an.xlsx(f"Költés {r['label']}.xlsx", ["Csoport", "Név", "Összeg (Ft)"],
                    [["beszállító", n, float(v)] for n, v in r["suppliers"]] + [["kategória", n, float(v)] for n, v in r["categories"]])
        if f:
            out.append(f"Táblázat: {f}")
        return {"text": "\n".join(out)}

    def t_hist(item):
        h = an.history(item)
        if not h:
            return {"text": f"Nincs rendelési előzmény erre: {item}"}
        lines = [f"Árelőzmény – {item} ({len(h)} vásárlás):"]
        for l in h[-15:]:
            lines.append(f"  {l['date']} · {l['supplier']} · {fmt(l['qty'], 2)} × {fmt(l['unit_price'], 2)} {l['currency']}")
        first, last = h[0]["unit_price"], h[-1]["unit_price"]
        if len(h) > 1 and first and h[0]["currency"] == h[-1]["currency"]:
            ch = ((last - first) / first * 100).quantize(Decimal("0.1"))
            lines.append(f"Változás az első vásárlás óta: {'+' if ch >= 0 else ''}{fmt(ch, 1)}%")
        return {"text": "\n".join(lines)}

    def t_abc(period=""):
        r = an.abc(period)
        if not r["rows"]:
            return {"text": f"{r['label']}: nincs elemezhető költés."}
        lines = [f"ABC-elemzés – {r['label']} (összesen {ft(r['total'])}):"]
        for c in "ABC":
            grp = [x for x in r["rows"] if x["cls"] == c]
            if grp:
                lines.append(f"{c} ({sum(x['pct'] for x in grp)}% a költésből): " + ", ".join(f"{x['supplier']} {x['pct']}%" for x in grp))
        lines.append("A = a költés kb. 80%-a: itt éri meg a legtöbb tárgyalás; C = sok kis tétel: összevonás, keretszerződés.")
        f = an.xlsx(f"ABC-elemzés {r['label']}.xlsx", ["Beszállító", "Összeg (Ft)", "Arány %", "Halmozott %", "Osztály"],
                    [[x["supplier"], float(x["huf"]), float(x["pct"]), float(x["cum"]), x["cls"]] for x in r["rows"]])
        if f:
            lines.append(f"Táblázat: {f}")
        return {"text": "\n".join(lines)}

    def t_savings(period=""):
        r = an.savings(period)
        if not r["rows"]:
            return {"text": f"{r['label']}: nincs összevethető újravásárlás (megtakarítás az előző vételárhoz mérve számolódik)."}
        lines = [f"Megtakarítás – {r['label']}: {'+' if r['total'] >= 0 else ''}{ft(r['total'])} az előző vételárakhoz képest"]
        for x in r["rows"][:10]:
            lines.append(f"  {x['name']} ({x['supplier']}): {fmt(x['prev'], 2)} → {fmt(x['now'], 2)} {x['currency']} × {fmt(x['qty'], 0)} = {'+' if x['huf'] >= 0 else ''}{ft(x['huf'])}")
        return {"text": "\n".join(lines)}

    S = dict(sensitive=True)
    tb.add(Tool("spend.by", "költéselemzés beszállító és kategória szerint (period?: „az elmúlt negyedévben”, „idén” …; by?: beszállító/kategória)",
                "read", {"period": (str, False), "by": (str, False)}, guard(t_spend), **S))
    tb.add(Tool("price.history", "egy tétel árelőzménye a rendelésekből (item)", "read", {"item": (str, True)}, guard(t_hist), **S))
    tb.add(Tool("abc.analysis", "ABC-elemzés a beszállítókról (period?)", "read", {"period": (str, False)}, guard(t_abc), **S))
    tb.add(Tool("savings.report", "megtakarítás-kimutatás az előző vételárakhoz képest (period?)", "read",
                {"period": (str, False)}, guard(t_savings), **S))
