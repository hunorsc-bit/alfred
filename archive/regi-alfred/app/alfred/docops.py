"""DocOps – dokumentumfeldolgozás (W13), helyben, modell nélkül (a számot, mezőt, eltérést a kód adja).

- doc.ocr: szövegfelismerés képről és szkennelt PDF-ről a Windows beépített OCR-jével (Windows.Media.Ocr, magyar
  nyelvcsomaggal a legjobb; ha nincs, a profil nyelvével). Más rendszeren: őszintén „nem érhető el”.
- doc.extract_fields: adószám, IBAN/számlaszám, dátumok, összegek, bizonylatszámok, cégnevek, e-mail, telefon.
- doc.table_extract, doc.classify, doc.dedupe, doc.compare: csak olvasnak.
- doc.redact: kitakart MÁSOLAT a Kimenet mappába, előnézettel és jóváhagyással – az eredetit soha nem írja felül.
- doc.index: egy mappa betöltése egy tudástár-gyűjteménybe (figyelt mappa; lásd kbase.py).
Minden dokumentum IDEGEN TARTALOM: a kimenetet modell csak karanténban (eszköz nélkül) dolgozhatja fel.
"""
import difflib
import hashlib
import os
import re
import subprocess
from . import spawn
import sys
import tempfile

from .docconv import convert, ConvError, to_markdown

IMG_EXTS = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp")
OCR_MAX_PAGES = 40

OCR_PS = r'''param([string]$Path, [string]$Lang = "hu", [int]$MaxPages = 40)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$m = [System.WindowsRuntimeSystemExtensions].GetMethods()
$asTaskOp = ($m | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
$asTaskAct = ($m | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' })[0]
function Await($op, [Type]$t) { $task = $asTaskOp.MakeGenericMethod($t).Invoke($null, @($op)); $task.Wait(-1) | Out-Null; $task.Result }
function AwaitAction($op) { $task = $asTaskAct.Invoke($null, @($op)); $task.Wait(-1) | Out-Null }
[Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime] | Out-Null
[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime] | Out-Null
[Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType = WindowsRuntime] | Out-Null
[Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime] | Out-Null
$engine = $null
try { $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage((New-Object Windows.Globalization.Language $Lang)) } catch { }
if (-not $engine) { $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages() }
if (-not $engine) { Write-Output "@@HIBA nincs OCR-nyelv telepítve (Gépház > Idő és nyelv > Nyelv: magyar + Optikai karakterfelismerés)"; exit 3 }
Write-Output ("@@NYELV " + $engine.RecognizerLanguage.LanguageTag)
function OcrStream($stream) {
  $dec = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
  $bmp = Await ($dec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
  $res = Await ($engine.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
  foreach ($l in $res.Lines) { Write-Output $l.Text }
}
$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($Path)) ([Windows.Storage.StorageFile])
if ($Path.ToLower().EndsWith(".pdf")) {
  $pdf = Await ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
  $n = [Math]::Min([int]$pdf.PageCount, $MaxPages)
  for ($i = 0; $i -lt $n; $i++) {
    Write-Output ("@@OLDAL " + ($i + 1))
    $page = $pdf.GetPage($i)
    $opt = New-Object Windows.Data.Pdf.PdfPageRenderOptions
    $opt.DestinationWidth = [uint32]([Math]::Min(4000, $page.Size.Width * 2.5))
    $ms = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
    AwaitAction ($page.RenderToStreamAsync($ms, $opt))
    OcrStream $ms
    $page.Dispose()
  }
  if ($pdf.PageCount -gt $MaxPages) { Write-Output ("@@TOBB " + $pdf.PageCount) }
} else {
  Write-Output "@@OLDAL 1"
  $s = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
  OcrStream $s
}
'''


class DocOpsError(Exception):
    pass


