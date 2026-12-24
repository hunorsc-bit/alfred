# Technológiai specifikáció

A mesterprompt négy kérése: rendszerarchitektúra, projekt-könyvtárszerkezet, technológiai specifikáció és
megvalósítási terv. Ez a dokumentum a **mostani** állapotot írja le, és jelzi, mi épül még. A megvalósítás sorrendje
a [ROADMAP.md](ROADMAP.md)-ben van, a részletes felépítés az [architektura.md](architektura.md)-ben.

## 1. Rendszerarchitektúra

```
 Felhasználó ── hang (wake + STT/TTS) ─┐
            ── webfelület (127.0.0.1) ─┼─► Alfréd (koordinátor)
            ── telefon (Tailscale)  ───┤     │ útválasztó: magyar szabályok → modelles tartalék
            ── Telegram (zárt parancsok)┘     ▼
                                       ügynök (31 → 33, max. 15 eszköz/ügynök)
                                             │
                                       jóváhagyó kapu ── read: azonnal
                                             │          ── write: értesít
                                             │          ── external / destructive: jóváhagyás
                                             ▼
                                       eszköz ──► helyi tár (SQLite, fájlok, tudástár)
                                             └──► Ollama (helyi modell)
                                             └──► engedélylistás https-hoszt (opt-in)
```

- **Koordinátor:** `core.py` és `router*.py`. Egy kérés egy ügynökhöz és egy eszközhöz jut. A többlépéses
  „terv mód” a 7.1-ben jön (C7).
- **Ügynökök:** `roster.py` (most 31, ebből 29 aktív; a 7.0-B után 33, ebből 32 aktív), `registry.py` (eszközkiosztás), `agentcfg.py`.
- **Biztonság:**
  - `permissions.py` – jogosultság-mátrix;
  - `sentinel.py` – figyelő;
  - `secretscan.py` – titokkereső;
  - `cryptobox.py` – mezőszintű AES-256-GCM, DPAPI-val védett kulccsal.
- **Tanulás:** `kbase.py` (tudástár, javításokból), `memtools.py` (memória-javaslat jóváhagyással),
  `insights.py` (javaslatok), `devreq.py` (fejlesztési kérések).
- **Kód és bővítés:**
  - `coder.py` (Steve) – homokozó: AST-engedélylista, audit hook, hálózat tiltva;
  - `extend.py` – `.alfred` csomagok.
- **Frissítés:** `updater.py` és `frissito/` – sha256, jóváhagyó fájl, visszaállás.

## 2. Technológia

| Réteg | Választás | Miért |
|---|---|---|
| Nyelv | Python 3.13, stdlib | beágyazott Pythonnal pendrive-ról, telepítés nélkül fut |
| Függőségek | `app/_vendor`, rögzített SHA-256-tal (`requirements-vendor.txt`) | nincs futásidejű pip, nincs ellátásilánc-meglepetés |
| Modell | Ollama: qwen3:4b (gyors/normál), qwen3:8b (nagy), nomic-embed-text | Legion Go iGPU-n 4B ≈ 30 token/s (A49) |
| Tár | SQLite (`alfred.db`), JSON-gyorsítótárak, fájlok az `ALFRED_DATA` alatt | egy fájl, menthető, pendrive-ra másolható |
| Szerver | `http.server` (`web.py`) | nincs keretrendszer-függés |
| Felület | vanilla JS, `h()` segéd, `textContent` – CDN és `innerHTML` nélkül | offline működik, XSS-felület kicsi |
| Windows-réteg | PowerShell (`alfred-win.ps1`, `alfred-tray.ps1`), Inno Setup | natív tálca, parancsikon, DPAPI |
| Tesztek | `unittest`; Windows CI és Linux CI minden feltöltéskor | 1257 teszt (2026-12-12) |

A FastAPI + React + TypeScript irányt a MEDVE-prompt hozta. A döntés (2026-12-12): **marad a mostani stack**
([DONTESEK.md](DONTESEK.md) D10).

## 3. Projekt-könyvtárszerkezet

