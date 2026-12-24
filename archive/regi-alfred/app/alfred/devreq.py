"""Fejlesztési igények: ügynök-névfeloldás és szöveges kimenet (a felület és a parancssor közös segédje)."""

from .text import fold

LABELS = {"alfred": "Alfréd", "chronos": "Chronos", "jegyzet": "Jegyzet", "oracle": "Oracle",
          "rose": "Rose", "szerkeszto": "Szerkesztő", "sherlock": "Sherlock", "pepper": "Pepper", "banner": "Banner"}
ORDER = list(LABELS)
SUFFIXES = ("-nak", "-nek", "nak", "nek", "-hoz", "-hez", "hoz", "hez", "-ra", "-re", "-t")


def label(name: str) -> str:
    return LABELS.get(name, name[:1].upper() + name[1:])


def resolve_agent(word: str, names) -> str:
    """„Rose", „oracle-nek", „szerkesztőnek" -> ügynöknév (vagy None). Ékezet- és kisbetű-független."""
    names = list(names)
    w = fold(word or "").strip(" .,:;!?-")
    if not w:
        return None
    cands = [w] + [w[:-len(s)] for s in SUFFIXES if w.endswith(s) and len(w) > len(s) + 1]
    for c in cands:
        c = c.strip("-")
        for n in names:
            if fold(n) == c or fold(label(n)) == c:
                return n
    for c in cands:
        hits = [n for n in names if len(c) >= 3 and fold(n).startswith(c)]
        if len(hits) == 1:
            return hits[0]
    return None


def parse_list_args(arg: str, names) -> dict:
    """„összes", „kész", „rose" ... -> {agent, status}. status: open | done | all"""
    status, agent = "open", None
    for tok in (arg or "").split():
        f = fold(tok).strip(" .,:;!?")
        if f in ("osszes", "mind", "minden", "all"):
            status = "all"
        elif f in ("kesz", "lezart", "megoldott", "done"):
            status = "done"
        elif f in ("nyitott", "open"):
            status = "open"
        else:
            a = resolve_agent(tok, names)
            if a:
                agent = a
    return {"agent": agent, "status": status}


def format_list(rows: list, status: str = "open", agent: str = None) -> str:
    title = {"open": "nyitott", "done": "kész", "all": "összes"}.get(status, status)
    scope = f" – {label(agent)}" if agent else ""
    if not rows:
        return f"Nincs {title} fejlesztési igény{scope}.\nÚj: fejlesztési igény <ügynök>: <mit fejlesszek>"
    groups = {}
    for r in rows:
        groups.setdefault(r["agent"], []).append(r)
    order = [a for a in ORDER if a in groups] + sorted(a for a in groups if a not in ORDER)
    out = [f"Fejlesztési igények ({title}: {len(rows)}){scope}"]
    for a in order:
        out.append(f"\n{label(a)} ({len(groups[a])})")
        for r in groups[a]:
            mark = "✓" if r["status"] == "done" else "•"
            out.append(f"  {mark} #{r['id']} [{r['created'][:10]}] {r['text']}")
    out.append("\nLezárás: fejlesztési igény <szám> kész")
    return "\n".join(out)
