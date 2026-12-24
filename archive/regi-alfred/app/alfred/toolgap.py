"""E2 – eszköz-hézagelemzés ügynökönként.

Mit kér a mesterprompt és a szerepkör, mi van meg (roster), és mi hiányzik. A hiánylista kézzel
rangsorolt (GAPS); a valós használatot a kérdésnapló (traces) adja: a célt nem talált kérések
közül melyik illik egy-egy hiányzó eszköz kulcsszavaira. Ügynökönként legfeljebb 15 eszközzel
számol: ha egy ügynök tele van, a sor áthelyezést (MOVES) ír elő, nem 16. eszközt.

    python -m alfred.toolgap ../docs/eszkoz-hianylista.md        # dokumentum (kérdésnapló nélkül)
    python -m alfred.toolgap --naplo [--napok 60]                # a gépen: valós használat a kérdésnaplóból
"""
from __future__ import annotations

import re
import sys
from datetime import datetime, timedelta

from .roster import ROSTER, BY_ID

MAX_TOOLS = 15

# Csomagok (E4): 9.1 napi használat · 9.2 iroda · 9.3 élet · 9.4 tudás és rendszer; E3 = új figyelők.
PACKAGES = {
    "E3": "új figyelők (Quicksilver, Falcon, Wong, Ant-Man)",
    "9.1": "napi használat: teendő, naptár, levél, pénz",
    "9.2": "iroda: ügyfél, ajánlat, számla",
    "9.3": "élet: szokás, idő, zene, tudástár",
    "9.4": "szöveg, hang, rendszer, biztonság",
}

# Áthelyezés, hogy a tele ügynök helyet kapjon (eszköz, honnan, hová, csomag).
MOVES = [
    ("flow.list", "athena", "forge", "9.2"),
    ("flow.run", "athena", "forge", "9.2"),
    ("fx.history", "kassza", "falcon", "E3"),
    ("market.watch", "kassza", "falcon", "E3"),
    ("market.quote", "kassza", "falcon", "E3"),
]

