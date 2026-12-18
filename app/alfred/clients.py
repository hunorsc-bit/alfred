"""Ügyfelek – Zeus (W3B.4, A17): nyilvántartás, árlista-import, ajánlat sablonból, összegek és ÁFA KÓDDAL.

- Minden adat helyben (SQLite); személyes/üzleti adat: `sensitive` eszközök (külső AI-nak nem küldhető).
- Összegek: Decimal, soronként egész forintra kerekítve (fél felfelé), az ÁFA tételenként a saját kulcsával.
  A modell számot nem számol és nem ír át: az ajánlat számait a kód állítja elő, a modell legfeljebb szöveget fogalmaz.
- Ajánlat: DOCX a Kimenet mappába, verziózott névvel (soha nem ír felül); a rekord a `quotes` táblában.
- Árlista-import: XLSX vagy CSV; fejléc alapján felismeri az oszlopokat; hibás sor kimarad, és a jelentés megmondja, miért.
"""
import csv
import io
import json
import os
import re
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

SCHEMA = """
CREATE TABLE IF NOT EXISTS clients(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, company TEXT DEFAULT '', email TEXT DEFAULT '', phone TEXT DEFAULT '',
  tax_id TEXT DEFAULT '', note TEXT DEFAULT '', created TEXT NOT NULL, updated TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS clients_name ON clients(name);
CREATE TABLE IF NOT EXISTS prices(
  id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE, name TEXT NOT NULL, unit TEXT DEFAULT 'db',
  net TEXT NOT NULL, vat INTEGER NOT NULL DEFAULT 27, updated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS quotes(
  id INTEGER PRIMARY KEY, number TEXT NOT NULL UNIQUE, client_id INTEGER, created TEXT NOT NULL, valid_until TEXT,
  items TEXT NOT NULL, net TEXT NOT NULL, vat TEXT NOT NULL, gross TEXT NOT NULL, file TEXT, status TEXT DEFAULT 'tervezet');
"""
VAT_RATES = (0, 5, 18, 27)
HEAD = {
    "code": ("kód", "kod", "cikkszám", "cikkszam", "code", "sku", "azonosító"),
    "name": ("megnevezés", "megnevezes", "név", "nev", "termék", "termek", "szolgáltatás", "name", "item"),
    "unit": ("egység", "egyseg", "me", "mértékegység", "mertekegyseg", "unit"),
    "net": ("nettó ár", "netto ar", "nettó", "netto", "egységár", "egysegar", "ár", "ar", "price", "net"),
    "vat": ("áfa", "afa", "áfa%", "afa%", "áfakulcs", "vat"),
}


class ClientError(Exception):
    pass


def money(x) -> Decimal:
    try:
        d = Decimal(str(x).replace(" ", "").replace("\u00a0", "").replace(",", "."))
    except (InvalidOperation, ValueError):
        raise ClientError(f"nem szám: {x!r}")
    if d < 0:
        raise ClientError("negatív összeg nem lehet")
    return d


