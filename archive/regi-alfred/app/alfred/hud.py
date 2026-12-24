"""HUD: események szöveges megjelenítése (a PWA ugyanezekre az eseményekre iratkozik majd fel)."""

RED, BOLD, RESET, DIM = "\033[1;37;41m", "\033[1m", "\033[0m", "\033[2m"
RING = ["◜", "◝", "◞", "◟"]


def render(ev: dict, color: bool = True):
    t, d = ev["topic"], ev["data"]
    r, b, z, dim = (RED, BOLD, RESET, DIM) if color else ("", "", "", "")
    if t == "banner.emergency_stop":
        return f"{r} ██ VÉSZLEÁLLÍTÁS ██ {d.get('reason', '')} {z}"
    if t == "banner.warn":
        return f"{b}⚠ BANNER{z} {d.get('why', '')}"
    if t == "rose.start":
        return f"{b}◉ ROSE{z} {RING[0]} kutatás indul: {d.get('query', '')}"
    if t == "rose.phase":
        return f"{b}◉ ROSE{z} {RING[1]} {d.get('phase', '')}" + (f" ({d['sources']} forrás)" if d.get("sources") else "")
    if t == "rose.done":
        return f"{b}◉ ROSE{z} {RING[2]} " + ("jelentés kész" if d.get("ok") else "nincs találat")
    if t == "oracle.network":
        return f"{dim}◎ ORACLE: " + ("online" if d.get("online") else "offline – helyi modell dolgozik") + z
    return None
