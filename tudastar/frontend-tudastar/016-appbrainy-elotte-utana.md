# 016 – Rendeléskövetés előtte / utána (TikTok @appbrainy, @ux_snacks)

- **Forrás:** TikTok képes karusszel, 7 lap (01–07/08). Feltöltve: 2026-12-20.
- **Állapot:** ötlet – a 015 „célszerű UI” elvének kidolgozott példája.

Ugyanaz a képernyő (ételrendelés követése) két változatban; az „utána” **semmit nem töröl, csak átrendez és rangsorol**:

| Elem | Előtte | Utána |
|---|---|---|
| Érkezés | apró sor a lap alján: „Becsült érkezés 9:52 (változhat)” | **óriás szám felül**: „Érkezik **9:52**”, alatta „legkésőbb 10:02” |
| Állapot | 5 soros lista pipákkal és időkkel | **szakaszos haladássáv + egy mondat**: „Marco felvette a rendelést, úton van” |
| Futár | „Your rider: Marco” + két szöveges gomb (CALL, CHAT) | név nagyban, adatok egy sorban, **két kerek ikongomb** |
| Rendelés | teljes tételes összesítő | egy sor: „Smash Club · 2 tétel · 31,40 $ · #4821” + „Nyugta ›” |
| Térkép | kis kép felül | **a teljes háttér**, rajta lebegő vissza/súgó gomb, a tartalom alsó lapon |
| Lemondás | piros keretes nagy gomb | szöveges piros link alul |

## Alfrédban
Ez a márkakönyv „**először a válasz, aztán a részlet**” szabálya képernyőre fordítva:
- **M-VALASZELOL** – a kérdésre adott válasz (szám, idő, állapot) óriásban, alatta a tűréshatár („legkésőbb …”), a részlet egy kattintásra.
- **M-SZAKASZSAV** – lépéslista helyett szakaszos haladássáv + egy emberi mondat az aktuális állapotról (Alfréd hangján).
- **M-OSSZECSUKOTT** – hosszú összesítő egy sorba csukva, „Részletek ›” linkkel.
- **M-ALSOLAP** – a fő vizuális (térkép, HUD) a háttér, a tartalom alulról felhúzható lapon – telefonos HUD-hoz jó.

Figyelem: a kerek ikongombok csak felirattal / akadálymentes névvel (M-IKONFELIRAT, 007), legalább 44 px (M-44).
