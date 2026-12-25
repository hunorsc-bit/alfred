# Claude-kiegészítők és munkamódszerek

2026-12-21, a 24-i kiegészítéssel. A claude.ai-os azonos című lap másolata.

Claude-hoz és Claude Code-hoz tartozó skillek, pluginok és munkamódszerek, a beküldött videókból összegyűjtve. A tételek a repó egyéb- és backend-tudástárából (E…, B… kód) jönnek; a kódok ott is megtalálhatók.

**Olvasd így:** a tételek a régi Alfréd idején készültek; a `humanize.py`, `polish.py`, `planmode.py` és a `docs/` az [archívumra](../../archive/regi-alfred/) mutat. Telepíteni bármelyiket csak a felhasználó külön kérésére szabad.

## Először ezeket érdemes kipróbálni

1. **Ellenőrző hurok a Steve-feladatokban** (E12): teszt → hiba → újrafuttatás, amíg zöld. Alfréd CLAUDE.md-je már előírja a tesztfuttatást; ez automatizálná.
2. **Négylépéses munkafolyamat** (B33): kérdez → specifikál → épít → átnéz, kötelező lépésként a feladatkártyán.
3. **Hivatalos „Claude Code Setup” plugin** (E17): egyszer lefuttatva a repón javaslatot ad hookokra, skillekre, al-ügynökökre.
4. **Context7** (E20, E21): naprakész könyvtár-dokumentáció a kódoló AI-nak.
5. **Web Design Guidelines** (E09): szabályellenőrző, ami Alfréd akadálymentességi mérését egészítheti ki.

Bármely skill telepítése előtt nézd át a tartalmát: idegen kód és utasítás. A videókban szereplő csillagszámokat és árakat nem ellenőriztem.

## Munkafolyamat és ügynök-felállás Claude Code-dal

Ezek a Steve-feladatok (telefonról, hangból adott fejlesztés) menetét javíthatják.

| # | Módszer | Mit csinál | Mire jó nálunk |
| --- | --- | --- | --- |
| B33 | Matt Pocock munkafolyamat | `/grill-with-docs` → `/to-spec` → `/implement` (TDD) → `/code-review`; mellette `/diagnosing-bugs`, `/prototype` | A Steve-folyamat ma lazán ezt követi; a négy fázis kötelező lépés lehetne |
| E12 | „Omega” és „Jarvis” felállás | Erős modell tervez és ellenőriz, kisebb al-ügynökök dolgoznak; ellenőrző hurok; automatikus tömörítés 40 % kontextusnál; `docs/` haladás- és döntésfájlok; önfejlesztő skillek | A `docs/FOLYTATAS.md` már a haladásfájl; az ellenőrző hurok és a tömörítés átvehető |
| E16 | tdd + diagnosing-bugs skill | Tesztet ír előbb, hibát lépésenként szűkít | Az ellenőrző hurokhoz illik |
| E07 | „Copy prompt” módszer | Minden komponens mellé kész, beilleszthető AI-prompt | A tudástár vizsgálandó tételeihez kész Claude Code-prompt, egy mondattal indítható Steve-feladat |
| E17 | Claude Code Setup plugin | Átnézi a kódot, javasol MCP-t, skillt, hookot, al-ügynököt | Egyszeri futtatás a repón |
| E15 | Claude HUD | Élő állapotsor a Claude Code munkamenetekhez | Látszik, min dolgozik épp a munkamenet |
| E15 | graphify | A kódból tudásgráf | Alfréd nagy kódbázisának áttekintéséhez |
| E17 | Nyomtatható Claude Code puska | Billentyűk, perjeles parancsok, munkafolyamat-tippek | Telefonos munkához kéznél |
| E22 | Anthropic ügynöképítő útmutató (37 perc, ingyenes) | Feladatbontás, eszközhasználat, bemutató ügynökkel | Alfréd ügynökeihez a leginkább tanulságos forrás |

## Skillek és pluginok gyűjteményei

A listák nagyrészt átfednek; a „Mi új benne” oszlop mutatja, miért maradt bent az adott gyűjtemény.

