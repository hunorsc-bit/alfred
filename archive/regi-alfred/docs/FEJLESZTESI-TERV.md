# Fejlesztési terv

Ez az élő terv: a munkacsomagok sorrendben, mindegyiknél azzal, mitől számít késznek. A hátteret és az indoklást
a [terv/7.0-terv.md](terv/7.0-terv.md) és a [terv/6.2-nyitott-teruletek.md](terv/6.2-nyitott-teruletek.md) adja.
A GitHubon minden szakasz egy mérföldkő, minden munkacsomag egy issue. A nagy kép – a mesterprompt
14 alapelve, mi kész és mi hiányzik – a [ROADMAP.md](ROADMAP.md)-ben van.

**Állapot (2026-12-12):**
- A Legion Gón 2026-12-12 óta a win-6.30 fut (előtte win-5.11); a frissítő tesztjei zöldek (1262, 19 kihagyva).
- A 6.3 kódátnézése kész, a talált hibák javítva; kiadás: win-6.30.
- A 7.0-A1–A4 kész (csempe-keret, csemperács), és kész a medve-logó is.
- Új szakaszok a mesterprompt alapján: M1–M6 (lent).

## Közös szabályok minden munkacsomaghoz

- **Teljes tesztcsomag zöld** (`cd app && python -m unittest discover -s tests -t .`), és a titokkeresés 0 találatot ad.
- **Felületi változásnál** képernyőkép 390×844 és 1280×800 méretben, oldalhiba és vízszintes görgetés nélkül.
- **A [CLAUDE.md](../CLAUDE.md) biztonsági szabályai érvényesek:**
  - ügynökönként legfeljebb 15 eszköz;
  - idegen tartalmat olvasó modellnek nincs eszköze;
  - pénzügyi adat soha nem megy külső AI-hoz vagy Telegramra;
  - olvasás módban új, nem olvasó POST 409-et ad.
- **Új hálózati hívás:**
  - csak https, engedélylistás hoszt, méret- és időkorlát;
  - a teszt mockolt választ kap.
- **Windows-teszt** soha nem nyúl a gép valódi programjaihoz.
- **Egy munkacsomag = egy commit a mainre** (vagy néhány, ha nagy), a csomag azonosítójával kezdve, pl. `7.0-A2: …`.
- **Kiadás** csak a szakasz végén, és csak kérésre.

---

## 0. szakasz – A 6.3 lezárása

| # | Munkacsomag | Kész, ha |
|---|---|---|
| 0.1 ✅ | A 6.3 javításai a képernyőképek alapján (a listát a felhasználó adja) | a felsorolt pontok javítva, új képernyőképek |
| 0.2 ✅ | Ingadozó teszt: `test_web.test_state_and_reminder_push` | 20 egymás utáni futásból 20 zöld |
| 0.3 ✅ | A 6.3 új feliratainak angol párja (Áttekintés, időjárás, hírtérkép) | angol felületen nincs magyar felirat ezeken az oldalakon |
| 0.4 ✅ | Független kódátnézés a 6.0–6.3 változásaira | a talált hibák javítva vagy indokoltan elvetve, a DONTESEK-ben rögzítve |
| 0.5 | Kiadás: win-6.30 (kiadva, a Legion Gón kipróbálásra vár) | a TESZTKARTYA 6.3-as pontjai a Legion Gón zöldek |

## 1. szakasz – 7.0-A: csempe-keret

