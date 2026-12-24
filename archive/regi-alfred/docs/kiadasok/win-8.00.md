## Alfréd 8.0 – új felület (UI-80)

A 8.0 a teljes felületet újraépíti a [UI/UX-terv](https://github.com/hunorsc-bit/alfred/blob/main/docs/terv/8.0-ui-ux-terv.md) F0–F9 fázisai szerint. Az adatbázis, a parancsok és az ügynökök működése nem változik.

- **10 téma**, alapból rendszer szerint (világosban Mica, sötétben Grafit menta); váltás: Beállítások → Téma. Minden betű és ikon helyben van, hálózat nélkül is betölt.
- **Navigáció:** 8 főpont (Ma, Rád vár, Beszélgetés, Munka, Tudás, Életem, Figyelők, Gép és ügynökök), 71 menüpont; a még nem kész oldal „Hamarosan” jelet kap, kitalált tartalom nélkül. Ctrl K elírástűrő menükereső, legfeljebb 6 kedvenc.
- **Főoldal:** alapból Jarvis HUD; választható Csempék, Napilap, Beszélgetés-első, Csapatszoba. Minden csempén forrás és frissítési idő.
- **Ügynökök:** 37 a felületen (33 + Quicksilver, Falcon, Wong, Ant-Man „hamarosan”), valós állapottal (KÉSZ / KORLÁTOZVA / ALSZIK).
- **Kezelés:** látható fókuszkeret, 44 px-es érintési célok, rövid animációk (a rendszer „kevesebb mozgás” beállítását követi), aria-címkék.

**Tesztek:** 1419 zöld (Linux). Képek: [docs/kepek/80-f9](https://github.com/hunorsc-bit/alfred/tree/main/docs/kepek/80-f9). A Legion Gón (érintés, kontroller, WebView2) még nincs kipróbálva: TESZTKARTYA 8.0.
