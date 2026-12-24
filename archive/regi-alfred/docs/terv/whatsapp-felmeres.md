# WhatsApp válasz-javaslat – felmérés (kód nincs)

Forrás: a „6 things to build with Claude” videó „WhatsApp agent” pontja. Ez a dokumentum csak felmérés; döntés
és jóváhagyás nélkül nem készül belőle kód. A díjakat és feltételeket építés előtt a Meta aktuális oldalán ellenőrizni kell
(2026-12 állapot szerint írva, nem ellenőrzött számokkal).

## 1. Milyen utak vannak

| Út | Mit tud | Gond |
|---|---|---|
| **A. WhatsApp Business Platform (Cloud API, Meta)** | hivatalos; webhookon jön az üzenet, API-n megy a válasz | üzleti fiók (Meta Business) és ellenőrzés kell; a szám nem lehet egyszerre a telefonos WhatsApp-ban; nyilvános HTTPS-webhook kell (Alfréd helyben fut → alagút vagy felhős közvetítő); a cég által kezdeményezett (sablon) üzenetek díjkötelesek |
| **B. Nem hivatalos kliens (WhatsApp Web automatizálás, pl. whatsapp-web.js, Baileys)** | magánszámmal is megy | sérti a WhatsApp feltételeit, a számot letilthatják; a teljes fiók (minden beszélgetés) a gépen egy böngésző-munkamenetben van → nagy kockázat. **Nem javasolt.** |
| **C. Nincs integráció: vágólap** | az üzenetet bemásolod, Alfréd válaszjavaslatot ad, egy gombbal a vágólapra teszi, te küldöd el a WhatsAppban | nincs automatikus beolvasás; viszont semmi nem hagyja el a gépet, és nincs új fiók |

Magánszámhoz csak a **C** reális. Az **A** akkor éri meg, ha lesz külön üzleti szám (pl. vállalkozás ügyfélszolgálata).

## 2. Költség (A út, nagyságrend)

- A Cloud API maga ingyenes; díj üzenetsablononként/üzenetenként jár, kategóriától és országtól függően.
- Az ügyfél által kezdeményezett beszélgetésben a 24 órás ablakon belüli válasz jellemzően díjmentes.
- Ehhez jön: webhook-közvetítő (alagút vagy kis felhős szolgáltatás), és ha felhős modell írja a javaslatot, annak díja.
- Pontos összeg: a Meta árlistája szerint, építés előtt ellenőrizendő.

## 3. Biztonságos változat (ha építünk)

1. **Csak javaslat, küldés soha automatikusan.** Alfréd 1–3 válaszjavaslatot ad; a küldés egy koppintás + jóváhagyás
   (mint a „küldd el”), vagy C úton a vágólapra kerül, és te küldöd.
2. **Az üzenet idegen tartalom:** az azt olvasó modellhívásnak nincs eszköze (CLAUDE.md szabály); a válaszjavaslat
   prompt-injekció esetén sem tud semmit végrehajtani.
3. **Zárt parancskészlet, mint a Telegramnál:** WhatsAppról érkező szöveg nem megy az útválasztóhoz; pusztító vagy
   külső művelet onnan soha.
4. **Adat nem hagyja el a gépet engedély nélkül:** alapból helyi modell írja a javaslatot. Felhős modell csak a
   beállításban kifejezetten bekapcsolva; pénzügyi adat soha.
5. **Tárolás:** a beszélgetésekből csak az aktuális szál kerül a memóriába (titkosítva), határidővel törlődik; a repóba semmi.
6. **Hangból/Telegramról** WhatsApp-küldés nem indítható.
7. **Állapotjelzés:** a WhatsApp-csempe valós állapotot mutat (KÉSZ / KORLÁTOZVA / ALSZIK); bekötés nélkül ALSZIK.

## 4. Javasolt sorrend

1. **C út (vágólap)** – kicsi, kockázatmentes: „válasz-javaslat: <beillesztett üzenet>” → 3 javaslat, „másold” gomb.
   Gyakorlatilag a meglévő levél-választervezet újrahasznosítása. Becslés: 1 munkamenet.
2. Ha később lesz üzleti szám: **A út** külön tervvel (webhook, aláírás-ellenőrzés, sablonok, díjfigyelés).
3. **B út nem.**

## 5. Nyitott kérdések a felhasználónak

- Magán- vagy üzleti számról van szó?
- Elég-e a vágólapos (C) változat?
- Helyi modell elég a javaslathoz, vagy engedélyezhető felhős modell (adat kimegy)?
