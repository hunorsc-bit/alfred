# Útiterv – az Alfréd a 10.0-ig (alapfunkciók kész)

A cél leírása: [terv/mesterprompt.md](terv/mesterprompt.md). A munkacsomagok részletei:
[FEJLESZTESI-TERV.md](FEJLESZTESI-TERV.md). A felépítés és a technológia:
[technologiai-specifikacio.md](technologiai-specifikacio.md).

**Állapot (2026-12-12):**
- A célgépen a **7.0 (win-7.00)** fut; a frissítő tesztjei ott is zöldek (1325). A TESZTKARTYA 7.0-s pontjainak kipróbálása folyik.
- Tesztek: 1325 zöld (Linux). A Windows CI (`windows-latest`) minden feltöltéskor fut.

**A cél: a 10.0-val az alapfunkciók készek** (lásd D13 a [DONTESEK.md](DONTESEK.md)-ben):

| Verzió | Mi készül |
|---|---|
| 7.x | 7.1 bővítés, hordozható változat (M1), első telepítés végig (M5), magyar nyelv audit (M6); 7.2 fiókos integrációk |
| **UI-80** (a 7.x után, `ui-80` ág) | **UI/UX-átalakítás** a [terv](terv/8.0-ui-ux-terv.md) F0–F9 fázisaival: tokenek, 10 téma, 8 főpontos navigáció, 37 ügynök a felületen, dashboard, nézetmódok; párhuzamosan a 8.0-val (D14) |
| 8.0 | modulrendszer (M2), tanulás mérése (M3), ellenőrzött önfejlesztés (M4) |
| **9.00–9.50** | **új ügynökök és eszközök** – 37 ügynök: Quicksilver, Falcon, Wong, Ant-Man (D14); Thor ébred, hézagelemzés, ügynökönként legfeljebb 15 eszköz |
| **9.51–9.99** | **márkakönyv és véglegesítés** az UI-80 alapján: a 37 ügynök felülete, témák finomhangolása, telefon és web, használhatósági teszt |
| **10.0** | **KÉSZ-kritérium:** mind a 14 alapelv ✅, minden TESZTKARTYA zöld, 2 hét hibamentes használat, magyar kézikönyv; win-10.00 |

![Útiterv](kepek/utemterv.png)

## Őszinte kiindulópont

A mesterprompt „első működő verziója” lényegében **már létezik**. A 6.x tudja ezt:
- telepíthető pendrive-ról Windows 11-re;
- helyi Ollama-modellel dolgozik;
- magyarul beszél;
- 33 ügynöke van (32 aktív, 1 alszik – Thor); ma 38, mind aktív;
- van jóváhagyó kapuja.

Amit **nem** tud még, az lent a „Hiány” oszlopban áll. A Windows-oldalt (tálca, telepítő, hang, Legion Go)
csak a felhasználó próbálja ki a célgépen. Ami ott nincs igazolva, azt nem tekintjük késznek.

## A 14 alapelv állapota

Frissítve: 2026-12-20 (Z2). Jelölés: ✅ kódban kész és tesztelt · ⏳ a célgépen még nincs igazolva.
Az alapelv akkor ✅ véglegesen, ha a „Célgépen igazolja” oszlop TESZTKARTYA-szakaszainak minden pontja „működik”.
A valós állapotot a Gépház **10.0 KÉSZ-kritérium** kártyája mutatja (`app/alfred/kesz10.py`, parancssorból:
`python -m alfred.kesz10`); ez a táblázat ugyanazt a listát (`PRINCIPLES`) írja le.

| # | Alapelv | Kód | Bizonyíték (modul · teszt) | Célgépen igazolja |
|---|---|---|---|---|
| 1 | Helyben fut | ✅ | `terminal.py`, `web.py` (csak `127.0.0.1` / Tailscale) · `test_m1_hordozhato`, `test_m5_telepites` | ⏳ T |
| 2 | Helyi Ollama-modellek | ✅ | `modelroute.py` (qwen3 4B/8B; külső AI csak kérésre) · `test_w2` | ⏳ T |
| 3 | Az adat a gépen marad | ✅ | `cryptobox.py`, `permissions.py` (pénzügyi adat külső AI-hoz soha) · `test_w112`, `test_g4` | ⏳ T, H |
| 4 | Szakosodott ügynökök | ✅ | `roster.py` (38, mind aktív), `toolgate.py` (≤ 15 eszköz) · `test_w3b_roster`, `test_e3_figyelok` | ⏳ E |
| 5 | Központi koordinátor | ✅ | `coord90.py`, `router.py` · `test_e5_koordinator` | ⏳ K |
| 6 | Jóváhagyás külső és visszafordíthatatlan műveletnél | ✅ | `permissions.py`, jóváhagyó kapu (`core.py`) · `test_core` | ⏳ G |
| 7 | Tudásbázis | ✅ | `kbase.py` (tudástár, Mímir, Kiwix) · `test_g3`, `test_c9_vault` | ⏳ G |
| 8 | Tanulás a visszajelzésből | ✅ | `learnmetric.py` (M3: heti mérés, előtte/utána) · `test_m3_tanulas` | ⏳ M |
| 9 | Fejlesztési javaslatok | ✅ | `learnmetric.py` (rangsor: gyakoriság × hatás), `insights.py` · `test_m3_tanulas` | ⏳ M |
| 10 | Önfejlesztés csak ellenőrzötten, tesztelve, visszavonhatóan | ✅ | `selfdev.py` (M4: másolatban tesztelve, Gépházban jóváhagyva, visszavonható) · `test_m4_onfejlesztes` | ⏳ M |
| 11 | USB-telepítés és hordozható változat | ✅ | `portable.py` (M1) · `test_m1_hordozhato` | ⏳ T, H |
| 12 | Az első telepítés után működő alap-asszisztens | ✅ | `postinstall.py` (M5), üres állapotok (U8) · `test_m5_telepites`, `test_u8_ures` | ⏳ T, U8 |
| 13 | Telepíthető és eltávolítható modulok | ✅ | `modules.py` (M2: telepít, eltávolít, ki/be) · `test_m2_modulok` | ⏳ M |
| 14 | Teljesen magyar, minden tesztelve, nem állít valótlant | ✅ | `hufmt.py` (M6), `fulltest.py`; valós állapotjelzés · `test_m6_nyelv`, `test_u7_wcag` | ⏳ U7, U8 |

