"""Szöveg kiolvasása PDF-ből, külső csomag nélkül. Megjeleníteni nem tud, csak a szöveget szedi ki, sorokba rendezve.

A fájl idegen adat: minden mélység és méret korlátos, a hibás részt kihagyjuk. Külön folyamatban fut (olvaso.py), időkorláttal.
"""

from __future__ import annotations

import base64
import math
import re
import unicodedata
import zlib

MELY, LEGFELJEBB, OLDALAK = 12, 60_000_000, 400


class PdfHiba(Exception):
    pass


class Nev(str):
    """PDF-név, például /Type."""


class Szo(str):
    """Kulcsszó vagy művelet, például Tj."""


class Hiv:
    __slots__ = ("n",)

    def __init__(self, n: int):
        self.n = n


_TOK = re.compile(rb"(?:[\x00\t\n\x0c\r ]+|%[^\r\n]*)*(<<|>>|[\[\]{}]|/[^\x00\t\n\x0c\r ()<>\[\]{}/%]*|\(|<[0-9A-Fa-f\x00\t\n\x0c\r ]*>|[^\x00\t\n\x0c\r ()<>\[\]{}/%]+|[<>)])")
_SZAM = re.compile(rb"[+-]?(?:\d+\.?\d*|\.\d+)$")
_HIV = re.compile(rb"[\x00\t\n\x0c\r ]+(\d+)[\x00\t\n\x0c\r ]+R(?![A-Za-z])")
_ESC = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f"}
_VEGE = object()


class _Olvas:
    """Elemek sorban: számok, nevek, szövegek, listák, szótárak, kulcsszavak."""

    def __init__(self, b: bytes, p: int = 0, hivatkozas: bool = True):
        self.b, self.p, self.hiv = b, p, hivatkozas

    def _szoveg(self) -> bytes:
        b, p, mely, ki = self.b, self.p, 1, bytearray()
        while p < len(b):
            c = b[p:p + 1]
            if c == b"\\":
                k = b[p + 1:p + 2]
                m = re.compile(rb"[0-7]{1,3}").match(b, p + 1)
                if m:
                    ki.append(int(m[0], 8) & 255)
                    p = m.end()
                    continue
                if k in (b"\r", b"\n"):
                    p += 3 if b[p + 1:p + 3] == b"\r\n" else 2
                    continue
                ki += _ESC.get(k, k)
                p += 2
                continue
            if c == b"(":
                mely += 1
            elif c == b")":
                mely -= 1
                if not mely:
                    p += 1
                    break
            ki += c
            p += 1
        self.p = p
        return bytes(ki)

    def kov(self, mely: int = 0):
        m = _TOK.match(self.b, self.p)
        if not m:
            self.p = len(self.b)
            return _VEGE
        t, self.p = m[1], m.end()
        e = t[:1]
        if e == b"/":
            return Nev(re.sub(rb"#([0-9A-Fa-f]{2})", lambda x: bytes([int(x[1], 16)]), t[1:]).decode("latin-1"))
        if e == b"(":
            return self._szoveg()
        if t == b"<<":
            d: dict = {}
            while mely < MELY * 4:
                k = self.kov(mely + 1)
                if k is _VEGE or isinstance(k, Szo) and k == ">>":
                    break
                v = self.kov(mely + 1)
                if v is _VEGE:
                    break
                if isinstance(v, Szo) and v == ">>":
                    break
                if isinstance(k, Nev):
                    d[str(k)] = v
            return d
        if e == b"[":
            l: list = []
            while mely < MELY * 4:
                v = self.kov(mely + 1)
                if v is _VEGE or isinstance(v, Szo) and v == "]":
                    break
                l.append(v)
            return l
        if e == b"<" and len(t) > 1:
            h = re.sub(rb"[^0-9A-Fa-f]", b"", t)
            return bytes.fromhex((h + b"0" * (len(h) % 2)).decode())
        if _SZAM.match(t):
            if self.hiv and t.isdigit() and (r := _HIV.match(self.b, self.p)):
                self.p = r.end()
                return Hiv(int(t))
            return float(t) if b"." in t else int(t)
        return {b"true": True, b"false": False, b"null": None}[t] if t in (b"true", b"false", b"null") else Szo(t.decode("latin-1"))


