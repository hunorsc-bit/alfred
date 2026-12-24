"""Fury – kapcsolatok, személyes CRM (7.0-B3). Minden helyben; Zeus üzleti ügyfeleitől külön táblában.

- Felvétel kézzel és csevegésből, mentés előtt jóváhagyással (D: 2026-12-12). vcf/csv-import NINCS.
- „Kit kéne felhívni”: a kapcsolathoz megadott gyakoriság (pl. havonta) és az utolsó beszélgetés alapján; plusz a
  közelgő születésnapok.
- Tartozás: pénzügyi adat – a rögzítés és a rendezés pénzügyi művelet (mindig jóváhagyás), az olvasó eszközök
  `sensitive` jelzésűek: külső AI-hoz nem mehet, Telegramon nincs parancsa.
- A jegyzetek, ajándékötletek és tartozás-megjegyzések szövege bekapcsolt mezőszintű titkosításnál titkosítva tárolódik.
"""
import re
import unicodedata
from datetime import date, datetime, timedelta

SCHEMA = """
CREATE TABLE IF NOT EXISTS fury_contacts(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE,
  relation TEXT NOT NULL DEFAULT '', birthday TEXT NOT NULL DEFAULT '', every_days INTEGER NOT NULL DEFAULT 0,
  last_contact TEXT NOT NULL DEFAULT '', created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS fury_log(id INTEGER PRIMARY KEY, contact INTEGER NOT NULL, ts TEXT NOT NULL, kind TEXT NOT NULL,
  text TEXT NOT NULL DEFAULT '', amount INTEGER, direction TEXT NOT NULL DEFAULT '', settled INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS fury_log_contact ON fury_log(contact, kind);
"""
MAX_CONTACTS = 500
MAX_TEXT = 1000
KINDS = ("note", "contacted", "gift", "debt")
HU_MONTHS = {"jan": 1, "feb": 2, "marc": 3, "apr": 4, "maj": 5, "jun": 6, "jul": 7, "aug": 8, "szep": 9, "okt": 10,
             "nov": 11, "dec": 12}
MONTH_NAMES = ("január", "február", "március", "április", "május", "június", "július", "augusztus", "szeptember",
               "október", "november", "december")
EVERY = {"naponta": 1, "hetente": 7, "kethetente": 14, "havonta": 30, "kethavonta": 60, "negyedevente": 91,
         "felevente": 182, "evente": 365}
DIR_TEXT = {"owe_me": "tartozik neked", "i_owe": "te tartozol neki"}


class FuryError(Exception):
    pass


def _fold(s):
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return " ".join("".join(c for c in s if not unicodedata.combining(c)).split())


def stems(word: str) -> list:
    """Ragozott névalak → lehetséges alapalakok: Katival → kati, Péterrel → peter, Annának → anna, Katit → kati."""
    f = _fold(word)
    out = [f]
    m = re.match(r"^(.+?)(.)\2(al|el)$", f)                  # hasonult -val/-vel: Péterrel, Lacival nem
    if m and len(m.group(1)) >= 2:
        out.append(m.group(1) + m.group(2))
    for suf in ("val", "vel", "nak", "nek", "rol", "rol", "tol", "hoz", "hez", "hoz", "ra", "re", "nal", "nel",
                "ot", "et", "at", "t", "e", "ja", "je", "ek"):
        if f.endswith(suf) and len(f) - len(suf) >= 3:
            out.append(f[:-len(suf)])
    seen, res = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            res.append(x)
    return res


