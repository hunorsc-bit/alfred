# 029 – Napi tervező alkalmazás (videó)

Forrás: TikTok, @ethereallunica, 15 másodperc, 2026-12-25-én érkezett. A saját „Routine Tracker” alkalmazását mutatja egy laptopon. Forráskód, licenc nincs megadva, ezért csak a funkciói adtak ötletet: a kinézete, a rajzai és a szövegei az övé.

- **Állapot:** beépítve (0.5.0, 02 Magánközpont), saját megjelenéssel: a nap a kezdőlap óriásbetűivel, a hét napjai fémszintű fiolák, a napirend mellett higanyszál fut a mostani időig.

## Mit látunk
Kilenc lap egy fülsoron: Ma, Munka, Naptár, Bevásárlás, Önápolás, Edzés, Jegyzetfüzet, Pénz, Szabályok. A Ma lapon napi haladás százalékban, hétsáv, három részhaladás, időrendes napirend pipákkal, követők, szokások, közelgő dolgok.

## Mit vettünk át (funkciót, nem kinézetet)
| Minta | Mi ez | Hol van nálunk |
|---|---|---|
| M-NAPISZAM | A nap minden pipálható tétele egyetlen számban, területenként bontva | Ma, fejléc |
| M-HETSAV | A hét napjai egymás mellett, mindegyiken látszik, mennyi lett kész | Ma, Rutin |
| M-ATHOZOTT | Ami tegnapról maradt, külön listában, egy gombbal mára tehető | Teendők |
| M-ETRENDRACS | Heti étrend napi oszlopokban, az előző hét másolásával | Bevásárlás |
| M-MARAD | A hónap egyetlen fő száma: mennyi marad, alatta mire ment | Pénz |

Nem vettük át: termékek nyilvántartása, lépésszám (nincs mért adatunk hozzá).
