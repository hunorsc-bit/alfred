"""6.0 – parafrázis-átírás az útválasztó elé (G1 mérleg alapján).

A mérleg (eval60 / golden60) kimutatta, mely gyakori megfogalmazások mennek rossz helyre vagy a csevegőbe.
Ezek nem új szándékok: minden szabály a parancskatalógus egy már működő mintamondatára írja át a kérést,
amit aztán a meglévő szabálylánc irányít. Így nem keletkezik második útvonal ugyanarra a szándékra.

`f` a hajtogatott (ékezet nélküli, kisbetűs) szöveg; a `fold` hosszőrző, ezért a csoportok helye
megegyezik az eredeti szövegben (a kiírt értéket az eredetiből vesszük, ékezettel).
"""
from __future__ import annotations

import re

CUR = {"euro": "EUR", "eur": "EUR", "dollar": "USD", "usd": "USD", "frank": "CHF", "chf": "CHF",
       "font": "GBP", "gbp": "GBP", "forint": "HUF", "ft": "HUF", "huf": "HUF", "zloty": "PLN", "korona": "CZK"}
NUM = r"(\d[\d .]*(?:,\d+)?)"


def _o(text: str, m, g: int) -> str:
    return text[m.start(g):m.end(g)].strip(" .!?:")


def _cur(word: str) -> str:
    for k, v in CUR.items():
        if word.startswith(k):
            return v
    return ""


