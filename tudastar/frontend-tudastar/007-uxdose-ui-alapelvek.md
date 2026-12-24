# 007 – „Good UI = Effortless Experience” – 5 mobil UI-alapelv (TikTok @ux_dose, Marcin G. / @ui.martin)

- **Forrás:** TikTok képes karusszel, 6 kép. Feltöltve: 2026-12-20.
- **Állapot:** vizsgálandó – ez nem stílusötlet, hanem **ellenőrző lista**, számokkal.
- Minden lap „Wrong / Good” párral mutatja ugyanazt a mobilképernyőt.

## Az öt alapelv és a számok

| Alapelv | Rossz | Jó | Alfrédban |
|---|---|---|---|
| **Olvashatóság** | cím 16, mezőcímke 8, mezőszöveg és gomb 10, szakaszcím 14, listaelem 10 px | cím **24**, címke **12**, mezőszöveg **14**, gomb 14, szakaszcím **20**, listaelem **14** px | Tokenek: `--fs-xs 12 · s 13 · m 14 · l 16 · xl 20 · 2xl 24` – a skála rendben; ellenőrizni kell, hogy **mobilon a 12-es csak címke** legyen, folyó szöveg ne |
| **Térköz** | elemek között 4, szakaszok között 12 px | elem és címe között **12**, szakaszok között **24** px – kettős ritmus | Javaslat: két térköz-token, `--gap-in: 12px` és `--gap-sec: 24px`, és csak ezek |
| **Kontraszt** | fehér felirat közvetlenül a fotón | fotó alján **sötét színátmenet**, rajta a felirat | Hírek (`uinews63.py`), hírtérkép: képes kártyáknál alsó átmenet kötelező |
| **Koppintási felület** | 24 × 24 pt ikon | legalább **44 × 44 pt** | Van `--target: 44px` token, **de 39 helyen kisebb a `min-height`** (28–43 px), pl. `.n80-chip` 28, `.n63seg button` 32, `.m80-bar button` 40, `.d80-pri` 40 px – lásd lent |
| **Navigáció** | alsó sáv csak ikonokkal | **ikon + felirat**, az aktív színes | Ellenőrizni a telefonos alsó sávot (`ui80_nav.py`): minden ikonnak legyen felirata |

## Konkrét lelet a kódban (2026-12-20, `main`)
A `--target:44px` token létezik (`ui80_tokens.py`), de a `min-height` 39 helyen 44 px alatti. Nem mind hiba
(lehet, hogy egy kisebb elem nagyobb kattintható területen ül), ezért **átnézendő**, nem automatikusan javítandó:

- `ui80_nav.py`: `.n80-i` 34, `.n80-t` 32, `#nav80sub button` 40, `#b-back` 40, `.n80-chip` 28
- `ui80_home.py`: `.d80-pri` 40, `.d80-link` 40
- `ui80_modes.py`: `.m80-bar button` 40, `.m80-pill` 40
- `uinews63.py`: `.n63seg button` 32, `.n63cat` 32
- `uim2.py` `.m2-perm` 32 · `uiw61.py` `#pair63 button` 36 · `uiw70.py` 34–36 · `uiw11b.py` 32 · `uiw13.py` select 40

Javaslat: az `a11y/axe.js` ellenőrzésébe egy szabály, ami telefonméretben (390 px) jelzi a 44 px-nél kisebb
kattintható elemeket.

## Mintakódok
- **M-OLVASHATO** – mobil betűméret-szabály: 24 / 20 / 14 / 12, a 12 csak címke.
- **M-RITMUS** – kettős térköz: 12 elemen belül, 24 szakaszok között.
- **M-KEPATMENET** – fotón lévő szöveg alá sötét színátmenet.
- **M-44** – minden koppintható elem legalább 44 × 44.
- **M-IKONFELIRAT** – navigációs ikon mindig felirattal.

## A lapok formája
Világos, halvány pöttyös háttér, nagy fekete cím, szürke magyarázat, piros „Wrong” és zöld „Good” pirula, a két
telefon egymás mellett, méretnyilakkal. Alfréd saját dokumentációjához (pl. `docs/hasznalhatosagi-teszt.md`) jó
forma: előtte / utána képpár méretekkel.
