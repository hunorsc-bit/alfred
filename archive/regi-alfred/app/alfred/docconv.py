"""Dokumentum-átalakító és táblázat-eszközök (W11, a markitdown/docling mintájára, helyben).

- PDF / DOCX / XLSX / PPTX / CSV / TXT → tiszta szöveg + táblázatok. A PDF-hez a pdfminer.six kell (MIT; a Windows-
  csomagban az app/_vendor mappában). Szkennelt (képként mentett) PDF-ből nem olvas szöveget – ezt meg is mondja.
- A kimenet IDEGEN TARTALOM: a modell csak karanténban (eszköz nélkül) dolgozhat vele; számot a kód számol.
- Táblázat-eszközök: PDF-táblázat → XLSX, két árlista összevetése (tételenként % eltérés), több Excel összefűzése.
"""
import csv
import glob
import io
import os
import re
import sys
import zipfile
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from xml.etree import ElementTree as ET

from . import office

MAX_BYTES = 40 * 1024 * 1024
MAX_PAGES = 80
EXTS = (".pdf", ".docx", ".xlsx", ".pptx", ".csv", ".txt", ".md")


class ConvError(Exception):
    pass


def _pdfminer():
    try:
        import pdfminer  # noqa: F401
    except ImportError:
        vendor = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_vendor")
        if os.path.isdir(vendor) and vendor not in sys.path:
            sys.path.insert(0, vendor)
    try:
        from pdfminer.high_level import extract_pages
        from pdfminer.layout import LAParams, LTTextContainer, LTTextLine, LTChar
        return extract_pages, LAParams, LTTextContainer, LTTextLine, LTChar
    except ImportError:
        return None


def pdf_text(path: str, max_pages: int = MAX_PAGES) -> str:
    """PDF → szöveg. Ha van pdftotext (Linuxon jellemzően), azt használja (megtartja az elrendezést); különben – a
    Windows-gépen ez a szokásos – a beépített pdfminer.six-et. -> szöveg, hibánál ConvError."""
    import shutil
    import subprocess
    exe = shutil.which("pdftotext")
    if exe:
        try:
            r = subprocess.run([exe, "-layout", "-q", path, "-"], capture_output=True, timeout=30)
            if r.returncode == 0 and r.stdout.strip():
                return r.stdout.decode("utf-8", "replace")
        except (OSError, subprocess.SubprocessError):
            pass                                       # → pdfminer
    if _pdfminer() is None:
        raise ConvError("PDF olvasásához a pdfminer.six (app\\_vendor) vagy a pdftotext kell")
    try:
        return read_pdf(path, max_pages)["text"]
    except ConvError:
        raise
    except Exception:
        raise ConvError("a PDF nem olvasható (sérült vagy jelszóval védett)")


def pdf_available() -> bool:
    return _pdfminer() is not None


def _check(path: str) -> str:
    path = os.path.expanduser(str(path or "").strip().strip("„”\"'"))
    if not os.path.isfile(path):
        raise ConvError("nincs ilyen fájl (teljes útvonal kell)")
    if os.path.getsize(path) > MAX_BYTES:
        raise ConvError("a fájl túl nagy (legfeljebb 40 MB)")
    if not path.lower().endswith(EXTS):
        raise ConvError("ezt a formátumot nem ismerem (PDF, DOCX, XLSX, PPTX, CSV, TXT)")
    return path


