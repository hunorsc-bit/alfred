"""Mímir (8.06) – a nagy tudástár mondatai. A DocOps-féle „tudástár” (dokumentum-gyűjtemények) mondataival nem ütközik:
mentés „tudástárba vele”, minden más „nagy tudástár” vagy „Mímir, …” alakban."""
import re

from .router import Route

URL = re.compile(r"https?://\S+", re.I)
IMG = re.compile(r"(?:[A-Za-z]:\\|/|~)[^\n\"<>|]*?\.(?:png|jpe?g|webp|bmp)\b", re.I)
NAGY = r"(?:nagy\s+tudastar\w*|mimir\w*)"
SAVE = re.compile(r"^\s*(?:mimir\w*[\s,:;-]+)?(?:(?:jo\s+)?tudastarba\s+(?:vele|ezt|azt|ez|is)|(?:tedd|mentsd|rakd|vedd fel)\s+"
                  r"(?:(?:ezt|azt)\s+)?(?:el\s+)?(?:a\s+)?(?:nagy\s+tudastarba|mimirbe|mimirhez)|mimir[\s,:]+(?:mentsd|tedd|jegyezd)"
                  r"(?:\s+el)?(?:\s+ezt)?)\s*[:,.!-]?\s*(.*)$", re.S)
SAVE_TAIL = re.compile(r"^(.*?)[\s,.;-]*(?:jo\s+)?tudastarba\s+(?:vele|ezt)\s*[.!]*$", re.S)


def _source(text: str) -> dict:
    u = URL.search(text)
    if u:
        rest = (text[:u.start()] + text[u.end():]).strip(" ,.;:-")
        return {"url": u.group(0).rstrip(".,;)"), "note": rest}
    i = IMG.search(text)
    if i:
        rest = (text[:i.start()] + text[i.end():]).strip(" ,.;:-")
        return {"path": i.group(0), "note": rest}
    return {"text": text.strip()} if text.strip() else {}


def mimir_rules(text: str, f: str):
    ft = f.strip(" .!?")
    m = SAVE.match(f)
    if m:
        return Route("intent", "mimir.add", _source(text[m.start(1):m.end(1)] if len(text) == len(f) else m.group(1)), 1, 0.95)
    m = SAVE_TAIL.match(f)
    if m and len(text) == len(f):
        return Route("intent", "mimir.add", _source(text[m.start(1):m.end(1)]), 1, 0.95)
    m = re.match(r"^(?:mimir\w*[\s,:;-]+)?(?:keresd?|keress|mit talalsz)\s+(?:meg\s+)?(?:a\s+)?(?:nagy\s+tudastar(?:ban|bol)|mimirnel|mimirben)"
                 r"\s*[:,]?\s*(.+)$", ft) or re.match(r"^mimir\w*[\s,:;-]+(?:keresd?|keress)\s*[:,]?\s*(.+)$", ft) or \
        re.match(r"^(?:mit tud|mit tudsz|mi van)\s+(?:a\s+)?(?:nagy\s+tudastar\w*|mimir\w*)\s+(?:rol|errol|arrol)?\s*[:,]?\s*(.+)$", ft)
    if m:
        q = text[m.start(1):m.end(1)] if len(text) == len(f) else m.group(1)
        return Route("intent", "mimir.search", {"query": q.strip(" ?.!")}, 1, 0.95)
    m = re.match(r"^(?:mutasd|nyisd meg|olvasd fel)\s+(?:a\s+)?" + NAGY + r"\s+#?(\d+)\.?\s*(?:bejegyzes\w*|elem\w*)?$", ft) or \
        re.match(r"^" + NAGY + r"\s+#?(\d+)\.?(?:\s+bejegyzes\w*)?$", ft)
    if m:
        return Route("intent", "mimir.show", {"id": int(m.group(1))}, 1, 0.95)
    m = re.match(r"^(?:torold|torles)\s+(?:a\s+)?" + NAGY + r"\s+#?(\d+)\.?\s*(?:bejegyzes\w*|elem\w*)?$", ft)
    if m:
        return Route("intent", "mimir.delete", {"id": int(m.group(1))}, 1, 0.95)
    if re.fullmatch(r"(?:a\s+)?" + NAGY + r"\s+(?:kategoriai|kategoriak|csoportjai|temai)", ft):
        return Route("intent", "mimir.categories", {}, 1, 0.95)
    m = re.fullmatch(r"(?:mutasd\s+(?:a\s+)?|mi van\s+(?:a\s+)?)?" + NAGY + r"(?:\s+(?:legutobbi|uj)\w*)?(?:\s*[:,]?\s*([a-z ]{4,40}))?", ft)
    if m:
        cat = (m.group(1) or "").strip()
        return Route("intent", "mimir.list", {"category": cat} if cat else {}, 1, 0.9)
    return None
