"""Iratok szövege: PDF, Word, Excel, PowerPoint, LibreOffice, levél, weblap, sima szöveg, és képek a Windows beépített felismerőjével.

A fájl idegen adat, ezért külön folyamat olvassa (`python -m alfred.olvaso`), időkorláttal: egy hibás irat legfeljebb azt állítja meg, Alfrédot nem.
"""

from __future__ import annotations

import email
import email.policy
import io
import json
import os
import queue
import re
import subprocess
import sys
import threading
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as X

from . import pdf

SZOVEGES = {".txt", ".md", ".csv", ".log"}
IRODAI = {".docx", ".xlsx", ".pptx", ".odt", ".ods", ".odp"}
KEP = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}
TIPUSOK = SZOVEGES | IRODAI | KEP | {".pdf", ".html", ".htm", ".eml", ".rtf"}
FAJL_MB, SZOVEG_MAX, OCR_OLDAL = 40, 2_000_000, 10
OCR = Path(__file__).with_name("ocr.ps1")


class OlvasoHiba(Exception):
    """Emberi nyelvű ok, amiért egy irat nem olvasható. Az `ujra` jelzi, ha később sikerülhet (például most nyitva van)."""

    def __init__(self, szoveg: str, ujra: bool = False):
        super().__init__(szoveg)
        self.ujra = ujra


def _kodolas(b: bytes) -> str:
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return b.decode("utf-16", "replace")
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("cp1250", "replace")  # régi magyar Windows-fájl


# --- irodai fájlok: tömörített XML
_nev = lambda e: e.tag.rsplit("}", 1)[-1]  # noqa: E731


def _zip(b: bytes) -> zipfile.ZipFile:
    try:
        z = zipfile.ZipFile(io.BytesIO(b))
    except zipfile.BadZipFile as h:
        raise OlvasoHiba("A fájl sérült, vagy jelszó védi.") from h
    if sum(i.file_size for i in z.infolist()) > 300_000_000:
        raise OlvasoHiba("Kibontva túl nagy.")
    return z


def _xml(z: zipfile.ZipFile, nev: str):
    try:
        return X.fromstring(z.read(nev))
    except KeyError:
        return None
    except X.ParseError as h:
        raise OlvasoHiba("A fájl sérült.") from h


def _bekezdes(e) -> str:
    ki = []
    for x in e.iter():
        n = _nev(x)
        if n == "t" and x.text:
            ki.append(x.text)
        elif n == "tab":
            ki.append("   ")
        elif n in ("br", "cr"):
            ki.append("\n")
    return "".join(ki)


def _word_test(e, ki: list[str]) -> None:
    for x in e:
        n = _nev(x)
        if n == "p":
            ki.append(_bekezdes(x))
        elif n == "tbl":
            for sor in (y for y in x if _nev(y) == "tr"):
                cellak = []
                for c in (y for y in sor if _nev(y) == "tc"):
                    belso: list[str] = []
                    _word_test(c, belso)
                    cellak.append(" ".join(" ".join(belso).split()))
                ki.append("   ".join(cellak))
        elif n in ("sdt", "sdtContent", "body", "ins", "txbxContent"):
            _word_test(x, ki)


def _docx(b: bytes) -> list[str]:
    z, ki = _zip(b), []
    for nev in sorted(n for n in z.namelist() if re.fullmatch(r"word/(?:header\d*|document|footer\d*|footnotes)\.xml", n)):
        if (g := _xml(z, nev)) is not None:
            _word_test(g if "document" not in nev else next((x for x in g if _nev(x) == "body"), g), ki)
    return ["\n".join(ki)]


def _datum(n: float) -> str:
    from datetime import datetime, timedelta
    d = datetime(1899, 12, 30) + timedelta(days=n)
    return d.strftime("%Y.%m.%d." if d.hour == d.minute == 0 else "%Y.%m.%d. %H:%M")


