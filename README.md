# Alfréd

Magyar asszisztens, amely a saját gépeden fut (Lenovo Legion Go, Windows 11), és az iPhone-odról is eléred.
Ez az új Alfréd: 2026. december 24-én üres lappal indult, a régi kódból semmit nem vett át. A régi az [archive](archive/) mappában van; az eszközei az [eszköztárból](eszkoztar/README.md) egyenként beépíthetők, az összegyűjtött minták és ötletek a [tudástárban](tudastar/README.md) vannak.

**Állapot: 0.9.2. Az 1. szakasz (alapfelület és központi AI), a 2. szakasz (AI-szakértői rendszer), a 3. szakasz (céges és magánmodul) és a 4. szakasz (projekt- és tervezőközpont) kódja kész. A levelezés, a fiókok és a napló már korábban elkészült. Alfréd a kiadásokból magától frissül, és a régi Alfrédot is eltávolítja (lásd lent).** Az automatikus tesztek lefutnak Windowson is, de a Legion Gón, az iPhone-on, valódi Gmaillel, iClouddal, Ollamával és Claude-fiókkal még nincs kipróbálva. Amit ott meg kell nézni: [TESZTKARTYA.md](TESZTKARTYA.md).

## Mit tud most

- **Kezdőlap:** nagy óra, a főmenü kilenc modulja élő állapottal, és a „Beszélj hozzám” gomb.
- **00 Alfréd központ:** beszélgetés a LED-sisakkal, amelynek az arca Alfréd valódi állapotát mutatja; feladatok, döntések, és hogy ki válaszolt.
- **Szakértők:** Friday (napi szervezés), Dr. Strange (keresés a saját adatokban), Rose (kutatás), Steve (weboldalak), Zeus (a cég ügyei), Veronica (marketing). Alfréd dönti el, kihez kerül a kérés, de név szerint is szólíthatod őket.
- **Feladatkártyák:** egy nagyobb célt Alfréd lépésekre bont, és kiosztja. Előbb a tervet látod, csak az „indulhat” után kezdenek neki. Bármikor megállítható, onnan folytatható; a végén közös összegzés, ellenőrzés és Word-jelentés készül. „Szakértők: …” vagy „dolgozz rajta: …”.
- **Magyar hang:** koppintasz és beszélsz; a szünetből tudja, hogy befejezted. A beszédet a Legion Gón futó whisper.cpp írja le, a választ a készülék saját magyar hangja mondja ki, a hangod nem megy ki. „Stop”: fél percen belül visszavonja az utolsó dolgot. Folyamatos beszélgetésnél közbe is szólhatsz. Hangból törölni nem lehet.
- **02 Magánközpont:** a mai nap (napirend, követők, szokások, közérzet), teendők napra és fontosság szerint, havi naptár, bevásárlólista és heti étrend, rutinok, edzésnapló, jegyzetek kézírással, a havi pénzed, a saját szabályaid és a személyes ügyeid lejárattal. Mondatból is: „bevásárlólista: tej”, „költöttem 5400 forintot tankolásra”. Ami itt van, az nem megy ki a gépről. Reggel 8-kor és délután 5-kor magától is összefoglal; az időpontok átírhatók.
- **Emlékeztető** magyar mondatból: „emlékeztess holnap 9-kor: üveges visszahívása”. Ha a Jogosultságoknál bekapcsolod, az iPhone naptárába is beírja, riasztással, így akkor is szól, ha a gép alszik.
- **01 Céges központ:**
  - Levelek: az olvasatlanok, a személyesek elöl. Választ fogalmaz, küldeni csak a jóváhagyásoddal küld. Olvasáskor semmit nem jelöl olvasottnak.
  - Ügyfelek: elérhetőség, napló, a hozzájuk tartozó ajánlatok és számlák. „Új ügyfél: Kovács Péter, 06 30 123 4567”.
  - Ajánlatok: tételek, áfa kulcsonként, letöltés Wordben a cég fejlécével. Hét nap válasz nélkül szól, hogy ideje rákérdezni.
  - Számlák: fotóból vagy PDF-ből kiolvassa az adatokat, a bizonytalanokat megjelöli és megírja, miért; rögzíteni csak te tudod. Látod, mi jár le és ki tartozik. Számlát nem állít ki, és nem utal.
  - Vállalkozás: a cég adatai, szerződések lejárattal, marketing az ötlettől a megjelenésig.
