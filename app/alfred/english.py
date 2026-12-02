"""Shuri – Angol üzleti nyelv (W11): udvarias kifejezések három hangnemben, levél-angolság ellenőrzése (szabályok +
helyi modell), üzleti fordítás, szókártyák a saját leveleidből, rövid kvíz.

- A kifejezéstár és a „hunglish” hibalista KÓDBAN van (modell nélkül is működik); a helyi modell csak kiegészít.
- A felhasználó saját szövege nem idegen tartalom; a beérkezett levél viszont igen – ezt a Shuri nem olvassa.
"""
import json
import random
import re
from datetime import datetime, timedelta

SCHEMA = """
CREATE TABLE IF NOT EXISTS vocab(
  id INTEGER PRIMARY KEY, term TEXT NOT NULL UNIQUE, meaning TEXT NOT NULL, example TEXT DEFAULT '', source TEXT DEFAULT '',
  box INTEGER NOT NULL DEFAULT 1, due TEXT NOT NULL, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS letters_log(id INTEGER PRIMARY KEY, lang TEXT NOT NULL, subject TEXT DEFAULT '', body TEXT NOT NULL, created TEXT NOT NULL);
"""

PHRASES = {  # helyzet: (kulcsszavak, [(hangnem, mondat)…])
    "hataridomodositas": (("hatarido", "deadline", "csusztat", "halaszt", "modosit"), [
        ("kedves", "Would it be possible to move the delivery date to {x}? We would really appreciate your flexibility."),
        ("semleges", "Could you please confirm whether the delivery date can be changed to {x}?"),
        ("határozott", "We need the delivery date to be changed to {x}. Please confirm by tomorrow at the latest.")]),
    "arajanlat": (("ajanlat", "quote", "quotation", "arajanlat"), [
        ("kedves", "We would be delighted to receive your quotation for {x}."),
        ("semleges", "Please send us your best quotation for {x}, including lead time and payment terms."),
        ("határozott", "Please submit your quotation for {x} by Friday; offers received later cannot be considered.")]),
    "kedvezmeny": (("kedvezmeny", "arcsokkent", "discount", "olcsobb", "jobb ar"), [
        ("kedves", "Given our long-standing cooperation, would you be able to offer a better price for {x}?"),
        ("semleges", "Could you offer a volume discount for {x}?"),
        ("határozott", "Your price for {x} is above the market level. We need a revised offer to continue.")]),
    "keses": (("keses", "kesik", "delay", "late", "surget", "csuszik"), [
        ("kedves", "Could you kindly let us know the current status of {x}? We are keen to receive it as soon as possible."),
        ("semleges", "Our order {x} is overdue. Please confirm the new delivery date."),
        ("határozott", "Order {x} is seriously overdue and is affecting our production. We expect a firm delivery date today.")]),
    "visszaigazolas": (("visszaigazol", "confirm", "megerosit"), [
        ("kedves", "Could you please send us the order confirmation for {x} when you have a moment?"),
        ("semleges", "Please confirm order {x}, including the delivery date."),
        ("határozott", "We have not yet received your confirmation for order {x}. Please send it today.")]),
    "szamla": (("szamla", "fizet", "invoice", "payment"), [
        ("kedves", "Could you please send us the invoice for {x}? Thank you in advance."),
        ("semleges", "Please note that the invoice for {x} must include our order number."),
        ("határozott", "The invoice for {x} is incorrect. Please issue a corrected invoice.")]),
    "minoseg": (("minoseg", "hibas", "panasz", "reklam", "quality", "defect"), [
        ("kedves", "Unfortunately we have found some quality issues with {x}. Could we discuss how to resolve them?"),
        ("semleges", "We found defects in {x}. Please find the details attached and propose a solution."),
        ("határozott", "The goods delivered under {x} do not meet the agreed specification. Please arrange a replacement immediately.")]),
    "koszonet": (("koszon", "thank"), [
        ("kedves", "Many thanks for your quick help with {x} — it is much appreciated."),
        ("semleges", "Thank you for your support regarding {x}."),
        ("határozott", "Thank you for resolving {x} promptly.")]),
}

