# 018 – „Build Your JARVIS OS – the 4-step build” (TikTok @chase_ai_)

- **Forrás:** TikTok képes karusszel, 10 lap. Feltöltve: 2026-12-20.
- **Állapot:** vizsgálandó – **közvetlen rokona Alfrédnak** (hang → útválasztás → végrehajtás → emlékezés).
- Funkcionális tanulságok: [backend B21–B23](../backend-tudastar/README.md).

## A rendszer egy mondatban
„Beszélsz. JARVIS elirányítja a munkát. Elvégzi. A jegyzeteid megjegyzik.” Négy rész: **agy** (Claude Code / Codex +
skillek), **memória** (Obsidian-mappa, minden markdown), **hang** (helyi + élő hívás), **arc** (két képernyő: böngészős
irányítópult és Obsidian, ugyanabból a memóriából).

## Az irányítópult (a „Face”) felépítése
Sötét, három oszlop, középen **részecske-/hálózatgömb** (a memória gráfja) – ez maga a Jarvis HUD-hangulat.
- **Bal oszlop – „System vitals”:** néhány élő szám vékony vonaldiagrammal (pl. követők), egy **használati mérő**
  („Claude heti használat 18 %”, 0–100 skála), alatta „Directives – top 3” mai teendő, a kész áthúzva.
- **Közép:** gömb; fölötte fülek (Claude Code / Codex), és **futó feladatkártyák** („Morning brief – válaszolva”,
  „Inbox brief – elindítva”) kis bezáró x-szel; nagy óra jobb felül másodperccel.
- **Jobb oszlop – „Skills”:** skillek **gombként** (Plan Today →, Inbox Brief →, Deep Research →, Content Cascade →),
  „Összes skill (21)”, „Irányítópult testreszabása”; alatta **hang**: hullámforma, „Élő hívás indítása”, „Ask or continue…”
  mező + Küldés, „Terminálok megnyitása”.
- **Mindenhol** kis, ritkított, nagybetűs monospace szakaszcímek (SYSTEM VITALS, SKILLS, VOICE).

## Mit veszünk át Alfrédba
- **M-SKILLGOMB** – a gyakori munkafolyamatok nagy, nyilas gombként a HUD jobb oldalán (Alfrédnál: Napi összefoglaló,
  Postafiók-összefoglaló, Holnap tervezése, Kutatás) – egy koppintás = egy folyamat.
- **M-HANGPANEL** – hullámforma + „Beszélj” gomb + szövegmező ugyanabban a panelben; a hang és a gépelés egy helyen.
- **M-FUTOKARTYA** – a középső gömb fölött lebegő kis kártyák a futó/kész feladatokról (rokona: M-UGYNOKKARTYA, 015).
- **M-HASZNALATMERO** – „mennyit használtam ma/héten” mérő (helyi modell terhelése, külső AI költsége) – M-MERO3 (005).
- **M-GRAFGOMB** – a középső gömb a **tudástár/memória gráfja** (nem csak dísz); a HUD magjának (M-GYURU, 001) alternatívája.
- A **napi menet** (7:00 „mi a tervem?” → 9:00 „Postafiók-összefoglaló” → 11:00 „hogy áll?” → 17:00 „holnap tervezése”)
  jó forgatókönyv Alfréd **Ma** nézetének és a hangos kipróbálásnak (`docs/hasznalhatosagi-teszt.md`).

## Forma
Krém papír háttér, régies talpas cím kék kiemeléssel, ragasztószalagos „cetli” idézet, kézi firkák, alul
„MINDSET: SPEAK. ROUTE. REMEMBER. REPEAT.” sor. Rokona a 004 (M-PAPIR) és 006 stílusnak.
