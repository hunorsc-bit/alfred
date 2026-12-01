# Alfréd – jogosultság-mátrix (A40, W1.11)

Szintek: **1 önálló** (végrehajtja, naplózza) · **2 értesít** (végrehajtja, a Postaládába jelzi) · **3 jóváhagyás** (csak kifejezett, egyszer használható jóváhagyással) · **tiltva**.
A pusztító, külső és pénzügyi eszköz mindig 3 (szabállyal csak tiltható). Hangból és Telegramról pusztító művelet soha. Idegen tartalom után az írás jóváhagyást kér, ügynök-ciklusban eszköz sem hívható (A21).

| Eszköz | Leírás | Kockázat | Alap | Szabály | Érvényes |
|---|---|---|---|---|---|
| `backup.list` | a meglévő mentések listája | read | 1 önálló | – | **önálló** |
| `backup.now` | konzisztens adatbázis-mentés most (helyi, az utolsó 7 marad) | write | 2 értesít | – | **értesít** |
| `banner.status` | CPU-hő, memória, betöltött modell, VRAM | read | 1 önálló | – | **önálló** |
| `banner.stop` | vészleállítás: a futó generálás megszakítása és a modell kiürítése | write | 1 önálló | – | **önálló** |
| `banner.unload` | a modell kiürítése a memóriából | write | 2 értesít | – | **értesít** |
| `brief.evening` | esti zárás most: mi készült el, mi maradt nyitva, holnap, vállalás-javaslatok (csak javaslat) | read | 1 önálló | – | **önálló** |
| `brief.morning` | reggeli összefoglaló most: mai lista (hétfőn heti terv), olvasatlan levelek, top 5 hír, rendszerállapot | read | 1 önálló | – | **önálló** |
| `brief.today` | napi lista: mai naptár, emlékeztetők, nyitott teendők | read | 1 önálló | – | **önálló** |
| `brief.week` | heti terv: a következő 7 nap naptára, emlékeztetői, határidős teendői | read | 1 önálló | – | **önálló** |
| `calendar.add` | naptáresemény felvétele | write | 2 értesít | – | **értesít** |
| `calendar.delete` | naptáresemény törlése | destructive | 3 jóváhagyás | – | **jóváhagyás** |
| `calendar.list` | események a következő N napban vagy egy napon | read | 1 önálló | – | **önálló** |
| `client.add` | új ügyfél felvétele (name, company?, email?, phone?, tax_id?, note?) | write | 2 értesít | – | **értesít** |
| `client.list` | ügyfelek listája (query? szűrő) | read | 1 önálló | – | **önálló** |
| `client.note` | megjegyzés hozzáadása egy ügyfélhez (ref, text) | write | 2 értesít | – | **értesít** |
| `client.show` | egy ügyfél adatai, megjegyzései, ajánlatai (ref: név vagy #szám) | read | 1 önálló | – | **önálló** |
| `deck.make` | PowerPoint-diasor (title, slides: 'Cím: pont; pont | Cím2: …') | write | 2 értesít | – | **értesít** |
| `dev.add` | fejlesztési igény rögzítése egy ügynökhöz (agent, text) | write | 2 értesít | – | **értesít** |
| `dev.done` | fejlesztési igény lezárása vagy újranyitása (id, state? done|open) | write | 2 értesít | – | **értesít** |
| `dev.list` | fejlesztési igények listázása (agent?, status? open|done|all) | read | 1 önálló | – | **önálló** |
| `digest.set` | a reggeli összefoglaló be/kikapcsolása (enabled=1/0) és időpontja (at=ÓÓ:PP) | write | 2 értesít | – | **értesít** |
| `digest.status` | a reggeli összefoglaló beállítása: be van-e kapcsolva, mikor jön, mikor futott utoljára | read | 1 önálló | – | **önálló** |
| `doc.check` | dokumentum szerkezeti ellenőrzése: típus, hash, makró/aktív elem, titok (nem vírusirtó) | read | 1 önálló | – | **önálló** |
| `doc.delete` | dokumentum törlése (a .kuka mappába kerül; jóváhagyás kell) | destructive | 3 jóváhagyás | – | **jóváhagyás** |
| `doc.download` | dokumentum letöltése linkről a dokumentum-mappába (url, name?; jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `doc.edit` | szöveg cseréje egy DOCX-ben – új fájlba, előnézettel és jóváhagyással (name, find, replace) | write | 3 jóváhagyás | – | **jóváhagyás** |
| `doc.fill` | DOCX sablon kitöltése ({{mező}}) új fájlba (template, fields: 'név=érték; …', name?) | write | 2 értesít | – | **értesít** |
| `doc.import` | fájl másolása a saját gépedről a dokumentum-mappába (path: teljes útvonal) | write | 2 értesít | – | **értesít** |
| `doc.list` | a dokumentum-mappa tartalma (query? névszűrő) | read | 1 önálló | – | **önálló** |
| `doc.make` | új Word-dokumentum szövegből (# cím, ## alcím, | táblázat |) a Kimenet mappába (title, content) | write | 2 értesít | – | **értesít** |
| `doc.pdf` | PDF készítése DOCX-ből vagy XLSX-ből (Edge nyomtatás) a Kimenet mappába (name) | write | 2 értesít | – | **értesít** |
| `doc.read` | dokumentum olvasása szövegként (name; summary=1: rövid összefoglaló) – txt, md, csv, json, html, docx, xlsx, pdf | read | 1 önálló | – | **önálló** |
| `doctor.run` | gyors rendszerellenőrzés (adatbázis, titkok, lemez, modell), javítás nélkül | read | 1 önálló | – | **önálló** |
| `ext.calendar` | a külső naptárak eseményei (days? alap 7) | read | 1 önálló | – | **önálló** |
| `ext.event_add` | esemény felvétele a CalDAV-naptárba (title, day, start, end) – jóváhagyással | external | 3 jóváhagyás | – | **jóváhagyás** |
| `ext.task_add` | feladat felvétele Todoistba vagy Trellóba (title, service?, due?, list?) – jóváhagyással | external | 3 jóváhagyás | – | **jóváhagyás** |
| `ext.tasks` | a Todoist/Trello feladatok | read | 1 önálló | – | **önálló** |
| `files.allow` | mappa engedélyezése fájlrendezéshez (path) – csak az alkalmazásból | write | 3 jóváhagyás | – | **jóváhagyás** |
| `files.apply` | a javasolt áthelyezés végrehajtása (folder?) – jóváhagyással, visszavonható | write | 3 jóváhagyás | – | **jóváhagyás** |
| `files.log` | az elmúlt 30 nap fájlrendezési futásai | read | 1 önálló | – | **önálló** |
| `files.plan` | javaslat: mely fájlok hova kerülnének a szabályok szerint (folder?) | read | 1 önálló | – | **önálló** |
| `files.rule_add` | fájlrendezési szabály (folder, pattern pl. *.pdf, target almappa, auto?=1 önműködő) | write | 3 jóváhagyás | – | **jóváhagyás** |
| `files.rules` | a fájlrendezési szabályok és engedélyezett mappák | read | 1 önálló | – | **önálló** |
| `files.undo` | egy fájlrendezési futás visszavonása (run) – 30 napig | write | 3 jóváhagyás | – | **jóváhagyás** |
| `flow.list` | a láncok (beépített és saját) és a legutóbbi futások | read | 1 önálló | – | **önálló** |
| `flow.run` | lánc indítása név szerint (name); minden lépés a jóváhagyási kapun megy át, jóváhagyásnál megáll | read | 1 önálló | – | **önálló** |
| `inquiry.classify` | egy levél osztályozása (kategória, sürgős, ügyfél) – karantén-hívással (ref) | read | 1 önálló | – | **önálló** |
| `inquiry.scan` | olvasatlan levelek osztályozása, sürgős és ügyfél elöl (n?) | read | 1 önálló | – | **önálló** |
| `integ.status` | az integrációk állapota (levél, naptár, Todoist, Trello) | read | 1 önálló | – | **önálló** |
| `invoice.check` | számla beolvasása és ellenőrzése kódból (path): összegek, adószám, bankszámla, határidő | read | 1 önálló | – | **önálló** |
| `invoice.due` | 3 napon belül esedékes és késedelmes számlák (összeg nélkül) | read | 1 önálló | – | **önálló** |
| `invoice.list` | a számlák listája (status? nyitott/fizetve) | read | 1 önálló | – | **önálló** |
| `invoice.paid` | számla fizetettnek jelölése (id) – pénzügyi művelet | write · pénzügyi | 3 jóváhagyás | – | **jóváhagyás** |
| `invoice.register` | számla nyilvántartásba vétele + esedékességi emlékeztető (path, expense?=1: kiadásként is) | write · pénzügyi | 3 jóváhagyás | – | **jóváhagyás** |
| `kassza.add` | kiadás rögzítése (amount, category?, note?, day?) – pénzügyi művelet, jóváhagyással | write · pénzügyi | 3 jóváhagyás | – | **jóváhagyás** |
| `kassza.month` | havi kiadás-összesítő kategóriánként (month? ÉÉÉÉ-HH) – csak helyben | read | 1 önálló | – | **önálló** |
| `mail.draft` | levél mentése piszkozatnak a Gmailben (to, subject, body, attach?; jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `mail.list` | a postaláda legutóbbi levelei (n?, query? feladó/tárgy szűrő, unread=1: csak olvasatlan) | read | 1 önálló | – | **önálló** |
| `mail.read` | egy levél elolvasása (ref: a lista sorszáma); nem jelöli olvasottnak | read | 1 önálló | – | **önálló** |
| `mail.send` | levél elküldése (to, subject, body, attach?; jóváhagyás kell, a teljes szöveg előtte kiírva) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `meeting.minutes` | jegyzőkönyv megbeszélés-jegyzetből (text, title?): összefoglaló, döntések, teendő-javaslatok, DOCX | write | 2 értesít | – | **értesít** |
| `metrics.show` | hatékonysági mérőszámok: késleltetés, modellhasználat, token/mp, jóváhagyások (days? 1–30) | read | 1 önálló | – | **önálló** |
| `minutes.accept` | a jegyzőkönyv teendő-javaslatainak felvétele teendőnek (which? sorszámok, üres = mind) | write | 2 értesít | – | **értesít** |
| `mode.set` | válaszstílus: short = tömör, 2–3 mondatos válaszok; normal = részletes | write | 2 értesít | – | **értesít** |
| `news.add_feed` | saját RSS/Atom csatorna felvétele (url, name?; jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `news.follow` | hírek folyamatos követése háttérben (minutes? 5–60; jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `news.portals` | a top 25 magyar hírportál listája és csatornáik állapota | read | 1 önálló | – | **önálló** |
| `news.refresh` | hírek egyszeri frissítése az összes csatornából (jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `news.search` | keresés a letöltött magyar hírek között (query, n?) | read | 1 önálló | – | **önálló** |
| `news.status` | Sherlock állapota: csatornák, követés, utolsó frissítés | read | 1 önálló | – | **önálló** |
| `news.top` | a legfontosabb magyar hírek (n?, portal?, query?) a már letöltött hírekből | read | 1 önálló | – | **önálló** |
| `news.unfollow` | a folyamatos hírkövetés leállítása | write | 2 értesít | – | **értesít** |
| `note.add` | jegyzet mentése | write | 2 értesít | – | **értesít** |
| `note.delete` | jegyzet törlése | destructive | 3 jóváhagyás | – | **jóváhagyás** |
| `note.list` | legutóbbi jegyzetek | read | 1 önálló | – | **önálló** |
| `note.search` | keresés a jegyzetekben | read | 1 önálló | – | **önálló** |
| `office.files` | a Kimenet és a Sablonok mappa tartalma | read | 1 önálló | – | **önálló** |
| `oracle.ask_chatgpt` | ChatGPT megszólítása (szövegezés, fogalmazás) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `oracle.ask_claude` | Claude megszólítása (kódírás, hibajavítás, architektúra) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `oracle.ask_gemini` | Gemini megszólítása (friss webes tények, források) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `oracle.status` | internet és külső AI-k elérhetősége | read | 1 önálló | – | **önálló** |
| `price.import` | árlista betöltése xlsx/csv fájlból (path: teljes útvonal) | write | 2 értesít | – | **értesít** |
| `price.list` | árlista (query? szűrő) | read | 1 önálló | – | **önálló** |
| `quote.create` | árajánlat-tervezet: összegek és ÁFA kódból, DOCX a Kimenet mappába (client, items: 'KÓD x2, …', valid_days?, note?) | write | 2 értesít | – | **értesít** |
| `quote.list` | ajánlatok listája (client? szűrő) | read | 1 önálló | – | **önálló** |
| `reminder.add` | emlékeztető beállítása | write | 2 értesít | – | **értesít** |
| `reminder.delete` | emlékeztető törlése | destructive | 3 jóváhagyás | – | **jóváhagyás** |
| `reminder.list` | emlékeztetők a következő N napban vagy egy napon | read | 1 önálló | – | **önálló** |
| `reply.prepare` | válasz-tervezet egy levélre (ref); a Gmail-piszkozat csak jóváhagyással készül | read | 1 önálló | – | **önálló** |
| `report.weekly` | heti riport XLSX + DOCX (pdf=1: PDF is) a Kimenet mappába (teendők, ajánlatok, számlák, kiadások) – modell nélkül | write | 2 értesít | – | **értesít** |
| `rose.compare` | termékek/szolgáltatások összehasonlítása online (items: „A|B|C”, criteria?; Gemini, jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `rose.deep` | mély kutatás offline: alkérdések tervezése, Kiwix + saját dokumentumok, egyesített jelentés lefedettséggel | read | 1 önálló | – | **önálló** |
| `rose.research` | offline kutatás a Kiwix tudásbázisban, jelentés blokkokban | read | 1 önálló | – | **önálló** |
| `rose.research_online` | online kutatás a Gemini-vel (jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `rose.trend` | trendfigyelő: mi történt az elmúlt 30 napban egy témában (Gemini, jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `sheet.sort` | XLSX munkalap rendezése egy oszlop szerint – új fájlba, jóváhagyással (name, column, desc?, sheet?) | write | 3 jóváhagyás | – | **jóváhagyás** |
| `sheet.update` | egy cella értéke egy XLSX-ben – új fájlba, előnézettel és jóváhagyással (name, cell, value, sheet?) | write | 3 jóváhagyás | – | **jóváhagyás** |
| `task.add` | feladat létrehozása | write | 2 értesít | – | **értesít** |
| `task.cancel` | feladat megszakítása | write | 2 értesít | – | **értesít** |
| `task.done` | feladat késznek jelölése | write | 2 értesít | – | **értesít** |
| `task.list` | feladatok listája | read | 1 önálló | – | **önálló** |
| `text.humanize` | szöveg emberibbé tétele: gépies fordulatok kiszedése, tartalom változatlan | read | 1 önálló | – | **önálló** |
| `time.now` | aktuális dátum és idő | read | 1 önálló | – | **önálló** |
| `trace.list` | az utolsó kérések nyomvonala: útvonal, eszközök, jóváhagyás, idő, modellhasználat (n?) | read | 1 önálló | – | **önálló** |
| `voice.status` | a hang állapota: beszédfelismerés (whisper.cpp) és felolvasás (Piper) telepítve van-e | read | 1 önálló | – | **önálló** |
| `web.read` | weboldal letöltése és olvasása tiszta szövegként (summary=1: rövid összefoglaló) | external | 3 jóváhagyás | – | **jóváhagyás** |