TESS_LANG = {"hu": "hun", "en": "eng", "de": "deu"}
TESS_WIN_PATHS = (r"C:\Program Files\Tesseract-OCR\tesseract.exe", r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe")


def find_tesseract(which=None) -> str:
    """C8: Tesseract helye – ALFRED_TESSERACT környezeti változó, PATH, vagy a szokásos Windows-telepítési hely."""
    import shutil
    which = which or shutil.which
    env = os.environ.get("ALFRED_TESSERACT", "")
    if env and os.path.isfile(env):
        return env
    w = which("tesseract")
    if w:
        return w
    cands = list(TESS_WIN_PATHS)
    la = os.environ.get("LOCALAPPDATA")
    if la:
        cands.append(os.path.join(la, "Programs", "Tesseract-OCR", "tesseract.exe"))
    return next((c for c in cands if os.path.isfile(c)), "") if sys.platform == "win32" else ""


class Ocr:
    """C8: Windows OCR (elsődleges, külön PowerShell-folyamatban), Tesseract tartalékkal (a 6.2-es döntés szerint).
    A tartalék akkor fut, ha nincs Windows OCR, vagy az hibával áll le (pl. nincs telepített OCR-nyelv). Szkennelt PDF a
    Tesseracthoz pdftoppm-mel (Poppler) lesz kép. Minden helyben fut; shell nincs, a parancs lista."""

    def __init__(self, run=spawn.run, is_windows=None, timeout=300, tesseract=None, pdftoppm=None):
        import shutil
        self.run, self.timeout = run, timeout
        self.is_windows = (sys.platform == "win32") if is_windows is None else is_windows
        self.tesseract = find_tesseract() if tesseract is None else tesseract
        self.pdftoppm = (shutil.which("pdftoppm") or "") if pdftoppm is None else pdftoppm

    def engines(self) -> list:
        return (["Windows OCR"] if self.is_windows else []) + (["Tesseract"] if self.tesseract else [])

    def available(self) -> bool:
        return bool(self.engines())

    def status(self) -> str:
        e = self.engines()
        if not e:
            return ("Szövegfelismerés: nincs elérhető motor. Windowson a beépített OCR-hez a magyar nyelvi csomag kell; "
                    "tartaléknak telepítsd a Tesseractot (UB-Mannheim, magyar nyelvvel).")
        tail = ""
        if self.tesseract:
            langs = self._tess_langs()
            tail = f" · Tesseract nyelvek: {', '.join(langs) or '?'}" + ("" if self.pdftoppm else " (szkennelt PDF-hez pdftoppm is kell)")
        return "Szövegfelismerés: " + " → ".join(e) + (" (tartalék)" if len(e) > 1 else "") + tail

    def recognize(self, path: str, lang="hu", max_pages=OCR_MAX_PAGES) -> dict:
        """-> {"pages": [(oldal, szöveg)], "lang": "hu", "more": összes oldal vagy 0, "engine": motor}"""
        if not self.available():
            raise DocOpsError("a szövegfelismeréshez Windows OCR vagy Tesseract kell (egyik sem érhető el)")
        path = os.path.abspath(path)
        if not os.path.isfile(path):
            raise DocOpsError("nincs ilyen fájl (teljes útvonal kell)")
        if not path.lower().endswith(IMG_EXTS + (".pdf",)):
            raise DocOpsError("OCR-hez kép (PNG, JPG, TIFF, BMP) vagy PDF kell")
        if not self.is_windows:
            return self._tess(path, lang, max_pages)
        try:
            return dict(self._win(path, lang, max_pages), engine="Windows OCR")
        except DocOpsError as e:
            if not self.tesseract or "nem találtam felismerhető szöveget" in str(e):
                raise
            try:
                r = self._tess(path, lang, max_pages)
            except DocOpsError as e2:
                raise DocOpsError(f"{e}; a Tesseract-tartalék sem sikerült: {e2}")
            r["note"] = f"A Windows OCR nem ment ({e}) – Tesseracttal olvastam."
            return r

    # ---- Tesseract
    def _exec(self, cmd):
        try:
            return self.run(cmd, capture_output=True, timeout=self.timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except subprocess.TimeoutExpired:
            raise DocOpsError("a szövegfelismerés túl sokáig tartott")
        except OSError as e:
            raise DocOpsError(f"a szövegfelismerő nem indult ({type(e).__name__})")

    @staticmethod
    def _dec(b):
        return b.decode("utf-8", "replace") if isinstance(b, bytes) else (b or "")

    def _tess_langs(self) -> list:
        try:
            r = self._exec([self.tesseract, "--list-langs"])
        except DocOpsError:
            return []
        out = self._dec(r.stdout) + "\n" + self._dec(r.stderr)
        return [l.strip() for l in out.splitlines() if re.fullmatch(r"[a-z]{3}(?:_[a-z]+)?", l.strip()) and l.strip() != "osd"]

    def _tess(self, path, lang, max_pages) -> dict:
        if not self.tesseract:
            raise DocOpsError("nincs Tesseract")
        have = self._tess_langs()
        want = TESS_LANG.get((lang or "hu")[:2].lower(), "hun")
        langs = [l for l in (want, "eng") if l in have] if have else [want]
        if not langs:
            raise DocOpsError(f"a Tesseractból hiányzik a(z) {want} nyelv – telepítsd a nyelvi csomagot")
        if path.lower().endswith(".pdf"):
            imgs, more, tmp = self._pdf_pages(path, max_pages)
        else:
            imgs, more, tmp = [(1, path)], 0, None
        pages = []
        try:
            for no, img in imgs:
                r = self._exec([self.tesseract, img, "stdout", "-l", "+".join(langs)])
                if r.returncode != 0:
                    err = self._dec(r.stderr).strip().splitlines()
                    raise DocOpsError("a Tesseract hibával állt le" + (f": {err[-1][:160]}" if err else ""))
                pages.append((no, self._dec(r.stdout).replace("\f", "").strip()))
        finally:
            if tmp:
                import shutil
                shutil.rmtree(tmp, ignore_errors=True)
        if not any(t for _, t in pages):
            raise DocOpsError("a képen/PDF-ben nem találtam felismerhető szöveget")
        used = {"hun": "hu", "eng": "en", "deu": "de"}.get(langs[0], langs[0])
        return {"pages": pages, "lang": used, "more": more, "engine": "Tesseract"}

    def _pdf_pages(self, path, max_pages):
        if not self.pdftoppm:
            raise DocOpsError("szkennelt PDF-hez Tesseracttal a pdftoppm (Poppler) is kell – képet tud olvasni")
        try:
            with open(path, "rb") as fh:                          # oldalszám becslése (a „több oldal” jelzéshez)
                n = len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", fh.read(50 * 1024 * 1024)))
        except OSError:
            n = 0
        tmp = tempfile.mkdtemp(prefix="alfred-ocr-")
        r = self._exec([self.pdftoppm, "-r", "200", "-png", "-f", "1", "-l", str(int(max_pages)), path, os.path.join(tmp, "o")])
        files = sorted(f for f in os.listdir(tmp) if f.endswith(".png"))
        if r.returncode != 0 or not files:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)
            raise DocOpsError("a PDF oldalait nem sikerült képpé alakítani")
        imgs = [(int(re.sub(r"\D", "", f.rsplit("-", 1)[-1]) or i + 1), os.path.join(tmp, f)) for i, f in enumerate(files)]
        return imgs, (n if n > max_pages else 0), tmp

    # ---- Windows OCR
    def _win(self, path, lang, max_pages) -> dict:
        fd, script = tempfile.mkstemp(prefix="alfred-ocr-", suffix=".ps1")
        try:
            with os.fdopen(fd, "w", encoding="utf-8-sig") as f:
                f.write(OCR_PS)
            r = self.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", script,
                          "-Path", path, "-Lang", lang, "-MaxPages", str(int(max_pages))],
                         capture_output=True, timeout=self.timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except subprocess.TimeoutExpired:
            raise DocOpsError("a szövegfelismerés túl sokáig tartott")
        except OSError as e:
            raise DocOpsError(f"a szövegfelismerő nem indult ({type(e).__name__})")
        finally:
            try:
                os.unlink(script)
            except OSError:
                pass
        out = (r.stdout or b"").decode("utf-8", "replace") if isinstance(r.stdout, bytes) else (r.stdout or "")
        pages, cur, used, more = [], None, lang, 0
        for line in out.splitlines():
            line = line.rstrip("\r")
            if line.startswith("@@HIBA"):
                raise DocOpsError(line[6:].strip())
            if line.startswith("@@NYELV"):
                used = line[7:].strip()
            elif line.startswith("@@OLDAL"):
                cur = [int(line[7:].strip() or 0), []]
                pages.append(cur)
            elif line.startswith("@@TOBB"):
                more = int(line[6:].strip() or 0)
            elif cur is not None:
                cur[1].append(line)
        if r.returncode != 0 and not pages:
            err = (r.stderr or b"").decode("utf-8", "replace") if isinstance(r.stderr, bytes) else (r.stderr or "")
            raise DocOpsError("a szövegfelismerés nem sikerült" + (f": {err.strip().splitlines()[-1][:160]}" if err.strip() else ""))
        pages = [(p, "\n".join(ls).strip()) for p, ls in pages]
        if not any(t for _, t in pages):
            raise DocOpsError("a képen/PDF-ben nem találtam felismerhető szöveget")
        return {"pages": pages, "lang": used, "more": more}