HUNGLISH = [  # (minta, javaslat, magyarázat)
    (r"\binformations\b", "information", "megszámlálhatatlan: nincs többes száma"),
    (r"\badvices\b", "advice / pieces of advice", "megszámlálhatatlan"),
    (r"\bequipments\b", "equipment", "megszámlálhatatlan"),
    (r"\bfeedbacks\b", "feedback", "megszámlálhatatlan"),
    (r"\bfurnitures\b", "furniture", "megszámlálhatatlan"),
    (r"\bdiscuss about\b", "discuss", "a discuss után nincs elöljárószó"),
    (r"\bexplain me\b", "explain to me", "explain something to someone"),
    (r"\brevert back\b", "reply / get back to us", "a „revert back” helytelen/indiai angol"),
    (r"\bsince (\d+) (days|weeks|months)\b", r"for \1 \2", "időtartamnál „for”"),
    (r"\bon the next week\b", "next week", "a next előtt nincs névelő/elöljárószó"),
    (r"\bwaiting your\b", "waiting for your", "wait for something"),
    (r"\bin attach(ment)?\b", "attached", "„Please find attached …”"),
    (r"\bactual(ly)?\b(?= (price|status|offer|situation|version))", "current", "hamis barát: aktuális = current"),
    (r"\beventually\b", "possibly / if necessary", "hamis barát: esetleg ≠ eventually (= végül)"),
    (r"\bcontrol(l?ed)? the\b", "check the", "hamis barát: ellenőriz = check"),
    (r"\bplease kindly\b", "please / kindly", "kettő együtt felesleges"),
    (r"\bdo the needful\b", "take the necessary steps", "elavult/indiai angol"),
    (r"\bI would like to ask you if\b", "Could you", "tömörebb, természetesebb"),
    (r"\bsorry for the late\b(?! reply| response)", "sorry for the late reply", "hiányzó főnév"),
    (r"\bmake a (decision|order)\b(?!s)", r"make a \1 / place an order", "rendelést „place an order”"),
    (r"\bdelivery deadline\b", "delivery date", "természetesebb"),
]

TERMS = {  # beszerzési szókincs: angol -> magyar
    "lead time": "átfutási / szállítási idő", "purchase order": "megrendelés (PO)", "order confirmation": "rendelés-visszaigazolás",
    "delivery date": "szállítási határidő", "partial shipment": "részszállítás", "backorder": "utólagos szállításra váró tétel",
    "volume discount": "mennyiségi kedvezmény", "tiered pricing": "sávos árazás", "payment terms": "fizetési feltételek",
    "net 30": "30 napos fizetési határidő", "unit price": "egységár", "quotation": "árajánlat", "request for quotation": "ajánlatkérés",
    "lead": "átfutás", "invoice": "számla", "credit note": "jóváíró számla", "packing list": "rakodási lista", "bill of lading": "hajóraklevél",
    "consignment": "küldemény", "carrier": "fuvarozó", "freight": "fuvar(díj)", "customs clearance": "vámkezelés", "minimum order quantity": "minimális rendelési mennyiség",
    "moq": "minimális rendelési mennyiség", "out of stock": "nincs raktáron", "in stock": "raktáron", "expedite": "gyorsít, sürget",
    "firm date": "kötelező érvényű dátum", "price increase": "áremelés", "surcharge": "felár", "validity": "érvényesség",
    "terms and conditions": "általános szerződési feltételek", "penalty": "kötbér", "warranty": "garancia", "defect": "hiba",
    "replacement": "csere(darab)", "specification": "műszaki előírás", "forecast": "előrejelzés", "framework agreement": "keretszerződés",
    "delivery terms": "szállítási feltételek", "kindly": "szíveskedjen (udvarias)", "at your earliest convenience": "amint lehetséges",
    "please find attached": "mellékelten küldjük", "we look forward to": "várjuk", "on behalf of": "nevében",
}


