# 027 – Meleg „Dashboard V15” és 10 UI-könyvtár

Források: képernyőfelvétel egy TikTok-bejegyzésről (@settigation, „Dashboard V15”, 21 mp), @artofthepossible.ai videó
(„10 UI libraries to kill AI slop”, 65 mp). Funkcionális rész: [backend B35–B36](../backend-tudastar/README.md), [egyéb E23](../egyeb-tudastar/README.md).

- **Állapot:** ötlet.

## A) Dashboard V15 – világos, meleg irányítópult
Törtfehér háttér, egyetlen **narancs kiemelőszín**. Lapok: Quotes, Projects és egy összesítő.
- A három összegkártyából **csak egy van narancsra töltve** (a legfontosabb érték), a másik kettő semleges. Ez a 60-30-10 szabály
  egy képernyőn (M-603010).
- **Félkörös mérő** mutatóval (368 tétel), mellette egy narancs csempe nagy számmal (119).
- Oszlopdiagram, ahol csak az aktuális oszlop narancs, a többi szürke.
- Egy **sötét, lebegő találkozókártya** („Upcoming meeting”) a világos lapon: az egyetlen sötét elem vonzza a szemet.
- Fent pirula-fülek (aktív fekete), jobbra keresés.

Alfrédban: a Ma nézet világos változatához (M-REGGELILAP, 020) jó színrend. A kiemelés szabálya: képernyőnként egy kitöltött kártya.
- **M-EGYKIEMELT** – egy képernyőn egyetlen kiemelőszínre töltött kártya (a legfontosabb szám), minden más semleges; diagramon csak az aktuális oszlop színes.
- **M-SOTETSZIGET** – világos lapon egy sötét kártya a legközelebbi eseménynek (következő találkozó / teendő).

## B) 10 UI-könyvtár Claude Code-hoz (@artofthepossible.ai)
affectUI (komponensek, sugaras elrendezés), HorizonX (Three.js gömbök), Libraries.dev (karakteres 3D figurák), Bencho („folyékony
fém”, képkártyák), **BoardUI (Sankey-diagram: hová ment az idő – fókusz, megbeszélés, e-mail, szünet)**, beUI (animált kártyák),
transitions.dev (másolható átmenetek), Arc UI (képkarusszel, **forgó bevételi földgömb**), **hanggal épített shadcn-komponensek**,
irányítópult-könyvtár (oszlopok, gyűrűk, Sankey). A videó szerint mind jól működik Claude Code-dal.

Alfréd felülete React és CDN nélkül, a `h()` segéddel készül, ezért ezekből **csak ötletet** veszünk át, kódot nem.
- **M-IDOFOLYAM** – Sankey-szalagok: a hét órái témánként (megbeszélés, levelezés, fókusz, szünet) a heti visszatekintésben (B26). Csak a naptárból mért adatból.
- UI-hangok: csak kikapcsolható, alapból néma (akadálymentesség, márkakönyv).
