"""6.0 (G1/G3/G4) Állítás-ellenőrzés kóddal: a válasz minden mondata alá van-e támasztva a hivatkozott forrással.

Modell nélkül, determinisztikusan:
- a válasz mondatokra bomlik; a mondat hivatkozásai: [1], [2,3], [p. 12] alakúak;
- egy mondat ALÁTÁMASZTOTT, ha minden benne lévő szám megvan a hivatkozott forrás(ok)ban, és a tartalmas szavainak
  legalább `TERM_MIN` része is (szótő-egyezés, ékezetfüggetlen);
- HIVATKOZOTT, DE NEM ALÁTÁMASZTOTT, ha van hivatkozása, de a fenti nem teljesül; HIVATKOZÁS NÉLKÜLI, ha nincs hivatkozása
  (ilyenkor az összes forrással szemben is megnézzük, és jelezzük, ha egyikben sincs meg);
- nem létező forrásszámra mutató hivatkozás: ÉRVÉNYTELEN.
Ellentmondás-jelzés (G4): ugyanarra a kulcsszóra (pl. „határidő”) két forrás eltérő számot ad, vagy az egyik tagad, a másik állít.
Ez jelzés, nem ítélet: a felület így is írja ki („lehetséges ellentmondás”).
"""
import re

from .notebook import _fold, _terms

TERM_MIN = 0.5
SKIP_TERMS = {"forras", "forrasa", "szerint", "alapjan", "valasz", "kerdes", "eseten", "kell", "lehet", "vagy", "illetve",
              "tovabba", "amely", "ameny", "ezert", "igen", "eseten"}
CITE_RE = re.compile(r"\[\s*(?:p\.\s*)?(\d+(?:\s*[,;\-–]\s*\d+)*)\s*\]", re.I)
NUM_RE = re.compile(r"(?<![\w.,])(\d{1,3}(?:[  .]\d{3})+|\d+)(?:[,.](\d+))?(?![\w])")
NEG_RE = re.compile(r"\b(nem|nincs|tilos|soha|sem|not|no|never)\b")


def numbers(text: str) -> set:
    out = set()
    for m in NUM_RE.finditer(str(text or "")):
        whole = re.sub(r"[  .]", "", m.group(1))
        out.add(whole + ("," + m.group(2) if m.group(2) else ""))
    return out


def content_terms(text: str) -> set:
    return {t for t in _terms(CITE_RE.sub(" ", str(text or ""))) if not t.isdigit() and t[:6] not in SKIP_TERMS and len(t) >= 3}


def sentences(text: str) -> list:
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    if not t:
        return []
    parts = re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÖŐÚÜŰ0-9„\"(\-–•])|\n+|\s+[•\-–]\s+", t)
    return [p.strip() for p in parts if len(p.strip()) >= 3]


def cites(sentence: str) -> list:
    out = []
    for m in CITE_RE.finditer(sentence):
        for piece in re.split(r"\s*[,;]\s*", m.group(1)):
            if re.match(r"^\d+\s*[\-–]\s*\d+$", piece):
                a, b = [int(x) for x in re.split(r"\s*[\-–]\s*", piece)]
                out += list(range(a, min(b, a + 20) + 1))
            elif piece.strip().isdigit():
                out.append(int(piece))
    return out


def supported(sentence: str, src_text: str) -> tuple:
    """-> (ok, ok_számok, szóarány)"""
    nums = numbers(CITE_RE.sub(" ", sentence))
    src_nums = numbers(src_text)
    nums_ok = nums <= src_nums
    terms = content_terms(sentence)
    if not terms:
        return nums_ok and bool(nums), nums_ok, 1.0 if nums else 0.0
    st = set(_terms(src_text))
    ratio = len(terms & st) / len(terms)
    return nums_ok and ratio >= TERM_MIN, nums_ok, round(ratio, 2)


