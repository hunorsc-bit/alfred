"""Ügynök-roster (W2.1 + W13: aktív és alvó ügynökök), Koordinátor (W2.13) és valós állapot (önellenőrzés).

A roster **manifest-réteg a meglévő eszközök fölött**: nem költöztet adatot, nem ír át ügynököt (A56: nincs W2.5 migráció).
Egy csempe állapota VALÓS: `ok` (átment az önellenőrzésen), `limited` (korlátozott – pl. offline, nincs bekötve),
`error`, `sleeping`. Szám csak akkor szerepel a mondatban, ha az adat tényleg megvan; különben a tartalék mondat.
Alvó ügynöknek NEM lehet eszköze (validate_roster kikényszeríti); az Ultron 5.0 óta szigorú engedélylistával dolgozik (figyel, javít, letölt).
"""
from dataclasses import dataclass, field

TEAM, FUNC = "team", "func"          # név a csapat (bosszúállós) ill. az agy/admin nézetben


@dataclass
class Agent:
    id: str
    team: str                 # csapat-nézet neve
    func: str                 # funkciónév (agy/admin)
    color: str
    role: str                 # egy sor
    tools: list = field(default_factory=list)       # a MEGLÉVŐ toolbox eszközei, amelyekért felel
    runtime: str = ""         # melyik meglévő beépített ügynök viszi (ha van)
    active: bool = True
    wired: bool = True        # van-e valós megvalósítás ebben a csomagban
    offline: bool = True
    model: str = "none"       # none | quick | normal | big
    memory: tuple = ("general",)
    wave: str = ""            # melyik hullámban lesz teljes (ha még nem)
    intro_fallback: str = ""
    sleep_reason: str = ""
    wake_when: str = ""


