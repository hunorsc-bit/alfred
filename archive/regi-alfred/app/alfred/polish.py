"""Magyar szövegcsiszoló (W11, a humanizer mintájára) – Veronica.

Két réteg:
1. SZABÁLYOK (mindig, modell nélkül, gyors): töltelék-nyitás/zárás, anglicizmusok, magyar tipográfia („…”, –, …,
   ezres tagolás), dupla szóköz, ismételt szó. Ezt a chat-válaszokra is ráengedi (text.autopolish).
2. ÁTÍRÁS (kérésre, helyi modellel): udvarias üzleti / baráti hangnem. A kód ellenőrzi, hogy a számok, dátumok,
   linkek nem változtak; ha igen, a modell kimenetét eldobja.
Mérés: `score()` – ugyanazokkal a szabályokkal megszámolja a hibákat (előtte/utána), és a `polish.measure` eszköz
10 rögzített feladaton lefuttatja a modellt nyersen és csiszolva.
"""
import re

from . import humanize

ANGLICISMS = [  # (minta, csere, magyarázat)
    (r"\bcsinál(?:ni|ok|unk|tok|nak|t|ott)? egy döntést\b", "döntést hoz", "make a decision"),
    (r"\bhoz(?:ni|ok|unk|tok|nak)? egy döntést\b", "döntést hoz", "make a decision"),
    (r"\bcsinál(?:ni|ok)? egy hívást\b", "telefonál", "make a call"),
    (r"\bnem ad(?:ja|nak)? értelmet\b", "nincs értelme", "doesn't make sense"),
    (r"\bad(?:ja|nak|)? értelmet\b", "van értelme", "make sense"),
    (r"\bértelmet ad\b", "van értelme", "make sense"),
    (r"\ba nap végén\b", "végső soron", "at the end of the day"),
    (r"\bugyanazon az oldalon (?:vagyunk|állunk|lenni)\b", "egyetértünk", "on the same page"),
    (r"\bvisszajövök (?:hozzád|Önhöz|önhöz)\b", "jelentkezem", "get back to you"),
    (r"\bvisszajövök\b(?= .*válasz)", "jelentkezem", "get back"),
    (r"\bfelvenni a kapcsolatot\b", "kapcsolatba lépni", "get in touch"),
    (r"\bemail(?:t|ben|re|ek|eket)?\b", None, "e-mail (helyesírás)"),
    (r"\bkérdés(?:ek)? esetén ne habozzon\b", "kérdés esetén keressen bátran", "do not hesitate"),
    (r"\bne habozz(?:on|anak)?\b", "keressen bátran", "do not hesitate"),
    (r"\bmeeting(?:et|en|re|ek)?\b", None, "megbeszélés"),
    (r"\bdeadline(?:t|ra|ig|ok)?\b", None, "határidő"),
    (r"\bfeedback(?:et|re)?\b", None, "visszajelzés"),
    (r"\bfókuszál(?:ni|unk|ok)? (?:arra|erre)\b", None, "összpontosít"),
    (r"\bimplementál(?:ni|juk|tuk)?\b", None, "megvalósít / bevezet"),
    (r"\bel van küldve\b", "elküldtük", "szenvedő szerkezet"),
    (r"\bmeg lett (?:csinálva|oldva)\b", "elkészült", "szenvedő szerkezet"),
    (r"\bfel lett véve\b", "felvettük", "szenvedő szerkezet"),
]
REPLACE_WORDS = {"email": "e-mail", "emailt": "e-mailt", "emailben": "e-mailben", "emailre": "e-mailre", "emailek": "e-mailek",
                 "emaileket": "e-maileket", "meeting": "megbeszélés", "meetinget": "megbeszélést", "meetingen": "megbeszélésen",
                 "meetingre": "megbeszélésre", "deadline": "határidő", "deadlinet": "határidőt", "deadlinera": "határidőre",
                 "deadlineig": "határidőig", "feedback": "visszajelzés", "feedbacket": "visszajelzést", "feedbackre": "visszajelzésre"}
