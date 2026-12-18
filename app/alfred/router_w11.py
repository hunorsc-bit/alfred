"""W11 útválasztó-szabályok: számolók, ellenőrzők, dokumentum-átalakító, Hawkeye (beszerzés).

A Router._rules hívja a meglévő iroda-szabályok ELŐTT. `f` = fold(text): hosszmegtartó, ékezetmentes kisbetűs alak,
ezért a csoportok pozíciója az eredeti szövegben is érvényes (T segéd).
"""
import re

from .router import PATH_RE, Route

CUR = r"(ft|huf|forint\w*|eur\w*|€|usd|dollar\w*|\$|chf|frank\w*|gbp|font\w*|czk|pln|ron|cny|jpy)"
NUMS = r"(\d{1,3}(?:[ .]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)"
CUR_TARGET = {"forint": "HUF", "ft": "HUF", "huf": "HUF", "eur": "EUR", "euro": "EUR", "dollar": "USD", "usd": "USD",
              "frank": "CHF", "chf": "CHF", "font": "GBP", "gbp": "GBP"}


def _cur(word: str) -> str:
    w = word.lower().strip()
    for k, v in CUR_TARGET.items():
        if w.startswith(k):
            return v
    return {"€": "EUR", "$": "USD"}.get(w, w.upper()[:3])


def _paths(text: str) -> list:
    return [(m.group(1) or m.group(2)).strip() for m in PATH_RE.finditer(text)]