| # | Gyűjtemény | Mi új benne | Kinek hasznos |
| --- | --- | --- | --- |
| E05 | Humanizer, Caveman, Marketing Skills (~50 skill), Grill Me | Feltöltés: GitHub → Download ZIP → Claude: Testreszabás → Skillek → Skill feltöltése | Grill Me tervek ellenőrzésére; Marketing Skills a céges szövegekhez |
| E09 | 5 design-skill | Extract Design System, UI UX Pro Max (80 stílus, 194 paletta), Web Design Guidelines, Emil Kowalski (mozgás), Image to UI | Alfréd felülete és a céges weboldal |
| E14 | „35 Claude-kiegészítő” (magyar videó) | docling és markitdown (PDF, Office → szöveg), playwright-mcp | docling/markitdown Alfréd tudástárának betöltéséhez |
| E15 | „42 add-on, 5 részleg” | graphify, Claude HUD | Alfréd fejlesztése |
| E21 | „50 dolog, amit Claude-hoz adhatsz” | Context7, Sentry, axe-core, Gamma, Canva, n8n | axe-core és Playwright Alfréd CI-jében már fut |
| E16 | „5 skill, amire tényleg szükséged van” | apple-design (válasz, rugók, lendület, mélység, tipográfia), Corey Haines marketing | apple-design mérce Alfréd mozgásaihoz (frontend: M-RUGO) |
| E17 | Skill-keresők | Egy skill, ami kikeresi a feladathoz illőt; nyílt skill-ranglista | Ha valamire skillt keresel |
| E18 | További csomagok | LinkedIn-csomag (11 skill), tokentömörítés, agent-skills (24 skill) | A cég marketingjéhez |
| E22 | ECC (everything-claude-code) | 261 skill, 64 ügynök, 71 parancs, több kliensen | Egészben nem; legfeljebb egy-egy skill |
| E23 | „10 GitHub-repó, ami túl jó ahhoz, hogy ingyenes legyen” | Claude Ads (Claude Code-skill: 190–250 ellenőrzés Google, Meta, YouTube, LinkedIn, TikTok hirdetéseken, egy pontszám); HyperFrames (HTML-ből MP4-videó, ügynököknek) | A cégnek: Claude Ads, ha lesz fizetett hirdetés; HyperFrames bemutatóvideókhoz |
| E24 | [Design DNA](https://github.com/zanwei/design-dna) (MIT) | Képernyőképből pontos színek (nem szemre, hanem méréssel), stílusleírás, majd ebből új oldal; a kész képet vissza is méri. A mérés a gépen fut, API-kulcs nélkül | Weboldalak tervezéséhez. Átnézve 2026. 12. 24-én: a skill az eredeti oldal képeit is letöltené, ezt idegen oldalnál ne engedd |

## Claude-skillek és Alfréd

Három népszerű skillnek Alfrédban már van magyar megfelelője vagy közeli rokona.

| # | Skill | Alfrédban most | Javaslat |
| --- | --- | --- | --- |
| B18 | Humanizer – kiszedi a szövegből az „AI-ízt” (angol minták) | `humanize.py`, `polish.py` (magyar töltelék, anglicizmus, tipográfia) | A mintalistát átnézni: ami magyarul is előfordul és hiányzik, kerüljön a `polish.rules`-ba |
| B19 | Caveman – rövidebb válaszok | `SHORT_RULE` (hang, Telegram, akku), márkakönyv: „egy mondat, ha egy elég” | Megvan; legfeljebb összevetni, mennyivel rövidít többet |
| B20 | Grill Me – kérdésekkel kikezdi a tervet | `planmode.py` (tervező mód) | „Ördögügyvéd” lépés: 3–5 kérdés a terv gyenge pontjaira, mielőtt Alfréd végrehajt vagy pénzügyi lépést javasol |

## Elvetve és óvatosan

| # | Tétel | Miért |
| --- | --- | --- |
| E19 | „10 egyre illegálisabb skill” (vízjel-eltávolító, app-másoló, fotóhely-meghatározó …) | Elvetve: szerzői jogot sérthet, illetve mások nyomon követésére is jó |
| B25 | claude-flow / Ruflo (60+ ügynökös „raj”) | Elvetve eszközként: bonyolult, a token-megtakarítási állítások nem ellenőrzöttek; Alfrédnál a helyi modell eleve az alap |
| E17, E18 | Ingyenes token-átjárók (290–353 szolgáltató) | Ismeretlen harmadik fél: személyes és pénzügyi adat nem mehet rajta át |
| E18 | „Titkos” csevegés-parancsok (/ghost, /godmode …) | Nem hivatalos parancsok, csak promptminták |
| E22 | ECC egészben | Túl nagy csomag; csak átnézett, egyes skillek jöhetnek szóba |
