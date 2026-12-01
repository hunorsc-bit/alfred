"""Irodai fájlmotor (W3B.1, A17) – csak szabványos könyvtár, közös szolgáltatás (nem ügynök).

- Olvasás: teljes XLSX (munkalapok, cellák, számok, logikai értékek, képletek jelölve), DOCX (bekezdések + táblázatok).
- Írás: egyszerű, szabványos XLSX és DOCX (Office/LibreOffice nyitja; Office-ban kipróbálni a felhasználó tudja).
- Kimenet: a `Kimenet` mappába, verziózott névvel – meglévő fájlt SOHA nem ír felül (O_EXCL), eredetit sem módosít.
- Védelem: zip-bomba korlát (tag- és összméret, tömörítési arány), DOCTYPE/ENTITY tiltva (XML-bomba ellen),
  útvonal-kijárás (`..`) a zip-tagokban tiltva.
"""
import os
import re
import zipfile
from datetime import datetime
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

MAX_MEMBER = 25 * 1024 * 1024
MAX_TOTAL = 80 * 1024 * 1024
MAX_RATIO = 200
NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "pr": "http://schemas.openxmlformats.org/package/2006/relationships",
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
}


class OfficeError(Exception):
    pass


# ------------------------------------------------------------------ biztonságos zip
class _Zip:
    def __init__(self, path: str):
        try:
            self.z = zipfile.ZipFile(path)
        except (zipfile.BadZipFile, OSError) as e:
            raise OfficeError(f"nem olvasható irodai fájl: {e}")
        total = 0
        for i in self.z.infolist():
            if i.filename.startswith(("/", "\\")) or ".." in i.filename.replace("\\", "/").split("/"):
                raise OfficeError("gyanús útvonal a fájlban")
            if i.file_size > MAX_MEMBER:
                raise OfficeError("egy belső rész túl nagy (zip-bomba elleni korlát)")
            if i.compress_size and i.file_size / max(i.compress_size, 1) > MAX_RATIO and i.file_size > 1024 * 1024:
                raise OfficeError("gyanúsan nagy tömörítési arány (zip-bomba gyanú)")
            total += i.file_size
        if total > MAX_TOTAL:
            raise OfficeError("a fájl kicsomagolva túl nagy")

    def has(self, name):
        try:
            self.z.getinfo(name)
            return True
        except KeyError:
            return False

    def xml(self, name):
        try:
            data = self.z.read(name)
        except KeyError:
            return None
        head = data[:4096].upper()
        if b"<!DOCTYPE" in head or b"<!ENTITY" in data.upper():
            raise OfficeError("tiltott XML-szerkezet (DOCTYPE/ENTITY)")
        try:
            return ET.fromstring(data)
        except ET.ParseError as e:
            raise OfficeError(f"hibás XML a fájlban: {e}")

    def close(self):
        self.z.close()


# ------------------------------------------------------------------ XLSX olvasás
def _col_index(ref: str) -> int:
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group(0):
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def col_letter(i: int) -> str:
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def _num(v: str):
    try:
        f = float(v)
    except ValueError:
        return v
    return int(f) if f.is_integer() and abs(f) < 1e15 else f


def read_xlsx(path: str) -> dict:
    """-> {"sheets": [{"name", "rows": [[érték…]], "formulas": [cellahivatkozás…]}]}"""
    z = _Zip(path)
    try:
        wb = z.xml("xl/workbook.xml")
        if wb is None:
            raise OfficeError("nem XLSX (hiányzik a xl/workbook.xml)")
        rels = z.xml("xl/_rels/workbook.xml.rels")
        target = {}
        if rels is not None:
            for r in rels.findall("pr:Relationship", NS):
                t = r.get("Target", "")
                target[r.get("Id")] = t.lstrip("/") if t.startswith("/") else "xl/" + t
        shared = []
        ss = z.xml("xl/sharedStrings.xml")
        if ss is not None:
            for si in ss.findall("m:si", NS):
                shared.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
        out = []
        for i, sh in enumerate(wb.findall("m:sheets/m:sheet", NS)):
            name = sh.get("name") or f"Munka{i + 1}"
            rid = sh.get("{%s}id" % NS["r"])
            part = target.get(rid) or f"xl/worksheets/sheet{i + 1}.xml"
            ws = z.xml(part)
            rows, formulas = [], []
            if ws is not None:
                for row in ws.findall("m:sheetData/m:row", NS):
                    r_idx = int(row.get("r", len(rows) + 1)) - 1
                    while len(rows) <= r_idx:
                        rows.append([])
                    cur = rows[r_idx]
                    for c in row.findall("m:c", NS):
                        ref = c.get("r") or (col_letter(len(cur)) + str(r_idx + 1))
                        ci = _col_index(ref)
                        t = c.get("t")
                        v = c.find("m:v", NS)
                        f = c.find("m:f", NS)
                        if f is not None:
                            formulas.append(ref)
                        if t == "s" and v is not None:
                            val = shared[int(v.text)] if v.text and int(v.text) < len(shared) else ""
                        elif t == "inlineStr":
                            val = "".join(x.text or "" for x in c.iter("{%s}t" % NS["m"]))
                        elif t == "b" and v is not None:
                            val = v.text == "1"
                        elif t in ("str", "e") and v is not None:
                            val = v.text or ""
                        elif v is not None and v.text is not None:
                            val = _num(v.text)
                        else:
                            val = None
                        while len(cur) <= ci:
                            cur.append(None)
                        cur[ci] = val
            out.append({"name": name, "rows": rows, "formulas": formulas})
        return {"sheets": out}
    finally:
        z.close()