def ft(d: Decimal) -> str:
    """1234567 -> '1 234 567 Ft' (egész forint)."""
    n = int(d.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return f"{n:,}".replace(",", " ") + " Ft"


def line_amounts(qty: Decimal, unit_net: Decimal, vat_pct: int) -> tuple:
    net = (qty * unit_net).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    vat = (net * Decimal(vat_pct) / Decimal(100)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return net, vat, net + vat


class Clients:
    def __init__(self, store, output=None, clock=datetime.now):
        self.store, self.out, self.clock = store, output, clock
        store.db.executescript(SCHEMA)
        store.db.commit()

    def _now(self):
        return self.clock().strftime("%Y-%m-%dT%H:%M:%S")

    # ---- ügyfelek
    def add(self, name, company="", email="", phone="", tax_id="", note="") -> dict:
        name = " ".join(str(name or "").split())
        if not name:
            raise ClientError("az ügyfél neve kell")
        email = (email or "").strip()
        if email and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            raise ClientError("hibás e-mail-cím")
        if tax_id and not re.match(r"^\d{8}-\d-\d{2}$", tax_id.strip()):
            raise ClientError("az adószám formátuma: 12345678-1-12")
        dup = self.store.db.execute("SELECT id FROM clients WHERE lower(name)=lower(?)", (name,)).fetchone()
        if dup:
            raise ClientError(f"már van ilyen nevű ügyfél (#{dup['id']})")
        now = self._now()
        cur = self.store.db.execute("INSERT INTO clients(name,company,email,phone,tax_id,note,created,updated) VALUES(?,?,?,?,?,?,?,?)",
                                    (name, company or "", email, phone or "", (tax_id or "").strip(), note or "", now, now))
        self.store.db.commit()
        return self.get(cur.lastrowid)

    def get(self, cid: int) -> dict:
        r = self.store.db.execute("SELECT * FROM clients WHERE id=?", (int(cid),)).fetchone()
        if not r:
            raise ClientError(f"nincs #{cid} ügyfél")
        return dict(r)

    def find(self, ref) -> dict:
        ref = str(ref or "").strip().lstrip("#")
        if ref.isdigit():
            return self.get(int(ref))
        rows = [dict(r) for r in self.store.db.execute(
            "SELECT * FROM clients WHERE lower(name) LIKE lower(?) OR lower(company) LIKE lower(?) OR lower(email)=lower(?)",
            (f"%{ref}%", f"%{ref}%", ref))]
        exact = [r for r in rows if r["name"].lower() == ref.lower()]
        if len(exact) == 1:
            return exact[0]
        if len(rows) == 1:
            return rows[0]
        if not rows:
            raise ClientError(f"nincs ilyen ügyfél: {ref}")
        raise ClientError("több ügyfél is egyezik: " + ", ".join(f"#{r['id']} {r['name']}" for r in rows[:6]))

    def by_email(self, email: str):
        m = re.search(r"[^<\s]+@[^>\s]+", email or "")
        if not m:
            return None
        r = self.store.db.execute("SELECT * FROM clients WHERE lower(email)=lower(?)", (m.group(0),)).fetchone()
        return dict(r) if r else None

    def list(self, query="") -> list:
        if query:
            return [dict(r) for r in self.store.db.execute(
                "SELECT * FROM clients WHERE lower(name) LIKE lower(?) OR lower(company) LIKE lower(?) ORDER BY name",
                (f"%{query}%", f"%{query}%"))]
        return [dict(r) for r in self.store.db.execute("SELECT * FROM clients ORDER BY name")]

    def add_note(self, ref, text) -> dict:
        c = self.find(ref)
        text = " ".join(str(text or "").split())
        if not text:
            raise ClientError("üres megjegyzés")
        note = (c["note"] + "\n" if c["note"] else "") + f"{self.clock():%Y-%m-%d}: {text}"
        self.store.db.execute("UPDATE clients SET note=?, updated=? WHERE id=?", (note[-4000:], self._now(), c["id"]))
        self.store.db.commit()
        return self.get(c["id"])

    # ---- árlista
    @staticmethod
    def _map_header(head: list) -> dict:
        idx = {}
        for i, h in enumerate(head):
            k = str(h or "").strip().lower()
            for field_, names in HEAD.items():
                if field_ not in idx and (k in names or any(k.startswith(n) for n in names if len(n) > 3)):
                    idx[field_] = i
                    break
        return idx

    def import_prices(self, path: str) -> dict:
        from . import office
        path = os.path.expanduser((path or "").strip().strip("„”\"'"))
        if not os.path.isabs(path) or not os.path.isfile(path):
            raise ClientError("teljes útvonal kell egy létező fájlhoz (xlsx vagy csv)")
        ext = os.path.splitext(path)[1].lower()
        if ext == ".xlsx":
            sheets = office.read_xlsx(path)["sheets"]
            rows = sheets[0]["rows"] if sheets else []
        elif ext == ".csv":
            raw = open(path, "rb").read(5 * 1024 * 1024)
            text = raw.decode("utf-8-sig", errors="replace")
            dialect = csv.Sniffer().sniff(text[:2000], delimiters=";,\t") if text.strip() else csv.excel
            rows = list(csv.reader(io.StringIO(text), dialect))
        else:
            raise ClientError("csak .xlsx vagy .csv árlista olvasható")
        rows = [r for r in rows if r and any(c not in (None, "") for c in r)]
        if not rows:
            raise ClientError("üres árlista")
        idx = self._map_header(rows[0])
        miss = [f for f in ("name", "net") if f not in idx]
        if miss:
            raise ClientError("nem találom ezeket az oszlopokat: " + ", ".join({"name": "megnevezés", "net": "nettó ár"}[m] for m in miss))
        ok, bad, now = 0, [], self._now()
        for n, r in enumerate(rows[1:], start=2):
            def cell(f, default=None):
                i = idx.get(f)
                return r[i] if i is not None and i < len(r) and r[i] not in (None, "") else default
            try:
                name = str(cell("name", "")).strip()
                if not name:
                    raise ClientError("nincs megnevezés")
                net = money(cell("net"))
                vat = cell("vat", 27)
                vat = int(Decimal(str(vat).replace("%", "").replace(",", ".").strip())) if vat not in (None, "") else 27
                if vat not in VAT_RATES:
                    raise ClientError(f"ismeretlen ÁFA-kulcs: {vat}")
                code = str(cell("code", "") or "").strip() or re.sub(r"\W+", "-", name.lower())[:30]
                unit = str(cell("unit", "db") or "db").strip()[:12]
                self.store.db.execute(
                    "INSERT INTO prices(code,name,unit,net,vat,updated) VALUES(?,?,?,?,?,?) "
                    "ON CONFLICT(code) DO UPDATE SET name=excluded.name, unit=excluded.unit, net=excluded.net, "
                    "vat=excluded.vat, updated=excluded.updated", (code, name[:200], unit, str(net), vat, now))
                ok += 1
            except ClientError as e:
                bad.append(f"{n}. sor: {e}")
        self.store.db.commit()
        return {"imported": ok, "rejected": bad}

    def prices(self, query="") -> list:
        q = "SELECT * FROM prices" + (" WHERE lower(name) LIKE lower(?) OR lower(code) LIKE lower(?)" if query else "") + " ORDER BY name"
        return [dict(r) for r in self.store.db.execute(q, (f"%{query}%", f"%{query}%") if query else ())]

    def price(self, ref: str) -> dict:
        ref = str(ref).strip()
        r = self.store.db.execute("SELECT * FROM prices WHERE lower(code)=lower(?)", (ref,)).fetchone()
        if r:
            return dict(r)
        rows = self.prices(ref)
        if len(rows) == 1:
            return rows[0]
        if not rows:
            raise ClientError(f"nincs ilyen tétel az árlistában: {ref}")
        raise ClientError(f"több tétel egyezik ({ref}): " + ", ".join(x["code"] for x in rows[:6]))

    # ---- ajánlat
    @staticmethod
    def parse_items(items) -> list:
        """'TERV-01 x2, telepítés 3' vagy [{"code":..,"qty":..}] -> [(ref, qty)]"""
        if isinstance(items, list):
            return [(str(i.get("code") or i.get("name")), money(i.get("qty", 1)), money(i["net"]) if i.get("net") is not None else None)
                    for i in items]
        out = []
        for part in re.split(r"[;|\n]+|,(?!\d)", str(items or "")):
            part = part.strip()
            if not part:
                continue
            # 3.0: árlistán kívüli tétel kifejezett nettó egységárral: „2 db telepítés 10 000 Ft”
            m = re.match(r"^(?:(\d+(?:[.,]\d+)?)\s*(?:db|óra|ora|alkalom|m2|m|kg)?\.?\s+)?(.+?)\s+(\d{1,3}(?:[ .\u00a0]?\d{3})*(?:,\d{1,2})?)\s*(?:ft|huf|forint)\b\.?$",
                         part, re.I)
            if m and m.group(2).strip():
                out.append((m.group(2).strip(), money(m.group(1) or 1), money(re.sub(r"[ .\u00a0]", "", m.group(3)))))
                continue
            m = re.match(r"^(.*?)\s*(?:[x×*]\s*|:\s*|\s)(\d+(?:[.,]\d+)?)\s*(?:db|óra|ora|alkalom|m2|m|kg)?\.?$", part, re.I)
            out.append((m.group(1).strip(), money(m.group(2)), None) if m and m.group(1).strip() else (part, Decimal(1), None))
        if not out:
            raise ClientError("nincs tétel az ajánlatban")
        return out

    def _next_number(self) -> str:
        y = self.clock().year
        n = self.store.db.execute("SELECT COUNT(*) FROM quotes WHERE number LIKE ?", (f"AJ-{y}-%",)).fetchone()[0] + 1
        return f"AJ-{y}-{n:03d}"

    def compute(self, items) -> dict:
        lines, tn, tv, tg = [], Decimal(0), Decimal(0), Decimal(0)
        for ref, qty, unit in self.parse_items(items):
            if qty <= 0:
                raise ClientError(f"a mennyiség pozitív kell legyen ({ref})")
            if unit is not None:                              # kifejezett egységár: nettó, 27% ÁFA (az ajánlatban látszik)
                if unit <= 0:
                    raise ClientError(f"az egységár pozitív kell legyen ({ref})")
                p = {"code": "", "name": ref[:120], "unit": "db", "net": str(unit), "vat": 27}
            else:
                p = self.price(ref)
            net, vat, gross = line_amounts(qty, Decimal(p["net"]), int(p["vat"]))
            lines.append({"code": p["code"], "name": p["name"], "unit": p["unit"], "qty": str(qty.normalize()),
                          "unit_net": p["net"], "vat_pct": int(p["vat"]), "net": str(net), "vat": str(vat), "gross": str(gross)})
            tn, tv, tg = tn + net, tv + vat, tg + gross
        assert tn + tv == tg                                  # kódos önellenőrzés: nettó + ÁFA = bruttó
        return {"lines": lines, "net": tn, "vat": tv, "gross": tg}

    def create_quote(self, client, items, valid_days=15, note="") -> dict:
        c = self.find(client)
        calc = self.compute(items)
        number = self._next_number()
        created = self.clock()
        valid = (created + timedelta(days=int(valid_days or 15))).strftime("%Y-%m-%d")
        path = None
        if self.out is not None:
            from . import office
            path = self.out.reserve(f"{number} {c['name']}.docx")
            table = [["Tétel", "Menny.", "Egységár (nettó)", "ÁFA", "Nettó", "Bruttó"]]
            for ln in calc["lines"]:
                table.append([ln["name"], f"{ln['qty']} {ln['unit']}", ft(Decimal(ln["unit_net"])), f"{ln['vat_pct']}%",
                              ft(Decimal(ln["net"])), ft(Decimal(ln["gross"]))])
            blocks = [("h1", f"Árajánlat – {number}"),
                      ("p", f"Ügyfél: {c['name']}" + (f" ({c['company']})" if c["company"] else "")),
                      ("p", f"Kelt: {created:%Y-%m-%d} · Érvényes: {valid}-ig"),
                      ("table", table),
                      ("b", f"Nettó összesen: {ft(calc['net'])} · ÁFA: {ft(calc['vat'])} · Bruttó összesen: {ft(calc['gross'])}")]
            if note:
                blocks.append(("p", str(note)[:2000]))
            blocks.append(("p", "Az összegeket az Alfréd kódból számolta (soronként forintra kerekítve). Tervezet – küldés előtt ellenőrizd."))
            office.write_docx(path, blocks)
        self.store.db.execute(
            "INSERT INTO quotes(number,client_id,created,valid_until,items,net,vat,gross,file) VALUES(?,?,?,?,?,?,?,?,?)",
            (number, c["id"], created.strftime("%Y-%m-%dT%H:%M:%S"), valid, json.dumps(calc["lines"], ensure_ascii=False),
             str(calc["net"]), str(calc["vat"]), str(calc["gross"]), path))
        self.store.db.commit()
        return {"number": number, "client": c["name"], "file": path, "net": calc["net"], "vat": calc["vat"],
                "gross": calc["gross"], "lines": calc["lines"], "valid_until": valid}

    def quotes(self, client=None) -> list:
        if client:
            c = self.find(client)
            rows = self.store.db.execute("SELECT * FROM quotes WHERE client_id=? ORDER BY id DESC", (c["id"],))
        else:
            rows = self.store.db.execute("SELECT * FROM quotes ORDER BY id DESC LIMIT 50")
        return [dict(r) for r in rows]


QUOTE_STATUS = ("tervezet", "elküldve", "elfogadva", "elutasítva", "lejárt")


def quote_set_status(clients, number, status) -> dict:
    from .text import fold
    st = next((x for x in QUOTE_STATUS if fold(x).startswith(fold(status or "").strip()[:4])), None) if status else None
    if not st:
        raise ClientError("állapot: " + ", ".join(QUOTE_STATUS))
    num = str(number or "").strip().lstrip("#")
    db = clients.store.db
    r = db.execute("SELECT * FROM quotes WHERE number=? OR (number LIKE ? AND ? != '')", (num, f"%-{int(num):03d}" if num.isdigit() else "", num if num.isdigit() else "")).fetchall()
    if len(r) != 1:
        raise ClientError(f"nincs egyértelmű ajánlat: {number} (pl. AJ-2026-003 vagy 3)")
    db.execute("UPDATE quotes SET status=? WHERE id=?", (st, r[0]["id"]))
    db.commit()
    return dict(r[0], status=st)


def quote_followups(clients, days=7, today=None) -> list:
    """9.2 (E4): elküldött, de válasz nélküli ajánlatok – a küldés óta eltelt napok szerint, vagy hamarosan lejárók."""
    today = today or clients.clock().date()
    out = []
    for q in clients.store.db.execute("SELECT * FROM quotes WHERE status='elküldve' ORDER BY created"):
        age = (today - datetime.fromisoformat(q["created"][:19]).date()).days
        left = (datetime.fromisoformat(q["valid_until"]).date() - today).days if q["valid_until"] else None
        if age >= days or (left is not None and left <= 3):
            c = clients.store.db.execute("SELECT name FROM clients WHERE id=?", (q["client_id"],)).fetchone()
            out.append({"number": q["number"], "client": c["name"] if c else "?", "age": age, "left": left, "gross": q["gross"]})
    return out


def add_tools(tb, clients: "Clients"):
    """A Zeus eszközei (≤ 15). Ügyféladat = személyes: sensitive (külső AI-nak nem küldhető)."""
    from .tools import Tool, ToolError

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except ClientError as e:
                raise ToolError(str(e))
            except Exception as e:                      # irodai fájlhiba stb.
                from .office import OfficeError
                if isinstance(e, OfficeError):
                    raise ToolError(str(e))
                raise
        return w

    def c_add(name, company="", email="", phone="", tax_id="", note=""):
        c = clients.add(name, company, email, phone, tax_id, note)
        return {"text": f"Felvettem az ügyfelet: #{c['id']} {c['name']}" + (f" ({c['email']})" if c["email"] else "")}

    def c_list(query=""):
        rows = clients.list(query)
        if not rows:
            return {"text": "Nincs ilyen ügyfél." if query else "Még nincs ügyfél felvéve."}
        return {"text": f"{len(rows)} ügyfél:\n" + "\n".join(
            f"#{r['id']} {r['name']}" + (f" · {r['company']}" if r["company"] else "") + (f" · {r['email']}" if r["email"] else "")
            for r in rows[:30])}

    def c_show(ref):
        c = clients.find(ref)
        qs = clients.quotes(c["id"])
        lines = [f"#{c['id']} {c['name']}" + (f" ({c['company']})" if c["company"] else "")]
        for k, lab in (("email", "e-mail"), ("phone", "telefon"), ("tax_id", "adószám")):
            if c[k]:
                lines.append(f"{lab}: {c[k]}")
        if c["note"]:
            lines.append("megjegyzések:\n" + c["note"][-800:])
        if qs:
            lines.append("ajánlatok: " + ", ".join(f"{q['number']} ({ft(Decimal(q['gross']))}, {q['status']})" for q in qs[:5]))
        return {"text": "\n".join(lines)}

    def c_note(ref, text):
        c = clients.add_note(ref, text)
        return {"text": f"Megjegyzés hozzáadva: {c['name']}"}

    def p_import(path):
        r = clients.import_prices(path)
        t = f"Árlista betöltve: {r['imported']} tétel."
        if r["rejected"]:
            t += f" Kimaradt {len(r['rejected'])} sor:\n" + "\n".join(r["rejected"][:10])
        return {"text": t}

    def p_list(query=""):
        rows = clients.prices(query)
        if not rows:
            return {"text": "Az árlista üres." if not query else "Nincs ilyen tétel."}
        return {"text": f"{len(rows)} tétel:\n" + "\n".join(
            f"{r['code']} · {r['name']} · {ft(Decimal(r['net']))}/{r['unit']} + {r['vat']}% ÁFA" for r in rows[:40])}

    def q_create(client, items, valid_days=15, note=""):
        q = clients.create_quote(client, items, valid_days, note)
        t = (f"Elkészült az ajánlat tervezete: {q['number']} – {q['client']}\n"
             + "\n".join(f"• {l['name']}: {l['qty']} {l['unit']} → {ft(Decimal(l['gross']))}" for l in q["lines"])
             + f"\nNettó {ft(q['net'])} + ÁFA {ft(q['vat'])} = bruttó {ft(q['gross'])} · érvényes {q['valid_until']}-ig")
        if q["file"]:
            t += f"\nFájl: {q['file']}"
        return {"text": t}

    def q_list(client=""):
        rows = clients.quotes(client or None)
        if not rows:
            return {"text": "Még nincs ajánlat."}
        return {"text": "\n".join(f"{r['number']} · {r['created'][:10]} · bruttó {ft(Decimal(r['gross']))} · {r['status']}"
                                  for r in rows[:20])}

    def q_status(number, status):
        q = quote_set_status(clients, number, status)
        return {"text": f"{q['number']} állapota: {q['status']}"}

    def q_followup(days=7):
        rows = quote_followups(clients, max(1, int(days or 7)))
        if not rows:
            return {"text": "Nincs utánkövetendő ajánlat (elküldött, válasz nélküli)."}
        return {"text": "Utánkövetés kellene:\n" + "\n".join(
            f"• {r['number']} – {r['client']}: {r['age']} napja elküldve" +
            (f", {r['left']} nap múlva lejár" if r["left"] is not None and r["left"] >= 0 else ", már lejárt" if r["left"] is not None else "")
            for r in rows) + "\nLevél-piszkozat: „írj emlékeztető levelet …-nak” (küldés csak jóváhagyással)."}

    tb.add(Tool("client.add", "új ügyfél felvétele (name, company?, email?, phone?, tax_id?, note?)", "write",
                {"name": (str, True), "company": (str, False), "email": (str, False), "phone": (str, False),
                 "tax_id": (str, False), "note": (str, False)}, guard(c_add)))
    tb.add(Tool("client.list", "ügyfelek listája (query? szűrő)", "read", {"query": (str, False)}, guard(c_list), sensitive=True))
    tb.add(Tool("client.show", "egy ügyfél adatai, megjegyzései, ajánlatai (ref: név vagy #szám)", "read",
                {"ref": (str, True)}, guard(c_show), sensitive=True))
    tb.add(Tool("client.note", "megjegyzés hozzáadása egy ügyfélhez (ref, text)", "write",
                {"ref": (str, True), "text": (str, True)}, guard(c_note)))
    tb.add(Tool("price.import", "árlista betöltése xlsx/csv fájlból (path: teljes útvonal)", "write",
                {"path": (str, True)}, guard(p_import)))
    tb.add(Tool("price.list", "árlista (query? szűrő)", "read", {"query": (str, False)}, guard(p_list), sensitive=True))
    tb.add(Tool("quote.create", "árajánlat-tervezet: összegek és ÁFA kódból, DOCX a Kimenet mappába (client, items: 'KÓD x2, …', valid_days?, note?)",
                "write", {"client": (str, True), "items": (str, True), "valid_days": (int, False), "note": (str, False)},
                guard(q_create), sensitive=True))
    tb.add(Tool("quote.list", "ajánlatok listája (client? szűrő)", "read", {"client": (str, False)}, guard(q_list), sensitive=True))
    tb.add(Tool("quote.status", "ajánlat állapota: tervezet / elküldve / elfogadva / elutasítva / lejárt (number, status)", "write",
                {"number": (str, True), "status": (str, True)}, guard(q_status)))
    tb.add(Tool("quote.followup", "elküldött, válasz nélküli ajánlatok utánkövetésre (days?=7)", "read",
                {"days": (int, False)}, guard(q_followup), sensitive=True))
    tb.clients = clients


# ---------------------------------------------------------------- M2.4: Zeus Ügyfelek modulként
def module_load(ctx):
    """A modulrendszer hívja (alfred/mods/ugyfelek/module.toml): eszközök + csempe. A táblákat a migráció hozta létre."""
    ctx.require("db.read")
    tb = ctx.tb
    out = getattr(tb, "office_out", None)
    add_tools(tb, Clients(ctx.store, out, ctx.clock))
    inq = getattr(tb, "inquiry", None)
    if inq is not None:
        inq.clients = tb.clients
    from .tiles import Tile, MODULE_TILES
    MODULE_TILES["ugyfelek"] = Tile("ugyfelek", "Ügyfelek", "Clients", "zeus", "helyi", 120, _tile, ("1x1", "2x1"), "1x1", on=False)


def module_unload(ctx):
    tb = ctx.tb
    if getattr(tb, "clients", None) is not None:
        tb.clients = None
    inq = getattr(tb, "inquiry", None)
    if inq is not None:
        inq.clients = None


def _tile(tctx):
    """Ügyfelek csempe (Zeus): ügyfelek, árlista-tételek, nyitott ajánlatok száma – valós adatból."""
    cl = getattr(tctx.alfred.toolbox, "clients", None)
    from .tiles import TileLimited
    if cl is None:
        raise TileLimited("az Ügyfelek modul ki van kapcsolva (Gépház → Modulok)")
    db = cl.store.db
    n = db.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
    p = db.execute("SELECT COUNT(*) FROM prices").fetchone()[0]
    q = db.execute("SELECT COUNT(*) FROM quotes WHERE status='tervezet'").fetchone()[0]
    last = [dict(r) for r in db.execute("SELECT name, company FROM clients ORDER BY updated DESC LIMIT 3").fetchall()]
    return {"clients": n, "prices": p, "open_quotes": q, "recent": last}
