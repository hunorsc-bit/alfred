"""C7 – Terv mód: többlépéses kérésnél előbb terv, elfogadás után végrehajtás.

- Felbontás: „X, majd Y, aztán Z”, pontosvessző, új sor, számozott lista („1) … 2) …”). Legfeljebb 8 lépés.
- Minden lépést a szokásos útválasztó értelmez; csak szándék (eszköz) kerülhet tervbe. Beszélgetés, ügynök, pontosítás
  és pusztító művelet nem – az ilyen lépést a terv „kimarad” jelöléssel mutatja.
- Magától akkor jön terv, ha az egysoros kérés kötőszóval (majd/aztán/utána…) legalább 2 érthető lépésre bomlik;
  „tervezd meg: …” előtaggal mindig (akkor a pontosvessző, új sor és számozás is elválaszt).
- Elfogadás: „mehet a terv” / „igen”. „hagyd ki a 2. lépést” → újratervezés. „nem” → elvetés. Más kérés → a terv elvész.
- Végrehajtás: lépésenként a teljes kérésfeldolgozáson át (ugyanaz a kapu). Jóváhagyást kérő lépésnél a terv megáll,
  az „igen” után folytatódik; elutasításnál leáll. Ha egy lépéshez adat kell (visszakérdezés), a terv ott megáll.
- Terv mód kikapcsolható: „terv mód ki” (beállítás: plan.mode).
"""
import re
from datetime import timedelta

from .text import fold

MAX_STEPS = 8
TTL_MIN = 15
_CONN = r",?\s+(?:és\s+)?(?:majd|aztán|azután|utána|ezután|végül)\s*,?\s+"
_SPLIT = re.compile(r"\s*(?:;|\n+|" + _CONN + r")\s*", re.I)      # „tervezd meg:” – minden elválasztó
_SPLIT_AUTO = re.compile(r"\s*" + _CONN + r"\s*", re.I)            # magától: csak kötőszó, egysoros kérésben
_NUM = re.compile(r"(?:^|\s)\(?\d{1,2}[.)]\s+")
_PREFIX = re.compile(r"^\s*(?:tervezd meg|terv|készíts tervet|keszits tervet|tervezd)\s*:\s*", re.I)
_ACCEPT = {"mehet a terv", "terv mehet", "mehet", "igen", "ok", "oke", "rendben", "elfogadom", "elfogadom a tervet",
           "hajtsd vegre", "vegrehajtas", "csinald", "indulhat", "jovahagyom", "igen jovahagyom"}
_REJECT = {"nem", "ne", "megse", "megsem", "elvetem", "vesd el", "elvetem a tervet", "dobd el a tervet", "nem kell"}
_RISK_TXT = {1: "olvas", 2: "ír", 3: "jóváhagyást kér"}


def split_steps(text: str, auto: bool = False) -> list:
    t = _PREFIX.sub("", (text or "").strip())
    if auto:
        if "\n" in t:
            return [t]                       # többsoros tartalom (jegyzőkönyv, diasor) – egyetlen kérés
        parts = _SPLIT_AUTO.split(t)
    elif _NUM.search(t) and len(_NUM.findall(t)) >= 2:
        parts = _NUM.split(t)
    else:
        parts = _SPLIT.split(t)
    out = [p.strip(" ,.;") for p in parts if p and p.strip(" ,.;")]
    return out[:MAX_STEPS + 1]


def _catalog_risk() -> dict:
    from .commands import CATALOG
    out = {}
    for e in CATALOG:
        out.setdefault(e[5], set()).add(e[6])
    return out


def _destructive(tb, name) -> bool:
    if name in tb.tools:
        return tb.get(name).risk == "destructive"
    return "destructive" in _catalog_risk().get(name, ()) or bool(re.search(r"\.(delete|remove|purge|wipe)$", name))


def _level(tb, name):
    from .permissions import default_level
    if name in tb.tools:
        return default_level(tb.get(name))
    return 2


