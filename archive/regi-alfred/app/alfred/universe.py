"""Univerzum (ex Agy nézet, A32): 3D tudástérkép adatai – csak VALÓS adat, modell nélkül.

- Csoportok: Teendők, Jegyzetek, Dokumentumok, Naptár, Ügyfelek, Számlák, Memória, Kimenet (csak a nem üresek).
- Kapcsolatok (élek): valós összefüggés: ügyfél–ajánlat, ügyfél–számla (azonos partner/adószám), és közös RITKA kulcsszó
  (≥ 5 betű, 2–8 elemben fordul elő) – elemenként legfeljebb 3.
- Üdvözlés: a napszak/nap szerinti köszöntés, „legutóbb itt jártál”, kódból írt összefoglaló, „Következik” lista.
- Statisztika (Kezdőlap-panel): darabszámok, heti változás, napi frissítések (30 nap), csoportonként, legtöbb kapcsolat.
A felület a szövegeket textContent-tel teszi ki (külső tartalom sosem innerHTML).
"""
import os
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta

GROUPS = [  # azonosító, felirat, ügynök (szín a rosterből)
    ("tasks", "Teendők", "friday"), ("notes", "Jegyzetek", "jegyzet"), ("docs", "Dokumentumok", "pepper"),
    ("events", "Naptár", "chronos"), ("clients", "Ügyfelek", "zeus"), ("invoices", "Számlák", "athena"),
    ("memory", "Memória", "alfred"), ("outputs", "Kimenet", "stark"), ("procurement", "Beszerzés", "hawkeye"),
    # 3.22: az Alfréd saját, VALÓS szerkezete és előzményei – üres adatbázisnál is van mit mutatni
    ("talks", "Beszélgetések", "alfred"), ("agents", "Ügynökök", "alfred"), ("skills", "Képességek", "alfred"),
    ("news", "Hírek", "sherlock"), ("world", "Világ", "sherlock")]
KIND_LABEL = {"task": "Teendő", "note": "Jegyzet", "doc": "Dokumentum", "event": "Esemény", "reminder": "Emlékeztető",
              "client": "Ügyfél", "quote": "Ajánlat", "invoice": "Számla", "memory": "Memória", "output": "Kimeneti fájl",
              "talk": "Beszélgetés", "agent": "Ügynök", "skill": "Képesség", "news": "Hír", "world": "Világesemény"}
OPEN_VIEW = {"task": "tasks", "note": "notes", "doc": "notes", "event": "tasks", "reminder": "tasks", "client": "agents",
             "quote": "agents", "invoice": "agents", "memory": "settings", "output": "agents", "talk": "chat",
             "agent": "team", "skill": "agents", "news": "news", "world": "world"}
ST_HU = {"open": "nyitott", "done": "kész", "cancelled": "elvetve", "failed": "sikertelen", "running": "folyamatban",
         "waiting": "vár"}
DAY_ACC = ["hétfőt", "keddet", "szerdát", "csütörtököt", "pénteket", "szombatot", "vasárnapot"]
MON = ["jan.", "febr.", "márc.", "ápr.", "máj.", "jún.", "júl.", "aug.", "szept.", "okt.", "nov.", "dec."]
STOP = set("""ahogy akkor amely amikor annak arról ebben egyik ellen előtt erről ezért félév hogyan holnap között legyen
lesznek másik meglévő mellett miatt minden mindig nagyon nélkül olyan szerint talán tegnap utána valami vagyok vannak
viszont abban azért amint utolsó második harmadik kérlek""".split())
MAX_ITEMS = 1500


def _fold(s: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(c) != "Mn")


def _words(s: str) -> set:
    return {w for w in re.findall(r"[a-z]{5,}", _fold(s)) if w not in STOP}


def _d(s) -> str:
    return str(s or "")[:19].replace(" ", "T")


