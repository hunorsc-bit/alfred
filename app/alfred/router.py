"""Útválasztó: 0. parancsok -> 1. szabályok -> 3. LLM-router -> 4. visszakérdezés.

A kód dönt előbb; az LLM csak akkor kerül sorra, ha a szabályok nem találnak.
"""

import difflib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime

from .dateparse import parse
from .llm import EmergencyStop
from .text import fold, norm

LLM_CONF_MIN = 0.6
DEV_ADD_RE = re.compile(r"^\s*(?:uj\s+)?(?:fejlesztesi\s+(?:igeny|kereses?|otlet)|fejlesztendo)\s+(\S+?)\s*:\s*(.+)$", re.S)
DEV_TASK_RE = re.compile(r"^\s*(?:steve\w*[\s,:-]+)?(?:(?:uj\s+)?fejlesztes|fejleszd|(?:uj\s+)?fejlesztesi\s+feladat|"
                         r"feladat\s+steve-?nek)\s*[:,]\s*(.+)$", re.S)
DEV_PUB_RE = re.compile(r"^(?:kuld(?:d|jed)?|tedd|tegyed)\s+(?:fel\s+|ki\s+)?(?:a\s+)?github-?ra\s+(?:a\s+)?#?(\d+)\.?"
                        r"(?:\s+(?:szamu\s+)?(?:fejlesztesi\s+)?(?:feladatot|fejlesztest))?$|"
                        r"^(?:a\s+)?#?(\d+)\.?\s+(?:szamu\s+)?(?:fejlesztesi\s+)?feladato?t?\s+(?:kuldd|tedd)\s+(?:fel\s+|ki\s+)?"
                        r"(?:a\s+)?github-?ra$")
DEV_TASKS_RE = re.compile(r"^(?:mutasd\s+(?:a\s+)?|mik\s+(?:a\s+)?)?(?:fejlesztesi\s+feladatok|steve\s+feladatai|"
                          r"steve-?feladatok)$")
DEV_DONE_RE = re.compile(r"^fejlesztesi\s+igeny\s*#?(\d+)\s*[:.]?\s*(kesz|megoldva|lezarva|lezart|ujra|ujranyit\w*)$")
DEV_LIST_RE = re.compile(r"^(?:(?:az|a|mutasd|mutasd\s+a|listazd|kerem|mik|mi|lista|osszes|nyitott|kesz|lezart|minden)\s+)*"
                         r"fejlesztesi\s+igeny\w*")


@dataclass
class Route:
    kind: str                  # command | intent | agent | chat | clarify
    name: str = ""
    args: dict = field(default_factory=dict)
    tier: int = 1
    confidence: float = 1.0
    note: str = ""


# ---------------------------------------------------------------- segédek
def fuzzy_stem(tokens, stem: str) -> bool:
    for t in tokens:
        if t.startswith(stem):
            return True
        if len(stem) >= 5 and len(t) >= len(stem) - 1:
            if difflib.SequenceMatcher(None, t[:len(stem) + 1], stem).ratio() >= 0.86:
                return True
    return False


def _toks(s: str) -> list:
    return re.findall(r"[a-z0-9]+", fold(s))


EXACT = {
    "parancsok": "parancsok", "parancstar": "parancsok", "mutasd a parancsokat": "parancsok", "mit tudsz": "parancsok",
    "segitseg": "help", "sugo": "help", "help": "help",
    "kilepes": "exit", "end": "end", "ebredj": "ebredj", "viszlat": "exit", "kilep": "exit", "exit": "exit", "quit": "exit",
}

OBJ_STEMS = {
    "reminder": [("emlekezt", 2.0), ("szolj", 1.5)],
    "calendar": [("naptar", 2.0), ("esemeny", 1.5), ("talalkozo", 1.5), ("megbeszeles", 1.5)],
    "note": [("jegyzet", 2.0), ("jegyez", 1.0)],
    "task": [("feladat", 2.0), ("teendo", 2.0)],
}
LIST_RE = re.compile(r"\b(mit jegyez\w*|mit ir\w*|mutas\w*|listaz\w*|lista|sorold\w*|olvass?\w*|mi van|mik vannak|"
                     r"mik a|mi a|milyen|mennyi|mit kell|mi lesz|van e|van-e|mikor|hany)\b")
ADD_RE = re.compile(r"\b(veg[yj]\w* fel|vedd fel|ir[jd]\w*|jegyez\w*|foglal\w*|emlekeztess\w*|"
                    r"hozz\w* letre|adj\w* hozza|teg[yj]\w*|tedd|rogzit\w*|ments\w*|"
                    r"szeretnem|szeretnek|kerek|uj|ujat|allits\w*)\b")
EDIT_RE = re.compile(r"\b(szerkesz\w*|modosit\w*|alakitsd at|valtoztasd meg)\b")
DELETE_RE = re.compile(r"\b(torol\w*|tavolit\w*|dobd ki|vedd ki|szuntesd)\b")
DONE_RE = re.compile(r"\b(kesz|elvegez\w*|teljesit\w*|kipipal\w*)\b")
PLURAL_RE = re.compile(r"\b(jegyzetei\w*|feladatai\w*|teendoi\w*|emlekeztetoi\w*|esemenyei\w*|"
                       r"naptaram\w*|programom\w*|teendom\w*)\b")
AGENT_RE = re.compile(r"\bugynok\w*")
NEW_RE = re.compile(r"\b(uj\w*|hozz\w* letre|letrehoz\w*|keszits\w*|csinalj\w*|csinalni|"
                    r"szeretnek|szeretnem|epits\w*)\b")

PHRASES = [r"(?:a|az)\s+(?:naptar|jegyzet|feladat|teendo|esemeny)\w*(?:\s+koze)?", r"szolj\w*",
           r"jegyez\w* fel", r"veg[yj]\w* fel", r"vedd fel", r"ir[jd]\w* (?:fel|be)", r"tedd be",
           r"teg[yj]\w* be", r"hozz\w* letre", r"jegyez\w* meg", r"jegyez\w*", r"ir[jd]\w*",
           r"emlekeztess\w*", r"emlekeztet\w*", r"naptar\w*", r"jegyzet\w*", r"feladat\w*",
           r"teendo\w*", r"esemeny\w*", r"kerlek", r"kerem", r"legyszi", r"szeretnem",
           r"szeretnek", r"kerek", r"nekem", r"engem", r"tedd"]
CMD_STEMS = ("emlekezt", "naptar", "jegyzet", "feladat", "teendo", "esemeny")
LEAD_STOP = {"hogy", "uj", "egy"}
TRAIL_STOP = {"ra", "re", "be"}


def clean_title(rest: str) -> str:
    """A dátum nélküli szövegből a parancsszavak eltávolítása."""
    m = re.search(r"(?<!\d):|:(?!\d)", rest)
    if m and rest[m.end():].strip():
        return rest[m.end():].strip(" ,.;:-–")
    f = fold(rest)
    chars = list(rest)
    for pat in PHRASES:
        for mm in re.finditer(r"\b" + pat + r"\b", f):
            for i in range(mm.start(), mm.end()):
                chars[i] = " "
    words = [w for w in "".join(chars).split()
             if not any(fuzzy_stem([fold(w).strip(".,;:!?-")], st) for st in CMD_STEMS)]

    def _edge(w, stop):
        x = norm(w).strip(".,;:!?-")
        return x == "" or x in stop

    while words and _edge(words[0], LEAD_STOP):
        words.pop(0)
    while words and _edge(words[-1], TRAIL_STOP):
        words.pop()
    return " ".join(words).strip(" ,.;:-–")


def blank_phrases(text: str, pats) -> str:
    """Az ékezetmentes minták találatait kitörli az eredeti (ékezetes) szövegből."""
    f = fold(text)
    chars = list(text)
    if len(f) != len(text):
        return text
    for pat in pats:
        for m in re.finditer(pat, f):
            for i in range(m.start(), m.end()):
                chars[i] = " "
    return " ".join("".join(chars).split()).strip(" ,.;:-–?!")


def first_int(text: str):
    m = re.search(r"(?<![\d:.])#?(\d{1,6})(?![\d:]|\.\d)", text)
    return int(m.group(1)) if m else None


NUMW = {"egy": 1, "ket": 2, "ketto": 2, "harom": 3, "negy": 4, "ot": 5, "hat": 6, "het": 7, "nyolc": 8,
        "kilenc": 9, "tiz": 10, "tizenot": 15, "husz": 20, "harminc": 30, "negyven": 40, "otven": 50,
        "hatvan": 60, "fel": 0.5, "negyed": 0.25, "haromnegyed": 0.75, "masfel": 1.5}
UNIT = {"masodperc": 1, "mp": 1, "perc": 60, "ora": 3600}
DUR_RE = re.compile(r"\b(\d+(?:[.,]\d+)?|[a-z]+)\s*(masodperc|mp|perc|ora)\w*")


def duration_seconds(text: str):
    """'10 perc', 'fél óra', 'másfél óra', '1 óra 30 perc' -> másodperc (None, ha nincs időtartam)."""
    f = fold(text)
    total, found = 0.0, False
    for m in DUR_RE.finditer(f):
        w = m.group(1)
        if w[0].isdigit():
            n = float(w.replace(",", "."))
        elif w in NUMW:
            n = NUMW[w]
        else:
            continue
        total += n * UNIT[m.group(2)]
        found = True
    return int(total) if found and total > 0 else None