TONE = {
    "üzleti": ("Szerkesztő vagy. Írd át a szöveget udvarias, tömör magyar ÜZLETI hangra, MAGÁZVA (Ön/Önök), egyenes, nem "
               "alázatoskodó stílusban. Ne használj angolos fordulatot és töltelékszót. A jelentést, neveket, számokat, "
               "dátumokat, rendelésszámokat és linkeket pontosan tartsd meg, semmit ne adj hozzá. CSAK az átírt szöveget add vissza."),
    "baráti": ("Szerkesztő vagy. Írd át a szöveget barátságos, közvetlen magyar hangra, TEGEZVE, röviden. A tényeket, számokat, "
               "neveket pontosan tartsd meg. CSAK az átírt szöveget add vissza."),
}
TESTS = [  # mérőfeladatok (a 2026-11-30-i magyar mérés mintájára)
    "Írj rövid, udvarias levelet egy beszállítónak, hogy a 4512-es rendelés visszaigazolását kérjük holnapig.",
    "Foglald össze három mondatban, miért fontos a szállítási határidő a beszerzésben.",
    "Írj üzenetet a kollégáknak, hogy a holnapi megbeszélés 10 óra helyett 11-kor kezdődik.",
    "Fogalmazz meg egy udvarias elutasítást egy árajánlatra, mert drágább a többinél.",
    "Írj két mondatot arról, hogyan lehet csökkenteni a raktárkészletet.",
    "Kérj árengedményt egy régi beszállítótól, ha 10 000 darab felett rendelünk.",
    "Magyarázd el egyszerűen, mi a különbség a nettó és a bruttó ár között.",
    "Írj emlékeztetőt magadnak a pénteki leltárról.",
    "Írj rövid köszönőlevelet egy beszállítónak a gyors szállításért.",
    "Fogalmazz meg egy belső értesítést, hogy egy alapanyag 5 napot késik.",
]


def _protect(text: str):
    """Kódrészletek és linkek kivétele a szabályok alól -> (szöveg helyőrzőkkel, visszaállító)."""
    keep = []
    def sub(m):
        keep.append(m.group(0))
        return f"\x00{len(keep) - 1}\x00"
    t = re.sub(r"```.*?```|`[^`\n]+`|https?://\S+|[\w.+-]+@[\w-]+\.[\w.]+|[A-Za-z]:\\\S+|/[\w./-]{3,}", sub, text, flags=re.S)
    return t, lambda s: re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m.group(1))], s)


def typography(t: str) -> str:
    t = re.sub(r'(?<![\w„])"([^"\n]{1,200})"', r"„\1”", t)               # „idézőjel”
    t = re.sub(r"(?<=\s)-(?=\s)", "–", t)                                 # nagykötőjel
    t = t.replace("...", "…")
    t = re.sub(r"\b(\d{1,3})(\d{3})(\d{3})?(?=\s?(?:Ft|forint|HUF|EUR|USD|db|kg)\b)",
               lambda m: " ".join(x for x in m.groups() if x), t)          # 12000 Ft -> 12 000 Ft
    t = re.sub(r"[ \t]+([,.;:!?])", r"\1", t)
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r"\b(\w{3,})\s+\1\b", r"\1", t, flags=re.I)                 # „a a”, „hogy hogy”
    return t


def rules(text: str) -> str:
    """A biztonságos szabályok (modell nélkül). Kódblokk, link, útvonal érintetlen."""
    if not str(text or "").strip():
        return text
    t, back = _protect(text)
    t = humanize.clean(t) if len(t) > 40 else t
    for pat, rep, _ in ANGLICISMS:
        if rep:
            t = re.sub(pat, rep, t, flags=re.I)
    t = re.sub(r"\b(" + "|".join(map(re.escape, REPLACE_WORDS)) + r")\b", lambda m: _case(m.group(0), REPLACE_WORDS[m.group(0).lower()]), t, flags=re.I)
    t = typography(t)
    return back(t).strip()


def _case(src, rep):
    return rep[:1].upper() + rep[1:] if src[:1].isupper() else rep


