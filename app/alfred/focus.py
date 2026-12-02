"""Fókuszőr (W11, a Jarvis-videó mintájára – szigorúan bekapcsolható): CSAK a saját fókuszblokkod alatt, és CSAK
az általad zavarónak jelölt programoknál/oldalaknál szól, blokkonként és programonként egyszer, szelíden.
Az ablak címét csak összeveti a listával; nem tárolja, nem küldi sehová. Alapból KI (focus.guard = 0).
"""
from datetime import datetime


def _fold(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def active_focus_block(planner, now: datetime):
    if planner is None:
        return None
    try:
        items = planner.items(now.date(), 1)
    except Exception:
        return None
    hm = now.strftime("%H:%M")
    for it in items:
        if it.get("allday") or it.get("kind") == "reminder":
            continue
        if it["start"] <= hm < it["end"] and ("fokusz" in _fold(it["title"]) or "focus" in _fold(it["title"]) or it.get("kind") == "focus"):
            return it
    return None


def check(tb, settings_get, notifier, now: datetime, seen: set) -> str:
    """-> a jelzett program neve, vagy ''."""
    if settings_get("focus.guard") != "1":
        return ""
    blk = active_focus_block(getattr(tb, "planner", None), now)
    pc = getattr(tb, "pc", None)
    if blk is None or pc is None:
        return ""
    apps = [_fold(a).strip() for a in (settings_get("focus.apps") or "").split(",") if a.strip()]
    hay = _fold(pc.foreground_app() + " " + pc.foreground_title())
    hit = next((a for a in apps if a and a in hay), "")
    if not hit:
        return ""
    key = f"{blk['ref']}:{blk['day']}:{hit}"
    if key in seen:
        return ""
    seen.add(key)
    if notifier is not None:
        notifier.notify("normal", "jarvis", f"Fókuszidő: {blk['title']} (még {blk['end']}-ig)",
                        f"Most a(z) {hit} van előtérben. Csak szólok – a döntés a tiéd.", dedupe_key="focus:" + key)
    return hit