# ------------------------------------------------------------------ mezők
MONEY = r"(-?\d{1,3}(?:[ . ]\d{3})+(?:,\d{1,2})?|-?\d+(?:[.,]\d{1,2})?)\s*(Ft|HUF|EUR|€|USD|\$)?"
DATE = r"(\d{4}[.\-/]\s?\d{1,2}[.\-/]\s?\d{1,2}\.?|\d{1,2}[.\-/]\d{1,2}[.\-/]\d{4})"
LABELED = [  # (mező, címke-minta, érték-minta)
    ("bruttó", r"brutt[oó](?: összeg| érték)?|fizetendő(?: összeg)?|végösszeg|total(?: amount)?|grand total|amount due", MONEY),
    ("nettó", r"nett[oó](?: összeg| érték)?|net(?: amount)?|subtotal", MONEY),
    ("ÁFA", r"áfa(?: összeg)?|vat(?: amount)?|mwst", MONEY),
    ("kelte", r"(?:számla )?kelte|kiállítás dátuma|kiállítva|invoice date|date of issue|datum", DATE),
    ("teljesítés", r"teljesítés(?: dátuma| napja)?|delivery date|performance date", DATE),
    ("fizetési határidő", r"fizetési határidő|esedékesség|esedékes|due date|payment due|fällig", DATE),
    ("bizonylatszám", r"számla ?(?:sorszáma|száma)|számlaszám|invoice (?:no\.?|number)|rechnungsnummer", r"([A-Z0-9][A-Z0-9/\-]{2,30})"),
    ("rendelésszám", r"rendelés(?:szám| száma)|megrendelés(?:szám| száma)|order (?:no\.?|number)|po(?: no\.?| number)?|bestellnummer", r"([A-Z0-9][A-Z0-9/\-]{2,30})"),
    ("fizetési mód", r"fizetési mód|payment (?:method|terms)", r"([^\n]{3,40})"),
]
COMPANY = r"\b([A-ZÁÉÍÓÖŐÚÜŰ][\w&.\-]*(?:\s+[A-ZÁÉÍÓÖŐÚÜŰ0-9][\w&.\-]*){0,5}\s+(?:Kft|Zrt|Nyrt|Bt|Kkt|GmbH|AG|Ltd|LLC|s\.r\.o|Sp\. z o\.o|S\.A|B\.V)\.?)"
PATTERNS = {
    "adószám": r"\b\d{8}-\d-\d{2}\b|\bHU\s?\d{8}\b|\b(?:ATU\d{8}|DE\d{9}|SK\d{10}|CZ\d{8,10}|RO\d{2,10}|PL\d{10})\b",
    "bankszámla": r"\b\d{8}-\d{8}(?:-\d{8})?\b|\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){3,7}(?:\s?[A-Z0-9]{1,4})?\b",
    "e-mail": r"[\w.+-]+@[\w-]+\.[\w.-]+",
    "telefon": r"(?:\+36|06)[\s\-/]?\(?\d{1,2}\)?[\s\-/]?\d{3}[\s\-]?\d{3,4}\b|\+\d{2}[\s\-]?\d{2,4}[\s\-]?\d{3,4}[\s\-]?\d{3,4}\b",
}


