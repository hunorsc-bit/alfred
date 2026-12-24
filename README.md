# Alfréd

Magyar asszisztens, amely a saját gépeden fut (Lenovo Legion Go, Windows 11), és az iPhone-odról is eléred.
Ez az új Alfréd: 2026. december 24-én üres lappal indult, a régi kódból semmit nem vett át. A régi az [archive](archive/) mappában van.

**Állapot: 0. szakasz, 0.1.0.** A tesztek lefutnak, de a Legion Gón és az iPhone-on még nincs kipróbálva. Amit ott meg kell nézni: [TESZTKARTYA.md](TESZTKARTYA.md).

## Mit tud most

- Teendőket vesz fel, listáz, lezár, töröl és visszahoz, magyar mondatból vagy gombbal.
- Kérdésre válaszol: alapból a gépen futó modellel (Ollama), nehezebb feladatnál a Claude-dal.
- Törlés előtt jóváhagyást kér. Az engedély egyszer használható, és 15 perc múlva lejár.
- Mielőtt bármi a Claude-hoz menne, kitakarja az összegeket, jelszavakat, számlaszámokat, azonosítókat, telefonszámokat, címeket és a megadott neveket. Az Állapot oldalon látod, mi ment ki.
- Naponta ment, és minden mentést azonnal próbaképpen vissza is tölt.
- Bejelentkezéskor elindul, összeomlás után újraindul.
- A HUD valós adatból rajzol: processzor, memória, tárhely, akku, a mai műveletek, ki válaszolt és mennyi idő alatt, napló.

Még nem tud: Gmail, naptár, emlékeztető, hang, fájlok és keresés. Ezek a következő szakaszok.

## Telepítés Windowson

1. Töltsd le ezt az ágat ZIP-ben, és csomagold ki.
2. Indítsd el a `telepites.cmd` fájlt. Rendszergazdai jog nem kell; minden letöltés előtt kérdez.
3. A megnyíló böngészőben adj meg egy PIN-t.
4. iPhone: nyisd meg a telepítő által kiírt `https://….ts.net` címet a Safariban, lépj be, majd Megosztás, Főképernyőhöz adás.

Eltávolítás: `eltavolitas.cmd`. Az adataid megmaradnak (`%LOCALAPPDATA%\AlfredMag`).

## Parancsok

| Parancs | Mit tesz |
| --- | --- |
| `python -m alfred --megnyit` | elindítja, és megnyitja a felületet |
| `python -m alfred --allapot` | kiírja, mi működik és mi nem |
| `python -m alfred --mentes` | mentést készít |
| `python -m alfred --visszatolt FÁJL` | visszatölt egy mentést (leállított Alfréd mellett) |
| `python -m alfred --uj-pin` | törli az elfelejtett PIN-t |
| `python -m alfred --leallit` | leállítja |
| `python -m alfred --meres qwen3.5:4b qwen3:4b` | összeméri a helyi modelleket 20 magyar kérdésen |

## Felépítés

Python 3.11+, külső csomag nélkül. Egy üzenet útja: `szerver` → `mag` → `ertelmezo` → `kapu` → `eszkozok`, vagy ha nem parancs: `agy`.

| Fájl | Feladat |
| --- | --- |
| `alfred/mag.py` | üzenet be, válasz ki; karbantartás |
| `alfred/ertelmezo.py` | magyar mondatból művelet, egyetlen szabálytáblában |
| `alfred/kapu.py` | mi futhat le, mi vár rád, mi tilos |
| `alfred/eszkozok.py` | a műveletek |
| `alfred/agy.py` | Ollama és Claude |
| `alfred/szuro.py` | kitakarás, mielőtt szöveg kimenne |
| `alfred/tar.py` | SQLite-adattár, láncolt napló |
| `alfred/merok.py` | a gép mérői a HUD-hoz |
| `alfred/mentes.py` | mentés, próba-visszatöltés |
| `alfred/szerver.py`, `alfred/felulet/` | belépés és felület (`muszer.js`: a HUD középső műszere) |

Tesztek: `python -m unittest discover -s tesztek -t .`

Betűtípus: Barlow (SIL Open Font License, `alfred/felulet/barlow-licenc.txt`).
