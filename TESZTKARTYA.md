# Tesztkártya (0.9.1)

**Az első fél óra a Legion Gón:** telepítés, PIN, egy teendő, egy kérdés a helyi modellnek, a Magánközpont Ma lapja, egy feladatkártya. A többi ráér.

A végén, egyben próbáljuk ki. Akkor kész, ha minden sor ki van pipálva, és Alfréd 7 napig leállás nélkül futott.

## Legion Go
- [ ] A `telepites.cmd` „mindent telepítsek?” kérdésére igen: végigfut, az Ollama magától elindul, a modell letöltődik, és megnyílik a felület
- [ ] Ha valami nem sikerül (például nincs internet), a végén sárgán kiírja, mit kell pótolni, és Alfréd így is fut
- [ ] PIN megadása, belépés
- [ ] „új teendő: próba”, majd „teendőim”: megjelenik
- [ ] „töröld az 1-et”: csúszkát kér, koppintásra nem töröl, végighúzásra igen
- [ ] „hozd vissza az 1-et”: visszajön
- [ ] Kérdésre a helyi modell válaszol, kikapcsolt wifi mellett is
- [ ] „Claude, …” kérdésre a Claude válaszol; az Adminisztráció, Biztonság résznél látszik, mi ment ki
- [ ] Rendszerfelügyelet, Állapotok: minden sor rendben
- [ ] Rendszerfelügyelet, Teljesítmény: a processzor, a memória és az akku értéke nagyjából egyezik a Windowséval
- [ ] Újraindítás után magától fut
- [ ] `python -m alfred --meres qwen3.5:4b qwen3:4b`: melyik modell a jobb

## Régi Alfréd és frissítés
- [ ] A `telepites.cmd` megtalálja a régi Alfrédot, rákérdez, és eltávolítja; a Dokumentumokban ott a régi adatok mentése
- [ ] Utána nincs `C:\Alfred`, nincs régi parancsikon, és a régi tálcaikon sem fut; az új Alfréd fut
- [ ] Rendszerfelügyelet, Frissítés: „Keresés most” a legújabb `v…` kiadást mutatja, nem a régi `win-10.00`-t
- [ ] Telefonról kért kis változás után (verzióemeléssel) fél órán belül jóváhagyást kér a beszélgetésben
- [ ] Csúszka után egy-két percre leáll, újraindul, és megírja: „Frissítettem: … → …”
- [ ] „állj vissza az előző változatra”: csúszka után a régi fut, az adatok megvannak
- [ ] „telepítsd a frissítést” hangban: nem teszi meg

## iPhone
- [ ] A `https://….ts.net` cím megnyílik, belépés PIN-nel
- [ ] Főképernyőről indítva is működik
- [ ] A kezdőlap egy képernyőre kifér, a fémmag mozog, és egy perc után megáll
- [ ] „Beszélj hozzám”: sötétre vált, a sisak kérdésnél dolgozik, válasznál beszél, utána megnyugszik
- [ ] A billentyűzet megnyitásakor is látszik, mit írsz
- [ ] Visszalépés (húzás a képernyő szélétől) az előző oldalra visz
- [ ] A csúszka ujjal húzva jóváhagy
- [ ] Alvó Legion Gónál érthető hibaüzenet jön, és a beírt szöveg megmarad

## Magánközpont
- [ ] Ma: napirendi pont felvétele, kipipálása; a hét fiolája emelkedik
- [ ] Követő (víz, 8 pohár), szokás, közérzet: másnap üresen indul, a tegnapi megmarad
- [ ] Teendők: felvétel napra és fontossággal; ami elmaradt, másnap az Elmaradt résznél van
- [ ] „bevásárlólista: tej, kenyér” írásban és hangban is; a boltban az iPhone-on kipipálható
- [ ] Jegyzet: ujjal vagy tollal rajzolva is, a másik eszközön is megjelenik
- [ ] Pénz: „költöttem 5400 forintot tankolásra” jó összeggel és kategóriával kerül be
- [ ] Személyes ügyek: okmány lejárattal, a lejárt pirossal és szöveggel is látszik
- [ ] Törlés mindenhol csúszkát kér, és a lap alján visszahozható

## Céges központ
- [ ] A cég adatai a Vállalkozás résznél; egy valódi ajánlat elkészül, a Word-fájl megnyílik és jól néz ki
- [ ] Az ajánlat összegei egyeznek a számológépeddel
- [ ] Számla beolvasása PDF-ből: a jó adatok jók, a bizonytalan jelölve van
- [ ] Számla beolvasása az iPhone-on, fotóból: tíz valódi számlából hánynál jó minden jelöletlen adat (cél: mind)
- [ ] „számláim”, „ajánlataim”, „új ügyfél: …” írásban és hangban is
- [ ] „Zeus, kinek tartozunk most?”: a gépen válaszol, a Biztonság listájában nem jelenik meg