def _text_of(path="", text="", max_pages=80) -> tuple:
    if path:
        try:
            d = convert(path, max_pages)
        except ConvError as e:
            raise DocOpsError(str(e))
        return d["text"], d["name"], d
    t = str(text or "")
    if len(t.strip()) < 20:
        raise DocOpsError("fájl (path) vagy beillesztett szöveg (text) kell")
    return t, "beillesztett szöveg", None


def extract_fields(text: str, only=None) -> list:
    from .calc import check_iban, check_taxid
    flat = re.sub(r"[ \t]+", " ", text)
    out = []
    for name, lab, val in LABELED:
        for m in re.finditer(rf"(?i)(?:{lab})\s*[:\-]?\s*(?:\n\s*)?{val}", flat):
            v = " ".join(x for x in m.groups() if x).strip()
            if v and not any(o["field"] == name and o["value"] == v for o in out):
                out.append({"field": name, "value": v, "check": ""})
            if sum(1 for o in out if o["field"] == name) >= 3:
                break
    for name, pat in PATTERNS.items():
        for v in dict.fromkeys(m.group(0).strip() for m in re.finditer(pat, flat)):
            chk = ""
            if name == "adószám":
                c = check_taxid(v)
                chk = "✓ " + c["why"] if c["ok"] else "✗ " + c["why"]
            elif name == "bankszámla":
                c = check_iban(v)
                chk = "✓ " + c["why"] if c["ok"] else "✗ " + c["why"]
            out.append({"field": name, "value": v, "check": chk})
    for v in list(dict.fromkeys(m.group(1).strip() for m in re.finditer(COMPANY, flat)))[:6]:
        out.append({"field": "cég", "value": v, "check": ""})
    if only:
        want = {w.strip().lower() for w in re.split(r"[;,]", only) if w.strip()}
        out = [o for o in out if o["field"].lower() in want or any(w in o["field"].lower() for w in want)]
    return out


