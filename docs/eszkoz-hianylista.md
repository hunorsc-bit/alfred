# Eszköz-hiánylista ügynökönként (E2, #67)

Generálva: `python -m alfred.toolgap ../docs/eszkoz-hianylista.md` – kézzel ne szerkeszd, a forrás az `app/alfred/toolgap.py`.

Források: a [mesterprompt](terv/mesterprompt.md) alapelvei (MP1–MP14), az ügynökök szerepe (roster), a D14 döntés (új figyelők), és a gépen a kérdésnapló (célt nem talált kérések).

Szabály: ügynökönként legfeljebb 15 eszköz. Ha egy ügynök tele van, áthelyezés kell, nem 16. eszköz.

## Valós használat (kérdésnapló)

Ez a példány kérdésnapló nélkül készült (fejlesztői gép). A gépen:

```
python -m alfred.toolgap --naplo --napok 60
```

kiírja, hány célt nem talált kérés illett az egyes hiánysorokra, és ez alapján újrarangsorol.

## Rangsorolt hiánylista

| # | Ügynök | Új eszköz | Csomag | Kockázat | Forrás | Miért | Kész |
|---:|---|---|---|---|---|---|:---:|
| 1 | Friday | `task.edit` | 9.1 | helyi írás | szerep | teendő címének és határidejének módosítása – most csak törölni és újra felvenni lehet | ✅ |
| 2 | Chronos | `calendar.move` | 9.1 | jóváhagyás | szerep | esemény áthelyezése másik időpontra; külső naptárnál jóváhagyással (MP6) | ✅ |
| 3 | Chronos | `reminder.snooze` | 9.1 | helyi írás | szerep | emlékeztető elhalasztása (10 perc, 1 óra, holnap) | ✅ |
| 4 | Friday | `task.search` | 9.1 | olvas | szerep | keresés a teendők között (lezártak is) | ✅ |
| 5 | Pepper | `mail.attachments` | 9.1 | helyi írás | szerep | levél csatolmányának mentése a Dokumentumok közé (Dr. Strange olvassa); idegen tartalom: untrusted_output | ✅ |
| 6 | Gecko | `budget.set` | 9.1 | helyi írás | szerep | havi keret kategóriánként – csak helyben (pénzügyi adat soha nem megy ki) | ✅ |
| 7 | Gecko | `budget.status` | 9.1 | olvas | szerep | hol tart a havi keret, mennyi maradt | ✅ |
| 8 | Zeus | `quote.status` | 9.2 | helyi írás | szerep | ajánlat állapota: elküldve / elfogadva / elutasítva | ✅ |
| 9 | Zeus | `quote.followup` | 9.2 | helyi írás | szerep | utánkövetés: emlékeztető X nap múlva a válasz nélküli ajánlatra (levél csak piszkozat) | ✅ |
| 10 | Athena | `invoice.export` | 9.2 | helyi írás | szerep | havi számlacsomag a könyvelőnek (CSV + PDF-ek egy mappába), küldés nélkül | ✅ |
| 11 | Rocket | `spend.trend` | 9.2 | olvas | szerep | költés havonta, 12 hónapos trend beszállítóra / kategóriára | ✅ |
| 12 | Hercules | `habit.stats` | 9.3 | olvas | szerep | szokás havi kimutatása (teljesítés %, leghosszabb sorozat) | ✅ |
| 13 | Hercules | `goal.add` | 9.3 | helyi írás | szerep | cél felvétele határidővel, szokásokhoz kötve | ✅ |
| 14 | Hercules | `goal.list` | 9.3 | olvas | szerep | célok és haladás | ✅ |
| 15 | Storm | `weather.plan` | 9.3 | olvas | szerep | melyik nap a legjobb egy szabadtéri programra a 7 napból | ✅ |
| 16 | Jerome | `music.search` | 9.3 | olvas | szerep | keresés a helyi zenék között lejátszás nélkül | ✅ |
| 17 | Jerome | `playlist.make` | 9.3 | helyi írás | szerep | lejátszási lista helyi fájlokból (hangulat vagy előadó szerint) | ✅ |
| 18 | Mímir | `mimir.related` | 9.3 | olvas | MP7 | kapcsolódó tételek a tudástárban (címke + szöveg hasonlóság) – tudásbázis-építés | ✅ |
| 19 | Veronica | `text.summarize` | 9.4 | olvas | szerep | szöveg összefoglalása megadott hosszra – idegen szöveg: eszköz nélküli modellhívás | ✅ |
| 20 | Veronica | `text.check` | 9.4 | olvas | MP12 | magyar helyesírás- és egyeztetés-ellenőrzés javaslatokkal (szabályalapú + modell) | ✅ |
| 21 | Herald | `voice.transcribe` | 9.4 | helyi írás | szerep | hangfájl átírása szöveggé helyben (whisper.cpp) – jegyzetbe | ✅ |
| 22 | Herald | `voice.speak` | 9.4 | helyi írás | szerep | szöveg felolvasása hangfájlba (Piper) – helyben | ✅ |
| 23 | Hulk | `backup.verify` | 9.4 | olvas | MP8 | mentés ellenőrzése: megnyitható-e, sértetlen-e (visszaállítás előtt) | ✅ |
| 24 | Jarvis | `sys.battery` | 9.4 | olvas | szerep | akkuállapot és becsült üzemidő (Legion Go) | ✅ |
| 25 | Spectre | `asf.compare` | 9.4 | olvas | szerep | két ÁSZF / szerződésváltozat eltérései (nem jogi tanács) | ✅ |
| 26 | Sentinel | `security.report` | 9.4 | olvas | MP6 | heti biztonsági összefoglaló: jóváhagyások, elutasítások, titok- és injekció-találatok | ✅ |
| 27 | Quicksilver | `watch.mail` | E3 | olvas | D14 | levélfigyelés 30 percenként (csendes órákban szünetel); fontos levélnél Rád vár kártya | ✅ |
| 28 | Falcon | `watch.fx` | E3 | olvas | D14 | árfolyamfigyelés (MNB), küszöbnél jelzés – az Árfolyam csempe gazdája | ✅ |
| 29 | Wong | `watch.calendar` | E3 | olvas | D14 | külső naptár szinkronja 30 percenként, ütközésnél Rád vár kártya | ✅ |
| 30 | Ant-Man | `watch.inbox` | E3 | olvas | D14 | beérkező számlák figyelése (mappa / levél), a Számlasorba tesz, jóváhagyásra | ✅ |
| 31 | Forge | `watch.status` | E3 | olvas | D14 | a négy figyelő állapota egy listában (Forge indítja a figyelőket) | ✅ |

