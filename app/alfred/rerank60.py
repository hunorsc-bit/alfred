"""6.0 (G3) Tudástár: magyar kérdés-bővítés (igekötő-levágás, rokon szavak) és kódos újrarangsorolás.

Miért kód és nem modell: determinisztikus, ezredmásodpercek alatt fut a Legion Go-n, és a mérleg (G1) számot ad rá.
A beágyazó modell (bge-m3), ha van, továbbra is a hibrid keresés része – ez annak a tetejére jön.

1. Bővítés: a kérdés tőszavaihoz (7 betűs, ékezet nélküli tövek) hozzáadjuk
   - az igekötő nélküli alakot (kifizet → fizet), amely a gyűjtemény szókincsében előtagként keres (fizet → fizetes, fizetni);
   - a fogalomcsoport társait (versenyeztet ↔ árajánlat, sérült ↔ hibás / reklamáció, pontoz ↔ értékel).
   A bővített tő súlya kisebb (0,5), így az eredeti szó mindig erősebb.
2. Újrarangsorolás a jelöltek (első 20) között: BM25-pont (normálva) + fogalom-lefedettség (a kérdés hány fogalma
   szerepel a részletben, bővítéssel) + közelség (a találatok milyen közel vannak egymáshoz) + számegyezés.
"""
import math
import re

from .text import fold

PREFIXES = ("vissza", "keresztul", "ossze", "fel", "meg", "ki", "be", "el", "le", "at", "ra", "ra", "hozza", "neki")
# fogalomcsoportok: a tagok 4–7 betűs ékezet nélküli tövek (előtagként illesztve a szókincsre)
GROUPS = [
    ("fizet", "kifizet", "kiegyenl", "atutal", "utal", "torlesz", "megfizet"),
    ("versenyez", "versenyt", "arajanl", "ajanlat", "tender", "beker", "palyaz"),
    ("serul", "serult", "hibas", "hiba", "karos", "karoso", "torott", "reklam", "panasz", "kifogas"),
    ("pontoz", "pontsz", "ertekel", "minosit", "rangsor", "osztalyoz"),
    ("szallit", "beszall", "partner", "eladot", "forgalmaz"),
    ("vasarl", "beszer", "rendel", "megrend", "vetel", "vasarol"),
    ("hatarid", "hatarnap", "esedek", "lejar"),
    ("eloleg", "elore"),
    ("kotber", "kotbe", "kesedel", "buntet"),
    ("kesz", "keszpen", "cash"),
    ("engedel", "jovahag", "hozzaj", "enged"),
    ("hatalyb", "hatalyo", "ervenyb", "ervenyes", "lepes"),
    ("evente", "eves", "ev", "evenkent"),
    ("raktar", "atvetel", "atvesz", "bevetel"),
    ("paritas", "incoter", "dap", "fca", "exw"),
]
_G = [tuple(g) for g in GROUPS]
STOPQ = {"mennyi", "hany", "mikor", "milyen", "melyik", "hogyan", "kell", "lehet", "egy", "ido", "alatt", "teendo", "tortenik",
         "mi", "ki", "mit", "ha", "az", "a", "e", "es", "is", "nem"}


def _strip_prefix(t: str) -> str:
    for p in PREFIXES:
        if t.startswith(p) and len(t) - len(p) >= 4:
            return t[len(p):]
    return ""


SUFFIXES = ("aban", "eben", "anak", "enek", "aval", "evel", "nak", "nek", "val", "vel", "ban", "ben", "bol", "rol", "tol",
            "nal", "nel", "ert", "ra", "re", "ba", "be", "at", "et", "ot", "ak", "ek", "ok", "t")


def _strip_suffix(t: str) -> str:
    """Egyszerű toldalék-levágás (szamlat → szaml, napokban → napok): csak ha legalább 4 betű marad."""
    for sfx in SUFFIXES:
        if t.endswith(sfx) and len(t) - len(sfx) >= 4:
            return t[:-len(sfx)]
    return ""


