"""Körlevél („6 ötlet”, a videó „Cold email machine” pontjának biztonságos változata) – Pepper.

Címlista (xlsx/csv, első sor fejléc) + sablon ({Név}, {Cég} … mezőkkel) → személyre szabott piszkozatok, MODELL NÉLKÜL
(nincs kitalált tény, kiszámítható). A piszkozatok a meglévő küldési sorba kerülnek: mindegyik külön, „küldd el” +
jóváhagyás (teljes szöveggel) – automatikus vagy tömeges küldés nincs. Legfeljebb 50 címzett egyszerre.
A címlistát nem tárolja, nem küldi tovább; a hiányos sorokat kihagyja és megnevezi.
"""
import csv
import io
import os
import re

from .office import read_xlsx
from .text import fold

MAX_ROWS = 50
EMAIL = re.compile(r"^[\w.+'-]+@[\w-]+(?:\.[\w-]+)+$")
FIELD = re.compile(r"\{([^{}\n]{1,40})\}")


class MergeError(Exception):
    pass


def _key(s) -> str:
    return re.sub(r"[^a-z0-9]", "", fold(str(s or "").lower()))


def load_rows(path: str) -> tuple:
    """-> (fejlécek, [sor-dict]) – a dict kulcsa az eredeti fejléc."""
    p = os.path.abspath(os.path.expanduser(str(path or "").strip().strip("„”\"'")))
    if not os.path.isfile(p):
        raise MergeError("nincs ilyen fájl (teljes útvonal kell)")
    if p.lower().endswith(".xlsx"):
        sh = read_xlsx(p)["sheets"]
        rows = [["" if c is None else str(c) for c in r] for r in (sh[0]["rows"] if sh else [])]
    elif p.lower().endswith((".csv", ".txt")):
        with open(p, "rb") as fh:
            raw = fh.read()
        s = next((raw.decode(e) for e in ("utf-8-sig", "cp1250", "latin-1") if _dec_ok(raw, e)), "")
        try:
            d = csv.Sniffer().sniff(s[:4000], delimiters=";,\t")
        except csv.Error:
            d = csv.excel
        rows = list(csv.reader(io.StringIO(s), d))
    else:
        raise MergeError("a címlista xlsx vagy csv legyen")
    rows = [r for r in rows if any(str(c).strip() for c in r)]
    if len(rows) < 2:
        raise MergeError("a címlistában nincs adat (első sor: fejléc, alatta a címzettek)")
    head = [str(h).strip() or f"Oszlop{i + 1}" for i, h in enumerate(rows[0])]
    return head, [{h: (str(r[i]).strip() if i < len(r) else "") for i, h in enumerate(head)} for r in rows[1:]]


def _dec_ok(raw, enc) -> bool:
    try:
        raw.decode(enc)
        return True
    except UnicodeDecodeError:
        return False


def email_column(head: list, rows: list) -> str:
    for h in head:
        if _key(h) in ("email", "emailcim", "cim", "mail", "levelcim", "emailaddress"):
            return h
    for h in head:                                   # amelyik oszlopban többnyire e-mail-cím van
        vals = [r[h] for r in rows[:20] if r[h]]
        if vals and sum(bool(EMAIL.match(v)) for v in vals) >= max(1, len(vals) // 2):
            return h
    raise MergeError("nem találom az e-mail-cím oszlopát (fejléc: „Email”)")


def render(tpl: str, row: dict) -> tuple:
    """-> (szöveg, hiányzó mezők)."""
    by = {_key(k): v for k, v in row.items()}
    missing = []

    def sub(m):
        k = _key(m.group(1))
        if k not in by:
            raise MergeError(f"a sablon {{{m.group(1)}}} mezője nincs a címlista fejlécében ({', '.join(row)})")
        if not by[k]:
            missing.append(m.group(1))
        return by[k]
    return FIELD.sub(sub, tpl), missing


def prepare(path: str, subject: str, body: str) -> dict:
    subject, body = " ".join(str(subject or "").split())[:200], str(body or "").strip()[:1900]
    if not subject or not body:
        raise MergeError("kell tárgy és szöveg (a szövegben mezők: {Név}, {Cég} …)")
    head, rows = load_rows(path)
    col = email_column(head, rows)
    out, skipped, seen = [], [], set()
    for i, r in enumerate(rows, 2):
        to = r[col].strip()
        if not EMAIL.match(to):
            skipped.append(f"{i}. sor: nincs érvényes e-mail-cím")
            continue
        if to.lower() in seen:
            skipped.append(f"{i}. sor: ismétlődő cím ({to})")
            continue
        s, m1 = render(subject, r)
        b, m2 = render(body, r)
        if m1 or m2:
            skipped.append(f"{i}. sor ({to}): üres mező – {', '.join(sorted(set(m1 + m2)))}")
            continue
        seen.add(to.lower())
        out.append({"to": to, "subject": s, "body": b})
    if len(out) > MAX_ROWS:
        skipped.append(f"{len(out) - MAX_ROWS} címzett kimaradt (egyszerre legfeljebb {MAX_ROWS})")
        out = out[:MAX_ROWS]
    return {"letters": out, "skipped": skipped, "column": col}


def add_tools(tb):
    from .tools import Tool, ToolError

    def t_prepare(path, subject, body):
        try:
            r = prepare(path, subject, body)
        except MergeError as e:
            raise ToolError(str(e))
        except (OSError, ValueError) as e:
            raise ToolError(f"a címlista nem olvasható ({type(e).__name__})")
        ls = r["letters"]
        if not ls:
            raise ToolError("egyetlen levél sem készült el:\n" + "\n".join(r["skipped"][:10]))
        prev = "\n\n".join(f"{i}. {m['to']} – {m['subject']}\n{m['body'][:300]}" for i, m in enumerate(ls[:3], 1))
        txt = (f"Körlevél: {len(ls)} piszkozat kész (e-mail oszlop: {r['column']}). Még semmi nem ment el.\n\n{prev}"
               + (f"\n\n… és még {len(ls) - 3}." if len(ls) > 3 else "")
               + ("\n\nKihagyva:\n" + "\n".join(r["skipped"][:10]) if r["skipped"] else "")
               + "\n\nFigyelem: reklámlevelet csak annak küldj, aki hozzájárult (Grt.); üzleti megkeresésnél is legyen leiratkozási mondat.")
        return {"text": txt, "send": ls}

    tb.add(Tool("mailmerge.prepare", "körlevél: címlista (xlsx/csv) + sablon ({Név} mezőkkel) → piszkozatok a küldési sorba; "
                "küldés egyenként, jóváhagyással (path, subject, body)", "read",
                {"path": (str, True), "subject": (str, True), "body": (str, True)}, t_prepare, sensitive=True))
