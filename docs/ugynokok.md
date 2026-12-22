# Ügynökök és eszközök

> Ezt a fájlt az `app/alfred/docgen.py` állítja elő a `roster.py` és a `tools.py` alapján – kézzel ne szerkeszd.
> Verzió: 10.00 · 38 ügynök (38 aktív) · 359 kiosztott eszköz.

Kockázati szintek: **olvas** – nem változtat semmit · **ír** – helyi adatot módosít · **külső** – a gépen kívülre szól · **pusztító** – töröl vagy felülír. A nem olvasó eszköz a jóváhagyó kapun megy át.

## Áttekintés

| Ügynök | Terület | Szerep | Eszközök | Állapot |
|---|---|---|---|---|
| [Alfréd](#alfred) | Alfréd | főszervező: útválasztás, beszélgetés, jóváhagyó kapu | 15 | aktív |
| [Friday](#friday) | Teendők | teendők, listák, napirend, esti zárás | 14 | aktív |
| [Chronos](#chronos) | Naptár | naptár, emlékeztető, időzítő, ütközés | 14 | aktív |
| [Gecko](#kassza) | Pénz | kiadás, havi összegzés, számlasor (bizonyosság, háromutas egyeztetés) – csak helyben, külső AI-nak soha; rögzítés jóváhagyással | 10 | aktív |
| [Pepper](#pepper) | Levelezés | Gmail: olvasás, fogalmazás, küldés CSAK jóváhagyással | 12 | aktív |
| [Dr. Strange](#archivum) | Tudástár | jegyzet, dokumentum, emlékezet, egységes keresés | 15 | aktív |
| [Rose](#rose) | Kutatás | offline (Kiwix) és online kutatás, jelentés forráslistával | 15 | aktív |
| [Vision](#sherlock) | Hírek | magyar hírek, portálok, követés | 13 | aktív |
| [Veronica](#szerkeszto) | Szövegek | átfogalmazás, rövidítés, emberibb magyar szöveg | 5 | aktív |
| [Oracle](#oracle) | Külső AI | külső AI-k hídja (csak kérésre), hálózat- és csatornaállapot | 5 | aktív |
| [Banner](#banner) | Rendszer | gép, modell, energia, mérés, vészleállítás | 11 | aktív |
| [Hulk](#hulk) | Karbantartás | offline-őr: mentés, diagnosztika (helyreállítás külön jóváhagyással) | 6 | aktív |
| [Stark](#stark) | Iroda | Word, Excel, PowerPoint, PDF – új fájlba, szerkesztés előnézettel és jóváhagyással | 15 | aktív |
| [Zeus](#zeus) | Ügyfelek | ügyfelek, árlista, ajánlat (összegek és ÁFA kódból) – helyben | 12 | aktív |
| [Athena](#athena) | Folyamatok | számla (kódos ellenőrzéssel), esedékesség, fájlrendezés, riport, láncok | 14 | aktív |
| [Hawkeye](#hawkeye) | Beszerzés | beszállítók, ajánlatkérés és -összevetés, megrendelés, visszaigazolás, beérkezések – helyben | 15 | aktív |
| [Rocket](#rocket) | Elemzések | költés beszállító/kategória szerint, árelőzmény, ABC-elemzés, megtakarítás – helyben | 9 | aktív |
| [Shuri](#shuri) | Angol | angol üzleti nyelv: kifejezések, levél-ellenőrzés, fordítás, szókártyák, kvíz | 6 | aktív |
| [Jarvis](#jarvis) | Gép | PC-vezérlés 1. szint: program/fájl megnyitása, fájlkeresés, hangerő, fényerő, képernyőkép | 9 | aktív |
| [Steve](#steve) | Kódolás | Python-szkript helyi kódmodellel: terv → kód → teszt; futtatás csak jóváhagyással | 14 | aktív |
| [Atlas](#atlas) | Trendek | követett témák említései a hírekben, heti trend-összefoglaló | 2 | aktív |
| [Spectre](#spectre) | Szerződések | beszállítói ÁSZF ellenőrzőlista: kiemel és kérdést javasol (nem jogi tanács) | 2 | aktív |
| [DocOps](#docops) | Dokumentumok | OCR, mezők, táblázat, besorolás, duplikátum, kitakarás, összevetés + tudástár-gyűjtemények forrásmegjelöléssel – helyben | 15 | aktív |
| [Sentinel](#sentinel) | Biztonság | szabályellenőrzés, titokkeresés, promptinjekció-szűrés, naplókeresés, homokozó – csak olvas | 7 | aktív |
| [Scout](#scout) | Webfelderítés | weboldal olvasása és adatkinyerés (Edge, külön profil), képernyőkép, változásfigyelés – csak https | 7 | aktív |
| [Forge](#forge) | Ütemezés | csak olvasó eszközök ütemezett futtatása, eredmény a Postaládába – írni, küldeni, törölni nem tud | 12 | aktív |
| [Ultron](#ultron) | Háttérmunkák | háttérfelügyelet szigorú engedélylistával: figyel, hibás feladatot egyszer újrafuttat, újraindexel, helyben ment, frissítést LETÖLT – telepíteni, törölni, küldeni nem tud | 6 | aktív |
| [Jerome](#jerome) | Zene | helyi zenefájlok (hangulat szerint is) és a saját rádiólistád – fiók és felhő nélkül | 12 | aktív |
| [Hercules](#hercules) | Életmód | szokások sorozattal, napló, hangulat – helyben; esti áttekintés csak kérésre | 15 | aktív |
| [Fury](#fury) | Kapcsolatok | kapcsolatok, kit kéne felhívni, születésnapok, ajándékötletek, tartozások – helyben; felvétel jóváhagyással, a tartozás pénzügyi adat | 15 | aktív |
| [Mímir](#mimir) | Tudástár | a nagy tudástár: link, videó, weboldal, kép, jegyzet → elemzés, kategória, címkék, visszakeresés – helyben (8.06) | 9 | aktív |
| [Storm](#storm) | Időjárás | időjárás most és 7 napra, levegő és pollen, figyelmeztetés (saját küszöbök), „mint tavaly”, mit vegyél fel – Open-Meteo, kulcs nélkül | 7 | aktív |
| [Herald](#herald) | Hang | beszédátírás (whisper.cpp) és felolvasás (Piper) – helyben, felhő nélkül | 3 | aktív |
| [Thor](#thor) | Ötletek | ötletnapló címkékkel, ötlet → teendő vagy tervvázlat; heti áttekintés csak kérésre | 10 | aktív |
| [Quicksilver](#quicksilver) | Levélfigyelő | új levelek 30 percenként (csendes órákban szünetel), sürgős és fontos levélnél Rád vár kártya – csak feladó és tárgy, a szöveget nem olvassa | 1 | aktív |
| [Falcon](#falcon) | Árfolyamfigyelő | MNB-árfolyam, figyelt devizák, 30 napos trend; küszöb fölötti napi változásnál Rád vár kártya | 4 | aktív |
| [Wong](#wong) | Naptár-szinkron | külső naptárak beolvasása 30 percenként, ütközésnél Rád vár kártya | 2 | aktív |
| [Ant-Man](#antman) | Beérkező-figyelő | figyelt számlamappa és számla-levélmappa 30 percenként; az új számla a számlasorba kerül, jóváhagyásra | 1 | aktív |

<a id="alfred"></a>

## Alfréd

főszervező: útválasztás, beszélgetés, jóváhagyó kapu

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `time.now` | olvas | aktuális dátum és idő |
| `trace.list` | olvas | az utolsó kérések nyomvonala: útvonal, eszközök, jóváhagyás, idő, modellhasználat (n?) |
| `metrics.show` | olvas | hatékonysági mérőszámok: késleltetés, modellhasználat, token/mp, jóváhagyások (days? 1–30) |
| `mode.set` | ír | válaszstílus: short = tömör, 2–3 mondatos válaszok; normal = részletes |
| `dev.add` | ír | fejlesztési igény rögzítése egy ügynökhöz (agent, text) |
| `dev.list` | olvas | fejlesztési igények listázása (agent?, status? open\|done\|all) |
| `dev.done` | ír | fejlesztési igény lezárása vagy újranyitása (id, state? done\|open) |
| `integ.status` | olvas | az integrációk állapota (levél, naptár, Todoist, Trello) |
| `taxid.check` | olvas | magyar / közösségi adószám formai ellenőrzése (ellenőrző számjegy, ÁFA-kód, területi kód) |
| `iban.check` | olvas | IBAN vagy magyar bankszámlaszám formai ellenőrzése |
| `incoterms.explain` | olvas | Incoterms® 2020 szokvány magyarázata (code: EXW, FCA, DAP, DDP, FOB, CIF …) |
| `decision.add` | ír | döntés rögzítése, amit nem kell újra megkérdezni (text, agent?) – jogot nem ad |
| `decision.list` | olvas | döntésnapló (query?) |
| `report.daily` | olvas | napi beszámoló: beszerzés, levéltémák, ki mit csinált, döntésre vár, napirend (szöveg + felolvasható változat) |
| `activity.today` | olvas | ki mit csinált: ügynökönkénti műveletek a nyomkövetésből (hours?=24) |

<a id="friday"></a>

## Friday – Teendők

teendők, listák, napirend, esti zárás

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `task.add` | ír | feladat létrehozása |
| `task.list` | olvas | feladatok listája |
| `task.done` | ír | feladat késznek jelölése |
| `task.cancel` | ír | feladat megszakítása |
| `brief.today` | olvas | napi lista: mai naptár, emlékeztetők, nyitott teendők |
| `brief.week` | olvas | heti terv: a következő 7 nap naptára, emlékeztetői, határidős teendői |
| `brief.morning` | olvas | reggeli összefoglaló most: mai lista (hétfőn heti terv), olvasatlan levelek, top 5 hír, rendszerállapot |
| `brief.evening` | olvas | esti zárás most: mi készült el, mi maradt nyitva, holnap, vállalás-javaslatok (csak javaslat) |
| `ext.tasks` | olvas | a Todoist/Trello feladatok |
| `ext.task_add` | külső | feladat felvétele Todoistba vagy Trellóba (title, service?, due?, list?) – jóváhagyással |
| `workday.calc` | olvas | munkanap-számítás magyar ünnepekkel (days: +/- munkanap, start?: dátum, alap: ma; end?: két dátum közötti munkanapok) |
| `flow.suggest` | olvas | tanuló láncjavaslatok: ismétlődő kérések, amikből lánc lehetne |
| `task.edit` | ír | teendő módosítása (id, title? új cím, due? határidő: ÉÉÉÉ-HH-NN / holnap / péntek) |
| `task.search` | olvas | keresés a teendők között – a lezártak is (query) |

<a id="chronos"></a>

## Chronos – Naptár

naptár, emlékeztető, időzítő, ütközés

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `calendar.add` | ír | naptáresemény felvétele |
| `calendar.list` | olvas | események a következő N napban vagy egy napon |
| `calendar.delete` | pusztító | naptáresemény törlése |
| `reminder.add` | ír | emlékeztető beállítása |
| `reminder.list` | olvas | emlékeztetők a következő N napban vagy egy napon |
| `reminder.delete` | pusztító | emlékeztető törlése |
| `digest.status` | olvas | a reggeli összefoglaló beállítása: be van-e kapcsolva, mikor jön, mikor futott utoljára |
| `digest.set` | ír | a reggeli összefoglaló be/kikapcsolása (enabled=1/0) és időpontja (at=ÓÓ:PP) |
| `ext.calendar` | olvas | a külső naptárak eseményei (days? alap 7) |
| `ext.event_add` | külső | esemény felvétele a CalDAV-naptárba (title, day, start, end) – jóváhagyással |
| `calendar.free` | olvas | szabad időpontok egy napon munkaidőben (day?, minutes? 30, part? delelott/delutan/…) |
| `calendar.book` | ír | időpont foglalása a naptárba ütközésvizsgálattal – mindig jóváhagyással, hangból csak koppintással (title, day, start, end? vagy minutes?) |
| `calendar.move` | ír | helyi naptáresemény áthelyezése másik időpontra (id, when) |
| `reminder.snooze` | ír | emlékeztető elhalasztása (id, minutes?=10 vagy when?: „holnap 9”) |

<a id="kassza"></a>

## Gecko – Pénz

kiadás, havi összegzés, számlasor (bizonyosság, háromutas egyeztetés) – csak helyben, külső AI-nak soha; rögzítés jóváhagyással

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `kassza.add` | ír | kiadás rögzítése (amount, category?, note?, day?) – pénzügyi művelet, jóváhagyással |
| `kassza.month` | olvas | havi kiadás-összesítő kategóriánként (month? ÉÉÉÉ-HH) – csak helyben |
| `invoice.queue` | olvas | számlasor: ellenőrzésre váró / jóváhagyott / elutasított számlák mezőnkénti bizonyossággal (status?) |
| `invoice.scan` | ír | a figyelt számlamappa és a számla-levélmappa átnézése – az újak az ellenőrzési sorba kerülnek |
| `invoice.enqueue` | ír | egy számlafájl az ellenőrzési sorba (path) |
| `invoice.approve` | ír | egy sorban álló számla jóváhagyása és nyilvántartásba vétele (id) |
| `invoice.reject` | ír | egy sorban álló számla elutasítása (id, note?) |
| `invoice.match` | olvas | háromutas egyeztetés: megrendelés ↔ visszaigazolás ↔ számla, eltérésnél reklamáció-piszkozat (id) |
| `budget.set` | ír | havi keret kategóriánként (category, amount; 0 = törlés) – csak helyben |
| `budget.status` | olvas | hol tart a havi keret, mennyi maradt (month? ÉÉÉÉ-HH) – csak helyben |

<a id="pepper"></a>

## Pepper – Levelezés

Gmail: olvasás, fogalmazás, küldés CSAK jóváhagyással

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `mail.list` | olvas | a postaláda legutóbbi levelei (n?, query? feladó/tárgy szűrő, unread=1: csak olvasatlan) |
| `mail.read` | olvas | egy levél elolvasása (ref: a lista sorszáma); nem jelöli olvasottnak |
| `mail.draft` | külső | levél mentése piszkozatnak a Gmailben (to, subject, body, attach?; jóváhagyás kell) |
| `mail.send` | külső | levél elküldése (to, subject, body, attach?; jóváhagyás kell, a teljes szöveg előtte kiírva) |
| `reply.prepare` | olvas | válasz-tervezet egy levélre (ref); a Gmail-piszkozat csak jóváhagyással készül |
| `mail.themes` | olvas | visszatérő témák a beérkezett levelekben (days?=7) |
| `mailmerge.prepare` | olvas | körlevél: címlista (xlsx/csv) + sablon ({Név} mezőkkel) → piszkozatok a küldési sorba; küldés egyenként, jóváhagyással (path, subject, body) |
| `mail.triage` | olvas | levél-triázs: sürgős / fontos / tájékoztató / mellőzhető – modell nélkül, feladó és tárgy alapján (n?=20, all?=1: az olvasottak is) |
| `mail.quiet` | ír | csendes órák megnézése/beállítása (on? be\|ki, start? ÓÓ:PP, end? ÓÓ:PP) – ekkor a külső értesítések várnak |
| `kb.mail_folder` | ír | IMAP-levélmappa figyelése egy tudástár-gyűjteménybe, csak olvasva (collection, folder, stop?) |
| `kb.mail_sync` | ír | a figyelt levélmappák új leveleinek betöltése a tudástárba most (collection?) |
| `mail.attachments` | ír | egy levél csatolmányainak mentése a Dokumentumok közé (ref: a lista sorszáma) – küldés nincs |

<a id="archivum"></a>

## Dr. Strange – Tudástár

jegyzet, dokumentum, emlékezet, egységes keresés

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `note.add` | ír | jegyzet mentése |
| `note.list` | olvas | legutóbbi jegyzetek |
| `note.search` | olvas | keresés a jegyzetekben |
| `note.delete` | pusztító | jegyzet törlése |
| `doc.list` | olvas | a dokumentum-mappa tartalma (query? névszűrő) |
| `doc.read` | olvas | dokumentum olvasása szövegként (name; summary=1: rövid összefoglaló) – txt, md, csv, json, html, docx, xlsx, pdf |
| `doc.check` | olvas | dokumentum szerkezeti ellenőrzése: típus, hash, makró/aktív elem, titok (nem vírusirtó) |
| `doc.import` | ír | fájl másolása a saját gépedről a dokumentum-mappába (path: teljes útvonal) |
| `doc.download` | külső | dokumentum letöltése linkről a dokumentum-mappába (url, name?; jóváhagyás kell) |
| `doc.delete` | pusztító | dokumentum törlése (a .kuka mappába kerül; jóváhagyás kell) |
| `doc.convert` | olvas | PDF/Word/Excel/PowerPoint/CSV átalakítása tiszta szöveggé és táblázattá (path) |
| `memory.remember` | ír | megjegyzés: rólam (alap), egy ügynöknek (agent) vagy döntésként (ns=decision) – text |
| `memory.review` | olvas | mit tud rólam az Alfréd és az ügynökök (days?, agent?) |
| `memory.export` | ír | emlékek exportja Markdownba (Obsidianban is megnyitható) – a pénzügyi rész nélkül |
| `vault.import` | ír | Obsidian-tár (mappa) betöltése a tudástárba: címkék, [[hivatkozások]], törött és árva jegyzetek – a tárat csak olvassa (path, collection?) |

<a id="rose"></a>

## Rose – Kutatás

offline (Kiwix) és online kutatás, jelentés forráslistával

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `rose.research` | olvas | offline kutatás a Kiwix tudásbázisban, jelentés blokkokban |
| `rose.research_online` | külső | online kutatás a Gemini-vel (jóváhagyás kell) |
| `rose.deep` | olvas | mély kutatás offline: alkérdések tervezése, Kiwix + saját dokumentumok, egyesített jelentés lefedettséggel |
| `rose.compare` | külső | termékek/szolgáltatások összehasonlítása online (items: „A\|B\|C”, criteria?; Gemini, jóváhagyás kell) |
| `rose.trend` | külső | trendfigyelő: mi történt az elmúlt 30 napban egy témában (Gemini, jóváhagyás kell) |
| `web.read` | külső | weboldal letöltése és olvasása tiszta szövegként (summary=1: rövid összefoglaló) |
| `nb.add` | ír | dokumentum hozzáadása egy forrásfüzethez (name, path) – a füzet magától létrejön |
| `nb.ask` | olvas | kérdés egy forrásfüzethez, forrásmegjelöléssel (name, question) |
| `nb.summary` | olvas | egy forrásfüzet összefoglalója (felolvasható) (name) |
| `nb.list` | olvas | forrásfüzetek listája |
| `research.start` | olvas | kutatás indítása: helyi források azonnal, kimenő lépések (Brave, link, külső AI) jóváhagyásra várnak (query, urls?, web? 1/0, oracle? 1/0) |
| `research.step` | külső | egy kutatási lépés végrehajtása (Brave-keresés / oldalletöltés / külső AI) – jóváhagyás kell (job, step) |
| `research.more` | olvas | új kutatási kör a lefedetlen részekre (legfeljebb 3 kör; a lépések jóváhagyásra várnak) (job) |
| `research.report` | ír | kutatási jelentés [n] hivatkozással, mondatonkénti ellenőrzéssel, ellentmondás-jelzéssel; MD + DOCX a Kimenet mappába (job) |
| `research.list` | olvas | kutatások listája, vagy egy kutatás állapota (job?) |

<a id="sherlock"></a>

## Vision – Hírek

magyar hírek, portálok, követés

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `news.top` | olvas | a legfontosabb magyar hírek (n?, portal?, query?) a már letöltött hírekből |
| `news.search` | olvas | keresés a letöltött magyar hírek között (query, n?) |
| `news.portals` | olvas | a top 25 magyar hírportál listája és csatornáik állapota |
| `news.status` | olvas | Sherlock állapota: csatornák, követés, utolsó frissítés |
| `news.refresh` | külső | hírek egyszeri frissítése az összes csatornából (jóváhagyás kell) |
| `news.follow` | külső | hírek folyamatos követése háttérben (minutes? 5–60; jóváhagyás kell) |
| `news.unfollow` | ír | a folyamatos hírkövetés leállítása |
| `news.add_feed` | külső | saját RSS/Atom csatorna felvétele (url, name?; jóváhagyás kell) |
| `news.brief` | olvas | a letöltött hírek összefoglalása témára, helyre vagy kategóriára (topic?, hours? 6\|24\|48\|72) |
| `news.world` | olvas | világhírek nemzetközi forrásokból (BBC, Guardian, DW …; n?, query?) – a már letöltöttekből |
| `rss.add` | külső | saját RSS/Atom csatorna az Olvasólistára (blog, szakmai oldal; url, name?; jóváhagyás kell) |
| `rss.list` | olvas | az Olvasólista: saját csatornák és a legújabb tételek (n?) – a már letöltöttekből |
| `rss.search` | olvas | keresés a saját csatornák tételei között (query, n?) |

<a id="szerkeszto"></a>

## Veronica – Szövegek

átfogalmazás, rövidítés, emberibb magyar szöveg

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `text.humanize` | olvas | szöveg emberibbé tétele: gépies fordulatok kiszedése, tartalom változatlan |
| `text.polish` | olvas | magyar szöveg csiszolása: udvarias üzleti (magázó) vagy baráti hang, angolos fordulatok, tipográfia (text, tone?) |
| `polish.measure` | ír | magyar szövegmérés: 10 feladat nyersen és csiszolva, hibaszám + Excel |
| `text.summarize` | olvas | szöveg összefoglalása megadott hosszra (text, words?=60) – az idegen szövegnek nincs eszköze |
| `text.check` | olvas | magyar helyesírás-ellenőrzés gyakori hibákra, javaslattal (text) – szabályalapú, modell nélkül |

<a id="oracle"></a>

## Oracle – Külső AI

külső AI-k hídja (csak kérésre), hálózat- és csatornaállapot

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `oracle.status` | olvas | internet és külső AI-k elérhetősége |
| `oracle.ask_claude` | külső | Claude megszólítása (kódírás, hibajavítás, architektúra) |
| `oracle.ask_chatgpt` | külső | ChatGPT megszólítása (szövegezés, fogalmazás) |
| `oracle.ask_gemini` | külső | Gemini megszólítása (friss webes tények, források) |
| `oracle.ask_nemotron` | külső | Nemotron megszólítása (általános kérdés, ingyenes felhős keret) |

<a id="banner"></a>

## Banner – Rendszer

gép, modell, energia, mérés, vészleállítás

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `banner.status` | olvas | CPU-hő, memória, betöltött modell, VRAM |
| `banner.stop` | ír | vészleállítás: a futó generálás megszakítása és a modell kiürítése |
| `banner.unload` | ír | a modell kiürítése a memóriából |
| `model.bench` | ír | a telepített helyi modellek mérése magyar feladatsoron (hibaszám + válaszidő); a legjobbat ajánlja |
| `measure.report` | olvas | a mérések összesítője: modellek, tudástár-minőség, hang, akku, saját használat napjai |
| `eval.run` | ír | Alfréd-mérleg: az aranykészlet lefuttatása (full?=1: a modelles csoportokkal, több perc) |
| `eval.report` | olvas | a mérleg utolsó eredménye: csoportok, öt mutató, visszaesés az előző verzióhoz képest |
| `eval.compare` | ír | két helyi modell összevetése az aranykészleten (a, b: modellnevek) |
| `eval.prompt_ab` | ír | rendszerprompt-összevetés: az alap és az új prompt válaszait a bíró vakon hasonlítja (prompt) |
| `eval.observe` | olvas | napi működés a naplóból: kérések, hibák, válaszidők, leggyakoribb eszközök (days?=7) |
| `uptime.watch` | ír | https-cím elérhetőségének figyelése (url, label?), stop=1: leállítás; url nélkül: az állapotlista |

<a id="hulk"></a>

## Hulk – Karbantartás

offline-őr: mentés, diagnosztika (helyreállítás külön jóváhagyással)

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `backup.now` | – | a teljes alkalmazás indításakor kötődik be |
| `backup.list` | – | a teljes alkalmazás indításakor kötődik be |
| `doctor.run` | – | a teljes alkalmazás indításakor kötődik be |
| `pkg.import` | ír | .alfred csomag telepítése ellenőrzéssel: hash, Sentinel, jóváhagyás (path) |
| `pkg.export` | ír | saját eszköz kiírása .alfred csomagba a Kimenet mappába (name) |
| `backup.verify` | – | a teljes alkalmazás indításakor kötődik be |

<a id="stark"></a>

## Stark – Iroda

Word, Excel, PowerPoint, PDF – új fájlba, szerkesztés előnézettel és jóváhagyással

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `doc.make` | ír | új Word-dokumentum szövegből (# cím, ## alcím, \| táblázat \|) a Kimenet mappába (title, content) |
| `doc.fill` | ír | DOCX sablon kitöltése ({{mező}}) új fájlba (template, fields: 'név=érték; …', name?) |
| `doc.edit` | ír | szöveg cseréje egy DOCX-ben – új fájlba, előnézettel és jóváhagyással (name, find, replace) |
| `sheet.update` | ír | egy cella értéke egy XLSX-ben – új fájlba, előnézettel és jóváhagyással (name, cell, value, sheet?) |
| `sheet.sort` | ír | XLSX munkalap rendezése egy oszlop szerint – új fájlba, jóváhagyással (name, column, desc?, sheet?) |
| `doc.pdf` | ír | PDF készítése DOCX-ből vagy XLSX-ből (Edge nyomtatás) a Kimenet mappába (name) |
| `deck.make` | ír | PowerPoint-diasor (title, slides: 'Cím: pont; pont \| Cím2: …') |
| `office.files` | olvas | a Kimenet és a Sablonok mappa tartalma |
| `meeting.minutes` | ír | jegyzőkönyv megbeszélés-jegyzetből (text, title?): összefoglaló, döntések, teendő-javaslatok, DOCX |
| `minutes.accept` | ír | a jegyzőkönyv teendő-javaslatainak felvétele teendőnek (which? sorszámok, üres = mind) |
| `pdf.table` | ír | táblázatok kinyerése PDF-ből (vagy Wordből) Excelbe a Kimenet mappába (path) |
| `pricelist.compare` | ír | két árlista összevetése tételenként (old, new: xlsx/csv/pdf) – % változás, Excel-jelentés |
| `excel.merge` | ír | több Excel/CSV összefűzése egy táblába (paths: fájlok ;-vel vagy egy mappa) |
| `xlsx.pivot` | ír | kimutatás (pivot) XLSX/CSV-ből új fájlba: csoportosítás és összeg/darab/átlag/min/max (name, group?, value?, agg?: összeg\|darab\|átlag\|min\|max, cols?, sheet?) |
| `xlsx.chart` | ír | diagram XLSX/CSV-ből új Excel-fájlba – oszlop, vonal vagy kör, szerkeszthető (name, label?, value?, kind?: oszlop\|vonal\|kör, sheet?) |

<a id="zeus"></a>

## Zeus – Ügyfelek

ügyfelek, árlista, ajánlat (összegek és ÁFA kódból) – helyben

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `client.add` | ír | új ügyfél felvétele (name, company?, email?, phone?, tax_id?, note?) |
| `client.list` | olvas | ügyfelek listája (query? szűrő) |
| `client.show` | olvas | egy ügyfél adatai, megjegyzései, ajánlatai (ref: név vagy #szám) |
| `client.note` | ír | megjegyzés hozzáadása egy ügyfélhez (ref, text) |
| `price.import` | ír | árlista betöltése xlsx/csv fájlból (path: teljes útvonal) |
| `price.list` | olvas | árlista (query? szűrő) |
| `quote.create` | ír | árajánlat-tervezet: összegek és ÁFA kódból, DOCX a Kimenet mappába (client, items: 'KÓD x2, …', valid_days?, note?) |
| `quote.list` | olvas | ajánlatok listája (client? szűrő) |
| `inquiry.scan` | olvas | olvasatlan levelek osztályozása, sürgős és ügyfél elöl (n?) |
| `inquiry.classify` | olvas | egy levél osztályozása (kategória, sürgős, ügyfél) – karantén-hívással (ref) |
| `quote.status` | ír | ajánlat állapota: tervezet / elküldve / elfogadva / elutasítva / lejárt (number, status) |
| `quote.followup` | olvas | elküldött, válasz nélküli ajánlatok utánkövetésre (days?=7) |

<a id="athena"></a>

## Athena – Folyamatok

számla (kódos ellenőrzéssel), esedékesség, fájlrendezés, riport, láncok

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `invoice.check` | olvas | számla beolvasása és ellenőrzése kódból (path): összegek, adószám, bankszámla, határidő |
| `invoice.register` | ír | számla nyilvántartásba vétele + esedékességi emlékeztető (path, expense?=1: kiadásként is) |
| `invoice.list` | olvas | a számlák listája (status? nyitott/fizetve) |
| `invoice.paid` | ír | számla fizetettnek jelölése (id) – pénzügyi művelet |
| `invoice.due` | olvas | 3 napon belül esedékes és késedelmes számlák (összeg nélkül) |
| `files.allow` | ír | mappa engedélyezése fájlrendezéshez (path) – csak az alkalmazásból |
| `files.rules` | olvas | a fájlrendezési szabályok és engedélyezett mappák |
| `files.rule_add` | ír | fájlrendezési szabály (folder, pattern pl. *.pdf, target almappa, auto?=1 önműködő) |
| `files.plan` | olvas | javaslat: mely fájlok hova kerülnének a szabályok szerint (folder?) |
| `files.apply` | ír | a javasolt áthelyezés végrehajtása (folder?) – jóváhagyással, visszavonható |
| `files.undo` | ír | egy fájlrendezési futás visszavonása (run) – 30 napig |
| `files.log` | olvas | az elmúlt 30 nap fájlrendezési futásai |
| `report.weekly` | ír | heti riport XLSX + DOCX (pdf=1: PDF is) a Kimenet mappába (teendők, ajánlatok, számlák, kiadások) – modell nélkül |
| `invoice.export` | ír | havi számlacsomag a könyvelőnek: CSV + számlafájlok egy mappába a Kimenetben (month? ÉÉÉÉ-HH) – küldés nélkül |

<a id="hawkeye"></a>

## Hawkeye – Beszerzés

beszállítók, ajánlatkérés és -összevetés, megrendelés, visszaigazolás, beérkezések – helyben

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `supplier.add` | ír | új beszállító (name, email?, lang?: hu/en, currency?, lead_days?: munkanap, phone?, tax_id?, note?) |
| `supplier.list` | olvas | beszállítók listája (query?) |
| `order.add` | ír | beszerzési rendelés rögzítése (supplier, items: „tétel 500 db 12 Ft; …”, due?, currency?, number?) |
| `order.list` | olvas | rendelések (filter?: nyitott \| késik \| héten \| beérkezett \| mind \| beszállítónév) |
| `order.update` | ír | rendelés módosítása (order, status?: visszaigazolva/beérkezett/lezárva/törölve, due?, note?) |
| `order.import` | ír | rendelések betöltése saját Excel/CSV táblázatból (path) – fejléc alapján |
| `order.remind` | ír | emlékeztető a rendelés várt érkezése előtt (order, days_before?=2) |
| `rfq.draft` | ír | ajánlatkérő levelek több beszállítónak (item, suppliers, qty?, due?, lang?: hu/en) – küldés külön, jóváhagyással |
| `offer.add` | ír | beérkezett ajánlat rögzítése szövegből vagy fájlból (supplier, text? \| path?, rfq?) |
| `offer.compare` | ír | ajánlatok összevetése: ár (MNB-n Ft-ra), határidő, fizetés, javaslat + Excel (rfq?) |
| `po.create` | ír | megrendelés készítése DOCX/PDF-ben és rögzítése (supplier, items, due?, lang?, currency?) |
| `po.confirm_check` | ír | rendelés-visszaigazolás egyeztetése a megrendeléssel (order, path? \| text?) – eltérések + válaszlevél |
| `letter.supplier` | olvas | beszállítói levél (kind: késés \| kedvezmény; order?, supplier?, days?, reason?, item?, qty?, lang?) |
| `status.report` | olvas | beszerzési státuszösszesítő: érkezett, késik, héten jön, teendők (days?=7, path?: Excel betöltése előbb) |
| `shipdoc.fill` | ír | szállítólevél / rakodási lista / CMR-adatlap a rendelésből (order, kind?, lang?) |

<a id="rocket"></a>

## Rocket – Elemzések

költés beszállító/kategória szerint, árelőzmény, ABC-elemzés, megtakarítás – helyben

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `spend.by` | olvas | költéselemzés beszállító és kategória szerint (period?: „az elmúlt negyedévben”, „idén” …; by?: beszállító/kategória) |
| `price.history` | olvas | egy tétel árelőzménye a rendelésekből (item) |
| `abc.analysis` | olvas | ABC-elemzés a beszállítókról (period?) |
| `savings.report` | olvas | megtakarítás-kimutatás az előző vételárakhoz képest (period?) |
| `fx.rate` | olvas | MNB hivatalos árfolyam (currency: EUR/USD/…, day?: ÉÉÉÉ-HH-NN vagy „30 napja”) |
| `fx.convert` | olvas | pénznem-átváltás MNB-árfolyamon (amount, frm, to?=HUF, day?) – 30 napos összevetéssel |
| `vat.calc` | olvas | ÁFA-számítás: nettó→bruttó vagy gross=1 esetén bruttó→nettó (amount, rate?=27) |
| `unit.convert` | olvas | mértékegység-váltás (value, frm, to): tömeg, hossz, térfogat, terület, darab |
| `spend.trend` | olvas | költés havonta, legfeljebb 24 hónapra (by?: kategória/beszállító, months?=12) |

<a id="shuri"></a>

## Shuri – Angol

angol üzleti nyelv: kifejezések, levél-ellenőrzés, fordítás, szókártyák, kvíz

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `phrase.suggest` | olvas | udvarias angol üzleti mondat három hangnemben (what: helyzet, pl. határidő-módosítás) |
| `english.check` | olvas | angol levél ellenőrzése: tipikus hibák + javított változat (text) |
| `english.translate` | olvas | magyar szöveg fordítása angol üzleti hangnemre (text) – helyi modellel |
| `vocab.add` | ír | szókártya felvétele (term, meaning) |
| `vocab.card` | ír | szókártyák a saját angol leveleidből (days?=7, text?) |
| `vocab.quiz` | olvas | angol szókártya-kvíz (n?=5) |

<a id="jarvis"></a>

## Jarvis – Gép

PC-vezérlés 1. szint: program/fájl megnyitása, fájlkeresés, hangerő, fényerő, képernyőkép

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `app.open` | ír | program megnyitása (Excel, Word, Outlook, Edge … vagy a Start menüből) vagy dokumentum megnyitása (what) |
| `file.find` | olvas | fájl keresése a felhasználói mappákban (name), open_folder=1: az első találat mappájának megnyitása |
| `sys.volume` | ír | hangerő: action fel/le/némít, vagy level 0–100 |
| `sys.brightness` | ír | képernyő-fényerő (level 5–100) |
| `screen.shot` | ír | képernyőkép a Letöltések mappába |
| `screen.ask` | olvas | mi van a képernyőn: képernyőkép + kérdés a helyi képmodellnek, a kép utána törlődik (question?) |
| `vision.describe` | olvas | kép leírása vagy kérdés egy képről helyi képmodellel (path, question?) |
| `home.state` | olvas | Home Assistant állapot a helyi hálózatról, csak olvasva – egy entitás vagy a figyelt lista (entity?) |
| `sys.battery` | olvas | akkuállapot és becsült üzemidő |

<a id="steve"></a>

## Steve – Kódolás

Python-szkript helyi kódmodellel: terv → kód → teszt; futtatás csak jóváhagyással

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `code.write` | ír | Python-szkript írása helyi kódmodellel: terv + kód + teszt (task) – nem futtat |
| `code.run` | ír | szkript futtatása korlátozott környezetben (name?: alapból a legutóbbi) – mindig jóváhagyással |
| `code.explain` | olvas | hibaüzenet vagy kód magyarázata és javítási javaslat (text) |
| `code.list` | olvas | Steve szkriptjei és a saját eszközök |
| `code.tool_add` | ír | szkript bekötése saját eszközként (name, script, description?) – jóváhagyással |
| `tool.make` | ír | saját eszköz egy mondatból: Steve megírja, Sentinel ellenőrzi, jóváhagyással bekötöm (name, task) |
| `tool.from_flow` | ír | meglévő lánc saját eszközként, rövid néven (name, flow) |
| `tool.run` | ír | saját eszköz futtatása homokozóban (name) – mindig jóváhagyással |
| `tool.list` | olvas | saját eszközök (szkriptek és lánc-eszközök) |
| `code.symbols` | olvas | függvények, osztályok, konstansok listája egy forrásfájlban vagy mappában (path?: alapból Steve mappája) – csak olvas |
| `code.refs` | olvas | egy azonosító összes előfordulása a kódban, a definícióval (name, path?) – csak olvas |
| `site.make` | ír | egyoldalas weboldal (HTML) a megadott adatokból a Kimenet mappába – modell és feltöltés nélkül (spec) |
| `dev.task` | ír | fejlesztési feladat Steve-nek (hangból is): igény + feladatlap a Claude Code-nak (text) |
| `dev.publish` | külső | Steve-feladat kiküldése GitHub-issue-ként a nyilvános repóba (id) – mindig jóváhagyással |

<a id="atlas"></a>

## Atlas – Trendek

követett témák említései a hírekben, heti trend-összefoglaló

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `trend.topics` | ír | követett trend-témák (action: list \| add \| remove, topic?) |
| `trend.digest` | olvas | heti trend-összefoglaló a követett témákról a hírekből (topics?: új témák vesszővel, days?=7) |

<a id="spectre"></a>

## Spectre – Szerződések

beszállítói ÁSZF ellenőrzőlista: kiemel és kérdést javasol (nem jogi tanács)

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `asf.check` | olvas | beszállítói ÁSZF átnézése ellenőrzőlistával (path? \| text?) – kiemel és kérdést javasol, nem jogi tanács |
| `asf.compare` | olvas | két ÁSZF / szerződésváltozat eltérései (old_path/new_path vagy old_text/new_text) – nem jogi tanács |

<a id="docops"></a>

## DocOps – Dokumentumok

OCR, mezők, táblázat, besorolás, duplikátum, kitakarás, összevetés + tudástár-gyűjtemények forrásmegjelöléssel – helyben

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `doc.ocr` | olvas | szövegfelismerés képről vagy szkennelt PDF-ről – Windows OCR, Tesseract tartalékkal, helyben (path? – üresen: állapot, lang?: hu) |
| `doc.extract_fields` | olvas | mezők kinyerése dokumentumból: adószám, IBAN, dátumok, összegek, bizonylatszám, cég (path? \| text?, fields?) |
| `doc.table_extract` | olvas | táblázatok megmutatása egy dokumentumból (path) |
| `doc.classify` | olvas | dokumentum besorolása: számla, szállítólevél, megrendelés, ajánlat, szerződés, szabvány … (path? \| text?) |
| `doc.dedupe` | olvas | duplikált és szinte azonos dokumentumok keresése egy mappában – nem töröl (folder) |
| `doc.redact` | ír | személyes/érzékeny adatok kitakarása egy MÁSOLATBAN a Kimenet mappába, előnézettel (path, words?: nevek ;-vel) |
| `doc.index` | ír | egy mappa betöltése tudástár-gyűjteménybe és figyelése (collection, folder, agent?) |
| `doc.compare` | olvas | két dokumentumverzió összevetése: módosult, új és kikerült részek, számváltozások kiemelve (old, new) |
| `kb.ingest` | ír | dokumentum betöltése egy tudástár-gyűjteménybe (collection, path, agent?: felelős ügynök) – a gyűjtemény magától létrejön |
| `kb.search` | olvas | kulcsszavas keresés a tudástárban (question, collection?) |
| `kb.hybrid_search` | olvas | hibrid (kulcsszavas + szemantikus) keresés a tudástárban (question, collection?) |
| `kb.cite` | olvas | válasz a tudástárból forrásmegjelöléssel – fájl és oldal (question, collection?, agent?) |
| `kb.reindex` | ír | tudástár újraindexelése: figyelt mappák változásai, hiányzó szemantikus index (collection?) |
| `kb.source_audit` | olvas | a tudástár forrásainak ellenőrzése: gyűjtemények, hiányzó/változott/duplikált fájlok (collection?) |
| `kb.correct` | ír | javítás megjegyzése: erre a kérdésre ez a helyes válasz (question, answer) |

<a id="sentinel"></a>

## Sentinel – Biztonság

szabályellenőrzés, titokkeresés, promptinjekció-szűrés, naplókeresés, homokozó – csak olvas

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `security.policy_check` | olvas | egy eszköz biztonsági szabályai: kockázat, jóváhagyási szint, hang/Telegram korlát, felelős (tool) |
| `security.secret_scan` | olvas | titok (kulcs, token, jelszó) keresése szövegben, fájlban vagy mappában – az értéket nem írja ki (text? \| path? \| folder?) |
| `security.prompt_scan` | olvas | promptinjekciós minták keresése idegen szövegben vagy fájlban (text? \| path?) |
| `security.audit_search` | olvas | keresés a naplóban (esemény- és kérésnapló) + a hash-lánc épsége (query?, n?) |
| `security.sandbox_status` | olvas | Steve kódfuttató homokozójának állapota és korlátai |
| `kb.quality` | olvas | a tudástár magyar kérdés-válasz minőségének mérése a javításaid alapján (collection?) |
| `security.report` | olvas | biztonsági összefoglaló: jóváhagyások, elutasítások, biztonsági események, napló épsége (days?=7) |

<a id="scout"></a>

## Scout – Webfelderítés

weboldal olvasása és adatkinyerés (Edge, külön profil), képernyőkép, változásfigyelés – csak https

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `browser.open` | ír | weboldal megnyitása a saját böngésződben (csak https, publikus oldal) (url) |
| `browser.read` | olvas | weboldal szövegének elolvasása; js=1: JavaScriptes oldal Edge-dzsel, külön profillal (url, js?) |
| `browser.extract` | olvas | adatok kinyerése weboldalról: táblázat, ár, elérhetőség, címsor, link (url, what?, js?) |
| `browser.screenshot` | ír | képernyőkép egy weboldalról a Kimenet mappába (Edge, külön profil) (url) |
| `browser.monitor` | ír | weboldal változásfigyelése (url, label?), stop=1: leállítás; url nélkül: a figyelt oldalak |
| `kb.save_web` | ír | weboldal szövegének mentése egy tudástár-gyűjteménybe, injekciószűréssel (url, collection) |
| `page.snapshot` | ír | weboldal szöveges pillanatképe Markdownként a Kimenet mappába, összevetve az előzővel (url) – csak https |

<a id="forge"></a>

## Forge – Ütemezés

csak olvasó eszközök ütemezett futtatása, eredmény a Postaládába – írni, küldeni, törölni nem tud

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `forge.add` | ír | csak olvasó eszköz ütemezése (name, tool, schedule: „naponta 7:30” / „hétköznap 8:00” / „hetente hétfő 8:00” / „óránként”, args?) |
| `forge.list` | olvas | ütemezett feladatok listája |
| `forge.run` | olvas | ütemezett feladat futtatása most (name) |
| `forge.pause` | ír | ütemezett feladat szüneteltetése (name) |
| `forge.resume` | ír | szüneteltetett feladat folytatása (name) |
| `forge.delete` | pusztító | ütemezett feladat törlése (name) |
| `forge.history` | olvas | ütemezett futások előzménye (name?, n?) |
| `job.from_sentence` | ír | ismétlődő, csak olvasó feladat egy mondatból (text: „minden reggel 7:30-kor nézd meg a híreket”) – jóváhagyással |
| `job.board` | olvas | feladattábla: Ütemezve / Fut / Jóváhagyásra vár / Kész (24 óra) |
| `watch.status` | olvas | a négy figyelő (Quicksilver, Falcon, Wong, Ant-Man) állapota egy listában |
| `flow.list` | olvas | a láncok (beépített és saját) és a legutóbbi futások |
| `flow.run` | olvas | lánc indítása név szerint (name); minden lépés a jóváhagyási kapun megy át, jóváhagyásnál megáll |

<a id="ultron"></a>

## Ultron – Háttérmunkák

háttérfelügyelet szigorú engedélylistával: figyel, hibás feladatot egyszer újrafuttat, újraindexel, helyben ment, frissítést LETÖLT – telepíteni, törölni, küldeni nem tud

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `ultron.status` | olvas | Ultron háttérfelügyelet: Forge, mentés, lemez, napló, frissítés állapota |
| `ultron.update_status` | olvas | távfrissítés állapota: futó és várakozó verzió |
| `ultron.update_check` | ír | újabb kiadás keresése és letöltése (telepíteni nem telepít) |
| `ultron.rerun` | ír | hibás ütemezett feladat egyszeri újrafuttatása (name) |
| `ultron.backup` | ír | helyi adatbázis-mentés most |
| `ultron.usb_backup` | ír | titkosított mentés a kijelölt pendrive-ra (drive?) |

<a id="jerome"></a>

## Jerome – Zene

helyi zenefájlok (hangulat szerint is) és a saját rádiólistád – fiók és felhő nélkül

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `music.play` | ír | helyi zene lejátszása (query?: előadó/cím/mappa, mood?: nyugodt/vidám/fókusz/edzés/romantikus) |
| `music.pause` | ír | zene szüneteltetése / folytatása |
| `music.next` | ír | következő szám |
| `music.prev` | ír | előző szám a lejátszásban |
| `music.stop` | ír | zene leállítása |
| `music.moods` | olvas | a zenemappa áttekintése hangulatok szerint |
| `radio.list` | olvas | a saját rádiólistád |
| `radio.play` | ír | rádió indítása a listádról (name) |
| `radio.add` | ír | rádió felvétele a listára (name, url: https) |
| `radio.remove` | pusztító | rádió levétele a listáról (name) |
| `music.search` | olvas | keresés a helyi zenék között lejátszás nélkül (query, n?) |
| `playlist.make` | ír | lejátszási lista helyi zenékből (name, query? előadó/cím, mood?) |

<a id="hercules"></a>

## Hercules – Életmód

szokások sorozattal, napló, hangulat – helyben; esti áttekintés csak kérésre

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `habit.add` | ír | új szokás felvétele (name, per_week? 1–7, alap: naponta) |
| `habit.check` | ír | szokás kipipálása (name, day?: ma/tegnap/ÉÉÉÉ-HH-NN) |
| `habit.uncheck` | ír | szokás pipájának visszavonása (name, day?) |
| `habit.list` | olvas | szokások mai állapota és sorozata |
| `habit.archive` | ír | szokás archiválása (name; a pipák megmaradnak) |
| `journal.add` | ír | naplóbejegyzés (text, day?: ma/tegnap/ÉÉÉÉ-HH-NN) |
| `journal.search` | olvas | keresés a naplóban (query, n?) |
| `journal.recent` | olvas | legutóbbi naplóbejegyzések (n?) |
| `journal.onthisday` | olvas | naplóbejegyzések a korábbi évek ugyanezen napjáról (day?) |
| `mood.log` | ír | hangulat rögzítése (score 1–5, note?) |
| `mood.week` | olvas | hangulat az elmúlt 7 napban |
| `checkin.evening` | olvas | esti áttekintés – csak kérésre (szokások, napló, hangulat ma) |
| `habit.stats` | olvas | szokás-kimutatás: teljesítés % és leghosszabb sorozat (name?, days?=30) |
| `goal.add` | ír | cél felvétele (title, due? határidő, habit? kapcsolódó szokás) |
| `goal.list` | olvas | nyitott célok és haladás (határidő, kapcsolódó szokás sorozata) |

<a id="fury"></a>

## Fury – Kapcsolatok

kapcsolatok, kit kéne felhívni, születésnapok, ajándékötletek, tartozások – helyben; felvétel jóváhagyással, a tartozás pénzügyi adat

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `contact.add` | ír | kapcsolat felvétele (name, relation?, birthday?, every?: pl. havonta) – jóváhagyással |
| `contact.find` | olvas | keresés a kapcsolatok között (query?; üresen mind) |
| `contact.note` | ír | jegyzet egy kapcsolathoz (name, text) |
| `contact.timeline` | olvas | egy kapcsolat adatlapja és idővonala (name) |
| `contact.due` | olvas | kit kéne felhívni + közelgő születésnapok |
| `contact.contacted` | ír | rögzíti, hogy ma beszéltetek (name, how?) |
| `contact.remind` | ír | milyen gyakran jelentkezz egy ismerősnél (name, every: hetente/havonta/…/0) |
| `contact.merge` | pusztító | két kapcsolat összevonása (keep, drop) – a drop törlődik |
| `birthday.set` | ír | születésnap feljegyzése (name, date: május 3 / 05-03 / 1990-05-03) – jóváhagyással |
| `birthday.upcoming` | olvas | közelgő születésnapok (days? alap 30) |
| `gift.idea` | ír | ajándékötlet feljegyzése (name, idea) |
| `gift.list` | olvas | ajándékötletek (name?) |
| `debt.note` | ír | tartozás rögzítése (name, amount Ft, direction: owe_me\|i_owe, note?) – pénzügyi, jóváhagyással |
| `debt.list` | olvas | nyitott tartozások (name?) – pénzügyi adat, csak helyben |
| `debt.settle` | ír | egy kapcsolat nyitott tartozásainak rendezése (name) – pénzügyi, jóváhagyással |

<a id="mimir"></a>

## Mímir – Tudástár

a nagy tudástár: link, videó, weboldal, kép, jegyzet → elemzés, kategória, címkék, visszakeresés – helyben (8.06)

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `mimir.add_url` | külső | link (weboldal vagy videó) a tudástárba: letöltés, elemzés, csoportosítás (url, note?) |
| `mimir.add_note` | ír | jegyzet vagy bemásolt szöveg a tudástárba, elemzéssel (text, title?) |
| `mimir.add_image` | ír | kép a gépről a tudástárba: helyi képmodell írja le (path, note?) |
| `mimir.search` | olvas | keresés a tudástárban (query, n?) |
| `mimir.list` | olvas | a tudástár legutóbbi bejegyzései, kategória szerint is (category?, n?) |
| `mimir.show` | olvas | egy tudástár-bejegyzés részletei (id) |
| `mimir.categories` | olvas | a tudástár kategóriái és darabszámuk |
| `mimir.delete` | pusztító | tudástár-bejegyzés törlése (id) – jóváhagyással |
| `mimir.related` | olvas | kapcsolódó tételek a nagy tudástárban egy tételhez (id, n?) |

<a id="storm"></a>

## Storm – Időjárás

időjárás most és 7 napra, levegő és pollen, figyelmeztetés (saját küszöbök), „mint tavaly”, mit vegyél fel – Open-Meteo, kulcs nélkül

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `weather.now` | olvas | időjárás most (place?: alapból a beállított város) |
| `weather.forecast` | olvas | előrejelzés 7 napra (place?, when?: ma/holnap/hétvége/1–7) |
| `weather.air` | olvas | levegőminőség és pollen (place?) |
| `weather.alerts` | olvas | figyelmeztetés az előrejelzésből saját küszöbökkel – nem hivatalos (place?) |
| `weather.history` | olvas | múltbeli nap időjárása (date?: ÉÉÉÉ-HH-NN, alap: tavaly ma; place?) |
| `weather.outfit` | olvas | öltözködési tanács az előrejelzésből (when?: ma/holnap, place?) |
| `weather.plan` | olvas | melyik nap a legjobb egy szabadtéri programra a következő 7-ből (activity?, place?) |

<a id="herald"></a>

## Herald – Hang

beszédátírás (whisper.cpp) és felolvasás (Piper) – helyben, felhő nélkül

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `voice.status` | olvas | a hang állapota: beszédfelismerés (whisper.cpp) és felolvasás (Piper) telepítve van-e |
| `voice.transcribe` | ír | hangfájl átírása szöveggé helyben (whisper.cpp), jegyzetbe (path) |
| `voice.speak` | ír | szöveg felolvasása hangfájlba (Piper), a Kimenet mappába (text, name?) |

<a id="thor"></a>

## Thor – Ötletek

ötletnapló címkékkel, ötlet → teendő vagy tervvázlat; heti áttekintés csak kérésre

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `idea.add` | ír | ötlet rögzítése az ötletnaplóba (text, #címkék a szövegben, tags?) |
| `idea.list` | olvas | nyitott ötletek listája (tag?, status?: új/vizsgálom/terv/teendő/kész/elvetve) |
| `idea.show` | olvas | egy ötlet részletei: jegyzetek, terv, teendő (id) |
| `idea.search` | olvas | keresés az ötletek között (query) |
| `idea.tag` | ír | címkék hozzáadása egy ötlethez (id, tags) |
| `idea.note` | ír | jegyzet hozzáfűzése egy ötlethez (id, text) |
| `idea.status` | ír | ötlet állapota (id, status: új/vizsgálom/terv/teendő/kész/elvetve) |
| `idea.to_task` | ír | ötletből teendő a Friday-listán (id) |
| `idea.to_plan` | ír | ötletből tervvázlat (cél, első lépés, erőforrás, kockázat, mérés, határidő) (id) |
| `idea.review` | olvas | heti ötlet-áttekintés – csak kérésre |

<a id="quicksilver"></a>

## Quicksilver – Levélfigyelő

új levelek 30 percenként (csendes órákban szünetel), sürgős és fontos levélnél Rád vár kártya – csak feladó és tárgy, a szöveget nem olvassa

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `watch.mail` | olvas | Quicksilver levélfigyelő: állapot és legutóbbi eredmény (now?=1: futtasd most) – csak feladó és tárgy |

<a id="falcon"></a>

## Falcon – Árfolyamfigyelő

MNB-árfolyam, figyelt devizák, 30 napos trend; küszöb fölötti napi változásnál Rád vár kártya

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `watch.fx` | olvas | Falcon árfolyamfigyelő (MNB): állapot, legutóbbi árfolyamok, küszöb (now?=1: futtasd most) |
| `fx.history` | olvas | MNB-árfolyam alakulása (currency: EUR/USD/…, days?=30): első/utolsó, változás %, min/max – 7.0 |
| `market.watch` | ír | piaci figyelőlista (action? add\|remove\|list, symbol? pl. BTC, OTP, aapl.us) – helyben |
| `market.quote` | olvas | nyilvános tőzsdei/kripto ár (symbol? – üresen a figyelőlista); csak a jelet küldi ki |

<a id="wong"></a>

## Wong – Naptár-szinkron

külső naptárak beolvasása 30 percenként, ütközésnél Rád vár kártya

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `watch.calendar` | olvas | Wong naptár-szinkron: külső naptárak beolvasása, ütközések (now?=1: futtasd most) |
| `cal.conflicts` | olvas | naptár-ütközések a következő napokban – helyi naptár, Tervező, külső iCal és Google Naptár együtt (days? 7) |

<a id="antman"></a>

## Ant-Man – Beérkező-figyelő

figyelt számlamappa és számla-levélmappa 30 percenként; az új számla a számlasorba kerül, jóváhagyásra

| Eszköz | Kockázat | Mit csinál |
|---|---|---|
| `watch.inbox` | olvas | Ant-Man beérkező-figyelő: figyelt számlamappa és számla-levélmappa (now?=1: futtasd most) |