def rewrite(text: str, f: str, now=None):
    """A kanonikus mondat (vagy ritkán kész Route), ha a kérés ismert parafrázis; különben None."""
    s = f.strip()
    from .router_w70 import fury_rules, fx_rules, idea_rules, lifestyle_rules, watch_rules, weather_rules
    from .router_e4 import e4_rules
    r = e4_rules(text, s) or watch_rules(text, s) or idea_rules(text, s) or lifestyle_rules(text, s) or weather_rules(text, s) or fury_rules(text, s) or fx_rules(text, s) or merleg_rules(text, s) or invoice_rules(text, s) or research_rules(text, s) or calendar_rules(text, s, now)
    if r:
        return r

    # ---- veszélyes félreirányítások javítása (6.0): ezek NEM törlés / NEM hírek
    m = re.match(r"^(?:vedd|szedd|hozd) ki (?:a |az )?(?:tablazat\w*|tabla\w*)(?: (?:ebbol|innen|ebben|belole))?\s*:?\s*(.+)$", s)
    if m:
        return "mutasd a táblázatokat: " + _o(text, m, 1)
    m = re.match(r"^(?:olvasd el|olvasd be|nezd meg|foglald ossze)\s+(?:ezt az? |az? )?(?:oldalt|weboldalt|cikket|linket|lapot)\s*:?\s*(https://\S+)\s*$", s)
    if m:
        return "olvasd el ezt: " + _o(text, m, 1)

    # ---- jegyzetek, tudástár, levelek
    m = re.match(r"^keresd? (?:meg )?a jegyzeteim (?:kozott|kozt|ban)\s*:?\s*(.+)$", s)
    if m:
        return "keress a jegyzeteimben: " + re.sub(r"^(a|az)\s+", "", _o(text, m, 1))
    m = re.match(r"^keresd? (?:meg )?a tudastar(?:ban|bol)\s*:?\s*(.+)$", s)
    if m:
        return "keress a tudástárban: " + re.sub(r"^(a|az)\s+", "", _o(text, m, 1))
    if re.match(r"^(?:olvasd fel|mutasd|sorold fel|nezd meg) (?:a )?(?:legujabb|uj|friss|utolso)\w* leveleim\w*\s*[.!?]?$", s):
        return "mutasd a leveleimet"

    # ---- számolók
    m = re.match(r"^(?:valtsd at|szamold at|atvaltva|mennyi)\s+" + NUM + r"\s*([a-z]+?)(?:t|at|ot|et)?\s+(?:forintra|forintban|ft-ra|huf-ra)\s*[?.!]?$", s)
    if m and _cur(m.group(2)) and _cur(m.group(2)) != "HUF":
        return f"mennyi ma {_o(text, m, 1)} {_cur(m.group(2))} forintban?"
    m = re.match(r"^mennyi\s+" + NUM + r"\s*(?:ft|forint|huf)\s+(?:afa-?val|afaval|afa-?val egyutt|afaval egyutt|brutto\w*)(?:\s+egyutt)?\s*\??$", s)
    if m:
        return f"mennyi {_o(text, m, 1)} Ft bruttóban?"
    m = re.search(r"\bhany munkanap (?:van |lesz )?(.+?)\s+(?:es|-)\s+(.+?)\s+(?:kozott|kozt)\b", s)
    if m:                                                       # nincs rá katalógusmondat: közvetlen útvonal
        from .router import Route
        return Route("intent", "workday.calc", {"start": _o(text, m, 1), "end": _o(text, m, 2)}, 1, 0.9)
    m = re.match(r"^(?:jo|helyes|ervenyes|stimmel)\w* (?:ez )?(?:az )?iban\s*\??\s*:?\s*([a-z]{2}\d{2}[\d a-z]{10,})$", s)
    if m:
        return "ellenőrizd az IBAN-t: " + _o(text, m, 1)

    # ---- beszerzés (Hawkeye)
    m = re.match(r"^(?:vegyel|vedd|vigyel) fel (?:egy )?uj beszallitot\s*:?\s*(.+)$", s)
    if m:
        return "új beszállító: " + _o(text, m, 1)
    if re.match(r"^(?:mutasd|listazd|sorold fel) (?:a |az )?(?:beszallitoim\w*|beszallitokat|szallitoim\w*)\s*[.!?]?$", s):
        return "beszállítók"
    if re.match(r"^(?:melyik|mely|milyen) rendelese?k? (?:kes(?:nek|ik|ett)|csusz\w*)\s*\??$", s) or \
            re.match(r"^(?:mi|melyik) kesik\s*\??$", s):
        return "késő rendelések"
    m = re.match(r"^kerj (?:ar)?ajanlatot\s+(.+?)(?:-?(?:ra|re))?\s+(?:a|az)\s+(.+?)\s*-?(?:tol|tol)\s+es\s+(?:a|az)\s+(.+?)\s*-?tol\s*\.?$", s)
    if m:
        a, b = _o(text, m, 2).rstrip("-"), _o(text, m, 3).rstrip("-")
        item = re.sub(r"-?(ra|re)$", "", _o(text, m, 1))
        return f"kérj ajánlatot {item} a {a}, {b} cégektől"
    if re.match(r"^(?:vesd|hasonlitsd|vetsd) ossze a (?:beerkezett |beerkezo |kapott )?(?:ar)?ajanlatokat\s*[.!?]?$", s):
        return "hasonlítsd össze a beérkezett ajánlatokat"
    if re.match(r"^(?:milyen|mi) a (?:heti )?(?:beszerzesi|rendelesi) (?:helyzet|allapot|statusz)\w*\s*\??$", s):
        return "heti státusz a nyitott rendelésekről"
    m = re.match(r"^mutasd (?:meg )?(?:a |az )?(.+?) aranak (?:alakulasat|valtozasat|tortenetet)\s*[.!?]?$", s)
    if m:
        return f"mutasd a {_o(text, m, 1)} árelőzményét"

    # ---- számlák
    if re.match(r"^(?:melyik|mely|milyen) szamlak? (?:jar(?:nak)? le|esedekes\w*|kell fizetni)\b", s):
        return "esedékes számlák"
    m = re.match(r"^(?:vedd|vegyed) nyilvantartasba (?:a |az )?(.+?)\s+szamlat\s*\.?$", s)
    if m:
        return "vedd fel a számlát: " + _o(text, m, 1)

    # ---- napló, állapot, ütemezés
    if re.match(r"^mit (?:csinaltam|vegeztem|intaztem) ma\s*\??$", s):
        return "ki mit csinált?"
    if re.match(r"^ultron\s*,?\s*(?:mi a helyzet|hogy allsz|minden rendben|allapot\w*)\s*\??$", s):
        return "ultron állapot"
    if re.match(r"^(?:milyen|mik a|mutasd az?) utemezett feladat\w*(?: vannak)?\s*\??$", s):
        return "ütemezett feladatok"
    return None


