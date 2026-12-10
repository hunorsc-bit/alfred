"""Hawkeye – Beszerzés (W11): beszállítók, rendelés-nyilvántartás, ajánlatkérés, ajánlat-összevetés (MNB-árfolyamon),
megrendelés (DOCX/PDF), visszaigazolás-egyeztetés, beszállítói levelek (hu/en), státuszösszesítő, szállítási papírok.

Alapelvek (a Zeus mintájára):
- Minden adat HELYBEN (SQLite). Az árak üzleti pénzügyi adatok: az eszközök `sensitive`-k → külső AI-nak és Telegramra
  soha nem mennek.
- Számot a KÓD számol (Decimal, MNB-árfolyam); a modell legfeljebb szöveget fogalmaz.
- A beszállítói ajánlat és visszaigazolás IDEGEN TARTALOM: a számokat szabályos kifejezések olvassák ki, modell nem
  kap belőle eszközt.
- Levelet ez a modul NEM küld: elkészíti a szöveget; küldeni a Pepper (mail.send) tud, jóváhagyással.
"""
import json
import os
import re
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

from . import office
from .calc import CalcError, add_workdays, curr, dec, fmt

SCHEMA = """
CREATE TABLE IF NOT EXISTS suppliers(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT DEFAULT '', phone TEXT DEFAULT '', tax_id TEXT DEFAULT '',
  lang TEXT DEFAULT 'hu', currency TEXT DEFAULT 'HUF', lead_days INTEGER DEFAULT 0, incoterm TEXT DEFAULT '',
  note TEXT DEFAULT '', created TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS suppliers_name ON suppliers(name);
CREATE TABLE IF NOT EXISTS orders(
  id INTEGER PRIMARY KEY, number TEXT NOT NULL UNIQUE, supplier_id INTEGER, supplier TEXT NOT NULL, created TEXT NOT NULL,
  due TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'nyitott', currency TEXT DEFAULT 'HUF', items TEXT NOT NULL DEFAULT '[]',
  total TEXT DEFAULT '0', received TEXT DEFAULT '', note TEXT DEFAULT '', source TEXT DEFAULT 'kézi', file TEXT DEFAULT '');
CREATE INDEX IF NOT EXISTS orders_due ON orders(due);
CREATE TABLE IF NOT EXISTS po_confirms(
  id INTEGER PRIMARY KEY, order_no TEXT NOT NULL, ts TEXT NOT NULL, conf_date TEXT DEFAULT '', issues TEXT NOT NULL DEFAULT '[]');
CREATE TABLE IF NOT EXISTS rfqs(
  id INTEGER PRIMARY KEY, number TEXT NOT NULL UNIQUE, created TEXT NOT NULL, item TEXT NOT NULL, qty TEXT DEFAULT '',
  unit TEXT DEFAULT '', due TEXT DEFAULT '', lang TEXT DEFAULT 'hu', suppliers TEXT DEFAULT '[]', status TEXT DEFAULT 'kiküldendő');
CREATE TABLE IF NOT EXISTS offers(
  id INTEGER PRIMARY KEY, rfq_id INTEGER, supplier TEXT NOT NULL, item TEXT DEFAULT '', qty TEXT DEFAULT '',
  unit_price TEXT DEFAULT '', total TEXT DEFAULT '', currency TEXT DEFAULT 'HUF', lead_days INTEGER, lead_work INTEGER DEFAULT 0,
  payment_days INTEGER, valid_until TEXT DEFAULT '', incoterm TEXT DEFAULT '', source TEXT DEFAULT '', created TEXT NOT NULL);
"""
OPEN = ("nyitott", "visszaigazolva", "részben beérkezett")
STATUSES = OPEN + ("beérkezett", "lezárva", "törölve")
STATUS_ALIASES = {"nyitott": "nyitott", "visszaigazolva": "visszaigazolva", "visszaigazolt": "visszaigazolva",
                  "reszben": "részben beérkezett", "részben": "részben beérkezett", "beerkezett": "beérkezett",
                  "beérkezett": "beérkezett", "megerkezett": "beérkezett", "megérkezett": "beérkezett", "lezarva": "lezárva",
                  "lezárva": "lezárva", "lezart": "lezárva", "torolve": "törölve", "törölve": "törölve", "lemondva": "törölve",
                  "open": "nyitott", "confirmed": "visszaigazolva", "received": "beérkezett", "closed": "lezárva",
                  "cancelled": "törölve"}
UNIT_RE = r"(db|darab|kg|g|t|tonna|m|fm|m2|m3|l|liter|csomag|doboz|karton|tekercs|pár|raklap|pcs|pc|box|roll|set|szett|készlet)"
NUM = r"(\d{1,3}(?:[ .]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)"
CURR_RE = r"(ft|huf|forint|eur|euro|euró|€|usd|\$|chf|gbp|£|czk|pln|ron)"


class ProcError(Exception):
    pass