- **07 Projektközpont:** építkezés, felújítás, tervezés vagy weboldal, mindegyik külön projekt; munkalapok órával és anyaggal, havi munkaórák, minden határidő egy listában. „Munkalap, Kovács-ház: 8 óra zsaluzás, Feri”.
- **05 Tervezőműhely:** rajzok, képek és műszaki dokumentáció projektenként. CAD- és 3D-fájlt nem olvas.
- **08 Tudásközpont:** kijelölöd, melyik mappákban keressen a gépen. A PDF, Word, Excel, PowerPoint, levél és szövegfájlok tartalmában keres, ékezet és ragok nélkül is, és Dr. Strange válaszol belőlük, megírva, melyik iratban olvasta. A telefonodról is feltölthetsz iratot. A fájljaidat csak olvassa, a szövegük nem megy ki a gépről.
- **04 Adminisztráció:** összekapcsolt fiókok, API-kulcsok, belépett eszközök, jogosultságok, védett nevek.
- **06 Fejlesztés:** közös lista a Claude Code-dal, aki Alfrédot fejleszti: leírod vagy elmondod, mit szeretnél, ő dolgozik rajta, és visszaírja, hol tart.
- **09 Rendszerfelügyelet:** processzor, memória, tárhely, akku, állapotok, napló, hibák. Csak mért adat.
- **Két agy:** alapból a gépen futó modell (Ollama), nehezebb feladatnál a Claude.
- Mielőtt bármi a Claude-hoz menne, kitakarja az összegeket, jelszavakat, számlaszámokat, azonosítókat, telefonszámokat, címeket és a megadott neveket. Az Adminisztráció, Biztonság résznél látod, mi ment ki.
- **Mentés** naponta, azonnali próba-visszatöltéssel. A jelszavak és kulcsok nem kerülnek bele.

Ami még nincs kész, azt a felület a helyén jelzi, a szakasz számával együtt.

## Egy rendszer, eszközönként saját felület

Az adatbázis, a jóváhagyó kapu, az AI-irányító és minden adat a Legion Gón van. A Legion Go, az iPhone és bármelyik böngésző ugyanehhez kapcsolódik, a saját elrendezésével. Kívülről csak a saját Tailscale-hálózatodból érhető el.

## Szakaszok

A részletes terv: [TERV.md](TERV.md).

1. Alapfelület és központi AI: kezdőlap, navigáció, Alfréd kommunikáció (írás, majd hang), feladatkezelés
2. AI-szakértői rendszer: szakértők, feladatdelegálás, közös eredménykezelés
3. Céges és magánmodul: ügyfelek, dokumentumok, naptár, személyes feladatok
4. Projekt- és tervezőközpont: műszaki dokumentáció, tervezés, projektek, weboldalak
5. Távoli elérés és automatizálás: eszközök, távoli munkamenetek, időzített folyamatok
6. Adminisztráció és rendszerfelügyelet: biztonság, jogosultságok, naplózás, teljesítmény

## Telepítés Windowson

