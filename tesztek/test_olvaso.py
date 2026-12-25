"""Iratok szövegének olvasása: saját készítésű PDF-ek a gyakori szerkezetekkel, irodai fájlok, képfelismerő kimenete, elakadó olvasó."""

import io
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path

from alfred import olvaso, pdf
from alfred.jelentes import Tabla, docx
from alfred.olvaso import Olvaso, OlvasoHiba, ocr_sorok, olvas

CMAP = b"""/CIDInit /ProcSet findresource begin 12 dict begin begincmap
1 begincodespacerange <0000> <FFFF> endcodespacerange
2 beginbfchar <0001> <00C1> <0002> <0072> endbfchar
2 beginbfrange <0003> <0005> <0061> <0010> <0011> [<0151> <0171>] endbfrange
endcmap end end"""


def folyam(d: bytes, tart: bytes, tomor=True) -> bytes:
    t = zlib.compress(tart) if tomor else tart
    return b"<< /Length %d %s %s >>\nstream\n%s\nendstream" % (len(t), b"/Filter /FlateDecode" if tomor else b"", d, t)


def pdf_be(objektumok: dict[int, bytes], fej=b"/Root 1 0 R") -> bytes:
    """Kis PDF; a kereszttáblát szándékosan elrontjuk, mert az olvasó nem bízik benne."""
    ki = b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n"
    for n, o in objektumok.items():
        ki += b"%d 0 obj\n%s\nendobj\n" % (n, o)
    return ki + b"xref\n0 1\ntrailer\n<< %s >>\nstartxref\n0\n%%%%EOF" % fej


def oldal(tart: bytes, betu: bytes, egyeb: dict | None = None, lap=b"", tomor=True) -> bytes:
    return pdf_be({1: b"<< /Type /Catalog /Pages 2 0 R >>", 2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
                   3: b"<< /Type /Page /Parent 2 0 R %s /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> /XObject << /X1 9 0 R >> >> >>" % lap, 4: folyam(b"", tart, tomor), 5: betu, **(egyeb or {})})


HELV = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
KOZEP = b"<< /Type /Font /Subtype /TrueType /BaseFont /Arial /FirstChar 32 /Widths [278] /Encoding << /BaseEncoding /WinAnsiEncoding /Differences [ 245 /ohungarumlaut 251 /uhungarumlaut ] >> >>"


