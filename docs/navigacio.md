# Navigációs térkép

Generált fájl (`python -m alfred.navmap ../docs/navigacio.md`), a `ui80_nav.NAV80` menüből. U4 (#76).

## Szabályok

- **Lépés** = egy kattintás vagy koppintás egy navigációs elemen, bármelyik oldalról. Minden nézet legfeljebb 2 lépés.
- **Asztal** (oldalsáv, keskeny sáv, felső sáv): főpont → menüpont. A menüpont további fülnézetei **alpontként** is ott vannak
  (oldalsávban behúzva, felső menüsorban szaggatott kerettel), így egy fül sem igényel harmadik lépést.
- **Telefon**: az alsó sáv főpontja (Ma, Rád vár, Munka) → felső menüsor; a többi főpont a **Több** lapon, ugyanígy alpontokkal.
- **Ctrl K** (és a Több lap keresője): bármelyik menüpont és fül elírástűrő kereséssel – gépelés + Enter.
- **Vissza** (egységes): minden oldalváltás böngésző-előzmény. Vissza: a fejléc **← Vissza** gombja (csak ha van hova),
  Alt+← / egér- és érintés-vissza, kontroller **B** (ha nincs nyitott ablak vagy lap), teljes képernyős módban **Esc**.
  Előzmény nélkül (pl. frissen nyitott ablak) a B és az Esc a Csempékre visz.
- **Rád vár** külön főpont; a „Hamarosan” oldal csak a még el nem készült menüpontok helye.

## Főpontok és menüpontok

### Ma

- Áttekintés `hud80` · alpontok: Csempék (`home`), Widgetek (`widgets`), Csapatszoba (`squad`)
- Teendők `tasks`
- Naptár `calendar` · alpontok: Tervező (`planner`)
- Emlékeztetők és időzítők – *hamarosan*
- Fókuszidő – *hamarosan*
- Összefoglalók `paper` · alpontok: Lista (`brief`)

### Rád vár

- Minden döntés `rad`
- Jóváhagyások `rad`
- Számla-ellenőrzés `rad`
- Kutatási lépések `rad`
- Frissítések telepítése `rad`
- Döntésnapló `mem`

### Beszélgetés

- *Csatornák*
  - Alfréd `chat` · alpontok: Beszélgetés-első (`talk`)
  - Hangvezérlés – *hamarosan*
  - Levelezés – *hamarosan*
  - Postaláda `inbox`
  - Telegram `settings`
- *Szövegek*
  - Szövegműhely – *hamarosan*
  - Angol – *hamarosan*
  - Külső AI – *hamarosan*

### Munka

- Munka áttekintés – *hamarosan*
- *Beszerzés és pénz*
  - Beszerzés `buy`
  - Számlák – *hamarosan*
  - Elemzések – *hamarosan*
  - Jelentések `reports`
- *Ügyfelek és papírok*
  - Ügyfelek és ajánlatok – *hamarosan*
  - Dokumentumok – *hamarosan*
  - Szerződések – *hamarosan*
- *Eszközök*
  - Folyamatok és láncok – *hamarosan*
  - Számolók – *hamarosan*
  - Kódolás – *hamarosan*

### Tudás

- Keresés mindenben – *hamarosan*
- *Tár*
  - Tudásbázisok `kb`
  - Jegyzetek `notes`
  - Dokumentumtár – *hamarosan*
  - Mentett weboldalak – *hamarosan*
  - Emlékek `mem`
- *Világ*
  - Kutatás `kb`
  - Hírek `news` · alpontok: Hírtérkép (`world`)
  - Trendek – *hamarosan*
- Ötletek – *hamarosan*

### Életem

- Kapcsolatok – *hamarosan*
- Szokások – *hamarosan*
- Napló és hangulat – *hamarosan*
- Személyes pénzügyek – *hamarosan*
- Időjárás – *hamarosan*
- Árfolyam és piac – *hamarosan*
- Zene – *hamarosan*

### Figyelők

- Élő állapot – *hamarosan*
- *Állandó ügynökök*
  - Levélfigyelő – *hamarosan*
  - Időjárás-figyelő – *hamarosan*
  - Árfolyamfigyelő – *hamarosan*
  - Hírfigyelő – *hamarosan*
  - Trendfigyelő – *hamarosan*
  - Weboldal-figyelő – *hamarosan*
  - Naptár-szinkron – *hamarosan*
  - Beérkező mappa – *hamarosan*
- *Motor*
  - Ütemezés – *hamarosan*
  - Háttérmunkák – *hamarosan*

### Gép és ügynökök

- *Ügynökök*
  - Ügynökök `agents` · alpontok: Csapattérkép (`team`)
  - Eszköztár `tools`
- *Rendszer*
  - Rendszerállapot `settings`
  - Karbantartás – *hamarosan*
  - Modulok – *hamarosan*
  - Frissítések `settings`
- *Biztonság*
  - Biztonság – *hamarosan*
  - Jogosultságok `settings`
- *Beállítás*
  - Integrációk `settings`
  - Beállítások `settings`
  - Kézikönyv `manual`
  - PC-vezérlés – *hamarosan*
  - Megjelenítés `kiosk` · alpontok: Univerzum (`universe`), Töltőképernyő (`boot`), Holografikus HUD (`hud`), Dizájnrendszer (`ds`)

## Nézetek – lépésszám

| Nézet | Asztal | Telefon | Legrövidebb út |
|---|---|---|---|
| `agents` | 1 | 2 | Gép és ügynökök → Ügynökök |
| `boot` | 2 | 2 | Gép és ügynökök → Megjelenítés › Töltőképernyő |
| `brief` | 2 | 2 | Ma → Összefoglalók › Lista |
| `buy` | 1 | 1 | Munka → Beszerzés |
| `calendar` | 2 | 2 | Ma → Naptár |
| `chat` | 1 | 2 | Beszélgetés → Alfréd |
| `ds` | 2 | 2 | Gép és ügynökök → Megjelenítés › Dizájnrendszer |
| `home` | 2 | 2 | Ma → Áttekintés › Csempék |
| `hud` | 2 | 2 | Gép és ügynökök → Megjelenítés › Holografikus HUD |
| `hud80` | 1 | 1 | Ma → Áttekintés |
| `inbox` | 2 | 2 | Beszélgetés → Postaláda |
| `kb` | 1 | 2 | Tudás → Tudásbázisok |
| `kiosk` | 2 | 2 | Gép és ügynökök → Megjelenítés |
| `manual` | 2 | 2 | Gép és ügynökök → Kézikönyv |
| `mem` | 2 | 2 | Tudás → Emlékek |
| `news` | 2 | 2 | Tudás → Hírek |
| `notes` | 2 | 2 | Tudás → Jegyzetek |
| `paper` | 2 | 2 | Ma → Összefoglalók |
| `planner` | 2 | 2 | Ma → Naptár › Tervező |
| `rad` | 1 | 1 | Rád vár → Minden döntés |
| `reports` | 2 | 2 | Munka → Jelentések |
| `settings` | 2 | 2 | Beszélgetés → Telegram |
| `squad` | 2 | 2 | Ma → Áttekintés › Csapatszoba |
| `talk` | 2 | 2 | Beszélgetés → Alfréd › Beszélgetés-első |
| `tasks` | 2 | 2 | Ma → Teendők |
| `team` | 2 | 2 | Gép és ügynökök → Ügynökök › Csapattérkép |
| `tools` | 2 | 2 | Gép és ügynökök → Eszköztár |
| `universe` | 2 | 2 | Gép és ügynökök → Megjelenítés › Univerzum |
| `widgets` | 2 | 2 | Ma → Áttekintés › Widgetek |
| `world` | 2 | 2 | Tudás → Hírek › Hírtérkép |
