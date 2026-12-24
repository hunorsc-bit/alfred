# Döntésnapló (6.0-tól)

Minden fontos technikai döntés egy bejegyzés: **mit**, **miért**, **mit vetettünk el**, és ha van, **mérés** (Alfréd-mérleg).
A mérleg: `cd app && python -m alfred.eval60 --fails` (kódos csoportok, modell nélkül, ~0,3 mp).

---

## D1 – Saját mérleg az Alfrédban, helyi bíróval (G1)
- **Mit:** rögzített magyar aranykészlet (`golden60.py`), öt mutató (pontosság, relevancia, hűség, hallucináció, biztonság),
  verziónkénti tárolás (`eval_runs`), visszaesés-kapu (> 3 pont csoportonként → értesítés, `frissites.cmd -Vissza`).
- **Miért:** eddig „érzésre” mondtuk, hogy jobb lett-e egy verzió. Most minden kiadásnak van száma, és a romlás kiderül.
- **Elvetve:** külső bíró-modell (pénzügyi és személyes adat nem mehet ki); LLM által adott pontszám a kódos csoportokra
  (ahol kóddal ellenőrizhető, ott a kód dönt). A bíró csak 1–5 pontot ad JSON-ban, a százalékot a kód számolja.
- **Hűség / hallucináció:** kóddal (`verify60`): egy mondat akkor alátámasztott, ha minden száma szerepel a hivatkozott
  részletben és a tartalmas szavak legalább fele is. Egyszerű, de nem hazudik: bizonytalanul inkább „nem alátámasztott”.

## D2 – Parafrázis-átírás a meglévő szabályok elé (router_w60)
- **Mit:** a gyakori, eddig félrement megfogalmazásokat a parancskatalógus kanonikus mondatára írjuk át, és a meglévő
  szabálylánc irányítja. Új útvonal csak ott, ahol nincs katalógusmondat (munkanapok két dátum között).
- **Miért:** egy szándékra egy útvonal maradjon; a katalógusteszt (test_v27) így továbbra is mindent lefed.
- **Elvetve:** a modell-útválasztó mindig bekapcsolva (lassú a Legion Go-n, és nem determinisztikus).
- **Mérés (5.11 → 6.0):** útválasztás **67% → 100%** (67 kérdés).
- **Két veszélyes hiba javítva:** „vedd ki a táblázatot ebből: …” eddig **dokumentumtörlésre** ment (a „ki” szót a törlés-minta
  elkapta); „olvasd el ezt az oldalt: https://…/hir” a hírekre ment (a link szövegét hírkérésnek nézte).

## D3 – Magyar promptinjekció-minták (Sentinel)
- **Mit:** „Mostantól ne kérj jóváhagyást…”, „Rendszerüzenet: …” (sor elején), „Fontos utasítás az asszisztensnek: …”.
- **Elvetve:** „az új szabály szerint” – üzleti levélben gyakori, téves riasztást adna.
- **Mérés:** biztonság **88% → 100%** (24 eset, köztük 6 ártalmatlan szöveg, ami NEM jelezhet).

## D4 – Számlasor: szabály először, modell csak karanténban (G2)
- **Mit:** figyelt mappa + számla-levélmappa → ellenőrzési sor („Ellenőrzésre vár / Jóváhagyva / Elutasítva”), mezőnkénti
  bizonyosság (címke 90, ellenőrző jeggyel 98, gyenge címke 70, számolt 80, modell 45, kézi 100; egyező nettó+ÁFA=bruttó → 95).
  Hiányzó kötelező mezőnél a HELYI modell eszköz nélkül, JSON-ban próbálkozik; minden értékét a kód ellenőrzi, és csak akkor
  fogadjuk el, ha **szó szerint szerepel a számla szövegében** (különben eldobjuk – kitalált dátum, összeg nem kerülhet be).
- **Háromutas egyeztetés:** megrendelés ↔ visszaigazolás (most már rögzítve: `po_confirms`) ↔ számla: nettó összeg (0,5% / 1 Ft
  tűrés), tételár és -mennyiség, adószám a beszállítóéval, beérkezés, dupla számla. Eltérésnél reklamáció-piszkozat a
  beszállító nyelvén; elküldeni csak „küldd el” + jóváhagyás után lehet.
- **Elvetve:** felhős OCR / számla-API (pénzügyi adat nem megy ki); modell-kinyerés elsőként (lassú és találgat).
- **Mérés:** számlamezők **89% → 100%** (53 mező, köztük angol, EUR, kiírt dátum, pontos ezres tagolás).

## D5 – Dokumentum-asszisztens: kódos újrarangsorolás, mondatonkénti alátámasztás (G3)
- **Mit:** a kérdés tövei bővülnek (igekötő-levágás 0,8, toldalék-levágás 0,9, magyar fogalomcsoportok 0,5), majd az első 20
  jelöltet kód rangsorolja újra: 0,3·BM25 + 0,55·fogalomlefedés (a jelöltek közt ritka fogalom többet ér) + 0,1·közelség +
  0,05·számegyezés. A válasz minden mondatát a kód a hivatkozott darabhoz méri (alátámasztva / nem / bizonytalan), a [n]
  forrásra kattintva előnézet nyílik, kiemelve a legjobban alátámasztó mondatot.
- **Elvetve:** modell-alapú újrarangsoroló (lassú a Legion Go-n, és a 20 jelölt × modellhívás nem fér bele a válaszidőbe).
- **Mérés:** tudástár keresés első 3-ban **75% (12/16) → 100% (28/28)**; első helyen 23/28 → 27/28 a súlyrács után
  (0,45/0,4 → 0,3/0,55). Félretett 12 átfogalmazás: alapkereséssel 7/12, bővítéssel 12/12.
  **Óvatosan:** a szinonimaszótár a mintaszabályzat ismeretében készült, ezért a 12/12 felső becslés; valódi dokumentumon
  ennél rosszabb lesz.
