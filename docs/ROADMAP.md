# Útiterv – az Alfréd a mesterprompt céljáig

A cél leírása: [terv/mesterprompt.md](terv/mesterprompt.md). A munkacsomagok részletei:
[FEJLESZTESI-TERV.md](FEJLESZTESI-TERV.md). A felépítés és a technológia:
[technologiai-specifikacio.md](technologiai-specifikacio.md).

**Állapot (2026-12-12):**
- A célgépen a 6.1 (win-6.10) fut.
- A 6.3 a mainen van, kiadatlan.
- A 7.0-A1–A4 (csempe-keret és csemperács) és az új medve-logó a mainen van.
- Tesztek: 1257 zöld (Linux). A Windows CI (`windows-latest`) minden feltöltéskor fut.

## Őszinte kiindulópont

A mesterprompt „első működő verziója” lényegében **már létezik**. A 6.x tudja ezt:
- telepíthető pendrive-ról Windows 11-re;
- helyi Ollama-modellel dolgozik;
- magyarul beszél;
- 31 ügynöke van (29 aktív, 2 alszik);
- van jóváhagyó kapuja.

Amit **nem** tud még, az lent a „Hiány” oszlopban áll. A Windows-oldalt (tálca, telepítő, hang, Legion Go)
csak a felhasználó próbálja ki a célgépen. Ami ott nincs igazolva, azt nem tekintjük késznek.

## A 14 alapelv állapota

Jelölés: ✅ kész és tesztelt · 🟡 részben · ❌ hiányzik

| # | Alapelv | Állapot | Bizonyíték | Hiány → szakasz |
|---|---|---|---|---|
| 1 | Helyben fut | ✅ | `data_dir()` = `ALFRED_DATA`; a szerver csak `127.0.0.1`-en vagy Tailscale-en figyel | – |
| 2 | Helyi Ollama-modellek | ✅ | `modelroute.py`: qwen3:4b / 8b, nomic-embed-text; külső AI (Oracle) csak kérésre | – |
| 3 | Az adat a gépen marad | ✅ | pénzügyi adat külső AI-hoz soha (teszt); mezőszintű titkosítás (`cryptobox.py`, DPAPI) | – |
| 4 | 31 ügynök: 29 aktív, 2 alvó | ✅ | `roster.py`; Thor és Hercules alszik; az alvónak nincs eszköze és modellje | **ütközés a 7.0-B-vel**, lásd lent |
| 5 | Központi koordinátor | ✅ | Alfréd útválasztó → ügynök → eszköz; `Team.summary()` | – |
| 6 | Jóváhagyás külső és visszafordíthatatlan műveletnél | ✅ | jóváhagyó kapu, [PERMISSIONS.md](PERMISSIONS.md); hangból és Telegramról pusztító művelet soha | – |
| 7 | Tudásbázis | ✅ | tudástár, szemantikus keresés, Kiwix/ZIM, dokumentumok | – |
| 8 | Tanulás visszajelzésből | 🟡 | a javításokból tanuló tudástár; memória-javaslat jóváhagyással (memtools) | nincs mérés, hogy a tanulás javít-e → **M3** |
| 9 | Fejlesztési javaslatok | 🟡 | `insights.suggestions`, fejlesztési kérések (devreq) | nincs rangsor és visszakövetés → **M3** |
| 10 | Önfejlesztés csak ellenőrzötten, tesztelve, visszavonhatóan | 🟡 | Steve homokozó (AST-engedélylista, audit hook); a frissítő sha256-tal és visszagörgetéssel | a saját kódját nem módosítja; nincs „javaslat → tesztelt folt → jóváhagyás → visszagörgetés” lánc → **M4** |
| 11 | USB-telepítés és hordozható változat | 🟡 | Inno Setup telepítő, pendrive-másolás visszaolvasással (menü S), mentés-visszaállítás (menü R) | nincs hordozható mód (adat és modell a külső meghajtón) → **M1**; a tiszta telepítés végigtesztelése → **M5** |
| 12 | Az első telepítés után működő alap-asszisztens | 🟡 | első indítási varázsló (`ui.onboarded`), beágyazott Python sha256-ellenőrzéssel | modell-letöltés, iGPU és hibák végigvezetése egy úton → **M5** |
| 13 | Telepíthető és eltávolítható modulok | 🟡 | `extend.py`: `.alfred` csomag (szkript, folyamat): telepítés, lista, export | **nincs eltávolítás**, ki/be kapcsolás, függőség, verzió; üzleti modul (CRM) nincs → **M2** |
| 14 | Teljesen magyar, minden tesztelve, nem állít valótlant | 🟡 | magyar felület és útválasztó; 1257 teszt; állapotjelzés: KÉSZ / KORLÁTOZVA / ALSZIK | nincs magyar-nyelvi audit (felirat, hibaüzenet, napló) → **M6** |

