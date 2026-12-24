import os
import shutil
import subprocess
import tempfile
import unittest

from alfred.docops import Ocr, DocOpsError, find_tesseract
from tests.helpers import make


def _file(name, data=b"x"):
    d = tempfile.mkdtemp()
    p = os.path.join(d, name)
    with open(p, "wb") as f:
        f.write(data)
    return p


class FakeRun:
    """Windows-OCR (powershell) és Tesseract-hívások szimulálása."""

    def __init__(self, win_out=b"", tess_out=b"Tesseract sz\xc3\xb6veg\n", langs=b"List of available languages:\neng\nhun\nosd\n"):
        self.win_out, self.tess_out, self.langs, self.calls = win_out, tess_out, langs, []

    def __call__(self, cmd, **k):
        self.calls.append(cmd)
        if cmd[0] == "powershell.exe":
            return subprocess.CompletedProcess(cmd, 0, self.win_out, b"")
        if "--list-langs" in cmd:
            return subprocess.CompletedProcess(cmd, 0, self.langs, b"")
        if cmd[0] == "pdftoppm":
            out = cmd[-1]
            for i in (1, 2):
                open(f"{out}-{i}.png", "wb").close()
            return subprocess.CompletedProcess(cmd, 0, b"", b"")
        return subprocess.CompletedProcess(cmd, 0, self.tess_out, b"")


class FallbackTests(unittest.TestCase):
    def test_windows_first(self):
        run = FakeRun(win_out=b"@@NYELV hu\n@@OLDAL 1\nWindows sz\xc3\xb6veg\n")
        r = Ocr(run=run, is_windows=True, tesseract="tesseract", pdftoppm="").recognize(_file("a.png"))
        self.assertEqual(r["engine"], "Windows OCR")
        self.assertFalse(any(c[0] == "tesseract" for c in run.calls))

    def test_falls_back_when_windows_fails(self):
        run = FakeRun(win_out=b"@@HIBA nincs magyar OCR-nyelv\n")
        r = Ocr(run=run, is_windows=True, tesseract="tesseract", pdftoppm="").recognize(_file("a.png"))
        self.assertEqual(r["engine"], "Tesseract")
        self.assertIn("magyar", r["note"])
        self.assertIn("hun+eng", run.calls[-1])
        self.assertEqual(r["pages"][0][1], "Tesseract szöveg")

    def test_no_fallback_for_empty_page(self):
        run = FakeRun(win_out=b"@@NYELV hu\n@@OLDAL 1\n\n")
        with self.assertRaises(DocOpsError):
            Ocr(run=run, is_windows=True, tesseract="tesseract", pdftoppm="").recognize(_file("a.png"))
        self.assertFalse(any(c[0] == "tesseract" for c in run.calls))

    def test_tesseract_only_off_windows(self):
        run = FakeRun()
        r = Ocr(run=run, is_windows=False, tesseract="tesseract", pdftoppm="").recognize(_file("a.jpg"))
        self.assertEqual(r["engine"], "Tesseract")
        self.assertFalse(any(c[0] == "powershell.exe" for c in run.calls))

    def test_pdf_needs_pdftoppm(self):
        with self.assertRaises(DocOpsError) as cm:
            Ocr(run=FakeRun(), is_windows=False, tesseract="tesseract", pdftoppm="").recognize(_file("s.pdf"))
        self.assertIn("pdftoppm", str(cm.exception))

    def test_pdf_pages_rendered_and_cleaned(self):
        run = FakeRun()
        r = Ocr(run=run, is_windows=False, tesseract="tesseract", pdftoppm="pdftoppm").recognize(_file("s.pdf"))
        self.assertEqual([p for p, _ in r["pages"]], [1, 2])
        tmp = os.path.dirname(next(c for c in run.calls if c[0] == "pdftoppm")[-1])
        self.assertFalse(os.path.exists(tmp))

    def test_missing_language(self):
        run = FakeRun(langs=b"List:\nosd\nfra\n")
        with self.assertRaises(DocOpsError) as cm:
            Ocr(run=run, is_windows=False, tesseract="tesseract", pdftoppm="").recognize(_file("a.png"))
        self.assertIn("hun", str(cm.exception))

    def test_nothing_available(self):
        o = Ocr(is_windows=False, tesseract="", pdftoppm="")
        self.assertFalse(o.available())
        self.assertIn("Tesseract", o.status())
        with self.assertRaises(DocOpsError):
            o.recognize(_file("a.png"))

    def test_status_lists_engines(self):
        o = Ocr(run=FakeRun(), is_windows=True, tesseract="tesseract", pdftoppm="pdftoppm")
        st = o.status()
        self.assertIn("Windows OCR → Tesseract", st)
        self.assertIn("hun", st)

    def test_find_tesseract_env(self):
        p = _file("tesseract.exe")
        old = os.environ.get("ALFRED_TESSERACT")
        os.environ["ALFRED_TESSERACT"] = p
        try:
            self.assertEqual(find_tesseract(which=lambda n: None), p)
        finally:
            if old is None:
                os.environ.pop("ALFRED_TESSERACT")
            else:
                os.environ["ALFRED_TESSERACT"] = old


class ToolTests(unittest.TestCase):
    def test_status_route_and_engine_in_text(self):
        a, *_ = make()
        a.toolbox.ocr.__init__(run=FakeRun(win_out=b"@@HIBA nincs OCR\n"), is_windows=True, tesseract="tesseract", pdftoppm="")
        r = a.handle("OCR állapot")
        self.assertIn("Windows OCR", r.text)
        p = _file("lev.png")
        r = a.handle(f"ismerd fel a szöveget: {p}")
        self.assertIn("motor: Tesseract", r.text)


@unittest.skipUnless(shutil.which("tesseract") and shutil.which("pdftoppm"), "nincs Tesseract/pdftoppm ezen a gépen")
class RealTesseractTests(unittest.TestCase):
    def test_hungarian_image_and_pdf(self):
        try:
            from PIL import Image, ImageDraw, ImageFont
        except ImportError:
            self.skipTest("nincs PIL")
        import glob
        fonts = glob.glob("/usr/share/fonts/**/DejaVuSans.ttf", recursive=True)
        if not fonts:
            self.skipTest("nincs DejaVu betű")
        im = Image.new("RGB", (1200, 200), "white")
        ImageDraw.Draw(im).text((30, 60), "Átvevő: Kovács Árpád", fill="black", font=ImageFont.truetype(fonts[0], 48))
        d = tempfile.mkdtemp()
        png, pdf = os.path.join(d, "a.png"), os.path.join(d, "a.pdf")
        im.save(png)
        im.save(pdf)
        o = Ocr(is_windows=False)
        if "hun" not in o._tess_langs():
            self.skipTest("nincs magyar Tesseract-nyelv")
        for p in (png, pdf):
            self.assertIn("Kovács Árpád", o.recognize(p)["pages"][0][1])


if __name__ == "__main__":
    unittest.main()
