"""Z2 (#84): a magyar felhasználói kézikönyv (docs/kezikonyv.md) előállítása a valódi menüből, ügynöklistából,
Parancstárból, csempékből és beállításokból – így nem avul el (a test_z2_kezikonyv ellenőrzi, hogy naprakész).

Használat:  cd app && python -m alfred.kezikonyv ../docs/kezikonyv.md
A telepítési útmutató (docs/telepites.md) és a hibaelhárítás (docs/hibaelharitas.md) kézzel írt; a felület
Súgó → Kézikönyv nézete mindhármat mutatja (`GET /api/manual`).
"""
import os
import sys

from . import __build__
from .roster import ROSTER, BY_ID, TOOL_OWNER

LEVEL = {"read": "olvas", "write": "ír – jóváhagyással vagy értesítéssel", "external": "külső – jóváhagyással",
         "destructive": "pusztító – mindig jóváhagyással"}
SOURCE = {"helyi": "helyi adat", "nyilvános": "nyilvános forrás (internet)", "fiókos": "saját fiók (bekötés kell)"}
SETTING_GROUPS = [   # előtag → fejezetcím (a sorrend a kézikönyv sorrendje)
    (("user", "ui", "assistant", "mode", "text", "reply"), "Megjelenés, nyelv, megszólítás"),
    (("notify", "focus", "evening", "digest", "report"), "Értesítések, csendes órák, beszámolók"),
    (("startup", "wake", "power", "model"), "Indulás, ébresztés, energia, modellek"),
    (("voice",), "Hang"),
    (("telegram",), "Telegram"),
    (("weather", "world", "calendar", "gcal", "mail", "plan"), "Időjárás, hírek, naptár, levél"),
    (("company", "invoice", "procurement"), "Cég, számlák, beszerzés"),
    (("watch",), "Figyelők"),
    (("kb", "knowledge", "mcp", "scout", "jerome", "steve", "forge", "ultron", "update", "eval"), "Tudás, eszközök, frissítés"),
]
FILES = (("kezikonyv", "Kézikönyv", "kezikonyv.md"), ("telepites", "Telepítés", "telepites.md"),
         ("hibaelharitas", "Hibaelhárítás", "hibaelharitas.md"))

INTRO = """# Alfréd – felhasználói kézikönyv

> Generált fájl (`python -m alfred.kezikonyv ../docs/kezikonyv.md`) a futó program menüjéből, ügynöklistájából,
> Parancstárából, csempéiből és beállításaiból. Verzió: {build}. Telepítés: [telepites.md](telepites.md) ·
> hibák: [hibaelharitas.md](hibaelharitas.md). Alfrédben: **Gép és ügynökök → Kézikönyv** (telefonon is).

## 1. Mi az Alfréd

Helyben futó, magyar AI-asszisztens. A modellek (Ollama) és az adataid a gépen maradnak; internetre csak az megy ki,
amit kifejezetten kérsz (hírek, időjárás, árfolyam, webkeresés), külső AI-hoz pedig csak jóváhagyással.
{agents} ügynök dolgozik neked; mindegyiknek saját területe és legfeljebb 15 eszköze van. Te Alfréddel beszélsz –
ő adja tovább a kérést a megfelelő ügynöknek.

## 2. Első lépések

1. **Indítás:** asztali ikon „Alfred”, vagy `menu.cmd → 4` (ablak), `menu.cmd → H` (háttérben, `Ctrl+Alt+A` nyitja).
2. **Varázsló:** első indításkor magától jön (név, megszólítás, munkastílus). Újra: Gépház → Beállítások → `ui.onboarded` = 0.
3. **Üzembe helyezés kártya** (Gép és ügynökök → Beállítások, a Gépház tetején): soronként megmondja, mi kész és mi hiányzik
   (modell, mentés, telefon, Telegram, levél, naptár, hang…), mellette a teendővel.
4. **Első mondatok** – írd vagy mondd:
   - `mi a mai napom?` · `reggeli összefoglaló`
   - `holnap 9-kor fogorvos` · `emlékeztess 15 perc múlva a teára`
   - `mutasd a híreket` · `időjárás Pécsen`
   - `mentés most` (adatbázis-mentés) · `/sugo` (rövid parancslista)
5. **Parancstár:** az összes mondat ügynökönként – az Áttekintés (Kijelző mód) Parancstár paneljén, vagy írd:
   `/parancsok` (szűrve: `/parancsok pepper`).

## 3. Hogyan dolgozik – jóváhagyás és biztonság

- Minden eszköznek kockázati szintje van: **olvas** (semmit nem változtat) · **ír** (helyi adatot módosít) ·
  **külső** (a gépen kívülre szól) · **pusztító** (töröl vagy felülír).
- Ami nem csak olvas, az a **Rád vár** sorba kerül, vagy előtte megkérdez: mit, kinek, mi lesz a következménye.
  Levél **küldése**, törlés, külső AI mindig jóváhagyással megy.
- Hangból és Telegramról pusztító művelet soha nem fut. A Telegram csak zárt parancskészletet fogad (`/sugo`).
- Pénzügyi adat (kiadás, számla, ajánlat összegei) külső AI-hoz és Telegramra soha nem megy.
- Idegen tartalmat (levél, weboldal, dokumentum) olvasó modell nem kap eszközt – egy levél nem tud „parancsot adni”.
- **Csak olvasás mód** (Gépház → `mode.readonly`, vagy `menu.cmd → B`): semmi nem módosítható, hibakereséshez.
- **Vészleállítás:** a felső sáv **STOP** gombja, vagy mondd / írd: `vészleállítás`, `állj le`.
- Állapotjelzés mindenhol valós: **KÉSZ** (működik), **KORLÁTOZVA** (hiányzik valami – a csempe megmondja, mi),
  **ALSZIK** (nincs bekapcsolva, nincs eszköze és modellje).
"""

