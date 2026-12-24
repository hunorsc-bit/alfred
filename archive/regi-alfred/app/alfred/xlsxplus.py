"""C4 – Stark: kimutatás (xlsx.pivot) és diagram (xlsx.chart) Excel-táblázatból.

Szabályok (A17, mint a Stark többi eszközénél):
- Az eredeti fájl soha nem íródik felül: az eredmény új XLSX a Kimenet mappában.
- Csak olvassuk a forrást (képletes munkafüzetből is az eltárolt értékeket), hálózat és külső AI nincs.
- A diagram valódi, Excelben szerkeszthető DrawingML-diagram (oszlop, vonal, kör), nem kép.
"""
import csv
import io
import os
import re
import zipfile
from xml.sax.saxutils import escape

from . import office

AGGS = {"sum": "Összeg", "count": "Darab", "avg": "Átlag", "min": "Minimum", "max": "Maximum"}
KINDS = {"bar": "oszlopdiagram", "line": "vonaldiagram", "pie": "kördiagram"}
MAX_ROWS = 100_000
MAX_POINTS = 200          # ennél több kategória a diagramon olvashatatlan – a többit „Egyéb”-be vonjuk


class XlsxError(Exception):
    pass


# ------------------------------------------------------------------ beolvasás
def to_number(v):
    """Szám vagy None. Szigorú: „A-100” nem szám, „1 200,5 Ft” igen."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return v
    s = str(v).strip().replace("\u00a0", " ")
    s = re.sub(r"\s*(ft|huf|eur|usd|€|\$|%)\.?$", "", s, flags=re.I).strip()
    if re.fullmatch(r"-?\d{1,3}(?:[ .]\d{3})+(?:,\d+)?", s):
        s = s.replace(" ", "").replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d+,\d+", s):
        s = s.replace(",", ".")
    elif not re.fullmatch(r"-?\d+(?:\.\d+)?", s):
        return None
    f = float(s)
    return int(f) if f.is_integer() and abs(f) < 1e15 else f


def load_table(path: str, sheet: str = "") -> dict:
    """-> {"name", "sheet", "head": [..], "rows": [[..]..]} – az első nem üres sor a fejléc."""
    low = path.lower()
    if low.endswith(".csv"):
        with open(path, "rb") as f:
            raw = f.read(20 * 1024 * 1024)
        txt = None
        for enc in ("utf-8-sig", "cp1250"):
            try:
                txt = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if txt is None:
            raise XlsxError("a CSV kódolása ismeretlen")
        dialect = csv.Sniffer().sniff(txt[:4096], delimiters=";,\t") if txt.strip() else csv.excel
        rows, sname = [list(r) for r in csv.reader(io.StringIO(txt), dialect)], "CSV"
    elif low.endswith(".xlsx"):
        wb = office.read_xlsx(path)
        names = [s["name"] for s in wb["sheets"]]
        idx = 0
        if sheet:
            lows = [n.lower() for n in names]
            if sheet.lower() not in lows:
                raise XlsxError(f"nincs ilyen munkalap: {sheet} (van: {', '.join(names)})")
            idx = lows.index(sheet.lower())
        rows, sname = wb["sheets"][idx]["rows"], names[idx]
    else:
        raise XlsxError("csak XLSX vagy CSV táblázatból dolgozom")
    rows = [r for r in rows if any(str(c).strip() for c in r if c is not None)]
    if len(rows) < 2:
        raise XlsxError("a táblázatban nincs adat a fejléc alatt")
    if len(rows) > MAX_ROWS:
        raise XlsxError(f"túl nagy táblázat (legfeljebb {MAX_ROWS} sor)")
    head = [str(h).strip() if h is not None else "" for h in rows[0]]
    width = max(len(r) for r in rows)
    head += [""] * (width - len(head))
    head = [h or f"{office.col_letter(i)} oszlop" for i, h in enumerate(head)]
    body = [list(r) + [None] * (width - len(r)) for r in rows[1:]]
    return {"name": os.path.basename(path), "sheet": sname, "head": head, "rows": body}


def _fold(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()


def column(head: list, want: str, what: str) -> int:
    w = str(want or "").strip().strip("„”\"'()")
    if re.fullmatch(r"[A-Za-z]{1,3}", w) and _fold(w) not in [_fold(h) for h in head]:
        i = office._col_index(w.upper())
        if i < len(head):
            return i
    fw = _fold(w)
    exact = [i for i, h in enumerate(head) if _fold(h) == fw]
    if exact:
        return exact[0]
    part = [i for i, h in enumerate(head) if fw and fw in _fold(h)]
    if len(part) == 1:
        return part[0]
    raise XlsxError(f"nincs ilyen {what}: {w} (fejléc: {', '.join(head)})")


def _numeric_cols(t) -> list:
    out = []
    for i in range(len(t["head"])):
        vals = [r[i] for r in t["rows"] if r[i] not in (None, "")]
        if vals and sum(1 for v in vals if to_number(v) is not None) >= max(1, int(len(vals) * 0.8)):
            out.append(i)
    return out


def _guess(t, group="", value="", need_value=True):
    nums = _numeric_cols(t)
    gi = column(t["head"], group, "csoportosító oszlop") if group else \
        next((i for i in range(len(t["head"])) if i not in nums), None)
    if gi is None:
        raise XlsxError("nem találtam szöveges oszlopot a csoportosításhoz – mondd meg, mi szerint")
    vi = None
    if value:
        vi = column(t["head"], value, "értékoszlop")
    elif need_value:
        vi = next((i for i in nums if i != gi), None)
        if vi is None:
            raise XlsxError("nem találtam számoszlopot – mondd meg, melyiket összegezzem")
    return gi, vi


def _label(v):
    if v is None or str(v).strip() == "":
        return "(üres)"
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v).strip()


def _r(x):
    return round(x, 2) if isinstance(x, float) else x


# ------------------------------------------------------------------ kimutatás
def pivot(t: dict, group="", value="", agg="sum", cols="") -> dict:
    agg = agg if agg in AGGS else "sum"
    gi, vi = _guess(t, group, value, need_value=agg != "count")
    ci = column(t["head"], cols, "oszlopmező") if cols else None
    if ci is not None and ci in (gi, vi):
        raise XlsxError("az oszlopmező nem lehet ugyanaz, mint a sor- vagy értékmező")
    cells, keys, ckeys, skipped = {}, [], [], 0
    for r in t["rows"]:
        k = _label(r[gi])
        c = _label(r[ci]) if ci is not None else None
        if agg == "count":
            x = 1
        else:
            x = to_number(r[vi])
            if x is None:
                skipped += 1
                continue
        if k not in cells:
            cells[k] = {}
            keys.append(k)
        if c not in ckeys:
            ckeys.append(c)
        cells[k].setdefault(c, []).append(x)
        cells[k].setdefault("__all__", []).append(x)

    def red(xs):
        if not xs:
            return None
        if agg in ("sum", "count"):
            return _r(sum(xs))
        if agg == "avg":
            return _r(sum(xs) / len(xs))
        return min(xs) if agg == "min" else max(xs)

    if not keys:
        raise XlsxError("nincs összesíthető sor (az értékoszlopban nincs szám)")
    try:
        keys.sort(key=lambda k: (isinstance(k, str), k if not isinstance(k, str) else k.casefold()))
    except TypeError:
        pass
    vname = t["head"][vi] if vi is not None else "sor"
    title = f"{AGGS[agg]} – {vname}"
    if ci is None:
        head = [t["head"][gi], title]
        body = [[k, red(cells[k]["__all__"])] for k in keys]
        allx = [x for k in keys for x in cells[k]["__all__"]]
        total = ["Összesen", red(allx)]
    else:
        ckeys = [c for c in ckeys if c is not None]
        head = [t["head"][gi]] + [str(c) for c in ckeys] + ["Összesen"]
        body = [[k] + [red(cells[k].get(c, [])) for c in ckeys] + [red(cells[k]["__all__"])] for k in keys]
        allx = [x for k in keys for x in cells[k]["__all__"]]
        total = ["Összesen"] + [red([x for k in keys for x in cells[k].get(c, [])]) for c in ckeys] + [red(allx)]
    return {"head": head, "rows": body, "total": total, "group": t["head"][gi], "value": vname, "agg": agg,
            "cols": t["head"][ci] if ci is not None else "", "skipped": skipped}


# ------------------------------------------------------------------ diagram
def series(t: dict, label="", value="") -> dict:
    """Kategória → érték. Ismétlődő kategóriát összegez; MAX_POINTS fölött a maradék „Egyéb”."""
    gi, vi = _guess(t, label, value)
    sums, order, skipped = {}, [], 0
    for r in t["rows"]:
        x = to_number(r[vi])
        if x is None:
            skipped += 1
            continue
        k = str(_label(r[gi]))
        if k not in sums:
            sums[k] = 0
            order.append(k)
        sums[k] += x
    if not order:
        raise XlsxError("az értékoszlopban nincs szám")
    pts = [(k, _r(sums[k])) for k in order]
    if len(pts) > MAX_POINTS:
        top = sorted(pts, key=lambda p: -abs(p[1]))[:MAX_POINTS - 1]
        keep = {k for k, _ in top}
        pts = [p for p in pts if p[0] in keep] + [("Egyéb", _r(sum(v for k, v in pts if k not in keep)))]
    return {"label": t["head"][gi], "value": t["head"][vi], "points": pts, "skipped": skipped}


PALETTE = ("2563EB", "F97316", "16A34A", "DB2777", "7C3AED", "0891B2", "CA8A04", "DC2626", "475569", "65A30D")


def _fill(hex_):
    return f'<c:spPr><a:solidFill><a:srgbClr val="{hex_}"/></a:solidFill><a:ln><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:ln></c:spPr>'


def _chart_xml(kind: str, title: str, n: int, sheet: str) -> str:
    ref = "'" + sheet.replace("'", "''") + "'"
    cat = f"{ref}!$A$2:$A${n + 1}"
    val = f"{ref}!$B$2:$B${n + 1}"
    ser = (f'<c:ser><c:idx val="0"/><c:order val="0"/><c:tx><c:strRef><c:f>{escape(ref)}!$B$1</c:f></c:strRef></c:tx>'
           + ('<c:spPr><a:ln w="28575" cap="rnd"><a:solidFill><a:srgbClr val="2563EB"/></a:solidFill></a:ln></c:spPr>'
              '<c:marker><c:symbol val="circle"/><c:size val="6"/>' + _fill("2563EB") + '</c:marker>' if kind == "line" else
              "".join(f'<c:dPt><c:idx val="{i}"/><c:bubble3D val="0"/>{_fill(PALETTE[i % len(PALETTE)])}</c:dPt>' for i in range(n))
              if kind == "pie" else _fill("2563EB"))
           + f'<c:cat><c:strRef><c:f>{escape(cat)}</c:f></c:strRef></c:cat>'
           f'<c:val><c:numRef><c:f>{escape(val)}</c:f></c:numRef></c:val>'
           + ('<c:smooth val="0"/>' if kind == "line" else "") + '</c:ser>')
    axes = ('<c:axId val="500000001"/><c:axId val="500000002"/>')
    axdef = ('<c:catAx><c:axId val="500000001"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="0"/>'
             '<c:axPos val="b"/><c:crossAx val="500000002"/></c:catAx>'
             '<c:valAx><c:axId val="500000002"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="0"/>'
             '<c:axPos val="l"/><c:majorGridlines/><c:crossAx val="500000001"/></c:valAx>')
    if kind == "pie":
        plot = f'<c:pieChart><c:varyColors val="1"/>{ser}<c:firstSliceAng val="0"/></c:pieChart>'
    elif kind == "line":
        plot = f'<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>{ser}<c:marker val="1"/>{axes}</c:lineChart>' + axdef
    else:
        plot = (f'<c:barChart><c:barDir val="col"/><c:grouping val="clustered"/><c:varyColors val="0"/>{ser}'
                f'<c:gapWidth val="80"/>{axes}</c:barChart>' + axdef)
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><c:chart>'
            f'<c:title><c:tx><c:rich><a:bodyPr/><a:p><a:r><a:t>{escape(title)}</a:t></a:r></a:p></c:rich></c:tx>'
            '<c:overlay val="0"/></c:title><c:autoTitleDeleted val="0"/>'
            f'<c:plotArea><c:layout/>{plot}</c:plotArea>'
            + ('<c:legend><c:legendPos val="r"/><c:overlay val="0"/></c:legend>' if kind == "pie" else "")
            + '<c:plotVisOnly val="1"/></c:chart></c:chartSpace>')


DRAWING = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           '<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" '
           'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
           'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
           'xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart">'
           '<xdr:twoCellAnchor><xdr:from><xdr:col>3</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>1</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:from>'
           '<xdr:to><xdr:col>13</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>22</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:to>'
           '<xdr:graphicFrame macro=""><xdr:nvGraphicFramePr><xdr:cNvPr id="2" name="Diagram 1"/><xdr:cNvGraphicFramePr/></xdr:nvGraphicFramePr>'
           '<xdr:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></xdr:xfrm><a:graphic>'
           '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart">'
           '<c:chart r:id="rId1"/></a:graphicData></a:graphic></xdr:graphicFrame><xdr:clientData/></xdr:twoCellAnchor></xdr:wsDr>')


def write_chart_xlsx(path: str, sheet: str, head: list, points: list, kind: str, title: str) -> str:
    """Adatlap (A: kategória, B: érték) + rá horgonyzott diagram. -> path"""
    office.write_xlsx(path, [(sheet, [head] + [[k, v] for k, v in points])])
    with zipfile.ZipFile(path) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    ws = parts["xl/worksheets/sheet1.xml"].decode("utf-8")
    ws = ws.replace("<worksheet ", '<worksheet xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" ', 1)
    ws = ws.replace("</sheetData>", '</sheetData><drawing r:id="rId1"/>', 1)
    parts["xl/worksheets/sheet1.xml"] = ws.encode("utf-8")
    rel = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
    parts["xl/worksheets/_rels/sheet1.xml.rels"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="{office.NS["pr"]}"><Relationship Id="rId1" Type="{rel}drawing" '
        'Target="../drawings/drawing1.xml"/></Relationships>')
    parts["xl/drawings/drawing1.xml"] = DRAWING
    parts["xl/drawings/_rels/drawing1.xml.rels"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="{office.NS["pr"]}"><Relationship Id="rId1" Type="{rel}chart" '
        'Target="../charts/chart1.xml"/></Relationships>')
    sname = re.search(r'<sheet name="([^"]*)"', parts["xl/workbook.xml"].decode("utf-8")).group(1)
    parts["xl/charts/chart1.xml"] = _chart_xml(kind, title, len(points), _unescape(sname))
    ct = parts["[Content_Types].xml"].decode("utf-8")
    ct = ct.replace("</Types>",
                    '<Override PartName="/xl/drawings/drawing1.xml" ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/>'
                    '<Override PartName="/xl/charts/chart1.xml" ContentType="application/vnd.openxmlformats-officedocument.drawingml.chart+xml"/>'
                    "</Types>")
    parts["[Content_Types].xml"] = ct
    office._write_zip(path, parts)
    return path


def _unescape(s):
    return s.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'").replace("&amp;", "&")


# ------------------------------------------------------------------ eszközök
def _agg_word(s: str) -> str:
    f = _fold(s)
    for k, words in (("avg", ("atlag", "avg", "average")), ("count", ("darab", "count", "db", "szam")),
                     ("min", ("min", "legkisebb")), ("max", ("max", "legnagyobb")), ("sum", ("osszeg", "sum", "szumma"))):
        if any(f.startswith(w) for w in words):
            return k
    return "sum"


def _kind_word(s: str) -> str:
    f = _fold(s)
    if f.startswith(("kor", "torta", "pie")):
        return "pie"
    if f.startswith(("vonal", "line", "trend")):
        return "line"
    return "bar"


def add_tools(tb, stark):
    from .stark import StarkError
    from .tools import Tool, ToolError

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except (XlsxError, StarkError, office.OfficeError, csv.Error) as e:
                raise ToolError(str(e))
            except (zipfile.BadZipFile, KeyError) as e:
                raise ToolError(f"hibás táblázatfájl: {e}")
        return w

    def t_pivot(name, group="", value="", agg="", cols="", sheet=""):
        src = stark.resolve(name)
        t = load_table(src, sheet)
        p = pivot(t, group, value, _agg_word(agg) if agg else "sum", cols)
        rows = [p["head"]] + p["rows"] + [p["total"]]
        data = [t["head"]] + t["rows"]
        dst = office.write_xlsx(stark.out.reserve(stark._derived(src, "kimutatás", ".xlsx")),
                                [("Kimutatás", rows), ("Adatok", data)])
        top = p["rows"][:5]
        fmt = lambda v: f"{v:,}".replace(",", " ") if isinstance(v, (int, float)) else str(v)
        txt = (f"Kimutatás: {p['group']} szerint, {AGGS[p['agg']].lower()} ({p['value']})"
               + (f", oszlopok: {p['cols']}" if p["cols"] else "") + f" – {len(p['rows'])} csoport.\n"
               + "\n".join(f"• {r[0]}: {fmt(r[-1])}" for r in top)
               + (f"\n… és még {len(p['rows']) - 5}" if len(p["rows"]) > 5 else "")
               + f"\nÖsszesen: {fmt(p['total'][-1])}"
               + (f"\n{p['skipped']} sort kihagytam (nem szám az értékoszlopban)." if p["skipped"] else "")
               + f"\nÚj fájl: {dst} (az eredeti változatlan)")
        return {"text": txt, "file": dst}

    def t_chart(name, label="", value="", kind="", sheet=""):
        src = stark.resolve(name)
        t = load_table(src, sheet)
        s = series(t, label, value)
        k = _kind_word(kind) if kind else "bar"
        title = f"{s['value']} {s['label']} szerint"
        dst = write_chart_xlsx(stark.out.reserve(stark._derived(src, KINDS[k], ".xlsx")), "Diagram",
                               [s["label"], s["value"]], s["points"], k, title)
        txt = (f"{KINDS[k].capitalize()}: {title} – {len(s['points'])} kategória."
               + (f"\n{s['skipped']} sort kihagytam (nem szám)." if s["skipped"] else "")
               + f"\nÚj fájl: {dst} – Excelben szerkeszthető diagrammal (az eredeti változatlan).")
        return {"text": txt, "file": dst}

    tb.add(Tool("xlsx.pivot", "kimutatás (pivot) XLSX/CSV-ből új fájlba: csoportosítás és összeg/darab/átlag/min/max "
                "(name, group?, value?, agg?: összeg|darab|átlag|min|max, cols?, sheet?)", "write",
                {"name": (str, True), "group": (str, False), "value": (str, False), "agg": (str, False),
                 "cols": (str, False), "sheet": (str, False)}, guard(t_pivot), sensitive=True))
    tb.add(Tool("xlsx.chart", "diagram XLSX/CSV-ből új Excel-fájlba – oszlop, vonal vagy kör, szerkeszthető "
                "(name, label?, value?, kind?: oszlop|vonal|kör, sheet?)", "write",
                {"name": (str, True), "label": (str, False), "value": (str, False), "kind": (str, False),
                 "sheet": (str, False)}, guard(t_chart), sensitive=True))