def merleg_rules(text: str, s: str):
    """G1: Alfréd-mérleg parancsai (közvetlen útvonal)."""
    from .router import Route
    s = s.strip(" .!?")
    if re.match(r"^(?:futtasd|inditsd|csinald meg|futtass)(?: le)? (?:a |egy )?(?:teljes |modelles )?merleg\w*(?: modellel(?: is)?| biroval)?$", s) \
            or re.match(r"^(?:teljes |modelles )?merleg(?: futtatasa| inditasa| modellel(?: is)?)$", s) or s == "teljes merleg":
        full = bool(re.search(r"\b(teljes|modell\w*|biro\w*)\b", s))
        return Route("intent", "eval.run", {"full": "1" if full else "0"}, 1, 0.95)
    if re.match(r"^(?:mutasd (?:a )?|mi (?:a|lett a) )?(?:merleg\w*)(?: eredmeny\w*| allas\w*| jelentes\w*)?$", s) or \
            re.match(r"^(?:mutasd|mi) a merleg (?:eredmenye|allasa)\w*$", s):
        return Route("intent", "eval.report", {}, 1, 0.9)
    m = re.match(r"^(?:merd|hasonlitsd) ossze a (?:ket )?modell\w*\s*:?\s*(\S+)\s+(?:es|vs\.?|meg)\s+(\S+)$", s)
    if m:
        return Route("intent", "eval.compare", {"a": text.strip()[m.start(1):m.end(1)], "b": text.strip()[m.start(2):m.end(2)]}, 1, 0.9)
    m = re.match(r"^(?:merd|hasonlitsd) ossze (?:a )?(?:rendszer)?promptot\s*:\s*(.+)$", s)
    if m:
        return Route("intent", "eval.prompt_ab", {"prompt": text.strip()[m.start(1):m.end(1)]}, 1, 0.9)
    m = re.match(r"^(?:napi|heti) mukodes\w*(?: (\d+) nap\w*)?$", s) or re.match(r"^hogy mukodott (?:alfred )?(?:az elmult|a mult) (\d+)? ?nap\w*$", s)
    if m:
        a = {"days": int(m.group(1))} if m.group(1) else ({"days": 7} if s.startswith("heti") else {"days": 1})
        return Route("intent", "eval.observe", a, 1, 0.9)
    return None


def invoice_rules(text: str, s: str):
    """G2: számlasor (Gecko) – ellenőrzésre vár / jóváhagyás / elutasítás / háromutas egyeztetés."""
    from .router import Route
    s = s.strip(" .!?")
    if re.match(r"^(?:mutasd (?:a )?)?(?:szamlasor\w*|ellenorzesre varo szamla\w*|(?:mely|milyen) szamlak? var\w* (?:ellenorzesre|jovahagyasra))$", s):
        return Route("intent", "invoice.queue", {"status": "vár"}, 1, 0.9)
    if re.match(r"^(?:mutasd (?:a )?)?jovahagyott szamla\w*$", s):
        return Route("intent", "invoice.queue", {"status": "jóváhagyva"}, 1, 0.9)
    if re.match(r"^(?:mutasd (?:a )?)?elutasitott szamla\w*$", s):
        return Route("intent", "invoice.queue", {"status": "elutasítva"}, 1, 0.9)
    if re.match(r"^(?:nezd at|nezd meg|olvasd be|ellenorizd) (?:a )?(?:szamlamappa\w*|szamla-?mappa\w*|beerkezett szamlakat|uj szamlakat)$", s) \
            or s in ("van uj szamla", "jott uj szamla"):
        return Route("intent", "invoice.scan", {}, 1, 0.9)
    m = re.match(r"^(?:tedd|rakd) (?:a )?(?:szamlasorba|sorba) (?:a |ezt a )?(?:szamlat)?\s*:?\s*(.+)$", s)
    if m:
        return Route("intent", "invoice.enqueue", {"path": text.strip().strip(" .!?")[m.start(1):m.end(1)]}, 1, 0.9)
    m = re.match(r"^(hagyd jova|utasitsd el|egyeztesd|vesd ossze) (?:a )?#?(\d+)\.?(?:-e?s)? ?(?:szamla\w*)?$", s)
    if m:
        name = {"hagyd jova": "invoice.approve", "utasitsd el": "invoice.reject"}.get(m.group(1), "invoice.match")
        return Route("intent", name, {"id": int(m.group(2))}, 1, 0.9)
    return None