def check(answer: str, sources: dict) -> dict:
    """sources: {szám: szöveg}. -> {"items":[{text, cites, status, ratio}], "supported", "unsupported", "uncited", "invalid",
    "total", "faithful": bool}"""
    items = []
    for s in sentences(answer):
        cs = cites(s)
        plain = CITE_RE.sub("", s).strip(" .")
        if len(content_terms(plain)) < 2 and not numbers(plain):
            continue                                   # „Igen.”, „A források szerint:” – nem állítás
        if cs:
            bad = [c for c in cs if c not in sources]
            if bad and len(bad) == len(cs):
                items.append({"text": s, "cites": cs, "status": "invalid", "ratio": 0.0})
                continue
            txt = "\n".join(sources[c] for c in cs if c in sources)
            ok, _, ratio = supported(s, txt)
            items.append({"text": s, "cites": cs, "status": "supported" if ok else "unsupported", "ratio": ratio})
        else:
            txt = "\n".join(sources.values())
            ok, _, ratio = supported(s, txt)
            items.append({"text": s, "cites": [], "status": "uncited" if ok else "unsupported", "ratio": ratio})
    cnt = {k: sum(1 for i in items if i["status"] == k) for k in ("supported", "unsupported", "uncited", "invalid")}
    return {"items": items, **cnt, "total": len(items),
            "faithful": bool(items) and cnt["unsupported"] == 0 and cnt["invalid"] == 0}


def best_span(claim: str, src: str) -> tuple:
    """A forrásrészlet azon mondata, amely a legjobban alátámasztja az állítást -> (kezdet, vég) karakterhely, vagy (0, 0)."""
    ct = content_terms(CITE_RE.sub("", claim))
    cn = numbers(claim)
    best, span = 0.0, (0, 0)
    for m in re.finditer(r"[^.!?\n]+[.!?]?", src):
        s = m.group(0)
        if len(s.strip()) < 3:
            continue
        st = set(_terms(s))
        sc = (len(ct & st) / len(ct) if ct else 0.0) + (0.5 * len(cn & numbers(s)) / len(cn) if cn else 0.0)
        if sc > best:
            best, span = sc, (m.start() + len(s) - len(s.lstrip()), m.end())
    return span if best >= 0.34 else (0, 0)


def label(status: str) -> str:
    return {"supported": "alátámasztott", "unsupported": "hivatkozott, de nem alátámasztott", "uncited": "hivatkozás nélkül",
            "invalid": "nem létező forrásra hivatkozik"}.get(status, status)


# ---------------------------------------------------------------- ellentmondás-jelzés (G4)
def _windows(text: str, key: str, width=60) -> list:
    f = _fold(text)
    out = []
    for m in re.finditer(r"\b" + re.escape(_fold(key)), f):
        out.append(f[max(0, m.start() - width):m.end() + width])
    return out


def conflicts(sources: dict, keys) -> list:
    """sources: {szám: szöveg}; keys: kulcsszavak (a kérdés tartalmas szavai). -> [{key, a, b, why}]"""
    out = []
    ids = sorted(sources)
    for key in [k for k in keys if len(k) >= 4][:8]:
        facts = {}
        for i in ids:
            ws = _windows(sources[i], key)
            if not ws:
                continue
            nums = set()
            neg = False
            for w in ws:
                nums |= numbers(w)
                neg = neg or bool(NEG_RE.search(w))
            facts[i] = (nums, neg)
        for x in range(len(ids)):
            for y in range(x + 1, len(ids)):
                a, b = ids[x], ids[y]
                if a not in facts or b not in facts:
                    continue
                (na, ga), (nb, gb) = facts[a], facts[b]
                if na and nb and not (na & nb):
                    out.append({"key": key, "a": a, "b": b, "why": f"eltérő szám: {', '.join(sorted(na)[:3])} ↔ {', '.join(sorted(nb)[:3])}"})
                elif ga != gb and not (na or nb):
                    out.append({"key": key, "a": a, "b": b, "why": "az egyik tagad, a másik állít"})
    seen, uniq = set(), []
    for c in out:
        k = (c["a"], c["b"])
        if k not in seen:
            seen.add(k)
            uniq.append(c)
    return uniq[:6]
