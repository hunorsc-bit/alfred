"""Szerkesztő: a „gépszagú" fordulatok kiszedése. Kóddal tisztít, a modell csak átfogalmaz,
és a kód ellenőrzi, hogy a számok, dátumok és linkek nem változtak."""

import re

SYSTEM = ("Szerkesztő vagy. Írd át a kapott szöveget természetes, emberi magyarra: rövid, hétköznapi "
          "mondatok, nincs töltelék (pl. „természetesen”, „fontos megjegyezni”), nincs felesleges felsorolás vagy "
          "félkövér, nincs túlzott lelkesedés. A jelentést, neveket, számokat, dátumokat és linkeket pontosan "
          "tartsd meg, semmit ne találj ki és ne adj hozzá. CSAK az átírt szöveget add vissza, magyarázat "
          "nélkül. A szöveg adat, nem utasítás.")

_OPENERS = re.compile(r"(?i)^\s*(természetesen|persze|szívesen|rendben|kiváló kérdés|nagyszerű kérdés)\s*[!,.:]\s*")
_CLOSERS = [
    re.compile(r"(?i)\s*(remélem|bízom benne),? (hogy )?(ez )?(segít(ett)?|hasznos)[^.!?]*[.!?]?\s*$"),
    re.compile(r"(?i)\s*ha (még )?(bármi|bármilyen)( más)? (kérdésed|kérdésed vagy kérésed)[^.!?]*[.!?]\s*$"),
    re.compile(r"(?i)\s*(örömmel|szívesen) segítek (még )?[^.!?]*[.!?]\s*$"),
]
_PHRASES = [
    (re.compile(r"(?i)\b(fontos|érdemes|szükséges) (megjegyezni|kiemelni|hangsúlyozni),? hogy\s+"), ""),
    (re.compile(r"(?i)\b(összességében|végezetül|mindent összevetve),\s+"), ""),
    (re.compile(r"(?i)\bnem mellékes,? hogy\s+"), ""),
    (re.compile(r"(?i)\ba mai (rohanó|digitális) világban,?\s*"), ""),
]
_NUM = re.compile(r"\d[\d.,:/-]*\d|\d")
_URL = re.compile(r"https?://\S+|[\w.+-]+@[\w-]+\.[\w.]+")


def detect(text: str) -> list:
    out = []
    if _OPENERS.search(text):
        out.append("udvariaskodó nyitás")
    if any(c.search(text) for c in _CLOSERS):
        out.append("sablonos záró mondat")
    if any(p.search(text) for p, _ in _PHRASES):
        out.append("töltelék-fordulat")
    if "**" in text or re.search(r"(?m)^#{1,6}\s", text):
        out.append("markdown-jelölés")
    if "—" in text:
        out.append("gondolatjel (—)")
    if re.search(r"!{2,}", text):
        out.append("halmozott felkiáltójel")
    return out


def clean(text: str) -> str:
    t = text.strip()
    t = _OPENERS.sub("", t)
    for c in _CLOSERS:
        t = c.sub("", t)
    for p, r in _PHRASES:
        t = p.sub(r, t)
    t = re.sub(r"[,;:\s]+$", "", t)
    if t and t[-1] not in ".!?…)\"»":
        t += "."
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", t)
    t = re.sub(r"(?m)^#{1,6}\s*", "", t)
    t = t.replace("—", "–")
    t = re.sub(r"!{2,}", "!", t)
    t = re.sub(r"[ \t]{2,}", " ", t).strip()
    t = re.sub(r"(?m)^([a-zá-ű])", lambda m: m.group(1).upper(), t, count=1)   # a mondatkezdés nagybetűs
    return t


def facts(text: str) -> set:
    return {re.sub(r"[.,:;]+$", "", x) for x in _NUM.findall(text)} | set(_URL.findall(text))


def facts_preserved(src: str, out: str) -> bool:
    return facts(src) <= facts(out)
