"""A felület fájljai: minden, amire a váz hivatkozik, megvan és kiszolgálható; a főmenü almenüinek van tartalma vagy őszinte jelzése."""

import re
import unittest

from alfred import ceg, projekt
from alfred.magan import LAPOK
from alfred.szerver import FELULET, TIPUS


class Felulet(unittest.TestCase):
    def szoveg(self, nev: str) -> str:
        return (FELULET / nev).read_text(encoding="utf-8")

    def test_minden_hivatkozott_fajl_megvan(self):
        sw, html, css, js = (self.szoveg(n) for n in ("sw.js", "index.html", "stilus.css", "app.js"))
        vaz = set(re.findall(r"'/([\w.-]+)'", sw.split("];")[0]))
        kell = set(re.findall(r'(?:src|href)="/([\w.-]+)"', html)) | set(re.findall(r'url\("?/([\w.-]+)"?\)', css))
        for nev in ("app.js", "sisak.js", "magan.js", "ceg.js", "iratok.js", "projekt.js", "keszlet.js", "hang.js"):
            kell |= set(re.findall(r"from '\./([\w.-]+)'", self.szoveg(nev))) | set(re.findall(r"'/([\w-]+\.(?:webp|png))'", self.szoveg(nev)))
        for nev in vaz | kell:
            self.assertTrue((FELULET / nev).is_file(), nev)
            self.assertIn((FELULET / nev).suffix, TIPUS, nev)
        # amit a lap betölt, az elérhetetlen gépnél is legyen meg a telefonon (a két ikon és a leíró kivétel)
        self.assertEqual(kell - vaz - {"alfred.webmanifest", "ikon-512.png"}, set())
        for nev in vaz:
            if nev.endswith(".js"):
                self.assertNotRegex(self.szoveg(nev), r"innerHTML|outerHTML|insertAdjacentHTML", nev)

    def test_minden_almenu_vagy_mukodik_vagy_megmondja_mikor_jon(self):
        js = self.szoveg("app.js")
        modulok = js[js.index("const MODULOK"):js.index("const SZAKASZ")]
        self.assertEqual(re.findall(r"^  \['\w+', '(\d\d)'", modulok, re.M), [f"{i:02}" for i in range(10)])
        almenuk = re.findall(r"\['(\w+)', '[^']+'(, \d, '[^']+')?\]", modulok)
        tartalom = js[js.index("const TARTALOM"):]
        magan = self.szoveg("magan.js").split("const LAP = {")[1].split("}")[0]  # a Magánközpont lapjai külön fájlban vannak
        self.assertIn("...MAGAN", tartalom)
        self.assertEqual(sorted(LAPOK), sorted(x.split(":")[0].strip() for x in magan.split(",") if x.strip()))
        for fajl, sorolt, lapok in (("ceg.js", "...CEG", ceg.LAPOK), ("iratok.js", "...IRAT", ("dokumentumok", "kereses")), ("projekt.js", "...PROJEKT", projekt.LAPOK)):
            self.assertIn(sorolt, tartalom)
            self.assertEqual(sorted(lapok), sorted(x.strip() for x in self.szoveg(fajl).split("const LAP = {")[1].split("}")[0].split(",")))
        for kulcs, keszul in almenuk:
            if not keszul and kulcs not in ("beszelgetes", *LAPOK, *ceg.LAPOK, *projekt.LAPOK, "dokumentumok", "kereses"):
                self.assertRegex(tartalom, rf"\b{kulcs}\b\s*[(:]", kulcs)
        self.assertGreater(len(almenuk), 30)