Kockázat: *olvas* – nincs jóváhagyás; *helyi írás* – csak a helyi adatbázisba/fájlba ír, visszavonható; *jóváhagyás* – külső vagy visszafordíthatatlan, kártya a Rád vár sorba (MP6).

## Áthelyezések

| Eszköz | Honnan | Hová | Csomag | Kész |
|---|---|---|---|:---:|
| `flow.list` | Athena | Forge | 9.2 | ✅ |
| `flow.run` | Athena | Forge | 9.2 | ✅ |
| `fx.history` | Gecko | Falcon | E3 | ✅ |
| `market.watch` | Gecko | Falcon | E3 | ✅ |
| `market.quote` | Gecko | Falcon | E3 | ✅ |

## Csomagok (E3, E4)

- **E3** – új figyelők (Quicksilver, Falcon, Wong, Ant-Man): `watch.mail`, `watch.fx`, `watch.calendar`, `watch.inbox`, `watch.status` (5/5 kész)
- **9.1** – napi használat: teendő, naptár, levél, pénz: `task.edit`, `calendar.move`, `reminder.snooze`, `task.search`, `mail.attachments`, `budget.set`, `budget.status` (7/7 kész)
- **9.2** – iroda: ügyfél, ajánlat, számla: `quote.status`, `quote.followup`, `invoice.export`, `spend.trend` (4/4 kész)
- **9.3** – élet: szokás, idő, zene, tudástár: `habit.stats`, `goal.add`, `goal.list`, `weather.plan`, `music.search`, `playlist.make`, `mimir.related` (7/7 kész)
- **9.4** – szöveg, hang, rendszer, biztonság: `text.summarize`, `text.check`, `voice.transcribe`, `voice.speak`, `backup.verify`, `sys.battery`, `asf.compare`, `security.report` (8/8 kész)

## Ügynökök: most → utána

| Ügynök | Most | Utána | Szabad hely | Megjegyzés |
|---|---:|---:|---:|---|
| Alfréd | 15 | 15 | 0 | tele (15); új koordinátor-képesség az E5-ben (többügynökös kérés), nem új eszközzel |
| Friday | 14 | 14 | 1 |  |
| Chronos | 14 | 14 | 1 |  |
| Gecko | 10 | 10 | 5 |  |
| Pepper | 12 | 12 | 3 |  |
| Dr. Strange | 15 | 15 | 0 | tele (15); a csatolmány-mentést Pepper adja, Dr. Strange csak olvassa |
| Rose | 15 | 15 | 0 | tele (15) |
| Vision | 13 | 13 | 2 |  |
| Veronica | 5 | 5 | 10 |  |
| Oracle | 5 | 5 | 10 | szándékosan szűk: külső AI csak kérésre, pénzügyi adat soha |
| Banner | 11 | 11 | 4 | elég (11) |
| Hulk | 6 | 6 | 9 |  |
| Stark | 15 | 15 | 0 | tele (15); új irodai formátum csak csere árán |
| Zeus | 12 | 12 | 3 |  |
| Athena | 14 | 14 | 1 |  |
| Hawkeye | 15 | 15 | 0 | tele (15) |
| Rocket | 9 | 9 | 6 |  |
| Shuri | 6 | 6 | 9 |  |
| Jarvis | 9 | 9 | 6 |  |
| Steve | 14 | 14 | 1 | 14 – szándékosan nincs önfejlesztés-eszköz (M4: jóváhagyás csak a felületen) |
| Atlas | 2 | 2 | 13 |  |
| Spectre | 2 | 2 | 13 |  |
| DocOps | 15 | 15 | 0 | tele (15) |
| Sentinel | 7 | 7 | 8 |  |
| Scout | 7 | 7 | 8 |  |
| Forge | 12 | 12 | 3 | kap 2 áthelyezett eszközt (flow.list, flow.run) Athenától, és a figyelők összesítőjét (watch.status) |
| Ultron | 6 | 6 | 9 | szándékosan szűk: engedélylistás háttérfelügyelet |
| Jerome | 12 | 12 | 3 |  |
| Hercules | 15 | 15 | 0 |  |
| Fury | 15 | 15 | 0 | tele (15) |
| Mímir | 9 | 9 | 6 |  |
| Storm | 7 | 7 | 8 |  |
| Herald | 3 | 3 | 12 |  |
| Thor | 10 | 10 | 5 | E1-ben ébredt, 10 eszköz – használat után bővül |
| Quicksilver | 1 | 1 | 14 | figyelő (E3) |
| Falcon | 4 | 4 | 11 | figyelő (E3) |
| Wong | 2 | 2 | 13 | figyelő (E3) |
| Ant-Man | 1 | 1 | 14 | figyelő (E3) |

## Ellenőrzés

Rendben: egyik ügynök sem lépi át a 15-öt, nincs foglalt eszköznév.
