# 017 – Két videó: stílusirányzatok és mikrointerakciók

## A) Stílusirányzatok (TikTok @andreedelucaa, 12 mp)
Gyors felsorolás példaképekkel: **Flat, Glassmorphism, Neumorphism, Skeuomorphism, Minimalism, Brutalist, Hand-drawn**.
A legtöbb már a 013 stílustérképben szerepel; új:
- **Brutalist** (nyers, óriás betű, rácsot törő elrendezés, pl. Gumroad, SanDisk): Alfrédhoz **nem** – nyugtalan, titkári hangnemhez nem illik.
- **Hand-drawn** (rajzolt illusztrációk, firkák): legfeljebb üres állapotokban egy-egy kis rajz; fő stílusnak nem.
- **Flat**: a mostani világos téma alapja; rendben.
Következtetés változatlan (013): Spatial / Jarvis HUD + Bento + Minimal.

## B) Ingyenes mikrointerakció-könyvtár (TikTok @adrien.ninet, 24 mp)
Weboldal (a név a videóban nem olvasható), interakciók szerint szűrhető: **Hover, Press, Drag, Slide, Swipe, Type, Select**.
Példák: fájlfeltöltő („Húzd ide a fájlt”), emoji-reakciók (🚀 3 🔥 3), mozgó karakter két szemmel, gyűrődő fólia.
Minden komponenshez „**Copy prompt**” gomb („másold, illeszd be az ügynöködbe”), kód (tsx/css), és figyel a
`prefers-reduced-motion` beállításra.

Alfrédban:
- A kód React/tsx – Alfréd felülete saját `h()` segéddel, CDN nélkül épül (CLAUDE.md), ezért **kódot nem veszünk át**, csak
  az ötletet és a mozgás jellegét.
- **M-MIKRO** – apró, célt szolgáló visszajelző mozgás (gombnyomás, fájl ráhúzása, reakció), mindig
  `prefers-reduced-motion` mellett kikapcsolva. Jelölt helyek: fájl ráhúzása a tudástárba/levélhez, jóváhagyás gomb
  megnyomása (M-KESZJEL, 011).
- A „Copy prompt” ötlet a fejlesztéshez is jó: a tudástár lapjai mellé kész promptot lehet írni a Claude Code-nak
  (lásd [egyéb E07](../egyeb-tudastar/README.md)).