# --- betűk
_EKEZET = {"acute": "\u0301", "grave": "\u0300", "circumflex": "\u0302", "dieresis": "\u0308", "tilde": "\u0303", "hungarumlaut": "\u030b", "caron": "\u030c", "cedilla": "\u0327",
           "ring": "\u030a", "ogonek": "\u0328", "breve": "\u0306", "macron": "\u0304"}
_JEL = dict(zip("space exclam quotedbl numbersign dollar percent ampersand quotesingle parenleft parenright asterisk plus comma hyphen period slash zero one two three four five six seven eight nine colon "
                "semicolon less equal greater question at".split(), " !\"#$%&'()*+,-./0123456789:;<=>?@"))
_JEL |= {"bracketleft": "[", "bracketright": "]", "underscore": "_", "braceleft": "{", "braceright": "}", "bar": "|", "backslash": "\\", "asciitilde": "~", "asciicircum": "^", "grave": "`", "quoteleft": "‘", "quoteright": "’",
         "quotedblleft": "“", "quotedblright": "”", "quotedblbase": "„", "quotesinglbase": "‚", "endash": "–", "emdash": "—", "minus": "−", "bullet": "•", "ellipsis": "…", "degree": "°", "section": "§", "Euro": "€", "euro": "€",
         "copyright": "©", "registered": "®", "trademark": "™", "plusminus": "±", "multiply": "×", "divide": "÷", "mu": "µ", "twosuperior": "²", "threesuperior": "³", "onesuperior": "¹", "guillemotleft": "«", "guillemotright": "»",
         "fi": "fi", "fl": "fl", "ff": "ff", "ffi": "ffi", "ffl": "ffl", "germandbls": "ß", "nbspace": " ", "softhyphen": "-", "sfthyphen": "-", "onehalf": "½", "onequarter": "¼", "threequarters": "¾", "diameter": "⌀", "lessequal": "≤",
         "greaterequal": "≥", "notequal": "≠", "periodcentered": "·", "Oslash": "Ø", "oslash": "ø", "dotlessi": "ı", "lslash": "ł", "Lslash": "Ł", "AE": "Æ", "ae": "æ", ".notdef": ""}


def _betu(nev: str) -> str:
    if len(nev) == 1:
        return nev
    if nev in _JEL:
        return _JEL[nev]
    nev = nev.split(".")[0]
    if m := re.fullmatch(r"(?:uni([0-9A-Fa-f]{4})+|u([0-9A-Fa-f]{4,6}))", nev):
        try:
            return chr(int(m[2] or nev[3:7], 16))
        except ValueError:
            return ""
    for ek, jel in _EKEZET.items():
        if nev.endswith(ek) and len(nev) == len(ek) + 1:
            return unicodedata.normalize("NFC", nev[0] + jel)
    return _JEL.get(nev, "")


def _kodlap(nev: str) -> dict[int, str]:
    kod = {"MacRomanEncoding": "mac_roman"}.get(nev, "cp1252")
    return {i: bytes([i]).decode(kod, "ignore") for i in range(256)}


def _utf16(b: bytes) -> str:
    return b.decode("utf-16-be", "ignore")