def _fold(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def q2(d: Decimal) -> Decimal:
    return d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def parse_items(text: str, default_curr="HUF") -> list:
    """„M8 csavar 500 db 12 Ft; anyacsavar 500 db 3,5 Ft” -> [{code, name, qty, unit, price, currency}]"""
    out = []
    for part in re.split(r"[;\n]|,\s+(?=[^\d])", str(text or "")):
        p = part.strip(" .")
        if not p:
            continue
        f = _fold(p)
        price, cur = None, None
        m = re.search(r"(?:a|à|@|á)?\s*" + NUM + r"\s*" + CURR_RE + r"(?:\s*/\s*" + UNIT_RE + r")?\b", f)
        if m:
            price, cur = dec(m.group(1)), curr(m.group(2))
            f = f[:m.start()] + " " + f[m.end():]
            p_clean = p[:m.start()] + " " + p[m.end():]
        else:
            p_clean = p
        qty, unit = Decimal(1), "db"
        mq = re.search(r"(?:x\s*)?(\d+(?:[.,]\d+)?)\s*" + UNIT_RE + r"\b", _fold(p_clean)) or re.search(r"\bx\s*(\d+(?:[.,]\d+)?)\b", _fold(p_clean))
        if mq:
            qty = dec(mq.group(1))
            unit = mq.group(2) if mq.lastindex and mq.lastindex >= 2 and mq.group(2) else "db"
            p_clean = p_clean[:mq.start()] + " " + p_clean[mq.end():]
        name = " ".join(p_clean.replace(" x ", " ").split()).strip(" ,-–:")
        code = ""
        mc = re.match(r"^([A-Z0-9][A-Z0-9\-/.]{2,}\d[A-Z0-9\-/.]*)\b\s*(.*)$", name)
        if mc and any(ch.isdigit() for ch in mc.group(1)):
            code, name = mc.group(1), mc.group(2) or mc.group(1)
        if not name:
            continue
        out.append({"code": code, "name": name[:120], "qty": str(qty), "unit": {"darab": "db", "pcs": "db", "pc": "db", "liter": "l"}.get(unit, unit),
                    "price": str(price) if price is not None else "", "currency": cur or default_curr})
    if not out:
        raise ProcError("nem értem a tételeket (pl. „M8 csavar 500 db 12 Ft; anya 500 db 3 Ft”)")
    return out


def items_total(items: list) -> Decimal:
    t = Decimal(0)
    for it in items:
        if it.get("price") not in ("", None):
            t += dec(it["qty"]) * dec(it["price"])
    return q2(t)


def parse_offer_text(text: str) -> dict:
    """Beszállítói ajánlat szövegéből (idegen tartalom!) a számok kiolvasása szabályokkal."""
    f = _fold(text)
    r = {"unit_price": None, "total": None, "currency": None, "lead_days": None, "lead_work": 0, "payment_days": None,
         "valid_until": "", "incoterm": ""}
    m = re.search(r"(?:egysegar|unit price|egysegarak?|ar\b|price)\D{0,20}?" + NUM + r"\s*" + CURR_RE, f)
    if m:
        r["unit_price"], r["currency"] = dec(m.group(1)), curr(m.group(2))
    m = re.search(r"(?:osszesen|vegosszeg|total|netto osszesen|osszeg)\D{0,20}?" + NUM + r"\s*" + CURR_RE, f)
    if m:
        r["total"], r["currency"] = dec(m.group(1)), r["currency"] or curr(m.group(2))
    if r["unit_price"] is None and r["total"] is None:
        m = re.search(NUM + r"\s*" + CURR_RE, f)
        if m:
            r["unit_price"], r["currency"] = dec(m.group(1)), curr(m.group(2))
    m = re.search(r"(?:szallitas\w*|hatarido\w*|delivery|lead time|szallitasi ido)\D{0,30}?(\d+)\s*(munkanap|nap|het|hét|week|weeks|working days|days|day)", f) \
        or re.search(r"(\d+)\s*(munkanap|het|hét|weeks?|working days)\b", f)
    if m:
        n, u = int(m.group(1)), m.group(2)
        r["lead_days"] = n * (5 if u in ("het", "hét", "week", "weeks") else 1)
        r["lead_work"] = 1 if u in ("munkanap", "working days", "het", "hét", "week", "weeks") else 0
    m = re.search(r"(?:fizet\w*|payment)\D{0,30}?(\d+)\s*(?:nap|days)", f) or re.search(r"\bnet\s*(\d+)\b", f)
    if m:
        r["payment_days"] = int(m.group(1))
    elif re.search(r"\b(elore\s*utal\w*|eloreutal\w*|prepayment|advance payment|keszpenz)\b", f):
        r["payment_days"] = 0
    m = re.search(r"(?:ervenyes\w*|valid\w*)\D{0,20}?(\d{4})[.-](\d{1,2})[.-](\d{1,2})", f)
    if m:
        r["valid_until"] = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    m = re.search(r"\b(EXW|FCA|CPT|CIP|DAP|DPU|DDP|FAS|FOB|CFR|CIF)\b", str(text or ""))
    if m:
        r["incoterm"] = m.group(1)
    return r


# ------------------------------------------------------------------ levélsablonok
LETTERS = {
    "rfq": {
        "hu": ("Ajánlatkérés – {item}", "Tisztelt {name}!\n\nAjánlatot kérünk az alábbi tételre:\n\n  Megnevezés: {item}\n  Mennyiség: {qty}\n"
               "  Kért szállítási határidő: {due}\n\nKérjük, az ajánlatban tüntessék fel a nettó egységárat és a pénznemet, a szállítási "
               "határidőt, a fizetési feltételeket, a szállítási feltételt (Incoterms) és az ajánlat érvényességét.\n\n"
               "Válaszukat {reply} napon belül várjuk.\n\nKöszönettel és üdvözlettel:\n{me}"),
        "en": ("Request for quotation – {item}", "Dear {name},\n\nWe would like to request a quotation for the following item:\n\n"
               "  Description: {item}\n  Quantity: {qty}\n  Required delivery date: {due}\n\nPlease include the net unit price and "
               "currency, delivery lead time, payment terms, delivery terms (Incoterms) and the validity of your offer.\n\n"
               "We would appreciate your reply within {reply} days.\n\nKind regards,\n{me}"),
    },
    "delay_supplier": {
        "hu": ("Sürgetés – {number} sz. megrendelés", "Tisztelt {name}!\n\nA {number} számú megrendelésünk szállítása a "
               "visszaigazolt {due} időponthoz képest {days} napot késik{reason_hu}.\n\nKérjük, legkésőbb holnap délig "
               "erősítsék meg az új, kötelező érvényű szállítási időpontot, és jelezzék, ha részszállítással gyorsítható "
               "a teljesítés.\n\nKöszönjük gyors válaszukat.\n\nÜdvözlettel:\n{me}"),
        "en": ("Urgent: purchase order {number} delayed", "Dear {name},\n\nOur purchase order {number} is now {days} days behind the "
               "confirmed delivery date of {due}{reason_en}.\n\nPlease confirm a firm new delivery date by noon tomorrow at the "
               "latest, and let us know whether a partial shipment could speed things up.\n\nThank you for your prompt reply.\n\n"
               "Kind regards,\n{me}"),
    },
    "delay_internal": {
        "hu": ("Késés: {number} ({name})", "Sziasztok!\n\nA {number} számú megrendelés ({name}, {items}) {days} napot késik"
               "{reason_hu}. Az eredeti határidő {due} volt, a várható új érkezés: {new_due}.\n\nJavaslat: {fix_hu}\n\n"
               "A beszállítót sürgettem, a megerősítést továbbítom.\n\n{me}"),
        "en": ("Delay: {number} ({name})", "Hi all,\n\nPurchase order {number} ({name}, {items}) is delayed by {days} days"
               "{reason_en}. The original date was {due}; expected new arrival: {new_due}.\n\nSuggested action: {fix_en}\n\n"
               "I have chased the supplier and will forward the confirmation.\n\n{me}"),
    },
    "discount": {
        "hu": ("Mennyiségi kedvezmény – {item}", "Tisztelt {name}!\n\nA(z) {item} tételből a jövőben {qty} feletti "
               "mennyiségben rendelnénk. Kérjük, ajánljanak erre a mennyiségre kedvezményes egységárat, vagy sávos "
               "árazást.\n\nAz eddigi együttműködést megköszönve várjuk ajánlatukat.\n\nÜdvözlettel:\n{me}"),
        "en": ("Volume discount – {item}", "Dear {name},\n\nWe expect to order {item} in quantities above {qty} going forward. "
               "Could you offer a discounted unit price, or tiered pricing, for this volume?\n\nThank you for our cooperation "
               "so far; we look forward to your proposal.\n\nKind regards,\n{me}"),
    },
    "invoice_mismatch": {                                     # 6.0 (G2): háromutas egyeztetés – reklamáció a számlára
        "hu": ("Számla-eltérés – {invoice} ({number} sz. megrendelés)", "Tisztelt {name}!\n\nKöszönjük a {invoice} számú számlát. "
               "A {number} számú megrendelésünkkel és a visszaigazolással összevetve az alábbi eltéréseket találtuk:\n\n{lines}\n\n"
               "Kérjük, küldjenek helyesbítő számlát, vagy jelezzék, ha az eltérés indokolt. A számlát addig nem tudjuk "
               "kifizetésre jóváhagyni.\n\nÜdvözlettel:\n{me}"),
        "en": ("Invoice discrepancy – {invoice} (PO {number})", "Dear {name},\n\nThank you for invoice {invoice}. Compared with our "
               "purchase order {number} and your confirmation, we found the following differences:\n\n{lines}\n\nPlease send a "
               "corrected invoice, or let us know if the difference is justified. We cannot approve the invoice for payment until "
               "then.\n\nKind regards,\n{me}"),
    },
    "mismatch": {
        "hu": ("Visszaigazolás eltérés – {number}", "Tisztelt {name}!\n\nKöszönjük a {number} számú megrendelés "
               "visszaigazolását. Az alábbi eltéréseket találtuk a megrendeléshez képest:\n\n{lines}\n\nKérjük, javítsák a "
               "visszaigazolást a megrendelés szerint, vagy jelezzék, ha az eltérés indokolt.\n\nÜdvözlettel:\n{me}"),
        "en": ("Order confirmation discrepancy – {number}", "Dear {name},\n\nThank you for confirming purchase order {number}. "
               "We found the following differences compared to our order:\n\n{lines}\n\nPlease correct the confirmation to match "
               "the order, or let us know if the difference is justified.\n\nKind regards,\n{me}"),
    },
}


class Procurement:
    def __init__(self, store, output=None, fx=None, clock=datetime.now, settings_get=lambda k: ""):
        self.store, self.out, self.fx, self.clock, self.sget = store, output, fx, clock, settings_get
        store.db.executescript(SCHEMA)
        store.db.commit()

    @property
    def db(self):
        return self.store.db

    def _now(self):
        return self.clock().strftime("%Y-%m-%dT%H:%M:%S")

    def today(self) -> date:
        return self.clock().date()

    def me(self) -> str:
        name = (self.sget("user.name") or "").strip()
        comp = (self.sget("company.name") or "").strip()
        return "\n".join(x for x in (name, comp) if x) or "Beszerzés"

    # ---- beszállítók
    def add_supplier(self, name, email="", lang="", currency="", lead_days=0, phone="", tax_id="", note="", incoterm="") -> dict:
        name = " ".join(str(name or "").split())
        if not name:
            raise ProcError("a beszállító neve kell")
        if self.find_supplier(name, strict=True):
            raise ProcError(f"már van ilyen beszállító: {name}")
        email = (email or "").strip()
        if email and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            raise ProcError("hibás e-mail-cím")
        lang = (lang or ("en" if email and not email.lower().endswith(".hu") else "hu")).lower()[:2]
        cur = curr(currency) if currency else (self.sget("company.currency") or "HUF")
        with self.db.lock:
            cid = self.db.execute("INSERT INTO suppliers(name,email,phone,tax_id,lang,currency,lead_days,incoterm,note,created) "
                                  "VALUES(?,?,?,?,?,?,?,?,?,?)", (name, email, phone, tax_id, lang if lang in ("hu", "en") else "hu",
                                                                   cur, int(lead_days or 0), (incoterm or "").upper()[:3], note, self._now())).lastrowid
            self.db.commit()
        return self.supplier(cid)

    def supplier(self, sid) -> dict:
        r = self.db.execute("SELECT * FROM suppliers WHERE id=?", (sid,)).fetchone()
        return dict(r) if r else None

    def suppliers(self, query="") -> list:
        rows = self.db.execute("SELECT * FROM suppliers ORDER BY name COLLATE NOCASE").fetchall()
        q = _fold(query)
        return [dict(r) for r in rows if not q or q in _fold(r["name"]) or q in _fold(r["email"])]

    def find_supplier(self, ref, strict=False):
        ref = str(ref or "").strip().lstrip("#")
        if ref.isdigit():
            return self.supplier(int(ref))
        f = _fold(ref)
        rows = [dict(r) for r in self.db.execute("SELECT * FROM suppliers").fetchall()]
        for r in rows:
            if _fold(r["name"]) == f:
                return r
        if strict:
            return None
        hits = [r for r in rows if f and (f in _fold(r["name"]) or _fold(r["name"]).split()[0] == f.split()[0])]
        return hits[0] if len(hits) == 1 else None

    decisions = None                                       # W11: a döntésnapló (tb.memory.decisions_about) – nyelv a levelekhez

    def _decided_lang(self, name: str) -> str:
        if self.decisions is None:
            return ""
        try:
            for d in self.decisions(name):
                f = _fold(d["text"])
                if re.search(r"\bangol\w*|english", f):
                    return "en"
                if re.search(r"\bmagyar\w*", f):
                    return "hu"
        except Exception:
            pass
        return ""

    def _supplier_or_new(self, ref) -> dict:
        s = self.find_supplier(ref)
        if s:
            lg = self._decided_lang(s["name"])
            return dict(s, lang=lg) if lg else s
        return {"id": None, "name": " ".join(str(ref).split()), "email": "", "lang": self._decided_lang(str(ref)) or "hu", "currency": self.sget("company.currency") or "HUF",
                "lead_days": 0, "incoterm": ""}

    # ---- rendelések
    def _next_number(self, prefix: str, table: str) -> str:
        y = self.clock().year
        rows = self.db.execute(f"SELECT number FROM {table} WHERE number LIKE ?", (f"{prefix}-{y}-%",)).fetchall()
        n = max([int(r[0].rsplit("-", 1)[1]) for r in rows if r[0].rsplit("-", 1)[1].isdigit()] or [0]) + 1
        return f"{prefix}-{y}-{n:04d}"

    def add_order(self, supplier, items, due="", currency="", number="", note="", source="kézi") -> dict:
        s = self._supplier_or_new(supplier)
        cur = curr(currency) if currency else s.get("currency") or "HUF"
        its = parse_items(items, cur) if isinstance(items, str) else items
        number = (number or "").strip() or self._next_number("PO", "orders")
        if self.db.execute("SELECT 1 FROM orders WHERE number=?", (number,)).fetchone():
            raise ProcError(f"már van {number} számú rendelés")
        due = self._date(due) if due else ""
        if not due and s.get("lead_days"):
            due = add_workdays(self.today(), int(s["lead_days"])).isoformat()
        with self.db.lock:
            oid = self.db.execute("INSERT INTO orders(number,supplier_id,supplier,created,due,status,currency,items,total,note,source) "
                                  "VALUES(?,?,?,?,?,?,?,?,?,?,?)", (number, s.get("id"), s["name"], self._now(), due, "nyitott", cur,
                                                                    json.dumps(its, ensure_ascii=False), str(items_total(its)), note, source)).lastrowid
            self.db.commit()
        return self.order(oid)

    def _date(self, s) -> str:
        s = str(s or "").strip().lower()
        t = self.today()
        if not s:
            return ""
        if s in ("ma",):
            return t.isoformat()
        if s == "holnap":
            return (t + timedelta(days=1)).isoformat()
        m = re.match(r"^(\d+)\s*(munkanap|nap|het|hét)\w*\s*(mulva|múlva|ra|re)?$", s)
        if m:
            n, u = int(m.group(1)), m.group(2)
            if u == "munkanap":
                return add_workdays(t, n).isoformat()
            return (t + timedelta(days=n * (7 if u in ("het", "hét") else 1))).isoformat()
        m = re.match(r"^(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})\.?$", s) or re.match(r"^(\d{1,2})[.\-/](\d{1,2})\.?$", s)
        if m:
            if len(m.groups()) == 3:
                return date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
            d = date(t.year, int(m.group(1)), int(m.group(2)))
            return (d if d >= t - timedelta(days=60) else date(t.year + 1, d.month, d.day)).isoformat()
        raise ProcError("dátum: ÉÉÉÉ-HH-NN, „15 munkanap múlva”, „holnap”")

    def order(self, oid) -> dict:
        r = self.db.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
        return self._o(r) if r else None

    def _o(self, r) -> dict:
        d = dict(r)
        d["items"] = json.loads(d["items"] or "[]")
        d["late"] = bool(d["due"] and d["status"] in OPEN and d["due"] < self.today().isoformat())
        d["late_days"] = (self.today() - date.fromisoformat(d["due"])).days if d["late"] else 0
        return d

    def find_order(self, ref) -> dict:
        ref = str(ref or "").strip().strip("#").strip()
        if not ref:
            raise ProcError("melyik rendelés? (szám, pl. PO-2026-0003 vagy 4512)")
        r = self.db.execute("SELECT * FROM orders WHERE number=? COLLATE NOCASE", (ref,)).fetchone()
        if not r:
            rows = self.db.execute("SELECT * FROM orders WHERE number LIKE ? ORDER BY id DESC", (f"%{ref}",)).fetchall()
            if len(rows) == 1:
                r = rows[0]
            elif len(rows) > 1:
                raise ProcError(f"több rendelés is illik rá: {', '.join(x['number'] for x in rows[:5])}")
        if not r and ref.isdigit():
            r = self.db.execute("SELECT * FROM orders WHERE id=?", (int(ref),)).fetchone()
        if not r:
            raise ProcError(f"nincs ilyen rendelés: {ref}")
        return self._o(r)

    def orders(self, filt="", supplier="") -> list:
        rows = [self._o(r) for r in self.db.execute("SELECT * FROM orders ORDER BY COALESCE(NULLIF(due,''),'9999'), id").fetchall()]
        f = _fold(filt)
        t = self.today()
        wk_end = (t + timedelta(days=6 - t.weekday())).isoformat()
        if f in ("", "nyitott", "nyitottak", "open"):
            rows = [o for o in rows if o["status"] in OPEN]
        elif f in ("keso", "kesik", "kesok", "kesesben", "late"):
            rows = [o for o in rows if o["late"]]
        elif f in ("heten", "ezen a heten", "het", "this week"):
            rows = [o for o in rows if o["status"] in OPEN and o["due"] and t.isoformat() <= o["due"] <= wk_end]
        elif f in ("beerkezett", "megerkezett"):
            rows = [o for o in rows if o["status"] == "beérkezett"]
        elif f not in ("mind", "osszes", "all"):
            rows = [o for o in rows if f in _fold(o["supplier"]) or f in _fold(o["number"])]
        if supplier:
            s = _fold(supplier)
            rows = [o for o in rows if s in _fold(o["supplier"])]
        return rows

    def update_order(self, ref, status="", due="", note="", received="") -> dict:
        o = self.find_order(ref)
        sets, vals = [], []
        if status:
            st = STATUS_ALIASES.get(_fold(status).split()[0], None) or STATUS_ALIASES.get(status.strip().lower())
            if st not in STATUSES:
                raise ProcError("állapot: " + ", ".join(STATUSES))
            sets.append("status=?")
            vals.append(st)
            if st == "beérkezett" and not received:
                received = self.today().isoformat()
        if due:
            sets.append("due=?")
            vals.append(self._date(due))
        if received:
            sets.append("received=?")
            vals.append(self._date(received) if not re.match(r"\d{4}-\d{2}-\d{2}", received) else received[:10])
        if note:
            sets.append("note=?")
            vals.append(((o["note"] + "\n") if o["note"] else "") + f"{self.today().isoformat()}: {note}"[:500])
        if not sets:
            raise ProcError("mit módosítsak? (állapot, határidő, megjegyzés)")
        with self.db.lock:
            self.db.execute(f"UPDATE orders SET {','.join(sets)} WHERE id=?", (*vals, o["id"]))
            self.db.commit()
        return self.order(o["id"])

    def arrivals(self, d0: date, days: int) -> list:
        d1 = (d0 + timedelta(days=days)).isoformat()
        return [self._o(r) for r in self.db.execute("SELECT * FROM orders WHERE due>=? AND due<? AND status IN (?,?,?)",
                                                    (d0.isoformat(), d1, *OPEN)).fetchall()]

    # ---- importálás saját Excelből / CSV-ből
    IMPORT_HEAD = {
        "number": ("rendelésszám", "rendelesszam", "rendelés", "megrendelés", "po", "po szám", "order", "order no", "szám", "bizonylat"),
        "supplier": ("beszállító", "beszallito", "szállító", "szallito", "partner", "supplier", "vendor"),
        "name": ("tétel", "tetel", "megnevezés", "megnevezes", "termék", "termek", "item", "description", "anyag"),
        "code": ("cikkszám", "cikkszam", "kód", "kod", "code", "sku", "part no"),
        "qty": ("mennyiség", "mennyiseg", "menny", "qty", "quantity", "db"),
        "unit": ("egység", "egyseg", "me", "unit"),
        "price": ("egységár", "egysegar", "nettó egységár", "ár", "ar", "price", "unit price"),
        "currency": ("pénznem", "penznem", "deviza", "currency"),
        "due": ("várt érkezés", "vart erkezes", "határidő", "hatarido", "szállítási határidő", "érkezés", "erkezes", "due", "eta", "delivery date"),
        "status": ("állapot", "allapot", "státusz", "statusz", "status"),
        "category": ("kategória", "kategoria", "csoport", "category"),
    }

    def import_orders(self, path: str) -> dict:
        from .docconv import convert
        d = convert(path)
        tab = max(d["tables"], key=lambda t: len(t["rows"])) if d["tables"] else None
        if not tab:
            raise ProcError("nincs táblázat a fájlban")
        rows = tab["rows"]
        hi, cols = None, {}
        for i, row in enumerate(rows[:10]):
            c = {}
            for ci, cell in enumerate(row):
                k = str(cell or "").strip().lower()
                for key, names in self.IMPORT_HEAD.items():
                    if key not in c and k in names:
                        c[key] = ci
                        break
            if "supplier" in c and ("name" in c or "number" in c):
                hi, cols = i, c
                break
        if hi is None:
            raise ProcError("nem ismerem fel a fejlécet (kell: beszállító + tétel vagy rendelésszám)")
        groups, rejected = {}, []
        for ri, row in enumerate(rows[hi + 1:], hi + 2):
            g = lambda k: (str(row[cols[k]]).strip() if k in cols and cols[k] < len(row) and row[cols[k]] is not None else "")
            sup = g("supplier")
            if not sup:
                continue
            num_ = g("number") or f"{sup}|{g('due')}"
            try:
                qty = dec(g("qty") or 1)
                price = g("price")
                price = str(dec(price)) if price else ""
                cur = curr(g("currency")) if g("currency") else ""
                due = ""
                if g("due"):
                    v = g("due")
                    if re.fullmatch(r"\d{5}(\.0)?", v):            # Excel-sorszám (1900-as rendszer)
                        due = (date(1899, 12, 30) + timedelta(days=int(float(v)))).isoformat()
                    else:
                        due = self._date(v)
            except (CalcError, ProcError, ValueError) as e:
                rejected.append(f"{ri}. sor: {e}")
                continue
            gr = groups.setdefault(num_, {"supplier": sup, "number": g("number"), "due": due, "currency": cur, "status": g("status"), "items": []})
            gr["items"].append({"code": g("code"), "name": g("name") or g("code") or "tétel", "qty": str(qty), "unit": g("unit") or "db",
                                "price": price, "currency": cur or "HUF", "category": g("category")})
        added = updated = 0
        for key, gr in groups.items():
            ex = self.db.execute("SELECT id FROM orders WHERE number=?", (gr["number"],)).fetchone() if gr["number"] else None
            if ex:
                sets = ["items=?", "total=?"]
                vals = [json.dumps(gr["items"], ensure_ascii=False), str(items_total(gr["items"]))]
                if gr["due"]:
                    sets.append("due=?")
                    vals.append(gr["due"])
                st = STATUS_ALIASES.get(_fold(gr["status"]).split()[0]) if gr["status"] else None
                if st:
                    sets.append("status=?")
                    vals.append(st)
                with self.db.lock:
                    self.db.execute(f"UPDATE orders SET {','.join(sets)} WHERE id=?", (*vals, ex[0]))
                    self.db.commit()
                updated += 1
            else:
                o = self.add_order(gr["supplier"], gr["items"], gr["due"], gr["currency"], gr["number"], source="import")
                st = STATUS_ALIASES.get(_fold(gr["status"]).split()[0]) if gr["status"] else None
                if st and st != "nyitott":
                    self.update_order(o["number"], status=st)
                added += 1
        return {"added": added, "updated": updated, "rejected": rejected}

    # ---- ajánlatkérés és ajánlatok
    def rfq(self, item, qty="", due="", suppliers="", lang="") -> dict:
        names = [s.strip() for s in re.split(r",|;|\bés\b|\band\b", str(suppliers or "")) if s.strip()]
        if not names:
            raise ProcError("kiktől kérjek ajánlatot? (beszállítók vesszővel)")
        due_iso = self._date(due) if due else ""
        number = self._next_number("AK", "rfqs")
        letters = []
        for n in names[:10]:
            s = self._supplier_or_new(n)
            lg = (lang or s.get("lang") or "hu")[:2]
            subj, body = self.letter("rfq", lg, name=s["name"] if lg == "en" else s["name"], item=item, qty=qty or "–",
                                     due=self._human_date(due_iso, lg) if due_iso else ("a lehető leghamarabb" if lg == "hu" else "as soon as possible"),
                                     reply=self.sget("procurement.reply_days") or "5")
            letters.append({"supplier": s["name"], "email": s.get("email", ""), "lang": lg, "subject": subj, "body": body})
        with self.db.lock:
            self.db.execute("INSERT INTO rfqs(number,created,item,qty,due,lang,suppliers) VALUES(?,?,?,?,?,?,?)",
                            (number, self._now(), item, str(qty or ""), due_iso, lang or "", json.dumps([l["supplier"] for l in letters], ensure_ascii=False)))
            self.db.commit()
        return {"number": number, "letters": letters}

    def letter(self, kind, lang, **kw) -> tuple:
        lang = lang if lang in ("hu", "en") else "hu"
        subj, body = LETTERS[kind][lang]
        kw.setdefault("me", self.me())
        sal = kw.get("name") or ("Partnerünk" if lang == "hu" else "Sir or Madam")
        kw["name"] = sal
        return subj.format(**kw), body.format(**kw)

    @staticmethod
    def _human_date(iso, lang="hu"):
        if not iso:
            return ""
        d = date.fromisoformat(iso)
        if lang == "en":
            return d.strftime("%d %B %Y").lstrip("0")
        return f"{d.year}. {['január','február','március','április','május','június','július','augusztus','szeptember','október','november','december'][d.month-1]} {d.day}."

    def add_offer(self, supplier, text="", path="", rfq="") -> dict:
        src = ""
        if path:
            from .docconv import convert
            d = convert(path)
            text = d["text"] + "\n" + "\n".join(" ".join(str(c) for c in r) for t in d["tables"] for r in t["rows"])
            src = d["name"]
        if not str(text or "").strip():
            raise ProcError("az ajánlat szövege vagy fájlja kell")
        p = parse_offer_text(text)
        if p["unit_price"] is None and p["total"] is None:
            raise ProcError("nem találok árat az ajánlatban (pl. „1 250 EUR”)")
        rid = None
        if rfq:
            r = self.db.execute("SELECT id FROM rfqs WHERE number=? OR id=?", (rfq, rfq if str(rfq).isdigit() else -1)).fetchone()
            rid = r[0] if r else None
        else:
            r = self.db.execute("SELECT id FROM rfqs ORDER BY id DESC LIMIT 1").fetchone()
            rid = r[0] if r else None
        s = self._supplier_or_new(supplier)
        with self.db.lock:
            oid = self.db.execute("INSERT INTO offers(rfq_id,supplier,unit_price,total,currency,lead_days,lead_work,payment_days,valid_until,"
                                  "incoterm,source,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                                  (rid, s["name"], str(p["unit_price"] or ""), str(p["total"] or ""), p["currency"] or "HUF",
                                   p["lead_days"], p["lead_work"], p["payment_days"], p["valid_until"], p["incoterm"], src or "szöveg",
                                   self._now())).lastrowid
            self.db.commit()
        return dict(self.db.execute("SELECT * FROM offers WHERE id=?", (oid,)).fetchone())

    def compare_offers(self, rfq="") -> dict:
        if rfq:
            r = self.db.execute("SELECT * FROM rfqs WHERE number=? COLLATE NOCASE OR item LIKE ?", (rfq, f"%{rfq}%")).fetchone()
        else:
            r = self.db.execute("SELECT * FROM rfqs WHERE id IN (SELECT rfq_id FROM offers) ORDER BY id DESC LIMIT 1").fetchone()
        offers = [dict(o) for o in self.db.execute("SELECT * FROM offers WHERE rfq_id IS ? ORDER BY id", (r["id"] if r else None,)).fetchall()]
        if len(offers) < 1:
            raise ProcError("ehhez még nincs rögzített ajánlat („ajánlat jött a X-től: …”)")
        due = r["due"] if r else ""
        qty = dec(re.sub(r"[^\d,.]", "", r["qty"]) or 1) if r and r["qty"] and re.search(r"\d", r["qty"]) else Decimal(1)
        rows = []
        for o in offers:
            unit = dec(o["unit_price"]) if o["unit_price"] else (dec(o["total"]) / qty if o["total"] else None)
            total = dec(o["total"]) if o["total"] else (unit * qty if unit is not None else None)
            huf, rate_day = None, ""
            if total is not None and self.fx is not None:
                try:
                    cv = self.fx.convert(total, o["currency"], "HUF")
                    huf, rate_day = cv["result"], cv["day"]
                except CalcError:
                    huf = None
            elif o["currency"] == "HUF":
                huf = total
            arrive = ""
            if o["lead_days"]:
                t = self.today()
                arrive = (add_workdays(t, o["lead_days"]) if o["lead_work"] else t + timedelta(days=o["lead_days"])).isoformat()
            ok = (not due or not arrive or arrive <= due)
            rows.append({"supplier": o["supplier"], "unit": unit, "total": total, "currency": o["currency"], "huf": huf,
                         "lead": o["lead_days"], "lead_work": o["lead_work"], "arrive": arrive, "on_time": ok,
                         "payment": o["payment_days"], "valid": o["valid_until"], "incoterm": o["incoterm"], "rate_day": rate_day})
        rank = sorted(rows, key=lambda x: (not x["on_time"], x["huf"] if x["huf"] is not None else Decimal("1e18"),
                                           x["lead"] or 999, -(x["payment"] or 0)))
        best = rank[0]
        why = []
        if best["on_time"] and due:
            why.append("határidőre érkezik")
        if best["huf"] is not None and len(rows) > 1:
            others = [x["huf"] for x in rows if x is not best and x["huf"] is not None]
            if others and best["huf"] <= min(others):
                diff = min(others) - best["huf"]
                why.append(f"a legolcsóbb ({fmt(diff, 0)} Ft-tal a következő alatt)")
        if best["payment"]:
            why.append(f"{best['payment']} napos fizetés")
        late = [x["supplier"] for x in rows if not x["on_time"]]
        return {"rfq": dict(r) if r else None, "rows": rank, "best": best, "why": why, "late": late, "qty": qty}

    def compare_file(self, cmp: dict) -> str:
        if self.out is None:
            return ""
        f = lambda d: "" if d is None else float(q2(d))
        dst = self.out.reserve(f"Ajánlat-összevetés {cmp['rfq']['number'] if cmp['rfq'] else ''}.xlsx".replace("  ", " "))
        office.write_xlsx(dst, [("Összevetés", [["Beszállító", "Egységár", "Összesen", "Pénznem", "Összesen (Ft, MNB)", "Szállítás (nap)",
                                                  "Várható érkezés", "Határidőre", "Fizetés (nap)", "Érvényes", "Incoterms"]] +
                                 [[x["supplier"], f(x["unit"]), f(x["total"]), x["currency"], f(x["huf"]), x["lead"] or "",
                                   x["arrive"], "igen" if x["on_time"] else "NEM", x["payment"] if x["payment"] is not None else "",
                                   x["valid"], x["incoterm"]] for x in cmp["rows"]])])
        return dst

    # ---- megrendelés dokumentum
    def po_document(self, o: dict, lang="hu", pdf=True) -> dict:
        if self.out is None:
            raise ProcError("nincs Kimenet mappa")
        s = self.supplier(o["supplier_id"]) if o.get("supplier_id") else None
        en = lang == "en"
        title = "PURCHASE ORDER" if en else "MEGRENDELÉS"
        rows = [["Code" if en else "Cikkszám", "Description" if en else "Megnevezés", "Qty" if en else "Mennyiség",
                 "Unit" if en else "Egység", "Unit price" if en else "Egységár", "Amount" if en else "Összeg"]]
        for it in o["items"]:
            amt = dec(it["qty"]) * dec(it["price"]) if it.get("price") else None
            rows.append([it.get("code", ""), it["name"], fmt(dec(it["qty"]), 2), it.get("unit", ""),
                         (fmt(dec(it["price"]), 2) + " " + o["currency"]) if it.get("price") else "", (fmt(amt, 2) + " " + o["currency"]) if amt is not None else ""])
        comp = self.sget("company.name") or ""
        blocks = [("h1", f"{title} {o['number']}"),
                  ("p", ("Date: " if en else "Kelt: ") + self._human_date(self.today().isoformat(), lang)),
                  ("b", ("Supplier: " if en else "Szállító: ") + o["supplier"] + (f" · {s['email']}" if s and s.get("email") else "")),
                  ("b", ("Buyer: " if en else "Megrendelő: ") + (comp or self.me().replace("\n", ", "))),
                  ("table", rows),
                  ("b", ("Total (net): " if en else "Összesen (nettó): ") + fmt(dec(o["total"]), 2) + " " + o["currency"])]
        if o.get("due"):
            blocks.append(("p", ("Required delivery date: " if en else "Kért szállítási határidő: ") + self._human_date(o["due"], lang)))
        inc = (s or {}).get("incoterm") or self.sget("company.incoterm")
        if inc:
            blocks.append(("p", ("Delivery terms: " if en else "Szállítási feltétel: ") + f"{inc} (Incoterms® 2020)"))
        pay = self.sget("company.payment_days")
        if pay:
            blocks.append(("p", ("Payment terms: " if en else "Fizetési feltétel: ") + f"{pay} " + ("days net" if en else "nap, átutalással")))
        blocks.append(("p", "Please confirm this order within 2 working days, stating the delivery date." if en else
                       "Kérjük, a megrendelést a szállítási határidő megadásával 2 munkanapon belül visszaigazolni szíveskedjenek."))
        dst = self.out.reserve(f"{o['number']} {('PO' if en else 'Megrendelés')} – {o['supplier'].rstrip('.')}.docx")
        office.write_docx(dst, blocks)
        res = {"docx": dst, "pdf": ""}
        if pdf:
            try:
                import tempfile
                tmp = os.path.join(tempfile.mkdtemp(prefix="alfred-po-"), "po.html")
                with open(tmp, "w", encoding="utf-8") as fh:
                    fh.write(office.to_html(f"{title} {o['number']}", blocks))
                pdst = self.out.reserve(os.path.splitext(os.path.basename(dst))[0] + ".pdf")
                try:
                    office.html_to_pdf(tmp, pdst)
                    res["pdf"] = pdst
                except Exception:
                    try:
                        os.remove(pdst)
                    except OSError:
                        pass
            except Exception:
                pass
        with self.db.lock:
            self.db.execute("UPDATE orders SET file=? WHERE id=?", (res["pdf"] or res["docx"], o["id"]))
            self.db.commit()
        return res

    # ---- visszaigazolás-egyeztetés
    def check_confirmation(self, ref, text="", path="") -> dict:
        o = self.find_order(ref)
        if path:
            from .docconv import convert
            d = convert(path)
            rows = [r for t in d["tables"] for r in t["rows"]]
            text = d["text"]
        else:
            rows = []
        text = str(text or "")
        lines = [" ".join(str(c) for c in r) for r in rows] + text.splitlines()
        issues = []
        for it in o["items"]:
            key = _fold(it.get("code") or it["name"])
            key2 = _fold(it["name"])
            hit = next((l for l in lines if key and key in _fold(l)), None) or next((l for l in lines if key2 and key2[:12] in _fold(l)), None)
            label = it.get("code") or it["name"]
            if not hit:
                issues.append({"item": label, "kind": "hiányzik", "ordered": f"{it['qty']} {it.get('unit','')}", "confirmed": "–"})
                continue
            nums = [dec(n) for n in re.findall(r"(?<![\w.])(\d[\d ]*(?:[.,]\d+)?)(?![\w])", _fold(hit).replace(key, " "))
                    if re.search(r"\d", n)]
            q = dec(it["qty"])
            if nums and q not in nums:
                issues.append({"item": label, "kind": "mennyiség", "ordered": fmt(q, 2), "confirmed": ", ".join(fmt(n, 2) for n in nums[:3])})
            if it.get("price"):
                p = dec(it["price"])
                cand = [n for n in nums if n != q]
                if cand and p not in cand and not any(abs(n - p * q) < Decimal("0.01") for n in cand):
                    issues.append({"item": label, "kind": "ár", "ordered": fmt(p, 2) + " " + o["currency"],
                                   "confirmed": ", ".join(fmt(n, 2) for n in cand[:2])})
        conf_date = ""
        md = re.search(r"(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})", text)
        if md:
            conf_date = f"{md.group(1)}-{int(md.group(2)):02d}-{int(md.group(3)):02d}"
            if o["due"] and conf_date > o["due"]:
                issues.append({"item": "szállítási dátum", "kind": "dátum", "ordered": o["due"], "confirmed": conf_date})
        self.db.execute("INSERT INTO po_confirms(order_no, ts, conf_date, issues) VALUES(?,?,?,?)",     # 6.0: háromutas egyeztetéshez
                        (o["number"], self._now(), conf_date, json.dumps(issues, ensure_ascii=False)))
        self.db.commit()
        return {"order": o, "issues": issues, "date": conf_date}

    def last_confirmation(self, number: str):
        r = self.db.execute("SELECT * FROM po_confirms WHERE order_no=? ORDER BY id DESC LIMIT 1", (number,)).fetchone()
        return dict(r, issues=json.loads(r["issues"] or "[]")) if r else None

    # ---- összesítő
    def status_summary(self, days=7) -> dict:
        t = self.today()
        start = (t - timedelta(days=days)).isoformat()
        allo = [self._o(r) for r in self.db.execute("SELECT * FROM orders").fetchall()]
        arrived = [o for o in allo if o["status"] == "beérkezett" and o["received"] and o["received"] >= start]
        late = sorted((o for o in allo if o["late"]), key=lambda o: -o["late_days"])
        wk_end = (t + timedelta(days=6 - t.weekday())).isoformat()
        coming = [o for o in allo if o["status"] in OPEN and o["due"] and t.isoformat() <= o["due"] <= wk_end]
        open_ = [o for o in allo if o["status"] in OPEN]
        created = [o for o in allo if o["created"][:10] >= start]
        spend = Decimal(0)
        for o in created:
            try:
                spend += self.fx.convert(o["total"], o["currency"], "HUF")["result"] if self.fx and o["currency"] != "HUF" else dec(o["total"])
            except CalcError:
                pass
        return {"arrived": arrived, "late": late, "coming": coming, "open": open_, "created": created, "spend": q2(spend)}


