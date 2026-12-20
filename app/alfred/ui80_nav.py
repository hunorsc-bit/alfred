"""UI-80 F3: navigáció – 8 főpont, 71 menüpont (a terv 6.3 JSON-ja), három forma a téma `layout` mezője szerint.

- A régi VIEWS-azonosítók megmaradnak (6.4 leképezés: `view`, fülenként `tabs[].view`).
- Még nem létező oldal menüpontja „Hamarosan” üres állapotot kap: nem rejtett, és nincs rajta kitalált tartalom
  (csak a tervezett fülek felirata és a gazda-ügynök valós widgetjei).
- Ctrl K: a parancssor alatt elírástűrő menü- és fülkeresés (saját kód, A5); kedvencek: max. 6, csak ezen az eszközön.
- Telefon (≤ 820 px): alsó sáv Ma · Rád vár · hang · Munka · Több; a Több teljes képernyős lap.
Eltérés a 6.3-tól: az Áttekintés két plusz fület kap – Widgetek (a felhasználó kérése) és Kijelző mód (a 6.4 hud-sora).
F6 (A3 = HUD): az Áttekintés alapnézete a Jarvis HUD (hud80), mellette Csempék és Csapatszoba; Összefoglalók = Napilap;
Beszélgetés › Alfréd mellett Beszélgetés-első fül; a régi 2.6-os HUD a Gép › Megjelenítés alá került.
"""
import json

