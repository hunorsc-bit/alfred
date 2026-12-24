"""W13 útválasztó-szabályok: DocOps + tudástár, Sentinel, Scout, Forge.

A Router._rules hívja a W11-szabályok ELŐTT, ezért csak egyértelmű mondatokra illeszkedik.
`f` = fold(text): hosszmegtartó, ékezetmentes kisbetűs alak; T(m, g) az eredeti szövegből vág.
`kb_names`: a tudástár gyűjteményeinek neve (a mag adja), hogy a „mit ír a Szabványok …” rövid alak is menjen.
"""
import os
import re

from .router import PATH_RE, URL_RE, Route

DOC_EXT = r"\.(pdf|docx?|xlsx?|pptx?|csv|txt|md|png|jpe?g|tiff?|bmp)\b"


def _paths(text):
    return [(m.group(1) or m.group(2)).strip() for m in PATH_RE.finditer(text)]


def _is_file(p):
    return bool(re.search(DOC_EXT + r"\s*$", p.lower())) or bool(os.path.splitext(p)[1])


def w13_rules(text: str, f: str, kb_names=()):
    T = lambda m, g: text[m.start(g):m.end(g)].strip(" .,;:!?\"„”") if m and m.group(g) else ""
    paths = _paths(text)
    urls = URL_RE.findall(text)
    url = urls[0].rstrip(".,;:!?)") if urls else ""

    # ================================================================ Forge: ütemezés
    m = re.match(r"^\s*(?:forge,?\s*)?utemezd\s+(.+?)\s*:\s+(.+?)\s+[–—-]\s*([a-z][a-z0-9_]*\.[a-z0-9_.]+)\s*(.*)$", f, re.S)
    if m:
        a = {"schedule": T(m, 1), "name": T(m, 2), "tool": m.group(3)}
        if m.group(4).strip():
            a["args"] = text[m.start(4):].strip()
        return Route("intent", "forge.add", a, 1, 0.9)
    if re.fullmatch(r"\s*(?:forge,?\s*)?(utemezett feladat\w*|utemezesek|mit utemeztel|forge)\s*[?.!]*\s*", f):
        return Route("intent", "forge.list", {}, 1, 0.9)
    if re.fullmatch(r"\s*(?:forge,?\s*)?(utemezett futas\w*|futasi elozmeny\w*)\s*[?.!]*\s*", f):
        return Route("intent", "forge.history", {}, 1, 0.9)
    m = re.match(r"^\s*(?:futtasd|inditsd)\s+most\b\s*(?:az?\s+)?(?:utemezett\s+)?(?:feladatot)?\s*:\s*(.+)$", f)
    if m:
        return Route("intent", "forge.run", {"name": T(m, 1)}, 1, 0.9)
    m = re.match(r"^\s*(?:szuneteltesd|allitsd le|tedd szunetre)\s+(?:az?\s+)?utemezett\s+(?:feladatot)?\s*:?\s*(.+)$", f)
    if m:
        return Route("intent", "forge.pause", {"name": T(m, 1)}, 1, 0.9)
    m = re.match(r"^\s*(?:folytasd|inditsd ujra)\s+(?:az?\s+)?utemezett\s+(?:feladatot)?\s*:?\s*(.+)$", f)
    if m:
        return Route("intent", "forge.resume", {"name": T(m, 1)}, 1, 0.9)
    m = re.match(r"^\s*(?:torold|toroljuk)\s+(?:az?\s+)?utemezett\s+(?:feladatot)?\s*:?\s*(.+)$", f)
    if m:
        return Route("intent", "forge.delete", {"name": T(m, 1)}, 1, 0.9)

    # ================================================================ Scout: web
    if url:
        if re.match(r"^\s*(?:scout,?\s*)?ne figyeld\b", f):
            return Route("intent", "browser.monitor", {"url": url, "stop": 1}, 1, 0.9)
        if re.match(r"^\s*(?:scout,?\s*)?figyeld\b", f) and re.search(r"\b(oldal\w*|weboldal\w*|honlap\w*|arlist\w*|ezt)\b", f[:f.find("http")]):
            rest = text[text.find(url) + len(url):].strip(" .,;:()–-")
            a = {"url": url}
            if rest:
                a["label"] = rest[:80]
            return Route("intent", "browser.monitor", a, 1, 0.9)
        if re.search(r"\b(kepernyokep\w*|screenshot)\b", f):
            return Route("intent", "browser.screenshot", {"url": url}, 1, 0.9)
        m = re.match(r"^\s*(?:scout,?\s*)?(?:nyerd ki|gyujtsd ki|szedd ki)\s+(?:az?\s+)?(.*?)\s*(?:(?:errol|erről|az|a)\s+)?(?:weboldalrol|oldalrol|honlaprol)?\s*:?\s*https?://", f)
        if m:
            a = {"url": url}
            w = re.sub(r"(?i)\b(err[oő]l|az|a)\s*$", "", text[m.start(1):m.end(1)]).strip()
            if w:
                a["what"] = w
            return Route("intent", "browser.extract", a, 1, 0.9)
        if re.search(r"\b(nyisd meg|mutasd)\b.*\bbongesz\w*", f):
            return Route("intent", "browser.open", {"url": url}, 1, 0.9)
        if re.match(r"^\s*(?:scout,?\s*)?olvasd el\b", f) and re.search(r"\b(javascript\w*|js-sel|jssel|edge\w*)\b", f):
            return Route("intent", "browser.read", {"url": url, "js": 1}, 1, 0.9)
        if re.match(r"^\s*scout\b", f):
            return Route("intent", "browser.read", {"url": url}, 1, 0.9)
    if re.fullmatch(r"\s*(?:scout,?\s*)?(figyelt (web)?oldalak|milyen oldalakat figyelsz)\s*[?.!]*\s*", f):
        return Route("intent", "browser.monitor", {}, 1, 0.9)

    # ================================================================ Sentinel: biztonság
    m = re.match(r"^\s*(?:sentinel,?\s*)?(?:biztonsagi szabaly\w*|szabalyellenorzes|jogosultsag\w*)\s*:\s*([a-z][a-z0-9_]*\.[a-z0-9_.]+|\S+)\s*[?.!]*$", f) or \
        re.match(r"^\s*(?:sentinel,?\s*)?mit szabad (?:a|az)\s+([a-z][a-z0-9_]*\.[a-z0-9_.]+)\s*(?:eszkoz\w*)?\s*[?.!]*$", f)
    if m:
        return Route("intent", "security.policy_check", {"tool": T(m, 1)}, 1, 0.9)
    if re.search(r"\b(titokkereses|keress titk\w*|van(?:-e)? benne titok|keress (?:kulcsot|jelszot|tokent))\b", f):
        if paths:
            p = paths[0]
            return Route("intent", "security.secret_scan", {"path": p} if _is_file(p) else {"folder": p}, 1, 0.9)
        m = re.search(r":\s*(.+)$", text, re.S)
        if m:
            return Route("intent", "security.secret_scan", {"text": m.group(1)}, 1, 0.9)
    if re.search(r"\b(promptinjekcio\w*|prompt[- ]injekcio\w*|prompt injection)\b", f):
        if paths and _is_file(paths[0]):
            return Route("intent", "security.prompt_scan", {"path": paths[0]}, 1, 0.9)
        m = re.search(r":\s*(.+)$", text, re.S)
        if m:
            return Route("intent", "security.prompt_scan", {"text": m.group(1)}, 1, 0.9)
    m = re.match(r"^\s*(?:sentinel,?\s*)?(?:keress a naplo\w*|naplokereses)\s*:?\s*(.*)$", f)
    if m:
        return Route("intent", "security.audit_search", {"query": T(m, 1)} if m.group(1).strip() else {}, 1, 0.9)
    if re.fullmatch(r"\s*(?:sentinel,?\s*)?(hash-?lanc\w*|ep a naplo\??|naplo epsege)\s*[?.!]*\s*", f):
        return Route("intent", "security.audit_search", {"n": 5}, 1, 0.9)
    if re.fullmatch(r"\s*(?:sentinel,?\s*)?(homokozo\w*(?: allapot\w*)?|steve homokozo\w*|sandbox)\s*[?.!]*\s*", f):
        return Route("intent", "security.sandbox_status", {}, 1, 0.9)

    # ================================================================ DocOps: tudástár
    m = re.match(r"^\s*(?:docops,?\s*)?(?:tedd|toltsd be|add hozza|vedd fel|rakd)\s+(?:(?:a|az|ezt)\s+)?(?:fajlt\s+|mappat\s+)?(?:a|az)?\s*(.+?)\s+gyujtemeny(?:be|hez)\b", f)
    if m and paths:
        coll = T(m, 1)
        rm = re.match(r"\s*:?\s*(.+)$", text[m.end():], re.S)
        p0 = rm.group(1).strip().strip("\"„”'“") if rm else paths[0]      # szóközös útvonal idézőjel nélkül is
        if not re.match(r"(~|/|[A-Za-z]:[\\/])", p0):
            p0 = paths[0]
        if _is_file(p0):
            return Route("intent", "kb.ingest", {"collection": coll, "path": p0}, 1, 0.9)
        return Route("intent", "doc.index", {"collection": coll, "folder": p0}, 1, 0.9)
    m = re.match(r"^\s*(?:docops,?\s*)?(?:mit ir|mit mond|mi all)\s+(?:a|az)\s+(.+?)\s+(?:gyujtemeny\w*|tudastar\w*)\s*[,:]?\s*(.+)$", f)
    if m:
        return Route("intent", "kb.cite", {"collection": T(m, 1), "question": text[m.start(2):].strip()}, 1, 0.9)
    names = sorted({n for n in (kb_names or ()) if n}, key=len, reverse=True)
    if names:
        from .router import fold
        for n in names:
            m = re.match(r"^\s*(?:docops,?\s*)?(?:mit ir|mit mond|mi all|mit tartalmaz)\s+(?:a|az)\s+(" + re.escape(fold(n)) + r")\b\s*[,:]?\s*(.+)$", f)
            if m:
                return Route("intent", "kb.cite", {"collection": n, "question": text[m.start(2):].strip()}, 1, 0.9)
    m = re.match(r"^\s*(?:docops,?\s*)?(?:a\s+)?tudastar(?:\s+szerint|ban|bol)?\s*[,:]\s*(.+)$", f, re.S)
    if m:
        return Route("intent", "kb.cite", {"question": text[m.start(1):].strip()}, 1, 0.9)
    m = re.match(r"^\s*(?:docops,?\s*)?(?:kulcsszo|pontos kifejezes) a tudastar\w*\s*:?\s*(.+)$", f)
    if m:
        return Route("intent", "kb.search", {"question": T(m, 1)}, 1, 0.9)
    m = re.match(r"^\s*(?:docops,?\s*)?keress a tudastar\w*\s*:?\s*(.+)$", f)
    if m:
        return Route("intent", "kb.hybrid_search", {"question": T(m, 1)}, 1, 0.9)
    if re.fullmatch(r"\s*(?:docops,?\s*)?(indexeld ujra a tudastar\w*|tudastar ujraindexelese|frissitsd a tudastar\w*)\s*[?.!]*\s*", f):
        return Route("intent", "kb.reindex", {}, 1, 0.9)
    if re.fullmatch(r"\s*(?:docops,?\s*)?(tudastar\w*|gyujtemenyek|forrasellenorzes|ellenorizd a tudastar\w*|milyen gyujtemenyek vannak)\s*[?.!]*\s*", f):
        return Route("intent", "kb.source_audit", {}, 1, 0.9)

    # ================================================================ DocOps: dokumentum-műveletek
    if re.fullmatch(r"\s*(?:ocr|szovegfelismer\w*)(?: allapot\w*| motor\w*)?\s*[?.!]*|\s*(?:milyen|van) (?:ocr|szovegfelismer\w*)(?: motor\w*)?(?: van)?\s*[?.!]*", f):
        return Route("intent", "doc.ocr", {}, 1, 0.9)
    if not paths:
        return None
    p = paths[0]
    if re.search(r"\b(ismerd fel|szovegfelismer\w*|ocr)\b", f) or (re.match(r"^\s*olvasd be\b", f) and re.search(r"\.(png|jpe?g|tiff?|bmp)\b", f)):
        return Route("intent", "doc.ocr", {"path": p}, 1, 0.9)
    if re.search(r"\b(nyerd ki|gyujtsd ki|szedd ki)\b.*\b(mezo\w*|adat\w*|adoszam\w*|iban\w*|osszeg\w*|datum\w*)", f):
        return Route("intent", "doc.extract_fields", {"path": p}, 1, 0.9)
    if re.search(r"\b(sorold be|milyen dokumentum|milyen tipusu|osztalyozd)\b", f):
        return Route("intent", "doc.classify", {"path": p}, 1, 0.9)
    if re.search(r"\b(duplikat\w*|ismetlod\w* fajl\w*|azonos fajl\w*)\b", f) and not _is_file(p):
        return Route("intent", "doc.dedupe", {"folder": p}, 1, 0.9)
    if re.search(r"\b(takard ki|kitakar\w*|anonimiz\w*)\b", f) and _is_file(p):
        a = {"path": p}
        wm = re.search(r"\b(?:nevek|neveket)\s*:\s*(.+)$", text)
        if wm:
            a["words"] = wm.group(1).strip()
        return Route("intent", "doc.redact", a, 1, 0.9)
    if len(paths) >= 2 and _is_file(paths[0]) and _is_file(paths[1]) and \
            re.search(r"\b(hasonlitsd ossze|vesd ossze|mi valtozott|osszevetes|kulonbseg\w*|verzio\w*)\b", f) and \
            not re.search(r"\b(arlist\w*|ajanlat\w*)", f):
        return Route("intent", "doc.compare", {"old": paths[0], "new": paths[1]}, 1, 0.9)
    if re.search(r"\b(mutasd a tablazat\w*|tablazatok\w*|milyen tablazat\w*)\b", f) and not re.search(r"\bexcel\w*\b", f):
        return Route("intent", "doc.table_extract", {"path": p}, 1, 0.9)
    return None
