# Alfréd – felhasználói kézikönyv

> Generált fájl (`python -m alfred.kezikonyv ../docs/kezikonyv.md`) a futó program menüjéből, ügynöklistájából,
> Parancstárából, csempéiből és beállításaiból. Verzió: win-10.00. Telepítés: [telepites.md](telepites.md) ·
> hibák: [hibaelharitas.md](hibaelharitas.md). Alfrédben: **Gép és ügynökök → Kézikönyv** (telefonon is).

## 1. Mi az Alfréd

Helyben futó, magyar AI-asszisztens. A modellek (Ollama) és az adataid a gépen maradnak; internetre csak az megy ki,
amit kifejezetten kérsz (hírek, időjárás, árfolyam, webkeresés), külső AI-hoz pedig csak jóváhagyással.
38 ügynök dolgozik neked; mindegyiknek saját területe és legfeljebb 15 eszköze van. Te Alfréddel beszélsz –
ő adja tovább a kérést a megfelelő ügynöknek.

## 2. Első lépések

1. **Indítás:** asztali ikon „Alfred”, vagy `menu.cmd → 4` (ablak), `menu.cmd → H` (háttérben, `Ctrl+Alt+A` nyitja).
2. **Varázsló:** első indításkor magától jön (név, megszólítás, munkastílus). Újra: Gépház → Beállítások → `ui.onboarded` = 0.
3. **Üzembe helyezés kártya** (Gép és ügynökök → Beállítások, a Gépház tetején): soronként megmondja, mi kész és mi hiányzik
   (modell, mentés, telefon, Telegram, levél, naptár, hang…), mellette a teendővel.
4. **Első mondatok** – írd vagy mondd:
   - `mi a mai napom?` · `reggeli összefoglaló`
   - `holnap 9-kor fogorvos` · `emlékeztess 15 perc múlva a teára`
   - `mutasd a híreket` · `időjárás Pécsen`
   - `mentés most` (adatbázis-mentés) · `/sugo` (rövid parancslista)
5. **Parancstár:** az összes mondat ügynökönként – az Áttekintés (Kijelző mód) Parancstár paneljén, vagy írd:
   `/parancsok` (szűrve: `/parancsok pepper`).

## 3. Hogyan dolgozik – jóváhagyás és biztonság

- Minden eszköznek kockázati szintje van: **olvas** (semmit nem változtat) · **ír** (helyi adatot módosít) ·
  **külső** (a gépen kívülre szól) · **pusztító** (töröl vagy felülír).
- Ami nem csak olvas, az a **Rád vár** sorba kerül, vagy előtte megkérdez: mit, kinek, mi lesz a következménye.
  Levél **küldése**, törlés, külső AI mindig jóváhagyással megy.
- Hangból és Telegramról pusztító művelet soha nem fut. A Telegram csak zárt parancskészletet fogad (`/sugo`).
- Pénzügyi adat (kiadás, számla, ajánlat összegei) külső AI-hoz és Telegramra soha nem megy.
- Idegen tartalmat (levél, weboldal, dokumentum) olvasó modell nem kap eszközt – egy levél nem tud „parancsot adni”.
- **Csak olvasás mód** (Gépház → `mode.readonly`, vagy `menu.cmd → B`): semmi nem módosítható, hibakereséshez.
- **Vészleállítás:** a felső sáv **STOP** gombja, vagy mondd / írd: `vészleállítás`, `állj le`.
- Állapotjelzés mindenhol valós: **KÉSZ** (működik), **KORLÁTOZVA** (hiányzik valami – a csempe megmondja, mi),
  **ALSZIK** (nincs bekapcsolva, nincs eszköze és modellje).

## 4. A felület – menü

Nyolc főpont; minden nézet legfeljebb két lépés. Asztalon oldalsáv (vagy keskeny sáv / felső sáv – Beállítások →
Megjelenés), telefonon alsó sáv + Több lap. `Ctrl K`: keresés a menüben. Vissza: fejléc „← Vissza”, `Alt+←`,
kontroller B, `Esc`.

### Ma

- **Áttekintés** (Alfréd) – Kijelző mód, Csempék, Alap, Jarvis, Fekete lyuk, Csempék szerkesztése, Widgetek, Csapatszoba
- **Teendők** (Friday) – Ma, Holnap, A héten, Később, Kész
- **Naptár** (Chronos) – Nap, Hét, Hónap, Tervező
- Emlékeztetők és időzítők – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Fókuszidő – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- **Összefoglalók** (Friday) – Napilap, Lista, Reggeli, Esti, Heti

### Rád vár

- **Minden döntés** (Alfréd) – Sürgős, Ma, Később
- **Jóváhagyások** (Alfréd) – Kimenő levél, Külső AI, Fájlírás, Futtatás
- **Számla-ellenőrzés** (Gecko) – Bizonytalan mezők, Eltérések
- **Kutatási lépések** (Rose) – Online keresés, Külső AI
- **Frissítések telepítése** (Ultron) – Letöltve, Megjegyzések
- **Döntésnapló** (Alfréd) – Jóváhagyott, Elutasított

### Beszélgetés

*Csatornák*

- **Alfréd** (Alfréd) – Beszélgetés, Beszélgetés-első, Új beszélgetés, Előzmények, Stílus
- Hangvezérlés – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Levelezés – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- **Postaláda** (Forge) – Ütemezett eredmények, Figyelők jelzései
- **Telegram** (Alfréd) – Parancsok, Napló
*Szövegek*

- Szövegműhely – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Angol – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Külső AI – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)

### Munka

- Munka áttekintés – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
*Beszerzés és pénz*

- **Beszerzés** (Hawkeye) – Beszállítók, Ajánlatkérés, Összevetés, Megrendelések, Visszaigazolások, Késések
- Számlák – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Elemzések – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- **Jelentések** (Athena) – Napi, Heti, Havi, Exportok
*Ügyfelek és papírok*

- Ügyfelek és ajánlatok – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Dokumentumok – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Szerződések – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
*Eszközök*

- Folyamatok és láncok – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Számolók – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Kódolás – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)

### Tudás

- Keresés mindenben – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
*Tár*

- **Tudásbázisok** (Dr. Strange) – Gyűjtemények, Kiwix-letöltés, Indexelés
- **Jegyzetek** (Dr. Strange) – Mind, Címkék, Kitűzött
- Dokumentumtár – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Mentett weboldalak – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- **Emlékek** (Dr. Strange) – Rólam, Ügynökök emlékei, Döntések, Jóváhagyásra vár
*Világ*

- **Kutatás** (Rose) – Új kutatás, Jelentések, Források
- **Hírek** (Vision) – Top 50, Portálok, Követett témák, Hírtérkép
- Trendek – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Ötletek – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)

### Életem

- Kapcsolatok – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Szokások – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Napló és hangulat – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Személyes pénzügyek – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Időjárás – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Árfolyam és piac – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Zene – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)

### Figyelők

- Élő állapot – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
*Állandó ügynökök*

- Levélfigyelő – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Időjárás-figyelő – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Árfolyamfigyelő – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Hírfigyelő – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Trendfigyelő – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Weboldal-figyelő – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Naptár-szinkron – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Beérkező mappa – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
*Motor*

- Ütemezés – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Háttérmunkák – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)

### Gép és ügynökök

*Ügynökök*

- **Ügynökök** (Alfréd) – Fő ügynökök, Al-ügynökök, Állandó ügynökök, Csapattérkép
- **Eszköztár** (Alfréd) – Kiosztás, Korlátok (max. 15)
*Rendszer*

- **Rendszerállapot** (Banner) – Gép, Modell, Energia, Alfréd-mérleg
- Karbantartás – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- Modulok – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- **Frissítések** (Ultron) – Verzió, Visszaállás
*Biztonság*

- Biztonság – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- **Jogosultságok** (Sentinel) – Mátrix, Titkok
*Beállítás*

- **Integrációk** (Banner) – Levél, Naptár, Todoist, Trello, Brave, Telegram, Tailscale
- **Beállítások** (Banner) – Általános, Megjelenés, Hang, Telefon, Alvó mód, Nyelv
- **Kézikönyv** (Alfréd) – Kézikönyv, Telepítés, Hibaelhárítás
- PC-vezérlés – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)
- **Megjelenítés** (Banner) – Kijelző mód, Univerzum, Töltőképernyő, Holografikus HUD, Dizájnrendszer

## 5. Ügynökök

Minden ügynöknél: mire való, és néhány mondat a Parancstárból (a teljes lista a Parancstárban). A mondatban
a `<…>` helyére a saját adatod kerül.

### Alfréd – Alfréd