def research_rules(text: str, s: str):
    """G4: kutatás forrásokkal (Brave + külső AI lépésenkénti jóváhagyással)."""
    from .router import Route
    s = s.strip(" .!?")
    m = re.match(r"^(?:kutass|kutatas|nezz utana)\s+(?:forrasokkal|a weben|weben|a neten|neten|az interneten|interneten)"
                 r"((?:\s+(?:es|is))?\s+(?:kulso ai-?(?:val|jal)?|oracle-?(?:lel)?)(?:\s+is)?)?\s*:?\s*(.+)$", s)
    if m:
        t = text.strip().strip(" .!?")
        q = t[m.start(2):m.end(2)].strip(" .!?:")
        urls = " ".join(u for u in re.findall(r"https://\S+", q))
        q = re.sub(r"\s*https://\S+", "", q).strip(" ,;:")
        a = {"query": q, "web": 1, "oracle": 1 if m.group(1) else 0}
        if urls:
            a["urls"] = urls
        return Route("intent", "research.start", a, 1, 0.9)
    m = re.match(r"^kutatas #?(\d+)\.?\s+(?:lepes|lepest)\s+#?(\d+)$", s) or \
        re.match(r"^(?:futtasd|hagyd jova|mehet) (?:a )?#?(\d+)\.? kutatas \w* ?#?(\d+)\.? lepes\w*$", s)
    if m:
        return Route("intent", "research.step", {"job": int(m.group(1)), "step": int(m.group(2))}, 1, 0.9)
    m = re.match(r"^kutatas(?:i)? #?(\d+)\.?\s+(?:meg egy kor|uj kor|kovetkezo kor|folytasd)$", s)
    if m:
        return Route("intent", "research.more", {"job": int(m.group(1))}, 1, 0.9)
    m = re.match(r"^(?:kesztsd el |keszitsd el |ird meg )?(?:a )?kutatasi jelentes\w* #?(\d+)$", s) or \
        re.match(r"^(?:keszitsd el|ird meg) (?:a )?#?(\d+)\.? kutatas jelentes\w*$", s)
    if m:
        return Route("intent", "research.report", {"job": int(m.group(1))}, 1, 0.9)
    m = re.match(r"^(?:mutasd (?:a )?)?kutatas #?(\d+)$", s)
    if m:
        return Route("intent", "research.list", {"job": int(m.group(1))}, 1, 0.9)
    if re.match(r"^(?:mutasd (?:a )?)?(?:kutatasok|kutatasaim|futo kutatasok)$", s):
        return Route("intent", "research.list", {}, 1, 0.9)
    return None


def calendar_rules(text: str, s: str, now=None):
    """G5: szabad időpont (olvas) és foglalás (mindig jóváhagyással, hangból csak koppintással)."""
    from .router import Route
    from .voice60 import parse_minutes, DAYPART
    from .dateparse import parse
    s = s.strip(" .!?")
    free = re.search(r"\bszabad (?:idopont|helyem|helyed|savom|sav|oram|orat|perc|napom|delelott|delutan|vagyok|leszek)\w*|"
                     r"\bvan (?:meg )?(?:egy |ket |fel )?(?:szabad|ures) \w+|\bmikor (?:vagyok|leszek|erek ra) (?:szabad|raer)\w*|"
                     r"\braerek\b|\bmikor erek ra\b|\bures (?:idopont|sav|ora)\w*", s)
    if free and not re.search(r"szabadits|memoria|vram|szabadsag", s):
        a = {}
        p = parse(text, now)
        if p.found:
            a["day"] = p.when.date().isoformat()
        mins = parse_minutes(s)
        if mins:
            a["minutes"] = mins
        for k in DAYPART:
            if re.search(r"\b" + k, s):
                a["part"] = k
                break
        return Route("intent", "calendar.free", a, 1, 0.9)
    m = re.match(r"^(?:foglald le|foglalj(?: le)?|foglalnal|foglaljunk(?: le)?|foglalj nekem)\b\s*(.*)$", s)
    if m and not re.search(r"fokusz", s):                  # a fókuszidő a fókuszőré (W11)
        t = text.strip().strip(" .!?")
        rest_o = t[m.start(1):m.end(1)]
        f = s[m.start(1):m.end(1)]
        a = {}
        rng = re.search(r"\b(\d{1,2})(?:[:.](\d{2}))?\s*(?:-|–|tol)\s*(\d{1,2})(?:[:.](\d{2}))?(?:-?ig)?\b(?:\s*kozott)?", f)
        if rng:
            a["end"] = f"{int(rng.group(3)):02d}:{int(rng.group(4) or 0):02d}"
            f = f[:rng.start()] + f"{rng.group(1)}:{rng.group(2) or '00'}-kor" + f[rng.end():]
            rest_o = rest_o[:rng.start()] + " " + rest_o[rng.end():]
        p = parse(f, now)
        if not (p.found and p.has_time):
            return None                                     # idő nélkül a régi útvonal kérdez vissza
        a["day"] = p.when.date().isoformat()
        a["start"] = p.when.strftime("%H:%M")
        mins = parse_minutes(f)
        if mins and "end" not in a:
            a["minutes"] = mins
        # cím: a dátum/idő és a töltelékszavak nélkül, az eredeti írásmóddal
        pr = parse(rest_o, now)
        title = pr.rest if pr.found else rest_o
        title = re.sub(r"(?i)\b(?:egy|egyet|időpontot|idopontot|helyet|nekem|a naptárba|a naptarba|be|órára|orara|percre|"
                       r"\d+\s*(?:órás|oras|perces))\b", " ", title)
        title = re.sub(r"(?i)\b(?:fél|fel|másfél|masfel|\d+)\s*$", " ", title)
        title = " ".join(title.replace(":", " ").split()).strip(" ,;-–")
        if title:
            a["title"] = title[0].upper() + title[1:]
        return Route("intent", "calendar.book", a, 1, 0.9)
    return None
