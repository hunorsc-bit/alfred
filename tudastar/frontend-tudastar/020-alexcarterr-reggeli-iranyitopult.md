# 020 – „Öt AI-projekt egy hétvége alatt” (TikTok @alex.carterr_, 59 mp) + hangügynök-gömb (@kevinfremon)

- **Állapot:** ötlet. Funkcionális tételek: [backend B26–B27](../backend-tudastar/README.md), céges rész: [egyéb E13](../egyeb-tudastar/README.md).

## A) Reggeli irányítópult („Good morning, Alex”)
Világos, levegős, egy oszlopban olvasható reggeli lap:
- **Fejléc:** köszöntés + dátum + „Daily” jelvény jobbra.
- **Négy blokk egymás mellett:** Mai napirend (időpont + esemény), **Top prioritások** (pipálható lista), Olvasatlan levelek
  (feladó + idő), Esedékes feladatok.
- **Csatlakoztatott eszközök** sora ikonokkal (Gmail, Naptár, Notion, Drive, Slack…).
- **AI-összefoglaló** pár pontban („2 megbeszélésed és 1 fókuszblokkod van”, „a Q2 javaslat 2 nap múlva esedékes”) +
  „Kérdezz bármit” gomb.

Alfrédban: ez a **Ma** nézet világos változata – a mostani csempék helyett **négy fix blokk + egy AI-összefoglaló**.
- **M-REGGELILAP** – köszöntés · napirend · top 3 · olvasatlan · esedékes · 3 pontos AI-összefoglaló · „Kérdezz”.

## B) „Kérdezz bármit” forrásokkal
A saját könyvtárból válaszol, és **kiírja a forrásokat** („7 forrás a könyvtáradból: Deep Work, Atomic Habits, Flow…”,
„Összes forrás megtekintése”). Bal oldalt mappák (Szerződések, Biztosítás, Pénzügy, Egészség, Számlák…), jobbra csevegés.
- **M-FORRASLISTA** – a válasz alatt a felhasznált források listája, egy kattintással megnyithatók (Alfréd tudástár, `kbase.py`).

## C) Hangügynök-gömb (@kevinfremon, „Trillion”, 3 perc)
Sötét képernyő közepén **világító, lebegő részecskegömb**, ami beszéd közben mozog; Claude Code + egy felhős hangszolgáltatás
(Deepgram) adja a hangot. Felületi tanulság: a gömb **a hang állapotát mutatja** (figyel / gondolkodik / beszél).
- **M-HANGGOMB** – a HUD magja hangállapot szerint vált (M-ORB, 019): nyugalom → figyel → gondolkodik → beszél; csökkentett mozgásnál színváltás.