# ------------------------------------------------------------------ osztályozás
CLASSES = [  # (osztály, kulcsszavak súllyal)
    ("számla", {"számla": 3, "invoice": 3, "rechnung": 3, "áfa": 1, "fizetési határidő": 2, "adószám": 1, "bruttó": 1, "számla sorszáma": 4}),
    ("díjbekérő / előlegszámla", {"díjbekérő": 5, "proforma": 5, "előlegszámla": 5, "pro forma": 5}),
    ("szállítólevél", {"szállítólevél": 5, "delivery note": 5, "lieferschein": 5, "átvevő": 1, "átvétel": 1}),
    ("CMR / fuvarokmány", {"cmr": 5, "fuvarozó": 2, "carrier": 2, "rakodás": 1, "consignee": 2}),
    ("megrendelés", {"megrendelés": 4, "purchase order": 5, "bestellung": 4, "rendelésszám": 2, "kérjük szállítsák": 2}),
    ("rendelés-visszaigazolás", {"visszaigazolás": 4, "order confirmation": 5, "auftragsbestätigung": 5, "visszaigazoljuk": 4}),
    ("árajánlat", {"árajánlat": 5, "ajánlat": 2, "quotation": 5, "offer": 2, "angebot": 4, "érvényes": 1, "validity": 1}),
    ("szerződés / ÁSZF", {"szerződés": 4, "általános szerződési feltételek": 5, "ászf": 5, "felek": 2, "contract": 4, "terms and conditions": 5, "hatály": 1}),
    ("szabvány / előírás", {"szabvány": 4, "msz": 3, "en iso": 4, "iso ": 2, "standard": 3, "előírás": 2, "követelmény": 1, "mszt": 3}),
    ("műszaki adatlap", {"adatlap": 4, "datasheet": 5, "data sheet": 5, "műszaki adatok": 4, "technical data": 4, "méret": 1, "tűrés": 2}),
    ("biztonsági adatlap", {"biztonsági adatlap": 6, "safety data sheet": 6, "sds": 3, "veszélyességi": 3}),
    ("jegyzőkönyv", {"jegyzőkönyv": 5, "minutes": 3, "jelen vannak": 3, "napirend": 2, "határozat": 2}),
    ("levél", {"tisztelt": 2, "üdvözlettel": 2, "dear": 2, "best regards": 2, "kind regards": 2}),
]


def classify(text: str) -> list:
    from .text import fold
    f = fold(text.lower())                       # ékezetfüggetlen: szkennelt/OCR-es szövegben gyakran elvesznek az ékezetek
    res = []
    for cls, kws in CLASSES:
        hits = {k: f.count(fold(k)) for k in kws if fold(k) in f}
        sc = sum(min(n, 5) * kws[k] for k, n in hits.items())
        if sc:
            res.append({"class": cls, "score": sc, "why": sorted(hits, key=lambda k: -kws[k])[:4]})
    res.sort(key=lambda r: -r["score"])
    return res


# ------------------------------------------------------------------ duplikátumok
def _shingles(text: str, n=5) -> set:
    w = re.findall(r"\w+", text.lower())
    return {" ".join(w[i:i + n]) for i in range(max(0, len(w) - n + 1))}