def build(alfred, text: str, forced: bool = False):
    """-> terv dict vagy None (nem többlépéses / nem tervezhető)."""
    steps = split_steps(text, auto=not forced)
    if len(steps) < 2 or (len(steps) > MAX_STEPS and not forced):
        return None
    tb = alfred.toolbox
    plan = []
    for s in steps[:MAX_STEPS]:
        r = alfred.router.route(s)
        st = {"text": s, "name": r.name if r.kind == "intent" else "", "ok": False, "why": ""}
        if r.kind != "intent" or not r.name or r.name.startswith("plan."):
            st["why"] = "nem értem pontosan – írd át"
        elif _destructive(tb, r.name):
            st["why"] = "törlés tervben nem futhat – külön kérd"
        else:
            st.update(ok=True, level=_level(tb, r.name))
        plan.append(st)
    good = [p for p in plan if p["ok"]]
    if not forced and (len(good) < 2 or len(good) != len(plan)):
        return None
    return {"steps": plan, "created": alfred.clock().isoformat(timespec="seconds")}


def _team(aid: str) -> str:
    from .roster import BY_ID
    a = BY_ID.get(aid)
    return a.team if a is not None else "Alfréd"


def render(plan: dict) -> str:
    lines, n = [], 0
    for p in plan["steps"]:
        if p["ok"]:
            n += 1
            who = f"{_team(p['agent'])}: " if p.get("agent") else ""
            lines.append(f"{n}. {who}{p['text']}  → {p['name']} ({_RISK_TXT.get(p.get('level', 2), 'ír')})")
        else:
            lines.append(f"–  {p['text']}  (kimarad: {p['why']})")
    if not n:
        return "Ebből nem tudok tervet készíteni:\n" + "\n".join(lines)
    appr = sum(1 for p in plan["steps"] if p["ok"] and p.get("level") == 3)
    tail = (f"\n{appr} lépés külön jóváhagyást is kér majd." if appr else "")
    return ("Terv (" + str(n) + " lépés):\n" + "\n".join(lines) + tail +
            "\n\nMehet a terv? (igen / nem / „hagyd ki a 2. lépést”)")


def enabled(alfred) -> bool:
    st = getattr(alfred, "settings", None)
    try:
        return not st or st.flag("plan.mode")
    except Exception:
        return True


def mode_command(alfred, text: str):
    f = fold(text).strip(" .!?")
    m = re.match(r"^terv ?mod(?:ot)?\s*(be|ki|bekapcsol\w*|kikapcsol\w*)?$", f) or \
        re.match(r"^kapcsold (be|ki) a terv ?modot$", f)
    if not m:
        return None
    from .core import Reply
    st = getattr(alfred, "settings", None)
    arg = (m.group(1) or "").strip()
    if not arg or st is None:
        return Reply("Terv mód: " + ("BE – többlépéses kérésnél előbb tervet mutatok." if enabled(alfred) else "KI."))
    on = arg.startswith("be")
    st.set("plan.mode", "1" if on else "0")
    alfred.store.audit("plan_mode", {"on": on}, "user")
    return Reply("Terv mód BEkapcsolva: többlépéses kérésnél előbb tervet mutatok." if on else
                 "Terv mód KIkapcsolva: a kérést egyben értelmezem (a „tervezd meg:” előtag továbbra is működik).")


def offer(alfred, text: str, forced: bool = False):
    """Ha a kérés többlépéses, tervet ajánl (Reply), különben None."""
    from .core import Reply
    if not forced and not enabled(alfred):
        return None
    plan = build(alfred, text, forced)
    if plan is None:
        if forced:
            return Reply("Ehhez legalább két lépés kell, pl. „tervezd meg: jegyzet: tej, majd feladat: bevásárlás”.")
        return None
    if not any(p["ok"] for p in plan["steps"]):
        return Reply(render(plan))
    alfred.plan_pending = plan
    alfred.store.audit("plan_offer", {"steps": len(plan["steps"])}, "plan")
    return Reply(render(plan), "question", data={"plan": [{"text": p["text"], "tool": p["name"], "ok": p["ok"]}
                                                          for p in plan["steps"]]})


