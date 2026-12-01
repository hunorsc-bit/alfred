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


# ------------------------------------------------------------------ PPTX írás (W3B.3, deck.make)
_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
_R = NS["r"]
_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_THEME = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    f'<a:theme xmlns:a="{_A}" name="Alfred"><a:themeElements>'
    '<a:clrScheme name="Alfred"><a:dk1><a:srgbClr val="1F1F1F"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>'
    '<a:dk2><a:srgbClr val="2B2B2B"/></a:dk2><a:lt2><a:srgbClr val="F2F2F2"/></a:lt2>'
    '<a:accent1><a:srgbClr val="E8B923"/></a:accent1><a:accent2><a:srgbClr val="4472C4"/></a:accent2>'
    '<a:accent3><a:srgbClr val="70AD47"/></a:accent3><a:accent4><a:srgbClr val="ED7D31"/></a:accent4>'
    '<a:accent5><a:srgbClr val="5B9BD5"/></a:accent5><a:accent6><a:srgbClr val="A5A5A5"/></a:accent6>'
    '<a:hlink><a:srgbClr val="0563C1"/></a:hlink><a:folHlink><a:srgbClr val="954F72"/></a:folHlink></a:clrScheme>'
    '<a:fontScheme name="Alfred"><a:majorFont><a:latin typeface="Calibri"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>'
    '<a:minorFont><a:latin typeface="Calibri"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont></a:fontScheme>'
    '<a:fmtScheme name="Alfred"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>'
    '<a:lnStyleLst><a:ln w="6350"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'
    '<a:ln w="12700"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'
    '<a:ln w="19050"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>'
    '<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle>'
    '<a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>'
    '<a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>')


def _sp(sid: int, name: str, ph: str, x, y, w, h, paras: list, size: int) -> str:
    phx = f'<p:nvPr><p:ph type="{ph}"/></p:nvPr>' if ph else "<p:nvPr/>"
    ps = "".join(f'<a:p><a:r><a:rPr lang="hu-HU" sz="{size}" dirty="0"/><a:t>{escape(str(t))}</a:t></a:r></a:p>'
                 for t in paras) or '<a:p><a:endParaRPr lang="hu-HU"/></a:p>'
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{name}"/><p:cNvSpPr txBox="1"/>{phx}</p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square"/><a:lstStyle/>{ps}</p:txBody></p:sp>')


def _sld(inner: str, tag="p:sld", extra="") -> str:
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<{tag} xmlns:a="{_A}" xmlns:r="{_R}" xmlns:p="{_P}"{extra}><p:cSld><p:spTree>'
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            f'{inner}</p:spTree></p:cSld>')


def write_pptx(path: str, title: str, slides: list) -> str:
    """slides: [(cím, [pont…])]; az első dia a címdia (title). 16:9, egyszerű szöveges diák. -> path"""
    W, H = 12192000, 6858000
    allslides = [(title, [])] + list(slides)
    parts, ct, prel, sldids = {}, [], [], []
    master = _sld("", "p:sldMaster") + ('<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" '
                                         'accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
                                         '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>')
    parts["ppt/slideMasters/slideMaster1.xml"] = master
    parts["ppt/slideMasters/_rels/slideMaster1.xml.rels"] = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{NS["pr"]}">'
        f'<Relationship Id="rId1" Type="{_REL}/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
        f'<Relationship Id="rId2" Type="{_REL}/theme" Target="../theme/theme1.xml"/></Relationships>')
    parts["ppt/slideLayouts/slideLayout1.xml"] = _sld("", "p:sldLayout", ' type="blank" preserve="1"') + '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>'
    parts["ppt/slideLayouts/_rels/slideLayout1.xml.rels"] = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{NS["pr"]}">'
        f'<Relationship Id="rId1" Type="{_REL}/slideMaster" Target="../slideMasters/slideMaster1.xml"/></Relationships>')
    parts["ppt/theme/theme1.xml"] = _THEME
    for i, (st, points) in enumerate(allslides, start=1):
        if i == 1:
            inner = _sp(2, "Cím", "", 685800, 2286000, W - 1371600, 1371600, [st], 4400)
        else:
            inner = (_sp(2, "Cím", "", 685800, 457200, W - 1371600, 1143000, [st], 3600)
                     + _sp(3, "Szöveg", "", 685800, 1828800, W - 1371600, H - 2514600, [f"• {p}" for p in points], 2400))
        parts[f"ppt/slides/slide{i}.xml"] = _sld(inner) + '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'
        parts[f"ppt/slides/_rels/slide{i}.xml.rels"] = (
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{NS["pr"]}">'
            f'<Relationship Id="rId1" Type="{_REL}/slideLayout" Target="../slideLayouts/slideLayout1.xml"/></Relationships>')
        ct.append(f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>')
        prel.append(f'<Relationship Id="rId{i + 2}" Type="{_REL}/slide" Target="slides/slide{i}.xml"/>')
        sldids.append(f'<p:sldId id="{255 + i}" r:id="rId{i + 2}"/>')
    parts["ppt/presentation.xml"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<p:presentation xmlns:a="{_A}" xmlns:r="{_R}" xmlns:p="{_P}">'
        '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        f'<p:sldIdLst>{"".join(sldids)}</p:sldIdLst><p:sldSz cx="{W}" cy="{H}"/><p:notesSz cx="6858000" cy="9144000"/>'
        '</p:presentation>')
    parts["ppt/_rels/presentation.xml.rels"] = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{NS["pr"]}">'
        f'<Relationship Id="rId1" Type="{_REL}/slideMaster" Target="slideMasters/slideMaster1.xml"/>'
        f'<Relationship Id="rId2" Type="{_REL}/theme" Target="theme/theme1.xml"/>{"".join(prel)}</Relationships>')
    parts["_rels/.rels"] = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{NS["pr"]}">'
        f'<Relationship Id="rId1" Type="{_REL}/officeDocument" Target="ppt/presentation.xml"/></Relationships>')
    parts["[Content_Types].xml"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
        '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>'
        '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>'
        '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
        + "".join(ct) + '</Types>')
    _write_zip(path, parts)
    return path


