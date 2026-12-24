# 012 – „How to Design Clean Interface” (Jan Mráz / @janm_ux, Atheros; TikTok @ux_snacks)

- **Forrás:** TikTok képes karusszel, 7 kép (borító + 6 szabály, méretezett példákkal). Feltöltve: 2026-12-20.
- **Állapot:** vizsgálandó – ez is **ellenőrző lista**, és van konkrét lelete a kódban.

## A hat szabály

| # | Szabály | Részlet | Alfrédban |
|---|---|---|---|
| 01 | **8pt/4pt térköz** | Minden térköz és méret 8 (vagy 4) többszöröse. Példa-oldalsáv: menüsor 40 magas, sorok között 4, csoportcím előtt 24, ikon és szöveg között 12, keret 24 | **Lelet:** térköz-token nincs; a `ui80_*.py` fájlokban 247 `gap/padding/margin` érték közül **138 nem osztható 4-gyel** (6, 10, 14 px a leggyakoribbak). Javaslat: `--s1:4 --s2:8 --s3:12 --s4:16 --s6:24 --s8:32` tokenek, és fokozatos átállás (M-RITMUS, 007) |
| 02 | **Betűskála előre** | Alapméret 14, arány 1,2, sormagasság 1,2 → 10 / 12 / 14 / 17 / 20 / 24 / 29 / 35 / 42 | Van skála (`--fs-xs 12 … --fs-4xl 40`), ez rendben; a skálán kívüli `font-size` értékeket érdemes megkeresni |
| 03 | **Színhasználat 60-30-10** | 60% semleges alap, 30% sötét/másodlagos, **10% fő szín** – csak a legfontosabb elemeken | Kiemelőszín (`--acc`, HUD-ban `--hud-c`) csak a fő műveleten és az állapoton; a HUD-ban most sok elem türkiz – átnézni |
| 04 | **Egységes ikonok** | Egy ikoncsalád: azonos vonalvastagság, lekerekítés, kitöltés; ne keveredjen színes és vonalas | Alfrédnak van saját ikoncsaládja (`ui80_icons.py`) – ellenőrizni, hogy nincs-e mellette emoji vagy más stílusú ikon |
| 05 | **Igazítás** | Rács szerinti igazítás; a mutatók címkéi és számai egy függőleges vonalon | Mutatócsempék (M-MUTATO) és táblák: bal oldali igazítás egy vonalra |
| 06 | **Kékes semleges szürkék** | Tiszta szürke helyett enyhén kékes szürkeskála (sötét palakéktől a fehérig) – modernebb, tisztább | A világos és sötét téma semleges színeit (`--surf`, `--line`, `--dim`) enyhén hűvös árnyalatra hangolni; a HUD-hoz illik |

## Mintakódok
- **M-8PT** – 4/8 px térköz-rács, tokenekkel.
- **M-603010** – 60% semleges, 30% másodlagos, 10% kiemelőszín.
- **M-KEKSZURKE** – enyhén kékes semleges skála szürke helyett.
