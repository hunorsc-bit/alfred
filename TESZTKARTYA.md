# Tesztkártya (0.6.0)

A végén, egyben próbáljuk ki. Akkor kész, ha minden sor ki van pipálva, és Alfréd 7 napig leállás nélkül futott.

## Legion Go
- [ ] A `telepites.cmd` végigfut, és megnyílik a felület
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

## Szakértők
- [ ] „szakértők: ajánlat 6 műanyag ablakra, 120×150 cm, nettó 85 000 Ft/db”: kiadja, és pár percen belül megírja az összegzést
- [ ] Az AI-koordináció résznél lépésenként látszik, ki dolgozik, melyik agyon, mennyi ideig
- [ ] A Számoló lépése a gépen fut akkor is, ha a Claude be van kapcsolva; a számítás helyes
- [ ] „Csak a gépen” gombbal semmi nem jelenik meg az Adminisztráció, Biztonság, „Ami a Claude-hoz ment” listában
- [ ] Kiadás után azonnal „stop”: leállítja
- [ ] Kikapcsolt Ollama mellett érthető hibát ír, és nem akad el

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
- [ ] Újratelepítés után a jelszavak és a kulcsok megmaradnak
