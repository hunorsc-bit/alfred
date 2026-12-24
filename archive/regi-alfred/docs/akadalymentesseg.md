# Akadálymentesség – WCAG 2.2 AA (U7, #79)

## Gépi ellenőrzés (CI: `tesztek.yml` → `akadalymentesseg` job)

- `a11y/axe.js` minden nézetet (a `navmap` szerinti 31-et) végigjár 1280×800 és 390×844 méretben, három témában
  (Mica, Nagy kontraszt, Fekete lyuk), csökkentett mozgással: axe-core 4.14 a `wcag2a wcag2aa wcag21a wcag21aa wcag22aa`
  szabályokkal (kontraszt, nevek és címkék, szerepek, fókuszálhatóság), plusz saját ellenőrzések: nincs vízszintes
  görgetés (1.4.10), a felugró értesítés felolvasható (`#toasts` `aria-live`), nincs oldalhiba.
- Bármelyik szabálysértés → a job piros. Helyben: `cd a11y && npm ci && npx playwright install chromium`, majd
  az `app` mappából `python ../a11y/demo.py ../a11y/run 600` (külön ablakban, a `views.txt`-t a CI lépése mutatja),
  majd az `a11y` mappában `TH=mica,nagykontraszt,feketelyuk node axe.js run`.
- A témák kontrasztját a `ui80_tokens` is számolja (U3, D23); a hibaszöveg színe (`--crit-ink`) a lap hátterén – az
  átmenetes háttér minden színén – is legalább 4,5:1.
- U8: `a11y/ures.js` ugyanezeket a nézeteket tiszta adatbázissal (`demo.py … tiszta`) nézi: minden üres állapot ad
  teendőt vagy magyarázatot (D28).
- Az `a11y/` mappa nem kerül a Windows-csomagba (`.gitattributes`: `export-ignore`).

## Kézi ellenőrzőlista (a Legion Gón, TESZTKARTYA „U7”)

| Terület | Mit nézz | Rendben, ha |
|---|---|---|
| Képernyőolvasó | Narrator (Win+Ctrl+Enter) vagy NVDA; Tab végig a Ma, Rád vár, Beszélgetés, Beállítások oldalon | minden gombnak és mezőnek magyar neve van, a fülsor „fül, 1/3” formában szól, az értesítés felolvasódik |
| Billentyűzet | csak Tab, Shift+Tab, Enter, Szóköz, Esc | mindenhol látszik a fókusz, a görgethető listákba (HUD eszközlista, Tervező idővonal, Heti mérés) is be lehet lépni |
| Nagyítás | Ctrl + 200%-ig, majd Windows-nagyítás 150% | olvasható, nincs oldalra görgetés, semmi nem lóg ki |
| Szövegméret | Beállítások → Szövegméret: 90 / 100 / 115 / 130% | azonnal vált, újraindítás után és a telefonon is megmarad |
| Mozgás | Windows: Beállítások → Kisegítő lehetőségek → Vizuális effektusok → Animációs effektusok KI | nincs animáció, áttűnés, a csillagmező/gömb áll |
| Kontraszt | Nagy kontraszt téma; Windows kontraszttémája | minden szöveg olvasható, a hibák pirosak és szövegesek is |

## A mérésben talált és javított hibák

- *Fülsor:* a Kedvenc gomb a `tablist` szerepű sorban volt → a fülek külön `tablist`-ben, a csillag mellette.
- *Név és felirat eltért* (2.5.3): STOP, töltőképernyő Bezárás, widget-kapcsolók – a látható szöveg a név elején.
- *Név nélküli mezők:* Emlékek oldal ügynökválasztó, cél és új emlék mező.
- *Görgethető területek* billentyűvel nem voltak elérhetők: HUD eszközlista, Tervező idővonal, Heti mérés táblázat.
- *Kontraszt:* aktív modulpirula, hibajelvény, alvó ügynök csempe (áttetszőség helyett szaggatott keret), hibaszöveg
  az Üveghatás téma átmenetes hátterén.
- *Felugró értesítés* nem volt felolvasható → `role="status" aria-live="polite"`.
- *Új:* szövegméret-választó (1.4.4) – a teljes felületet nagyítja, a tördelés követi; eszközön és szerveren is mentve.
