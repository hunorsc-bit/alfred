# Telefonos főoldal (ma80)

A felhasználó által küldött képernyővideó mintájára, a frontend-tudástár mintáival
(M-LEBEGOSAV, M-FOMUVELET, M-ALSOLAP, M-REGGELILAP, M-SZAKASZSAV, M-44). Kód: `app/alfred/ui80_phone.py`.

| Kép | Mi látszik |
|---|---|
| telefon-390x844.png | köszöntés, sötét kiemelt kártya (következő tétel, napcsík, 3 mutató), 4 gyorsgomb, Következik, lebegő alsó sáv + narancs gomb |
| rogzites-felvetel-390x844.png | a + gomb alsó lapja nyomva tartott hangsávval („Figyelek 0:02”, hullámforma) |
| rogzites-390x844.png | elengedés után: „Bekerült a mai jelentésbe · Elvégzett munka, 21:53”; Napi jelentés csempe, Folytasd sor |
| jelentes-390x844.png | Napi jelentés: időjárás-címkék, „N forrásból kitöltve” szakaszsávval, Mai számok (−/+), Elvégzett munka mikrofonnal, Késések kapcsolóval, Vázlat mentése / Jelentés lezárása |
| jelentes-lezarva-390x844.png | lezárás után: helyben, a Jegyzetek közé mentve – nem küld sehova; Újranyitás |
| jelentes-sotet-390x844.png | a jelentés sötét módban |
| jelentes-asztali-1280x800.png | a jelentés asztalon (`#/rep80`) |
| telefon-sotet-390x844.png | ugyanez sötét módban |
| asztali-1280x800.png | 1280 px-en a `#/ma80` középre zárt oszlop; ott a „Ma” továbbra is a Jarvis HUD |

A képek próbaadattal készültek (helyi tesztadatbázis, modell nélkül; a hangfelismerést a böngészőtesztben rögzített szöveg helyettesítette). Telefonon (≤ 640 px) a „Ma” ezt nyitja;
a Kijelző mód a nézetváltóból elérhető.
