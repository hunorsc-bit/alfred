# Eszköztár

Minden, ami eddig elkészült vagy átnéztük, és később beépíthető. A felhasználó döntése (2026-12-24): a régi eszközök maradjanak elérhetők.

| Hol | Mi van benne |
|---|---|
| [regi-eszkozok.csv](regi-eszkozok.csv) | a régi Alfréd 359 eszköze: mit csinál, melyik modulba és szakaszba illik, mekkora a kockázata, melyik régi fájlban van |
| [kulso-forrasok.md](kulso-forrasok.md) | átnézett külső projektek: mire jók, milyen licenccel, mit döntöttünk |
| [kepek/](kepek/) | a fémmag, a sisak és a többi 3D-kép forrása; `kepek/epit.sh` újraszámolja őket |
| [bejaras/](bejaras/) | a felület végigkattintása böngészőben, képernyőképekkel, írásban és hangban |
| [../tudastar/](../tudastar/README.md) | felületi minták, működési ötletek, munkamódszerek |

## Állapotok a CSV-ben

- **Kész:** az új Alfréd már tudja; az `uj_neve` oszlop mondja meg, hol.
- **Beépíthető:** a `szakasz` oszlop szerinti szakaszban sorra kerül.
- **Tartalék:** alapból nem épül be (zene, hírek, szokások, játékos részek), de ha a felhasználó kéri, innen elővehető.

## Egy régi eszköz beépítése

1. Keresd ki a CSV-ből, és olvasd el a régi fájlt (`archive/regi-alfred/` + `regi_fajl`) meg a hozzá tartozó tesztet (`archive/regi-alfred/app/tests/`).
2. Írd meg az új mag szerint: `@eszkoz(név, Kockazat…)`, törlés és külső művelet a kapun át, hangból törlés nincs, IR műveletnél visszavonás. A bevált részletet (szabály, képlet, mintasor) át lehet venni, a régi fájlt egészben nem.
3. Írj hozzá új tesztet, és tedd a megfelelő modul almenüjébe.
4. A CSV-ben írd át az `allapot` oszlopot Kész-re, és töltsd ki az `uj_neve` oszlopot.