def _xlsx(b: bytes) -> list[str]:
    z = _zip(b)
    kozos = [_bekezdes(x) for x in (_xml(z, "xl/sharedStrings.xml") if "xl/sharedStrings.xml" in z.namelist() else [])]
    datumos, st = set(), _xml(z, "xl/styles.xml")
    if st is not None:
        sajat = {int(x.get("numFmtId", 0)) for x in st.iter() if _nev(x) == "numFmt" and re.search(r"[ymdhéhn]", re.sub(r'"[^"]*"|\[[^\]]*\]', "", x.get("formatCode", "")).lower().replace("general", "")) and "0" not in x.get("formatCode", "")}
        xfs = next((x for x in st if _nev(x) == "cellXfs"), [])
        datumos = {i for i, x in enumerate(xfs) if (f := int(x.get("numFmtId", 0))) in sajat or 14 <= f <= 22}
    fuzet, kapcs = _xml(z, "xl/workbook.xml"), _xml(z, "xl/_rels/workbook.xml.rels")
    if fuzet is None:
        raise OlvasoHiba("A fájl sérült.")
    hol = {x.get("Id"): x.get("Target", "") for x in (kapcs if kapcs is not None else [])}
    ki = []
    for lap in (x for x in fuzet.iter() if _nev(x) == "sheet"):
        cel = hol.get(next((v for k, v in lap.attrib.items() if k.endswith("}id")), ""), "").lstrip("/")
        g = _xml(z, cel if cel.startswith("xl/") else "xl/" + cel)
        sorok, db = [lap.get("name", "")], 0
        for sor in (x for x in (g.iter() if g is not None else []) if _nev(x) == "row"):
            cellak = []
            for c in sor:
                t, v = c.get("t"), next((x.text for x in c if _nev(x) == "v"), None)
                if t == "s" and v and v.isdigit() and int(v) < len(kozos):
                    v = kozos[int(v)]
                elif t == "inlineStr":
                    v = _bekezdes(c)
                elif v and t in (None, "n"):
                    try:
                        n = float(v)
                        v = _datum(n) if int(c.get("s", 0)) in datumos and 1 <= n < 2958466 else f"{n:.10g}"
                    except (ValueError, OverflowError):
                        pass
                if v:
                    cellak.append(" ".join(v.split()))
            if cellak:
                sorok.append("   ".join(cellak))
            db += 1
            if db >= 20000:
                break
        ki.append("\n".join(sorok))
    return ki


def _pptx(b: bytes) -> list[str]:
    z = _zip(b)
    diak = sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)), key=lambda n: int(re.search(r"\d+", n)[0]))
    return ["\n".join(_bekezdes(p) for p in _xml(z, n).iter() if _nev(p) == "p") for n in diak]


def _odf(b: bytes) -> list[str]:
    g, ki = _xml(_zip(b), "content.xml"), []
    if g is None:
        raise OlvasoHiba("A fájl sérült.")

    def jar(e) -> None:
        for x in e:
            n = _nev(x)
            if n in ("p", "h"):
                ki.append("".join(x.itertext()))
            elif n == "table-row":
                ki.append("   ".join(filter(None, (" ".join("".join(c.itertext()).split()) for c in x))))
            else:
                jar(x)

    jar(g)
    return ["\n".join(ki)]


def _rtf(b: bytes) -> list[str]:
    s = b.decode("latin-1")
    s = re.sub(r"\{\\\*[^{}]*\}|\{\\(?:fonttbl|colortbl|stylesheet|info|pict)(?:[^{}]|\{[^{}]*\})*\}", "", s)
    s = re.sub(r"\\u(-?\d+)\??", lambda m: chr(int(m[1]) % 65536), s)
    s = re.sub(r"\\'([0-9a-fA-F]{2})", lambda m: bytes([int(m[1], 16)]).decode("cp1250", "replace"), s)
    s = re.sub(r"\\(?:par|line|row)\b ?", "\n", re.sub(r"\\(?:tab|cell)\b ?", "   ", s))
    return [re.sub(r"\\[a-zA-Z]+-?\d* ?|[{}]", "", s)]


class _Lap(HTMLParser):
    """Weblap szövege: a táblázat cellái közé három szóköz kerül, mint a többi fajtánál."""
    SOR = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "table", "section", "article", "header", "footer"}

    def __init__(self):
        super().__init__()
        self.ki, self.rejt = [], 0

    def handle_starttag(self, cimke, _):
        self.rejt += cimke in ("script", "style", "template")
        self.ki.append("\n" if cimke in self.SOR else " " if cimke == "span" else "")

    def handle_endtag(self, cimke):
        if cimke in ("script", "style", "template") and self.rejt:
            self.rejt -= 1
        self.ki.append("   " if cimke in ("td", "th") else "\n" if cimke in self.SOR else "")

    def handle_data(self, szoveg):
        if not self.rejt:
            self.ki.append(re.sub(r"\s+", " ", szoveg))


