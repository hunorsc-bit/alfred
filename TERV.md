# Alfréd – teljes terv a fejlesztéshez

Átadva 2026-12-25-én, a 0.9.1-hez. Ez az egy fájl mondja meg, mit szeretne a felhasználó, mi készült el, és mit kell még megírni.
A szabályok a [CLAUDE.md](CLAUDE.md)-ben vannak, és erősebbek ennél a fájlnál. Hogy ki min dolgozik, az a [KESZUL.md](KESZUL.md)-ben áll.

**Jelölés:** *Döntés* = a felhasználó kérte vagy választotta. *Javaslat* = a Claude terve, a felhasználó még nem hagyta jóvá külön; ha közben jobb megoldás adódik, változtatható.

**Hogyan haladj:** 1. `git fetch`, a KESZUL.md sorod beírása és feltöltése. 2. A lenti szakasz elolvasása. 3. Az `eszkoztar/regi-eszkozok.csv` szakaszhoz tartozó sorai és a tudástár. 4. Fejlesztés kis lépésekben, teszttel. 5. Átnézés, verzióemelés, feltöltés. 6. A „Hol tartunk” rész, a README, a TESZTKARTYA és a CSV frissítése ugyanabban a feltöltésben.

## 1. Mit szeretne a felhasználó

Egy megbízható magyar asszisztens, amely a mindennapjait szervezi, majd a weboldalai fejlesztésében, végül az építőipari cége (könnyűszerkezetes házak) tervezésében, üzemeltetésében és marketingjében is segít.

*Döntések, időrendben:*

- Az új Alfréd nulláról indult, kicsi maggal. A régi az `archive/`-ban van. Az OpenJarvis és az OpenUltron csak minta. USB-telepítő nem kell.
- Gép: Lenovo Legion Go (Ryzen Z1 Extreme, 16 GB memória), Windows 11. Távoli eszköz: iPhone, Tailscale-en át.
- Két agy: a Claude a felhasználó alap-előfizetésével, és egy internet nélkül is működő helyi modell (Ollama).
- A Claude leveleket és dokumentumokat láthat; pénzügyi adatot, jelszót, azonosítót nem.
- Gmail és iPhone-naptár összekötve. Képek, adatbázisok, PDF, Word, Excel tárolása és keresése a Legion Gón. Magyar hangvezérlés.
- Több weboldal is ide tartozik, nem csak a cégé; mindegyik külön projekt.
- A tudástárakból választva: reggeli lap, esti napzáró, „Stop” visszavonja, közbeszólás, nagy egycélú gombok, számlaolvasás bizonytalanság-jelzéssel, feladatkártyák, jelentések olvasható fájlba.
- Külön admin rész, ahol könnyen kezelhetők az API-kulcsok és az összekapcsolt fiókok.
- Kinézet: a kezdőlap „Folyékony króm” (világos felület, óriási óra, középen tüskés, folyékony fémmag). Ha Alfréddal beszél, sötét nézet LED-sisakkal, amely érzelmeket mutat. A felület legyen nagyon részletesen kidolgozva.
- Kilenc modul és az Alfréd központ a főmenüben (lásd CLAUDE.md), hat fejlesztési szakaszban. Egy közös rendszer, eszközönként saját elrendezéssel; külön alkalmazás nem készül.
- A Magánközpont egy beküldött napi tervező videó funkcióit követi ([029](tudastar/frontend-tudastar/029-napi-tervezo.md)).
- Minden beküldött link, kép és videó a megfelelő tudástárba kerül. A tudástárak és a régi eszközök használatban maradnak.
- Alfréd és az őt fejlesztő Claude Code dolgozzon együtt (kész: 06 Fejlesztés oldal, `fejlesztes.cmd`).
- A szakaszok megállás nélkül követik egymást, a gépi próba a végén, egyben történik.

## 2. Hol tartunk