# (rang, ügynök, eszköz, csomag, kockázat, forrás, miért, kulcsszó-regex a kérdésnaplóhoz)
# kockázat: olvas | helyi írás | jóváhagyás ; forrás: MP<n> = mesterprompt-alapelv, szerep = roster-szerep,
# D14 = döntés az új figyelőkről.
GAPS = [
    (1, "friday", "task.edit", "9.1", "helyi írás", "szerep",
     "teendő címének és határidejének módosítása – most csak törölni és újra felvenni lehet",
     r"(modosits|ird at|nevezd at).*(teendo|feladat)|(teendo|feladat).*(holnapra|at.*napra)"),
    (2, "chronos", "calendar.move", "9.1", "jóváhagyás", "szerep",
     "esemény áthelyezése másik időpontra; külső naptárnál jóváhagyással (MP6)",
     r"(tedd at|helyezd at|told at|halaszd).*(esemeny|talalkozo|megbeszeles|naptar)"),
    (3, "chronos", "reminder.snooze", "9.1", "helyi írás", "szerep",
     "emlékeztető elhalasztása (10 perc, 1 óra, holnap)",
     r"(szundi|halaszd|kesobb szolj|szolj.*kesobb)"),
    (4, "friday", "task.search", "9.1", "olvas", "szerep",
     "keresés a teendők között (lezártak is)",
     r"(keresd|melyik).*(teendo|feladat)"),
    (5, "pepper", "mail.attachments", "9.1", "helyi írás", "szerep",
     "levél csatolmányának mentése a Dokumentumok közé (Dr. Strange olvassa); idegen tartalom: untrusted_output",
     r"(csatolmany|melleklet)"),
    (6, "kassza", "budget.set", "9.1", "helyi írás", "szerep",
     "havi keret kategóriánként – csak helyben (pénzügyi adat soha nem megy ki)",
     r"(keret|koltsegvetes|budget)"),
    (7, "kassza", "budget.status", "9.1", "olvas", "szerep",
     "hol tart a havi keret, mennyi maradt",
     r"(mennyi maradt|keretbol|keretem)"),
    (8, "zeus", "quote.status", "9.2", "helyi írás", "szerep",
     "ajánlat állapota: elküldve / elfogadva / elutasítva",
     r"ajanlat.*(elfogad|elutasit|allapot)"),
    (9, "zeus", "quote.followup", "9.2", "helyi írás", "szerep",
     "utánkövetés: emlékeztető X nap múlva a válasz nélküli ajánlatra (levél csak piszkozat)",
     r"ajanlat.*(utanakovet|ra kell kerdezni|nem valaszolt)"),
    (10, "athena", "invoice.export", "9.2", "helyi írás", "szerep",
     "havi számlacsomag a könyvelőnek (CSV + PDF-ek egy mappába), küldés nélkül",
     r"(konyvelo|konyvelonek|szamlacsomag)"),
    (11, "rocket", "spend.trend", "9.2", "olvas", "szerep",
     "költés havonta, 12 hónapos trend beszállítóra / kategóriára",
     r"(koltes|kiadas).*(trend|honaprol|alakul)"),
    (12, "hercules", "habit.stats", "9.3", "olvas", "szerep",
     "szokás havi kimutatása (teljesítés %, leghosszabb sorozat)",
     r"szokas.*(statisztika|kimutatas|hany szazalek)"),
    (13, "hercules", "goal.add", "9.3", "helyi írás", "szerep",
     "cél felvétele határidővel, szokásokhoz kötve",
     r"(uj cel|celom|celkent)"),
    (14, "hercules", "goal.list", "9.3", "olvas", "szerep",
     "célok és haladás",
     r"(celjaim|hol tartok a cel)"),
    (15, "storm", "weather.plan", "9.3", "olvas", "szerep",
     "melyik nap a legjobb egy szabadtéri programra a 7 napból",
     r"(melyik nap|mikor).*(jo ido|futni|setalni|kirandul|biciklizni)"),
    (16, "jerome", "music.search", "9.3", "olvas", "szerep",
     "keresés a helyi zenék között lejátszás nélkül",
     r"(van.*zene|keresd.*(dal|zene|szam))"),
    (17, "jerome", "playlist.make", "9.3", "helyi írás", "szerep",
     "lejátszási lista helyi fájlokból (hangulat vagy előadó szerint)",
     r"(lejatszasi lista|playlist)"),
    (18, "mimir", "mimir.related", "9.3", "olvas", "MP7",
     "kapcsolódó tételek a tudástárban (címke + szöveg hasonlóság) – tudásbázis-építés",
     r"(kapcsolod|hasonlo).*(tudastar|mentett)"),
    (19, "szerkeszto", "text.summarize", "9.4", "olvas", "szerep",
     "szöveg összefoglalása megadott hosszra – idegen szöveg: eszköz nélküli modellhívás",
     r"(foglald ossze|osszefoglalo|roviden mi all)"),
    (20, "szerkeszto", "text.check", "9.4", "olvas", "MP12",
     "magyar helyesírás- és egyeztetés-ellenőrzés javaslatokkal (szabályalapú + modell)",
     r"(helyesiras|elirasok|nyelvhelyesseg)"),
    (21, "herald", "voice.transcribe", "9.4", "helyi írás", "szerep",
     "hangfájl átírása szöveggé helyben (whisper.cpp) – jegyzetbe",
     r"(irasd at|atiras|hangfelvetel)"),
    (22, "herald", "voice.speak", "9.4", "helyi írás", "szerep",
     "szöveg felolvasása hangfájlba (Piper) – helyben",
     r"(olvasd fel|felolvas|hangfajlba)"),
    (23, "hulk", "backup.verify", "9.4", "olvas", "MP8",
     "mentés ellenőrzése: megnyitható-e, sértetlen-e (visszaállítás előtt)",
     r"(ellenorizd|jo-e).*mentes"),
    (24, "jarvis", "sys.battery", "9.4", "olvas", "szerep",
     "akkuállapot és becsült üzemidő (Legion Go)",
     r"(akku|akkumulator|toltottseg|merul)"),
    (25, "spectre", "asf.compare", "9.4", "olvas", "szerep",
     "két ÁSZF / szerződésváltozat eltérései (nem jogi tanács)",
     r"(aszf|szerzodes).*(elter|kulonbseg|osszevet)"),
    (26, "sentinel", "security.report", "9.4", "olvas", "MP6",
     "heti biztonsági összefoglaló: jóváhagyások, elutasítások, titok- és injekció-találatok",
     r"(biztonsagi|biztonsag).*(osszefoglalo|jelentes|riport)"),
    # E3 – új figyelők (D14): csak olvasnak, döntésnél Rád vár kártya.
    (27, "quicksilver", "watch.mail", "E3", "olvas", "D14",
     "levélfigyelés 30 percenként (csendes órákban szünetel); fontos levélnél Rád vár kártya",
     r"(szolj|figyeld).*(level|email)"),
    (28, "falcon", "watch.fx", "E3", "olvas", "D14",
     "árfolyamfigyelés (MNB), küszöbnél jelzés – az Árfolyam csempe gazdája",
     r"(szolj|figyeld).*(arfolyam|euro|forint)"),
    (29, "wong", "watch.calendar", "E3", "olvas", "D14",
     "külső naptár szinkronja 30 percenként, ütközésnél Rád vár kártya",
     r"(szinkron|frissitsd).*naptar"),
    (30, "antman", "watch.inbox", "E3", "olvas", "D14",
     "beérkező számlák figyelése (mappa / levél), a Számlasorba tesz, jóváhagyásra",
     r"(beerkezo|uj) szamla"),
    (31, "forge", "watch.status", "E3", "olvas", "D14",
     "a négy figyelő állapota egy listában (Forge indítja a figyelőket)",
     r"figyelok"),
]

