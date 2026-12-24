# Folytatás másik Claude Code munkamenetben

Új munkamenet indítása: repó `hunorsc-bit/alfred`, `main` ág, első üzenet:

> Olvasd el a CLAUDE.md-t és a docs/FOLYTATAS.md-t, futtasd a teszteket, és folytasd innen.

A szabályok a `CLAUDE.md`-ben vannak (magyarul, tömören; kérdés választható opciókkal, ajánlott elöl).

## Állapot (2026-12-22) – win-10.00: új főoldal

- **Telefonos főoldal `ma80`** (`ui80_phone.py`): képernyővideó-minta; sötét kiemelt kártya, gyorsgombok, Következik,
  lebegő alsó sáv + narancs „Rögzítés” lap (nyomva tartott hang → mai jelentés). Telefonon a hud80 helyett nyílik.
- **Napi jelentés `rep80`** (`dailyreport.py`, `GET/POST /api/report80`, olvasás módban 409): számlálók, elvégzett munka,
  késések, lezárás → jegyzet (kifelé semmi). Új tábla: `daily_reports`.
- **Asztali Áttekintés `dash80`** (`ui80_dash.py`): 2. videó szerkezete + Alfréd csempéi; asztalon a hud80 helyett nyílik,
  a Kijelző a lebegő nézetváltóból. affectUI-minták saját kóddal: ügynöktérkép, Ügynök-sziget, „Amíg távol voltál”,
  Rád vár kártyák (`radCard`). Tokenek: `--ph-*` (ui80_tokens). Képek: `docs/kepek/ma80`, `docs/kepek/dash80`.
- **win-10.00 KIADVA (2026-12-22)** a felhasználó kérésére. Felhő-környezet: „alfred” (5 tervezési mintaoldal engedélyezve).
- Ismert, nem javított: „emlékeztess ma 23:30-kor, hogy …” holnapra kerül, és a cím „ma , hogy …” lesz (NLP-hiba).

## Állapot (2026-12-18) – 9.0 E-sor

- **E1–E6 kész, a mainben** (#66–#71 lezárva kommenttel): Thor (ötletnapló), eszköz-hiánylista (`toolgap`,
  `docs/eszkoz-hianylista.md`), négy figyelő (`watch90`: Quicksilver, Falcon, Wong, Ant-Man – 38 ügynök), 26 új eszköz
  (`e4tools`, `router_e4`), koordinátor (`coord90`: több ügynökös kérés), eszközminőség-kapu (`toolgate`, CI-lépés).
  Döntések: `docs/DONTESEK.md` D17–D20.
- **E7 #72 (win-9.50):** KIADVA (2026-12-18) – átnézés után (csatolmány: Windows-foglalt fájlnév javítva).
  Az issue nyitva marad, amíg a TESZTKARTYA 9.50 (E, G, K szakasz) a Legion Gón zöld.
- **Kapu:** új/módosított eszköznél `cd app && python -m alfred.toolgate` legyen ZÖLD (új eszköz csak teljesen: teszt,
  szint, magyar leírás, Parancstár-sor, mérleg-mondat, idegen olvasónál `untrusted_output`). A régi hiányok
  `app/alfred/toolgate_alap.json`-ban, csak csökkenhetnek (`--alap`).
- **Mérleg:** útválasztás 115/115, új csoport „több ügynökös kérés” 14/14. Tesztek: 1777, Linux + Windows CI zöld.
- **Gépen tesztelendő:** figyelők valódi IMAP/MNB/naptárral, hang (whisper/Piper), akku, csatolmány-mentés, könyvelői CSV
  Excelben, M3U lista – TESZTKARTYA 9.50.
- **U1 #73:** `docs/marka.md` + `brand/ikonkeszlet.svg` (94 ikon, `python -m alfred.ui80_icons`) kész, a 9. szakasz
  döntései (M1–M4) jóváhagyva, #73 lezárva.
- **U2 #74:** `ui_ds.py` (DS.btn/card/tile/list/field/dialog/toast + mintaoldal: Gép › Megjelenítés › Dizájnrendszer),
  `ui80_tokens.VIEW_TOKENS` (a nézetek ~260 beégetett színe tokenben; `pal-*` = még téma nélküli palettaszín, a U3 olvasztja be),
  illusztráció-kivétel csak jelölt blokkban (avatárok, két vászon). Számított stílus előtte/utána: azonos (240 nézetpár).
