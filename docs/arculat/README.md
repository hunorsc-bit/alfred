# Arculat – a medve-logó

A név **Alfréd** marad; a medve csak a logó. Fekete-fehér, minimalista jel, amely 16×16 pixelen is felismerhető.
A forrás a felhasználó által adott kép: [forras-logo.png](forras-logo.png). Minden fájl a
`app/alfred/brand/` mappában van; a felület a `/brand/<fájl>` címen, belépés nélkül éri el (csak ennek a mappának
a `.svg`, `.png` és `.ico` fájljait).

![Áttekintés: öt változat, világos és sötét felület, kis méretek, telefon, betöltőképernyő](attekintes.png)

## Melyik fájl hova

| Felhasználás | Fájl | Formátum |
|---|---|---|
| Windows alkalmazás és parancsikon | `alfred.ico`, `alfred-frissites.ico` (a csomag gyökerében) | ICO: 16, 20, 24, 32, 40, 48, 64, 128, 256 |
| Windows tálca (állapotonként) | `talca-kesz`, `talca-dolgozik`, `talca-jovahagyasra-var`, `talca-riasztas`, `talca-nem-fut` | ICO (16–48) és PNG (32) |
| Böngésző favicon | `favicon-16.png`, `favicon-32.png`, `favicon.ico` | PNG, ICO (16, 32, 48) |
| Webalkalmazás | `ikon.svg` (fekete korong, fehér rajz), `logo.svg` | SVG |
| Android ikon | `ikon-192.png`, `ikon-512.png`, `ikon-maskable-512.png` | PNG |
| iPhone kezdőképernyő | `apple-touch-icon.png` | PNG 180×180 |
| PWA (telepíthető webapp) | `/manifest.webmanifest` (a `webui.py`-ban) | Webmanifest |
| Betöltőképernyő | `betolto-sotet.svg/.png`, `betolto-vilagos.svg/.png` | SVG, PNG 1600×1000 |
| Ügynökök és modulok | `ugynok.svg` (a jel körben), `jel.svg` | SVG, `currentColor` |
| Sötét felület | `logo-feher.svg`, `logo-feher-1024.png` | fehér logó |
| Világos felület | `logo-fekete.svg`, `logo-fekete-1024.png` | fekete logó |
| Konzol indulóképernyő | `ascii.txt` (40 oszlop), `ascii-emblema.txt` (64 oszlop) | ASCII-art, csak ASCII-karakter |
| Terminál, monokróm | `jel.svg`, `jel-feher.svg`, `ascii.txt` | monokróm |

**Kis méret szabálya:** 32 px-ig a tömör sziluett (Bold Silhouette) kerül fekete korongba – a teljes embléma
ekkora méretben elmosódik. 40 px-től a teljes embléma negatívja (Negative Space) látszik. Így világos és sötét
tálcán, asztalon és böngészőfülön is olvasható.

**Tálca-állapot:** a jel mindig ugyanaz; az állapotot egy kis pont jelzi a jobb alsó sarokban
(kék: dolgozik, borostyán: jóváhagyásra vár, piros: riasztás), a „nem fut” szürke. Ha egy ikonfájl hiányzik,
a tálca a régi, rajzolt ikonra vált vissza.

## Az öt változat

| # | Név | Fájl | Mire |
|---|---|---|---|
| 1 | Classic Outline | `valtozat-1-classic-outline.svg` | vékony vonalas jel, nyomtatás, vízjel |
| 2 | Bold Silhouette | `valtozat-2-bold-silhouette.svg` | kis méretek (16–32 px) |
| 3 | Circular Emblem | `valtozat-3-circular-emblem.svg` | **a végleges logó** (az eredeti rajz) |
| 4 | Negative Space | `valtozat-4-negative-space.svg` | alkalmazásikon, telefon, PWA |
| 5 | Minimal Tech | `valtozat-5-minimal-tech.svg` | geometrikus vonalas változat (vázlat) |

Az 1., 2. és 5. változat az eredeti rajzból automatikusan készült (körvonal, sziluett, sokszögesítés),
a fület és a szemet a rajzból vettük át. A Minimal Tech vázlat: ha végleges kell belőle, érdemes kézzel megrajzolni.

## Hogyan készült

- Vektorizálás: a forrás alfa-csatornájából, egyszeri kézi lépésként a `potrace` algoritmussal (a GPL-es eszköz
  nem része a repónak, csak a kész SVG).
- Raszterek (PNG, ICO): a nagy felbontású maszkból, Pillow-val, méretenként külön rajzolva (nem egy nagy kép
  kicsinyítése). A betöltőképernyő PNG-jén az Inter betűtípus (SIL OFL) szerepel.
- Az SVG-kben nincs szkript, külső hivatkozás vagy beágyazott kép (teszt: `tests/test_brand70.py`).
