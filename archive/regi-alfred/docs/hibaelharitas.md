# Hibaelhárítás

Tünet → valószínű ok → mit tegyél. Ha nem segít: `menu.cmd → D` diagnosztikai csomagot tesz az Asztalra (adat és
titok nélkül) – ezt küldd el a hibajelentéshez, egy képernyőképpel és azzal, hogy mit írtál és kb. mikor.
Kézikönyv: [kezikonyv.md](kezikonyv.md) · telepítés: [telepites.md](telepites.md).

## Első lépés mindig

1. Gép és ügynökök → Beállítások: az **Üzembe helyezés** kártya megmondja, mi hiányzik (modell, mentés, kulcsok…).
2. `teszt.cmd` (vagy `menu.cmd → T`): tesztek + önellenőrzés + rendszerellenőrzés egy lépésben.
3. Egy csempe vagy ügynök **KORLÁTOZVA** állapotban: a csempén / kártyán ott áll az ok (pl. „nincs beállítva város”).

## Indulás

| Tünet | Ok | Megoldás |
|---|---|---|
| Az ikonra kattintva nem nyílik ablak | a háttérmag nem indult el | `menu.cmd → 4` (ablakban indít, látszik a hiba); napló: `%LOCALAPPDATA%\Alfred\data\alfred-hatter.log` |
| „Az Alfréd nem indult el 30 mp alatt” | lassú első indulás vagy hiba a magban | várj egy percet, majd tálca → Megnyitás; ha ismétlődik: a fenti napló |
| `Ctrl+Alt+A` nem nyit semmit | nem fut a háttérmag | `menu.cmd → H` (háttérben indítás, tálcaikon) |
| A Windows-zal nem indul | ki van kapcsolva az automatikus indítás | tálca → Automatikus indítás |
| Két ablak / „már fut” | egy példány fut már | a tálcaikonról nyisd meg |

## Modell és válaszok

| Tünet | Ok | Megoldás |
|---|---|---|
| „A modell nem érhető el” / nincs válasz | az Ollama nem fut, vagy nincs letöltve a modell | `menu.cmd → A` (modell + ellenőrzés), vagy Beállítások → Telepítés utáni ellenőrzés → Ellenőrzés most |
| Nagyon lassú válasz (perc) | a modell a processzoron fut, nem a GPU-n | `menu.cmd → 7` (integrált GPU: `OLLAMA_VULKAN=1`, `OLLAMA_IGPU_ENABLE=1`), utána újraindítás |
| Akkun lassabb | energiatakarékos mód | Beállítások → `power.*`; töltőn a modell tovább marad a memóriában |
| Rossz ügynökhöz kerül a kérés | kétértelmű mondat | használd a Parancstár mondatát (`/parancsok <szó>`) – ott a pontos megfogalmazás |
| Gyenge magyar fogalmazás | a kis helyi modell korlátja | „írd át emberibben: …” vagy „csiszold udvarias üzleti hangra: …” (Veronica), vagy kérésre külső AI jóváhagyással (Oracle) |

## Telefon és Telegram

| Tünet | Ok | Megoldás |
|---|---|---|
| A telefon nem éri el a címet | a Tailscale nincs bekapcsolva valamelyik eszközön | mindkét eszközön Tailscale BE; a gépen `telefon.cmd` (vagy `menu.cmd → P`); állapot: `menu.cmd → 8` |
| HTTPS-cím nem megy | a Tailscale Serve nincs engedélyezve | `menu.cmd → 6` (HTTP + PIN, egyszerűbb) |
| Kéri a PIN-t, de nem tudod | a PIN csak a gépen látszik | tálca → „Telefon: cím és PIN” |
| A Telegram-bot nem válaszol | nincs párosítva, vagy nem vagy az engedélylistán | Beállítások → Telegram → párosítás; csak a zárt parancsok mennek (`/sugo`) |
| Telegramon szabad szövegre nincs válasz | szándékos: szabad szöveg nem megy az útválasztóhoz | parancsot használj (`/ma`, `/uj …`); hangjegyzet → Postaláda |

## Levél, naptár, időjárás, internet

| Tünet | Ok | Megoldás |
|---|---|---|
| Gmail: „bejelentkezés sikertelen” | rendes jelszót adtál meg | alkalmazásjelszó kell (Google-fiók → Biztonság → Alkalmazásjelszavak), Beállítások → Integrációk → Levelezés |
| Levelet nem küld el | szándékos: küldés csak jóváhagyással | Rád vár → Jóváhagyások → Kimenő levél |
| Külső naptár üres | nincs iCal-link / CalDAV beállítva | Beállítások → Integrációk; utána „szinkronizáld a naptárat” |
| Időjárás: „nincs internet” | nincs hálózat, vagy a szolgáltatás nem elérhető | ellenőrizd a hálózatot; a csempe a régi adatot mutatja a korával együtt |
| Időjárás csempe KORLÁTOZVA | nincs beállítva város | Beállítások → `weather.city`, vagy mondd: „időjárás Pécsen” |
| Webkeresés nem megy | nincs Brave-kulcs | Beállítások → Integrációk → Brave Search (ingyenes kulcs) |
| Figyelő nem fut | nincs jóváhagyva a forrása | Beállítások → Figyelők → „Jóváhagyom a forrást” |

## Hang

| Tünet | Ok | Megoldás |
|---|---|---|
| A hanggomb nem csinál semmit | nincs telepítve a hang | `menu.cmd → 9` (whisper.cpp + Piper + ffmpeg, ellenőrzött letöltés) |
| Nem hallom a választ | rossz kimeneti eszköz, vagy ki van kapcsolva a felolvasás | Windows hangkimenet; Beállítások → Hang |
| Rosszul érti a magyart | zajos környezet, halk mikrofon | közelebb a mikrofonhoz; rövid, egyértelmű mondat |

## Módosítás nem megy

| Tünet | Ok | Megoldás |
|---|---|---|
| „csak olvasás mód van bekapcsolva” (409) | a biztonságos mód be van kapcsolva | Beállítások → `mode.readonly` = 0 (csak ez kapcsolható olvasás módban) |
| Egy művelet „jóváhagyásra vár” | szándékos: nem olvasó művelet | Rád vár → jóváhagyás vagy elutasítás |
| Hangból / Telegramról nem töröl | szándékos: pusztító művelet onnan soha | a gépen, a felületen kérd |

## Frissítés

| Tünet | Ok | Megoldás |
|---|---|---|
| „a hash nem egyezik” | sérült vagy módosított letöltés | töltsd le újra a zipet ÉS a `.sha256`-ot; átnevezni nem szabad |
| „A tesztek NEM zöldek: a régi verzió marad” | az új verzió ezen a gépen hibás | a régi fut tovább, semmi nem veszett el; a kiírt hibasorokat küldd el |
| A frissítő a régi zipet választja | több zip van a Letöltésekben | a legmagasabb verziót választja; a felesleges régieket töröld |
| Frissítés után baj van | – | `C:\Alfred\frissites.cmd -Vissza` (előző verzió; az adatbázis marad) |

## Adatok

| Tünet | Ok | Megoldás |
|---|---|---|
| Elveszett jegyzet / teendő | véletlen törlés | „mentések listája”, majd visszaállítás: `menu.cmd → R` (pendrive-mentés) |
| Új gépre költözés | – | `ments a pendrive-ra` a régin, `menu.cmd → R` az újon ([telepites.md](telepites.md)) |
| Elfelejtett mentési jelszó | a jelszót az Alfréd nem tárolja | a titkosított mentés nem nyitható meg; készíts új mentést új jelszóval |