def _hu_date(iso: str) -> str:
    try:
        d = datetime.fromisoformat(iso[:10])
        return f"{MON[d.month - 1]} {d.day}."
    except ValueError:
        return iso[:10]


class Universe:
    def __init__(self, alfred, clock=None):
        self.a = alfred
        self.clock = clock or alfred.clock

    # ------------------------------------------------------------ elemek
    def _safe(self, fn, default):
        try:
            return fn()
        except Exception:
            return default

    def items(self) -> list:
        a, st, tb = self.a, self.a.store, self.a.toolbox
        now = self.clock()
        out = []
        for t in self._safe(lambda: st.list_tasks(), []):
            if t.get("agent"):
                continue
            out.append({"ref": f"task:{t['id']}", "g": "tasks", "kind": "task", "title": t["title"],
                        "upd": _d(t.get("updated") or t.get("created")), "done": t["status"] in ("done", "cancelled", "failed"),
                        "due": str(t.get("due") or "")[:10]})
        for n in self._safe(lambda: st.list_notes(400), []):
            first = (str(n["text"]).strip().splitlines() or [""])[0]
            out.append({"ref": f"note:{n['id']}", "g": "notes", "kind": "note", "title": first[:80] or "(üres jegyzet)",
                        "upd": _d(n.get("created")), "text": n["text"]})
        for d in self._safe(lambda: tb.docs.list(), [])[:300]:
            out.append({"ref": f"doc:{d['name']}", "g": "docs", "kind": "doc", "title": d["name"], "upd": _d(d.get("mtime"))})
        lo, hi = now - timedelta(days=30), now + timedelta(days=60)
        for e in self._safe(lambda: st.list_events(lo, hi), []):
            out.append({"ref": f"event:{e['id']}", "g": "events", "kind": e.get("kind") or "event", "title": e["title"],
                        "upd": _d(e.get("created") or e["due"]), "when": _d(e["due"])})
        cl = getattr(tb, "clients", None)
        for c in self._safe(lambda: cl.list(), []) if cl else []:
            out.append({"ref": f"client:{c['id']}", "g": "clients", "kind": "client", "title": c["name"],
                        "upd": _d(c.get("updated") or c.get("created")), "tax": c.get("tax_id") or ""})
        for q in self._safe(lambda: cl.quotes(), []) if cl else []:
            out.append({"ref": f"quote:{q['id']}", "g": "clients", "kind": "quote", "title": f"Ajánlat {q['number']}",
                        "upd": _d(q.get("created")), "client": q.get("client_id")})
        fi = getattr(tb, "finance", None)
        for i in self._safe(lambda: fi.invoices(), []) if fi else []:
            out.append({"ref": f"invoice:{i['id']}", "g": "invoices", "kind": "invoice",
                        "title": f"Számla: {(i.get('partner') or '?')} {(i.get('number') or '')}".strip(),
                        "upd": _d(i.get("created")), "tax": i.get("tax_id") or "", "due": str(i.get("due") or "")[:10],
                        "open": i.get("status") == "nyitott"})
        pr = getattr(tb, "procurement", None)                   # W11: Hawkeye – beszállítók és rendelések (valós kapcsolattal)
        for sp in self._safe(lambda: pr.suppliers(), []) if pr else []:
            out.append({"ref": f"supplier:{sp['id']}", "g": "procurement", "kind": "supplier", "title": sp["name"],
                        "upd": _d(sp.get("created")), "tax": sp.get("tax_id") or ""})
        for o in self._safe(lambda: pr.orders("mind"), [])[:300] if pr else []:
            out.append({"ref": f"order:{o['id']}", "g": "procurement", "kind": "order",
                        "title": f"{o['number']} – {o['supplier']}" + (" (KÉSIK)" if o["late"] else ""),
                        "upd": _d(o.get("created")), "supplier": o.get("supplier_id"), "due": o.get("due") or "",
                        "text": " ".join(i["name"] for i in o["items"][:6])})
        nbk = getattr(tb, "notebooks", None)
        for nb in self._safe(lambda: nbk.list(), []) if nbk else []:
            out.append({"ref": f"nb:{nb['id']}", "g": "docs", "kind": "notebook", "title": f"Forrásfüzet: {nb['name']}", "upd": ""})
        mem = self._memory()
        for m in self._safe(lambda: mem.listing(status="approved"), []) if mem else []:
            out.append({"ref": f"memory:{m['id']}", "g": "memory", "kind": "memory", "title": str(m["text"])[:80],
                        "upd": _d(m.get("updated") or m.get("created")), "text": m["text"]})
        oo = getattr(tb, "office_out", None)
        if oo is not None and os.path.isdir(oo.root):
            for n in sorted(os.listdir(oo.root))[:300]:
                p = os.path.join(oo.root, n)
                if os.path.isfile(p) and not n.startswith("."):
                    out.append({"ref": f"output:{n}", "g": "outputs", "kind": "output", "title": n,
                                "upd": datetime.fromtimestamp(os.path.getmtime(p)).strftime("%Y-%m-%dT%H:%M:%S")})
        out = out[:MAX_ITEMS - 500]
        # ---- az Alfréd saját szerkezete és előzményei (valós adat, a csoport neve megmondja, mi az)
        for t in self._safe(lambda: st.traces(200), []):
            if str(t.get("text", "")).strip():
                out.append({"ref": f"talk:{t['id']}", "g": "talks", "kind": "talk", "title": str(t["text"])[:90],
                            "upd": _d(t["ts"]), "tools": [x.get("tool") for x in self._safe(lambda: __import__("json").loads(t["tools"]), [])
                                                          if isinstance(x, dict)], "name": t.get("name") or ""})
        from .roster import ROSTER, TOOL_OWNER
        busy = set()
        ins = getattr(tb, "insights", None)
        if ins is not None:                                     # W11: „keringő ügynökök” – aki az utolsó 2 órában dolgozott
            busy = {x["agent"] for x in self._safe(lambda: ins.activity(2)["agents"], [])}
        for ag in ROSTER:
            out.append({"ref": f"agent:{ag.id}", "g": "agents", "kind": "agent", "title": f"{ag.team} – {ag.func}",
                        "upd": "", "role": ag.role, "active": ag.active, "busy": ag.id in busy})
        for name in sorted(getattr(tb, "tools", {})):
            tool = tb.tools[name]
            out.append({"ref": f"skill:{name}", "g": "skills", "kind": "skill", "title": f"{name} – {tool.description}"[:90],
                        "upd": "", "owner": TOOL_OWNER.get(name, "alfred")})
        news = getattr(tb, "news", None)
        for i, n in enumerate(self._safe(lambda: news.top(60), []) if news else []):
            out.append({"ref": f"news:{i}", "g": "news", "kind": "news", "title": str(n.get("title", ""))[:90],
                        "upd": _d(n.get("ts")), "text": n.get("summary", "") or "", "src": n.get("portal", "")})
        wd = getattr(a, "world", None)
        for i, w in enumerate(list(getattr(wd, "items", []) or [])[:80]):
            out.append({"ref": f"world:{i}", "g": "world", "kind": "world", "title": str(w.get("title", ""))[:90],
                        "upd": _d(w.get("time") or w.get("ts")), "text": f"{w.get('type', '')} · {w.get('sev', '')}"})
        return out

    def _memory(self):
        m = getattr(self.a, "sharedmem", None)
        if m is not None:
            return m
        try:
            from .sharedmem import SharedMemory
            self.a.sharedmem = SharedMemory(self.a.store, self.a.clock)
            return self.a.sharedmem
        except Exception:
            return None

    # ------------------------------------------------------------ kapcsolatok
    @staticmethod
    def links(items: list) -> list:
        edges = set()
        clients = {it["ref"].split(":")[1]: i for i, it in enumerate(items) if it["kind"] == "client"}
        suppliers = {it["ref"].split(":")[1]: i for i, it in enumerate(items) if it["kind"] == "supplier"}
        for i, it in enumerate(items):
            if it["kind"] == "quote" and str(it.get("client")) in clients:
                edges.add(tuple(sorted((i, clients[str(it["client"])]))))
            if it["kind"] == "order" and str(it.get("supplier")) in suppliers:          # W11: rendelés ↔ beszállító
                edges.add(tuple(sorted((i, suppliers[str(it["supplier"])]))))
        by_tax = defaultdict(list)
        for i, it in enumerate(items):
            if it.get("tax"):
                by_tax[it["tax"]].append(i)
        for grp in by_tax.values():
            for j in grp[1:]:
                edges.add(tuple(sorted((grp[0], j))))
        agent_ix = {it["ref"].split(":", 1)[1]: i for i, it in enumerate(items) if it["kind"] == "agent"}
        skill_ix = {it["ref"].split(":", 1)[1]: i for i, it in enumerate(items) if it["kind"] == "skill"}
        for i, it in enumerate(items):
            if it["kind"] == "skill" and it.get("owner") in agent_ix:
                edges.add(tuple(sorted((i, agent_ix[it["owner"]]))))
            elif it["kind"] == "talk":
                for tname in (it.get("tools") or [])[:4]:
                    if tname in skill_ix:
                        edges.add(tuple(sorted((i, skill_ix[tname]))))
                if it.get("name") in skill_ix:
                    edges.add(tuple(sorted((i, skill_ix[it["name"]]))))
        own = {"agent", "skill"}                              # a szerkezeti elemek csak a fenti, valós éleket kapják
        words = [set() if it["kind"] in own else _words(it["title"] + " " + str(it.get("text") or "")[:400]) for it in items]
        df = Counter(w for ws in words for w in ws)
        post = defaultdict(list)
        for i, ws in enumerate(words):
            for w in ws:
                if 2 <= df[w] <= 8:
                    post[w].append(i)
        deg = Counter()
        for e in edges:
            deg[e[0]] += 1
            deg[e[1]] += 1
        for w in sorted(post, key=lambda w: df[w]):
            ids = post[w]
            for x in range(len(ids)):
                for y in range(x + 1, len(ids)):
                    i, j = ids[x], ids[y]
                    if deg[i] >= 3 or deg[j] >= 3:
                        continue
                    e = (i, j)
                    if e not in edges:
                        edges.add(e)
                        deg[i] += 1
                        deg[j] += 1
        return sorted(edges)

    # ------------------------------------------------------------ üdvözlés
    def greeting(self, items: list, last_seen: str = "") -> dict:
        now = self.clock()
        name = ""
        st = getattr(self.a, "settings", None)
        if st is not None:
            name = self._safe(lambda: st.get("user.name"), "") or ""
        hello = f"Szép {DAY_ACC[now.weekday()]}" + (f", {name}." if name else "!")
        since = ""
        if last_seen:
            try:
                days = (now.date() - datetime.fromisoformat(last_seen[:19]).date()).days
                since = "Legutóbb itt jártál: " + ("ma" if days <= 0 else "tegnap" if days == 1 else f"{days} napja")
            except ValueError:
                since = ""
        today = now.date().isoformat()
        open_t = [i for i in items if i["kind"] == "task" and not i["done"]]
        late_t = [i for i in open_t if i.get("due") and i["due"] < today]
        ev_today = [i for i in items if i["kind"] in ("event", "reminder") and i.get("when", "")[:10] == today]
        inv_open = [i for i in items if i["kind"] == "invoice" and i.get("open")]
        inv_soon = [i for i in inv_open if i.get("due") and i["due"] <= (now.date() + timedelta(days=3)).isoformat()]
        week = (now - timedelta(days=7)).isoformat()[:19]
        new_out = [i for i in items if i["kind"] == "output" and i["upd"] >= week]
        parts = []
        parts.append(f"{len(open_t)} nyitott teendőd van" + (f", ebből {len(late_t)} lejárt" if late_t else "") + ".")
        if ev_today:
            first = sorted(ev_today, key=lambda i: i["when"])[0]
            parts.append(f"Ma {len(ev_today)} eseményed van, az első: {first['title']} ({first['when'][11:16]}).")
        else:
            parts.append("Ma nincs naptári eseményed.")
        if inv_soon:
            parts.append(f"{len(inv_soon)} számla 3 napon belül esedékes vagy késésben van.")
        if new_out:
            parts.append(f"A Kimenet mappában a héten {len(new_out)} új fájl készült.")
        coming = []
        for i in items:
            if i["kind"] in ("event", "reminder") and i.get("when", "") >= now.isoformat()[:16]:
                coming.append((i["when"][:10], _hu_date(i["when"]), i["title"], False, i["ref"]))
            elif i["kind"] == "task" and not i["done"] and i.get("due"):
                coming.append((i["due"], _hu_date(i["due"]).rstrip(".") + "-ig", i["title"],
                               i["due"] < today, i["ref"]))
            elif i["kind"] == "invoice" and i.get("open") and i.get("due"):
                coming.append((i["due"], _hu_date(i["due"]), i["title"] + " esedékes", i["due"] < today, i["ref"]))
        coming.sort()
        upd_week = [i for i in items if i["upd"] >= week]
        return {"hello": hello, "since": since, "summary": " ".join(parts),
                "coming": [{"date": c[1], "text": c[2], "late": c[3], "ref": c[4]} for c in coming[:3]],
                "updated_week": len(upd_week), "new_week": len([i for i in upd_week if i["kind"] != "output"]),
                "notes": len([i for i in items if i["kind"] == "note"])}

    # ------------------------------------------------------------ statisztika
    def stats(self, items: list, edges: list) -> dict:
        now = self.clock()
        days = [(now.date() - timedelta(days=29 - k)).isoformat() for k in range(30)]
        per_day = Counter(i["upd"][:10] for i in items if i["upd"])
        deg = Counter()
        for i, j in edges:
            deg[i] += 1
            deg[j] += 1
        week = (now - timedelta(days=7)).isoformat()[:19]
        prev = (now - timedelta(days=14)).isoformat()[:19]
        by_g = Counter(i["g"] for i in items)
        recent = sorted((i for i in items if i["upd"]), key=lambda i: i["upd"], reverse=True)[:6]
        return {
            "items": len(items), "groups": len(by_g), "links": len(edges),
            "open_tasks": len([i for i in items if i["kind"] == "task" and not i["done"]]),
            "late_tasks": len([i for i in items if i["kind"] == "task" and not i["done"] and i.get("due")
                               and i["due"] < now.date().isoformat()]),
            "week": len([i for i in items if i["upd"] >= week]),
            "prev_week": len([i for i in items if prev <= i["upd"] < week]),
            "per_day": [per_day.get(d, 0) for d in days], "days": [days[0], days[14], days[-1]],
            "by_group": [{"g": g, "label": dict((x[0], x[1]) for x in GROUPS)[g], "n": by_g[g]}
                         for g, *_ in GROUPS if by_g.get(g)],
            "connected": [{"ref": items[i]["ref"], "title": items[i]["title"], "n": n} for i, n in deg.most_common(6)],
            "recent": [{"ref": i["ref"], "title": i["title"], "kind": KIND_LABEL.get(i["kind"], i["kind"]),
                        "upd": i["upd"][:10]} for i in recent],
            "notes": [{"ref": i["ref"], "title": i["title"], "upd": i["upd"][:10]}
                      for i in sorted((x for x in items if x["kind"] == "note"), key=lambda x: x["upd"], reverse=True)[:4]],
        }

    # ------------------------------------------------------------ egész
    def build(self, last_seen: str = "") -> dict:
        items = self.items()
        edges = self.links(items)
        groups = [{"id": g, "label": lab, "agent": ag, "n": sum(1 for i in items if i["g"] == g)}
                  for g, lab, ag in GROUPS]
        groups = [g for g in groups if g["n"]]
        slim = [{"ref": i["ref"], "g": i["g"], "kind": i["kind"], "title": i["title"][:90], "upd": i["upd"][:10], **({"busy": True} if i.get("busy") else {})}
                for i in items]
        return {"groups": groups, "nodes": slim, "links": edges, "greeting": self.greeting(items, last_seen),
                "stats": self.stats(items, edges), "today": self.clock().date().isoformat()}

    def item(self, ref: str) -> dict:
        kind, _, key = str(ref).partition(":")
        it = next((i for i in self.items() if i["ref"] == ref), None)
        if it is None:
            raise KeyError(ref)
        body, meta = "", []
        st, tb = self.a.store, self.a.toolbox
        if kind == "task":
            t = st.get_task(int(key))
            meta = [f"Állapot: {ST_HU.get(t['status'], t['status'])}"] + ([f"Határidő: {t['due']}"] if t.get("due") else [])
            body = str(t.get("result") or "")
        elif kind == "note":
            body = it.get("text", "")
        elif kind in ("event", "reminder"):
            meta = [f"Időpont: {it['when'].replace('T', ' ')[:16]}"]
        elif kind == "client":
            c = tb.clients.get(int(key))
            meta = [x for x in (c.get("company"), c.get("email"), c.get("phone"), c.get("tax_id") and "Adószám: " + c["tax_id"]) if x]
            body = str(c.get("note") or "")
        elif kind == "quote":
            q = next(q for q in tb.clients.quotes() if str(q["id"]) == key)
            meta = [f"Kelt: {q['created'][:10]}", f"Bruttó: {q['gross']} Ft", f"Állapot: {q.get('status', '')}"]
            body = str(q.get("file") or "")
        elif kind == "invoice":
            i = next(i for i in tb.finance.invoices() if str(i["id"]) == key)
            meta = [f"Határidő: {i.get('due') or '?'}", f"Állapot: {i.get('status')}"] + \
                   ([f"Bruttó: {i['gross']} Ft"] if i.get("gross") else [])
            body = str(i.get("file") or "")
        elif kind == "memory":
            body = it.get("text", "")
        elif kind in ("doc", "output"):
            meta = [f"Fájl: {key}"]
        elif kind == "talk":
            t = next((x for x in st.traces(200) if str(x["id"]) == key), {})
            meta = [f"Időpont: {str(t.get('ts', ''))[:16].replace('T', ' ')}", f"Típus: {t.get('kind', '')}"] + \
                   ([f"Képességek: {', '.join(it.get('tools') or [])}"] if it.get("tools") else [])
            body = str(t.get("text", ""))
        elif kind == "agent":
            meta = ["aktív" if it.get("active") else "alvó"]
            body = it.get("role", "")
        elif kind == "skill":
            tool = tb.tools[key]
            from .permissions import default_level, LEVEL_NAMES
            meta = [f"Kockázat: {tool.risk}", f"Alap jóváhagyási szint: {LEVEL_NAMES[default_level(tool)]}", f"Ügynök: {it.get('owner')}"]
            body = tool.description
        elif kind in ("news", "world"):
            body = it.get("text", "")
            if it.get("src"):
                meta = [f"Forrás: {it['src']}"]
        return {"ref": ref, "kind": KIND_LABEL.get(kind, kind), "title": it["title"], "upd": it["upd"][:10],
                "meta": meta, "body": body[:6000], "view": OPEN_VIEW.get(kind, "home")}