1. Töltsd le a legújabb `alfred-<verzió>.zip` fájlt a [kiadások](https://github.com/hunorsc-bit/alfred/releases) közül (a `v` kezdetű, nem a régi `win-` kiadások), és csomagold ki (jobb gomb, Az összes kibontása).
2. Indítsd el a `telepites.cmd` fájlt. Ha a Windows figyelmeztet: További információ, Futtatás mindenképpen. Rendszergazdai jog nem kell. Az elején egyszer megkérdezi, telepítsen-e mindent egyben (Python, Alfréd, Ollama a helyi modellel, magyar hang, Claude Code, Tailscale); ha nemet mondasz, lépésenként kérdez. Ha egy lépés nem sikerül, nem áll le: a végén kiírja, mit kell kézzel pótolni, és elég újra elindítani. Ha a gépen ott van a régi Alfréd (`C:\Alfred`), először felajánlja az eltávolítását, előtte a régi adatairól mentést tesz a Dokumentumokba.
3. A megnyíló böngészőben adj meg egy PIN-t.
4. iPhone: nyisd meg a telepítő által kiírt `https://….ts.net` címet a Safariban, lépj be, majd Megosztás, Főképernyőhöz adás.

Eltávolítás: `eltavolitas.cmd`. Az adataid megmaradnak (`%LOCALAPPDATA%\AlfredMag`).
A régi Alfréd külön is eltávolítható: `regi-torles.cmd` (begépelt TOROL szóval, előtte mentés; az új Alfrédhoz nem nyúl).

## Frissítés az alkalmazásból, fejlesztés telefonról

1. Alfrédban gyűjtöd a kéréseket (06 Automatizálási központ, Fejlesztés, vagy „fejlesztés: …”). A „Kérések másolása” gombbal beilleszted a telefonodon a Claude Code-ba (claude.ai/code, ezen a repón), vagy ott írod le, mit szeretnél.
2. A Claude elkészíti, lefuttatja a teszteket, megemeli a verziót (`alfred/__init__.py`), és feltölti a fő ágra.
3. A „Kiadás” munkafolyamat a GitHubon újra lefuttatja a teszteket Windowson és Linuxon, majd kiadást készít: `alfred-<verzió>.zip` és `.sha256`.
4. Alfréd a Legion Gón félóránként megnézi a kiadásokat. Az újat letölti, ellenőrzi az összegét, és a gépen lefuttatja a tesztjeit.
5. Ha zöldek, a beszélgetésben jóváhagyást kér (csúszka a telefonon), vagy, ha a Rendszerfelügyelet, Frissítés résznél bekapcsoltad, magától telepíti.
6. Telepítés előtt mentés készül, a régi program az `elozo` mappába kerül. Ha az új egy percen belül nem válaszol, Alfréd visszaáll a régire. Az eredményt megírja a beszélgetésbe.

Ha a fejlesztés a Legion Gón menjen: `fejlesztes.cmd`. Külön másolatot készít, a Claude Code ott dolgozik, magától látja Alfréd kéréseit, és visszaírja, hol tart. A telefonodról a Claude alkalmazás Code részében éred el; a módosításokhoz tőled kér engedélyt.

Szóban vagy írásban: „van frissítés?”, „telepítsd a frissítést”, „állj vissza az előző változatra”. Hangból telepíteni nem lehet, csak csúszkával.

## Parancsok

| Parancs | Mit tesz |
| --- | --- |
| `python -m alfred --megnyit` | elindítja, és megnyitja a felületet |
| `python -m alfred --allapot` | kiírja, mi működik és mi nem |
| `python -m alfred --mentes` | mentést készít |
| `python -m alfred --visszatolt FÁJL` | visszatölt egy mentést (leállított Alfréd mellett) |
| `python -m alfred --uj-pin` | törli az elfelejtett PIN-t |
| `python -m alfred --leallit` | leállítja |
| `python -m alfred --hang gyors` | letölti a magyar beszédfelismerőt (`gyors` vagy `pontos`), ellenőrző összeggel |
| `python -m alfred --keresek` | a Claude Code-nak: a nyitott fejlesztési kérések |
| `python -m alfred --keres 3 kesz "…"` | a Claude Code-tól: egy kérés állapota (`folyamatban`, `kerdes`, `kesz`, `elvetve`) |
| `python -m alfred --meres qwen3.5:4b qwen3:4b` | összeméri a helyi modelleket 20 magyar kérdésen |

## Felépítés

Python 3.11+, külső csomag nélkül. Egy üzenet útja: `szerver` → `mag` → `ertelmezo` → `kapu` → `eszkozok`, vagy ha nem parancs: `agy`.

| Fájl | Feladat |
| --- | --- |
| `alfred/mag.py` | üzenet be, válasz ki; karbantartás |
| `alfred/frissito.py` | új kiadás keresése, letöltése, ellenőrzése, tesztelése; a csere a `windows/frissit.ps1`-gyel |
| `alfred/ertelmezo.py` | magyar mondatból művelet, egyetlen szabálytáblában |
| `alfred/kapu.py` | mi futhat le, mi vár rád, mi tilos |
| `alfred/eszkozok.py` | a műveletek |
| `alfred/agy.py` | Ollama és Claude |
| `alfred/tetel.py` | a Magánközpont és a Céges központ közös tára: mezők, módosítás, törlés, visszahozás |
| `alfred/ceg.py` | ügyfelek, ajánlatok, számlák, szerződések, marketing |
| `alfred/projekt.py` | projektek (építkezés, felújítás, weboldal), munkalapok, határidők, rajzok és dokumentáció projektenként |
| `alfred/szamla.py` | számla adatai szövegből, szabályokkal; mi biztos, és mi nem |
| `alfred/iratok.py` | a kijelölt mappák jegyzéke és keresése (`iratok.db`, bármikor újraépíthető) |
| `alfred/olvaso.py`, `pdf.py`, `ocr.ps1` | iratok szövege külön folyamatban; képnél a Windows saját felismerője |
| `alfred/szakertok.py` | a szakértők: ki mihez ért, kihez kerül a kérés, ki dolgozhat saját adatból |
| `alfred/munka.py`, `alfred/jelentes.py` | feladatkártyák: terv, lépések, összegzés; Word-jelentés |
| `alfred/magan.py`, `alfred/kereses.py` | a Magánközpont adatai; keresés a saját adatokban |
| `alfred/fejlesztes.py` | közös kéréslista a Claude Code-dal |
| `alfred/hang.py` | felvételből szöveg, a gépen futó whisper.cpp-vel |
| `alfred/szuro.py` | kitakarás, mielőtt szöveg kimenne |
| `alfred/tar.py` | SQLite-adattár, láncolt napló |
| `alfred/napi.py` | emlékeztető, napirend, reggeli lap, napzáró, levélküldés |
| `alfred/idopont.py` | magyar időpont a mondatból |
| `alfred/naptar.py`, `alfred/ics.py` | iCloud-naptár, naptárfájlok |
| `alfred/posta.py` | Gmail |
| `alfred/titok.py` | jelszavak és kulcsok, a Windows titkosításával |
| `alfred/merok.py` | a gép mérői |
| `alfred/mentes.py` | mentés, próba-visszatöltés |
| `alfred/szerver.py`, `alfred/felulet/` | belépés és felület (`app.js`: főmenü és oldalak, `magan.js`: a Magánközpont lapjai, `sisak.js`: a LED-sisak és a 14 érzelem, `hang.js`: mikrofon és felolvasás) |

Tesztek: `python -m unittest discover -s tesztek -t .`
Hangpróba valódi felismerővel, három géphanggal: a GitHubon a „Hangpróba” futás (`tesztek/hang_proba.py`).

Betűtípus: Archivo (SIL Open Font License, `alfred/felulet/archivo-licenc.txt`). A fémmag és a sisak saját, számolt kép.