TIMER_RE = re.compile(r"\b(idozit\w*|stopper\w*|timer\w*|ebreszto\w*)")
BRIEF_RE = re.compile(r"\b(napi (lista|osszefoglalo|jelentes|teendo\w*)|reggeli (osszefoglalo|jelentes|brief)|"
                      r"mai napom|mi a mai nap|napirend\w*|mit csinalok ma|mi a mai program|mai teendo\w*|"
                      r"brief)\b")
WEEK_RE = re.compile(r"\b(heti (terv\w*|lista|osszefoglalo|beosztas|program\w*|naptar\w*|jelentes|teendo\w*)|"
                     r"mi lesz (a )?(jovo|kovetkezo|ezen a) (het|heten)\w*|mit csinalok (a )?(jovo|kovetkezo|ezen a) het\w*|"
                     r"mai? het\w* (terv|program|beosztas)\w*|a het(i)? (terv|program|beosztas)\w*|het (terv|program))\b")
# Ha az üzenet jegyzetet/emlékeztetőt/feladatot ad fel, a benne szereplő „heti terv”/„napi lista” csak tartalom.
SAVE_LEAD_RE = re.compile(r"^\s*(jegyez\w*|feljegyez\w*|emlekeztess\w*|uj feladat|vegy\w* fel|ird fel|irj fel)\b")
BACKUP_RE = re.compile(r"^\s*(alfred\w*\W+)?(kerlek\W+)?(mentsd (el )?(az )?(adat\w*|alfred\w*)|"
                       r"(biztonsagi )?mentes (most|keszits\w*)|backup (most|keszits\w*)|"
                       r"keszits (egy )?(biztonsagi )?(mentest|backupot))\W*$")
BACKUP_LIST_RE = re.compile(r"\b(mentesek\w*|mentesi lista|milyen mentes\w*|mikor volt (az )?utols\w* mentes)\b")
DOCTOR_RE = re.compile(r"\b(gyors diagnosztika|diagnosztika|doktor|hulk (ellenorzes|diagnosztika))\b")
BANNER_STATUS_RE = re.compile(r"\b(banner|rendszer ?allapot\w*|cpu|processzor\w*|vram|"
                              r"(gep|laptop|proci|cpu)\w* (homerseklet|hofok|meleg)\w*|"
                              r"(homerseklet|hofok)\w* (a )?(gep|laptop|cpu|proci)\w*|"
                              r"mennyi (memoria|ram)\w*|memoria ?(hasznalat|allapot)\w*|melyik modell fut)\b")
BANNER_STOP_RE = re.compile(r"\b(veszleall\w*|veszfek\w*|azonnal (allj|alljon|allits\w*)|allj le|"
                            r"allitsd le (a )?(modell|generalas)\w*|emergency)\b")
BANNER_UNLOAD_RE = re.compile(r"\b(urits\w* ki|toroljd? a modell\w* a memoria\w*|modell\w* kiurit\w*|"
                              r"szabaditsd fel a (memoria|vram)\w*|unload)\b")
ROSE_RE = re.compile(r"\b(nezz utana|nezz utána|kutasd ki|kutass\w*|kutatas\w*|derits ki|"
                     r"jelentest? (keszit|irj)\w*)\b")
URL_RE = re.compile(r"https?://[^\s<>\"')]+")
READ_RE = re.compile(r"\b(olvas\w*|nyisd\w*|nezd meg|nezz ra|mi van (itt|ezen|az oldalon|a linken|ebben)|foglald\w*|"
                     r"osszefoglal\w*|toltsd le|tolt\w* le|mirol szol|lenyeg\w*|elemezd|mit ir)\b")
SUMMARY_RE = re.compile(r"\b(foglald\w*|osszefoglal\w*|lenyeg\w*|mirol szol)\b")
HUM_RE = re.compile(r"\b(humaniz\w*|emberibb\w*|emberibe\w*|termeszetesebb\w*|gepies\w*|gepszag\w*|ai[- ]?szag\w*)")
TREND_RE = re.compile(r"\b(trend\w*|elmult (30|harminc) nap\w*|elmult (egy )?honap\w*|utobbi (30|harminc) nap\w*|last30\w*)\b")
# SHERLOCK: magyar hírek
NEWS_WORD = re.compile(r"\b(sherlock\w*|hirek\w*|hir(?!lev|det)\w*|hirei\w*|hirkovet\w*|hirportal\w*|hirolvas\w*|hirfolyam\w*|hirfeed\w*|hirosszefoglal\w*|hirado\w*|"
                       r"rss\w*|feed(?!back)\w*|csatorna\w*|hirforras\w*)\b")   # hírlevél, feedback nem hír
NEWS_NOTE_VERB = re.compile(r"\b(jegyez\w*|ments\w*|emlekeztess\w*|ird fel|irj fel)\b")
NEWS_UNFOLLOW = re.compile(r"\b(ne kovesd|ne kovess|hagyd abba|allitsd le|allj le|kapcsold ki|kikapcsol\w*|leallit\w*)\b.*"
                           r"\b(kovet\w*|hirkovet\w*|hirek\w*|sherlock\w*|hirfolyam\w*)|\b(kovetes\w* (le|ki)|kovetes\w* leallit\w*)\b")
NEWS_FOLLOW = re.compile(r"\b(kovesd|kovess|kovet\w* (inditsd|kapcsold|kezdd)|inditsd el|kapcsold be|kezdd el|figyeld)\b")
NEWS_REFRESH = re.compile(r"\b(frissits\w*|toltsd le|szedd le|gyujtsd|olvasd be|toltsd be|frissites)\b")
NEWS_PORTALS = re.compile(r"\b(top ?(25|huszonot)\b.*portal|portal\w*.*(lista|rangsor|top)|hirportal\w*|toplista|"
                          r"olvasottsag\w*|nepszerusegi)\b")
NEWS_STATUS = re.compile(r"\b(allapot\w*|status\w*|mukodik|hogy all)\b")
NEWS_SEARCH = re.compile(r"\b(keress\w*|talald meg|mit irnak|mit ir\w*|van (hir|valami))\b")
NEWS_TOP = re.compile(r"\b(top ?\d+|legfontosabb|legnepszerubb|friss|uj|mai|aktualis|mutasd|listazd|sorold|olvasd|mi ujsag|"
                      r"mi tortent|mik a|mi a)\b")
MIN_RE = re.compile(r"(\d{1,3})\s*perc")
MODE_ON = re.compile(r"^((legyel|beszelj|valaszolj) )?(roviden|tomoren)( valaszolj)?$|^(kapcsold be a )?rovid mod(ot)?( be)?$|^tomor mod( be)?$")
MODE_OFF = re.compile(r"^(normal|reszletes) mod(ot)?( be)?$|^(valaszolj|beszelj|legyel) reszletesen$|"
                      r"^ne legyel (roviden|tomor)$|^kapcsold ki a rovid modot$|^rovid mod ki$")
NOTE_SEARCH_RE = re.compile(r"^\s*(?:keress\w*|kutass\w*|talald meg|nezd meg)\s+(?:(?:a|az)\s+)?jegyzet\w*"
                            r"(?:\s+(?:kozott|ben|bol))?\s*[:,]\s*(.+)$|"
                            r"^\s*keress\w*\s+(?:(?:a|az)\s+)?jegyzet\w*\s+(?:(?:kozott|ben|bol)\s+)?([^:]+)$", re.S)

# PEPPER: dokumentumok és levelezés (2.8)
_DOC_EXT = r"(?:pdf|docx|xlsx|txt|md|csv|json|log|html?|png|jpe?g)"
FILE_RE = re.compile(r"[\"“„'‘]([^\"”“'’]+?\." + _DOC_EXT + r")[\"”“'’]|(\S+?\." + _DOC_EXT + r")(?=[\s,.;:!?)]|$)", re.I)
DOC_WORD = re.compile(r"\b(dokumentum\w*|doksi\w*|fajl\w*|pdf\w*)\b")
EMAIL_RE = re.compile(r"[\w.+'-]+@[\w-]+(?:\.[\w-]+)+")
LEVEL_RE = re.compile(r"\b(level\w*|e-?mail\w*|postalad\w*|inbox|gmail\w*)\b")
PATH_RE = re.compile(r"[\"“„']((?:~|/|[A-Za-z]:[\\/])[^\"”“']+)[\"”“']|(?:(?<=\s)|^)((?:~|/|[A-Za-z]:[\\/])\S*[^\s.,;:!?\"”'])")
COMPARE_RE = re.compile(r"\b(hasonlitsd\w*|hasonlitsa\w*|vesd ossze|osszehasonlit\w*|melyik (?:a )?(?:jobb|joobb|erdemesebb))\b")
CMP_SPLIT = re.compile(r"\s+(?:es|vs\.?|vagy|illetve|kontra|meg)\s+|\s*[,;|]\s*")


def _file_in(text):
    m = FILE_RE.search(text)
    return (m.group(1) or m.group(2)) if m else None


def _after_colon(text):
    m = re.search(r"(?<!\d):|:(?!\d)", text)
    return text[m.end():].strip() if m else ""

ONLINE_RE = re.compile(r"\b(online|interneten|weben|neten|gemini)\b")
GCAL_RE = re.compile(r"\b(google|gcal|gmail)\b.*\b(naptar\w*|esemeny\w*)|\b(naptar\w*)\b.*\bgoogle\b|\bgcal\b")
DRIVE_RE = re.compile(r"\b(drive|google doksi\w*|google dokumentum\w*)\b")