NAV80 = [{'id': 'ma',
  'label': 'Ma',
  'lead': 'Friday',
  'groups': [{'title': None,
              'items': [{'id': 'ma.attekintes',
                         'label': 'Áttekintés',
                         'agent': 'Alfréd',
                         'tabs': [{'label': 'Kijelző mód', 'view': 'hud80'},
                                  {'label': 'Csempék', 'view': 'home'},
                                  {'label': 'Alap'},
                                  {'label': 'Jarvis'},
                                  {'label': 'Fekete lyuk'},
                                  {'label': 'Csempék szerkesztése'},
                                  {'label': 'Widgetek', 'view': 'widgets'},
                                  {'label': 'Csapatszoba', 'view': 'squad'}],
                         'view': 'hud80'},
                        {'id': 'ma.teendok',
                         'label': 'Teendők',
                         'agent': 'Friday',
                         'tabs': [{'label': 'Ma'},
                                  {'label': 'Holnap'},
                                  {'label': 'A héten'},
                                  {'label': 'Később'},
                                  {'label': 'Kész'}],
                         'view': 'tasks'},
                        {'id': 'ma.naptar',
                         'label': 'Naptár',
                         'agent': 'Chronos',
                         'tabs': [{'label': 'Nap', 'view': 'calendar'},
                                  {'label': 'Hét'},
                                  {'label': 'Hónap'},
                                  {'label': 'Tervező', 'view': 'planner'}],
                         'view': 'calendar'},
                        {'id': 'ma.emlekeztetok-es-idozitok',
                         'label': 'Emlékeztetők és időzítők',
                         'agent': 'Chronos',
                         'tabs': [{'label': 'Aktív'}, {'label': 'Ismétlődő'}, {'label': 'Időzítők'}]},
                        {'id': 'ma.fokuszido',
                         'label': 'Fókuszidő',
                         'agent': 'Friday',
                         'tabs': [{'label': 'Most'}, {'label': 'Előzmények'}]},
                        {'id': 'ma.osszefoglalok',
                         'label': 'Összefoglalók',
                         'agent': 'Friday',
                         'tabs': [{'label': 'Napilap', 'view': 'paper'},
                                  {'label': 'Lista', 'view': 'brief'},
                                  {'label': 'Reggeli'},
                                  {'label': 'Esti'},
                                  {'label': 'Heti'}],
                         'view': 'paper'}]}]},
 {'id': 'rad-var',
  'label': 'Rád vár',
  'lead': 'Alfréd',
  'groups': [{'title': None,
              'items': [{'id': 'rad-var.minden-dontes',
                         'label': 'Minden döntés',
                         'agent': 'Alfréd',
                         'tabs': [{'label': 'Sürgős'}, {'label': 'Ma'}, {'label': 'Később'}],
                         'view': 'rad'},
                        {'id': 'rad-var.jovahagyasok',
                         'label': 'Jóváhagyások',
                         'agent': 'Alfréd',
                         'tabs': [{'label': 'Kimenő levél'}, {'label': 'Külső AI'}, {'label': 'Fájlírás'}, {'label': 'Futtatás'}],
                         'view': 'rad'},
                        {'id': 'rad-var.szamla-ellenorzes',
                         'label': 'Számla-ellenőrzés',
                         'agent': 'Gecko',
                         'tabs': [{'label': 'Bizonytalan mezők'}, {'label': 'Eltérések'}],
                         'view': 'rad'},
                        {'id': 'rad-var.kutatasi-lepesek',
                         'label': 'Kutatási lépések',
                         'agent': 'Rose',
                         'tabs': [{'label': 'Online keresés'}, {'label': 'Külső AI'}],
                         'view': 'rad'},
                        {'id': 'rad-var.frissitesek-telepitese',
                         'label': 'Frissítések telepítése',
                         'agent': 'Ultron',
                         'tabs': [{'label': 'Letöltve'}, {'label': 'Megjegyzések'}],
                         'view': 'rad'},
                        {'id': 'rad-var.dontesnaplo',
                         'label': 'Döntésnapló',
                         'agent': 'Alfréd',
                         'tabs': [{'label': 'Jóváhagyott'}, {'label': 'Elutasított'}],
                         'view': 'mem'}]}]},
 {'id': 'beszelgetes',
  'label': 'Beszélgetés',
  'lead': 'Pepper',
  'groups': [{'title': 'Csatornák',
              'items': [{'id': 'beszelgetes.alfred',
                         'label': 'Alfréd',
                         'agent': 'Alfréd',
                         'tabs': [{'label': 'Beszélgetés', 'view': 'chat'},
                                  {'label': 'Beszélgetés-első', 'view': 'talk'},
                                  {'label': 'Új beszélgetés'},
                                  {'label': 'Előzmények'},
                                  {'label': 'Stílus'}],
                         'view': 'chat'},
                        {'id': 'beszelgetes.hangvezerles',
                         'label': 'Hangvezérlés',
                         'agent': 'Herald',
                         'tabs': [{'label': 'Nyomógombos beszéd'}, {'label': 'Felolvasás'}, {'label': 'Hangok'}]},
                        {'id': 'beszelgetes.levelezes',
                         'label': 'Levelezés',
                         'agent': 'Pepper',
                         'tabs': [{'label': 'Beérkezett'},
                                  {'label': 'Fontos'},
                                  {'label': 'Piszkozatok'},
                                  {'label': 'Küldésre vár'},
                                  {'label': 'Elküldött'}]},
                        {'id': 'beszelgetes.postalada',
                         'label': 'Postaláda',
                         'agent': 'Forge',
                         'tabs': [{'label': 'Ütemezett eredmények'}, {'label': 'Figyelők jelzései'}],
                         'view': 'inbox'},
                        {'id': 'beszelgetes.telegram',
                         'label': 'Telegram',
                         'agent': 'Alfréd',
                         'tabs': [{'label': 'Parancsok'}, {'label': 'Napló'}],
                         'view': 'settings',
                         'find': 'Telegram'}]},
             {'title': 'Szövegek',
              'items': [{'id': 'beszelgetes.szovegmuhely',
                         'label': 'Szövegműhely',
                         'agent': 'Veronica',
                         'tabs': [{'label': 'Átfogalmazás'}, {'label': 'Rövidítés'}, {'label': 'Vágólap-csiszoló'}]},
                        {'id': 'beszelgetes.angol',
                         'label': 'Angol',
                         'agent': 'Shuri',
                         'tabs': [{'label': 'Levél-ellenőrzés'},
                                  {'label': 'Fordítás'},
                                  {'label': 'Szókártyák'},
                                  {'label': 'Kvíz'}]},
                        {'id': 'beszelgetes.kulso-ai',
                         'label': 'Külső AI',
                         'agent': 'Oracle',
                         'tabs': [{'label': 'Claude'}, {'label': 'ChatGPT'}, {'label': 'Gemini'}, {'label': 'Előzmények'}]}]}]},
 {'id': 'munka',
  'label': 'Munka',
  'lead': 'Athena',
  'groups': [{'title': None,
              'items': [{'id': 'munka.munka-attekintes',
                         'label': 'Munka áttekintés',
                         'agent': 'Athena',
                         'tabs': [{'label': 'Mai munka'}, {'label': 'Esedékes'}, {'label': 'Késések'}]}]},
             {'title': 'Beszerzés és pénz',
              'items': [{'id': 'munka.beszerzes',
                         'label': 'Beszerzés',
                         'agent': 'Hawkeye',
                         'tabs': [{'label': 'Beszállítók'},
                                  {'label': 'Ajánlatkérés'},
                                  {'label': 'Összevetés'},
                                  {'label': 'Megrendelések'},
                                  {'label': 'Visszaigazolások'},
                                  {'label': 'Késések'}],
                         'view': 'buy'},
                        {'id': 'munka.szamlak',
                         'label': 'Számlák',
                         'agent': 'Gecko',
                         'tabs': [{'label': 'Számlasor'},
                                  {'label': 'Háromutas egyeztetés'},
                                  {'label': 'Esedékesség'},
                                  {'label': 'Archívum'}]},
                        {'id': 'munka.elemzesek',
                         'label': 'Elemzések',
                         'agent': 'Rocket',
                         'tabs': [{'label': 'Költés'},
                                  {'label': 'Árelőzmény'},
                                  {'label': 'ABC-elemzés'},
                                  {'label': 'Megtakarítás'}]},
                        {'id': 'munka.jelentesek',
                         'label': 'Jelentések',
                         'agent': 'Athena',
                         'tabs': [{'label': 'Napi'}, {'label': 'Heti'}, {'label': 'Havi'}, {'label': 'Exportok'}],
                         'view': 'reports'}]},
             {'title': 'Ügyfelek és papírok',
              'items': [{'id': 'munka.ugyfelek-es-ajanlatok',
                         'label': 'Ügyfelek és ajánlatok',
                         'agent': 'Zeus',
                         'tabs': [{'label': 'Ügyfelek'}, {'label': 'Árlista'}, {'label': 'Ajánlatok'}]},
                        {'id': 'munka.dokumentumok',
                         'label': 'Dokumentumok',
                         'agent': 'Stark',
                         'tabs': [{'label': 'Új dokumentum'},
                                  {'label': 'OCR és mezők'},
                                  {'label': 'Összevetés'},
                                  {'label': 'Kitakarás'},
                                  {'label': 'Sablonok'}]},
                        {'id': 'munka.szerzodesek',
                         'label': 'Szerződések',
                         'agent': 'Spectre',
                         'tabs': [{'label': 'Ellenőrzőlista'}, {'label': 'Ellenőrzött szerződések'}]}]},
             {'title': 'Eszközök',
              'items': [{'id': 'munka.folyamatok-es-lancok',
                         'label': 'Folyamatok és láncok',
                         'agent': 'Athena',
                         'tabs': [{'label': 'Futó láncok'}, {'label': 'Javaslatok'}, {'label': 'Fájlrendezés'}]},
                        {'id': 'munka.szamolok',
                         'label': 'Számolók',
                         'agent': 'Gecko',
                         'tabs': [{'label': 'Árfolyam'},
                                  {'label': 'ÁFA'},
                                  {'label': 'Mértékegység'},
                                  {'label': 'Munkanap'},
                                  {'label': 'Adószám és IBAN'},
                                  {'label': 'Incoterms'}]},
                        {'id': 'munka.kodolas',
                         'label': 'Kódolás',
                         'agent': 'Steve',
                         'tabs': [{'label': 'Új szkript'}, {'label': 'Szkriptek'}, {'label': 'Homokozó'}]}]}]},
 {'id': 'tudas',
  'label': 'Tudás',
  'lead': 'Dr. Strange',
  'groups': [{'title': None,
              'items': [{'id': 'tudas.kereses-mindenben',
                         'label': 'Keresés mindenben',
                         'agent': 'Dr. Strange',
                         'tabs': [{'label': 'Mind'},
                                  {'label': 'Jegyzetek'},
                                  {'label': 'Dokumentumok'},
                                  {'label': 'Levelek'},
                                  {'label': 'Web'}]}]},
             {'title': 'Tár',
              'items': [{'id': 'tudas.tudasbazisok',
                         'label': 'Tudásbázisok',
                         'agent': 'Dr. Strange',
                         'tabs': [{'label': 'Gyűjtemények'}, {'label': 'Kiwix-letöltés'}, {'label': 'Indexelés'}],
                         'view': 'kb'},
                        {'id': 'tudas.jegyzetek',
                         'label': 'Jegyzetek',
                         'agent': 'Dr. Strange',
                         'tabs': [{'label': 'Mind'}, {'label': 'Címkék'}, {'label': 'Kitűzött'}],
                         'view': 'notes'},
                        {'id': 'tudas.dokumentumtar',
                         'label': 'Dokumentumtár',
                         'agent': 'DocOps',
                         'tabs': [{'label': 'Mind'}, {'label': 'Besorolás'}, {'label': 'Duplikátumok'}]},
                        {'id': 'tudas.mentett-weboldalak', 'label': 'Mentett weboldalak', 'agent': 'Scout', 'tabs': []},
                        {'id': 'tudas.emlekek',
                         'label': 'Emlékek',
                         'agent': 'Dr. Strange',
                         'tabs': [{'label': 'Rólam'},
                                  {'label': 'Ügynökök emlékei'},
                                  {'label': 'Döntések'},
                                  {'label': 'Jóváhagyásra vár'}],
                         'view': 'mem'}]},
             {'title': 'Világ',
              'items': [{'id': 'tudas.kutatas',
                         'label': 'Kutatás',
                         'agent': 'Rose',
                         'tabs': [{'label': 'Új kutatás'}, {'label': 'Jelentések'}, {'label': 'Források'}],
                         'view': 'kb'},
                        {'id': 'tudas.hirek',
                         'label': 'Hírek',
                         'agent': 'Vision',
                         'tabs': [{'label': 'Top 50', 'view': 'news'},
                                  {'label': 'Portálok'},
                                  {'label': 'Követett témák'},
                                  {'label': 'Hírtérkép', 'view': 'world'}],
                         'view': 'news'},
                        {'id': 'tudas.trendek',
                         'label': 'Trendek',
                         'agent': 'Atlas',
                         'tabs': [{'label': 'Követett témák'}, {'label': 'Heti összevetés'}]}]},
             {'title': None, 'items': [{'id': 'tudas.otletek', 'label': 'Ötletek', 'agent': 'Thor', 'tabs': []}]}]},
 {'id': 'eletem',
  'label': 'Életem',
  'lead': 'Fury',
  'groups': [{'title': None,
              'items': [{'id': 'eletem.kapcsolatok',
                         'label': 'Kapcsolatok',
                         'agent': 'Fury',
                         'tabs': [{'label': 'Mind'},
                                  {'label': 'Kit hívj fel'},
                                  {'label': 'Születésnapok'},
                                  {'label': 'Ajándékötletek'},
                                  {'label': 'Tartozások'}]},
                        {'id': 'eletem.szokasok',
                         'label': 'Szokások',
                         'agent': 'Hercules',
                         'tabs': [{'label': 'Ma'}, {'label': 'Sorozatok'}, {'label': 'Statisztika'}]},
                        {'id': 'eletem.naplo-es-hangulat',
                         'label': 'Napló és hangulat',
                         'agent': 'Hercules',
                         'tabs': [{'label': 'Bejegyzések'}, {'label': 'Hangulatgörbe'}]},
                        {'id': 'eletem.szemelyes-penzugyek',
                         'label': 'Személyes pénzügyek',
                         'agent': 'Gecko',
                         'tabs': [{'label': 'Kiadások'}, {'label': 'Havi összegzés'}, {'label': 'Kategóriák'}]},
                        {'id': 'eletem.idojaras',
                         'label': 'Időjárás',
                         'agent': 'Storm',
                         'tabs': [{'label': 'Most'},
                                  {'label': '7 nap'},
                                  {'label': 'Levegő és pollen'},
                                  {'label': 'Mit vegyek fel'},
                                  {'label': 'Mint tavaly'}]},
                        {'id': 'eletem.arfolyam-es-piac',
                         'label': 'Árfolyam és piac',
                         'agent': 'Falcon',
                         'tabs': [{'label': 'MNB'}, {'label': 'EKB'}, {'label': '30 napos trend'}, {'label': 'Figyelt devizák'}]},
                        {'id': 'eletem.zene',
                         'label': 'Zene',
                         'agent': 'Jerome',
                         'tabs': [{'label': 'Könyvtár'}, {'label': 'Hangulat szerint'}, {'label': 'Rádiók'}]}]}]},
 {'id': 'figyelok',
  'label': 'Figyelők',
  'lead': 'Forge',
  'groups': [{'title': None,
              'items': [{'id': 'figyelok.elo-allapot',
                         'label': 'Élő állapot',
                         'agent': 'Forge',
                         'tabs': [{'label': 'Mind'}, {'label': 'Utolsó és következő frissítés'}, {'label': 'Hibák'}]}]},
             {'title': 'Állandó ügynökök',
              'items': [{'id': 'figyelok.levelfigyelo',
                         'label': 'Levélfigyelő',
                         'agent': 'Quicksilver',
                         'tabs': [{'label': 'Fiókok'}, {'label': 'Címkézés'}, {'label': 'Csendes órák'}]},
                        {'id': 'figyelok.idojaras-figyelo',
                         'label': 'Időjárás-figyelő',
                         'agent': 'Storm',
                         'tabs': [{'label': 'Helyek'}, {'label': 'Küszöbök'}]},
                        {'id': 'figyelok.arfolyamfigyelo',
                         'label': 'Árfolyamfigyelő',
                         'agent': 'Falcon',
                         'tabs': [{'label': 'Devizák'}, {'label': 'Riasztási küszöbök'}]},
                        {'id': 'figyelok.hirfigyelo',
                         'label': 'Hírfigyelő',
                         'agent': 'Vision',
                         'tabs': [{'label': 'Portálok'}, {'label': 'Követett témák'}]},
                        {'id': 'figyelok.trendfigyelo', 'label': 'Trendfigyelő', 'agent': 'Atlas', 'tabs': [{'label': 'Témák'}]},
                        {'id': 'figyelok.weboldal-figyelo',
                         'label': 'Weboldal-figyelő',
                         'agent': 'Scout',
                         'tabs': [{'label': 'Oldalak'}, {'label': 'Változások'}]},
                        {'id': 'figyelok.naptar-szinkron',
                         'label': 'Naptár-szinkron',
                         'agent': 'Wong',
                         'tabs': [{'label': 'Források'}, {'label': 'Ütközések'}]},
                        {'id': 'figyelok.beerkezo-mappa',
                         'label': 'Beérkező mappa',
                         'agent': 'Ant-Man',
                         'tabs': [{'label': 'Mappák'}, {'label': 'Levélmellékletek'}]}]},
             {'title': 'Motor',
              'items': [{'id': 'figyelok.utemezes',
                         'label': 'Ütemezés',
                         'agent': 'Forge',
                         'tabs': [{'label': 'Feladatok'}, {'label': 'Előzmények'}]},
                        {'id': 'figyelok.hattermunkak',
                         'label': 'Háttérmunkák',
                         'agent': 'Ultron',
                         'tabs': [{'label': 'Felügyelet'}, {'label': 'Mentések'}, {'label': 'Frissítés letöltése'}]}]}]},
 {'id': 'gep',
  'label': 'Gép és ügynökök',
  'lead': 'Banner',
  'groups': [{'title': 'Ügynökök',
              'items': [{'id': 'gep.ugynokok',
                         'label': 'Ügynökök',
                         'agent': 'Alfréd',
                         'tabs': [{'label': 'Fő ügynökök', 'view': 'agents', 'cat': 'fo'},
                                  {'label': 'Al-ügynökök', 'view': 'agents', 'cat': 'al'},
                                  {'label': 'Állandó ügynökök', 'view': 'agents', 'cat': 'allando'},
                                  {'label': 'Csapattérkép', 'view': 'team'}],
                         'view': 'agents'},
                        {'id': 'gep.eszkoztar',
                         'label': 'Eszköztár',
                         'agent': 'Alfréd',
                         'tabs': [{'label': 'Kiosztás'}, {'label': 'Korlátok (max. 15)'}],
                         'view': 'tools'}]},
             {'title': 'Rendszer',
              'items': [{'id': 'gep.rendszerallapot',
                         'label': 'Rendszerállapot',
                         'agent': 'Banner',
                         'tabs': [{'label': 'Gép'}, {'label': 'Modell'}, {'label': 'Energia'}, {'label': 'Alfréd-mérleg'}],
                         'view': 'settings',
                         'find': 'Energia'},
                        {'id': 'gep.karbantartas',
                         'label': 'Karbantartás',
                         'agent': 'Hulk',
                         'tabs': [{'label': 'Mentés'}, {'label': 'Diagnosztika'}, {'label': 'Visszaállítás'}]},
                        {'id': 'gep.modulok',
                         'label': 'Modulok',
                         'agent': 'Banner',
                         'tabs': [{'label': 'Telepített'}, {'label': 'Telepítés'}]},
                        {'id': 'gep.frissitesek',
                         'label': 'Frissítések',
                         'agent': 'Ultron',
                         'tabs': [{'label': 'Verzió'}, {'label': 'Visszaállás'}],
                         'view': 'settings',
                         'find': 'Frissítés'}]},
             {'title': 'Biztonság',
              'items': [{'id': 'gep.biztonsag',
                         'label': 'Biztonság',
                         'agent': 'Sentinel',
                         'tabs': [{'label': 'Titokkeresés'},
                                  {'label': 'Injekciószűrés'},
                                  {'label': 'Naplókeresés'},
                                  {'label': 'Homokozó'}]},
                        {'id': 'gep.jogosultsagok',
                         'label': 'Jogosultságok',
                         'agent': 'Sentinel',
                         'tabs': [{'label': 'Mátrix'}, {'label': 'Titkok'}],
                         'view': 'settings',
                         'find': 'Jogosultságok'}]},
             {'title': 'Beállítás',
              'items': [{'id': 'gep.integraciok',
                         'label': 'Integrációk',
                         'agent': 'Banner',
                         'tabs': [{'label': 'Levél'},
                                  {'label': 'Naptár'},
                                  {'label': 'Todoist'},
                                  {'label': 'Trello'},
                                  {'label': 'Brave'},
                                  {'label': 'Telegram'},
                                  {'label': 'Tailscale'}],
                         'view': 'settings',
                         'find': 'Integrációk'},
                        {'id': 'gep.beallitasok',
                         'label': 'Beállítások',
                         'agent': 'Banner',
                         'tabs': [{'label': 'Általános'},
                                  {'label': 'Megjelenés'},
                                  {'label': 'Hang'},
                                  {'label': 'Telefon'},
                                  {'label': 'Alvó mód'},
                                  {'label': 'Nyelv'}],
                         'view': 'settings'},
                        {'id': 'gep.kezikonyv',
                         'label': 'Kézikönyv',
                         'agent': 'Alfréd',
                         'tabs': [{'label': 'Kézikönyv'}, {'label': 'Telepítés'}, {'label': 'Hibaelhárítás'}],
                         'view': 'manual'},
                        {'id': 'gep.pc-vezerles',
                         'label': 'PC-vezérlés',
                         'agent': 'Jarvis',
                         'tabs': [{'label': 'Engedélyek'}, {'label': 'Előzmények'}]},
                        {'id': 'gep.megjelenites',
                         'label': 'Megjelenítés',
                         'agent': 'Banner',
                         'tabs': [{'label': 'Kijelző mód', 'view': 'kiosk'},
                                  {'label': 'Univerzum', 'view': 'universe'},
                                  {'label': 'Töltőképernyő', 'view': 'boot'},
                                  {'label': 'Holografikus HUD', 'view': 'hud'},
                                  {'label': 'Dizájnrendszer', 'view': 'ds'}],
                         'view': 'kiosk'}]}]}]