| # | Munkacsomag | Kész, ha |
|---|---|---|
| A1 ✅ | `tiles.py` – csempe-szerződés: `id`, cím, gazda-ügynök, forrás (helyi / nyilvános / fiókos), frissítési idő, `data()`, `state()` | egységteszt minden állapotra: KÉSZ / KORLÁTOZVA / ALSZIK / HIBA |
| A2 ✅ | `GET /api/tiles` (lista + elrendezés) és `GET /api/tiles/<id>` (adat), gyorsítótárral | csak olvas; ismeretlen azonosító esetén 404; a hiba nem dönti el a többit |
| A3 ✅ | Elrendezés mentése: sorrend, méret (1×1, 2×1, 2×2), ki/be – `POST /api/tiles/layout` | olvasás módban 409; a beállítás a gépen, a `settings`-ben |
| A4 ✅ | Felület: a 6.3 Áttekintés csemperácsra áll át; húzás, méretváltás, „Csempék szerkesztése” mód | 390 és 1280 px képernyőkép; billentyűzettel és kontrollerrel is kezelhető |
| A5 ✅ | Helyi csempék: **Napom** (napló + teendők + emlékeztetők egy sávban), **Háttérmunkák** (Forge/Ultron). A Gép állapota, a Teendők és az Emlékeztetők csempe már az A4-ben elkészült; a Háttérmunkák kész. A Napom napló-sora (szokás x/y · napló kész/üres – szöveg nélkül) az A6-tal elkészült. | valós adat; üresen a valós üres állapotot mutatja |
| A6 ✅ | **Szokások** és **Napló** csempe – a Hercules ébresztéséig a tároló és az alap eszközök is itt készülnek | `habit.*`, `journal.*` táblák migrációval és visszagörgetéssel |

## 2. szakasz – 7.0-B: új ügynökök → kiadás: 7.0

> **Döntés (2026-12-12, D9):** a 7.0-B eredeti terve marad. Fury és Storm új ügynök, Hercules ébred.
> A 7.0 után 33 ügynök lesz, ebből 32 aktív és 1 alvó (Thor).

| # | Munkacsomag | Kész, ha |
|---|---|---|
| B1 ✅ | **Hercules ébred – Életmód:** `habit.add/check/streak`, `journal.add/search/onthisday`, `mood.log`, `checkin.evening` (csak kérésre, magától nem szól) | útválasztó-szabályok magyarul, Parancstár-bejegyzés, mérleg-kérdések |
| B2 ✅ | **Storm – Időjárás:** a `weather.py`-ra épül; `weather.now/forecast/air/alerts/history/outfit` | Open-Meteo engedélylistán, mockolt tesztek; **Időjárás+** csempe |
| B3 ✅ | **Fury – Kapcsolatok:** `contact.*`, `birthday.upcoming`, `gift.idea`, `debt.note` (pénzügyi: helyben, Telegram és Oracle tiltva) | külön tábla Zeus ügyfeleitől; felvétel kézzel és csevegésből, jóváhagyással (import nincs); **Ki kell hívni** csempe |
| B4 ✅ | **Árfolyam** csempe (Gecko: `fx.rate/convert/history`, MNB) | 30 napos trend; hálózat nélkül KORLÁTOZVA az utolsó adattal |
| B5 ✅ | **Hírtérkép-mini** csempe | a 6.3 hírtérkép adatából, top 3 eseménnyel |
| B6 🟡 | Zárás (dokumentáció, mérleg kész; kiadás kérésre): `docs/ugynokok.md` frissítése, mérleg, OLVASD-EL, TESZTKARTYA, kiadás **win-7.00** | a 7.0 KÉSZ-kritériuma (lásd lent) |

## 3. szakasz – 7.1: bővítés

| # | Munkacsomag |
|---|---|
| C1 | Vision: `rss.add/list/search`, `news.world`; **Olvasólista** csempe |
| C2 | Pepper: `mail.triage` (sürgős / fontos / tájékoztató / mellőzhető), csendes órák |
| C3 | Gecko: `market.watch`, `market.quote` – tőzsdei és kripto figyelőlista, csak nyilvános árakkal, helyben; **Piac** csempe |
| C4 ✅ | Stark: `xlsx.chart`, `xlsx.pivot` |
| C5 ✅ | Forge: `job.from_sentence`, `job.board` (sávok: Ütemezve / Fut / Jóváhagyásra vár / Kész) |
| C6 ✅ | Steve: `code.symbols`, `code.refs`; Scout: `page.snapshot`; Banner: `uptime.watch` |
| C7 ✅ | Terv mód: többlépéses kérésnél előbb terv, elfogadás után végrehajtás |
| C8 ✅ | OCR: Windows OCR, Tesseract tartalékkal (a 6.2-es döntés szerint) |
| C9 ✅ | Dr. Strange: `vault.import` (Obsidian-mappa) |

