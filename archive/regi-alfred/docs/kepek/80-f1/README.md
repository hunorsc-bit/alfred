# UI-80 F1 – design tokenek és 10 téma

Terv: [8.0-ui-ux-terv.md](../../terv/8.0-ui-ux-terv.md) F1 (#87). Kód: `app/alfred/ui80_tokens.py`, teszt: `app/tests/test_ui80_tokens.py`.
A képek mintaadattal készültek (tesztkörnyezet), nem valós adat.

- `home-<téma>-1280.jpg`, `home-<téma>-390.jpg` – a főoldal mind a 10 témában, mindkét méretben.
- `tasks-<téma>-1280.jpg` – a Teendők oldal témánként (a kiemelőszínű csempén a téma saját szövegszíne).
- `settings-mica-*.jpg`, `settings-orchideauveg-*.jpg` – a témaválasztó a Gépház › Megjelenés alatt.

**Mi változott:** a téma a választóra kattintva újratöltés nélkül vált. Alapból a rendszert követi (A4): világos rendszernél
Mica, sötétnél Grafit menta. A régi színváltozók (`--card`, `--soft`, `--accSoft`, `--acc2`, `--dark`) a tokenekre
mutatnak, a régi sötét szabályok a `data-mode=dark` jelzőhöz kötődnek. 11 betűcsalád vendorolva (OFL, `app/alfred/fonts`).

**Még nem az új kinézet:** a főoldal zöld „Alap” áttekintő paneljének saját, beégetett színei vannak, ezért az nem követi
a témát. Ez az F5 dashboardban cserélődik. A navigáció elrendezése (`--layout`: oldalsáv, ikonsáv vagy felső sáv) az F3-ban kerül be.
