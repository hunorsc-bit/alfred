<p align="center"><picture>
<source media="(prefers-color-scheme: dark)" srcset="app/alfred/brand/logo-feher.svg">
<img src="app/alfred/brand/logo-fekete.svg" alt="Alfréd – medve-logó" width="140">
</picture></p>

# Alfréd – helyben futó, magyar személyi és üzleti AI-rendszer

Az Alfréd a saját gépeden fut, magyarul beszél, és USB-ről telepíthető **Windows 11-re** (célgép: Lenovo Legion Go).
A cél egy hosszú távon fejleszthető, önállóan működő és tanítható személyi AI-rendszer.

- **Helyben fut.** A modell is a gépen fut (Ollama), és az adatok a gépen maradnak.
- **Egy központi koordinátor.** Alfréd osztja szét a munkát a szakosodott ügynökök között. Most 38 ügynök van,
  mind aktív (Thor 9.0 óta ébren; Quicksilver, Falcon, Wong és Ant-Man figyelők).
- **Jóváhagyás.** Minden külső vagy visszafordíthatatlan lépés előtt jóváhagyást kér.
- **Tanul.** A javításaidból tanul, a tudástára bővíthető, és fejlesztési javaslatokat tesz.
- **Elérés:** telefonról Tailscale-en vagy Telegramon.

A teljes irányelv a [mesterpromptban](docs/terv/mesterprompt.md) van. Hogy ebből mi kész és mi hiányzik még, azt az
[útiterv](docs/ROADMAP.md) mutatja.

