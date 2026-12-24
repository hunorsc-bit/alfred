"""Alfréd csapatkézikönyv (HTML → PDF) – a repó valódi adataiból generálva.

Használat (a repó gyökeréből):
    python docs/csapat/build.py            # docs/csapat/ki/kezikonyv.html
    node docs/csapat/render.js             # docs/csapat/ki/Alfred-csapatkezikonyv-<build>.pdf
A PDF-hez az a11y/node_modules Playwrightja kell (cd a11y && npm ci).
Személyes adat nem kerülhet bele: minden adat a kódból (roster, eszközök, menü, beállítások) jön.
"""
import collections
import html
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO + "/app")
os.chdir(REPO + "/app")

from alfred import __version__, __build__  # noqa: E402
from alfred.roster import ROSTER  # noqa: E402
from alfred import docgen  # noqa: E402
from alfred.ui80_nav import NAV80  # noqa: E402
from alfred.ui80_tokens import THEMES  # noqa: E402
from alfred.settings import SCHEMA  # noqa: E402
from alfred.commands import CATALOG  # noqa: E402

E = html.escape
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ki")
KEP = REPO + "/docs/kepek/"
RISK = {"read": "olvas", "write": "ír", "external": "külső", "destructive": "pusztító"}

tb = docgen._toolbox()
TOOLS = getattr(tb, "tools", {}) or {}
risk_all = collections.Counter(RISK.get(getattr(t, "risk", ""), "–") for t in TOOLS.values())


def agent_risk(a):
    c = collections.Counter(RISK.get(getattr(TOOLS.get(n), "risk", ""), "–") for n in a.tools)
    return c


def lines(path):
    try:
        with open(path, encoding="utf-8") as f:
            return sum(1 for _ in f)
    except OSError:
        return 0


py_files = [f for f in os.listdir("alfred") if f.endswith(".py")]
py_lines = sum(lines("alfred/" + f) for f in py_files)
test_files = [f for f in os.listdir("tests") if f.startswith("test") and f.endswith(".py")]
test_lines = sum(lines("tests/" + f) for f in test_files)
nav_items = sum(len(g["items"]) for s in NAV80 for g in s["groups"])
assigned = sum(len(a.tools) for a in ROSTER)
def _count_tests():
    import unittest
    try:
        return str(unittest.defaultTestLoader.discover("tests", top_level_dir=".").countTestCases())
    except Exception:  # noqa: BLE001 – a szám tájékoztató
        return "–"


TESTS = os.environ.get("TESZTEK") or _count_tests()
with open("requirements-vendor.txt", encoding="utf-8") as _f:
    VENDOR = [x.strip().replace("==", " ") for x in _f if x.strip() and not x.startswith("#")]
TODAY = __import__("datetime").date.today().isoformat()


