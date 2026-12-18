"""E5 (#70): több ügynököt érintő kérés – a koordinátor lépésekre bontja, átadja, és egy válaszba fűzi.

„nézd meg az időjárást és tegyél be holnap 10-re egy sétát a naptárba” → Storm (weather.now) + Chronos (calendar.add).

- Felbontás modell nélkül: az „és / meg / majd / aztán / utána / vessző” mentén minden lehetséges vágást kipróbál (legfeljebb
  6 elválasztó, 4 lépés), és azt választja, ahol MINDEN rész szándékra (eszközre) fut, és legalább két KÜLÖNBÖZŐ ügynök
  érintett. Kettőspont utáni rész (tartalom: „jegyzet: tej és kenyér”) csak utolsó lehet, és mellékmondatnál
  („jegyezd meg, hogy …”) nem vág – a tartalmat nem vágja szét.
- Csak olvasó lépések → azonnal lefutnak, a válasz ügynökönként egy sor. Ha van nem olvasó lépés → terv (C7 Terv mód):
  a „mehet” a jóváhagyás; a 3-as szintű lépés ezen felül külön jóváhagyást kér. Törlés tervben nem futhat.
- Minden lépés naplózva (coord_step: ügynök, eszköz, ok).
"""
import itertools
import re

MAX_STEPS = 4
MAX_SEPS = 6
SEP = re.compile(r"\s*,\s*(?:(?:és|meg|majd|aztán|azután|utána|ezután|végül)\s+)?|"
                 r"\s+(?:és|meg|majd|aztán|azután|utána|ezután|végül)(?:\s+(?:még|is))?\s+", re.I)


_SUB = re.compile(r"(?:hogy|ami|amit|amely|aki|akit|ha|mert|mint|amikor|ahol|ahova)\b", re.I)


def _owner(name: str) -> str:
    from .roster import owner_of
    return owner_of(name)


def _team(aid: str) -> str:
    from .roster import BY_ID
    a = BY_ID.get(aid)
    return a.team if a is not None else "Alfréd"


def _route(router, text):
    try:
        r = router.route(text)
    except Exception:
        return None
    if r.kind != "intent" or not r.name or r.name.startswith("plan."):
        return None
    return r.name


def decompose(router, text: str):
    """-> [{"text", "name", "agent"}] (≥ 2 lépés, ≥ 2 ügynök) vagy None."""
    t = (text or "").strip()
    if not t or "\n" in t or len(t) > 400:
        return None
    seps = [m for m in SEP.finditer(t) if m.start() > 0 and m.end() < len(t)]
    if not seps or len(seps) > MAX_SEPS:
        return None
    cache = {}
    best = None
    for k in range(min(len(seps), MAX_STEPS - 1), 0, -1):          # a több lépéses felbontás előbb
        for combo in itertools.combinations(seps, k):
            parts, pos = [], 0
            for m in combo:
                parts.append(t[pos:m.start()].strip(" ,.;"))
                pos = m.end()
            parts.append(t[pos:].strip(" ,.;!?"))
            if any(not p for p in parts) or any(":" in p for p in parts[:-1]) or \
                    any(_SUB.match(p) for p in parts[1:]):
                continue
            steps = []
            for p in parts:
                if p not in cache:
                    cache[p] = _route(router, p)
                if not cache[p]:
                    break
                steps.append({"text": p, "name": cache[p], "agent": _owner(cache[p])})
            else:
                if len({s["agent"] for s in steps}) >= 2:
                    best = steps
                    break
        if best:
            break
    return best


def offer(alfred, text: str):
    """Több ügynökös kérés → olvasó lépéseknél azonnali, összefűzött válasz; különben terv. Egyébként None."""
    from . import planmode
    from .core import Reply
    if not planmode.enabled(alfred):
        return None
    steps = decompose(alfred.router, text)
    if not steps:
        return None
    tb = alfred.toolbox
    if any(planmode._destructive(tb, s["name"]) for s in steps):
        return None                                             # törlés: nem bontom, a szokásos út kérdez rá
    for s in steps:
        s["ok"], s["level"] = True, planmode._level(tb, s["name"])
    names = " + ".join(dict.fromkeys(_team(s["agent"]) for s in steps))
    alfred.store.audit("coord_split", {"steps": [[s["agent"], s["name"]] for s in steps]}, "coord")
    if all(s["level"] == 1 for s in steps):
        alfred.plan_run = {"queue": [s["text"] for s in steps], "done": 0, "log": [], "coord": names,
                           "agents": [s["agent"] for s in steps]}
        return planmode.run(alfred)
    plan = {"steps": [dict(s) for s in steps], "created": alfred.clock().isoformat(timespec="seconds"), "coord": names}
    alfred.plan_pending = plan
    alfred.store.audit("plan_offer", {"steps": len(steps), "coord": True}, "plan")
    return Reply(f"Ez több ügynököt érint ({names}).\n" + planmode.render(plan), "question",
                 data={"plan": [{"text": s["text"], "tool": s["name"], "agent": s["agent"], "ok": True} for s in steps]})
