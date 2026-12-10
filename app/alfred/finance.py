"""Pénz (Gecko/Kassza) és számlák (Athena) – W3B.6, A40/A41: csak helyben, külső AI-hoz és Telegramra soha.

Kassza: kiadások rögzítése (pénzügyi művelet → mindig jóváhagyás), havi összesítő kategóriánként (olvasás, érzékeny).
Athena – számla-kinyerés KÓDDAL ellenőrzött mezőkkel:
  - nettó + ÁFA = bruttó (±1 Ft kerekítési tűrés),
  - magyar adószám ellenőrző jegye (súlyok 9,7,3,1,9,7,3), IBAN mod-97, belföldi számlaszám 8-as blokkjainak ellenőrző jegye,
  - a fizetési határidő dátumként értelmezhető.
  A kinyerést szabályok végzik (modell nélkül); a hibás vagy hiányzó mező „figyelmeztetés”, nem találgatás.
  Nyilvántartásba vétel jóváhagyással; esedékességi emlékeztető a Naptárban; opcionálisan kiadás a Kasszában.
Szöveg forrása: TXT, DOCX, XLSX, PDF (pdftotext, ha van), kép (Windows beépített OCR, ha van) – lásd `ocr_image`.
"""
import json
import os
import re
import shutil
import subprocess
from datetime import datetime, date, timedelta
from decimal import Decimal, ROUND_HALF_UP

SCHEMA = """
CREATE TABLE IF NOT EXISTS expenses(
  id INTEGER PRIMARY KEY, day TEXT NOT NULL, amount TEXT NOT NULL, category TEXT NOT NULL DEFAULT 'egyéb',
  note TEXT DEFAULT '', source TEXT DEFAULT 'kézi', created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS invoices(
  id INTEGER PRIMARY KEY, number TEXT, partner TEXT, tax_id TEXT, account TEXT, issued TEXT, due TEXT,
  net TEXT, vat TEXT, gross TEXT, status TEXT NOT NULL DEFAULT 'nyitott', file TEXT, checks TEXT, created TEXT NOT NULL,
  paid TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS invoices_num ON invoices(number, tax_id);
"""
CATEGORIES = ("élelmiszer", "rezsi", "üzemanyag", "iroda", "szoftver", "szolgáltatás", "utazás", "étterem", "egyéb")


class FinanceError(Exception):
    pass


def _dec(s) -> Decimal:
    s = str(s).replace("\u00a0", " ").replace("\u202f", " ").strip()
    s = re.sub(r"\s*(ft|huf|forint|eur|usd|chf|gbp|€|\$)\.?$", "", s, flags=re.I).strip()
    if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", s):               # 6.0: angol forma: 1,240.00
        s = s.replace(",", "")
        return Decimal(s)
    s = s.replace(" ", "").replace(".", "") if re.fullmatch(r"\d{1,3}([ .]\d{3})+(,\d+)?", s) else s.replace(" ", "")
    s = s.replace(",", ".")
    return Decimal(s)