# ------------------------------------------------------------------ DOCX olvasás
def read_docx(path: str) -> dict:
    """-> {"paragraphs": [szöveg…], "tables": [[[cella…]…]…]} (a táblázatok bekezdései nem ismétlődnek a listában)"""
    z = _Zip(path)
    try:
        doc = z.xml("word/document.xml")
        if doc is None:
            raise OfficeError("nem DOCX (hiányzik a word/document.xml)")
        body = doc.find("w:body", NS)
        paras, tables = [], []
        W = "{%s}" % NS["w"]

        def ptext(p):
            parts = []
            for el in p.iter():
                if el.tag == W + "t":
                    parts.append(el.text or "")
                elif el.tag == W + "tab":
                    parts.append("\t")
                elif el.tag in (W + "br", W + "cr"):
                    parts.append("\n")
            return "".join(parts)

        for el in list(body) if body is not None else []:
            if el.tag == W + "p":
                paras.append(ptext(el))
            elif el.tag == W + "tbl":
                tbl = []
                for tr in el.findall("w:tr", NS):
                    tbl.append(["\n".join(ptext(p) for p in tc.findall("w:p", NS)) for tc in tr.findall("w:tc", NS)])
                tables.append(tbl)
        return {"paragraphs": paras, "tables": tables}
    finally:
        z.close()


# ------------------------------------------------------------------ kimenet (verziózott, felülírás nélkül)
_BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def safe_name(name: str) -> str:
    n = _BAD.sub("_", (name or "").strip()).strip(" .")
    return n[:120] or "dokumentum"