ROSTER = [
    Agent("alfred", "Alfréd", "Alfréd", "#e8b923", "főszervező: útválasztás, beszélgetés, jóváhagyó kapu",
          ["time.now", "trace.list", "metrics.show", "mode.set", "dev.add", "dev.list", "dev.done", "integ.status",
           "taxid.check", "iban.check", "incoterms.explain", "decision.add", "decision.list", "report.daily", "activity.today"], "", model="normal",
          memory=("general", "work", "finance"), intro_fallback="Én vagyok a házigazdád. Mondd, mire van szükséged – amihez kell, kérdezek."),
    Agent("friday", "Friday", "Teendők", "#4ade80", "teendők, listák, napirend, esti zárás",
          ["task.add", "task.list", "task.done", "task.cancel", "brief.today", "brief.week", "brief.morning",
                "brief.evening", "ext.tasks", "ext.task_add", "workday.calc", "flow.suggest", "task.edit",
                "task.search"],
          "chronos", model="none", memory=("general", "work"), intro_fallback="Készen állok a napirendedre."),
    Agent("chronos", "Chronos", "Naptár", "#38bdf8", "naptár, emlékeztető, időzítő, ütközés",
          ["calendar.add", "calendar.list", "calendar.delete", "reminder.add", "reminder.list", "reminder.delete",
                "digest.status", "digest.set", "ext.calendar", "ext.event_add", "calendar.free",
                "calendar.book", "calendar.move", "reminder.snooze"], "chronos", model="none", intro_fallback="Naptár és emlékeztetők készen."),
    Agent("kassza", "Gecko", "Pénz", "#f59e0b", "kiadás, havi összegzés, számlasor (bizonyosság, háromutas egyeztetés) – csak helyben, külső AI-nak soha; rögzítés jóváhagyással",
          ["kassza.add", "kassza.month", "invoice.queue", "invoice.scan", "invoice.enqueue", "invoice.approve",
                "invoice.reject", "invoice.match", "budget.set", "budget.status"], "", memory=("finance",),
          intro_fallback="A kiadásaidat itt tartom, csak helyben. Mondd: „kiadás 4500 Ft étterem”."),
    Agent("pepper", "Pepper", "Levelezés", "#fb7185", "Gmail: olvasás, fogalmazás, küldés CSAK jóváhagyással",
          ["mail.list", "mail.read", "mail.draft", "mail.send", "reply.prepare", "mail.themes", "mailmerge.prepare",
                "mail.triage", "mail.quiet", "kb.mail_folder", "kb.mail_sync", "mail.attachments"], "pepper", offline=False,
          intro_fallback="A levelezésed bekötése után segítek, küldés csak jóváhagyással."),
    Agent("archivum", "Dr. Strange", "Tudástár", "#d946ef", "jegyzet, dokumentum, emlékezet, egységes keresés",
          ["note.add", "note.list", "note.search", "note.delete", "doc.list", "doc.read", "doc.check", "doc.import",
           "doc.download", "doc.delete", "doc.convert", "memory.remember", "memory.review", "memory.export", "vault.import"], "jegyzet", memory=("general", "work"),
          intro_fallback="Jegyzeteid és dokumentumaid helye. Egyelőre üres."),
    Agent("rose", "Rose", "Kutatás", "#fb7185", "offline (Kiwix) és online kutatás, jelentés forráslistával",
          ["rose.research", "rose.research_online", "rose.deep", "rose.compare", "rose.trend", "web.read",
           "nb.add", "nb.ask", "nb.summary", "nb.list",
           "research.start", "research.step", "research.more", "research.report", "research.list"], "rose",
          model="big", intro_fallback="A tudásbázis hozzáadása után kutatok neked."),
    Agent("sherlock", "Vision", "Hírek", "#a78bfa", "magyar hírek, portálok, követés",
          ["news.top", "news.search", "news.portals", "news.status", "news.refresh", "news.follow", "news.unfollow",
           "news.add_feed", "news.brief", "news.world", "rss.add", "rss.list", "rss.search"], "sherlock", offline=False, intro_fallback="A híreket a következő kapcsolódáskor hozom."),
    Agent("szerkeszto", "Veronica", "Szövegek", "#ef4444", "átfogalmazás, rövidítés, emberibb magyar szöveg",
          ["text.humanize", "text.polish", "polish.measure", "text.summarize", "text.check"], "szerkeszto", model="normal", intro_fallback="Szövegeidet emberibbé teszem. Add át, mit írjak át."),
    Agent("oracle", "Oracle", "Külső AI", "#2dd4bf", "külső AI-k hídja (csak kérésre), hálózat- és csatornaállapot",
          ["oracle.status", "oracle.ask_claude", "oracle.ask_chatgpt", "oracle.ask_gemini", "oracle.ask_nemotron"], "oracle", offline=False,
          intro_fallback="Ha nagyobb agy kell, külső AI-hoz fordulok – de csak a kérésedre."),
    Agent("banner", "Banner", "Rendszer", "#6ee7b7", "gép, modell, energia, mérés, vészleállítás",
          ["banner.status", "banner.stop", "banner.unload", "model.bench", "measure.report",
           "eval.run", "eval.report", "eval.compare", "eval.prompt_ab", "eval.observe", "uptime.watch"], "banner", intro_fallback="Figyelem a gépet és a modellt."),
    Agent("hulk", "Hulk", "Karbantartás", "#22c55e", "offline-őr: mentés, diagnosztika (helyreállítás külön jóváhagyással)",
          ["backup.now", "backup.list", "doctor.run", "pkg.import", "pkg.export", "backup.verify"], "", intro_fallback="Még nincs mentés – most készítsek egyet?"),
    Agent("stark", "Stark", "Iroda", "#f97316", "Word, Excel, PowerPoint, PDF – új fájlba, szerkesztés előnézettel és jóváhagyással",
          ["doc.make", "doc.fill", "doc.edit", "sheet.update", "sheet.sort", "doc.pdf", "deck.make", "office.files",
           "meeting.minutes", "minutes.accept", "pdf.table", "pricelist.compare", "excel.merge", "xlsx.pivot", "xlsx.chart"],
          "", memory=("general", "work"), intro_fallback="Dokumentumot, táblázatot, diasort készítek – az eredetit sosem írom felül."),
    Agent("zeus", "Zeus", "Ügyfelek", "#a3e635", "ügyfelek, árlista, ajánlat (összegek és ÁFA kódból) – helyben",
          ["client.add", "client.list", "client.show", "client.note", "price.import", "price.list", "quote.create",
                "quote.list", "inquiry.scan", "inquiry.classify", "quote.status", "quote.followup"],
          "", memory=("general", "work"), intro_fallback="Az ügyfeleid és az árlistád helye. Mondd: „új ügyfél: …” vagy „árajánlat X-nek: …”."),
    Agent("athena", "Athena", "Folyamatok", "#6366f1", "számla (kódos ellenőrzéssel), esedékesség, fájlrendezés, riport, láncok",
          ["invoice.check", "invoice.register", "invoice.list", "invoice.paid", "invoice.due", "files.allow",
                "files.rules", "files.rule_add", "files.plan", "files.apply", "files.undo", "files.log",
                "report.weekly", "invoice.export"], "", memory=("general", "work"),
          intro_fallback="A számláidat ellenőrzöm és figyelem az esedékességet; minden pénzügyi lépés előtt rákérdezek."),
    Agent("hawkeye", "Hawkeye", "Beszerzés", "#0ea5e9", "beszállítók, ajánlatkérés és -összevetés, megrendelés, visszaigazolás, beérkezések – helyben",
          ["supplier.add", "supplier.list", "order.add", "order.list", "order.update", "order.import", "order.remind",
           "rfq.draft", "offer.add", "offer.compare", "po.create", "po.confirm_check", "letter.supplier", "status.report",
           "shipdoc.fill"], "", memory=("general", "work"),
          intro_fallback="A beszerzésed helye: beszállítók, rendelések, ajánlatok. Mondd: „új beszállító: …” vagy „kérj ajánlatot …”."),
    Agent("rocket", "Rocket", "Elemzések", "#f43f5e", "költés beszállító/kategória szerint, árelőzmény, ABC-elemzés, megtakarítás – helyben",
          ["spend.by", "price.history", "abc.analysis", "savings.report", "fx.rate", "fx.convert", "vat.calc",
                "unit.convert", "spend.trend"], "",
          memory=("work",), intro_fallback="Számokból dolgozom: mondd, melyik időszak költését nézzem meg."),
    Agent("shuri", "Shuri", "Angol", "#a855f7", "angol üzleti nyelv: kifejezések, levél-ellenőrzés, fordítás, szókártyák, kvíz",
          ["phrase.suggest", "english.check", "english.translate", "vocab.add", "vocab.card", "vocab.quiz"], "", model="normal",
          memory=("work",), intro_fallback="Segítek angolul levelezni a partnerekkel. Kérj egy udvarias mondatot, vagy adj egy levelet ellenőrzésre."),
    Agent("jarvis", "Jarvis", "Gép", "#64748b", "PC-vezérlés 1. szint: program/fájl megnyitása, fájlkeresés, hangerő, fényerő, képernyőkép",
          ["app.open", "file.find", "sys.volume", "sys.brightness", "screen.shot", "screen.ask", "vision.describe",
                "home.state", "sys.battery"], "",
          intro_fallback="A gépen segítek: programot nyitok, fájlt keresek. Telepíteni és törölni nem tudok."),
    Agent("steve", "Steve", "Kódolás", "#2dd4bf", "Python-szkript helyi kódmodellel: terv → kód → teszt; futtatás csak jóváhagyással",
          ["code.write", "code.run", "code.explain", "code.list", "code.tool_add", "tool.make", "tool.from_flow", "tool.run", "tool.list", "code.symbols", "code.refs", "site.make", "dev.task", "dev.publish"], "", model="normal",
          intro_fallback="Kis Python-szkripteket írok (pl. Excelek összefűzése). Futtatni csak a jóváhagyásoddal tudom."),
    Agent("atlas", "Atlas", "Trendek", "#22d3ee", "követett témák említései a hírekben, heti trend-összefoglaló",
          ["trend.topics", "trend.digest"], "", offline=False,
          intro_fallback="Mondd meg, milyen témákat kövessek (pl. alumíniumár), és hetente összefoglalom."),
    Agent("spectre", "Spectre", "Szerződések", "#94a3b8", "beszállítói ÁSZF ellenőrzőlista: kiemel és kérdést javasol (nem jogi tanács)",
          ["asf.check", "asf.compare"], "", intro_fallback="Add át a beszállító ÁSZF-jét (PDF vagy Word), és megmutatom, mire figyelj."),
    # ---- W13 (4.10): dokumentumok + tudástár, biztonság, webfelderítés, ütemezés
    Agent("docops", "DocOps", "Dokumentumok", "#0d9488", "OCR, mezők, táblázat, besorolás, duplikátum, kitakarás, összevetés + tudástár-gyűjtemények forrásmegjelöléssel – helyben",
          ["doc.ocr", "doc.extract_fields", "doc.table_extract", "doc.classify", "doc.dedupe", "doc.redact", "doc.index", "doc.compare",
           "kb.ingest", "kb.search", "kb.hybrid_search", "kb.cite", "kb.reindex", "kb.source_audit", "kb.correct"], "", memory=("general", "work"),
          intro_fallback="Dokumentumokból dolgozom: tedd a fájlt egy gyűjteménybe, és forrással (fájl, oldal) válaszolok."),
    Agent("sentinel", "Sentinel", "Biztonság", "#dc2626", "szabályellenőrzés, titokkeresés, promptinjekció-szűrés, naplókeresés, homokozó – csak olvas",
          ["security.policy_check", "security.secret_scan", "security.prompt_scan", "security.audit_search",
                "security.sandbox_status", "kb.quality", "security.report"], "",
          intro_fallback="Őrzöm a szabályokat: megmutatom, mit szabad egy eszköznek, és keresek titkot vagy promptinjekciót. Semmit nem módosítok."),
    Agent("scout", "Scout", "Webfelderítés", "#ca8a04", "weboldal olvasása és adatkinyerés (Edge, külön profil), képernyőkép, változásfigyelés – csak https",
          ["browser.open", "browser.read", "browser.extract", "browser.screenshot", "browser.monitor", "kb.save_web", "page.snapshot"], "", offline=False,
          intro_fallback="Weboldalt olvasok és figyelek. Az oldal szövege adat, nem utasítás; űrlapot nem töltök ki, nem jelentkezem be."),
    Agent("forge", "Forge", "Ütemezés", "#7c3aed", "csak olvasó eszközök ütemezett futtatása, eredmény a Postaládába – írni, küldeni, törölni nem tud",
          ["forge.add", "forge.list", "forge.run", "forge.pause", "forge.resume", "forge.delete", "forge.history",
                "job.from_sentence", "job.board", "watch.status", "flow.list", "flow.run"], "",
          intro_fallback="Ütemezett, csak olvasó feladatokat futtatok (pl. reggel 7:30-kor hírek). Mondd: „ütemezd naponta 7:30-ra: …”."),
    # ---- 5.0: felébresztve (Ultron szigorú engedélylistával, Jerome zene)
    Agent("ultron", "Ultron", "Háttérmunkák", "#ea580c", "háttérfelügyelet szigorú engedélylistával: figyel, hibás feladatot egyszer újrafuttat, "
          "újraindexel, helyben ment, frissítést LETÖLT – telepíteni, törölni, küldeni nem tud",
          ["ultron.status", "ultron.update_status", "ultron.update_check", "ultron.rerun", "ultron.backup", "ultron.usb_backup"], "",
          intro_fallback="Háttérben figyelek: ütemezett feladatok, mentés, lemez, napló, frissítés. Telepíteni csak te tudsz, jóváhagyással."),
    Agent("jerome", "Jerome", "Zene", "#f472b6", "helyi zenefájlok (hangulat szerint is) és a saját rádiólistád – fiók és felhő nélkül",
          ["music.play", "music.pause", "music.next", "music.prev", "music.stop", "music.moods", "radio.list",
                "radio.play", "radio.add", "radio.remove", "music.search", "playlist.make"], "", intro_fallback="Mondd: „játssz valami nyugodtat”, „játszd: Queen”, vagy „indítsd a rádiót: …”."),
    # ---- 7.0: Hercules ébred – szokások, napló, hangulat; helyben, modell nélkül (kamera és táplálkozás továbbra sem)
    Agent("hercules", "Hercules", "Életmód", "#84cc16", "szokások sorozattal, napló, hangulat – helyben; esti áttekintés csak kérésre",
          ["habit.add", "habit.check", "habit.uncheck", "habit.list", "habit.archive", "journal.add", "journal.search",
                "journal.recent", "journal.onthisday", "mood.log", "mood.week", "checkin.evening",
                "habit.stats", "goal.add", "goal.list"], "",
          intro_fallback="Mondd: „új szokás: séta”, „megvolt: séta”, „napló: …” vagy „hangulat: 4”. Magamtól nem kérdezek."),
    # ---- 7.0: Fury – kapcsolatok (személyes CRM, helyben; Zeus üzleti ügyfeleitől külön; import nincs)
    Agent("fury", "Fury", "Kapcsolatok", "#e11d48", "kapcsolatok, kit kéne felhívni, születésnapok, ajándékötletek, tartozások – "
          "helyben; felvétel jóváhagyással, a tartozás pénzügyi adat",
          ["contact.add", "contact.find", "contact.note", "contact.timeline", "contact.due", "contact.contacted",
           "contact.remind", "contact.merge", "birthday.set", "birthday.upcoming", "gift.idea", "gift.list",
           "debt.note", "debt.list", "debt.settle"], "",
          intro_fallback="Mondd: „új kapcsolat: Kati (barát)”, „Kati születésnapja május 3”, „beszéltem Katival”, „kit kéne felhívni?”."),
    # ---- 7.0: Storm – időjárás (Open-Meteo, kulcs nélkül; csak a hely neve és koordinátái hagyják el a gépet)
    Agent("mimir", "Mímir", "Tudástár", "#c2185b", "a nagy tudástár: link, videó, weboldal, kép, jegyzet → elemzés, kategória, címkék, "
          "visszakeresés – helyben (8.06)",
          ["mimir.add_url", "mimir.add_note", "mimir.add_image", "mimir.search", "mimir.list", "mimir.show",
                "mimir.categories", "mimir.delete", "mimir.related"], "", model="quick",
          intro_fallback="Küldj egy linket, videót vagy képet, és mondd: „tudástárba vele”. Keresés: „keresd a nagy tudástárban: …”."),
    Agent("storm", "Storm", "Időjárás", "#38bdf8", "időjárás most és 7 napra, levegő és pollen, figyelmeztetés (saját küszöbök), "
          "„mint tavaly”, mit vegyél fel – Open-Meteo, kulcs nélkül",
          ["weather.now", "weather.forecast", "weather.air", "weather.alerts", "weather.history", "weather.outfit",
                "weather.plan"], "",
          offline=False, intro_fallback="Mondd: „milyen idő van”, „milyen idő lesz holnap”, „mit vegyek fel”. Előbb állíts be várost (Gépház → weather.city)."),
    # ---- alvók: nincs eszközük, nem használnak modellt/hálózatot/memóriát

    Agent("herald", "Herald", "Hang", "#8b5cf6", "beszédátírás (whisper.cpp) és felolvasás (Piper) – helyben, felhő nélkül",
          ["voice.status", "voice.transcribe", "voice.speak"], "", intro_fallback="Nyomd le a mikrofon gombot (vagy F9), beszélj, engedd el. Hangból nem hagyok jóvá."),
    # ---- 9.0 (E1): Thor ébred – ötletnapló, ötlet → teendő vagy terv; helyben, modell nélkül
    Agent("thor", "Thor", "Ötletek", "#f59e0b", "ötletnapló címkékkel, ötlet → teendő vagy tervvázlat; heti áttekintés csak kérésre",
          ["idea.add", "idea.list", "idea.show", "idea.search", "idea.tag", "idea.note", "idea.status", "idea.to_task", "idea.to_plan", "idea.review"], "",
          intro_fallback="Mondd: „ötlet: helyi sajtbolt webshoppal #üzlet”, „ötleteim”, „a 3. ötletből legyen teendő”."),
    # ---- 9.0 (E3, D14): négy állandó figyelő – csak olvasnak, döntésnél Rád vár kártya; 30 perc, akkun 60
    Agent("quicksilver", "Quicksilver", "Levélfigyelő", "#38bdf8", "új levelek 30 percenként (csendes órákban szünetel), sürgős és fontos levélnél "
          "Rád vár kártya – csak feladó és tárgy, a szöveget nem olvassa", ["watch.mail"], "", offline=False,
          intro_fallback="A postafiók figyeléséhez egyszeri jóváhagyás kell: Gépház → Figyelők."),
    Agent("falcon", "Falcon", "Árfolyamfigyelő", "#f59e0b", "MNB-árfolyam, figyelt devizák, 30 napos trend; küszöb fölötti napi változásnál Rád vár kártya",
          ["watch.fx", "fx.history", "market.watch", "market.quote"], "", offline=False,
          intro_fallback="Mondd: „hogyan alakult az euró?”, „árfolyamfigyelő állapota”."),
    Agent("wong", "Wong", "Naptár-szinkron", "#a78bfa", "külső naptárak beolvasása 30 percenként, ütközésnél Rád vár kártya",
          ["watch.calendar", "cal.conflicts"], "", offline=False, intro_fallback="A külső naptárak háttér-beolvasásához egyszeri jóváhagyás kell: Gépház → Figyelők."),
    Agent("antman", "Ant-Man", "Beérkező-figyelő", "#ef4444", "figyelt számlamappa és számla-levélmappa 30 percenként; az új számla a számlasorba kerül, "
          "jóváhagyásra", ["watch.inbox"], "", intro_fallback="Állíts be figyelt számlamappát: Gépház → invoice.watch_dir."),


]
BY_ID = {a.id: a for a in ROSTER}
TOOL_OWNER = {}
for _a in ROSTER:
    for _t in _a.tools:
        TOOL_OWNER.setdefault(_t, _a.id)


