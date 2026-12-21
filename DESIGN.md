# DESIGN.md – Alfréd felülete (rövid, gépnek szóló összefoglaló)

> **Felületi munka előtt olvasd el** (Steve-feladat `felulet` címkével, bármely `ui*.py` / `webui.py` változás).
> Ez összefoglaló, nem új szabály: a részletek forrása a [docs/marka.md](docs/marka.md) (márkakönyv),
> az `app/alfred/ui80_tokens.py` (tokenek, 20 téma), az `app/alfred/ui_ds.py` (komponensek) és a
> [docs/terv/8.0-ui-ux-terv.md](docs/terv/8.0-ui-ux-terv.md). Ha eltérés van, a forrás az irányadó – és javítsd ezt a fájlt.
> A lenti táblázatok értékeit a `tests/test_design_md.py` összeveti a tokenfájllal.

## 1. Élő előnézet

Nem kell külön `preview.html`: a **Dizájnrendszer** mintaoldal (Gép és ügynökök › Megjelenítés › Dizájnrendszer,
`ui_ds.py`) minden komponenst az aktuális témában mutat. Felületi változás után ezt és az érintett nézetet nézd meg
390×844 és 1280×800 méretben (CLAUDE.md).

## 2. Tokenek – csak ezeket használd

Beégetett szín, méret, térköz nincs; minden `var(--…)`. Kivétel csak `/* ILLUSZTRÁCIÓ: … */` blokkban.

### Betűméret

| Token | Érték | Szerep |
|---|---|---|
| `--fs-xs` | 12px | címke, jelvény (ennél kisebb szöveg nincs) |
| `--fs-s` | 13px | másodlagos szöveg |
| `--fs-m` | 14px | törzs, gomb |
| `--fs-l` | 16px | kártyacím |
| `--fs-xl` | 20px | szakaszcím |
| `--fs-2xl` | 24px | oldalcím |
| `--fs-3xl` | 30px | fő érték csempén |
| `--fs-4xl` | 40px | kiemelt szám, HUD |

Sormagasság: `--lh` (1.45). Félkövér csak címre és fő értékre.

### Térköz (4 px-es rács)

| Token | Érték |
|---|---|
| `--s1` | 4px |
| `--s2` | 8px |
| `--s3` | 12px |
| `--s4` | 16px |
| `--s5` | 24px |
| `--s6` | 32px |
| `--s7` | 40px |

### Érintés, mozgás

| Token | Érték | Szabály |
|---|---|---|
| `--target` | 44px | minden kattintható elem legalább ekkora (min-height és min-width) |
| `--t-in` | 250ms | belépés |
| `--t-out` | 200ms | kilépés |
| `--t-press` | 120ms | lenyomás |
| `--ease-out` | cubic-bezier(0.23,1,0.32,1) | minden UI-mozgás görbéje |

`prefers-reduced-motion` esetén minden mozgás 1 ms; soha nem `scale(0)`-ból.

### Szín

Témából jön (`THEMES`); a nézet csak szerepnevet használ: `--bg` háttér · `--surf`/`--surf2` kártya ·
`--ink` szöveg · `--dim` másodlagos · `--line` vonal · `--acc` kiemelés (képernyőnként egy elsődleges gomb) ·
`--ok` KÉSZ · `--warn` KORLÁTOZVA · `--crit` hiba és romboló művelet. 60-30-10 arány, kontraszt ≥ 4,5:1,
állapotot soha nem csak szín jelez. Alapértelmezett téma: rendszer szerint (Mica világos / Grafit menta sötét).

## 3. Komponensek (`ui_ds.py`)

`.ds-btn` (`.p` elsődleges · `.s` másodlagos · `.q` csendes · `.d` romboló) · `.ds-card` · `.ds-tile` (`data-state`:
ok / limited / sleep / error / stale) · `.ds-badge` · `.ds-list` · `.ds-field` · `.ds-dlg` · `.ds-toast` · `.ds-skel` · `.ds-grid`.
Új felület ezekből épül; új komponens előbb a mintaoldalra kerül.

## 4. Kódszabályok

- DOM csak a `h(tag, attrs, ...kids)` segéddel; külső szöveg `textContent`-tel (a `h()` szöveggyereke ilyen), **innerHTML nincs**.
- Külső link csak `https`. CDN, Google Fonts, külső ikon- vagy JS-könyvtár nincs; betűk az `app/alfred/fonts`-ból.
- Ikon: `ICONS80` (24×24, 1,75-ös vonal, `currentColor`), ikon mellett felirat, önálló ikongombon `aria-label`.
- Állapotszavak: **KÉSZ · KORLÁTOZVA · ALSZIK · HIBA · DOLGOZIK · SZÜNETEL · ELAVULT**; amit nem mértünk: „nincs adat”.
- Szöveg: Alfréd-stílus (tegezés, először a válasz, töltelék nélkül) – docs/marka.md 3. szakasz.

## 5. Tiltólista

- Gomb vagy kattintható elem 44 px alatt.
- Új térköz, ami nem `--s*` token (4-gyel nem osztható érték).
- 12 px alatti szöveg.
- Kitalált, minta- vagy helykitöltő adat az éles felületen (a mintaoldalon „Minta” felirattal szabad).
- Második kiemelőszínű (elsődleges) gomb ugyanazon a képernyőn.
- Piros nem hibára vagy nem romboló műveletre.
- Romboló vagy küldő gomb jóváhagyás nélkül; hangból vagy Telegramról ilyen művelet.

Ismert adósság (mérve 2026-12-21, main): 10 helyen `min-height` 44 px alatt; a `ui80_*.py` + `ui_ds.py` 250 px-es
térközértékéből 138 nem osztható 4-gyel. Új kód ne növelje; javítás a 8.0-s terv fázisai szerint.

## 6. Minták

Kipróbálásra váró felületi ötletek `M-` kóddal: [docs/frontend-tudastar/README.md](docs/frontend-tudastar/README.md)
(a `tudastar-2026-12-20` ágon). Mintát csak jóváhagyott tervfázisban építs be.