- **U3 #75:** `pal-*` megszűnt (állapotszín = téma `--ok/--warn/--crit-ink/--dim`, sötétítés = `--scrim`, HUD/Univerzum rajz
  `hud-x-*`/`uni-x-*`); Áttekintés Jarvis/Fekete lyuk bőre = `jarvishud`/`feketelyuk` téma tokenjei (`ui80_tokens.SKINS`),
  a témaválasztó az azonos nevű bőrt is váltja; `--crit-ink` témánként számolt. Gépi WCAG-mérés 20 téma × 30 nézet × 2 méret
  (D23), képek: `docs/kepek/u3/`. Témaadat-változás (terv 6.1 JSON is): Üveghatás sötétebb átmenet + halvány szín, Orchidea üveg halvány szín.
- **U4 #76:** `docs/navigacio.md` (generált: `python -m alfred.navmap ../docs/navigacio.md`), fülnézetek alpontként (oldalsáv,
  felső menüsor, Több lap) → minden nézet ≤ 2 lépés; egységes vissza: `navState`/`navBack` (előzmény, fejléc ← Vissza,
  Alt+←, kontroller B, Esc a teljes képernyős módokban). 160 menüút végigkattintva, D24.
- **U5 #77:** telefonos mérés 30 nézet × 390/360 (érintés-emuláció): 0 vízszintes görgetés, 0 kilógás, 0 kicsi cél
  (`pointer:coarse` 44 px erősebb szabállyal); manifest `id/scope/lang` + 4 gyors gomb; telepített appban bal szélről
  húzás = vissza. TESZTKARTYA „U5. Telefon” pontok, D25, képek: `docs/kepek/u5/`.
- **U6 #78:** asztali gépi bejárás 30 nézet × 1280/1920 (Tab, fókuszkeret, takarás, kontroller-gráf) + hamis Gamepad API-s
  út: teljes képernyős módok alatt `inert` keret, fókuszkeret a keret nélküli mezőkön, kontroller-lépés élek szerint és
  saját területen belül, 1920 px-en szélesebb keret (1840). TESZTKARTYA „U6”, D26, képek: `docs/kepek/u6/`.
- **U7 #79:** WCAG 2.2 AA gépi mérés a CI-ban (`a11y/axe.js`, axe-core 4.14: 31 nézet × 1280/390 × 3 téma, job
  `akadalymentesseg`) + kézi lista `docs/akadalymentesseg.md`. Javítva: fülsor, nevek, görgethető területek, kontraszt
  (hibaszín a háttéren is), felolvasható értesítés; új szövegméret-választó (`ui.scale`). TESZTKARTYA „U7”, D27, képek: `docs/kepek/u7/`.
- **U8 #80:** tiszta adatbázisos mérés a CI-ban (`a11y/demo.py … tiszta` + `a11y/ures.js`: 31 nézet × 1280/390 – teendő
  vagy magyarázat, nincs null/undefined, nincs beragadt „Betöltés…”). Javítva: Postaláda hibakezelés, Rád vár, Teendők,
  Jegyzetek, ügynök-tevékenység üres állapota, varázsló hamis ✓ jelei, „null” a Teendők alján. TESZTKARTYA „U8”, D28, képek: `docs/kepek/u8/`.
- **U9 #81 (részben):** képernyőkép-regresszió a CI-ban (`a11y/kepek.js`, job `kepregresszio`): 31 nézet × 390/1280/1920 ×
  3 téma (kézi indításkor 20); a main alapképe artefaktum (`kepalap`), az ág ehhez hasonlít; szándékos változás:
  „Képváltozás: …” a commit üzenetében. **Hátra:** a használhatósági teszt a felhasználóval
  (`docs/hasznalhatosagi-teszt.md`, TESZTKARTYA „U9”) → eredmény D29-be, utána #81 zárható.
  **A felhasználó döntése (2026-12-20): a teszt a legvégén lesz,** amikor a fejlesztés kész és az eszközök legalább
  alapszinten működnek; addig #81 nyitva marad, a többi munka nem vár rá.
- **U10 #82:** README frissítve (jelvények 9.5 / 1847 teszt, állapot, 38 ügynök, új képernyőképek a fő ágról).
  **win-9.99 KIADVA (2026-12-20)** a felhasználó kérésére (verziófájlok, OLVASD-EL 9.99-szakasz).
- **Z1 #83:** `kesz10.py` + Gépház „10.0 KÉSZ-kritérium” kártya (`uiz1.py`, `/api/ready10`, jelölés: `/api/ready10/mark`,
  olvasás módban 409); `teszt.cmd` eredménye `<adat>/teljes-teszt.json`. ROADMAP alapelv-tábla frissítve, D30, TESZTKARTYA „Z1”.
  A 10.0 KÉSZ akkor, ha a kártya 4/4 – ez a felhasználó gépi tesztjén múlik.