## Döntést igényel

1. **Ügynökszám.** A mesterprompt szerint 31 ügynök van, ebből 29 aktív és 2 alvó.
   - A 7.0-B terve két új ügynököt hoz (Fury, Storm), és felébreszti Herculest. Ezzel 33 ügynök lenne, ebből 2 alvó.
   - **Javaslat:** a 31 marad. Storm feladata (időjárás) Alfrédnál vagy Jarvisnál marad csempeként. Fury
     kapcsolat-funkciói Pepperhez kerülnek. Hercules ébred, Thor alszik. Így 31 ügynök lesz, 30 aktív és 1 alvó.
   - Ha a „2 alvó” is kötelező, Hercules ébresztése elmarad, és a Szokások/Napló Fridayhez kerül.
2. **Technológia.** Marad a stdlib + vanilla JS, vagy FastAPI + React + TypeScript lesz?
   - **Javaslat:** marad a jelenlegi. Kevesebb függőséget hoz, a beágyazott Pythonnal pendrive-ról is fut,
     és az 1257 teszt erre épül.

## Szakaszok

Minden szakasz egy GitHub-mérföldkő, minden sor egy issue: M1–M6 → 5–10. mérföldkő, #41–#61. A két döntés: #62 és #63. Kiadás csak a szakasz végén, és csak kérésre.

| Sorrend | Szakasz | Cél | Verzió |
|---|---|---|---|
| 0 | 6.3 lezárása | javítások, ingadozó teszt, angol párok, kódátnézés | win-6.30 |
| 1 | 7.0-A csempe-keret | A1–A4 ✅; A5 helyi csempék, A6 Szokások/Napló tároló | 7.0 |
| 2 | 7.0-B ügynökök | az 1. döntés szerint | win-7.00 |
| **3** | **M1 – Hordozható változat** | Alfréd + adat + modellek egy külső SSD-n; telepítés nélkül indul | 7.1 |
| **4** | **M5 – Első telepítés végig** | tiszta Windows 11 → működő magyar asszisztens egy úton, mérve | 7.1 |
| 5 | 7.1 bővítés | Vision, Pepper, Gecko, Stark, Forge, terv mód, OCR | 7.1 |
| **6** | **M6 – Magyar nyelv audit** | minden felirat, hibaüzenet, napló és hangválasz magyar | 7.1 |
| 7 | 7.2 fiókos integrációk | csak olvasva, Gépházból bekapcsolva | 7.2 |
| **8** | **M2 – Modulrendszer** | modul = csomag manifesttel; telepít, eltávolít, kikapcsol, verzió | 8.0 |
| **9** | **M3 – Tanulás mérése** | a javaslatok és a tanulás hatása mérve, rangsorolva | 8.0 |
| **10** | **M4 – Ellenőrzött önfejlesztés** | javaslat → folt homokozóban → tesztek → diff → jóváhagyás → visszagörgetés | 8.0 |

### M1 – Hordozható változat

| # | Munkacsomag | Kész, ha |
|---|---|---|
| M1.1 | `hordozhato.flag` a program mellett → `ALFRED_DATA` = `<meghajtó>\Alfred\data`, `OLLAMA_MODELS` = `<meghajtó>\Alfred\modellek` | egységteszt: a flag minden adatútvonalat a meghajtóra visz; semmi nem íródik `%LOCALAPPDATA%`-ba |
| M1.2 | `Alfred-hordozhato.cmd`: beágyazott Python és Ollama a meghajtóról, telepítés nélkül | a TESZTKARTYA új pontja: idegen Windows 11-en a pendrive-ról indul |
| M1.3 | Meghajtó-kihúzás kezelése: az adatbázis WAL-módban, biztonságos leállítás a tálcáról | a kihúzás után az adatbázis épen megnyílik (teszt: megszakított írás) |
| M1.4 | Titkosítás hordozható módban: DPAPI helyett jelszóval védett kulcs (gépfüggetlen) | az adat másik gépen csak a jelszóval nyílik meg |

