# Dokumentáció

| Fájl | Miről szól |
|---|---|
| [architektura.md](architektura.md) | felépítés: egy kérés útja, jóváhagyó kapu, modellek, felület, tárolás |
| [ugynokok.md](ugynokok.md) | mind a 31 ügynök és az összes eszköz kockázati szinttel (generált) |
| [PERMISSIONS.md](PERMISSIONS.md) | jogosultság-mátrix: melyik eszköz önálló, értesít vagy jóváhagyást kér |
| [DONTESEK.md](DONTESEK.md) | döntésnapló: mit, miért, mit vetettünk el, mérések |
| [VALTOZASOK.md](VALTOZASOK.md) | verziók és fő tartalmuk |
| [terv/7.0-terv.md](terv/7.0-terv.md) | a következő nagy verzió terve: csempés Dashboard, új ügynökök, integrációk |
| [terv/W13-TERV.txt](terv/W13-TERV.txt) | korábbi (4.1) terv, archív |
| `kepek/` | a README és a tervek képei |

A `docs/` mappa nem kerül a kiadási zipbe (`.gitattributes`). A felhasználói jegyzetek a gyökérben vannak:
`OLVASD-EL.txt` és `TESZTKARTYA.txt`.

Az `ugynokok.md` és a `PERMISSIONS.md` a kódból készül, ezért kézzel ne szerkeszd őket. Frissítés:

```
cd app
python -m alfred.docgen ../docs/ugynokok.md
python -m alfred --jogosultsagok ../docs/PERMISSIONS.md
```