- **Audit (2026-12-20, `audit-uzembe` ág):** `docs/audit-2026-12-20.md`, D31. Olvasás mód: `/api/settings` csak
  `mode.readonly`, `/api/secret` 409; `safeUrl` csak https; cryptography 51.0.1; magyar hálózati hiba (`net_error_text`);
  `.gitattributes` (*.cmd CRLF, két TESZTKARTYA-dokumentum a zipben); kiadás: újrakiadásnál a címke a csomagolt commitra lép.
  Üzembe helyezés: `uzembe.py`, `GET /api/deploy`, Gépház „Üzembe helyezés” kártya (`uiz1.py`), `UZEMBE-HELYEZES.txt`.
  win-9.99 újra kiadva ezzel.
- **Z2 #84 (2026-12-20, `z2-kezikonyv` ág):** `alfred/kezikonyv.py` → `docs/kezikonyv.md` (generált; elavulást teszt
  jelzi), `docs/telepites.md`, `docs/hibaelharitas.md`; felület: Gép és ügynökök → Kézikönyv (`uiz2.py`, `GET /api/manual`,
  kereséssel); a három fájl a zipbe is kerül. README frissítve, D32. Új menüpont a 8.0-terv után: `test_ui80_nav.ADDED`.
- **Következő:** Z3 #85 (win-10.00 tiszta telepítéssel) – csak kérésre; előtte a TESZTKARTYA a gépen (U9 a legvégén).
- **Csapatkézikönyv PDF (2026-12-21):** `python docs/csapat/build.py` + `node docs/csapat/render.js` → `docs/csapat/ki/` (nem kerül a repóba); a számok a kódból jönnek, kiadásonként újragenerálandó.

## Állapot (2026-12-13)

- **Utolsó kiadás:** `win-8.03` – https://github.com/hunorsc-bit/alfred/releases/tag/win-8.03
  (8.0 új felület + önellenőrzés + 6 javítás). `main` = a kiadott állapot.
- **Tesztek:** 1435 teszt, Linuxon és Windows CI-ben is zöld (Windowson 11 kihagyott).
- **Kész:** UI-80 terv F0–F9 (`docs/terv/8.0-ui-ux-terv.md`), önellenőrzés.
- **A felhasználónál kipróbálásra vár:** `TESZTKARTYA.txt` win-8.01 része (frissítés, menü O, zene/PDF-javítások).
  Visszajelzés előtt ne építs rá nagy változást.
- **Régi ágak** (már a mainben): `onellenorzes`, `ui-80`, `ui-80-f8` – törlés csak jóváhagyással.

## Önellenőrzés (új, 8.01)

- `cd app && python -m alfred.selfcheck` (`--json fájl` is). Windowson: menü **O**.
- Homokozóban (hálózat, subprocess, Windows-hívás, valódi adatok tiltva) lefuttatja:
  mind a 324 `commands.CATALOG` mondatot, az ügynök-elérést, a koordinátor-átadást, az eseménybuszt,
  a közös memória ACL-jét, egy 4 ügynökös láncot jóváhagyással, és 30 fájlos eszközt mintafájlokkal.
- Elvárt eredmény: `HIBA 0`. A `tests/test_selfcheck.py` ezt a CI-ben is megköveteli.
- Új eszköznél/ügynöknél: adj hozzá `CATALOG`-mondatot; fájlos eszköznél mintalépést (`sample_script`).
  Ha az önellenőrzés HIBA-t ad, az valódi hiba (nyers kivétel az eszközből) – ToolError/„nem végezhető el” legyen belőle.

## OpenUltron-ötletek (win-8.02, a felhasználónál kipróbálásra vár)

- **„Mi van a képernyőn?”** (`screen.ask`, Jarvis): képernyőkép egy ideiglenes mappába → helyi képmodell (Ollama) → a kép törlődik.
  „nézd meg a képernyőmet: <kérdés>” is megy. Érzékeny eszköz: abban a kérésben külső AI-nak semmi nem mehet ki.
- **Ébresztőszó** („Alfréd, …”): `wake.call_command` + `VoiceMode.listen_once`. Beállítások: `voice.listen` (alapból ki),
  `voice.wake_word`, `voice.listen_any_mic` (a gép mikrofonja, ha nincs fülhallgató), `voice.listen_battery` (alapból csak töltőn).
  Egyszeri parancs, utána tovább figyel; csak az ébresztőszóval kezdődő mondat fut, hangból pusztító művelet soha.
