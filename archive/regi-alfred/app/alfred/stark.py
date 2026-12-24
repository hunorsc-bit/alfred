"""Iroda – Stark (W3B.2–W3B.3, A17): dokumentum, táblázat, PDF, diasor sablonból.

Szabályok (A17):
- Az eredeti fájl SOHA nem íródik felül: minden eredmény új, verziózott fájl a Kimenet mappában.
- Meglévő fájl szerkesztése (doc.edit, sheet.update, sheet.sort) előtt előnézet és jóváhagyás (confirm → 3. szint).
- Képletes munkafüzeten az érték-átírás és a rendezés megtagadva (a képletek elveszhetnének).
- Fájl csak a Kimenet, a Sablonok, a dokumentum-mappa vagy egy megadott teljes útvonal alól olvasható; a kulcs- és
  beállítás-mappák (.ssh, AppData\\…\\Credentials stb.) tiltva.
"""
import os
import re
import zipfile
from xml.sax.saxutils import escape

from . import office

BLOCKED = {".ssh", ".gnupg", ".config", ".aws", ".kube", "credentials", "protect", "vault", "crypto", "systemcertificates"}


class StarkError(Exception):
    pass


class Stark:
    def __init__(self, output: "office.Output", templates_dir: str = None, docs=None):
        self.out, self.docs = output, docs
        self.templates = templates_dir or os.path.join(os.path.dirname(output.root), "Sablonok")

    # ---- fájl feloldása
    def resolve(self, name: str) -> str:
        name = os.path.expanduser((name or "").strip().strip("„”\"'"))
        if not name:
            raise StarkError("melyik fájl?")
        if os.path.isabs(name):
            rp = os.path.realpath(name)
            if {x.lower() for x in re.split(r"[\\/]", rp)} & BLOCKED:
                raise StarkError("ebből a mappából nem olvasok (kulcsok/beállítások helye)")
            if not os.path.isfile(rp):
                raise StarkError("nincs ilyen fájl")
            return rp
        roots = [self.out.root, self.templates] + ([self.docs.root] if self.docs is not None else [])
        hits = []
        for r in roots:
            try:
                for f in os.listdir(r):
                    if f.lower() == name.lower():
                        return os.path.join(r, f)
                    if name.lower() in f.lower() and not f.startswith("."):
                        hits.append(os.path.join(r, f))
            except OSError:
                continue
        if len(hits) == 1:
            return hits[0]
        if not hits:
            raise StarkError(f"nem találom: {name} (Kimenet, Sablonok, dokumentumok)")
        raise StarkError("több fájl is egyezik: " + ", ".join(os.path.basename(h) for h in hits[:6]))

    @staticmethod
    def _derived(path: str, tag: str, ext: str = None) -> str:
        base, e = os.path.splitext(os.path.basename(path))
        return f"{base} ({tag}){ext or e}"

    # ---- dokumentum szövegből
    @staticmethod
    def parse_text(content: str) -> list:
        """# Cím / ## Alcím / | a | b | táblázat / **vastag** sor / bekezdés -> blokkok"""
        blocks, table = [], []
        for line in str(content or "").replace("\r", "").split("\n"):
            s = line.strip()
            if s.startswith("|") and s.endswith("|") and len(s) > 1:
                cells = [c.strip() for c in s.strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                    table.append(cells)
                continue
            if table:
                blocks.append(("table", table))
                table = []
            if not s:
                continue
            if s.startswith("## "):
                blocks.append(("h2", s[3:]))
            elif s.startswith("# "):
                blocks.append(("h1", s[2:]))
            elif s.startswith("**") and s.endswith("**") and len(s) > 4:
                blocks.append(("b", s[2:-2]))
            else:
                blocks.append(("p", s))
        if table:
            blocks.append(("table", table))
        if not blocks:
            raise StarkError("üres tartalom")
        return blocks

    def make_doc(self, title: str, content: str) -> str:
        blocks = [("h1", title)] + self.parse_text(content) if title else self.parse_text(content)
        return office.write_docx(self.out.reserve(f"{title or 'dokumentum'}.docx"), blocks)

    # ---- sablon kitöltése ({{mező}})
    def fill(self, template: str, fields: dict, name: str = "") -> str:
        src = self.resolve(template)
        if not src.lower().endswith(".docx"):
            raise StarkError("csak DOCX sablon tölthető ki")
        with zipfile.ZipFile(src) as z:
            doc = z.read("word/document.xml").decode("utf-8")
            items = {i.filename: z.read(i.filename) for i in z.infolist()}
        missing = []

        def sub(m):
            k = m.group(1).strip()
            if k in fields:
                return escape(str(fields[k]))
            missing.append(k)
            return m.group(0)
        new = re.sub(r"\{\{\s*([^{}<>]{1,40}?)\s*\}\}", sub, doc)
        if missing:
            raise StarkError("hiányzó mezők: " + ", ".join(sorted(set(missing))))
        dst = self.out.reserve(name or self._derived(src, "kitöltve"))
        items["word/document.xml"] = new.encode("utf-8")
        office._write_zip(dst, items)
        return dst

    # ---- szerkesztés (szöveg csere) – új fájlba
    def _doc_xml(self, src):
        with zipfile.ZipFile(src) as z:
            return z.read("word/document.xml").decode("utf-8"), {i.filename: z.read(i.filename) for i in z.infolist()}

    def count_matches(self, src: str, find: str) -> int:
        doc, _ = self._doc_xml(src)
        f = escape(find)
        return sum(m.group(2).count(f) for m in re.finditer(r"(<w:t(?:\s[^>]*)?>)(.*?)(</w:t>)", doc, re.S))

    def edit_doc(self, name: str, find: str, replace: str) -> dict:
        src = self.resolve(name)
        if not src.lower().endswith(".docx"):
            raise StarkError("csak DOCX szerkeszthető")
        if not find:
            raise StarkError("mit cseréljek?")
        doc, items = self._doc_xml(src)
        f, r = escape(find), escape(replace or "")
        n = [0]

        def sub(m):
            c = m.group(2).count(f)
            n[0] += c
            return m.group(1) + m.group(2).replace(f, r) + m.group(3)
        new = re.sub(r"(<w:t(?:\s[^>]*)?>)(.*?)(</w:t>)", sub, doc, flags=re.S)
        if not n[0]:
            raise StarkError("a keresett szöveg nem található egyben (lehet, hogy több formázási darabra van bontva)")
        items["word/document.xml"] = new.encode("utf-8")
        dst = self.out.reserve(self._derived(src, "szerkesztett"))
        office._write_zip(dst, items)
        return {"file": dst, "count": n[0], "source": src}

    # ---- táblázat
    def _sheet(self, src, sheet):
        if not src.lower().endswith(".xlsx"):
            raise StarkError("csak XLSX táblázat módosítható")
        wb = office.read_xlsx(src)
        if any(s["formulas"] for s in wb["sheets"]):
            raise StarkError("a munkafüzet képleteket tartalmaz – az érték-átírást és a rendezést megtagadom, "
                             "mert a képletek elveszhetnének (A17). Nyisd meg Excelben.")
        names = [s["name"] for s in wb["sheets"]]
        idx = 0
        if sheet:
            low = [n.lower() for n in names]
            if sheet.lower() not in low:
                raise StarkError(f"nincs ilyen munkalap: {sheet} (van: {', '.join(names)})")
            idx = low.index(sheet.lower())
        return wb, idx

    @staticmethod
    def _cell(ref: str):
        m = re.fullmatch(r"\s*([A-Za-z]{1,3})(\d{1,6})\s*", ref or "")
        if not m:
            raise StarkError("cella formátuma: pl. B3")
        return int(m.group(2)) - 1, office._col_index(m.group(1).upper())

    @staticmethod
    def _value(v):
        s = str(v).strip()
        if re.fullmatch(r"-?\d+", s):
            return int(s)
        if re.fullmatch(r"-?\d+[.,]\d+", s):
            return float(s.replace(",", "."))
        return s

    def update_cell(self, name, cell, value, sheet="") -> dict:
        src = self.resolve(name)
        wb, idx = self._sheet(src, sheet)
        r, c = self._cell(cell)
        rows = [list(x) for x in wb["sheets"][idx]["rows"]]
        while len(rows) <= r:
            rows.append([])
        while len(rows[r]) <= c:
            rows[r].append(None)
        old = rows[r][c]
        rows[r][c] = self._value(value)
        sheets = [(s["name"], rows if i == idx else s["rows"]) for i, s in enumerate(wb["sheets"])]
        dst = office.write_xlsx(self.out.reserve(self._derived(src, "frissítve")), sheets)
        return {"file": dst, "old": old, "new": rows[r][c], "source": src}

    def sort_sheet(self, name, column, desc=False, sheet="") -> dict:
        src = self.resolve(name)
        wb, idx = self._sheet(src, sheet)
        rows = [list(x) for x in wb["sheets"][idx]["rows"]]
        if len(rows) < 2:
            raise StarkError("nincs mit rendezni")
        head = rows[0]
        col = str(column or "").strip()
        if re.fullmatch(r"[A-Za-z]{1,3}", col):
            ci = office._col_index(col.upper())
        else:
            low = [str(h or "").strip().lower() for h in head]
            if col.lower() not in low:
                raise StarkError(f"nincs ilyen oszlop: {col} (fejléc: {', '.join(str(h) for h in head if h is not None)})")
            ci = low.index(col.lower())

        def key(row):
            v = row[ci] if ci < len(row) else None
            if v is None or v == "":
                return (2, "")
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                return (0, v)
            return (1, str(v).casefold())
        body = sorted(rows[1:], key=key, reverse=bool(desc))
        if desc:                                      # az üres cellák csökkenő rendezésnél is a végére
            body = [r for r in body if key(r)[0] != 2] + [r for r in body if key(r)[0] == 2]
        sheets = [(s["name"], [head] + body if i == idx else s["rows"]) for i, s in enumerate(wb["sheets"])]
        dst = office.write_xlsx(self.out.reserve(self._derived(src, "rendezve")), sheets)
        return {"file": dst, "rows": len(body), "source": src, "first": body[:3]}

    # ---- PDF (Edge nyomtatás) és diasor
    def to_pdf(self, name: str) -> dict:
        src = self.resolve(name)
        low = src.lower()
        title = os.path.splitext(os.path.basename(src))[0]
        if low.endswith(".docx"):
            d = office.read_docx(src)
            blocks = [("p", p) for p in d["paragraphs"] if p.strip()] + [("table", t) for t in d["tables"]]
            if d["paragraphs"]:
                blocks[0] = ("h1", d["paragraphs"][0])
        elif low.endswith(".xlsx"):
            blocks = []
            for s in office.read_xlsx(src)["sheets"]:
                blocks += [("h2", s["name"]), ("table", [[("" if c is None else c) for c in r] for r in s["rows"]])]
        else:
            raise StarkError("PDF-et DOCX-ből vagy XLSX-ből készítek")
        import tempfile
        tmp = os.path.join(tempfile.mkdtemp(prefix="alfred-html-"), "doc.html")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(office.to_html(title, blocks))
        dst = self.out.reserve(self._derived(src, "PDF", ".pdf"))
        try:
            engine = office.html_to_pdf(tmp, dst)
        except Exception:
            try:
                os.remove(dst)
            except OSError:
                pass
            raise
        return {"file": dst, "engine": engine}

    @staticmethod
    def parse_slides(text: str) -> list:
        """'Dia1: pont; pont | Dia2: pont' vagy soronként '## Cím' + '- pont' -> [(cím, [pontok])]"""
        text = str(text or "").strip()
        slides = []
        if "\n" in text and re.search(r"^\s*#+\s", text, re.M):
            cur = None
            for line in text.splitlines():
                s = line.strip()
                if re.match(r"#+\s", s):
                    cur = (re.sub(r"^#+\s*", "", s), [])
                    slides.append(cur)
                elif s and cur is not None:
                    cur[1].append(re.sub(r"^[-*•]\s*", "", s))
        else:
            for part in [p for p in re.split(r"\s*\|\s*", text) if p.strip()]:
                t, _, rest = part.partition(":")
                slides.append((t.strip(), [x.strip() for x in re.split(r"[;\n]", rest) if x.strip()]))
        if not slides:
            raise StarkError("adj meg legalább egy diát (pl. „Eredmények: bevétel nőtt; két új ügyfél”)")
        return slides

    def make_deck(self, title: str, slides: str) -> str:
        return office.write_pptx(self.out.reserve(f"{title or 'diasor'}.pptx"), title or "Diasor", self.parse_slides(slides))


def add_tools(tb, stark: "Stark"):
    from .tools import Tool, ToolError, ToolOffline

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except (StarkError, office.OfficeError) as e:
                raise ToolError(str(e))
            except (zipfile.BadZipFile, KeyError) as e:
                raise ToolError(f"hibás irodai fájl: {e}")
        return w

    def pv_guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except (StarkError, office.OfficeError) as e:
                return f"nem végezhető el: {e}"
        return w

    def precheck(kind):
        """Jóváhagyás ELŐTTI ellenőrzés: ami úgyis hibára futna (nincs fájl, képletes lap, nincs találat), arra ne kérjünk jóváhagyást."""
        def p(args):
            try:
                src = stark.resolve(args["name"])
                if kind == "edit":
                    if not src.lower().endswith(".docx"):
                        raise StarkError("csak DOCX szerkeszthető")
                    if not stark.count_matches(src, args["find"]):
                        raise StarkError("a keresett szöveg nem található egyben (lehet, hogy több formázási darabra van bontva)")
                else:
                    stark._sheet(src, args.get("sheet", ""))
                    if kind == "update":
                        stark._cell(args["cell"])
            except (StarkError, office.OfficeError) as e:
                raise ToolError(str(e))
            return args
        return p

    def d_make(title, content):
        p = stark.make_doc(title, content)
        return {"text": f"Elkészült: {p}"}

    def d_fill(template, fields, name=""):
        import json
        try:
            f = json.loads(fields) if isinstance(fields, str) and fields.strip().startswith("{") else \
                dict(x.split("=", 1) for x in str(fields).split(";") if "=" in x)
        except Exception:
            raise ToolError("a mezők formátuma: név=érték; név2=érték2")
        f = {k.strip(): v.strip() for k, v in f.items()}
        return {"text": f"Kitöltve: {stark.fill(template, f, name)}"}

    def d_edit(name, find, replace):
        r = stark.edit_doc(name, find, replace)
        return {"text": f"Kész: {r['count']} helyen cseréltem. Új fájl: {r['file']} (az eredeti változatlan)."}

    def d_edit_pv(name, find, replace):
        src = stark.resolve(name)
        n = stark.count_matches(src, find)
        return (f"Szerkesztés új fájlba (az eredeti változatlan marad): {os.path.basename(src)}\n"
                f"„{find}” → „{replace}”: {n} előfordulás.")

    def s_update(name, cell, value, sheet=""):
        r = stark.update_cell(name, cell, value, sheet)
        return {"text": f"Kész: {cell} = {r['new']} (korábban: {r['old']}). Új fájl: {r['file']} – a formázás egyszerűsödik."}

    def s_update_pv(name, cell, value, sheet=""):
        src = stark.resolve(name)
        wb, idx = stark._sheet(src, sheet)
        r, c = stark._cell(cell)
        rows = wb["sheets"][idx]["rows"]
        old = rows[r][c] if r < len(rows) and c < len(rows[r]) else None
        return (f"Táblázat-módosítás új fájlba: {os.path.basename(src)} / {wb['sheets'][idx]['name']}\n"
                f"{cell.upper()}: {old!r} → {stark._value(value)!r}\nAz eredeti változatlan; az új fájl csak értékeket tartalmaz.")

    def s_sort(name, column, desc=0, sheet=""):
        r = stark.sort_sheet(name, column, bool(int(desc or 0)), sheet)
        return {"text": f"Kész: {r['rows']} sor rendezve. Új fájl: {r['file']}"}

    def s_sort_pv(name, column, desc=0, sheet=""):
        src = stark.resolve(name)
        stark._sheet(src, sheet)
        return (f"Rendezés új fájlba: {os.path.basename(src)} – oszlop: {column}, {'csökkenő' if int(desc or 0) else 'növekvő'}; "
                "a fejléc marad. Az eredeti változatlan.")

    def d_pdf(name):
        r = stark.to_pdf(name)
        return {"text": f"PDF elkészült ({r['engine']}): {r['file']}"}

    def d_deck(title, slides):
        return {"text": f"Diasor elkészült: {stark.make_deck(title, slides)}"}

    def o_list():
        out = stark.out.list()
        try:
            tpl = sorted(f for f in os.listdir(stark.templates) if not f.startswith("."))
        except OSError:
            tpl = []
        t = "Kimenet: " + (", ".join(out[:20]) if out else "üres")
        t += "\nSablonok: " + (", ".join(tpl) if tpl else f"nincs (tedd ide a DOCX sablonokat: {stark.templates})")
        return {"text": t}

    tb.add(Tool("doc.make", "új Word-dokumentum szövegből (# cím, ## alcím, | táblázat |) a Kimenet mappába (title, content)",
                "write", {"title": (str, True), "content": (str, True)}, guard(d_make)))
    tb.add(Tool("doc.fill", "DOCX sablon kitöltése ({{mező}}) új fájlba (template, fields: 'név=érték; …', name?)",
                "write", {"template": (str, True), "fields": (str, True), "name": (str, False)}, guard(d_fill)))
    tb.add(Tool("doc.edit", "szöveg cseréje egy DOCX-ben – új fájlba, előnézettel és jóváhagyással (name, find, replace)",
                "write", {"name": (str, True), "find": (str, True), "replace": (str, True)}, guard(d_edit),
                confirm=True, preview=pv_guard(d_edit_pv), prepare=precheck("edit")))
    tb.add(Tool("sheet.update", "egy cella értéke egy XLSX-ben – új fájlba, előnézettel és jóváhagyással (name, cell, value, sheet?)",
                "write", {"name": (str, True), "cell": (str, True), "value": (str, True), "sheet": (str, False)},
                guard(s_update), confirm=True, preview=pv_guard(s_update_pv), prepare=precheck("update")))
    tb.add(Tool("sheet.sort", "XLSX munkalap rendezése egy oszlop szerint – új fájlba, jóváhagyással (name, column, desc?, sheet?)",
                "write", {"name": (str, True), "column": (str, True), "desc": (int, False), "sheet": (str, False)},
                guard(s_sort), confirm=True, preview=pv_guard(s_sort_pv), prepare=precheck("sort")))
    tb.add(Tool("doc.pdf", "PDF készítése DOCX-ből vagy XLSX-ből (Edge nyomtatás) a Kimenet mappába (name)", "write",
                {"name": (str, True)}, guard(d_pdf)))
    tb.add(Tool("deck.make", "PowerPoint-diasor (title, slides: 'Cím: pont; pont | Cím2: …')", "write",
                {"title": (str, True), "slides": (str, True)}, guard(d_deck)))
    tb.add(Tool("office.files", "a Kimenet és a Sablonok mappa tartalma", "read", {}, guard(o_list)))
    tb.stark = stark
