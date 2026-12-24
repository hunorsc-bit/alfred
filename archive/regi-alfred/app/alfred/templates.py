"""Előre megírt feladatminták mezős űrlappal (W11-B). A kitöltött minta MONDATKÉNT megy a chatbe, tehát ugyanazon
az útválasztón és jóváhagyási kapun halad át, mint a begépelt kérés – a minta nem ad semmilyen többletjogot.

Szintaxis: {mező} = kitöltendő; [ … {mező} … ] = elhagyható rész (kimarad, ha a benne lévő mező üres).
Minden mintának van kitöltött példája (`ex`); a teszt végigküldi az útválasztón, és ellenőrzi a várt eszközt
(csak ha az eszköz ebben a csomagban már létezik – a többi minta a felületen sem jelenik meg).
"""
import re

F = lambda k, label, ph="", kind="text", opts=None, req=True: {"k": k, "label": label, "ph": ph, "type": kind, "opts": opts or [], "req": req}

TEMPLATES = [
    # ---------------------------------------------------------------- Beszerzés (Hawkeye)
    {"id": "rfq", "agent": "hawkeye", "group": "Beszerzés", "title": "Ajánlatkérés több beszállítótól",
     "text": "Kérj ajánlatot {qty} {item}[, határidő {due}] a {suppliers} cégektől {lang}.",
     "fields": [F("qty", "Mennyiség", "200 db"), F("item", "Termék", "alumínium lemez 2 mm"), F("due", "Határidő", "2026-12-15", "date", req=False),
                F("suppliers", "Beszállítók (vesszővel)", "Fém Kft., Acme GmbH"), F("lang", "Nyelv", "", "choice", ["magyarul", "angolul"])],
     "ex": {"qty": "200 db", "item": "alumínium lemez", "due": "2026-12-15", "suppliers": "Fém Kft., Acme GmbH", "lang": "angolul"},
     "expect": "rfq.draft", "note": "levelek készülnek; küldés külön, jóváhagyással"},
    {"id": "offer-compare", "agent": "hawkeye", "group": "Beszerzés", "title": "Ajánlatok összevetése és javaslat",
     "text": "Hasonlítsd össze a beérkezett ajánlatokat erre: {item} – ár, határidő, fizetési feltétel, érvényesség. Javasolj egyet.",
     "fields": [F("item", "Tétel", "alumínium lemez")], "ex": {"item": "alumínium lemez"}, "expect": "offer.compare"},
    {"id": "po", "agent": "hawkeye", "group": "Beszerzés", "title": "Megrendelés az ajánlat alapján",
     "text": "Készíts megrendelést a {supplier} részére az ajánlat alapján, PDF-ben.",
     "fields": [F("supplier", "Beszállító", "Fém Kft.")], "ex": {"supplier": "Fém Kft."}, "expect": "po.create", "note": "előnézet + jóváhagyás"},
    {"id": "confirm", "agent": "hawkeye", "group": "Beszerzés", "title": "Visszaigazolás egyeztetése",
     "text": "Vesd össze a {supplier} visszaigazolását a {order} megrendeléssel: {path}",
     "fields": [F("supplier", "Beszállító", "Fém Kft."), F("order", "Rendelésszám", "4512"), F("path", "Visszaigazolás fájlja", "C:\\Letoltesek\\visszaigazolas.pdf", "path")],
     "ex": {"supplier": "Fém Kft.", "order": "4512", "path": "C:\\Letoltesek\\vi.pdf"}, "expect": "po.confirm_check"},
    {"id": "delay", "agent": "hawkeye", "group": "Beszerzés", "title": "Késés: sürgető levél + belső értesítés",
     "text": "A {order} rendelés {days} napot csúszik, oka: {reason}. Írj sürgető levelet és belső értesítést.",
     "fields": [F("order", "Rendelésszám", "4512"), F("days", "Hány nap", "5", "number"), F("reason", "Ok", "határátkelő")],
     "ex": {"order": "4512", "days": "5", "reason": "határátkelő"}, "expect": "letter.supplier"},
    {"id": "discount", "agent": "hawkeye", "group": "Beszerzés", "title": "Mennyiségi kedvezmény kérése",
     "text": "Kérj mennyiségi kedvezményt a {supplier}-tól {item} tételre, {qty} felett.",
     "fields": [F("supplier", "Beszállító", "Fém Kft."), F("item", "Tétel", "csavar M8"), F("qty", "Mennyiség felett", "10 000 db")],
     "ex": {"supplier": "Fém Kft.", "item": "csavar M8", "qty": "10 000 db"}, "expect": "letter.supplier"},
    {"id": "status", "agent": "hawkeye", "group": "Beszerzés", "title": "Heti státusz a nyitott rendelésekről",
     "text": "Heti státusz a nyitott rendelésekről[ ebből a fájlból: {path}].",
     "fields": [F("path", "Excel-fájl (ha nem a nyilvántartásból)", "C:\\Beszerzes\\nyitott.xlsx", "path", req=False)],
     "ex": {"path": ""}, "expect": "status.report"},
    {"id": "week", "agent": "hawkeye", "group": "Beszerzés", "title": "Mi érkezik a héten, mi késik?",
     "text": "Mi érkezik ezen a héten, és mi késik?", "fields": [], "ex": {}, "expect": "status.report"},
    {"id": "shipdoc", "agent": "hawkeye", "group": "Beszerzés", "title": "Szállítólevél / CMR-adatlap",
     "text": "Töltsd ki a {kind} a {order} alapján.",
     "fields": [F("kind", "Papír", "", "choice", ["szállítólevelet", "CMR-adatlapot", "rakodási listát"]), F("order", "Rendelésszám", "4512")],
     "ex": {"kind": "CMR-adatlapot", "order": "4512"}, "expect": "shipdoc.fill"},
    {"id": "remind", "agent": "hawkeye", "group": "Beszerzés", "title": "Emlékeztető beérkezés előtt",
     "text": "Emlékeztess {days} nappal a {order} várt beérkezése előtt.",
     "fields": [F("days", "Hány nappal előtte", "2", "number"), F("order", "Rendelésszám", "4512")],
     "ex": {"days": "2", "order": "4512"}, "expect": "order.remind"},
    # ---------------------------------------------------------------- Nap
    {"id": "morning", "agent": "chronos", "group": "Nap", "title": "Reggeli áttekintés",
     "text": "reggeli összefoglaló", "fields": [], "ex": {}, "expect": "brief.morning",
     "note": "naptár, teendők, levelek, hírek (+ késő rendelések a beszámolóban)"},
    {"id": "evening", "agent": "chronos", "group": "Nap", "title": "Esti zárás", "text": "esti zárás", "fields": [], "ex": {}, "expect": "brief.evening"},
    {"id": "focus", "agent": "chronos", "group": "Nap", "title": "Fókuszidő foglalása",
     "text": "Foglalj a naptárba holnap 9:00-kor {dur} fókuszidőt erre: {topic}",
     "fields": [F("dur", "Időtartam", "2 óra"), F("topic", "Téma", "keretszerződések átnézése")],
     "ex": {"dur": "2 óra", "topic": "keretszerződések"}, "expect": "calendar.add"},
    {"id": "weekplan", "agent": "chronos", "group": "Nap", "title": "Heti terv", "text": "heti terv", "fields": [], "ex": {}, "expect": "brief.week"},
    # ---------------------------------------------------------------- Szöveg
    {"id": "polish", "agent": "szerkeszto", "group": "Szöveg", "title": "Udvarias magyar üzleti hang",
     "text": "Csiszold udvarias magyar üzleti hangra: {text}", "fields": [F("text", "Szöveg", "", "long")],
     "ex": {"text": "küldjétek már a visszaigazolást mert nem jött semmi"}, "expect": "text.polish"},
    {"id": "translate", "agent": "shuri", "group": "Szöveg", "title": "Angolra, üzleti hangnemben",
     "text": "Fordítsd angolra, üzleti hangnemben, rövidebben: {text}", "fields": [F("text", "Szöveg", "", "long")],
     "ex": {"text": "Kérjük, erősítsék meg a szállítási időpontot."}, "expect": "english.translate"},
    # ---------------------------------------------------------------- Tudás és trend
    {"id": "wiki", "agent": "rose", "group": "Tudás", "title": "Offline Wikipédia, forrásokkal",
     "text": "Rose, nézz utána: {topic}", "fields": [F("topic", "Téma", "Incoterms története")],
     "ex": {"topic": "alumínium ötvözetek"}, "expect": "rose.research"},
    {"id": "ifixit", "agent": "rose", "group": "Tudás", "title": "Javítási útmutató (iFixit)",
     "text": "Rose, nézz utána: {device} {problem} javítása", "fields": [F("device", "Eszköz", "Legion Go"), F("problem", "Hiba", "joystick drift")],
     "ex": {"device": "Legion Go", "problem": "joystick drift"}, "expect": "rose.research"},
    {"id": "trend", "agent": "atlas", "group": "Tudás", "title": "Heti trend-összefoglaló",
     "text": "Heti trend-összefoglaló ezekről a témákról: {topics}", "fields": [F("topics", "Témák", "alumíniumár, acélár, fuvardíj")],
     "ex": {"topics": "alumíniumár, acélár"}, "expect": "trend.digest"},
    {"id": "aboutme", "agent": "archivum", "group": "Tudás", "title": "Mit tudsz rólam?",
     "text": "Mit tudsz rólam? Mutasd, mit jegyeztél meg az utóbbi héten.", "fields": [], "ex": {}, "expect": "memory.review"},
    # ---------------------------------------------------------------- Számolók és ellenőrzők
    {"id": "fx", "agent": "alfred", "group": "Számolók", "title": "Átváltás MNB-árfolyamon",
     "text": "Mennyi ma {amount} {cur} forintban?", "fields": [F("amount", "Összeg", "12 500", "number"), F("cur", "Pénznem", "", "choice", ["EUR", "USD", "CHF", "GBP"])],
     "ex": {"amount": "12 500", "cur": "EUR"}, "expect": "fx.convert", "note": "30 nappal korábbi összevetéssel"},
    {"id": "workday", "agent": "chronos", "group": "Számolók", "title": "Határidő munkanapban",
     "text": "A szállítási határidő {days} munkanap a mai rendeléstől. Melyik nap érkezik?",
     "fields": [F("days", "Munkanap", "15", "number")], "ex": {"days": "15"}, "expect": "workday.calc"},
    {"id": "check", "agent": "alfred", "group": "Számolók", "title": "Adószám vagy IBAN ellenőrzése",
     "text": "Ellenőrizd ezt az adószámot vagy IBAN-t: {number}", "fields": [F("number", "Szám", "12345676-2-41")],
     "ex": {"number": "12345676-2-41"}, "expect": "taxid.check"},
    {"id": "pricelist", "agent": "stark", "group": "Táblázatok", "title": "Régi és új árlista összevetése",
     "text": "Hasonlítsd össze a régi és az új árlistát: {old}; {new}",
     "fields": [F("old", "Régi árlista", "C:\\Arlistak\\2026.xlsx", "path"), F("new", "Új árlista", "C:\\Arlistak\\2027.xlsx", "path")],
     "ex": {"old": "C:\\a\\regi.xlsx", "new": "C:\\a\\uj.xlsx"}, "expect": "pricelist.compare"},
    # ---------------------------------------------------------------- Elemzések (Rocket)
    {"id": "spend", "agent": "rocket", "group": "Elemzések", "title": "Költés beszállító és kategória szerint",
     "text": "Mennyit költöttünk {period} beszállítónként és kategóriánként?",
     "fields": [F("period", "Időszak", "", "choice", ["az elmúlt 30 napban", "az elmúlt negyedévben", "idén"])],
     "ex": {"period": "idén"}, "expect": "spend.by"},
    {"id": "pricehist", "agent": "rocket", "group": "Elemzések", "title": "Tétel árelőzménye",
     "text": "Mutasd a(z) {item} árelőzményét az eddigi rendelésekből.", "fields": [F("item", "Tétel", "csavar M8")],
     "ex": {"item": "csavar M8"}, "expect": "price.history"},
    {"id": "abc", "agent": "rocket", "group": "Elemzések", "title": "ABC-elemzés a beszállítókról",
     "text": "Készíts ABC-elemzést a beszállítókról ({period}).",
     "fields": [F("period", "Időszak", "", "choice", ["az elmúlt negyedév", "idén", "az elmúlt 12 hónap"])],
     "ex": {"period": "idén"}, "expect": "abc.analysis"},
    # ---------------------------------------------------------------- Angol (Shuri)
    {"id": "phrase", "agent": "shuri", "group": "Angol", "title": "Udvarias angol kifejezések",
     "text": "Hogyan kérjek angolul udvariasan {what}? Három változat: kedves, semleges, határozott.",
     "fields": [F("what", "Mit", "határidő-módosítást")], "ex": {"what": "határidő-módosítást"}, "expect": "phrase.suggest"},
    {"id": "encheck", "agent": "shuri", "group": "Angol", "title": "Levél angolságának ellenőrzése",
     "text": "Ellenőrizd az angolságát ennek a levélnek: {text}", "fields": [F("text", "Levél", "", "long")],
     "ex": {"text": "Dear Sir, I would like to ask the informations about the delivery."}, "expect": "english.check"},
    {"id": "vocab", "agent": "shuri", "group": "Angol", "title": "Szókártyák a leveleimből",
     "text": "Készíts szókártyát a héten küldött angol partnerleveleimből.", "fields": [], "ex": {}, "expect": "vocab.card"},
    # ---------------------------------------------------------------- Kódolás (Steve)
    {"id": "merge-script", "agent": "steve", "group": "Kódolás", "title": "Python-szkript: Excelek összefűzése",
     "text": "Írj Python-szkriptet, ami a {folder} Excel-fájljait egy táblázatba fűzi.",
     "fields": [F("folder", "Mappa", "C:\\Beszerzes\\heti", "path")], "ex": {"folder": "C:\\Beszerzes\\heti"}, "expect": "code.write",
     "note": "futtatás csak jóváhagyással"},
    {"id": "explain", "agent": "steve", "group": "Kódolás", "title": "Hibaüzenet magyarázata",
     "text": "Magyarázd el ezt a hibaüzenetet, és javasolj javítást: {text}", "fields": [F("text", "Hibaüzenet", "", "long")],
     "ex": {"text": "KeyError: 'Nettó ár'"}, "expect": "code.explain"},
    # ---------------------------------------------------------------- Gép (Jarvis)
    {"id": "open", "agent": "jarvis", "group": "Gép", "title": "Program vagy fájl megnyitása",
     "text": "Nyisd meg a(z) {what} programot.", "fields": [F("what", "Program", "Excel")], "ex": {"what": "Excel"}, "expect": "app.open"},
    {"id": "find", "agent": "jarvis", "group": "Gép", "title": "Fájl keresése a gépen",
     "text": "Keresd meg a gépen a(z) {name} fájlt, és nyisd meg a mappáját.", "fields": [F("name", "Fájlnév (részlet)", "árlista 2027")],
     "ex": {"name": "árlista 2027"}, "expect": "file.find"},
]
BY_ID = {t["id"]: t for t in TEMPLATES}


