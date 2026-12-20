# Telepítési útmutató

Három út van; mindegyiknél az adatok a programon kívül maradnak, így frissítés és visszalépés nem nyúl hozzájuk.
Utána: Gép és ügynökök → Beállítások → **Üzembe helyezés** kártya mutatja, mi hiányzik még. Részletes kézikönyv:
[kezikonyv.md](kezikonyv.md) · hibák: [hibaelharitas.md](hibaelharitas.md).

| Út | Mikor | Program helye | Adatok helye |
|---|---|---|---|
| A) Pendrive, telepítővel | új gép, a legegyszerűbb | a felhasználó mappája | `%LOCALAPPDATA%\Alfred` |
| B) Zip | ha nincs telepítő, vagy fejlesztői gép | `C:\Alfred` | `%LOCALAPPDATA%\Alfred` |
| C) Hordozható | idegen gépen, telepítés nélkül | a pendrive / SSD | a meghajtó `Alfred\data` mappája |

Követelmény: Windows 11, kb. 15 GB szabad hely (modellekkel), internet az első telepítéshez (Python, Ollama, modell).
Rendszergazdai jog nem kell.

## A) Telepítés pendrive-ról (Setup.exe)

**A pendrive előkészítése** (egy már működő gépen):

1. `menu.cmd → S` – elkészíti az `Alfred-Setup-*.exe` telepítőt és a `.sha256` fájlt (az Inno Setupot szükség
   esetén, rákérdezés után a winget telepíti).
2. Megkérdezi a pendrive betűjelét: oda, az `Alfred` mappába másolja a telepítőt, a `.sha256`-ot, az
   `ellenorzes.cmd`-t és a leírást, majd **visszaolvasva ellenőrzi** a hash-t.
3. Rákérdez, másolja-e a helyi Ollama-modelleket is (`ollama-modellek` mappa) – így az új gépen nem kell letölteni.
4. Opcionális: titkosított adatmentés – Alfrédben: `ments a pendrive-ra` (a pendrive gyökerében legyen egy
   `ALFRED-MENTES.txt` fájl; a mentés `AlfredMentes` mappába kerül, jelszóval, AES-256-GCM).

**Az új gépen:**

1. Dugd be a pendrive-ot, nyisd meg az `Alfred` mappát, indítsd: `ellenorzes.cmd`.
   - Ellenőrzi a telepítő SHA-256 összegét, és **csak egyezés esetén** indítja.
   - Ha van `ollama-modellek` mappa, bemásolja a modelleket (meglévő fájlt nem ír felül).
2. A telepítő a felhasználói mappába telepít, és létrehozza az asztali ikonokat.
3. Ollama: ha még nincs a gépen, telepítsd az ollama.com oldalról.
4. Első indítás: `menu.cmd → A` (Python, Ollama, modell, iGPU, első kérdés és telepítés utáni ellenőrzés egy lépésben).
5. Adatok visszatöltése (ha hoztál mentést): `menu.cmd → R`, a mentési jelszóval. Ha a mezőtitkosítás be volt
   kapcsolva: `python -m alfred --helyreallitas KÓD` (a kódot a bekapcsoláskor kaptad, az Alfréd nem tárolja).

## B) Telepítés zipből

1. Töltsd le a kiadásból: `alfred-win-X.XX.zip` és `alfred-win-X.XX.zip.sha256`.
2. Ellenőrizd (cmd, a Letöltések mappában): `certutil -hashfile alfred-win-X.XX.zip SHA256` – egyezzen a `.sha256`
   fájl első szavával. Ha nem egyezik, ne telepítsd.
3. Csomagold ki ide: `C:\Alfred` (a mappában közvetlenül legyen a `menu.cmd`).
4. `C:\Alfred\menu.cmd → A` (első indítás egy lépésben).
5. Lépésről lépésre, nyomtatható formában: a csomag gyökerében az `UZEMBE-HELYEZES.txt`.

## C) Hordozható változat (pendrive / külső SSD)

1. Csomagold ki a zipet a meghajtó `Alfred` mappájába.
2. Indítás: `Alfred-hordozhato.cmd` – létrehozza a `hordozhato.flag` jelzőt; ettől minden adat a meghajtóra kerül
   (`Alfred\data`, modellek: `Alfred\modellek`), a gép `%LOCALAPPDATA%`-jába semmi nem íródik.
3. A meghajtót csak az Alfréd bezárása után húzd ki (tálca → Kilépés).

## Utána: beállítás

A **Üzembe helyezés** kártya (Beállítások, a Gépház tetején) sorai: első indítási varázsló, telepítés utáni
ellenőrzés, mentés 7 napon belül (ez a három az **alap**), majd telefon, Telegram, levelezés, naptár, időjárás,
zene- és számlamappa, cégadatok, hang (`menu.cmd → 9`), figyelők jóváhagyása, webkeresés kulcsa.
Parancssorból ugyanez: `cd C:\Alfred\app` → `python -m alfred.uzembe`.

## Frissítés és visszalépés

- Zip és `.sha256` a Letöltésekbe → `C:\Alfred\frissites.cmd`. A frissítő ellenőrzi a hash-t, kibontja, lefuttatja a
  teszteket, és **csak zöld eredménynél** vált; különben a régi verzió marad.
- Visszalépés az előző verzióra: `frissites.cmd -Vissza`.
- Ha a Gépház új kiadást jelez, a telepítést akkor is te indítod (Rád vár → Frissítések telepítése).

## Eltávolítás

`menu.cmd → X`: parancsikonok és indítási bejegyzések törlése. Az adatokat csak külön megerősítéssel törli.
