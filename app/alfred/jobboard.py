"""7.1-C5 – Forge: ütemezés egy mondatból (job.from_sentence) és feladattábla (job.board).

- „minden reggel 7:30-kor nézd meg a híreket” → az időzítés-rész a Forge ütemezése, a többi az útválasztón át egy eszköz.
  Csak OLVASÓ eszköz ütemezhető (a Forge szabálya); a létrehozás jóváhagyással, előnézettel.
- Feladattábla négy sávval: Ütemezve / Fut / Jóváhagyásra vár / Kész (az utolsó 24 óra). Csak olvas, valós adatból.
"""
import re
from datetime import timedelta

from .forge import ForgeError, next_run, parse_sched

PERIOD = {"reggel": 7, "delelott": 10, "delben": 12, "delutan": 15, "este": 20, "ejjel": 22}
DAY_STEMS = ("hetfo", "kedd", "szerd", "csutortok", "pentek", "szombat", "vasarnap")
LANES = (("scheduled", "Ütemezve"), ("running", "Fut"), ("waiting", "Jóváhagyásra vár"), ("done", "Kész"))


def _fold(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def split_sentence(text: str) -> dict:
    """-> {"schedule": Forge-ütemezés szövege, "action": a teendő mondata}. ForgeError, ha nincs időzítés vagy teendő."""
    toks = str(text or "").split()
    keep, kind, day, hour, minute, period, every = [], "", None, None, 0, "", 0
    i = 0
    while i < len(toks):
        raw = toks[i]
        f = _fold(raw).strip(".,;:!?()„”\"")
        nxt = _fold(toks[i + 1]).strip(".,;:!?") if i + 1 < len(toks) else ""
        m = re.fullmatch(r"(\d{1,2})(?:[:.](\d{2}))?(?:-?(?:kor|ra|re|ig)|-?(?:as|es|os)|orakor|ora)?", f)
        if f == "minden":                        # „minden nap / reggel / hétfőn / órában” – a jelző maga nem teendő
            i += 1
            continue
        if f in ("naponta", "mindennap", "napi", "naponkent") or (f == "nap" and _fold(toks[i - 1]).strip(",") == "minden" if i else False):
            kind = kind or "daily"
            i += 1
            continue
        if f.startswith(("hetkoznap", "munkanap")):
            kind = "weekdays"
        elif f == "hetente" or f == "hetenkent":
            kind = kind or "weekly"
        elif f.startswith(DAY_STEMS):
            kind, day = "weekly", next(d for d in ("hetfo", "kedd", "szerda", "csutortok", "pentek", "szombat", "vasarnap") if f.startswith(d[:4]))
        elif re.fullmatch(r"(\d{1,2}\s*)?orankent", f) or (re.fullmatch(r"\d{1,2}", f) and nxt == "orankent"):
            every = int(re.match(r"\d+", f).group()) if re.match(r"\d+", f) else 1
            kind = "hourly"
            if nxt == "orankent":
                i += 1
        elif f.rstrip("i") in PERIOD or f.rstrip("enkent") in PERIOD or f in ("reggelente", "esténként", "estenkent"):
            period = next(p for p in PERIOD if f.startswith(p))
            kind = kind or "daily"
        elif m and kind != "" or m and (i + 1 < len(toks) and nxt.startswith(("kor", "orakor", "ora"))) or m and re.search(r"-?(kor|orakor)$", f):
            hour, minute = int(m.group(1)), int(m.group(2) or 0)
            if nxt in ("kor", "orakor", "ora", "orara"):
                i += 1
        elif f in ("ora", "orakor") and hour is not None:
            pass
        else:
            keep.append(raw)
        i += 1
    if not kind and hour is None:
        raise ForgeError("nem találok időzítést (pl. „minden reggel 7:30-kor”, „hétköznap 8-kor”, „hetente hétfőn 9-kor”, „óránként”)")
    if kind == "hourly":
        sched = f"{every} óránként" if every > 1 else "óránként"
    else:
        if hour is None:
            hour = PERIOD.get(period, 8)
        elif period in ("delutan", "este", "ejjel") and hour < 12:
            hour += 12
        at = f"{hour:02d}:{minute:02d}"
        if kind == "weekly":
            if not day:
                raise ForgeError("melyik napon? (pl. „hetente hétfőn 8-kor”)")
            sched = f"hetente {day} {at}"
        elif kind == "weekdays":
            sched = f"hétköznap {at}"
        else:
            sched = f"naponta {at}"
    action = " ".join(keep).strip(" ,.;:–-")
    action = re.sub(r"^(?:(?:es|és|akkor|kerlek|kérlek|forge)\b[, ]*)+", "", action, flags=re.I).strip(" ,.;:")
    if not action:
        raise ForgeError("mit csináljak ilyenkor? (pl. „minden reggel 7-kor: hírek”)")
    parse_sched(sched)            # ellenőrzés: a Forge is értse
    return {"schedule": sched, "action": action}


def job_name(action: str) -> str:
    s = " ".join(str(action or "").split())
    return (s[:1].upper() + s[1:])[:40] or "Feladat"


def board(forge, pending=None, now=None, limit=6) -> dict:
    """-> {"lanes": {scheduled|running|waiting|done: [..]}, "counts": {..}}"""
    now = now or forge.clock()
    lanes = {k: [] for k, _ in LANES}
    running = getattr(forge, "running", set())
    for j in forge.jobs():
        item = {"name": j["name"], "tool": j["tool"], "when": j["sched_text"], "next": j["next_run"][:16].replace("T", " "),
                "enabled": bool(j["enabled"])}
        if j["name"] in running:
            lanes["running"].append(item)
        elif j["enabled"]:
            lanes["scheduled"].append(item)
    if pending:
        first = (str(pending.get("summary") or "").strip().splitlines() or ["Jóváhagyásra váró művelet"])[0]
        lanes["waiting"].append({"name": first.replace("⚠ Jóváhagyás kell: ", "")[:80], "tool": pending.get("tool", "")})
    since = (now - timedelta(hours=24)).isoformat(timespec="seconds")
    for h in forge.history("", 30):
        if h["ts"] >= since:
            lanes["done"].append({"name": h.get("name") or "?", "ok": bool(h["ok"]), "at": h["ts"][11:16], "text": " ".join(h["text"].split())[:100]})
    counts = {k: len(v) for k, v in lanes.items()}
    return {"lanes": {k: v[:limit] for k, v in lanes.items()}, "counts": counts}


def board_text(b: dict) -> str:
    out = []
    for k, label in LANES:
        items = b["lanes"][k]
        out.append(f"{label} ({b['counts'][k]})")
        if not items:
            out.append("  –")
        for it in items:
            if k == "done":
                out.append(f"  {'✓' if it['ok'] else '✗'} {it['at']} {it['name']}")
            elif k == "waiting":
                out.append(f"  • {it['name']}")
            else:
                out.append(f"  • {it['name']} – {it['when']} · következő: {it['next']}")
    return "Feladattábla:\n" + "\n".join(out)


def add_tools(tb, forge):
    from .tools import Tool, ToolError

    def resolve(text):
        try:
            sp = split_sentence(text)
        except ForgeError as e:
            raise ToolError(str(e))
        route_fn = getattr(tb, "route_ref", None)
        if route_fn is None:
            raise ToolError("az útválasztó nincs bekötve")
        r = route_fn(sp["action"])
        if r is None or getattr(r, "kind", "") != "intent" or not getattr(r, "name", "") or r.name not in tb.tools:
            raise ToolError(f"nem tudom, melyik eszköz végezné ezt: „{sp['action']}” – fogalmazd meg úgy, ahogy egyszer kérnéd")
        if r.name.startswith(("job.", "forge.")):
            raise ToolError("ütemezést nem lehet ütemezni")
        try:
            args = forge.check_tool(r.name, dict(r.args or {}))
        except ForgeError as e:
            raise ToolError(str(e))
        return sp, r.name, args

    def prep(args):
        resolve(args.get("text", ""))          # jóváhagyás ELŐTT: érthetetlen vagy nem olvasó feladatra ne kérjen jóváhagyást
        return args

    def pv(text, **kw):
        try:
            sp, tool, a = resolve(text)
        except ToolError as e:
            return f"nem végezhető el: {e}"
        s = parse_sched(sp["schedule"])
        return (f"Új ütemezett feladat: „{job_name(sp['action'])}” – {s['text']}\n"
                f"Teendő: {sp['action']} → {tool} ({tb.get(tool).description})\n"
                f"Első futás: {next_run(s, forge.clock()):%Y-%m-%d %H:%M}. Csak olvas; az eredmény a Postaládába megy.")

    def t_from(text, **kw):
        sp, tool, a = resolve(text)
        import json
        name, base, n = job_name(sp["action"]), job_name(sp["action"]), 2
        while forge.db.execute("SELECT 1 FROM forge_jobs WHERE name=?", (name,)).fetchone():
            name, n = f"{base[:36]} {n}", n + 1
        try:
            r = forge.add(name, tool, sp["schedule"], json.dumps(a, ensure_ascii=False) if a else "")
        except ForgeError as e:
            raise ToolError(str(e))
        return {"text": f"Ütemezve: „{r['name']}” – {r['sched']} ({tool}). Első futás: {r['next']:%Y-%m-%d %H:%M}.\n"
                        "Feladattábla: mondd „feladattábla”."}

    def t_board():
        pend = getattr(tb, "pending_ref", lambda: None)()
        return {"text": board_text(board(forge, pend))}

    tb.add(Tool("job.from_sentence", "ismétlődő, csak olvasó feladat egy mondatból (text: „minden reggel 7:30-kor nézd meg a híreket”) – jóváhagyással",
                "write", {"text": (str, True)}, t_from, confirm=True, preview=pv, prepare=prep))
    tb.add(Tool("job.board", "feladattábla: Ütemezve / Fut / Jóváhagyásra vár / Kész (24 óra)", "read", {}, t_board))