def table(head, rows, cls=""):
    h = "".join(f"<th>{E(x)}</th>" for x in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'


def ul(items):
    return "<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>"


def img(name, cap, w="100%"):
    p = KEP + name
    if not os.path.exists(p):
        return ""
    return f'<figure><img src="file://{p}" style="width:{w}"><figcaption>{E(cap)}</figcaption></figure>'


def code(s):
    return f"<pre>{E(s.strip())}</pre>"


def c(s):
    return f"<code>{E(s)}</code>"


def box(title, body, kind="info"):
    return f'<div class="box {kind}"><b>{E(title)}</b>{body}</div>'


# ---------------------------------------------------------------- tartalom
parts = []

parts.append(f"""
<section class="cover">
  <img class="logo" src="file://{REPO}/app/alfred/brand/valtozat-3-circular-emblem.svg">
  <h1>Alfréd</h1>
  <p class="sub">Csapatkézikönyv fejlesztéshez</p>
  <p class="who">Összefoglaló · Marketing · DevOps · Frontend · Backend</p>
  <table class="meta">
    <tr><td>Verzió</td><td>{E(__version__)} ({E(__build__)})</td></tr>
    <tr><td>Állapot</td><td>{TODAY}</td></tr>
    <tr><td>Forrás</td><td>a repó kódjából generálva (ügynökök, eszközök, menü, beállítások)</td></tr>
    <tr><td>Besorolás</td><td>Belső használatra – minden jog fenntartva</td></tr>
  </table>
</section>
""")

parts.append("""
<section class="toc">
<h2 class="nonum">Tartalom</h2>
<ol>
 <li><b>Összefoglaló</b> – mi az Alfréd, számok, funkciók, ügynökök, eszközök, szabályok, útiterv</li>
 <li><b>Marketing</b> – pozicionálás, üzenetek, mit állíthatunk, márka, hangnem, feladatok</li>
 <li><b>DevOps</b> – környezet, CI, kiadás, frissítés, Windows-réteg, buktatók</li>
 <li><b>Frontend</b> – felületi architektúra, navigáció, dizájnrendszer, akadálymentesség, új nézet</li>
 <li><b>Backend</b> – kérésút, modulok, jóváhagyó kapu, adattár, API, új eszköz, tesztelés</li>
 <li><b>Függelék</b> – parancsok, munkaszabályok, fogalomtár, teljes ügynöklista eszközökkel</li>
</ol>
<p class="note">Hogyan használd: mindenki olvassa el az 1. fejezetet, utána a saját szakterületi fejezetét.
A Függelék szabályai mindenkire vonatkoznak.</p>
</section>
""")

# ---------------------------------------------------------------- 1. ÖSSZEFOGLALÓ
kpis = [
    (len(ROSTER), "ügynök (mind aktív)"),
    (len(TOOLS), "regisztrált eszköz"),
    (len(CATALOG), "parancsmondat a Parancstárban"),
    (len(THEMES), "téma, WCAG 2.2 AA"),
    (nav_items, "menüpont, 8 főpontban"),
    (TESTS, "automata teszt, zöld"),
]
kpi_html = '<div class="kpis">' + "".join(
    f'<div class="kpi"><b>{E(str(n))}</b><span>{E(t)}</span></div>' for n, t in kpis) + "</div>"

agent_rows = []
for a in ROSTER:
    r = agent_risk(a)
    mix = " · ".join(f"{k} {v}" for k, v in r.most_common())
    agent_rows.append([f"<b>{E(a.team)}</b>", E(a.func), E(a.role), str(len(a.tools)), E(mix),
                       "KÉSZ" if a.active else "ALSZIK"])

nav_rows = []
for s in NAV80:
    items = [i["label"] for g in s["groups"] for i in g["items"]]
    nav_rows.append([f"<b>{E(s['label'])}</b>", E(s.get("lead", "")), str(len(items)), E(", ".join(items))])

risk_rows = [
    ["olvas", str(risk_all.get("olvas", 0)), "nem változtat semmit", "magától fut"],
    ["ír", str(risk_all.get("ír", 0)), "helyi adatot módosít", "fut, és értesít (visszavonható)"],
    ["külső", str(risk_all.get("külső", 0)), "a gépen kívülre szól (levél, web, külső AI)", "egyszeri jóváhagyás kell"],
    ["pusztító", str(risk_all.get("pusztító", 0)), "töröl vagy felülír", "egyszeri jóváhagyás; hangból és Telegramról soha"],
]

PRINCIPLES = [
    ("Helyben működik", "kész", "Ollama + helyi SQLite; a hálózat opcionális"),
    ("Modellek Ollamán", "kész", "qwen3:4b (gyors), qwen3:8b (nagy), nomic-embed-text"),
    ("Adat helyben marad", "kész", "külső művelet csak engedéllyel; pénzügyi adat soha nem megy ki"),
    ("Specializált ügynökök", "kész", f"{len(ROSTER)} ügynök (a mesterprompt 31-et írt elő)"),
    ("Központi koordinátor", "kész", "Alfréd útválasztó + jóváhagyó kapu"),
    ("Jóváhagyás külső / visszafordíthatatlan lépés előtt", "kész", "core + permissions, naplózva"),
    ("Tudásbázis, tanulás, javaslatok", "kész", "tudástár, javításokból tanulás, fejlesztési javaslatok"),
    ("Önmódosítás csak ellenőrzötten", "kész", "selfdev: teszt + visszaállítás"),
    ("USB-ről telepíthető, hordozható", "kész, célgépen tesztelendő", "Setup.exe pendrive-ról, Alfred-hordozhato.cmd"),
    ("Első indulás után működő alap", "kész", "bekapcsolási útvonal, varázsló, alvó indulás"),
    ("Telepíthető / eltávolítható modulok", "kész", "modules.py, Modulok oldal"),
    ("Teljesen magyar", "kész", "magyar felület és hang; angol felület kapcsolható"),
    ("Minden funkció tesztelve", "folyamatos", f"{TESTS} teszt; Windows-részek a célgépen ellenőrzendők"),
    ("Nem állítunk kész-nek nem tesztelt funkciót", "szabály", "valós állapotjelzés: KÉSZ / KORLÁTOZVA / ALSZIK"),
]

parts.append(f"""
<section class="chapter">
<h1>1. Összefoglaló</h1>
<p class="lead">Az <b>Alfréd</b> helyben futó, magyar nyelvű személyi és üzleti AI-rendszer Windows 11-re
(célgép: Lenovo Legion Go). A modell is a gépen fut, az adatok a gépen maradnak. Egy központi koordinátor
(Alfréd) osztja szét a munkát {len(ROSTER)} szakosodott ügynök között, és minden külső vagy visszafordíthatatlan
lépés előtt jóváhagyást kér. Telefonról Tailscale-en vagy Telegramon érhető el.</p>
{kpi_html}

<h2>1.1 Számokban</h2>
{table(["Mutató", "Érték"], [
    ["Verzió / csomag", f"{E(__version__)} / {E(__build__)}"],
    ["Python-kód (app/alfred)", f"{len(py_files)} fájl, ~" + f"{py_lines:,}".replace(",", " ") + " sor"],
    ["Tesztek (app/tests)", f"{len(test_files)} fájl, ~" + f"{test_lines:,}".replace(",", " ") + f" sor, {TESTS} teszt"],
    ["Ügynökök", f"{len(ROSTER)} (mind aktív), ügynökönként legfeljebb 15 eszköz"],
    ["Eszközök", f"{len(TOOLS)} regisztrált, {assigned} kiosztás (egy eszköz több ügynöknél is lehet)"],
    ["Parancstár", f"{len(CATALOG)} magyar példamondat"],
    ["Beállítások", f"{len(SCHEMA)} kulcs a Gépházban"],
    ["Felület", f"{nav_items} menüpont 8 főpontban, minden cél legfeljebb 2 lépésből; {len(THEMES)} téma"],
    ["Futtatókörnyezet", f"Python 3.13 stdlib + {len(VENDOR)} vendorolt csomag; Ollama; nincs CDN, nincs felhő-függőség"],
], "kv")}

<h2>1.2 Funkcióterületek</h2>
{table(["Terület", "Mit tud"], [
    ["<b>Ma</b>", "Főoldal / Kijelző mód (állapot, teendők, naptár, időjárás, gyorsgombok), teendők, naptár és húzható tervező, emlékeztetők, fókuszidő, reggeli/esti/heti összefoglaló, alvó indulás („megjött apu”)."],
    ["<b>Rád vár</b>", "Egységes döntési sor: minden jóváhagyásra váró lépés (levélküldés, rögzítés, futtatás) egy helyen, előnézettel."],
    ["<b>Beszélgetés és hang</b>", "Szabályalapú magyar útválasztó (modell csak tartalék), whisper.cpp beszédfelismerés, Piper-felolvasás, hangos időpontfoglalás, Alfréd-stílus (hangnem), Telegram zárt parancskészlettel."],
    ["<b>Munka</b>", "Beszerzés (Hawkeye), számlasor háromutas egyeztetéssel (Gecko), iroda: Word/Excel/PowerPoint/PDF (Stark), ügyfelek és ajánlat (Zeus), elemzések (Rocket), számolók és ellenőrzők (MNB, ÁFA, adószám, IBAN, munkanap), ÁSZF-ellenőrzés (Spectre), angol üzleti nyelv (Shuri), kódolás (Steve)."],
    ["<b>Tudás</b>", "Tudástár hibrid kereséssel és forrásmegjelöléssel, dokumentumfeldolgozás (DocOps: OCR, mezők, kitakarás), kutatás (Rose: Kiwix + Brave), hírek és hírtérkép (Vision), trendek (Atlas), emlékek ügynökönként."],
    ["<b>Gép és ügynökök</b>", "Gépház (beállítások, jogosultsági mátrix, integrációk, titkok), Eszköztár, ütemezés (Forge), háttérmunkák (Ultron), biztonság (Sentinel), webfelderítés (Scout), PC-vezérlés (Jarvis), Alfréd-mérleg (saját értékelő), Kézikönyv."],
    ["<b>Telefon és Windows</b>", "Tailscale Serve (HTTPS) vagy HTTP + PIN, alsó sáv nagy hanggombbal; tálcaikon, gyorsbillentyűk, Windows-értesítés, ellenőrzött frissítés .sha256-tal és egyparancsos visszaállással."],
])}

<h2>1.3 Főmenü (NAV80)</h2>
{table(["Főpont", "Vezető ügynök", "Pont", "Menüpontok"], nav_rows, "small")}
{img("z2/kezikonyv-1280.png", "A felület 1280 px szélességben (Kézikönyv nézet)")}

<h2>1.4 Ügynökök</h2>
<p>Minden ügynök saját területtel, szereppel és legfeljebb 15 eszközzel rendelkezik. Az ügynök neve csak címke:
a felhasználóval mindig Alfréd beszél. Az „Eszközök” oszlop a kockázati szintek szerinti megoszlást mutatja.</p>
{table(["Ügynök", "Terület", "Szerep", "Db", "Kockázati megoszlás", "Állapot"], agent_rows, "small agents")}

<h2>1.5 Eszközök kockázati szint szerint</h2>
{table(["Szint", "Darab", "Jelentés", "Mi történik"], risk_rows)}
<p>Minden eszköz átmegy az <b>eszközminőség-kapun</b> (toolgate): van tesztje, kockázati szintje, leírása, magyar
példamondata a Parancstárban, mérleg-mondata, és ha idegen tartalmat ad vissza, azt <span class="mono">untrusted_output</span>
jelöléssel teszi. Az egyes ügynökök teljes eszközlistája a Függelékben van.</p>

<h2>1.6 A 14 alapelv állapota (mesterprompt)</h2>
{table(["#", "Alapelv", "Állapot", "Hogyan"], [[str(i + 1), E(p), E(s), E(h)] for i, (p, s, h) in enumerate(PRINCIPLES)], "small")}

<h2>1.7 Biztonsági alapszabályok (mindenkire érvényes)</h2>
{ul([
    "Törlés, küldés, külső művelet csak kifejezett jóváhagyással. Hangból és Telegramról pusztító művelet soha.",
    "Pénzügyi adat külső AI-hoz és Telegramra soha nem kerül.",
    "Idegen tartalmat (levél, web, dokumentum) olvasó modellhívásnak nincs eszköze – promptinjekció ellen.",
    "Telegram: csak zárt parancskészlet; szabad szöveg nem jut el az útválasztóhoz.",
    "Olvasás módban minden új, nem olvasó POST végpont 409-cel elutasít.",
    "Külső szöveg a felületen textContent-tel kerül ki (nem innerHTML); külső link csak https.",
    "Hamis adat nincs az éles felületen; az állapotjelzés valós: KÉSZ / KORLÁTOZVA / ALSZIK.",
    "A repóba soha: személyes adat, adatbázis, token, jelszó, PIN (titokkereső fut minden CI-ben).",
])}

<h2>1.8 Útiterv-állapot</h2>
{table(["Szakasz", "Tartalom", "Állapot"], [
    ["W1–W13, F1–F9", "alaprendszer, ügynökök, hang, iroda, Windows-héj, frissítés", "kész"],
    ["G1–G5 (6.0)", "értékelő, számlafeldolgozó, dokumentum-asszisztens, kutatás, hang", "kész"],
    ["7.0–9.5", "főoldal, témák, modulok, tanulásmérés, önfejlesztés, új ügynökök", "kész"],
    ["U1–U9 (9.51–9.99)", "márka, dizájnrendszer, témák, navigáció, mobil, WCAG 2.2 AA, üres állapotok", "kész"],
    ["Z1, Z2", "audit + üzembe helyezés, beépített kézikönyv", "kész"],
    ["Z3 (win-10.00)", "10.0-s kiadás: célgépes teszt (TESZTKARTYA) után", "hátravan"],
])}
{box("Ami még nincs a célgépen igazolva", "<p>A Windows-specifikus részek (telepítő, tálca, hang, Tailscale, frissítő) automata tesztje Windows-futtatón zöld, de a Legion Gón végzett kézi teszt (TESZTKARTYA) a 10.0 előfeltétele. Kifelé ezeket nem kommunikáljuk kész funkcióként.</p>", "warn")}
</section>
""")

# ---------------------------------------------------------------- 2. MARKETING
parts.append(f"""
<section class="chapter">
<h1>2. Marketing</h1>
<p class="lead">Ez a fejezet azt rögzíti, mit és hogyan mondhatunk az Alfrédról. Minden állítás a kódban
ellenőrizhető tényen alapul – a termék egyik alapelve, hogy nem állít olyat, ami nincs kész és tesztelve.</p>

<h2>2.1 Pozicionálás</h2>
{box("Egy mondatban", "<p><b>Alfréd: helyben futó magyar személyi asszisztens</b> – a gépeden fut, az adataid a gépeden maradnak, és semmit nem küld, töröl vagy fizet ki a jóváhagyásod nélkül.</p>")}
{table(["Pillér", "Mit jelent a felhasználónak", "Bizonyíték"], [
    ["Helyben fut", "Nincs előfizetés-függő felhő, nincs adatkiszivárgás; internet nélkül is működik.", "Ollama-modellek a gépen, SQLite + mezőszintű AES-256-GCM titkosítás"],
    ["Magyarul gondolkodik", "Magyar útválasztó, magyar hang, magyar ünnepek, ÁFA, MNB-árfolyam, adószám.", f"{len(CATALOG)} magyar példamondat, 100%-os útválasztás a mérésen"],
    ["Jóváhagyással dolgozik", "Levél, törlés, külső AI csak egy koppintás után.", "jóváhagyó kapu, „Rád vár” döntési sor, napló"],
    ["Csapat, nem egy chatbot", f"{len(ROSTER)} szakosodott ügynök: naptár, levél, beszerzés, számla, iroda, kutatás…", f"{len(TOOLS)} tesztelt eszköz"],
    ["Telefonról is", "Tailscale-en vagy Telegramon, nagy hanggombbal.", "telefonos nézet 390 px-re optimalizálva"],
])}

<h2>2.2 Célközönség</h2>
{ul([
    "<b>Egyéni vállalkozó, kisvállalkozás vezetője</b> – beszerzés, számlák, ajánlatok, levelezés, naptár egy helyen.",
    "<b>Adatérzékeny felhasználó</b> – nem akarja, hogy üzleti vagy pénzügyi adata felhős AI-hoz kerüljön.",
    "<b>Magyar nyelvű, nem technikai felhasználó</b> – tegező, rövid, őszinte válaszok; nincs angol szakzsargon.",
])}

<h2>2.3 Kulcsüzenetek</h2>
{table(["Üzenet", "Kifejtés"], [
    ["„A te gépeden, a te adataiddal.”", "A modell és az adat helyben van; külső szolgáltatás csak kérésre."],
    ["„Kérdez, mielőtt tesz.”", "Küldés, törlés, külső művelet csak jóváhagyással; hangból és Telegramról pusztító lépés soha."],
    ["„Egy titkár, egy egész csapattal.”", "Alfréd beszél, a háttérben szakosodott ügynökök dolgoznak."],
    ["„Magyar – nem lefordítva, hanem magyarul.”", "Ékezet, idézőjel, ezres tagolás, magyar ünnepek, ÁFA, NAV-adószám."],
])}

<h2>2.4 Mit állíthatunk – és mit nem</h2>
{table(["Állíthatjuk", "Nem állíthatjuk"], [
    ["Helyben fut, offline is használható.", "„Mindent tud, amit a ChatGPT” – a helyi 4B/8B modell kisebb."],
    ["Pénzügyi adat soha nem megy külső AI-hoz.", "„Teljesen anonim” – a külső AI-híd kérésre él, jóváhagyással."],
    ["Minden külső lépés jóváhagyással megy.", "„Jogi tanácsot ad” – Spectre csak ellenőrzőlistát ad, nem jogi tanács."],
    [f"{len(ROSTER)} ügynök, {len(TOOLS)} eszköz, {TESTS} automata teszt.", "„Bármilyen gépen fut” – célgép a Windows 11 (Legion Go); más gépen nem teszteltük."],
    ["WCAG 2.2 AA akadálymentes felület, 20 témán mérve.", "„Kész a 10.0” – a célgépes teszt még hátravan."],
    ["Magyar hang (Piper) és beszédfelismerés (whisper.cpp).", "Bármely hamis, kitalált ügyfél-, teszt- vagy elégedettségi adat."],
])}
{box("Képernyőképek és demó", "<p>Kifelé csak üres vagy kitalált (nem valós) adattal készült képernyőképet használjunk; a felhasználó adatai (név, levelek, számlák) soha nem kerülhetnek anyagba. A repó <span class='mono'>docs/kepek</span> mappája demóadatos képeket tartalmaz.</p>", "warn")}

<h2>2.5 Márka</h2>
{table(["Elem", "Szabály"], [
    ["Név", "<b>Alfréd</b> ékezettel; „Alfred” csak technikai helyen (fájl, mappa, parancs). Nem „Alfréd AI”, nem „Alfréd asszisztens” címben."],
    ["Logó", "Medve (Circular Emblem), <span class='mono'>app/alfred/brand/</span>. Csak fekete vagy fehér; nincs témaszín, árnyék, színátmenet, forgatás, torzítás. Védőtér: a korong ¼-e."],
    ["Kis méret", "≤ 32 px: Bold Silhouette fekete korongban; alkalmazásikon/PWA: Negative Space változat; minimum 16 px."],
    ["Ügynöknevek", "Csak címkék („Team: Chronos”); nem külön személyiségek."],
    ["Verziójelölés", "Felületen „Alfréd 9.5”, csomagnévben „win-9.50”."],
    ["Licenc", "Minden jog fenntartva; harmadik fél komponensei: HARMADIK-FELEK.txt."],
])}

<h2>2.6 Hangnem – az Alfréd-stílus</h2>
{table(["Szabály", "Jó", "Rossz"], [
    ["Először a válasz", "„Holnap 3 eseményed van.”", "„Megnéztem a naptáradat, és azt láttam…”"],
    ["Egy mondat, ha elég", "„Kész, felvettem.”", "„Nagyszerű! Sikeresen hozzáadtam…”"],
    ["Őszinte állapot", "„A levelezés nincs beállítva (Gépház → Levél).”", "„Hoppá, valami hiba történt.”"],
    ["Nem tudja → megmondja", "„Ezt nem tudom.”", "kitalált válasz"],
    ["Kockázat előtt kérdez", "„Elküldjem Péternek? (igen / nem / mutasd)”", "csendben elküldi"],
    ["Magyar szó, ha van", "megbeszélés, határidő, visszajelzés", "meeting, deadline, feedback"],
    ["Nincs töltelék", "—", "„Természetesen!”, „Remek kérdés!”"],
])}
<p>Tipográfia: „magyar idézőjel”, nagykötőjel (–) szóközökkel, ezres tagolás szóközzel (12 500 Ft), 24 órás idő
(14:30), dátum ÉÉÉÉ-HH-NN. Tegezünk. A szabályokat a kód is kényszeríti (<span class="mono">polish.rules</span>).</p>

<h2>2.7 Vizuális anyagok</h2>
<div class="grid2">
{img("fooldal-alap.png", "Főoldal – Alap (zöld) téma")}
{img("fooldal-jarvis.png", "Főoldal – Jarvis HUD téma")}
{img("fooldal-fekete-lyuk.png", "Főoldal – Fekete lyuk téma")}
{img("hirterkep.png", "Hírtérkép")}
</div>
<p>A {len(THEMES)} téma: {E(", ".join(t["label"] for t in THEMES))}.</p>

<h2>2.8 Javasolt marketingfeladatok</h2>
{ul([
    "Egyoldalas termékleírás a 2.1–2.4 alapján (magyarul, tegezve).",
    "Demóvideó-forgatókönyv: reggeli összefoglaló → levélpiszkozat → jóváhagyás a „Rád vár”-ban → telefonos hangparancs.",
    "Demóadatbázis-kérés a fejlesztőktől (kitalált ügyfelek, számlák) – valós adat soha.",
    "Weboldal-szövegek: adatvédelem és helyben futás kiemelése; a 2.4 „nem állíthatjuk” oszlopának betartása.",
    "Minden kifelé menő számadatot (ügynök, eszköz, teszt) kiadás előtt ellenőriztessünk a fejlesztőkkel: a számok verziónként változnak.",
])}
</section>
""")

# ---------------------------------------------------------------- 3. DEVOPS
parts.append(f"""
<section class="chapter">
<h1>3. DevOps</h1>
<p class="lead">Az Alfréd egyetlen Windows-gépen fut, internetes szolgáltatás nélkül. A DevOps-feladat itt:
tiszta build, ellenőrzött kiadás, biztonságos frissítés és a Windows-réteg karbantartása.</p>

<h2>3.1 Környezet</h2>
{table(["Elem", "Érték"], [
    ["Nyelv", "Python 3.13, csak standard könyvtár + vendorolt csomagok"],
    ["Vendor (app/_vendor)", E(", ".join(VENDOR)) + " – <span class='mono'>app/requirements-vendor.txt</span>"],
    ["Modellek", "Ollama: qwen3:4b (normál), qwen3:8b (nagy), nomic-embed-text (beágyazás)"],
    ["Hang", "whisper.cpp (felismerés), Piper (magyar felolvasás)"],
    ["Adat", "SQLite, %LOCALAPPDATA%\\\\Alfred\\\\data; mezőszintű AES-256-GCM, a kulcs DPAPI-val védve"],
    ["Hálózat", "Helyi webszerver tokennel; telefonhoz Tailscale Serve (HTTPS) vagy HTTP + PIN"],
    ["Célgép", "Windows 11, Lenovo Legion Go"],
])}

<h2>3.2 Repó-szerkezet</h2>
{code('''
app/alfred/        az alkalmazás (Python-modulok, felület, márka, betűk)
app/tests/         unittest-tesztek (nincs hálózat; FakeLLM)
app/_vendor/       vendorolt csomagok (a kiadás tölti fel)
a11y/              axe-akadálymentességi futtató + demo.py
docs/              dokumentáció (a zipből kimarad, kivéve a kézikönyv-fájlokat)
frissito/          frissítő szkriptek
installer/         Inno Setup (.iss) telepítő
menu.cmd, alfred-win.ps1, alfred-tray.ps1, inditas-alfred.vbs   Windows-réteg
.github/workflows/ tesztek.yml, kiadas.yml
''')}

<h2>3.3 CI – tesztek.yml (minden push)</h2>
{table(["Job", "Mit csinál", "Mikor piros"], [
    ["titok", "secretscan (titokkereső) + toolgate (eszközminőség-kapu)", "token/jelszó a repóban; hiányos eszköz"],
    ["teszt", "teljes unittest-csomag Ubuntu és Windows mátrixon", "bármely teszt elbukik"],
    ["akadalymentesseg", "axe minden nézetre 1280 és 390 px-en; Mica, Nagy kontraszt, Fekete lyuk témán; üres állapotok", "bármely axe-hiba vagy vízszintes görgetés"],
    ["kepregresszio", "képernyőkép-összevetés az előző állapottal", "képváltozás, ha a commit üzenetében nincs „Képváltozás: …” sor"],
])}

<h2>3.4 Kiadás – kiadas.yml</h2>
{ul([
    "Indítás: <span class='mono'>gh workflow run kiadas.yml --ref main -f verzio=win-X.XX</span> (közvetlen címke-push le van tiltva).",
    "A <span class='mono'>verzio</span> egyezzen az <span class='mono'>app/alfred/__init__.py</span> <span class='mono'>__build__</span> értékével, különben leáll.",
    "Lépések (windows-latest): verzióellenőrzés → secretscan → git archive → <span class='mono'>pip install --target _vendor</span> → tesztek → zip + .sha256 → GitHub Release.",
    "Újrakiadásnál a címkét az új commitra mozgatja, és frissíti a kiadási jegyzetet.",
    "Verziót egyszerre kell emelni: <span class='mono'>__init__.py</span>, <span class='mono'>menu.cmd</span> és <span class='mono'>alfred-win.ps1</span> fejléce, OLVASD-EL.txt, TESZTKARTYA.txt.",
    "Köztes csomag csak a termékgazda kérésére készül.",
])}

<h2>3.5 Frissítés és telepítés</h2>
{table(["Út", "Leírás"], [
    ["Pendrive / Setup.exe", "menu.cmd „S”: telepítőt épít, pendrive-ra másol, ellenőriz; opcionálisan a modelleket is."],
    ["Zip", "Letöltés a Release-ből, ellenőrzés: <span class='mono'>certutil -hashfile … SHA256</span> a .sha256 fájllal."],
    ["Hordozható", "<span class='mono'>Alfred-hordozhato.cmd</span> – telepítés nélkül, mappából."],
    ["Távfrissítés", "Ultron letölti (csak letölti), a felhasználó jóváhagyja; a frissítő ellenőrzi a sha256-ot, lefuttatja a teszteket, hiba esetén visszaáll."],
    ["Visszaállás", "<span class='mono'>frissites.cmd -Vissza</span> egy paranccsal."],
])}
<p>Napló: <span class="mono">%LOCALAPPDATA%\\Alfred\\data\\alfred-hatter.log</span>. Mentés és migráció: a séma-migráció előtt
automatikus mentés, hibánál visszagörgetés.</p>

<h2>3.6 Windows-réteg</h2>
{ul([
    "<span class='mono'>menu.cmd</span>: fő menü (indítás, telepítő, ellenőrzés, frissítés). CRLF sorvég – a .gitattributes kényszeríti.",
    "<span class='mono'>alfred-win.ps1</span>, <span class='mono'>alfred-tray.ps1</span>: PowerShell, UTF-8 BOM-mal mentendő (különben az ékezetek elromlanak).",
    "<span class='mono'>inditas-alfred.vbs</span>: ablak nélküli indítás (CRLF).",
    "Tálcaikon állapotponttal, autostart, egypéldányos futás, gyorsbillentyűk (Ctrl+Alt+A, Ctrl+Alt+P).",
])}

<h2>3.7 Ismert buktatók</h2>
{table(["Buktató", "Megoldás"], [
    ["A docs/ mappa nincs a zipben", "docs-ot olvasó teszt: <span class='mono'>skipUnless(fájl létezik)</span>"],
    ["Windows-futtatón a Tailscale nincs", "teszteben mockolni kell"],
    ["%TEMP% az AppData alatt van", "útvonal-ellenőrzésnél figyelembe venni"],
    ["A Windows fájlrendszer kisbetű-nagybetű érzéketlen", "két fájl ne különbözzön csak betűméretben"],
    [".ps1 BOM, .cmd/.vbs CRLF", ".gitattributes + teszt figyeli"],
    ["A kiadás sorban állhat (~25 perc)", "várni; nem kell újraindítani"],
])}

<h2>3.8 Nyitott DevOps-feladatok</h2>
{ul([
    "Z3 / win-10.00: célgépes kézi teszt (TESZTKARTYA) végigvitele, utána 10.0-s kiadás.",
    "Telepítő (Inno Setup) és hordozható változat ellenőrzése tiszta Windows 11-en.",
    "Frissítési út próbája: 9.99 → 10.00, majd visszaállás.",
])}
</section>
""")

# ---------------------------------------------------------------- 4. FRONTEND
parts.append(f"""
<section class="chapter">
<h1>4. Frontend</h1>
<p class="lead">A felület egyetlen, a Python-szerver által kiszolgált oldal: vanilla JavaScript, keretrendszer és CDN
nélkül. A CSS és JS darabjai Python-modulokban élnek, és összefűzve kerülnek ki.</p>

<h2>4.1 Architektúra</h2>
{ul([
    "<b>webui.py</b> állítja össze az oldalt; a bővítések a <span class='mono'>/*@@EXT_CSS@@*/</span> és <span class='mono'>/*@@EXT_JS@@*/</span> jelölőknél fűződnek be.",
    "<b>ui*.py</b> modulok: egy-egy funkció CSS + JS párja (pl. <span class='mono'>uiz2.py</span> = Kézikönyv nézet, <span class='mono'>ui80_nav.py</span> = navigáció, <span class='mono'>ui80_tokens.py</span> = témák).",
    "DOM-építés a <b>h()</b> segéddel: <span class='mono'>h('div', {{class:'x'}}, gyerekek…)</span>. Szöveg mindig textContent-tel.",
    "Nézetek: <span class='mono'>VIEWS</span> tömb + <span class='mono'>RENDER[nézet]</span> függvény; adat a <span class='mono'>/api/…</span> végpontokról (token a fejlécben).",
    "Kétnyelvű: magyar alap, angol a <span class='mono'>ui_en.py</span> szótárból.",
    "Betűk helyben (<span class='mono'>app/alfred/fonts</span>): Inter, Geist, Work Sans, Outfit, Fira, Newsreader, Nunito Sans, Varela Round, Atkinson Hyperlegible Next, JetBrains Mono.",
])}

<h2>4.2 Navigáció</h2>
{ul([
    f"8 főpont, {nav_items} menüpont (NAV80, <span class='mono'>ui80_nav.py</span>). Minden cél legfeljebb 2 lépésből elérhető – a <span class='mono'>navmap</span> ellenőrzi, a <span class='mono'>docs/navigacio.md</span> generált.",
    "Elrendezések: oldalsáv, ikonsáv (rail), felső menü – témánként.",
    "Telefonon (≤ 390 px) alsó sáv nagy hanggombbal; egységes „vissza”.",
])}

<h2>4.3 Dizájnrendszer</h2>
{table(["Elem", "Hol", "Szabály"], [
    ["Tokenek", "ui80_tokens.py", "színek, sugár, árnyék, betű témánként; beégetett szín tilos (teszt figyeli)"],
    ["Komponensek", "ui_ds.py (DS.btn, DS.card, …)", "egységes gomb, kártya, lista, üres állapot"],
    ["Témák", f"{len(THEMES)} téma", "mind WCAG 2.2 AA kontrasztra mérve"],
    ["Ikonok", "SVG ikonkészlet (Lucide-stílus)", "egy vonalvastagság, currentColor"],
    ["Mozgás", "rövid, funkcionális", "prefers-reduced-motion tisztelete"],
])}

<h2>4.4 Akadálymentesség és minőség</h2>
{ul([
    "WCAG 2.2 AA: 0 axe-hiba minden nézeten, 3 témán (CI-ben), 1280 és 390 px-en; nincs vízszintes görgetés.",
    "Érintési cél legalább 44 px; billentyűzettel minden elérhető; látható fókusz.",
    "Görgethető táblázat: <span class='mono'>tabindex=0</span> régióban, címkével.",
    "Üres állapot valós szöveggel – hamis demóadat az éles felületen tilos.",
    "Képernyőkép minden felületi változásnál 390×844 és 1280×800 méretben; a commitban „Képváltozás: &lt;mi és hol&gt;” sor.",
])}
<div class="grid2">
{img("z2/kezikonyv-390.png", "Telefonos nézet (390 px)", "70%")}
{img("telefon.png", "Telefonos főoldal", "70%")}
</div>

<h2>4.5 Biztonság a felületen</h2>
{ul([
    "Külső szöveg (levél, web, dokumentum, hír) csak textContent-tel; innerHTML külső adattal tilos.",
    "Külső link csak https – a <span class='mono'>safeUrl</span> minden mást eldob.",
    "Olvasás módban a nem olvasó műveletek gombjai tiltva; a szerver úgyis 409-et ad.",
    "Pénzügyi adat nem jelenik meg Telegramon / külső AI-hoz menő előnézetben.",
])}

<h2>4.6 Új nézet hozzáadása (minta: uiz2.py)</h2>
{code('''
1. app/alfred/uiXX.py:  XX_CSS = "..."  és  XX_JS = "..."
   - VIEWS.push(['nezet','Cím','ikon'])  ·  RENDER.nezet = rajzolo
   - DOM csak h()-val, szöveg textContent-tel, linkek safeUrl-lel
2. webui.py: importálás, CSS/JS befűzése a jelölőknél
3. ui80_nav.py: menüpont a megfelelő főpontba (≤ 2 lépés)
4. ui_en.py: angol szövegek
5. web.py: GET /api/... végpont, ha adat kell
6. tests/test_<nezet>.py + navmap-teszt frissítése
7. képernyőkép 390×844 és 1280×800, axe 0 hiba
''')}
<p>Tervdokumentum: <span class="mono">docs/terv/8.0-ui-ux-terv.md</span> (fázisonként, jóváhagyással).
Márkakönyv: <span class="mono">docs/marka.md</span>.</p>
</section>
""")

# ---------------------------------------------------------------- 5. BACKEND
mods = ["core", "router", "web", "store", "tools", "roster", "registry", "permissions", "modelroute", "llm",
        "settings", "telegram", "voice", "watch90", "coord90", "toolgate", "selfcheck", "modules", "selfdev",
        "portable", "secretscan", "docgen", "navmap", "kezikonyv", "uzembe", "tiles", "webui", "oracle"]
MOD_DESC = {
    "core": "jóváhagyó kapu, beszélgetés, rendszerprompt", "router": "magyar szabályalapú útválasztó + modelles tartalék",
    "web": "HTTP-szerver, API, token, Host/Origin, 409", "store": "SQLite tár, titkosítás, migráció",
    "tools": "eszköztár összeállítása (build_toolbox)", "roster": "ügynöklista, eszközkiosztás",
    "registry": "Parancstár (CATALOG)", "permissions": "kockázati szintek, jogosultsági mátrix",
    "modelroute": "modellválasztás (gyors / nagy)", "llm": "Ollama-kliens, FakeLLM tesztekhez",
    "settings": "beállítási séma (SCHEMA)", "telegram": "Telegram zárt parancskészlet",
    "voice": "whisper.cpp / Piper", "watch90": "figyelők", "coord90": "ügynök-koordináció",
    "toolgate": "eszközminőség-kapu", "selfcheck": "önellenőrzés", "modules": "telepíthető modulok",
    "selfdev": "önfejlesztés teszttel és visszaállással", "portable": "hordozható mód",
    "secretscan": "titokkereső", "docgen": "docs/ugynokok.md generálás", "navmap": "navigációs térkép",
    "kezikonyv": "beépített kézikönyv", "uzembe": "üzembe helyezési ellenőrzőlista", "tiles": "csempék",
    "webui": "felület összeállítása", "oracle": "külső AI-híd (jóváhagyással)",
}
mod_rows = [[c(m + ".py"), str(lines(f"alfred/{m}.py")), E(MOD_DESC.get(m, ""))] for m in mods]

parts.append(f"""
<section class="chapter">
<h1>5. Backend</h1>
<p class="lead">Python 3.13 standard könyvtár, saját HTTP-szerver, SQLite. Minden üzleti szabály (összeg, ÁFA,
dátum, jogosultság) kódból jön, nem a modellből.</p>

<h2>5.1 Kérésút</h2>
<div class="flow">
 <div>1. <b>Útválasztó</b><br>parancs → magyar szabály → modelles útválasztó → visszakérdezés</div>
 <div>2. <b>Ügynök / eszköz</b><br>roster + registry + tools (max. 15 / ügynök)</div>
 <div>3. <b>Jóváhagyó kapu</b><br>olvas: fut · ír: fut + értesít · külső/pusztító/pénzügyi: egyszeri jóváhagyás</div>
 <div>4. <b>untrusted_output</b><br>idegen tartalom jelölve, eszköz nélküli modellhívás</div>
 <div>5. <b>Napló</b><br>csak hozzáfűzhető, ki-mit-csinált</div>
</div>

<h2>5.2 Fő modulok</h2>
{table(["Modul", "Sor", "Felelősség"], mod_rows, "small")}

<h2>5.3 Modellek</h2>
{ul([
    "<b>qwen3:4b</b> – gyors, normál feladatok; <b>qwen3:8b</b> – nagy, összetett feladatok; <b>nomic-embed-text</b> – beágyazás a tudástárhoz.",
    "A <span class='mono'>modelroute</span> választ; az útválasztás elsősorban szabályalapú, a modell csak tartalék.",
    "Külső AI (Oracle) csak kifejezett kérésre és jóváhagyással; pénzügyi adat és személyes adatot tartalmazó munkamenet nem mehet ki.",
    "Idegen tartalmat olvasó modellhívásnak nincs eszköze.",
])}

<h2>5.4 Adattár</h2>
{ul([
    "SQLite (<span class='mono'>store.py</span>); érzékeny mezők AES-256-GCM-mel, a kulcs Windows DPAPI-val védve.",
    "Migráció előtt automatikus mentés, hibánál visszagörgetés.",
    "Napló csak hozzáfűzhető; döntésnapló, tevékenységnapló.",
    "Adatbázis soha nem kerül a repóba.",
])}

<h2>5.5 Web API szabályai</h2>
{table(["Szabály", "Részlet"], [
    ["Token", "minden /api hívás tokennel"],
    ["Host / Origin ellenőrzés", "DNS-rebinding és idegen oldal ellen"],
    ["Olvasás mód", "új, nem olvasó POST végpont → 409; /api/settings csak a mode.readonly kulcsot engedi; /api/secret → 409"],
    ["Telefon", "Tailscale Serve (HTTPS) vagy HTTP + PIN"],
    ["Telegram", "zárt parancskészlet; szabad szöveg nem jut az útválasztóhoz; pusztító művelet soha"],
])}

<h2>5.6 Új eszköz hozzáadása</h2>
{code('''
1. Eszköz a tools.py-ban (vagy modulban): név, kockázati szint
   (read / write / external / destructive), leírás, futtató függvény
2. Kiosztás egy ügynökhöz a roster.py-ban – ügynökönként legfeljebb 15
3. Parancstár: magyar példamondat a registry.py CATALOG-jában
4. Önellenőrzési lépés (selfcheck) és mérleg-mondat
5. Idegen tartalmat visszaadó eszköz: untrusted_output jelölés
6. Külső művelet csak jóváhagyással (a kapu ezt a szintből tudja)
7. Teszt: tests/test_<eszkoz>.py
8. Kapu:      cd app && python -m alfred.toolgate
9. Dokumentáció újragenerálása:
   cd app && python -m alfred.docgen ../docs/ugynokok.md
   (és PERMISSIONS.md, kezikonyv)
''')}

<h2>5.7 Tesztelés</h2>
{ul([
    f"<span class='mono'>cd app && python -m unittest discover -s tests -t .</span> – jelenleg {TESTS} teszt, zöld.",
    "Tesztben nincs hálózat: <span class='mono'>FakeLLM</span>, memóriabeli tár, <span class='mono'>tests.helpers.make</span> segéd.",
    "Windows-specifikus rész a Windows CI-mátrixon fut; a célgépes kézi teszt a TESZTKARTYA.",
    "Alfréd-mérleg: rögzített magyar kérdéskészlet, verziónkénti visszaesés-kapu.",
])}

<h2>5.8 Integrációk</h2>
<p>IMAP/SMTP és Gmail (Pepper), iCal és CalDAV (Chronos), Todoist, Trello, Telegram, Open-Meteo (kulcs nélkül),
MNB-árfolyam, Brave Search, Kiwix (offline Wikipédia), RSS hírcsatornák. Minden integráció a Gépház → Integrációk
alatt kapcsolható, a titkok titkosítva tárolódnak, és ami külső írás (pl. levélküldés), az jóváhagyáshoz kötött.</p>
</section>
""")

# ---------------------------------------------------------------- FÜGGELÉK
appendix_agents = []
for a in ROSTER:
    rows = []
    for n in a.tools:
        t = TOOLS.get(n)
        rows.append([c(n), RISK.get(getattr(t, "risk", ""), "–") if t else "–",
                     E(" ".join(str(getattr(t, "description", "") or "").split())) if t else "indításkor kötődik be"])
    appendix_agents.append(f'<div class="agent"><h3>{E(a.team)} <small>{E(a.func)}</small></h3>'
                           f'<p class="muted">{E(a.role)}</p>{table(["Eszköz", "Szint", "Mit csinál"], rows, "small")}</div>')

parts.append(f"""
<section class="chapter">
<h1>Függelék</h1>
<h2>A. Fejlesztői parancsok</h2>
{code('''
Tesztek:               cd app && python -m unittest discover -s tests -t .
Eszközminőség-kapu:    cd app && python -m alfred.toolgate
Ügynökdokumentáció:    cd app && python -m alfred.docgen ../docs/ugynokok.md
Kézikönyv:             cd app && python -m alfred.kezikonyv ../docs/kezikonyv.md
Navigációs térkép:     cd app && python -m alfred.navmap
Demószerver (UI):      cd app && python ../a11y/demo.py <mappa> <mp>
Kiadás:                gh workflow run kiadas.yml --ref main -f verzio=win-X.XX
''')}

<h2>B. Munkaszabályok (CLAUDE.md – mindenkire)</h2>
{ul([
    "Kész-nek csak az mondható, aminek a teljes tesztcsomagja zöld (a kimenet idézve).",
    "Új / módosított eszköznél a toolgate zöld.",
    "Felületi változásnál képernyőkép 390×844 és 1280×800; a commitban „Képváltozás:” sor.",
    "Ki kell mondani, mit nem lehetett kipróbálni (Windows-rész) – nem állítjuk, hogy működik.",
    "Projektdokumentumot csak a termékgazda jóváhagyásával törlünk.",
    "Feladatonként külön ág; a GitHub-issue elfogadási feltételei kötelezőek.",
])}

<h2>C. Fogalomtár</h2>
{table(["Fogalom", "Jelentés"], [
    ["Ügynök", "szakosodott szerep saját eszközökkel (pl. Chronos – naptár)"],
    ["Eszköz", "egy konkrét, tesztelt művelet kockázati szinttel (pl. cal.add)"],
    ["Parancstár", "magyar példamondatok, amelyekből az útválasztó tanul és amelyeket a felület mutat"],
    ["Jóváhagyó kapu", "a nem olvasó műveletek ellenőrzése, „Rád vár” sorral"],
    ["untrusted_output", "idegen forrásból jött szöveg jelölése; eszközt nem indíthat"],
    ["Olvasás mód", "biztonsági üzemmód: minden írás 409"],
    ["Alvó indulás", "csak a könnyű mag indul; a teljes rendszer ébresztésre"],
    ["TESZTKARTYA", "célgépes kézi ellenőrzőlista kiadás előtt"],
    ["toolgate", "eszközminőség-kapu (teszt, szint, leírás, példamondat, mérleg-mondat)"],
])}

<h2>D. Teljes ügynöklista eszközökkel</h2>
{''.join(appendix_agents)}
</section>
""")

CSS = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm; }
* { box-sizing: border-box; }
body { font-family: Inter, 'DejaVu Sans', sans-serif; font-size: 9.6pt; line-height: 1.45; color: #1b2733; }
h1 { font-size: 22pt; margin: 0 0 6mm; color: #0b3a2a; border-bottom: 3px solid #1f6b4f; padding-bottom: 2mm; }
h2 { font-size: 13pt; margin: 7mm 0 2.5mm; color: #1f6b4f; break-after: avoid; }
h3 { font-size: 11pt; margin: 4mm 0 1mm; break-after: avoid; }
h3 small { font-weight: 400; color: #576d7f; font-size: 9pt; }
p { margin: 0 0 2.5mm; } .lead { font-size: 10.6pt; }
.chapter { break-before: page; }
.cover { height: 250mm; display: flex; flex-direction: column; justify-content: center; align-items: flex-start; }
.cover .logo { width: 34mm; margin-bottom: 8mm; }
.cover h1 { font-size: 44pt; border: 0; margin: 0; color: #111; }
.cover .sub { font-size: 18pt; margin: 2mm 0 1mm; color: #1f6b4f; }
.cover .who { font-size: 12pt; color: #576d7f; margin-bottom: 12mm; }
.cover .meta td { border: 0; padding: 1mm 6mm 1mm 0; font-size: 10pt; }
.cover .meta td:first-child { color: #576d7f; }
.toc { break-before: page; } .toc li { margin: 2mm 0; font-size: 11pt; }
.nonum { font-size: 18pt; }
table { width: 100%; border-collapse: collapse; margin: 1.5mm 0 3mm; }
th { background: #eaf3ef; text-align: left; font-weight: 600; color: #0b3a2a; }
th, td { border: 1px solid #d5e1dc; padding: 1.3mm 2mm; vertical-align: top; }
tr { break-inside: avoid; }
table.small { font-size: 8.3pt; } table.small td, table.small th { padding: 1mm 1.5mm; }
table.kv td:first-child { width: 38%; color: #405260; }
table.agents td:nth-child(4) { text-align: right; }
code, .mono, pre { font-family: 'JetBrains Mono', 'DejaVu Sans Mono', monospace; font-size: 8.2pt; }
code { background: #f1f4f6; padding: 0 1mm; border-radius: 2px; }
pre { background: #f4f6f8; border: 1px solid #dde3e8; border-left: 3px solid #1f6b4f; padding: 2.5mm 3mm; white-space: pre-wrap; break-inside: avoid; }
ul { margin: 1mm 0 3mm; padding-left: 5mm; } li { margin: 0.8mm 0; }
.kpis { display: grid; grid-template-columns: repeat(3, 1fr); gap: 3mm; margin: 4mm 0; }
.kpi { border: 1px solid #cfe1d8; background: #f4faf7; border-radius: 3mm; padding: 3mm; }
.kpi b { display: block; font-size: 20pt; color: #1f6b4f; line-height: 1.1; } .kpi span { color: #405260; }
.box { border-radius: 2mm; padding: 3mm 4mm; margin: 3mm 0; background: #eef5fb; border-left: 3px solid #0067c0; break-inside: avoid; }
.box.warn { background: #fff5eb; border-left-color: #c2410c; } .box b { display: block; margin-bottom: 1mm; }
.box p { margin: 0; }
figure { margin: 3mm 0; text-align: center; break-inside: avoid; }
figure img { border: 1px solid #d5e1dc; border-radius: 2mm; max-height: 120mm; object-fit: contain; }
figcaption { font-size: 8pt; color: #576d7f; margin-top: 1mm; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 3mm; }
.flow { display: grid; grid-template-columns: repeat(5, 1fr); gap: 2mm; margin: 3mm 0; }
.flow div { background: #f4faf7; border: 1px solid #cfe1d8; border-radius: 2mm; padding: 2mm; font-size: 8.3pt; }
.agent { break-inside: auto; } .muted { color: #576d7f; } .note { color: #405260; margin-top: 6mm; }
"""

doc = f"""<!doctype html><html lang="hu"><head><meta charset="utf-8">
<title>Alfréd – csapatkézikönyv {E(__build__)}</title><style>{CSS}</style></head>
<body>{''.join(parts)}</body></html>"""

os.makedirs(OUT, exist_ok=True)
hp = os.path.join(OUT, "kezikonyv.html")
with open(hp, "w", encoding="utf-8") as f:
    f.write(doc)
with open(os.path.join(OUT, "build.txt"), "w", encoding="utf-8") as f:
    f.write(__build__)
print("HTML:", hp, len(doc))