def ft(d) -> str:
    n = int(Decimal(d).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return f"{n:,}".replace(",", " ") + " Ft"


# ------------------------------------------------------------------ ellenőrzések (kód)
def check_tax_id(t: str) -> bool:
    m = re.fullmatch(r"(\d{8})-(\d)-(\d{2})", (t or "").strip())
    if not m:
        return False
    d = [int(c) for c in m.group(1)]
    s = sum(a * b for a, b in zip(d[:7], (9, 7, 3, 1, 9, 7, 3)))
    return (10 - s % 10) % 10 == d[7] and m.group(2) in "12345"


def check_iban(iban: str) -> bool:
    s = re.sub(r"\s", "", (iban or "").upper())
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", s):
        return False
    if s.startswith("HU") and len(s) != 28:
        return False
    r = s[4:] + s[:4]
    num = "".join(str(int(c, 36)) for c in r)
    return int(num) % 97 == 1


def check_hu_account(acc: str) -> bool:
    s = re.sub(r"[\s-]", "", acc or "")
    if len(s) not in (16, 24) or not s.isdigit():
        return False
    for i in range(0, len(s), 8):
        blk = [int(c) for c in s[i:i + 8]]
        if sum(a * b for a, b in zip(blk, (9, 7, 3, 1, 9, 7, 3, 1))) % 10:
            return False
    return True


# ------------------------------------------------------------------ szöveg kinyerése
def ocr_image(path: str, timeout: int = 60) -> str:
    """A Windows beépített OCR-je (Windows.Media.Ocr) PowerShellből, rögzített szkripttel, shell nélkül.
    Más rendszeren vagy hiányzó OCR-nyelvnél FinanceError. (A W0 mérte; itt nem futtatható – kipróbálatlan rész.)"""
    if os.name != "nt":
        raise FinanceError("képes számlához a Windows OCR kell (ezen a gépen nem érhető el)")
    ps = shutil.which("powershell") or shutil.which("pwsh")
    if not ps:
        raise FinanceError("a PowerShell nem érhető el az OCR-hez")
    script = (
        "$ErrorActionPreference='Stop';"
        "Add-Type -AssemblyName System.Runtime.WindowsRuntime;"
        "$null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime];"
        "$null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime];"
        "$null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics,ContentType=WindowsRuntime];"
        "function Await($op,$t){$m=[System.WindowsRuntimeSystemExtensions].GetMethods()|?{$_.Name -eq 'AsTask' -and "
        "$_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'};"
        "$g=$m[0].MakeGenericMethod($t);$task=$g.Invoke($null,@($op));$task.Wait();$task.Result};"
        "$f=Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($env:ALFRED_OCR_FILE)) ([Windows.Storage.StorageFile]);"
        "$s=Await ($f.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream]);"
        "$d=Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($s)) ([Windows.Graphics.Imaging.BitmapDecoder]);"
        "$b=Await ($d.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap]);"
        "$e=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages();"
        "if(-not $e){throw 'nincs OCR-nyelv'};$r=Await ($e.RecognizeAsync($b)) ([Windows.Media.Ocr.OcrResult]);"
        "[Console]::OutputEncoding=[Text.Encoding]::UTF8;$r.Lines|%{$_.Text}")
    r = subprocess.run([ps, "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True, timeout=timeout,
                       env=dict(os.environ, ALFRED_OCR_FILE=os.path.abspath(path)))
    if r.returncode != 0:
        raise FinanceError("az OCR nem sikerült: " + r.stderr.decode("utf-8", "replace")[:200])
    return r.stdout.decode("utf-8", "replace")


def extract_text(path: str) -> str:
    from . import office
    low = path.lower()
    if low.endswith(".txt"):
        return open(path, "rb").read(2_000_000).decode("utf-8", "replace")
    if low.endswith(".docx"):
        d = office.read_docx(path)
        return "\n".join(d["paragraphs"] + ["\t".join(r) for t in d["tables"] for r in t])
    if low.endswith(".xlsx"):
        return "\n".join("\t".join("" if c is None else str(c) for c in r)
                         for s in office.read_xlsx(path)["sheets"] for r in s["rows"])
    if low.endswith(".pdf"):
        exe = shutil.which("pdftotext")
        if not exe:
            raise FinanceError("PDF-szöveghez pdftotext kell (vagy mentsd képként, és az OCR olvassa)")
        r = subprocess.run([exe, "-layout", "-q", path, "-"], capture_output=True, timeout=30)
        return r.stdout.decode("utf-8", "replace")
    if low.endswith((".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp")):
        return ocr_image(path)
    raise FinanceError("ismeretlen számlaformátum (txt, docx, xlsx, pdf, kép)")


# ------------------------------------------------------------------ mezők (szabályok)
_AMT = r"(-?\d{1,3}(?:,\d{3})+\.\d{1,2}|-?\d{1,3}(?:[ . ]\d{3})+(?:,\d{1,2})?|-?\d+(?:[.,]\d{1,2})?)\s*(?:Ft|HUF|forint|EUR|USD|€)?"
_HU_MON = {"jan": 1, "feb": 2, "mar": 3, "már": 3, "apr": 4, "ápr": 4, "maj": 5, "máj": 5, "jun": 6, "jún": 6, "jul": 7, "júl": 7,
           "aug": 8, "sze": 9, "sep": 9, "okt": 10, "oct": 10, "nov": 11, "dec": 12}
_MON_RE = r"(jan\w*|feb\w*|m[aá]r\w*|[aá]pr\w*|m[aá]j\w*|may|j[uú]n\w*|j[uú]l\w*|aug\w*|sze\w*|sep\w*|okt\w*|oct\w*|nov\w*|dec\w*)"


def _mon(w: str) -> int:
    w = w.lower()
    return 5 if w == "may" else _HU_MON.get(w[:3], 0)


def _date_any(s: str):
    """ÉÉÉÉ-HH-NN / ÉÉÉÉ. HH. NN. / 2026. december 5. / 03 Nov 2026 / December 3, 2026 -> ISO vagy None."""
    for rx, order in ((r"(\d{4})[.\-/ ]\s?(\d{1,2})[.\-/ ]\s?(\d{1,2})", "ymd"),
                      (r"(\d{4})\.?\s+" + _MON_RE + r"\s+(\d{1,2})\.?", "yMd"),
                      (r"(\d{1,2})\.?\s+" + _MON_RE + r"\.?\s+(\d{4})", "dMy"),
                      (_MON_RE + r"\s+(\d{1,2}),?\s+(\d{4})", "Mdy")):
        m = re.match(r"\s*" + rx, s, re.I)
        if not m:
            continue
        g = m.groups()
        try:
            if order == "ymd":
                y, mo, d = int(g[0]), int(g[1]), int(g[2])
            elif order == "yMd":
                y, mo, d = int(g[0]), _mon(g[1]), int(g[2])
            elif order == "dMy":
                y, mo, d = int(g[2]), _mon(g[1]), int(g[0])
            else:
                y, mo, d = int(g[2]), _mon(g[0]), int(g[1])
            return date(y, mo, d).isoformat()
        except ValueError:
            continue
    return None


def _find_amount(text: str, labels: tuple, how: list = None, weak: int = 1):
    for i, lab in enumerate(labels):
        m = re.search(lab + r"[^\n\d-]{0,40}" + _AMT, text, re.I)
        if m:
            try:
                v = _dec(m.group(1))
            except Exception:
                continue
            if how is not None:
                how.append("címke" if i < len(labels) - weak else "gyenge címke")
            return v
    return None


def _find_date(text: str, labels: tuple, how: list = None, weak: int = 2):
    for i, lab in enumerate(labels):
        for m in re.finditer(lab + r"[^\n\d]{0,30}?(?=\d|[A-Za-zÁÉÍÓÖŐÚÜŰáéíóöőúüű]{3,}\.?\s+\d)", text, re.I):
            d = _date_any(text[m.end():m.end() + 40])
            if d:
                if how is not None:
                    how.append("címke" if i < len(labels) - weak else "gyenge címke")
                return d
    return None


NUM_LABELS = (r"sz[aá]mlasz[aá]m", r"sz[aá]mla sz[aá]ma", r"sz[aá]mla sorsz[aá]ma", r"invoice (?:no\.?|number|#)", r"sorsz[aá]m")
DUE_LABELS = (r"fizet[eé]si hat[aá]rid[oő]", r"esed[eé]kess[eé]g", r"due date", r"payment due", r"hat[aá]rid[oő]", r"\bdue\b")
ISSUED_LABELS = (r"(?:sz[aá]mla )?kelte", r"ki[aá]ll[ií]t[aá]s d[aá]tuma", r"invoice date", r"\bdate\b", r"d[aá]tum")
NET_LABELS = (r"nett[oó] [oö]sszesen", r"nett[oó] (?:[eé]rt[eé]k|[oö]sszeg)", r"subtotal", r"net (?:amount|total)", r"nett[oó]")
VAT_LABELS = (r"[aá]fa [oö]sszesen", r"[aá]fa \(\d+ ?%\)", r"[aá]fa \d+ ?%", r"\b(?:vat|tax)\b(?! ?(?:id|no|number|sz))", r"[aá]fa")
GROSS_LABELS = (r"brutt[oó] fizetend[oő]", r"[oö]sszesen fizetend[oő]", r"fizetend[oő]", r"brutt[oó] [oö]sszesen", r"v[eé]g[oö]sszeg",
                r"total (?:due|amount)", r"(?<!sub)\btotal\b", r"brutt[oó]")


def parse_invoice(text: str, how: dict = None) -> dict:
    """Mezők szabályokkal. `how` (ha megadod): mezőnként honnan jött (címke / gyenge címke / számolt) – a bizonyossághoz."""
    t = text.replace("\r", "")
    how = how if how is not None else {}
    num = None
    for i, lab in enumerate(NUM_LABELS):
        num = re.search(lab + r"\s*[:#]?\s*(?:no\.?\s*)?[:#]?\s*([A-Z0-9][A-Z0-9/\-_.]{2,30})", t, re.I)
        if num:
            how["number"] = "címke" if i < 4 else "gyenge címke"
            break
    partner = re.search(r"(?:elad[oó]|sz[aá]ll[ií]t[oó]|kibocs[aá]t[oó]|seller|supplier|vendor)\s*(?:neve)?\s*[:]\s*(.+)", t, re.I)
    tax = re.search(r"\b(\d{8}-\d-\d{2})\b", t)
    iban = re.search(r"\b(HU\s?\d{2}(?:\s?\d{4}){6})\b", t, re.I)
    acc = re.search(r"\b(\d{8}-\d{8}(?:-\d{8})?)\b", t)
    cur = re.search(r"\b(EUR|USD|CHF|GBP|HUF)\b|(€)|(\bFt\b)", t)
    f = {
        "number": num.group(1).rstrip(".") if num else None,
        "partner": partner.group(1).strip()[:120] if partner else None,
        "tax_id": tax.group(1) if tax else None,
        "account": (re.sub(r"\s", "", iban.group(1)).upper() if iban else (acc.group(1) if acc else None)),
    }
    for k in ("partner", "tax_id", "account"):
        if f[k]:
            how[k] = "címke" if k == "partner" else "minta"
    for k, labs, fn in (("issued", ISSUED_LABELS, _find_date), ("due", DUE_LABELS, _find_date), ("net", NET_LABELS, _find_amount),
                        ("vat", VAT_LABELS, _find_amount), ("gross", GROSS_LABELS, _find_amount)):
        h = []
        f[k] = fn(t, labs, h)
        if h:
            how[k] = h[0]
    if f["net"] is not None and f["vat"] is not None and f["gross"] is None:
        f["gross"], how["gross"] = f["net"] + f["vat"], "számolt"
    elif f["gross"] is not None and f["vat"] is not None and f["net"] is None:
        f["net"], how["net"] = f["gross"] - f["vat"], "számolt"
    f["currency"] = ("EUR" if cur.group(2) else ("HUF" if cur.group(3) else cur.group(1).upper())) if cur else "HUF"
    if cur:
        how["currency"] = "minta"
    return f


def check_invoice(f: dict) -> list:
    """-> [(szint, üzenet)]  szint: ok | warn | fail"""
    out = []
    if f.get("net") is not None and f.get("vat") is not None and f.get("gross") is not None:
        diff = abs(f["net"] + f["vat"] - f["gross"])
        out.append(("ok", "nettó + ÁFA = bruttó") if diff <= 1 else
                   ("fail", f"nettó + ÁFA ≠ bruttó ({ft(f['net'])} + {ft(f['vat'])} = {ft(f['net'] + f['vat'])}, a számlán {ft(f['gross'])})"))
    else:
        out.append(("warn", "nem találtam meg mindhárom összeget (nettó, ÁFA, bruttó)"))
    if f.get("tax_id"):
        out.append(("ok", "adószám ellenőrző jegye rendben") if check_tax_id(f["tax_id"]) else ("fail", f"hibás adószám: {f['tax_id']}"))
    else:
        out.append(("warn", "nincs adószám"))
    acc = f.get("account")
    if acc:
        good = check_iban(acc) if acc.upper().startswith("HU") else check_hu_account(acc)
        out.append(("ok", "bankszámlaszám ellenőrző jegye rendben") if good else ("fail", f"hibás bankszámlaszám: {acc}"))
    else:
        out.append(("warn", "nincs bankszámlaszám"))
    out.append(("ok", f"fizetési határidő: {f['due']}") if f.get("due") else ("warn", "nincs fizetési határidő"))
    if not f.get("number"):
        out.append(("warn", "nincs számlaszám"))
    return out


class Finance:
    def __init__(self, store, clock=datetime.now):
        self.store, self.clock = store, clock
        store.db.executescript(SCHEMA)
        store.db.commit()

    def _now(self):
        return self.clock().strftime("%Y-%m-%dT%H:%M:%S")

    # ---- Kassza
    def add_expense(self, amount, category="egyéb", note="", day="", source="kézi") -> dict:
        try:
            a = _dec(amount)
        except Exception:
            raise FinanceError(f"nem összeg: {amount!r}")
        if a <= 0:
            raise FinanceError("az összeg pozitív kell legyen")
        cat = (category or "egyéb").strip().lower()
        if cat not in CATEGORIES:
            cat = "egyéb"
        d = (day or self.clock().date().isoformat())[:10]
        cur = self.store.db.execute("INSERT INTO expenses(day,amount,category,note,source,created) VALUES(?,?,?,?,?,?)",
                                    (d, str(a), cat, (note or "")[:200], source, self._now()))
        self.store.db.commit()
        return {"id": cur.lastrowid, "amount": a, "category": cat, "day": d}

    def month(self, ym: str = "") -> dict:
        ym = ym or self.clock().strftime("%Y-%m")
        rows = self.store.db.execute("SELECT category, amount FROM expenses WHERE substr(day,1,7)=?", (ym,)).fetchall()
        by = {}
        for r in rows:
            by[r["category"]] = by.get(r["category"], Decimal(0)) + Decimal(r["amount"])
        return {"month": ym, "total": sum(by.values(), Decimal(0)), "by": dict(sorted(by.items(), key=lambda kv: -kv[1])),
                "count": len(rows)}

    # ---- számlák
    def analyze(self, path: str) -> dict:
        path = os.path.expanduser((path or "").strip().strip("„”\"'"))
        if not os.path.isfile(path):
            raise FinanceError("nincs ilyen fájl (teljes útvonal kell)")
        f = parse_invoice(extract_text(path))
        return {"fields": f, "checks": check_invoice(f), "file": path}

    def register(self, path: str, add_expense: bool = False) -> dict:
        return self.store_invoice(self.analyze(path), add_expense)

    def store_invoice(self, a: dict, add_expense: bool = False) -> dict:
        """a = {fields, checks, file} – a 6.0-s ellenőrzési sor jóváhagyott (esetleg kézzel javított) mezőivel is."""
        f = a["fields"]
        if any(lv == "fail" for lv, _ in a["checks"]):
            raise FinanceError("a számla ellenőrzése hibát talált – nem veszem nyilvántartásba: " +
                               "; ".join(m for lv, m in a["checks"] if lv == "fail"))
        if f.get("number") and f.get("tax_id") and self.store.db.execute(
                "SELECT id FROM invoices WHERE number=? AND tax_id=?", (f["number"], f["tax_id"])).fetchone():
            raise FinanceError(f"ez a számla már nyilvántartásban van ({f['number']})")
        cur = self.store.db.execute(
            "INSERT INTO invoices(number,partner,tax_id,account,issued,due,net,vat,gross,file,checks,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (f.get("number"), f.get("partner"), f.get("tax_id"), f.get("account"), f.get("issued"), f.get("due"),
             str(f["net"]) if f.get("net") is not None else None, str(f["vat"]) if f.get("vat") is not None else None,
             str(f["gross"]) if f.get("gross") is not None else None, a["file"],
             json.dumps(a["checks"], ensure_ascii=False), self._now()))
        iid = cur.lastrowid
        self.store.db.commit()
        rem = None
        if f.get("due"):
            when = datetime.fromisoformat(f["due"]) - timedelta(days=1) + timedelta(hours=9)
            rem = self.store.add_event(f"Számla esedékes holnap: {f.get('partner') or ''} {f.get('number') or ''}".strip(),
                                       when, kind="reminder", has_time=True)
        exp = None
        if add_expense and f.get("gross") is not None:
            exp = self.add_expense(f["gross"], "szolgáltatás", f"számla {f.get('number') or iid}", f.get("issued") or "", "számla")
        return {"id": iid, "fields": f, "checks": a["checks"], "reminder": rem, "expense": exp}

    def invoices(self, status: str = "") -> list:
        q = "SELECT * FROM invoices" + (" WHERE status=?" if status else "") + " ORDER BY due IS NULL, due"
        return [dict(r) for r in self.store.db.execute(q, (status,) if status else ())]

    def mark_paid(self, iid: int) -> dict:
        r = self.store.db.execute("SELECT * FROM invoices WHERE id=?", (int(iid),)).fetchone()
        if not r:
            raise FinanceError(f"nincs #{iid} számla")
        self.store.db.execute("UPDATE invoices SET status='fizetve', paid=? WHERE id=?", (self._now(), int(iid)))
        self.store.db.commit()
        return dict(r)

    def due_items(self) -> list:
        """A brief (W3B.11) és a napi esedékesség-ellenőrzés forrása – modell nélkül. Összeg NINCS benne (A20)."""
        today = self.clock().date().isoformat()
        out = []
        for r in self.invoices("nyitott"):
            if r["due"] and r["due"] <= (self.clock().date() + timedelta(days=3)).isoformat():
                out.append({"id": r["id"], "partner": r["partner"] or "?", "due": r["due"], "late": r["due"] < today})
        return out


def add_tools(tb, fin: "Finance"):
    from .tools import Tool, ToolError

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except FinanceError as e:
                raise ToolError(str(e))
            except Exception as e:
                from .office import OfficeError
                if isinstance(e, (OfficeError, subprocess.SubprocessError, ValueError)):
                    raise ToolError(str(e))
                raise
        return w

    def fmt_checks(chk):
        icon = {"ok": "✓", "warn": "·", "fail": "✗"}
        return "\n".join(f"{icon[lv]} {m}" for lv, m in chk)

    def fmt_fields(f):
        lab = (("number", "számlaszám"), ("partner", "eladó"), ("tax_id", "adószám"), ("account", "bankszámla"),
               ("issued", "kelte"), ("due", "határidő"))
        lines = [f"{l}: {f[k]}" for k, l in lab if f.get(k)]
        for k, l in (("net", "nettó"), ("vat", "ÁFA"), ("gross", "bruttó")):
            if f.get(k) is not None:
                lines.append(f"{l}: {ft(f[k])}")
        return "\n".join(lines)

    def e_add(amount, category="egyéb", note="", day=""):
        r = fin.add_expense(amount, category, note, day)
        return {"text": f"Rögzítve: {ft(r['amount'])} · {r['category']} · {r['day']}"}

    def e_add_pv(amount, category="egyéb", note="", day=""):
        return f"Kiadás rögzítése (pénzügyi művelet): {amount} · {category or 'egyéb'}" + (f" · {note}" if note else "")

    def e_month(month=""):
        m = fin.month(month)
        if not m["count"]:
            return {"text": f"{m['month']}: nincs rögzített kiadás."}
        return {"text": f"{m['month']}: {ft(m['total'])} ({m['count']} tétel)\n" +
                        "\n".join(f"• {k}: {ft(v)}" for k, v in m["by"].items())}

    def i_check(path):
        a = fin.analyze(path)
        return {"text": fmt_fields(a["fields"]) + "\n\nEllenőrzés (kód):\n" + fmt_checks(a["checks"])}

    def i_reg(path, expense=0):
        r = fin.register(path, bool(int(expense or 0)))
        t = f"Nyilvántartásba vettem: #{r['id']}\n" + fmt_fields(r["fields"])
        if r["reminder"]:
            t += "\nEmlékeztető: az esedékesség előtti nap 9:00-kor."
        if r["expense"]:
            t += f"\nKiadásként is rögzítve: {ft(r['expense']['amount'])}"
        return {"text": t}

    def i_reg_pv(path, expense=0):
        try:
            a = fin.analyze(path)
        except FinanceError as e:
            return f"nem olvasható: {e}"
        return ("Számla nyilvántartásba vétele (pénzügyi művelet):\n" + fmt_fields(a["fields"]) + "\n\n" + fmt_checks(a["checks"])
                + ("\n+ kiadásként is rögzítem" if int(expense or 0) else ""))

    def i_list(status=""):
        rows = fin.invoices(status)
        if not rows:
            return {"text": "Nincs számla a nyilvántartásban."}
        return {"text": "\n".join(f"#{r['id']} {r['partner'] or '?'} · {r['number'] or '–'} · határidő {r['due'] or '?'} · "
                                  f"{ft(r['gross']) if r['gross'] else '?'} · {r['status']}" for r in rows[:30])}

    def i_paid(id):
        r = fin.mark_paid(id)
        return {"text": f"Fizetettnek jelölve: #{r['id']} {r['partner'] or ''}"}

    def i_paid_pv(id):
        r = fin.store.db.execute("SELECT partner, number, gross FROM invoices WHERE id=?", (int(id),)).fetchone()
        return f"Fizetettnek jelölöm (pénzügyi művelet): #{id} " + (f"{r['partner']} {r['number']} {ft(r['gross']) if r['gross'] else ''}" if r else "(nincs ilyen)")

    def i_due():
        rows = fin.due_items()
        if not rows:
            return {"text": "Nincs 3 napon belül esedékes vagy késedelmes számla."}
        return {"text": "\n".join(("KÉSEDELMES " if r["late"] else "") + f"#{r['id']} {r['partner']} · {r['due']}" for r in rows)}

    tb.add(Tool("kassza.add", "kiadás rögzítése (amount, category?, note?, day?) – pénzügyi művelet, jóváhagyással", "write",
                {"amount": (str, True), "category": (str, False), "note": (str, False), "day": (str, False)},
                guard(e_add), preview=e_add_pv, sensitive=True))
    tb.add(Tool("kassza.month", "havi kiadás-összesítő kategóriánként (month? ÉÉÉÉ-HH) – csak helyben", "read",
                {"month": (str, False)}, guard(e_month), sensitive=True))
    tb.add(Tool("invoice.check", "számla beolvasása és ellenőrzése kódból (path): összegek, adószám, bankszámla, határidő", "read",
                {"path": (str, True)}, guard(i_check), sensitive=True))
    tb.add(Tool("invoice.register", "számla nyilvántartásba vétele + esedékességi emlékeztető (path, expense?=1: kiadásként is)",
                "write", {"path": (str, True), "expense": (int, False)}, guard(i_reg), preview=i_reg_pv, sensitive=True))
    tb.add(Tool("invoice.list", "a számlák listája (status? nyitott/fizetve)", "read", {"status": (str, False)}, guard(i_list), sensitive=True))
    tb.add(Tool("invoice.paid", "számla fizetettnek jelölése (id) – pénzügyi művelet", "write", {"id": (int, True)},
                guard(i_paid), preview=i_paid_pv, sensitive=True))
    tb.add(Tool("invoice.due", "3 napon belül esedékes és késedelmes számlák (összeg nélkül)", "read", {}, guard(i_due), sensitive=True))
    tb.finance = fin