```
alfred/
├── app/
│   ├── alfred/            a mag (≈130 modul)
│   │   ├── brand/         logó: SVG, PNG, ICO, ASCII (7.0)
│   │   ├── core.py        fő ciklus, jóváhagyó kapu
│   │   ├── router*.py     magyar útválasztó
│   │   ├── roster.py      ügynökök (31, a 7.0-B után 33)
│   │   ├── tools.py       eszközök kockázati szinttel
│   │   ├── tiles.py       csempe-keret (7.0-A)
│   │   ├── web.py, webui.py, ui*.py   szerver és felület
│   │   └── …
│   ├── _vendor/           rögzített függőségek
│   └── tests/             egységtesztek
├── docs/                  fejlesztői dokumentáció (nem kerül a zipbe)
├── frissito/              ellenőrzött frissítés és visszaállás
├── installer/             Inno Setup, pendrive-telepítés
├── menu.cmd, alfred-win.ps1, alfred-tray.ps1, alfred*.ico   Windows-indítás
└── OLVASD-EL.txt, TESZTKARTYA.txt
```

**Tervezett bővítések:**
- `app/modules/` – telepített modulok, mindegyik `module.toml` manifesttel (M2);
- `hordozhato.flag` – a hordozható mód kapcsolója (M1).

## 4. Adatok helye

| Mód | Program | Adat | Modellek |
|---|---|---|---|
| Telepített | `C:\Alfred\aktualis` | `%LOCALAPPDATA%\Alfred\data` | Ollama alapértelmezett helye |
| Hordozható (M1, épül) | `<meghajtó>:\Alfred` | `<meghajtó>:\Alfred\data` | `<meghajtó>:\Alfred\modellek` (`OLLAMA_MODELS`) |

A repóba soha nem kerül személyes adat, adatbázis, token, jelszó vagy PIN. A `secretscan` ezt a CI-ban ellenőrzi.

## 5. Telepítés

1. **Pendrive → telepítő:**
   - `installer/alfred.iss` → `C:\Alfred`;
   - a menü „S” pontja pendrive-ra másol, visszaolvasással ellenőrizve.
2. **Első indítás:**
   - a beágyazott Python letöltése sha256-ellenőrzéssel;
   - Ollama-ellenőrzés, modell-letöltés, iGPU-beállítás (`OllamaIGPU`);
   - első indítási varázsló.
3. **Hordozható (M1):** telepítés nélkül, a meghajtóról indul. A gépen semmi nem marad.

## 6. Modulrendszer (M2, tervezett)

```toml
# module.toml
id = "ugyfelek"
nev = "Ügyfelek"
verzio = "1.0.0"
ugynok = "zeus"
eszkozok = ["client.add", "client.list", "quote.make"]
csempek = ["ugyfelek"]
tablak = ["client", "quote"]          # migráció + visszagörgetés
jogosultsagok = ["write"]             # external / destructive csak jóváhagyással
sha256 = "…"
```

- **Életciklus:** telepít → bekapcsol → kikapcsol → eltávolít. Az adat törlése külön kérdés.
- **Korlátok:**
  - ügynökönként legfeljebb 15 eszköz;
  - alvó ügynökre nem telepíthető modul;
  - modul nem nyúlhat a védett fájlokhoz.

## 7. Ellenőrzött önfejlesztés (M4, tervezett)

```
javaslat (insights / devreq)
  → folt elkülönített másolatban (Steve)
  → teljes tesztcsomag + titokkeresés + védettfájl-ellenőrzés
  → jóváhagyó oldal: diff, tesztkimenet, kockázat (csak Gépház, hangból soha)
  → alkalmazás a frissítőn át, visszaállítási ponttal
  → egy kattintással visszavonható
```

**Védett fájlok, amelyekhez a folt soha nem nyúlhat:**
- `permissions.py`, `core.py` jóváhagyó kapuja;
- `updater.py`, `frissito/`;
- `secretscan.py`, `sentinel.py`, `cryptobox.py`;
- `CLAUDE.md`;
- a tesztek, amelyek ezeket ellenőrzik.

## 8. Minőség

- Minden változás után a teljes tesztcsomag fut; idézett kimenet nélkül nincs „kész”.
- Felületi változásnál képernyőkép 390×844 és 1280×800 méretben.
- A Windows-részt (tálca, telepítő, hang, kontroller) csak a célgépen lehet igazolni. Ezt a TESZTKARTYA rögzíti,
  és amíg nem zöld, nem állítjuk, hogy működik.
- Az állapotjelzés valós: KÉSZ / KORLÁTOZVA / ALSZIK / HIBA. Hamis adat nincs a felületen.