- **Nemotron** (`oracle.ask_nemotron`): NVIDIA ingyenes keret, `NVIDIA_API_KEY` az oracle.env-ben, modell: `ALFRED_NEMOTRON_MODEL`
  (alap: `nvidia/nemotron-3-nano-30b-a3b` – nem ellenőrzött név). Ha csak ez az egy kulcs van, az „Oracle, …” ide küld. Jóváhagyással.

## „6 ötlet” (win-8.03)

- **Reggeli beszámoló+** (`morning_plus.py`): a reggeli összefoglalóban Időjárás (Storm gyorsítótára, hálózat nélkül) és
  Emberek (születésnapok 7 napon belül, régóta nem hívott kapcsolatok) blokk; a leveleknél válasz-tervezet ajánlat.
- **Körlevél** (`mailmerge.py`, Pepper): „körlevél: <xlsx/csv>; tárgy: …{Cég}…; szöveg: Kedves {Név}! …” → piszkozatok a
  küldési sorba (max. 50), hiányos/hibás/ismétlődő sorok kihagyva. Küldés csak „küldd el”, levelenként jóváhagyással.
- **Weboldal** (`sitegen.py`, Steve): „weboldal: Név; cím: …; telefon: …; nyitvatartás: …; kínálat: …” → önálló HTML a
  Kimenet mappába, modell és feltöltés nélkül; minden érték escape-elve, külső link csak https.
- **WhatsApp**: csak felmérés – `docs/terv/whatsapp-felmeres.md` (javaslat: vágólapos változat; nem hivatalos kliens nem).

## Teljes teszt és Steve-feladatok (win-8.04, 8.05 előkészítve)

- **Teljes teszt egy paranccsal** (win-8.04): `C:\Alfred\teszt.cmd` vagy menü T → `python -m alfred.fulltest`
  (tesztcsomag + önellenőrzés + `--check` + a TESZTKARTYA kézi pontjai), egy jelentés a vágólapon.
- **Fejlesztés hangból** (`devtask.py`, Steve; a `steve-feladat` ágon): „fejlesztés: …” → fejlesztési igény + feladatlap
  (Kimenet/Fejlesztes); „küldd a githubra a N. feladatot” → GitHub-issue `steve-feladat` (+ `felulet`/`eszkoz`) címkével.
  Külső művelet: előnézet, jóváhagyás csak koppintással/szövegben, hangból és Telegramról nem. Nyilvános repó: összeg, IBAN,
  számlaszám, adószám, e-mail, telefonszám és titok esetén nem küldi ki. Token: Gépház → Titkok → `github.issues_token`
  (finomhangolt, csak erre a repóra, Issues: írás).
- A felhasználó célja: telefonról tesztel és hangon ad UI/UX- és eszköz-feladatot; ezeket te dolgozod ki (CLAUDE.md:
  Steve-feladatok), a kiadás távfrissítéssel megy a gépre (dzsarvisz).

## Mímir, telefonos indítás, spawn-javítás (8.06, `mimir` ág)

- **Mímir** (`mimir.py`, `router_mimir.py`; 34. ügynök, Dr. Strange alatt): „tudástárba vele” (+ link / kép útvonala / szöveg,
  vagy az előző üzenetben küldött link/kép) → elemzés karanténban (JSON, kódból ellenőrizve; modell nélkül szabályalapú)
  → kategória, címkék, összefoglaló → `mimir_items` tábla. Keresés: „keresd a nagy tudástárban: …”, „Mímir, keresd: …”.
  A link letöltése external (web.read védelmei, jóváhagyás koppintással). A DocOps „tudástár” mondatai érintetlenek.
- **Telefonos indítás**: a service worker gyorsítótárazza az `/offline.html`-t; ha a gép nem érhető el (Tailscale ki,
  gép alszik), a kezdőképernyő-ikon magyar útmutatót mutat és 5 mp-enként újrapróbál. API-válasz nem kerül gyorsítótárba.
- **Hibajavítás**: Windowson az önellenőrzés valódi „excel”-t indított (`popen=subprocess.Popen` importáláskor kötött
  alapértelmezés kikerülte a homokozót). Most `spawn.popen/run` (késői kötés), őrteszt: tests/test_spawn.py.
- Nyitott: képfeltöltés a telefonról (új POST végpont + felület) – még nincs; a videó tartalmát nem látja, csak a lap leírását.

## Telefon csatlakoztatása egy ikonnal (8.07, `telefon-ikon` ág)

- Asztal: „Alfréd – telefon” (a tálca hozza létre; telepítő is), mögötte `telefon.cmd` → `alfred-win.ps1 -Mod TelefonKapcsolat`
  → `python -m alfred.phonelink`. Menü P és tálca „Telefon csatlakoztatása…” ugyanez.