MAX_FAV = 6
LAYOUTS = ("sidebar", "rail", "top")


def items():
    return [i for m in NAV80 for g in m["groups"] for i in g["items"]]


NAV80_CSS = r'''
/* ---------- UI-80 F3: navigáció ---------- */
html[data-nav] .areas{display:none!important}
#nav80{display:flex;flex-direction:column;gap:2px;width:100%;min-height:0}
.n80-m{display:flex;align-items:center;gap:12px;min-height:44px;padding:0 12px;border-radius:12px;color:var(--rail-ink);font:inherit;font-size:15px;
 background:none;border:0;cursor:pointer;width:100%;text-align:left;position:relative}
.n80-m:hover{background:var(--white-a08);color:var(--rail-on-bg)}
.n80-m.on{background:var(--rail-on-bg);color:var(--rail-on-ink);font-weight:600}
.n80-m svg{flex:none}
.n80-bd{margin-left:auto;min-width:20px;height:20px;border-radius:10px;background:var(--crit);color:var(--on-strong);font-size:11.5px;font-weight:700;display:grid;place-items:center;padding:0 6px}
.n80-sub{display:flex;flex-direction:column;padding:2px 0 8px 22px}
.n80-gt{color:var(--rail-dim);font-size:10.5px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;padding:10px 12px 3px}
.n80-i{display:flex;align-items:center;gap:6px;min-height:34px;padding:0 12px;border-radius:9px;color:var(--rail-ink2);font:inherit;font-size:14px;text-align:left;
 background:none;border:0;cursor:pointer;width:100%}
.n80-i:hover{color:var(--rail-on-bg);background:var(--white-a06)}
.n80-i.on{color:var(--rail-on-bg);font-weight:600;background:var(--white-a12)}
.n80-t{all:unset;box-sizing:border-box;display:flex;align-items:center;min-height:32px;padding:0 12px 0 30px;border-radius:9px;color:var(--rail-ink2);font-size:13px;cursor:pointer;position:relative}
.n80-t::before{content:'';position:absolute;left:16px;top:50%;width:8px;height:1px;background:currentColor;opacity:.7}
.n80-t:hover{color:var(--rail-on-bg);background:var(--white-a06)}.n80-t:focus-visible{outline:2px solid var(--acc);outline-offset:-2px}
.n80-t.on{color:var(--rail-on-bg);font-weight:600;background:var(--white-a12)}
.n80-soon{margin-left:auto;font-size:10.5px;opacity:.8;font-weight:400}
.n80-hint{color:var(--rail-dim);font-size:12px;line-height:1.45;padding:12px 10px 0;margin:0}
#nav80 button:focus-visible,#nav80sub button:focus-visible,#atabs button:focus-visible,.n80-sheet button:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
/* oldalsáv (236 px) */
html[data-nav=side] .shell{grid-template-columns:236px minmax(0,1fr)}
html[data-nav=side] .rail{width:236px;align-items:stretch;padding:16px 10px;overflow-y:auto;scrollbar-width:thin}
/* ikonsáv (92 px, ikon + 11 px felirat) */
html[data-nav=rail] .shell{grid-template-columns:92px minmax(0,1fr)}
html[data-nav=rail] .rail{width:92px;padding:14px 6px;align-items:center;overflow-y:auto;scrollbar-width:none}
html[data-nav=rail] .rail .lrow{padding:0 0 6px;justify-content:center}
html[data-nav=rail] .rail .lrow .brand,html[data-nav=rail] .n80-hint{display:none}
html[data-nav=rail] .n80-m{flex-direction:column;justify-content:center;gap:3px;min-height:58px;padding:6px 2px;font-size:11px;line-height:1.15;text-align:center}
html[data-nav=rail] .n80-bd{position:absolute;top:4px;right:12px;min-width:16px;height:16px;font-size:10px;margin:0}
/* felső sáv (64 px) */
html[data-nav=top] .shell{grid-template-columns:minmax(0,1fr)}
html[data-nav=top] .rail{position:sticky;top:0;z-index:30;height:64px;width:auto;flex-direction:row;align-items:center;padding:0 12px;border-radius:20px;gap:12px}
html[data-nav=top] .rail .lrow{padding:0;flex:none}
html[data-nav=top] #navs{display:flex;flex-direction:row;flex:1;min-width:0;margin:0}
html[data-nav=top] #nav80{flex-direction:row;gap:4px;overflow-x:auto;scrollbar-width:none;align-items:center}
html[data-nav=top] .n80-m{width:auto;flex:none;font-size:14px;gap:8px}
html[data-nav=top] .n80-hint{display:none}
/* telefon: alsó sáv 5 elemmel */
html[data-nav=phone] #nav80{flex-direction:row;justify-content:space-around;align-items:center}
html[data-nav=phone] .n80-m{flex-direction:column;gap:2px;font-size:11px;color:var(--rail-ink2);width:62px;min-height:54px;padding:0;justify-content:center;text-align:center}
html[data-nav=phone] .n80-m.on{color:var(--rail-on-bg);background:none}
html[data-nav=phone] .n80-bd{position:absolute;top:2px;right:8px;min-width:16px;height:16px;font-size:10px;margin:0}
html[data-nav=phone] .n80-hint{display:none}
/* a főpont menüpontjai sávként (ikonsáv, felső sáv, telefon) */
#nav80sub{display:none}
html[data-nav=rail] #nav80sub,html[data-nav=top] #nav80sub,html[data-nav=phone] #nav80sub{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;padding:2px}
#nav80sub button{flex:none;min-height:40px;padding:0 14px;border-radius:12px;border:1px solid var(--line);background:var(--card);color:var(--ink);font:inherit;font-size:13.5px;cursor:pointer;white-space:nowrap}
#nav80sub button.on{background:var(--acc);border-color:var(--acc);color:var(--on-acc);font-weight:600}
#nav80sub button .n80-soon{margin-left:6px}
#nav80sub .n80-tx{border-style:dashed;font-size:12.5px;padding:0 11px}
.n80-sheet .row button.sub{border-style:dashed;font-size:13px;color:var(--dim)}
#b-back{display:inline-flex;align-items:center;gap:4px;min-height:40px;padding:0 12px;border-radius:12px;border:1px solid var(--line);background:var(--card);color:var(--ink);font:inherit;font-size:13.5px;cursor:pointer;flex:none}
#b-back[hidden]{display:none}
@media (max-width:820px){#b-back{width:44px;min-height:44px;padding:0;justify-content:center;font-size:18px}#b-back .lbl{display:none}}
#nav80sub .sep{flex:none;width:1px;background:var(--line);margin:8px 2px}
/* fülek az oldal tetején + kedvenc-kapcsoló */
#atabs{display:flex!important;align-items:center}
.n80-tl{display:flex;gap:4px;align-items:center}
#atabs[hidden]{display:none!important}
#pair63{display:none!important}
#atabs .n80-star{color:var(--dim);font-weight:600}
#atabs .n80-star[aria-pressed=true]{color:var(--ink)}
/* Hamarosan */
.n80-soonp{max-width:980px;display:flex;flex-direction:column;gap:12px}
.n80-soonp h2{font-size:26px;margin:0}
.n80-crumb{font-size:13px;color:var(--dim)}
.n80-tag{display:inline-block;width:fit-content;padding:4px 10px;border-radius:999px;background:var(--acc-soft);color:var(--ink);font-size:12px;font-weight:700;letter-spacing:.04em}
.n80-chips{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.n80-chip{display:inline-flex;min-height:28px;align-items:center;padding:0 10px;border-radius:999px;border:1px dashed var(--line);font-size:12.5px;color:var(--dim)}
/* Több: teljes képernyős lap */
.n80-sheet{position:fixed;inset:0;z-index:80;background:var(--bg);color:var(--ink);overflow:auto;padding:12px 16px calc(28px + env(safe-area-inset-bottom));display:flex;flex-direction:column;gap:16px}
.n80-sheet>header{display:flex;align-items:center;gap:10px;position:sticky;top:-12px;background:var(--bg);padding:10px 0;z-index:1}
.n80-sheet>header h2{font-size:22px;margin:0;flex:1}
.n80-sheet>header button{min-height:44px;min-width:44px;border-radius:12px;border:1px solid var(--line);background:var(--card);color:var(--ink);font:inherit;cursor:pointer}
.n80-sheet input{min-height:46px;border-radius:12px;border:1px solid var(--line);background:var(--card);color:var(--ink);padding:0 14px;font:inherit;font-size:15px;width:100%}
.n80-sheet section h3{display:flex;align-items:center;gap:8px;font-size:16px;margin:0 0 4px}
.n80-sheet .n80-gt{color:var(--dim);padding:8px 0 4px}
.n80-sheet .row{display:flex;flex-wrap:wrap;gap:6px}
.n80-sheet .row button{min-height:44px;padding:0 14px;border-radius:12px;border:1px solid var(--line);background:var(--card);color:var(--ink);font:inherit;font-size:14px;cursor:pointer;text-align:left}
.n80-sheet .row button.on{background:var(--acc);border-color:var(--acc);color:var(--on-acc)}
/* Ctrl K: menü- és fültalálatok */
.cmd{position:relative}
#n80-sug{position:absolute;left:0;right:0;top:calc(100% + 6px);z-index:60;background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:14px;
 box-shadow:0 12px 32px var(--black-a18);padding:6px;list-style:none;margin:0}
#n80-sug[hidden]{display:none}
#n80-sug li{display:flex;gap:10px;align-items:center;padding:9px 10px;border-radius:9px;cursor:pointer;font-size:14px}
#n80-sug li[aria-selected=true],#n80-sug li:hover{background:var(--acc-soft)}
#n80-sug small{color:var(--dim);margin-left:auto;font-size:12px;text-align:right}
#n80-sug .n80-sh{color:var(--dim);font-size:11.5px;padding:4px 10px;cursor:default}
#n80-sug .n80-sh:hover{background:none}
'''

