"""Kitakaró szűrő: ami a gépről kimegy, abból előbb kikerül a pénzügyi adat, a jelszó és a személyes azonosító.

A kitakart rész helyére jelölő kerül, például [ÖSSZEG_1]. A válaszban a jelölőt a gépen cseréljük vissza,
a jelszavak kivételével, azok jelölve maradnak.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_SZ = r"[^\W\d_]"  # betű, ékezetes is


def _luhn(szamok: str) -> bool:
    ossz = 0
    for i, j in enumerate(reversed(szamok)):
        n = int(j) * (2 if i % 2 else 1)
        ossz += n - 9 if n > 9 else n
    return ossz % 10 == 0


def _kartya(m: re.Match) -> bool:
    szamok = re.sub(r"\D", "", m.group())
    return 13 <= len(szamok) <= 19 and _luhn(szamok)


# A sorrend számít: előbb a hosszabb, egyértelmű minták.
MINTAK: list[tuple[str, re.Pattern, object]] = [
    ("KULCS", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.S), None),
    ("KULCS", re.compile(r"\b(?:sk-[\w-]{16,}|gh[pousr]_\w{20,}|github_pat_\w{20,}|AKIA[A-Z0-9]{16}|xox[abpr]-[\w-]{10,}"
                         r"|AIza[\w-]{30,}|eyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]{8,})"), None),
    ("JELSZÓ", re.compile(r"(?i)(?P<elo>\b(?:jelsz(?:[óo]|av)\w*|jelmond\w*|password|passwd)\s*[:=]\s*[\"'„]?)(?P<ertek>[^\s\"'”,;\[][^\s\"'”,;]*)"), None),
    ("JELSZÓ", re.compile(r"(?i)(?P<elo>\b(?:jelsz(?:[óo]|av)\w*|jelmond\w*|password|passwd|pin(?:[- ]?k[óo]d\w*)?|puk|cvc|cvv|token)\b"
                          r"(?:,?\s+(?:az?|is|most|új|régi|következő|ez|hogy))*\s*[:=]?\s*[\"'„]?)(?P<ertek>(?![\[:=])[^\s\"'”,;]*[\d!@#$%&*_+=?][^\s\"'”,;]*)"), None),
    ("JELSZÓ", re.compile(r"(?i)(?P<elo>\bjelsz(?:[óo]|av)\w*\s+(?:az|ez),?\s+hogy\s+[\"'„]?)(?P<ertek>(?!\[)[^\s\"'”,;]+)"), None),
    ("SZÁMLASZÁM", re.compile(r"\b[A-Z]{2}\d{2}(?:[ -]?[A-Z0-9]{4}){3,7}(?:[ -]?[A-Z0-9]{1,3})?\b"), None),
    ("SZÁMLASZÁM", re.compile(r"\b\d{8}[- ]\d{8}(?:[- ]\d{8})?\b"), None),
    ("KÁRTYASZÁM", re.compile(r"\b\d(?:[ -]?\d){12,18}\b"), _kartya),
    ("ADÓSZÁM", re.compile(r"\b\d{8}-\d-\d{2}\b"), None),
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"), None),
    ("TELEFON", re.compile(r"(?<![\w+])(?:\+|00)\d{1,3}(?:[ /()-]{0,2}\d){7,11}\b|(?<!\d)06(?:[ /()-]{0,2}\d){8,9}\b"), None),
    ("AZONOSÍTÓ", re.compile(r"\b\d{3}[ -]\d{3}[ -]\d{3}\b(?![ .]?\d)(?!\s*(?:Ft|forint|HUF|EUR|eur|€|USD|\$))"), None),
    ("AZONOSÍTÓ", re.compile(r"(?i)(?P<elo>\b(?:taj|adóazonosító|adóazonosito|személyi(?:\s*igazolvány)?|szemelyi|útlevél|utlevel|jogosítvány)"
                             r"[\w-]*(?:\s+(?:szám\w*|szam\w*|jel\w*|az?))*\s*[:=]?\s*)(?P<ertek>[A-Z]{0,2}\d{6,10}[A-Z]{0,2})"), None),
    ("AZONOSÍTÓ", re.compile(r"\b(?:\d{6}[A-Z]{2}|[A-Z]{2}\d{6,7}|8\d{9})\b"), None),
    ("ÖSSZEG", re.compile(r"(?i)(?:[€$]\s?\d[\d .,]*\d|[€$]\s?\d"
                          r"|(?<![\w.,])\d{1,3}(?:[ .\u00a0\u202f]\d{3})+(?:,\d+)?\s*(?:ezer|e|millió|m|milliárd|mrd)?\s*(?:Ft\b|forint\w*|HUF\b|EUR\b|euró\w*|euro\w*|€|USD\b|dollár\w*|\$)"
                          r"|(?<![\w.,])\d+(?:[.,]\d+)?\s*(?:ezer|e|millió|m|milliárd|mrd)?\s*(?:Ft\b|forint\w*|HUF\b|EUR\b|euró\w*|euro\w*|€|USD\b|dollár\w*|\$)"
                          r"|(?<![\w.,])\d+(?:[.,]\d+)?\s*(?:millió|milliárd)\b)"), None),
    ("CÍM", re.compile(rf"\b\d{{4}}\s+[A-ZÁÉÍÓÖŐÚÜŰ]{_SZ}+,?\s+[\w .-]{{2,40}}?\s(?:utca|u\.|út|útja|tér|tere|körút|krt\.|köz|sor|sétány|dűlő|park|fasor)\s*\d+[\w/.-]*"), None),
    ("CÍM", re.compile(rf"\b[A-ZÁÉÍÓÖŐÚÜŰ]{_SZ}+(?:\s[A-ZÁÉÍÓÖŐÚÜŰ]{_SZ}+)?\s(?:utca|u\.|útja|tér|körút|krt\.|sétány|dűlő|fasor)\s*\d+[\w/.-]*"), None),
]
VISSZA_NEM = {"JELSZÓ", "KULCS"}


@dataclass
class Kitakaro:
    vedett_nevek: list[str] = field(default_factory=list)
    terkep: dict[str, str] = field(default_factory=dict)
    _jelolok: dict[tuple[str, str], str] = field(default_factory=dict)
    _szamlalo: dict[str, int] = field(default_factory=dict)

    def _jelolo(self, fajta: str, ertek: str) -> str:
        kulcs = (fajta, ertek)
        if kulcs not in self._jelolok:
            self._szamlalo[fajta] = self._szamlalo.get(fajta, 0) + 1
            jel = f"[{fajta}_{self._szamlalo[fajta]}]"
            self._jelolok[kulcs] = jel
            if fajta not in VISSZA_NEM:
                self.terkep[jel] = ertek
        return self._jelolok[kulcs]

    def takar(self, szoveg: str) -> str:
        for fajta, minta, vizsgalat in MINTAK:
            def csere(m: re.Match) -> str:
                if vizsgalat and not vizsgalat(m):
                    return m.group()
                cs = m.groupdict()
                if "ertek" in cs:
                    return cs["elo"] + self._jelolo(fajta, cs["ertek"])
                return self._jelolo(fajta, m.group())
            szoveg = minta.sub(csere, szoveg)
        # A hosszabb nevek előbb, hogy a „Kovács Péter” ne essen szét a „Kovács” miatt.
        for nev in sorted(self.vedett_nevek, key=len, reverse=True):
            minta = re.compile(rf"(?<!\w){re.escape(nev)}(?P<rag>{_SZ}{{0,6}})(?!\w)", re.I)
            szoveg = minta.sub(lambda m: self._jelolo("NÉV", nev) + (f"-{m['rag']}" if m["rag"] else ""), szoveg)
        return szoveg

    def vissza(self, szoveg: str) -> str:
        for jel, ertek in self.terkep.items():
            szoveg = re.sub(re.escape(jel) + r"-(?=" + _SZ + ")", lambda _: ertek, szoveg) if jel.startswith("[NÉV") else szoveg
            szoveg = szoveg.replace(jel, ertek)
        return szoveg

    @property
    def darab(self) -> int:
        return len(self._jelolok)