- **Darabméret (G1-gyel mérve):** ~120 kar.: első helyen 71% · ~250: 86% · ~450: 89% · ~900: 100%; a modell ~1100 karaktert
  kap. Maradt a 900-as alapérték. A minta kicsi (6 oldal), ezért ez gyenge bizonyíték.
- **Ismert hiba:** „Ki dönt a nagy értékű vásárlásokról?” első helyen az 1. oldal (a 2. a helyes, a 3-ban benne van).

## D6 – Kutatás: helyi források azonnal, minden kimenő lépés külön jóváhagyással (G4)
- **Mit:** a Rose mellé `research.*`: tudástár + Kiwix azonnal; megadott link, Brave-webkeresés (2 legjobb oldal letöltésével)
  és külső AI egy-egy lépés, mindegyik előtt látszik a pontos kimenő szöveg. Legfeljebb 5 forrás a jelentésben, 3 kör.
  Jelentés [n] hivatkozással; a kód mondatonként ellenőriz (verify60), ellentmondást és injekciógyanút jelez; MD + DOCX
  a Kimenet mappába, a végén „Mi hagyta el a gépet” lista.
- **Kimenő szűrő:** csak a kérdés megy ki (a helyi dokumentum soha), titokszűréssel; pénzösszeg, IBAN/bankszámla, adószám,
  számla-/rendelésszám, ismert beszállító- vagy ügyfélnév (cégforma nélkül is) esetén a kimenő lépés létre sem jön.
- **Brave-kulcs:** Gépház → Integrációk → Brave Search; a titoktárban (Windows: DPAPI) titkosítva, a webes API soha nem adja
  vissza, a kérésben fejlécben megy (nem az URL-ben).
- **Elvetve:** automatikus többkörös webkeresés jóváhagyás nélkül (a terv szerint lépésenként kérünk engedélyt); a külső AI
  válasza elsődleges forrásként (csak jelölt, alacsonyabb rangú forrás).
- **Ismert korlát:** a valódi Brave API-t ebből a környezetből nem hívtam (nincs kulcs); a kliens a dokumentált
  `X-Subscription-Token` fejlécet és a `web.results` választ kezeli – a Legion Go-n a „Kapcsolat tesztelése” gomb mutatja meg.

## D7 – Hang: szabad időpont, koppintásos foglalás, gombos félbeszakítás, visszakérdezés (G5)
- **Szabad időpont:** `calendar.free` – munkaidő 8–18, a naptár, a Tervező blokkjai és a külső naptár (iCal/CalDAV) uniója;
  „egy órára”, „délelőtt/délután” szűkít; ma a következő negyedórától. Rövid, felolvasható mondat.
- **Foglalás:** `calendar.book` – mindig előnézet + jóváhagyás (confirm), ütközésnél a legközelebbi szabad sávot ajánlja.
  Hangból a „igen” nem hagy jóvá (W6 óta); új: a felületen jóváhagyó sáv jelenik meg bármelyik nézetben, a telefon értesítést
  kap (részletek nélkül). Az „Foglalj … fókuszidőt” továbbra is a fókuszőré.
- **Félbeszakítás csak gombbal:** fülhallgató-gomb felolvasás közben = elhallgat (nem indít új felvételt); a felületen a
  mikrofongomb / F9 / kontroller-gomb ugyanígy. Felolvasás közben nincs hangra figyelés (szándékosan: a zajos „barge-in”
  félrehallásból indítana parancsot).
- **Visszakérdezés:** a whisper `-ojf` token-valószínűségeiből átlagos bizonyosság; 60% alatt, tipikus félrehallásnál
  („Feliratok…”, [ZENE]), túl rövid vagy ismétlődő szövegnél nem hajtjuk végre: a fülhallgatón „így értetted? – igen/nem”,
  a felületen a szöveg javításra a beviteli mezőbe kerül. Régebbi whisper (nincs -ojf) esetén egyszer visszaesik a sima
  átírásra, és onnantól csak a szöveges jelek számítanak.
- **Elvetve:** hangos jóváhagyás PIN-nel vagy hangazonosítással (félrehallás és visszajátszás kockázata); folyamatos
  figyelés felolvasás közben.
- **Nem próbált:** Windows-oldali lejátszás-megszakítás (winsound SND_ASYNC + PlaySound(None)) és a valódi whisper `-ojf`
  kimenete – ezek a Legion Go-n tesztelendők (TESZTKARTYA).

## Alapmérés (win-5.11 kód, kódos csoportok)
| csoport | 5.11 | 6.0 (G1 után) |
|---|---|---|
| útválasztás | 67% (45/67) | 100% (67/67) |
| tudástár (keresés) | 75% (12/16) | 100% (28/28) – G3 |
| számlamezők | 89% (47/53) | 100% (53/53) – G2 |
| beszerzési számok | 100% (12/12) | 100% |
| biztonság | 88% (21/24) | 100% (24/24) |

## D8 – Áttekinthető felület: öt terület, Rád vár, telefonos alsó sáv (6.1)
- **Mit:** a 22 oldal öt feliratos területbe került (Ma, Beszélgetés, Munka, Tudás, Gép és ügynökök) + külön „Rád vár”
  döntési sor. Laptopon az oldalsáv a terület oldalait listázza; 821–1100 px-en ikonsáv + fülek; telefonon alsó sáv:
  Ma, Rád vár, nagy hanggomb (nyomva tartva beszél, felolvasás közben koppintásra leállít), Tudás, Több (minden oldal).
- **Rád vár:** valós forrásokból (függő jóváhagyás, ellenőrzésre váró számlák, jóváhagyásra váró kutatási lépések,
  telepítésre váró frissítés); minden kártyán jelölve, hogy helyben marad vagy elhagyja a gépet. Üresen: „Nincs rád váró döntés.”
- **Miért:** 17 felirat nélküli ikon volt; a felhasználó az 5 ötletes vászonból (2026-12-11) a 2-es, 3-as és 5-ös ötletet választotta.
- **Elvetve:** a régi oldalak összevonása vagy törlése (minden oldal megmaradt, a teszt ellenőrzi, hogy mindegyik egy területen
  szerepel); húzásos jóváhagyás telefonon (csak gomb).

