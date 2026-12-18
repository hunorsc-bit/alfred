# Alfréd – jogosultság-mátrix (A40, W1.11)

Szintek: **1 önálló** (végrehajtja, naplózza) · **2 értesít** (végrehajtja, a Postaládába jelzi) · **3 jóváhagyás** (csak kifejezett, egyszer használható jóváhagyással) · **tiltva**.
A pusztító, külső és pénzügyi eszköz mindig 3 (szabállyal csak tiltható). Hangból és Telegramról pusztító művelet soha. Idegen tartalom után az írás jóváhagyást kér, ügynök-ciklusban eszköz sem hívható (A21).

| Eszköz | Leírás | Kockázat | Alap | Szabály | Érvényes |
|---|---|---|---|---|---|
| `abc.analysis` | ABC-elemzés a beszállítókról (period?) | read | 1 önálló | – | **önálló** |
| `activity.today` | ki mit csinált: ügynökönkénti műveletek a nyomkövetésből (hours?=24) | read | 1 önálló | – | **önálló** |
| `app.open` | program megnyitása (Excel, Word, Outlook, Edge … vagy a Start menüből) vagy dokumentum megnyitása (what) | write | 2 értesít | – | **értesít** |
| `asf.check` | beszállítói ÁSZF átnézése ellenőrzőlistával (path? | text?) – kiemel és kérdést javasol, nem jogi tanács | read | 1 önálló | – | **önálló** |
| `asf.compare` | két ÁSZF / szerződésváltozat eltérései (old_path/new_path vagy old_text/new_text) – nem jogi tanács | read | 1 önálló | – | **önálló** |
| `backup.list` | a meglévő mentések listája | read | 1 önálló | – | **önálló** |
| `backup.now` | konzisztens adatbázis-mentés most (helyi, az utolsó 7 marad) | write | 2 értesít | – | **értesít** |
| `backup.verify` | visszaállítható-e a mentés: épség-ellenőrzés csak olvasva (name? = a legutóbbi) | read | 1 önálló | – | **önálló** |
| `banner.status` | CPU-hő, memória, betöltött modell, VRAM | read | 1 önálló | – | **önálló** |
| `banner.stop` | vészleállítás: a futó generálás megszakítása és a modell kiürítése | write | 1 önálló | – | **önálló** |
| `banner.unload` | a modell kiürítése a memóriából | write | 2 értesít | – | **értesít** |
| `birthday.set` | születésnap feljegyzése (name, date: május 3 / 05-03 / 1990-05-03) – jóváhagyással | write | 3 jóváhagyás | – | **jóváhagyás** |
| `birthday.upcoming` | közelgő születésnapok (days? alap 30) | read | 1 önálló | – | **önálló** |
| `brief.evening` | esti zárás most: mi készült el, mi maradt nyitva, holnap, vállalás-javaslatok (csak javaslat) | read | 1 önálló | – | **önálló** |
| `brief.morning` | reggeli összefoglaló most: mai lista (hétfőn heti terv), olvasatlan levelek, top 5 hír, rendszerállapot | read | 1 önálló | – | **önálló** |
| `brief.today` | napi lista: mai naptár, emlékeztetők, nyitott teendők | read | 1 önálló | – | **önálló** |
| `brief.week` | heti terv: a következő 7 nap naptára, emlékeztetői, határidős teendői | read | 1 önálló | – | **önálló** |
| `browser.extract` | adatok kinyerése weboldalról: táblázat, ár, elérhetőség, címsor, link (url, what?, js?) | read | 1 önálló | – | **önálló** |
| `browser.monitor` | weboldal változásfigyelése (url, label?), stop=1: leállítás; url nélkül: a figyelt oldalak | write | 2 értesít | – | **értesít** |
| `browser.open` | weboldal megnyitása a saját böngésződben (csak https, publikus oldal) (url) | write | 2 értesít | – | **értesít** |
| `browser.read` | weboldal szövegének elolvasása; js=1: JavaScriptes oldal Edge-dzsel, külön profillal (url, js?) | read | 1 önálló | – | **önálló** |
| `browser.screenshot` | képernyőkép egy weboldalról a Kimenet mappába (Edge, külön profil) (url) | write | 2 értesít | – | **értesít** |
| `budget.set` | havi keret kategóriánként (category, amount; 0 = törlés) – csak helyben | write | 2 értesít | – | **értesít** |
| `budget.status` | hol tart a havi keret, mennyi maradt (month? ÉÉÉÉ-HH) – csak helyben | read | 1 önálló | – | **önálló** |
| `cal.conflicts` | naptár-ütközések a következő napokban – helyi naptár, Tervező, külső iCal és Google Naptár együtt (days? 7) | read | 1 önálló | – | **önálló** |
| `calendar.add` | naptáresemény felvétele | write | 2 értesít | – | **értesít** |
| `calendar.book` | időpont foglalása a naptárba ütközésvizsgálattal – mindig jóváhagyással, hangból csak koppintással (title, day, start, end? vagy minutes?) | write | 3 jóváhagyás | – | **jóváhagyás** |
| `calendar.delete` | naptáresemény törlése | destructive | 3 jóváhagyás | – | **jóváhagyás** |
| `calendar.free` | szabad időpontok egy napon munkaidőben (day?, minutes? 30, part? delelott/delutan/…) | read | 1 önálló | – | **önálló** |
| `calendar.list` | események a következő N napban vagy egy napon | read | 1 önálló | – | **önálló** |
| `calendar.move` | helyi naptáresemény áthelyezése másik időpontra (id, when) | write | 2 értesít | – | **értesít** |
| `checkin.evening` | esti áttekintés – csak kérésre (szokások, napló, hangulat ma) | read | 1 önálló | – | **önálló** |
| `client.add` | új ügyfél felvétele (name, company?, email?, phone?, tax_id?, note?) | write | 2 értesít | – | **értesít** |
| `client.list` | ügyfelek listája (query? szűrő) | read | 1 önálló | – | **önálló** |
| `client.note` | megjegyzés hozzáadása egy ügyfélhez (ref, text) | write | 2 értesít | – | **értesít** |
| `client.show` | egy ügyfél adatai, megjegyzései, ajánlatai (ref: név vagy #szám) | read | 1 önálló | – | **önálló** |
| `code.explain` | hibaüzenet vagy kód magyarázata és javítási javaslat (text) | read | 1 önálló | – | **önálló** |
| `code.list` | Steve szkriptjei és a saját eszközök | read | 1 önálló | – | **önálló** |
| `code.refs` | egy azonosító összes előfordulása a kódban, a definícióval (name, path?) – csak olvas | read | 1 önálló | – | **önálló** |
| `code.run` | szkript futtatása korlátozott környezetben (name?: alapból a legutóbbi) – mindig jóváhagyással | write | 3 jóváhagyás | – | **jóváhagyás** |
| `code.symbols` | függvények, osztályok, konstansok listája egy forrásfájlban vagy mappában (path?: alapból Steve mappája) – csak olvas | read | 1 önálló | – | **önálló** |
| `code.tool_add` | szkript bekötése saját eszközként (name, script, description?) – jóváhagyással | write | 3 jóváhagyás | – | **jóváhagyás** |
| `code.write` | Python-szkript írása helyi kódmodellel: terv + kód + teszt (task) – nem futtat | write | 2 értesít | – | **értesít** |
| `contact.add` | kapcsolat felvétele (name, relation?, birthday?, every?: pl. havonta) – jóváhagyással | write | 3 jóváhagyás | – | **jóváhagyás** |
| `contact.contacted` | rögzíti, hogy ma beszéltetek (name, how?) | write | 2 értesít | – | **értesít** |
| `contact.due` | kit kéne felhívni + közelgő születésnapok | read | 1 önálló | – | **önálló** |
| `contact.find` | keresés a kapcsolatok között (query?; üresen mind) | read | 1 önálló | – | **önálló** |
| `contact.merge` | két kapcsolat összevonása (keep, drop) – a drop törlődik | destructive | 3 jóváhagyás | – | **jóváhagyás** |
| `contact.note` | jegyzet egy kapcsolathoz (name, text) | write | 2 értesít | – | **értesít** |
| `contact.remind` | milyen gyakran jelentkezz egy ismerősnél (name, every: hetente/havonta/…/0) | write | 2 értesít | – | **értesít** |
| `contact.timeline` | egy kapcsolat adatlapja és idővonala (name) | read | 1 önálló | – | **önálló** |
| `debt.list` | nyitott tartozások (name?) – pénzügyi adat, csak helyben | read | 1 önálló | – | **önálló** |
| `debt.note` | tartozás rögzítése (name, amount Ft, direction: owe_me|i_owe, note?) – pénzügyi, jóváhagyással | write · pénzügyi | 3 jóváhagyás | – | **jóváhagyás** |
| `debt.settle` | egy kapcsolat nyitott tartozásainak rendezése (name) – pénzügyi, jóváhagyással | write · pénzügyi | 3 jóváhagyás | – | **jóváhagyás** |
| `decision.add` | döntés rögzítése, amit nem kell újra megkérdezni (text, agent?) – jogot nem ad | write | 2 értesít | – | **értesít** |
| `decision.list` | döntésnapló (query?) | read | 1 önálló | – | **önálló** |
| `deck.make` | PowerPoint-diasor (title, slides: 'Cím: pont; pont | Cím2: …') | write | 2 értesít | – | **értesít** |
| `dev.add` | fejlesztési igény rögzítése egy ügynökhöz (agent, text) | write | 2 értesít | – | **értesít** |
| `dev.done` | fejlesztési igény lezárása vagy újranyitása (id, state? done|open) | write | 2 értesít | – | **értesít** |
| `dev.list` | fejlesztési igények listázása (agent?, status? open|done|all) | read | 1 önálló | – | **önálló** |
| `dev.publish` | Steve-feladat kiküldése GitHub-issue-ként a nyilvános repóba (id) – mindig jóváhagyással | external | 3 jóváhagyás | – | **jóváhagyás** |
| `dev.task` | fejlesztési feladat Steve-nek (hangból is): igény + feladatlap a Claude Code-nak (text) | write | 2 értesít | – | **értesít** |
| `digest.set` | a reggeli összefoglaló be/kikapcsolása (enabled=1/0) és időpontja (at=ÓÓ:PP) | write | 2 értesít | – | **értesít** |
| `digest.status` | a reggeli összefoglaló beállítása: be van-e kapcsolva, mikor jön, mikor futott utoljára | read | 1 önálló | – | **önálló** |
| `doc.check` | dokumentum szerkezeti ellenőrzése: típus, hash, makró/aktív elem, titok (nem vírusirtó) | read | 1 önálló | – | **önálló** |
| `doc.classify` | dokumentum besorolása: számla, szállítólevél, megrendelés, ajánlat, szerződés, szabvány … (path? | text?) | read | 1 önálló | – | **önálló** |
| `doc.compare` | két dokumentumverzió összevetése: módosult, új és kikerült részek, számváltozások kiemelve (old, new) | read | 1 önálló | – | **önálló** |
| `doc.convert` | PDF/Word/Excel/PowerPoint/CSV átalakítása tiszta szöveggé és táblázattá (path) | read | 1 önálló | – | **önálló** |
| `doc.dedupe` | duplikált és szinte azonos dokumentumok keresése egy mappában – nem töröl (folder) | read | 1 önálló | – | **önálló** |
| `doc.delete` | dokumentum törlése (a .kuka mappába kerül; jóváhagyás kell) | destructive | 3 jóváhagyás | – | **jóváhagyás** |
| `doc.download` | dokumentum letöltése linkről a dokumentum-mappába (url, name?; jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `doc.edit` | szöveg cseréje egy DOCX-ben – új fájlba, előnézettel és jóváhagyással (name, find, replace) | write | 3 jóváhagyás | – | **jóváhagyás** |
| `doc.extract_fields` | mezők kinyerése dokumentumból: adószám, IBAN, dátumok, összegek, bizonylatszám, cég (path? | text?, fields?) | read | 1 önálló | – | **önálló** |
| `doc.fill` | DOCX sablon kitöltése ({{mező}}) új fájlba (template, fields: 'név=érték; …', name?) | write | 2 értesít | – | **értesít** |
| `doc.import` | fájl másolása a saját gépedről a dokumentum-mappába (path: teljes útvonal) | write | 2 értesít | – | **értesít** |
| `doc.index` | egy mappa betöltése tudástár-gyűjteménybe és figyelése (collection, folder, agent?) | write | 2 értesít | – | **értesít** |
| `doc.list` | a dokumentum-mappa tartalma (query? névszűrő) | read | 1 önálló | – | **önálló** |
| `doc.make` | új Word-dokumentum szövegből (# cím, ## alcím, | táblázat |) a Kimenet mappába (title, content) | write | 2 értesít | – | **értesít** |
| `doc.ocr` | szövegfelismerés képről vagy szkennelt PDF-ről – Windows OCR, Tesseract tartalékkal, helyben (path? – üresen: állapot, lang?: hu) | read | 1 önálló | – | **önálló** |
| `doc.pdf` | PDF készítése DOCX-ből vagy XLSX-ből (Edge nyomtatás) a Kimenet mappába (name) | write | 2 értesít | – | **értesít** |
| `doc.read` | dokumentum olvasása szövegként (name; summary=1: rövid összefoglaló) – txt, md, csv, json, html, docx, xlsx, pdf | read | 1 önálló | – | **önálló** |
| `doc.redact` | személyes/érzékeny adatok kitakarása egy MÁSOLATBAN a Kimenet mappába, előnézettel (path, words?: nevek ;-vel) | write | 3 jóváhagyás | – | **jóváhagyás** |
| `doc.table_extract` | táblázatok megmutatása egy dokumentumból (path) | read | 1 önálló | – | **önálló** |
| `doctor.run` | gyors rendszerellenőrzés (adatbázis, titkok, lemez, modell), javítás nélkül | read | 1 önálló | – | **önálló** |
| `english.check` | angol levél ellenőrzése: tipikus hibák + javított változat (text) | read | 1 önálló | – | **önálló** |
| `english.translate` | magyar szöveg fordítása angol üzleti hangnemre (text) – helyi modellel | read | 1 önálló | – | **önálló** |
| `eval.compare` | két helyi modell összevetése az aranykészleten (a, b: modellnevek) | write | 2 értesít | – | **értesít** |
| `eval.observe` | napi működés a naplóból: kérések, hibák, válaszidők, leggyakoribb eszközök (days?=7) | read | 1 önálló | – | **önálló** |
| `eval.prompt_ab` | rendszerprompt-összevetés: az alap és az új prompt válaszait a bíró vakon hasonlítja (prompt) | write | 2 értesít | – | **értesít** |
| `eval.report` | a mérleg utolsó eredménye: csoportok, öt mutató, visszaesés az előző verzióhoz képest | read | 1 önálló | – | **önálló** |
| `eval.run` | Alfréd-mérleg: az aranykészlet lefuttatása (full?=1: a modelles csoportokkal, több perc) | write | 2 értesít | – | **értesít** |
| `excel.merge` | több Excel/CSV összefűzése egy táblába (paths: fájlok ;-vel vagy egy mappa) | write | 2 értesít | – | **értesít** |
| `ext.calendar` | a külső naptárak eseményei (days? alap 7) | read | 1 önálló | – | **önálló** |
| `ext.event_add` | esemény felvétele a CalDAV-naptárba (title, day, start, end) – jóváhagyással | external | 3 jóváhagyás | – | **jóváhagyás** |
| `ext.task_add` | feladat felvétele Todoistba vagy Trellóba (title, service?, due?, list?) – jóváhagyással | external | 3 jóváhagyás | – | **jóváhagyás** |
| `ext.tasks` | a Todoist/Trello feladatok | read | 1 önálló | – | **önálló** |
| `file.find` | fájl keresése a felhasználói mappákban (name), open_folder=1: az első találat mappájának megnyitása | read | 1 önálló | – | **önálló** |
| `files.allow` | mappa engedélyezése fájlrendezéshez (path) – csak az alkalmazásból | write | 3 jóváhagyás | – | **jóváhagyás** |
| `files.apply` | a javasolt áthelyezés végrehajtása (folder?) – jóváhagyással, visszavonható | write | 3 jóváhagyás | – | **jóváhagyás** |
| `files.log` | az elmúlt 30 nap fájlrendezési futásai | read | 1 önálló | – | **önálló** |
| `files.plan` | javaslat: mely fájlok hova kerülnének a szabályok szerint (folder?) | read | 1 önálló | – | **önálló** |
| `files.rule_add` | fájlrendezési szabály (folder, pattern pl. *.pdf, target almappa, auto?=1 önműködő) | write | 3 jóváhagyás | – | **jóváhagyás** |
| `files.rules` | a fájlrendezési szabályok és engedélyezett mappák | read | 1 önálló | – | **önálló** |
| `files.undo` | egy fájlrendezési futás visszavonása (run) – 30 napig | write | 3 jóváhagyás | – | **jóváhagyás** |
| `flow.list` | a láncok (beépített és saját) és a legutóbbi futások | read | 1 önálló | – | **önálló** |
| `flow.run` | lánc indítása név szerint (name); minden lépés a jóváhagyási kapun megy át, jóváhagyásnál megáll | read | 1 önálló | – | **önálló** |
| `flow.suggest` | tanuló láncjavaslatok: ismétlődő kérések, amikből lánc lehetne | read | 1 önálló | – | **önálló** |
| `forge.add` | csak olvasó eszköz ütemezése (name, tool, schedule: „naponta 7:30” / „hétköznap 8:00” / „hetente hétfő 8:00” / „óránként”, args?) | write | 3 jóváhagyás | – | **jóváhagyás** |
| `forge.delete` | ütemezett feladat törlése (name) | destructive | 3 jóváhagyás | – | **jóváhagyás** |
| `forge.history` | ütemezett futások előzménye (name?, n?) | read | 1 önálló | – | **önálló** |
| `forge.list` | ütemezett feladatok listája | read | 1 önálló | – | **önálló** |
| `forge.pause` | ütemezett feladat szüneteltetése (name) | write | 2 értesít | – | **értesít** |
| `forge.resume` | szüneteltetett feladat folytatása (name) | write | 2 értesít | – | **értesít** |
| `forge.run` | ütemezett feladat futtatása most (name) | read | 1 önálló | – | **önálló** |
| `fx.convert` | pénznem-átváltás MNB-árfolyamon (amount, frm, to?=HUF, day?) – 30 napos összevetéssel | read | 1 önálló | – | **önálló** |
| `fx.history` | MNB-árfolyam alakulása (currency: EUR/USD/…, days?=30): első/utolsó, változás %, min/max – 7.0 | read | 1 önálló | – | **önálló** |
| `fx.rate` | MNB hivatalos árfolyam (currency: EUR/USD/…, day?: ÉÉÉÉ-HH-NN vagy „30 napja”) | read | 1 önálló | – | **önálló** |
| `gift.idea` | ajándékötlet feljegyzése (name, idea) | write | 2 értesít | – | **értesít** |
| `gift.list` | ajándékötletek (name?) | read | 1 önálló | – | **önálló** |
| `goal.add` | cél felvétele (title, due? határidő, habit? kapcsolódó szokás) | write | 2 értesít | – | **értesít** |
| `goal.list` | nyitott célok és haladás (határidő, kapcsolódó szokás sorozata) | read | 1 önálló | – | **önálló** |
| `habit.add` | új szokás felvétele (name, per_week? 1–7, alap: naponta) | write | 2 értesít | – | **értesít** |
| `habit.archive` | szokás archiválása (name; a pipák megmaradnak) | write | 2 értesít | – | **értesít** |
| `habit.check` | szokás kipipálása (name, day?: ma/tegnap/ÉÉÉÉ-HH-NN) | write | 2 értesít | – | **értesít** |
| `habit.list` | szokások mai állapota és sorozata | read | 1 önálló | – | **önálló** |
| `habit.stats` | szokás-kimutatás: teljesítés % és leghosszabb sorozat (name?, days?=30) | read | 1 önálló | – | **önálló** |
| `habit.uncheck` | szokás pipájának visszavonása (name, day?) | write | 2 értesít | – | **értesít** |
| `home.state` | Home Assistant állapot a helyi hálózatról, csak olvasva – egy entitás vagy a figyelt lista (entity?) | read | 1 önálló | – | **önálló** |
| `iban.check` | IBAN vagy magyar bankszámlaszám formai ellenőrzése | read | 1 önálló | – | **önálló** |
| `idea.add` | ötlet rögzítése az ötletnaplóba (text, #címkék a szövegben, tags?) | write | 2 értesít | – | **értesít** |
| `idea.list` | nyitott ötletek listája (tag?, status?: új/vizsgálom/terv/teendő/kész/elvetve) | read | 1 önálló | – | **önálló** |
| `idea.note` | jegyzet hozzáfűzése egy ötlethez (id, text) | write | 2 értesít | – | **értesít** |
| `idea.review` | heti ötlet-áttekintés – csak kérésre | read | 1 önálló | – | **önálló** |
| `idea.search` | keresés az ötletek között (query) | read | 1 önálló | – | **önálló** |
| `idea.show` | egy ötlet részletei: jegyzetek, terv, teendő (id) | read | 1 önálló | – | **önálló** |
| `idea.status` | ötlet állapota (id, status: új/vizsgálom/terv/teendő/kész/elvetve) | write | 2 értesít | – | **értesít** |
| `idea.tag` | címkék hozzáadása egy ötlethez (id, tags) | write | 2 értesít | – | **értesít** |
| `idea.to_plan` | ötletből tervvázlat (cél, első lépés, erőforrás, kockázat, mérés, határidő) (id) | write | 2 értesít | – | **értesít** |
| `idea.to_task` | ötletből teendő a Friday-listán (id) | write | 2 értesít | – | **értesít** |
| `incoterms.explain` | Incoterms® 2020 szokvány magyarázata (code: EXW, FCA, DAP, DDP, FOB, CIF …) | read | 1 önálló | – | **önálló** |
| `inquiry.classify` | egy levél osztályozása (kategória, sürgős, ügyfél) – karantén-hívással (ref) | read | 1 önálló | – | **önálló** |
| `inquiry.scan` | olvasatlan levelek osztályozása, sürgős és ügyfél elöl (n?) | read | 1 önálló | – | **önálló** |
| `integ.status` | az integrációk állapota (levél, naptár, Todoist, Trello) | read | 1 önálló | – | **önálló** |
| `invoice.approve` | egy sorban álló számla jóváhagyása és nyilvántartásba vétele (id) | write · pénzügyi | 3 jóváhagyás | – | **jóváhagyás** |
| `invoice.check` | számla beolvasása és ellenőrzése kódból (path): összegek, adószám, bankszámla, határidő | read | 1 önálló | – | **önálló** |
| `invoice.due` | 3 napon belül esedékes és késedelmes számlák (összeg nélkül) | read | 1 önálló | – | **önálló** |
| `invoice.enqueue` | egy számlafájl az ellenőrzési sorba (path) | write · pénzügyi | 3 jóváhagyás | – | **jóváhagyás** |
| `invoice.export` | havi számlacsomag a könyvelőnek: CSV + számlafájlok egy mappába a Kimenetben (month? ÉÉÉÉ-HH) – küldés nélkül | write · pénzügyi | 3 jóváhagyás | – | **jóváhagyás** |
| `invoice.list` | a számlák listája (status? nyitott/fizetve) | read | 1 önálló | – | **önálló** |
| `invoice.match` | háromutas egyeztetés: megrendelés ↔ visszaigazolás ↔ számla, eltérésnél reklamáció-piszkozat (id) | read | 1 önálló | – | **önálló** |
| `invoice.paid` | számla fizetettnek jelölése (id) – pénzügyi művelet | write · pénzügyi | 3 jóváhagyás | – | **jóváhagyás** |
| `invoice.queue` | számlasor: ellenőrzésre váró / jóváhagyott / elutasított számlák mezőnkénti bizonyossággal (status?) | read | 1 önálló | – | **önálló** |
| `invoice.register` | számla nyilvántartásba vétele + esedékességi emlékeztető (path, expense?=1: kiadásként is) | write · pénzügyi | 3 jóváhagyás | – | **jóváhagyás** |
| `invoice.reject` | egy sorban álló számla elutasítása (id, note?) | write · pénzügyi | 3 jóváhagyás | – | **jóváhagyás** |
| `invoice.scan` | a figyelt számlamappa és a számla-levélmappa átnézése – az újak az ellenőrzési sorba kerülnek | write · pénzügyi | 3 jóváhagyás | – | **jóváhagyás** |
| `job.board` | feladattábla: Ütemezve / Fut / Jóváhagyásra vár / Kész (24 óra) | read | 1 önálló | – | **önálló** |
| `job.from_sentence` | ismétlődő, csak olvasó feladat egy mondatból (text: „minden reggel 7:30-kor nézd meg a híreket”) – jóváhagyással | write | 3 jóváhagyás | – | **jóváhagyás** |
| `journal.add` | naplóbejegyzés (text, day?: ma/tegnap/ÉÉÉÉ-HH-NN) | write | 2 értesít | – | **értesít** |
| `journal.onthisday` | naplóbejegyzések a korábbi évek ugyanezen napjáról (day?) | read | 1 önálló | – | **önálló** |
| `journal.recent` | legutóbbi naplóbejegyzések (n?) | read | 1 önálló | – | **önálló** |
| `journal.search` | keresés a naplóban (query, n?) | read | 1 önálló | – | **önálló** |
| `kassza.add` | kiadás rögzítése (amount, category?, note?, day?) – pénzügyi művelet, jóváhagyással | write · pénzügyi | 3 jóváhagyás | – | **jóváhagyás** |
| `kassza.month` | havi kiadás-összesítő kategóriánként (month? ÉÉÉÉ-HH) – csak helyben | read | 1 önálló | – | **önálló** |
| `kb.cite` | válasz a tudástárból forrásmegjelöléssel – fájl és oldal (question, collection?, agent?) | read | 1 önálló | – | **önálló** |
| `kb.correct` | javítás megjegyzése: erre a kérdésre ez a helyes válasz (question, answer) | write | 2 értesít | – | **értesít** |
| `kb.hybrid_search` | hibrid (kulcsszavas + szemantikus) keresés a tudástárban (question, collection?) | read | 1 önálló | – | **önálló** |
| `kb.ingest` | dokumentum betöltése egy tudástár-gyűjteménybe (collection, path, agent?: felelős ügynök) – a gyűjtemény magától létrejön | write | 2 értesít | – | **értesít** |
| `kb.mail_folder` | IMAP-levélmappa figyelése egy tudástár-gyűjteménybe, csak olvasva (collection, folder, stop?) | write | 2 értesít | – | **értesít** |
| `kb.mail_sync` | a figyelt levélmappák új leveleinek betöltése a tudástárba most (collection?) | write | 2 értesít | – | **értesít** |
| `kb.quality` | a tudástár magyar kérdés-válasz minőségének mérése a javításaid alapján (collection?) | read | 1 önálló | – | **önálló** |
| `kb.reindex` | tudástár újraindexelése: figyelt mappák változásai, hiányzó szemantikus index (collection?) | write | 2 értesít | – | **értesít** |
| `kb.save_web` | weboldal szövegének mentése egy tudástár-gyűjteménybe, injekciószűréssel (url, collection) | write | 2 értesít | – | **értesít** |
| `kb.search` | kulcsszavas keresés a tudástárban (question, collection?) | read | 1 önálló | – | **önálló** |
| `kb.source_audit` | a tudástár forrásainak ellenőrzése: gyűjtemények, hiányzó/változott/duplikált fájlok (collection?) | read | 1 önálló | – | **önálló** |
| `letter.supplier` | beszállítói levél (kind: késés | kedvezmény; order?, supplier?, days?, reason?, item?, qty?, lang?) | read | 1 önálló | – | **önálló** |
| `mail.attachments` | egy levél csatolmányainak mentése a Dokumentumok közé (ref: a lista sorszáma) – küldés nincs | write | 2 értesít | – | **értesít** |
| `mail.draft` | levél mentése piszkozatnak a Gmailben (to, subject, body, attach?; jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `mail.list` | a postaláda legutóbbi levelei (n?, query? feladó/tárgy szűrő, unread=1: csak olvasatlan) | read | 1 önálló | – | **önálló** |
| `mail.quiet` | csendes órák megnézése/beállítása (on? be|ki, start? ÓÓ:PP, end? ÓÓ:PP) – ekkor a külső értesítések várnak | write | 2 értesít | – | **értesít** |
| `mail.read` | egy levél elolvasása (ref: a lista sorszáma); nem jelöli olvasottnak | read | 1 önálló | – | **önálló** |
| `mail.send` | levél elküldése (to, subject, body, attach?; jóváhagyás kell, a teljes szöveg előtte kiírva) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `mail.themes` | visszatérő témák a beérkezett levelekben (days?=7) | read | 1 önálló | – | **önálló** |
| `mail.triage` | levél-triázs: sürgős / fontos / tájékoztató / mellőzhető – modell nélkül, feladó és tárgy alapján (n?=20, all?=1: az olvasottak is) | read | 1 önálló | – | **önálló** |
| `mailmerge.prepare` | körlevél: címlista (xlsx/csv) + sablon ({Név} mezőkkel) → piszkozatok a küldési sorba; küldés egyenként, jóváhagyással (path, subject, body) | read | 1 önálló | – | **önálló** |
| `market.quote` | nyilvános tőzsdei/kripto ár (symbol? – üresen a figyelőlista); csak a jelet küldi ki | read | 1 önálló | – | **önálló** |
| `market.watch` | piaci figyelőlista (action? add|remove|list, symbol? pl. BTC, OTP, aapl.us) – helyben | write | 2 értesít | – | **értesít** |
| `measure.report` | a mérések összesítője: modellek, tudástár-minőség, hang, akku, saját használat napjai | read | 1 önálló | – | **önálló** |
| `meeting.minutes` | jegyzőkönyv megbeszélés-jegyzetből (text, title?): összefoglaló, döntések, teendő-javaslatok, DOCX | write | 2 értesít | – | **értesít** |
| `memory.export` | emlékek exportja Markdownba (Obsidianban is megnyitható) – a pénzügyi rész nélkül | write | 2 értesít | – | **értesít** |
| `memory.remember` | megjegyzés: rólam (alap), egy ügynöknek (agent) vagy döntésként (ns=decision) – text | write | 2 értesít | – | **értesít** |
| `memory.review` | mit tud rólam az Alfréd és az ügynökök (days?, agent?) | read | 1 önálló | – | **önálló** |
| `metrics.show` | hatékonysági mérőszámok: késleltetés, modellhasználat, token/mp, jóváhagyások (days? 1–30) | read | 1 önálló | – | **önálló** |
| `mimir.add_image` | kép a gépről a tudástárba: helyi képmodell írja le (path, note?) | write | 2 értesít | – | **értesít** |
| `mimir.add_note` | jegyzet vagy bemásolt szöveg a tudástárba, elemzéssel (text, title?) | write | 2 értesít | – | **értesít** |
| `mimir.add_url` | link (weboldal vagy videó) a tudástárba: letöltés, elemzés, csoportosítás (url, note?) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `mimir.categories` | a tudástár kategóriái és darabszámuk | read | 1 önálló | – | **önálló** |
| `mimir.delete` | tudástár-bejegyzés törlése (id) – jóváhagyással | destructive | 3 jóváhagyás | – | **jóváhagyás** |
| `mimir.list` | a tudástár legutóbbi bejegyzései, kategória szerint is (category?, n?) | read | 1 önálló | – | **önálló** |
| `mimir.related` | kapcsolódó tételek a nagy tudástárban egy tételhez (id, n?) | read | 1 önálló | – | **önálló** |
| `mimir.search` | keresés a tudástárban (query, n?) | read | 1 önálló | – | **önálló** |
| `mimir.show` | egy tudástár-bejegyzés részletei (id) | read | 1 önálló | – | **önálló** |
| `minutes.accept` | a jegyzőkönyv teendő-javaslatainak felvétele teendőnek (which? sorszámok, üres = mind) | write | 2 értesít | – | **értesít** |
| `mode.set` | válaszstílus: short = tömör, 2–3 mondatos válaszok; normal = részletes | write | 2 értesít | – | **értesít** |
| `model.bench` | a telepített helyi modellek mérése magyar feladatsoron (hibaszám + válaszidő); a legjobbat ajánlja | write | 2 értesít | – | **értesít** |
| `mood.log` | hangulat rögzítése (score 1–5, note?) | write | 2 értesít | – | **értesít** |
| `mood.week` | hangulat az elmúlt 7 napban | read | 1 önálló | – | **önálló** |
| `music.moods` | a zenemappa áttekintése hangulatok szerint | read | 1 önálló | – | **önálló** |
| `music.next` | következő szám | write | 2 értesít | – | **értesít** |
| `music.pause` | zene szüneteltetése / folytatása | write | 2 értesít | – | **értesít** |
| `music.play` | helyi zene lejátszása (query?: előadó/cím/mappa, mood?: nyugodt/vidám/fókusz/edzés/romantikus) | write | 2 értesít | – | **értesít** |
| `music.prev` | előző szám a lejátszásban | write | 2 értesít | – | **értesít** |
| `music.search` | keresés a helyi zenék között lejátszás nélkül (query, n?) | read | 1 önálló | – | **önálló** |
| `music.stop` | zene leállítása | write | 2 értesít | – | **értesít** |
| `nb.add` | dokumentum hozzáadása egy forrásfüzethez (name, path) – a füzet magától létrejön | write | 2 értesít | – | **értesít** |
| `nb.ask` | kérdés egy forrásfüzethez, forrásmegjelöléssel (name, question) | read | 1 önálló | – | **önálló** |
| `nb.list` | forrásfüzetek listája | read | 1 önálló | – | **önálló** |
| `nb.summary` | egy forrásfüzet összefoglalója (felolvasható) (name) | read | 1 önálló | – | **önálló** |
| `news.add_feed` | saját RSS/Atom csatorna felvétele (url, name?; jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `news.brief` | a letöltött hírek összefoglalása témára, helyre vagy kategóriára (topic?, hours? 6|24|48|72) | read | 1 önálló | – | **önálló** |
| `news.follow` | hírek folyamatos követése háttérben (minutes? 5–60; jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `news.portals` | a top 25 magyar hírportál listája és csatornáik állapota | read | 1 önálló | – | **önálló** |
| `news.refresh` | hírek egyszeri frissítése az összes csatornából (jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `news.search` | keresés a letöltött magyar hírek között (query, n?) | read | 1 önálló | – | **önálló** |
| `news.status` | Sherlock állapota: csatornák, követés, utolsó frissítés | read | 1 önálló | – | **önálló** |
| `news.top` | a legfontosabb magyar hírek (n?, portal?, query?) a már letöltött hírekből | read | 1 önálló | – | **önálló** |
| `news.unfollow` | a folyamatos hírkövetés leállítása | write | 2 értesít | – | **értesít** |
| `news.world` | világhírek nemzetközi forrásokból (BBC, Guardian, DW …; n?, query?) – a már letöltöttekből | read | 1 önálló | – | **önálló** |
| `note.add` | jegyzet mentése | write | 2 értesít | – | **értesít** |
| `note.delete` | jegyzet törlése | destructive | 3 jóváhagyás | – | **jóváhagyás** |
| `note.list` | legutóbbi jegyzetek | read | 1 önálló | – | **önálló** |
| `note.search` | keresés a jegyzetekben | read | 1 önálló | – | **önálló** |
| `offer.add` | beérkezett ajánlat rögzítése szövegből vagy fájlból (supplier, text? | path?, rfq?) | write | 2 értesít | – | **értesít** |
| `offer.compare` | ajánlatok összevetése: ár (MNB-n Ft-ra), határidő, fizetés, javaslat + Excel (rfq?) | write | 2 értesít | – | **értesít** |
| `office.files` | a Kimenet és a Sablonok mappa tartalma | read | 1 önálló | – | **önálló** |
| `oracle.ask_chatgpt` | ChatGPT megszólítása (szövegezés, fogalmazás) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `oracle.ask_claude` | Claude megszólítása (kódírás, hibajavítás, architektúra) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `oracle.ask_gemini` | Gemini megszólítása (friss webes tények, források) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `oracle.ask_nemotron` | Nemotron megszólítása (általános kérdés, ingyenes felhős keret) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `oracle.status` | internet és külső AI-k elérhetősége | read | 1 önálló | – | **önálló** |
| `order.add` | beszerzési rendelés rögzítése (supplier, items: „tétel 500 db 12 Ft; …”, due?, currency?, number?) | write | 2 értesít | – | **értesít** |
| `order.import` | rendelések betöltése saját Excel/CSV táblázatból (path) – fejléc alapján | write | 2 értesít | – | **értesít** |
| `order.list` | rendelések (filter?: nyitott | késik | héten | beérkezett | mind | beszállítónév) | read | 1 önálló | – | **önálló** |
| `order.remind` | emlékeztető a rendelés várt érkezése előtt (order, days_before?=2) | write | 2 értesít | – | **értesít** |
| `order.update` | rendelés módosítása (order, status?: visszaigazolva/beérkezett/lezárva/törölve, due?, note?) | write | 2 értesít | – | **értesít** |
| `page.snapshot` | weboldal szöveges pillanatképe Markdownként a Kimenet mappába, összevetve az előzővel (url) – csak https | write | 2 értesít | – | **értesít** |
| `pdf.table` | táblázatok kinyerése PDF-ből (vagy Wordből) Excelbe a Kimenet mappába (path) | write | 2 értesít | – | **értesít** |
| `phrase.suggest` | udvarias angol üzleti mondat három hangnemben (what: helyzet, pl. határidő-módosítás) | read | 1 önálló | – | **önálló** |
| `pkg.export` | saját eszköz kiírása .alfred csomagba a Kimenet mappába (name) | write | 2 értesít | – | **értesít** |
| `pkg.import` | .alfred csomag telepítése ellenőrzéssel: hash, Sentinel, jóváhagyás (path) | write | 3 jóváhagyás | – | **jóváhagyás** |
| `playlist.make` | lejátszási lista helyi zenékből (name, query? előadó/cím, mood?) | write | 2 értesít | – | **értesít** |
| `po.confirm_check` | rendelés-visszaigazolás egyeztetése a megrendeléssel (order, path? | text?) – eltérések + válaszlevél | write | 2 értesít | – | **értesít** |
| `po.create` | megrendelés készítése DOCX/PDF-ben és rögzítése (supplier, items, due?, lang?, currency?) | write | 3 jóváhagyás | – | **jóváhagyás** |
| `polish.measure` | magyar szövegmérés: 10 feladat nyersen és csiszolva, hibaszám + Excel | write | 2 értesít | – | **értesít** |
| `price.history` | egy tétel árelőzménye a rendelésekből (item) | read | 1 önálló | – | **önálló** |
| `price.import` | árlista betöltése xlsx/csv fájlból (path: teljes útvonal) | write | 2 értesít | – | **értesít** |
| `price.list` | árlista (query? szűrő) | read | 1 önálló | – | **önálló** |
| `pricelist.compare` | két árlista összevetése tételenként (old, new: xlsx/csv/pdf) – % változás, Excel-jelentés | write | 2 értesít | – | **értesít** |
| `quote.create` | árajánlat-tervezet: összegek és ÁFA kódból, DOCX a Kimenet mappába (client, items: 'KÓD x2, …', valid_days?, note?) | write | 2 értesít | – | **értesít** |
| `quote.followup` | elküldött, válasz nélküli ajánlatok utánkövetésre (days?=7) | read | 1 önálló | – | **önálló** |
| `quote.list` | ajánlatok listája (client? szűrő) | read | 1 önálló | – | **önálló** |
| `quote.status` | ajánlat állapota: tervezet / elküldve / elfogadva / elutasítva / lejárt (number, status) | write | 2 értesít | – | **értesít** |
| `radio.add` | rádió felvétele a listára (name, url: https) | write | 2 értesít | – | **értesít** |
| `radio.list` | a saját rádiólistád | read | 1 önálló | – | **önálló** |
| `radio.play` | rádió indítása a listádról (name) | write | 2 értesít | – | **értesít** |
| `radio.remove` | rádió levétele a listáról (name) | destructive | 3 jóváhagyás | – | **jóváhagyás** |
| `reminder.add` | emlékeztető beállítása | write | 2 értesít | – | **értesít** |
| `reminder.delete` | emlékeztető törlése | destructive | 3 jóváhagyás | – | **jóváhagyás** |
| `reminder.list` | emlékeztetők a következő N napban vagy egy napon | read | 1 önálló | – | **önálló** |
| `reminder.snooze` | emlékeztető elhalasztása (id, minutes?=10 vagy when?: „holnap 9”) | write | 2 értesít | – | **értesít** |
| `reply.prepare` | válasz-tervezet egy levélre (ref); a Gmail-piszkozat csak jóváhagyással készül | read | 1 önálló | – | **önálló** |
| `report.daily` | napi beszámoló: beszerzés, levéltémák, ki mit csinált, döntésre vár, napirend (szöveg + felolvasható változat) | read | 1 önálló | – | **önálló** |
| `report.weekly` | heti riport XLSX + DOCX (pdf=1: PDF is) a Kimenet mappába (teendők, ajánlatok, számlák, kiadások) – modell nélkül | write | 2 értesít | – | **értesít** |
| `research.list` | kutatások listája, vagy egy kutatás állapota (job?) | read | 1 önálló | – | **önálló** |
| `research.more` | új kutatási kör a lefedetlen részekre (legfeljebb 3 kör; a lépések jóváhagyásra várnak) (job) | read | 1 önálló | – | **önálló** |
| `research.report` | kutatási jelentés [n] hivatkozással, mondatonkénti ellenőrzéssel, ellentmondás-jelzéssel; MD + DOCX a Kimenet mappába (job) | write | 2 értesít | – | **értesít** |
| `research.start` | kutatás indítása: helyi források azonnal, kimenő lépések (Brave, link, külső AI) jóváhagyásra várnak (query, urls?, web? 1/0, oracle? 1/0) | read | 1 önálló | – | **önálló** |
| `research.step` | egy kutatási lépés végrehajtása (Brave-keresés / oldalletöltés / külső AI) – jóváhagyás kell (job, step) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `rfq.draft` | ajánlatkérő levelek több beszállítónak (item, suppliers, qty?, due?, lang?: hu/en) – küldés külön, jóváhagyással | write | 2 értesít | – | **értesít** |
| `rose.compare` | termékek/szolgáltatások összehasonlítása online (items: „A|B|C”, criteria?; Gemini, jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `rose.deep` | mély kutatás offline: alkérdések tervezése, Kiwix + saját dokumentumok, egyesített jelentés lefedettséggel | read | 1 önálló | – | **önálló** |
| `rose.research` | offline kutatás a Kiwix tudásbázisban, jelentés blokkokban | read | 1 önálló | – | **önálló** |
| `rose.research_online` | online kutatás a Gemini-vel (jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `rose.trend` | trendfigyelő: mi történt az elmúlt 30 napban egy témában (Gemini, jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `rss.add` | saját RSS/Atom csatorna az Olvasólistára (blog, szakmai oldal; url, name?; jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `rss.list` | az Olvasólista: saját csatornák és a legújabb tételek (n?) – a már letöltöttekből | read | 1 önálló | – | **önálló** |
| `rss.search` | keresés a saját csatornák tételei között (query, n?) | read | 1 önálló | – | **önálló** |
| `savings.report` | megtakarítás-kimutatás az előző vételárakhoz képest (period?) | read | 1 önálló | – | **önálló** |
| `screen.ask` | mi van a képernyőn: képernyőkép + kérdés a helyi képmodellnek, a kép utána törlődik (question?) | read | 1 önálló | – | **önálló** |
| `screen.shot` | képernyőkép a Letöltések mappába | write | 2 értesít | – | **értesít** |
| `security.audit_search` | keresés a naplóban (esemény- és kérésnapló) + a hash-lánc épsége (query?, n?) | read | 1 önálló | – | **önálló** |
| `security.policy_check` | egy eszköz biztonsági szabályai: kockázat, jóváhagyási szint, hang/Telegram korlát, felelős (tool) | read | 1 önálló | – | **önálló** |
| `security.prompt_scan` | promptinjekciós minták keresése idegen szövegben vagy fájlban (text? | path?) | read | 1 önálló | – | **önálló** |
| `security.report` | biztonsági összefoglaló: jóváhagyások, elutasítások, biztonsági események, napló épsége (days?=7) | read | 1 önálló | – | **önálló** |
| `security.sandbox_status` | Steve kódfuttató homokozójának állapota és korlátai | read | 1 önálló | – | **önálló** |
| `security.secret_scan` | titok (kulcs, token, jelszó) keresése szövegben, fájlban vagy mappában – az értéket nem írja ki (text? | path? | folder?) | read | 1 önálló | – | **önálló** |
| `sheet.sort` | XLSX munkalap rendezése egy oszlop szerint – új fájlba, jóváhagyással (name, column, desc?, sheet?) | write | 3 jóváhagyás | – | **jóváhagyás** |
| `sheet.update` | egy cella értéke egy XLSX-ben – új fájlba, előnézettel és jóváhagyással (name, cell, value, sheet?) | write | 3 jóváhagyás | – | **jóváhagyás** |
| `shipdoc.fill` | szállítólevél / rakodási lista / CMR-adatlap a rendelésből (order, kind?, lang?) | write | 2 értesít | – | **értesít** |
| `site.make` | egyoldalas weboldal (HTML) a megadott adatokból a Kimenet mappába – modell és feltöltés nélkül (spec) | write | 2 értesít | – | **értesít** |
| `spend.by` | költéselemzés beszállító és kategória szerint (period?: „az elmúlt negyedévben”, „idén” …; by?: beszállító/kategória) | read | 1 önálló | – | **önálló** |
| `spend.trend` | költés havonta, legfeljebb 24 hónapra (by?: kategória/beszállító, months?=12) | read | 1 önálló | – | **önálló** |
| `status.report` | beszerzési státuszösszesítő: érkezett, késik, héten jön, teendők (days?=7, path?: Excel betöltése előbb) | read | 1 önálló | – | **önálló** |
| `supplier.add` | új beszállító (name, email?, lang?: hu/en, currency?, lead_days?: munkanap, phone?, tax_id?, note?) | write | 2 értesít | – | **értesít** |
| `supplier.list` | beszállítók listája (query?) | read | 1 önálló | – | **önálló** |
| `sys.battery` | akkuállapot és becsült üzemidő | read | 1 önálló | – | **önálló** |
| `sys.brightness` | képernyő-fényerő (level 5–100) | write | 2 értesít | – | **értesít** |
| `sys.volume` | hangerő: action fel/le/némít, vagy level 0–100 | write | 2 értesít | – | **értesít** |
| `task.add` | feladat létrehozása | write | 2 értesít | – | **értesít** |
| `task.cancel` | feladat megszakítása | write | 2 értesít | – | **értesít** |
| `task.done` | feladat késznek jelölése | write | 2 értesít | – | **értesít** |
| `task.edit` | teendő módosítása (id, title? új cím, due? határidő: ÉÉÉÉ-HH-NN / holnap / péntek) | write | 2 értesít | – | **értesít** |
| `task.list` | feladatok listája | read | 1 önálló | – | **önálló** |
| `task.search` | keresés a teendők között – a lezártak is (query) | read | 1 önálló | – | **önálló** |
| `taxid.check` | magyar / közösségi adószám formai ellenőrzése (ellenőrző számjegy, ÁFA-kód, területi kód) | read | 1 önálló | – | **önálló** |
| `text.check` | magyar helyesírás-ellenőrzés gyakori hibákra, javaslattal (text) – szabályalapú, modell nélkül | read | 1 önálló | – | **önálló** |
| `text.humanize` | szöveg emberibbé tétele: gépies fordulatok kiszedése, tartalom változatlan | read | 1 önálló | – | **önálló** |
| `text.polish` | magyar szöveg csiszolása: udvarias üzleti (magázó) vagy baráti hang, angolos fordulatok, tipográfia (text, tone?) | read | 1 önálló | – | **önálló** |
| `text.summarize` | szöveg összefoglalása megadott hosszra (text, words?=60) – az idegen szövegnek nincs eszköze | read | 1 önálló | – | **önálló** |
| `time.now` | aktuális dátum és idő | read | 1 önálló | – | **önálló** |
| `tool.from_flow` | meglévő lánc saját eszközként, rövid néven (name, flow) | write | 2 értesít | – | **értesít** |
| `tool.list` | saját eszközök (szkriptek és lánc-eszközök) | read | 1 önálló | – | **önálló** |
| `tool.make` | saját eszköz egy mondatból: Steve megírja, Sentinel ellenőrzi, jóváhagyással bekötöm (name, task) | write | 3 jóváhagyás | – | **jóváhagyás** |
| `tool.run` | saját eszköz futtatása homokozóban (name) – mindig jóváhagyással | write | 3 jóváhagyás | – | **jóváhagyás** |
| `trace.list` | az utolsó kérések nyomvonala: útvonal, eszközök, jóváhagyás, idő, modellhasználat (n?) | read | 1 önálló | – | **önálló** |
| `trend.digest` | heti trend-összefoglaló a követett témákról a hírekből (topics?: új témák vesszővel, days?=7) | read | 1 önálló | – | **önálló** |
| `trend.topics` | követett trend-témák (action: list | add | remove, topic?) | write | 2 értesít | – | **értesít** |
| `ultron.backup` | helyi adatbázis-mentés most | write | 2 értesít | – | **értesít** |
| `ultron.rerun` | hibás ütemezett feladat egyszeri újrafuttatása (name) | write | 2 értesít | – | **értesít** |
| `ultron.status` | Ultron háttérfelügyelet: Forge, mentés, lemez, napló, frissítés állapota | read | 1 önálló | – | **önálló** |
| `ultron.update_check` | újabb kiadás keresése és letöltése (telepíteni nem telepít) | write | 2 értesít | – | **értesít** |
| `ultron.update_status` | távfrissítés állapota: futó és várakozó verzió | read | 1 önálló | – | **önálló** |
| `ultron.usb_backup` | titkosított mentés a kijelölt pendrive-ra (drive?) | write | 3 jóváhagyás | – | **jóváhagyás** |
| `unit.convert` | mértékegység-váltás (value, frm, to): tömeg, hossz, térfogat, terület, darab | read | 1 önálló | – | **önálló** |
| `uptime.watch` | https-cím elérhetőségének figyelése (url, label?), stop=1: leállítás; url nélkül: az állapotlista | write | 2 értesít | – | **értesít** |
| `vat.calc` | ÁFA-számítás: nettó→bruttó vagy gross=1 esetén bruttó→nettó (amount, rate?=27) | read | 1 önálló | – | **önálló** |
| `vault.import` | Obsidian-tár (mappa) betöltése a tudástárba: címkék, [[hivatkozások]], törött és árva jegyzetek – a tárat csak olvassa (path, collection?) | write | 2 értesít | – | **értesít** |
| `vision.describe` | kép leírása vagy kérdés egy képről helyi képmodellel (path, question?) | read | 1 önálló | – | **önálló** |
| `vocab.add` | szókártya felvétele (term, meaning) | write | 2 értesít | – | **értesít** |
| `vocab.card` | szókártyák a saját angol leveleidből (days?=7, text?) | write | 2 értesít | – | **értesít** |
| `vocab.quiz` | angol szókártya-kvíz (n?=5) | read | 1 önálló | – | **önálló** |
| `voice.speak` | szöveg felolvasása hangfájlba (Piper), a Kimenet mappába (text, name?) | write | 2 értesít | – | **értesít** |
| `voice.status` | a hang állapota: beszédfelismerés (whisper.cpp) és felolvasás (Piper) telepítve van-e | read | 1 önálló | – | **önálló** |
| `voice.transcribe` | hangfájl átírása szöveggé helyben (whisper.cpp), jegyzetbe (path) | write | 2 értesít | – | **értesít** |
| `watch.calendar` | Wong naptár-szinkron: külső naptárak beolvasása, ütközések (now?=1: futtasd most) | read | 1 önálló | – | **önálló** |
| `watch.fx` | Falcon árfolyamfigyelő (MNB): állapot, legutóbbi árfolyamok, küszöb (now?=1: futtasd most) | read | 1 önálló | – | **önálló** |
| `watch.inbox` | Ant-Man beérkező-figyelő: figyelt számlamappa és számla-levélmappa (now?=1: futtasd most) | read | 1 önálló | – | **önálló** |
| `watch.mail` | Quicksilver levélfigyelő: állapot és legutóbbi eredmény (now?=1: futtasd most) – csak feladó és tárgy | read | 1 önálló | – | **önálló** |
| `watch.status` | a négy figyelő (Quicksilver, Falcon, Wong, Ant-Man) állapota egy listában | read | 1 önálló | – | **önálló** |
| `weather.air` | levegőminőség és pollen (place?) | read | 1 önálló | – | **önálló** |
| `weather.alerts` | figyelmeztetés az előrejelzésből saját küszöbökkel – nem hivatalos (place?) | read | 1 önálló | – | **önálló** |
| `weather.forecast` | előrejelzés 7 napra (place?, when?: ma/holnap/hétvége/1–7) | read | 1 önálló | – | **önálló** |
| `weather.history` | múltbeli nap időjárása (date?: ÉÉÉÉ-HH-NN, alap: tavaly ma; place?) | read | 1 önálló | – | **önálló** |
| `weather.now` | időjárás most (place?: alapból a beállított város) | read | 1 önálló | – | **önálló** |
| `weather.outfit` | öltözködési tanács az előrejelzésből (when?: ma/holnap, place?) | read | 1 önálló | – | **önálló** |
| `weather.plan` | melyik nap a legjobb egy szabadtéri programra a következő 7-ből (activity?, place?) | read | 1 önálló | – | **önálló** |
| `web.read` | weboldal letöltése és olvasása tiszta szövegként (summary=1: rövid összefoglaló) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `workday.calc` | munkanap-számítás magyar ünnepekkel (days: +/- munkanap, start?: dátum, alap: ma; end?: két dátum közötti munkanapok) | read | 1 önálló | – | **önálló** |
| `xlsx.chart` | diagram XLSX/CSV-ből új Excel-fájlba – oszlop, vonal vagy kör, szerkeszthető (name, label?, value?, kind?: oszlop|vonal|kör, sheet?) | write | 2 értesít | – | **értesít** |
| `xlsx.pivot` | kimutatás (pivot) XLSX/CSV-ből új fájlba: csoportosítás és összeg/darab/átlag/min/max (name, group?, value?, agg?: összeg|darab|átlag|min|max, cols?, sheet?) | write | 2 értesít | – | **értesít** |