# ---------------------------------------------------------------- router
DIGEST_RE = re.compile(r"\breggeli\s+(?:napi\s+)?(?:osszefoglal\w*|jelentes\w*|brief\w*)|\bjo reggelt\b.*\b(?:osszefoglal\w*|jelentes\w*)|\bvezetoi\s+brief\w*")
EVENING_RE = re.compile(r"\besti\s+(?:zaras\w*|osszefoglal\w*|brief\w*|jelentes\w*)|\bzard\s+le\s+a\s+napot\b|\bnapzaras\w*")
DIGEST_OFF_RE = re.compile(r"\b(?:kapcsold\s+ki|kikapcs\w*|ne kuldd|ne kerjem|tiltsd\w*|leallit\w*|ne jojjon)\b")
DIGEST_ON_RE = re.compile(r"\b(?:kapcsold\s+be|bekapcs\w*|engedelyez\w*|kerem\s+minden\s+reggel|legyen\s+(?:minden\s+reggel|bekapcsolva))\b")
DIGEST_SETTIME_RE = re.compile(r"\b(?:allitsd|atallit\w*|legyen|jojjon|kuldd|kerem|valtoztasd|modositsd|\d{1,2}\s*ora\w*|\d{1,2}-?kor)\b")
DIGEST_STATUS_RE = re.compile(r"\b(?:mikor|beallitas\w*|statusz\w*|allapot\w*|be van kapcsolva|ki van kapcsolva|mikorra|utoljara)\b")
DIGEST_TIME_RE = re.compile(r"\b(\d{1,2}[:.]\d{2})\b|\b(\d{1,2})\s*(?:ora\w*|-?kor\b|-?ra\b|-?re\b|h\b)")
DEEP_RE = re.compile(r"\b(?:mely|melyreható|melyrehato|alapos|reszletes|melyebb)\w*\s+(?:kutatas\w*|utananezes\w*|jelentes\w*)|"
                     r"\bkutas\w*\s+(?:ki\s+)?(?:melyen|alaposan|reszletesen)\b|\bnezz\s+utana\s+(?:melyen|alaposan|reszletesen)\b|\bdeep research\b")
TRACE_RE = re.compile(r"\bnyomkove\w*|\bnyomvonal\w*|\bmit csinaltal (?:az )?(?:utobbi|utolso|az elobb)\w*\s+(?:kerese\w*|kerdese\w*)")
METRICS_RE = re.compile(r"\bhatekonysag\w*|\bmeroszam\w*|\bteljesitmeny(?:statisztik\w*|mutato\w*|meres\w*)|\bmennyire gyors\w*|\bvalaszido\w*|\bmodellhasznalat\w*")


