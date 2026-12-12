# UI-80 F9 – ellenőrzés és átadás

Ág: `ui-80-f8` (F7 + F8 + F9). Képek: 10 téma × 2 méret (1280×800, 390×844), két nézet:
`hud80-<téma>-<szélesség>.jpg` (Kijelző mód, A3 = HUD) és `home-<téma>-<szélesség>.jpg` (Csempék / Bento).
Témák: mica, grafitmenta, turkizfokusz, okosotthon, arany, naplo, nagykontraszt, puhakerek, neonlabor, orchideauveg.

Az adatok a bemutató szerver tesztadatai (helyi, nem valós személyes adat).

## Mérés (Playwright, Chromium, Linux)

| Ellenőrzés | Eredmény |
|---|---|
| Külső hálózati kérés (offline) | 0 host – minden betű, ikon, kép helyi |
| Oldalhiba (JS) | 0, mind a 20 futásban |
| Főoldali csempék forrással (`.d80-src`) | 9/9, minden témában |
| Betöltött betűk | témánként a saját betűi (pl. Naplo: Inter, Outfit, Newsreader, JetBrains Mono) |
| Tab-bejárás | 40 megálló; a fókusz mindenhol látszik |
| Fókusz a beviteli mezőkön | `#cmd-in` és `#d80-in` saját keret nélkül, a tárolón `:focus-within` 2 px-es akcentkeret (F9-ben pótolva a felső parancssoron) |

## 7. fejezet – állapot
- Teljes tesztcsomag zöld (kimenet a #95 megjegyzésében).
- Képernyőképek: ez a mappa (40 kép).
- `web-design-guidelines` skill ebben a környezetben nem érhető el; helyette saját átnézés az F7-ben (`docs/kepek/80-f7/README.md`), a talált hibák javítva vagy indokolva.
- Mozgás: hover- és mozgás-őr a kész CSS-en (≤ 250 ms, nincs `transition: all`, reduced-motion) – tesztelve (`test_ui80_a11y`).
- Billentyűzet: Tab-bejárás rendben. Kontroller: nem próbálva (lásd lent).
- Hamis adat nincs; minden csempén forrás és frissítési idő.
- `HARMADIK-FELEK.txt`: a 11 vendorolt betűcsalád és az OFL-licencek szerepelnek; ikonok saját kód.

## Nem próbált (Windows / eszköz)
- Valódi Legion Go: érintés, kontroller (D-pad / A-B), képernyőméret és DPI.
- Windows WebView2 / Edge megjelenítés (csak Linux Chromium futott).
- Képernyőolvasó (Narrátor / NVDA) – csak az `aria-*` attribútumok vannak ellenőrizve.