def parse_birthday(text: str) -> str:
    """„május 3”, „máj. 3.”, „05-03”, „1990-05-03”, „1990. május 3.” → 'ÉÉÉÉ-HH-NN' vagy '--HH-NN' (év nélkül)."""
    f = _fold(text).strip(" .")
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", f)
    y = mo = d = None
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    else:
        m = re.fullmatch(r"(\d{1,2})[-./](\d{1,2})\.?", f)
        if m:
            mo, d = int(m.group(1)), int(m.group(2))
        else:
            m = re.fullmatch(r"(?:(\d{4})\.?\s+)?([a-z]+)\.?\s*(\d{1,2})\.?(?:-?[a-z]{1,3})?", f)
            if m:
                mo = next((v for k, v in HU_MONTHS.items() if m.group(2).startswith(k)), None)
                y, d = (int(m.group(1)) if m.group(1) else None), int(m.group(3))
    if not mo or not d:
        raise FuryError("a születésnap alakja: „május 3”, „05-03” vagy „1990-05-03”")
    try:
        date(y or 2000, mo, d)                                   # 2000 szökőév: febr. 29. is érvényes
    except ValueError:
        raise FuryError("nincs ilyen nap")
    if y and not 1900 <= y <= date.today().year:
        raise FuryError("hibás év")
    return f"{y:04d}-{mo:02d}-{d:02d}" if y else f"--{mo:02d}-{d:02d}"


def birthday_text(b: str) -> str:
    if not b:
        return ""
    mo, d = int(b[-5:-3]), int(b[-2:])
    return (b[:4] + ". " if not b.startswith("--") else "") + f"{MONTH_NAMES[mo - 1]} {d}."


def next_birthday(b: str, today: date) -> date:
    mo, d = int(b[-5:-3]), int(b[-2:])
    for y in (today.year, today.year + 1):
        try:
            nb = date(y, mo, d)
        except ValueError:                                      # febr. 29. nem szökőévben → febr. 28.
            nb = date(y, 2, 28)
        if nb >= today:
            return nb
    return nb


def parse_every(text) -> int:
    f = _fold(text).replace(" ", "")
    if f.isdigit():
        n = int(f)
    else:
        m = re.fullmatch(r"(\d+)(?:naponta|nap)", f)
        n = int(m.group(1)) if m else EVERY.get(f)
    if n is None or not 0 <= n <= 730:
        raise FuryError("gyakoriság: hetente, kéthetente, havonta, negyedévente, évente vagy „10 naponta” (0 = nincs)")
    return n


def parse_amount(v) -> int:
    f = _fold(v).replace(" ", "").replace(".", "")
    m = re.fullmatch(r"(\d+)(?:ft|forint|huf)?(?:-?(?:tal|tel|ot|et|at|t))?", f)
    if not m:
        raise FuryError("az összeg forintban, egész számként (pl. 5000 Ft)")
    n = int(m.group(1))
    if not 0 < n <= 100_000_000:
        raise FuryError("az összeg 1 és 100 000 000 Ft között legyen")
    return n


def ft(n: int) -> str:
    return f"{n:,}".replace(",", " ") + " Ft"


