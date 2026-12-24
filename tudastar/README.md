# Tudástár – belépő

**Használatban van.** Új funkció vagy felület előtt nézd meg, van-e hozzá tétel. A tételek a régi Alfréd idején készültek: ahol fájlnév szerepel (például `kbase.py`), az a [régi kódra](../archive/regi-alfred/app/alfred/) mutat; hogy melyik régi eszköz mire jó, az az [eszköztárban](../eszkoztar/README.md) van.
A felhasználó olvasható változata a claude.ai-on van, az „Alfréd újraépítés” mappában. Új tétel mindkét helyre bekerül.

A beküldött képek, videók és linkek elemzése három helyre kerül. Egy anyagból több helyre is kerülhet tétel
(pl. egy karusszel felülete a frontendbe, a bemutatott eszköz a backendbe); ilyenkor a tételek hivatkoznak egymásra.

| Kategória | Mi kerül ide | Hely | Jelölés |
|---|---|---|---|
| Frontend | Kinézet, elrendezés, színek, tipográfia, mozgás, komponensek, képernyőminták | [frontend-tudastar](frontend-tudastar/README.md) | lap: `001`… (hivatkozásban `F001`), minta: `M-…` |
| Backend | Alfréd működése: funkciók, eszközök, integrációk, modellek, memória, biztonság | [backend-tudastar](backend-tudastar/README.md) | `B01`… |
| Egyéb | Munkamódszer, fejlesztési folyamat, hardver, üzemeltetés, bemutató- és tartalomötletek, olvasnivaló | [egyeb-tudastar](egyeb-tudastar/README.md) | `E01`… |

## Válogatási szabály
1. Látszik-e a felületen? → **frontend**.
2. Megváltoztatja-e, mit tud vagy hogyan dolgozik Alfréd? → **backend**.
3. Minden más, ami hasznos → **egyéb**.
4. Ami egyikbe sem hasznos (reklám, ismétlés), nem kerül be.

A tételek csak ötletek; döntés a [ROADMAP](../archive/regi-alfred/docs/ROADMAP.md)-ban és a [DONTESEK](../archive/regi-alfred/docs/DONTESEK.md)-ben születik.
Idegen munkákról kép nem kerül a repóba (nyilvános), csak leírás és forrás.
