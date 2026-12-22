# 003 – „6 GitHub repos blowing up” karusszel (TikTok @byshawnchee)

- **Forrás:** TikTok képes karusszel, @byshawnchee, 7 kép (álló). Feltöltve: 2026-12-20.
- **Tartalom:** borító + 6 lap: ARTEX, localsend, arcane, minimind, scrcpy, mailflare.
- **Állapot:** ötlet

Két haszna van: (1) maga a lapsablon, (2) a lapokon látható **valódi alkalmazás-felületek**, amelyek közül három
közvetlenül illik Alfréd egy-egy képernyőjéhez.

## 1. A lapsablon

| Elem | Leírás |
|---|---|
| Sorszám | óriás, vastag „01”–„06” bal fent, alatta vékony elválasztó vonal |
| Név | szürke „tulajdonos /” sor, alatta óriás, vastag, szorosan futó név |
| Leírás | 2 sor, nagy, halványszürke, egyszerű nyelv |
| Statisztika-sor | három pirula: „★ 16 579” (sötét) · **„+1 234 this week”** (élénkzöld kitöltés) · licenc (sötét) |
| Parancs-pirula | fekete, monospace „$ git clone …” |
| Lábjegyzet | NAGYBETŰS, ritkított, zöld vagy szürke („64M PARAMETERS · ~$0.40 OF RENTED GPU”) |
| Háttér | laponként más, elmosott, sötét színfolt (szürke, éjkék, petrol) – nem lapos fekete |
| Borító | fotó felül, lefelé feketébe úszik; zöld pirula-címke („TRENDING THIS WEEK · PART 6”); címsor, benne a kulcsszavak zöldek |

Átvehető:
- **M-SORSZAM** – óriás sorszám + hajszálvonal: Alfréd napi összefoglalójában a teendők „01, 02, 03” lapokként.
- **M-DELTA** – a változás kapja a kitöltött, élénk pirulát, nem az összeg („+3 feladat ma”, „+1 234 Ft a héten”).
  Az abszolút érték mellette csendes.
- **M-SZINFOLT** – képernyőnként más, elmosott háttér-színfolt; a HUD-ban ügynökönként más árnyalat.

## 2. A lapokon látható felületek

### arcane – Docker-irányítópult (a legfontosabb)
Sötét, bal oldali menü csoportokkal (Overview, Deploy, Resources, Administration). Fent köszöntés („Good evening,
Arcane Admin”), alatta 4 mutatócsempe: ikon + címke, nagy monospace szám, **vékony színes sáv a szám alatt**,
alatta apró magyarázat („0 critical”, „You're up to date”). Ügynöktáblázat **gyűrűs mérőkkel** (CPU, memória, lemez).
Panelek: „Needs attention” (szűrő: Impact / Newest), „Reclaimable space” sávokkal, „Recent activity”, „Upcoming jobs”.
- Alfréd: a **Rendszer / sysmon** képernyő mintája. Alfréd Podman-konténerekben fut (`jarvis-net`), tehát ugyanezt
  mutatnánk: futó konténerek, CPU/RAM/GPU gyűrű, „Rád vár” panel, legutóbbi események, ütemezett feladatok.
- **M-MUTATO** – mutatócsempe: címke + nagy szám + alatta színes állapotsáv + egy soros magyarázat.
- **M-GYURUMERO** – kis gyűrűs mérő százalékkal, színe az állapot (zöld / borostyán / piros).

### ARTEX – biztonsági leletek
Világos felület. Fent 6 számláló-csempe (összes, függő, kritikus, magas, közepes, alacsony), mindegyik saját színnel;
alatta szűrősor és táblázat **színes súlyosság-pirulákkal** és állapot-címkékkel, soronként gyors műveletek.
- Alfréd: a **Rád vár / jóváhagyások** és a postafiók-triázs listája: fent számláló-csempék, amik egyben szűrők.
- **M-SZURO-CSEMPE** – a számláló-csempe kattintásra szűr.

### mailflare – levelezés
Gmail-szerű háromoszlopos elrendezés: mappák (darabszám-jelvénnyel), levéllista (csillag, olvasatlan pont), olvasónézet;
az új levél ablak jobb alul dokkolva, nem takarja el a listát.
- Alfréd: a **Postafiók** képernyő asztali nézete; az Alfréd által megírt válaszvázlat jobb alul dokkolt ablakban,
  „Elküldjem?” gombbal (márkakönyv: kockázat előtt kérdez).

### minimind – csevegés eszközhívásokkal
Sötét csevegés; Alfréd-szerű válaszok között **külön kártyán látszik az eszközhívás** („ToolCalling:
calculate_math {…}”) és az eredménye („ToolCalled: {result}”).
- Alfréd: a **Chat** képernyőn összecsukható „Mit csinált Alfréd” kártyák (pl. „Naptár lekérdezve · 3 esemény”).
  Átlátható, de alapból csak egy sor.
- **M-ESZKOZKARTYA** – egy soros, összecsukható eszközhívás-kártya a válasz fölött.

### localsend, scrcpy
Felületük nem tanulság; funkcióként a [backend-tudástárban](../backend-tudastar/README.md) (B01, B02).

## Megjegyzés
A csillagszámok, heti növekedések és licencek a képről valók, nem ellenőriztem. ARTEX, minimind, arcane és mailflare
funkcióként: [backend-tudástár](../backend-tudastar/README.md) (B03, B11–B13).