## 4. szakasz – 7.2: fiókos integrációk, csak olvasva

| # | Munkacsomag |
|---|---|
| D1 ✅ | `mcp.toml`: `agent = "…"` mező – a külső MCP-szerver eszközei a megadott ügynökhöz kerülnek |
| D2 ✅ | Google Naptár (Chronos: `cal.conflicts`; a szabad időpontot a meglévő `calendar.free` adja, Google-lal bővítve) |
| D3 ✅ | Google Workspace olvasás (Pepper: Gmail; Dr. Strange: Drive; Friday: Tasks) |
| D4 ✅ | Todoist (Friday), Home Assistant (Jarvis: `home.state`) – opcionális csempékkel |

Mindegyik csak a Gépházban bekapcsolva működik. Az írás külön jóváhagyás, és hangból soha nem fut.

## 5–10. szakasz – a mesterprompt hiányai (M1–M6)

A sorrend és a „Kész, ha” feltételek a [ROADMAP.md](ROADMAP.md#szakaszok)-ben vannak. A mérföldkövek:

| Szakasz | Mérföldkő | Mikor |
|---|---|---|
| M1 ✅ | Hordozható változat (adat és modellek a külső meghajtón) | 7.1 |
| M5 ✅ | Első telepítés végig, tiszta Windows 11-en | 7.1 |
| M6 ✅ | Magyar nyelv audit | 7.1 |
| M2 ✅ | Modulrendszer: telepít, eltávolít, kikapcsol; első modul: Zeus Ügyfelek | 8.0 |
| M3 ✅ | Tanulás és javaslatok mérése | 8.0 |
| M4 ✅ | Ellenőrzött önfejlesztés: folt → tesztek → jóváhagyás → visszavonás | 8.0 |

## Folyamatos munka

- **Gépen tesztelendő** (GitHub-mérföldkő): a célgépen kipróbálandó pontok, #5–#10.

- **Saját használat (W7)** és mérés a kérdésnaplóból: hetente egyszer meg kell jelölni a jó és a rossz válaszokat.
- **Tudástár javítása** a naplóból gyűlt valós kérdések alapján.
- **Egységes tervrendszer:** betűméretek és színek oldalanként, élő teszteléssel.

## Nem lesz (döntés szerint)

- WhatsApp-kapcsolat
- kriptokereskedés
- n8n vagy más külső munkafolyamat-motor
- külső skill-piactér
- szabad szöveges Telegram

## Tovább: 8.0 → 10.0

A 7.x után a sorrend (D13): **8.0** modulok, tanulás mérése, ellenőrzött önfejlesztés · **9.00–9.50** új ügynökök és
eszközök (#65–#72) · **9.51–9.99** márka, témák, a teljes UI/UX átdolgozása telefonra és webre (#73–#82) · **10.0** az
alapfunkciók kész (#83–#85). Munkacsomagok és KÉSZ-feltételek: [ROADMAP.md](ROADMAP.md).

## A 7.0 KÉSZ, ha

- a Dashboard minden csempéje valós adatot vagy valós állapotot mutat;
- Fury, Storm és Hercules eszközei tesztelve vannak, és egyik ügynöknek sincs 15-nél több eszköze;
- a teljes tesztcsomag zöld, a titokkeresés 0 találatot ad;
- a TESZTKARTYA 7.0-s pontjai zöldek a Legion Gón, és utána 2 napig nem jelentkezik hiba.
