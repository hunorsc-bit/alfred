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
| `dev.add` | fejlesztési igény rögzítése egy ügynökhöz (agent, text) | write | 2 értesít | – | **értesít** |
| `dev.done` | fejlesztési igény lezárása vagy újranyitása (id, state? done|open) | write | 2 értesít | – | **értesít** |
| `dev.list` | fejlesztési igények listázása (agent?, status? open|done|all) | read | 1 önálló | – | **önálló** |
| `digest.set` | a reggeli összefoglaló be/kikapcsolása (enabled=1/0) és időpontja (at=ÓÓ:PP) | write | 2 értesít | – | **értesít** |
| `digest.status` | a reggeli összefoglaló beállítása: be van-e kapcsolva, mikor jön, mikor futott utoljára | read | 1 önálló | – | **önálló** |
| `doc.check` | dokumentum szerkezeti ellenőrzése: típus, hash, makró/aktív elem, titok (nem vírusirtó) | read | 1 önálló | – | **önálló** |
| `doc.delete` | dokumentum törlése (a .kuka mappába kerül; jóváhagyás kell) | destructive | 3 jóváhagyás | – | **jóváhagyás** |
| `doc.download` | dokumentum letöltése linkről a dokumentum-mappába (url, name?; jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `doc.import` | fájl másolása a saját gépedről a dokumentum-mappába (path: teljes útvonal) | write | 2 értesít | – | **értesít** |
| `doc.list` | a dokumentum-mappa tartalma (query? névszűrő) | read | 1 önálló | – | **önálló** |
| `doc.read` | dokumentum olvasása szövegként (name; summary=1: rövid összefoglaló) – txt, md, csv, json, html, docx, xlsx, pdf | read | 1 önálló | – | **önálló** |
| `doctor.run` | gyors rendszerellenőrzés (adatbázis, titkok, lemez, modell), javítás nélkül | read | 1 önálló | – | **önálló** |
| `mail.draft` | levél mentése piszkozatnak a Gmailben (to, subject, body, attach?; jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `mail.list` | a postaláda legutóbbi levelei (n?, query? feladó/tárgy szűrő, unread=1: csak olvasatlan) | read | 1 önálló | – | **önálló** |
| `mail.read` | egy levél elolvasása (ref: a lista sorszáma); nem jelöli olvasottnak | read | 1 önálló | – | **önálló** |
| `mail.send` | levél elküldése (to, subject, body, attach?; jóváhagyás kell, a teljes szöveg előtte kiírva) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `metrics.show` | hatékonysági mérőszámok: késleltetés, modellhasználat, token/mp, jóváhagyások (days? 1–30) | read | 1 önálló | – | **önálló** |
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
| `oracle.ask_chatgpt` | ChatGPT megszólítása (szövegezés, fogalmazás) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `oracle.ask_claude` | Claude megszólítása (kódírás, hibajavítás, architektúra) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `oracle.ask_gemini` | Gemini megszólítása (friss webes tények, források) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `oracle.status` | internet és külső AI-k elérhetősége | read | 1 önálló | – | **önálló** |
| `reminder.add` | emlékeztető beállítása | write | 2 értesít | – | **értesít** |
| `reminder.delete` | emlékeztető törlése | destructive | 3 jóváhagyás | – | **jóváhagyás** |
| `reminder.list` | emlékeztetők a következő N napban vagy egy napon | read | 1 önálló | – | **önálló** |
| `rose.compare` | termékek/szolgáltatások összehasonlítása online (items: „A|B|C”, criteria?; Gemini, jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `rose.deep` | mély kutatás offline: alkérdések tervezése, Kiwix + saját dokumentumok, egyesített jelentés lefedettséggel | read | 1 önálló | – | **önálló** |
| `rose.research` | offline kutatás a Kiwix tudásbázisban, jelentés blokkokban | read | 1 önálló | – | **önálló** |
| `rose.research_online` | online kutatás a Gemini-vel (jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `rose.trend` | trendfigyelő: mi történt az elmúlt 30 napban egy témában (Gemini, jóváhagyás kell) | external | 3 jóváhagyás | – | **jóváhagyás** |
| `task.add` | feladat létrehozása | write | 2 értesít | – | **értesít** |
| `task.cancel` | feladat megszakítása | write | 2 értesít | – | **értesít** |
| `task.done` | feladat késznek jelölése | write | 2 értesít | – | **értesít** |
| `task.list` | feladatok listája | read | 1 önálló | – | **önálló** |
| `text.humanize` | szöveg emberibbé tétele: gépies fordulatok kiszedése, tartalom változatlan | read | 1 önálló | – | **önálló** |
| `time.now` | aktuális dátum és idő | read | 1 önálló | – | **önálló** |
| `trace.list` | az utolsó kérések nyomvonala: útvonal, eszközök, jóváhagyás, idő, modellhasználat (n?) | read | 1 önálló | – | **önálló** |
| `web.read` | weboldal letöltése és olvasása tiszta szövegként (summary=1: rövid összefoglaló) | external | 3 jóváhagyás | – | **jóváhagyás** |