class PdfOlvaso(unittest.TestCase):
    def test_sorok_es_oszlopok(self):
        t = pdf.oldalak(oldal(b"BT /F1 10 Tf 50 700 Td (Nett\xf3 \\(\xf6sszesen\\)) Tj 250 0 Td (710 700 Ft) Tj ET BT /F1 10 Tf 50 680 Td [(Fi) -20 (zet) 10 (end) -400 (most)] TJ ET", HELV))
        self.assertEqual(t, ["Nettó (összesen)   710 700 Ft\nFizetend most"])

    def test_magyar_betuk_kulonbsegi_tablabol(self):
        self.assertEqual(pdf.oldalak(oldal(b"BT /F1 12 Tf 10 10 Td (t\xfck\xf6rf\xfar\xf3 \xe1rv\xedzt\xfbr\xf5) Tj ET", KOZEP)), ["tükörfúró árvíztűrő"])

    def test_ketbajtos_betukeszlet_tounicode_tablaval(self):
        betu = b"<< /Type /Font /Subtype /Type0 /BaseFont /ABC /Encoding /Identity-H /DescendantFonts [6 0 R] /ToUnicode 7 0 R >>"
        egyeb = {6: b"<< /Type /Font /Subtype /CIDFontType2 /DW 600 /W [1 [700 400] 3 5 550] >>", 7: folyam(b"", CMAP)}
        self.assertEqual(pdf.oldalak(oldal(b"BT /F1 10 Tf 10 10 Td <00010002000300100011> Tj ET", betu, egyeb)), ["Áraőű"])

    def test_csomagolt_objektumok_es_beagyazott_urlap(self):
        belso = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
        csomag = folyam(b"/Type /ObjStm /N 1 /First 4", b"5 0 " + belso)
        forma = folyam(b"/Type /XObject /Subtype /Form /Matrix [1 0 0 1 0 100] /Resources << /Font << /F1 5 0 R >> >>", b"BT /F1 9 Tf 20 20 Td (Beagyazva) Tj ET")
        b = pdf_be({1: b"<< /Type /Catalog /Pages 2 0 R >>", 2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>", 8: csomag, 9: forma,
                    3: b"<< /Type /Page /Parent 2 0 R /Contents [4 0 R] /Resources << /Font << /F1 5 0 R >> /XObject << /X1 9 0 R >> >> >>", 4: folyam(b"", b"q /X1 Do Q BT /F1 9 Tf 20 20 Td (Alul) Tj ET")})
        self.assertEqual(pdf.oldalak(b), ["Beagyazva\n\nAlul"])

    def test_elforgatott_lap_es_felirat(self):
        t = pdf.oldalak(oldal(b"BT /F1 10 Tf 0 1 -1 0 100 50 Tm (Fekvo lap) Tj ET", HELV, lap=b"/Rotate 90"))
        self.assertEqual(t, ["Fekvo lap"])

    def test_serult_es_vedett_fajl_ertheto_hibat_ad(self):
        with self.assertRaises(pdf.PdfHiba):
            pdf.oldalak(b"ez nem pdf")
        with self.assertRaisesRegex(pdf.PdfHiba, "védett"):
            pdf.oldalak(pdf_be({1: b"<< /Type /Catalog >>"}, b"/Root 1 0 R /Encrypt 8 0 R"))
        jo = oldal(b"BT /F1 10 Tf 50 700 Td (Szoveg) Tj ET", HELV)
        for vag in range(40, len(jo), 37):  # csonka fájl soha nem okozhat más kivételt
            try:
                pdf.oldalak(jo[:vag])
            except pdf.PdfHiba:
                pass

    def test_onmagara_mutato_fajl_nem_akad_el(self):
        b = pdf_be({1: b"<< /Type /Catalog /Pages 2 0 R >>", 2: b"<< /Type /Pages /Kids [2 0 R 3 0 R] >>", 3: b"<< /Type /Page /Contents 4 0 R /Resources << /XObject << /X1 9 0 R >> /Font << /F1 5 0 R >> >> >>",
                    4: folyam(b"", b"/X1 Do BT /F1 9 Tf (Kesz) Tj ET"), 5: HELV, 9: folyam(b"/Subtype /Form /Resources << /XObject << /X1 9 0 R >> >>", b"/X1 Do")})
        self.assertEqual(pdf.oldalak(b), ["Kesz"])