# Tele vagy szándékosan szűk ügynökök – miért nincs új sor.
NOTES = {
    "alfred": "tele (15); új koordinátor-képesség az E5-ben (többügynökös kérés), nem új eszközzel",
    "archivum": "tele (15); a csatolmány-mentést Pepper adja, Dr. Strange csak olvassa",
    "rose": "tele (15)",
    "stark": "tele (15); új irodai formátum csak csere árán",
    "hawkeye": "tele (15)",
    "docops": "tele (15)",
    "fury": "tele (15)",
    "steve": "14 – szándékosan nincs önfejlesztés-eszköz (M4: jóváhagyás csak a felületen)",
    "oracle": "szándékosan szűk: külső AI csak kérésre, pénzügyi adat soha",
    "ultron": "szándékosan szűk: engedélylistás háttérfelügyelet",
    "banner": "elég (11)",
    "forge": "kap 2 áthelyezett eszközt (flow.list, flow.run) Athenától, és a figyelők összesítőjét (watch.status)",
    "thor": "E1-ben ébredt, 10 eszköz – használat után bővül",
}

NEW_AGENTS = {
    "quicksilver": "Quicksilver", "falcon": "Falcon", "wong": "Wong", "antman": "Ant-Man",
}


def fold(s: str) -> str:
    tr = str.maketrans("áéíóöőúüűÁÉÍÓÖŐÚÜŰ", "aeiooouuuaeiooouuu")
    return re.sub(r"\s+", " ", (s or "").translate(tr).lower()).strip()


def current() -> dict:
    return {a.id: list(a.tools) for a in ROSTER}


