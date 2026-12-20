# 014 – „UI Design Spacing Tactics – Design for beginners” (TikTok @radnolan)

- **Forrás:** TikTok-videó, @radnolan, 45 mp, álló. Feltöltve: 2026-12-20.
- **Állapot:** vizsgálandó – a 012 (M-8PT) és a 007 (M-RITMUS) gyakorlati párja.
- Példa: sötét lila „Good Morning, Nolan!” napi rutin-alkalmazás (Timer, Drink Water 6/10 gyűrű, Ongoing, Routines csempék).

## A módszer: a térköz a hierarchiával nő
A képernyőt **atomic design** szintekre bontja, és minden szinthez saját, egyre nagyobb térköz tartozik:

| Szint | Mi az | Térköz a videóban |
|---|---|---|
| **Elem (atom)** | ikon + cím + idő egy csempén belül | **6 px** a sorok között |
| **Csoport (molekula)** | csempék egy sorban (Routines), gomb + link egy kártyán | **8 px** gomb belső margó, **12 px** gomb és alatta a link között |
| **Szakasz (organizmus)** | „Ongoing”, „Routines” blokk címmel | nagyobb, mint a csoporton belüli (a videó szerint „max” érték alatt) |
| **Képernyő széle** | a tartalom és a kijelző széle | **30 px ideális**, 20 px még elfogadható |

Lényeg: **ami összetartozik, közelebb van; minden szinttel nő a távolság** – így a képernyő „átfutható” (a videó
szava: *scannable*). Ugyanazon a szinten mindig ugyanaz a térköz.

## Alfrédban
- Ez adja meg, **melyik** térköz-tokent hova kell tenni (M-8PT, 012): elemen belül 4–8, csoporton belül 12,
  szakaszok között 24, képernyőszél telefonon 16–24 (Alfréd 390 px széles nézetében a 30 px sok lehet – mérni).
- A 012-ben talált 6, 10, 14 px-es értékek egy részét ez a sorrend magyarázza: valószínűleg elem-/csoportszintű
  térközök – átálláskor **szintenként** kell kicserélni, nem értékenként.
- Gyors ellenőrzés: képernyőképen a szakaszok szemmel elválnak-e úgy, hogy a címkéket nem olvassuk el.

- **M-TERKOZLEPCSO** – elem < csoport < szakasz < képernyőszél; szintenként egy rögzített térköz.
