# Alfréd

Magyar asszisztens, amely a saját gépeden fut (Lenovo Legion Go, Windows 11), és az iPhone-odról is eléred.
Ez az új Alfréd: 2026. december 24-én üres lappal indult, a régi kódból semmit nem vett át. A régi az [archive](archive/) mappában van.

**Állapot: 0.2.0. A 0. (alap) és az 1. (napi szervezés) szakasz kódja kész.** Az automatikus tesztek lefutnak Windowson is, de a Legion Gón, az iPhone-on, valódi Gmaillel, iClouddal, Ollamával és Claude-fiókkal még nincs kipróbálva. Amit ott meg kell nézni: [TESZTKARTYA.md](TESZTKARTYA.md).

## Mit tud most

- **HUD:** valós adatból rajzol: processzor, memória, tárhely, akku, a mai események és műveletek, ki válaszolt és mennyi idő alatt, napló.
- **Ma:** napirend az iPhone naptárából, emlékeztetők, teendők, olvasatlan személyes levelek, esti napzáró. Reggel 8-kor és délután 5-kor magától is összefoglal; az időpontok átírhatók.
- **Emlékeztető** magyar mondatból: „emlékeztess holnap 9-kor: üveges visszahívása”. Ha az Adminban bekapcsolod, az iPhone naptárába is beírja, riasztással, így akkor is szól, ha a gép alszik.
- **Levelek:** az olvasatlanok, a személyesek elöl. Választ fogalmaz, küldeni csak a jóváhagyásoddal küld. Olvasáskor semmit nem jelöl olvasottnak.
- **Admin:** összekapcsolt fiókok, API-kulcsok, helyi modell, belépett eszközök, védett nevek, napló.
- **Két agy:** alapból a gépen futó modell (Ollama), nehezebb feladatnál a Claude.
- Mielőtt bármi a Claude-hoz menne, kitakarja az összegeket, jelszavakat, számlaszámokat, azonosítókat, telefonszámokat, címeket és a megadott neveket. Az Admin fülön látod, mi ment ki.
- **Mentés** naponta, azonnali próba-visszatöltéssel. A jelszavak és kulcsok nem kerülnek bele.

Még nem tud: hang, fájlok és keresés, weboldalak, cég és marketing. Ezek a következő szakaszok.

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
| `alfred/napi.py` | emlékeztető, napirend, reggeli lap, napzáró, levélküldés |
| `alfred/idopont.py` | magyar időpont a mondatból |
| `alfred/naptar.py`, `alfred/ics.py` | iCloud-naptár, naptárfájlok |
| `alfred/posta.py` | Gmail |
| `alfred/titok.py` | jelszavak és kulcsok, a Windows titkosításával |
| `alfred/merok.py` | a gép mérői a HUD-hoz |
| `alfred/mentes.py` | mentés, próba-visszatöltés |
| `alfred/szerver.py`, `alfred/felulet/` | belépés és felület (`muszer.js`: a HUD középső műszere) |

Tesztek: `python -m unittest discover -s tesztek -t .`

Betűtípus: Barlow (SIL Open Font License, `alfred/felulet/barlow-licenc.txt`).