## Projektközpont és Tervezőműhely
- [ ] „új projekt: …” és „új weboldal projekt: …”: megjelenik a 07 Projektközpontban, a weboldalnál a webcím is
- [ ] A projekt lapján munkalap beírása órával; a Munkalapok résznél a havi órák projektenként és emberenként helyesek
- [ ] „munkalap, <projekt neve>: 8 óra zsaluzás, Feri” a telefonról és hangon is; utána „stop” visszavonja
- [ ] Részhatáridő pipálása; a lejárt határidő pirossal és szövegesen is látszik, a kezdőlap 07-es csempéjén is
- [ ] Rajz feltöltése iPhone-fotóból és PDF-ből; a 2D és 3D résznél a kép megnézhető, a Megnyitás letölti
- [ ] Projekt törlése csak csúszkás jóváhagyással, a rajzaival együtt; 30 napig visszahozható

## Tudásközpont
- [ ] Mappa kijelölése (Dokumentumok); mennyi idő alatt végez, és közben használható marad-e a gép
- [ ] Keresés egy ismert iratra, ékezet nélkül is; a megnyitott fájl jó, az iPhone-on is
- [ ] „Válaszolj belőlük”: a válasz igaz, és jó iratra hivatkozik
- [ ] Irat feltöltése az iPhone-ról (fénykép és PDF), utána kereshető

## Szakértők és feladatkártyák
- [ ] „Hogyan osszam be a holnapi napomat?”: Friday válaszol, a gépen, a saját programjaidból
- [ ] „Veronica, írj egy rövid posztot…”: Veronica válaszol
- [ ] Feladatok: egy valódi cél; a terv értelmes, a lépés kivehető, „Indulhat” után halad, megállítható
- [ ] A Word-jelentés megnyílik a Legion Gón és az iPhone-on is
- [ ] „számold ki: 6 ablak, darabja 85 000 Ft nettó, mennyi a bruttó?”: a gépen számol, az eredmény helyes, a Claude-hoz nem ment ki semmi
- [ ] „szakértők: csak a gépen, …”: semmi nem jelenik meg az Adminisztráció, Biztonság listájában
- [ ] Kikapcsolt Ollama mellett érthető hibát ír, és nem akad el
- [ ] Mennyi idő alatt lesz kész egy háromlépéses feladat a helyi modellel, és mennyi alatt a Claude-dal

## Fejlesztés a Claude Code-dal
- [ ] `fejlesztes.cmd` végigfut, a másolat elkészül
- [ ] Az iPhone-on a Claude alkalmazás Code részében megjelenik az „Alfréd fejlesztése”
- [ ] Egy Alfrédban felvett kérést a Claude Code lát, és az állapota visszajön Alfrédba
- [ ] „Kérések másolása”: beilleszthető a telefonon a Claude Code-ba

## Magyar hang
- [ ] A telepítő letölti a beszédfelismerőt; a Beállítások, Hang résznél „a gépen fut” látszik
- [ ] Legion Go: „Beszélj hozzám”, majd „új teendő, csavar rendelése”: magától befejezi, felveszi, kimondja
- [ ] Utána „stop”: visszavonja
- [ ] iPhone: a mikrofont egyszer kell engedélyezni, a felolvasás a hangszóróból szól
- [ ] Mennyi idő telik el a mondat végétől a válaszig (cél: 3 másodperc alatt)
- [ ] 50 saját mondatból legalább 45 jó művelet lesz
- [ ] Folyamatos beszélgetés: Alfréd a saját hangját nem veszi közbeszólásnak, a tiédet igen
- [ ] „Töröld az 1-et” hangban: nem teszi meg
- [ ] Zajos helyen (utca, építkezés) is felismeri a beszéd végét

## Napi szervezés
- [ ] Gmail bekötése alkalmazásjelszóval; a Céges központban megjelennek az olvasatlanok, és a Gmailben olvasatlanok maradnak
- [ ] iPhone-naptár bekötése; a mai események és az ismétlődők is jó időpontban látszanak
- [ ] „írd be a naptárba: holnap 10-kor próba”: jóváhagyás után megjelenik az iPhone-on
- [ ] Emlékeztető a naptárba is: az iPhone akkor is szól, ha a Legion Go alszik
- [ ] Válasz egy saját magadnak küldött levélre: csak a csúszka után megy el, és pontosan az, amit láttál
- [ ] Reggel 8-kor és délután 5-kor megjön az összefoglaló; ha a gép aludt, ébredés után
- [ ] Frissítés után a jelszavak, a kulcsok és a Magánközpont adatai megmaradnak