def _cmap(b: bytes) -> tuple[dict[int, str], int]:
    """ToUnicode tábla: kódból szöveg; és hogy hány bájtos egy kód."""
    ki: dict[int, str] = {}
    hossz = 0
    o = _Olvas(b, hivatkozas=False)
    sor: list = []
    while (t := o.kov()) is not _VEGE and len(ki) < 70000:
        if not isinstance(t, Szo):
            sor.append(t)
            continue
        if t == "endcodespacerange":
            hossz = max([hossz, *(len(x) for x in sor if isinstance(x, bytes))])
        elif t == "endbfchar":
            for k, v in zip(sor[::2], sor[1::2]):
                if isinstance(k, bytes) and isinstance(v, bytes):
                    ki[int.from_bytes(k, "big")] = _utf16(v)
        elif t == "endbfrange":
            for a, z, v in zip(sor[::3], sor[1::3], sor[2::3]):
                if not (isinstance(a, bytes) and isinstance(z, bytes)):
                    continue
                k, m = int.from_bytes(a, "big"), int.from_bytes(z, "big")
                if isinstance(v, list):
                    for i, x in enumerate(v[:m - k + 1]):
                        if isinstance(x, bytes):
                            ki[k + i] = _utf16(x)
                elif isinstance(v, bytes) and v and m - k < 65536:
                    alap = int.from_bytes(v[-2:], "big")
                    for i in range(m - k + 1):
                        ki[k + i] = _utf16(v[:-2] + ((alap + i) & 0xFFFF).to_bytes(2, "big"))
        sor = []
    return ki, hossz


def _becsult(kar: str) -> int:
    """A beépített betűkhöz (Helvetica, Times) a fájl nem ad szélességet: ennyi nagyjából."""
    return 278 if kar in " ,.:;!|ijlItf/()[]-'" else 850 if kar in "mwMW@%" else 556 if not kar.isupper() else 680


class _Betukeszlet:
    def __init__(self, pdf: "Pdf", d: dict):
        self.ossz = d.get("Subtype") == "Type0"
        self.szel: dict[int, float] = {}
        self.alap = 1000.0 if self.ossz else 0.0
        tu = pdf.old(d.get("ToUnicode"))
        self.tabla, hossz = _cmap(pdf.adat(tu)) if isinstance(tu, tuple) else ({}, 0)
        self.bajt = 2 if self.ossz else 1
        self.skala = .001
        if self.ossz:
            if hossz == 1:
                self.bajt = 1
            al = pdf.old((pdf.old(d.get("DescendantFonts")) or [None])[0]) or {}
            self.alap = _sz(pdf.old(al.get("DW")), 1000)
            w, i = pdf.old(al.get("W")) or [], 0
            while i + 1 < len(w):
                a, b = pdf.old(w[i]), pdf.old(w[i + 1])
                if isinstance(b, list):
                    for k, x in enumerate(b):
                        self.szel[int(_sz(a)) + k] = _sz(pdf.old(x))
                    i += 2
                elif i + 2 < len(w):
                    x = _sz(pdf.old(w[i + 2]))
                    for k in range(int(_sz(a)), min(int(_sz(b)), int(_sz(a)) + 70000) + 1):
                        self.szel[k] = x
                    i += 3
                else:
                    break
            return
        kod = pdf.old(d.get("Encoding"))
        alapkod = kod.get("BaseEncoding") if isinstance(kod, dict) else kod
        t = _kodlap(str(alapkod or ""))
        if isinstance(kod, dict):
            n = 0
            for x in pdf.old(kod.get("Differences")) or []:
                x = pdf.old(x)
                if isinstance(x, Nev):
                    t[n] = _betu(x)
                    n += 1
                elif isinstance(x, (int, float)):
                    n = int(x)
        self.tabla = {**t, **self.tabla}
        elso = int(_sz(pdf.old(d.get("FirstChar"))))
        self.szel = {elso + i: _sz(pdf.old(x)) for i, x in enumerate(pdf.old(d.get("Widths")) or [])}
        if d.get("Subtype") == "Type3":
            m = pdf.old(d.get("FontMatrix")) or [.001]
            self.skala = abs(_sz(m[0], .001)) or .001

    def bont(self, b: bytes) -> list[tuple[str, float, bool]]:
        """Kódonként: szöveg, szélesség (betűméretre vetítve), és hogy szóköz-e."""
        ki = []
        for i in range(0, len(b) - self.bajt + 1, self.bajt):
            k = int.from_bytes(b[i:i + self.bajt], "big")
            sz = self.tabla.get(k, "\ufffd" if self.ossz else "")
            w = self.szel.get(k)
            if w is None:
                w = self.alap or (_becsult(sz) if sz and not self.szel else 0)
            ki.append((sz, w * self.skala, self.bajt == 1 and k == 32))
        return ki