def score(text: str) -> dict:
    """Hibák száma a szabályok szerint (kisebb = jobb)."""
    t, _ = _protect(text or "")
    found = humanize.detect(t)
    ang = sum(len(re.findall(p, t, re.I)) for p, _, _ in ANGLICISMS) + len(re.findall(r"\b(" + "|".join(map(re.escape, REPLACE_WORDS)) + r")\b", t, re.I))
    typo = len(re.findall(r'(?<![\w„])"[^"\n]{1,200}"', t)) + len(re.findall(r"(?<=\s)-(?=\s)", t)) + t.count("...") + \
        len(re.findall(r"[ \t]+[,.;:!?]", t)) + len(re.findall(r"[ \t]{2,}", t))
    mix = 1 if re.search(r"\b(Ön|Önök|Önnek|Önöknek|kérjük)\b", t) and re.search(r"\b(neked|veled|te|kérlek|szia)\b", t, re.I) else 0
    sents = [s for s in re.split(r"[.!?]+\s", t) if s.strip()]
    long_ = sum(1 for s in sents if len(s.split()) > 35)
    return {"töltelék": len(found), "anglicizmus": ang, "tipográfia": typo, "tegez/magáz keverés": mix, "túl hosszú mondat": long_,
            "összesen": len(found) + ang + typo + mix + long_}


def rewrite(llm, text: str, tone="üzleti") -> str:
    """Modelles átírás + szabályok; ha a tények (szám, dátum, link) elvesznének, csak a szabályos változat marad."""
    base = rules(text)
    if llm is None:
        return base
    try:
        out = llm.chat([{"role": "system", "content": TONE.get(tone, TONE["üzleti"])}, {"role": "user", "content": text[:4000]}],
                       max_tokens=900) or ""
    except Exception:
        return base
    out = rules(out.strip().strip('"„”'))
    if not out or not humanize.facts_preserved(text, out) or len(out) > 3 * len(text) + 200:
        return base
    return out


def add_tools(tb, llm=None, output=None, settings_get=lambda k: ""):
    from .tools import Tool, ToolError

    def t_polish(text, tone=""):
        tone = "baráti" if str(tone or "").lower().startswith(("bar", "tegez", "lazá")) else "üzleti"
        out = rewrite(llm, text, tone)
        before, after = score(text)["összesen"], score(out)["összesen"]
        return {"text": out + (f"\n\n(Csiszolva – szabályhibák: {before} → {after}.)" if before or after else ""), "polished": out}

    def t_measure():
        if llm is None:
            raise ToolError("a méréshez a helyi modell kell")
        rows = [["Feladat", "Nyers hibák", "Csiszolt hibák", "Nyers válasz", "Csiszolt válasz"]]
        tot_b = tot_a = 0
        for task in TESTS:
            try:
                raw = llm.chat([{"role": "system", "content": "Válaszolj magyarul, röviden."}, {"role": "user", "content": task}], max_tokens=400) or ""
            except Exception as e:
                raw = f"(hiba: {type(e).__name__})"
            pol = rules(raw)
            b, a = score(raw)["összesen"], score(pol)["összesen"]
            tot_b += b
            tot_a += a
            rows.append([task, b, a, raw, pol])
        f = ""
        if output is not None:
            from . import office
            f = output.reserve("Magyar szövegmérés.xlsx")
            office.write_xlsx(f, [("Mérés", rows)])
        return {"text": f"Magyar szövegmérés (10 feladat, szabály-alapú hibaszám): nyers {tot_b} → csiszolt {tot_a}."
                        + (f"\nRészletek: {f}" if f else "") + "\n(A tartalmi minőséget ez nem méri – azt te pontozod a táblázatban.)"}

    tb.add(Tool("text.polish", "magyar szöveg csiszolása: udvarias üzleti (magázó) vagy baráti hang, angolos fordulatok, tipográfia (text, tone?)",
                "read", {"text": (str, True), "tone": (str, False)}, t_polish))
    tb.add(Tool("polish.measure", "magyar szövegmérés: 10 feladat nyersen és csiszolva, hibaszám + Excel", "write", {}, t_measure))
