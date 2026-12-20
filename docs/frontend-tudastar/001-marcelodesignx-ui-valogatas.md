# 001 – UI-válogatás (TikTok @marcelodesignx)

- **Forrás:** TikTok-videó, @marcelodesignx, 16 mp, álló (576×1024). Feltöltve: 2026-12-20.
- **Tartalom:** 5 mp bevezető (szöveg: „Maybe I should go all in with my UI/UX skills”), utána 7 weboldal-terv kb. 1 mp-enként,
  mindegyik böngészőkeretben, színátmenetes háttér előtt lebegve, saját mozgással.
- **Állapot:** ötlet

## A hét minta

### A) „Ultra-Quiet Operation” – turbina
Világos, levendula-fehér felület. Középen 3D-s hajtómű, alatta **fénylő lila gyűrű**, körülötte üvegszerű kék
**csempék emelkednek ki** és terülnek szét, ahogy a jelenet halad. Bal lent kicsi mérőszám: „−7 dB”.
- Átvehető: a mag + gyűrű + csempék hármas; a fő adat kicsi, de feltűnő helyen.
- Alfréd: a HUD magja (`.m80-core`) körül a szaggatott gyűrű helyett fénylő gyűrű, ami lélegzik, ha Alfréd dolgozik.
  A csempék az ügynökök: aki aktív, annak a csempéje kiemelkedik.

### B) „Paris begins before you land” – utazás
Sötét éjkék, repülőablakon át felhők. Görgetésre **belezoomol az ablakba**, az ablakkeret eltűnik, és a kép lesz az új
jelenet („Leave the itinerary behind.”). Nagy, vékony betűs, balra zárt címsor; jobb szélen apró lila folyamatjelző pont.
- Átvehető: keretbe zoomolás mint képernyőváltás; vékony óriás címsor; diszkrét görgetésjelző.
- Alfréd: HUD-ról egy ügynökre koppintva a csempe/orb felnagyul, és átmegy a részletes képernyőbe.

### C) „VIBRAM – COMFORT” – cipő
Fehér alap, **óriás, sűrített fekete betűk**, a termék rávetül a betűkre (mélységi rétegezés). Sárga kiemelő gombok,
méretválasztó kis négyzetekben.
- Átvehető: egyetlen óriás szó vagy szám mint fő elem, egy kiemelőszín.
- Alfréd: a „Rád vár” szám óriásra nő a magban, az első teendő kártyája ráúszik.

### D) „Built for the distance before it begins” – kulacs
Sötét, filmszerű kameramozgás a termék körül, vékony címsor, a szöveg áttűnéssel cserélődik („Open the route”).
- Alfréd: napi összefoglaló fejléce – lassú háttérmozgás, áttűnő egy soros címek.

### E) „erluna” – lámpa
Üres fehér képernyőn egy **kis kártya kinyílik** teljes oldallá (kártya → oldal morf). A felső menü egy
**bevágott fülben** ül a keret tetején; jobb alsó sarokban üveghatású termékkártya.
- Alfréd: csonkolt/bevágott keretű HUD-panelek; kártya-kinyílás a feladat- és levélnézetben.

### F) Vár – „Cut ashlar, a raised portcullis”
Talpas betű, boltívek közé keretezett jelenet, óriás betűk kicsúsznak, a szöveg sorról sorra jelenik meg.
- Alfréd: kevésbé illik; legfeljebb a Napilap téma (`.m80-paper`) szövegfelfedéséhez.

### G) „NEXTGENX” – AI-cég
Fekete, monokróm **drótváz fej**, futurisztikus display betű, csonkolt sarkú keret, bal oldali vékony menü,
jobb oldali ikonsáv.
- Alfréd: ez áll a legközelebb a Jarvis HUD-hoz. Drótváz-háttér a HUD-ban (halványan), oldalsó ikonsáv a gyorsgombok
  (`.m80-fk`) helyett szélesebb képernyőn.

## Közös vonások
- Egy fő elem középen, minden más kicsi és kíséri.
- Egyetlen kiemelőszín jelenetenként (lila, sárga, kék).
- A mozgás rövid (~1 mp), egy irányba halad, nem pörög.
- Sok üres tér; a szöveg kevés, de nagy.

## Javaslat kipróbálásra (HUD 2 téma)
1. **M-GYURU + M-CSEMPE** a magnál – az állapotszínek (`--hud-g/a/r`) adják a gyűrű színét.
2. **M-ZOOM** átmenet HUD → részletes képernyő.
3. **M-CSONK** panelkeretek.
4. Mozgás csak `prefers-reduced-motion: no-preference` mellett; különben áll a kép.