class Router:
    def __init__(self, registry, llm=None, clock=datetime.now):
        self.registry = registry
        self.llm = llm
        self.clock = clock

    def route(self, text: str) -> Route:
        text = text.strip()
        if not text:
            return Route("clarify", note="Mondj valamit.", tier=0)
        # 0. parancsok
        if text.startswith("/"):
            parts = text[1:].split(None, 1)
            name = norm(parts[0]) if parts else ""
            return Route("command", name, {"arg": parts[1].strip() if len(parts) > 1 else ""}, 0)
        ft = fold(text).strip(" .!?")
        if ft in EXACT:
            return Route("command", EXACT[ft], {"arg": ""}, 0)
        if re.search(r"\bellenorizd\b.*\brendszer|\brendszer\w* ellenorz", ft):
            return Route("command", "ellenorzes", {"arg": ""}, 1, 0.9)
        # 1. szabályok
        r = self._rules(text)
        if r:
            return r
        r = self._custom_keywords(text)
        if r:
            return r
        # 3. LLM-router (csak ha érdemes)
        use_llm = self.llm is not None and (self.registry.custom() or parse(text, self.clock()).found)
        if use_llm:
            return self._llm_route(text)
        return Route("chat", tier=1, confidence=0.5)

    # ---- W3B: iroda (Zeus – ügyfelek, árlista, ajánlat)
    @staticmethod
    def _client_name(raw: str) -> str:
        n = raw.strip(" .:,;\"„”'")
        m = re.match(r"^(.*?)(?:-?n[ae]k|-?r[eé]sz[eé]re|-?sz[aá]m[aá]ra)$", n, re.I)
        if m and m.group(1):
            n = m.group(1)
            if n and n[-1] in "áé":                       # „Annának” -> „Anná” -> „Anna”
                n = n[:-1] + {"á": "a", "é": "e"}[n[-1]]
        return n.strip()

    def _office_rules(self, text: str, f: str):
        T = lambda m, g: text[m.start(g):m.end(g)].strip() if m.group(g) else ""
        m = re.match(r"^\s*(?:uj ugyfel|vedd fel ugyfelnek|ugyfel felvetele|vegyel fel egy ugyfelet)\s*[:,-]?\s*(.*)$", f)
        if m:
            rest = T(m, 1)
            a = {}
            em = re.search(r"[^\s,;<>]+@[^\s,;<>]+\.[a-z]{2,}", rest, re.I)
            if em:
                a["email"] = em.group(0)
                rest = rest.replace(em.group(0), " ")
            tx = re.search(r"\b\d{8}-\d-\d{2}\b", rest)
            if tx:
                a["tax_id"] = tx.group(0)
                rest = rest.replace(tx.group(0), " ")
            ph = re.search(r"(?:\+36|06)[\s/-]?\d{1,2}[\s/-]?\d{3}[\s-]?\d{3,4}", rest)
            if ph:
                a["phone"] = ph.group(0)
                rest = rest.replace(ph.group(0), " ")
            parts = [p.strip() for p in re.split(r"[,;]", rest) if p.strip()]
            if parts:
                a["name"] = parts[0]
            if len(parts) > 1:
                a["company"] = parts[1]
            return Route("intent", "client.add", a, 1, 0.9)
        m = re.match(r"^\s*(?:ugyfelek|ugyfeleim|ugyfellista|mutasd az ugyfeleket|listazd az ugyfeleket|kik az ugyfeleim)\b\s*[:-]?\s*(.*?)[?.!]*$", f)
        if m:
            return Route("intent", "client.list", {"query": T(m, 1)} if T(m, 1) else {}, 1, 0.9)
        m = re.match(r"^\s*ugyfel\s*(?:[:#]|adatai?\s*:?)\s*(.+?)[?.!]*$", f)
        if m:
            return Route("intent", "client.show", {"ref": T(m, 1)}, 1, 0.9)
        m = re.match(r"^\s*ugyfel\s*megjegyzes\w*\s+(.+?)\s*:\s*(.+)$", f) or re.match(r"^\s*ugyfelmegjegyzes\w*\s+(.+?)\s*:\s*(.+)$", f)
        if m:
            return Route("intent", "client.note", {"ref": T(m, 1), "text": T(m, 2)}, 1, 0.9)
        if re.search(r"\barlist\w*", f):
            pm = PATH_RE.search(text)
            if pm and re.search(r"\b(toltsd|tolts|importal\w*|olvasd be|vedd fel|frissitsd)\b", f):
                return Route("intent", "price.import", {"path": (pm.group(1) or pm.group(2)).strip()}, 1, 0.9)
            m = re.match(r"^\s*(?:mutasd az |mi van az |listazd az )?arlist\w*\s*[:-]?\s*(.*?)[?.!]*$", f)
            if m:
                return Route("intent", "price.list", {"query": T(m, 1)} if T(m, 1) else {}, 1, 0.9)
        m = re.match(r"^\s*(?:keszits |irj |csinalj |kerek egy |egy )?(?:uj )?(?:ar)?ajanlat(?:ot|tervezetet)?\s+(.+?)\s*:\s*(.+)$", f)
        if m:
            return Route("intent", "quote.create", {"client": self._client_name(T(m, 1)), "items": T(m, 2)}, 1, 0.9)
        # ---- Pénz (Gecko) és számlák (Athena): W3B.6
        m = re.match(r"^\s*(?:kiadas|koltottem|fizettem|vettem)\b\D*?(\d[\d .]*(?:[.,]\d+)?)\s*(?:ft|forint|huf)?\b\s*[,-]?\s*(.*?)[.!]*$", f)
        if m:
            amount = T(m, 1).strip()
            rest = T(m, 2)
            from .finance import CATEGORIES
            a = {"amount": amount}
            cat = next((c for c in CATEGORIES if fold(c) in fold(rest)), None)
            if cat:
                a["category"] = cat
            if rest:
                a["note"] = rest
            return Route("intent", "kassza.add", a, 1, 0.9)
        m = re.match(r"^\s*(?:mennyit koltottem|havi kiadas\w*|kiadasaim|kiadasok|koltesek)\b\s*(?:(\d{4}-\d{2}))?.*?[?.!]*$", f)
        if m:
            return Route("intent", "kassza.month", {"month": m.group(1)} if m.group(1) else {}, 1, 0.9)
        if re.search(r"\bszaml\w*", f):
            pm = PATH_RE.search(text)
            if pm and re.search(r"\b(vedd fel|rogzitsd|iktasd|vegyel fel)\b", f):
                a = {"path": (pm.group(1) or pm.group(2)).strip()}
                if re.search(r"kiadaskent", f):
                    a["expense"] = 1
                return Route("intent", "invoice.register", a, 1, 0.9)
            if pm and re.search(r"\b(ellenorizd|nezd meg|olvasd be|vizsgald meg)\b", f):
                return Route("intent", "invoice.check", {"path": (pm.group(1) or pm.group(2)).strip()}, 1, 0.9)
            m = re.match(r"^\s*(?:kifizettem|fizettem ki|fizetve)\s+(?:a\s+)?#?(\d+)\.?\s*szaml\w*|^\s*(?:a\s+)?#?(\d+)\.?\s*szaml\w*\s+(?:ki van fizetve|kifizetve|fizetve)", f)
            if m:
                return Route("intent", "invoice.paid", {"id": int(m.group(1) or m.group(2))}, 1, 0.9)
            if re.search(r"\b(esedekes|lejaro|kesedelmes|lejart)\w*\s+szaml", f):
                return Route("intent", "invoice.due", {}, 1, 0.9)
            m = re.match(r"^\s*(?:mutasd a |listazd a )?(nyitott |fizetett )?szamla(?:k|im|kat)\b\s*[?.!]*$", f)
            if m:
                st = {"nyitott ": "nyitott", "fizetett ": "fizetve"}.get(m.group(1) or "", "")
                return Route("intent", "invoice.list", {"status": st} if st else {}, 1, 0.9)
        # ---- integrációk: W5.9–10
        if re.match(r"^\s*(?:mi az )?integraci\w*(?: allapota)?\s*[?.!]*$", f) or re.match(r"^\s*(?:milyen )?bekotott szolgaltatas\w*\s*[?.!]*$", f):
            return Route("intent", "integ.status", {}, 1, 0.9)
        if re.match(r"^\s*(?:mutasd a |listazd a )?kulso naptar\w*\s*[?.!]*$", f) or re.match(r"^\s*(?:google|icloud|outlook) naptar\w*\s*[?.!]*$", f):
            return Route("intent", "ext.calendar", {}, 1, 0.9)
        if re.match(r"^\s*(?:mutasd a |listazd a )?(?:todoist|trello|kulso) (?:feladat|teendo)\w*\s*[?.!]*$", f):
            return Route("intent", "ext.tasks", {}, 1, 0.9)
        m = re.match(r"^\s*(todoist|trello)\s*:\s*(.+)$", f)
        if m:
            return Route("intent", "ext.task_add", {"service": m.group(1), "title": T(m, 2)}, 1, 0.9)
        m = re.match(r"^\s*kulso naptarba\s*:\s*(.+?),\s*(\d{4}-\d{2}-\d{2})\s+(\d{1,2}:\d{2})\s*[-–]\s*(\d{1,2}:\d{2})\s*$", f)
        if m:
            return Route("intent", "ext.event_add", {"title": T(m, 1), "day": m.group(2), "start": m.group(3).zfill(5),
                                                     "end": m.group(4).zfill(5)}, 1, 0.9)
        # ---- hang (Herald): W6
        if re.match(r"^\s*(?:mi a |milyen a )?hang(?: allapota| allapot| beallitasa)?\s*[?.!]*$", f) or \
                re.match(r"^\s*(?:mukodik a hang|hallasz|van hang)\s*[?.!]*$", f):
            return Route("intent", "voice.status", {}, 1, 0.9)
        # ---- láncok, heti riport (Athena): W3B.8/12; jegyzőkönyv (Stark): W3B.9
        if re.match(r"^\s*(?:keszits |kerek |csinalj )?(?:egy )?heti riport\w*\s*[?.!]*$", f):
            return Route("intent", "report.weekly", {}, 1, 0.9)
        if re.match(r"^\s*(?:milyen |mutasd a |listazd a )?(?:lancok|lancaim|folyamatlancok|workflow\w*)\b\s*(?:vannak)?\s*[?.!]*$", f):
            return Route("intent", "flow.list", {}, 1, 0.9)
        m = re.match(r"^\s*(?:futtasd|inditsd(?: el)?) (?:a |az )?([a-z0-9][a-z0-9-]{1,40}) (?:lanc\w*|folyamat\w*)\s*[?.!]*$", f) or \
            re.match(r"^\s*lanc\s*:\s*([a-z0-9][a-z0-9-]{1,40})\s*$", f)
        if m:
            return Route("intent", "flow.run", {"name": m.group(1)}, 1, 0.9)
        m = re.match(r"^\s*jegyzokonyv\s*(.*?)\s*:\s*(.+)$", f, re.S)
        if m:
            a = {"text": T(m, 2)}
            if T(m, 1):
                a["title"] = T(m, 1)
            return Route("intent", "meeting.minutes", a, 1, 0.9)
        m = re.match(r"^\s*vedd fel a teendoket\b\s*:?\s*([\d ,es]*)[?.!]*$", f)
        if m:
            return Route("intent", "minutes.accept", {"which": m.group(1).strip()} if m.group(1).strip() else {}, 1, 0.9)
        # ---- fájlrendezés (Athena): W3B.7, A18
        if re.search(r"\bfajlrendez\w*|\brendezd el a fajl\w*|\bfutast\b", f):
            pm = PATH_RE.search(text)
            if re.search(r"\bengedelyezd\b", f) and pm:
                return Route("intent", "files.allow", {"path": (pm.group(1) or pm.group(2)).strip()}, 1, 0.9)
            m = re.match(r"^\s*vond vissza a (\d{8}-\d{6}) futast", f)
            if m:
                return Route("intent", "files.undo", {"run": m.group(1)}, 1, 0.9)
            if re.search(r"\bnaplo\w*", f):
                return Route("intent", "files.log", {}, 1, 0.9)
            if re.search(r"\bszabaly\w*", f) and not re.search(r":", f):
                return Route("intent", "files.rules", {}, 1, 0.9)
            if re.search(r"\b(terv\w*|mit rendeznel|javasl\w*)\b", f):
                return Route("intent", "files.plan", {}, 1, 0.9)
            if re.search(r"\b(rendezd el|futtasd|vegezd el|inditsd)\b", f):
                return Route("intent", "files.apply", {}, 1, 0.9)
        m = re.match(r"^\s*(?:fajl)?(?:rendezesi )?szabaly\s*:\s*(\S+)\s+(?:az?\s+)?(.+?)\s+mapp\w*\s*(?:→|->|=>)\s*(.+?)(\s+onmukodo\w*)?\s*$", f)
        if m:
            a = {"pattern": T(m, 1), "folder": T(m, 2), "target": T(m, 3)}
            if m.group(4):
                a["auto"] = 1
            return Route("intent", "files.rule_add", a, 1, 0.9)
        # ---- Stark (Iroda): W3B.2–3
        m = re.match(r"^\s*csereld\s+(?:le\s+)?(?:az?\s+)?(.+?\.docx)\S*\s*:\s*(.+?)\s*(?:=>|->|→)\s*(.+)$", f)
        if m:
            return Route("intent", "doc.edit", {"name": T(m, 1), "find": T(m, 2), "replace": T(m, 3)}, 1, 0.9)
        m = re.match(r"^\s*(?:az?\s+)?(.+?\.xlsx)\S*\s+([a-z]{1,3}\d{1,6})\s*(?:cella\w*\s*)?(?:legyen|=|:)\s*(.+?)\s*$", f)
        if m:
            return Route("intent", "sheet.update", {"name": T(m, 1), "cell": T(m, 2).upper(), "value": T(m, 3)}, 1, 0.9)
        m = re.match(r"^\s*rendezd\s+(?:az?\s+)?(.+?\.xlsx)\S*\s+(?:a\s+)?(.+?)\s+(?:oszlop\w*\s+)?szerint(?:\s+(csokkeno|novekvo)\w*)?\s*$", f)
        if m:
            return Route("intent", "sheet.sort", {"name": T(m, 1), "column": T(m, 2), "desc": 1 if m.group(3) == "csokkeno" else 0}, 1, 0.9)
        m = re.match(r"^\s*(?:keszits |csinalj )?pdf\w*\s*(?:-t\s*|t\s*)?:?\s*(?:az?\s+|ebbol\s*:?\s*)?(.+?\.(?:docx|xlsx))\S*\s*(?:-bol|bol|-bol)?\s*$", f) or \
            re.match(r"^\s*(?:az?\s+)?(.+?\.(?:docx|xlsx))\S*\s+pdf-?be\w*\s*$", f)
        if m:
            return Route("intent", "doc.pdf", {"name": T(m, 1)}, 1, 0.9)
        m = re.match(r"^\s*(?:toltsd ki|tolts ki)\s+(?:az?\s+)?(.+?)\s+sablon\w*\s*:\s*(.+)$", f)
        if m:
            return Route("intent", "doc.fill", {"template": T(m, 1), "fields": T(m, 2)}, 1, 0.9)
        m = re.match(r"^\s*(?:keszits |csinalj )?(?:egy )?(?:diasor\w*|prezentaci\w*|powerpoint\w*)\s+(.+?)\s*:\s*(.+)$", f, re.S)
        if m:
            return Route("intent", "deck.make", {"title": T(m, 1), "slides": T(m, 2)}, 1, 0.9)
        m = re.match(r"^\s*(?:keszits |irj |csinalj )?(?:egy )?(?:uj )?(?:word[- ]?)?dokumentum(?:ot)?\s+(.+?)\s*:\s*(.+)$", f, re.S)
        if m:
            return Route("intent", "doc.make", {"title": T(m, 1), "content": T(m, 2)}, 1, 0.9)
        if re.match(r"^\s*(?:mi van a |mutasd a )?(?:kimenet\w*|sablonok)(?: mappa\w*)?\s*[?.!]*$", f):
            return Route("intent", "office.files", {}, 1, 0.9)
        m = re.search(r"\bvalasz\s*-?\s*tervezet\w*\b.*?\b(\d+)\.?\s*level", f)
        if m:
            return Route("intent", "reply.prepare", {"ref": m.group(1)}, 1, 0.9)
        m = re.search(r"\b(?:osztalyozd|kategorizald)\b.*?\b(\d+)\.?\s*level", f)
        if m:
            return Route("intent", "inquiry.classify", {"ref": m.group(1)}, 1, 0.9)
        if re.search(r"^\s*(?:osztalyozd|kategorizald|valogasd at|rendezd at)\b.*\b(level\w*|postalad\w*)|^\s*(?:mi a |mik a )?surgos level\w*|"
                     r"\bmelyik level\w* (?:a )?surgos", f):
            return Route("intent", "inquiry.scan", {}, 1, 0.9)
        m = re.match(r"^\s*(?:mutasd az |listazd az )?(?:ar)?ajanlatok\w*\b\s*[:-]?\s*(.*?)[?.!]*$", f)
        if m:
            return Route("intent", "quote.list", {"client": T(m, 1)} if T(m, 1) else {}, 1, 0.9)
        return None

    # ---- 1. szabályok
    def _rules(self, text: str):
        f = fold(text)
        from .router_mimir import mimir_rules                   # 8.06: Mímir – a nagy tudástár (a parafrázis előtt)
        r = mimir_rules(text, f)
        if r:
            return r
        if not getattr(self, "_w60_in", False):                 # 6.0: parafrázis → katalógusmondat (egyszer)
            from .router_w60 import rewrite
            nt = rewrite(text, f, self.clock())
            if isinstance(nt, Route):
                return nt
            if nt:
                self._w60_in = True
                try:
                    r = self._rules(nt)
                finally:
                    self._w60_in = False
                if r:
                    return r
        toks = _toks(text)
        m = NOTE_SEARCH_RE.match(f)
        if m:
            g = 1 if m.group(1) else 2
            q = text[m.start(g):m.end(g)].strip(" .!?")
            if q:
                return Route("intent", "note.search", {"query": q}, 1, 0.9)
        from .router_w11 import w11_rules                       # W11: számolók, dokumentumok, Hawkeye
        from .router_w13 import w13_rules                       # W13: DocOps/tudástár, Sentinel, Scout, Forge
        from .router_w50 import w50_rules                       # 5.0: Ultron (frissítés, mentés), Jerome (zene, rádió)
        try:
            kbn = list(self.kb_names()) if callable(getattr(self, "kb_names", None)) else []
        except Exception:
            kbn = []
        r = self._oracle_rules(text, f) or w50_rules(text, f) or w13_rules(text, f, kbn) or w11_rules(text, f) or self._office_rules(text, f) or self._service_rules(text, f)
        if r:
            return r
        if AGENT_RE.search(f):
            return self._agent_rules(text, f)
        scores = {}
        for obj, stems in OBJ_STEMS.items():
            sc = sum(w for st, w in stems if fuzzy_stem(toks, st))
            if sc:
                scores[obj] = sc
        if re.search(r"\b(ird|irj|irjad) (fel|be)\b", f):
            scores["note"] = scores.get("note", 0) + 1.0
        now = self.clock()
        p = parse(text, now)
        if not scores:
            if re.search(r"\b(hany ora van|mennyi az ido|milyen nap van|melyik nap van|mi a datum|mai datum|"
                         r"hanyadika van)\b", f):
                return Route("command", "ido", {"arg": ""}, 1, 0.9)
            if re.search(r"\b(mit kell|mi lesz|mi a programom|programom)\w*", f):
                return self._list_intent("calendar", p, 1, 0.8)
            return None
        best = sorted(scores.items(), key=lambda kv: -kv[1])
        if len(best) > 1 and best[0][1] == best[1][1]:
            return Route("clarify", note="Mire gondolsz: " + " vagy ".join(
                {"reminder": "emlékeztető", "calendar": "naptáresemény", "note": "jegyzet",
                 "task": "feladat"}[o] for o, _ in best[:2]) + "?", tier=1, confidence=0.4)
        obj = best[0][0]
        conf = 0.9 if best[0][1] >= 2 else 0.75

        if DELETE_RE.search(f):
            return Route("intent", f"{obj}.delete", {"id": first_int(text), "text": text}, 1, conf)
        if obj == "task" and DONE_RE.search(f):
            return Route("intent", "task.done", {"id": first_int(text), "text": text}, 1, conf)
        if re.search(r"\bmit (jegyez|ir)\w*", f):
            return self._list_intent("note", p, 1, conf)
        explicit_add = re.search(r"\b(veg[yj]\w* fel|vedd fel|ir[jd]\w*|jegyez\w*|foglal\w*|szolj\w*|"
                                 r"emlekeztess\w*|hozz\w* letre|teg[yj]\w*|tedd|rogzit\w*|ments\w*|"
                                 r"adj\w* hozza|allits\w*)\b", f)
        listy = LIST_RE.search(f)
        if obj == "reminder" and not explicit_add and (listy or PLURAL_RE.search(f)):
            return self._list_intent(obj, p, 1, conf)
        if listy and not explicit_add:
            return self._list_intent(obj, p, 1, conf)
        if obj == "note" and re.search(r"\bjegyzet\w*\b", f) and not explicit_add \
                and not ADD_RE.search(f):
            return self._list_intent(obj, p, 1, conf)
        if not explicit_add and PLURAL_RE.search(f) and not ADD_RE.search(f):
            return self._list_intent(obj, p, 1, conf)
        # hozzáadás
        title = clean_title(p.rest if p.found else text)
        if not explicit_add and not p.found and not title:
            return self._list_intent(obj, p, 1, conf)
        if obj in ("calendar", "reminder"):
            return Route("intent", f"{obj}.add",
                         {"title": title, "when": p.when.isoformat() if p.found else None,
                          "has_time": p.has_time}, 1, conf)
        if obj == "note":
            return Route("intent", "note.add", {"text": clean_title(text)}, 1, conf)
        return Route("intent", "task.add", {"title": title}, 1, conf)

    def _oracle_rules(self, text: str, f: str):
        if re.search(r"\bvan (net|internet)\b|\bonline vagy\b|\boracle\b.*\ballapot|"
                     r"\bkulso (ai|szolgaltatas)\w* (elerhet|allapot)", f):
            return Route("intent", "oracle.status", {}, 1, 0.9)
        m = re.search(r"\b(claude|chatgpt|gemini|gpt|nemotron|nvidia)[\w-]*", f)
        if m and re.search(r"\b(kerdezd|kerdezz|kerd|fordulj|kuldd|segitsen|segits)\w*", f):
            svc = {"gpt": "chatgpt", "nvidia": "nemotron"}.get(m.group(1), m.group(1))
            colon = re.search(r"(?<!\d):|:(?!\d)", text)
            if colon:
                prompt = text[colon.end():].strip()
            else:
                prompt = text[m.end():].strip(" ,.;-–")
                prompt = re.sub(r"(?i)^(hogy|azt|arrol|arról)\b\s*", "", prompt).strip()
            return Route("intent", "oracle.ask", {"service": svc, "prompt": prompt}, 1, 0.9)
        if f.startswith("oracle"):
            rest = re.sub(r"^\s*oracle\w*[\s,:;.-]*", "", text, flags=re.I).strip()
            if rest:
                return Route("intent", "oracle.delegate", {"prompt": rest}, 1, 0.85)
            return Route("intent", "oracle.status", {}, 1, 0.8)
        return None

    def _dev_rules(self, text: str, f: str):
        """ALFRÉD: fejlesztési igények (a felület és a parancssor ugyanezeket a mondatokat küldi)."""
        ft = f.strip(" .!?")
        m = DEV_PUB_RE.match(ft)
        if m:
            return Route("intent", "dev.publish", {"id": int(m.group(1) or m.group(2))}, 1, 0.95)
        if DEV_TASKS_RE.match(ft):
            return Route("intent", "dev.list", {"agent": "steve", "status": "open"}, 1, 0.9)
        m = DEV_TASK_RE.match(f)
        if m and len(text) == len(f):
            return Route("intent", "dev.task", {"text": text[m.start(1):m.end(1)].strip()}, 1, 0.95)
        if m:
            return Route("intent", "dev.task", {"text": m.group(1).strip()}, 1, 0.95)
        m = DEV_DONE_RE.match(ft)
        if m:
            return Route("intent", "dev.done", {"id": int(m.group(1)),
                                                "state": "open" if m.group(2).startswith("uj") else "done"}, 1, 0.95)
        m = DEV_ADD_RE.match(f)
        if m:
            return Route("intent", "dev.add", {"agent": text[m.start(1):m.end(1)],
                                               "text": text[m.start(2):m.end(2)].strip()}, 1, 0.95)
        if DEV_LIST_RE.search(ft) and ":" not in ft:
            return Route("intent", "dev.list", {"raw": ft}, 1, 0.9)
        return None

    def _news_rules(self, text: str, f: str):
        """SHERLOCK: hírek. Csak akkor, ha egyértelműen hírekről van szó (a „jegyezd meg ezt a hírt” jegyzet marad)."""
        f = re.sub(r"https?://\S+", lambda m: " " * len(m.group(0)), f)   # 6.0: a link szövege („/hir”) nem hírkérés
        if not (NEWS_WORD.search(f) or re.search(r"\bmi ujsag\b", f)):
            return None
        sher = f.strip().startswith("sherlock") or "sherlock" in f
        if NEWS_NOTE_VERB.search(f) and not sher:
            return None
        um = URL_RE.search(text)
        if um and re.search(r"\b(rss|feed\w*|csatorna\w*|hirforras\w*)\b", f) and \
                re.search(r"\b(vedd fel|veg[yj]\w* fel|add hozza|adj\w* hozza|hozzaad\w*|kovesd|csatlakoz\w*|uj)\b", f):
            name = re.sub(r"(?i)https?://\S+|\b(sherlock|vedd fel|vegyel fel|add hozza|adj hozza|hozzaad\w*|egy|ezt|az|a|uj|"
                          r"rss|feed|csatorn\w*|hirforras\w*|kovesd|kerlek|kérlek|nevu|néven|nev)\b", " ", text)
            return Route("intent", "news.add_feed", {"url": um.group(0).rstrip(".,;"),
                                                      "name": " ".join(name.split()).strip(" ,.;:-–")}, 1, 0.9)
        if re.search(r"\b(foglald? ossze|osszefoglal\w*|hirosszefoglal\w*)", f) and not um:   # 6.3 hírtérkép
            colon = re.search(r"(?<!\d):|:(?!\d)", text)
            args = {}
            hm = re.search(r"\b(6|24|48|72) ?ora", f)
            if colon and text[colon.end():].strip(" .?!"):
                tp = text[colon.end():]
                if hm:                                  # az órák ne maradjanak a témában („Kijev 6 óra”)
                    tp = re.sub(r"(?i)\b(az? )?(elmúlt |utolsó )?(6|24|48|72) ?ór\w*", " ", tp)
                tp = " ".join(tp.split()).strip(" .?!,")
                if tp:
                    args["topic"] = tp[:80]
            if hm:
                args["hours"] = int(hm.group(1))
            return Route("intent", "news.brief", args, 1, 0.88)
        if NEWS_UNFOLLOW.search(f):
            return Route("intent", "news.unfollow", {}, 1, 0.9)
        if NEWS_FOLLOW.search(f) and not um:
            m = MIN_RE.search(f)
            return Route("intent", "news.follow", {"minutes": int(m.group(1)) if m else None}, 1, 0.9)
        if NEWS_REFRESH.search(f):
            return Route("intent", "news.refresh", {}, 1, 0.9)
        if NEWS_PORTALS.search(f):
            return Route("intent", "news.portals", {}, 1, 0.9)
        if NEWS_STATUS.search(f) and not NEWS_TOP.search(f):
            return Route("intent", "news.status", {}, 1, 0.85)
        colon = re.search(r"(?<!\d):|:(?!\d)", text)
        if NEWS_SEARCH.search(f) and (colon or re.search(r"\b(kozott|kozt|hirekben|hirek?ben)\b", f)):
            if colon:
                q = text[colon.end():].strip()
            else:
                q = re.sub(r"(?i)\b(sherlock|keress\w*|talald meg|a|az|hirek\w*|hirekben|kozott|kozt|kerlek|kérlek|"
                           r"mit irnak|mit ir\w*|rol|ról|ről|rol)\b", " ", text)
            q = " ".join(q.split()).strip(" ,.;:-–?")
            return Route("intent", "news.search", {"query": q}, 1, 0.85)
        n = None
        m = re.search(r"\btop ?(\d{1,3})\b|\b(\d{1,3}) ?(?:db )?(?:hir|friss)", f)
        if m:
            n = int(m.group(1) or m.group(2))
        portal = None
        from .sherlock import PORTALS, fold as sfold
        for pid, name, *_ in PORTALS:
            key = sfold(re.sub(r"\(.*?\)", "", name)).strip()
            keys = {key, key.replace(" ", "")}
            if pid not in ("napi", "hang", "bors") and len(pid) >= 3:
                keys.add(pid)
            if key.startswith("rtl"):
                keys.add("rtl")
            for k in keys:
                if len(k) >= 3 and re.search(r"(?<![a-z0-9])" + re.escape(k) + r"[a-z]{0,4}(?![a-z0-9])", f):
                    portal = name
                    break
            if portal:
                break
        args = {}
        if n:
            args["n"] = n
        if portal:
            args["portal"] = portal
        if sher or NEWS_TOP.search(f) or portal or n or re.search(r"\bhirek\w*\b", f):
            return Route("intent", "news.top", args, 1, 0.85)
        return None


    # ---- PEPPER: dokumentumok és levelezés; ROSE: összehasonlítás
    def _pepper_rules(self, text: str, f: str):
        if SAVE_LEAD_RE.match(f) or f.startswith("fejlesztesi"):
            return None
        um = URL_RE.search(text)
        fn = _file_in(re.sub(URL_RE, " ", text)) if not um else None
        # --- összehasonlítás (Rose)
        if COMPARE_RE.search(f):
            body = text
            crit = ""
            cm = re.search(r"(?i)\bszempont\w*\s*[:]?\s*(.+)$", body)
            if cm:
                crit = cm.group(1).strip(" .")
                body = body[:cm.start()]
            colon = _after_colon(body)
            if colon:
                body = colon
            else:
                body = re.sub(r"(?i)^\s*(rose\w*[\s,:;.-]*)?(kerlek|kérlek)?\s*(hasonlítsd|hasonlitsd|hasonlítsa|vesd össze|vesd ossze|"
                              r"összehasonlít\w*|osszehasonlit\w*|melyik\s+(?:a\s+)?(?:jobb|jóbb|érdemesebb|erdemesebb))\s*"
                              r"(össze|ossze)?\s*(online)?\s*", "", body)
            bf = fold(body)
            parts, last = [], 0
            for m in CMP_SPLIT.finditer(bf):
                parts.append(body[last:m.start()])
                last = m.end()
            parts.append(body[last:])
            items = []
            for p_ in parts:
                p_ = re.sub(r"(?i)^(az|a|egy)\s+", "", p_.strip(" .?!"))
                p_ = re.sub(r"(?i)-(t|et|ot|at|öt)$", "", p_).strip()
                if p_:
                    items.append(p_)
            return Route("intent", "rose.compare", {"items": "|".join(items), "criteria": crit}, 1, 0.85)
        # --- piszkozat / csatolás (levél-szó nélkül is)
        if re.search(r"\bpiszkozat\w*", f):
            if re.search(r"\b(mentsd|tedd|mentheted)\b", f):
                return Route("intent", "mail.draft", {}, 1, 0.9)
            if re.search(r"\b(dobd el|vesd el|torold|elvet\w*)\b", f):
                return Route("intent", "mail.drop_draft", {}, 1, 0.9)
            if re.search(r"\b(mutasd|olvasd|lassam|nezzuk)\b", f):
                return Route("intent", "mail.show_draft", {}, 1, 0.9)
        if re.match(r"^\s*(csatold|csatolj)\w*\b", f):
            return Route("intent", "mail.attach", {"name": (fn or _after_colon(text) or re.sub(r"(?i)^\s*csatol\w*\s*", "", text)).strip(" .")}, 1, 0.85)
        # --- levelezés
        if LEVEL_RE.search(f):
            r = self._mail_rules(text, f, fn)
            if r:
                return r
        if re.match(r"^\s*(kuldd|kuldjed|menjen)\s+(el|ki)\s*[.!]?\s*$", f):
            return Route("intent", "mail.send", {}, 1, 0.9)
        # --- dokumentumok
        pm = PATH_RE.search(re.sub(URL_RE, " ", text))
        docw = DOC_WORD.search(f)
        if um and re.search(r"\b(toltsd|tolts|szedd|mentsd)\w*\b", f) and (
                docw or re.search(r"\." + _DOC_EXT + r"(?:[?#]|$)", um.group(0), re.I)):
            nm = re.search(r"(?i)\bn[eé]ven?\s*:?\s*(\S+\.\w+)", text)
            return Route("intent", "doc.download", {"url": um.group(0).rstrip(".,;"), "name": nm.group(1) if nm else ""}, 1, 0.9)
        if pm and re.search(r"\b(importal\w*|masold\w*|toltsd be|tedd be|vedd fel|add hozza|hozd be)\b", f) and (
                docw or re.search(r"\." + _DOC_EXT + r"$", (pm.group(1) or pm.group(2)), re.I)
                or re.search(r"\b(importal\w*|masold\w*)\b", f)):
            return Route("intent", "doc.import", {"path": (pm.group(1) or pm.group(2)).strip()}, 1, 0.9)
        if not (docw or fn):
            return None
        if um:
            return None
        if DELETE_RE.search(f):
            name = fn or re.sub(r"(?i)\b(töröld|töröl\w*|torold|torol\w*|távolítsd|tavolitsd|dobd ki|a|az|dokumentumot|dokumentum|doksit|fájlt|fajlt|"
                                r"kérlek|kerlek|el|ki|végleg|veglegesen)\b", " ", text)
            return Route("intent", "doc.delete", {"name": " ".join(name.split()).strip(" ,.;:-–„”\"'")}, 1, 0.9)
        if re.search(r"\b(ellenoriz\w*|ellenorz\w*|vizsgald\w*|nezd at|biztonsagos\w*|gyanus\w*|virus\w*|makro\w*)\b", f):
            name = fn or _after_colon(text) or re.sub(r"(?i)\b(ellenőrizd|ellenorizd|vizsgáld|vizsgald|a|az|dokumentumot|dokumentum|fájlt|fajlt|"
                                                      r"biztonságos-e|biztonsagos-e|kérlek|kerlek)\b", " ", text)
            return Route("intent", "doc.check", {"name": " ".join(name.split()).strip(" ,.;:-–„”\"'?")}, 1, 0.9)
        if fn and re.search(r"\b(olvasd\w*|nyisd\w*|mutasd\w*|mi van|mit ir\w*|foglald\w*|osszefoglal\w*|elemezd|lenyeg\w*|mirol szol)\b", f):
            return Route("intent", "doc.read", {"name": fn, "summary": 1 if SUMMARY_RE.search(f) else 0}, 1, 0.9)
        if docw and re.search(r"\b(olvasd\w*|nyisd\w*|foglald\w*|osszefoglal\w*)\b", f) and _after_colon(text):
            return Route("intent", "doc.read", {"name": _after_colon(text), "summary": 1 if SUMMARY_RE.search(f) else 0}, 1, 0.85)
        if docw and re.search(r"\b(mutasd\w*|listaz\w*|sorold\w*|mik|milyen|mi van|keress\w*|talald\w*|van)\b", f):
            q = _after_colon(text)
            if not q:
                m = re.search(r"(?i)(?:között|kozott|között:)\s+(.+)$", text)
                q = m.group(1) if m else ""
            return Route("intent", "doc.list", {"query": q.strip(" .?")}, 1, 0.85)
        return None

    def _mail_rules(self, text: str, f: str, fn):
        addr = EMAIL_RE.search(text)
        num = re.search(r"\b(\d{1,3})\s*\.?\s*(?:level\w*|e-?mail\w*)", f) or re.search(r"\b(?:level\w*|e-?mail\w*)\s*#?(\d{1,3})\b", f)
        if re.search(r"\b(mentsd|tedd|mentheted)\b.*\bpiszkozat\w*", f):
            return Route("intent", "mail.draft", {}, 1, 0.9)
        if re.search(r"\b(mutasd|olvasd|lassam)\b.*\bpiszkozat\w*", f):
            return Route("intent", "mail.show_draft", {}, 1, 0.9)
        if re.search(r"\b(dobd el|vesd el|torold|elvet\w*)\b.*\bpiszkozat\w*", f):
            return Route("intent", "mail.drop_draft", {}, 1, 0.9)
        if re.match(r"^\s*(kuldd|kuldjed|menjen|kuldheted)\b.*\b(level\w*|piszkozat\w*)\s*[.!]?\s*$", f) and not addr and "@" not in text:
            return Route("intent", "mail.send", {}, 1, 0.9)
        if re.match(r"^\s*(modositsd|javitsd|irdd at|rovidits\w*|bovitsd|fogalmazd ujra|legyen)\b", f):
            return Route("intent", "mail.revise", {"instruction": text.strip()}, 1, 0.85)
        if re.search(r"\b(csatold\w*|melleklet\w*)\b", f):
            name = fn or _after_colon(text)
            return Route("intent", "mail.attach", {"name": name.strip(" .")}, 1, 0.85)
        if re.search(r"\b(valaszol\w*|valaszolj)\b", f) and num:
            return Route("intent", "mail.reply", {"ref": num.group(1), "instruction": _after_colon(text)}, 1, 0.85)
        if re.search(r"\b(fogalmaz\w*|irj\w*|ird\w*|keszits\w*|szovegezz\w*|irjal\w*|kuldj\w*|kuldjel\w*)\b", f) and not re.search(
                r"\b(olvas\w*|mutas\w*)\b", f):
            send = bool(re.search(r"\bkuldj\w*", f))
            subj = re.search(r"(?is)\btargy\s*:\s*(.+?)\s*[,;]?\s*(?:\bszoveg|\buzenet|\btartalom)\w*\s*:\s*(.+)$", f)
            subject = body = ""
            if subj:
                subject = text[subj.start(1):subj.end(1)].strip(" ,;")
                body = text[subj.start(2):subj.end(2)].strip()
            instr = ""
            if not subj:
                instr = _after_colon(text)
                if not instr:
                    instr = re.sub(r"(?i)\b(fogalmazz|írj|irj|írjál|irjal|írd meg|keszits|készíts|szövegezz|küldj|kuldj|küldjél|kuldjel|"
                                   r"levelet|levél|emailt|e-mailt|egy|kérlek|kerlek|neki|nek|nak|címre|cimre)\b", " ", text)
                    if addr:
                        instr = instr.replace(addr.group(0), " ")
                    instr = " ".join(instr.split()).strip(" ,.;:-–")
            return Route("intent", "mail.compose", {"to": addr.group(0) if addr else "", "instruction": instr,
                                                    "subject": subject, "body": body, "send": send}, 1, 0.85)
        if re.search(r"\b(olvasd\w*|nyisd\w*|mutasd\w*|mit ir\w*|mi van)\b", f) and num:
            return Route("intent", "mail.read", {"ref": num.group(1)}, 1, 0.9)
        if re.search(r"\b(mutasd\w*|listaz\w*|mik\b|milyen|uj\w*|olvasatlan\w*|friss\w*|jott\w*|erkezett\w*|mi van|keress\w*|nezd\w*|"
                     r"nezz\w*|ellenorizd|van\b|sorold\w*)", f):
            q = ""
            if re.search(r"\b(keress\w*|talald)\b", f):
                q = _after_colon(text)
                if not q:
                    m = re.search(r"(?i)(?:között|kozott)\s+(.+)$", text)
                    q = m.group(1) if m else ""
            unread = bool(re.search(r"\b(olvasatlan\w*|uj level\w*|uj e-?mail\w*|ujak|friss\w*|jott\w*|erkezett\w*)\b", f))
            return Route("intent", "mail.list", {"query": q.strip(" .?"), "unread": 1 if unread else 0}, 1, 0.85)
        return None

    def _ops_rules(self, text: str, f: str):
        """2.9: reggeli összefoglaló, nyomkövetés, hatékonysági mérőszámok."""
        if EVENING_RE.search(f):
            return Route("intent", "brief.evening", {}, 1, 0.9)
        if DIGEST_RE.search(f):
            tm = DIGEST_TIME_RE.search(f)
            at = ""
            if tm:
                at = tm.group(1) or tm.group(2)
            if DIGEST_OFF_RE.search(f):
                return Route("intent", "digest.set", {"enabled": 0}, 1, 0.9)
            if DIGEST_ON_RE.search(f):
                a = {"enabled": 1}
                if at:
                    a["at"] = at
                return Route("intent", "digest.set", a, 1, 0.9)
            if at and DIGEST_SETTIME_RE.search(f):
                return Route("intent", "digest.set", {"at": at}, 1, 0.9)
            if DIGEST_STATUS_RE.search(f):
                return Route("intent", "digest.status", {}, 1, 0.85)
            return Route("intent", "brief.morning", {}, 1, 0.9)
        if DEEP_RE.search(f):
            colon = re.search(r"(?<!\d):|:(?!\d)", text)
            q = text[colon.end():].strip() if colon else blank_phrases(
                text, [r"rose", r"(?:mely|melyreható|melyrehato|alapos|reszletes|melyebb)\w*\s+(?:kutatas\w*|utananezes\w*|jelentes\w*)",
                       r"kutas\w*\s+(?:ki\s+)?(?:melyen|alaposan|reszletesen)", r"nezz\s+utana\s+(?:melyen|alaposan|reszletesen)",
                       r"deep research", r"\b(?:kerlek|keszits|irj|rola|errol|a|az|egy|hogy|kapcsan|temaban)\b"])
            return Route("intent", "rose.deep", {"query": q.strip(" ,.;:-–?!")}, 1, 0.9)
        if TRACE_RE.search(f):
            m = re.search(r"\b(\d{1,2})\b", f)
            return Route("intent", "trace.list", {"n": int(m.group(1))} if m else {}, 1, 0.9)
        if METRICS_RE.search(f):
            m = re.search(r"\b(\d{1,2})\s*nap", f)
            if m:
                days = int(m.group(1))
            elif re.search(r"\bhet\w*|\bheten\b|\butolso het", f):
                days = 7
            elif re.search(r"\bho(nap)?\b|\bhavi\b|\bhonap\w*", f):
                days = 30
            else:
                days = 1
            return Route("intent", "metrics.show", {"days": max(1, min(days, 30))}, 1, 0.9)
        return None

    def _service_rules(self, text: str, f: str):
        """ALFRÉD gyors, determinisztikus szabályai + a CHRONOS / ROSE / BANNER hívószavai."""
        r = self._dev_rules(text, f)
        if r:
            return r
        r = self._pepper_rules(text, f)
        if r:
            return r
        r = self._ops_rules(text, f)
        if r:
            return r
        # BANNER (előbb, hogy a „vészleállítás" soha ne vesszen el)
        if BANNER_STOP_RE.search(f):
            return Route("intent", "banner.stop", {}, 1, 0.95)
        if BANNER_UNLOAD_RE.search(f):
            return Route("intent", "banner.unload", {}, 1, 0.9)
        if f.startswith("banner") or BANNER_STATUS_RE.search(f):
            return Route("intent", "banner.status", {}, 1, 0.85)
        # ALFRÉD: válaszstílus (csak ha az egész üzenet erről szól)
        ft = f.strip(" .!?")
        if MODE_OFF.match(ft):
            return Route("intent", "mode.set", {"mode": "normal"}, 1, 0.95)
        if MODE_ON.match(ft):
            return Route("intent", "mode.set", {"mode": "short"}, 1, 0.95)
        # SHERLOCK: hírek
        r = self._news_rules(text, f)
        if r:
            return r
        # ROSE: webolvasó (csak ha olvasásra utaló szó is van – a „jegyezd meg ezt a linket" jegyzet marad)
        um = URL_RE.search(text)
        if um and READ_RE.search(f) and not re.search(r"\bjegyez\w*|\bmentsd\b", f):
            return Route("intent", "web.read", {"url": um.group(0).rstrip(".,;"),
                                                 "summary": 1 if SUMMARY_RE.search(f) else 0}, 1, 0.9)
        # SZERKESZTŐ
        if HUM_RE.search(f):
            colon = re.search(r"(?<!\d):|:(?!\d)", text)
            body = text[colon.end():].strip() if colon else blank_phrases(
                text, [r"humaniz\w*", r"ird at\w*", r"emberibb\w*", r"emberibe\w*", r"termeszetesebb\w*",
                       r"gepies\w*", r"gepszag\w*", r"ai[- ]?szag\w*", r"szedd ki", r"kerlek", r"ezt", r"a szoveget",
                       r"szoveget"])
            return Route("intent", "text.humanize", {"text": body if len(body) >= 8 else ""}, 1, 0.85)
        # ROSE: trendfigyelő
        if TREND_RE.search(f):
            colon = re.search(r"(?<!\d):|:(?!\d)", text)
            q = text[colon.end():].strip() if colon else blank_phrases(
                text, [r"trend\w*", r"mi tortent", r"mit mondtak", r"mit irtak", r"az elmult (30|harminc) nap\w*",
                       r"az elmult (egy )?honap\w*", r"az utobbi (30|harminc) nap\w*", r"last30\w*", r"\bkerlek\b",
                       r"\b(a|az|ez|erre|errol|rol|kapcsan|korul|kore)\b", r"\brose\b"])
            return Route("intent", "rose.trend", {"query": q}, 1, 0.85)
        # ROSE
        if f.startswith("rose") or ROSE_RE.search(f):
            q = re.sub(r"^\s*rose\w*[\s,:;.-]*", "", text, flags=re.I)
            colon = re.search(r"(?<!\d):|:(?!\d)", q)
            if colon and q[colon.end():].strip():
                q = q[colon.end():]
            else:
                q = re.sub(r"(?i)\b(kerlek|kérlek|nézz utána|nezz utana|kutasd ki|derítsd ki|derits ki|"
                           r"kutass\w*|kutatás\w*|kutatas\w*|online|interneten|weben|neten|a|az|hogy|egy|"
                           r"jelentést|jelentest|készíts|keszits|írj|irj)\b", " ", q)
            q = " ".join(q.split()).strip(" ,.;:-–?")
            online = bool(ONLINE_RE.search(f))
            return Route("intent", "rose.research_online" if online else "rose.research",
                         {"query": q}, 1, 0.85)
        # CHRONOS: időzítő, napi lista, Google
        if TIMER_RE.search(f):
            return Route("intent", "timer.set", {"seconds": duration_seconds(text)}, 1, 0.9)
        save_lead = bool(SAVE_LEAD_RE.search(f))
        if not save_lead and WEEK_RE.search(f):
            return Route("intent", "brief.week", {}, 1, 0.9)
        if not save_lead and BRIEF_RE.search(f):
            return Route("intent", "brief.today", {}, 1, 0.9)
        if BACKUP_RE.search(f):
            return Route("intent", "backup.now", {}, 1, 0.9)
        if BACKUP_LIST_RE.search(f):
            return Route("intent", "backup.list", {}, 1, 0.9)
        if DOCTOR_RE.search(f):
            return Route("intent", "doctor.run", {}, 1, 0.9)
        if GCAL_RE.search(f):
            p = parse(text, self.clock())
            if ADD_RE.search(f) and not LIST_RE.search(f):
                return Route("intent", "gcal.add", {"title": clean_title(re.sub(r"(?i)google|gcal", "", p.rest if p.found else text)),
                                                    "when": p.when.isoformat() if p.found else None}, 1, 0.85)
            args = {"date": p.when.date().isoformat()} if p.found else {}
            return Route("intent", "gcal.list", args, 1, 0.85)
        if DRIVE_RE.search(f):
            q = re.sub(r"(?i)\b(keress\w*|talald\w*|nyisd\w*|olvasd\w*|a|az|drive\w*|google|doksi\w*|"
                       r"dokumentum\w*|fajl\w*|ben|on|en|kerlek|kérlek|mutasd)\b", " ", text)
            q = " ".join(q.split()).strip(" ,.;:-–?")
            return Route("intent", "drive.search", {"query": q}, 1, 0.8)
        return None

    def _list_intent(self, obj, p, tier, conf):
        args = {}
        if p.found:
            args["date"] = p.when.date().isoformat()
        if obj == "task":
            return Route("intent", "task.list", {}, tier, conf)
        return Route("intent", f"{obj}.list" if obj != "calendar" else "calendar.list",
                     args, tier, conf)

    def _agent_rules(self, text: str, f: str):
        if EDIT_RE.search(f):                                   # 5.0: ügynök-varázsló 2.0 – meglévő egyéni ügynök szerkesztése
            toks = _toks(text)
            name = next((t for t in toks if t in self.registry.agents), None)
            if not name:
                for i, t in enumerate(toks):
                    if t.startswith("ugynok") and i > 0 and re.fullmatch(r"[a-z][a-z0-9_]{2,23}", toks[i - 1]):
                        name = toks[i - 1]
                    elif t.startswith("ugynok") and i + 1 < len(toks) and re.fullmatch(r"[a-z][a-z0-9_]{2,23}", toks[i + 1]) \
                            and not toks[i + 1].startswith("szerkeszt"):
                        name = name or toks[i + 1]
            return Route("intent", "agent.edit", {"name": name}, 1, 0.9)
        if DELETE_RE.search(f):
            toks = _toks(text)
            name = next((t for t in toks if t in self.registry.agents), None)
            if not name:
                for i, t in enumerate(toks):
                    if t.startswith("ugynok") and i > 0 and re.fullmatch(r"[a-z][a-z0-9_]{2,23}", toks[i - 1]):
                        name = toks[i - 1]
                    elif t.startswith("ugynok") and i + 1 < len(toks) and toks[i + 1] not in ("torlese",):
                        name = name or toks[i + 1]
            return Route("intent", "agent.delete", {"name": name}, 1, 0.9)
        if NEW_RE.search(f) and not LIST_RE.search(f):
            return Route("intent", "agent.create", {}, 1, 0.9)
        return Route("intent", "agent.list", {}, 1, 0.8)

    # ---- 1b. egyéni ügynökök kulcsszavai
    def _custom_keywords(self, text: str):
        toks = _toks(text)
        hits = []
        for a in self.registry.custom():
            n = sum(1 for k in a.keywords if k and fuzzy_stem(toks, norm(k)))
            if n:
                hits.append((n, a.name))
        if not hits:
            return None
        hits.sort(reverse=True)
        if len(hits) > 1 and hits[0][0] == hits[1][0]:
            names = [h[1] for h in hits if h[0] == hits[0][0]]
            return Route("clarify", args={"candidates": names}, tier=1, confidence=0.4,
                         note="Melyik ügynök kezelje: " + " vagy ".join(names) + "?")
        return Route("agent", hits[0][1], {"text": text}, 1, 0.8)

    # ---- 3. LLM-router
    def _llm_route(self, text: str) -> Route:
        cards = "\n".join("- " + a.card() for a in self.registry.agents.values())
        system = ("Útválasztó vagy. Válaszd ki, melyik ügynök kezelje a felhasználó kérését.\n"
                  "Ügynökök:\n" + cards + "\n- chat: általános beszélgetés, nincs szükség ügynökre\n"
                  'Válaszolj CSAK JSON-nal: {"agent": "<név>", "confidence": <0..1>}')
        try:
            raw = self.llm.chat([{"role": "system", "content": system},
                                 {"role": "user", "content": text}], json_mode=True)
            d = json.loads(raw)
            name, conf = str(d.get("agent", "chat")), float(d.get("confidence", 0))
        except EmergencyStop:
            raise
        except Exception:
            return Route("chat", tier=3, confidence=0.3, note="router: érvénytelen válasz")
        if name == "chat":
            return Route("chat", tier=3, confidence=conf)
        if name not in self.registry.agents:
            return Route("chat", tier=3, confidence=0.3, note="router: ismeretlen ügynök")
        if conf < LLM_CONF_MIN:
            return Route("clarify", args={"candidates": [name]}, tier=4, confidence=conf,
                         note=f"Nem vagyok biztos benne. A(z) {name} ügynökre gondolsz?")
        return Route("agent", name, {"text": text}, 3, conf)
