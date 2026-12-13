# UI-80 F0 – kiinduló állapot (7.0, a `ui-80` ág eleje)

A [UI/UX-terv](../../terv/8.0-ui-ux-terv.md) F0 fázisa (#86): a mostani felület rögzítése, hogy a későbbi fázisokat ehhez mérjük.
Minden kép **mintaadattal** készült (tesztkörnyezet, mockolt időjárás és MNB, „Minta…” hírek) – nem valós adat.

## Képek

17 menüből elérhető nézet × 1280×800 és 390×844 × világos és sötét téma = 68 kép (`<nézet>-<szélesség>-<téma>.jpg`),
plusz a főoldal teljes hossza telefonon (`home-390-light-teljes.jpg`, `home-390-dark-teljes.jpg`).
A menüből rejtett nézetek (planner, team, world, hud, universe, boot) fülként vagy témaként érhetők el, ezekről nincs külön kép.

## Mérés: színek és betűk

Szkript: [docs/terv/ui80-meres.py](../../terv/ui80-meres.py), eredmény: [meres.txt](meres.txt).

- **226** különböző hex szín és **130** különböző `rgb()/rgba()` érték 17 fájlban.
- **7** betűcsalád: Segoe UI Variable Display, Inter, system-ui, Instrument Serif, Rajdhani, Outfit, ui-monospace.
- A legtöbb szín a `webui.py`-ban (88), az `uiuniverse.py`-ban (43) és az `uiw63.py`-ban (40) van.

## Mérés: oldalhossz (scrollHeight, px, világos téma)

| nézet | 390 px | 1280 px |
|---|---:|---:|
| settings | 34692 | 18464 |
| tools | 9476 | 4123 |
| agents | 9096 | 3309 |
| home | 4830 | 2348 |
| kb | 2740 | 2105 |
| news | 1838 | 1085 |
| calendar | 1512 | 1208 |
| tasks | 1411 | 800 |
| brief | 1161 | 843 |
| buy | 954 | 800 |
| chat | 900 | 800 |
| rad | 844 | 800 |
| notes | 844 | 800 |
| reports | 844 | 800 |
| kiosk | 844 | 800 |
| mem | 844 | 800 |
| inbox | 844 | 800 |

Vízszintes túlcsordulás egyik nézetben sincs (scrollWidth = szélesség). Teljes táblázat: [meretek.tsv](meretek.tsv).

## Ami a képeken látszik (az F1–F7 bemenete)

- Telefonon a **Beállítások ~34 700 px**, az Eszköztár ~9 500 px, az Ügynökök ~9 100 px, a Főoldal ~4 800 px hosszú.
- Telefonon a csevegés beviteli mezőjét részben eltakarja az alsó sáv mikrofongombja.
- A főoldal több stílust kever: zöld üvegkártyák az Alap témán, de más kártyaforma a hírekben és az ügynököknél.
- Ellentmondó számok a főoldalon: „Ma 5 tételből 0 kész” és „Van lejárt teendőd”, mellette „Nincs rád váró döntés”.
