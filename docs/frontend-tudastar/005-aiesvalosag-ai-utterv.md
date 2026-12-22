# 005 – „AI-tanulási útterv 2026 – 12 AI-készség” karusszel (TikTok @aiesvalosag, Kudosy)

- **Forrás:** TikTok képes karusszel, @aiesvalosag (Kudosy), 7 kép, **magyar nyelvű**. Feltöltve: 2026-12-20.
- **Állapot:** ötlet
- Tartalmi tételek: [backend](../backend-tudastar/README.md) (B16–B17), [egyéb](../egyeb-tudastar/README.md) (E04).

Ez az első **magyar** minta: jól látszik rajta, hogyan fest a magyar szöveg (ő, ű, hosszú összetett szavak:
„Eszközök összefűzése”, „LLM-üzemeltetés”) nagy, szoros címsorban – Alfréd felületéhez közvetlenül tanulságos.

## Vizuális rendszer

| Elem | Leírás |
|---|---|
| Témák | borító és zárólap sötét (`#151830` éjkék), belső lapok világos törtfehér (`#f8f8f8`) – **egy rendszer, két mód** |
| Fejléc | NAGYBETŰS, ritkított monospace sor, bal oldalon függőleges vonal: „│ AI-TANULÁSI ÚTTERV”, jobbra „12 KÉSZSÉG · 2026” |
| Lábléc | márkanév + nyíl (↗) balra, „02 / 07” lapszámláló monospace-ben jobbra |
| Borító | óriás korall szám „12” (`#ed817c`), alatta vastag fehér cím, halványabb alcím, rövid vastag vonal; **jobb szélen 01–12 számozott fülsor**, az aktív korall |
| Fejezetcím | „1. Promptírás” – a sorszám **saját színt** kap fejezetenként (kék, zöld, okker, piros, lila…), a cím fekete, szoros |
| Folyamatábra | 3–4 lépés nyilakkal; **pasztell** dobozok/körök vékony, azonos árnyalatú kerettel (kék `#e3e8f2`, zöld `#e1eee5`, bézs `#f4e9d6`, rózsa), az **utolsó lépés sötét kitöltésű** (`#18172e`) – az eredmény mindig kiemelt |
| Eszközsor | „ESZKÖZÖK” monospace címke + pontokkal elválasztott lista |
| Egyedi grafikák | csúszka (Általános → Testreszabott → **Szakértő**), hanghullám → feldolgozás → avatár, rétegzett rombuszok (4 szint), sötét lapon **3 mutatós mérőóra** (pontosság / késleltetés / költség, „a magasabb / alacsonyabb a jobb”) |

## Mit érdemes átvenni

### M-FOLYAM – pasztell lépések, sötét eredmény (legerősebb)
Alfréd munkafolyamatai (`flows.py`, tervező mód) így mutathatók: minden lépés pasztell doboz, a kész eredmény sötét.
Futás közben az aktuális lépés kerete erősebb. Egyben a „mit csinált Alfréd” (M-ESZKOZKARTYA, 003) kibontott nézete.

### M-FULSOR – számozott fülsor a szélen
A borító jobb szélén lévő 01–12 fülsor: Alfrédban hosszú, lépésekből álló folyamatok (beállítás, `setupflow.py`;
üzembe helyezés) navigációja, vagy a napi összefoglaló teendőinek ugrósávja (M-SORSZAM-mal, 003).

### M-MERO3 – három mérőóra „melyik irány a jó” felirattal
Pontosság / késleltetés / költség, mindegyik alatt: „a magasabb a jobb” / „az alacsonyabb a jobb”. Alfréd Rendszer
képernyőjén a modell állapotára (helyi modell válaszideje, külső hívások költsége) – a felirat miatt laikusnak is
érthető. Rokona: M-GYURUMERO (003).

### M-SZINT-CSUSZKA – háromállású szintcsúszka
Általános → Testreszabott → Szakértő. Alfrédban: **önállósági szint** ügynökönként (csak javasol → kérdez, majd
csinál → magától csinál, kockázatos műveletnél mindig kérdez). Illik a PERMISSIONS-modellhez – a csúszka csak
megjelenítés, a szabályokat nem írja felül.

### M-FEJLEC-MONO – monospace fejléc- és láblécsor
„│ RÁD VÁR · 3” / „02 / 07”: ritkított monospace címkék a képernyő tetején és alján. Nyugodt, rendezett keret.

### M-FEJEZETSZIN – fejezetenként saját színű sorszám
Csak a szám színes, minden más semleges. Alfrédban ügynökönkénti szín a címkéken – kevés színes felülettel.

## Illesztés Alfrédhoz
- A két mód (sötét borító, világos belső) pont Alfréd világos/sötét témájának mintája: ugyanazok a formák, csak a
  felület vált.
- A pasztell kitöltéseken a fekete szöveg jól olvasható; a színes sorszámokat (pl. `#506d9c`) csak nagy méretben
  szabad szövegszínnek használni.
- A Napilap téma ma Georgia serifet használ; a hosszú magyar címek ebben a szoros, groteszk betűben jobban
  működnek – betűtípus-próba kell (ő/ű ékezetek, szoros betűköz).