def w11_rules(text: str, f: str):
    T = lambda m, g: text[m.start(g):m.end(g)].strip(" .,;:!?\"„”") if m and m.group(g) else ""
    paths = _paths(text)

    # ---------------------------------------------------------------- árfolyam / átváltás
    m = re.search(NUMS + r"\s*" + CUR + r"\s+(?:forintban|ft-ban|huf-ban|euroban|eurob\w*|dollarban|usd-ben|frankban|fontban)\b", f)
    if m:
        to = re.search(r"(forintban|ft-ban|huf-ban|euroban|eurob\w*|dollarban|usd-ben|frankban|fontban)", f[m.end(2):]).group(1)
        a = {"amount": T(m, 1), "frm": _cur(m.group(2)), "to": _cur(to)}
        dm = re.search(r"(\d+)\s*(nap|het|honap)\w*\s*(?:ezelott|ezelotti|korabban)", f)
        if dm and "es " not in f[dm.start() - 3:dm.start()]:
            a["day"] = f"{dm.group(1)} {dm.group(2)} ezelőtt"
        return Route("intent", "fx.convert", a, 1, 0.9)
    m = re.search(r"\b(?:mennyi|mennyi az?|mi az?|milyen)?\s*(?:a |az )?(euro|eur|dollar|usd|frank|chf|font|gbp)\w*\s*(?:arfolyam\w*|mai arfolyam\w*)", f) \
        or re.search(r"\b(?:mennyi|mennyi volt) (?:ma )?(?:az? )?(euro|eur|dollar|usd|frank|chf|font|gbp)\w*\b", f) \
        or re.search(r"\barfolyam\w*\s*:?\s*(eur|usd|chf|gbp|euro|dollar|frank|font)\w*", f)
    if m and "ban" not in f[m.end():m.end() + 12]:
        a = {"currency": _cur(m.group(1))}
        dm = re.search(r"(\d+)\s*(nap|het|honap)\w*\s*(?:ezelott|ezelotti|korabban|napja)|\b(\d+)\s*napja\b", f)
        if dm:
            a["day"] = f"{dm.group(1) or dm.group(3)} nap ezelőtt" if not dm.group(2) or dm.group(2) == "nap" else f"{dm.group(1)} {dm.group(2)} ezelőtt"
        return Route("intent", "fx.rate", a, 1, 0.9)

    # ---------------------------------------------------------------- ÁFA
    m = re.search(NUMS + r"\s*(?:ft|forint\w*|huf)?\s*(netto|brutto)\w*\s*(?:ara|osszeg\w*)?\s*(?:brutto|netto)?\w*", f)
    if m and re.search(r"\b(afa|brutto|netto)\w*", f) and re.search(r"\b(mennyi|szamold|szamitsd|mi az?|bruttoban|nettoban|nettoja|bruttoja|afaval|afa)\b", f):
        gross = bool(re.search(r"\bbrutto\w*\b.*\bnetto(ja|ban)\b|\b" + re.escape(m.group(1)) + r"\s*(ft\s*)?brutto(?!ban)", f))
        rm = re.search(r"(\d{1,2})\s*%", f)
        a = {"amount": T(m, 1), "gross": 1 if gross else 0}
        if rm:
            a["rate"] = rm.group(1)
        return Route("intent", "vat.calc", a, 1, 0.9)
    m = re.search(r"\b(?:afa|afat|afaja)\b\D{0,15}" + NUMS, f) or re.search(NUMS + r"\s*(?:ft|forint\w*)?\s*(?:afaval|afastul|bruttoban)", f)
    if m:
        rm = re.search(r"(\d{1,2})\s*%", f)
        a = {"amount": T(m, 1), "gross": 0}
        if rm:
            a["rate"] = rm.group(1)
        return Route("intent", "vat.calc", a, 1, 0.85)

    # ---------------------------------------------------------------- mértékegység
    U = r"(mg|g|gramm|dkg|deka|kg|kilo\w*|q|t|tonna\w*|lb|font|oz|mm|cm|dm|m|meter\w*|km|in|inch|col|ft|lab|ml|cl|dl|l|liter\w*|hl|m3|gal\w*|m2|ha|km2)"
    m = re.search(NUMS + r"\s*" + U + r"\s+(?:hany|mennyi)\s+" + U + r"\b", f) or \
        re.search(r"\b(?:hany|mennyi)\s+" + U + r"\s+(?:az?\s+)?" + NUMS + r"\s*" + U + r"\b", f)
    if m:
        if m.re.pattern.startswith(NUMS):
            return Route("intent", "unit.convert", {"value": T(m, 1), "frm": T(m, 2), "to": T(m, 3)}, 1, 0.9)
        return Route("intent", "unit.convert", {"value": T(m, 2), "frm": T(m, 3), "to": T(m, 1)}, 1, 0.9)
    m = re.search(r"(?:valtsd at|atvaltva|valtas)?\s*" + NUMS + r"\s*" + U + r"\s*(?:-?(?:ban|ben|ba|be|ra|re|-ba|-be|ban)\b|\s+(?:to|into)\s+)?\s*(?:->|=>|-ba|-be)?\s*" + U + r"-?(?:ban|ben|ba|be|ra|re)\b", f)
    if m and re.search(r"\b(valtsd|valts|hany|mennyi|atvalt\w*)\b|(ban|ben)\b", f):
        return Route("intent", "unit.convert", {"value": T(m, 1), "frm": T(m, 2), "to": T(m, 3)}, 1, 0.85)

    # ---------------------------------------------------------------- munkanap
    m = re.search(r"\b(\d{1,4})\s*munkanap", f)
    if m and re.search(r"\b(melyik nap|mikor|milyen nap|datum|hanyadika|erkezik|mulva|tol\b|tol |-tol|tol$|utan|elott|szamold|szamitsd)", f) \
            and not re.search(r"\b(kerj ajanlatot|rendeles\w*:|megrendel\w*)\b", f):
        a = {"days": int(m.group(1))}
        if re.search(r"\b(elott|vissza)\b", f):
            a["days"] = -a["days"]
        dm = re.search(r"(\d{4}[.-]\d{1,2}[.-]\d{1,2})", f)
        if dm:
            a["start"] = dm.group(1)
        return Route("intent", "workday.calc", a, 1, 0.9)

    # ---------------------------------------------------------------- ellenőrzők
    if re.search(r"\b(ellenoriz\w*|ellenorzes\w*|helyes\w*|jo-e|valid\w*|nezd meg)\b", f) or re.match(r"^\s*(adoszam|iban|bankszamla\w*)\b", f):
        tx = re.search(r"\b(HU\s?\d{8}|\d{8}-?\d-?\d{2})\b", text, re.I)
        ib = re.search(r"\b([A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){2,7}(?:\s?[A-Z0-9]{1,4})?)\b", text) or \
            re.search(r"\b(\d{8}-\d{8}(?:-\d{8})?)\b", text)
        if ib and (re.search(r"\b(iban|bankszamla\w*|szamlaszam\w*)\b", f) or not tx or len(re.sub(r'\D', '', ib.group(1))) >= 16):
            return Route("intent", "iban.check", {"number": ib.group(1)}, 1, 0.9)
        if tx:
            return Route("intent", "taxid.check", {"number": tx.group(1)}, 1, 0.9)
    m = re.search(r"\b(?:mit jelent (?:az? )?|incoterms?\w*\s*:?\s*|szallitasi feltetel\w*\s*:?\s*)(exw|fca|cpt|cip|dap|dpu|ddp|fas|fob|cfr|cif)\b", f) or \
        re.search(r"\b(exw|fca|cpt|cip|dap|dpu|ddp|fas|fob|cfr|cif)\b\s*(?:mit jelent|jelentese|paritas\w*|incoterms?)", f)
    if m:
        return Route("intent", "incoterms.explain", {"code": m.group(1).upper()}, 1, 0.9)
    if re.fullmatch(r"\s*(incoterms?|incoterms 2020|mik az incoterms\w*)\s*[?.!]*\s*", f):
        return Route("intent", "incoterms.explain", {}, 1, 0.9)

    # ---------------------------------------------------------------- dokumentum-átalakító, táblázatok
    if paths:
        p0 = paths[0]
        if re.search(r"\b(alakitsd|konvertald|alakits)\b.*\b(szoveg\w*|markdown)\b|\bmi van (ebben|a) (a )?fajl\w*\b|\b(szoveg\w*) (ebbol|a fajlbol)\b", f):
            return Route("intent", "doc.convert", {"path": p0}, 1, 0.9)
        if re.search(r"\b(nyerd ki|szedd ki|emeld ki|mentsd ki)\b.*\btablazat\w*|\btablazat\w* (a |ebbol a )?pdf\w*", f):
            return Route("intent", "pdf.table", {"path": p0}, 1, 0.9)
        if re.search(r"\barlist\w*\b", f) and re.search(r"\b(hasonlitsd|vesd ossze|osszevet\w*|osszehasonlit\w*)\b", f) and len(paths) >= 2:
            return Route("intent", "pricelist.compare", {"old": paths[0], "new": paths[1]}, 1, 0.9)
        if re.search(r"\b(fuzd ossze|osszefuz\w*|egyesitsd|merge)\b", f):
            return Route("intent", "excel.merge", {"paths": ";".join(paths)}, 1, 0.9)
        if re.search(r"\brendelese?\w*\b", f) and re.search(r"\b(toltsd be|importal\w*|olvasd be|toltsd fel)\b", f):
            return Route("intent", "order.import", {"path": p0}, 1, 0.9)

    # ---------------------------------------------------------------- Hawkeye: beszállítók
    m = re.match(r"^\s*(?:uj beszallito|vedd fel beszallitonak|beszallito felvetele|vegyel fel egy beszallitot)\s*[:,-]?\s*(.+)$", f)
    if m:
        rest = T(m, 1)
        a = {}
        em = re.search(r"[^\s,;<>]+@[^\s,;<>]+\.[a-z]{2,}", rest, re.I)
        if em:
            a["email"] = em.group(0)
            rest = rest.replace(em.group(0), " ")
        lm = re.search(r"\b(angol(?:ul)?|english|magyar(?:ul)?)\b", rest, re.I)
        if lm:
            a["lang"] = "en" if lm.group(1).lower().startswith(("ang", "eng")) else "hu"
            rest = rest.replace(lm.group(0), " ")
        cm = re.search(r"\b(EUR|USD|HUF|CHF|GBP)\b", rest, re.I)
        if cm:
            a["currency"] = cm.group(1).upper()
            rest = rest.replace(cm.group(0), " ")
        dm = re.search(r"\b(\d{1,3})\s*munkanap\b", rest)
        if dm:
            a["lead_days"] = int(dm.group(1))
            rest = rest.replace(dm.group(0), " ")
        parts = [p.strip() for p in re.split(r"[,;]", rest) if p.strip()]
        if parts:
            a["name"] = parts[0]
        return Route("intent", "supplier.add", a, 1, 0.9)
    m = re.match(r"^\s*(?:beszallitok|beszallitoim|beszallitolista|mutasd a beszallitokat|kik a beszallitoim)\b\s*[:-]?\s*(.*?)[?.!]*$", f)
    if m:
        return Route("intent", "supplier.list", {"query": T(m, 1)} if T(m, 1) else {}, 1, 0.9)

    # ---------------------------------------------------------------- ajánlatkérés, ajánlatok
    m = re.match(r"^\s*kerj (?:be )?ajanlatot\s*(?:erre\s*:?\s*)?(.+?)\s+(?:a|az)\s+(.+?)\s*(?:cegektol|cegtol|-tol|-tol|tol|tol)\b\s*(.*)$", f)
    if m and not re.search(r"\bkedvezmeny\w*", f):
        item_raw, sup, tail = T(m, 1), T(m, 2), f[m.start(3):]
        a = {"item": item_raw, "suppliers": re.sub(r"\s*(cegek|ceg)$", "", sup)}
        qm = re.search(r"(\d[\d .]*\s*(?:db|darab|kg|m|t|tonna|l|liter|m2|m3|csomag|doboz|raklap)\b)", f[m.start(1):m.end(1)])
        if qm:
            a["qty"] = text[m.start(1) + qm.start(1):m.start(1) + qm.end(1)].strip()
        dm = re.search(r"hatarid\w*\s*:?\s*(\d{4}[.-]\d{1,2}[.-]\d{1,2}|\d+\s*(?:munkanap|nap|het)\w*\s*mulva)", f[m.start(1):m.end(1)] + " " + tail)
        if dm:
            a["due"] = dm.group(1)
        for k in ("qty", "due"):
            if k in a:
                a["item"] = re.sub(r"\s*,?\s*(?:hatarid\w*\s*:?\s*)?" + re.escape(a[k]), "", a["item"], flags=re.I)
        a["item"] = re.sub(r"\s*,?\s*hat[aá]rid\w*\s*:?\s*$", "", a["item"], flags=re.I).strip(" ,")
        if re.search(r"\bangolul|english\b", f):
            a["lang"] = "en"
        elif re.search(r"\bmagyarul\b", f):
            a["lang"] = "hu"
        return Route("intent", "rfq.draft", a, 1, 0.9)
    m = re.match(r"^\s*(?:ajanlat (?:jott|erkezett)|rogzitsd az ajanlatot|uj ajanlat)\s*(?:az|a)?\s*(.+?)(?:-tol|-tol|tol|tol|\s+cegtol)?\s*:\s*(.+)$", f) \
        or re.match(r"^\s*(.+?) ajanlata\s*:\s*(.+)$", f)
    if m and not re.search(r"\bkeszits\b", f[:12]):
        sup = re.sub(r"(-?t[oó]l|-?t[oő]l)$", "", T(m, 1)).strip()
        body = T(m, 2)
        if paths and body.strip().strip("\"„”") in paths:
            return Route("intent", "offer.add", {"supplier": sup, "path": paths[0]}, 1, 0.9)
        return Route("intent", "offer.add", {"supplier": sup, "text": body}, 1, 0.9)
    if re.search(r"\b(hasonlitsd ossze|vesd ossze|osszevetes\w*|osszehasonlit\w*)\b.*\bajanlat\w*|\bajanlat\w* (osszevetes\w*|osszehasonlit\w*)", f) \
            and not re.search(r"\barlist\w*|visszaigazol\w*", f):
        m = re.search(r"\b(?:erre|ehhez)\s*:?\s*(.+?)\s*(?:[-–]|$)", f)
        a = {}
        if m:
            a["rfq"] = T(m, 1).split(" – ")[0].split(" - ")[0]
        rm = re.search(r"\b(AK-\d{4}-\d{4})\b", text, re.I)
        if rm:
            a["rfq"] = rm.group(1).upper()
        return Route("intent", "offer.compare", a, 1, 0.9)

    # ---------------------------------------------------------------- megrendelés, visszaigazolás
    m = re.match(r"^\s*(?:keszits|irj|csinalj|allits ossze)\s+(?:egy\s+)?(?:uj\s+)?megrendelest\s+(?:az|a)?\s*(.+?)\s*(?:reszere|szamara|-nak|-nek|nak|nek)\s*[:,]?\s*(.*)$", f)
    if m:
        a = {"supplier": T(m, 1), "items": T(m, 2) or "ajánlat alapján"}
        dm = re.search(r"hatarid\w*\s*:?\s*(\d{4}[.-]\d{1,2}[.-]\d{1,2}|\d+\s*(?:munkanap|nap|het)\w*\s*mulva)", f)
        if dm:
            a["due"] = dm.group(1)
            a["items"] = re.sub(r"\s*,?\s*hat[aá]rid\w*\s*:?\s*" + re.escape(text[dm.start(1):dm.end(1)]), "", a["items"], flags=re.I)
        a["items"] = re.sub(r"\s*,?\s*pdf-?ben\s*$", "", a["items"], flags=re.I).strip(" ,.") or "ajánlat alapján"
        if re.search(r"\bangolul|english\b", f):
            a["lang"] = "en"
        return Route("intent", "po.create", a, 1, 0.9)
    m = re.search(r"\b(?:vesd ossze|ellenorizd|hasonlitsd ossze|egyeztesd)\b.*\bvisszaigazolas\w*.*?\b([a-z]{0,3}-?\d{4}-?\d{0,4}|\d{3,})\b", f) or \
        re.search(r"\bvisszaigazolas\w*\s*(?:ellenorzes\w*|egyeztetes\w*)\s*:?\s*([a-z]{0,3}-?\d{4}-?\d{0,4}|\d{3,})", f)
    if m:
        a = {"order": T(m, 1).upper() if not T(m, 1).isdigit() else T(m, 1)}
        if paths:
            a["path"] = paths[0]
        else:
            tm = re.search(r":\s*(.+)$", text)
            if tm and not re.search(r"\d{3,}\s*$", tm.group(1)[:8]):
                a["text"] = tm.group(1)
        return Route("intent", "po.confirm_check", a, 1, 0.9)

    # ---------------------------------------------------------------- levelek
    m = re.search(r"\b([a-z]{0,3}-?\d{4}-?\d{0,4}|\d{3,})\s*(?:-?(?:as|es|os|s))?\s*(?:szamu\s*)?(?:rendeles|megrendeles)?\w*\s+(\d+)\s*(?:napot|hetet|napig)\s*(?:csuszik|kesik|kesett|csuszott)", f)
    if m:
        days = int(m.group(2)) * (7 if "het" in f[m.start(2):m.end(2) + 8] else 1)
        a = {"kind": "késés", "order": T(m, 1).upper() if not T(m, 1).isdigit() else T(m, 1), "days": days}
        rm = re.search(r"\bok(?:a)?\s*:\s*(.+?)(?:\s*[–-]\s*irj|\.|$)", f)
        if rm:
            a["reason"] = T(rm, 1)
        if re.search(r"\bangolul|english\b", f):
            a["lang"] = "en"
        return Route("intent", "letter.supplier", a, 1, 0.9)
    m = re.search(r"\bkerj\s+(?:mennyisegi\s+)?kedvezmeny\w*\s+(?:a|az)\s+(.+?)(?:-tol|-tol|tol|tol)\s+(.+?)\s+tetel\w*\s*,?\s*(.+?)\s*felett", f)
    if m:
        return Route("intent", "letter.supplier", {"kind": "kedvezmény", "supplier": T(m, 1), "item": T(m, 2), "qty": T(m, 3)}, 1, 0.9)

    # ---------------------------------------------------------------- rendelések
    m = re.match(r"^\s*(?:uj rendeles|rogzitsd a rendelest|rendeles rogzitese|uj beszerzes)\s*(?:az|a)?\s*(.+?)\s*:\s*(.+)$", f)
    if m:
        a = {"supplier": re.sub(r"(-?t[oó]l|-?t[oő]l|-?n[aá]l|-?n[eé]l)$", "", T(m, 1)), "items": T(m, 2)}
        dm = re.search(r"(?:hatarid\w*|erkezes\w*)\s*:?\s*(\d{4}[.-]\d{1,2}[.-]\d{1,2}|\d+\s*(?:munkanap|nap|het)\w*\s*mulva)", f)
        if dm:
            a["due"] = dm.group(1)
            a["items"] = re.sub(r"\s*,?\s*(?:hat[aá]rid\w*|érkezés\w*|erkezes\w*)\s*:?\s*" + re.escape(text[dm.start(1):dm.end(1)]), "", a["items"], flags=re.I)
        return Route("intent", "order.add", a, 1, 0.9)
    m = re.search(r"\bemlekeztess\s+(\d+)\s*nap\w*\s+(?:a|az)\s+([a-z]{0,3}-?\d{4}-?\d{0,4}|\d{3,})\b.*\b(erkezes|beerkezes|szallitas)\w*\s+elott", f)
    if m:
        return Route("intent", "order.remind", {"order": T(m, 2).upper() if not T(m, 2).isdigit() else T(m, 2), "days_before": int(m.group(1))}, 1, 0.9)
    m = re.search(r"\b(?:a\s+)?([a-z]{0,3}-?\d{4}-?\d{0,4}|\d{3,})\s*(?:-?(?:as|es|os|s))?\s*(?:szamu\s*)?(?:rendeles|megrendeles)?\w*\s+"
                  r"(megerkezett|beerkezett|visszaigazolva|visszaigazoltak|lezarva|torolve|lemondva|reszben beerkezett)\b", f)
    if m:
        return Route("intent", "order.update", {"order": T(m, 1).upper() if not T(m, 1).isdigit() else T(m, 1), "status": m.group(2).replace("visszaigazoltak", "visszaigazolva")}, 1, 0.9)
    m = re.search(r"\b(?:rendeles|megrendeles)\s+([a-z]{0,3}-?\d{4}-?\d{0,4}|\d{3,})\s+(?:uj\s+)?hatarid\w*\s*:?\s*(.+)$", f)
    if m:
        return Route("intent", "order.update", {"order": T(m, 1).upper() if not T(m, 1).isdigit() else T(m, 1), "due": T(m, 2)}, 1, 0.9)
    if re.search(r"\b(heti statusz|beszerzesi (?:allapot|osszesito|statusz)|statuszosszesito)\b|\bmi erkezik (?:ezen a heten|a heten)\b", f):
        a = {}
        if paths:
            a["path"] = paths[0]
        return Route("intent", "status.report", a, 1, 0.9)
    m = re.match(r"^\s*(nyitott|keso|kesesben levo|kesesben|a heti|heti|beerkezett|osszes)?\s*(?:rendelesek|rendeleseim|beszerzesek|megrendelesek)\b\s*[:-]?\s*(.*?)[?.!]*$", f)
    if m:
        filt = {"nyitott": "nyitott", "keso": "késik", "kesesben": "késik", "kesesben levo": "késik", "heti": "héten", "a heti": "héten",
                "beerkezett": "beérkezett", "osszes": "mind"}.get(m.group(1) or "", "")
        a = {"filter": filt} if filt else {}
        if T(m, 2):
            a["supplier"] = T(m, 2)
        return Route("intent", "order.list", a, 1, 0.9)
    if re.fullmatch(r"\s*(mi kesik|melyik rendeles kesik|mik kesnek|kesik valami)\s*[?.!]*\s*", f):
        return Route("intent", "order.list", {"filter": "késik"}, 1, 0.9)

    # ---------------------------------------------------------------- szállítási papírok
    m = re.search(r"\b(?:toltsd ki|keszitsd el|keszits)\s+(?:a|az|egy)?\s*(szallitolevel\w*|cmr\w*(?:-adatlap\w*)?|rakodasi list\w*)\s+(?:az|a)?\s*([a-z]{0,3}-?\d{4}-?\d{0,4}|\d{3,})", f)
    if m:
        k = m.group(1)
        kind = "CMR" if k.startswith("cmr") else ("rakodási lista" if k.startswith("rakod") else "szállítólevél")
        return Route("intent", "shipdoc.fill", {"order": T(m, 2).upper() if not T(m, 2).isdigit() else T(m, 2), "kind": kind}, 1, 0.9)
    r = _agents_rules(text, f, T, paths)
    if r:
        return r
    return None