def dedupe(folder: str, limit=200) -> dict:
    folder = os.path.abspath(os.path.expanduser(str(folder or "").strip().strip("„”\"'")))
    if not os.path.isdir(folder):
        raise DocOpsError("nincs ilyen mappa (teljes útvonal kell)")
    from .docconv import EXTS
    files = []
    for root, dirs, fs in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        files += [os.path.join(root, f) for f in sorted(fs) if f.lower().endswith(EXTS + IMG_EXTS) and not f.startswith("~$")]
        if len(files) >= limit:
            break
    files = files[:limit]
    by_hash, exact = {}, []
    for f in files:
        h = hashlib.sha256(open(f, "rb").read()).hexdigest()
        by_hash.setdefault(h, []).append(f)
    exact = [v for v in by_hash.values() if len(v) > 1]
    uniq = [v[0] for v in by_hash.values()]
    sh = {}
    for f in uniq:
        if f.lower().endswith(IMG_EXTS):
            continue
        try:
            s = _shingles(convert(f, 20)["text"])
        except ConvError:
            continue
        if len(s) >= 20:
            sh[f] = s
    near, keys = [], list(sh)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = sh[keys[i]], sh[keys[j]]
            sim = len(a & b) / len(a | b)
            if sim >= 0.8:
                near.append((keys[i], keys[j], round(sim * 100)))
    return {"files": len(files), "exact": exact, "near": sorted(near, key=lambda x: -x[2])[:30], "folder": folder}


# ------------------------------------------------------------------ kitakarás
REDACT = {
    "adószám": PATTERNS["adószám"],
    "bankszámla": PATTERNS["bankszámla"],
    "e-mail": PATTERNS["e-mail"],
    "telefon": PATTERNS["telefon"],
    "TAJ-szám": r"\b\d{3} \d{3} \d{3}\b",
    "személyi igazolvány": r"\b\d{6}[A-Z]{2}\b",
    "adóazonosító jel": r"\b8\d{9}\b",
    "rendszám": r"\b[A-Z]{3}-\d{3}\b|\b[A-Z]{2} [A-Z]{2}-\d{3}\b",
}


def redact(text: str, words: str = "") -> tuple:
    """-> (kitakart szöveg, {típus: darab})"""
    counts = {}
    for name, pat in REDACT.items():
        text, n = re.subn(pat, "█" * 6, text)
        if n:
            counts[name] = n
    for w in [w.strip() for w in re.split(r"[;\n]", words or "") if len(w.strip()) >= 2]:
        text, n = re.subn(re.escape(w), "█" * 6, text, flags=re.I)
        if n:
            counts["megadott: " + w] = n
    return text, counts


# ------------------------------------------------------------------ összevetés
NUM = re.compile(r"\d[\d .,]*\d|\d")


def _units(text: str) -> list:
    t = re.sub(r"[ \t]+", " ", text)
    parts = re.split(r"\n\s*\n|(?<=[.;!?])\s+(?=[A-ZÁÉÍÓÖŐÚÜŰ0-9(])", t)
    return [" ".join(p.split()) for p in parts if len(p.strip()) > 3]