def _sz(v, alap: float = 0) -> float:
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e9 else alap


def _szor(a, b):
    return (a[0] * b[0] + a[1] * b[2], a[0] * b[1] + a[1] * b[3], a[2] * b[0] + a[3] * b[2], a[2] * b[1] + a[3] * b[3], a[4] * b[0] + a[5] * b[2] + b[4], a[4] * b[1] + a[5] * b[3] + b[5])


class Pdf:
    def __init__(self, b: bytes):
        if b"%PDF" not in b[:2048]:
            raise PdfHiba("Ez nem PDF.")
        self.b, self.obj, self.kesz, self._betuk = b, {}, {}, {}
        self.kibontva = 0
        fej: dict = {}
        for m in re.finditer(rb"(?<!\d)(\d{1,9})[\x00\t\n\x0c\r ]+\d{1,5}[\x00\t\n\x0c\r ]+obj\b|\btrailer\b", b):
            if m[1] is None:
                t = _Olvas(b, m.end()).kov()
                if isinstance(t, dict):
                    fej |= t
                continue
            n = int(m[1])
            self.obj[n] = m.end()
            self.kesz.pop(n, None)
            eleje = b[m.end():m.end() + 400]
            if b"ObjStm" in eleje:
                self._csomag(n)
            elif b"/XRef" in eleje and isinstance(x := self.old(Hiv(n)), tuple):
                fej |= x[0]
        if fej.get("Encrypt") is not None:
            raise PdfHiba("Ez a PDF védett, a szövege nem olvasható ki közvetlenül.")
        self.fej = fej

    # --- objektumok
    def _csomag(self, n: int) -> None:
        s = self.old(Hiv(n))
        if not isinstance(s, tuple) or s[0].get("Type") != "ObjStm":
            return
        d = self.adat(s)
        elso, db = int(_sz(self.old(s[0].get("First")))), int(_sz(self.old(s[0].get("N"))))
        o = _Olvas(d, hivatkozas=False)
        parok = [(o.kov(), o.kov()) for _ in range(min(db, 100000))]
        for az, hol in parok:
            if isinstance(az, int) and isinstance(hol, int):
                self.obj[az] = (d, elso + hol)
                self.kesz.pop(az, None)

    def old(self, v, mely: int = 0):
        """Hivatkozás feloldása. Adatfolyamnál (szótár, a kezdete a fájlban) pár jön vissza."""
        if not isinstance(v, Hiv):
            return v
        if v.n in self.kesz:
            return self.kesz[v.n]
        hol = self.obj.get(v.n)
        if hol is None or mely > MELY:
            return None
        if isinstance(hol, tuple):
            ki = _Olvas(*hol).kov()
        else:
            o = _Olvas(self.b, hol)
            ki = o.kov()
            m = re.compile(rb"[\x00\t\n\x0c\r ]*stream(?:\r\n|\n|\r)?").match(self.b, o.p) if isinstance(ki, dict) else None
            if m:
                ki = (ki, m.end())
        if isinstance(ki, Hiv):
            ki = self.old(ki, mely + 1)
        self.kesz[v.n] = None if ki is _VEGE else ki
        return self.kesz[v.n]

    def adat(self, s) -> bytes:
        """Egy adatfolyam kibontott tartalma. Amit nem ismerünk (kép), abból üres lesz."""
        if not isinstance(s, tuple):
            return b""
        d, hol = s
        hossz = self.old(d.get("Length"))
        vege = hol + hossz if isinstance(hossz, int) and 0 <= hossz <= len(self.b) - hol else -1
        if vege < 0 or not re.match(rb"[\x00\t\n\x0c\r ]*endstream", self.b[vege:vege + 20]):
            vege = self.b.find(b"endstream", hol)
            vege = len(self.b) if vege < 0 else vege
        b = self.b[hol:vege]
        szurok = self.old(d.get("Filter")) or []
        for f in szurok if isinstance(szurok, list) else [szurok]:
            f = self.old(f)
            if f in ("FlateDecode", "Fl"):
                k, ki = zlib.decompressobj(), b""
                try:
                    ki = k.decompress(b, max(1, LEGFELJEBB - self.kibontva))
                except zlib.error:
                    try:  # sérült fejléc: a nyers adat még olvasható lehet
                        ki = zlib.decompressobj(-15).decompress(b[2:], max(1, LEGFELJEBB - self.kibontva))
                    except zlib.error:
                        return b""
                b = ki
                self.kibontva += len(b)
                if self.kibontva >= LEGFELJEBB:
                    raise PdfHiba("Ez a PDF túl nagy.")
            elif f in ("ASCII85Decode", "A85"):
                try:
                    b = base64.a85decode(re.sub(rb"\s", b"", b).split(b"~>")[0].removeprefix(b"<~"))
                except ValueError:
                    return b""
            elif f in ("ASCIIHexDecode", "AHx"):
                h = re.sub(rb"[^0-9A-Fa-f]", b"", b.split(b">")[0])
                b = bytes.fromhex((h + b"0" * (len(h) % 2)).decode())
            else:
                return b""
        p = self.old(d.get("DecodeParms"))
        if isinstance(p, dict) and _sz(self.old(p.get("Predictor"))) >= 10:
            return _png(b, int(_sz(self.old(p.get("Columns")), 1)))
        return b

    # --- oldalak
    def oldalak(self) -> list[tuple[dict, dict]]:
        ki: list = []
        latott: set[int] = set()

        def jar(v, orok: dict, mely: int) -> None:
            if isinstance(v, Hiv):
                if v.n in latott:
                    return
                latott.add(v.n)
            d = self.old(v)
            if not isinstance(d, dict) or mely > 40 or len(ki) >= OLDALAK:
                return
            orok = {**orok, **{k: d[k] for k in ("Resources", "Rotate", "MediaBox") if k in d}}
            if (gy := self.old(d.get("Kids"))) and isinstance(gy, list):
                for x in gy:
                    jar(x, orok, mely + 1)
            elif d.get("Type") in ("Page", None) or "Contents" in d:
                ki.append((d, orok))

        gyoker = self.old(self.fej.get("Root"))
        if isinstance(gyoker, dict):
            jar(gyoker.get("Pages"), {}, 0)
        if not ki:  # sérült fa: az oldalakat egyenként keressük meg
            for n in sorted(self.obj):
                d = self.old(Hiv(n))
                if isinstance(d, dict) and d.get("Type") == "Page":
                    ki.append((d, d))
        return ki[:OLDALAK]

    def _betu(self, v) -> _Betukeszlet | None:
        kulcs = v.n if isinstance(v, Hiv) else id(v)
        if kulcs not in self._betuk:
            d = self.old(v)
            try:
                self._betuk[kulcs] = _Betukeszlet(self, d) if isinstance(d, dict) else None
            except (TypeError, ValueError, KeyError, IndexError, AttributeError):
                self._betuk[kulcs] = None
        return self._betuk[kulcs]

    def szovegek(self, oldal: dict, orok: dict) -> list[tuple[float, float, float, float, str]]:
        """Egy oldal szövegdarabjai: bal, alapvonal, jobb, betűméret, szöveg."""
        t = self.old(oldal.get("Contents"))
        reszek = t if isinstance(t, list) else [oldal.get("Contents")]
        tart = b"\n".join(self.adat(self.old(x)) for x in reszek)
        ki: list = []
        forg = int(_sz(self.old(orok.get("Rotate")))) % 360
        ctm = {90: (0, -1, 1, 0, 0, 0), 180: (-1, 0, 0, -1, 0, 0), 270: (0, 1, -1, 0, 0, 0)}.get(forg, (1, 0, 0, 1, 0, 0))
        self._fut(tart, self.old(orok.get("Resources")) or {}, ctm, ki, 0)
        return ki

    def _fut(self, tart: bytes, forras: dict, ctm, ki: list, mely: int) -> None:
        betuk, xobj = self.old(forras.get("Font")) or {}, self.old(forras.get("XObject")) or {}
        o, sor, verem = _Olvas(tart, hivatkozas=False), [], []
        egys = (1, 0, 0, 1, 0, 0)
        tm = tlm = egys
        betu, meret, tc, tw, th, tl, mod = None, 1.0, 0.0, 0.0, 1.0, 0.0, 0

        def ir(b: bytes) -> None:
            nonlocal tm
            if betu is None:
                return
            m = _szor(tm, ctm)
            szoveg, elore = "", 0.0
            for sz, w, koz in betu.bont(b):
                szoveg += sz
                elore += (w * meret + tc + (tw if koz else 0)) * th
            irany = math.hypot(m[0], m[1]) or 1
            nagy = abs(meret) * (math.hypot(m[2], m[3]) or 1)
            # A baloldal és az alapvonal a szöveg saját irányában, így az elforgatott felirat is egy sor marad.
            c, s = m[0] / irany, m[1] / irany
            fok = round(math.degrees(math.atan2(s, c)) / 15) * 15
            if szoveg.strip() and nagy > .5 and mod != 7 or szoveg.isspace():
                x, y = m[4] * c + m[5] * s, -m[4] * s + m[5] * c
                ki.append((x, y - (fok % 360) * 1e5, x + elore * irany, nagy, szoveg))
            tm = _szor((1, 0, 0, 1, elore, 0), tm)

        while (t := o.kov()) is not _VEGE and len(ki) < 200000:
            if not isinstance(t, Szo):
                sor.append(t)
                if len(sor) > 2000:
                    sor = sor[-50:]
                continue
            try:
                if t == "Tj":
                    ir(sor[-1])
                elif t == "TJ":
                    for x in sor[-1]:
                        if isinstance(x, bytes):
                            ir(x)
                        else:
                            tm = _szor((1, 0, 0, 1, -_sz(x) / 1000 * meret * th, 0), tm)
                elif t == "Tf":
                    betu, meret = self._betu(betuk.get(sor[-2])), _sz(sor[-1], 1)
                elif t in ("Td", "TD"):
                    if t == "TD":
                        tl = -_sz(sor[-1])
                    tm = tlm = _szor((1, 0, 0, 1, _sz(sor[-2]), _sz(sor[-1])), tlm)
                elif t == "Tm":
                    tm = tlm = tuple(_sz(x) for x in sor[-6:])
                elif t == "T*":
                    tm = tlm = _szor((1, 0, 0, 1, 0, -tl), tlm)
                elif t in ("'", '"'):
                    if t == '"':
                        tw, tc = _sz(sor[-3]), _sz(sor[-2])
                    tm = tlm = _szor((1, 0, 0, 1, 0, -tl), tlm)
                    ir(sor[-1])
                elif t == "BT":
                    tm = tlm = egys
                elif t == "Tc":
                    tc = _sz(sor[-1])
                elif t == "Tw":
                    tw = _sz(sor[-1])
                elif t == "Tz":
                    th = _sz(sor[-1], 100) / 100
                elif t == "TL":
                    tl = _sz(sor[-1])
                elif t == "Tr":
                    mod = sor[-1]
                elif t == "cm":
                    ctm = _szor(tuple(_sz(x) for x in sor[-6:]), ctm)
                elif t == "q":
                    if len(verem) < 500:
                        verem.append((ctm, betu, meret, tc, tw, th, tl, mod))
                elif t == "Q" and verem:
                    ctm, betu, meret, tc, tw, th, tl, mod = verem.pop()
                elif t == "Do" and mely < 6:
                    x = self.old(xobj.get(sor[-1]))
                    if isinstance(x, tuple) and x[0].get("Subtype") == "Form":
                        m = self.old(x[0].get("Matrix")) or egys
                        self._fut(self.adat(x), self.old(x[0].get("Resources")) or forras, _szor(tuple(_sz(self.old(y)) for y in m), ctm), ki, mely + 1)
                elif t == "ID":  # beágyazott kép: átugorjuk
                    v = re.compile(rb"[\x00\t\n\x0c\r ]EI(?=[\x00\t\n\x0c\r ]|$)").search(o.b, o.p)
                    o.p = v.end() if v else len(o.b)
            except (IndexError, TypeError, ValueError, AttributeError):
                pass
            sor = []