def _segments(line, LTChar):
    """Egy PDF-sor szövegdarabokra bontása a nagy vízszintes hézagoknál -> [(x0, szöveg)]"""
    chars = [c for c in line if isinstance(c, LTChar)]
    if not chars:
        t = line.get_text().strip()
        return [(line.x0, t)] if t else []
    widths = sorted(c.width for c in chars if c.get_text().strip()) or [4]
    gap = max(2.5 * widths[len(widths) // 2], 6)
    segs, cur, x0, last = [], "", chars[0].x0, None
    for c in chars:
        if last is not None and c.x0 - last > gap and cur.strip():
            segs.append((x0, cur.strip()))
            cur, x0 = "", c.x0
        cur += c.get_text()
        last = c.x1
    if cur.strip():
        segs.append((x0, cur.strip()))
    return segs


def read_pdf(path: str, max_pages: int = MAX_PAGES) -> dict:
    lib = _pdfminer()
    if lib is None:
        raise ConvError("a PDF-olvasó (pdfminer.six) nincs telepítve")
    extract_pages, LAParams, LTTextContainer, LTTextLine, LTChar = lib
    pages, tables = [], []
    try:
        for pno, page in enumerate(extract_pages(path, laparams=LAParams(line_margin=0.3), maxpages=max_pages), 1):
            rows = []                               # (y, [(x, szöveg)])
            for el in page:
                if isinstance(el, LTTextContainer):
                    for line in el:
                        if isinstance(line, LTTextLine):
                            segs = _segments(line, LTChar)
                            if segs:
                                rows.append((round(line.y0, 0), segs))
            rows.sort(key=lambda r: -r[0])
            merged = []                             # azonos magasságú sorok összevonása (oszlopok külön dobozban)
            for y, segs in rows:
                if merged and abs(merged[-1][0] - y) <= 3:
                    merged[-1][1].extend(segs)
                else:
                    merged.append([y, list(segs)])
            lines, block = [], []
            for y, segs in merged:
                segs.sort(key=lambda s: s[0])
                lines.append("  ".join(s for _, s in segs))
                if len(segs) >= 3:
                    block.append([s for _, s in segs])
                else:
                    if len(block) >= 2:
                        tables.append({"page": pno, "rows": block})
                    block = []
            if len(block) >= 2:
                tables.append({"page": pno, "rows": block})
            pages.append("\n".join(lines))
    except ConvError:
        raise
    except Exception as e:
        raise ConvError(f"a PDF nem olvasható ({type(e).__name__}) – lehet jelszavas vagy sérült")
    text = "\n\n".join(pages).strip()
    if not text:
        raise ConvError("a PDF-ben nincs kiolvasható szöveg (valószínűleg szkennelt kép – szövegfelismerés nincs)")
    return {"text": text, "tables": tables, "pages": len(pages), "page_texts": pages}


def read_pptx(path: str) -> dict:
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        raise ConvError("nem PPTX")
    with z:
        names = sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                       key=lambda n: int(re.search(r"(\d+)", n.split("/")[-1]).group(1)))
        out = []
        for i, n in enumerate(names, 1):
            root = ET.fromstring(z.read(n))
            texts = [t.text for t in root.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}t") if t.text]
            out.append(f"## {i}. dia\n" + "\n".join(texts))
    return {"text": "\n\n".join(out), "tables": [], "pages": len(names)}


def read_csv(path: str) -> list:
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "cp1250", "latin-1"):
        try:
            s = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    dialect = csv.Sniffer().sniff(s[:4000], delimiters=";,\t") if s.strip() else csv.excel
    return [r for r in csv.reader(io.StringIO(s), dialect) if any(c.strip() for c in r)]


def convert(path: str, max_pages: int = MAX_PAGES) -> dict:
    """-> {"name", "kind", "text", "tables": [{"page"|"sheet", "rows"}], "pages"}"""
    path = _check(path)
    low = path.lower()
    name = os.path.basename(path)
    if low.endswith(".pdf"):
        r = read_pdf(path, max_pages)
        kind = "PDF"
    elif low.endswith(".docx"):
        d = office.read_docx(path)
        r = {"text": "\n".join(d["paragraphs"]), "tables": [{"page": 1, "rows": t} for t in d["tables"]], "pages": 1}
        kind = "Word"
    elif low.endswith(".xlsx"):
        tabs = [{"sheet": s["name"], "rows": [["" if c is None else c for c in row] for row in s["rows"]]}
                for s in office.read_xlsx(path)["sheets"]]
        r = {"text": "\n\n".join(f"## {t['sheet']}\n" + "\n".join(" | ".join(str(c) for c in row) for row in t["rows"][:400])
                                 for t in tabs), "tables": tabs, "pages": len(tabs)}
        kind = "Excel"
    elif low.endswith(".pptx"):
        r, kind = read_pptx(path), "PowerPoint"
    elif low.endswith(".csv"):
        rows = read_csv(path)
        r = {"text": "\n".join(" | ".join(row) for row in rows[:400]), "tables": [{"sheet": "CSV", "rows": rows}], "pages": 1}
        kind = "CSV"
    else:
        r = {"text": open(path, encoding="utf-8", errors="replace").read(), "tables": [], "pages": 1}
        kind = "szöveg"
    r.update(name=name, kind=kind)
    return r


def to_markdown(doc: dict, max_chars=12000) -> str:
    parts = [f"# {doc['name']} ({doc['kind']}, {doc['pages']} oldal/lap)", doc["text"][:max_chars]]
    for i, t in enumerate(doc["tables"][:5], 1):
        rows = t["rows"][:40]
        if not rows:
            continue
        w = max(len(r) for r in rows)
        rows = [[str(c) for c in r] + [""] * (w - len(r)) for r in rows]
        parts.append(f"\n**{i}. táblázat**\n| " + " | ".join(rows[0]) + " |\n|" + "---|" * w + "\n" +
                     "\n".join("| " + " | ".join(r) + " |" for r in rows[1:]))
    return "\n\n".join(parts)


