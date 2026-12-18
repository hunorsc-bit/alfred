"""E4 (#69): útválasztás a hiánylista eszközeihez (9.1–9.4). Modell nélkül, a fold-olt szövegen; az érték az eredeti szövegből."""
import re

_N = r"(?:az?\s+)?#?(\d{1,6})\.?\s*"
_END = r"\s*[?.!]*$"


def _o(text: str, m, g: int) -> str:
    return text[m.start(g):m.end(g)].strip(" .!?:\"„”")


def e4_rules(text: str, s: str):
    from .router import Route
    text, s = text.strip(), s.strip()

    def R(name, args=None):
        return Route("intent", name, args or {}, 1, 0.92)

    def M(rx):
        return re.match(rx, s)

    # ---- 9.1 Friday: teendő módosítása, keresése
    m = M(r"^(?:modositsd|ird at|nevezd at) " + _N + r"(?:teendo|feladat)\w*\s*:\s*(.+)$")
    if m:
        return R("task.edit", {"id": m.group(1), "title": _o(text, m, 2)})
    m = M(r"^" + _N + r"(?:teendo|feladat)\w* hatarideje\s*:?\s*(.+?)" + _END) or \
        M(r"^(?:tedd at|halaszd el) " + _N + r"(?:teendo|feladat)\w*\s+(?:hataridejet\s+)?(.+?)" + _END)
    if m:
        return R("task.edit", {"id": m.group(1), "due": _o(text, m, 2)})
    m = M(r"^(?:keress|keresd) (?:a |az )?(?:teendo|feladat)\w* kozott\s*:?\s*(.+?)" + _END) or \
        M(r"^(?:van|volt) (?:mar )?(?:ilyen )?(?:teendo|feladat)\w*\s*:\s*(.+?)" + _END)
    if m:
        return R("task.search", {"query": _o(text, m, 1)})

    # ---- 9.1 Chronos: esemény áthelyezése, emlékeztető elhalasztása
    m = M(r"^(?:tedd at|helyezd at|mozgasd at) " + _N + r"(?:esemeny|talalkozo|naptar\w*)\w*\s*:?\s*(.+?)" + _END)
    if m:
        return R("calendar.move", {"id": m.group(1), "when": _o(text, m, 2)})
    m = M(r"^(?:halaszd el|szundiztasd|kesleltesd) " + _N + r"emlekeztet\w*\s*(\d{1,4})\s*(perc|ora)\w*" + _END)
    if m:
        n = int(m.group(2)) * (60 if m.group(3) == "ora" else 1)
        return R("reminder.snooze", {"id": m.group(1), "minutes": str(n)})
    m = M(r"^(?:halaszd el|szundiztasd|tedd at) " + _N + r"emlekeztet\w*\s*:?\s*(.+?)" + _END)
    if m:
        return R("reminder.snooze", {"id": m.group(1), "when": _o(text, m, 2)})
    m = M(r"^(?:halaszd el|szundiztasd) " + _N + r"emlekeztet\w*" + _END)
    if m:
        return R("reminder.snooze", {"id": m.group(1)})

    # ---- 9.1 Pepper: csatolmányok mentése
    m = M(r"^(?:mentsd el|mentsd ki|tedd a dokumentumok koze) " + _N + r"level\w* (?:csatolmany|mellekelt)\w*" + _END) or \
        M(r"^(?:mentsd el|mentsd ki) (?:a |az )?(?:csatolmany|mellekelt)\w* (?:a |az )?(\d{1,4})\.?\s*levelbol" + _END)
    if m:
        return R("mail.attachments", {"ref": m.group(1)})

    # ---- 9.1 Kassza: havi keret
    m = M(r"^(?:allits be )?(?:havi )?keret\s*:?\s*([a-z ]+?)\s*:?\s*([\d][\d  .]*)\s*(?:ft|forint)?" + _END)
    if m and not m.group(1).strip().startswith(("mennyi", "hol")):
        return R("budget.set", {"category": m.group(1).strip(), "amount": re.sub(r"[  .]", "", m.group(2))})
    if re.fullmatch(r"(?:hol tart|mennyi maradt|hogy allok) (?:a |az )?(?:havi )?(?:keret\w*|koltsegkeret\w*)(?: ebben a honapban| a honapban)?\s*[?.!]*|"
                    r"(?:mutasd (?:a )?)?(?:havi )?keretek?(?: allasa| allapota)?\s*[?.!]*|"
                    r"tullepem a keretet\s*[?.!]*", s):
        return R("budget.status")

    # ---- 9.2 Athena / Rocket / Zeus
    m = M(r"^(?:konyveloi csomag|szamlak a konyvelonek|keszitsd el a konyveloi csomagot|szamlacsomag a konyvelonek)"
          r"(?:\s*:?\s*(\d{4}-\d{2}|mult honap|elozo honap))?" + _END)
    if m:
        return R("invoice.export", {"month": m.group(1)} if m.group(1) else {})
    m = M(r"^(?:koltes ?trend|koltesek alakulasa|hogyan alakult a koltes(?:unk|em)?)(?:\s+(kategoriankent|beszallitonkent))?" + _END)
    if m:
        by = {"kategoriankent": "kategória", "beszallitonkent": "beszállító"}.get(m.group(1) or "", "")
        return R("spend.trend", {"by": by} if by else {})
    m = M(r"^(?:az?\s+)?(?:ajanlat\s+)?((?:aj-\d{4}-)?\d{1,4})\.?\s*(?:szamu )?(?:ajanlat\s+)?(?:allapota\s*:?\s*)?"
          r"(elkuldve|elkuldtem|elfogadva|elfogadtak|elutasitva|elutasitottak|lejart|tervezet)" + _END)
    if m and ("ajanlat" in s or s.startswith("aj-")):
        st = {"elkuldtem": "elküldve", "elfogadtak": "elfogadva", "elutasitottak": "elutasítva", "elkuldve": "elküldve",
              "elfogadva": "elfogadva", "elutasitva": "elutasítva", "lejart": "lejárt", "tervezet": "tervezet"}[m.group(2)]
        return R("quote.status", {"number": m.group(1).upper(), "status": st})
    if re.fullmatch(r"(?:mely|melyik) ajanlat\w* (?:kell|kellene|erdemes) utankovet\w*\s*[?.!]*|ajanlat\w* utankovetes\w*\s*[?.!]*|"
                    r"(?:mely|melyik) ajanlatra nem valaszoltak\s*[?.!]*", s):
        return R("quote.followup")

    # ---- 9.3 Hercules: kimutatás, célok
    m = M(r"^szokas(?:ok)? ?(?:kimutatas|statisztika)\w*(?:\s*:?\s*(.+?))?" + _END) or \
        M(r"^(?:hogy allok|hogyan allok) (?:a |az )?(.+?) szokassal" + _END)
    if m:
        return R("habit.stats", {"name": _o(text, m, 1)} if m.group(1) else {})
    m = M(r"^(?:uj cel|celkituzes|cel felvetele)\s*:\s*(.+?)(?:,?\s*hatarido\s*:?\s*(.+?))?" + _END)
    if m:
        a = {"title": _o(text, m, 1)}
        if m.group(2):
            a["due"] = _o(text, m, 2)
        return R("goal.add", a)
    if re.fullmatch(r"(?:mutasd (?:a )?)?celjaim(?:at)?\s*[?.!]*|(?:hol tartok a celjaimmal|mik a celjaim)\s*[?.!]*", s):
        return R("goal.list")

    # ---- 9.3 Storm, Jerome, Mímir
    if re.fullmatch(r"(?:nezd meg|nezz ra|mondd meg) (?:az )?idojarast(?: most| ma)?\s*[?.!]*|(?:milyen )?az ido most\s*[?.!]*", s):
        return R("weather.now")                                  # E5: a több ügynökös kérések gyakori első fele
    m = M(r"^(?:storm,?\s*)?melyik (?:nap )?(?:a legjobb|lesz a legjobb|lenne jo)(?: nap)?(?:\s+(?:a |egy )?(.+?)(?:ra|re|hoz|hez|nak|nek))?" + _END)
    if m:
        return R("weather.plan", {"activity": _o(text, m, 1)} if m.group(1) else {})
    m = M(r"^(?:keress|keresd meg|keress ra) (?:a )?(?:zene\w*|szam\w*)(?: kozott)?\s*:\s*(.+?)" + _END)
    if m:
        return R("music.search", {"query": _o(text, m, 1)})
    m = M(r"^(?:keszits|csinalj|allits ossze) (?:egy )?lejatszasi listat\s*:\s*(.+?)(?:\s*[,–-]\s*(.+?))?" + _END)
    if m:
        a = {"name": _o(text, m, 1)}
        if m.group(2):
            a["query"] = _o(text, m, 2)
        return R("playlist.make", a)
    m = M(r"^(?:mi kapcsolodik|mi fugg ossze|kapcsolodo tetelek) (?:a |az )?#?(\d{1,6})\.?\s*(?:tetel|bejegyzes)\w*" + _END) or \
        M(r"^(?:mimir,?\s*)?kapcsolodo (?:tetelek|bejegyzesek)\s*:?\s*#?(\d{1,6})" + _END)
    if m:
        return R("mimir.related", {"id": m.group(1)})

    # ---- 9.4 Szerkesztő, Herald, Jarvis, Spectre, Sentinel, Hulk
    m = M(r"^(?:foglald ossze|osszefoglalo)(?: (\d{2,3}) szoban)?\s*:\s*(.{80,})$")
    if m and not re.match(r"https?://", text[m.start(2):].strip()):
        a = {"text": text[m.start(2):].strip()}
        if m.group(1):
            a["words"] = m.group(1)
        return R("text.summarize", a)
    m = M(r"^(?:ellenorizd|nezd at) (?:a )?helyesiras\w*\s*:\s*(.+)$") or M(r"^helyesiras\w*(?: ellenorzes)?\s*:\s*(.+)$")
    if m:
        return R("text.check", {"text": text[m.start(1):].strip()})
    m = M(r"^(?:ird at|irasd at|gepeld le) (?:a )?(?:hangfajlt|hangfelvetelt|felvetelt)\s*:\s*(.+?)$")
    if m:
        return R("voice.transcribe", {"path": _o(text, m, 1)})
    m = M(r"^(?:olvasd fel|mondd fel) (?:fajlba|hangfajlba|wavba)\s*:\s*(.+)$")
    if m:
        return R("voice.speak", {"text": text[m.start(1):].strip()})
    if re.fullmatch(r"(?:mennyi (?:az |a )?(?:akku|akkumulator|toltes)\w*|hany szazalek(?:on)? (?:az |a )?akku|"
                    r"(?:mi az )?akku(?:mulator)? ?(?:allapot\w*|szint\w*)|meddig bir(?: meg)? az akku)\s*[?.!]*", s):
        return R("sys.battery")
    m = M(r"^(?:hasonlitsd ossze|vesd ossze) (?:a |az )?(?:aszf|szerzodes|felhasznalasi feltetel)\w*(?:-et|-t)?(?: valtozatait| ket valtozatat)?\s*:\s*(.+?)\s+(?:es|vs\.?|<->)\s+(.+?)" + _END)
    if m:
        return R("asf.compare", {"old_path": _o(text, m, 1), "new_path": _o(text, m, 2)})
    m = M(r"^biztonsagi (?:osszefoglalo|jelentes|riport)(?:\s+(?:az )?(?:utolso )?(\d{1,2}) napr?a?o?l?)?" + _END)
    if m:
        return R("security.report", {"days": m.group(1)} if m.group(1) else {})
    if re.fullmatch(r"(?:ellenorizd|nezd meg) (?:a )?(?:legutobbi |utolso )?mentes\w*\s*[?.!]*|"
                    r"visszaallithato (?:a )?(?:legutobbi |utolso )?mentes\w*\s*[?.!]*|mentes ellenorzes\w*\s*[?.!]*", s):
        return R("backup.verify")
    return None