| Szakasz | Állapot | Akkor teljesül (javaslat) |
|---|---|---|
| 1. Alapfelület és központi AI | kód kész | 50 saját mondatból legalább 45 jó művelet lesz |
| 2. AI-szakértői rendszer | kód kész | 20 feladatból legalább 18 a jó szakértőhöz kerül |
| 3. Céges és magánmodul | kód kész | 30 próbakérdésből legalább 27-re a jó fájlt adja |
| 4. Projekt- és tervezőközpont | kód kész, a weboldalas rész bővítendő (3. pont) | egy valódi projekt és az első weboldal is itt fut |
| 5. Távoli elérés és automatizálás | **ez következik** (4. pont) | minden gép állapota innen látszik és elérhető |
| 6. Adminisztráció és rendszerfelügyelet | részben kész (5. pont) | 7 napig leállás nélkül fut, és a mentés visszatölthető |

Ami a felületen még hiányzik: 03 Szerver, 03 NAS, 06 Saját szabályok. Az egy felhasználó és a Rendszerfelügyelet öt lapja működik.

**Amit itt a felhőben nem lehetett kipróbálni:** Legion Go, iPhone, Tailscale, valódi Gmail és iCloud, Ollama, a felhasználó Claude-fiókja, a saját hangja, valódi számlák. Ezek sorai a [TESZTKARTYA.md](TESZTKARTYA.md)-ben vannak; a felhasználó még nem jelzett vissza róluk. Ha hibát ír, az előrébb való, mint a következő szakasz.

## 3. A 4. szakaszból hátralévő rész: weboldalak

Ma egy weboldal a Projektközpontban egy `Weboldal` típusú projekt webcímmel, tárhellyel és domainlejárattal. *Javaslat* a folytatásra:

1. **Figyelés:** a felvett webcímeket Alfréd időnként megnyitja, és szól, ha kétszer egymás után nem válaszol, vagy a tanúsítvány 14 napon belül lejár. Csak `https`, csak a projektben szereplő cím, átirányítás csak ugyanarra a domainre, belső (privát) IP-címre soha. A mért adat: válaszkód, idő, lejárat.
2. **Kódmappa:** a projekthez megadható a weboldal saját mappája a gépen. A „Claude Code indítása ezen a weboldalon” gomb a `fejlesztes.indit` mintáját követi: a kapun át, látható ablakban, a felhasználó engedélyeivel.
3. **Feladatlista weboldalanként:** a `fejlesztes` lista mintájára, projekthez kötve, hogy a Claude Code az adott oldalon a saját kéréseit lássa.
4. Közzététel, domain és tárhely módosítása nem Alfréd dolga; ezt a felhasználó vagy a Claude Code végzi, külön jóváhagyással.

**Átvehető régi eszközök:** `uptime.watch`, `page.snapshot`, `browser.monitor`, `browser.screenshot`, `browser.read`, `site.make`; a projektekhez `meeting.minutes`, `minutes.accept`, `workday.calc`.

Az első weboldal várhatóan a cégé lesz, a házak külső és belső tervei alapján. Hogy melyik legyen az első, és hol a tárhelye, azt a felhasználó mondja meg.

## 4. Az 5. szakasz: Távoli elérés és automatizálás

### 4.1. 03 Távoli elérés

A menü a felhasználó döntése (PC, csatlakoztatott eszközök, szerver, NAS); a megoldás *javaslat*.

**Géplista.** Új tábla (`gep`, a `SEMAK` végén) vagy a `tetel.py` közös mintája. Mezők: név, fajta (PC, szerver, NAS), cím a Tailscale-hálózaton, elérés módja (távoli asztal, SSH, webes felület, megosztott mappa), megosztás útvonala, ébresztéshez hálózati kártya címe, jegyzet. Belépési jelszót itt nem kérünk és nem tárolunk.