- Lépések kilépési kóddal: 3 nincs Tailscale (telepítést ajánl), 4 nincs bejelentkezve (GUI + vár), 5 a tailnetben nincs HTTPS
  (link a böngészőben), 6 nem fut az Alfréd (háttérindítás); 0: CÍM + új PIN + iPhone-lépések, a CÍM a vágólapra.
- Új végpont: POST /api/phone/link – csak a gépről (loopback, továbbítás nélkül), tokennel, olvasás módban 409; új PIN, a
  zárolás nullázódik. A PIN nem kerül naplóba, átiratba, jelentésbe.

## Munkamódszer

- Teszt: `cd app && python -m unittest discover -s tests -t .` – idézd a kimenetet.
- Titokkeresés: `cd app && python -m alfred.secretscan ..` (teszt-titkot string-összefűzéssel írj).
- Felületi változásnál képernyőkép 390×844 és 1280×800 (Playwright).
- Commit után push; Windows CI kézzel: `gh workflow run tesztek.yml -R hunorsc-bit/alfred --ref <ág>`.
- GitHub-ból csak REST (`gh api`) működik, GraphQL nem. PR csak kérésre.
- **Kiadás csak a felhasználó kérésére:** verzió átírása (`app/alfred/__init__.py` `__build__`, `menu.cmd`,
  `alfred-win.ps1` 1. és 97. sora – a BOM maradjon, `OLVASD-EL.txt`, `TESZTKARTYA.txt` tetejére új rész),
  push a mainre, majd `gh workflow run kiadas.yml -R hunorsc-bit/alfred --ref main -f verzio=win-X.XX`.
  A munkafolyamat Windowson tesztel, és feltölti a zipet + `.sha256`-ot a Release-be.

## Issue-feldolgozás C-sor (2026-12-17, a felhasználó döntése: sorban, lezárás kommenttel)

- **C1 #28 kész** (main b838bdb): Olvasólista (`rss.add/list/search`), `news.world` (6 nemzetközi forrás), Olvasólista csempe.
- **C2 #29 kész**: levél-triázs (`mail.triage`: Sürgős/Fontos/Tájékoztató/Mellőzhető, VIP: `mail.vip`), `mail.quiet` (csendes órák).
- **C3 #30 kész** (main 14973a1): `market.watch` / `market.quote` (CoinGecko, Stooq; csak a szimbólum megy ki), Piac csempe.
- **Mobil témák** (`temak-mobil` ág): a felhasználó 10 mobil kezdőlap-témája a meglévő 10 mellé (20 téma; terv 6.1).
  Döntés: új keretrendszer nincs (stdlib + `h()`). Közben javítva: a fülsáv (#atabs) háttere `--surf2` (fekete `--line`-on olvashatatlan volt).
- **Következő:** C4 #31 (xlsx.chart/pivot), C5 #32, C6 #33, C7 #34, C8 #35, C9 #36 – ágonként, CI, merge, issue lezárása kommenttel.
- Gépen kipróbálandó: valós RSS/árfolyam-lekérés, IMAP-triázs valódi postafiókon, a témák a Legion Gón és telefonon.

## Nyitott munka (GitHub issue-k, 62 nyitott)

- **E – ügynökök, 9.x** (#66–#72): E1–E6 kész (lásd fent); E7 win-9.50 kiadva, gépi tesztre vár.
- **U – felület, 9.99** (#73–#82): márkakönyv, dizájnrendszer, témák, navigáció, telefon, asztal, WCAG 2.2 AA,
  első indítás, használhatósági teszt, win-9.99.
- **Z – 10.0** (#83–#85): KÉSZ-kritérium, kézikönyv, win-10.00 tiszta telepítéssel.
- Régebbi nyitott tételek: C1–C8 (#28–#35), F1–F4 mérések (#5–#10) – egyenként ellenőrizd, mi kész már.
- Javasolt következő lépés: a felhasználó tesztkártya-visszajelzése után **E1/E2** (hézagelemzés az önellenőrzés
  lefedettségéből: 5 eszköznek nincs katalógusmondata – oracle.ask_chatgpt/claude/gemini, task.cancel, time.now).

## Amit felhőből nem lehet kipróbálni

Valódi Windows: médiabillentyű, hangerő/fényerő, képernyőkép, OCR, böngésző (Scout), tálca, hang,
hálózatos időjárás/MNB, képfelismerés, levélküldés. Ezekről mindig mondd meg, hogy nem próbáltad.
