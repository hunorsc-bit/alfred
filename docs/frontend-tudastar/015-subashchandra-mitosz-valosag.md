# 015 – „Mítosz vs. valóság” UX-karusszel (Subash Chandra, Seative Digital; TikTok @ux_snacks)

- **Forrás:** TikTok képes karusszel, 6 lap (2/8–7/8), mindegyiken „MYTH” bal, „REALITY” jobb, megjelölt felületpéldával. Feltöltve: 2026-12-20.
- **Állapot:** vizsgálandó – **ez a legközvetlenebbül Alfrédról szóló lap eddig** (AI-ügynök felülete).

## A hat pár és Alfréd

| Mítosz → Valóság | A „jó” felület elemei | Alfrédban |
|---|---|---|
| Minimál UI → **Célszerű UI** | egyértelmű állapot („Ma érkezik, 14–16”), látható haladás (lépéssáv), kulcsinfó elöl, egyértelmű következő lépés (fő + másodlagos gomb) | A HUD ne csak szép legyen: minden csempén állapot + következő lépés |
| Több funkció → **A jó probléma megoldása** | köszöntés + „3 feladat vár ma”, **egy** kulcsmutató, top 3 prioritás, egy fő gomb | A Kezdőlap ma sok csempét mutat – a „Rád vár” és **egy** fő művelet kerüljön előre |
| Chatbot → **AI-ügynök** | Cél („Péntek átütemezése és értesítés”), **terv lépésekkel** (2/4 kész, eszközcímkével: Naptár, Gmail), összesített haladás, **tevékenységnapló időbélyeggel**, Szünet / Változások átnézése gomb | **Pontosan Alfréd modellje.** Az ügynökök futó feladatához ez a kártya kell: cél → terv → haladás → napló → szünet/jóváhagyás. Rokon: M-FOLYAM (005), M-ESZKOZKARTYA (003) |
| Kevesebb kattintás → **Kevesebb erőfeszítés** | lépésjelző (Címzett ✓ – Összeg ✓ – Átnézés), teljes összesítő díjjal, „30 percig visszavonható”, Vissza + Megerősítés | A márkakönyv „kockázat előtt kérdez” szabálya felületen: átnéző lépés küldés/fizetés előtt, visszavonási idő kiírva |
| Személyre szabás → **Helyzetfüggő UX** | helyzetcímke („Repülőtéren · Utazási nap”), a most fontos dolog nagyban, időszerű műveletek, élő adatok, „indulásra kész” pipák | A „Ma” nézet a nap helyzetéhez igazodjon (reggel: összefoglaló; megbeszélés előtt: a megbeszélés kártyája) – a `brief.py`, `focus.py` erre épülhet |
| Díszítés → **Termékstratégia** | felhasználói igény → probléma → munkafolyamat → felület → teszt → döntés | Folyamat: a Steve-feladatok ezt kövessék (igény → probléma → felület), ne „legyen szebb” kérésből induljanak |

## Mintakódok
- **M-UGYNOKKARTYA** – futó ügynökfeladat: cél · lépések (kész/folyamatban/vár, eszközcímkével) · haladássáv · időbélyeges napló · Szünet + Átnézés gomb.
- **M-ATNEZOLEPES** – kockázatos művelet előtt összesítő + visszavonási idő + Vissza/Megerősítés.
- **M-HELYZETCIMKE** – kis címke a lap tetején: hol/mikor vagyunk („Munkanap · 9:40, 20 perc múlva megbeszélés”), alatta a most fontos dolog.

## Forma
Halvány zöldeskék háttér, bal „MYTH” piros, jobb „REALITY” zöld pirulával, a képernyőkép mellett **pirulás megjegyzések** (pipa/x). Alfréd saját terveiben és PR-jaiban jó forma az előtte/utána összevetéshez.
