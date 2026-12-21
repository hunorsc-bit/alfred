# Alfréd – szabályok a kódoló munkamenetekhez

Helyben futó magyar AI-asszisztens (Windows 11, Lenovo Legion Go). Kód: `app/alfred`, tesztek: `app/tests`.
Python stdlib + `app/_vendor` (lásd `app/requirements-vendor.txt`). Felület: JS `h()` segéd, CDN nincs.
A felhasználóval magyarul, tömören; cmd-t használ. Kérdést kiválasztható válaszokkal tegyél fel (ajánlott opció elöl).

## Biztonság és adatok
- Törlés, küldés, külső művelet csak explicit jóváhagyással. Hangból és Telegramról pusztító művelet soha.
- Pénzügyi adat külső AI-hoz és Telegramra soha.
- Idegen tartalmat (levél, web, dokumentum) olvasó modellhívásnak nincs eszköze.
- Telegram: csak zárt parancskészlet, szabad szöveg nem megy az útválasztóhoz.
- Új, nem olvasó POST végpont olvasás módban tiltott (409).
- Külső szöveg a felületen textContent-tel, nem innerHTML-lel; külső link csak https.
- Ügynökönként legfeljebb 15 eszköz; az alvó ügynöknek nincs eszköze és modellje.
- Hamis adat nincs az éles felületen; az állapotjelzés valós (KÉSZ / KORLÁTOZVA / ALSZIK).
- A repóba soha: személyes adat, adatbázis, token, jelszó, PIN.
- Projektdokumentumot csak a felhasználó jóváhagyásával törölj.

## Mielőtt késznek mondod
- Futtasd a teljes tesztcsomagot (`cd app && python -m unittest discover -s tests -t .`), és idézd a kimenetét.
- Új vagy módosított eszköznél az eszközminőség-kapu legyen zöld: `cd app && python -m alfred.toolgate`.
- Felületi változásnál képernyőkép 390×844 és 1280×800 méretben.
- Szándékos felületi változásnál a commit üzenetében „Képváltozás: <mi és hol>” sor (különben a képregresszió-job piros).
- Mondd meg, mit nem tudtál kipróbálni (Windows-rész), ne állítsd, hogy működik.

## Kiadás
- Verzió: `app/alfred/__init__.py` (`__version__`, `__build__`), `menu.cmd` és `alfred-win.ps1` fejléce, `OLVASD-EL.txt`, `TESZTKARTYA.txt`.
- Csomag: `win-X.XX` címke feltöltése → a Kiadás munkafolyamat elkészíti a zipet és a .sha256-ot (GitHub Release).
- Köztes csomag csak a felhasználó kérésére.

UI/UX-munkánál a terv: docs/terv/8.0-ui-ux-terv.md (fázisonként, jóváhagyással).
Felületi munka előtt olvasd el a gyökérben lévő DESIGN.md-t (tokenek, komponensek, tiltólista).

Munkamenet-átadás (aktuális állapot, következő lépés): docs/FOLYTATAS.md – új munkamenet elején olvasd el.

## Steve-feladatok (a felhasználó hangból adja, telefonról)
- Munkamenet elején: `gh api "repos/hunorsc-bit/alfred/issues?labels=steve-feladat&state=open"` – ezek a nyitott feladatok.
- Címke: `felulet` → a docs/terv/8.0-ui-ux-terv.md szerint; `eszkoz` → ügynökönként max. 15 eszköz, CATALOG-mondat,
  docs újragenerálása. Az issue elfogadási feltételei kötelezőek.
- Feladatonként külön ág (`steve-<szám>`), tesztek + önellenőrzés, a végén az issue lezárása a commit hivatkozásával.
- Nem egyértelmű kérésnél kérdezz választható opciókkal (a felhasználó telefonról válaszol). Kiadás csak kérésre.