**Állapot.** `tailscale status --json` kimenetéből: elérhető-e, mikor látszott utoljára. Ami nincs a Tailscale-en, annál a megadott egy porton rövid próba. Hálózatot nem pásztázunk, csak a felvett gépeket kérdezzük. A Tailscale hiányát érthetően írjuk ki. Ami nem mérhető, az „nincs adat”.

**Belépés egy gépre.** Alfréd csak elindítja a megfelelő programot vagy megnyitja a címet; a munkamenet nem rajta fut keresztül. Legion Gón a Windows távoli asztala (`mstsc /v:név`), telefonon a webes felület címe vagy a távoli asztal alkalmazás hivatkozása (a hivatkozás formáját valódi iPhone-on ki kell próbálni). A programnév és a cím külön argumentum, soha nem összefűzött parancssor.

**NAS.** Szabad hely és a megosztás mappái. Az elérhetetlen hálózati mappa percekre megakaszthatja a Windowst, ezért a lekérdezés külön folyamatban, időkorláttal fusson, ahogy az `olvaso.py`. A Tudásközpontban már ma is kijelölhető hálózati mappa, és ha nem érhető el, a jegyzéke megmarad; az `iratok.py` viszont közvetlenül kérdezi le (`os.path.isdir`), ezt is időkorlát mögé kell tenni.

**Ébresztés (Wake-on-LAN).** Külső művelet, a kapun át. Más gép leállítása vagy parancs futtatása rajta ebben a szakaszban nincs; csak a felhasználó külön kérésére.

**Átvehető régi eszközök:** `app.open`, `screen.shot`, `screen.ask`, `sys.volume`, `sys.brightness`.

**Teszt:** hamis `tailscale` válasz (elérhető, alvó, kijelentkezett, sérült JSON), nem létező gép, lefagyó megosztás időkorlátja, különleges karakter a gépnévben.

### 4.2. 06 Automatizálási központ

**Saját szabály = mikor + mit.** Táblák: `szabaly` és `szabalyfutas`.

| Mikor | Példa |
|---|---|
| időpont | „minden hétköznap 7:30-kor”, „minden hónap 5-én” |
| határidő előtt | „a számla lejárta előtt 3 nappal” |
| esemény | új levél egy megadott feladótól, új fájl a számlamappában, elérhetetlen gép, leállt weboldal |

| Mit | Hogyan |
|---|---|
| szóljon, vegyen fel teendőt vagy emlékeztetőt | magától mehet |
| csak olvasó parancs (`Kockazat.OLVAS`), és az eredmény a beszélgetésbe | magától mehet |
| külső művelet (levél, naptár) | elkészíti, de a kapun jóváhagyást kér |
| törlés, frissítés | szabályból soha |

*Javaslat a működésre:*

- Mondatból vehető fel („minden reggel 7-kor mondd el, kinek tartozunk”). Előbb visszaírja, hogyan értette, és mikor fut legközelebb; csak jóváhagyás után él. Az értelmezést szabály végezze, ne a modell.
- Ha a gép aludt, az elmaradt futást ébredéskor egyszer pótolja, nem annyiszor, ahányszor kimaradt.
- Minden szabálynál: szünet, futtatás most, előzmény. Három egymás utáni hiba után megáll, és szól.
- Az óraátállítás és a hónap 31. napja legyen tesztben.
- A levél vagy fájl tartalma soha nem választhat műveletet: csak a feladó, a tárgy egy szava vagy a fájl helye lehet feltétel.
- Kész minták egy koppintással: heti céges összefoglaló, havi munkaóra-kimutatás projektenként, számlafigyelő mappa (beolvassa, és „vesd össze” jelzéssel a felhasználó elé teszi), lejáró okmányok.

**Munkafolyamat** = legfeljebb tíz meglévő parancs egymás után, névvel. A futása a `munka.py` mintája szerint megállítható, és újraindulás után magától nem folytatódik. A külső lépésnél megáll, és jóváhagyást kér.