def _png(b: bytes, oszlop: int) -> bytes:
    """PNG-szűrő visszafejtése (egy bájtos elemek)."""
    ki, elozo, n = bytearray(), bytearray(oszlop), oszlop + 1
    for i in range(0, len(b) - oszlop, n):
        f, s = b[i], bytearray(b[i + 1:i + n])
        for j in range(oszlop):
            a, fel, c = s[j - 1] if j else 0, elozo[j], elozo[j - 1] if j else 0
            if f == 1:
                s[j] = (s[j] + a) & 255
            elif f == 2:
                s[j] = (s[j] + fel) & 255
            elif f == 3:
                s[j] = (s[j] + (a + fel) // 2) & 255
            elif f == 4:
                p = a + fel - c
                s[j] = (s[j] + min((abs(p - a), 0, a), (abs(p - fel), 1, fel), (abs(p - c), 2, c))[2]) & 255
        ki += s
        elozo = s
    return bytes(ki)


def sorokba(darabok: list[tuple[float, float, float, float, str]]) -> str:
    """Szövegdarabokból sorok: ami egy alapvonalon van, az egy sor; a nagy hézag három szóköz lesz, így a táblázat oszlopai elválnak."""
    sorok: list[list] = []
    for d in sorted(darabok, key=lambda d: (-d[1], d[0])):
        if sorok and abs(sorok[-1][0][1] - d[1]) <= max(1.0, .45 * min(sorok[-1][0][3], d[3])):
            sorok[-1].append(d)
        else:
            sorok.append([d])
    ki, elozo = [], None
    for sor in sorok:
        sor.sort(key=lambda d: d[0])
        szoveg, jobb, utolso = "", None, None
        for bal, _, veg, meret, sz in sor:
            if utolso and sz == utolso[1] and abs(bal - utolso[0]) < .12 * meret:
                continue  # árnyékolt vagy kétszer rajzolt betű
            if jobb is not None:
                hezag = bal - jobb
                if hezag > 1.6 * meret:
                    szoveg = szoveg.rstrip() + "   "
                elif hezag > .16 * meret and not szoveg.endswith(" ") and not sz.startswith(" "):
                    szoveg += " "
            szoveg += sz
            jobb, utolso = max(veg, jobb) if jobb is not None else veg, (bal, sz)
        szoveg = szoveg.rstrip()
        if szoveg.strip():
            if elozo and elozo[0] - sor[0][1] > 2.2 * max(elozo[1], sor[0][3]):
                ki.append("")
            ki.append(szoveg)
            elozo = (sor[0][1], sor[0][3])
    return "\n".join(ki)


def oldalak(b: bytes) -> list[str]:
    p = Pdf(b)
    return [unicodedata.normalize("NFC", sorokba(p.szovegek(d, o))) for d, o in p.oldalak()]
