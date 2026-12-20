# Backend-tudástár

Funkció- és eszközötletek Alfréd működéséhez (nem a felülethez – az a [frontend-tudástárban](../frontend-tudastar/README.md)
van). Minden tétel: mit tud, mi van már belőle Alfrédban, és érdemes-e foglalkozni vele. A döntés a
[ROADMAP](../ROADMAP.md)-ba és a [DONTESEK](../DONTESEK.md)-be kerül, nem ide.

A csillagszámok és licencek a beküldött képekről valók, nincsenek ellenőrizve. Beépítés előtt mindig nézni kell:
licenc (AGPL!), helyben fut-e, Windows/Bazzite-támogatás, és mit kér a jogosultsági modell ([PERMISSIONS](../PERMISSIONS.md)).

## Állapotok

`ötlet` → `vizsgálandó` → `kipróbálva` → `beépítve` / `elvetve`

## Tételek

| # | Projekt | Mit tud | Ami már van Alfrédban | Javaslat | Állapot | Forrás |
|---|---|---|---|---|---|---|
| B01 | localsend | Fájlküldés eszközök között a helyi hálózaton (Windows, Mac, Linux, Android, iPhone), fiók nélkül. Apache-2.0 | Telefonos elérés Tailscale-en (`phone.py`, `phonelink.py`), de fájlátvitel telefon ↔ Legion Go nincs | Érdemes megnézni: „küldd át a telefonomra” parancs. Külön alkalmazás marad, Alfréd csak indítja / jelzi | ötlet | [F003](../frontend-tudastar/003-byshawnchee-github-trending.md) |
| B02 | scrcpy | Android-telefon tükrözése és vezérlése a gépről, app és fiók nélkül. Apache-2.0 | – | Csak Androidra jó; a fő telefon iPhone, ezért most nem prioritás | ötlet | F003 |
| B03 | ARTEX | AI-alapú behatolásteszt saját alkalmazásokra, valódi biztonsági eszközökkel, bizonyítékokkal. AGPL-3.0 | Biztonsági audit kézzel (`docs/audit-2026-12-20.md`), `secretscan.py`, `sentinel.py` | **Alfrédba nem építjük be.** Legfeljebb külön, kézzel, Alfréd saját gépén és csak saját rendszeren futtatható auditeszközként. AGPL | elvetve (beépítésre) | F003 |
| B04 | agentmemory | Tartós memória kódoló AI-ügynököknek, munkamenetek között; bármely MCP-klienssel. Apache-2.0 | Közös ügynökmemória névterekkel és jogosultsággal (`sharedmem.py`) | Ötletnek a Claude Code-os fejlesztéshez (Steve → Claude Code), nem Alfréd saját memóriájához | ötlet | [F002](../frontend-tudastar/002-techreef-github-karusszel.md) |
| B05 | OpenViking | „Kontextus-adatbázis” ügynököknek: memória, tudás, képességek egy helyen. AGPL-3.0 | `sharedmem.py`, `knowledge.py` (offline ZIM), `kbase.py` | Architektúra-ötlet; AGPL miatt kódot nem veszünk át | ötlet | F002 |
| B06 | Browser Use | Az ügynök valódi böngészőt nyit, kattint, űrlapot tölt ki. MIT | `webread.py` (csak olvas, SSRF-védelemmel), `pccontrol.py` (1. szint) | Nagy kockázat (űrlapküldés, fizetés). Csak jóváhagyásos, külön jogosultsági szinttel – PERMISSIONS-döntés kell | ötlet | F002 |
| B07 | Diagram Design | 54 diagramtípus statikus HTML-ben, világos/sötét/szerkesztőségi változattal, build és JS nélkül. MIT | – | Jól illik: Alfréd jelentéseibe és a tudástárba diagramok; határ a frontenddel | ötlet | F002 |
| B08 | Awesome Harness Engineering | Válogatott minták ügynök-keretrendszerekhez: eszközök, értékelés, memória, MCP, jogosultságok. CC0 | `toolgate.py`, `permissions.py`, `eval60.py` | Olvasnivaló a meglévő rétegek ellenőrzéséhez | ötlet | F002 |
| B09 | Cybersecurity Skills | 817 biztonsági képesség MITRE ATT&CK / NIST CSF szerint. Apache-2.0 | – | Nem Alfréd feladata; kihagyjuk | elvetve | F002 |
| B10 | Scientific Agent Skills | 177 kutatási képesség (adatbázisok, Python-csomagok). MIT | `research60.py` | Alfréd céljaitól messze van; kihagyjuk | elvetve | F002 |
| B11 | minimind | Kis nyelvi modell tanítása nulláról (~64M paraméter). Apache-2.0 | Helyi modell a Legion Go-n | A Legion Go (integrált AMD GPU) tanításra nem alkalmas; kihagyjuk | elvetve | F003 |
| B12 | arcane | Docker-konténerek irányítópultja. BSD-3 | Podman (`jarvis-net`) | Funkcióként nem kell (Podman, nem Docker); a felülete a frontend-tudástárban (M-MUTATO, M-GYURUMERO) | elvetve (funkcióként) | F003 |
| B13 | mailflare | Saját üzemeltetésű e-mail, naptár, tárhely saját domainen. AGPL-3.0 | Levelezés-integráció (`postbox.py`) | Nem kell; a felülete a frontend-tudástárban | elvetve (funkcióként) | F003 |
| B14 | magnitude | Nagy nyelvi modellt oszt szét GPU, RAM és SSD között, hogy átlagos gépen fusson; több memória = gyorsabb | Helyi modell a Legion Go-n (16 GB RAM, integrált AMD GPU) | **Vizsgálandó, a legfontosabb ebből a körből:** pont a Legion Go szűk keresztmetszetére (kevés VRAM) szól. Ellenőrizni: AMD iGPU / Vulkan / ROCm támogatás, Bazzite-on fut-e, mennyire lassú SSD-ről, licenc | vizsgálandó | [F004](../frontend-tudastar/004-youraimentor-krem-karusszel.md) |
| B15 | hindsight | Ügynökmemória kódoló ügynököknek: megjegyzi, amit tanult, és a következő munkamenetben visszaadja a lényeget; saját üzemeltetésű | `sharedmem.py`; rokona a B04 (agentmemory) | Mint B04: a Claude Code-os fejlesztéshez érdekes, nem Alfréd saját memóriájához. B04-gyel együtt kell összevetni | ötlet | F004 |
| B16 | LLM-üzemeltetés mérése (Langfuse, Helicone, Arize, PromptLayer) | Pontosság, késleltetés és költség folyamatos mérése modellhívásonként | `metrics.py`, `eval60.py`, `measure50.py`, `learnmetric.py` | A meglévő mérésekből egy összesítő kell a felületre (F005 M-MERO3). Külső szolgáltatás nem kell; a Langfuse saját gépen is futtatható, ha egyszer kevés lenne a mostani | ötlet | [F005](../frontend-tudastar/005-aiesvalosag-ai-utterv.md) |
| B17 | Heti összefoglaló kevés megbízható forrásból | „3–5 megbízható forrás → szűrés: mi érint téged? → heti összefoglaló, egy helyen, egy időben” | `newsintel.py`, `digest.py`, `brief.py` | Érdemes ellenőrizni, hogy a hírfigyelés forráslistája szűk-e, és van-e heti (nem csak napi) összefoglaló | ötlet | F005 |
| B18 | Humanizer (Claude-skill) | Kiszedi a szövegből az „AI-ízt”; a minták angol szövegre készültek | `humanize.py` (gépszagú fordulatok kiszedése, számok/dátumok/linkek védelmével), `polish.py` (magyar töltelék, anglicizmus, tipográfia) | Alfrédnak már van magyar megfelelője. A Humanizer mintalistáját érdemes átnézni, hátha van olyan minta, ami magyarul is előfordul, és a `polish.rules`-ból hiányzik | ötlet | [F006](../frontend-tudastar/006-tothbenceai-claude-kiegeszitok.md) |
| B19 | Caveman (Claude-skill) | Rövidebb válaszok, kevesebb töltelékmondat | `SHORT_RULE` (hang, Telegram, akku), márkakönyv „egy mondat, ha egy elég” | Megvan; legfeljebb összevetni, mennyire rövidít agresszívabban | ötlet | F006 |
| B20 | Grill Me (Claude-skill) | Kérdésekkel kikezdi a tervet, mielőtt pénzt költenél rá | `planmode.py` (tervező mód) | Jó ötlet a tervező módhoz: „ördögügyvéd” lépés – 3–5 kérdés a terv gyenge pontjaira, mielőtt Alfréd végrehajt vagy pénzügyi lépést javasol | ötlet | F006 |
