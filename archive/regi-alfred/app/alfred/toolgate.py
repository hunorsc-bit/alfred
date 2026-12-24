"""E6 (#71): eszközminőség-kapu – minden eszközre: teszt, kockázati szint, magyar leírás, Parancstár-példa, mérleg-mondat,
és az idegen tartalmat olvasó eszköz `untrusted_output`.

    python -m alfred.toolgate                 # a CI-ban: piros (kilépési kód 1), ha ÚJ hiány van
    python -m alfred.toolgate --lista         # minden hiány, az alapállapotban lévők is
    python -m alfred.toolgate --alap          # az alapállapot újraírása – CSAK csökkenhet (új hiányt nem vesz fel)

Alapállapot (`toolgate_alap.json`): a 9.0 előtti eszközök meglévő hiányai. Ezeket a kapu jelzi, de nem pirosít; minden új
eszköznek (és a javított régieknek) teljesnek kell lennie. A biztonsági pontok (kockázati szint, untrusted_output)
alapállapotban sem lehetnek.
"""
import glob
import json
import os
import re
import shutil
import sys
import tempfile

RISKS = ("read", "write", "external", "destructive")
CHECKS = ("teszt", "szint", "leiras", "peldamondat", "merleg", "idegen")
NAMES = {"teszt": "nincs teszt", "szint": "rossz kockázati szint", "leiras": "nem magyar / túl rövid leírás",
         "peldamondat": "nincs Parancstár-példa", "merleg": "nincs mérleg-mondat", "idegen": "idegen tartalmat olvas, de nincs untrusted_output"}
SECURITY = ("szint", "idegen")                       # ezekre nincs alapállapot
HU = re.compile(r"[áéíóöőúüű]|\b(?:és|a|az|egy|nem|vagy|ha|ki|be|meg|le)\b", re.I)
# idegen (külső szerzőtől származó) szöveget visszaadó eszközök – ezeknek untrusted_output kell
FOREIGN = re.compile(r"^(?:mail\.(?:read|list|triage|attachments)|web\.|browser\.(?:read|extract)|news\.(?:brief|refresh|search|top|world)|rss\.(?:list|search)|"
                     r"rose\.|research\.(?:report|step)|oracle\.ask_|doc\.(?:read|download|convert|ocr|extract_fields|table_extract|compare|classify)|"
                     r"kb\.(?:search|hybrid_search|cite)|page\.snapshot|nb\.(?:ask|summary)|weather\.|vision\.|screen\.ask|inquiry\.|asf\.|"
                     r"text\.summarize|watch\.(?:mail|calendar)|ext\.(?:calendar|tasks)|trend\.digest)")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "toolgate_alap.json")


def _toolbox():
    from .store import Store
    from .tools import build_toolbox
    tmp = tempfile.mkdtemp(prefix="alfred-toolgate-")
    st = Store(os.path.join(tmp, "k.db"))
    tb = build_toolbox(st, reports_dir=tmp, office_dir=tmp, voice_dir=tmp)
    if "client.add" not in tb.tools and getattr(tb, "modules", None) is not None:
        tb.modules.load_all()                                # a beépített modulok (pl. Ügyfelek) eszközei is
    return tb, st, tmp


def _tests_text(tests_dir=None) -> str:
    d = tests_dir or os.path.join(ROOT, "tests")
    return "\n".join(open(f, encoding="utf-8").read() for f in sorted(glob.glob(os.path.join(d, "*.py"))))


def audit(tb=None, tests_text=None) -> dict:
    """-> {eszköz: [hiányzó pontok]} (csak a hiányosak)."""
    from . import golden60 as G
    from .commands import CATALOG
    from .langcheck import english_words
    own = tb is None
    tmp = st = None
    if own:
        tb, st, tmp = _toolbox()
    try:
        tt = tests_text if tests_text is not None else _tests_text()
        cat = {c[5] for c in CATALOG}
        gold = {t for _, acc in G.ROUTE for t in acc} | {t for _, acc in G.MULTI for t in acc}
        out = {}
        for name in sorted(tb.tools):
            t = tb.tools[name]
            miss = []
            if f'"{name}"' not in tt and f"'{name}'" not in tt:
                miss.append("teszt")
            if t.risk not in RISKS:
                miss.append("szint")
            d = (t.description or "").strip()
            prose = re.sub(r"\([^)]*\)|\b\w+[?=:|]\S*|'[^']*'|`[^`]*`", " ", d)     # paraméternevek nélkül
            if len(d) < 12 or not HU.search(d) or english_words(prose):
                miss.append("leiras")
            if name not in cat:
                miss.append("peldamondat")
            if name not in gold:
                miss.append("merleg")
            if FOREIGN.match(name) and not t.untrusted_output:
                miss.append("idegen")
            if miss:
                out[name] = miss
        return out
    finally:
        if own:
            st.db.close()
            shutil.rmtree(tmp, ignore_errors=True)


def load_base(path=BASE) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def new_gaps(found: dict, base: dict) -> dict:
    """Az alapállapotban nem szereplő hiányok (a biztonsági pontok mindig)."""
    out = {}
    for name, miss in found.items():
        old = set(base.get(name, ()))
        bad = [m for m in miss if m in SECURITY or m not in old]
        if bad:
            out[name] = bad
    return out


def fixed(found: dict, base: dict) -> list:
    return sorted(f"{n}: {m}" for n, ms in base.items() for m in ms if m not in found.get(n, ()))


def shrink(found: dict, base: dict) -> dict:
    """Új alapállapot: a régi ∩ a mostani – új hiány NEM kerülhet bele."""
    out = {}
    for n, ms in base.items():
        keep = [m for m in ms if m in found.get(n, ()) and m not in SECURITY]
        if keep:
            out[n] = keep
    return dict(sorted(out.items()))


def report(found: dict, base: dict, full=False) -> str:
    new = new_gaps(found, base)
    lines = []
    total = sum(len(v) for v in found.values())
    if new:
        lines.append(f"PIROS – {sum(len(v) for v in new.values())} új hiány {len(new)} eszköznél:")
        for n, ms in new.items():
            lines.append(f"  ✗ {n}: " + ", ".join(NAMES[m] for m in ms))
    else:
        lines.append("ZÖLD – új hiány nincs.")
    fx = fixed(found, base)
    lines.append(f"Alapállapot: {sum(len(v) for v in base.values())} régi hiány; most összesen {total}; javult {len(fx)}"
                 + (" (futtasd: python -m alfred.toolgate --alap)" if fx else "") + ".")
    if full:
        for n, ms in found.items():
            lines.append(f"  · {n}: " + ", ".join(NAMES[m] for m in ms))
    return "\n".join(lines)


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    found = audit()
    base = load_base()
    if "--alap" in argv:
        nb = shrink(found, base) if base else {n: [m for m in ms if m not in SECURITY] for n, ms in found.items()}
        nb = {n: ms for n, ms in nb.items() if ms}
        with open(BASE, "w", encoding="utf-8", newline="\n") as f:
            json.dump(nb, f, ensure_ascii=False, indent=1, sort_keys=True)
            f.write("\n")
        print(f"Alapállapot: {sum(len(v) for v in nb.values())} hiány ({len(nb)} eszköz).")
        base = nb
    print(report(found, base, full="--lista" in argv))
    return 1 if new_gaps(found, base) else 0


if __name__ == "__main__":
    raise SystemExit(main())
