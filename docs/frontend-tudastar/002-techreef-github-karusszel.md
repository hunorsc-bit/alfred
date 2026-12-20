# 002 – „7 GitHub repos” karusszel (TikTok @tech.reef)

- **Forrás:** TikTok képes karusszel, @tech.reef, 8 kép (1080×1350, álló). Feltöltve: 2026-12-20.
- **Tartalom:** borító + 7 lap, mindegyiken egy AI-ügynököknek szóló GitHub-projekt (OpenViking, Awesome Harness
  Engineering, Cybersecurity Skills, Browser Use, Scientific Agent Skills, Diagram Design, agentmemory).
- **Állapot:** ötlet

## Vizuális rendszer

Mind a 8 kép ugyanarra a sablonra épül, ezért ez inkább **egy kész mini-designrendszer**, mint egyedi képek.

| Elem | Leírás |
|---|---|
| Háttér | mély éjkék, majdnem fekete: `#0b0d1a` |
| Pixelrács | az alsó felén lekerekített négyzetek rácsa, lila árnyalatokban, véletlenszerű fényerővel – mint egy hangszínszabályzó. Felfelé elhalványul. Árnyalatok: `#1d193d` (sötét) → `#3b2e7e` → `#6e52e4` → `#7659f2` (legfényesebb) |
| Kiemelőszín | lila `#6a50ed`; szöveg mögötti „szövegkiemelő” sávként is (borító: „months of building AI agents.”) |
| Ikoncsempe | lekerekített négyzet (kb. 110 px, ~24 px sugár), vékony világos keret, benne az app ikonja |
| Jelvény | pirula alakú címke az ikon mellett: ikon + csillag + „43.2k stars · AGPL-3.0”; sötét kitöltés, halvány keret |
| Címsor | nagyon vastag, szorosan futó (negatív betűköz) sans-serif, fehér, középre zárva |
| Ablakkeret | macOS-ablak (piros-sárga-zöld pontok) a tartalommal; alul **átfedi egy felirat-kártya**, ami kilóg az ablak alá |
| Felirat-kártya | széles, nagy sugarú kártya, sötét kitöltés, 1–2 soros összefoglaló középre zárva |
| Lapozó | „Swipe →” lent középen; borítón keretes „Save this for later” gomb |
| Borító | ikonsor (7 csempe egy vonalban), fölöttük egy nagy, 3D-s, megdöntött GitHub-csempe narancs keretfénnyel |

## Mit érdemes átvenni

### M-PIXEL – pixelrács mint élő háttér (legerősebb)
A négyzetrács nemcsak dísz lehet: **Alfréd aktivitás-térképe**. Minden négyzet egy időszelet (pl. 10 perc) vagy egy
ügynök; a fényerő a terhelés. A HUD alján halványan „lélegzik”, munka közben felvillannak a friss négyzetek.
- Jól összeér a 001/A csempéivel (M-CSEMPE): ugyanaz a nyelv, kicsiben és nagyban.
- Hálózat: négyzet ~36 px, rés ~18 px, sugár ~6 px; csak CSS-rács + `opacity`, nem drága.
- Csökkentett mozgásnál állókép.

### M-JELVENY – pirula alakú állapotjelvény
Ikon + rövid adat egy sorban („Pepper · 3 feladat · fut”). Az ügynöklista és a HUD orbjai (`.m80-orb`) helyére vagy
mellé.

### M-ATFED – felirat-kártya, ami átfedi a keret alját
Egy panel alján kilógó összefoglaló kártya. Alfrédban: a napi összefoglaló vagy egy ügynök panelje alján
„Alfréd mondja: …” egy mondattal (a márkakönyv „először a válasz” szabálya szerint).

### M-KIEMEL – lila szövegkiemelő
Egyetlen kulcskifejezés mögé tett kitöltött sáv. Alfrédban a köszöntőben vagy a „Rád vár” szövegben, takarékosan.

### M-IKONSOR – ikoncsempék sora, egy kiemelt
Kiemelt elem nagyobb, kicsit megdöntve, fénylő kerettel. Alfrédban: gyorsgombok / ügynöksor, az éppen aktív kiemelve.

## Illesztés Alfrédhoz
- A HUD most türkiz-szerű `--hud-c` tokennel dolgozik; ez a lap egy **lila HUD-változatot** ad: `--hud-bg0/1/2`
  ≈ `#14122b / #0e0f20 / #0b0d1a`, `--hud-c` ≈ `#6e52e4`.
- A logó (medve) a márkakönyv szerint nem lesz lila – csak fekete/fehér korong marad.
- Kontraszt: a `#6e52e4` fehér szöveggel 5,3:1, ez rendben; a `#0b0d1a` háttéren a lila szöveg csak 3,7:1, ezért csak nagy méretben vagy díszítésként.

## Nem frontend
A bemutatott projektek funkcióként a [backend-tudástárban](../backend-tudastar/README.md) vannak (B04–B10).