class Irodai(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.m = Path(self.d.name)

    def fajl(self, nev: str, tart) -> Path:
        ut = self.m / nev
        ut.write_bytes(tart.encode() if isinstance(tart, str) else tart)
        return ut

    def zip(self, nev: str, fajlok: dict) -> Path:
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z:
            for n, t in fajlok.items():
                z.writestr(n, t)
        return self.fajl(nev, b.getvalue())

    def test_word_tablazattal(self):
        b = docx("Cím", "Alcím", [("Rész", "• első\nmásodik"), ("", Tabla([["Tétel", "Ár"], ["Ablak", "85 000 Ft"]], (70, 30)))])
        t = olvas(self.fajl("a.docx", b))["oldalak"][0]
        self.assertIn("Tétel   Ár\nAblak   85 000 Ft", t)
        self.assertIn("második", t)

    def test_excel_szoveg_szam_datum(self):
        ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
        t = olvas(self.zip("a.xlsx", {
            "xl/workbook.xml": f'<workbook {ns} xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Árak" sheetId="1" r:id="rId1"/></sheets></workbook>',
            "xl/_rels/workbook.xml.rels": '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>',
            "xl/sharedStrings.xml": f"<sst {ns}><si><t>Ablak</t></si></sst>", "xl/styles.xml": f'<styleSheet {ns}><cellXfs><xf numFmtId="0"/><xf numFmtId="14"/></cellXfs></styleSheet>',
            "xl/worksheets/sheet1.xml": f'<worksheet {ns}><sheetData><row><c t="s"><v>0</v></c><c><v>85000.5</v></c><c s="1"><v>46381</v></c></row></sheetData></worksheet>'}))["oldalak"]
        self.assertEqual(t, ["Árak\nAblak   85000.5   2026.12.25."])

    def test_egyeb_fajtak(self):
        self.assertEqual(olvas(self.fajl("a.txt", "árvíztűrő".encode("cp1250")))["oldalak"], ["árvíztűrő"])
        self.assertEqual(olvas(self.fajl("w.txt", b"egy\r\nketto\rharom"))["oldalak"], ["egy\nketto\nharom"], "a windowsos sorvég sem maradhat benne")
        self.assertEqual(olvas(self.fajl("a.html", "<style>x{}</style><table><tr><td>Nettó</td><td>5 Ft</td></tr></table><script>rossz()</script>"))["oldalak"], ["Nettó   5 Ft"])
        self.assertIn("Szia, hétfőn megyek", olvas(self.fajl("a.rtf", rb"{\rtf1{\fonttbl{\f0 Arial;}}\f0 Szia, h\'e9tf\u337?n megyek\par}"))["oldalak"][0])
        self.assertIn("Tárgy: Ajánlat", olvas(self.fajl("a.eml", "From: a@pelda.hu\nTo: b@pelda.hu\nSubject: =?utf-8?b?QWrDoW5sYXQ=?=\nContent-Type: text/plain; charset=utf-8\n\nJó napot!"))["oldalak"][0])

    def test_nem_olvashato_fajl(self):
        for nev, tart in (("a.docx", b"nem zip"), ("a.exe", b"MZ")):
            with self.assertRaises(OlvasoHiba):
                olvas(self.fajl(nev, tart))

    def test_szkennelt_pdf_a_felismerohoz_kerul(self):
        ures = self.fajl("s.pdf", oldal(b"", HELV))
        v = olvas(ures, ocr=lambda ut, *_: (["Képről olvasott számla, elég hosszú szöveg"], "pontatlan"))
        self.assertTrue(v["kep"])
        self.assertIn("Képről", v["oldalak"][0])
        self.assertEqual(v["gond"], "pontatlan")

        def nincs(*_):
            raise OlvasoHiba("nincs nyelv")
        v = olvas(ures, ocr=nincs)
        self.assertIn("Szkennelt irat", v["gond"])

    def test_felismero_szavaibol_sorok_lesznek(self):
        ki = "NYELV\thu\nOLDAL\t1\nSZO\t1\t400.0\t101.0\t90.0\t20.0\t902\nSZO\t1\t495.0\t100.0\t60.0\t22.0\t589\nSZO\t1\t10.0\t100.0\t120.0\t24.0\tFizetendő\nSZO\t1\t10.0\t140.0\t70.0\t20.0\tKöszönjük"
        self.assertEqual(ocr_sorok(ki), (["Fizetendő   902 589\nKöszönjük"], ""))
        lapok, gond = ocr_sorok("NYELV\ten-US\nSZO\t1\t10\t10\t90\t20\tÅFA:\nSZO\t1\t110\t10\t20\t20\t85\nSZO\t1\t135\t10\t30\t20\tooo")
        self.assertEqual(lapok, ["ÁFA: 85 000"])
        self.assertIn("nincs magyar", gond)
        with self.assertRaisesRegex(OlvasoHiba, "nem indult"):
            ocr_sorok("")
        with self.assertRaisesRegex(OlvasoHiba, "nyelv"):
            ocr_sorok("HIBA\tnyelv")

    def test_munkasfolyamat_es_elakadas(self):
        o = Olvaso(ido=20)
        self.addCleanup(o.leall)
        self.assertEqual(o.olvas(self.fajl("ő.txt", "egy"))["oldalak"], ["egy"])
        elso = o._f.pid
        with self.assertRaises(OlvasoHiba):
            o.olvas(self.fajl("b.docx", b"rossz"))
        self.assertEqual(o.olvas(self.fajl("c.txt", "kettő"))["oldalak"], ["kettő"])
        self.assertEqual(o._f.pid, elso, "a hibás fájl nem állítja le az olvasót")
        o.ido = 0
        with self.assertRaisesRegex(OlvasoHiba, "elakadt"):
            o.olvas(self.fajl("d.txt", "három\n" * 200000))
        o.ido = 20
        self.assertEqual(o.olvas(self.fajl("e.txt", "négy"))["oldalak"], ["négy"])

    def test_az_ocr_szkript_tiszta_ascii(self):
        self.assertTrue(olvaso.OCR.read_bytes().isascii(), "a Windows PowerShell 5.1 BOM nélkül elrontaná az ékezeteket")


if __name__ == "__main__":
    unittest.main()
