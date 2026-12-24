"""Spectre – Beszállítói ÁSZF ellenőrzőlista (W11). NEM jogi tanács: kiemel, idéz, kérdést javasol.

- Bemenet: PDF/Word/szöveg a dokumentum-átalakítón át → IDEGEN TARTALOM (a modell nem kap eszközt; itt modell sincs).
- 12 pont magyar és angol kulcsszavakkal: megtalálta-e, mit ír (idézet), és mi a figyelmeztető jel (pl. egyoldalú
  módosítás, felelősség teljes kizárása, rövid reklamációs határidő, idegen joghatóság).
"""
import re

CHECKS = [  # (azonosító, cím, keresőkifejezések, figyelmeztető minták, javasolt kérdés)
    ("fizetes", "Fizetési feltétel", r"fizet\w*|payment|esedékes\w*|due date|net \d+", r"előre\w* fizet|előleg|prepayment|advance payment|késedelmi kamat\w*",
     "Hány napos a fizetési határidő, és mekkora a késedelmi kamat?"),
    ("szallitas", "Szállítás és határidő", r"szállít\w*|delivery|teljesítés\w*|lead time", r"tájékoztató jellegű|nem kötelez\w*|not binding|approximate|estimated",
     "A szállítási határidő kötelező érvényű-e, és mi történik késésnél?"),
    ("kockazat", "Kárveszély átszállása / Incoterms", r"kárveszély|kockázat\w* átszáll|risk (?:of loss )?pass|incoterms|exw|fca|dap|ddp|fob|cif", r"\bexw\b|ex works|telephely\w*én",
     "Mikor száll át a kárveszély, ki biztosítja a szállítmányt?"),
    ("arvaltozas", "Árváltoztatás", r"ár\w* (?:változ|módosít|emel)|price (?:change|adjust|increase)|árfolyam\w*", r"egyoldalú\w*|bármikor|at any time|without notice|előzetes értesítés nélkül",
     "Emelhet-e árat a visszaigazolt rendelésen, és milyen értesítéssel?"),
    ("modositas", "Az ÁSZF módosítása", r"módosít\w*|amend\w*|change these terms", r"egyoldalú\w*|bármikor|at any time|sole discretion|saját belátás",
     "Módosíthatja-e egyoldalúan a feltételeket?"),
    ("felelosseg", "Felelősségkorlátozás", r"felelősség\w*|liabilit\w*|kártérítés\w*|damages", r"kizár\w*|nem felel|in no event|shall not be liable|excludes? all|következményi|consequential",
     "Mekkora a felelősség felső határa, kizárja-e a következményi károkat?"),
    ("garancia", "Garancia / szavatosság", r"garanci\w*|jótáll\w*|szavatoss\w*|warrant\w*", r"\b(?:30|14|8) nap|\b1 hónap|no warranty|as is|kizárt",
     "Mennyi a jótállás/szavatosság, mi számít hibának?"),
    ("reklamacio", "Reklamáció határideje", r"reklamáci\w*|kifogás\w*|minőségi kifogás|complain\w*|notify .{0,20}defect|claims?", r"\b(?:24|48) ór\w*|\b(?:1|2|3|5) (?:nap|munkanap|days?)",
     "Mennyi idő van a hiba bejelentésére átvétel után?"),
    ("kotber", "Kötbér / kártérítés késésnél", r"kötbér\w*|penalt\w*|liquidated damages", r"nem fizet|excluded|kizár",
     "Van-e késedelmi kötbér a szállító oldalán?"),
    ("visma", "Vis maior", r"vis maior|force majeure|elháríthatatlan", r"járvány|pandemic|beszállító\w* késés|supplier delay|strike|sztrájk",
     "Mi számít vis maiornak – a saját beszállítói késése is?"),
    ("tulajdon", "Tulajdonjog-fenntartás", r"tulajdonjog\w* fenntart|retention of title|title (?:shall )?remain", r"",
     "Meddig marad az áru a szállító tulajdonában?"),
    ("jog", "Irányadó jog és joghatóság", r"irányadó jog|joghatóság|bíróság\w*|governing law|jurisdiction|arbitration|választottbíró", r"(?<!magyar )(?:német|osztrák|angol|english|german|austrian|swiss|svájci) (?:jog|law|court)|\bICC\b|london|zürich|wien",
     "Melyik ország joga és bírósága illetékes vita esetén?"),
]


def _sentences(text: str) -> list:
    t = re.sub(r"\s+", " ", text)
    return [s.strip() for s in re.split(r"(?<=[.;!?])\s+(?=[A-ZÁÉÍÓÖŐÚÜŰ0-9(])", t) if len(s.strip()) > 15]


def check(text: str) -> list:
    sents = _sentences(text)
    out = []
    for cid, title, find, warn, ask in CHECKS:
        hits = [s for s in sents if re.search(find, s, re.I)]
        flagged = [s for s in hits if warn and re.search(warn, s, re.I)]
        out.append({"id": cid, "title": title, "found": bool(hits), "quote": (flagged or hits or [""])[0][:300],
                    "flag": bool(flagged), "ask": ask})
    return out


def add_tools(tb):
    from .tools import Tool, ToolError

    def t_check(path="", text=""):
        if path:
            from .docconv import convert, ConvError
            try:
                d = convert(path)
            except ConvError as e:
                raise ToolError(str(e))
            text, name = d["text"], d["name"]
        else:
            name = "beillesztett szöveg"
        if len(str(text or "").strip()) < 200:
            raise ToolError("ehhez a teljes ÁSZF szövege kell (fájl vagy beillesztett szöveg)")
        res = check(text)
        flag = [r for r in res if r["flag"]]
        miss = [r for r in res if not r["found"]]
        out = [f"ÁSZF-ellenőrzőlista – {name} (nem jogi tanács; a szöveg idegen tartalom, csak kiemelés):"]
        if flag:
            out.append("\n⚠ Figyelmet érdemel:")
            out += [f"• {r['title']}: „{r['quote']}”\n  Kérdés a szállítónak: {r['ask']}" for r in flag]
        ok = [r for r in res if r["found"] and not r["flag"]]
        if ok:
            out.append("\n✓ Szerepel: " + ", ".join(r["title"] for r in ok))
        if miss:
            out.append("\n? Nem találtam rá szabályt: " + ", ".join(r["title"] for r in miss) + " – érdemes rákérdezni.")
        return {"text": "\n".join(out)}

    tb.add(Tool("asf.check", "beszállítói ÁSZF átnézése ellenőrzőlistával (path? | text?) – kiemel és kérdést javasol, nem jogi tanács",
                "read", {"path": (str, False), "text": (str, False)}, t_check, untrusted_output=True, sensitive=True))