### M2 – Modulrendszer

| # | Munkacsomag | Kész, ha |
|---|---|---|
| M2.1 | `module.toml` manifest: név, verzió, gazda-ügynök, eszközök, csempék, táblák, jogosultságok | séma-validátor; rossz manifest esetén érthető magyar hiba |
| M2.2 | Telepítés, **eltávolítás**, ki/be kapcsolás; táblák migrációval és visszagörgetéssel | eltávolítás után nem marad eszköz, csempe vagy útvonal; az adat külön kérdésre törlődik |
| M2.3 | Biztonsági kapu: ügynökönként legfeljebb 15 eszköz, aláírás vagy sha256, jogosultság-lista jóváhagyással | teszt: a 16. eszköz és a jogosultság nélküli hívás elutasítva |
| M2.4 | Első üzleti modul: Zeus **Ügyfelek** (ügyfél, árlista, ajánlat) kiemelése a magból modulba | telepíthető és eltávolítható; a mag nélküle is zöld; a meglévő adat megmarad |
| M2.5 | Gépház „Modulok” oldal | 390 és 1280 px képernyőkép; kontrollerrel kezelhető |

### M3 – Tanulás és javaslatok mérése

| # | Munkacsomag | Kész, ha |
|---|---|---|
| M3.1 | Kérdésnapló-mérés: útválasztás-találat, javítások száma hetente | heti szám a Gépházban, valós adatból |
| M3.2 | Javaslat-rangsor: gyakoriság × hatás; elfogadva / elvetve visszakövetéssel | egy javaslat végig követhető a naplóban |
| M3.3 | Visszamérés: a tanult szabály javított-e (előtte/utána) | a mérés eredménye a DONTESEK-ben |

### M4 – Ellenőrzött önfejlesztés

| # | Munkacsomag | Kész, ha |
|---|---|---|
| M4.1 | Védett fájlok listája (biztonság, jóváhagyó kapu, frissítő, jogosultságok, titokkeresés) – ezekhez soha nem nyúl | teszt: a védett fájlt érintő folt elutasítva |
| M4.2 | Folt készítése elkülönített másolatban (Steve), a teljes tesztcsomag ott fut | piros teszt esetén nincs jóváhagyási kérés |
| M4.3 | Jóváhagyó oldal: diff, tesztkimenet, kockázat; csak a Gépházból, hangból soha | a jóváhagyás nélküli folt nem kerül élesbe |
| M4.4 | Alkalmazás a frissítőn át, visszaállítási ponttal; egy kattintással visszavonható | teszt: a visszavonás után a fájlok bitre egyeznek |

### M5 – Első telepítés végig

| # | Munkacsomag | Kész, ha |
|---|---|---|
| M5.1 | Egy út: pendrive → telepítő → Python → Ollama → modell → iGPU → első kérdés | a TESZTKARTYA „tiszta gép” szakasza zöld |
| M5.2 | Hiba esetén magyar teendőlista (nincs net, kevés hely, nincs Ollama) | mindegyik ágra mockolt teszt |
| M5.3 | Telepítés utáni önellenőrzés: `--winport-teszt` + modellpróba + hang | jelentés a Gépházban |

### M6 – Magyar nyelv audit

| # | Munkacsomag | Kész, ha |
|---|---|---|
| M6.1 | Automatikus ellenőrzés: angol szó a magyar feliratban, hibaüzenetben, naplóban | teszt, engedélylistával (pl. Ollama, CPU) |
| M6.2 | Hangválaszok és dátum/szám formátum (2026. 12. 12., 1 234,5) | egységteszt a formázóra |

## Nem lesz

Döntés szerint (lásd [DONTESEK.md](DONTESEK.md)):
- WhatsApp;
- kriptokereskedés;
- n8n;
- külső skill-piactér;
- szabad szöveges Telegram;
- 👍/👎-visszajelzés gomb (W13-ban elvetve; a tanulás a javításokból jön).

A „MEDVE” átnevezés sem lesz: a név Alfréd, csak a medve-logót vettük át.