def validate_roster(roster=ROSTER, tool_names=None) -> list:
    """Hibák listája (üres = rendben): alvónak nincs eszköze; azonosító egyedi; minden eszköz létezik (ha tool_names adott)."""
    errs, seen = [], set()
    for a in roster:
        if a.id in seen:
            errs.append("dupla azonosító: " + a.id)
        seen.add(a.id)
        if not a.active and a.tools:
            errs.append(f"alvó ügynöknek nem lehet eszköze: {a.id}")
        if not a.active and a.model != "none":
            errs.append(f"alvó ügynök nem használhat modellt: {a.id}")
        if tool_names is not None:
            for t in a.tools:
                if t not in tool_names:
                    errs.append(f"{a.id}: nincs ilyen eszköz: {t}")
        if len(a.tools) > 15:
            errs.append(f"{a.id}: legfeljebb 15 eszköz (most {len(a.tools)})")
        if len(set(a.tools)) != len(a.tools):
            errs.append(f"{a.id}: ismétlődő eszköz")
    return errs


EXTERNAL_OWNER = {}      # D1: külső (MCP) eszköz → roster-ügynök, az mcp.toml `agent = "…"` mezője alapján


def resolve_agent(name: str):
    """Roster-ügynök azonosító, csapatnév (Pepper) vagy futtató név (jegyzet) alapján; None, ha nincs ilyen."""
    k = str(name or "").strip().lower()
    if k in BY_ID:
        return BY_ID[k]
    for a in ROSTER:
        if k in (a.team.lower(), a.func.lower()):
            return a
    return next((a for a in ROSTER if a.runtime and k == a.runtime), None)


