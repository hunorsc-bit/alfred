"""Jelentés és ajánlat Word-fájlba (.docx), külső csomag nélkül: cím, alcímek, bekezdések, felsorolás, táblázat."""

from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass
from xml.sax.saxutils import escape

_FEJ = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
_FAJLOK = {
    "[Content_Types].xml": '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                           '<Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                           '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>',
    "_rels/.rels": '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" '
                   'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
    "word/_rels/document.xml.rels": '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" '
                                    'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>',
}


def _stilus(az: str, nev: str, meret: int, felkover: bool, elotte: int, utana: int, szint: int | None = None) -> str:
    alap = 'w:default="1" ' if az == "Normal" else ""
    return (f'<w:style w:type="paragraph" {alap}w:styleId="{az}"><w:name w:val="{nev}"/>'
            + ('' if az == "Normal" else '<w:basedOn w:val="Normal"/><w:next w:val="Normal"/>')
            + f'<w:pPr>{"<w:keepNext/>" if szint is not None else ""}<w:spacing w:before="{elotte}" w:after="{utana}" w:line="276" w:lineRule="auto"/>'
            + (f'<w:outlineLvl w:val="{szint}"/>' if szint is not None else '')
            + f'</w:pPr><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/>{"<w:b/>" if felkover else ""}<w:sz w:val="{meret * 2}"/><w:lang w:val="hu-HU"/></w:rPr></w:style>')


def _bekezdes(szoveg: str, stilus: str = "Normal", behuz: bool = False, jobbra: bool = False, felkover: bool = False, tomor: bool = False) -> str:
    # Vezérlőkarakter nem lehet az XML-ben, különben a Word nem nyitja meg a fájlt.
    tiszta = escape(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", szoveg))
    return (f'<w:p><w:pPr><w:pStyle w:val="{stilus}"/>' + ('<w:spacing w:before="40" w:after="40" w:line="252" w:lineRule="auto"/>' if tomor else '')
            + ('<w:ind w:left="360" w:hanging="240"/>' if behuz else '') + ('<w:jc w:val="right"/>' if jobbra else '')
            + f'</w:pPr><w:r>{"<w:rPr><w:b/></w:rPr>" if felkover else ""}<w:t xml:space="preserve">{tiszta}</w:t></w:r></w:p>')


@dataclass(frozen=True)
class Tabla:
    sorok: list[list[str]]
    szelesseg: tuple[int, ...]                # százalék
    jobbra: tuple[int, ...] = ()
    fejlec: bool = True
    keret: bool = True
    kiemelt: int = -1                         # ennek a sornak a szövege félkövér


def _tabla(t: Tabla) -> str:
    # A lap szövegszélessége 9638 húszadpont (A4, két centis margó).
    w = [round(9638 * x / 100) for x in t.szelesseg]
    vonal = lambda n, e: f'<w:{n} w:val="{"single" if e else "nil"}" w:sz="4" w:space="0" w:color="B4BAC1"/>'  # noqa: E731
    ki = (f'<w:tbl><w:tblPr><w:tblW w:w="{sum(w)}" w:type="dxa"/><w:tblBorders>' + vonal("top", False) + vonal("left", False) + vonal("bottom", t.keret) + vonal("right", False) + vonal("insideH", t.keret) + vonal("insideV", False)
          + '</w:tblBorders><w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="60" w:type="dxa"/><w:right w:w="60" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>' + "".join(f'<w:gridCol w:w="{x}"/>' for x in w) + '</w:tblGrid>')
    for i, sor in enumerate(t.sorok):
        fej = t.fejlec and i == 0
        ki += '<w:tr><w:trPr><w:cantSplit/>' + ('<w:tblHeader/>' if fej else '') + '</w:trPr>'
        for j, cella in enumerate(sor):
            ki += (f'<w:tc><w:tcPr><w:tcW w:w="{w[j]}" w:type="dxa"/></w:tcPr>' + "".join(_bekezdes(s, jobbra=j in t.jobbra, felkover=fej or i == t.kiemelt, tomor=True) for s in (cella.split("\n") or [""])) + '</w:tc>')
        ki += '</w:tr>'
    return ki + '</w:tbl>' + _bekezdes("", tomor=True)


def docx(cim: str, alcim: str, reszek: list[tuple[str, str | Tabla]]) -> bytes:
    test = [_bekezdes(cim, "Title"), _bekezdes(alcim, "Subtitle")]
    for fejlec, szoveg in reszek:
        if fejlec:
            test.append(_bekezdes(fejlec, "Heading1"))
        if isinstance(szoveg, Tabla):
            test.append(_tabla(szoveg))
            continue
        for sor in szoveg.splitlines():
            if sor.strip():
                m = re.match(r"\s*[-*•–]\s+(.+)", sor)
                test.append(_bekezdes("•  " + m[1], behuz=True) if m else _bekezdes(sor.strip()))
    ki = io.BytesIO()
    with zipfile.ZipFile(ki, "w", zipfile.ZIP_DEFLATED) as z:
        for nev, tartalom in _FAJLOK.items():
            z.writestr(nev, _FEJ + tartalom)
        z.writestr("word/styles.xml", _FEJ + f'<w:styles {_NS}>' + _stilus("Normal", "Normal", 11, False, 0, 120) + _stilus("Title", "Title", 22, True, 0, 60)
                   + _stilus("Subtitle", "Subtitle", 11, False, 0, 240) + _stilus("Heading1", "heading 1", 14, True, 280, 80, 0) + '</w:styles>')
        z.writestr("word/document.xml", _FEJ + f'<w:document {_NS}><w:body>{"".join(test)}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
                   '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" w:footer="567" w:gutter="0"/></w:sectPr></w:body></w:document>')
    return ki.getvalue()