## Döntések (2026-12-12)

1. **Ügynökszám: 33.**
   - A 7.0-B eredeti terve marad: Fury (Kapcsolatok) és Storm (Időjárás) új ügynök, Hercules felébred.
   - A 7.0 után 33 ügynök lesz, ebből 32 aktív és 1 alvó (Thor).
   - A mesterprompt „31 ügynök, 29 + 2” pontja így a **6.x állapotát** írja le, a cél 33. Indoklás: [DONTESEK.md](DONTESEK.md) D9.
2. **Technológia: marad a mostani** (Python stdlib, `app/_vendor`, vanilla JS). FastAPI + React + TypeScript nem lesz.
   Indoklás: [DONTESEK.md](DONTESEK.md) D10.

## Szakaszok

Minden szakasz egy GitHub-mérföldkő, minden sor egy issue: M1–M6 → #41–#61; UI-80 → #86–#95; 9.00–9.50 → #65–#72; 9.51–9.99 → #73–#82; 10.0 → #83–#85. A két döntés (#62, #63) lezárva. Áttekintő issue jelölőnégyzetekkel: #64. Kiadás csak a szakasz végén, és csak kérésre.

| Sorrend | Szakasz | Cél | Verzió |
|---|---|---|---|
| 0 ✅ | 6.3 lezárása | javítások, ingadozó teszt, angol párok, kódátnézés | win-6.30 |
| 1 ✅ | 7.0-A csempe-keret | csempe-keret, csemperács, helyi csempék, Szokások/Napló | 7.0 |
| 2 ✅ | 7.0-B ügynökök | Fury és Storm új, Hercules ébred → 33 ügynök; Árfolyam, Hírtérkép-mini | win-7.00 (kiadva; lezárás a TESZTKARTYA után) |
| **3** | **M1 – Hordozható változat** | Alfréd + adat + modellek egy külső SSD-n; telepítés nélkül indul | 7.1 |
| **4** | **M5 – Első telepítés végig** | tiszta Windows 11 → működő magyar asszisztens egy úton, mérve | 7.1 |
| 5 | 7.1 bővítés | Vision, Pepper, Gecko, Stark, Forge, terv mód, OCR | 7.1 |
| **6** | **M6 – Magyar nyelv audit** | minden felirat, hibaüzenet, napló és hangválasz magyar | 7.1 |
| 7 | 7.2 fiókos integrációk | csak olvasva, Gépházból bekapcsolva | 7.2 |
| **8** | **M2 – Modulrendszer** | modul = csomag manifesttel; telepít, eltávolít, kikapcsol, verzió | 8.0 |
| **9** | **M3 – Tanulás mérése** | a javaslatok és a tanulás hatása mérve, rangsorolva | 8.0 |
| **10** | **M4 – Ellenőrzött önfejlesztés** | javaslat → folt homokozóban → tesztek → diff → jóváhagyás → visszagörgetés | 8.0 |
| **UI-80** | **UI/UX-átalakítás** (`ui-80` ág) | F0 előkészítés · F1 tokenek, 10 téma · F2 ikonok · F3 navigáció · F4 ügynökfelület · F5 dashboard · F6 nézetmódok · F7 mozgás, a11y, telefon · F8 régi rétegek ki · F9 átadás | a 7.x után, a 8.0 mellett |
| **11** | **E – Ügynökök és eszközök** | 4 új figyelő (Quicksilver, Falcon, Wong, Ant-Man → 37), Thor ébred, eszköz-hézagelemzés, többügynökös kérések, eszközminőség-kapu | 9.00–9.50 |
| **12** | **U – Márka és UI/UX** | márkakönyv, dizájnrendszer, témák, információs architektúra, telefonos és webes felület teljes átdolgozása, akadálymentesség | 9.51–9.99 |
| **13** | **Z – 10.0 alapfunkciók kész** | KÉSZ-kritérium, kézikönyv, tiszta telepítés, win-10.00 | 10.0 |