Főszervező: útválasztás, beszélgetés, jóváhagyó kapu. *(aktív, 15 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `röviden` | Rövid válaszok (2–3 mondat) amíg vissza nem kapcsolod. | ír – jóváhagyással vagy értesítéssel |
| `normál mód` | Visszaáll a teljes hosszúságú válaszra. | ír – jóváhagyással vagy értesítéssel |
| `tervezd meg: <lépés>, majd <lépés>` | Többlépéses kérés: előbb terv (lépés, eszköz, kockázat), „mehet a terv” után lépésenként fut; jóváhagyást kérő lépésnél megáll. Kikapcsolás: „terv mód ki”. | ír – jóváhagyással vagy értesítéssel |
| `hozz létre egy új ügynököt` | Varázsló: név, leírás, kulcsszavak, eszközök – jóváhagyással ment. | ír – jóváhagyással vagy értesítéssel |
| `szerkeszd a <név> ügynököt` | Egyéni ügynök módosítása a varázslóval – önteszttel, hibánál a régi marad. | ír – jóváhagyással vagy értesítéssel |
| `ügynökök listája` | Beépített és egyéni ügynökök. | olvas |
| `töröld a <név> ügynököt` | Egyéni ügynök törlése – mindig jóváhagyással. | pusztító – mindig jóváhagyással |
| `fejlesztési igény <ügynök>: <mit>` | Fejlesztési kérés rögzítése egy ügynökhöz. | ír – jóváhagyással vagy értesítéssel |
| … | további 23 mondat a Parancstárban | |

### Friday – Teendők

Teendők, listák, napirend, esti zárás. *(aktív, 14 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `új feladat: <mit>` | Feladat felvétele (nyitott állapotban). | ír – jóváhagyással vagy értesítéssel |
| `mik a teendőim` | A nyitott feladatok. | olvas |
| `a <szám>-as feladat kész` | Feladat lezárása. | ír – jóváhagyással vagy értesítéssel |
| `napi lista` | Naptár + mai emlékeztetők + nyitott teendők, modell nélkül. | olvas |
| `reggeli összefoglaló` | Mai lista (hétfőn heti terv), olvasatlan levelek, top 5 hír, rendszerállapot – modell nélkül. | olvas |
| `esti zárás` | Mi készült el ma, mi maradt nyitva, holnap; vállalás-javaslatok (csak jóváhagyással lesznek teendők) – modell nélkül. | olvas |
| `heti terv` | A következő 7 nap naptára, emlékeztetői, határidői. | olvas |
| `todoist feladatok` | A Todoist/Trello feladatok. | olvas |
| … | további 5 mondat a Parancstárban | |

### Chronos – Naptár

Naptár, emlékeztető, időzítő, ütközés. *(aktív, 14 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `van szabad időpontom <nap>?` | Szabad sávok munkaidőben (8–18) a naptár, a Tervező, a külső naptár és (ha be van kapcsolva) a Google Naptár alapján; hangból is. „egy órára”, „délután” is megadható. | olvas |
| `foglald le <nap> <idő>: <cím>` | Foglalás ütközésvizsgálattal; mindig előnézet + jóváhagyás. Hangból csak koppintással hagyható jóvá. | ír – jóváhagyással vagy értesítéssel |
| `emlékeztess <mikor>, hogy <mit>` | Pontos időre szóló emlékeztető; a háttérfigyelő 5 mp-enként ellenőrzi. | ír – jóváhagyással vagy értesítéssel |
| `mik az emlékeztetőim` | A nyitott emlékeztetők. | olvas |
| `töröld a <szám>. emlékeztetőt` | Törlés – kiírja, mit töröl, és igent vár. | pusztító – mindig jóváhagyással |
| `<idő> időzítő` | Lejáratkor emlékeztetőként szól (fél óra, másfél óra is jó). | ír – jóváhagyással vagy értesítéssel |
| `vegyél fel a naptárba <mikor> <mit>` | Esemény felvétele. | ír – jóváhagyással vagy értesítéssel |
| `mi van holnap a naptáramban?` | Esemény-lista egy napra vagy időszakra. | olvas |
| … | további 12 mondat a Parancstárban | |

### Gecko – Pénz

Kiadás, havi összegzés, számlasor (bizonyosság, háromutas egyeztetés) – csak helyben, külső AI-nak soha; rögzítés jóváhagyással. *(aktív, 10 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `kiadás <összeg> Ft <kategória>` | Kiadás rögzítése (pénzügyi művelet: jóváhagyással). | ír – jóváhagyással vagy értesítéssel |
| `mennyit költöttem` | A havi kiadások kategóriánként (csak helyben). | olvas |
| `ellenőrzésre váró számlák` | A mappából és levélből érkezett számlák mezőnkénti bizonyossággal. | olvas |
| `jóváhagyott számlák` | A sorból jóváhagyott, nyilvántartásba vett számlák. | olvas |
| `számlamappa átnézése` | A figyelt mappa és a számla-levélmappa új számlái a sorba. | ír – jóváhagyással vagy értesítéssel |
| `tedd sorba a számlát: <útvonal>` | Egy fájl az ellenőrzési sorba. | ír – jóváhagyással vagy értesítéssel |
| `hagyd jóvá a #<n> számlát` | Nyilvántartásba vétel jóváhagyással (Számlák oldalon is). | ír – jóváhagyással vagy értesítéssel |
| `utasítsd el a #<n> számlát` | A számla nem kerül nyilvántartásba. | ír – jóváhagyással vagy értesítéssel |
| … | további 3 mondat a Parancstárban | |

### Pepper – Levelezés

Gmail: olvasás, fogalmazás, küldés CSAK jóváhagyással. *(aktív, 12 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `keress a Gmailben: <szó>` | Gmail-keresés a mcp.toml szerverén át, csak olvasva (az eredmény idegen tartalom). | olvas |
| `nyisd meg a Gmail-levelet: <azonosító>` | Egy Gmail-levél szövege a keresési lista azonosítójával; csak olvasva. | olvas |
| `levél-triázs` | Sürgős / fontos / tájékoztató / mellőzhető – modell nélkül, feladó és tárgy alapján. | olvas |
| `csendes órák <tól>-<ig>` | Ekkor a külső értesítések (Windows, Telegram) várnak; a Postaládába minden bekerül. | ír – jóváhagyással vagy értesítéssel |
| `mutasd a leveleimet` | A legutóbbi levelek a Gmailből, számozva (a levél tartalma külső adat). | olvas |
| `olvasatlan levelek` | Csak az olvasatlanok. | olvas |
| `keress a leveleim között: <szó>` | Feladóra és tárgyra szűr. | olvas |
| `olvasd el a <szám>. levelet` | A lista sorszáma alapján; nem jelöli olvasottnak. | olvas |
| … | további 15 mondat a Parancstárban | |

### Dr. Strange – Tudástár

Jegyzet, dokumentum, emlékezet, egységes keresés. *(aktív, 15 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `importáld az Obsidian-tárat: <mappa>` | Obsidian-tár a tudástárba: címkék, [[hivatkozások]], törött és árva jegyzetek; a tárat csak olvasom. | ír – jóváhagyással vagy értesítéssel |
| `jegyezd meg, hogy <szöveg>` | Időbélyeges jegyzet. | ír – jóváhagyással vagy értesítéssel |
| `mutasd a jegyzeteimet` | A legutóbbi jegyzetek számozva. | olvas |
| `keress a jegyzeteimben: <szó>` | Szövegrészlet alapján keres. | olvas |
| `töröld a <szám>. jegyzetet` | Törlés – kiírja a szöveget, igent vár. | pusztító – mindig jóváhagyással |
| `mutasd a dokumentumaimat` | A dokumentum-mappa tartalma (~/alfred/data/docs). | olvas |
| `keress a dokumentumaim között: <szó>` | Névre szűr. | olvas |
| `olvasd el a <fájl> dokumentumot` | Szövegként: txt, md, csv, json, html, docx, xlsx, pdf (a pdf-hez poppler-utils kell). | olvas |
| … | további 10 mondat a Parancstárban | |

### Rose – Kutatás

Offline (Kiwix) és online kutatás, jelentés forráslistával. *(aktív, 15 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `mély kutatás: <téma>` | Alkérdésekre bontott offline kutatás: Kiwix + a saját dokumentumok, lefedettség-jelzéssel. Hálózatot nem hív. | olvas |
| `Rose, nézz utána: <téma>` | Offline kutatás (Kiwix), blokkokban, forráslistával. | olvas |
| `Rose, nézz utána online: <téma>` | Online kutatás – jóváhagyással. | külső – jóváhagyással |
| `kutass a weben: <kérdés>` | Kutatás forrásokkal: tudástár + Kiwix azonnal, a Brave-keresés lépésenként jóváhagyással; legfeljebb 5 forrás, 3 kör. Pénzügyi és beszállítói adat nem megy ki. | olvas |
| `kutass a weben külső AI-val is: <kérdés>` | Mint fent, plusz egy külső AI-lépés (szintén külön jóváhagyással); a válasza nem elsődleges forrás. | olvas |
| `kutatás <n> lépés <m>` | Egy várakozó kimenő lépés futtatása – előtte megmutatom, pontosan mi megy ki. | külső – jóváhagyással |
| `kutatás <n> még egy kör` | Új kör a lefedetlen részekre (legfeljebb 3). | olvas |
| `kutatási jelentés <n>` | Jelentés [n] hivatkozással, mondatonkénti ellenőrzéssel, ellentmondás-jelzéssel; MD + DOCX a Kimenet mappába. | ír – jóváhagyással vagy értesítéssel |
| … | további 9 mondat a Parancstárban | |

### Vision – Hírek

Magyar hírek, portálok, követés. *(aktív, 13 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `mutasd a híreket` | Top hírek a legutóbbi frissítésből. | olvas |
| `top 10 hír` | A darabszám megadható. | olvas |
| `hírek az Indexen` | Egy portál hírei. | olvas |
| `keress a hírek között: <szó>` | Keresés a letöltött hírekben. | olvas |
| `foglald össze a híreket: <hely vagy téma>` | Összefoglaló a letöltött hírekből (helyi modell, forrásszámokkal); a Hírek → Térkép fülről is. | olvas |
| `Top 25 hírportál` | A portálok listája (népszerűség = becslés). | olvas |
| `hírkövetés állapota` | Hány csatorna működik, mikor frissült. | olvas |
| `frissítsd a híreket` | Letöltés a csatornákról – jóváhagyással. | külső – jóváhagyással |
| … | további 7 mondat a Parancstárban | |

### Veronica – Szövegek

Átfogalmazás, rövidítés, emberibb magyar szöveg. *(aktív, 5 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `humanizáld: <szöveg>` | Gépies fordulatok kiszedése, természetes magyar. | olvas |
| `írd át emberibben: <szöveg>` | Ugyanaz, más megfogalmazással. | olvas |
| `csiszold udvarias üzleti hangra: <szöveg>` | Magázó üzleti hang, angolos fordulatok és tipográfia javítása; a számok nem változnak. | olvas |
| `magyar szövegmérés` | 10 feladat a helyi modellel, nyersen és csiszolva – hibaszám + Excel. | ír – jóváhagyással vagy értesítéssel |
| `foglald össze: <szöveg>` | Összefoglaló adott hosszra; a szövegben lévő utasítást nem követi, eszköze nincs. | olvas |
| `ellenőrizd a helyesírást: <szöveg>` | Gyakori magyar helyesírási hibák javaslattal – szabályalapú, modell nélkül. | olvas |

### Oracle – Külső AI

Külső AI-k hídja (csak kérésre), hálózat- és csatornaállapot. *(aktív, 5 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `van internet?` | Hálózat- és szolgáltatás-állapot. | olvas |
| `Oracle, <feladat>` | Kiválasztja a megfelelő szolgáltatót – jóváhagyással, titok nélkül. | külső – jóváhagyással |
| `kérdezd meg a Claude-ot: <kérdés>` | Claude = kód; ChatGPT = szöveg; Gemini = friss webes tények. | külső – jóváhagyással |
| `kérdezd meg a Nemotront: <kérdés>` | Ingyenes felhős modell (NVIDIA_API_KEY a ~/.config/alfred/oracle.env-ben); jóváhagyással, személyes és pénzügyi adat nélkül. | külső – jóváhagyással |

### Banner – Rendszer

Gép, modell, energia, mérés, vészleállítás. *(aktív, 11 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `modellmérés` | A helyi modellek magyar hibaszáma és válaszideje; a legjobbat ajánlja. | ír – jóváhagyással vagy értesítéssel |
| `mérések összesítője` | Modellek, tudástár-minőség, hang, akku, saját használat napjai. | olvas |
| `Alfréd-mérleg futtatása` | Aranykészlet: útválasztás, tudástár, számlák, beszerzés, biztonság – verziónként tárolva. | ír – jóváhagyással vagy értesítéssel |
| `mérleg modellel is` | A bíró-modelles csoportokkal együtt (szabad szöveg, tudástár-hűség) – több perc. | ír – jóváhagyással vagy értesítéssel |
| `a mérleg eredménye` | Öt mutató és visszaesés az előző verzióhoz képest. | olvas |
| `két modell összevetése` | Ugyanaz az aranykészlet mindkét helyi modellel. | ír – jóváhagyással vagy értesítéssel |
| `rendszerprompt összevetése` | Az alap és az új prompt válaszait a bíró vakon hasonlítja. | ír – jóváhagyással vagy értesítéssel |
| `napi működés` | Kérések, hibák, válaszidők, leggyakoribb eszközök a naplóból. | olvas |
| … | további 5 mondat a Parancstárban | |

### Hulk – Karbantartás

Offline-őr: mentés, diagnosztika (helyreállítás külön jóváhagyással). *(aktív, 6 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `mentés most` | Az adatbázis azonnali mentése a mentések mappába. | ír – jóváhagyással vagy értesítéssel |
| `mentések listája` | A meglévő mentések (legújabb elöl). | olvas |
| `gyors diagnosztika` | Gyors rendszerellenőrzés javítás nélkül (Hulk). | olvas |
| `telepítsd a csomagot: <útvonal>` | .alfred csomag: hash, Sentinel, jóváhagyás. | ír – jóváhagyással vagy értesítéssel |
| `csomagold be: <név>` | Saját eszköz .alfred csomagba (Kimenet mappa) – másik gépre. | ír – jóváhagyással vagy értesítéssel |
| `ellenőrizd a mentést` | Visszaállítható-e a legutóbbi mentés – csak olvasva, visszaállítás nélkül. | olvas |

### Stark – Iroda

Word, Excel, PowerPoint, PDF – új fájlba, szerkesztés előnézettel és jóváhagyással. *(aktív, 15 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `jegyzőkönyv CÍM: JEGYZET` | Összefoglaló, döntések, teendő-javaslatok DOCX-ben. | ír – jóváhagyással vagy értesítéssel |
| `vedd fel a teendőket` | A jegyzőkönyv teendő-javaslatai teendőnek (üres = mind). | ír – jóváhagyással vagy értesítéssel |
| `dokumentum <cím>: <tartalom>` | Új Word-dokumentum a Kimenet mappába. | ír – jóváhagyással vagy értesítéssel |
| `töltsd ki a <sablon> sablont: <mező>=<érték>` | DOCX sablon kitöltése új fájlba. | ír – jóváhagyással vagy értesítéssel |
| `cseréld a <fájl>.docx-ben: <régi> → <új>` | Szövegcsere új fájlba, előnézettel és jóváhagyással. | ír – jóváhagyással vagy értesítéssel |
| `<fájl>.xlsx <cella> legyen <érték>` | Cella módosítása új fájlba, jóváhagyással (képletes munkafüzeten nem). | ír – jóváhagyással vagy értesítéssel |
| `rendezd a <fájl>.xlsx <oszlop> szerint` | Rendezés új fájlba, jóváhagyással. | ír – jóváhagyással vagy értesítéssel |
| `pdf a <fájl>.docx` | PDF az Edge nyomtatásával a Kimenet mappába. | ír – jóváhagyással vagy értesítéssel |
| … | további 7 mondat a Parancstárban | |

### Zeus – Ügyfelek

Ügyfelek, árlista, ajánlat (összegek és ÁFA kódból) – helyben. *(aktív, 12 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `új ügyfél: <név>, <e-mail>` | Felveszi az ügyfelet a helyi nyilvántartásba. | ír – jóváhagyással vagy értesítéssel |
| `ügyfelek` | Az ügyfelek listája. | olvas |
| `ügyfél: <név>` | Egy ügyfél adatai, megjegyzései és ajánlatai. | olvas |
| `ügyfélmegjegyzés <név>: <szöveg>` | Dátummal ellátott megjegyzés az ügyfélhez. | ír – jóváhagyással vagy értesítéssel |
| `töltsd be az árlistát: <útvonal>` | XLSX vagy CSV árlista betöltése (hibás sor kimarad, jelentéssel). | ír – jóváhagyással vagy értesítéssel |
| `árlista` | Az árlista tételei nettó árral és ÁFA-kulccsal. | olvas |
| `árajánlat <ügyfél>: <tételek>` | Ajánlat-tervezet: összegek és ÁFA kódból, DOCX a Kimenet mappába. | ír – jóváhagyással vagy értesítéssel |
| `ajánlatok` | A korábbi ajánlatok listája. | olvas |
| … | további 4 mondat a Parancstárban | |

### Athena – Folyamatok

Számla (kódos ellenőrzéssel), esedékesség, fájlrendezés, riport, láncok. *(aktív, 14 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `ellenőrizd a számlát: <útvonal>` | Mezők és kódos ellenőrzés: nettó+ÁFA=bruttó, adószám, bankszámla. | olvas |
| `vedd fel a számlát: <útvonal>` | Nyilvántartás + emlékeztető az esedékesség előtt (jóváhagyással). | ír – jóváhagyással vagy értesítéssel |
| `számlák` | A nyilvántartott számlák. | olvas |
| `kifizettem a <szám>. számlát` | Fizetettnek jelölés (pénzügyi művelet: jóváhagyással). | ír – jóváhagyással vagy értesítéssel |
| `esedékes számlák` | 3 napon belül esedékes és késedelmes számlák. | olvas |
| `engedélyezd a fájlrendezést itt: <mappa>` | Mappa engedélyezése (csak mozgatás, törlés és felülírás nélkül; jóváhagyással). | ír – jóváhagyással vagy értesítéssel |
| `szabály: <minta> a <mappa> mappából → <cél>` | Rendezési szabály (önműködő: a végére „önműködő”). | ír – jóváhagyással vagy értesítéssel |
| `fájlrendezési szabályok` | A szabályok és az engedélyezett mappák. | olvas |
| … | további 6 mondat a Parancstárban | |

### Hawkeye – Beszerzés

Beszállítók, ajánlatkérés és -összevetés, megrendelés, visszaigazolás, beérkezések – helyben. *(aktív, 15 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `új beszállító: <név>, <e-mail>, <n> munkanap` | Beszállító felvétele (nyelv: .hu → magyar, különben angol). | ír – jóváhagyással vagy értesítéssel |
| `beszállítók` | A beszállítók listája. | olvas |
| `új rendelés <beszállító>: <tételek>, határidő <dátum>` | Rendelés rögzítése a nyilvántartásba. | ír – jóváhagyással vagy értesítéssel |
| `nyitott / késő rendelések` | Rendelések szűrve (nyitott, késik, heti, beérkezett, összes). | olvas |
| `a <szám> megérkezett` | Állapot: visszaigazolva / beérkezett / lezárva / törölve. | ír – jóváhagyással vagy értesítéssel |
| `töltsd be a rendeléseket: <fájl>` | Saját Excel/CSV rendeléslista betöltése fejléc alapján. | ír – jóváhagyással vagy értesítéssel |
| `emlékeztess <n> nappal a <szám> érkezése előtt` | Emlékeztető a várt érkezés előtt. | ír – jóváhagyással vagy értesítéssel |
| `kérj ajánlatot <tétel, mennyiség, határidő> a <beszállítók> cégektől` | Ajánlatkérő levelek beszállítónként, a beszállító nyelvén; küldés külön, jóváhagyással. | ír – jóváhagyással vagy értesítéssel |
| … | további 8 mondat a Parancstárban | |

### Rocket – Elemzések

Költés beszállító/kategória szerint, árelőzmény, ABC-elemzés, megtakarítás – helyben. *(aktív, 9 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `mennyi <összeg> <pénznem> forintban` | MNB-árfolyamon, 30 napos összevetéssel. | olvas |
| `mennyi az euró árfolyam` | MNB hivatalos árfolyam (offline: a legutóbbi tárolt). | olvas |
| `mennyi <összeg> bruttóban` | ÁFA: nettó→bruttó, vagy „bruttó nettója”. | olvas |
| `<érték> <egység> <egység>-ban` | Mértékegység-váltás. | olvas |
| `mennyit költöttünk <időszak>?` | Költés beszállító és kategória szerint, forintosítva (MNB) + Excel. | olvas |
| `<tétel> árelőzménye` | Egy tétel összes eddigi vételára. | olvas |
| `ABC-elemzés <időszak>` | A/B/C beszállítói csoportok a költés alapján + Excel. | olvas |
| `megtakarítás <időszak>` | Az előző vételárakhoz mért megtakarítás. | olvas |
| … | további 1 mondat a Parancstárban | |

### Shuri – Angol

Angol üzleti nyelv: kifejezések, levél-ellenőrzés, fordítás, szókártyák, kvíz. *(aktív, 6 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `hogyan kérjek angolul <mit>?` | Három hangnem: kedves, semleges, határozott. | olvas |
| `ellenőrizd az angolságát: <szöveg>` | Tipikus hibák + javított változat. | olvas |
| `fordítsd angolra: <szöveg>` | Üzleti hangnemű fordítás (helyi modell). | olvas |
| `szókártya: <angol> = <magyar>` | Saját szókártya. | ír – jóváhagyással vagy értesítéssel |
| `készíts szókártyát a leveleimből` | Beszerzési kifejezések a saját angol leveleidből. | ír – jóváhagyással vagy értesítéssel |
| `angol kvíz` | 5 kérdés, ismétlés 1-2-4-8 naponként. | olvas |

### Jarvis – Gép

PC-vezérlés 1. szint: program/fájl megnyitása, fájlkeresés, hangerő, fényerő, képernyőkép. *(aktív, 9 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `mi a helyzet otthon?` | Home Assistant figyelt entitásai a helyi hálózatról, csak olvasva (Gépház → Integrációk). | olvas |
| `home assistant: <entitás>` | Egy Home Assistant-entitás állapota; kapcsolni nem tud. | olvas |
| `nyisd meg az <program>-t` | Ismert program vagy Start menü-parancsikon (tetszőleges parancs nem). | ír – jóváhagyással vagy értesítéssel |
| `keresd meg a gépen a <név> fájlt` | Keresés az Asztalon, Dokumentumokban, Letöltésekben, OneDrive-on. | olvas |
| `hangerő <n>%` | Hangerő (fel / le / némítás is). | ír – jóváhagyással vagy értesítéssel |
| `fényerő <n>%` | Képernyő-fényerő. | ír – jóváhagyással vagy értesítéssel |
| `készíts képernyőképet` | Képernyőkép a Letöltések mappába. | ír – jóváhagyással vagy értesítéssel |
| `mi van a képernyőn?` | Képernyőkép a helyi képmodellnek (pl. Excel-hiba magyarázata); a kép nem megy ki a gépről, és utána törlődik. | olvas |
| … | további 2 mondat a Parancstárban | |

### Steve – Kódolás

Python-szkript helyi kódmodellel: terv → kód → teszt; futtatás csak jóváhagyással. *(aktív, 14 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `weboldal: <név>; cím: …; telefon: …; nyitvatartás: …; szolgáltatások: …` | Egyoldalas HTML a Kimenet mappába – csak a megadott adatokkal, modell és feltöltés nélkül. | ír – jóváhagyással vagy értesítéssel |
| `írj Python-szkriptet, ami <feladat>` | Terv + kód + teszt helyi kódmodellel; nem futtat. | ír – jóváhagyással vagy értesítéssel |
| `futtasd a szkriptet` | A legutóbbi szkript futtatása korlátozott környezetben – mindig jóváhagyással. | ír – jóváhagyással vagy értesítéssel |
| `magyarázd el ezt a hibaüzenetet: <szöveg>` | Magyarázat és javítási javaslat. | olvas |
| `szimbólumok: <fájl vagy mappa>` | Függvények, osztályok, konstansok sorszámmal – csak olvas. | olvas |
| `hol használom a <név> függvényt [<mappa>]?` | Minden előfordulás fájl:sor alakban, a definícióval. | olvas |
| `szkriptek` | Steve szkriptjei és a saját eszközök. | olvas |
| `kösd be a <fájl>.py eszközként: <név>` | Saját eszköz – jóváhagyással. | ír – jóváhagyással vagy értesítéssel |
| … | további 7 mondat a Parancstárban | |

### Atlas – Trendek

Követett témák említései a hírekben, heti trend-összefoglaló. *(aktív, 2 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `heti trend-összefoglaló: <témák>` | Említések a hírekben az előző héthez mérve, forrásokkal. | olvas |
| `kövesd a témát: <téma>` | Téma követése (legfeljebb 20). | ír – jóváhagyással vagy értesítéssel |

### Spectre – Szerződések

Beszállítói ÁSZF ellenőrzőlista: kiemel és kérdést javasol (nem jogi tanács). *(aktív, 2 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `nézd át az ÁSZF-et: <fájl>` | 12 pontos ellenőrzőlista, figyelmeztető jelek, kérdések – nem jogi tanács. | olvas |
| `hasonlítsd össze az ÁSZF-et: <régi> és <új>` | Új, módosult és kikerült mondatok; a kockázatos új részek kiemelve. Nem jogi tanács. | olvas |

### DocOps – Dokumentumok

OCR, mezők, táblázat, besorolás, duplikátum, kitakarás, összevetés + tudástár-gyűjtemények forrásmegjelöléssel – helyben. *(aktív, 15 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `tedd a <gyűjtemény> gyűjteménybe: <fájl>` | Dokumentum a tudástárba (PDF, Office, szöveg; szkennelt PDF és kép OCR-ral). | ír – jóváhagyással vagy értesítéssel |
| `tedd a <gyűjtemény> gyűjteménybe: <mappa>` | Egy mappa betöltése és figyelése (óránként újraindexel). | ír – jóváhagyással vagy értesítéssel |
| `mit ír a <gyűjtemény> gyűjtemény <kérdés>` | Válasz forrásmegjelöléssel: fájl és oldal. | olvas |
| `tudástár: <kérdés>` | Válasz az összes gyűjteményből, forrással. | olvas |
| `keress a tudástárban: <szavak>` | Kulcsszavas + szemantikus találatok. | olvas |
| `kulcsszó a tudástárban: <pontos szó>` | Csak kulcsszavas (pontos) keresés. | olvas |
| `tudástár` | Gyűjtemények, felelős ügynök, hiányzó/változott/duplikált források. | olvas |
| `indexeld újra a tudástárat` | Figyelt mappák változásai és a hiányzó szemantikus index. | ír – jóváhagyással vagy értesítéssel |
| … | további 9 mondat a Parancstárban | |

### Sentinel – Biztonság

Szabályellenőrzés, titokkeresés, promptinjekció-szűrés, naplókeresés, homokozó – csak olvas. *(aktív, 7 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `biztonsági szabály: <eszköz>` | Kockázat, jóváhagyási szint, hang/Telegram korlát, felelős ügynök. | olvas |
| `keress titkot: <mappa vagy fájl>` | Kulcs, token, jelszó minták – az értéket nem írja ki. | olvas |
| `promptinjekció: <szöveg>` | Utasítás-felülírás, rejtett parancs, adatkiszivárogtatás jelei. | olvas |
| `keress a naplóban: <szó>` | Esemény- és kérésnapló + a hash-lánc épsége. | olvas |
| `homokozó` | Steve kódfuttató homokozójának korlátai. | olvas |
| `mérd meg a tudástár minőségét` | Hány javított kérdésnél találja meg a keresés a helyes választ (%). | olvas |
| `biztonsági összefoglaló` | Jóváhagyások, elutasítások, biztonsági események, a napló épsége – 7 napra. | olvas |

### Scout – Webfelderítés

Weboldal olvasása és adatkinyerés (Edge, külön profil), képernyőkép, változásfigyelés – csak https. *(aktív, 7 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `nyerd ki az árakat erről az oldalról: <url>` | Táblázat, ár, elérhetőség, címsor, link – idegen tartalom. | olvas |
| `olvasd el JavaScripttel: <url>` | JavaScriptes oldal Edge-dzsel, külön profillal. | olvas |
| `képernyőkép erről az oldalról: <url>` | Képernyőkép a Kimenet mappába. | ír – jóváhagyással vagy értesítéssel |
| `nyisd meg a böngészőben: <url>` | A saját böngésződben (csak https). | ír – jóváhagyással vagy értesítéssel |
| `figyeld ezt az oldalt: <url> <címke>` | Óránként megnézi, változáskor a Postaládába jelez (legfeljebb 30 oldal). | ír – jóváhagyással vagy értesítéssel |
| `figyelt oldalak` | A figyelt oldalak és az utolsó változás. | ír – jóváhagyással vagy értesítéssel |
| `pillanatkép: <https-url>` | Az oldal szövege Markdownként a Kimenet mappába, összevetve az előzővel. | ír – jóváhagyással vagy értesítéssel |
| `mentsd a <gyűjtemény> gyűjteménybe ezt az oldalt: <url>` | Weboldal szövege a tudástárba (promptinjekció-szűréssel). | ír – jóváhagyással vagy értesítéssel |

### Forge – Ütemezés

Csak olvasó eszközök ütemezett futtatása, eredmény a Postaládába – írni, küldeni, törölni nem tud. *(aktív, 12 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `láncok` | A beépített és saját láncok, legutóbbi futások. | olvas |
| `futtasd a NÉV láncot` | Lánc indítása: jóváhagyást kérő lépésnél megáll, az igen után folytatja. | olvas |
| `<mikor> <mit> (pl. minden reggel 7:30-kor …)` | Ismétlődő, csak olvasó feladat egy mondatból, jóváhagyással. | ír – jóváhagyással vagy értesítéssel |
| `feladattábla` | Ütemezve / Fut / Jóváhagyásra vár / Kész sávok. | olvas |
| `ütemezd <mikor>: <név> – <eszköz> <arg=érték>` | Csak olvasó eszköz ütemezése, előnézettel és jóváhagyással. | ír – jóváhagyással vagy értesítéssel |
| `ütemezett feladatok` | Feladatok, következő és utolsó futás. | olvas |
| `futtasd most: <név>` | Azonnali futtatás. | olvas |
| `szüneteltesd az ütemezett feladatot: <név>` | Szünet; „folytasd az ütemezett feladatot: …”. | ír – jóváhagyással vagy értesítéssel |
| … | további 4 mondat a Parancstárban | |

### Ultron – Háttérmunkák

Háttérfelügyelet szigorú engedélylistával: figyel, hibás feladatot egyszer újrafuttat, újraindexel, helyben ment, frissítést LETÖLT – telepíteni, törölni, küldeni nem tud. *(aktív, 6 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `ultron állapot` | Forge, mentés, lemez, napló, frissítés – egy pillantásra. | olvas |
| `van új frissítés?` | Keres és letölt (sha256-tal ellenőrizve); telepíteni csak a felületen, jóváhagyással. | ír – jóváhagyással vagy értesítéssel |
| `frissítés állapota` | Futó és várakozó verzió, utolsó telepítés. | olvas |
| `futtasd újra a hibás feladatot: <név>` | Hibás ütemezett feladat egyszeri újrafuttatása (naponta egyszer). | ír – jóváhagyással vagy értesítéssel |
| `készíts helyi mentést` | Adatbázis-mentés a helyi mentések mappába. | ír – jóváhagyással vagy értesítéssel |
| `ments a pendrive-ra` | Titkosított mentés a kijelölt pendrive-ra – előnézettel és jóváhagyással. | ír – jóváhagyással vagy értesítéssel |

### Jerome – Zene

Helyi zenefájlok (hangulat szerint is) és a saját rádiólistád – fiók és felhő nélkül. *(aktív, 12 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `játssz valami <hangulat>` | Helyi zene hangulat szerint (nyugodt, vidám, fókusz, edzés, romantikus). | ír – jóváhagyással vagy értesítéssel |
| `játszd: <előadó/cím/mappa>` | Helyi zene keresés alapján. | ír – jóváhagyással vagy értesítéssel |
| `szüneteltesd a zenét` | Szünet / folytatás (médiabillentyű). | ír – jóváhagyással vagy értesítéssel |
| `következő szám` | Következő szám. | ír – jóváhagyással vagy értesítéssel |
| `előző szám` | Előző szám. | ír – jóváhagyással vagy értesítéssel |
| `állítsd le a zenét` | Leállítás. | ír – jóváhagyással vagy értesítéssel |
| `milyen zenéim vannak` | A zenemappa hangulatok szerint. | olvas |
| `add hozzá a rádiót: <név> – <https-cím>` | Saját rádió felvétele (csak https). | ír – jóváhagyással vagy értesítéssel |
| … | további 5 mondat a Parancstárban | |

### Hercules – Életmód

Szokások sorozattal, napló, hangulat – helyben; esti áttekintés csak kérésre. *(aktív, 15 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `új szokás: <név> [heti N]` | Szokás felvétele; heti cél nélkül napi. | ír – jóváhagyással vagy értesítéssel |
| `megvolt: <szokás>` | Mai pipa (tegnapra: „tegnap megvolt: …”); sorozatot számol. | ír – jóváhagyással vagy értesítéssel |
| `mégsem volt: <szokás>` | A mai pipa visszavonása. | ír – jóváhagyással vagy értesítéssel |
| `szokásaim` | Mai állapot, heti szám és sorozat. | olvas |
| `archiváld a szokást: <név>` | Kikerül a listából, a pipák megmaradnak. | ír – jóváhagyással vagy értesítéssel |
| `napló: <szöveg>` | Naplóbejegyzés mára (tegnapra: „tegnapi napló: …”). Helyben marad. | ír – jóváhagyással vagy értesítéssel |
| `keress a naplómban: <szó>` | Keresés a saját naplódban. | olvas |
| `naplóm` | A legutóbbi naplóbejegyzések. | olvas |
| … | további 7 mondat a Parancstárban | |

### Fury – Kapcsolatok

Kapcsolatok, kit kéne felhívni, születésnapok, ajándékötletek, tartozások – helyben; felvétel jóváhagyással, a tartozás pénzügyi adat. *(aktív, 15 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `új kapcsolat: <név> (<kapcsolat>)` | Felvétel jóváhagyással; helyben, Zeus ügyfeleitől külön. Import nincs. | ír – jóváhagyással vagy értesítéssel |
| `kapcsolataim` | A kapcsolataid listája. | olvas |
| `jegyzet <név>-ról: <szöveg>` | Jegyzet egy kapcsolathoz. | ír – jóváhagyással vagy értesítéssel |
| `mit tudok <név>-ról?` | Adatlap és idővonal. | olvas |
| `kit kéne felhívni?` | Akikkel a megadott gyakoriságnál régebben beszéltél + közelgő születésnapok. | olvas |
| `beszéltem <név>-val` | Rögzíti, hogy ma beszéltetek. | ír – jóváhagyással vagy értesítéssel |
| `hívjam <nevet> havonta` | Gyakoriság: hetente, kéthetente, havonta, negyedévente, évente. | ír – jóváhagyással vagy értesítéssel |
| `vond össze a kapcsolatokat: <A> és <B>` | A második az elsőbe olvad, majd törlődik – jóváhagyással. | pusztító – mindig jóváhagyással |
| … | további 7 mondat a Parancstárban | |

### Mímir – Tudástár

A nagy tudástár: link, videó, weboldal, kép, jegyzet → elemzés, kategória, címkék, visszakeresés – helyben (8.06). *(aktív, 9 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `tudástárba vele: <link>` | Weboldal vagy videólink: letöltés (jóváhagyással), elemzés, kategória, címkék. Link nélkül az előzőleg küldött linket/képet veszi. | külső – jóváhagyással |
| `tudástárba vele <kép útvonala>` | Kép a gépről: a helyi képmodell írja le és olvassa ki a szöveget. | ír – jóváhagyással vagy értesítéssel |
| `Mímir, mentsd el: <szöveg>` | Jegyzet vagy bemásolt szöveg a nagy tudástárba, elemzéssel. | ír – jóváhagyással vagy értesítéssel |
| `keresd a nagy tudástárban: <szavak>` | Keresés címben, címkékben, összefoglalóban és a szövegben. | olvas |
| `Mímir, keresd: <szavak>` | Ugyanaz Mímir nevével. | olvas |
| `nagy tudástár` | A legutóbbi bejegyzések. | olvas |
| `nagy tudástár kategóriái` | Csoportok és darabszámuk. | olvas |
| `mutasd a nagy tudástár <szám>. bejegyzését` | Egy bejegyzés: összefoglaló, kulcspontok, forrás. | olvas |
| … | további 2 mondat a Parancstárban | |

### Storm – Időjárás

Időjárás most és 7 napra, levegő és pollen, figyelmeztetés (saját küszöbök), „mint tavaly”, mit vegyél fel – Open-Meteo, kulcs nélkül. *(aktív, 7 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `milyen idő van [<hely>]` | Most: hőmérséklet, hőérzet, szél (Open-Meteo; a hely neve elhagyja a gépet). | olvas |
| `milyen idő lesz holnap / a hétvégén` | Előrejelzés 7 napra; „előrejelzés” a teljes hét. | olvas |
| `levegőminőség [<hely>]` | Európai levegőminőségi index, PM2.5/PM10, pollen (modell, nem mérőállomás). | olvas |
| `lesz vihar?` | Figyelmeztetés 7 napra saját küszöbökkel – nem hivatalos riasztás (az a HungaroMeté). | olvas |
| `milyen idő volt tavaly ilyenkor?` | Archív adat (vagy ÉÉÉÉ-HH-NN), összevetve a maival. | olvas |
| `mit vegyek fel [holnap]?` | Öltözködési tanács az előrejelzésből (helyi szabályok). | olvas |
| `melyik nap a legjobb [<program>ra]?` | A következő 7 nap legjobb 3 napja szabadtéri programra (eső, hőmérséklet, szél). | olvas |

### Herald – Hang

Beszédátírás (whisper.cpp) és felolvasás (Piper) – helyben, felhő nélkül. *(aktív, 3 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `hang állapota` | Telepítve van-e a helyi beszédfelismerés és felolvasás. | olvas |
| `írd át a hangfájlt: <útvonal>` | Helyi átírás (whisper.cpp), az eredmény jegyzetbe kerül. | ír – jóváhagyással vagy értesítéssel |
| `olvasd fel fájlba: <szöveg>` | WAV a Kimenet mappába (Piper, helyben). | ír – jóváhagyással vagy értesítéssel |

### Thor – Ötletek

Ötletnapló címkékkel, ötlet → teendő vagy tervvázlat; heti áttekintés csak kérésre. *(aktív, 10 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `ötlet: <ötlet> [#címke]` | Az ötletnaplóba kerül; a #címkék a szövegből. | ír – jóváhagyással vagy értesítéssel |
| `ötleteim [#címke]` | A nyitott ötletek (elvetett és kész nélkül). | olvas |
| `mutasd a <szám>. ötletet` | Jegyzetek, terv, teendő egy ötletről. | olvas |
| `keress az ötleteim között: <szó>` | Keresés a szövegben, jegyzetben, címkében. | olvas |
| `címkézd a <szám>. ötletet: <címkék>` | Címkék hozzáadása. | ír – jóváhagyással vagy értesítéssel |
| `jegyzet a <szám>. ötlethez: <szöveg>` | Dátumozott jegyzet az ötlethez. | ír – jóváhagyással vagy értesítéssel |
| `vesd el a <szám>. ötletet` | Állapot: elvetve (a listából kikerül, de megmarad). | ír – jóváhagyással vagy értesítéssel |
| `a <szám>. ötletből legyen teendő` | Teendő a Friday-listán, hivatkozással az ötletre. | ír – jóváhagyással vagy értesítéssel |
| … | további 2 mondat a Parancstárban | |

### Quicksilver – Levélfigyelő

Új levelek 30 percenként (csendes órákban szünetel), sürgős és fontos levélnél Rád vár kártya – csak feladó és tárgy, a szöveget nem olvassa. *(aktív, 1 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `levélfigyelő [állapota]` | 30 percenként (akkun 60) nézi az olvasatlan leveleket; sürgős és fontos levélnél kártya a Rád vár sorba. Csendes órákban szünetel. | olvas |
| `futtasd a levélfigyelőt` | Azonnali futás – csak feladót és tárgyat néz, a levél szövegét nem. | olvas |

### Falcon – Árfolyamfigyelő

MNB-árfolyam, figyelt devizák, 30 napos trend; küszöb fölötti napi változásnál Rád vár kártya. *(aktív, 4 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `hogyan alakult az <pénznem>` | MNB-árfolyam trendje: változás %, legalacsonyabb, legmagasabb (7.0). | olvas |
| `figyeld a <jel>-t` | Piaci figyelőlista (kripto, részvény) – helyben; csak a jel megy ki az árért. | ír – jóváhagyással vagy értesítéssel |
| `mennyi a <jel>?` | Nyilvános ár (CoinGecko / Stooq), az adat korával – nem befektetési tanács. | olvas |
| `mi van a piacon?` | A figyelőlista árai és napi változása. | olvas |
| `árfolyamfigyelő [állapota]` | MNB-árfolyamok; a küszöb fölötti napi változásnál kártya a Rád vár sorba (Gépház → watch.falcon.pct). | olvas |

### Wong – Naptár-szinkron

Külső naptárak beolvasása 30 percenként, ütközésnél Rád vár kártya. *(aktív, 2 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `van ütközés a naptárban?` | Egymást átfedő időpontok a következő 7 napban – helyi naptár, Tervező, iCal és Google Naptár együtt. | olvas |
| `szinkronizáld a naptárat` | A külső naptárak beolvasása most; ütközésnél kártya a Rád vár sorba. | olvas |
| `naptár-szinkron [állapota]` | Mikor olvasta be utoljára a külső naptárakat, és hány ütközést talált. | olvas |

### Ant-Man – Beérkező-figyelő

Figyelt számlamappa és számla-levélmappa 30 percenként; az új számla a számlasorba kerül, jóváhagyásra. *(aktív, 1 eszköz)*

| Mondd | Mit csinál | Szint |
|---|---|---|
| `beérkező-figyelő [állapota]` | A figyelt számlamappa és számla-levélmappa: hány új számla került a számlasorba. | olvas |

## 6. Csempék (Ma → Áttekintés → Csempék)

A csempék élő adatot mutatnak; a „Csempék szerkesztése” fülön be- és kikapcsolhatók, átméretezhetők
(1×1, 2×1, 2×2), sorrendjük húzással változik. Ha egy csempe KORLÁTOZVA, rajta áll, mi hiányzik.
A telepített modulok saját csempét is hozhatnak; ezek itt nincsenek felsorolva.

| Csempe | Ügynök | Adat | Alapból |
|---|---|---|---|
| Rád vár | Alfréd | helyi adat | be |
| Ügynökök most | Alfréd | helyi adat | be |
| Napom | Friday | helyi adat | be |
| Időjárás | Alfréd | nyilvános forrás (internet) | be |
| Árfolyam | Falcon | nyilvános forrás (internet) | be |
| Levelek | Pepper | saját fiók (bekötés kell) | be |
| Figyelők | Forge | helyi adat | be |
| Gép állapota | Banner | helyi adat | be |
| Hírek | Vision | nyilvános forrás (internet) | be |
| Naptár | Chronos | helyi adat | ki |
| Időjárás+ | Storm | nyilvános forrás (internet) | ki |
| Teendők ma | Friday | helyi adat | ki |
| Emlékeztetők | Chronos | helyi adat | ki |
| Szokások | Hercules | helyi adat | ki |
| Napló | Hercules | helyi adat | ki |
| Ötletek | Thor | helyi adat | ki |
| Ki kell hívni | Fury | helyi adat | ki |
| Háttérmunkák | Forge | helyi adat | ki |
| Feladattábla | Forge | helyi adat | ki |
| Piac | Gecko | nyilvános forrás (internet) | ki |
| Olvasólista | Vision | nyilvános forrás (internet) | ki |
| Hírtérkép | Vision | nyilvános forrás (internet) | ki |
| Todoist | Friday | saját fiók (bekötés kell) | ki |
| Otthon | Jarvis | saját fiók (bekötés kell) | ki |
| Beérkező számlák | Ant-Man | helyi adat | ki |
| Emlékezet | Dr. Strange | helyi adat | ki |
| Számlák | Athena | helyi adat | ki |
| Trendek | Atlas | helyi adat | ki |
| Tudástár | DocOps | helyi adat | ki |
| Árfolyam-figyelő | Falcon | helyi adat | ki |
| Beszerzés | Hawkeye | helyi adat | ki |
| Hang | Herald | helyi adat | ki |
| Mentés | Hulk | helyi adat | ki |
| PC-vezérlés | Jarvis | helyi adat | ki |
| Zene | Jerome | helyi adat | ki |
| Nagy tudástár | Mímir | helyi adat | ki |
| Külső AI | Oracle | helyi adat | ki |
| Levelek | Pepper | helyi adat | ki |
| Levél-figyelő | Quicksilver | helyi adat | ki |
| Költés | Rocket | helyi adat | ki |
| Kutatások | Rose | helyi adat | ki |
| Figyelt oldalak | Scout | helyi adat | ki |
| Biztonság | Sentinel | helyi adat | ki |
| Angol | Shuri | helyi adat | ki |
| ÁSZF-ellenőrzés | Spectre | helyi adat | ki |
| Irodai fájlok | Stark | helyi adat | ki |
| Kód | Steve | helyi adat | ki |
| Szövegcsiszoló | Veronica | helyi adat | ki |
| Ötletek | Thor | helyi adat | ki |
| Felügyelet | Ultron | helyi adat | ki |
| Naptár-szinkron | Wong | helyi adat | ki |
| Ügyfelek | Zeus | helyi adat | ki |

## 7. Beállítások (Gép és ügynökök → Beállítások)

Minden beállítás a Gépházban módosítható (olvasás módban csak a `mode.readonly`). Titok (jelszó, token)
nem itt, hanem a titoktárban van – vissza sem olvasható, csak felülírható.

### Megjelenés, nyelv, megszólítás

| Kulcs | Alapérték | Mire való |
|---|---|---|
| `ui.lang` | `hu` | felület nyelve |
| `ui.scale` | `100` | szövegméret % |
| `ui.view` | `team` | alapnézet induláskor |
| `user.name` | üres | megszólítás (az Univerzum üdvözlésében) |
| `ui.onboarded` | `0` | az első indítási varázsló lefutott |
| `ui.theme` | `alap` | az Áttekintés témája: alap (zöld) / jarvis / fekete (fekete lyuk) |
| `ui.tiles` | `[]` | az Áttekintés csempéinek sorrendje, mérete, be/ki (7.0) |
| `ui.quick80` | üres | a főoldal 8 gyorsgombja a zárt katalógusból (UI-80 F5); üres = alap |
| `ui.favs` | `{}` | kedvenc gyorsparancsok ügynökönként (legfeljebb 5) |
| `assistant.style` | `formalis` | az Alfréd stílusa: formális inas / barátságos társ / tömör munkatárs |
| `user.address` | üres | megszólítás a válaszokban és a beszámolóban (pl. Péter) |
| `reply.auto_short` | `1` | rövid válasz mód magától: akkun, hangnál, Telegramon |
| `text.autopolish` | `1` | a modell válaszainak szabály-alapú magyar csiszolása |
| `mode.readonly` | `0` | csak olvasás mód: nem olvasó eszköz tiltva |

### Értesítések, csendes órák, beszámolók

| Kulcs | Alapérték | Mire való |
|---|---|---|
| `notify.quiet.enabled` | `1` | csendes órák |
| `notify.quiet.from` | `22:00` | csendes órák kezdete |
| `notify.quiet.to` | `07:00` | csendes órák vége |
| `notify.dnd` | `0` | ne zavarj |
| `notify.game` | `1` | játék mód: játék közben nincs felugró |
| `notify.windows` | `1` | Windows-értesítés |
| `report.daily_at` | üres | napi beszámoló időpontja (üres: csak kérésre) |
| `focus.guard` | `0` | fókuszőr: a fókuszblokk alatt szól a zavarónak jelölt programnál |
| `focus.apps` | kód adja | zavarónak jelölt programok/oldalak (vesszővel) |
| `notify.telegram` | `1` | értesítés Telegramra (ha be van kötve) |
| `digest.time` | `08:00` | napi vezetői brief ideje |
| `digest.enabled` | `1` | napi vezetői brief |
| `evening.time` | `17:00` | esti zárás ideje |
| `evening.enabled` | `1` | esti zárás |

### Indulás, ébresztés, energia, modellek

| Kulcs | Alapérték | Mire való |
|---|---|---|
| `power.keepalive.ac` | `10` | modell memóriában tartása töltőn (perc) |
| `power.keepalive.battery` | `2` | modell memóriában tartása akkun (perc) |
| `power.low_battery` | `20` | alacsony akku küszöb % |
| `power.allow_big_model` | `0` | nagy (8B) modell engedélyezése |
| `startup.mode` | `light` | indulás bejelentkezéskor: light = csak a mag, a „megjött apu” indít mindent; full = minden azonnal |
| `wake.open` | `kiosk` | ébresztés után: Kijelző mód / Alfréd-ablak / semmi |
| `wake.greet` | `1` | ébresztéskor hangos köszöntés és napi beszámoló |
| `model.quick` | `qwen3:4b` | gyors modell (útválasztás, brief) |
| `model.normal` | `qwen3:4b` | normál modell (beszélgetés, átírás) |
| `model.big` | `qwen3:8b` | nagy modell (kutatás, kód) – csak ha engedett |
| `model.vision` | `qwen2.5vl:7b` | képmodell (5.0: kép leírása, szöveg a képről) – menu.cmd → képmodell letöltése |
| `model.auto` | `0` | csevegőmodell a mérés alapján: a „mérd meg a modelleket” legjobb eredménye (5.0; alapból ki) |
| `model.online` | `0` | online AI engedélyezése (pénzügyi adat nélkül, jóváhagyással) |

### Hang

| Kulcs | Alapérték | Mire való |
|---|---|---|
| `voice.device` | `AirPods` | a hangmód fülhallgatója (a Windows-eszköznév része) |
| `voice.button` | `1` | a fülhallgató lejátszás/szünet gombja = kérdezés (közben a zenét nem állítja meg) |
| `voice.listen` | `0` | folyamatos ébresztőszó: „Alfréd, …” vagy „megjött apu” (a mikrofon nyitva marad, több áramot fogyaszt) |
| `voice.wake_word` | `Alfréd` | az ébresztőszó (a mondat elején: „Alfréd, mi van a naptáramban?”) |
| `voice.listen_any_mic` | `1` | ébresztőszó a gép saját mikrofonján is, ha nincs csatlakoztatott fülhallgató |
| `voice.listen_battery` | `0` | ébresztőszó akkuról is (alapból csak töltőn figyel) |
| `voice.idle_min` | `30` | a hangmód ennyi perc csend után kikapcsol |
| `voice.piper_voice` | üres | a felolvasás Piper-hangja (üres: az első telepített) |

### Telegram

| Kulcs | Alapérték | Mire való |
|---|---|---|
| `telegram.mode` | `off` | Telegram: ki / csak értesítés / parancs-mód |
| `telegram.allow` | üres | engedélyezett numerikus Telegram-azonosítók |
| `telegram.details` | `0` | Telegramon részletek (címek) is – alapból csak számok |

### Időjárás, hírek, naptár, levél

| Kulcs | Alapérték | Mire való |
|---|---|---|
| `weather.city` | üres | időjárás városa az Áttekintésen (üres = nincs; a név és a koordináta az Open-Meteo-hoz megy) |
| `mail.vip` | üres | VIP-feladók a levél-triázshoz: címek vagy domainek vesszővel (pl. fonok@ceg.hu, ugyfel.hu) |
| `calendar.workday_swaps` | üres | áthelyezett munkanapok: +ÉÉÉÉ-HH-NN munkanap, -ÉÉÉÉ-HH-NN pihenőnap |
| `gcal.enabled` | `0` | Google Naptár olvasása a mcp.toml gcal_list eszközével (Tervező, szabad időpont, ütközések) |
| `plan.mode` | `1` | terv mód: többlépéses kérésnél előbb terv, elfogadás után végrehajtás |
| `world.offline` | `0` | Világ: offline mód (nincs hálózati lekérdezés, csak a gyorsítótár) |
| `world.auto` | `0` | Világ: automatikus frissítés 30 percenként (alapból kézi) |

### Cég, számlák, beszerzés

| Kulcs | Alapérték | Mire való |
|---|---|---|
| `company.name` | üres | cégnév (megrendelésen, levélben) |
| `company.currency` | `HUF` | alap pénznem a beszerzésben |
| `company.incoterm` | üres | alapértelmezett Incoterms |
| `company.payment_days` | üres | alap fizetési határidő (nap) a megrendelésen |
| `company.lead_days` | üres | szokásos szállítási idő (munkanap) |
| `company.unit` | `db` | leggyakoribb mértékegység |
| `procurement.reply_days` | `5` | ajánlatkérésre várt válaszidő (nap) |
| `invoice.watch_dir` | üres | számlák figyelt mappája: az ide kerülő számla az ellenőrzési sorba megy (6.0) |
| `invoice.mail_folder` | üres | levélmappa, amelynek számla-mellékletei az ellenőrzési sorba mennek (pl. Szamlak) |
| `invoice.model` | `1` | hiányzó számlamezőnél a helyi modell karanténban próbálkozhat (eszköz nélkül, kóddal ellenőrizve) |

### Figyelők

| Kulcs | Alapérték | Mire való |
|---|---|---|
| `watch.quicksilver.enabled` | `1` | Quicksilver levélfigyelő (30 perc, akkun 60; csendes órákban szünetel) – E3 |
| `watch.quicksilver.consent` | `0` | Quicksilver: jóváhagyva, hogy a postafiókot figyelje (egyszeri) |
| `watch.falcon.enabled` | `1` | Falcon árfolyamfigyelő (MNB) – E3 |
| `watch.falcon.consent` | `0` | Falcon: jóváhagyva az MNB-lekérés a háttérben (egyszeri) |
| `watch.falcon.currencies` | `EUR,USD,CHF` | Falcon: figyelt devizák vesszővel (legfeljebb 6) |
| `watch.falcon.pct` | `1` | Falcon: napi változás küszöbe %-ban – fölötte kártya a Rád vár sorba |
| `watch.wong.enabled` | `1` | Wong naptár-szinkron – E3 |
| `watch.wong.consent` | `0` | Wong: jóváhagyva a külső naptárak háttér-beolvasása (egyszeri) |
| `watch.antman.enabled` | `1` | Ant-Man beérkező-figyelő: számlamappa és számla-levélmappa – E3 |

### Tudás, eszközök, frissítés

| Kulcs | Alapérték | Mire való |
|---|---|---|
| `steve.model` | `qwen2.5-coder:3b` | Steve (kódolás) helyi kódmodellje |
| `kb.embed_model` | `bge-m3` | a tudástár szemantikus keresésének helyi beágyazó modellje (menu E telepíti) |
| `kb.watch` | `1` | a tudástár figyelt mappáinak újraindexelése óránként (csak teljes indításban) |
| `scout.domains` | üres | Scout ezeket a domaineket olvashatja (vesszővel; üres = minden publikus oldal) |
| `update.repo` | üres | a távfrissítés forrása: GitHub-repó tulajdonos/név alakban (csak olvasó tokennel) |
| `update.auto_download` | `1` | Ultron magától letölti (de NEM telepíti) az újabb kiadást |
| `ultron.enabled` | `1` | Ultron háttérfelügyelet (engedélylista: figyel, javít, letölt) |
| `jerome.music_dir` | üres | Jerome helyi zenemappája (üres = a Windows Zene mappa) |
| `eval.auto` | `1` | új verzió első indulásakor lefut az Alfréd-mérleg (kódos csoportok, modell nélkül) |
| `forge.enabled` | `1` | ütemezett (csak olvasó) feladatok futtatása (csak teljes indításban) |
| `knowledge.quota_gb` | `60` | a letöltött tudásbázisok összmérete legfeljebb (GB) |
| `mcp.readonly` | `1` | külső MCP-szerverek: csak az olvasó (risk = read) eszközök futhatnak; 0 = az írók is, jóváhagyással (5.0) |

## 8. Telefon, Telegram, hang

- **Telefon:** asztali ikon „Alfred – telefon” (vagy `telefon.cmd`, `menu.cmd → P`). Mindkét eszközön Tailscale
  kell; a telefonon a megjelenő CÍM-et nyisd meg, és add meg a PIN-t (a PIN csak a gépen látszik: tálca → „Telefon:
  cím és PIN”). Telefonon alsó sáv (Ma, Rád vár, Munka, Több); bal szélről húzás = vissza.
- **Telegram:** Gépház → Telegram → párosítás (bot-token a titoktárba, a te azonosítód az engedélylistára).
  Parancsok: `/ma`, `/teendok`, `/naptar`, `/uj`, `/allapot`, `/nemit`, `/level`, `/stop`, `/sugo`.
  Szabad szöveget nem visz tovább; hangjegyzet a Postaládába kerül.
- **Hang:** `menu.cmd → 9` telepíti (whisper.cpp + Piper, helyben). Utána a hanggomb (telefonon középen) vagy a
  fülhallgató gombja; a válasz felolvasva jön. Félbeszakítás: a STOP gomb. Hang kiválasztása: Beállítások → Hang.

## 9. Mentés, frissítés, visszalépés

- **Mentés:** `mentés most` (Hulk) – a mentés az adatmappa `backup` mappájába kerül. Pendrive-ra titkosítva:
  `ments a pendrive-ra` (a pendrive gyökerében legyen `ALFRED-MENTES.txt`). Visszaállítás: `menu.cmd → R`.
- **Frissítés:** a zipet és a `.sha256`-ot a Letöltésekbe, majd `C:\Alfred\frissites.cmd`. A frissítő ellenőrzi a
  SHA-256-ot, lefuttatja a teszteket, és csak zöld eredménynél vált. Visszalépés: `frissites.cmd -Vissza`.
  Az adatbázis a programmappán kívül van, frissítéskor nem változik.
- **Ellenőrzés:** `teszt.cmd` (tesztek + önellenőrzés + kézi lista), az eredmény a Gépház „10.0 KÉSZ-kritérium”
  kártyáján látszik.

## 10. Ha valami nem működik

Lásd [hibaelharitas.md](hibaelharitas.md) – tünet → ok → megoldás. Diagnosztikai csomag (adat és titok nélkül): `menu.cmd → D`.