# ------------------------------------------------------------------ HTML + PDF (W3B.3)
def to_html(title: str, blocks: list) -> str:
    out = [f'<!doctype html><html lang="hu"><head><meta charset="utf-8"><title>{escape(title)}</title>'
           '<style>body{font-family:Calibri,Arial,sans-serif;margin:24mm;color:#111}h1{font-size:22pt}h2{font-size:16pt}'
           'table{border-collapse:collapse;width:100%;margin:8pt 0}td,th{border:1px solid #888;padding:4pt 6pt;text-align:left}'
           'th{background:#eee}</style></head><body>']
    for kind, content in blocks:
        if kind == "table":
            rows = content
            out.append("<table>" + "".join(
                "<tr>" + "".join((f"<th>{escape(str(c))}</th>" if ri == 0 else f"<td>{escape(str(c))}</td>") for c in r) + "</tr>"
                for ri, r in enumerate(rows)) + "</table>")
        elif kind in ("h1", "h2"):
            out.append(f"<{kind}>{escape(str(content))}</{kind}>")
        elif kind == "b":
            out.append(f"<p><b>{escape(str(content))}</b></p>")
        else:
            out.append("<p>" + escape(str(content)).replace("\n", "<br>") + "</p>")
    out.append("</body></html>")
    return "".join(out)


def find_pdf_engine():
    """Edge (Windows, A17) → Chrome/Chromium → LibreOffice. -> (fajta, futtatható) vagy (None, None)"""
    import shutil
    cands = []
    for env in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
        base = os.environ.get(env)
        if base:
            cands += [("edge", os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe")),
                      ("chrome", os.path.join(base, "Google", "Chrome", "Application", "chrome.exe"))]
    for name in ("msedge", "google-chrome", "chromium", "chromium-browser", "chrome"):
        p = shutil.which(name)
        if p:
            cands.append(("chrome", p))
    cands.append(("chrome", "/opt/pw-browsers/chromium/chrome-linux/chrome"))
    for kind, p in cands:
        if p and os.path.isfile(p):
            return kind, p
    so = shutil.which("soffice") or shutil.which("libreoffice")
    return ("soffice", so) if so else (None, None)


def html_to_pdf(html_path: str, pdf_path: str, timeout: int = 90) -> str:
    """Fix paranccsal, shell nélkül; a kimenet a megadott (előre lefoglalt) fájl. -> a használt motor neve"""
    import subprocess
    import tempfile
    kind, exe = find_pdf_engine()
    if not kind:
        raise OfficeError("nincs PDF-készítő (Microsoft Edge, Chrome vagy LibreOffice) ezen a gépen")
    if kind in ("edge", "chrome"):
        prof = tempfile.mkdtemp(prefix="alfred-pdf-")
        url = "file:///" + os.path.abspath(html_path).replace("\\", "/").lstrip("/")
        cmd = [exe, "--headless", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer", f"--user-data-dir={prof}",
               f"--print-to-pdf={os.path.abspath(pdf_path)}", url]
        r = subprocess.run(cmd, capture_output=True, timeout=timeout)
    else:
        outdir = tempfile.mkdtemp(prefix="alfred-pdf-")
        r = subprocess.run([exe, "--headless", "--convert-to", "pdf", "--outdir", outdir, html_path],
                           capture_output=True, timeout=timeout, env=dict(os.environ, HOME=outdir))
        made = os.path.join(outdir, os.path.splitext(os.path.basename(html_path))[0] + ".pdf")
        if os.path.exists(made):
            os.replace(made, pdf_path)
    if not os.path.exists(pdf_path) or os.path.getsize(pdf_path) < 200:
        raise OfficeError(f"a PDF nem készült el ({kind}; kód {r.returncode})")
    return kind