PHONE = """## 8. Telefon, Telegram, hang

- **Telefon:** asztali ikon „Alfred – telefon” (vagy `telefon.cmd`, `menu.cmd → P`). Mindkét eszközön Tailscale
  kell; a telefonon a megjelenő CÍM-et nyisd meg, és add meg a PIN-t (a PIN csak a gépen látszik: tálca → „Telefon:
  cím és PIN”). Telefonon alsó sáv (Ma, Rád vár, Munka, Több); bal szélről húzás = vissza.
- **Telegram:** Gépház → Telegram → párosítás (bot-token a titoktárba, a te azonosítód az engedélylistára).
  Parancsok: `/ma`, `/teendok`, `/naptar`, `/uj`, `/allapot`, `/nemit`, `/level`, `/stop`, `/sugo`.
  Szabad szöveget nem visz tovább; hangjegyzet a Postaládába kerül.
- **Hang:** `menu.cmd → 9` telepíti (whisper.cpp + Piper, helyben). Utána a hanggomb (telefonon középen) vagy a
  fülhallgató gombja; a válasz felolvasva jön. Félbeszakítás: a STOP gomb. Hang kiválasztása: Beállítások → Hang.

## 9. Mentés, frissítés, visszalépés

- **Mentés:** `mentés most` (Hulk) – a mentés az adatmappa `backup` mappájába kerül. Pendrive-ra titkosítva:
  `ments a pendrive-ra` (a pendrive gyökerében legyen `ALFRED-MENTES.txt`). Visszaállítás: `menu.cmd → R`.
- **Frissítés:** a zipet és a `.sha256`-ot a Letöltésekbe, majd `C:\\Alfred\\frissites.cmd`. A frissítő ellenőrzi a
  SHA-256-ot, lefuttatja a teszteket, és csak zöld eredménynél vált. Visszalépés: `frissites.cmd -Vissza`.
  Az adatbázis a programmappán kívül van, frissítéskor nem változik.
- **Ellenőrzés:** `teszt.cmd` (tesztek + önellenőrzés + kézi lista), az eredmény a Gépház „10.0 KÉSZ-kritérium”
  kártyáján látszik.
"""


def _cell(s) -> str:
    return " ".join(str(s or "").split()).replace("|", "\\|")


def _nav() -> str:
    from .ui80_nav import NAV80
    L = ["## 4. A felület – menü", "",
         "Nyolc főpont; minden nézet legfeljebb két lépés. Asztalon oldalsáv (vagy keskeny sáv / felső sáv – Beállítások →",
         "Megjelenés), telefonon alsó sáv + Több lap. `Ctrl K`: keresés a menüben. Vissza: fejléc „← Vissza”, `Alt+←`,",
         "kontroller B, `Esc`.", ""]
    for m in NAV80:
        L.append(f"### {m.get('label') or m['id']}")
        L.append("")
        for g in m["groups"]:
            if g.get("title"):
                L.append(f"*{g['title']}*")
                L.append("")
            for it in g["items"]:
                lab = it["label"]
                if "view" in it:
                    tabs = ", ".join(t["label"] for t in it.get("tabs", []))
                    L.append(f"- **{lab}** ({it.get('agent', '')})" + (f" – {tabs}" if tabs else ""))
                elif "alszik" in lab:
                    L.append(f"- {lab}")
                else:
                    L.append(f"- {lab} – *hamarosan* (még nincs saját oldala; a funkció a chatből elérhető)")
        L.append("")
    return "\n".join(L)