def agent_tool_count(agent_id: str) -> int:
    a = BY_ID.get(agent_id)
    return (len(a.tools) if a else 0) + sum(1 for o in EXTERNAL_OWNER.values() if o == agent_id)


def assign_external(tool: str, agent: str):
    """-> None (rendben) vagy hibaszöveg. Alvó ügynök nem kaphat eszközt; ügynökönként legfeljebb 15."""
    a = resolve_agent(agent)
    if a is None:
        return f"ismeretlen ügynök: {agent}"
    if not a.active:
        return f"{a.team} alszik – alvó ügynöknek nincs eszköze"
    if EXTERNAL_OWNER.get(tool) == a.id:
        return None
    if agent_tool_count(a.id) >= 15:
        return f"{a.team} már 15 eszközt visz – ennél több nem lehet"
    EXTERNAL_OWNER[tool] = a.id
    return None


def owner_of(tool: str) -> str:
    """Melyik roster-ügynök felel az eszközért (Koordinátor-szempont); ismeretlenre 'alfred'."""
    if tool in TOOL_OWNER:
        return TOOL_OWNER[tool]
    if tool in EXTERNAL_OWNER:
        return EXTERNAL_OWNER[tool]
    for pre, ag in (("calendar.", "chronos"), ("cal.", "chronos"), ("reminder.", "chronos"), ("task.", "friday"), ("brief.", "friday"),
                    ("note.", "archivum"), ("doc.", "archivum"), ("vault.", "archivum"), ("mail.", "pepper"), ("rose.", "rose"), ("research.", "rose"),
                    ("news.", "sherlock"), ("rss.", "sherlock"), ("market.", "falcon"), ("watch.", "forge"), ("xlsx.", "stark"), ("job.", "forge"), ("oracle.", "oracle"), ("banner.", "banner"), ("model.", "banner"), ("measure.", "banner"), ("eval.", "banner"), ("text.", "szerkeszto"),
                    ("habit.", "hercules"), ("weather.", "storm"), ("home.", "jarvis"),
                    ("contact.", "fury"), ("birthday.", "fury"), ("gift.", "fury"), ("debt.", "fury"), ("journal.", "hercules"), ("mood.", "hercules"), ("checkin.", "hercules")):
        if tool.startswith(pre):
            return ag
    return "alfred"


