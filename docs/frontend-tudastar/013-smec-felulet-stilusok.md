# 013 – Felületi stílusirányzatok (smectechnologies, TikTok @ux_snacks)

- **Forrás:** TikTok képes karusszel, 8 kép, laponként egy stílus egy-egy példával. Feltöltve: 2026-12-20.
- **Állapot:** ötlet – **stílustérkép**: melyik irány illik Alfrédhoz, melyik nem.

| Stílus | Mit mutat | Illik Alfrédhoz? |
|---|---|---|
| **Liquid Glass** | Áttetsző, fénytörő widgetek fotó háttér előtt (időjárás, óra, emlékeztetők) | **Részben.** HUD-panelekhez díszítésként (M-UVEG, 010); kontraszt és GPU-terhelés miatt óvatosan |
| **Bento Grid** | Különböző méretű, lekerekített csempék egy rácsban; mindegyikben egy dolog (szám, ikon, kép, grafikon) | **Igen – erős jelölt** a Kezdőlapra/Dashboardra: a 7.0-ás csempés Dashboard ezt a nyelvet tudja; nagy csempe a „Rád vár”, kisebbek a mutatóknak |
| **Spatial UI** | Sötét, mélységgel rétegzett panelek (okosotthon: lámpa, fogyasztás, termosztát gyűrűvel, eszközkapcsolók, szobafülek) | **Igen – a Jarvis HUD legközelebbi rokona.** Termosztát-szerű gyűrűs mérő = M-GYURU / M-GYURUMERO; a szobafülek = ügynökfülek. Az okosotthon-rész a `homeassist.py`-hoz is minta |
| **Claymorphism** | Puha, „gyurmás” 3D gombok és kártyák, élénk lila | Nem – túl játékos a titkári hangnemhez |
| **Skeuomorphism** | Valódi tárgyat utánzó, domború elemek, színátmenetes körgrafikonok | Nem a fő stílus; legfeljebb egy-egy mérőóránál |
| **Minimalism** | Sok fehér tér, nagy „01. Design.” cím, egy kiemelő pont | **Igen** – a világos téma alapja (rokona: 006, 011) |
| **Neumorphism** | Halvány, domború-homorú kártyák egyszínű háttérből | Nem – gyenge kontraszt, akadálymentességi gond |
| **Maximalism** | Neonzöld háttér, rajzos illusztrációk, sok elem | Nem |

## Következtetés
Alfréd stílusa: **Spatial / Jarvis HUD sötétben + Bento rács a csempékhez + Minimal világos téma**. A Liquid Glass
csak díszítő réteg. Clay-, neu- és maximalizmus kizárva (hangnem, kontraszt).

- **M-BENTO** – eltérő méretű csempék egy rácsban, csempénként egy információ.
- **M-SPATIAL** – rétegzett, mélységgel elválasztott sötét panelek, oldalsó ikonsávval és alsó fülsorral.