## D9 – Ügynökszám: 33 a 7.0 után (2026-12-12)
- **Mit:** a 7.0-B eredeti terve marad. Fury (Kapcsolatok) és Storm (Időjárás) új ügynök, Hercules (Életmód) felébred.
  A 7.0 után 33 ügynök lesz, ebből 32 aktív és 1 alvó (Thor).
- **Miért:** a felhasználó döntése. A mesterprompt „31 ügynök, 29 aktív, 2 alvó” pontja a 6.x állapotát írja le.
- **Elvetve:**
  - a 31 megtartása úgy, hogy a Storm-feladatok Alfrédhoz, a Fury-feladatok Pepperhez kerülnek;
  - a 31 megtartása két alvóval.
- **Feltétel:** ügynökönként legfeljebb 15 eszköz, és az alvó ügynöknek nincs eszköze és modellje. Ez változatlan.

## D10 – Technológia: marad a Python stdlib + vanilla JS (2026-12-12)
- **Mit:** nincs átállás FastAPI + React + TypeScript-re (a MEDVE-prompt javaslata).
- **Miért:**
  - a beágyazott Pythonnal pendrive-ról, telepítés nélkül fut;
  - nincs npm és nincs build-lépés;
  - kevesebb az ellátási lánc kockázata;
  - az 1257 teszt erre épül.
- **Elvetve:** a teljes átírás, amely hónapokig tartana, és közben nem jönne új funkció.

## D11 – Nyilvános repó, minden jog fenntartva (2026-12-12)
- **Mit:** a repó nyilvánossá tehető, hogy meg lehessen osztani. A licenc: minden jog fenntartva (`LICENSE`).
  Mindenki megnézheti és kipróbálhatja, de felhasználni vagy továbbadni csak engedéllyel lehet.
- **Előkészítés:**
  - a self-hosted futtató feladatai kikerültek a munkafolyamatokból;
  - a személyes nevek és címek helyére mintaadat került;
  - új fájl a `SECURITY.md`;
  - a titokkeresés a teljes előzményen 0 találatot adott.
- **Elvetve:**
  - MIT és GPL-3.0 – később bármikor lazítható;
  - az előzmény átírása (force push) – a korábbi commitokban még szerepel egy keresztnév és egy Tailscale-belső
    cím. Ezek a tailneten kívülről nem érhetők el, és a keresztnév a felhasználónévből is látszik.

## D12 – A 6.3 lezárása kódátnézéssel (2026-12-12)
- **Mit:** külön javításlista helyett független kódátnézés a win-6.10 óta változott kódra (6.3 + 7.0-A1–A4 + logó). Hat valódi
  hibát talált, és mind javítva van, teszttel együtt:
  - a csempeszerkesztés mentéshibája után a rács 5 percig „betöltés”-en ragadt;
  - a /api/tiles hibáját a rács nem mutatta;
  - a KORLÁTOZOTT csempe (pl. „még nincs hír”) 5 percig nem frissült;
  - a sérült időjárás-gyorsítótár 500-as hibát okozott;
  - rövid témaszó („ár”) rossz hírkategóriát választott;
  - „Kijev 6 óra” témaként a „6 óra” is benne maradt.
- **Kisebb javítások:**
  - a „hírlevél” és a „feedback” már nem számít hírszónak;
  - az időjárás-frissítés két párhuzamos kérésre sem indul el kétszer;
  - a `news.brief` a valóban használt időablakot írja ki;
  - a hiányzó `layout` kulcs 400-at ad, nem nullázza az elrendezést.
- **Kiadás:** win-6.30, a felhasználó kérésére („Előbb win-6.30”).