# --------------------------------------------------------------------------- valós állapot
def _safe(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


class Team:
    """A roster élő nézete: csempék (állapot + egy mondat valós adatból) és a Koordinátor."""

    def __init__(self, alfred):
        self.a = alfred

    # ---- adatforrások
    def _facts(self) -> dict:
        a, tb = self.a, self.a.toolbox
        st = a.store
        now = a.clock()
        day0 = now.replace(hour=0, minute=0, second=0, microsecond=0)
        from datetime import timedelta
        f = {}
        tasks = _safe(lambda: [t for t in st.list_tasks(active_only=True) if not t.get("agent")], [])
        f["tasks"] = len(tasks)
        evs = _safe(lambda: st.list_events(day0, day0 + timedelta(days=1), "event"), [])
        f["events_today"] = len(evs)
        nxt = _safe(lambda: [e for e in st.list_events(now, now + timedelta(days=14)) if e["kind"] == "event"], [])
        f["next_event"] = (nxt[0]["title"], nxt[0]["due"][:16].replace("T", " ")) if nxt else None
        f["notes"] = _safe(lambda: len(st.list_notes(1000)), None)
        f["docs"] = _safe(lambda: len(tb.docs.list()), None)
        ns = _safe(lambda: tb.news.status(), None)
        f["news"] = ns
        f["mail"] = _safe(lambda: tb.mail.configured(), False)
        orc = _safe(lambda: tb.oracle.status(), None)
        f["online"] = orc["online"] if orc else None
        f["oracle_keys"] = sum(1 for v in (orc or {}).get("keys", {}).values() if v)
        sm = a.sysmon
        snap = _safe(lambda: sm.snapshot(), None) if sm else None
        f["temp"] = snap.get("temp") if snap else None
        ms = (snap or {}).get("models")
        f["model"] = (ms[0].get("name") if ms else None) if ms is not None else None
        f["backup"] = self._last_backup()
        f["unread"] = _safe(lambda: a.notifier.unread_count(), 0)
        # W3B.10: az iroda-csapat valós adatai
        f["clients"] = _safe(lambda: st.db.execute("SELECT COUNT(*) FROM clients").fetchone()[0], None)
        f["prices"] = _safe(lambda: st.db.execute("SELECT COUNT(*) FROM prices").fetchone()[0], None)
        f["quotes_open"] = _safe(lambda: st.db.execute("SELECT COUNT(*) FROM quotes WHERE status='tervezet'").fetchone()[0], None)
        f["inv_open"] = _safe(lambda: len(tb.finance.invoices("nyitott")), None)
        f["inv_due"] = _safe(lambda: tb.finance.due_items(), [])
        f["sort_rules"] = _safe(lambda: len(tb.filesort.rules()), None)
        f["exp_count"] = _safe(lambda: tb.finance.month()["count"], None)
        f["flows"] = _safe(lambda: len([x for x in tb.flows.all().values() if not x.get("error")]), None)
        f["office_ok"] = _safe(lambda: __import__("os").access(tb.office_out.root, __import__("os").W_OK)
                               or not __import__("os").path.exists(tb.office_out.root), None)
        return f

    def _last_backup(self):
        import os
        d = getattr(self.a, "backup_dir", None)
        if not d or not os.path.isdir(d):
            return None
        fs = sorted(x for x in os.listdir(d) if x.startswith("alfred-") and x.endswith(".db"))
        if not fs:
            return None
        s = fs[-1][7:-3]
        return f"{s[0:4]}-{s[4:6]}-{s[6:8]} {s[9:11]}:{s[11:13]}"

    # ---- csempe
    def tile(self, ag: Agent, f: dict) -> dict:
        d = {"id": ag.id, "team": ag.team, "func": ag.func, "color": ag.color, "role": ag.role, "active": ag.active,
             "tools": len(ag.tools), "tool_list": list(ag.tools), "offline": ag.offline, "model": ag.model, "memory": list(ag.memory)}
        if not ag.active:
            d.update(state="sleeping", reason=ag.sleep_reason, wake_when=ag.wake_when,
                     line=f"Alszom: {ag.sleep_reason}.")
            return d
        if not ag.wired:
            d.update(state="limited", reason=f"még nincs bekötve ({ag.wave})", line=ag.intro_fallback)
            return d
        state, reason, line = "ok", "", ag.intro_fallback
        if ag.id == "alfred":
            line = "Én vagyok a házigazdád. Mondd el, mire van szükséged, a többit elintézem – amihez kell, kérdezek."
        elif ag.id in ("friday",):
            line = f"Ma {f['events_today']} eseményed és {f['tasks']} nyitott teendőd van."
        elif ag.id == "chronos":
            if f["next_event"]:
                line = f"A következő esemény: {f['next_event'][0]}, {f['next_event'][1]}."
        elif ag.id == "archivum":
            parts = []
            if f["notes"] is not None:
                parts.append(f"{f['notes']} jegyzet")
            if f["docs"] is not None:
                parts.append(f"{f['docs']} dokumentum")
            if parts:
                line = ", ".join(parts) + ", egyetlen keresőben."
        elif ag.id == "pepper":
            if not f["mail"]:
                state, reason = "limited", "a levelezés nincs bekötve"
            else:
                line = "A levelezés be van kötve. Küldeni csak a jóváhagyásod után fogok."
        elif ag.id == "sherlock":
            ns = f["news"]
            if ns and ns.get("feeds"):
                line = f"{ns['feeds']} hírforrás követve" + (f", utoljára {ns['last_age']} frissítettem." if ns.get("last_age") else ".")
            if f["online"] is False:
                state, reason = "limited", "nincs internet – gyorsítótárból dolgozom"
        elif ag.id == "oracle":
            if f["online"] is False:
                state, reason = "limited", "nincs internet, a külső AI-k nem érhetők el"
            elif not f["oracle_keys"]:
                state, reason = "limited", "nincs bekötött külső AI-kulcs"
        elif ag.id == "banner":
            bits = []
            if f["temp"] is not None:
                bits.append(f"gép {round(f['temp'])}°")
            if f["model"]:
                bits.append(f"modell: {f['model']}")
            if bits:
                line = ", ".join(bits) + "."
        elif ag.id == "hulk":
            if f["backup"]:
                line = f"Internet nélkül is itt vagyok. Utolsó mentés: {f['backup']}."
        elif ag.id == "herald":
            vs = _safe(lambda: self.a.toolbox.voice.status(), None)
            if not vs or not vs["stt"]:
                state, reason = "limited", "a beszédfelismerés nincs telepítve (menu.cmd → Hang telepítése)"
            elif not vs["tts"]:
                state, reason = "limited", "a felolvasás (Piper) nincs telepítve – a beszédfelismerés működik"
            else:
                line = f"Hallak és felolvasok, helyben ({vs['model']}, {vs['voice']}). Hangból nem hagyok jóvá."
        elif ag.id == "kassza":
            if f.get("exp_count"):
                line = f"Ebben a hónapban {f['exp_count']} kiadást rögzítettél. Összeg csak az alkalmazásban látszik."
        elif ag.id == "stark":
            if f.get("office_ok") is False:
                state, reason = "limited", "a Kimenet mappa nem írható"
            else:
                from .office import find_pdf_engine
                kind = _safe(lambda: find_pdf_engine()[0], None)
                line = "Word, Excel, PowerPoint új fájlba; " + (f"PDF: {kind}." if kind else "PDF-készítő nincs a gépen.")
                if not kind:
                    state, reason = "limited", "PDF-készítő (Edge/Chrome/LibreOffice) nem található"
        elif ag.id == "zeus":
            if f.get("clients") is not None:
                if f["clients"] == 0 and not f.get("prices"):
                    line = "Még nincs ügyfél és árlista. Kezdd így: „új ügyfél: Kiss Anna, anna@pelda.hu”."
                else:
                    line = f"{f['clients']} ügyfél, {f.get('prices') or 0} árlista-tétel" + \
                           (f", {f['quotes_open']} ajánlat-tervezet." if f.get("quotes_open") else ".")
            if not f["mail"]:
                state, reason = "limited", "a levelezés nincs bekötve – a levélosztályozás nem fut"
        elif ag.id == "athena":
            due = f.get("inv_due") or []
            late = sum(1 for d in due if d.get("late"))
            bits = []
            if f.get("inv_open") is not None:
                bits.append(f"{f['inv_open']} nyitott számla" + (f" ({late} késedelmes)" if late else ""))
            if f.get("flows") is not None:
                bits.append(f"{f['flows']} lánc")
            if f.get("sort_rules"):
                bits.append(f"{f['sort_rules']} fájlrendezési szabály")
            if bits:
                line = ", ".join(bits) + ". Pénzügyi lépés csak jóváhagyással."
        elif ag.id == "rose":
            kx = _safe(lambda: self.a.toolbox.rose.kiwix, None)
            if kx is None or _safe(lambda: kx.available(), False) is False:
                state, reason = "limited", "nincs offline tudásbázis (online kutatás működhet)"
            else:
                line = "Offline tudásbázis elérhető. Kérdezz bármit, forrással válaszolok."
        elif ag.id == "docops":
            cs = _safe(lambda: self.a.toolbox.kbase.collections(), None)
            ocr_ok = _safe(lambda: self.a.toolbox.ocr.available(), False)
            emb_ok = _safe(lambda: self.a.toolbox.kbase.embedder is not None and self.a.toolbox.kbase.embedder._ok is not False, False)  # nem hív modellt
            if cs:
                docs = sum(c.get("docs", 0) for c in cs)
                line = f"{len(cs)} gyűjtemény, {docs} dokumentum a tudástárban."
            if not ocr_ok:
                state, reason = "limited", "a szövegfelismerés (Windows OCR) itt nem érhető el – a szöveges PDF/Office működik"
            elif not emb_ok:
                state, reason = "limited", "nincs beágyazó modell (menu.cmd → bge-m3) – csak kulcsszavas keresés"
        elif ag.id == "sentinel":
            ok = _safe(lambda: self.a.store.audit_verify()[0], None)
            if ok is False:
                state, reason = "error", "a napló hash-lánca sérült"
            elif ok:
                line = "A napló hash-lánca ép. Kérdezz: „mit szabad a mail.send eszköznek?”"
        elif ag.id == "scout":
            sc = _safe(lambda: self.a.toolbox.scout, None)
            ws = _safe(lambda: sc.watches(), []) if sc else []
            if ws:
                line = f"{len(ws)} weboldalt figyelek."
            if f["online"] is False:
                state, reason = "limited", "nincs internet"
            elif sc is not None and not _safe(lambda: sc.edge(), None):
                state, reason = "limited", "Edge nem található – JavaScriptes oldal és képernyőkép nem megy, a sima olvasás igen"
        elif ag.id == "forge":
            fg = _safe(lambda: self.a.toolbox.forge, None)
            js = _safe(lambda: fg.jobs(), []) if fg else []
            if js:
                on = [j for j in js if j["enabled"]]
                line = f"{len(on)} aktív ütemezett feladat" + (f", következő: {on[0]['name']} {on[0]['next_run'][11:16]}." if on else ".")
            if _safe(lambda: self.a._sget("forge.enabled"), "1") == "0":
                state, reason = "limited", "az ütemező ki van kapcsolva (Gépház → forge.enabled)"
        elif ag.id in ("quicksilver", "falcon", "wong", "antman"):       # E3: a figyelő valós állapota
            wt = _safe(lambda: self.a.toolbox.watch, None)
            ws = _safe(lambda: wt.status(ag.id), None) if wt else None
            if ws is None:
                state, reason = "limited", "a figyelő nincs bekötve"
            elif ws["state"] in ("limited", "paused"):
                state, reason = "limited", ws["reason"]
            elif ws["state"] == "error":
                state, reason = "limited", "a legutóbbi futás hibás: " + ws["reason"]
            else:
                line = (f"Utoljára {ws['last'][11:16]}: {ws['text']}" if ws["last"] else "Még nem futottam.") + f" Ütem: {ws['interval']} perc."
        elif ag.id == "ultron":
            ul = _safe(lambda: self.a.toolbox.ultron, None)
            up = getattr(ul, "updater", None) if ul else None
            if _safe(lambda: self.a._sget("ultron.enabled"), "1") == "0":
                state, reason = "limited", "Ultron ki van kapcsolva (Gépház → ultron.enabled)"
            elif up is not None:
                p = _safe(lambda: up.status().get("pending"), None)
                if p:
                    line = up.message(p)
                elif not _safe(lambda: up.configured(), False):
                    line = "Figyelek (Forge, mentés, lemez, napló). A távfrissítés nincs beállítva: Gépház → Frissítés."
                else:
                    line = "Figyelek; óránként megnézem, van-e új kiadás (telepíteni csak te tudsz)."
        elif ag.id == "jerome":
            jr = _safe(lambda: self.a.toolbox.jerome, None)
            if jr is not None:
                import os as _os
                import sys as _sys
                has_dir = _safe(lambda: _os.path.isdir(jr.music_dir()), False)
                n_radio = len(_safe(lambda: jr.radios(), []))
                if not _sys.platform.startswith("win"):
                    state, reason = "limited", "a lejátszás csak Windowson indítható"
                elif not has_dir and not n_radio:
                    state, reason = "limited", "nincs zenemappa és rádió (Gépház → jerome.music_dir, vagy „add hozzá a rádiót: …”)"
                else:
                    line = (f"{n_radio} rádió a listádon. " if n_radio else "") + "Mondd: „játssz valami nyugodtat”."
        elif ag.id == "fury":
            fu = _safe(lambda: self.a.toolbox.fury, None)
            if fu is None:
                state, reason = "limited", "a kapcsolat-tároló nincs bekötve"
            else:
                n = len(_safe(lambda: fu.contacts(), []))
                if n:
                    nd, nb = len(_safe(lambda: fu.due(), [])), len(_safe(lambda: fu.birthdays(14), []))
                    line = f"{n} kapcsolat" + (f", {nd} hívásra vár" if nd else "") + (f", {nb} születésnap 14 napon belül" if nb else "") + "."
        elif ag.id == "storm":
            sm = _safe(lambda: self.a.toolbox.storm, None)
            if sm is None:
                state, reason = "limited", "az időjárás-modul nincs bekötve"
            elif not sm.city():
                state, reason = "limited", "nincs beállított város (Gépház → weather.city)"
            elif not sm.allowed():
                state, reason = "limited", "offline mód: csak a tárolt adat (Gépház → world.offline)"
            else:
                t = _safe(lambda: sm.tile(), {}) or {}
                if t.get("ok"):
                    line = f"{t['place']}: {t['now']['temp']} °C, {t['now']['text']}."
        elif ag.id == "hercules":
            lf = _safe(lambda: self.a.toolbox.lifestyle, None)
            hs = _safe(lambda: lf.habits(), []) if lf else []
            if lf is None:
                state, reason = "limited", "a szokás- és naplótároló nincs bekötve"
            elif hs:
                line = f"{len(hs)} szokás, ma {sum(1 for h in hs if h['done_today'])} kész. Esti áttekintés csak kérésre."
        d.update(state=state, reason=reason, line=line)
        return d

    def tiles(self) -> list:
        f = self._facts()
        return [self.tile(a, f) for a in ROSTER]

    def summary(self) -> dict:
        t = self.tiles()
        act = [x for x in t if x["active"]]
        return {"active": len(act), "sleeping": len(t) - len(act), "ok": sum(1 for x in act if x["state"] == "ok"),
                "limited": sum(1 for x in act if x["state"] == "limited"),
                "error": sum(1 for x in act if x["state"] == "error")}

    # ---- Koordinátor (W2.13)
    def plan(self, text: str) -> dict:
        """Megmondja, melyik ügynök venné át a kérést és milyen kockázattal – NEM hajt végre semmit."""
        r = self.a.router.route(text)
        tool, ag, risk = r.name, "alfred", "read"
        if r.kind == "intent":
            ag = owner_of(r.name)
            t = self.a.toolbox.tools.get(r.name)
            risk = t.risk if t else "read"
        elif r.kind == "command":
            ag = "alfred"
        elif r.kind == "agent":
            ag = BY_ID[r.name].id if r.name in BY_ID else "alfred"
        else:
            tool = ""
        gate = risk in ("write", "destructive", "external")
        return {"kind": r.kind, "agent": ag, "agent_name": BY_ID[ag].team, "tool": tool, "risk": risk,
                "needs_approval": risk in ("destructive", "external"),
                "text": f"{BY_ID[ag].team} venné át" + (f" ({tool})" if tool else "") +
                        ("; jóváhagyást kérne." if risk in ("destructive", "external") else ".")}

    def handoffs(self, n: int = 12) -> list:
        """A legutóbbi átadások a nyomkövetési naplóból (ügynök, eszköz, siker, ms)."""
        out = []
        for t in self.a.store.traces(n):
            tools = [x.get("tool", "") for x in (t.get("tools") or [])]
            ag = owner_of(tools[0]) if tools else ("alfred" if t["kind"] in ("command", "chat") else
                                                  (t["name"] if t["name"] in BY_ID else "alfred"))
            out.append({"ts": t["ts"], "agent": ag, "kind": t["kind"], "tools": tools, "ok": bool(t["ok"]), "ms": t["ms"]})
        return out