def plan() -> dict:
    """Ügynök → eszközlista a hiánylista és az áthelyezések után."""
    out = current()
    for aid in NEW_AGENTS:
        out.setdefault(aid, [])
    for tool, src, dst, _ in MOVES:
        if tool in out.get(src, []):
            out[src].remove(tool)
        out.setdefault(dst, [])
        if tool not in out[dst]:
            out[dst].append(tool)
    for _, aid, tool, *_ in GAPS:
        out.setdefault(aid, [])
        if tool not in out[aid]:
            out[aid].append(tool)
    return out


def done(aid: str, tool: str) -> bool:
    """A sor kész: az eszköz már ennél az ügynöknél van a rosterben."""
    return tool in current().get(aid, [])


def problems(existing=None) -> list:
    """Ellenőrzés: nincs 15 fölötti ügynök, nincs más ügynöknél foglalt eszköznév, nincs ismeretlen ügynök."""
    errs = []
    cur = current()
    taken = {t for a, tools in cur.items() for t in tools}
    if existing is not None:
        taken |= set(existing)
    seen = set()
    for row in GAPS:
        _, aid, tool, pkg, *_ = row
        if aid not in BY_ID and aid not in NEW_AGENTS:
            errs.append(f"ismeretlen ügynök: {aid}")
        if tool in taken and not done(aid, tool):
            errs.append(f"már létező eszköz: {tool}")
        if tool in seen:
            errs.append(f"kétszer szerepel: {tool}")
        if pkg not in PACKAGES:
            errs.append(f"ismeretlen csomag: {pkg}")
        seen.add(tool)
    for aid, tools in plan().items():
        if len(tools) > MAX_TOOLS:
            errs.append(f"{aid}: {len(tools)} eszköz (> {MAX_TOOLS})")
    return errs


# ------------------------------------------------------------ valós használat (kérdésnapló)
def usage(db, days: int = 60, now=None) -> dict:
    """Hiánysor → hány célt nem talált (vagy hibás) kérés illett rá az utolsó `days` napban."""
    now = now or datetime.now()
    since = (now - timedelta(days=days)).isoformat(timespec="seconds")
    rows = db.execute("SELECT text, kind, ok FROM traces WHERE ts>=?", (since,)).fetchall()
    missed = [fold(r[0]) for r in rows if (r[1] in ("chat", "clarify") or not r[2]) and r[0]]
    out = {}
    for _, aid, tool, *_, rx in GAPS:
        n = sum(1 for t in missed if re.search(rx, t))
        if n:
            out[tool] = n
    return {"missed": len(missed), "requests": len(rows), "hits": out}


def ranked(hits: dict | None = None) -> list:
    """Rangsor: elöl a kérdésnaplóban gyakori hiány, utána a kézi rang."""
    hits = hits or {}
    return sorted(GAPS, key=lambda g: (-hits.get(g[2], 0), g[0]))


def _name(aid: str) -> str:
    a = BY_ID.get(aid)
    return a.team if a else NEW_AGENTS.get(aid, aid)