NAV80_JS = (
    "\n/* ---------- UI-80 F3: navigáció (8 főpont, 71 menüpont) ---------- */\n"
    "const NAV80=" + json.dumps(NAV80, ensure_ascii=False, separators=(",", ":")) + ",N80MAX=" + str(MAX_FAV) + ";\n"
) + r'''
const N80={cur:null,cat:'fo',fav:[],sel:-1,res:[]};const N80I=[];
for(const m of NAV80)for(const g of m.groups)for(const it of g.items){it.main=m;it.group=g.title;N80I.push(it)}
const n80Item=id=>N80I.find(i=>i.id===id)||null;
const n80Views=i=>[i.view,...i.tabs.map(t=>t.view)].filter(Boolean);
/* U4 (#76): a menüpont fülein lévő többi nézet alpontként is megjelenik (oldalsáv, felső sáv, Több lap) – így minden nézet ≤ 2 lépés */
function n80Subs(it){const seen=new Set([it.view]);return it.tabs.filter(t=>t.view&&!t.cat&&!seen.has(t.view)&&seen.add(t.view))}
function n80SubBtns(it,cur,cls){return n80Subs(it).map(t=>{const on=it===cur&&view===t.view,a={class:cls+(on?' on':''),'data-i':it.id,'data-v':t.view,onclick:()=>n80Open(it,t)};
 if(on)a['aria-current']='page';return h('button',a,t.label)})}
try{N80.fav=JSON.parse(localStorage.getItem('alfred_fav80')||'[]').filter(id=>n80Item(id)).slice(0,N80MAX)}catch(e){N80.fav=[]}
try{N80.cur=sessionStorage.getItem('alfred_nav80')||null}catch(e){}
function n80Save(){try{sessionStorage.setItem('alfred_nav80',N80.cur||'')}catch(e){}}
/* melyik menüpont aktív: a legutóbb választott, ha a nézet hozzá tartozik; különben az első, amelyikhez tartozik */
function n80Pick(v){if(v==='soon')return;const c=n80Item(N80.cur);if(c&&n80Views(c).includes(v))return;
 const i=N80I.find(i=>i.view===v)||N80I.find(i=>n80Views(i).includes(v));N80.cur=i?i.id:null;n80Save()}
function n80Open(it,tab){N80.cur=it.id;n80Save();if(tab&&tab.cat)N80.cat=tab.cat;const v=(tab&&tab.view)||it.view;
 if(v){go(v);if(it.find)setTimeout(()=>n80Find(it.find),350)}else go('soon')}
function n80Find(t){const s=$('v-'+view);if(!s)return;const e=[...s.querySelectorAll('h2,h3')].find(x=>x.textContent.includes(t));
 if(e)e.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})}
function n80Main(m){const c=n80Item(N80.cur);if(c&&c.main===m&&n80Mode()!=='side'){n80Open(c);return}
 const it=m.groups.flatMap(g=>g.items).find(i=>i.view)||m.groups[0].items[0];n80Open(it)}
function n80Mode(){if(!matchMedia('(min-width:821px)').matches)return 'phone';
 const t=typeof THEMES80!=='undefined'?THEMES80.find(x=>x.id===document.documentElement.dataset.theme):null,l=(t&&t.layout)||'sidebar';
 if(l==='sidebar')return matchMedia('(min-width:1101px)').matches?'side':'rail';return l==='top'?'top':'rail'}
const n80Lbl=s=>s.replace(' (alszik)','');
function n80MainBtn(m,cm){const on=m===cm,a={class:'n80-m'+(on?' on':''),'data-m':m.id,'aria-label':m.label+(m.id==='rad-var'&&RAD.n?' – '+RAD.n+' döntés':''),onclick:()=>n80Main(m)};
 if(on)a['aria-current']='page';
 return h('button',a,ico80('nav-'+m.id,20),h('span',{class:'lbl'},m.label),m.id==='rad-var'&&RAD.n?h('span',{class:'n80-bd','aria-hidden':'true'},String(RAD.n)):null)}
function n80ItemBtn(it,cur,cls){const on=it===cur&&!n80Subs(it).some(t=>t.view===view),a={class:(cls||'n80-i')+(on?' on':''),'data-i':it.id,onclick:()=>n80Open(it)};if(on)a['aria-current']='page';
 return h('button',a,h('span',{},n80Lbl(it.label)),it.view?null:h('span',{class:'n80-soon'},/alszik/.test(it.label)?'alszik':'hamarosan'))}
function n80Render(){const box=$('nav80');if(!box)return;const mode=n80Mode();document.documentElement.dataset.nav=mode;
 const cur=n80Item(N80.cur),cm=cur?cur.main:(view==='rad'?NAV80[1]:NAV80[0]);box.textContent='';
 if(mode==='phone'){const by=id=>NAV80.find(m=>m.id===id);
  box.append(n80MainBtn(by('ma'),cm),n80MainBtn(by('rad-var'),cm),micBtn(),n80MainBtn(by('munka'),cm),
   h('button',{class:'n80-m','data-m':'tobb','aria-label':'Több – minden oldal',onclick:()=>n80Sheet()},ico80('more',20),h('span',{class:'lbl'},'Több')))}
 else{
  if(mode==='side'&&N80.fav.length){box.append(h('div',{class:'n80-gt'},'Kedvencek'));for(const id of N80.fav)box.append(n80ItemBtn(n80Item(id),cur))}
  for(const m of NAV80){box.append(n80MainBtn(m,cm));
   if(mode==='side'&&m===cm){const sub=h('div',{class:'n80-sub',role:'group','aria-label':m.label});
    for(const g of m.groups){if(g.title)sub.append(h('div',{class:'n80-gt'},g.title));for(const it of g.items)sub.append(n80ItemBtn(it,cur),...n80SubBtns(it,cur,'n80-t'))}
    box.append(sub)}}
  box.append(h('p',{class:'n80-hint'},'Ctrl K: bármelyik menüpont, fül vagy parancs'))}
 const sb=$('nav80sub');if(sb){sb.textContent='';if(mode!=='side'){sb.setAttribute('aria-label',cm.label);
  cm.groups.forEach((g,gi)=>{if(gi&&g.items.length)sb.append(h('span',{class:'sep','aria-hidden':'true'}));for(const it of g.items)sb.append(n80ItemBtn(it,cur,'x'),...n80SubBtns(it,cur,'x n80-tx'))});
  const on=sb.querySelector('.on');if(on)try{on.scrollIntoView({block:'nearest',inline:'nearest'})}catch(e){}}}
 n80Tabs(cur)}
function n80Tabs(cur){const t=$('atabs');if(!t)return;t.textContent='';t.removeAttribute('role');t.hidden=!cur;if(!cur)return;
 const seen=new Set(),k=x=>x.view+(x.cat?':'+x.cat:''),tabs=cur.tabs.filter(x=>x.view&&!seen.has(k(x))&&seen.add(k(x)));
 /* U7: a fülek külön tablistben – a Kedvenc gomb nem fül (aria-required-children) */
 if(tabs.length>1){const tl=h('div',{role:'tablist',class:'n80-tl','aria-label':n80Lbl(cur.label)});t.append(tl);
  for(const x of tabs){const on=x.view===view&&(!x.cat||x.cat===N80.cat);tl.append(h('button',{role:'tab',class:on?'on':'','aria-selected':on?'true':'false',onclick:()=>n80Open(cur,x)},x.label))}}
 const f=N80.fav.includes(cur.id);
 t.append(h('button',{class:'n80-star','aria-pressed':String(f),title:f?'Levétel a kedvencek közül':'Kitűzés a kedvencek közé (max. '+N80MAX+')',onclick:()=>n80Fav(cur.id)},(f?'★':'☆')+' Kedvenc'))}
function n80Back(){const b=$('b-back');if(!b)return;const ok=navCanBack();b.hidden=!ok;
 const p=(history.state||{}).prev;b.setAttribute('aria-label',ok&&p?'Vissza: '+p:'Vissza');b.title=ok&&p?'Vissza: '+p+' (Alt+←, kontroller B)':'Vissza'}
/* U5: telepített webalkalmazásban (iOS-en nincs rendszer-vissza) a bal szélről jobbra húzás = egységes vissza */
function n80Edge(){const sa=()=>matchMedia('(display-mode: standalone)').matches||navigator.standalone===true;let g=null;
 addEventListener('touchstart',e=>{const t=e.touches[0];g=e.touches.length===1&&t.clientX<24&&sa()&&!document.querySelector('.n80-sheet,.x-sheet-bg,.x-modal-bg,.modal,dialog[open]')?{x:t.clientX,y:t.clientY,t:Date.now()}:null},{passive:true});
 addEventListener('touchend',e=>{if(!g)return;const t=e.changedTouches[0],dx=t.clientX-g.x,dy=Math.abs(t.clientY-g.y),ok=dx>70&&dy<50&&Date.now()-g.t<700;g=null;if(ok)navBack()},{passive:true})}
/* U6: teljes képernyős mód (Kijelző, Töltőképernyő, Univerzum) alatt a takart keret nem kap fókuszt (Tab, kontroller) */
const N80IN=[];
function n80Inert(){while(N80IN.length)N80IN.pop().inert=false;
 const fs=document.querySelector('.view.on .ks,.view.on .bt')||(document.body.classList.contains('uni-on')&&$('v-universe'));
 if(!fs||!fs.isConnected)return;for(let a=fs;a&&a!==document.body;a=a.parentElement)for(const s of a.parentElement.children)
  if(s!==a&&!s.inert&&!/^(SCRIPT|STYLE)$/.test(s.tagName)){s.inert=true;N80IN.push(s)}}
function n80Fav(id){const i=N80.fav.indexOf(id);if(i>=0)N80.fav.splice(i,1);else{if(N80.fav.length>=N80MAX){toast('Legfeljebb '+N80MAX+' kedvenc tűzhető ki.');return}N80.fav.push(id)}
 try{localStorage.setItem('alfred_fav80',JSON.stringify(N80.fav))}catch(e){}n80Render()}
/* billentyű és kontroller: nyilak a menüben, Enter nyit, Esc bezár */
function n80Keys(e){const box=e.currentTarget,B=[...box.querySelectorAll('button')].filter(b=>b.getClientRects().length);const i=B.indexOf(document.activeElement);if(i<0)return;
 const hor=box.id==='nav80sub'||['top','phone'].includes(document.documentElement.dataset.nav);
 const nx={ArrowDown:hor?0:1,ArrowUp:hor?0:-1,ArrowRight:hor?1:0,ArrowLeft:hor?-1:0}[e.key];
 if(nx){e.preventDefault();B[(i+nx+B.length)%B.length].focus()}else if(e.key==='Home'){e.preventDefault();B[0].focus()}else if(e.key==='End'){e.preventDefault();B[B.length-1].focus()}}
/* „Hamarosan”: még nem létező oldal – valós állapot, kitalált tartalom nélkül */
function n80Soon(){const s=$('v-soon');if(!s)return;const it=n80Item(N80.cur);s.textContent='';
 if(!it||it.view){s.append(h('div',{class:'n80-soonp'},h('h2',{},'Hamarosan'),h('p',{class:'dim'},'Válassz menüpontot.')));return}
 const sl=/alszik/.test(it.label),T=$('title');if(T)T.textContent=n80Lbl(it.label);
 s.append(h('div',{class:'n80-soonp'},h('div',{class:'n80-crumb'},it.main.label+(it.group?' › '+it.group:'')+' › '+n80Lbl(it.label)),
  h('span',{class:'n80-tag'},sl?'ALSZIK':'HAMAROSAN'),h('h2',{},n80Lbl(it.label)),
  h('p',{},sl?it.agent+' alszik: ennek az oldalnak most nincs adata és eszköze.':'Ez az oldal még nem készült el. Addig nem mutatunk kitalált tartalmat.'),
  it.tabs.length?h('div',{class:'n80-chips'},h('span',{class:'dim'},'Tervezett fülek:'),it.tabs.map(t=>h('span',{class:'n80-chip'},t.label))):null,
  h('div',{id:'n80-ag'},h('p',{class:'dim'},h('span',{},'Gazda-ügynök:'),' ',it.agent))));
 n80SoonAg(it)}
async function n80SoonAg(it){if(typeof w80Load!=='function'||typeof w80Agent!=='function')return;try{await w80Load()}catch(e){return}
 const box=$('n80-ag'),a=(W80.ag||[]).find(x=>x.name===it.agent);if(!box||!a||N80.cur!==it.id||view!=='soon')return;
 const el=w80Agent(a);if(el)box.append(h('p',{class:'dim'},'Addig a gazda-ügynök élő widgetjei:'),el)}
/* Több: teljes képernyős lap (telefon) */
function n80Sheet(){const old=document.querySelector('.n80-sheet');if(old){old.remove();const b=document.querySelector('[data-m=tobb]');if(b)b.focus();return}
 const cur=n80Item(N80.cur),close=()=>n80Sheet(),list=h('div',{style:'display:flex;flex-direction:column;gap:18px'});
 const pick=(it,tab)=>{close();n80Open(it,tab)};
 const draw=q=>{list.textContent='';
  if(q&&q.trim().length>1){const r=n80Search(q);list.append(h('section',{},h('div',{class:'row'},r.length?r.map(e=>h('button',{onclick:()=>pick(e.it,e.tab)},(e.tab?e.tab.label+' · ':'')+n80Lbl(e.it.label))):[h('span',{class:'dim'},'Nincs találat.')])));return}
  if(N80.fav.length)list.append(h('section',{},h('h3',{},'Kedvencek'),h('div',{class:'row'},N80.fav.map(id=>{const it=n80Item(id);return h('button',{class:it===cur?'on':'',onclick:()=>pick(it)},n80Lbl(it.label))}))));
  for(const m of NAV80)list.append(h('section',{},h('h3',{},ico80('nav-'+m.id,20),m.label),
   ...m.groups.map(g=>h('div',{},g.title?h('div',{class:'n80-gt'},g.title):null,h('div',{class:'row'},g.items.flatMap(it=>[h('button',{class:it===cur?'on':'','data-i':it.id,onclick:()=>pick(it)},n80Lbl(it.label)+(it.view?'':' · '+(/alszik/.test(it.label)?'alszik':'hamarosan'))),
    ...n80Subs(it).map(t=>h('button',{class:'sub','data-v':t.view,'aria-label':n80Lbl(it.label)+' › '+t.label,onclick:()=>pick(it,t)},t.label))]))))))};
 const q=h('input',{type:'search',placeholder:'Keresés a menüben…','aria-label':'Keresés a menüben',oninput:()=>draw(q.value)});
 const sh=h('div',{class:'n80-sheet',role:'dialog','aria-modal':'true','aria-label':'Minden oldal',onkeydown:e=>{if(e.key==='Escape'){e.preventDefault();close()}}},
  h('header',{},h('h2',{},'Minden oldal'),h('button',{'aria-label':'Bezárás',onclick:close},'✕')),q,list);
 draw('');document.body.append(sh);q.focus()}
/* Ctrl K: elírástűrő keresés minden menüpontban és fülben */
const n80N=s=>s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'');
function n80Lev(a,b){const m=a.length,n=b.length;let p=Array.from({length:n+1},(_,j)=>j);
 for(let i=1;i<=m;i++){const c=[i];for(let j=1;j<=n;j++)c[j]=Math.min(p[j]+1,c[j-1]+1,p[j-1]+(a[i-1]===b[j-1]?0:1));p=c}return p[n]}
function n80Score(q,t){q=n80N(q).trim();t=n80N(t);if(!q)return 0;const i=t.indexOf(q);if(i===0)return 100;if(i>0)return 90-Math.min(i,30)/3;
 const W=q.split(/\s+/).filter(Boolean),T=t.split(/[^a-z0-9]+/).filter(Boolean);let s=0;
 for(const w of W){const tol=w.length>=7?2:w.length>=4?1:0;let b=0;for(const x of T){const d=Math.min(n80Lev(w,x.slice(0,w.length)),n80Lev(w,x));if(d<=tol)b=Math.max(b,60-d*12)}if(!b)return 0;s+=b}
 return s/W.length}
const N80IDX=[];for(const it of N80I){N80IDX.push({it,txt:n80Lbl(it.label),ctx:it.main.label});for(const t of it.tabs)N80IDX.push({it,tab:t,txt:t.label,ctx:it.main.label+' › '+n80Lbl(it.label)})}
function n80Search(q){return N80IDX.map(e=>({e,s:Math.max(n80Score(q,e.txt),n80Score(q,e.ctx+' '+e.txt)*.85)-(e.tab?5:0)})).filter(x=>x.s>0)
 .sort((a,b)=>b.s-a.s).slice(0,7).map(x=>x.e)}
function n80Sug(){const inp=$('cmd-in'),ul=$('n80-sug');if(!inp||!ul)return;const q=inp.value;ul.textContent='';
 N80.res=q.trim().length>1?n80Search(q):[];N80.sel=Math.min(N80.sel,N80.res.length-1);ul.hidden=!N80.res.length;inp.setAttribute('aria-expanded',String(!!N80.res.length));
 if(!N80.res.length)return;ul.append(h('li',{class:'n80-sh',role:'presentation'},'Menü és fülek · ↓ választ, Enter megnyit · Enter nélküle: parancs Alfrédnak'));
 N80.res.forEach((e,i)=>ul.append(h('li',{role:'option',id:'n80-o'+i,'aria-selected':String(i===N80.sel),onmousedown:ev=>{ev.preventDefault();n80SugGo(i)}},
  ico80(e.tab?'arrow':'nav-'+e.it.main.id,16),h('span',{},e.tab?e.tab.label:n80Lbl(e.it.label)),h('small',{},e.ctx))));
 if(N80.sel>=0)inp.setAttribute('aria-activedescendant','n80-o'+N80.sel);else inp.removeAttribute('aria-activedescendant')}
function n80SugGo(i){const e=N80.res[i],inp=$('cmd-in');if(!e)return;inp.value='';N80.sel=-1;n80Sug();inp.blur();n80Open(e.it,e.tab)}
(()=>{VIEWS.push(['soon','Hamarosan','home']);const s=document.createElement('section');s.className='view';s.id='v-soon';$('v-home').after(s);
 const nb=h('button',{class:'nb nsec',id:'nb-soon','aria-label':'Hamarosan',hidden:true,onclick:()=>go('soon')});const mo=$('nb-more');if(mo)mo.before(nb);else if($('navs'))$('navs').append(nb);
 const navs=$('navs');if(navs){const box=h('div',{id:'nav80',role:'navigation','aria-label':'Főmenü'});box.addEventListener('keydown',n80Keys);navs.append(box)}
 const top=document.querySelector('.main>header.top');
 if(top){const bb=h('button',{id:'b-back',type:'button',hidden:true,onclick:()=>navBack()},h('span',{'aria-hidden':'true'},'←'),h('span',{class:'lbl'},'Vissza'));top.prepend(bb)}
 if(top){const sb=h('nav',{id:'nav80sub','aria-label':'Menüpontok'});sb.addEventListener('keydown',n80Keys);top.after(sb)}
 const inp=$('cmd-in'),form=$('cmd');
 if(inp&&form){const ul=h('ul',{id:'n80-sug',role:'listbox','aria-label':'Menü és fülek',hidden:true});form.append(ul);
  inp.setAttribute('role','combobox');inp.setAttribute('aria-controls','n80-sug');inp.setAttribute('aria-autocomplete','list');inp.setAttribute('aria-expanded','false');
  inp.addEventListener('input',()=>{N80.sel=-1;n80Sug()});inp.addEventListener('blur',()=>setTimeout(()=>{ul.hidden=true;inp.setAttribute('aria-expanded','false')},120));
  inp.addEventListener('focus',()=>n80Sug());
  inp.addEventListener('keydown',e=>{if(ul.hidden||!N80.res.length)return;
   if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();const n=N80.res.length;N80.sel=e.key==='ArrowDown'?(N80.sel+1)%n:(N80.sel<=0?n-1:N80.sel-1);n80Sug()}
   else if(e.key==='Enter'&&N80.sel>=0){e.preventDefault();n80SugGo(N80.sel)}
   else if(e.key==='Escape'){e.preventDefault();ul.hidden=true;N80.sel=-1}})}
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&document.querySelector('.n80-sheet'))n80Sheet()});
 navRender=n80Render;aSheet=n80Sheet;RENDER.soon=n80Soon;
 {const _g=go;go=function(v){n80Pick(v);const r=_g.apply(this,arguments);n80Back();setTimeout(n80Inert,80);return r}}
 window.addEventListener('popstate',()=>setTimeout(()=>{n80Back();n80Inert()},80));
 n80Edge();
 {const _s=setTheme;setTheme=function(){const r=_s.apply(this,arguments);n80Render();return r}}
 matchMedia('(min-width:1101px)').addEventListener('change',()=>n80Render());
 n80Pick(view);n80Render()})();
'''
