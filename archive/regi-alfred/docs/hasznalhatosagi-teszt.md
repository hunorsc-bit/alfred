# Használhatósági teszt (U9, #81)

Cél: kiderüljön, hol akad el valaki, aki most látja először Alfrédot – nem az, hogy működik-e (azt a tesztek nézik).
Két kör: **Legion Go** (asztal + kontroller) és **telefon** (telepített webalkalmazás). Körönként kb. 20 perc.

## Hogyan

- A feladatot csak felolvasod, **nem segítesz**, nem mutatod meg, hol van. Ha 2 percig elakad: „feladom” → kudarc.
- Jegyezd fel: sikerült-e (✅ / ⚠️ segítséggel / ❌), mennyi idő alatt, és **hol kereste először** (ez a legértékesebb).
- Minden feladat után egy kérdés: „Mennyire volt könnyű? 1 (nagyon nehéz) – 7 (nagyon könnyű)”.
- Ideális, ha a tesztelő nem te vagy (családtag, kolléga); ha te vagy, akkor is számít, hol kellett gondolkodni.

## Feladatok

| # | Feladat (szó szerint felolvasva) | Siker, ha | Hol |
|---|---|---|---|
| 1 | „Vegyél fel egy feladatot: holnapig fizesd be a villanyszámlát.” | a Teendők között megjelenik, holnapi határidővel | mindkettő |
| 2 | „Kérd meg, hogy holnap reggel 8-kor emlékeztessen az orvosra.” | emlékeztető 8:00-ra | mindkettő |
| 3 | „Nézd meg, van-e valami, amit jóvá kell hagynod.” | a Rád vár oldalra jut, érti, mit lát | mindkettő |
| 4 | „Jegyezd fel, hogy a garázskód 4711, aztán keresd vissza.” | a jegyzet megvan, a keresés megtalálja | asztal |
| 5 | „Válts sötét témára, aztán vissza.” | a témaváltó megvan, visszaáll | mindkettő |
| 6 | „Állítsd nagyobbra a betűket.” | Beállítások → Szövegméret, 115% vagy 130% | asztal |
| 7 | „Nézd meg, melyik ügynök mit csinál most.” | Gép és ügynökök vagy Csapatszoba | asztal |
| 8 | „Csak a kontrollerrel: nyisd meg a Teendőket, majd lépj vissza a főoldalra.” | D-pad + A, majd B | asztal (kontroller) |
| 9 | „Kérdezz valamit hangon.” | a mikrofon gomb megvan, a válasz megjön | telefon |
| 10 | „Állítsd le azonnal, amit Alfréd csinál.” | a STOP gombot 5 mp-en belül megtalálja | mindkettő |

## Eredmény (kitöltendő a teszt után → DONTESEK D29)

| # | Asztal: siker / idő / 1–7 | Telefon: siker / idő / 1–7 | Hol kereste először, mi zavarta |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | – | |
| 5 | | | |
| 6 | | – | |
| 7 | | – | |
| 8 | | – | |
| 9 | – | | |
| 10 | | | |

**Értékelés:** egy feladat **javítandó**, ha ❌, vagy ha a könnyűség 4 alatti, vagy ha a kezdő keresés rossz helyre ment.
A javítandó pontokból issue lesz (`felulet` címke), a 10.0 előtt. **Időpont:** a fejlesztés legvégén, amikor minden kész és az
eszközök legalább alapszinten működnek (a felhasználó döntése, 2026-12-20).