def _hit(t: str, m: str) -> bool:
    """t (legfeljebb 7 betűs tő) a csoporttag m-hez tartozik-e: egyik a másik eleje (legalább 5 betűn)."""
    m7 = m[:7]
    return t.startswith(m7) or (len(t) >= 5 and m7.startswith(t))


def concepts(qterms) -> list:
    """-> [(eredeti tő, {bővített tő: súly})] kérdésfogalmanként."""
    out = []
    for t in qterms:
        if t in STOPQ:
            continue
        ex = {t: 1.0}
        base = _strip_prefix(t)
        if base:
            ex[base[:7]] = max(ex.get(base[:7], 0), 0.8)
        root = _strip_suffix(t)
        if root:
            ex.setdefault(root, 0.9)
        for g in _G:
            if any(_hit(t, m) or (base and _hit(base, m)) for m in g):
                for m in g:
                    ex.setdefault(m, 0.5)
        out.append((t, ex))
    return out


def expand(qterms, vocab) -> dict:
    """A kérdés tövei + bővítés a gyűjtemény szókincsére illesztve: {szókincs-tő: súly}."""
    w = {}
    vocab = list(vocab)
    for t, ex in concepts(qterms):
        for e, s in ex.items():
            if e in vocab:
                w[e] = max(w.get(e, 0), s)
            if len(e) >= 4 and s < 1.0:
                for v in vocab:
                    if v.startswith(e):
                        w[v] = max(w.get(v, 0), s)
        if t not in w:
            w[t] = 1.0
    return w


def _nums(s: str) -> set:
    return {re.sub(r"[ .]", "", n) for n in re.findall(r"\d[\d .]*\d|\d", s)}


W = (0.3, 0.55)   # 6.0 G3: BM25 : fogalomlefedés (rácsméréssel, DONTESEK D5)


def rerank(q: str, hits: list, term_fn) -> list:
    """hits: [{text, terms, score?}] → újrarendezve, 'rerank' ponttal. term_fn: a tudástár tőképzője."""
    if len(hits) < 2:
        return hits
    cs = concepts(term_fn(q))
    qn = _nums(fold(q))
    top = max((h.get("score") or 0) for h in hits) or 1
    tl = [(h.get("terms") or " ".join(term_fn(h["text"]))).split() for h in hits]

    def match(terms, ex):
        best, at = 0.0, []
        for e, s in ex.items():
            for i, v in enumerate(terms):
                if v == e or (len(e) >= 4 and s < 1.0 and v.startswith(e)):
                    best = max(best, s)
                    at.append(i)
                    break
        return best, at

    # fogalomsúly: a jelöltek közt ritka fogalom többet ér (idf a jelöltkészleten belül)
    n = len(hits)
    cw = []
    for t, ex in cs:
        df = sum(1 for terms in tl if match(terms, ex)[0] > 0)
        cw.append(math.log(1 + n / (df or 1)) if df else 0.0)
    wsum = sum(cw) or 1.0
    out = []
    for h, terms in zip(hits, tl):
        cov, pos = 0.0, []
        for (t, ex), w in zip(cs, cw):
            best, at = match(terms, ex)
            cov += best * w
            pos += at
        cov = cov / wsum if cs else 0.0
        prox = 0.0
        if len(pos) >= 2:
            span = max(pos) - min(pos) + 1
            prox = min(1.0, len(set(pos)) / span * 2)
        num = 0.0
        if qn:
            num = len(qn & _nums(fold(h["text"]))) / len(qn)
        sc = W[0] * ((h.get("score") or 0) / top) + W[1] * cov + 0.1 * prox + 0.05 * num
        out.append((sc, h))
    out.sort(key=lambda x: -x[0])
    return [dict(h, rerank=round(s, 3)) for s, h in out]