def _html(szoveg: str) -> str:
    p = _Lap()
    p.feed(szoveg)
    return "\n".join(s.strip() for s in "".join(p.ki).split("\n"))


def _eml(b: bytes) -> list[str]:
    from .posta import szovege
    m = email.message_from_bytes(b, policy=email.policy.default)
    return [f"Feladó: {m['From']}\nCímzett: {m['To']}\nTárgy: {m['Subject']}\nDátum: {m['Date']}\n\n{szovege(m)}"]


# --- kép: a Windows saját felismerője, a gépen
def _ocr(ut: Path, oldalak: int = OCR_OLDAL) -> tuple[list[str], str]:
    """Oldalanként a szöveg, és egy megjegyzés, ha a felismerés pontatlan lehet."""
    if sys.platform != "win32":
        raise OlvasoHiba("Képről olvasni csak Windowson tudok.")
    f = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(OCR), "-Ut", str(ut), "-Oldalak", str(oldalak)],
                       capture_output=True, timeout=170, creationflags=0x08000000)
    return ocr_sorok(f.stdout.decode("utf-8", "replace"))


def ocr_sorok(ki: str) -> tuple[list[str], str]:
    """A felismerő szavai helyükkel jönnek; ebből ugyanúgy lesznek sorok, mint a PDF-nél."""
    lapok: dict[int, list] = {}
    gond = ""
    if not ki.strip():
        raise OlvasoHiba("A Windows szövegfelismerője nem indult el.")
    for sor in ki.splitlines():
        d = sor.split("\t")
        if d[0] == "HIBA":
            raise OlvasoHiba({"nyelv": "A Windowsban nincs szövegfelismerő nyelv. Gépház, Idő és nyelv, Nyelv: a magyarnál telepítsd az optikai karakterfelismerést."}.get(d[-1], "A képet nem sikerült elolvasni."))
        if d[0] == "SZO" and len(d) == 7:
            x, y, w, h = map(float, d[2:6])
            lapok.setdefault(int(d[1]), []).append((x, -(y + h / 2), x + w, h, d[6]))
        elif d[0] == "OLDAL":
            lapok.setdefault(int(d[1]), [])
        elif d[0] == "NYELV" and not d[1].lower().startswith("hu"):
            gond = "A Windowsban nincs magyar felismerőnyelv, ezért pontatlan lehet. Gépház, Idő és nyelv, Nyelv: a magyarnál telepítsd az optikai karakterfelismerést."
    ki_ = []
    for _, l in sorted(lapok.items()):
        atlag = sorted(d[3] for d in l)[len(l) // 2] if l else 1
        s = pdf.sorokba([(b, y, j, atlag, s) for b, y, j, _, s in l])
        # Gyakori tévesztések: a számban álló „ooo” nulla, az „å” pedig magyar szövegben „á”.
        ki_.append(re.sub(r"(?<=\d )[oO]{3}(?!\w)", "000", s).replace("å", "á").replace("Å", "Á"))
    return ki_, gond


def _ures(s: str) -> bool:
    """Szkennelt oldal vagy olvashatatlan betűkészlet: alig van benne valódi betű."""
    jo = sum(c.isalnum() for c in s)
    return jo < 25 or s.count("\ufffd") > jo * .2


def olvas(ut: Path, ocr=_ocr) -> dict:
    """{"oldalak": [...], "kep": igaz, ha képről olvastuk, "gond": megjegyzés}"""
    vegz = ut.suffix.lower()
    if vegz not in TIPUSOK:
        raise OlvasoHiba("Ezt a fajta fájlt nem tudom elolvasni.")
    if ut.stat().st_size > FAJL_MB * 1_000_000:
        raise OlvasoHiba(f"Túl nagy, legfeljebb {FAJL_MB} MB lehet.")
    kep, gond = vegz in KEP, ""
    if kep:
        lapok, gond = ocr(ut)
    else:
        b = ut.read_bytes()
        if vegz == ".pdf":
            try:
                lapok = pdf.oldalak(b)
            except (pdf.PdfHiba, RecursionError) as h:
                lapok, gond = [], str(h)
            rossz = [i for i, s in enumerate(lapok) if _ures(s)]
            if not lapok or len(rossz) > len(lapok) / 2:  # szkennelt irat
                try:
                    uj, megj = ocr(ut)
                    lapok = [n if i >= len(lapok) or i in rossz else lapok[i] for i, n in enumerate(uj)] + lapok[len(uj):]
                    kep, gond = True, megj
                except (OlvasoHiba, subprocess.TimeoutExpired, OSError) as h:
                    gond = gond or f"Szkennelt irat. {h}" if isinstance(h, OlvasoHiba) else "Szkennelt irat, most nem sikerült elolvasni."
        elif vegz in SZOVEGES:
            lapok = [_kodolas(b)]
        elif vegz in (".html", ".htm"):
            lapok = [_html(_kodolas(b))]
        else:
            lapok = {".docx": _docx, ".xlsx": _xlsx, ".pptx": _pptx, ".odt": _odf, ".ods": _odf, ".odp": _odf, ".rtf": _rtf, ".eml": _eml}[vegz](b)
    ki, marad = [], SZOVEG_MAX
    for s in lapok:
        s = s.replace("\r\n", "\n").replace("\r", "\n")
        s = re.sub(r"\n{3,}", "\n\n", re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", s)).strip()[:marad]
        marad -= len(s)
        ki.append(s)
    return {"oldalak": ki, "kep": kep, "gond": gond}


def fomunka(be=None, ki=None) -> None:
    """A munkásfolyamat: soronként egy kérés, soronként egy válasz."""
    be, ki = be or sys.stdin.buffer, ki or sys.stdout.buffer
    sys.setrecursionlimit(3000)
    for sor in be:
        ut = Path(json.loads(sor)["ut"])
        try:
            v = olvas(ut)
        except OlvasoHiba as h:
            v = {"hiba": str(h)}
        except (OSError, subprocess.SubprocessError):
            v = {"hiba": "Most nem érem el ezt a fájlt.", "ujra": True}
        except Exception as h:  # noqa: BLE001  (idegen fájl bármit okozhat; a típusa elég a naplóhoz)
            v = {"hiba": "Nem sikerült elolvasni.", "reszlet": type(h).__name__}
        ki.write(json.dumps(v).encode() + b"\n")
        ki.flush()


class Olvaso:
    """A munkásfolyamat kezelője. Ha egy fájlnál elakad, kilőjük, és a következőnél újat indítunk."""

    def __init__(self, ido: float = 200):
        self.ido, self._f, self._sor, self._zar = ido, None, queue.Queue(), threading.Lock()

    def _indit(self) -> None:
        extra = {"creationflags": 0x08000000 | 0x00004000} if sys.platform == "win32" else {}  # ablak nélkül, kisebb elsőbbséggel
        python = sys.executable
        if sys.platform == "win32" and python.lower().endswith("pythonw.exe") and os.path.isfile(python[:-5] + ".exe"):
            python = python[:-5] + ".exe"
        self._f = subprocess.Popen([python, "-I", "-c", f"import sys; sys.path.insert(0, {str(Path(__file__).parent.parent)!r}); from alfred.olvaso import fomunka; fomunka()"],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **extra)
        self._sor = queue.Queue()
        f, sor = self._f, self._sor

        def olvaso_szal() -> None:
            for s in f.stdout:
                sor.put(s)
            sor.put(None)

        threading.Thread(target=olvaso_szal, daemon=True).start()

    def olvas(self, ut: Path) -> dict:
        with self._zar:
            if self._f is None or self._f.poll() is not None:
                self._indit()
            try:
                self._f.stdin.write(json.dumps({"ut": str(ut)}).encode() + b"\n")
                self._f.stdin.flush()
                v = self._sor.get(timeout=self.ido)
            except (queue.Empty, OSError):
                v = None
            if v is None:
                self._leall()
                raise OlvasoHiba("Ennek a fájlnak az olvasása elakadt, kihagytam.")
        v = json.loads(v)
        if "hiba" in v:
            raise OlvasoHiba(v["hiba"], v.get("ujra", False))
        return v

    def _leall(self) -> None:
        f, self._f = self._f, None
        if f:
            f.kill()
            f.wait(10)
            for x in (f.stdin, f.stdout):
                try:
                    x.close()
                except OSError:
                    pass

    def leall(self) -> None:
        if f := self._f:
            f.kill()  # nem várjuk meg, amíg az éppen olvasott fájllal végez
        with self._zar:
            self._leall()


if __name__ == "__main__":
    fomunka()
