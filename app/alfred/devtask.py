"""Steve – fejlesztési feladatok hangból (8.05): igény → feladatlap → (koppintásos jóváhagyással) GitHub-issue → Claude Code.

Steve az Alfréd saját kódjához nem nyúl (az önfejlesztés az M4 része). Ehelyett:
1. „fejlesztés: <mit>" (hangból is) → fejlesztési igény Steve-nél + feladatlap a Kimenet/Fejlesztes mappába.
2. „küldd a githubra a <szám>. feladatot" → GitHub-issue `steve-feladat` címkével. KÜLSŐ művelet: mindig előnézet +
   jóváhagyás, hangból és Telegramról nem hagyható jóvá. A repó nyilvános, ezért titok, pénzügyi és személyes adat
   (IBAN, számlaszám, adószám, összeg, e-mail, telefonszám) esetén nem küldöm ki.
3. A Claude Code a `steve-feladat` címkés issue-kat veszi fel (CLAUDE.md), és a szokásos szabályokkal megvalósítja.
"""
import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime

from .text import fold

API = "https://api.github.com"
LABEL = "steve-feladat"
DEFAULT_REPO = "hunorsc-bit/alfred"
REPO_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}$")
TOKEN_NAMES = ("github.issues_token", "github.token")

PRIVATE = (
    ("IBAN", re.compile(r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){3,7}\b")),
    ("bankszámlaszám", re.compile(r"\b\d{8}-\d{8}(?:-\d{8})?\b")),
    ("adószám", re.compile(r"\b\d{8}-\d-\d{2}\b")),
    ("összeg", re.compile(r"\d[\d\s.,]*\s?(?:Ft|HUF|forint\w*|EUR|euró\w*|euro\w*|€|USD|\$)", re.I)),
    ("e-mail-cím", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("telefonszám", re.compile(r"(?:\+36|\b06)[\s-]?\d{1,2}[\s-]?\d{3}[\s-]?\d{3,4}\b")),
)


class DevTaskError(Exception):
    pass


def private_hits(text: str) -> list:
    """A nyilvános repóba nem való adatok fajtái a szövegben."""
    return [name for name, rx in PRIVATE if rx.search(text or "")]


def guess_agents(text: str, roster) -> list:
    """Valószínűleg érintett ügynökök: a nevük vagy a területük szerepel a kérésben (legfeljebb 3)."""
    f = " " + fold(text or "") + " "
    hits = []
    for ag in roster or ():
        if not getattr(ag, "active", True):
            continue
        words = [fold(ag.team)] + [w for w in re.split(r"\W+", fold(ag.func)) if len(w) >= 4]
        for w in words:
            if w and re.search(r"\b" + re.escape(w[:max(4, len(w) - 2)]), f):
                hits.append(ag)
                break
    return hits[:3]


KINDS = {
    "felulet": ("Felület (UI/UX)", re.compile(r"\b(felulet\w*|ui|ux|gomb\w*|oldal\w*|szin\w*|menu\w*|kepernyo\w*|ikon\w*|"
                                             r"tema\w*|dizajn\w*|elrendez\w*|betu\w*|csempe\w*|navigac\w*|mobil\w*|telefonos)\b")),
    "eszkoz": ("Új eszköz", re.compile(r"\b(eszkoz\w*|tool\w*|funkcio\w*|tudjon|kepes\w*|integrac\w*|parancs\w*|"
                                     r"automatiz\w*|kapcsolod\w*)\b")),
}
KIND_RULES = {
    "felulet": ["- [ ] A docs/terv/8.0-ui-ux-terv.md szerint (tokenek, témák, navigáció); képernyőkép 390×844 és 1280×800",
                "- [ ] Telefonon (Tailscale-elérés) is használható; külső szöveg textContent-tel"],
    "eszkoz": ["- [ ] Ügynökönként legfeljebb 15 eszköz; a kockázati szint (read/write/destructive/external) indokolt",
               "- [ ] `commands.CATALOG`-mondat és önellenőrzési lépés; docs/ugynokok.md és PERMISSIONS.md újragenerálva",
               "- [ ] Külső vagy visszafordíthatatlan művelet csak jóváhagyással, hangból és Telegramról nem hagyható jóvá"],
}


def kind_of(text: str) -> str:
    f = fold(text or "")
    ui, tool = bool(KINDS["felulet"][1].search(f)), bool(KINDS["eszkoz"][1].search(f))
    return "felulet" if ui and not tool else "eszkoz" if tool and not ui else ("vegyes" if ui and tool else "egyeb")


def labels_for(kind: str) -> list:
    return [LABEL] + {"felulet": ["felulet"], "eszkoz": ["eszkoz"], "vegyes": ["felulet", "eszkoz"]}.get(kind, [])


def title_of(text: str) -> str:
    t = " ".join(str(text or "").split())
    return t if len(t) <= 70 else t[:67].rstrip() + "…"


def sheet(did: int, text: str, agents=(), when: str = "", channel: str = "text", kind: str = None) -> str:
    kind = kind or kind_of(text)
    kname = {"felulet": "Felület (UI/UX)", "eszkoz": "Új eszköz", "vegyes": "Felület + új eszköz"}.get(kind, "Egyéb fejlesztés")
    extra = KIND_RULES.get(kind, []) if kind != "vegyes" else KIND_RULES["felulet"] + KIND_RULES["eszkoz"]
    ag = ", ".join(f"{a.team} ({a.func})" for a in agents) or "nem egyértelmű – a Claude Code döntse el"
    src = "hangból" if channel == "voice" else "szövegből"
    return "\n".join([
        f"# Steve-feladat #{did}: {title_of(text)}",
        "",
        f"**Kérés ({src}, {when}):** {text}",
        "",
        f"**Fajta:** {kname}",
        "",
        f"**Valószínűleg érintett ügynök:** {ag}",
        "",
        "## Elfogadási feltételek",
        f"- [ ] A kérés teljesül: {text}",
        "- [ ] Új vagy módosított teszt a változásra; a teljes tesztcsomag zöld (`cd app && python -m unittest discover -s tests -t .`)",
        "- [ ] Önellenőrzés: HIBA 0 (`python -m alfred.selfcheck`); új eszköznél `commands.CATALOG`-mondat",
        "- [ ] A CLAUDE.md biztonsági szabályai teljesülnek (jóváhagyás, hang/Telegram tiltás, idegen tartalom)",
        "- [ ] Felületi változásnál képernyőkép 390×844 és 1280×800",
        "- [ ] TESZTKARTYA-pont arra, amit csak Windowson lehet kipróbálni",
        *extra,
        "",
        "## Claude Code",
        "Olvasd el a CLAUDE.md-t és a docs/FOLYTATAS.md-t, majd valósítsd meg ezt a feladatot egy külön ágon. "
        "Ha a kérés nem egyértelmű, kérdezz választható opciókkal. Kiadás csak a felhasználó kérésére. "
        "A végén zárd le ezt az issue-t a commit hivatkozásával.",
        "",
        f"_Steve rögzítette az Alfrédben (fejlesztési igény #{did})._",
    ])


class DevTasks:
    def __init__(self, store, secrets=None, sget=None, out_dir=None, opener=None, clock=datetime.now, roster=()):
        self.store, self.secrets, self.clock, self.roster = store, secrets, clock, roster
        self.sget = sget or (lambda k: "")
        self.out_dir = out_dir
        self.opener = opener or urllib.request.build_opener()

    # ---------- beállítás ----------
    def repo(self) -> str:
        r = ""
        try:
            r = str(self.sget("update.repo") or "").strip()
        except Exception:
            r = ""
        return r if REPO_RE.match(r) else DEFAULT_REPO

    def _token(self) -> str:
        for n in TOKEN_NAMES:
            try:
                t = (self.secrets.get(n) or "").strip() if self.secrets else ""
            except Exception:
                t = ""
            if t:
                return t
        return ""

    def folder(self) -> str:
        base = self.out_dir() if callable(self.out_dir) else self.out_dir
        base = base or os.path.join(os.path.expanduser("~"), "Documents", "Alfred", "Kimenet")
        d = os.path.join(base, "Fejlesztes")
        os.makedirs(d, exist_ok=True)
        return d

    def path(self, did: int) -> str:
        return os.path.join(self.folder(), f"steve-feladat-{int(did)}.md")

    # ---------- 1. igény + feladatlap ----------
    def add(self, text: str, channel: str = "text") -> dict:
        txt = " ".join(str(text or "").split())[:1000]
        if len(txt) < 5:
            raise DevTaskError("mondd el, mit fejlesszünk (legalább pár szóban)")
        did = self.store.add_dev("steve", txt)
        agents = guess_agents(txt, self.roster)
        body = sheet(did, txt, agents, self.clock().strftime("%Y-%m-%d %H:%M"), channel)
        p = self.path(did)
        with open(p, "w", encoding="utf-8") as f:
            f.write(body + "\n")
        return {"id": did, "path": p, "agents": [a.id for a in agents], "body": body, "kind": kind_of(txt)}

    def get(self, did: int) -> dict:
        r = self.store.get_dev(int(did))
        if not r or r.get("agent") != "steve":
            raise DevTaskError(f"nincs #{did} Steve-feladat (lista: „fejlesztési feladatok”)")
        body = ""
        try:
            with open(self.path(did), encoding="utf-8") as f:
                body = f.read().strip()
        except OSError:
            body = sheet(int(did), r["text"], guess_agents(r["text"], self.roster), r.get("created", "")[:16])
        return {"row": r, "body": body}

    # ---------- 2. GitHub-issue ----------
    def check_publish(self, did: int) -> dict:
        """Jóváhagyás ELŐTT: van-e mit, hova és szabad-e kiküldeni."""
        t = self.get(did)
        if t["row"].get("status") == "done":
            raise DevTaskError(f"a #{did} feladat már kész")
        if "GitHub-issue:" in t["body"]:
            raise DevTaskError(f"a #{did} feladat már kint van a GitHubon")
        from .oracle import sanitize
        try:
            clean, n = sanitize(t["body"])
        except ValueError:
            raise DevTaskError("privát kulcs van a feladatban – nem küldöm ki")
        hits = private_hits(clean)
        if n or hits:
            what = ", ".join(hits + (["titok"] if n else []))
            raise DevTaskError(f"a repó nyilvános, a feladatban ez van: {what}. Fogalmazd át nélküle "
                               "(új feladat), és azt küldöm ki.")
        if not self._token():
            raise DevTaskError("nincs GitHub-token az issue-hoz. Gépház → Titkok: github.issues_token "
                               "(finomhangolt token, csak erre a repóra, Issues: írás). A feladatlap addig is itt van: "
                               + self.path(did))
        return {"title": f"Steve #{did}: {title_of(t['row']['text'])}", "body": clean, "repo": self.repo(),
                "labels": labels_for(kind_of(t["row"]["text"]))}

    def preview(self, did: int) -> str:
        p = self.check_publish(did)
        return (f"GitHub-issue a NYILVÁNOS {p['repo']} repóba ({', '.join(p['labels'])} címkével):\n{p['title']}\n\n"
                + p["body"][:1200])

    def publish(self, did: int) -> dict:
        p = self.check_publish(did)
        url = f"{API}/repos/{p['repo']}/issues"
        data = json.dumps({"title": p["title"], "body": p["body"], "labels": p["labels"]}).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST",
                                     headers={"Accept": "application/vnd.github+json", "User-Agent": "alfred-steve",
                                              "X-GitHub-Api-Version": "2022-11-28",
                                              "Content-Type": "application/json"})
        req.add_unredirected_header("Authorization", "Bearer " + self._token())
        try:
            with self.opener.open(req, timeout=20) as resp:
                j = json.loads(resp.read(1_000_000).decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404):
                raise DevTaskError("a GitHub elutasította (a tokennek Issues: írás jog kell erre a repóra, vagy lejárt)")
            raise DevTaskError(f"GitHub-hiba: HTTP {e.code}")
        except (urllib.error.URLError, OSError):
            raise DevTaskError("nem érem el a GitHubot (offline?). A feladatlap megvan: " + self.path(did))
        html = str(j.get("html_url") or "")
        if not html.startswith("https://github.com/"):
            raise DevTaskError("a GitHub válasza nem várt formájú")
        try:
            with open(self.path(did), "a", encoding="utf-8") as f:
                f.write(f"\nGitHub-issue: {html}\n")
        except OSError:
            pass
        return {"url": html, "number": j.get("number")}