class Fury:
    def __init__(self, store, clock=datetime.now):
        self.store, self.db, self.clock = store, store.db, clock
        self.db.executescript(SCHEMA)
        self.db.commit()

    def today(self) -> date:
        return self.clock().date()

    def _ts(self):
        return self.clock().isoformat(timespec="seconds")

    # ---- titkosítás (W1.12)
    def _enc(self, text):
        b = getattr(self.store, "box", None)
        return b.encrypt(text, "fury_log.text") if (text and b is not None and b.enabled()) else text

    def _dec(self, text):
        b = getattr(self.store, "box", None)
        if b is None or not text:
            return text
        try:
            return b.decrypt(text, "fury_log.text")
        except Exception:
            return "[titkosítva – a kulcs nem érhető el]"

    # ---- kapcsolatok
    def contacts(self) -> list:
        return [dict(r) for r in self.db.execute("SELECT * FROM fury_contacts ORDER BY name").fetchall()]

    def find_one(self, name, create=False) -> dict:
        raw = " ".join(str(name or "").split())
        if not raw:
            raise FuryError("kiről van szó?")
        rows = self.contacts()
        cands = stems(raw)
        for c in cands:
            for r in rows:
                if _fold(r["name"]) == c:
                    return r
        hit = [r for r in rows if any(len(c) >= 3 and (_fold(r["name"]).startswith(c) or
                                                       _fold(r["name"]).split(" ")[0] == c) for c in cands)]
        if len(hit) == 1:
            return hit[0]
        if len(hit) > 1:
            raise FuryError("több kapcsolat illik rá: " + ", ".join(r["name"] for r in hit) + " – írd ki a teljes nevet")
        raise FuryError(f"nincs ilyen kapcsolat: {raw}" + (" – vedd fel: „új kapcsolat: …”" if not create else ""))

    def exists(self, name) -> bool:
        try:
            self.find_one(name)
            return True
        except FuryError:
            return False

    def add(self, name, relation="", birthday="", every="") -> dict:
        name = " ".join(str(name or "").split())[:60].strip(" .,:;")
        if not name or not re.search(r"\w", name):
            raise FuryError("a név üres")
        if self.db.execute("SELECT 1 FROM fury_contacts WHERE name=?", (name,)).fetchone():
            raise FuryError(f"már van ilyen kapcsolat: {name}")
        if len(self.contacts()) >= MAX_CONTACTS:
            raise FuryError(f"legfeljebb {MAX_CONTACTS} kapcsolat")
        b = parse_birthday(birthday) if birthday else ""
        e = parse_every(every) if every else 0
        with self.db.lock:
            self.db.execute("INSERT INTO fury_contacts(name, relation, birthday, every_days, created) VALUES(?,?,?,?,?)",
                            (name, " ".join(str(relation or "").split())[:40], b, e, self._ts()))
            self.db.commit()
        return self.find_one(name)

    def set_birthday(self, name, bday) -> dict:
        b = parse_birthday(bday)
        try:
            c = self.find_one(name)
        except FuryError:
            c = self.add(name)
        with self.db.lock:
            self.db.execute("UPDATE fury_contacts SET birthday=? WHERE id=?", (b, c["id"]))
            self.db.commit()
        return self.find_one(c["name"])

    def set_every(self, name, every) -> dict:
        c = self.find_one(name)
        with self.db.lock:
            self.db.execute("UPDATE fury_contacts SET every_days=? WHERE id=?", (parse_every(every), c["id"]))
            self.db.commit()
        return self.find_one(c["name"])

    def log(self, name, kind, text="", amount=None, direction="") -> dict:
        if kind not in KINDS:
            raise FuryError("ismeretlen bejegyzés")
        c = self.find_one(name)
        text = " ".join(str(text or "").split())
        if len(text) > MAX_TEXT:
            raise FuryError(f"legfeljebb {MAX_TEXT} karakter")
        if kind in ("note", "gift") and not text:
            raise FuryError("üres bejegyzés")
        with self.db.lock:
            self.db.execute("INSERT INTO fury_log(contact, ts, kind, text, amount, direction) VALUES(?,?,?,?,?,?)",
                            (c["id"], self._ts(), kind, self._enc(text), amount, direction))
            if kind == "contacted":
                self.db.execute("UPDATE fury_contacts SET last_contact=? WHERE id=?", (self.today().isoformat(), c["id"]))
            self.db.commit()
        return c

    def entries(self, cid=None, kind=None, open_only=False, n=50) -> list:
        q, a = "SELECT l.*, c.name FROM fury_log l JOIN fury_contacts c ON c.id=l.contact WHERE 1=1", []
        if cid is not None:
            q += " AND l.contact=?"
            a.append(cid)
        if kind:
            q += " AND l.kind=?"
            a.append(kind)
        if open_only:
            q += " AND l.settled=0"
        rows = [dict(r) for r in self.db.execute(q + " ORDER BY l.ts DESC, l.id DESC LIMIT ?", (*a, n)).fetchall()]
        for r in rows:
            r["text"] = self._dec(r["text"])
        return rows

    def search(self, q="") -> list:
        rows = self.contacts()
        f = _fold(q)
        if not f:
            return rows
        out = [r for r in rows if f in _fold(r["name"]) or f in _fold(r["relation"])]
        if out:
            return out
        ids = {e["contact"] for e in self.entries(n=5000) if e["kind"] in ("note", "gift") and f in _fold(e["text"])}
        return [r for r in rows if r["id"] in ids]

    def merge(self, keep, drop) -> dict:
        k, d = self.find_one(keep), self.find_one(drop)
        if k["id"] == d["id"]:
            raise FuryError("ugyanaz a kapcsolat")
        with self.db.lock:
            self.db.execute("UPDATE fury_log SET contact=? WHERE contact=?", (k["id"], d["id"]))
            upd = {f: d[f] for f in ("relation", "birthday", "every_days") if not k[f] and d[f]}
            if d["last_contact"] > k["last_contact"]:
                upd["last_contact"] = d["last_contact"]
            for f, v in upd.items():
                self.db.execute(f"UPDATE fury_contacts SET {f}=? WHERE id=?", (v, k["id"]))
            self.db.execute("DELETE FROM fury_contacts WHERE id=?", (d["id"],))
            self.db.commit()
        return {"keep": k["name"], "drop": d["name"]}

    # ---- kit kéne felhívni, születésnapok, tartozások
    def due(self, today=None) -> list:
        today = today or self.today()
        out = []
        for c in self.contacts():
            if c["every_days"] <= 0:
                continue
            last = c["last_contact"] or c["created"][:10]
            try:
                since = (today - date.fromisoformat(last[:10])).days
            except ValueError:
                continue
            if since >= c["every_days"]:
                out.append({"name": c["name"], "since": since, "every": c["every_days"], "never": not c["last_contact"],
                            "late": since - c["every_days"]})
        return sorted(out, key=lambda x: -x["late"])

    def birthdays(self, days=14, today=None) -> list:
        today = today or self.today()
        out = []
        for c in self.contacts():
            if not c["birthday"]:
                continue
            nb = next_birthday(c["birthday"], today)
            n = (nb - today).days
            if n <= days:
                age = nb.year - int(c["birthday"][:4]) if not c["birthday"].startswith("--") else None
                out.append({"name": c["name"], "date": nb.isoformat(), "in_days": n, "age": age})
        return sorted(out, key=lambda x: x["in_days"])

    def debts(self, name="") -> dict:
        cid = self.find_one(name)["id"] if name else None
        rows = self.entries(cid, "debt", open_only=True, n=500)
        owe_me = sum(r["amount"] or 0 for r in rows if r["direction"] == "owe_me")
        i_owe = sum(r["amount"] or 0 for r in rows if r["direction"] == "i_owe")
        return {"rows": rows, "owe_me": owe_me, "i_owe": i_owe}

    def settle(self, name) -> int:
        c = self.find_one(name)
        with self.db.lock:
            n = self.db.execute("UPDATE fury_log SET settled=1 WHERE contact=? AND kind='debt' AND settled=0", (c["id"],)).rowcount
            self.db.commit()
        return n


