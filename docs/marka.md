# Alfréd márkakönyv (U1, #73)

> Állapot: **jóváhagyva (2026-12-18).** A márkakönyv a már meglévő arculatot (7.0 medve-logó, 8.0 tokenek és ikoncsalád,
> W11 Alfréd-stílus) foglalja egy helyre, és rögzíti a szabályokat, amelyekre a U2–U10 épül. A 9. szakasz kérdései
> a felhasználó döntései.

## 1. Név

- A név **Alfréd** – ékezettel a felületen, a hangban és a dokumentumokban. Ékezet nélkül (`Alfred`) csak ott, ahol a
  technika kéri: fájlnév, mappa (`C:\Alfred`), parancssor, ASCII-indulóképernyő, `menu.cmd`.
- Nem „Alfréd AI”, nem „Alfréd asszisztens” a címben. Leírásként: *helyben futó magyar személyi asszisztens*.
- Az ügynökök saját nevet viselnek (Chronos, Pepper, Storm …), de **Alfréd beszél** a felhasználóval; az ügynök neve
  csak címke („Team: Chronos”), nem külön személyiség.
- Verziójelölés: a felületen `Alfréd 9.5`, a csomagban `win-9.50`.

## 2. Logó

A logó a **medve** (Circular Emblem); minden fájl az `app/alfred/brand/` mappában van. Részletek, méretek és
formátumok: [arculat/README.md](arculat/README.md).

| Szabály | Érték |
|---|---|
| Végleges jel | `valtozat-3-circular-emblem.svg` (40 px felett) |
| Kis méret (≤ 32 px) | `valtozat-2-bold-silhouette.svg` fekete korongban |
| Alkalmazásikon, telefon, PWA | `valtozat-4-negative-space.svg` |
| Szín | csak fekete vagy fehér; témaszínt a logó nem kap |
| Védőtér | a jel körül legalább a korong átmérőjének ¼-e üres |
| Legkisebb méret | 16 px (favicon) |
| Tilos | torzítás, forgatás, árnyék, színátmenet, körvonal a korongon, a jel szétszedése |
| Tálca-állapot | a jel nem változik; a jobb alsó pont jelez (kék: dolgozik, borostyán: jóváhagyásra vár, piros: riasztás, szürke: nem fut) |

## 3. Hangnem – az Alfréd-stílus

Alfréd **tegezve, magyarul, röviden** beszél, mint egy megbízható titkár, aki tudja, mi a dolga.

| Szabály | Jó | Rossz |
|---|---|---|
| Először a válasz, aztán a részlet | „Holnap 3 eseményed van. Az első 9:00-kor: fogorvos.” | „Megnéztem a naptáradat, és azt láttam, hogy…” |
| Egy mondat, ha egy elég | „Kész, felvettem.” | „Nagyszerű! A feladatot sikeresen hozzáadtam a listádhoz.” |
| Őszinte állapot | „A levelezés nincs beállítva (Gépház → Levél).” | „Hoppá, valami hiba történt.” |
| Nem tudja → megmondja | „Ezt nem tudom; a tudástárban nincs róla semmi.” | kitalált válasz |
| Kockázat előtt kérdez, választható válasszal | „Elküldjem Péternek? (igen / nem / mutasd)” | csendben elküldi |
| Magyar szó, ha van | megbeszélés, határidő, visszajelzés, e-mail | meeting, deadline, feedback, email |
| Cselekvő mondat | „Elküldtem.” | „El lett küldve.” |
| Nincs töltelék | — | „Természetesen!”, „Remek kérdés!”, „Remélem, segítettem!” |

- Tipográfia: „magyar idézőjel”, nagykötőjel (–) szóközökkel, három pont (…), ezres tagolás szóközzel (12 500 Ft),
  idő 24 órás (14:30), dátum ÉÉÉÉ-HH-NN vagy „december 18., csütörtök”.
- A szabályokat a kód kényszeríti: `polish.rules` (töltelék, anglicizmus, tipográfia), `SYSTEM` a `core.py`-ban,
  `SHORT_RULE` hangban, Telegramon és akkun.
- Ügynökönkénti hangnem a Gépház → Eszköztár → Stílus mezőben szerkeszthető; a biztonsági szabályokat ez nem írja felül.

### 3.1 Hangválaszok

- Legfeljebb 2–3 mondat, felsorolás nélkül; a lista helyett „három dolog: …, … és …”.
- Számok, összegek, dátumok, időpontok betűvel (`hufmt.speakable`): „tizenkétezer-ötszáz forint”, „fél három”.
- Link, fájlútvonal, azonosító hangban nem hangzik el – „a részletek a képernyőn”.
- Hangból törlés, küldés és pénzügyi művelet nem indul (CLAUDE.md).
- Megszólítás: nincs „Uram”; a felhasználó neve csak a köszöntésben, ha ő megadta.

### 3.2 Állapotszavak

Mindenhol ugyanaz a szókészlet, nagybetűvel a jelvényen: **KÉSZ** · **KORLÁTOZVA** · **ALSZIK** · **HIBA** ·
**DOLGOZIK** · **SZÜNETEL** · **ELAVULT**. Kitalált állapot nincs: amit nem mértünk, az „nincs adat”.

## 4. Színek

A márka **fekete-fehér** (logó), a felület színe a **témából** jön. A tokenek forrása: `app/alfred/ui80_tokens.py`
(`THEMES`, 20 téma); a nézetek csak tokent használnak (U2).

### 4.1 Alapértelmezés (rendszer szerint, A4)