# ------------------------------------------------------------------ árlisták
HEAD = {
    "code": ("kód", "kod", "cikkszám", "cikkszam", "code", "sku", "azonosító", "item no", "part no", "art.nr", "termékkód"),
    "name": ("megnevezés", "megnevezes", "név", "nev", "termék", "termek", "description", "name", "item", "leírás"),
    "price": ("nettó ár", "netto ar", "egységár", "egysegar", "nettó egységár", "ár", "ar", "price", "unit price",
              "net price", "nettó", "netto"),
    "unit": ("egység", "egyseg", "me", "mértékegység", "unit", "uom"),
    "currency": ("pénznem", "penznem", "deviza", "currency", "curr"),
}


def num(x):
    if isinstance(x, (int, float)):
        return Decimal(str(x))
    s = re.sub(r"[^\d,.\-]", "", str(x or ""))
    if not s:
        return None
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", s):
        s = s.replace(".", "")
    if s.count(",") == 1 and s.count(".") == 0:
        s = s.replace(",", ".")
    elif s.count(",") and s.count("."):
        s = s.replace(",", "")
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def _header(rows):
    for hi, row in enumerate(rows[:10]):
        cols = {}
        for ci, c in enumerate(row):
            k = str(c or "").strip().lower()
            for key, names in HEAD.items():
                if key not in cols and any(k == n or (len(n) > 3 and n in k) for n in names):
                    cols[key] = ci
                    break
        if "price" in cols and ("code" in cols or "name" in cols):
            return hi, cols
    return None, None


def table_rows(path: str) -> list:
    d = convert(path)
    if d["tables"]:
        best = max(d["tables"], key=lambda t: len(t["rows"]))
        hi, cols = _header(best["rows"])
        if cols is None:
            for t in d["tables"]:                    # PDF: oldalanként külön blokk – a fejléces darabbal kezdünk
                hi, cols = _header(t["rows"])
                if cols is not None:
                    rows = t["rows"] + [r for t2 in d["tables"] if t2 is not t for r in t2["rows"]]
                    return _items(rows, hi, cols)
            raise ConvError("nem találok ár-oszlopot (fejléc: kód/megnevezés + ár)")
        return _items(best["rows"], hi, cols)
    raise ConvError("nincs táblázat a fájlban")