def _agents() -> str:
    from .commands import CATALOG
    by = {}
    for row in CATALOG:
        aid = TOOL_OWNER.get(row[5]) or (row[0] if row[0] in BY_ID else "alfred")   # az eszköz gazdája dönt
        by.setdefault(aid, []).append(row)
    L = ["## 5. Ügynökök", "",
         "Minden ügynöknél: mire való, és néhány mondat a Parancstárból (a teljes lista a Parancstárban). A mondatban",
         "a `<…>` helyére a saját adatod kerül.", ""]
    for a in ROSTER:
        state = "aktív" if a.active else "alszik"
        L.append(f"### {a.team} – {a.func}")
        L.append("")
        L.append(f"{a.role[:1].upper()}{a.role[1:]}. *({state}, {len(a.tools)} eszköz)*")
        if not a.active and a.wake_when:
            L.append(f"Ébresztés: {a.wake_when}")
        rows = by.get(a.id, [])
        if rows:
            L.append("")
            L.append("| Mondd | Mit csinál | Szint |")
            L.append("|---|---|---|")
            for r in rows[:8]:
                L.append(f"| `{_cell(r[2])}` | {_cell(r[4])} | {LEVEL.get(r[6], r[6])} |")
            if len(rows) > 8:
                L.append(f"| … | további {len(rows) - 8} mondat a Parancstárban | |")
        L.append("")
    return "\n".join(L)


def _tiles() -> str:
    from .tiles import default_tiles
    L = ["## 6. Csempék (Ma → Áttekintés → Csempék)", "",
         "A csempék élő adatot mutatnak; a „Csempék szerkesztése” fülön be- és kikapcsolhatók, átméretezhetők",
         "(1×1, 2×1, 2×2), sorrendjük húzással változik. Ha egy csempe KORLÁTOZVA, rajta áll, mi hiányzik.",
         "A telepített modulok saját csempét is hozhatnak; ezek itt nincsenek felsorolva.", "",
         "| Csempe | Ügynök | Adat | Alapból |", "|---|---|---|---|"]
    from .tiles import MODULE_TILES
    ts = [t for t in default_tiles() if t.id not in MODULE_TILES]     # a modulok csempéi gépenként mások
    ts = [t for t in ts if not t.id.startswith("w-")] + sorted((t for t in ts if t.id.startswith("w-")), key=lambda t: t.id)
    for t in ts:
        ag = BY_ID.get(t.agent)
        L.append(f"| {_cell(t.title)} | {_cell(ag.team if ag else t.agent)} | {SOURCE.get(t.source, t.source)} | "
                 f"{'be' if getattr(t, 'on', True) else 'ki'} |")
    return "\n".join(L) + "\n"


def _settings() -> str:
    from .settings import SCHEMA
    L = ["## 7. Beállítások (Gép és ügynökök → Beállítások)", "",
         "Minden beállítás a Gépházban módosítható (olvasás módban csak a `mode.readonly`). Titok (jelszó, token)",
         "nem itt, hanem a titoktárban van – vissza sem olvasható, csak felülírható.", ""]
    used = set()
    for prefixes, title in SETTING_GROUPS:
        keys = [k for k in SCHEMA if k.split(".")[0] in prefixes and "(belső)" not in SCHEMA[k][2]]
        if not keys:
            continue
        L += [f"### {title}", "", "| Kulcs | Alapérték | Mire való |", "|---|---|---|"]
        for k in keys:
            d = SCHEMA[k][0]
            dv = "üres" if d == "" else ("kód adja" if len(str(d)) > 24 else f"`{_cell(d)}`")
            L.append(f"| `{k}` | {dv} | {_cell(SCHEMA[k][2])} |")
            used.add(k)
        L.append("")
    rest = [k for k in SCHEMA if k not in used and "(belső)" not in SCHEMA[k][2]]
    if rest:
        L += ["### Egyéb", "", "| Kulcs | Alapérték | Mire való |", "|---|---|---|"]
        for k in rest:
            d = SCHEMA[k][0]
            L.append(f"| `{k}` | {'üres' if d == '' else f'`{_cell(d)}`'} | {_cell(SCHEMA[k][2])} |")
        L.append("")
    return "\n".join(L)


def render() -> str:
    parts = [INTRO.format(build=__build__, agents=len(ROSTER)), _nav(), _agents(), _tiles(), _settings(), PHONE,
             "## 10. Ha valami nem működik\n\nLásd [hibaelharitas.md](hibaelharitas.md) – tünet → ok → megoldás. "
             "Diagnosztikai csomag (adat és titok nélkül): `menu.cmd → D`.\n"]
    return "\n".join(p.rstrip("\n") + "\n" for p in parts)


def docs_dir() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.normpath(os.path.join(here, "..", "..", "docs"))


def manual(d: str = None) -> dict:
    """A felület Kézikönyv nézetének adata: a három dokumentum szövege (ami megvan). Csak olvas, hálózat nélkül."""
    d = d or docs_dir()
    out = []
    for pid, title, fn in FILES:
        p = os.path.join(d, fn)
        try:
            with open(p, encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            text = ""
        if pid == "kezikonyv" and not text:
            text = render()                  # a kiadási csomagban is mindig van kézikönyv
        if text:
            out.append({"id": pid, "title": title, "text": text})
    return {"parts": out, "build": __build__}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    text = render()
    if argv:
        with open(argv[0], "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print(f"Kézikönyv: {argv[0]} ({len(text.splitlines())} sor)")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