def _fold(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


class EnglishError(Exception):
    pass


class English:
    def __init__(self, store, llm=None, clock=datetime.now):
        self.store, self.llm, self.clock = store, llm, clock
        store.db.executescript(SCHEMA)
        store.db.commit()

    @property
    def db(self):
        return self.store.db

    def phrases(self, what: str) -> dict:
        f = _fold(what)
        best, score = None, 0
        for key, (kws, lines) in PHRASES.items():
            sc = sum(1 for k in kws if k in f)
            if sc > score:
                best, score = key, sc
        obj = re.sub(r"\b(hogyan|kerjek|kerek|angolul|udvariasan|irjam|mondjam|kerni|a|az|egy)\b", " ", what, flags=re.I)
        x = "[…]"
        m = re.search(r"\b(\d{3,}|[A-Z]{1,4}-\d+[\w-]*)\b", what)
        if m:
            x = m.group(1)
        if best is None:
            return {"key": None, "lines": [], "obj": " ".join(obj.split())}
        return {"key": best, "lines": [(t, s.format(x=x)) for t, s in PHRASES[best][1]]}

    def check(self, text: str) -> list:
        out = []
        for pat, sug, why in HUNGLISH:
            for m in re.finditer(pat, text, re.I):
                rep = m.expand(sug) if "\\" in sug else sug
                out.append({"found": m.group(0), "suggest": rep, "why": why})
        if re.search(r"\bDear Sir\b(?!s| or Madam)", text):
            out.append({"found": "Dear Sir", "suggest": "Dear Sir or Madam / Dear Mr X", "why": "ismeretlen címzettnél semleges megszólítás"})
        if re.search(r"(?m)^\s*(Best regards|Kind regards|Regards),?\s*$", text) is None and len(text) > 120:
            out.append({"found": "(záróformula)", "suggest": "Kind regards,", "why": "üzleti levél végére"})
        return out

    def llm_text(self, system: str, text: str, max_tokens=500) -> str:
        if self.llm is None:
            return ""
        try:
            return (self.llm.chat([{"role": "system", "content": system}, {"role": "user", "content": text[:3000]}], max_tokens=max_tokens) or "").strip()
        except Exception:
            return ""

    def log_letter(self, lang: str, subject: str, body: str):
        with self.db.lock:
            self.db.execute("INSERT INTO letters_log(lang,subject,body,created) VALUES(?,?,?,?)",
                            (lang, subject[:200], body[:5000], self.clock().strftime("%Y-%m-%dT%H:%M:%S")))
            self.db.commit()

    def cards_from_letters(self, days=7, text="") -> list:
        since = (self.clock() - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S")
        src = text or "\n".join(r[0] for r in self.db.execute("SELECT body FROM letters_log WHERE lang='en' AND created>=?", (since,)).fetchall())
        low = src.lower()
        added = []
        for term, meaning in TERMS.items():
            if re.search(r"\b" + re.escape(term) + r"\b", low):
                m = re.search(r"([^.\n]*\b" + re.escape(term) + r"\b[^.\n]*)", src, re.I)
                if self.add(term, meaning, m.group(1).strip()[:200] if m else "", "levél"):
                    added.append(term)
        return added

    def add(self, term, meaning, example="", source="kézi") -> bool:
        term = " ".join(str(term or "").split()).lower()[:80]
        if not term or not meaning:
            raise EnglishError("kifejezés és jelentés kell (pl. „szókártya: lead time = átfutási idő”)")
        with self.db.lock:
            try:
                self.db.execute("INSERT INTO vocab(term,meaning,example,source,box,due,created) VALUES(?,?,?,?,1,?,?)",
                                (term, str(meaning)[:200], example, source, self.clock().date().isoformat(), self.clock().strftime("%Y-%m-%dT%H:%M:%S")))
                self.db.commit()
                return True
            except Exception:
                return False

    def quiz(self, n=5) -> list:
        today = self.clock().date().isoformat()
        rows = [dict(r) for r in self.db.execute("SELECT * FROM vocab WHERE due<=? ORDER BY box, RANDOM() LIMIT ?", (today, n)).fetchall()]
        if len(rows) < n:
            rows += [dict(r) for r in self.db.execute("SELECT * FROM vocab WHERE due>? ORDER BY due LIMIT ?", (today, n - len(rows))).fetchall()]
        with self.db.lock:
            for r in rows:                                  # Leitner: a kérdezett kártya 1-2-4-8 nap múlva jön újra
                box = min(r["box"] + 1, 5)
                self.db.execute("UPDATE vocab SET box=?, due=? WHERE id=?", (box, (self.clock().date() + timedelta(days=2 ** (box - 1))).isoformat(), r["id"]))
            self.db.commit()
        return rows


def add_tools(tb, en: English):
    from .tools import Tool, ToolError
    tb.english = en

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except EnglishError as e:
                raise ToolError(str(e))
        return w

    def t_phrase(what):
        r = en.phrases(what)
        if r["lines"]:
            return {"text": "Három változat:\n" + "\n".join(f"• {t}: {s}" for t, s in r["lines"]) +
                            "\n([…] helyére a rendelésszám / tétel / dátum kerül.)"}
        gen = en.llm_text("You write short, polite business English for a Hungarian procurement buyer. Give exactly three versions: "
                          "friendly, neutral, firm. One sentence each, labelled 'kedves:', 'semleges:', 'határozott:'.", what, 300)
        if gen:
            return {"text": gen + "\n(Helyi modell javaslata – ellenőrizd.)"}
        return {"text": "Erre nincs kész mintám. Ismert helyzetek: határidő-módosítás, ajánlatkérés, kedvezmény, késés, visszaigazolás, számla, minőségi panasz, köszönet."}

    def t_check(text):
        issues = en.check(text)
        out = ["Az angol szöveg ellenőrzése:"]
        if issues:
            out += [f"• „{i['found']}” → {i['suggest']} ({i['why']})" for i in issues]
        else:
            out.append("A szabályaim nem találtak tipikus hibát.")
        better = en.llm_text("You are an English business-writing editor. Return ONLY the corrected email, concise and polite, keeping the meaning. "
                             "Do not add new facts.", text, 600)
        if better:
            out.append("\nJavított változat (helyi modell – ellenőrizd):\n" + better)
        return {"text": "\n".join(out)}

    def t_translate(text):
        out = en.llm_text("Translate the Hungarian text into concise, polite business English for a supplier email. Return only the translation.", text, 600)
        if not out:
            raise EnglishError("a fordításhoz helyi modell kell (most nem érhető el)")
        en.log_letter("en", "fordítás", out)
        hints = en.check(out)
        return {"text": out + ("\n\nMegjegyzés: " + "; ".join(f"„{i['found']}” → {i['suggest']}" for i in hints) if hints else "")}

    def t_vocab_add(term, meaning):
        ok = en.add(term, meaning)
        return {"text": f"Szókártya felvéve: {term} = {meaning}" if ok else f"Ez már megvan: {term}"}

    def t_cards(days=7, text=""):
        added = en.cards_from_letters(int(days or 7), text)
        total = en.db.execute("SELECT COUNT(*) FROM vocab").fetchone()[0]
        if not added:
            return {"text": f"Nem találtam új beszerzési kifejezést a(z) {days} nap angol leveleiben. Összesen {total} kártyád van. („kvíz” – gyakorlás)"}
        return {"text": f"{len(added)} új szókártya: " + ", ".join(added) + f". Összesen {total}. Gyakorlás: „angol kvíz”."}

    def t_quiz(n=5):
        rows = en.quiz(int(n or 5))
        if not rows:
            return {"text": "Még nincs szókártyád. („készíts szókártyát a héten küldött angol leveleimből”)"}
        q = "\n".join(f"{i}. Mit jelent: „{r['term']}”?" for i, r in enumerate(rows, 1))
        a = "\n".join(f"{i}. {r['term']} = {r['meaning']}" + (f" — pl. {r['example']}" if r["example"] else "") for i, r in enumerate(rows, 1))
        return {"text": f"Angol kvíz ({len(rows)} kérdés):\n{q}\n\n— Megoldások (görgess le, ha már tippeltél) —\n\n\n{a}"}

    tb.add(Tool("phrase.suggest", "udvarias angol üzleti mondat három hangnemben (what: helyzet, pl. határidő-módosítás)", "read",
                {"what": (str, True)}, guard(t_phrase)))
    tb.add(Tool("english.check", "angol levél ellenőrzése: tipikus hibák + javított változat (text)", "read", {"text": (str, True)}, guard(t_check)))
    tb.add(Tool("english.translate", "magyar szöveg fordítása angol üzleti hangnemre (text) – helyi modellel", "read",
                {"text": (str, True)}, guard(t_translate)))
    tb.add(Tool("vocab.add", "szókártya felvétele (term, meaning)", "write", {"term": (str, True), "meaning": (str, True)}, guard(t_vocab_add)))
    tb.add(Tool("vocab.card", "szókártyák a saját angol leveleidből (days?=7, text?)", "write", {"days": (int, False), "text": (str, False)}, guard(t_cards)))
    tb.add(Tool("vocab.quiz", "angol szókártya-kvíz (n?=5)", "read", {"n": (int, False)}, guard(t_quiz)))