class TemplateError(Exception):
    pass


def fill(tpl: dict, values: dict) -> str:
    vals = {k: " ".join(str(v or "").split()) for k, v in (values or {}).items()}
    for f in tpl["fields"]:
        v = vals.get(f["k"], "")
        if f["req"] and not v:
            raise TemplateError(f"hiányzik: {f['label']}")
        if f["type"] == "choice" and v and f["opts"] and v not in f["opts"]:
            raise TemplateError(f"{f['label']}: ezek egyike: {', '.join(f['opts'])}")
        if len(v) > (2000 if f["type"] == "long" else 300):
            raise TemplateError(f"{f['label']}: túl hosszú")
    def opt(m):
        inner = m.group(1)
        keys = re.findall(r"\{(\w+)\}", inner)
        return inner if all(vals.get(k) for k in keys) else ""
    s = re.sub(r"\[([^\]]*)\]", opt, tpl["text"])
    s = re.sub(r"\{(\w+)\}", lambda m: vals.get(m.group(1), ""), s)
    s = re.sub(r"\s+([.,?!:;])", r"\1", " ".join(s.split()))
    s = s.replace("a(z) ", _az(vals, tpl))
    return s


def _az(vals, tpl) -> str:
    """„a(z) X” → névelő a következő szó kezdőhangja szerint."""
    k = next((f["k"] for f in tpl["fields"] if "a(z) {" + f["k"] + "}" in tpl["text"]), None)
    v = vals.get(k, "") if k else ""
    return ("az " if v[:1].lower() in "aáeéiíoóöőuúüű" else "a ") if v else "a(z) "


def available(toolbox) -> list:
    names = set(toolbox.names()) if toolbox is not None else set()
    return [dict(t, available=t["expect"] in names) for t in TEMPLATES]
