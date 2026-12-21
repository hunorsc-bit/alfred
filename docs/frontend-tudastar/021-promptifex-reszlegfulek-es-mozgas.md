# 021 – Részlegfülek, használat-jelvény, számláló animáció

Források: @promptifex képsorozat („42 add-on, 5 részleg”, 5 kép, kétszer küldve), „Master of Claude for Logistics” kép,
@motionlovee videó (18 mp, „5.5 is ridiculous at motion”). Funkcionális rész: [egyéb E15](../egyeb-tudastar/README.md).

- **Állapot:** ötlet.

## A) Részlegfülek + sorszámozott lista használat-jelvénnyel (@promptifex)
Világos, papírszerű háttér finom rácsvonalakkal; egy színes kiemelő (rozsdabarna) és sötét szöveg.
- **Fülsor:** 5 lekerekített fül (BUILD · DESIGN · GROW · MAKE · RUN), a kiválasztott kitöltött pirulával.
- **Sorok:** ikon dobozban · **név (vastag, monospace)** + szerep (kiemelő színben) · egysoros leírás · jobbra **nagy, halvány sorszám**.
- **„CALLS” jelvény:** ahol az eszközt használták, kis jelvény mutatja, hányszor (pl. 504 CALLS). Ahol nincs jelvény, ott nem volt használat.
- Lapozópöttyök alul (karusszel).

Alfrédban: az **Ügynökök / eszközök** nézet ügynökönként (max. 15 eszköz) pont így olvasható. A jelvény **valós** hívásszámot mutat
(nem kitalált adatot, CLAUDE.md), és ami 0, annál nincs jelvény → azonnal látszik, melyik eszköz felesleges.
- **M-RESZLEGFUL** – ügynökönkénti fülsor (pirula), alatta a fül eszközei.
- **M-HIVASJELVENY** – eszközsor jobb szélén a valós hívásszám jelvényben; 0-nál nincs jelvény.

## B) Számozott, színkódolt modulkártyák (Logistics kép)
Sötét háttér, minden sor más neon színű: nagy sorszám (01–05) színes blokkban · cím + 2 soros leírás · jobbra ikon + „8 LESSONS”.
Alfrédban legfeljebb a **bevezető / tanulási lépések** (TESZTKARTYA) nézetben; a HUD-ba túl harsány.
- **M-SZAMKARTYA** – nagy sorszám + cím + leírás + jobb oldali mennyiség; kategóriánként egy szín.

## C) Mozgás HTML-ből (@motionlovee)
Egy modell egyetlen HTML-oldalból mozgó anyagot csinál: kinetikus felirat („MAKE”, „MOVE”), geometrikus mintázat, részecske-galaxis,
**irányítópult, ahol a szám felpörög (788 → 929), az oszlopok kinőnek, a gyűrű betöltődik**.
- **M-SZAMLALO** – új adat érkezésekor a szám rövid (≈400 ms) felpörgése és az oszlopok kinövése; csökkentett mozgásnál azonnal a végérték.
  Csak valós adatnál, betöltéskor egyszer – nem ismétlődő dísz.
