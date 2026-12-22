# Dokumentáció

| Fájl | Miről szól |
|---|---|
| [csapat/](csapat/build.py) | **csapatkézikönyv PDF** (összefoglaló, marketing, DevOps, frontend, backend; generált: `python docs/csapat/build.py` + `node docs/csapat/render.js` → `docs/csapat/ki/`) |
| [kezikonyv.md](kezikonyv.md) | **felhasználói kézikönyv** (generált: `python -m alfred.kezikonyv ../docs/kezikonyv.md`) |
| [telepites.md](telepites.md) | telepítési útmutató: pendrive, zip, hordozható |
| [hibaelharitas.md](hibaelharitas.md) | hibaelhárítás |
| [ROADMAP.md](ROADMAP.md) | **útiterv a mesterprompt céljáig**: a 14 alapelv állapota, hiányok, szakaszok, döntések |
| [FEJLESZTESI-TERV.md](FEJLESZTESI-TERV.md) | **az élő fejlesztési terv**: szakaszok, munkacsomagok, kész-kritériumok |
| [technologiai-specifikacio.md](technologiai-specifikacio.md) | architektúra, technológia, könyvtárszerkezet, adathelyek, telepítés, modul- és önfejlesztési terv |
| [architektura.md](architektura.md) | felépítés: egy kérés útja, jóváhagyó kapu, modellek, felület, tárolás |
| [ugynokok.md](ugynokok.md) | mind a 31 ügynök és az összes eszköz kockázati szinttel (generált) |
| [PERMISSIONS.md](PERMISSIONS.md) | jogosultság-mátrix: melyik eszköz önálló, értesít vagy jóváhagyást kér |
| [DONTESEK.md](DONTESEK.md) | döntésnapló: mit, miért, mit vetettünk el, mérések |
| [VALTOZASOK.md](VALTOZASOK.md) | verziók és fő tartalmuk |
| [arculat/README.md](arculat/README.md) | a medve-logó: öt változat, melyik fájl hova (ICO, PNG, SVG, manifest, ASCII) |
| [terv/mesterprompt.md](terv/mesterprompt.md) | a mesterprompt szó szerint: a hosszú távú cél és a 14 alapelv |
| [terv/7.0-terv.md](terv/7.0-terv.md) | a következő nagy verzió terve: csempés Dashboard, új ügynökök, integrációk |
| [terv/6.2-nyitott-teruletek.md](terv/6.2-nyitott-teruletek.md) | állapotfelmérés a 6.1 után: nyitott területek, Windowson ki nem próbált részek, döntések |
| [terv/6.0-terv.md](terv/6.0-terv.md) | a 6.0 terve (öt AI-rendszer), archív |
| [terv/W13-TERV.txt](terv/W13-TERV.txt) | a 4.1 terve, archív |
| [tudastar.md](tudastar.md) | **tudástár**: beküldött képek/videók elemzése három részre bontva – [frontend](frontend-tudastar/README.md) (felületi minták, `M-…` kódok), [backend](backend-tudastar/README.md) (funkcióötletek), [egyéb](egyeb-tudastar/README.md) |
| `kepek/` | a README és a tervek képei |

A `docs/` mappa nem kerül a kiadási zipbe (`.gitattributes`). A felhasználói jegyzetek a gyökérben vannak:
`OLVASD-EL.txt` és `TESZTKARTYA.txt`.

Az `ugynokok.md` és a `PERMISSIONS.md` a kódból készül, ezért kézzel ne szerkeszd őket. Frissítés:

```
cd app
python -m alfred.docgen ../docs/ugynokok.md
python -m alfred --jogosultsagok ../docs/PERMISSIONS.md
```
