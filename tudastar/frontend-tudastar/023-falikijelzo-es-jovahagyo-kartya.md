# 023 – Falikijelző-mód, jóváhagyó kártya, javítási tábla, ingyenes keret

Források: @jonathon.mj (falra szerelt TV, 61 mp), @farhannrakhangi.ai (Sellbird, 33 mp), @duncanrogoff (LinkedIn-skillcsomag, 47 mp),
@ai.with.andrew (4 Claude Code plugin, 69 mp), @veraassist (6 gép, 1 agy, 55 mp), @sebintel (Claude-csevegésparancsok, 50 mp).
Funkcionális rész: [backend B30](../backend-tudastar/README.md), [egyéb E18–E19](../egyeb-tudastar/README.md).

- **Állapot:** ötlet.

## A) Falikijelző-mód (@jonathon.mj)
Nagy TV a falon kék háttérvilágítással; közepén **robbanásszerű, színes részecskefelhő**, ami beszédre lüktet, két oldalt
keskeny adatpanelek. Szóban adja a személyre szabott reggeli összefoglalót (hány teendő, első megbeszélés, bevétel, változás %, „leggyengébb pont”).
Alfrédban: a HUD **távolról olvasható** változata TV-re vagy második monitorra – nagy betű, kevés adat, sötét háttér, folyamatosan futhat.
- **M-FALIMOD** – teljes képernyős HUD: középen a hanggömb (M-HANGGOMB), két oldalt max. 3–3 nagy szám (≥ 40 px), interakció nélkül; éjjel tompított.

## B) „Vár a jóváhagyásodra” kártya (Sellbird)
Krémszínű kártya, dőlt címmel: **„Waiting for your OK” – 3 levél kész – „Semmi nem megy ki, amíg jóvá nem hagyod.”**
Két gomb: **Jóváhagyom** (sötét, kitöltött) · **Szerkesztem** (körvonalas); jóváhagyás után a gomb „Jóváhagyva ✓”-ra vált.
Ez pontosan Alfréd szabálya (küldés csak explicit jóváhagyással) – kiegészíti az M-ATNEZOLEPES-t (015).
- **M-JOVAHAGYOKARTYA** – függő külső műveletek egy kártyán: darabszám, egy mondatos garancia, Jóváhagyom / Szerkesztem; hangból és Telegramról nem nyomható.

## C) Javítási tábla és „emberi–gépi” mutató (@duncanrogoff)
A szövegellenőrző **táblában** mutatja, mit talált és mit javított: Minta · Talált · Javítva (pl. gondolatjel – 8 – „nem kell”;
AI-szavak – „fundamentálisan, kihasználni” – „átírva”). Mellette félkör mutató **Ember ↔ ChatGPT** skálán.
- **M-JAVITASTABLA** – bármilyen automatikus javítás (szöveg, adat, kód) után háromoszlopos tábla: mi volt, hány, mire javítva.

## D) Ingyenes keret sávokkal (@ai.with.andrew)
„Free-Tier Budget – 1,48 / 1,68 B ebben a hónapban”: szolgáltatónként egy vízszintes sáv a felhasznált résszel.
- **M-KERETSAV** – Gépházban szolgáltatónként felhasználási sáv (helyi modell: nincs keret), 80 % felett borostyán. Az M-NYUGTA (022) párja.

## E) Több gép, egy agy (@veraassist)
Hat laptop, mindegyiken sötétkék kódszerkesztő és kis „gépel” buborék; a fő gépen lila részecskegömb. A narrátor megmondja,
melyik gép min dolgozik („a Windows PC az adatbázist köti be”). Felületi tanulság: **gépenkénti állapotsor** (név · feladat · állapot).
- **M-GEPSOR** – ha Alfréd több eszközön fut (Legion Go, PC, telefon): soronként eszköz · aktuális feladat · KÉSZ/DOLGOZIK/ALSZIK.

## F) Interaktív magyarázó (@sebintel)
Egy kérdésre (fotoszintézis) **csúszkás szimulátort** ad: fényerő, CO₂, víz → élő eredményszámok. Alfréd tanulási/magyarázó válaszaihoz ötlet.