**Átvehető régi eszközök:** `flow.*`, `forge.*`, `job.from_sentence`, `watch.*` (a CSV-ben az 5. szakasznál).

**Értesítés a telefonra.** Ma az iPhone akkor szól, ha az emlékeztető a naptárban van. Webes értesítéshez titkosító csomag kellene, ami nincs a Python alapkönyvtárában; ez a felhasználó döntése (6. pont).

## 5. A 6. szakasz: Adminisztráció és rendszerfelügyelet

Kész: fiókok, API-kulcsok, egy felhasználó PIN-nel, belépett eszközök, jogosultságok, védett nevek, kimenő szövegek listája, napló, hibák, teljesítmény, frissítés visszaállással, napi mentés próba-visszatöltéssel. *Javaslat* a folytatásra, fontossági sorrendben:

1. **A mentésben nincsenek benne a feltöltött iratok.** A `mentes.py` csak az `alfred.db`-t és a `beallitas.json`-t menti; az adatmappa `iratok` része (számlafotók, rajzok, dokumentumok) kimarad, és a mentés ugyanazon a gépen van. Kell: az iratok mentése (csak a változás, mert nagy lehet), és egy választható második hely (NAS vagy külső meghajtó). A jelszavak és kulcsok továbbra se kerüljenek bele. Ezt érdemes az 5. szakasz előtt megcsinálni.
2. **Visszatöltés a felületről:** a mentések listája, próba, visszatöltés a kapun át (`Kockazat.RENDSZER`), hangból tilos. Ma csak parancssorból megy (`--visszatolt`).
3. **Hétnapos futás mérése:** mióta fut leállás nélkül, hányszor indult újra és miért, mikor aludt a gép. Ebből látszik, teljesült-e a 6. szakasz feltétele.
4. **Terhelés az időben:** a `merok.py` mintái egy hétre visszamenőleg, ritkítva. Kevés írás, mert a gép akkuról is megy.
5. **Felhasználók:** csak akkor, ha a felhasználó kéri (6. pont). Ha igen: a tulajdonos mindent lát, a munkatárs csak a kijelölt modulokat (például munkalap és határidő), a Magánközpontot, a pénzt és az Adminisztrációt soha. A jogot minden kérésnél a szerver ellenőrzi, jóváhagyni csak a tulajdonos tud, a napló rögzíti, ki mit tett. A Claude-előfizetés egyéni használatra szól, ezért a munkatárs csak a helyi modellt használhatja.
6. **Biztonsági áttekintés egy lapon:** hibás belépések, a titkos tároló állapota, a napló épsége, régóta nem használt eszközök kiléptetése.
7. **Átvehető régi eszközök:** `security.*`, `doctor.run`, `metrics.show`, `trace.list`, `backup.list`, `banner.*` (vészleállítás, a modell kiürítése a memóriából).

## 6. Kérdések a felhasználónak

Akkor tedd fel őket, amikor az adott részhez érsz; választható lehetőségekkel, az ajánlottat előre. Ha nem válaszol, az ajánlott szerint haladj, és írd meg neki.

| Kérdés | Ajánlott alap |
|---|---|
| Milyen gépei vannak a Legion Gón kívül: PC, szerver, NAS? Milyen típus, fent vannak-e a Tailscale-en? | üres lista, ő veszi fel; a NAS megosztott mappaként |
| Használja-e más is Alfrédot (család, kolléga)? | nem, egy felhasználó marad |
| Hová menjen a második mentés? | NAS, ha van; különben külső meghajtó |
| Melyik weboldal legyen az első, hol a tárhelye és a kódja? | a cég oldala |
| Kellenek-e valódi telefonos értesítések, akár egy külső csomag árán? | egyelőre a naptár riasztása |
| Lehet-e a számlafigyelőnek saját mappája, hol? | az iPhone-ról feltöltött iratok és egy `Számlák` mappa |

## 7. Később, ha a felhasználó kéri