def add_tools(tb, pr: Procurement):
    from .tools import Tool, ToolError
    tb.procurement = pr

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except (ProcError, CalcError) as e:
                raise ToolError(str(e))
            except office.OfficeError as e:
                raise ToolError(str(e))
        return w

    def line(o):
        st = f"KÉSIK {o['late_days']} napja" if o["late"] else o["status"]
        return (f"{o['number']} · {o['supplier']} · {len(o['items'])} tétel · {fmt(dec(o['total']), 0)} {o['currency']}"
                f" · {('érkezés ' + o['due']) if o['due'] else 'nincs határidő'} · {st}")

    def s_add(name, email="", lang="", currency="", lead_days=0, phone="", tax_id="", note=""):
        s = pr.add_supplier(name, email, lang, currency, lead_days, phone, tax_id, note)
        return {"text": f"Felvettem a beszállítót: #{s['id']} {s['name']} ({s['lang']}, {s['currency']}"
                        + (f", {s['lead_days']} munkanap" if s["lead_days"] else "") + ")"}

    def s_list(query=""):
        rows = pr.suppliers(query)
        if not rows:
            return {"text": "Még nincs beszállító felvéve." if not query else "Nincs ilyen beszállító."}
        return {"text": f"{len(rows)} beszállító:\n" + "\n".join(
            f"#{s['id']} {s['name']}" + (f" · {s['email']}" if s["email"] else "") + f" · {s['lang']} · {s['currency']}" for s in rows[:40])}

    def o_add(supplier, items, due="", currency="", number=""):
        o = pr.add_order(supplier, items, due, currency, number)
        return {"text": "Rögzítettem: " + line(o)}

    def o_list(filter="", supplier=""):
        rows = pr.orders(filter, supplier)
        if not rows:
            return {"text": {"kesik": "Nincs késésben lévő rendelés. 👍", "keso": "Nincs késésben lévő rendelés. 👍"}.get(_fold(filter), "Nincs ilyen rendelés.")}
        return {"text": f"{len(rows)} rendelés:\n" + "\n".join(line(o) for o in rows[:40])}

    def o_update(order, status="", due="", note=""):
        o = pr.update_order(order, status, due, note)
        return {"text": "Frissítve: " + line(o)}

    def o_import(path):
        r = pr.import_orders(path)
        t = f"Betöltve: {r['added']} új, {r['updated']} frissített rendelés."
        if r["rejected"]:
            t += f" Kimaradt {len(r['rejected'])} sor:\n" + "\n".join(r["rejected"][:10])
        return {"text": t}

    def o_remind(order, days_before=2):
        o = pr.find_order(order)
        if not o["due"]:
            raise ProcError("ennek a rendelésnek nincs várt érkezése")
        when = datetime.combine(date.fromisoformat(o["due"]) - timedelta(days=int(days_before)), datetime.min.time()).replace(hour=9)
        if when < pr.clock():
            raise ProcError("ez az időpont már elmúlt")
        tool = tb.get("reminder.add")
        tool.fn(title=f"{o['number']} ({o['supplier']}) érkezése {days_before} nap múlva", when=when.isoformat())
        return {"text": f"Emlékeztetőt tettem {when.strftime('%Y-%m-%d %H:%M')}-ra: {o['number']} várt érkezése {o['due']}."}

    def _log_en(subject, body):
        en = getattr(tb, "english", None)
        if en is not None:
            try:
                en.log_letter("en", subject, body)
            except Exception:
                pass

    def r_draft(item, suppliers, qty="", due="", lang=""):
        r = pr.rfq(item, qty, due, suppliers, lang)
        for l in r["letters"]:
            if l["lang"] == "en":
                _log_en(l["subject"], l["body"])
        parts = [f"Ajánlatkérés {r['number']} – {len(r['letters'])} levél (küldés: „küldd el” → a Pepper jóváhagyással küldi):"]
        for l in r["letters"]:
            parts.append(f"\n— {l['supplier']}" + (f" <{l['email']}>" if l["email"] else " (nincs e-mail-cím)") +
                         f" [{l['lang']}]\nTárgy: {l['subject']}\n{l['body']}")
        return {"text": "\n".join(parts), "letters": r["letters"],
                "send": [{"to": l["email"], "subject": l["subject"], "body": l["body"]} for l in r["letters"] if l["email"]]}

    def of_add(supplier, text="", path="", rfq=""):
        o = pr.add_offer(supplier, text, path, rfq)
        bits = [f"{o['unit_price']} {o['currency']}/egység" if o["unit_price"] else f"{o['total']} {o['currency']} összesen"]
        if o["lead_days"]:
            bits.append(f"{o['lead_days']} {'munkanap' if o['lead_work'] else 'nap'} szállítás")
        if o["payment_days"] is not None:
            bits.append(f"{o['payment_days']} nap fizetés")
        if o["incoterm"]:
            bits.append(o["incoterm"])
        return {"text": f"Ajánlat rögzítve ({o['supplier']}): " + ", ".join(bits) + ". Összevetés: „hasonlítsd össze az ajánlatokat”."}

    def of_compare(rfq=""):
        c = pr.compare_offers(rfq)
        hdr = f"Ajánlatok – {c['rfq']['item']} ({c['rfq']['number']})" if c["rfq"] else "Ajánlatok"
        lines = [hdr + (f", kért határidő: {c['rfq']['due']}" if c["rfq"] and c["rfq"]["due"] else "")]
        for i, x in enumerate(c["rows"], 1):
            lines.append(f"{i}. {x['supplier']}: " + (f"{fmt(x['total'], 2)} {x['currency']}" if x["total"] is not None else "ár ?") +
                         (f" ≈ {fmt(x['huf'], 0)} Ft" if x["huf"] is not None and x["currency"] != "HUF" else "") +
                         (f" · {x['lead']} {'mn' if x['lead_work'] else 'nap'} → {x['arrive']}" if x["lead"] else "") +
                         ("" if x["on_time"] else " · KÉSŐN érkezne") +
                         (f" · fizetés {x['payment']} nap" if x["payment"] is not None else "") + (f" · {x['incoterm']}" if x["incoterm"] else ""))
        lines.append(f"Javaslat: {c['best']['supplier']}" + (f" – {', '.join(c['why'])}" if c["why"] else "") + ".")
        if any(x["currency"] != "HUF" for x in c["rows"]):
            lines.append(f"(Átváltás MNB-árfolyamon, {next((x['rate_day'] for x in c['rows'] if x['rate_day']), 'ismeretlen napon')}.)")
        f = pr.compare_file(c)
        if f:
            lines.append(f"Táblázat: {f}")
        return {"text": "\n".join(lines)}

    def _offer_items(supplier, items):
        if not re.search(r"aj[aá]nlat", str(items or ""), re.I):
            return items, ""
        s = pr._supplier_or_new(supplier)
        row = pr.db.execute("SELECT o.*, r.item AS ritem, r.qty AS rqty FROM offers o LEFT JOIN rfqs r ON r.id=o.rfq_id "
                            "WHERE o.supplier=? COLLATE NOCASE ORDER BY o.id DESC LIMIT 1", (s["name"],)).fetchone()
        if not row:
            raise ProcError(f"nincs rögzített ajánlat ettől: {s['name']} – add meg a tételeket")
        qty = re.sub(r"[^\d,.]", "", row["rqty"] or "") or "1"
        unit = (re.search(r"[a-zA-Záéíóöőúüű]+", row["rqty"] or "") or [None])[0] if row["rqty"] else "db"
        price = row["unit_price"] or (str(dec(row["total"]) / dec(qty)) if row["total"] else "")
        return [{"code": "", "name": row["ritem"] or "tétel az ajánlat szerint", "qty": str(dec(qty)), "unit": unit or "db",
                 "price": price, "currency": row["currency"]}], row["currency"]

    def po_create(supplier, items, due="", lang="", currency=""):
        items, ocur = _offer_items(supplier, items)
        o = pr.add_order(supplier, items, due, currency or ocur)
        s = pr.supplier(o["supplier_id"]) if o["supplier_id"] else None
        doc = pr.po_document(o, (lang or (s or {}).get("lang") or "hu")[:2])
        lg = (lang or (s or {}).get("lang") or "hu")[:2]
        send = []
        if s and s.get("email"):
            subj = f"Purchase order {o['number']}" if lg == "en" else f"Megrendelés – {o['number']}"
            body = (f"Dear {o['supplier']},\n\nPlease find attached our purchase order {o['number']}. Kindly confirm it within 2 working days, "
                    f"stating the delivery date.\n\nKind regards,\n{pr.me()}") if lg == "en" else (
                    f"Tisztelt {o['supplier']}!\n\nMellékelten küldjük a {o['number']} számú megrendelésünket. Kérjük, 2 munkanapon belül "
                    f"igazolják vissza a szállítási határidő megadásával.\n\nÜdvözlettel:\n{pr.me()}")
            send.append({"to": s["email"], "subject": subj, "body": body, "attach": doc["pdf"] or doc["docx"]})
        return {"text": f"Megrendelés kész: {line(o)}\nFájl: {doc['pdf'] or doc['docx']}" + ("" if doc["pdf"] else " (PDF-motor nincs: DOCX)"),
                "send": send}

    def po_preview(supplier, items, due="", lang="", currency=""):
        its, ocur = _offer_items(supplier, items)
        its = parse_items(its, curr(currency) if currency else "HUF") if isinstance(its, str) else its
        return (f"Megrendelés: {supplier}\n" + "\n".join(f"• {i['name']} – {i['qty']} {i['unit']}" + (f" × {i['price']} {i['currency']}" if i["price"] else "")
                                                      for i in its) + f"\nÖsszesen: {fmt(items_total(its), 2)} · határidő: {due or '—'}")

    def po_check(order, path="", text=""):
        r = pr.check_confirmation(order, text, path)
        o = r["order"]
        if not r["issues"]:
            pr.update_order(o["number"], status="visszaigazolva", note="visszaigazolás egyezik")
            return {"text": f"✓ A {o['number']} visszaigazolása egyezik a megrendeléssel" + (f" (dátum: {r['date']})" if r["date"] else "") +
                            ". Állapot: visszaigazolva."}
        s = pr.supplier(o["supplier_id"]) if o["supplier_id"] else None
        lg = (s or {}).get("lang") or "hu"
        lines_ = "\n".join(f"  – {i['item']}: {i['kind']} (megrendelve: {i['ordered']}, visszaigazolva: {i['confirmed']})" if lg == "hu" else
                           f"  – {i['item']}: {i['kind']} (ordered: {i['ordered']}, confirmed: {i['confirmed']})" for i in r["issues"])
        subj, body = pr.letter("mismatch", lg, name=o["supplier"], number=o["number"], lines=lines_)
        send = [{"to": s["email"], "subject": subj, "body": body}] if s and s.get("email") else []
        return {"send": send, "text": f"✗ {len(r['issues'])} eltérés a {o['number']} visszaigazolásában:\n{lines_}\n\nVálaszlevél-piszkozat:\nTárgy: {subj}\n{body}"}

    def l_supplier(kind, order="", supplier="", days=0, reason="", item="", qty="", lang=""):
        k = _fold(kind)
        if k.startswith(("kes", "delay", "csusz", "surget")):
            o = pr.find_order(order)
            s = pr.supplier(o["supplier_id"]) if o["supplier_id"] else None
            lg = (lang or (s or {}).get("lang") or "hu")[:2]
            days = int(days or o["late_days"] or 0)
            new_due = (date.fromisoformat(o["due"]) + timedelta(days=days)).isoformat() if o["due"] else "?"
            kw = dict(name=o["supplier"], number=o["number"], days=days, due=pr._human_date(o["due"], lg) if o["due"] else "?",
                      reason_hu=f" ({reason})" if reason else "", reason_en=f" ({reason})" if reason else "",
                      items=", ".join(i["name"] for i in o["items"][:3]), new_due=new_due,
                      fix_hu="részszállítás kérése, vagy ha a gyártást akadályozza, alternatív beszállító megkeresése a meglévő ajánlatok közül.",
                      fix_en="request a partial shipment, or if production is at risk, contact an alternative supplier from existing offers.")
            s1, b1 = pr.letter("delay_supplier", lg, **kw)
            s2, b2 = pr.letter("delay_internal", "hu", **kw)
            if lg == "en":
                _log_en(s1, b1)
            send = [{"to": s["email"], "subject": s1, "body": b1}] if s and s.get("email") else []
            return {"send": send, "text": f"1) A beszállítónak [{lg}]\nTárgy: {s1}\n{b1}\n\n2) Belső értesítés\nTárgy: {s2}\n{b2}"}
        if k.startswith(("kedv", "disc", "arcs", "árcs")):
            s = pr._supplier_or_new(supplier)
            lg = (lang or s.get("lang") or "hu")[:2]
            subj, body = pr.letter("discount", lg, name=s["name"], item=item or "a tétel", qty=qty or "a szokásos")
            return {"text": f"Tárgy: {subj}\n{body}", "send": [{"to": s["email"], "subject": subj, "body": body}] if s.get("email") else []}
        raise ProcError("levéltípus: késés vagy kedvezmény")

    def st_report(days=7, path=""):
        if path:
            pr.import_orders(path)
        r = pr.status_summary(int(days or 7))
        t = pr.today()
        out = [f"Beszerzési állapot – {t.isoformat()} (utolsó {days} nap)",
               f"• Nyitott rendelés: {len(r['open'])} · késik: {len(r['late'])} · ezen a héten érkezik: {len(r['coming'])}",
               f"• Megérkezett: {len(r['arrived'])} · új rendelés: {len(r['created'])} (≈ {fmt(r['spend'], 0)} Ft)"]
        if r["late"]:
            out.append("Késik:\n" + "\n".join(f"  – {o['number']} {o['supplier']}: {o['late_days']} napja (határidő {o['due']})" for o in r["late"][:10]))
        if r["coming"]:
            out.append("A héten érkezik:\n" + "\n".join(f"  – {o['due']} {o['number']} {o['supplier']}" for o in r["coming"][:10]))
        todo = []
        if r["late"]:
            todo.append(f"sürgetni: {', '.join(o['supplier'] for o in r['late'][:3])}")
        unconf = [o for o in r["open"] if o["status"] == "nyitott" and o["created"][:10] <= (t - timedelta(days=3)).isoformat()]
        if unconf:
            todo.append(f"visszaigazolást kérni: {', '.join(o['number'] for o in unconf[:3])}")
        if todo:
            out.append("Teendő: " + "; ".join(todo) + ".")
        return {"text": "\n".join(out)}

    def ship_doc(order, kind="szállítólevél", lang="hu"):
        o = pr.find_order(order)
        k = _fold(kind)
        kname = "CMR-adatlap" if "cmr" in k else ("Rakodási lista" if "rakod" in k or "packing" in k else "Szállítólevél")
        en = lang == "en"
        title = {"CMR-adatlap": "CMR data sheet" if en else "CMR-adatlap", "Rakodási lista": "Packing list" if en else "Rakodási lista",
                 "Szállítólevél": "Delivery note" if en else "Szállítólevél"}[kname]
        comp = pr.sget("company.name") or pr.me().replace("\n", ", ")
        rows = [["#", "Description" if en else "Megnevezés", "Qty" if en else "Mennyiség", "Unit" if en else "Egység",
                 "Packages" if en else "Csomagszám", "Gross kg" if en else "Bruttó kg"]]
        for i, it in enumerate(o["items"], 1):
            rows.append([str(i), (it.get("code", "") + " " + it["name"]).strip(), fmt(dec(it["qty"]), 2), it.get("unit", ""), "____", "____"])
        blocks = [("h1", f"{title} – {o['number']}"),
                  ("b", ("Sender: " if en else "Feladó: ") + o["supplier"]),
                  ("b", ("Consignee: " if en else "Címzett: ") + comp),
                  ("p", ("Order: " if en else "Rendelés: ") + o["number"] + (f" · {'Expected' if en else 'Várt érkezés'}: {o['due']}" if o["due"] else "")),
                  ("table", rows)]
        if kname == "CMR-adatlap":
            blocks.append(("p", "Fill in for the CMR consignment note: place/date of loading, place of delivery, carrier, vehicle registration, "
                                "documents attached, special instructions." if en else
                           "A CMR fuvarlevélhez kitöltendő: rakodás helye/ideje, kiszállítás helye, fuvarozó, rendszám, mellékelt okmányok, "
                           "különleges utasítások. (Ez adatlap, nem a hivatalos CMR-nyomtatvány.)"))
        blocks.append(("p", ("Signature (sender / receiver): ______________   ______________" if en else
                             "Aláírás (átadó / átvevő): ______________   ______________")))
        dst = pr.out.reserve(f"{o['number']} {kname}.docx")
        office.write_docx(dst, blocks)
        return {"text": f"{kname} elkészült: {dst} (a „____” mezőket kézzel töltsd ki)", "file": dst}

    S = dict(sensitive=True)
    tb.add(Tool("supplier.add", "új beszállító (name, email?, lang?: hu/en, currency?, lead_days?: munkanap, phone?, tax_id?, note?)", "write",
                {"name": (str, True), "email": (str, False), "lang": (str, False), "currency": (str, False), "lead_days": (int, False),
                 "phone": (str, False), "tax_id": (str, False), "note": (str, False)}, guard(s_add), **S))
    tb.add(Tool("supplier.list", "beszállítók listája (query?)", "read", {"query": (str, False)}, guard(s_list), **S))
    tb.add(Tool("order.add", "beszerzési rendelés rögzítése (supplier, items: „tétel 500 db 12 Ft; …”, due?, currency?, number?)", "write",
                {"supplier": (str, True), "items": (str, True), "due": (str, False), "currency": (str, False), "number": (str, False)},
                guard(o_add), **S))
    tb.add(Tool("order.list", "rendelések (filter?: nyitott | késik | héten | beérkezett | mind | beszállítónév)", "read",
                {"filter": (str, False), "supplier": (str, False)}, guard(o_list), **S))
    tb.add(Tool("order.update", "rendelés módosítása (order, status?: visszaigazolva/beérkezett/lezárva/törölve, due?, note?)", "write",
                {"order": (str, True), "status": (str, False), "due": (str, False), "note": (str, False)}, guard(o_update), **S))
    tb.add(Tool("order.import", "rendelések betöltése saját Excel/CSV táblázatból (path) – fejléc alapján", "write",
                {"path": (str, True)}, guard(o_import), **S))
    tb.add(Tool("order.remind", "emlékeztető a rendelés várt érkezése előtt (order, days_before?=2)", "write",
                {"order": (str, True), "days_before": (int, False)}, guard(o_remind), **S))
    tb.add(Tool("rfq.draft", "ajánlatkérő levelek több beszállítónak (item, suppliers, qty?, due?, lang?: hu/en) – küldés külön, jóváhagyással", "write",
                {"item": (str, True), "suppliers": (str, True), "qty": (str, False), "due": (str, False), "lang": (str, False)}, guard(r_draft), **S))
    tb.add(Tool("offer.add", "beérkezett ajánlat rögzítése szövegből vagy fájlból (supplier, text? | path?, rfq?)", "write",
                {"supplier": (str, True), "text": (str, False), "path": (str, False), "rfq": (str, False)}, guard(of_add), **S))
    tb.add(Tool("offer.compare", "ajánlatok összevetése: ár (MNB-n Ft-ra), határidő, fizetés, javaslat + Excel (rfq?)", "write",
                {"rfq": (str, False)}, guard(of_compare), **S))
    tb.add(Tool("po.create", "megrendelés készítése DOCX/PDF-ben és rögzítése (supplier, items, due?, lang?, currency?)", "write",
                {"supplier": (str, True), "items": (str, True), "due": (str, False), "lang": (str, False), "currency": (str, False)},
                guard(po_create), confirm=True, preview=lambda **kw: po_preview(**kw), **S))
    tb.add(Tool("po.confirm_check", "rendelés-visszaigazolás egyeztetése a megrendeléssel (order, path? | text?) – eltérések + válaszlevél", "write",
                {"order": (str, True), "path": (str, False), "text": (str, False)}, guard(po_check), untrusted_output=True, **S))
    tb.add(Tool("letter.supplier", "beszállítói levél (kind: késés | kedvezmény; order?, supplier?, days?, reason?, item?, qty?, lang?)", "read",
                {"kind": (str, True), "order": (str, False), "supplier": (str, False), "days": (int, False), "reason": (str, False),
                 "item": (str, False), "qty": (str, False), "lang": (str, False)}, guard(l_supplier), **S))
    tb.add(Tool("status.report", "beszerzési státuszösszesítő: érkezett, késik, héten jön, teendők (days?=7, path?: Excel betöltése előbb)", "read",
                {"days": (int, False), "path": (str, False)}, guard(st_report), **S))
    tb.add(Tool("shipdoc.fill", "szállítólevél / rakodási lista / CMR-adatlap a rendelésből (order, kind?, lang?)", "write",
                {"order": (str, True), "kind": (str, False), "lang": (str, False)}, guard(ship_doc), **S))
