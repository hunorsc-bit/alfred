# 008 – „10 Navigation Ideas” (Iconly, TikTok @ux_snacks)

- **Forrás:** TikTok képes karusszel, Iconly ikoncsomag-bemutató, 11 kép (borító + 10 alsó navigációs sáv). Feltöltve: 2026-12-20.
- **Állapot:** ötlet
- Mind a 10 lap ugyanaz: szám-pirula, alkalmazástípus („Workout App”), egymondatos leírás, alatta egy **lebegő,
  pirula alakú alsó navigációs sáv** szaggatott keretben.

## A tíz változat röviden

| # | Típus | Megoldás |
|---|---|---|
| 1 | Meditáció | ikon + felirat mindenhol, az aktív fekete, középen **nagy narancs kör** (fő művelet) |
| 2 | Edzés | csak ikonok, az aktív **fehér pirulán**, középen kék „+” kör |
| 3 | Pénzügy | az aktív pirula **kinyílik, feliratot kap** („Home”), a többi csak ikon; a „+” **külön kör a sávon kívül** |
| 4 | Fitnesz | **szétszedett** sáv: aktív pirula felirattal + külön körgombok + sárga „+” |
| 5 | Videó | mint a 3, piros „+” kívül |
| 6 | Kripto | ikon + felirat, az aktív csak **sötétebb/félkövér**, nincs háttér |
| 7 | Piactér | az aktív pirula a sor végén is lehet („Settings”), a kör a **keresés** |
| 8 | Gyaloglás | fekete „+” középen, aktív fehér pirula |
| 9 | E-mail | aktív „Inbox” pirula, kívül **ceruza** (írás) kör |
| 10 | Bank | aktív „Home” pirula, kívül sötétkék **keresés** kör |

## Mit érdemes átvenni

### M-NYILOPIRULA – csak az aktív pont kap feliratot
Az aktív menüpont pirulává nyílik és kiírja a nevét, a többi csak ikon (3, 5, 7, 9, 10). Kevés helyen is érthető,
és az aktuális hely mindig ki van írva. **Viszont** a 007 (M-IKONFELIRAT) szerint a nem aktív ikonoknak is kell
felirat – Alfrédnál a kompromisszum: telefonon 3–4 pont **mindig felirattal** (Ma, Rád vár, Munka, Több), a
nyíló pirula csak asztali kis ablakban vagy a kioszk módban.

### M-FOMUVELET – külön kör a fő műveletnek
A sávtól elválasztott, színes kör egyetlen fő művelettel. Alfrédnál ez a **mikrofon / „Szólj Alfrédnak”** gomb
lenne: telefonon mindig kéznél, a navigációtól elkülönítve (a hangvezérlés a terv része). Alternatíva: „+ új
feladat”.

### M-LEBEGOSAV – lebegő, lekerekített alsó sáv
A sáv nem tapad a képernyő aljára, hanem lebeg, nagy sugárral, puha árnyékkal. A HUD-hoz és a világos témához is jó.

## Illesztés Alfrédhoz
- Alfréd telefonos alsó sávja ma: Ma, Rád vár, Munka + Több (`docs/navigacio.md`, `ui80_nav.py`). A fő művelet
  köre (mikrofon) hiányzik – ez a legnagyobb nyereség.
- A sáv minden eleme legalább 44 × 44 (M-44, 007).
