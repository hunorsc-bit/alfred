"""A Windows beépített szövegfelismerőjének valódi próbája: rajzolt magyar számla képről, ferdén, és szkennelt PDF-ből.

python -m tesztek.ocr_proba      (csak Windowson; a GitHubon a „Képfelismerés” futás hívja)
"""

import subprocess
import sys
import tempfile
from pathlib import Path

from alfred import szamla
from alfred.olvaso import OCR, Olvaso, OlvasoHiba

SOROK = ["SZÁMLA", "Számlaszám: UV-2026-118", "Eladó: Tűzvölgyi Faipari Kft.", "2112 Veresegyház, Fő út 4.", "Adószám: 12345676-2-41", "Vevő: Walderkraft Kft.", "",
         "Számla kelte: 2026.12.03.", "Teljesítés: 2026.12.01.", "Fizetési határidő: 2026.12.18.", "", "Beltéri ajtó|6 db|85 000|510 000", "Őrlemény és szállítás|1 db|20 000|20 000", "",
         "Nettó összesen:|||530 000 Ft", "ÁFA 27%:|||143 100 Ft", "Fizetendő:|||673 100 Ft"]
RAJZ = r'''
param([string]$Be, [string]$Ki, [double]$Fok)
Add-Type -AssemblyName System.Drawing
$b = New-Object Drawing.Bitmap 1654, 2000; $g = [Drawing.Graphics]::FromImage($b); $g.Clear([Drawing.Color]::White); $g.TextRenderingHint = 'AntiAlias'
if ($Fok) { $g.TranslateTransform(827, 1000); $g.RotateTransform($Fok); $g.TranslateTransform(-827, -1000) }
$f = New-Object Drawing.Font 'Arial', 34, ([Drawing.FontStyle]::Regular), ([Drawing.GraphicsUnit]::Pixel); $y = 120
foreach ($s in [IO.File]::ReadAllLines($Be, [Text.Encoding]::UTF8)) { $x = 120; foreach ($d in $s.Split('|')) { $g.DrawString($d, $f, [Drawing.Brushes]::Black, $x, $y); $x += 380 }; $y += 74 }
$k = [Drawing.Imaging.ImageFormat]::Jpeg; if ($Ki.EndsWith('.png')) { $k = [Drawing.Imaging.ImageFormat]::Png }
$b.Save($Ki, $k)
'''


def szkennelt(jpg: bytes) -> bytes:
    from tesztek.test_olvaso import folyam, pdf_be
    kep = b"<< /Type /XObject /Subtype /Image /Width 1654 /Height 2000 /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length %d >>\nstream\n%s\nendstream" % (len(jpg), jpg)
    o = {1: b"<< /Type /Catalog /Pages 2 0 R >>", 2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>", 3: b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 720] /Contents 4 0 R /Resources << /XObject << /K 5 0 R >> >> >>",
         4: folyam(b"", b"q 595 0 0 720 0 0 cm /K Do Q"), 5: kep}
    b, hol = pdf_be(o), {}
    for n in o:  # a Windows megjelenítője helyes kereszttáblát kér
        hol[n] = b.index(b"\n%d 0 obj" % n) + 1
    x = b.index(b"xref\n0 1\n")
    return b[:x] + b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % hol[n] for n in sorted(o)) + b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % x


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    d, hiba = Path(tempfile.mkdtemp()), 0
    (d / "be.txt").write_text("\n".join(SOROK), encoding="utf-8")
    (d / "rajz.ps1").write_text(RAJZ, encoding="utf-8-sig")
    for nev, fok in (("egyenes.png", 0), ("ferde.jpg", 2), ("ferdébb.jpg", -5)):
        subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(d / "rajz.ps1"), "-Be", str(d / "be.txt"), "-Ki", str(d / nev), "-Fok", str(fok)], check=True)
    subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(d / "rajz.ps1"), "-Be", str(d / "be.txt"), "-Ki", str(d / "lap.jpg"), "-Fok", "0"], check=True)
    (d / "szkennelt számla.pdf").write_bytes(szkennelt((d / "lap.jpg").read_bytes()))
    f = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(OCR), "-Ut", str(d / "egyenes.png")], capture_output=True)
    print("nyers kimenet:", f.returncode, f.stdout.decode("utf-8", "replace")[:300], "| hibák:", f.stderr.decode("utf-8", "replace")[:1500], flush=True)
    o = Olvaso()
    for nev in ("egyenes.png", "ferde.jpg", "ferdébb.jpg", "szkennelt számla.pdf"):
        try:
            v = o.olvas(d / nev)
        except OlvasoHiba as h:
            print(f"===== {nev}: {h}", flush=True)
            hiba += 1
            continue
        r = szamla.olvas("\n".join(v["oldalak"]), v["kep"], "Walderkraft Kft.", ma="2026-12-25")
        m = r["mezok"]
        jo = (m["brutto"], m["netto"], m["afa"], m["hatarido"], m["kelt"], m["adoszam"], m["szam"]) == (673100, 530000, 143100, "2026-12-18", "2026-12-03", "12345676-2-41", "UV-2026-118")
        hiba += not jo
        print(f"===== {nev}: {'jó' if jo else 'HIBÁS'} {v['gond']}\n{chr(10).join(v['oldalak'])}\n-> {m}\n   ellenőrizendő: {r['bizonytalan']} {r['gondok']}", flush=True)
    o.leall()
    return hiba


if __name__ == "__main__":
    sys.exit(main())