![Verzió](https://img.shields.io/badge/verzi%C3%B3-10.00%20(win--10.00)-1f6b4f)
![Platform](https://img.shields.io/badge/Windows%2011-Legion%20Go-0b5cad)
![Python](https://img.shields.io/badge/Python-3.13%20stdlib-3776ab)
![Modell](https://img.shields.io/badge/modell-qwen3%204B%20%2F%208B%20(Ollama)-555)
![Tesztek](https://img.shields.io/badge/tesztek-1847%20z%C3%B6ld-2ea44f)
![Nyelv](https://img.shields.io/badge/fel%C3%BClet-magyar%20%2F%20angol-c0392b)

> **Állapot (2026-12-20):**
> - A legfrissebb kiadás a **10.00 (win-10.00)**: új főoldal – asztali Áttekintés, telefonos Ma, napi jelentés, ügynök-sziget. Előtte a **9.99 (win-9.99)**: a felület zárása (lásd lent). Előtte a **9.5 (win-9.50)**: 38 ügynök (mind aktív), 359 kiosztott eszköz, 20 téma, Jarvis HUD,
>   „Életem” főpont, Kijelző mód. Kipróbálás a Legion Gón: TESZTKARTYA 9.50.
> - A **9.51–9.99 UI-zárás**: U1–U8 kész (márka, egységes komponensek, mobil,
>   adatbiztonság a felületen, WCAG 2.2 AA – 0 axe-hiba 20 témán, üres állapotok tiszta adatbázissal);
>   U9-ből a képernyőkép-regresszió kész (279 kép a CI-ban). A használhatósági teszt a fejlesztés legvégén lesz.
> - **Cél: a 10.0-val az alapfunkciók készek** – mind a 14 alapelv ✅, minden TESZTKARTYA zöld, 2 hét hibamentes
>   használat, magyar kézikönyv. Hátra: U10, Z1–Z3. Részletek: [útiterv](docs/ROADMAP.md), [#64](https://github.com/hunorsc-bit/alfred/issues/64).
> - A képernyőképek mintaadattal készültek (2026-12-20, fő ág).

![Főoldal – Alap téma](docs/kepek/fooldal-alap.png)

---

## Tartalom

- [Alapelvek](#alapelvek)
- [Képességek](#képességek)
- [Ügynökök](#ügynökök)
- [Biztonsági elvek](#biztonsági-elvek)
- [Képernyőképek](#képernyőképek)
- [Telepítés](#telepítés)
- [Használat](#használat)
- [Felépítés](#felépítés)
- [Dokumentáció](#dokumentáció)
- [Fejlesztés és tesztelés](#fejlesztés-és-tesztelés)
- [Kiadás](#kiadás)
- [Ütemterv](#ütemterv)
- [Harmadik felek](#harmadik-felek)

---

## Alapelvek

A [mesterprompt](docs/terv/mesterprompt.md) 14 alapelve, és hogy ma hol tartunk. Jelölés: ✅ kész és tesztelt,
🟡 részben kész. A bizonyítékok és a hiányok a [ROADMAP](docs/ROADMAP.md#a-14-alapelv-állapota)-ben vannak.

| Alapelv | Állapot | Mikor lesz teljes |
|---|---|---|
| Helyben fut, helyi Ollama-modellel, az adat a gépen marad | ✅ | – |
| Szakosodott ügynökök, egy központi koordinátorral | ✅ 38 ügynök (mind aktív) | – |
| Külső és visszafordíthatatlan művelet csak jóváhagyással | ✅ | – |
| Tudásbázis | ✅ | – |
| Tanulás a visszajelzésből, fejlesztési javaslatok | 🟡 javításokból tanul, de nincs mérve | 8.0 (M3) |
| Önfejlesztés csak ellenőrzötten, tesztelve, visszavonhatóan | 🟡 kódíró homokozó és ellenőrzött frissítő van, a saját kódját még nem módosítja | 8.0 (M4) |
| USB-ről telepíthető és hordozható | 🟡 a telepítő és a pendrive-másolás kész, hordozható mód még nincs | 7.1 (M1, M5) |
| Az első telepítés után azonnal működik | 🟡 van első indítási varázsló, de a tiszta telepítést még nem próbáltuk végig | 7.1 (M5) |
| Telepíthető és eltávolítható modulok | 🟡 `.alfred` csomag telepíthető, de nem távolítható el | 8.0 (M2) |
| Teljesen magyar | 🟡 a felület és az útválasztó magyar, de nincs rá automatikus ellenőrzés | 7.1 (M6) |
| Mindent tesztelünk, nem állítunk valótlant | ✅ 1325 teszt, valós állapotjelzés | folyamatos |

---

## Képességek

A felület öt területre tagolódik: **Ma · Beszélgetés · Munka · Tudás · Gép és ügynökök**. Mellettük van a **Rád vár**
döntési sor. Bármelyik oldal vagy parancs elérhető a `Ctrl K` billentyűvel.

### Ma – áttekintés
- **Főoldal (6.3).** Egy képernyőn mutatja a rendszer állapotát, a teendőket, a mai naptárat, az
  emlékeztetőket, az időjárást és a friss híreket. Három témája van:
  - **Alap:** zöld üveghatás, a teljes áttekintés.
  - **Jarvis:** HUD-stílusú gömb, ügynökök, hírek és gyorsgombok.
  - **Fekete lyuk:** az ügynökök a fekete lyuk körül keringenek.
- **Gyorsgombok:** keresés ChatGPT-vel (jóváhagyással), webes kutatás, reggeli összefoglaló, szabad időpont,
  számla-ellenőrzés, Kijelző mód.
- **Időjárás:** Open-Meteo, kulcs nélkül. Csak akkor kérdez le, ha megadsz egy várost; 30 percig tárolja az adatot, és
  ha a szolgáltatás hibát ad, a régi adat marad látható.
- **Teendők, naptár és tervező:** az időblokkok húzással mozgathatók. Ütközésfigyelés, szabad időpont keresése, heti
  export.
- **Brief:** reggeli, esti és heti összefoglaló, kérésre hangosan is, számokkal és az előző héttel összevetve.
- **Alvó mód („megjött apu”):** bejelentkezéskor csak a könnyű mag indul. A teljes rendszer (modell, tudásbázis,
  szinkron, Telegram) egy paranccsal, töltőképernyővel indul.

### Rád vár – döntési sor
- Ami döntésre vár, egy helyen látszik: függő jóváhagyások, ellenőrzésre váró számlák, kutatási lépések és
  telepítésre váró frissítések.
- Minden kártya jelzi, hogy az adat **helyben marad** vagy **elhagyja a gépet**. Jóváhagyni csak gombbal lehet.

### Beszélgetés és hang
- **Magyar útválasztó:** szabályalapú; a modelles útválasztó csak tartalék. A mérésen az útválasztás 100%-os.
- **Hang:** beszédátírás whisper.cpp-vel, felolvasás magyar Piper-hangokkal. Nyomógombos beszéd, a felolvasás
  félbeszakítható, AirPods-hangmód.
- **Hangos időpontfoglalás:** szabad időt keres, és a foglalást koppintással kell jóváhagyni. Ha a felismerés
  bizonytalan, Alfréd visszakérdez.
- **Telegram:** csak zárt parancskészlet; szabad szöveg nem jut el az útválasztóhoz.
- **Alfréd-stílus:** választható hangnem (formális inas, barátságos társ, tömör munkatárs) és rövid válasz mód.

### Munka – iroda és beszerzés
- **Beszerzés (Hawkeye):** beszállítók, ajánlatkérés és ajánlatok összevetése, megrendelés, visszaigazolás,
  késésfigyelés, partnerlevelek magyarul és angolul.
- **Számlasor (Gecko):** a figyelt mappából és a levélmellékletekből érkező számlák. Minden mezőnek van bizonyossága.
  **Háromutas egyeztetés:** megrendelés – visszaigazolás – számla (összeg, tételár, mennyiség, adószám, duplikált
  számla).
- **Iroda (Stark):** Word, Excel, PowerPoint és PDF. Mindig új fájlba ír, előnézettel és jóváhagyással.
- **Ügyfelek és ajánlatok (Zeus):** az összegeket és az ÁFA-t a kód számolja, nem a modell.
- **Elemzések (Rocket):** költés beszállító és kategória szerint, árelőzmény, ABC-elemzés, megtakarítás.
- **Számolók és ellenőrzők:** MNB-árfolyam, ÁFA, mértékegység, munkanap a magyar ünnepekkel, adószám, IBAN,
  Incoterms.
- **Szerződések (Spectre):** beszállítói ÁSZF-ellenőrzőlista. Kiemel és kérdést javasol, de nem ad jogi tanácsot.
- **Angol üzleti nyelv (Shuri):** levél-ellenőrzés, fordítás, szókártyák.
- **Kódolás (Steve):** Python-szkript helyi kódmodellel (terv → kód → teszt). A futtatás csak jóváhagyással, külön
  munkamappában és hálózat nélkül történik.

### Tudás
- **Tudástár:** jegyzetek, dokumentumok, levelek és mentett weboldalak. Hibrid keresés (szöveges és szemantikus,
  helyi beágyazással), forrásmegjelölés és alátámasztás-ellenőrzés.
- **Dokumentumok (DocOps):** OCR, mezőkinyerés, táblázat, besorolás, duplikátumkeresés, kitakarás előnézettel,
  összevetés.
- **Kutatás (Rose):** offline (Kiwix, Wikipédia) és online kutatás (Brave Search; külső AI csak jóváhagyással).
  Jelentés forráslistával és ellentmondás-jelzéssel.
- **Hírek (Vision / Sherlock):** a top 25 magyar hírportál RSS-csatornái, a top 50 hír, valamint a több portálon
  megjelenő hírek összevonása és folyamatos követése.
- **Hírtérkép (6.3):**
  - **Térkép:** 2D világtérkép (Natural Earth), helyenként egy pötty a hírek számával. Húzással és nagyítással
    mozgatható, és három nézete van: Világ, Európa, Magyarország.
  - **12 kategória:** háború, politika, gazdaság, tőzsde, katasztrófa és időjárás, bűnügy, közlekedés, egészség,
    tudomány, sport, kultúra, általános. Egy hír több kategóriába is tartozhat.
  - **Szűrők:** idő (6, 24, 48 vagy 72 óra), hely és szó szerint.
  - **Helynévtár:** országok, fővárosok és magyar városok, a ragozott alakokat is felismeri („Pécsett”,
    „Kijevben”, „USA-ban”).
  - **Nincs kitalált koordináta:** ha egy hír nem nevez meg helyet, nem kerül a térképre.
  - **Összefoglalás:** kérésre a helyi modell foglalja össze, eszköz nélkül, forrásszámokkal. A hírszöveg adatnak
    számít, utasításnak soha.
- **Trendek (Atlas):** a követett témák említései a hírekben, heti összevetéssel.
- **Emlékek:** a „Rólam” adatok és az ügynökönkénti emlékezet. Mentés jóváhagyással, ellentmondás-figyeléssel.

### Gép és ügynökök
- **Gépház:** beállítások, jogosultsági mátrix, integrációk (IMAP/SMTP, iCal, CalDAV, Todoist, Trello) és titkok.
  A titkok mezőszinten titkosítva vannak tárolva.
- **Eszköztár:** a 285 eszköz kiosztása az ügynökök között, ügynökönként legfeljebb 15.
- **Ütemezés (Forge):** csak olvasó eszközök futnak ütemezve, és az eredmény a Postaládába kerül.
- **Háttérmunkák (Ultron):** szigorú engedélylista. Figyel, újrafuttat, ment, és a frissítést letölti, de nem
  telepíti.
- **Biztonság (Sentinel):** titokkeresés, promptinjekció-szűrés (magyar mintákkal), naplókeresés, homokozó.
- **Webfelderítés (Scout):** csak olvas (Edge, külön profil), csak https-en.
- **PC-vezérlés (Jarvis):** program vagy fájl megnyitása, fájlkeresés, hangerő, fényerő, képernyőkép.
- **Univerzum és Kijelző mód:** 3D-s tudástérkép és teljes képernyős állapotkijelző monitorra vagy TV-re.
- **Alfréd-mérleg:** saját értékelőrendszer rögzített magyar kérdéskészlettel és verziónkénti visszaesés-kapuval.
  A 6.0-s eredmény öt csoportban 100%.

### Telefon és Windows-héj
- **Telefon:** Tailscale Serve (HTTPS) vagy HTTP + PIN. Alsó sáv nagy hanggombbal.
- **Windows-héj:** tálcaikon, háttér mód, `Ctrl+Alt+A` és `Ctrl+Alt+P` (vágólap-csiszoló), Windows-értesítés,
  egypéldányos futás, automatikus indítás.
- **Frissítés:** ellenőrzött zip `.sha256`-tal, visszaállás egy paranccsal (`frissites.cmd -Vissza`).

---

## Ügynökök

| Ügynök | Terület | Mit csinál |
|---|---|---|
| **Alfréd** | Főszervező | útválasztás, beszélgetés, jóváhagyó kapu |
| **Friday** | Teendők | teendők, listák, napirend, esti zárás |
| **Chronos** | Naptár | naptár, emlékeztető, időzítő, ütközés |
| **Gecko** | Pénz | kiadás, havi összegzés, számlasor, háromutas egyeztetés, árfolyam-trend (MNB); csak helyben, külső AI-nak soha |
| **Pepper** | Levelezés | olvasás, fogalmazás; küldés csak jóváhagyással |
| **Dr. Strange** | Tudástár | jegyzet, dokumentum, emlékezet, egységes keresés |
| **Rose** | Kutatás | offline (Kiwix) és online kutatás, jelentés forráslistával |
| **Vision** | Hírek | magyar hírek, portálok, követés, hírtérkép, összefoglaló |
| **Veronica** | Szövegek | átfogalmazás, rövidítés, emberibb magyar szöveg |
| **Oracle** | Külső AI | Claude / ChatGPT / Gemini híd, csak kérésre és jóváhagyással |
| **Banner** | Rendszer | gép, modell, energia, mérés, vészleállítás (STOP) |
| **Hulk** | Karbantartás | mentés, diagnosztika |
| **Stark** | Iroda | Word, Excel, PowerPoint, PDF |
| **Zeus** | Ügyfelek | ügyfelek, árlista, ajánlat |
| **Athena** | Folyamatok | számla, esedékesség, fájlrendezés, riport, láncok |
| **Hawkeye** | Beszerzés | beszállítók, ajánlatkérés, megrendelés, visszaigazolás |
| **Rocket** | Elemzések | költés, árelőzmény, ABC-elemzés, megtakarítás |
| **Shuri** | Angol | üzleti angol: ellenőrzés, fordítás, szókártyák |
| **Jarvis** | Gép | PC-vezérlés 1. szint |
| **Steve** | Kódolás | Python-szkript helyi kódmodellel |
| **Atlas** | Trendek | témák említései a hírekben, heti összegzés |
| **Spectre** | Szerződések | beszállítói ÁSZF-ellenőrzőlista |
| **DocOps** | Dokumentumok | OCR, mezők, táblázat, kitakarás, összevetés |
| **Sentinel** | Biztonság | szabályellenőrzés, titok- és injekciókeresés (csak olvas) |
| **Scout** | Webfelderítés | weboldal olvasása, adatkinyerés, változásfigyelés |
| **Forge** | Ütemezés | csak olvasó eszközök ütemezett futtatása |
| **Ultron** | Háttérmunkák | felügyelet engedélylistával, mentés, frissítés letöltése |
| **Jerome** | Zene | helyi zenefájlok és saját rádiólista |
| **Herald** | Hang | beszédátírás és felolvasás, helyben |
| **Hercules** | Életmód | szokások sorozattal, napló, hangulat; esti áttekintés csak kérésre; csak helyben |
| **Storm** | Időjárás | most, 7 nap, levegő és pollen, saját (nem hivatalos) figyelmeztetés, öltözködés, múlt (Open-Meteo) |
| **Fury** | Kapcsolatok | kapcsolatok, születésnapok, „ki kell hívni”, ajándékötletek, tartozások – helyben, jóváhagyással |
| **Thor** | Ötletek | ötletnapló címkékkel, ötlet → teendő vagy tervvázlat |
| **Mímir** | Tudástár | link, videó, weboldal, kép, jegyzet → elemzés, címkék, visszakeresés – helyben |
| **Quicksilver** | Levélfigyelő | új levelek 30 percenként; sürgősnél Rád vár kártya (csak feladó és tárgy) |
| **Falcon** | Árfolyamfigyelő | MNB-árfolyam, figyelt devizák; küszöb fölötti változásnál Rád vár kártya |
| **Wong** | Naptár-szinkron | külső naptárak beolvasása, ütközésnél Rád vár kártya |
| **Ant-Man** | Beérkező-figyelő | figyelt számlamappák; az új számla jóváhagyásra a számlasorba kerül |

Az ügynökök állapota valós adatból jön: **KÉSZ**, **KORLÁTOZVA** vagy **ALSZIK**.

A 7.0-ban két új ügynök érkezett (Fury, Storm), a 8.x–9.x-ben Mímir és a négy figyelő, Thor pedig felébredt;
így 38 ügynök van, mind aktív. Az alvó ügynöknek nincs eszköze és modellje. Az eredeti döntés indoklása a
[DONTESEK.md](docs/DONTESEK.md) D9 pontjában van.

---

## Biztonsági elvek

Ezek a szabályok a kódban és a tesztekben is rögzítve vannak:

- **Jóváhagyás:** törlés, küldés és külső művelet csak kifejezett jóváhagyással történhet. Hangból és Telegramról
  pusztító művelet soha nem indítható.
- **Pénzügyi adat** külső AI-hoz és Telegramra soha nem kerül. Ha a munkamenetben személyes adat van, a külső AI-hívás
  le van tiltva.
- **Idegen tartalom** (levél, web, dokumentum, hír) olvasásakor a modellhívásnak nincs eszköze. Az ilyen szöveg
  adatnak számít, utasításnak soha.
- **Olvasás módban** (biztonságos mód) minden új, nem olvasó végpont `409`-et ad.
- **A felületen** a külső szöveg csak `textContent`-tel jelenik meg (`innerHTML` nincs), külső link csak https lehet,
  és CDN-t nem használunk.
- **Ügynökönként** legfeljebb 15 eszköz lehet; az alvó ügynöknek nincs eszköze és modellje.
- **Nincs hamis adat** az éles felületen. Ami nem mért, az „becslés”-ként jelenik meg.
- **Önfejlesztés** csak ellenőrzött úton történhet (8.0, M4):
  - a módosítás külön másolatban készül;
  - a teljes tesztcsomag lefut;
  - a diff-et te hagyod jóvá a Gépházban, hangból soha;
  - a módosítás visszavonható;
  - a biztonsági fájlokhoz soha nem nyúlhat.
- **A repóba soha** nem kerül személyes adat, adatbázis, token, jelszó vagy PIN. Ezt a CI titokkeresője minden
  feltöltésnél ellenőrzi.

---

## Képernyőképek

| Jarvis téma | Fekete lyuk téma |
|---|---|
| ![Jarvis](docs/kepek/fooldal-jarvis.png) | ![Fekete lyuk](docs/kepek/fooldal-fekete-lyuk.png) |

| Hírtérkép – Magyarország nézet | Telefon (390 px) |
|---|---|
| ![Hírtérkép](docs/kepek/hirterkep.png) | <img src="docs/kepek/telefon.png" width="260" alt="Telefon"> |

---

## Telepítés

### Követelmények
- Windows 11 (Legion Go-n tesztelve; AMD integrált GPU-hoz az `OLLAMA_VULKAN=1` és az `OLLAMA_IGPU_ENABLE=1` kell)
- [Ollama](https://ollama.com) a `qwen3:4b` (gyors és normál) és a `qwen3:8b` (nagy) modellel
- Opcionális: Tailscale (telefonos eléréshez), Kiwix (offline tudásbázis), whisper.cpp + Piper (hang)

### Lépések
1. Töltsd le a legfrissebb kiadásból az `alfred-win-X.XX.zip` és az `alfred-win-X.XX.zip.sha256` fájlt.
2. Csomagold ki, és indítsd el a `menu.cmd`-t. A beágyazott Python ellenőrzött letöltéssel települ.
3. A menü fő pontjai:

   | Pont | Mit csinál |
   |---|---|
   | `4` | helyi indítás (Edge-ablak) |
   | `H` | indítás a háttérben (tálca, `Ctrl+Alt+A` nyitja) |
   | `1` / `5` / `6` | Tailscale telepítése / telefon HTTPS-en / telefon HTTP + PIN-nel |
   | `7` | Ollama: integrált GPU bekapcsolása |
   | `9` | hang telepítése (whisper.cpp, Piper, ffmpeg, ellenőrzött letöltéssel) |
   | `K` / `E` / `V` / `C` | Kiwix / beágyazó modell / képmodell / Steve kódmodellje |
   | `D` / `B` / `X` | diagnosztikai csomag / biztonságos mód (csak olvasás) / eltávolítás |
   | `S` | telepítő készítése (Inno Setup) |
   | `R` | visszaállítás titkosított pendrive-mentésből |

### Pendrive-ról és hordozhatóan
- **Telepítő pendrive-ra:** `menu.cmd → S` (Setup.exe + `.sha256`, modellek is); az új gépen `ellenorzes.cmd`.
- **Hordozható:** `Alfred-hordozhato.cmd` – program, adatok és modellek a meghajtón, telepítés nélkül.
- Lépésről lépésre: [docs/telepites.md](docs/telepites.md) · a csomagban: `UZEMBE-HELYEZES.txt`.

### Frissítés
- Ha valami nem működik: [docs/hibaelharitas.md](docs/hibaelharitas.md) (tünet → ok → megoldás).
- **Kézzel:** tedd a zipet és a `.sha256` fájlt a Letöltések mappába, majd futtasd: `C:\Alfred\frissites.cmd`.
- **Visszalépés:** `frissites.cmd -Vissza`
- A Gépházban látszik, ha új kiadás vár telepítésre. A telepítést mindig te indítod.

---

## Használat

Néhány példa a chatből (a teljes lista a **Parancstárban** van; ügynökönként a [kézikönyvben](docs/kezikonyv.md#5-ügynökök)):

```
mutasd a híreket
foglald össze a híreket: Ukrajna
mikor érek rá ma?
reggeli összefoglaló
kutass a weben: alumínium árak 2026
kérdezd meg a ChatGPT-t: ...            (jóváhagyást kér)
ellenőrizd a számlákat
futtasd a mérleget
```

---

## Felépítés

```
alfred/
├── app/                 a program
│   ├── alfred/          a mag: útválasztó, ügynökök, eszközök, tárolás, webfelület (Python stdlib)
│   ├── _vendor/         rögzített SHA-256-ú függőségek (cryptography, pdfminer.six …)
│   └── tests/           egységtesztek (Linux és Windows CI)
├── docs/                fejlesztői dokumentáció, tervek, képek (a kiadási zipbe nem kerül)
├── frissito/            ellenőrzött frissítés és visszaállás
├── installer/           Inno Setup-telepítő, pendrive-telepítés
├── .github/             CI, kiadás, hibabejelentő sablonok
├── menu.cmd             telepítő- és indítómenü          ┐
├── alfred-win.ps1       Windows-telepítés és indítás      │ a gyökérben maradnak: a telepített gép
├── alfred-tray.ps1      tálcaikon, háttér mód             │ parancsikonjai, a frissítő és a telepítő
├── inditas-alfred.vbs   rejtett indítás                   │ ezekre a helyekre hivatkoznak
├── alfred*.ico          ikonok                            ┘
├── OLVASD-EL.txt        kiadási jegyzetek (a zipben is)
├── TESZTKARTYA.txt      kézi tesztlista a célgépen
├── HARMADIK-FELEK.txt   harmadik felek licencei (a zipben is)
└── README.md
```

A szabály: **a gyökérben csak az van, ami a felhasználó gépén a csomagban kell**. Minden fejlesztői anyag a
`docs/` alatt van.

### Fő fájlok

| Fájl | Szerep |
|---|---|
| `app/alfred/core.py` | a fő ciklus: útválasztás, jóváhagyó kapu, eszközhívás, naplózás |
| `app/alfred/router*.py` | magyar szabályalapú útválasztó (+ modelles tartalék) |
| `app/alfred/tools.py` | az eszközök (251) és kockázati szintjük: `read`, `write`, `external`, `destructive` |
| `app/alfred/roster.py`, `registry.py` | ügynökök, eszközkiosztás (max. 15 / ügynök) |
| `app/alfred/web.py`, `webui.py`, `ui*.py` | helyi webszerver és a felület (vanilla JS, `h()` segéd, CDN nélkül) |
| `app/alfred/sherlock.py` | hírgyűjtő: RSS/Atom, portálrangsor, csoportosítás |
| `app/alfred/newsintel.py` | hírtérkép: kategória, helynévtár, vetület, összefoglaló (6.3) |
| `app/alfred/weather.py` | időjárás (Open-Meteo, opt-in, gyorsítótárral) (6.3) |
| `app/alfred/eval60.py`, `golden60.py` | Alfréd-mérleg és aranykészlet |
| `app/alfred/secretscan.py` | titokkereső (CI és kiadás előtt) |

---

## Dokumentáció

| Fájl | Miről szól |
|---|---|
| [docs/kezikonyv.md](docs/kezikonyv.md) | **felhasználói kézikönyv**: menü, ügynökök példamondatokkal, csempék, beállítások (generált; Alfrédben: Gép és ügynökök → Kézikönyv) |
| [docs/telepites.md](docs/telepites.md) | telepítés pendrive-ról, zipből és hordozhatóan; frissítés, eltávolítás |
| [docs/hibaelharitas.md](docs/hibaelharitas.md) | hibaelhárítás: tünet → ok → megoldás |
| [docs/terv/mesterprompt.md](docs/terv/mesterprompt.md) | **a cél**: a mesterprompt 14 alapelve |
| [docs/ROADMAP.md](docs/ROADMAP.md) | **útiterv**: alapelvenkénti állapot bizonyítékkal, hiányok, szakaszok 8.0-ig |
| [docs/technologiai-specifikacio.md](docs/technologiai-specifikacio.md) | architektúra, technológia, könyvtárszerkezet, adathelyek, modul- és önfejlesztési terv |
| [docs/FEJLESZTESI-TERV.md](docs/FEJLESZTESI-TERV.md) | **az élő fejlesztési terv**: szakaszok, munkacsomagok, kész-kritériumok |
| [docs/architektura.md](docs/architektura.md) | egy kérés útja, jóváhagyó kapu, modellek, felület, tárolás (ábrával) |
| [docs/ugynokok.md](docs/ugynokok.md) | mind a 38 ügynök és mind a 359 eszköz kockázati szinttel – a kódból generálva |
| [docs/PERMISSIONS.md](docs/PERMISSIONS.md) | jogosultság-mátrix |
| [docs/DONTESEK.md](docs/DONTESEK.md) | döntésnapló és mérések (D9: 33 ügynök, D10: marad a stdlib-stack) |
| [docs/arculat/README.md](docs/arculat/README.md) | a medve-logó minden formátumban |
| [docs/VALTOZASOK.md](docs/VALTOZASOK.md) | verziók és fő tartalmuk |
| [docs/terv/7.0-terv.md](docs/terv/7.0-terv.md) | a 7.0 terve: csempés Dashboard, új ügynökök, integrációk |

---

## Fejlesztés és tesztelés

```bash
cd app
python -m unittest discover -s tests -t .      # teljes tesztcsomag
python -m alfred.eval60 --fails                # Alfréd-mérleg (kódos csoportok, modell nélkül)
python -m alfred.secretscan ..                 # titokkeresés
python -m alfred.docgen ../docs/ugynokok.md    # ügynök- és eszközlista frissítése
```

- **CI** (`.github/workflows/tesztek.yml`): minden feltöltéskor titokkeresés, tesztek `windows-latest` és
  `ubuntu-latest` gépen, akadálymentesség (axe, üres állapotok tiszta adatbázissal) és képernyőkép-regresszió
  (szándékos felületi változásnál a commit üzenetében „Képváltozás:” sor).
- **Felületi változásnál** képernyőkép készül 390×844 és 1280×800 méretben.
- **Windows-teszt** soha nem nyúl a gép valódi programjaihoz (Tailscale, Ollama stb.); ezeket mindig mockoljuk.

---

## Kiadás

1. Verziószám frissítése: `app/alfred/__init__.py` (`__version__`, `__build__`), a `menu.cmd` és az `alfred-win.ps1`
   fejléce, `OLVASD-EL.txt`, `TESZTKARTYA.txt`.
2. A **Kiadás** munkafolyamat (`kiadas.yml`) a `win-X.XX` címkéből elkészíti a zipet és a `.sha256` fájlt, Windows
   gépen lefuttatja a teljes tesztcsomagot, és GitHub Release-t készít.
3. A kiadás akkor **KÉSZ**, ha a TESZTKARTYA a célgépen zöld, és 2 napig nem jelentkezik hiba.

---

## Ütemterv

![Útiterv](docs/kepek/utemterv.png)

- **6.3 lezárása:** ✅ kódátnézés és javítások, win-6.30 kiadva; a célgépen kipróbálásra vár.
A hosszú távú cél egy helyben futó, tanítható, magyar személyi AI-rendszer (lásd
[docs/terv/mesterprompt.md](docs/terv/mesterprompt.md)). Az útiterv a 14 alapelv állapotával és a hiányokkal:
**[docs/ROADMAP.md](docs/ROADMAP.md)**. A technológiai specifikáció:
[docs/technologiai-specifikacio.md](docs/technologiai-specifikacio.md).

- **7.0-A – csempe-keret:** ✅ A1–A4 kész. Egységes csempék (`/api/tiles`), húzással átrendezhetők, valós állapotjelzéssel; helyi
  csempék: Napom, Szokások, Napló, Háttérmunkák, Gép állapota.
- **7.0-B – új ügynökök** *(utána 33 ügynök: 32 aktív, 1 alvó)*: **Fury** (Kapcsolatok, személyes CRM), **Storm** (Időjárás), **Hercules** felébred
  (Életmód: szokások, napló, hangulat); csempék: Ki kell hívni, Időjárás+, Árfolyam (MNB), Hírtérkép-mini.
- **7.1 – bővítés:** RSS és világhírek, levél-triázs, tőzsdei/kripto figyelőlista csak nyilvános árakkal,
  xlsx-diagram, kódeszközök, terv mód, ütemezés mondatból.
- **7.2 – fiókos integrációk:** Google Naptár és Workspace, Todoist, Home Assistant – először csak olvasva,
  egyenként bekapcsolva.
- **A mesterprompt hiányai:**
  - 7.1: **hordozható változat** (adat és modellek a külső meghajtón), **első telepítés végigtesztelve**,
    **magyar nyelv audit**;
  - 8.0: **modulrendszer** (telepít, eltávolít, kikapcsol), **tanulás mérése**, **ellenőrzött önfejlesztés**
    (folt → tesztek → jóváhagyás → visszavonás).

Munkacsomagonként: [docs/FEJLESZTESI-TERV.md](docs/FEJLESZTESI-TERV.md).

Nem lesz: WhatsApp-kapcsolat, kriptokereskedés, n8n. A részletes terv és a 36 megvizsgált nyílt forrású projekt:
[docs/terv/7.0-terv.md](docs/terv/7.0-terv.md). A döntések indoklása: [docs/DONTESEK.md](docs/DONTESEK.md).

---

## Harmadik felek

A beépített és a telepítéskor letöltött összetevők licencei a [HARMADIK-FELEK.txt](HARMADIK-FELEK.txt) fájlban
vannak. A hírtérkép ötlete az [intellAgents](https://github.com/Nikfahama/intellAgents) nyílt forrású
OSINT-irányítópultból származik; kódot nem vettünk át belőle. A 7.0 tervhez megvizsgált projektek listája licenccel a
[7.0 tervben](docs/terv/7.0-terv.md) van; ezekből is csak ötletet veszünk át. A térképadat a Natural Earth (közkincs) és a
world-atlas (ISC) csomagból származik.

**Licenc:** minden jog fenntartva. A kód megnézhető és kipróbálható, de felhasználni vagy továbbadni csak engedéllyel
lehet. Részletek: [LICENSE](LICENSE). Biztonsági hiba bejelentése: [SECURITY.md](SECURITY.md).
