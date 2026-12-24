# Felépítés

Alfréd egyetlen Python-folyamat a saját gépeden. Csak a standard könyvtárat és néhány rögzített, `app/_vendor` alatti
csomagot használ. A nyelvi modell helyben fut (Ollama). A felület egy helyi weboldal, amely a `127.0.0.1:8787` címen
érhető el.

A tervezett bővítések (hordozható mód, modulrendszer, ellenőrzött önfejlesztés):
[technologiai-specifikacio.md](technologiai-specifikacio.md) és [ROADMAP.md](ROADMAP.md).

```mermaid
flowchart LR
    subgraph Be["Bemenet"]
        UI[Böngészős felület<br/>PWA, telefon Tailscale-en]
        HANG[Hang<br/>whisper.cpp / Piper]
        TG[Telegram<br/>zárt parancskészlet]
    end
    subgraph Mag["Mag (app/alfred)"]
        R[Útválasztó<br/>parancs → szabály → modell → visszakérdezés]
        K[Jóváhagyó kapu<br/>1 önálló · 2 értesít · 3 jóváhagy]
        A[Ügynökök<br/>legfeljebb 15 eszköz/ügynök]
        T[Eszközök<br/>read · write · external · destructive]
        BUS[Eseménysín]
    end
    subgraph Adat["A gépen"]
        DB[(SQLite<br/>napló append-only)]
        KB[(Tudástár, Kiwix)]
        LLM[Ollama<br/>qwen3:4b / 8b]
    end
    UI --> R
    HANG --> R
    TG -->|csak parancs| A
    R --> A --> K --> T
    T --> DB
    T --> KB
    A --> LLM
    T --> BUS --> UI
```

## Egy kérés útja

1. **Útválasztás** (`router.py` és `router_w*.py`). Sorrendben ezek próbálják:
   - parancs;
   - magyar szabály;
   - modelles útválasztó;
   - visszakérdezés.

   A kód dönt elsőként, a modell csak akkor jut szóhoz, ha egy szabály sem illik a kérésre.
2. **Ügynök és eszköz** (`roster.py`, `registry.py`, `tools.py`). Az útvonal egy eszközt nevez meg. Minden eszköz egy
   ügynökhöz tartozik, és ügynökönként legfeljebb 15 eszköz lehet. A teljes, generált lista:
   [ugynokok.md](ugynokok.md).
3. **Jóváhagyó kapu** (`core.py`, `permissions.py`).
   - Az olvasó eszköz magától fut. Az író eszköz fut, és értesít.
   - A külső, a pusztító és a pénzügyi eszközhöz mindig egyszer használható jóváhagyás kell.
   - Hangból és Telegramról pusztító művelet soha nem fut.
   - A teljes mátrix: [PERMISSIONS.md](PERMISSIONS.md).
4. **Idegen tartalom.** Az `untrusted_output` jelölésű eszközök kimenete idegen tartalom: levél, web, hírek,
   MCP-válasz. Az ezt olvasó modellhívásnak nincs eszköze. Ilyen tartalom után az írás jóváhagyást kér.
5. **Napló.** Minden kérés nyomvonala, eszközhívása és jóváhagyása az append-only naplóba kerül. Visszanézni a
   `trace.list` eszközzel vagy a Gép és ügynökök területen lehet.

## Modellek

A `modelroute.py` a feladat típusa szerint választ modellt:

| Osztály | Modell | Mire |
|---|---|---|
| gyors | qwen3:4b | útválasztás, rövid válasz |
| normál | qwen3:4b | beszélgetés, átfogalmazás, összefoglaló |
| nagy | qwen3:8b | kutatás, kód – csak ha elég a szabad memória |
| beágyazó | nomic-embed-text | szemantikus keresés |

Külső AI-t (Oracle) csak kifejezett kérésre használ, és pénzügyi adatot soha nem küld neki.

## Felület

- A `web.py` a helyi HTTP-szerver.
  - Védelem: token, Host- és Origin-ellenőrzés.
  - Az olvasás módban tiltott, nem olvasó POST 409-et ad.
- A `webui.py` és az `ui*.py` modulok JS és CSS szövegeket adnak, ezek a `/*@@EXT_CSS@@*/` és `/*@@EXT_JS@@*/`
  jelölőknél fűződnek össze.
  - A felület vanilla JS, `h()` segéddel; CDN-t nem használ.
  - Külső szöveg csak `textContent`-tel kerül ki.

## Windows-oldal

| Fájl | Szerep |
|---|---|
| `menu.cmd` | telepítő- és indítómenü (modellek, hang, tudástár, telepítő) |
| `alfred-win.ps1` | Python, Ollama és függőségek telepítése; az Alfréd indítása |
| `alfred-tray.ps1`, `inditas-alfred.vbs` | tálcaikon, háttér mód, automatikus indítás |
| `frissito/` | ellenőrzött frissítés: sha256, tesztfutás az új csomagon, csere, visszaállás |
| `installer/` | Inno Setup-telepítő és pendrive-ről telepítés |

Ezek szándékosan a gyökérben maradnak. A telepített gépen az asztali parancsikonok, a frissítő és a telepítő erre a
helyre hivatkoznak.

## Tárolás

- **SQLite.** Naptár, teendők, jegyzetek, ügyfelek, beszerzés, napló.
  - Az érzékeny mezők AES-256-GCM-mel titkosíthatók, a kulcsot a Windows DPAPI védi.
  - A sémaváltások mentéssel és visszagörgetéssel járó migrációk.
- **A repóba soha nem kerül:** adatbázis, token, jelszó, PIN, személyes adat. Ezt a `secretscan.py` minden
  feltöltéskor és kiadás előtt ellenőrzi.
