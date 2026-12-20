# Egyéb tudástár

Ami se nem felület ([frontend](../frontend-tudastar/README.md)), se nem Alfréd működése ([backend](../backend-tudastar/README.md)),
de érdemes megtartani: munkamódszer, fejlesztési folyamat, hardver, üzemeltetés, céges felhasználás, tartalom- és
bemutató-ötletek, olvasnivaló.

A csillagszámok és licencek a beküldött képekről valók, nincsenek ellenőrizve.

## Állapotok

`ötlet` → `vizsgálandó` → `kipróbálva` → `beépítve` / `elvetve`

## Tételek

| # | Téma | Mi ez | Mire jó nekünk | Állapot | Forrás |
|---|---|---|---|---|---|
| E01 | microsoft/FreeHand – fejlesztési folyamat | Nyílt forrású kódoló ügynök, egyetlen eszköze a parancssor, kb. 200 szavas utasítással; a Microsoft cikke szerint erős modellekkel jobb és olcsóbb, mint a Codex, a Claude Code és a Gemini CLI | (1) Alternatíva / összevetés a Claude Code-os fejlesztéshez. (2) **Tanulság Alfrédnak:** az előre megírt munkafolyamatok a gyengébb modelleket segítik, az erőseket visszafogják – Alfréd helyi, kis modellje mellett tehát a kötött folyamatok (`flows.py`, `planner.py`) maradjanak; ha külső erős modell dolgozik, kaphat szabadabb kezet | ötlet | [F004](../frontend-tudastar/004-youraimentor-krem-karusszel.md) |
| E02 | wrong-nebula/sculta – 3D-modellezés ügynököknek | Rust-alapú 3D-modellező motor: az ügynök pár sor szkriptet ír, és zárt („vízhatlan”) 3D-modellt kap előnézettel; GLB, STL, STEP kimenet; parancssor vagy MCP-szerver | Céges ötlet (könnyűszerkezetes házak): egyszerű alkatrészek, csomópontok, nyílászáró-profilok gyors 3D-modellje szövegből; STEP-et a tervezőprogramok is olvassák. Később Alfréd-eszköz is lehet | ötlet | F004 |
| E03 | ethanplusai/sellbird – megkeresés | Nyílt forrású „outreach” platform: helyi cégeket keres, megtalálja a tulajdonost a weboldalukon, ellenőrzi a címet, és személyes első e-mailt fogalmaz; a README szerint Claude- vagy ChatGPT-előfizetéssel fut | Céges partner- és beszállítókeresés első levelének előkészítése. **Figyelem:** EU-ban a kéretlen üzleti e-mail és a személyes adatok gyűjtése GDPR-kérdés – csak vázlatot írjon, küldés kézzel | ötlet | F004 |
| E04 | AI-tanulási útterv 2026 (12 készség, Kudosy) | Magyar nyelvű áttekintés: promptírás, munkafolyamatok, ügynökök, RAG, naprakészség, multimodális AI, saját asszisztensek, hang és avatár, eszközök összefűzése, videókészítés, SaaS-építés, LLM-üzemeltetés – mindegyikhez eszközlista | Tanulási térkép. Alfréd már lefedi: ügynökök, RAG (tudástár), saját asszisztens, hang, munkafolyamatok. Hiányzik vagy gyenge: LLM-mérés összesítve (B16), heti összefoglaló (B17) | ötlet | F005 |
| E05 | Claude-kiegészítők (skillek) saját használatra | Humanizer, Caveman, Marketing Skills (kb. 50 skill: szövegírás, SEO, hirdetés, e-mail kampány), Grill Me. Feltöltés: GitHubon Code → Download ZIP → Claude: Testreszabás → Skillek → Skill feltöltése; több skillt tartalmazó tárhelynél a leírás szerint a megfelelő mappát | A saját Claude-hoz: Grill Me tervek ellenőrzésére (pl. beszerzés előtt), Marketing Skills a céges szövegekhez és a weboldalhoz. Feltöltés előtt nézd át a skill tartalmát – idegen kód/utasítás | ötlet | F006 |
| E06 | Tervezői források (videó @janm_ux) | **Motionsites AI** – mozgó weboldal-sablonok másolható AI-prompttal; **Liquidglassdesign** – üveghatású felületek gyűjteménye; **Gridfonts Studio** – rácsbetű-tervező | Alfréd felületéhez (F010: M-UVEG, M-RACSBETU), és a cég weboldalához ötletforrásként (Motionsites prompt-alapú sablonjai Claude Code-dal). Licencet / felhasználási feltételt sablon átvétele előtt nézni | ötlet | [F010](../frontend-tudastar/010-janmux-tervezoi-oldalak.md) |
| E07 | „Copy prompt” fejlesztési módszer | Az @adrien.ninet videójában látott könyvtár minden komponens mellé kész, az AI-ügynöknek beilleszthető promptot ad | A tudástár lapjaihoz (különösen a „vizsgálandó” tételekhez) érdemes kész Claude Code-promptot írni, hogy telefonról egy mondattal elindítható legyen egy Steve-feladat | ötlet | [F017](../frontend-tudastar/017-videok-stilus-es-mikrointerakciok.md) |