class Output:
    def __init__(self, root: str):
        self.root = root

    def reserve(self, name: str) -> str:
        """Szabad fájlnév foglalása (O_EXCL): „ajánlat.docx” → „ajánlat (2).docx” … -> teljes útvonal (üres fájl)."""
        os.makedirs(self.root, exist_ok=True)
        base, ext = os.path.splitext(safe_name(name))
        for i in range(1, 1000):
            cand = os.path.join(self.root, f"{base}{'' if i == 1 else f' ({i})'}{ext}")
            try:
                fd = os.open(cand, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                os.close(fd)
                return cand
            except FileExistsError:
                continue
        raise OfficeError("nincs szabad fájlnév a Kimenet mappában")

    def list(self) -> list:
        try:
            return sorted((f for f in os.listdir(self.root) if not f.startswith(".")),
                          key=lambda f: os.path.getmtime(os.path.join(self.root, f)), reverse=True)
        except OSError:
            return []


def _write_zip(path: str, parts: dict):
    tmp = path + ".part"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(name, data)
    os.replace(tmp, path)


# ------------------------------------------------------------------ XLSX írás
def write_xlsx(path: str, sheets: list) -> str:
    """sheets: [(név, [[érték…]…])] – szám marad szám, minden más szöveg (inline string). -> path"""
    if not sheets:
        raise OfficeError("nincs munkalap")
    ct_sheets, wb_sheets, rels, parts = [], [], [], {}
    for i, (name, rows) in enumerate(sheets, start=1):
        xml_rows = []
        for r, row in enumerate(rows, start=1):
            cells = []
            for c, val in enumerate(row):
                ref = f"{col_letter(c)}{r}"
                if val is None:
                    continue
                if isinstance(val, bool):
                    cells.append(f'<c r="{ref}" t="b"><v>{int(val)}</v></c>')
                elif isinstance(val, (int, float)):
                    cells.append(f'<c r="{ref}"><v>{val}</v></c>')
                else:
                    cells.append(f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{escape(str(val))}</t></is></c>')
            xml_rows.append(f'<row r="{r}">{"".join(cells)}</row>')
        parts[f"xl/worksheets/sheet{i}.xml"] = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<worksheet xmlns="{NS["m"]}"><sheetData>{"".join(xml_rows)}</sheetData></worksheet>')
        ct_sheets.append(f'<Override PartName="/xl/worksheets/sheet{i}.xml" '
                         'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
        wb_sheets.append(f'<sheet name="{escape(safe_name(name)[:31])}" sheetId="{i}" r:id="rId{i}"/>')
        rels.append(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
                    f'Target="worksheets/sheet{i}.xml"/>')
    parts["[Content_Types].xml"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        + "".join(ct_sheets) + '</Types>')
    parts["_rels/.rels"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="{NS["pr"]}"><Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    parts["xl/workbook.xml"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<workbook xmlns="{NS["m"]}" xmlns:r="{NS["r"]}"><sheets>{"".join(wb_sheets)}</sheets></workbook>')
    parts["xl/_rels/workbook.xml.rels"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="{NS["pr"]}">{"".join(rels)}</Relationships>')
    _write_zip(path, parts)
    return path


# ------------------------------------------------------------------ DOCX írás
def _run(text: str, bold=False, size=None) -> str:
    rpr = ""
    if bold or size:
        rpr = "<w:rPr>" + ("<w:b/>" if bold else "") + (f'<w:sz w:val="{size}"/>' if size else "") + "</w:rPr>"
    out = []
    for i, line in enumerate(str(text).split("\n")):
        if i:
            out.append("<w:br/>")
        out.append(f'<w:t xml:space="preserve">{escape(line)}</w:t>')
    return f"<w:r>{rpr}{''.join(out)}</w:r>"


def write_docx(path: str, blocks: list) -> str:
    """blocks: [("h1"|"h2"|"p"|"b", szöveg) | ("table", [[cella…]…])] -> path"""
    body = []
    for kind, content in blocks:
        if kind == "table":
            ncols = max((len(r) for r in content), default=1)       # a w:tblGrid kötelező (Word/LibreOffice)
            rows = []
            for ri, row in enumerate(content):
                cells = "".join(f'<w:tc><w:tcPr><w:tcW w:w="0" w:type="auto"/></w:tcPr><w:p>{_run(c, bold=(ri == 0))}</w:p></w:tc>'
                                for c in row)
                rows.append(f"<w:tr>{cells}</w:tr>")
            body.append('<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/><w:tblW w:w="0" w:type="auto"/>'
                        '<w:tblBorders><w:top w:val="single" w:sz="4"/><w:left w:val="single" w:sz="4"/>'
                        '<w:bottom w:val="single" w:sz="4"/><w:right w:val="single" w:sz="4"/>'
                        '<w:insideH w:val="single" w:sz="4"/><w:insideV w:val="single" w:sz="4"/></w:tblBorders></w:tblPr>'
                        '<w:tblGrid>' + "".join('<w:gridCol w:w="%d"/>' % (9638 // max(ncols, 1)) for _ in range(ncols)) + '</w:tblGrid>'
                        + "".join(rows) + "</w:tbl>")
        elif kind == "h1":
            body.append(f"<w:p>{_run(content, bold=True, size=36)}</w:p>")
        elif kind == "h2":
            body.append(f"<w:p>{_run(content, bold=True, size=28)}</w:p>")
        elif kind == "b":
            body.append(f"<w:p>{_run(content, bold=True)}</w:p>")
        else:
            body.append(f"<w:p>{_run(content)}</w:p>")
    parts = {
        "[Content_Types].xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '</Types>'),
        "_rels/.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<Relationships xmlns="{NS["pr"]}"><Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'),
        "word/document.xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:document xmlns:w="{NS["w"]}"><w:body>{"".join(body)}'
            '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134"/></w:sectPr>'
            '</w:body></w:document>'),
    }
    _write_zip(path, parts)
    return path


def stamp(clock=datetime.now) -> str:
    return clock().strftime("%Y-%m-%d")