def answer(alfred, text: str):
    """A függő tervre adott válasz. None → a terv elvetve, a szöveg új kérésként megy tovább."""
    from .core import Reply
    plan = alfred.plan_pending
    f = fold(text).strip(" .!?")
    try:
        from datetime import datetime
        old = alfred.clock() - datetime.fromisoformat(plan["created"]) > timedelta(minutes=TTL_MIN)
    except Exception:
        old = False
    if old:
        alfred.plan_pending = None
        return None
    m = re.match(r"^(?:hagyd ki|torold|vedd ki|ne csinald meg) (?:a |az )?(\d{1,2})\.?(?: lepest| lepes)?$", f)
    if m:
        k = int(m.group(1))
        ok = [i for i, p in enumerate(plan["steps"]) if p["ok"]]
        if not 1 <= k <= len(ok):
            return Reply(f"Nincs {k}. lépés a tervben.", "question")
        del plan["steps"][ok[k - 1]]
        if not any(p["ok"] for p in plan["steps"]):
            alfred.plan_pending = None
            return Reply("Nem maradt lépés – a tervet elvetettem.")
        return Reply(render(plan), "question")
    if f in _REJECT:
        alfred.plan_pending = None
        alfred.store.audit("plan_rejected", {}, "plan")
        return Reply("Rendben, a tervet elvetettem – nem csináltam semmit.")
    if f in _ACCEPT:
        alfred.plan_pending = None
        q = [p["text"] for p in plan["steps"] if p["ok"]]
        alfred.store.audit("plan_accepted", {"steps": len(q)}, "plan")
        alfred.plan_run = {"queue": q, "done": 0, "log": []}
        if plan.get("coord"):                                   # E5: több ügynökös terv – ügynökönkénti sor
            alfred.plan_run.update(coord=plan["coord"], agents=[p.get("agent", "") for p in plan["steps"] if p["ok"]])
        return run(alfred)
    alfred.plan_pending = None
    return None


def run(alfred, prefix: str = ""):
    """A terv következő lépései. Jóváhagyásnál / visszakérdezésnél megáll; plan_run őrzi az állapotot."""
    from .core import Reply, ApprovalNeeded
    pr = alfred.plan_run
    if not pr:
        return None
    log = pr["log"]
    agents = pr.get("agents") or []

    def who(i):
        return f"{_team(agents[i - 1])}: " if pr.get("coord") and 0 < i <= len(agents) else ""

    def note(i, name, ok):
        if pr.get("coord"):
            alfred.store.audit("coord_step", {"i": i, "agent": agents[i - 1] if 0 < i <= len(agents) else "",
                                              "tool": name, "ok": ok}, "coord")
    if prefix:
        log.append(f"{pr['done']}. {who(pr['done'])}" + (prefix.splitlines() or ["kész"])[0][:160])
        note(pr["done"], "", True)
    q = pr["queue"]
    while pr["done"] < len(q):
        step = q[pr["done"]]
        pr["done"] += 1
        i, n = pr["done"], len(q)
        route = None
        try:
            route = alfred.router.route(step)
            rep = alfred._dispatch(route, step, None)
        except ApprovalNeeded as e:
            rep = e.reply
        except Exception as e:
            log.append(f"{i}. {who(i)}{step}: hiba – {e}")
            note(i, getattr(route, "name", ""), False)
            continue
        if rep.kind == "approval" or alfred.pending:
            rep.text = f"Terv – {i}/{n}. lépés jóváhagyást kér.\n" + rep.text
            return rep
        if rep.kind == "question" or alfred.slot:
            alfred.slot = None
            alfred.plan_run = None
            rest = q[i:]
            msg = f"Terv – a {i}. lépéshez („{step}”) adat kell, itt megálltam:\n{rep.text}"
            if rest:
                msg += "\nHátralévő lépések: " + " · ".join(rest)
            return Reply("\n".join(log + [msg]) if log else msg)
        if pr.get("coord"):
            body = " ".join((rep.text or "kész").split())[:300]
            log.append(f"{i}. {who(i)}{body}")
            note(i, route.name, True)
        else:
            log.append(f"{i}. " + ((rep.text or "kész").splitlines() or ["kész"])[0][:160])
    alfred.plan_run = None
    alfred.store.audit("plan_done", {"steps": len(q)}, "plan")
    if pr.get("coord"):
        return Reply(f"Összefogva ({pr['coord']}):\n" + "\n".join(log))
    return Reply(f"Terv kész ({len(q)} lépés):\n" + "\n".join(log))


def after_approval(alfred, approved_reply, granted: bool):
    """A core jóváhagyás-kezelője hívja: igen → a terv folytatódik, nem → leáll."""
    pr = getattr(alfred, "plan_run", None)
    if not pr:
        return None
    if not granted:
        alfred.plan_run = None
        alfred.store.audit("plan_stopped", {"at": pr["done"]}, "plan")
        return None
    return run(alfred, prefix=approved_reply.text if approved_reply else "jóváhagyva")