### E – Ügynökök és eszközök (9.00–9.50)

| # | Munkacsomag | Kész, ha |
|---|---|---|
| E0 ✅ | Döntés: 37 ügynök (D14) | eldöntve 2026-12-12 |
| E1 ✅ | Thor ébred – Ötletek: ötletnapló, ötlet → teendő/terv, Ötletek csempe | ≤15 eszköz, tesztek, mérleg-mondatok, képernyőkép |
| E2 ✅ | Eszköz-hézagelemzés ügynökönként | rangsorolt hiánylista (`docs/eszkoz-hianylista.md`) |
| E3 ✅ | Új figyelők: Quicksilver (levél), Falcon (árfolyam), Wong (naptár-szinkron), Ant-Man (beérkező számlák) | 38 ügynök (37 + Mímir), valós állapot, tesztek zöldek (D17) |
| E4 ✅ | Meglévő ügynökök eszközbővítése (9.1–9.4) | 26 új eszköz, a hiánylista minden sora ✅, egyik ügynök sem lépi át a 15-öt (Chronos 14: hely a Google Naptárnak) |
| E5 ✅ | Több ügynököt érintő kérések (a 7.1 Terv módra építve) | 11 többlépéses + 3 „nem bontható” mérleg-mondat zöld (új csoport: több ügynökös kérés) |
| E6 ✅ | Eszközminőség-kapu a CI-ban | `python -m alfred.toolgate` a CI-ban: piros új hiánynál; a régi hiányok alapállapotban, csak csökkenhetnek |
| E7 ⏳ | 9.50 zárás | win-9.50 kiadva (2026-12-18); a Legion Gón zöld tesztkártya hiányzik |

### U – Márka, megjelenés, UI/UX (9.51–9.99)

Az alap az UI-80 ágon készül ([terv](terv/8.0-ui-ux-terv.md), #86–#95); itt a véglegesítés és a 37 ügynökre való kiterjesztés.

| # | Munkacsomag | Kész, ha |
|---|---|---|
| U1 ✅ | Márkakönyv: név, medve-logó, hangnem, színek, tipográfia, ikonok (`docs/marka.md`) | a felhasználó jóváhagyta (2026-12-18) |
| U2 ✅ | Dizájnrendszer: tokenek + komponenskönyvtár a `h()` segédre, mintaoldal | nincs beégetett szín a nézetekben (teszt: `test_u2_dizajn`) |
| U3 ✅ | Témák: Alap, Jarvis, Fekete lyuk + világos / sötét / nagy kontraszt | minden téma minden nézetben átnézve (gépi WCAG-mérés, `test_u3_temak`) |
| U4 ✅ | Információs architektúra és navigáció | minden nézet legfeljebb 2 lépésből elérhető |
| U5 ✅ | Telefonos felület teljes átdolgozása (390 px-től, PWA) | nincs vízszintes görgetés, TESZTKARTYA telefonon |
| U6 ✅ | Webes és asztali felület (1280 px, Legion Go 1920×1200, kontroller) | kontrollerrel végigjárható |
| U7 ✅ | Akadálymentesség (WCAG 2.2 AA) | automatikus ellenőrzés a CI-ban + kézi lista |
| U8 ✅ | Első indítás és üres állapotok | tiszta adatbázissal minden nézet érthető |
| U9 🟡 | Használhatósági teszt + képernyőkép-regresszió | regresszió a CI-ban ✅; a teszt a fejlesztés legvégén, eredmény a DONTESEK-ben |
| U10 ✅ | 9.99 zárás | README-képek cseréje, TESZTKARTYA telefon + asztal; win-9.99 kiadva (2026-12-20) |

### Z – 10.0: az alapfunkciók készek

- A 14 alapelv mind ✅ (a fenti táblázat). **Z1 ✅ (2026-12-20):** a négy feltétel valós állapota a Gépház
  „10.0 KÉSZ-kritérium” kártyáján; a TESZTKARTYA pontjai ott jelölhetők; `teszt.cmd` eredménye a 4. feltétel.
- Minden TESZTKARTYA-pont zöld a Legion Gón és telefonon; utána 2 hét hibamentes napi használat.
- Teljes tesztcsomag zöld, titokkeresés 0 találat, a mérleg nem esett vissza.
- **Z2 ✅ (2026-12-20):** magyar felhasználói kézikönyv (`docs/kezikonyv.md`, a kódból generálva: menü, 38 ügynök
  példamondatokkal, csempék, beállítások), telepítési útmutató pendrive-ról / zipből / hordozhatóan (`docs/telepites.md`),
  hibaelhárítás (`docs/hibaelharitas.md`); a felületen Gép és ügynökök → Kézikönyv, kereséssel, telefonon is.
- Tiszta telepítés és frissítés a 9.99-ről; win-10.00 kiadva (2026-12-22, a felhasználó kérésére): új főoldal (Áttekintés, telefonos Ma, napi jelentés).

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