APP_WORDS = r"(excel[\w-]*|word[\w-]*|outlook[\w-]*|powerpoint[\w-]*|edge[\w-]*|chrome[\w-]*|firefox[\w-]*|jegyzettomb[\w-]*|notepad|szamologep[\w-]*|fajlkezelo[\w-]*|" \
            r"intezo[\w-]*|beallitasok[\w-]*|teams[\w-]*|paint[\w-]*|terminal[\w-]*|feladatkezelo[\w-]*|spotify[\w-]*|steam[\w-]*|legion space)"


AGENT_RE = r"(hawkeye|rocket|shuri|jarvis|steve|atlas|spectre|pepper|chronos|friday|zeus|stark|athena|rose|vision|veronica|gecko|herald|banner|hulk|docops|sentinel|scout|forge|ultron|jerome|hercules|storm|fury|thor|quicksilver|falcon|wong|ant-?man)"


def _agents_rules(text, f, T, paths):
    # ---------------------------------------------------------------- emlékezet, döntésnapló
    m = re.match(r"^\s*(?:jegyezd meg|ird fel|tartsd szamon|ne felejtsd el)\s+rolam\s*[:,]?\s*(.+)$", f, re.S) or \
        re.match(r"^\s*rolam\s*:\s*(.+)$", f, re.S)
    if m:
        return Route("intent", "memory.remember", {"text": text[m.start(1):].strip()}, 1, 0.9)
    m = re.match(r"^\s*" + AGENT_RE + r"\s*,?\s*(?:jegyezd meg|tartsd szamon|ne felejtsd el)\s*[:,]?\s*(.+)$", f, re.S)
    if m:
        return Route("intent", "memory.remember", {"agent": m.group(1), "text": text[m.start(2):].strip()}, 1, 0.9)
    m = re.match(r"^\s*(?:dontes|rogzitsd dontes(?:kent|nek)|dontottem)\s*:\s*(.+)$", f, re.S)
    if m:
        a = {"text": text[m.start(1):].strip()}
        am = re.search(r"\b" + AGENT_RE + r"\b", f[:m.start(1)])
        if am:
            a["agent"] = am.group(1)
        return Route("intent", "decision.add", a, 1, 0.9)
    if re.fullmatch(r"\s*(dontesnaplo|dontesek|milyen donteseim vannak)\s*[?.!]*\s*", f):
        return Route("intent", "decision.list", {}, 1, 0.9)
    if re.search(r"\bmit tudsz rolam\b|\bmit jegyeztel meg\b|\bemlekeim\b|\bmutasd az emlekeket\b", f):
        am = re.search(r"\b" + AGENT_RE + r"\b", f)
        return Route("intent", "memory.review", {"agent": am.group(1)} if am else {}, 1, 0.9)
    if re.search(r"\b(exportald|mentsd ki|exportalas)\b.*\bemlek\w*", f):
        return Route("intent", "memory.export", {}, 1, 0.9)
    # ---------------------------------------------------------------- forrásfüzet
    m = re.search(r"\b(?:tedd|add hozza|rakd)\s+(?:a|az|a\(z\))?\s*[„\"]?(.+?)[”\"]?\s+fuzet(?:be|hez)\s*:?\s*", f)
    if m and paths:
        return Route("intent", "nb.add", {"name": T(m, 1), "path": paths[0]}, 1, 0.9)
    m = re.match(r"^\s*(?:foglald ossze|osszefoglalo)\s+(?:a|az)?\s*[„\"]?(.+?)[”\"]?\s+fuzet\w*\s*[.!?]*$", f)
    if m:
        return Route("intent", "nb.summary", {"name": T(m, 1)}, 1, 0.9)
    m = re.match(r"^\s*(?:kerdezd (?:meg )?(?:a|az)\s+)?[„\"]?(.+?)[”\"]?\s+fuzet(?:et|bol|ben)?\s*:\s*(.+)$", f, re.S)
    if m:
        return Route("intent", "nb.ask", {"name": T(m, 1), "question": text[m.start(2):].strip()}, 1, 0.9)
    if re.fullmatch(r"\s*(forrasfuzetek|fuzetek|fuzeteim)\s*[?.!]*\s*", f):
        return Route("intent", "nb.list", {}, 1, 0.9)
    # ---------------------------------------------------------------- beszámoló, ki mit csinált, levéltémák, láncjavaslat
    if re.search(r"\b(napi beszamolo\w*|esti beszamolo\w*|beszamolo\w* (?:most|kerem)|mi tortent ma)\b", f) or re.fullmatch(r"\s*beszamolo\s*[!?.]*\s*", f):
        return Route("intent", "report.daily", {}, 1, 0.9)
    if re.search(r"\bki mit csinalt\b|\bmit csinaltak az ugynokok\b", f):
        return Route("intent", "activity.today", {}, 1, 0.9)
    if re.search(r"\b(levelt[eé]m\w*|visszatero tem\w*.*level\w*|milyen temak\w*.*level\w*)", f):
        return Route("intent", "mail.themes", {}, 1, 0.9)
    if re.search(r"\blancjavaslat\w*|\bjavasolj lanc\w*", f):
        return Route("intent", "flow.suggest", {}, 1, 0.9)

    # ---------------------------------------------------------------- Rocket: elemzések
    if re.search(r"\b(mennyit koltottunk|koltesek? (?:beszallitonkent|kategoriankent|elemzes\w*)|koltseg\w* (?:elemzes|kimutatas)|beszerzesi koltes\w*)\b", f) and \
            not re.search(r"\b(kiadas|koltottem \d|fizettem)\b", f[:20]) and not re.search(r"\d+\s*(ft|forint)", f):
        by = "beszállító" if re.search(r"beszallitonkent", f) and not re.search(r"kategoriankent", f) else (
            "kategória" if re.search(r"kategoriankent", f) and not re.search(r"beszallitonkent", f) else "")
        per = re.sub(r"(?i)\b(mennyit|költöttünk|költöttem|költés\w*|beszállítónként|kategóriánként|és|\?)", " ", text)
        a = {"period": " ".join(per.split())[:60]} if " ".join(per.split()) else {}
        if by:
            a["by"] = by
        return Route("intent", "spend.by", a, 1, 0.9)
    if re.search(r"\barelozmeny", f):
        item = ""
        mm = re.search(r"(?:mutasd\s+)?(?:az|a\(z\)|a)?\s*(.+?)\s+arelozmeny", f)
        if mm and not re.fullmatch(r"\s*(mutasd|mi|mi az|kerem)\s*", f[mm.start(1):mm.end(1)]):
            item = T(mm, 1)
        if not item:
            ma = re.search(r"\barelozmeny\w*\s*:?\s*(.*)$", f)
            item = T(ma, 1) if ma else ""
        item = re.sub(r"(?i)^\s*(mutasd|az|a)\s+", "", item).strip(" .")
        if item:
            return Route("intent", "price.history", {"item": item}, 1, 0.9)
    m = re.search(r"\babc[- ]?elemzes\w*\s*(.*)$", f)
    if m:
        return Route("intent", "abc.analysis", {"period": T(m, 1)} if T(m, 1) else {}, 1, 0.9)
    m = re.search(r"\b(megtakaritas\w*(?:-kimutatas)?|mennyit sporoltunk|sporolas\w*)\s*(.*)$", f)
    if m and not re.search(r"\b(ment(es|sd)|fajl)\b", f):
        return Route("intent", "savings.report", {"period": T(m, 2)} if T(m, 2) else {}, 1, 0.9)

    # ---------------------------------------------------------------- Shuri: angol
    m = re.match(r"^\s*(?:fordits(?:d)? (?:le )?angolra|forditsd angolra|angolra|angolul)\s*[^:]*:\s*(.+)$", f)
    if m and len(T(m, 1)) > 2:
        return Route("intent", "english.translate", {"text": text[m.start(1):].strip()}, 1, 0.9)
    m = re.match(r"^\s*(?:ellenorizd (?:az )?angolsag\w*|angol (?:ellenorzes|helyesiras)|javitsd ki az angol\w*|nezd at az angol\w*)[^:]*:\s*(.+)$", f)
    if m:
        return Route("intent", "english.check", {"text": text[m.start(1):].strip()}, 1, 0.9)
    if re.search(r"\b(hogyan|hogy)\s+(kerjek|mondjam|irjam|kerhetek|jelezzem|kerjem)\b.*\bangolul\b|\bangolul\b.*\b(hogyan|hogy)\s+(kerjek|mondjam|irjam)\b", f):
        return Route("intent", "phrase.suggest", {"what": text.strip()}, 1, 0.9)
    m = re.match(r"^\s*szokartya\s*:\s*(.+?)\s*(?:=|-|–)\s*(.+)$", f)
    if m:
        return Route("intent", "vocab.add", {"term": T(m, 1), "meaning": T(m, 2)}, 1, 0.9)
    if re.search(r"\b(keszits|csinalj)\s+szokartya\w*", f):
        a = {}
        tm = re.search(r":\s*(.+)$", text)
        if tm and len(tm.group(1)) > 20:
            a["text"] = tm.group(1)
        return Route("intent", "vocab.card", a, 1, 0.9)
    if re.fullmatch(r"\s*(angol kviz|kviz|kerdezz ki(?: angolbol)?|szokartya kviz|gyakoroljunk(?: angolt)?)\s*[!.?]*\s*", f):
        return Route("intent", "vocab.quiz", {}, 1, 0.9)

    # ---------------------------------------------------------------- Veronica: csiszoló
    m = re.match(r"^\s*(?:csiszold|polirozd|fesuld at|tedd udvariassa|ird at udvarias\w*)\b[^:]*:\s*(.+)$", f, re.S) or \
        re.match(r"^\s*(?:udvarias (?:magyar )?uzleti hang\w*)[^:]*:\s*(.+)$", f, re.S)
    if m:
        a = {"text": text[m.start(1):].strip()}
        if re.search(r"\b(barati|tegez\w*|lazab\w*)\b", f[:m.start(1)]):
            a["tone"] = "baráti"
        return Route("intent", "text.polish", a, 1, 0.9)
    if re.fullmatch(r"\s*(magyar szovegmeres|szovegmeres|merd meg a magyar szoveget|polish meres)\s*[.!?]*\s*", f):
        return Route("intent", "polish.measure", {}, 1, 0.9)

    # ---------------------------------------------------------------- Steve: kódolás
    m = re.match(r"^\s*(?:steve,?\s*)?(?:irj|keszits|csinalj)\s+(?:egy\s+)?(?:python[- ]?)?(?:szkriptet|scriptet|programot|kodot)\s*[,:]?\s*(.+)$", f)
    if m and re.search(r"\b(python|szkript|script)\b", f):
        return Route("intent", "code.write", {"task": text[m.start(1):].strip() or text}, 1, 0.9)
    m = re.match(r"^\s*(?:magyarazd el|mit jelent|mi ez a)\s+(?:ezt\s+)?(?:a\s+)?(?:hibauzenet\w*|hibat|kodot|python hiba\w*)[^:]*:\s*(.+)$", f, re.S)
    if m:
        return Route("intent", "code.explain", {"text": text[m.start(1):].strip()}, 1, 0.9)
    m = re.match(r"^\s*futtasd\s+(?:le\s+)?(?:a|az)?\s*(?:szkriptet|scriptet|legutobbi szkriptet)\s*:?\s*(\S+\.py)?\s*[.!]*$", f) or \
        re.match(r"^\s*futtasd\s+(?:a|az)\s+([a-z0-9-]+)\s+eszkozt\s*[.!]*$", f)
    if m:
        return Route("intent", "code.run", {"name": T(m, 1)} if m.group(1) else {}, 1, 0.9)
    if re.fullmatch(r"\s*(steve\s+)?(szkriptek|szkriptjeim|sajat eszkozok)\s*[?.!]*\s*", f):
        return Route("intent", "code.list", {}, 1, 0.9)
    m = re.match(r"^\s*kosd be (?:a|az)?\s*(\S+?\.py|legutobbi szkriptet)\s+(?:sajat\s+)?eszkozkent\s*:?\s*([a-z0-9-]+)\s*$", f)
    if m:
        return Route("intent", "code.tool_add", {"script": "" if m.group(1).startswith("legutobbi") else T(m, 1), "name": T(m, 2)}, 1, 0.9)

    # ---------------------------------------------------------------- Atlas: trendek
    m = re.search(r"\btrend[- ]?osszefoglalo\w*\b(?:[^:]*:\s*(.+))?", f)
    if m:
        return Route("intent", "trend.digest", {"topics": T(m, 1)} if m.group(1) else {}, 1, 0.9)
    m = re.match(r"^\s*kovesd (?:a )?(?:temat|temakat|trendet)\s*:?\s*(.+)$", f)
    if m:
        return Route("intent", "trend.topics", {"action": "add", "topic": T(m, 1)}, 1, 0.9)
    m = re.match(r"^\s*ne kovesd (?:tovabb )?(?:a )?(?:trend-?)?temat\s*:?\s*(.+)$", f)
    if m:
        return Route("intent", "trend.topics", {"action": "remove", "topic": T(m, 1)}, 1, 0.9)
    if re.fullmatch(r"\s*(kovetett temak|milyen temakat kovetsz|trendek)\s*[?.!]*\s*", f):
        return Route("intent", "trend.topics", {"action": "list"}, 1, 0.9)

    # ---------------------------------------------------------------- Spectre: ÁSZF
    if re.search(r"\b(aszf|altalanos szerzodesi feltetel\w*|szallitasi feltetel\w* (?:dokumentum|fajl))", f) and \
            re.search(r"\b(nezd at|ellenoriz\w*|vizsgald|mire figyeljek|ellenorzolist\w*)\b", f):
        a = {"path": paths[0]} if paths else {}
        if not paths:
            tm = re.search(r":\s*(.{200,})$", text, re.S)
            if tm:
                a["text"] = tm.group(1)
        return Route("intent", "asf.check", a, 1, 0.9)

    # ---------------------------------------------------------------- Jarvis: gép
    m = re.search(r"\bkeresd meg (?:a gepen |a szamitogepen )?(?:az|a\(z\)|a)?\s*(.+?)\s*(?:nevu\s*)?(?:fajlt|fajl|dokumentumot)\b(.*)$", f) or \
        re.search(r"\b(?:hol van|keresd meg a gepen)\s+(?:az|a)?\s*(.+?)\s*(?:fajl\w*)\s*\??(.*)$", f)
    if m and not paths:
        a = {"name": T(m, 1)}
        if re.search(r"\bmappaj\w*|\bnyisd meg\b", f[m.start(2):] if m.lastindex and m.lastindex >= 2 else ""):
            a["open_folder"] = 1
        return Route("intent", "file.find", a, 1, 0.9)
    m = re.match(r"^\s*(?:nyisd meg|inditsd el|nyisd ki|inditsd|futtasd)\s+(?:az|a\(z\)|a)?\s*(.+?)\s*(?:programot|alkalmazast|appot|progit)?\s*[.!]*\s*$", f)
    if m and (re.fullmatch(APP_WORDS, f[m.start(1):m.end(1)].strip()) or re.search(r"(programot|alkalmazast|appot)\s*[.!]*\s*$", f)) \
            and not re.search(r"https?://|\b\d+\.?\s*(level|dokumentum)", f):
        return Route("intent", "app.open", {"what": T(m, 1)}, 1, 0.9)
    if paths and re.match(r"^\s*nyisd meg\b", f) and re.search(r"\.(pdf|docx?|xlsx?|csv|pptx?|txt|png|jpe?g)\b", f):
        return Route("intent", "app.open", {"what": paths[0]}, 1, 0.9)
    m = re.search(r"\bhangero\w*\s*(?:legyen\s*)?(\d{1,3})\s*%?", f)
    if m:
        return Route("intent", "sys.volume", {"level": int(m.group(1))}, 1, 0.9)
    if re.search(r"\b(halkits\w*|halkabban|hangero\w* le|vedd lejjebb a hang\w*)\b", f):
        return Route("intent", "sys.volume", {"action": "le"}, 1, 0.9)
    if re.search(r"\b(hangosits\w*|hangosabban|hangero\w* fel|vedd feljebb a hang\w*)\b", f):
        return Route("intent", "sys.volume", {"action": "fel"}, 1, 0.9)
    if re.search(r"\b(nemitsd|nemits|lenemit\w*)\b(?! .*(ertesites|level))", f):
        return Route("intent", "sys.volume", {"action": "némít"}, 1, 0.9)
    m = re.search(r"\bfenyero\w*\s*(?:legyen\s*)?(\d{1,3})\s*%?", f)
    if m:
        return Route("intent", "sys.brightness", {"level": int(m.group(1))}, 1, 0.9)
    if re.search(r"\b(keszits |csinalj )?kepernyokep\w*\b|\bscreenshot\b", f):
        return Route("intent", "screen.shot", {}, 1, 0.9)
    return None
