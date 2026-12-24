# UI-80 F7 – mozgás, akadálymentesség, telefon

Képernyőképek a bemutató adatbázisból (nincs személyes adat): 390×844 (érintős, `pointer:coarse`) és 1280×800 (egér).
Témák: Mica (világos), Grafit menta (sötét). Nézetek: Kijelző mód, Főoldal, Csapatszoba, Widgetek, Gépház; `*-focus`: billentyűzetes fókuszkeret.

Mérés (21 nézet × 2 méret, saját Playwright-audit):

| | F7 előtt | F7 után |
|---|---|---|
| 44 px alatti célpont | 1 297 | 793 (ebből 570 az Eszköztár sűrű chiplistája egéren; érintőn 44 px) |
| felirat nélküli mező | 16 | 0 |
| 4,5:1 alatti szöveg | 84 | 11 (térkép-SVG címkék, a naptár 4,2–4,4-es dátumsora, egy állapotcímke) |
| vízszintes görgetés | 0 | 0 |
| `:hover` a `(hover:hover)` feltételen kívül | minden | 0 |
| 300 ms feletti átmenet | volt | 0 |
| oldalhiba | – | 0 |