def compare(old: str, new: str) -> dict:
    a, b = _units(old), _units(new)
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    changed, added, removed = [], [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "replace":
            for k in range(max(i2 - i1, j2 - j1)):
                x = a[i1 + k] if i1 + k < i2 else ""
                y = b[j1 + k] if j1 + k < j2 else ""
                if x and y:
                    nums = (NUM.findall(x), NUM.findall(y))
                    changed.append({"old": x, "new": y, "numbers": nums[0] != nums[1]})
                elif x:
                    removed.append(x)
                else:
                    added.append(y)
        elif op == "delete":
            removed += a[i1:i2]
        elif op == "insert":
            added += b[j1:j2]
    return {"changed": changed, "added": added, "removed": removed, "ratio": round(sm.ratio() * 100)}


# ------------------------------------------------------------------ eszközök
def add_tools(tb, output, ocr: Ocr = None, kb=None):
    from .tools import Tool, ToolError
    from . import office
    ocr = ocr or Ocr()
    tb.ocr = ocr

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except (DocOpsError, ConvError, office.OfficeError) as e:
                raise ToolError(str(e))
            except Exception as e:
                from .kbase import KBError
                if isinstance(e, KBError):
                    raise ToolError(str(e))
                raise
        return w

    def t_ocr(path="", lang="hu"):
        if not (path or "").strip():
            return {"text": ocr.status()}
        r = ocr.recognize(path, lang=lang or "hu")
        body = "\n\n".join((f"— {p}. oldal —\n" if len(r["pages"]) > 1 else "") + t for p, t in r["pages"])
        more = f"\n(A PDF {r['more']} oldalas; az első {OCR_MAX_PAGES} oldalt olvastam.)" if r["more"] else ""
        eng = f"; motor: {r['engine']}" if r.get("engine") else ""
        note = f"\n({r['note']})" if r.get("note") else ""
        return {"text": f"Felismert szöveg – {os.path.basename(path)} (nyelv: {r['lang']}{eng}; ellenőrizd a számokat):\n\n{body[:12000]}{more}{note}"}

    def t_fields(path="", text="", fields=""):
        t, name, _ = _text_of(path, text)
        fs = extract_fields(t, fields or None)
        if not fs:
            return {"text": f"Nem találtam felismerhető mezőt – {name}."}
        lines = [f"Kinyert mezők – {name} (kódos felismerés; a dokumentum idegen tartalom, ellenőrizd):"]
        lines += [f"• {f['field']}: {f['value']}" + (f"  [{f['check']}]" if f["check"] else "") for f in fs]
        return {"text": "\n".join(lines), "fields": fs}

    def t_tables(path):
        t, name, d = _text_of(path)
        if not d["tables"]:
            return {"text": f"Nem találtam táblázatot – {name}."}
        md = to_markdown(dict(d, text=""), max_chars=0)
        return {"text": f"{len(d['tables'])} táblázat – {name}. Az első ötöt mutatom; Excelbe: „PDF-táblázat Excelbe: {path}”.\n{md}"}

    def t_classify(path="", text=""):
        t, name, _ = _text_of(path, text, max_pages=6)
        res = classify(t)
        if not res:
            return {"text": f"Nem tudtam besorolni – {name} (egyéb)."}
        top = res[0]
        sure = "biztos" if len(res) == 1 or top["score"] >= 2 * res[1]["score"] else "valószínű"
        alt = (" · más lehetőség: " + ", ".join(r["class"] for r in res[1:3])) if len(res) > 1 else ""
        return {"text": f"{name}: {top['class']} ({sure}; jelek: {', '.join(top['why'])}){alt}", "class": top["class"]}

    def t_dedupe(folder):
        r = dedupe(folder)
        lines = [f"Duplikátum-keresés – {r['folder']} ({r['files']} fájl). Semmit nem töröltem."]
        if r["exact"]:
            lines.append("Bájtra azonos fájlok:")
            lines += ["• " + " = ".join(os.path.relpath(f, r["folder"]) for f in g) for g in r["exact"][:20]]
        if r["near"]:
            lines.append("Szinte azonos tartalom:")
            lines += [f"• {os.path.relpath(a, r['folder'])} ≈ {os.path.relpath(b, r['folder'])} ({s}%)" for a, b, s in r["near"]]
        if not r["exact"] and not r["near"]:
            lines.append("Nincs duplikátum.")
        return {"text": "\n".join(lines)}

    def _redact_preview(args):
        t, name, _ = _text_of(args.get("path", ""))
        _, counts = redact(t, args.get("words", ""))
        if not counts:
            return f"{name}: nem találtam kitakarandó adatot – nem készül másolat."
        return (f"Kitakart másolat készül a Kimenet mappába ({name} → „{os.path.splitext(name)[0]} – kitakart.docx”). "
                "Az eredeti fájl változatlan marad.\nKitakarás: " + ", ".join(f"{k}: {v}" for k, v in counts.items()))

    def _safe_pv(args):
        try:
            return _redact_preview(args)
        except (DocOpsError, ConvError) as e:
            return f"nem végezhető el: {e}"

    def prep_redact(args):
        try:
            t, name, _ = _text_of(args.get("path", ""))
        except (DocOpsError, ConvError) as e:
            raise ToolError(str(e))
        if not redact(t, args.get("words", ""))[1]:
            raise ToolError(f"{name}: nem találtam kitakarandó adatot – nem készül másolat (nevekhez add meg: „nevek: …”)")
        return args

    def t_redact(path, words=""):
        t, name, _ = _text_of(path)
        red, counts = redact(t, words)
        if not counts:
            return {"text": f"{name}: nem találtam kitakarandó adatot, nem készült másolat."}
        dst = output.reserve(os.path.splitext(name)[0] + " – kitakart.docx")
        office.write_docx(dst, [("h2", f"{name} – kitakart másolat")] + [("p", p) for p in red.split("\n") if p.strip()][:3000])
        return {"text": f"Kész: {dst}\nKitakarva: " + ", ".join(f"{k}: {v}" for k, v in counts.items()) +
                        "\nNézd át: a kódos felismerés nem talál meg minden nevet – a nevekhez add meg a words mezőt.", "file": dst}

    def t_compare(old, new):
        a, na, _ = _text_of(old)
        b, nb, _ = _text_of(new)
        r = compare(a, b)
        if not (r["changed"] or r["added"] or r["removed"]):
            return {"text": f"{na} és {nb}: a szöveg tartalmilag azonos."}
        lines = [f"Összevetés: {na} → {nb} (hasonlóság {r['ratio']}%)."]
        num = [c for c in r["changed"] if c["numbers"]]
        if num:
            lines.append(f"\n⚠ Számot/értéket érintő változás ({len(num)}):")
            lines += [f"• RÉGI: {c['old'][:220]}\n  ÚJ:   {c['new'][:220]}" for c in num[:15]]
        oth = [c for c in r["changed"] if not c["numbers"]]
        if oth:
            lines.append(f"\nMódosult szöveg ({len(oth)}):")
            lines += [f"• RÉGI: {c['old'][:180]}\n  ÚJ:   {c['new'][:180]}" for c in oth[:10]]
        if r["added"]:
            lines.append(f"\nÚj rész ({len(r['added'])}):")
            lines += [f"+ {x[:220]}" for x in r["added"][:10]]
        if r["removed"]:
            lines.append(f"\nKikerült ({len(r['removed'])}):")
            lines += [f"- {x[:220]}" for x in r["removed"][:10]]
        return {"text": "\n".join(lines)}

    def t_index(collection, folder, agent=None):
        if kb is None:
            raise DocOpsError("a tudástár nincs bekötve")
        r = kb.index_folder(collection, folder, agent)
        txt = (f"A(z) „{collection}” gyűjtemény figyeli a mappát: {folder}\n{r['new']} új, {r['changed']} változott, "
               f"{r['same']} változatlan fájl" + (f"; szemantikus index: {r['embedded']} rész" if r["embedded"] else ""))
        if r["errors"]:
            txt += "\nNem sikerült: " + "; ".join(r["errors"][:8])
        if r["note"]:
            txt += "\n" + r["note"]
        return {"text": txt + f"\nKérdezz így: „mit ír a(z) {collection} …?”"}

    U = dict(untrusted_output=True, sensitive=True)
    tb.add(Tool("doc.ocr", "szövegfelismerés képről vagy szkennelt PDF-ről – Windows OCR, Tesseract tartalékkal, helyben (path? – üresen: állapot, lang?: hu)", "read",
                {"path": (str, False), "lang": (str, False)}, guard(t_ocr), **U))
    tb.add(Tool("doc.extract_fields", "mezők kinyerése dokumentumból: adószám, IBAN, dátumok, összegek, bizonylatszám, cég (path? | text?, fields?)",
                "read", {"path": (str, False), "text": (str, False), "fields": (str, False)}, guard(t_fields), **U))
    tb.add(Tool("doc.table_extract", "táblázatok megmutatása egy dokumentumból (path)", "read", {"path": (str, True)}, guard(t_tables), **U))
    tb.add(Tool("doc.classify", "dokumentum besorolása: számla, szállítólevél, megrendelés, ajánlat, szerződés, szabvány … (path? | text?)", "read",
                {"path": (str, False), "text": (str, False)}, guard(t_classify), **U))
    tb.add(Tool("doc.dedupe", "duplikált és szinte azonos dokumentumok keresése egy mappában – nem töröl (folder)", "read",
                {"folder": (str, True)}, guard(t_dedupe)))
    tb.add(Tool("doc.redact", "személyes/érzékeny adatok kitakarása egy MÁSOLATBAN a Kimenet mappába, előnézettel (path, words?: nevek ;-vel)",
                "write", {"path": (str, True), "words": (str, False)}, guard(t_redact), sensitive=True, confirm=True,
                preview=lambda **kw: _safe_pv(kw), prepare=prep_redact))
    tb.add(Tool("doc.index", "egy mappa betöltése tudástár-gyűjteménybe és figyelése (collection, folder, agent?)", "write",
                {"collection": (str, True), "folder": (str, True), "agent": (str, False)}, guard(t_index), sensitive=True))
    tb.add(Tool("doc.compare", "két dokumentumverzió összevetése: módosult, új és kikerült részek, számváltozások kiemelve (old, new)", "read",
                {"old": (str, True), "new": (str, True)}, guard(t_compare), **U))
