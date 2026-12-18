"""UI-80 F4: az ügynökrendszer a felületen (Gép › Ügynökök).

38 ügynök három kategóriában (7 fő, 21 al, 10 állandó; 8.06: +Mímir) – a lista a docs/terv/8.0-ui-ux-terv.md 6.2 JSON-jából (A1 = 37, D14).
Minden állapot VALÓS: a roster önellenőrzéséből (/api/team), a Forge ütemezett feladataiból, a nyomkövetésből (napló)
és a futó kérésből. Amit a háttér még nem ad (cél, lépésterv, haladás), az „nincs adat”; a 4 új figyelő „hamarosan”.
A szüneteltetés a meglévő, olvasás módban tiltott /api/w13/forge végponton megy (új POST végpont nincs).
"""
import json
from datetime import timedelta

AGENTS80 = [{'id': 'alfred',
  'name': 'Alfréd',
  'cat': 'fo',
  'lead': None,
  'role': 'Koordinátor · minden terület',
  'task': 'Útválasztás, beszélgetés és a jóváhagyó kapu. A Rád vár sort ő vezeti.'},
 {'id': 'friday',
  'name': 'Friday',
  'cat': 'fo',
  'lead': None,
  'role': 'Napirend · Ma',
  'task': 'Teendők, listák, napi terv, esti zárás és összefoglalók.'},
 {'id': 'chronos',
  'name': 'Chronos',
  'cat': 'al',
  'lead': 'Friday',
  'role': 'Naptár',
  'task': 'Naptár, emlékeztetők, időzítők, ütközésfigyelés.'},
 {'id': 'pepper',
  'name': 'Pepper',
  'cat': 'fo',
  'lead': None,
  'role': 'Kommunikáció · Beszélgetés',
  'task': 'Levelek olvasása és megfogalmazása. Küldés csak jóváhagyással.'},
 {'id': 'szerkeszto',
  'name': 'Veronica',
  'cat': 'al',
  'lead': 'Pepper',
  'role': 'Szövegek',
  'task': 'Átfogalmazás, rövidítés, emberibb magyar szöveg.'},
 {'id': 'shuri',
  'name': 'Shuri',
  'cat': 'al',
  'lead': 'Pepper',
  'role': 'Angol',
  'task': 'Üzleti angol: levél-ellenőrzés, fordítás, szókártyák.'},
 {'id': 'herald',
  'name': 'Herald',
  'cat': 'al',
  'lead': 'Pepper',
  'role': 'Hang',
  'task': 'Beszédátírás és felolvasás helyben (whisper, Piper).'},
 {'id': 'oracle',
  'name': 'Oracle',
  'cat': 'al',
  'lead': 'Pepper',
  'role': 'Külső AI-híd',
  'task': 'Claude, ChatGPT, Gemini – csak kérésre és jóváhagyással.'},
 {'id': 'athena',
  'name': 'Athena',
  'cat': 'fo',
  'lead': None,
  'role': 'Munka · folyamatok',
  'task': 'Összefogja a munkát: számlák, esedékesség, fájlrendezés, riportok, láncok.'},
 {'id': 'hawkeye',
  'name': 'Hawkeye',
  'cat': 'al',
  'lead': 'Athena',
  'role': 'Beszerzés',
  'task': 'Beszállítók, ajánlatkérés, megrendelés, visszaigazolás.'},
 {'id': 'kassza',
  'name': 'Gecko',
  'cat': 'al',
  'lead': 'Athena',
  'role': 'Pénz és számlák',
  'task': 'Számlasor, háromutas egyeztetés, kiadások. Csak helyben.'},
 {'id': 'zeus',
  'name': 'Zeus',
  'cat': 'al',
  'lead': 'Athena',
  'role': 'Ügyfelek és ajánlatok',
  'task': 'Ügyfelek, árlista, ajánlat; összeg és ÁFA kódból.'},
 {'id': 'stark',
  'name': 'Stark',
  'cat': 'al',
  'lead': 'Athena',
  'role': 'Iroda',
  'task': 'Word, Excel, PowerPoint, PDF – mindig új fájlba.'},
 {'id': 'docops',
  'name': 'DocOps',
  'cat': 'al',
  'lead': 'Athena',
  'role': 'Dokumentumfeldolgozás',
  'task': 'OCR, mezőkinyerés, összevetés, kitakarás.'},
 {'id': 'mimir',
  'name': 'Mímir',
  'cat': 'al',
  'lead': 'Dr. Strange',
  'role': 'Nagy tudástár',
  'task': 'Link, videó, weboldal, kép, jegyzet: elemzés, csoportosítás, visszakeresés.'},
 {'id': 'rocket',
  'name': 'Rocket',
  'cat': 'al',
  'lead': 'Athena',
  'role': 'Elemzések',
  'task': 'Költés, árelőzmény, ABC-elemzés, megtakarítás.'},
 {'id': 'spectre',
  'name': 'Spectre',
  'cat': 'al',
  'lead': 'Athena',
  'role': 'Szerződések',
  'task': 'ÁSZF-ellenőrzőlista; kiemel, nem ad jogi tanácsot.'},
 {'id': 'steve',
  'name': 'Steve',
  'cat': 'al',
  'lead': 'Athena',
  'role': 'Kódolás',
  'task': 'Python-szkript homokozóban; futtatás jóváhagyással.'},
 {'id': 'archivum',
  'name': 'Dr. Strange',
  'cat': 'fo',
  'lead': None,
  'role': 'Tudás · tudástár',
  'task': 'Jegyzetek, dokumentumok, emlékek és az egységes keresés.'},
 {'id': 'rose',
  'name': 'Rose',
  'cat': 'al',
  'lead': 'Dr. Strange',
  'role': 'Kutatás',
  'task': 'Offline (Kiwix) és online kutatás, jelentés forrásokkal.'},
 {'id': 'thor',
  'name': 'Thor',
  'cat': 'al',
  'lead': 'Dr. Strange',
  'role': 'Ötletek',
  'task': 'Ötletnapló címkékkel; ötletből teendő vagy tervvázlat; heti áttekintés csak kérésre.'},
 {'id': 'fury',
  'name': 'Fury',
  'cat': 'fo',
  'lead': None,
  'role': 'Életem · kapcsolatok',
  'task': 'Kapcsolatok, születésnapok, kit kéne felhívni, ajándékötletek.'},
 {'id': 'hercules',
  'name': 'Hercules',
  'cat': 'al',
  'lead': 'Fury',
  'role': 'Életmód',
  'task': 'Szokások sorozattal, napló, hangulat – csak helyben.'},
 {'id': 'jerome',
  'name': 'Jerome',
  'cat': 'al',
  'lead': 'Fury',
  'role': 'Zene',
  'task': 'Helyi zenefájlok hangulat szerint, saját rádiólista.'},
 {'id': 'banner',
  'name': 'Banner',
  'cat': 'fo',
  'lead': None,
  'role': 'Gép és biztonság',
  'task': 'Gép, modell, energia, mérés és a vészleállítás (STOP).'},
 {'id': 'hulk',
  'name': 'Hulk',
  'cat': 'al',
  'lead': 'Banner',
  'role': 'Karbantartás',
  'task': 'Mentés, diagnosztika; visszaállítás külön jóváhagyással.'},
 {'id': 'jarvis',
  'name': 'Jarvis',
  'cat': 'al',
  'lead': 'Banner',
  'role': 'PC-vezérlés',
  'task': 'Program és fájl megnyitása, hangerő, fényerő, képernyőkép.'},
 {'id': 'sentinel',
  'name': 'Sentinel',
  'cat': 'al',
  'lead': 'Banner',
  'role': 'Biztonság',
  'task': 'Titokkeresés, injekciószűrés, naplókeresés, homokozó.'},
 {'id': 'forge',
  'name': 'Forge',
  'cat': 'allando',
  'lead': None,
  'role': 'Ütemező',
  'task': 'Ő indítja a többi figyelőt a saját ütemükben. Csak olvasó eszközt futtathat.',
  'cadence': 'folyamatos',
  'writes': 'Postaláda, Figyelők oldal'},
 {'id': 'ultron',
  'name': 'Ultron',
  'cat': 'allando',
  'lead': 'Forge',
  'role': 'Háttérőr',
  'task': 'Felügyeli a háttérfeladatokat, hibánál egyszer újrafuttat, ment, frissítést letölt.',
  'cadence': '30 perc',
  'writes': 'Háttérmunkák csempe'},
 {'id': 'quicksilver',
  'name': 'Quicksilver',
  'cat': 'allando',
  'lead': 'Forge',
  'role': 'Levélfigyelő',
  'task': 'Új leveleket keres (IMAP), és fontos, sürgős vagy tájékoztató címkét ad nekik.',
  'cadence': '30 perc',
  'writes': 'Levelezés, Rád vár',
  'new': True},
 {'id': 'storm',
  'name': 'Storm',
  'cat': 'allando',
  'lead': 'Forge',
  'role': 'Időjárás-figyelő',
  'task': 'Most és 7 nap, levegő és pollen, saját küszöbös figyelmeztetés (Open-Meteo).',
  'cadence': '30 perc',
  'writes': 'Időjárás csempe'},
 {'id': 'falcon',
  'name': 'Falcon',
  'cat': 'allando',
  'lead': 'Forge',
  'role': 'Árfolyamfigyelő',
  'task': 'MNB és EKB árfolyam, figyelt devizák, 30 napos trend. Az MNB naponta egyszer frissít.',
  'cadence': '30 perc',
  'writes': 'Árfolyam csempe',
  'new': True},
 {'id': 'sherlock',
  'name': 'Vision',
  'cat': 'allando',
  'lead': 'Forge',
  'role': 'Hírfigyelő',
  'task': 'A 25 portál RSS-e, top 50 hír, összevonás, követett témák, hírtérkép.',
  'cadence': '30 perc',
  'writes': 'Hírek, Hírtérkép-mini'},
 {'id': 'atlas',
  'name': 'Atlas',
  'cat': 'allando',
  'lead': 'Forge',
  'role': 'Trendfigyelő',
  'task': 'A követett témák említései a friss hírekben, Vision után fut.',
  'cadence': '30 perc',
  'writes': 'Trendek, heti összegzés'},
 {'id': 'scout',
  'name': 'Scout',
  'cat': 'allando',
  'lead': 'Forge',
  'role': 'Weboldal-figyelő',
  'task': 'A megadott oldalak változását figyeli. Csak https, külön böngészőprofil.',
  'cadence': '30 perc',
  'writes': 'Postaláda'},
 {'id': 'wong',
  'name': 'Wong',
  'cat': 'allando',
  'lead': 'Forge',
  'role': 'Naptár-szinkron',
  'task': 'iCal, CalDAV, Todoist és Trello beolvasása; az ütközést jelzi.',
  'cadence': '30 perc',
  'writes': 'Naptár, Teendők',
  'new': True},
 {'id': 'antman',
  'name': 'Ant-Man',
  'cat': 'allando',
  'lead': 'Forge',
  'role': 'Beérkező-figyelő',
  'task': 'A figyelt mappát és a levélmellékleteket nézi, az új számlát Geckóhoz adja.',
  'cadence': '30 perc',
  'writes': 'Számlasor, Rád vár',
  'new': True}]