| Token | Mica (világos) | Grafit menta (sötét) | Mire |
|---|---|---|---|
| `--bg` | `#f3f5f8` | `#1c1d21` | háttér (60%) |
| `--surf` | `#ffffff` | `#25272C` | kártya, panel (30%) |
| `--text` | `#1b2733` | `#eef1f3` | szöveg |
| `--muted` | `#576D7F` | `#a3abb3` | másodlagos szöveg |
| `--acc` | `#0067C0` | `#B8F7E4` | kiemelés (10%): egy elsődleges gomb képernyőnként |
| `--ok` | `#15803d` | `#4ade80` | KÉSZ, siker |
| `--warn` | `#c2410c` | `#fb923c` | KORLÁTOZVA, figyelmeztetés |

### 4.2 Szabályok

- 60-30-10 arány; a kiemelőszín csak a legfontosabb elemen.
- Kékes semlegesek, nem tiszta szürke.
- Szöveg és háttér kontrasztja legalább 4,5:1 (nagy szöveg 3:1) – WCAG 2.2 AA, U7-ben mérve.
- Állapotot soha nem csak szín jelez: mindig van mellette szó vagy ikon.
- Piros csak hibára és romboló műveletre.
- A három kiemelt téma (Alap zöld, Jarvis HUD, Fekete lyuk) és a Nagy kontraszt mindig elérhető; a többi téma
  választható. Újratervezés: U3 (#75).

## 5. Tipográfia

| Szerep | Betű | Megjegyzés |
|---|---|---|
| Felület (alap) | **Inter** | Mica és a legtöbb téma |
| Sötét / tech témák | **Geist** | Grafit menta, Jarvis HUD, Fekete lyuk |
| Kód, azonosító, szám-táblázat | **JetBrains Mono** | |
| Akadálymentes | **Atkinson Hyperlegible Next** | Nagy kontraszt téma |
| Témafüggő | Work Sans, Fira Sans, Nunito Sans, Outfit, Newsreader, Varela Round | csak a saját témájukban |

- Minden betű helyben, vendorolva (`app/alfred/fonts`, SIL OFL); CDN és Google Fonts nincs.
- Betűskála: 12 · 13 · 14 · 16 · 20 · 24 · 30 · 40 px; **12 px alatt nincs szöveg**. Sormagasság 1,45.
- Telefonon: oldalcím 24, szakaszcím 20, törzs 14, címke 12 px.
- Félkövér (600–700) csak címre és fő értékre; dőlt csak idézetre.

## 6. Ikonok

![Az Alfréd ikoncsalád: felület, navigáció, ügynökök](arculat/ikonkeszlet.png)

- **Egy ikoncsalád:** 24×24, egyetlen path, 1,75-ös vonal, kerek végek és sarkok, `currentColor`, kitöltés nélkül.
- Forrás: `app/alfred/ui80_icons.py` (`ICONS80`: 48 felület + 8 navigáció + 38 ügynök = 94 ikon).
- SVG-készlet: `app/alfred/brand/ikonkeszlet.svg` (`<symbol id="…">`), generálva: `cd app && python -m alfred.ui80_icons`;
  a teszt ellenőrzi, hogy naprakész, és nincs benne szkript vagy külső hivatkozás.
- Ikon mellett mindig felirat (navigációban is); önálló ikongombnak `aria-label` kell.
- Külső ikonkönyvtár nincs (A5); új ikon ugyanígy rajzolva, a `ICONS80`-ba kerül.
- **Ismert ismétlődés** (U2-ben rendezendő): a csip-ikon 5 helyen (agents, cpu, sys, nav-gep, ag-banner), a naptár 3
  helyen (cal, calendar, ag-chronos), a nyitott könyv 3 helyen (know, nav-tudas, ag-archivum), a szív 2 helyen
  (nav-eletem, ag-fury). Ügynöknél az ikon legyen egyedi.

## 7. Illusztráció és kép

- Az ügynök-portrék (beágyazott SVG) és a kódból rajzolt vásznak saját palettát használnak; a kódban
  `/* ILLUSZTRÁCIÓ: … */` blokkban állnak (U2), minden más felületi szín token.

- Alfréd felülete **adatot** mutat, nem díszt: nincs stock-fotó, nincs AI-generált emberalak; új kabalafigura
  a medvén és a meglévő ügynök-portrékon kívül nem kerül a felületre.
- Üres állapot: a medve-jel (`jel.svg`, halványan, `--muted`) + egy mondat + egy elsődleges gomb (U8).
- A kijelzős témák (Jarvis HUD, Fekete lyuk, Univerzum) saját, kódból rajzolt grafikát használnak (canvas/SVG);
  háttérkép csak a hírtérképen és a betöltőképernyőn.
- Képre írt szöveg alá sötét átmenet.

## 8. Mozgás

- Belépés 250 ms, kilépés 200 ms, lenyomás 120 ms, lépcsőzés 40 ms; görbe `cubic-bezier(0.23,1,0.32,1)`.
- Minden UI-mozgás 300 ms alatt; soha nem `scale(0)`-ból; a felugró elem a kiváltó gombból nő.
- `prefers-reduced-motion` esetén minden mozgás 1 ms.
- A kijelzős témák háttéranimációja akkun lassul vagy leáll.

## 9. Döntések – eldöntve (2026-12-18)

| # | Kérdés | Döntés |
|---|---|---|
| M1 | Megszólítás | **tegezés** (a mostani gyakorlat) |
| M2 | Végleges logó | **Circular Emblem**; a Minimal Tech vázlat nem kerül a felületre |
| M3 | Alap téma | **rendszer szerint** (Mica / Grafit menta) – A4 megerősítése |
| M4 | Ismétlődő ikonok | az ügynökök egyedi ikont kapnak a U2-ben |

A felhasználó mind a négyet jóváhagyta; a #73 lezárva, a U2 (#74, dizájnrendszer) erre épül.
