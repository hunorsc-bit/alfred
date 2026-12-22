# Webes főoldal (dash80, „Áttekintés”)

A felhasználó 2. képernyővideójának szerkezete (felső pill-navigáció, nagy parancsmező + 3 mutató, kártyasor
kiemelt narancs kártyával, heti oszlopdiagram, napi menetrend sötét kártyával), Alfréd csempéivel továbbfejlesztve.
A 3. videóból (UI-könyvtárak) mintaként: ügynöktérkép, égkék időjárás-kártya napsávval és görbével, gondolkodó gömb.

- `asztali-1280x800.png`, `asztali-sotet-1280x800.png`, `asztali-teljes.png` – tesztadatbázissal; az időjárás és a
  „Friday dolgozik” sor a képen a böngészőben szimulált (a konténerből az időjárás-szolgáltató nem érhető el).
- `telefon-390x844-ma80.png` – telefonon (≤ 640 px) változatlanul a ma80 nyílik.

## affectUI-minták (saját kóddal, React nélkül)

- Ügynök-sziget (`ugynok-sziget-1280x800.png`): kis pill a parancsmező fölött – ki dolgozik most; lenyitva a
  legutóbbi eszközhívások (ügynöklista naplója), Ügynökök / Rád vár gomb. Escape zárja.
- „Amíg távol voltál”: az előző látogatás óta (20 percnél régebben) – lépések óránként, Rád vár / Hiba / Kész
  tábla, „Rendben, láttam”. Csak ha azóta történt valami. Telefonon tömör változat.
- Rád vár kártyák: a Rád vár oldal saját kártyái és gombjai (új végpont nélkül), legfeljebb 3.
- A képeken a figyelő-kártya, a dolgozó ügynök és az 5 órával korábbi látogatás a böngészőben szimulált.