CATS = {"fo": "Fő ügynökök", "al": "Al-ügynökök", "allando": "Állandó ügynökök"}
LOG_N = 6


def _safe(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


def _log(a, hours=24):
    """Ügynökönként az utolsó LOG_N eszközhívás és a 24 órás darabszám – a nyomkövetésből (csak olvas)."""
    from .roster import owner_of
    since = (a.clock() - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%S")
    rows = _safe(lambda: a.store.db.execute(
        "SELECT ts, tools, ok FROM traces WHERE ts>=? ORDER BY ts DESC, id DESC LIMIT 3000", (since,)).fetchall(), []) or []
    log, cnt = {}, {}
    for r in rows:
        try:
            tools = json.loads(r["tools"] or "[]")
        except (ValueError, TypeError):
            tools = []
        for t in tools:
            name = (t.get("tool") or t.get("name") or "") if isinstance(t, dict) else str(t)
            if not name:
                continue
            ag = owner_of(name)
            cnt[ag] = cnt.get(ag, 0) + 1
            ok = t.get("ok", r["ok"]) if isinstance(t, dict) else r["ok"]
            if len(log.setdefault(ag, [])) < LOG_N:
                log[ag].append({"ts": r["ts"], "tool": name, "ok": bool(ok)})
    return log, cnt


def _now(a):
    """Ki dolgozik épp: a futó kérés eszközének gazdája, illetve Alfréd a jóváhagyásnál."""
    from .roster import owner_of
    out = {}
    act = a.activity if getattr(a, "busy", False) else None
    if act:
        who = owner_of(act.get("tool") or "") if act.get("tool") else "alfred"
        out[who] = {"title": "Kérés feldolgozása" + (f" – {act['tool']}" if act.get("tool") else ""),
                    "since": (act.get("started") or "")[11:16]}
    if getattr(a, "pending", None):
        out.setdefault("alfred", {"title": "Jóváhagyásra vár", "since": ""})
    return out


def _standing(aid, a, jobs, sget):
    """Állandó ügynök: valós utolsó/következő futás és ütem; ami nincs, az None (a felület „nincs adat”-ot ír)."""
    tb = a.toolbox
    last = max((j["last_run"] for j in jobs if j.get("last_run")), default=None)
    nxt = min((j["next_run"] for j in jobs if j.get("enabled") and j.get("next_run")), default=None)
    sched = ", ".join(sorted({j["sched_text"] for j in jobs if j.get("sched_text")})) or None
    on = None
    if aid == "forge":
        fg = getattr(tb, "forge", None)
        on = fg is not None and sget("forge.enabled") != "0"
        sched = "folyamatos" if on else None
    elif aid == "ultron":
        on = getattr(tb, "ultron", None) is not None and sget("ultron.enabled") != "0"
    elif aid == "sherlock":
        ns = _safe(lambda: tb.news.status(), None)
        if ns:
            on = bool(ns.get("following"))
            last = ns.get("last_refresh") or last
            sched = f"{ns['interval_min']} perc" if on else sched
    elif aid in ("quicksilver", "falcon", "wong", "antman"):          # E3: a figyelő saját ütemezője (watch90)
        ws = _safe(lambda: tb.watch.status(aid), None)
        if ws:
            last, nxt, sched = ws["last"] or last, ws["next"] or nxt, f"{ws['interval']} perc"
            on = ws["state"] in ("ok", "error")
    elif aid == "scout":
        ws = _safe(lambda: tb.scout.watches(), []) or []
        last = max([w["checked"] for w in ws if w.get("checked")] + ([last] if last else []), default=None)
    return {"last": last, "next": nxt, "sched": sched, "on": on}


WATCH = ("fresh", "stale", "error", "paused", "soon", "nodata")


def watchers(a) -> list:
    """A 10 állandó ügynök (Figyelők csempe) állapota a valós ütemezésből – kitalált frissesség nincs.
    fresh: van utolsó futás, és nem maradt le esedékes futás; stale: a következő futás több mint 10 perce elmaradt;
    error: a legutóbbi futás hibás; paused: ki van kapcsolva / minden feladata szünetel; soon: a 9.x-ben készül; nodata: nincs mit mérni."""
    from .roster import owner_of
    from .tiles80 import FUTURE
    tb = a.toolbox
    sget = getattr(a, "_sget", lambda k: "")
    fg = getattr(tb, "forge", None)
    jobs = (_safe(lambda: fg.jobs(), []) or []) if fg is not None else []
    now = a.clock().isoformat(timespec="seconds")
    late = (a.clock() - timedelta(minutes=10)).isoformat(timespec="seconds")
    out = []
    for e in AGENTS80:
        if e["cat"] != "allando":
            continue
        aid = e["id"]
        x = {"id": aid, "name": e["name"], "role": e["role"], "last": None, "next": None}
        if aid in FUTURE:
            x["state"] = "soon"
            out.append(x)
            continue
        mine = list(jobs) if aid == "forge" else [j for j in jobs if owner_of(j.get("tool") or "") == aid]
        st = _standing(aid, a, mine, sget)
        x.update(last=st["last"], next=st["next"])
        ws = _safe(lambda: tb.watch.status(aid), None) if aid in ("quicksilver", "falcon", "wong", "antman") else None
        if ws is not None:
            x["reason"] = ws["reason"]
            if ws["state"] in ("limited", "paused"):
                x["state"] = "paused"
            elif ws["state"] == "error":
                x["state"] = "error"
            elif not ws["last"]:
                x["state"] = "nodata"
            else:
                x["state"] = "stale" if (ws["next"] and ws["next"] < late) else "fresh"
            out.append(x)
            continue
        if st["on"] is False or (mine and not any(j.get("enabled") for j in mine)):
            x["state"] = "paused"
        elif any(j.get("enabled") and j.get("last_run") and j.get("last_ok") == 0 for j in mine):
            x["state"] = "error"
        elif st["next"] and st["next"] < late:
            x["state"] = "stale"
        elif st["last"] and st["last"] <= now:
            x["state"] = "fresh"
        else:
            x["state"] = "nodata"
        out.append(x)
    return out


def state(app) -> dict:
    """A Gép › Ügynökök oldal adatai (GET /api/agents80, csak olvas)."""
    from .roster import owner_of
    from .tiles80 import FUTURE, SOON
    a = app.alfred
    tb = a.toolbox
    sget = getattr(a, "_sget", lambda k: "")
    tiles = {t["id"]: t for t in (_safe(lambda: app.team().tiles(), []) or [])}
    fg = getattr(tb, "forge", None)
    jobs = (_safe(lambda: fg.jobs(), []) or []) if fg is not None else []
    log, cnt = _log(a)
    now = _now(a)
    reg = set(getattr(getattr(a, "registry", None), "agents", {}) or {})
    from .roster import BY_ID
    keep = ("name", "tool", "sched_text", "enabled", "next_run", "last_run", "last_ok")
    out = []
    for e in AGENTS80:
        aid = e["id"]
        d = dict(e)
        mine = [j for j in jobs if owner_of(j.get("tool") or "") == aid] if aid != "forge" else list(jobs)
        d["jobs"] = [{k: j.get(k) for k in keep} for j in mine][:8]
        if aid in FUTURE:
            d.update(state="soon", reason=SOON, line="")
        elif aid in tiles:
            t = tiles[aid]
            d.update(state=t.get("state", "error"), reason=t.get("reason", ""), line=t.get("line", ""),
                     tools=t.get("tools", 0))
        else:
            d.update(state="error", reason="nincs a rosterben", line="")
        d["log"] = log.get(aid, [])
        d["n24"] = cnt.get(aid, 0)
        d["now"] = now.get(aid)
        ag = BY_ID.get(aid)
        rt = ag.runtime if ag else ""
        d["detail"] = aid if (aid in reg or aid == "alfred") else (rt if rt in reg and rt not in BY_ID else "")
        if e["cat"] == "allando":
            d["standing"] = _standing(aid, a, mine, sget) if aid not in FUTURE else {"last": None, "next": None, "sched": None, "on": None}
        out.append(d)
    by = {}
    for d in out:
        by[d["state"]] = by.get(d["state"], 0) + 1
    return {"agents": out, "counts": {c: sum(1 for d in out if d["cat"] == c) for c in CATS}, "states": by,
            "read_only": bool(_safe(lambda: a.read_only(), False))}


AG80_CSS = r'''
/* UI-80 F4: Gép › Ügynökök */
.ag80-wrap{max-width:1180px}
.ag80-top{display:flex;gap:16px;align-items:flex-end;justify-content:space-between;flex-wrap:wrap;margin-bottom:8px}
.ag80-top h2{margin:0}
.ag80-top p{margin:4px 0 0}
.ag80-q{min-height:44px;padding:0 14px;border-radius:var(--r-s);border:1px solid var(--line);background:var(--surf);color:var(--ink);font:inherit;flex:0 1 320px;min-width:0;width:100%;box-sizing:border-box}
.ag80-note{margin:0 0 12px;font-size:var(--fs-s)}
#ag80-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(300px,100%),1fr));gap:12px;align-items:start}
.ag80-grp{grid-column:1/-1;margin:10px 0 0;font-size:var(--fs-xs);color:var(--dim);text-transform:uppercase;letter-spacing:.06em;font-weight:700}
.ag80-card{background:var(--surf);border:1px solid var(--line);border-radius:var(--r);padding:4px 4px 12px;min-width:0}
.ag80-card.open{grid-column:1/-1}
.ag80-head{all:unset;box-sizing:border-box;display:flex;align-items:center;gap:12px;width:100%;padding:10px;border-radius:var(--r-s);cursor:pointer;min-height:44px;color:var(--ink)}
.ag80-head:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
@media (hover:hover){.ag80-head:hover{background:var(--surf2)}}
.ag80-av{width:40px;height:40px;border-radius:12px;display:grid;place-items:center;background:var(--acc-soft);color:var(--acc-ink);flex:none}
.ag80-nm{display:flex;flex-direction:column;min-width:0;flex:1}
.ag80-nm b{font-size:var(--fs-m)}
.ag80-nm .dim{font-size:var(--fs-s)}
.ag80-car{color:var(--dim);flex:none}
.ag80-st{display:inline-flex;align-items:center;gap:6px;font-size:11px;font-weight:700;letter-spacing:.05em;padding:3px 9px;border-radius:999px;background:var(--surf2);color:var(--ink);white-space:nowrap;flex:none}
.ag80-st::before{content:'';width:8px;height:8px;border-radius:50%;background:var(--dim)}
.ag80-st.ok::before{background:var(--ok)}
.ag80-st.warn::before,.ag80-st.crit::before{background:var(--warn)}
.ag80-st.crit{outline:1px solid var(--warn)}
.ag80-line{margin:0 10px;color:var(--dim);font-size:var(--fs-s)}
.ag80-now{display:inline-block;margin-right:6px;color:var(--ink);font-weight:600}
.ag80-body{padding:6px 10px 0;border-top:1px solid var(--line);margin-top:10px}
.ag80-body h4{margin:14px 0 4px;font-size:var(--fs-s)}
.ag80-dl{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(220px,100%),1fr));gap:10px 16px;margin:10px 0 0}
.ag80-f dt{font-size:var(--fs-xs);color:var(--dim);text-transform:uppercase;letter-spacing:.05em}
.ag80-f dd{margin:2px 0 0;overflow-wrap:anywhere}
.ag80-f.na dd{color:var(--dim)}
.ag80-log,.ag80-jobs{list-style:none;padding:0;margin:4px 0 0;display:flex;flex-direction:column;gap:4px}
.ag80-log li{display:flex;gap:10px;align-items:baseline;font-size:var(--fs-s);flex-wrap:wrap}
.ag80-log code{overflow-wrap:anywhere}
.ag80-log .bad{color:var(--warn);font-weight:600}
.ag80-jobs li{display:flex;gap:8px;align-items:center;justify-content:space-between;flex-wrap:wrap;font-size:var(--fs-s)}
.ag80-acts{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:12px}
.ag80-acts .dim{font-size:var(--fs-s)}
'''

AG80_JS = r'''
/* ---------- UI-80 F4: ügynökrendszer (Gép › Ügynökök) ---------- */
const AG80={d:null,q:'',open:new Set(),busy:false,err:'',at:0,focus:null};
if(!N80.cat)N80.cat='fo';
const AG80ST={ok:['KÉSZ','ok'],limited:['KORLÁTOZVA','warn'],error:['HIBA','crit'],sleeping:['ALSZIK','sleep'],soon:['HAMAROSAN','soon']};
const AG80CAT={fo:'Fő ügynökök',al:'Al-ügynökök',allando:'Állandó ügynökök'};
async function ag80Load(){if(AG80.busy)return;AG80.busy=true;
 try{AG80.d=await xapi('/api/agents80');AG80.err=''}catch(e){AG80.err=e.message}finally{AG80.busy=false;AG80.at=Date.now()}
 if(view==='agents'&&!agentSel)ag80List()}
const ag80T=s=>s?String(s).replace('T',' ').slice(0,16):'';
function ag80Chip(st){const x=AG80ST[st]||[String(st||'?').toUpperCase(),''];return h('span',{class:'ag80-st '+x[1]},x[0])}
function ag80F(k,v,na){const e=v===null||v===undefined||v==='';return h('div',{class:'ag80-f'+(e?' na':'')},h('dt',{},k),h('dd',{},e?(na||'nincs adat'):v))}
function ag80Body(a,bid){const ro=AG80.d&&AG80.d.read_only,L=[];
 L.push(h('dl',{class:'ag80-dl'},ag80F('Feladatkör',a.task),ag80F('Cél',a.now?a.now.title+(a.now.since?' · '+a.now.since+' óta':''):null,'most nincs futó kérése'),
  ag80F('Lépésekre bontott terv',null,'nincs adat – a háttér még nem ad lépéstervet'),ag80F('Haladás',null,'nincs adat'),
  a.lead?ag80F('Vezető',a.lead):null,a.tools!==undefined?ag80F('Eszközök',a.tools+' / 15'):null));
 if(a.standing){const s=a.standing;
  L.push(h('h4',{},'Állandó működés'),h('dl',{class:'ag80-dl'},ag80F('Ütem (terv)',a.cadence),ag80F('Valós ütem',s.sched),
   ag80F('Utolsó frissítés',ag80T(s.last)),ag80F('Következő',ag80T(s.next)),ag80F('Hová ír',a.writes),
   ag80F('Akkun',null,'60 perc a terv szerint – a háttér még nem lassít'),s.on===null?null:ag80F('Bekapcsolva',s.on?'igen':'nem')))}
 L.push(h('h4',{},'Napló · 24 óra'+(a.n24?' · '+a.n24+' művelet':'')),
  a.log.length?h('ul',{class:'ag80-log'},a.log.map(x=>h('li',{},h('time',{datetime:x.ts},x.ts.slice(11,16)),h('code',{},x.tool),h('span',{class:x.ok?'dim':'bad'},x.ok?'rendben':'hiba')))):
   h('p',{class:'dim'},'Az elmúlt 24 órában nem dolgozott.'));
 if(a.jobs.length)L.push(h('h4',{},'Ütemezett munkák'),h('ul',{class:'ag80-jobs'},a.jobs.map(j=>h('li',{},
  h('span',{},j.name+(j.sched_text?' · '+j.sched_text:'')+(j.enabled?'':' · SZÜNETEL')),
  h('button',{class:'btn ghost',disabled:!!ro,title:ro?'Csak olvasás mód':null,onclick:()=>ag80Job(j.name,j.enabled?'pause':'resume')},j.enabled?'Szünet':'Folytatás')))));
 const acts=[];
 if(!a.jobs.length&&a.state!=='soon')acts.push(h('button',{class:'btn ghost',disabled:true,'aria-describedby':'ag80-np-'+a.id},'Szünet'),
  h('span',{class:'dim',id:'ag80-np-'+a.id},'Nincs ütemezett munkája. Futó kérést a STOP állít le.'));
 if(a.detail)acts.push(h('button',{class:'btn',onclick:()=>go('agents',a.detail)},'Eszközök és profil'));
 return h('div',{class:'ag80-body',id:bid},L.filter(Boolean),acts.length?h('div',{class:'ag80-acts'},acts):null)}
async function ag80Job(name,action){try{await xapi('/api/w13/forge',{action:action,name:name});toast(action==='pause'?'Szüneteltetve: '+name:'Folytatva: '+name,'')}
 catch(e){toast(e.status===409?'Csak olvasás mód: tiltott':e.message,'warn')}ag80Load()}
function ag80Card(a){const op=AG80.open.has(a.id),bid='ag80-b-'+a.id,hid='ag80h-'+a.id;
 const head=h('button',{class:'ag80-head',id:hid,'aria-expanded':String(op),'aria-controls':bid,
   onclick:()=>{if(op)AG80.open.delete(a.id);else AG80.open.add(a.id);AG80.focus=hid;ag80List()}},
  h('span',{class:'ag80-av'},ico80('ag-'+a.id,24)),
  h('span',{class:'ag80-nm'},h('b',{},a.name),h('span',{class:'dim'},a.role)),ag80Chip(a.state),
  h('span',{class:'ag80-car','aria-hidden':'true'},op?'▴':'▾'));
 const why=a.state==='ok'?(a.line||''):(a.reason||a.line||'');
 return h('article',{class:'ag80-card'+(op?' open':''),'data-agent':a.id,'data-state':a.state},head,
  h('p',{class:'ag80-line'},a.now?h('span',{class:'ag80-now'},'Most: '+a.now.title):null,why),op?ag80Body(a,bid):null)}
function ag80List(){const box=$('ag80-list');if(!box)return;const D8=AG80.d;
 if(!D8){box.replaceChildren(h('p',{class:'dim'},AG80.err?'Az ügynökök nem tölthetők be: '+AG80.err:'Ügynökök betöltése…'));return}
 const q=n80N(AG80.q||'').trim(),A=D8.agents;
 const L=A.filter(a=>q?n80N(a.name+' '+a.role+' '+a.task+' '+(a.lead||'')).includes(q):a.cat===N80.cat);
 const st=D8.states||{},c=D8.counts||{};
 $('ag80-h').textContent=q?'Keresés az ügynökök között':AG80CAT[N80.cat]||'Ügynökök';
 $('ag80-sum').textContent=A.length+' ügynök: '+(c.fo||0)+' fő · '+(c.al||0)+' al · '+(c.allando||0)+' állandó — '+
  [['ok','kész'],['limited','korlátozva'],['error','hiba'],['sleeping','alszik'],['soon','hamarosan']].filter(x=>st[x[0]]).map(x=>st[x[0]]+' '+x[1]).join(' · ');
 const out=[];
 if(!q&&N80.cat==='al'){for(const f of A.filter(x=>x.cat==='fo')){const g=L.filter(x=>x.lead===f.name);if(g.length)out.push(h('h3',{class:'ag80-grp'},f.name+' csapata'),...g.map(ag80Card))}}
 else out.push(...L.map(ag80Card));
 box.replaceChildren(...(out.length?out:[h('p',{class:'dim'},'Nincs találat.')]));
 if(AG80.focus){const f=$(AG80.focus);if(f)f.focus();AG80.focus=null}}
function ag80Draw(){if(agentSel)return renderAgents();const v=$('v-agents');if(!v)return;$('title').textContent='Ügynökök';
 if(!$('ag80-list')){const q=h('input',{type:'search',class:'ag80-q',value:AG80.q,placeholder:'Keresés az ügynökök között','aria-label':'Keresés az ügynökök között',
   oninput:()=>{AG80.q=q.value;ag80List()}});
  v.replaceChildren(h('div',{class:'ag80-wrap'},h('div',{class:'ag80-top'},h('div',{},h('h2',{id:'ag80-h'},'Ügynökök'),h('p',{class:'dim',id:'ag80-sum'},'')),q),
   h('p',{class:'dim ag80-note'},'Az állapot valós: önellenőrzésből, az ütemezőből és a naplóból. Amit a háttér még nem ad, ott „nincs adat” áll.'),
   h('div',{id:'ag80-list'})))}
 ag80List();if(!AG80.d||Date.now()-AG80.at>10000)ag80Load()}
RENDER.agents=ag80Draw;
'''
