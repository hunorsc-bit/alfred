# 009 – „How to design better APP SETTINGS” (Adrian K / @uiadrian, DesignMe Agency; TikTok @ux_snacks)

- **Forrás:** TikTok képes karusszel, 9 kép (borító + 8 elv), kézírásos magyarázó nyilakkal. Feltöltve: 2026-12-20.
- **Állapot:** vizsgálandó – közvetlenül a **Gépház** (beállítások) átnézéséhez.

## A nyolc elv és Alfréd

| # | Elv | Lényeg | Gépház-teendő |
|---|---|---|---|
| 01 | Csoportosítás | Összetartozó beállítások egy kontrasztos hátterű tárolóban; csoportok között nagyobb tér, csoportcímke fölötte („General”, „Legal”). **A felhasználó gondolkodása szerint, ne a kód szerkezete szerint.** | Átnézni, hogy a Gépház csoportjai a modulokat követik-e (`ugynokok`, `toolgate` …) vagy a felhasználó kérdéseit („Hogyan ér el a telefonom?”, „Mit láthat a külső AI?”) |
| 02 | Világos címke + leírás | Minden sor: ikon + rövid cím + egysoros, szürke leírás („Profilom – A személyes adataid kezelése.”) | Minden Gépház-sor kapjon egysoros magyar leírást (M-SZOTAR, 004 rokona) |
| 03 | Fontosak kiemelése | A gyakran használt vagy kritikus beállítás **felül, nagyobb ikonnal, kártyán**; ne öt szint mélyen | Felül: telefonos kapcsolat (PIN), hang be/ki, külső AI engedélye, önállósági szint (M-SZINT-CSUSZKA, 005) |
| 04 | Személyre szabott alapértékek | Az első indításkor néhány kérdés (név, mire használod), így később kevesebbet kell állítgatni; 1/7 … 7/7 folyamatjelző | `setupflow.py` – ellenőrizni, hogy a beállító varázsló kérdez-e ilyet, és látszik-e a „3 / 7” állás |
| 05 | Fokozatos mélység | 1. szint alapok → 2. szint adatok, kiegészítők → 3. szint ritkán módosított haladó dolgok | Haladó beállítások (modellek, naplók, titokkeresés) külön, „Haladó” mögött |
| 06 | Vizuális hierarchia | Csoporton belül kis rés, csoportok között nagy (M-RITMUS, 007); **nyíl ›** ha új képernyő nyílik, **kapcsoló** helyben, ha egyszerű be/ki | Kapcsolók a fő listán, ne külön oldalon |
| 07 | Kényes műveletek | Törlés, adatexport, adatvédelem: figyelmeztető ikon, **körvonalas piros gomb**, plusz megerősítő ablak, a következmény egy mondatban | Illik a márkakönyvhöz („kockázat előtt kérdez”): visszaállítás, memória törlése, tudástár törlése így |
| 08 | Keresés | 6–8 sornál hosszabb listához keresőmező | Alfrédban van `Ctrl K` menü- és fülkeresés (`ui80_nav.py`); **ellenőrizni, hogy egyes beállításokat is megtalál-e** („PIN”, „hang”), és telefonon is elérhető-e |

## Mintakódok
- **M-CSOPORTKARTYA** – kontrasztos hátterű csoport + csoportcímke fölötte.
- **M-SORLEIRAS** – ikon + cím + egysoros szürke leírás.
- **M-NYIL-KAPCSOLO** – › = új képernyő, kapcsoló = azonnali be/ki.
- **M-VESZELYGOMB** – körvonalas piros gomb + megerősítés + következmény egy mondatban.
- **M-HALADO** – háromszintű mélység, a haladó külön.

## Forma
Világos szürke lapok, óriás fekete nagybetűs cím („01. GROUP SETTINGS”), szürke magyarázó szöveg, a telefon egy
nagy lekerekített tálcán, körülötte **kézírásos megjegyzések nyilakkal**. Ez utóbbi Alfréd saját tervdokumentumaihoz
jó forma (pl. képernyőképek megjegyzéssel a `docs/kepek/`-ben).
