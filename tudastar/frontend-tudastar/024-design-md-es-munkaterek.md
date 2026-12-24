# 024 – DESIGN.md mint a felület „szerződése”; munkaterek haladássávval

Források: @adrien.ninet (awesome-design-md, 69 mp), @codenameposhan (Matt Pocock skillek + DevSwarm, 139 mp).
Funkcionális rész: [backend B31–B33](../backend-tudastar/README.md).

- **Állapot:** vizsgálandó (A), ötlet (B).

## A) DESIGN.md – egy fájl, amit az AI követ (@adrien.ninet)
Egy nyílt gyűjtemény 56 ismert cég (pl. Linear, Stripe, Figma) **DESIGN.md** fájljával: színpaletta, betűméret-skála (Display Hero,
Section Heading, Feature Title, Body), komponensek, hangulat. A fájlt a projekt gyökerébe teszed, és a kódoló AI ehhez igazítja az oldalt;
mellé `preview.html` és `preview-dark.html` mutatja az eredményt.

Alfrédban: már van `docs/marka.md` és tokenfájl (`ui80_tokens.py`), de **nincs egy rövid, gépnek szóló összefoglaló**.
Javaslat: `DESIGN.md` a repó gyökerébe, amit minden Claude Code-munkamenet (Steve-feladatok, `felulet` címke) beolvas:
- tokenek (szín, `--fs-*`, a 012-ben javasolt `--s1…--s8` térköz), érintési cél 44 px;
- tipográfiai skála szerepekkel; HUD sötét + Ma nézet világos;
- komponensszabályok (`h()` segéd, textContent, nincs CDN), és a mintakatalógus legfontosabb `M-` kódjai;
- **tiltólista**: < 44 px gomb, 4-gyel nem osztható térköz, kitalált adat.
Egy `preview.html` a tokenekből – a képregresszió mellé. Ugyanez a módszer a cég weboldalához (walderkraft) is jó.
- **M-DESIGNMD** – a felület egyetlen, AI által olvasható leírása + előnézet; minden felületi munka ebből indul.

## B) Munkaterek haladássávval (DevSwarm, @codenameposhan)
Bal oszlop: munkaterek (projektenként), mindegyik mellett állapot; alul „Multiple projects” lista **projektenként vékony
haladássávval** és „running” felirattal. Jobb oldalt a futó ügynök terve pontokba szedve (Plan · Build · Review).
- Kiegészíti az M-GEPSOR-t (023): Steve-feladatonként (issue) egy sor: ág (`steve-<szám>`) · fázis (kérdez / specifikál / épít / átnéz) · sáv.