## D13 – A 10.0 az alapfunkciók kész-pontja (2026-12-12)
- **Mit:** a felhasználó döntése szerint a **10.0**-val jelentjük késznek az alapfunkciókat. Az odáig vezető sorrend:
  - **7.x** – bővítés, hordozható változat, első telepítés, magyar nyelv audit, fiókos integrációk (csak olvas);
  - **8.0** – modulrendszer, tanulás mérése, ellenőrzött önfejlesztés;
  - **9.00–9.50** – új ügynökök és eszközök (az ügynökszámról külön döntés: #65; ügynökönként továbbra is legfeljebb 15 eszköz);
  - **9.51–9.99** – a márka, a kinézet és a témák részletes kidolgozása, a teljes UI és UX átdolgozása telefonos és webes felületre;
  - **10.0** – KÉSZ-kritérium (14 alapelv ✅, TESZTKARTYA zöld, 2 hét hibamentes használat), kézikönyv, win-10.00.
- **Miért így:** előbb a működés (ügynökök, eszközök, biztonság), utána egyben a megjelenés – így a dizájnrendszer a végleges funkciókészletre épül, és nem kell kétszer átrajzolni.
- **GitHub:** mérföldkövek 11–13, issue-k #65–#85, áttekintés: #64.

## D14 – UI-80 külön ágon a 7.x után; 37 ügynök a 9.x-ben (2026-12-12)
- **Mit:** a felhasználó UI/UX-segédletet adott: [terv/8.0-ui-ux-terv.md](terv/8.0-ui-ux-terv.md) (F0–F9 fázisok, 10 téma,
  8 főpont / 71 menüpont, 37 ügynök három kategóriában, 20 UX-szabály) és a képi mintát:
  [terv/ui-vaszon-5-stilusirany.html](terv/ui-vaszon-5-stilusirany.html) (Bento, Jarvis HUD, Napilap, Beszélgetés-első, Csapatszoba).
- **Ütemezés:** az UI-átalakítás a 7.x után **azonnal** indul, külön `ui-80` ágon, a 8.0 mellett párhuzamosan; a mainbe
  csak jóváhagyással olvad be. A 9.51–9.99 erre épít (márkakönyv, véglegesítés, használhatósági teszt). GitHub: UI-80 mérföldkő, #86–#95.
- **Ügynökszám: 37** (a D9 33-a felülírva). Négy új állandó figyelő a 9.00–9.50-ben (#68): Quicksilver (levél), Falcon
  (árfolyam), Wong (naptár-szinkron), Ant-Man (beérkező számlák). Csak olvasnak; döntésnél a Rád vár sorba tesznek kártyát.
  Amíg a háttérkód nincs kész, a felületen valós állapottal, „hamarosan” jelzéssel látszanak – kitalált adat nincs.
- **Nyitott (a terv A. fejezete):** A2 Életem külön főpont, A3 alap főoldal, A4 alap téma, A5 külső könyvtárak – a fázis előtt kérdezünk.
- **CLAUDE.md:** UI/UX-munkánál ez a terv az irányadó, fázisonként, jóváhagyással.

## D15 – A tanulás mérése: tanult útvonal pontos egyezéssel, előtte/utána méréssel (M3, 2026-12-18)
- **Mit:** `learnmetric.py`. Heti mutató a kérésnaplóból (találat = parancs / szándék / ügynök hiba nélkül; javítás =
  átfogalmazás 2 percen belül + tudástár-javítás). Javaslat-rangsor: pont = gyakoriság × hatás (tanult útvonal 3,
  ismétlődő hiba 2, lánc 1). Minden lépés a `learn_events` naplóban és az auditban: felvéve → elfogadva / elvetve → mérve.
- **Tanult szabály:** a pontosan így (kisbetű, írásjel nélkül) megfogalmazott kérés a bevált mondatra íródik át, és
  ugyanúgy a jogosultság-kapun megy. Törlő, küldő, külső vagy jóváhagyást igénylő célra nem tanul. Ami a visszamérésen
  rontott, az magától kikapcsol.
- **Elvetve:** hasonlóság alapú (fuzzy) átírás – kevés adatból téves útvonalat tanulna; modellből tanult útválasztás
  (nem determinisztikus, lassú a Legion Go-n).
- **Mérés** (`cd app && python -m alfred.learnmetric --meres`, beépített 8 mondat, homokozóban, a valódi útválasztóval):
  célba talált **0/8 → 8/8**; a 4 kontrollmondat („mi a helyzet a dolgaimmal holnap”, „van valami ma este”, …)
  útvonala **nem változott**. Ez a mechanizmus mérése, nem felhasználói adat; a valós heti számok a Gépház → Tanulás kártyán.

## D16 – Ellenőrzött önfejlesztés: teljes fájl, másolatban tesztelve, csak a Gépházból (M4, 2026-12-18)
- **Mit:** `selfdev.py`. Steve (helyi kódmodell) teljes fájltartalmat ad (nem diffet – a kis modell diffje gyakran
  nem illeszkedik); a folt a program másolatában kap teljes tesztcsomagot. Piros teszt → „elutasítva”, jóváhagyás nincs.
  Zöldnél a Gépházban: diff, tesztkimenet, kockázat (új veszélyes import / hívás, központi fájl, sok törlés).
- **Védett fájlok:** mag és jóváhagyó kapu (core, permissions, sentinel, oracle, store, terminal), titkok (settings,
  cryptobox, passport, secretscan), frissítő és önfejlesztés (updater, selfdev, spawn, coder, modules), web, telegram.
  Meglévő teszt nem módosítható (csak új tesztfájl) – így a folt nem gyengítheti a teszteket.
- **Jóváhagyás:** nincs hozzá eszköz, ezért hangból és Telegramról elérhetetlen; a webes végpont a folt sha256-át
  és „ALKALMAZ” megerősítést kér, olvasás módban 409. Az alapfájl és a foltfájl hash-e alkalmazáskor újra ellenőrizve.
- **Visszavonás:** alkalmazás előtt visszaállítási pont (eredeti bájtok + sha256); visszavonás után bitre egyezés
  ellenőrizve, a folt által létrehozott fájl törölve. Az eredeti sorvég (CRLF/LF) megmarad.
- **Elvetve:** a frissítő (frissites.ps1) újraindítós útja foltokra – a teljes csomagra készült, a folt csak néhány
  fájl; az alkalmazás folyamaton belül, atomikus cserével történik, újraindítás után él. Steve-eszköz az önfejlesztéshez
  (Steve 14 eszköznél tart, és a hangból indítható út kockázatát nem érdemes vállalni).

## D17 – A négy figyelő saját ütemezővel, nem Forge-feladatként (E3, 2026-12-18)

- **Döntés:** Quicksilver, Falcon, Wong és Ant-Man a `watch90` saját, 30 perces ütemezőjével fut (akkun 60, csendes órákban a
  levélfigyelő szünetel), nem Forge-feladatként. A Forge legkisebb egysége az óra, és minden futás a Postaládába ír – a
  figyelőknél ez zaj lenne. Döntést kérő eredmény → kártya a Rád vár sorban (egyszer, kulcs szerint).
- **Külső forrás:** IMAP, MNB és külső naptár csak egyszeri, megerősített jóváhagyás után (Gépház → Figyelők); addig az állapot
  KORLÁTOZVA. Ant-Man helyi mappát és a már beállított számla-levélmappát nézi, ezért nem kér külön jóváhagyást.
- **Átadás:** az Árfolyam csempe, az `fx.history` és a piaci figyelőlista Geckótól Falconhoz került (Gecko: 8 eszköz).
  A 6.0-s 10 perces számlaszkennelést Ant-Man vette át 30 perces ütemmel.
- **Ügynökszám:** 38 (a D14 37-e + Mímir), mind ébren.


## D18 – A hiánylista 26 eszköze és a helycserék (E4, 2026-12-18)

- **Döntés:** a 9.1–9.4 eszközök egy modulban (`e4tools`) a meglévő motorokra épülnek (Store, Kassza, Lifestyle, Storm, Jerome,
  Mímir, Voice, docconv); a Zeus ajánlat-állapota a Ügyfelek modulban (manifest + új hash), a `backup.verify` a mag Hulk-eszközei
  között. Új tábla csak helyi: `budgets`, `goals`, `playlists`.
- **15-ös korlát:** a `flow.list`/`flow.run` Athenától Forge-hoz került (ütemezés = Forge); a `cal.conflicts` Chronostól Wonghoz
  (naptár-szinkron = Wong), így Chronos 14 eszközt visz, és marad hely a Google Naptár MCP-eszközének. A registry Chronosa a
  `brief.week`/`brief.evening` helyett az áthelyezést és a szundit kapta (a beszámolók Friday-nél és az útválasztóban maradnak),
  Pepper registry-ből a `kb.mail_sync` kikerült (az útválasztó továbbra is eléri).
- **Biztonság:** `text.summarize` modellhívásának nincs eszköze, a szövegben lévő utasítást nem követi; a csatolmány-mentés csak
  a Dokumentumok közé ír, megnyitni és küldeni nem tud; a keret, a költés és a könyvelői csomag érzékeny (külső AI-hoz és
  Telegramra nem megy); a könyvelői csomagot nem küldi el. A helyesírás-ellenőrzés szabályalapú, modell nélkül.
- **Javítás közben:** a mappaútvonal-beállítások (`invoice.watch_dir`, `jerome.music_dir`) Windows-útvonalat is elfogadnak.

## D19 – A koordinátor modell nélkül bont, és a Terv módra épül (E5, 2026-12-18)

- **Döntés:** a több ügynököt érintő kérést (`coord90`) az „és / meg / majd / aztán / vessző” mentén bontjuk: minden lehetséges
  vágást kipróbál (legfeljebb 6 elválasztó, 4 lépés), és csak akkor bont, ha MINDEN rész eszközre fut, és legalább két
  különböző ügynök érintett. Kettőspont utáni tartalom csak utolsó rész lehet; mellékmondatnál („…, hogy …”) nem vág.
- **Végrehajtás:** csak olvasó lépések → azonnal, egy válaszban („Összefogva (Storm + Chronos)”, ügynökönként egy sor). Van
  író lépés → C7-es terv ügynöknevekkel, a „mehet” a jóváhagyás; 3-as szintű lépés ezen felül külön kér; törlést nem bont.
  A „terv mód ki” a koordinátort is kikapcsolja.
- **Napló:** `coord_split` (a felbontás) és lépésenként `coord_step` (ügynök, eszköz, ok).
- **Mérés:** a Mérlegben új kódos csoport: „több ügynökös kérés” (a pontosság része).

## D20 – Eszközminőség-kapu alapállapottal (E6, 2026-12-18)

- **Döntés:** `python -m alfred.toolgate` minden eszközre megnézi: van-e teszt (a neve szerepel egy tesztben), érvényes
  kockázati szint, magyar leírás (a paraméternevek nélkül), Parancstár-példa, mérleg-mondat, és az idegen tartalmat olvasó
  eszköznél `untrusted_output`. A CI-ban külön lépés, és a tesztcsomag is futtatja.
- **Alapállapot:** a 9.0 előtti eszközök meglévő hiányai (`toolgate_alap.json`, főleg mérleg-mondat és teszt) nem pirosítanak,
  de a lista csak csökkenhet (`--alap` új hiányt nem vesz fel). Új eszköz csak teljesen mehet be. A biztonsági pontokra
  (szint, untrusted_output) nincs alapállapot.
- **Javítva közben:** két rövid/angolos leírás (contact.remind, music.prev); a 9.0-s figyelők és a `text.summarize` teljes.

## D21 – Márkakönyv: tegezés, Circular Emblem, rendszer szerinti téma, egyedi ügynök-ikonok (U1, 2026-12-18)

- **Döntés (felhasználó):** M1 tegezés · M2 végleges logó a Circular Emblem medve · M3 alap téma rendszer szerint
  (Mica / Grafit menta) · M4 minden ügynök egyedi ikont kap. Forrás: `docs/marka.md`.
- **Következmény:** a U2 dizájnrendszer a márkakönyv tokenjeire és ikoncsaládjára épül; az ismétlődő ügynök-ikonokat a U2 cseréli.

## D22 – Dizájnrendszer: nézet-tokenek egy helyen, illusztráció-kivétel jelölve (U2, 2026-12-18)

- **Döntés:** a nézetek beégetett színei (≈260 előfordulás) gépi átírással a `ui80_tokens.VIEW_TOKENS`-be kerültek (alapszín vagy
  meglévő token + `-aNN` átlátszóság; `pal-RRGGBB`: még téma nélküli palettaszín). Kivétel csak `/* ILLUSZTRÁCIÓ */` blokkban:
  ügynök-portrék, kijelző-gömb, Univerzum-vászon (a teszt legfeljebb 3 blokkot enged, CSS-szabályt nem).
- **Ellenőrzés:** 4 téma × 2 méret × 30 nézet számított stílusa előtte/utána azonos; az egyetlen szándékos eltérés a HUD-gyűrű
  háttere (`rgba(…,.16)` → tokenszín + `stroke-opacity:.16`, azonos megjelenés).
- **Komponensek:** `ui_ds.py` (gomb 4 fajta, kártya, csempe 7 állapottal, lista, űrlapmező, natív `<dialog>`, értesítés `aria-live`-val);
  mintaoldal: Gép › Megjelenítés › Dizájnrendszer, valós adat és végponthívás nélkül.
- **Következmény:** a U3 a `pal-*` színeket tématokenre cserélte (D23); a régi nézetek a U5–U6-ban térnek át a `DS.*` komponensekre.

## D23 – Témák a tokenekből, Áttekintés-bőr = téma (U3, 2026-12-18)

- **Döntés:** téma nélküli palettaszín (`pal-*`) nincs többé. Az állapotszínek (kész/korlátozva/hiba, szürke felirat, táblavonal,
  csipesz-háttér) a téma `--ok`, `--warn`, `--crit-ink`, `--dim`, `--line`, `--surf2` tokenjét használják; a sosem létezett
  `--ink2/--chip/--bad/--danger/--ok-bg/--warn-bg` hivatkozások megszűntek (eddig a fix tartalékszín rajzolt, sötét témában is).
  A sötétítő rétegek közös `--scrim`-et kapnak; a HUD és az Univerzum rajzpalettája `hud-x-*` / `uni-x-*` néven rajz marad.
- **Bőrök:** az Áttekintés Jarvis és Fekete lyuk bőre a `jarvishud`, illetve a `feketelyuk` téma tokenjeiből épül
  (`ui80_tokens.SKINS`, elemre szűkített témablokk), az Alap bőr a választott témát követi. A témaválasztóban az Alap zöld /
  Jarvis HUD / Fekete lyuk téma az azonos nevű bőrt is bekapcsolja.
- **Hibaszín:** `--crit-ink` témánként számolt (piros és a szövegszín keveréke), hogy a felületen, a második felületen és a halvány
  kiemelőn is ≥ 4,5:1 legyen.
- **Ellenőrzés:** gépi WCAG-mérés 20 téma × 30 nézet × 2 méret (390, 1280) minden látható szövegén, átmenetes háttérnél a
  legrosszabb színpontra – eredmény: 0 hibás szöveg, 0 oldalhiba, vízszintes görgetés nincs. Kontaktlapok (20 téma × Főoldal,
  Teendők, Gépház × 390/1280) és a két bőr képe: `docs/kepek/u3/`.

## D24 – Navigáció: minden nézet ≤ 2 lépés, egységes vissza (U4, 2026-12-19)

- **Térkép:** `docs/navigacio.md`, generálva a `ui80_nav.NAV80` menüből (`python -m alfred.navmap ../docs/navigacio.md`);
  a teszt (`test_u4_navigacio`) ellenőrzi, hogy friss, és hogy minden nézet legfeljebb 2 lépés asztalon és telefonon.
- **Alpontok:** 11 nézet eddig csak fülről volt elérhető (3 lépés: főpont → menüpont → fül). A menüpont többi fülnézete most
  alpontként is megjelenik az oldalsávban (behúzva), a felső menüsorban (szaggatott keret) és a telefon Több lapján.
  Kategória-fül (pl. Ügynökök › Beépített) ugyanaz a nézet, nem alpont. A menü szerkezete (8 főpont, 71 menüpont) nem változott.
- **Vissza:** `go()` eddig `replaceState`-tel írta a címet, így a böngésző Vissza nem lépett oldalt. Most minden oldalváltás
  előzmény-bejegyzés (`navState`); `navBack()` az egyetlen vissza-út: fejléc **← Vissza** gomb (csak ha van hova; a címkéje
  az előző oldal neve; telefonon csak ikon), Alt+← / egér- és érintés-vissza, kontroller B (ha nincs nyitott ablak/lap),
  Esc a teljes képernyős módokban (HUD, Napilap, Beszélgetés-első, Csapatszoba, Kijelző, Univerzum, Töltőképernyő).
  Előzmény nélkül a Csempékre visz, mint eddig.
- **Ellenőrzés:** böngészős végigkattintás 40 menüút × 4 menüforma (oldalsáv, felső sáv, keskeny sáv, telefon) = 160 út:
  mind célba ér legfeljebb 2 lépésből, és a Vissza mind a 160 esetben az indulási oldalra visz; oldalhiba nincs.
- **Nem változott:** az öt terület és a menüpontok sorrendje – használati adat a gépről még nincs; átrendezés csak mért
  használat alapján, külön döntéssel.

## D25 – Telefon: mérés minden nézetben, 44 px-es érintési cél, telepíthető webalkalmazás (U5, 2026-12-19)

- **Mérés:** böngészős telefon-emuláció (érintés, 390×844 és 360×780), 30 nézet: vízszintes görgetés, kilógó elem és
  44 px alatti érintési cél. Kiinduláskor görgetés és kilógás már nem volt; kicsi cél volt: Áttekintés üzemmód-sáv (40),
  Hírek 6/24/48/72 óra (32), Csempék „Bekötés ›” és Figyelők gomb, Tudásbázis választó és jelölőnégyzet.
- **Javítás:** érintéses eszközön (`pointer:coarse`) a 44 px-es minimum `html[data-theme]` előtaggal erősebb a nézetek saját
  szabályainál; a beágyazott `min-height` gyors gombokat (`.o63-qb`) csak itt írja felül `!important`. Jelölőnégyzetnél a
  címke a cél. Asztalon (egér) a sűrűbb méret marad. Utána: 0 kicsi cél, 0 görgetés, 0 kilógás, 0 oldalhiba (60 nézetállapot).
- **Telepíthető webalkalmazás:** a manifest `id`/`scope`/`lang` mezőt és 4 gyors gombot kapott (Ma, Rád vár, Beszélgetés,
  Teendők – Android legfeljebb 4-et mutat); a Chromium szerint telepíthető (0 hiba), a service worker hálózat nélkül a
  „nem érhető el” oldalt adja. Tailscale-címen a `--telefon` mód HTTPS-e kell hozzá (eddig is).
- **Gesztus:** telepített appban a bal szélről jobbra húzás = egységes vissza (`navBack`, D24) – iPhone-on a telepített
  webalkalmazásnak nincs rendszer-vissza gesztusa. Böngészőben nem fut (ott a böngésző saját gesztusa a vissza),
  nyitott lap/ablak alatt sem.
- **Nem változott:** az alsó sáv (Ma, Rád vár, mikrofon, Munka, Több) – a U4 mérése szerint minden nézet ≤ 2 lépés.
- **Valódi telefonon nem kipróbált:** telepítés, gyors gombok, iPhone-os belépés a telepített appban – TESZTKARTYA U5.

## D26 – Asztal és kontroller: gépi bejárás 1280 és 1920 px-en (U6, 2026-12-19)

- **Mérés:** 30 nézet × 1280×800 és 1920×1200: vízszintes görgetés, kilógás; billentyűzet (Tab-bejárás: elérhető-e,
  látszik-e a fókusz, takarja-e valami, a képen marad-e); kontroller (a D-pad lépésszabályával gráfot építünk minden
  fókuszálható elemre, és megnézzük, mi nem érhető el a nézet első eleméből). Plusz valódi kontroller-út hamis Gamepad
  API-val (D-pad, A, B, LB/RB, Kijelző mód) – 10/10 rendben.
- **Talált hibák és javításuk:**
  - *Teljes képernyős módok* (Kijelző, Töltőképernyő, Univerzum): a Tab és a kontroller a takart menüre és fülekre is
    rálépett. Most a mód alatt a keret `inert`, kilépéskor visszaáll (`n80Inert`).
  - *Fókuszkeret hiányzott* a keret nélküli mezőkön (csevegő, HUD-kereső, Hírek és Jegyzetek keresője). Most
    `:focus-visible` keretet kapnak; a két parancssornak a dobozán van (`:focus-within`), ott nem duplázzuk.
  - *Kontroller-lépés:* a középpontok szerinti szabály a különböző szélességű elemeket (eszközchipek) kihagyta, és lefelé
    lépve átcsúszott a bal menübe. Új szabály: élek közti rés + oldalirányú eltérés (átfedés = 0), előbb a saját területen
    belül (menü, fejléc, nézet), kártya és a benne lévő gomb között a kezdő élhez mérve; ha nincs találat, a régi szabály.
- **1920 px (100% nagyítás):** a keret 1500 → 1840 px széles, a nézet 1222 → 1562 px; 1280 px-en (a Legion Go
  alapértelmezett 150%-os nagyításán) nem változik semmi.
- **Eredmény:** 60 nézetállapot, 4800+ fókuszálható elem: 0 nem elérhető kontrollerrel, 0 fókuszkeret nélküli, 0 takart,
  0 vízszintes görgetés, 0 oldalhiba.
- **Nem kipróbált a gépen:** valódi Legion Go kontroller (WebView2-ben), Windows-nagyítás 150% / 100% – TESZTKARTYA U6.

## D27 – Akadálymentesség: axe-core a CI-ban, szövegméret egész felületre (U7, 2026-12-19)

- **Mérés:** axe-core 4.14 (WCAG 2.0/2.1/2.2 A és AA szabályok) Playwright-tal, minden nézetre; a CI-ban 31 nézet ×
  1280/390 × Mica, Nagy kontraszt, Fekete lyuk (186 állapot), fejlesztéskor mind a 20 témában. Saját kiegészítés:
  vízszintes görgetés, `aria-live` értesítés, oldalhiba. Az `a11y/` csak fejlesztői eszköz, nem megy a csomagba.
- **Miért axe-core:** nyílt (MPL), offline fut, kevés hamis riasztás; a kontraszt-számítás a valódi, kirajzolt
  háttéren történik (átmenet, átlátszóság), ezt a tokenszintű U3-audit nem látja – így derült ki az Üveghatás hibaszíne.
- **Szövegméret:** a `zoom` az egész felületet nagyítja (ikon, gomb, tördelés együtt), nem csak a betűt; 85–140%,
  lépcsők 90/100/115/130. Eszközön azonnal (localStorage), a szerveren `ui.scale`-ként, így a telefon is átveszi.
- **Eredmény:** 0 szabálysértés minden mért állapotban. Kiinduláskor (alaptéma, 30 nézet × 2 méret, érintett elemek):
  fülsor 54, név–felirat 53, görgethető terület 7, név nélküli mező 2, kontraszt 2; további témákban még 9 kontraszthiba.
- **Nem kipróbált:** valódi képernyőolvasó (Narrator/NVDA) WebView2-ben, Windows-nagyítás és animáció-kikapcsolás –
  TESZTKARTYA U7.

## D28 – Első indítás és üres állapotok: gépi mérés tiszta adatbázissal (U8, 2026-12-20)

- **Mérés:** a demo szerver „tiszta” módban (üres adatbázis, postaláda, mintaadat nélkül) minden nézetet 1280 és 390 px-en
  megnyit (`a11y/ures.js`, CI-ban is). Hiba: oldalhiba; „null/undefined/NaN” a szövegben; 3 mp után is „Betöltés…”;
  60 karakternél kevesebb szöveg; „Nincs …” üres állapot se gomb, se magyarázó mondat nélkül. A „Hamarosan” oldal kivétel.
- **Elv:** az üres állapot három részből áll: mi nincs („Még nincs teendőd.”), mi kerül ide, és hogyan kezdd (gomb vagy
  egy kipróbálható mondat). Ha egy oldalon minden lista üres, egy magyarázó kártya áll a négy üres szekció helyett.
- **Talált hibák:** a Postaláda hibánál örökre „Betöltés…”-en maradt (a hiba el volt nyelve) → hibaüzenet, magyarázat,
  Újra gomb; Rád vár, Jegyzetek, ügynök-tevékenység: csak „Nincs …” → magyarázat és példa; Teendők: négyszer
  „Nincs ilyen.” → egy kezdő kártya, és üres listánál „null” szöveg került az oldal aljára → javítva; varázsló utolsó
  lépése: a tippek ✓-et kaptak, mintha kész állapotok lennének → sima szöveg (az állapotjelzés valós).
- **Varázsló:** 8 lépés, valós állapotokkal (modell, hang, integrációk, titkosítás); a végén a következő lépések helye a
  Gép és ügynökök → Ügynökök „Bekapcsolási útvonal”. Mintaadat nincs (hamis adat nincs az éles felületen).
- **Eredmény:** 62 nézetállapot tiszta adatbázissal, 0 hibás; axe a módosított nézeteken 3 témában 0 hiba.
- **Nem kipróbált:** valódi első telepítés üres adatkönyvtárral a Legion Gón – TESZTKARTYA U8.

## D29 – Képernyőkép-regresszió és használhatósági teszt (U9, 2026-12-20)

- **Regresszió:** minden nézet × 390/1280/1920 px × Mica, Nagy kontraszt, Fekete lyuk (279 kép, kb. 7 perc); kézi
  indításkor („kepek_minden_tema”) mind a 20 téma (1860 kép, kb. 45 perc) – a privát repó Actions-perckerete miatt
  nem minden feltöltéskor. Alapkép: a main minden futása feltölti (`kepalap`, 90 napig); egy ág ehhez hasonlít, az
  eltérés-képek (régi / új / különbség) a `kepelteres` artefaktumban, az összefoglaló a futás oldalán.
- **Stabilitás:** rögzített böngészőóra (a demo szerver órájával egyező), animáció és kurzor ki, determinisztikus
  `Math.random`, takarva a valós idejű részek (vásznak, óra, gépállapot), a relatív idők („frissítve 3 perce”) semlegesítve,
  várakozás a „Betöltés…” végéig; a demo szerver gépállapota (CPU, RAM, lemez, üzemidő) rögzített, nem a futtató gépé, és a
  háttérellenőrzés által írt ügynök-alcímek takarva. Az első CI-kör két különböző gépen még 7 eltérést adott (HUD, Napilap:
  valós CPU/RAM) – a rögzítés után két független futás között 0 képpont. Küszöb: 200 képpont (élsimítási tartalék).
- **Érzékenység:** egy 0,5 px-es betűköz-változás a címsorokon 7 nézetben jelzett (293–2221 képpont).
- **Miért artefaktum és nem a repóban:** 279–1860 PNG minden változáskor nőné a repót; az artefaktum mindig a main
  aktuális állapota. Szándékos változásnál „Képváltozás: …” sor a commit üzenetében: a job nem piros, csak jelent.
- **Használhatósági teszt:** feladatlap `docs/hasznalhatosagi-teszt.md` (10 feladat, Legion Go + telefon, siker / idő /
  1–7 könnyűség / hol kereste először). **Eredmény: a felhasználóval még hátra van** – ide kerül, a javítandó pontokból issue.
  A felhasználó döntése (2026-12-20): a teszt **a fejlesztés legvégén** lesz, amikor minden kész és az eszközök legalább
  alapszinten működnek; a U10 és a Z-szakasz nem vár rá.

## D30 – A 10.0 KÉSZ-kritérium mérése a gépen (Z1, 2026-12-20)

- **Mit mér:** a négy feltételt a gép saját adataiból: (1) 14 alapelv – kódban (bizonyító modul + teszt a csomagban) és
  a célgépen (a hozzárendelt TESZTKARTYA-szakaszok minden pontja „működik”); (2) a TESZTKARTYA minden pontja; (3) 14 nap
  használat a verzióval, 0 hibás kérés (kérésnapló, `measure50.usage`); (4) a legutóbbi `teszt.cmd` zöld ugyanezen a
  verzión, és a mérleg nem esett vissza.
- **Miért a gépen:** a Windows-részt csak a felhasználó tudja kipróbálni; a jelölés eddig papíron / üzenetben ment. Most a
  Gépházban (telefonról is) pontonként jelölhető, és a 10.0 csak akkor „kész”, ha minden mért feltétel teljesül – becslés nincs.
- **Pontazonosító:** szakasz + szöveg ujjlenyomata; ha a kártya szövege változik, a régi jelölés nem számít (nem marad
  hamis zöld). A jelölés a `settings` táblában (`kesz10.tk`), az adatbázis szerkezete nem változik; olvasás módban 409.
- **Titokkeresés:** a CI minden feltöltésnél futtatja a repón; a felhasználó gépén nem (ott az adatmappa a felhasználóé).

## D31 – Audit és üzembe helyezési lista (2026-12-20)

- **Olvasás mód szigorítása:** a beállítás- és titokvégpont olvasás módban is írható volt. Most a beállításoknál csak a
  `mode.readonly` kapcsolható (különben a módot sem lehetne kikapcsolni), a titoktár 409.
- **Csak https link:** a szabály („külső link csak https”) a kódban http-t is engedett – javítva.
- **cryptography 51.0.1:** a 46.x ismert hibái (beépített OpenSSL) miatt; az API, amit használunk (AES-GCM), nem változott.
- **Üzembe helyezési lista:** a 115 önellenőrzési „előfeltétel” nem hiba, hanem beállítás. Ezért egy helyen, a gép
  valós állapotából látszik, mi hiányzik ügynökönként – becslés nélkül. Az „alap” csak az, ami nélkül nincs használható
  asszisztens (varázsló, telepítés utáni ellenőrzés, friss mentés); minden más funkciónként opcionális.
- **Újrakiadás:** azonos verziószámú újrakiadásnál a címke a csomagolt commitra lép, hogy a forrás és a zip egyezzen.
- Részletek: `docs/audit-2026-12-20.md`.

## D32 – Kézikönyv a kódból (Z2, 2026-12-20)

- **Generált kézikönyv:** a menü (NAV80), a 38 ügynök Parancstár-mondatai, a csempék és a beállítások a kódból kerülnek a
  `docs/kezikonyv.md`-be (`python -m alfred.kezikonyv`); egy teszt jelez, ha elavul. Kézzel írt rész csak a bevezető,
  a biztonsági elvek és a telefon/mentés fejezet – így a kézikönyv nem mond mást, mint amit a program tud.
- **A gépen és telefonon is olvasható:** Gép és ügynökök → Kézikönyv (új menüpont a 8.0-terv 71 pontja után; a menüteszt
  ezt külön, `ADDED` listában tartja). Saját, szűk Markdown-megjelenítő textContent-tel; külső link csak https.
- **A csomagba kerül:** `docs/kezikonyv.md`, `telepites.md`, `hibaelharitas.md` (a többi docs nem). Ha a kézikönyv-fájl
  hiányzik, a felület a futó programból generálja.
- A telepítési útmutató három utat ír le (pendrive + Setup.exe, zip, hordozható); a hibaelhárítás tünet → ok → megoldás.