# --------------------------------------------------------------------------- eszközök (Fury)
FURY_TOOLS = ["contact.add", "contact.find", "contact.note", "contact.timeline", "contact.due", "contact.contacted",
              "contact.remind", "contact.merge", "birthday.set", "birthday.upcoming", "gift.idea", "gift.list",
              "debt.note", "debt.list", "debt.settle"]


def add_tools(tb, fury: Fury):
    from .tools import Tool, ToolError
    tb.fury = fury

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except FuryError as e:
                raise ToolError(str(e))
        return w

    def prep(check):                                             # jóváhagyás ELŐTT: hibás kérésre ne kérjen jóváhagyást
        def p(args):
            try:
                check(args)
            except FuryError as e:
                raise ToolError(str(e))
            return args
        return p

    def when(e):
        return e["ts"][:10]

    # ---- kapcsolat
    def pv_add(**a):
        parts = [f"Új kapcsolat: {a.get('name')}"]
        if a.get("relation"):
            parts.append(f"kapcsolat: {a['relation']}")
        if a.get("birthday"):
            try:
                parts.append("születésnap: " + birthday_text(parse_birthday(a["birthday"])))
            except FuryError as e:
                return f"nem végezhető el: {e}"
        if a.get("every"):
            parts.append(f"jelentkezés: {a['every']}")
        return " · ".join(parts) + "\nHelyben marad (Fury), Zeus ügyfelei közé nem kerül."

    def ck_add(a):
        if fury.db.execute("SELECT 1 FROM fury_contacts WHERE name=?", (" ".join(str(a.get("name") or "").split()),)).fetchone():
            raise FuryError(f"már van ilyen kapcsolat: {a.get('name')}")
        if a.get("birthday"):
            parse_birthday(a["birthday"])
        if a.get("every"):
            parse_every(a["every"])

    def t_add(name, relation="", birthday="", every=""):
        c = fury.add(name, relation, birthday, every)
        return {"text": f"Felvéve: {c['name']}" + (f" ({c['relation']})" if c["relation"] else "")
                + (f", születésnap: {birthday_text(c['birthday'])}" if c["birthday"] else "") + "."}

    def t_find(query=""):
        rs = fury.search(query)
        if not rs:
            return {"text": "Nincs találat a kapcsolataid között." if query else "Még nincs kapcsolatod. Példa: „új kapcsolat: Kati (barát)”."}
        return {"text": ("Kapcsolatok:\n" if not query else f"Kapcsolatok – „{query}”:\n") + "\n".join(
            f"• {r['name']}" + (f" ({r['relation']})" if r["relation"] else "")
            + (f" · szül.: {birthday_text(r['birthday'])}" if r["birthday"] else "")
            + (f" · utoljára: {r['last_contact']}" if r["last_contact"] else "") for r in rs[:40])}

    def t_note(name, text):
        c = fury.log(name, "note", text)
        return {"text": f"Feljegyezve – {c['name']}."}

    def t_timeline(name):
        c = fury.find_one(name)
        es = fury.entries(c["id"], n=30)
        head = (f"{c['name']}" + (f" ({c['relation']})" if c["relation"] else "")
                + (f" · szül.: {birthday_text(c['birthday'])}" if c["birthday"] else "")
                + (f" · jelentkezés {c['every_days']} naponta" if c["every_days"] else "")
                + (f" · utoljára beszéltetek: {c['last_contact']}" if c["last_contact"] else ""))
        label = {"note": "jegyzet", "contacted": "beszéltetek", "gift": "ajándékötlet", "debt": "tartozás"}
        lines = [f"• {when(e)} {label[e['kind']]}" + (f": {ft(e['amount'])} – {DIR_TEXT.get(e['direction'], '')}"
                                                      + (" (rendezve)" if e["settled"] else "") if e["kind"] == "debt" else "")
                 + (f": {e['text']}" if e["text"] else "") for e in es]
        return {"text": head + ("\n" + "\n".join(lines) if lines else "\nMég nincs bejegyzés.")}

    def t_due():
        d, b = fury.due(), fury.birthdays(14)
        if not d and not b:
            return {"text": "Most senkit nem kell felhívnod, és 14 napon belül nincs születésnap."}
        out = []
        if d:
            out.append("Kit kéne felhívni:\n" + "\n".join(
                f"• {x['name']} – " + ("még nem jelentkeztél" if x["never"] else f"{x['since']} napja beszéltetek") for x in d[:10]))
        if b:
            out.append("Közelgő születésnapok:\n" + "\n".join(_bday_line(x) for x in b))
        return {"text": "\n".join(out)}

    def t_contacted(name, how=""):
        c = fury.log(name, "contacted", how)
        return {"text": f"Rögzítve: ma beszéltetek – {c['name']}."}

    def t_remind(name, every):
        c = fury.set_every(name, every)
        return {"text": f"{c['name']}: " + (f"{c['every_days']} naponta szólok, ha rég beszéltetek." if c["every_days"] else "nem figyelem, mikor beszéltetek.")}

    def pv_merge(**a):
        try:
            k, d = fury.find_one(a.get("keep")), fury.find_one(a.get("drop"))
        except FuryError as e:
            return f"nem végezhető el: {e}"
        n = len(fury.entries(d["id"], n=5000))
        return f"Összevonás: „{d['name']}” → „{k['name']}”. {n} bejegyzés átkerül, a(z) „{d['name']}” kapcsolat törlődik."

    def t_merge(keep, drop):
        r = fury.merge(keep, drop)
        return {"text": f"Összevonva: „{r['drop']}” bejegyzései most „{r['keep']}” alatt vannak."}

    # ---- születésnap
    def pv_bday(**a):
        try:
            b = birthday_text(parse_birthday(a.get("date")))
        except FuryError as e:
            return f"nem végezhető el: {e}"
        new = not fury.exists(a.get("name"))
        return f"{a.get('name')} születésnapja: {b}" + (" (új kapcsolatként veszem fel)" if new else "") + ". Helyben marad."

    def t_bday(name, date):
        c = fury.set_birthday(name, date)
        return {"text": f"Feljegyezve: {c['name']} születésnapja {birthday_text(c['birthday'])}"}

    def _bday_line(x):
        w = "ma" if x["in_days"] == 0 else "holnap" if x["in_days"] == 1 else f"{x['in_days']} nap múlva"
        return f"• {x['name']} – {w} ({x['date'][5:].replace('-', '. ')}.)" + (f", {x['age']} éves lesz" if x["age"] else "")

    def t_upcoming(days=30):
        b = fury.birthdays(max(1, min(int(days or 30), 366)))
        return {"text": ("Közelgő születésnapok:\n" + "\n".join(_bday_line(x) for x in b)) if b else
                f"{int(days or 30)} napon belül nincs születésnap a kapcsolataid között."}

    # ---- ajándék
    def t_gift(name, idea):
        c = fury.log(name, "gift", idea)
        return {"text": f"Ajándékötlet feljegyezve – {c['name']}."}

    def t_gifts(name=""):
        cid = fury.find_one(name)["id"] if name else None
        es = fury.entries(cid, "gift", n=40)
        if not es:
            return {"text": "Nincs feljegyzett ajándékötlet."}
        return {"text": "Ajándékötletek:\n" + "\n".join(f"• {e['name']}: {e['text']}" for e in es)}

    # ---- tartozás (pénzügyi)
    def ck_debt(a):
        fury.find_one(a.get("name"))
        parse_amount(a.get("amount"))
        if a.get("direction") not in DIR_TEXT:
            raise FuryError("irány: owe_me (ő tartozik neked) vagy i_owe (te tartozol neki)")

    def pv_debt(**a):
        try:
            c = fury.find_one(a.get("name"))
            return (f"Tartozás: {c['name']} – {ft(parse_amount(a.get('amount')))}, {DIR_TEXT[a.get('direction')]}"
                    + (f" ({a['note']})" if a.get("note") else "") + ".\nPénzügyi adat: helyben marad, külső AI-hoz és Telegramra nem kerül.")
        except (FuryError, KeyError) as e:
            return f"nem végezhető el: {e}"

    def t_debt(name, amount, direction, note=""):
        n = parse_amount(amount)
        c = fury.log(name, "debt", note, n, direction)
        return {"text": f"Rögzítve: {c['name']} – {ft(n)}, {DIR_TEXT[direction]}."}

    def t_debts(name=""):
        d = fury.debts(name)
        if not d["rows"]:
            return {"text": "Nincs nyitott tartozás."}
        return {"text": "Nyitott tartozások:\n" + "\n".join(
            f"• {r['name']}: {ft(r['amount'])} – {DIR_TEXT.get(r['direction'], '')} ({when(r)})" + (f" – {r['text']}" if r["text"] else "")
            for r in d["rows"]) + f"\nÖsszesen: neked tartoznak {ft(d['owe_me'])}, te tartozol {ft(d['i_owe'])}."}

    def pv_settle(**a):
        try:
            d = fury.debts(a.get("name"))
        except FuryError as e:
            return f"nem végezhető el: {e}"
        if not d["rows"]:
            return "nem végezhető el: nincs nyitott tartozás"
        return f"Rendezettnek jelölöm {a.get('name')} {len(d['rows'])} nyitott tartozását (neked: {ft(d['owe_me'])}, te: {ft(d['i_owe'])})."

    def t_settle(name):
        n = fury.settle(name)
        return {"text": f"Rendezve: {n} tartozás." if n else "Nem volt nyitott tartozás."}

    S = dict(sensitive=True)
    N = {"name": (str, True)}
    tb.add(Tool("contact.add", "kapcsolat felvétele (name, relation?, birthday?, every?: pl. havonta) – jóváhagyással", "write",
                {**N, "relation": (str, False), "birthday": (str, False), "every": (str, False)}, guard(t_add),
                confirm=True, preview=pv_add, prepare=prep(ck_add)))
    tb.add(Tool("contact.find", "keresés a kapcsolatok között (query?; üresen mind)", "read", {"query": (str, False)}, guard(t_find), **S))
    tb.add(Tool("contact.note", "jegyzet egy kapcsolathoz (name, text)", "write", {**N, "text": (str, True)}, guard(t_note),
                prepare=prep(lambda a: fury.find_one(a.get("name")))))
    tb.add(Tool("contact.timeline", "egy kapcsolat adatlapja és idővonala (name)", "read", N, guard(t_timeline), **S))
    tb.add(Tool("contact.due", "kit kéne felhívni + közelgő születésnapok", "read", {}, guard(t_due), **S))
    tb.add(Tool("contact.contacted", "rögzíti, hogy ma beszéltetek (name, how?)", "write", {**N, "how": (str, False)}, guard(t_contacted),
                prepare=prep(lambda a: fury.find_one(a.get("name")))))
    tb.add(Tool("contact.remind", "milyen gyakran jelentkezz egy ismerősnél (name, every: hetente/havonta/…/0)", "write",
                {**N, "every": (str, True)}, guard(t_remind), prepare=prep(lambda a: (fury.find_one(a.get("name")), parse_every(a.get("every"))))))
    tb.add(Tool("contact.merge", "két kapcsolat összevonása (keep, drop) – a drop törlődik", "destructive",
                {"keep": (str, True), "drop": (str, True)}, guard(t_merge), confirm=True, preview=pv_merge,
                prepare=prep(lambda a: (fury.find_one(a.get("keep")), fury.find_one(a.get("drop"))))))
    tb.add(Tool("birthday.set", "születésnap feljegyzése (name, date: május 3 / 05-03 / 1990-05-03) – jóváhagyással", "write",
                {**N, "date": (str, True)}, guard(t_bday), confirm=True, preview=pv_bday, prepare=prep(lambda a: parse_birthday(a.get("date")))))
    tb.add(Tool("birthday.upcoming", "közelgő születésnapok (days? alap 30)", "read", {"days": (int, False)}, guard(t_upcoming), **S))
    tb.add(Tool("gift.idea", "ajándékötlet feljegyzése (name, idea)", "write", {**N, "idea": (str, True)}, guard(t_gift),
                prepare=prep(lambda a: fury.find_one(a.get("name")))))
    tb.add(Tool("gift.list", "ajándékötletek (name?)", "read", {"name": (str, False)}, guard(t_gifts), **S))
    tb.add(Tool("debt.note", "tartozás rögzítése (name, amount Ft, direction: owe_me|i_owe, note?) – pénzügyi, jóváhagyással", "write",
                {**N, "amount": (str, True), "direction": (str, True), "note": (str, False)}, guard(t_debt),
                confirm=True, preview=pv_debt, prepare=prep(ck_debt), **S))
    tb.add(Tool("debt.list", "nyitott tartozások (name?) – pénzügyi adat, csak helyben", "read", {"name": (str, False)}, guard(t_debts), **S))
    tb.add(Tool("debt.settle", "egy kapcsolat nyitott tartozásainak rendezése (name) – pénzügyi, jóváhagyással", "write", N,
                guard(t_settle), confirm=True, preview=pv_settle, prepare=prep(lambda a: fury.find_one(a.get("name"))), **S))
    for t in ("debt.note", "debt.settle"):
        tb.tools[t].financial = True                              # A40: pénzügyi művelet – mindig 3. szint