def _norm(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()


def _items(rows, hi, cols) -> list:
    out = []
    for row in rows[hi + 1:]:
        get = lambda k: (row[cols[k]] if k in cols and cols[k] < len(row) else "")
        price = num(get("price"))
        code, name = str(get("code") or "").strip(), str(get("name") or "").strip()
        if price is None or not (code or name):
            continue
        out.append({"code": code, "name": name, "price": price, "unit": str(get("unit") or "").strip(),
                    "currency": str(get("currency") or "").strip().upper()})
    if not out:
        raise ConvError("a táblázatban nincs értelmezhető ártétel")
    return out


def compare_pricelists(old_path: str, new_path: str) -> dict:
    old, new = table_rows(old_path), table_rows(new_path)
    def key(it):
        return ("c", _norm(it["code"])) if it["code"] else ("n", _norm(it["name"]))
    old_by = {key(i): i for i in old}
    old_by_name = {_norm(i["name"]): i for i in old if i["name"]}
    rows, seen = [], set()
    for it in new:
        o = old_by.get(key(it)) or (old_by_name.get(_norm(it["name"])) if it["name"] else None)
        if o is None:
            rows.append({"code": it["code"], "name": it["name"], "old": None, "new": it["price"], "pct": None, "state": "új tétel"})
            continue
        seen.add(id(o))
        pct = ((it["price"] - o["price"]) / o["price"] * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP) if o["price"] else None
        state = "változatlan" if pct == 0 else ("drágult" if pct and pct > 0 else "olcsóbb")
        rows.append({"code": it["code"] or o["code"], "name": it["name"] or o["name"], "old": o["price"], "new": it["price"],
                     "pct": pct, "state": state})
    for o in old:
        if id(o) not in seen:
            rows.append({"code": o["code"], "name": o["name"], "old": o["price"], "new": None, "pct": None, "state": "kikerült"})
    changed = [r for r in rows if r["pct"] is not None]
    avg = (sum(r["pct"] for r in changed) / len(changed)).quantize(Decimal("0.1")) if changed else Decimal(0)
    return {"rows": rows, "avg": avg, "up": sum(1 for r in rows if r["state"] == "drágult"),
            "down": sum(1 for r in rows if r["state"] == "olcsóbb"), "new": sum(1 for r in rows if r["state"] == "új tétel"),
            "gone": sum(1 for r in rows if r["state"] == "kikerült")}


def merge_excels(paths: list) -> list:
    """Több XLSX/CSV összefűzése egy táblába: az első fejléc szerint, + „Forrás” oszlop. -> sorok"""
    header, out = None, []
    for p in paths:
        d = convert(p)
        for t in d["tables"]:
            rows = [r for r in t["rows"] if any(str(c).strip() for c in r)]
            if not rows:
                continue
            h = [str(c).strip() for c in rows[0]]
            if header is None:
                header = h
                out.append(header + ["Forrás"])
            idx = [h.index(c) if c in h else None for c in header]
            for r in rows[1:]:
                out.append([(r[i] if i is not None and i < len(r) else "") for i in idx] + [f"{d['name']}" + (f" / {t.get('sheet')}" if t.get("sheet") else "")])
    if not out:
        raise ConvError("nincs összefűzhető táblázat")
    return out


def expand(paths) -> list:
    items = [p.strip().strip("„”\"'") for p in re.split(r"[;\n]|,\s(?=[A-Za-z]:\\|/|~)", str(paths or "")) if p.strip()]
    out = []
    for p in items:
        p = os.path.expanduser(p)
        if os.path.isdir(p):
            out += sorted(f for f in glob.glob(os.path.join(p, "*")) if f.lower().endswith((".xlsx", ".csv")))
        elif any(ch in p for ch in "*?"):
            out += sorted(glob.glob(p))
        else:
            out.append(p)
    if not out:
        raise ConvError("adj meg fájlokat vagy egy mappát")
    if len(out) > 200:
        raise ConvError("legfeljebb 200 fájl fűzhető össze egyszerre")
    return out


def add_tools(tb, output):
    from .tools import Tool, ToolError

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except (ConvError, office.OfficeError) as e:
                raise ToolError(str(e))
        return w

    def t_convert(path):
        d = convert(path)
        return {"text": to_markdown(d), "doc": {"name": d["name"], "kind": d["kind"], "tables": len(d["tables"])}}

    def t_pdf_table(path):
        d = convert(path)
        if not d["tables"]:
            raise ConvError("nem találtam táblázatot a fájlban")
        dst = output.reserve(os.path.splitext(d["name"])[0] + " – táblázatok.xlsx")
        sheets = [(f"{i}. tábla" + (f" ({t.get('page')}. o.)" if t.get("page") else ""), t["rows"]) for i, t in enumerate(d["tables"][:30], 1)]
        office.write_xlsx(dst, sheets)
        return {"text": f"{len(sheets)} táblázatot mentettem: {dst}\n(Ellenőrizd: a PDF-táblázat felismerése közelítő, az összevont cellák elcsúszhatnak.)",
                "file": dst}

    def t_compare(old, new):
        r = compare_pricelists(old, new)
        f = lambda d: "" if d is None else float(d)
        dst = output.reserve("Árlista-összevetés.xlsx")
        office.write_xlsx(dst, [("Összevetés", [["Kód", "Megnevezés", "Régi ár", "Új ár", "Változás %", "Állapot"]] +
                                 [[x["code"], x["name"], f(x["old"]), f(x["new"]), f(x["pct"]), x["state"]] for x in r["rows"]])])
        top = sorted((x for x in r["rows"] if x["pct"] is not None and x["pct"] > 0), key=lambda x: -x["pct"])[:5]
        txt = (f"Átlagos változás: {'+' if r['avg'] >= 0 else ''}{r['avg']}% · drágult {r['up']}, olcsóbb {r['down']}, "
               f"új {r['new']}, kikerült {r['gone']} tétel.")
        if top:
            txt += "\nLegnagyobb emelések: " + "; ".join(f"{x['code'] or x['name']} +{x['pct']}%" for x in top)
        return {"text": txt + f"\nRészletek: {dst}", "file": dst}

    def t_merge(paths):
        files = expand(paths)
        rows = merge_excels(files)
        dst = output.reserve("Összefűzött táblázat.xlsx")
        office.write_xlsx(dst, [("Összefűzve", rows)])
        return {"text": f"{len(files)} fájl, {len(rows) - 1} sor összefűzve: {dst}", "file": dst}

    tb.add(Tool("doc.convert", "PDF/Word/Excel/PowerPoint/CSV átalakítása tiszta szöveggé és táblázattá (path)", "read",
                {"path": (str, True)}, guard(t_convert), untrusted_output=True, sensitive=True))
    tb.add(Tool("pdf.table", "táblázatok kinyerése PDF-ből (vagy Wordből) Excelbe a Kimenet mappába (path)", "write",
                {"path": (str, True)}, guard(t_pdf_table)))
    tb.add(Tool("pricelist.compare", "két árlista összevetése tételenként (old, new: xlsx/csv/pdf) – % változás, Excel-jelentés", "write",
                {"old": (str, True), "new": (str, True)}, guard(t_compare), sensitive=True))
    tb.add(Tool("excel.merge", "több Excel/CSV összefűzése egy táblába (paths: fájlok ;-vel vagy egy mappa)", "write",
                {"paths": (str, True)}, guard(t_merge)))
