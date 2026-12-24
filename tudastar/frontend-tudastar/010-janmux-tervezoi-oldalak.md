# 010 – „Amazing sites for UX/UI designers, part 22” (TikTok @janm_ux)

- **Forrás:** TikTok-videó, @janm_ux, 27 mp, álló. Feltöltve: 2026-12-20.
- **Állapot:** ötlet
- A videó három tervezői oldalt mutat; ezek mint források az [egyéb tudástárba](../egyeb-tudastar/README.md) kerültek (E06).
  Itt csak a belőlük adódó felületi ötletek vannak.

## A három oldal, amit mutat
1. **Motionsites AI** – interaktív, mozgó weboldal-sablonok gyűjteménye, mindegyikhez „Copy Prompt” gomb (a hozzá
   tartozó AI-prompt másolható), MCP-kapcsolat; kategóriák: Featured / Popular / Recent.
2. **Liquidglassdesign** – csak „Liquid Glass” (üveghatású, áttetsző, fénytörő) felületek gyűjteménye: alkalmazásikonok,
   kártyák, telefonos képernyők.
3. **Gridfonts Studio** – rácsra épülő (pixel-/mátrix-) betűtípus tervező: négyzetrácson rajzolt betűk, előnézet
   mintaszöveggel („SPHINX OF BLACK QUARTZ …”), letöltés.

## Felületi ötletek Alfrédnak

### M-UVEG – üveghatású panelek
Áttetsző, elmosott hátterű, fényes peremű kártyák. A HUD paneljeihez (`.m80-pn`) illik, ha a háttér mozgó
(M-PIXEL, M-DROT). **Óvatosan:** üvegen a szöveg kontrasztja ingadozik – csak díszítő rétegnek, a szöveg alá
mindig legyen elég sötét/világos alap (M-KEPATMENET, 007). A Legion Go integrált GPU-ján a `backdrop-filter`
drága lehet – mérni kell.

### M-RACSBETU – rácsbetű a HUD számaihoz
Egy négyzetrácsra épülő kijelzőbetű a nagy számokhoz („Rád vár: 3”, óra) – a pixelrács (M-PIXEL, 002) nyelvét
viszi tovább. Csak számokhoz és rövid címkékhez, folyó szöveghez soha; a magyar ékezeteket (ő, ű) ellenőrizni kell.
