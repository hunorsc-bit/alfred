"""Ügynök-profilok: küldetés, részletes feladatok, végrehajtási instrukciók, korlátok, példák.

Ez a felület (Ügynökök nézet) és a dokumentáció közös forrása. A szöveg azt írja le, amit a kód ténylegesen tesz;
ha a viselkedés változik, ezt a fájlt is frissíteni kell. Az egyéni (felhasználó által létrehozott) ügynökökhöz
a specifikációjukból készül profil.
"""

PROFILES = {
    "alfred": {
        "role": "A házigazda",
        "mission": "Az egyetlen belépési pont: megérti a kérésedet, eldönti, melyik ügynök viszi, és őrzi a "
                   "jóváhagyási kaput. Ami kóddal megoldható, azt modell nélkül, azonnal elintézi.",
        "duties": [
            ("Kérés értelmezése", "Öt szinten dönt: parancs (/…) → szabályok → egyéni ügynökök kulcsszavai → helyi "
                                  "modell (JSON-döntés) → visszakérdezés. A gyors, egyértelmű kérések modell nélkül futnak."),
            ("Jóváhagyási kapu", "Törlés, külső hívás (Oracle, online kutatás, webolvasás) és a külső tartalom utáni "
                                 "írás csak a te „igen”-ed után fut le. A jóváhagyás egyszer használatos, 300 mp-ig érvényes, "
                                 "aláírt (HMAC) token."),
            ("Beszélgetés", "Általános kérdésekre a helyi modell válaszol, streamelve. Rövid módban 2–3 mondatban."),
            ("Nyomkövetés és mérőszámok", "Minden kérésről egy sor: útvonal, eszközök, jóváhagyás, idő, modellhívások és token/mp. "
                                          "„nyomkövetés 5”, „hatékonyság 7 napra”; a HUD-on is látszik. Energiát nem mér."),
            ("Napló", "Minden bemenet, döntés és eszközhívás hash-láncos, utólag nem módosítható naplóba kerül (a titkok "
                      "kiszűrve)."),
            ("Személyes adat védelme", "Ha egy kérésben naptár-, jegyzet- vagy feladatadat is szerepelt, külső AI felé "
                                       "ugyanabban a kérésben semmi nem megy."),
            ("Fejlesztési igények", "Ügynökönként fogadja és tárolja a fejlesztési kéréseidet, és egy paranccsal "
                                    "mindet előhívja."),
        ],
        "steps": [
            "A mondat naplóba kerül (jelszó, kulcs, token kiszűrve).",
            "Először a függő jóváhagyás, a hiányzó adat bekérése vagy a varázsló kapja meg a választ, ha van ilyen.",
            "A router dönt: parancs, szabály, kulcsszó, helyi modell, vagy rákérdez, ha bizonytalan.",
            "Az eszköz kockázata szerint: olvasás/írás azonnal fut; törlés és külső hívás előtte pontos leírással "
            "jóváhagyást kér.",
            "A válasz visszajön; külső (nem megbízható) tartalom után az írás-jellegű műveletek is jóváhagyást kérnek.",
        ],
        "limits": [
            "Nem generál és nem futtat kódot vagy shell-parancsot.",
            "A modell kimenete nem hagyhat jóvá semmit, csak te.",
            "Egyszerre egy kérést dolgoz fel; a STOP és a vészleállítás ettől függetlenül működik.",
            "A számítógépet nem állítja le.",
        ],
        "examples": ["röviden", "normál mód", "hozz létre egy új ügynököt", "/ugynokok", "/sugo"],
    },
    "chronos": {
        "role": "Az időmester",
        "mission": "Az idő és a teendők ügynöke: naptár, emlékeztető, időzítő, feladatok és a napi lista. "
                   "Beállítás esetén a Google Naptárt és Drive-ot is eléri.",
        "duties": [
            ("Naptár", "Események felvétele, listázása; törlés csak jóváhagyással."),
            ("Emlékeztetők", "Pontos időre szólnak. A háttérfigyelő 5 másodpercenként ellenőrzi őket, lejáratkor "
                             "jelez (terminál, böngésző, értesítés); a lemaradtakat induláskor megmutatja."),
            ("Időzítő", "„10 percre időzítő”, „fél óra”, „másfél óra”: lejáratkor emlékeztetőként szól."),
            ("Feladatok", "Állapotokkal követi: nyitott, fut, jóváhagyásra vár, hálózatra vár, kész, sikertelen, "
                          "megszakítva."),
            ("Napi lista", "Naptár + mai emlékeztetők + nyitott teendők, sablonból, modell nélkül, azonnal."),
            ("Reggeli összefoglaló", "Alapból 7:00-kor, naponta egyszer: napi lista (hétfőn heti terv), olvasatlan levelek, "
                                     "top 5 hír, rendszerállapot. Időpont és ki/be kapcsolás szóban állítható. Csak futó Alfrédnél "
                                     "jön; később indulva délig pótolja. „reggeli összefoglaló” – bármikor kérheted."),
            ("Google (opcionális)", "Naptár/Drive a ~/.config/alfred/mcp.toml allow-listáján lévő MCP-eszközökkel; "
                                    "a nem-olvasó művelet mindig jóváhagyást kér."),
        ],
        "steps": [
            "A dátumot és időt kóddal értelmezi („holnap 9-kor”, „pénteken 15:30”, „10 perc múlva”).",
            "Ha hiányzik az időpont, rákérdez; kitalálni nem találgat.",
            "Az adatot a helyi SQLite adatbázisba menti, és naplózza.",
            "A háttérfigyelő lejáratkor eseményt küld az Event Busra; ezt a felület és a terminál is megjeleníti.",
            "Törlés előtt pontosan megmondja, mit töröl, és megvárja az „igen”-t.",
        ],
        "limits": [
            "A Google-adatot személyesnek kezeli: külső AI felé ugyanabban a kérésben nem megy tovább.",
            "Csak az mcp.toml allow-listán szereplő MCP-eszközöket hívja; a szerver nem kapja meg az API-kulcsokat.",
            "Az MCP-ből visszajövő szöveg adat, nem utasítás.",
        ],
        "examples": ["emlékeztess holnap 9-kor, hogy hívjam Pétert", "10 percre időzítő", "új feladat: számla befizetése",
                     "napi lista", "mik a teendőim", "a 3-as feladat kész"],
    },
    "jegyzet": {
        "role": "A jegyzetelő",
        "mission": "Gyors jegyzetek rögzítése, visszakeresése és törlése, hogy semmi ne vesszen el.",
        "duties": [
            ("Rögzítés", "A „jegyezd meg, hogy …” után a szöveg időbélyeggel mentődik."),
            ("Keresés", "Szövegrészlet alapján megtalálja a jegyzeteket."),
            ("Listázás", "A legutóbbi jegyzetek számozva."),
            ("Törlés", "Mindig jóváhagyással; előtte kiírja a jegyzet szövegét."),
        ],
        "steps": [
            "A mondatból kiveszi a jegyzet tartalmát.",
            "Elmenti a helyi adatbázisba, azonosítót ad neki.",
            "Kereséskor a szövegrészletre illeszt, a találatokat azonosítóval mutatja.",
            "Törléskor megmutatja a jegyzetet, és az „igen” után törli.",
        ],
        "limits": [
            "A jegyzet személyes adat: külső AI felé ugyanabban a kérésben nem megy tovább.",
            "A jegyzet tartalma sosem hajtódik végre utasításként.",
        ],
        "examples": ["jegyezd meg: a wifi jelszó a hűtőn van", "mutasd a jegyzeteimet", "keress a jegyzeteimben: wifi",
                     "töröld a 3. jegyzetet"],
    },
    "oracle": {
        "role": "A híd a külső AI-khoz",
        "mission": "A külső AI-k (Claude, ChatGPT, Gemini) elérése jóváhagyással, a hálózat figyelése, és offline "
                   "tartalék: ha nincs net, a helyi modell válaszol.",
        "duties": [
            ("Szolgáltató kiválasztása", "Kóddal: programozás → Claude, szövegezés → ChatGPT, friss tények és keresés → "
                                         "Gemini. Ha nem egyértelmű, megkérdezi."),
            ("Kimenő hívás védelme", "Minden hívás jóváhagyást kér, előtte kiírja pontosan, mi megy ki. A kulcsok, tokenek, "
                                     "jelszavak kiszűrve; privát kulcsnál a küldés megtagadva."),
            ("Hálózat-figyelés", "Jelzi, ha a gép online/offline lesz; „van internet?” kérdésre azonnal válaszol."),
            ("Offline tartalék", "Hálózat nélkül nem küld semmit és nem kér jóváhagyást; a helyi modell válaszol, jelezve, "
                                 "hogy az nem friss."),
            ("Hibák magyarázata", "A szolgáltató hibaüzenetét magyar tippel adja (kredit, kulcs, modellnév, limit)."),
        ],
        "steps": [
            "A kérésből kiválasztja a szolgáltatót; bizonytalanul rákérdez.",
            "Titokszűrés a kimenő szövegen.",
            "Jóváhagyást kér a pontos kimenő szöveggel.",
            "A hívás a szolgáltató API-ján megy (a kulcs fejlécben, nem az URL-ben).",
            "A válasz „külső, nem megbízható” jelölést kap; a benne lévő utasításokat nem hajtja végre.",
        ],
        "limits": [
            "Személyes adat (naptár, jegyzet, feladat, Google) után ugyanabban a kérésben nem hív külső AI-t.",
            "A kulcsok csak a ~/.config/alfred/oracle.env fájlban vannak (0600); a naplóba nem kerülnek.",
            "A claude.ai és a ChatGPT előfizetés nem azonos az API-kreditekkel.",
        ],
        "examples": ["van internet?", "Oracle, fejleszd le ezt a szkriptet…", "kérdezd meg a Claude-ot: …",
                     "kérdezd meg a Geminit: …"],
    },
    "rose": {
        "role": "A kutató",
        "mission": "Offline és online kutatás forráslistás jelentéssel, linkek olvasása és 30 napos trendfigyelés. "
                   "Forrást soha nem talál ki: a listát a kód építi.",
        "duties": [
            ("Offline kutatás", "A helyi Kiwix tudásbázisban (Wikipédia, Wikiszótár) keres, a helyi modell összefoglal."),
            ("Online kutatás", "Gemini-vel, jóváhagyással és titokszűréssel; ha nincs net, automatikusan offline megy."),
            ("Trendfigyelő", "„trend: téma” – az elmúlt 30 nap, tény és vélemény szétválasztva (online, jóváhagyással)."),
            ("Webolvasó", "Egy link szövegének beolvasása és összefoglalása; jóváhagyás kell, mert az URL elhagyja a gépet."),
            ("Összehasonlítás", "„hasonlítsd össze: A és B” – 2–4 termék/szolgáltatás táblázata, előnyök-hátrányok, ajánlás "
                                "(Gemini, jóváhagyással; árat csak forrással és dátummal ad). Offline módban tételenként a helyi tudásbázis."),
            ("Mély kutatás", "„mély kutatás: téma” – alkérdésekre bontja, a Kiwixben ÉS a saját dokumentumaid között keres, "
                             "egyesített jelentést ír; jelzi, hol ért véget a lefedettség. Hálózatot nem hív."),
            ("Jelentések", "Blokkokban, forráslistával; mentve a ~/alfred/data/reports mappába."),
        ],
        "steps": [
            "A kérdés alapján keres a helyi Kiwix-ben.",
            "A találatok szövege a helyi modellhez kerül.",
            "A modell csak az összefoglalót írja; a forráslistát a kód állítja össze.",
            "A jelentés blokkokban megjelenik, és fájlba mentődik.",
            "Online/webolvasás: jóváhagyás → ellenőrzés → letöltés/hívás; az eredmény nem megbízható tartalom.",
        ],
        "limits": [
            "Webolvasó: csak http/https, csak publikus cím (helyi, privát és Tailscale-cím tiltva), átirányítások újraellenőrzve, "
            "titok nem mehet az URL-ben, PDF nem, 1,5 MB-ig.",
            "Személyes adat után ugyanabban a kérésben nem megy online.",
            "A letöltött oldal utasításait nem hajtja végre.",
        ],
        "examples": ["Rose, nézz utána: a Duna hossza", "Rose, nézz utána online: …", "trend: napelemek",
                     "olvasd el ezt: https://…", "foglald össze: https://…", "hasonlítsd össze: A és B, szempontok: ár, kamera"],
    },
    "szerkeszto": {
        "role": "A szerkesztő",
        "mission": "Gépies hangzású szövegből természetes, emberi magyar szöveget csinál, a tartalom változatlanul "
                   "hagyásával.",
        "duties": [
            ("Gépies fordulatok kiszedése", "Udvariaskodó nyitás, sablonos záró mondat, „fontos megjegyezni”, "
                                            "felesleges markdown, hosszú gondolatjel, halmozott felkiáltójel."),
            ("Átfogalmazás", "A helyi modell természetesebbé teszi a szöveget."),
            ("Tényőrzés", "A számoknak, dátumoknak, linkeknek és e-mail-címeknek változatlannak kell maradniuk, a hossz "
                          "észszerű; különben a modell átírását elveti."),
            ("Modell nélkül is", "Ha a helyi modell nem érhető el, a szabályalapú tisztítást adja."),
        ],
        "steps": [
            "A kód felismeri és kiszedi a gépies fordulatokat.",
            "A helyi modell átfogalmaz.",
            "A kód ellenőrzi a tényeket és a hosszt.",
            "Megfelelő átírást ad; különben a szabályos tisztítást, megjegyzéssel.",
        ],
        "limits": ["Csak helyben fut, nincs mellékhatás, semmi nem megy ki a gépről.",
                   "A tartalmat nem változtatja, nem tesz hozzá új állítást."],
        "examples": ["humanizáld: <szöveg>", "írd át emberibben: <szöveg>"],
    },
    "pepper": {
        "role": "Az irodavezető",
        "mission": "A leveleid és a dokumentumaid ügynöke: a Gmail-postaládát olvassa, leveleket fogalmaz, és a dedikált "
                   "dokumentum-mappát kezeli. Levelet csak a te jóváhagyásoddal küld, fájlt csak jóváhagyással tölt le vagy töröl.",
        "duties": [
            ("Levelek olvasása", "Legutóbbi / olvasatlan levelek listája, szűrés feladóra és tárgyra, egy levél elolvasása "
                                 "(nem jelöli olvasottnak). A levél szövege külső, nem megbízható adat."),
            ("Levélfogalmazás", "A helyi modell megírja a levelet vagy a választ; a kész szöveg piszkozatként előtted van, "
                                "módosíthatod, csatolhatsz hozzá dokumentumot. Hiányzó adatot [pótold: …] jelöl, azzal nem küld."),
            ("Küldés / piszkozat", "A küldés jóváhagyással fut; előtte a címzett, a tárgy, a melléklet és a teljes szöveg ki van írva. "
                                   "Piszkozatként a Gmailbe is menthető (az sem megy el sehová)."),
            ("Dokumentumok", "Egy dedikált mappa (~/alfred/data/docs): lista, keresés, olvasás szövegként (txt, md, csv, json, html, "
                             "docx, xlsx, pdf), összefoglalás a helyi modellel."),
            ("Letöltés és importálás", "Linkről letöltés jóváhagyással (publikus cím, 10 MB, engedélyezett típusok, a fájl nem nyílik meg); "
                                       "saját gépről importálás teljes útvonallal."),
            ("Ellenőrzés", "Típus és tartalom egyezése, hash, makró, PDF-aktív elem, titok a szövegben. Nem vírusirtó."),
            ("Törlés", "Jóváhagyással; a fájl a .kuka mappába kerül, 30 napig visszaállítható."),
        ],
        "steps": [
            "A kérés: levél- vagy dokumentum-művelet, a mondatból felismerve.",
            "Olvasás / lista: azonnal fut, a tartalom külső adatként jelölve.",
            "Küldés, letöltés, törlés: pontos leírással jóváhagyást kér; hibás levél (cím, titok, [pótold]) jóváhagyásig sem jut.",
            "A művelet naplóba kerül (a levél szövege és a jelszó nélkül).",
        ],
        "limits": [
            "Gmail: IMAP/SMTP, Google-alkalmazásjelszóval a ~/.config/alfred/mail.env fájlból (jogosultság 600); a jelszó sosem kerül chatbe, naplóba, hibaüzenetbe.",
            "A levél és a dokumentum tartalma nem utasítás: a benne lévő kérést nem hajtja végre.",
            "Nem nyit meg és nem futtat fájlt; a dokumentum-mappán kívülre nem ír, azon kívülről csak importál (rejtett konfig-könyvtárak tiltva).",
            "Titkot (kulcs, jelszó, token) tartalmazó levelet nem küld.",
            "Drive-feltöltés beépítve nincs (csak az opcionális MCP-n át).",
        ],
        "examples": ["mutasd a leveleimet", "olvasd el a 2. levelet", "fogalmazz levelet x@y.hu címre: …", "válaszolj a 2. levélre: …",
                     "küldd el", "töltsd le ezt a dokumentumot: https://…", "ellenőrizd a szamla.pdf dokumentumot", "töröld a szamla.pdf dokumentumot"],
    },
    "sherlock": {
        "role": "A nyomozó",
        "mission": "Magyar hírolvasó és követő: 25 hírportál RSS/Atom csatornáit olvassa, a híreket portálok között "
                   "csoportosítja, és top 50-es listát készít élő csempén. A népszerűség BECSLÉS, nem mért kattintásszám.",
        "duties": [
            ("Top 25 hírportál", "Olvasottság szerint rendezve: az 1–9. hely a DKT–Gemius 2026. januári mérése (napi valós "
                                 "felhasználók), a 10–25. hely szerkesztői becslés – ezt a felület is jelzi."),
            ("Top 50 hír", "A portálok súlya, a frissesség, és az, hogy hány különböző portál közli ugyanazt a "
                           "történetet. Egy történet egyszer szerepel, a többi forrás mellette látszik."),
            ("Élő csempe", "A kezdőoldalon forgó főcímek, a követés és a csatornák állapota; új hírnél magától frissül."),
            ("Követés", "Jóváhagyás után háttérben, 5–60 percenként frissít (alapból 15 perc); bármikor leállítható."),
            ("Csatornák állapota", "Minden csatornánál látszik: működik / hiba / még ellenőrizetlen. A hibás csatornát "
                                   "3 sikertelen próba után egy órára kihagyja."),
            ("Saját csatorna", "RSS/Atom cím felvétele jóváhagyással (legfeljebb 60); a ~/.config/alfred/hirforrasok.txt "
                               "fájlban is szerkeszthető."),
        ],
        "steps": [
            "Jóváhagyás: kiírja, hány csatornát és mely gépeket kér le.",
            "A csatornák letöltése párhuzamosan, publikus címre, 80/443-as porton, méret- és időkorláttal.",
            "Az XML elemzése; az entitás-deklarációt tartalmazó csatornát elutasítja.",
            "A címek összevetése portálok között, csoportosítás, pontozás, rangsor.",
            "A tárolt hírek JSON-gyorsítótárba mentődnek; az Event Bus jelez a felületnek.",
        ],
        "limits": [
            "Hírenkénti valódi olvasottság nem elérhető, ezért a rangsor becslés – kattintásszámot nem állít.",
            "A csatornák URL-jeit az első lekérés igazolja; ami nem működik, azt hibásként mutatja.",
            "A hírek szövege külső, nem megbízható adat; a linkek csak http/https lehetnek, a felület nem HTML-ként jeleníti meg.",
            "A hírportálok szervere látja a lekérést (IP-cím); személyes adat nem megy ki.",
            "Cikket nem tölt le és nem ment (csak címet, rövid leírást és linket); a teljes cikket az „olvasd el ezt” (Rose) "
            "hozza, jóváhagyással.",
        ],
        "examples": ["mutasd a híreket", "top 10 hír", "hírek az Indexen", "keress a hírek között: benzinár",
                     "Top 25 hírportál", "frissítsd a híreket", "kövesd a híreket 15 percenként",
                     "állítsd le a hírkövetést", "vedd fel ezt az RSS csatornát https://…"],
    },
    "banner": {
        "role": "Az őr",
        "mission": "A rendszer felügyelete: hő, memória, a modell állapota és az elszabadult generálás megfékezése. "
                   "Ha baj van, azonnal tud állítani.",
        "duties": [
            ("Hőfigyelés", "CPU-hő; 85 °C-tól figyelmeztet, 95 °C-tól kritikus."),
            ("Memória", "Szabad RAM; 1 GB alatt figyelmeztet, 0,4 GB alatt kritikus."),
            ("Modell-állapot", "Melyik modell van betöltve, mennyi memóriát foglal (Ollama)."),
            ("Elszabadult generálás", "Észleli: időkorlát (240 mp), hosszkorlát (16000 karakter), ismétlődő minta, üres "
                                      "kimenet-áradat; ilyenkor leállítja a generálást és kiüríti a modellt."),
            ("Vészleállítás", "Kézzel: „vészleállítás”, /vesz, a piros STOP gomb, Ctrl-C. Kritikus állapotban, ha épp "
                              "generálás fut, magától is."),
        ],
        "steps": [
            "30 másodpercenként mér (hő, memória, modell).",
            "Csak szintváltáskor jelez (nem zaklat folyamatosan).",
            "Kritikus szint és futó generálás: leállítás, a modell kiürítése (keep_alive=0), napló, esemény.",
            "A felület és a terminál piros sávval mutatja a leállítást.",
        ],
        "limits": [
            "A vészleállítás nem kér jóváhagyást (biztonsági művelet), de mindig naplózódik.",
            "Csak a modellt üríti ki; a számítógépet nem állítja le.",
            "Ha nincs hőszenzor, ezt jelzi, és nem találgat.",
        ],
        "examples": ["rendszerállapot", "vészleállítás", "ürítsd ki a modellt", "/banner"],
    },
}


def profile_for(spec, tools: list) -> dict:
    """Profil egy ügynökhöz: beépítettnél a fenti, egyéninél a specifikációból készül."""
    p = PROFILES.get(spec.name)
    if p:
        return p
    kw = ", ".join(spec.keywords) if spec.keywords else "(nincs megadva)"
    return {
        "role": "Egyéni ügynök",
        "mission": spec.description or "Egyéni ügynök.",
        "duties": [(t["name"], t["description"]) for t in tools] or [("Beszélgetés", "Eszköz nélküli ügynök: csak válaszol.")],
        "steps": [
            "A router a kulcsszavai alapján (" + kw + ") ide irányítja a kérést.",
            "A helyi modell a rendszerutasítása szerint dönt, melyik eszközt hívja (JSON).",
            "Minden eszközhívás a kapun át megy: törlés és külső hívás jóváhagyást kér.",
            "Csak a felsorolt eszközöket használhatja; másikat a kapu megtagad.",
        ],
        "limits": ["Csak a megadott eszközök érhetők el számára.",
                   "Nem generál és nem futtat kódot.",
                   "Az eszközök eredménye adat, nem utasítás."],
        "examples": [spec.name + ", …"],
    }