def render_md(use: dict | None = None) -> str:
    cur, after = current(), plan()
    hits = (use or {}).get("hits", {})
    L = ["# Eszköz-hiánylista ügynökönként (E2, #67)", "",
         "Generálva: `python -m alfred.toolgap ../docs/eszkoz-hianylista.md` – kézzel ne szerkeszd, "
         "a forrás az `app/alfred/toolgap.py`.", "",
         "Források: a [mesterprompt](terv/mesterprompt.md) alapelvei (MP1–MP14), az ügynökök szerepe "
         "(roster), a D14 döntés (új figyelők), és a gépen a kérdésnapló (célt nem talált kérések).", "",
         f"Szabály: ügynökönként legfeljebb {MAX_TOOLS} eszköz. Ha egy ügynök tele van, áthelyezés kell, nem 16. eszköz.", ""]
    L += ["## Valós használat (kérdésnapló)", ""]
    if use is None:
        L += ["Ez a példány kérdésnapló nélkül készült (fejlesztői gép). A gépen:", "",
              "```", "python -m alfred.toolgap --naplo --napok 60", "```", "",
              "kiírja, hány célt nem talált kérés illett az egyes hiánysorokra, és ez alapján újrarangsorol.", ""]
    else:
        L += [f"Utolsó időszak: {use['requests']} kérés, ebből {use['missed']} nem talált célt.", ""]
        if hits:
            L += ["| Eszköz | Illő kérés |", "|---|---:|"]
            L += [f"| `{t}` | {n} |" for t, n in sorted(hits.items(), key=lambda x: -x[1])]
        else:
            L += ["Egyik hiánysorra sem illett célt nem talált kérés."]
        L += [""]
    L += ["## Rangsorolt hiánylista", "",
          "| # | Ügynök | Új eszköz | Csomag | Kockázat | Forrás | Miért | Kész |", "|---:|---|---|---|---|---|---|:---:|"]
    for i, (_, aid, tool, pkg, risk, src, why, _rx) in enumerate(ranked(hits), 1):
        extra = f" (napló: {hits[tool]})" if tool in hits else ""
        L.append(f"| {i} | {_name(aid)} | `{tool}` | {pkg} | {risk} | {src} | {why}{extra} | {'✅' if done(aid, tool) else '–'} |")
    L += ["", "Kockázat: *olvas* – nincs jóváhagyás; *helyi írás* – csak a helyi adatbázisba/fájlba ír, "
          "visszavonható; *jóváhagyás* – külső vagy visszafordíthatatlan, kártya a Rád vár sorba (MP6).", ""]
    L += ["## Áthelyezések", "", "| Eszköz | Honnan | Hová | Csomag | Kész |", "|---|---|---|---|:---:|"]
    L += [f"| `{t}` | {_name(s)} | {_name(d)} | {p} | {'✅' if done(d, t) else '–'} |" for t, s, d, p in MOVES]
    L += ["", "## Csomagok (E3, E4)", ""]
    for pkg, desc in PACKAGES.items():
        rows = [g for g in GAPS if g[3] == pkg]
        k = sum(1 for g in rows if done(g[1], g[2]))
        L.append(f"- **{pkg}** – {desc}: " + ", ".join(f"`{g[2]}`" for g in rows) + f" ({k}/{len(rows)} kész)")
    L += ["", "## Ügynökök: most → utána", "",
          f"| Ügynök | Most | Utána | Szabad hely | Megjegyzés |", "|---|---:|---:|---:|---|"]
    order = [a.id for a in ROSTER] + [a for a in NEW_AGENTS if a not in BY_ID]
    for aid in order:
        n0, n1 = len(cur.get(aid, [])), len(after.get(aid, []))
        note = NOTES.get(aid, "figyelő (E3)" if aid in NEW_AGENTS else "")
        L.append(f"| {_name(aid)} | {n0} | {n1} | {MAX_TOOLS - n1} | {note} |")
    errs = problems()
    L += ["", "## Ellenőrzés", "",
          "Rendben: egyik ügynök sem lépi át a 15-öt, nincs foglalt eszköznév." if not errs
          else "HIBA: " + "; ".join(errs), ""]
    return "\n".join(L)


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    use = None
    if "--naplo" in argv:
        days = 60
        if "--napok" in argv:
            days = int(argv[argv.index("--napok") + 1])
        import os
        import sqlite3
        from .terminal import data_dir
        path = os.path.join(data_dir(), "alfred.db")
        db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)       # csak olvas
        try:
            use = usage(db, days)
        finally:
            db.close()
    md = render_md(use)
    paths = [a for a in argv if a.endswith(".md")]
    if paths:
        with open(paths[0], "w", encoding="utf-8", newline="\n") as f:
            f.write(md)
        print(paths[0])
    else:
        print(md)
    return 1 if problems() else 0


if __name__ == "__main__":
    raise SystemExit(main())