Ajánlat küldése levélben, Word-melléklettel (a kapun át) · számla beolvasása Gmail-mellékletből · élő keresés a weben Rose-nak · iPhone-képek (HEIC) és képkeresés leírás alapján · SQLite- és CSV-adatbázisok olvasása · naptári esemény módosítása és törlése (a kapun át) · ajánlatsablon és árlista könnyűszerkezetes házhoz · posztvázlatok a marketingnaptárból · nagyobb egycélú gombok saját sorrendben. A többi ötlet a [tudástárban](tudastar/README.md) és az [eszköztárban](eszkoztar/README.md) van.

## 8. Amit már kimértünk vagy a saját kárunkon tanultunk

- **Számlaolvasó:** 21 kitalált számlán minden jelöletlen mező jó. Összekevert sorrendű szövegnél kb. minden hétszázadik mező csendesen hibás (`python -m tesztek.szamla_proba --zavar`). A minták egy részén finomítottuk a szabályokat, ezért valódi számlán rosszabb eredményre kell számítani; az első tíz valódi számla mérése a tesztkártyán van. Fotónál a számlaszám, a partner és a dátumok mindig „vesd össze” jelzést kapnak.
- **Windows OCR:** a szavak helyét már kiegyenesítve adja, tovább forgatni nem szabad. PowerShellben a `Var` foglalt szó: a kiírás eltűnik, hiba nélkül. Az `ocr.ps1` maradjon tiszta ASCII.
- **PowerShell:** a `.ps1` fájlok (az `ocr.ps1` kivételével) BOM-os UTF-8-ak és CRLF sorvégűek, különben a Windows PowerShell 5.1 elrontja az ékezeteket.
- **Olvasás Windowson:** a szövegfájlok sorvége CRLF; az `olvaso.olvas` egységesíti. A más program által zárolt fájlt később újra próbáljuk.
- **Leállás:** a külön olvasófolyamatot azonnal le kell állítani, különben a frissítő időtúllépést kap.
- **Adattár:** régebbi program újabb adattáron is elinduljon, mert a frissítő visszaállhat. Szerkezet csak a `SEMAK` végén bővül.
- **A CSV neveit teszt ellenőrzi** (`test_eszkoztar.py`): az `uj_neve` oszlopba csak létező eszköznév vagy szabad szöveg írható.
- **GitHub a felhőből:** a `gh release list`, `issue list` és `pr list` tiltott (GraphQL), a `gh api repos/…` működik.
- **Fejlesztői másolat:** a 0.9.1-ig a `fejlesztes.cmd` a régi `uj-alfred` ágat töltötte le. A 0.9.2-től a `main`-t, és a régi másolatot is átállítja.

## 9. Mi hol van

| Mi | Hol |
|---|---|
| Szabályok, biztonság | [CLAUDE.md](CLAUDE.md) |
| Ki min dolgozik, mi a szabad | [KESZUL.md](KESZUL.md) |
| Gépi próba | [TESZTKARTYA.md](TESZTKARTYA.md) |
| A felhasználó kérései Alfrédból | `python -m alfred --keresek`, felhőben a beillesztett lista |
| A régi Alfréd 359 eszköze szakaszonként | [eszkoztar/regi-eszkozok.csv](eszkoztar/regi-eszkozok.csv) |
| Felületi minták, működési ötletek, Claude Code-módszerek | [tudastar/](tudastar/README.md) |
| Fémmag, sisak forrása; a felület végigkattintása képekkel | [eszkoztar/kepek/](eszkoztar/kepek/), [eszkoztar/bejaras/](eszkoztar/bejaras/) |
| Számlaminták | `tesztek/mintak/szamlak.json`, `tesztek/szamla_proba.py` |
| A terv olvasható változata a felhasználónak | claude.ai, „Alfréd újraépítés” mappa. Nem kell hozzá hozzáférés: ha eltér, ez a fájl a mérvadó. |
