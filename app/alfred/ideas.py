"""E1 – Thor ébred: Ötletek. Helyben, modell nélkül.

- Ötletnapló: rövid ötlet, #címkékkel („ötlet: helyi sajtbolt webshoppal #üzlet”).
- Állapot: új → vizsgálom → terv / teendő → kész, vagy elvetve. Megjegyzés hozzáfűzhető.
- Ötlet → teendő: a Friday-listára kerül (a teendő az ötletre hivatkozik).
- Ötlet → terv: rögzített vázlat (cél, első lépés, mi kell hozzá, kockázat, mérés, határidő) – kitalált tartalom nélkül,
  a kérdéseket a felhasználó tölti ki; modellt nem hív.
- Heti áttekintés: CSAK kérésre (magától nem szól).
Az ötlet üzleti adat lehet: az olvasó eszközök `sensitive` jelzésűek, külső modellhez nem mennek.
"""
import re
import unicodedata
from datetime import datetime, timedelta

SCHEMA = """
CREATE TABLE IF NOT EXISTS ideas(id INTEGER PRIMARY KEY, text TEXT NOT NULL, tags TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'új', notes TEXT NOT NULL DEFAULT '', plan TEXT NOT NULL DEFAULT '', task_id INTEGER,
  created TEXT NOT NULL, updated TEXT NOT NULL);
"""
STATUSES = ("új", "vizsgálom", "terv", "teendő", "kész", "elvetve")
MAX_TEXT = 1000
MAX_IDEAS = 5000
PLAN_PARTS = ("Cél – mit érne el, kinek", "Első lépés – mit tudsz megtenni egy órán belül", "Mi kell hozzá – idő, pénz, ember",
              "Kockázat – mi miatt bukhat el", "Mérés – miből látod, hogy működik", "Határidő – mikorra döntesz")


class IdeaError(Exception):
    pass


def _fold(s):
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return " ".join("".join(c for c in s if not unicodedata.combining(c)).split())


def split_tags(text: str):
    """„… #üzlet #helyi” → (szöveg címkék nélkül, ['üzlet', 'helyi'])."""
    tags = [t.lower() for t in re.findall(r"#([\wáéíóöőúüű-]{2,30})", text)]
    clean = re.sub(r"\s*#[\wáéíóöőúüű-]{2,30}", "", text).strip(" ,;")
    return clean, list(dict.fromkeys(tags))


def _norm_tags(v) -> list:
    parts = re.split(r"[,\s]+", str(v or "").replace("#", " "))
    return list(dict.fromkeys(p.lower() for p in parts if 2 <= len(p) <= 30))


class Ideas:
    def __init__(self, store, clock=datetime.now):
        self.store, self.db, self.clock = store, store.db, clock
        self.db.executescript(SCHEMA)
        self.db.commit()

    def _now(self):
        return self.clock().strftime("%Y-%m-%dT%H:%M:%S")

    def _row(self, r) -> dict:
        d = dict(r)
        d["tags"] = [t for t in d["tags"].split(",") if t]
        return d

    def get(self, iid) -> dict:
        try:
            iid = int(str(iid).strip(" #."))
        except ValueError:
            raise IdeaError("az ötlet száma kell (pl. 3)")
        r = self.db.execute("SELECT * FROM ideas WHERE id=?", (iid,)).fetchone()
        if not r:
            raise IdeaError(f"nincs {iid}. ötlet – „ötleteim” mutatja a listát")
        return self._row(r)

    def add(self, text: str, tags="") -> dict:
        body, inline = split_tags(" ".join(str(text or "").split()))
        if len(body) < 3:
            raise IdeaError("írd le az ötletet egy mondatban: „ötlet: …”")
        if len(body) > MAX_TEXT:
            raise IdeaError(f"túl hosszú ötlet (legfeljebb {MAX_TEXT} karakter)")
        if self.db.execute("SELECT COUNT(*) FROM ideas").fetchone()[0] >= MAX_IDEAS:
            raise IdeaError("túl sok ötlet – vesd el vagy zárd le a régieket")
        tg = list(dict.fromkeys(inline + _norm_tags(tags)))
        dup = self.db.execute("SELECT id FROM ideas WHERE lower(text)=lower(?) AND status!='elvetve'", (body,)).fetchone()
        if dup:
            raise IdeaError(f"ez már megvan: {dup['id']}. ötlet")
        now = self._now()
        cur = self.db.execute("INSERT INTO ideas(text, tags, created, updated) VALUES(?,?,?,?)", (body, ",".join(tg), now, now))
        self.db.commit()
        return self.get(cur.lastrowid)

    def list(self, tag="", status="", n=20) -> list:
        q, a = "SELECT * FROM ideas WHERE 1=1", []
        st = _fold(status)
        if st:
            m = [s for s in STATUSES if _fold(s) == st]
            if not m:
                raise IdeaError("állapot: " + ", ".join(STATUSES))
            q += " AND status=?"
            a.append(m[0])
        else:
            q += " AND status NOT IN ('elvetve','kész')"
        rows = [self._row(r) for r in self.db.execute(q + " ORDER BY id DESC", a).fetchall()]
        tg = {_fold(t) for t in _norm_tags(tag)}
        if tg:
            rows = [r for r in rows if tg & {_fold(t) for t in r["tags"]}]
        return rows[:max(1, min(int(n or 20), 100))]

    def search(self, query: str, n=10) -> list:
        words = [w for w in _fold(query).split() if len(w) > 2]
        if not words:
            raise IdeaError("mit keressek az ötletek között?")
        out = []
        for r in self.db.execute("SELECT * FROM ideas ORDER BY id DESC").fetchall():
            hay = _fold(r["text"] + " " + r["notes"] + " " + r["tags"].replace(",", " "))
            hit = sum(1 for w in words if w in hay)
            if hit:
                out.append((hit, self._row(r)))
        out.sort(key=lambda x: -x[0])
        return [r for _, r in out[:n]]

    def _upd(self, iid, **kw):
        kw["updated"] = self._now()
        self.db.execute("UPDATE ideas SET " + ", ".join(f"{k}=?" for k in kw) + " WHERE id=?", list(kw.values()) + [iid])
        self.db.commit()
        return self.get(iid)

    def tag(self, iid, tags) -> dict:
        d = self.get(iid)
        tg = _norm_tags(tags)
        if not tg:
            raise IdeaError("milyen címke? (pl. „címkézd a 3. ötletet: üzlet, helyi”)")
        return self._upd(d["id"], tags=",".join(dict.fromkeys(d["tags"] + tg)))

    def note(self, iid, text) -> dict:
        d = self.get(iid)
        t = " ".join(str(text or "").split())[:MAX_TEXT]
        if len(t) < 2:
            raise IdeaError("mit írjak az ötlethez?")
        line = f"{self.clock():%Y-%m-%d}: {t}"
        return self._upd(d["id"], notes=(d["notes"] + "\n" + line).strip()[-8000:])

    def set_status(self, iid, status) -> dict:
        d = self.get(iid)
        st = [s for s in STATUSES if _fold(s) == _fold(status)]
        if not st:
            raise IdeaError("állapot: " + ", ".join(STATUSES))
        return self._upd(d["id"], status=st[0])

    def to_task(self, iid) -> dict:
        d = self.get(iid)
        if d["task_id"]:
            raise IdeaError(f"ebből már van teendő (#{d['task_id']})")
        title = f"Ötlet #{d['id']}: {d['text'][:100]}"
        tid = self.store.add_task(title, agent="thor", source="thor")
        return dict(self._upd(d["id"], task_id=tid, status="teendő"), task_title=title)

    def to_plan(self, iid) -> dict:
        d = self.get(iid)
        if not d["plan"]:
            plan = "\n".join(f"{i}. {p}: …" for i, p in enumerate(PLAN_PARTS, 1))
            d = self._upd(d["id"], plan=plan, status="terv" if d["status"] in ("új", "vizsgálom") else d["status"])
        return d

    def review(self, days=7) -> dict:
        now = self.clock()
        since = (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S")
        new = [self._row(r) for r in self.db.execute("SELECT * FROM ideas WHERE created>=? ORDER BY id", (since,)).fetchall()]
        by = {s: 0 for s in STATUSES}
        for r in self.db.execute("SELECT status, COUNT(*) n FROM ideas GROUP BY status").fetchall():
            by[r["status"]] = r["n"]
        stale_before = (now - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%S")
        stale = [self._row(r) for r in self.db.execute(
            "SELECT * FROM ideas WHERE status IN ('új','vizsgálom') AND updated<? ORDER BY updated LIMIT 3", (stale_before,)).fetchall()]
        tags = {}
        for r in self.list(n=100):
            for t in r["tags"]:
                tags[t] = tags.get(t, 0) + 1
        return {"new": new, "by_status": by, "stale": stale, "top_tags": sorted(tags.items(), key=lambda x: -x[1])[:5]}

    def counts(self) -> dict:
        by = {s: 0 for s in STATUSES}
        for r in self.db.execute("SELECT status, COUNT(*) n FROM ideas GROUP BY status").fetchall():
            by[r["status"]] = r["n"]
        return by


def _line(d) -> str:
    tg = " " + " ".join("#" + t for t in d["tags"]) if d["tags"] else ""
    return f"{d['id']}. {d['text']}{tg} [{d['status']}]"


THOR_TOOLS = ["idea.add", "idea.list", "idea.show", "idea.search", "idea.tag", "idea.note", "idea.status", "idea.to_task",
              "idea.to_plan", "idea.review"]


def add_tools(tb, ideas: Ideas):
    from .tools import Tool, ToolError
    tb.ideas = ideas
    S = {"sensitive": True}

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except IdeaError as e:
                raise ToolError(str(e))
        return w

    def t_add(text, tags=""):
        d = ideas.add(text, tags)
        return {"text": f"Ötlet elmentve: {_line(d)}. Tovább: „a {d['id']}. ötletből legyen teendő” vagy „… legyen terv”."}

    def t_list(tag="", status=""):
        rs = ideas.list(tag, status)
        if not rs:
            return {"text": "Nincs ilyen ötlet." if (tag or status) else "Még nincs ötleted. Példa: „ötlet: helyi sajtbolt webshoppal #üzlet”."}
        return {"text": "Ötleteid:\n" + "\n".join(_line(r) for r in rs)}

    def t_show(id):
        d = ideas.get(id)
        out = [_line(d), f"felvéve: {d['created'][:10]}"]
        if d["task_id"]:
            out.append(f"teendő: #{d['task_id']}")
        if d["notes"]:
            out.append("Jegyzetek:\n" + d["notes"])
        if d["plan"]:
            out.append("Terv:\n" + d["plan"])
        return {"text": "\n".join(out)}

    def t_search(query):
        rs = ideas.search(query)
        return {"text": ("Találatok:\n" + "\n".join(_line(r) for r in rs)) if rs else f"Nincs ötlet erre: „{query}”."}

    def t_tag(id, tags):
        return {"text": "Címkék: " + _line(ideas.tag(id, tags))}

    def t_note(id, text):
        d = ideas.note(id, text)
        return {"text": f"Hozzáírtam a {d['id']}. ötlethez."}

    def t_status(id, status):
        return {"text": "Állapot: " + _line(ideas.set_status(id, status))}

    def t_task(id):
        d = ideas.to_task(id)
        return {"text": f"Teendő lett belőle (#{d['task_id']}): „{d['task_title']}”. Az ötlet állapota: teendő."}

    def t_plan(id):
        d = ideas.to_plan(id)
        return {"text": f"Tervvázlat a {d['id']}. ötlethez – töltsd ki („jegyzet a {d['id']}. ötlethez: …”):\n{d['plan']}"}

    def t_review():
        r = ideas.review()
        by = r["by_status"]
        lines = [f"Ezen a héten {len(r['new'])} új ötlet. Állapot: " + ", ".join(f"{k} {v}" for k, v in by.items() if v) if any(by.values())
                 else "Még nincs ötleted."]
        lines += ["  + " + _line(d) for d in r["new"][:5]]
        if r["stale"]:
            lines.append("Rég nem nyúltál hozzá: " + "; ".join(f"{d['id']}. {d['text'][:40]}" for d in r["stale"]))
        if r["top_tags"]:
            lines.append("Gyakori címkék: " + ", ".join(f"#{t} ({n})" for t, n in r["top_tags"]))
        return {"text": "\n".join(lines)}

    I = {"id": (str, True)}
    tb.add(Tool("idea.add", "ötlet rögzítése az ötletnaplóba (text, #címkék a szövegben, tags?)", "write",
                {"text": (str, True), "tags": (str, False)}, guard(t_add)))
    tb.add(Tool("idea.list", "nyitott ötletek listája (tag?, status?: új/vizsgálom/terv/teendő/kész/elvetve)", "read",
                {"tag": (str, False), "status": (str, False)}, guard(t_list), **S))
    tb.add(Tool("idea.show", "egy ötlet részletei: jegyzetek, terv, teendő (id)", "read", I, guard(t_show), **S))
    tb.add(Tool("idea.search", "keresés az ötletek között (query)", "read", {"query": (str, True)}, guard(t_search), **S))
    tb.add(Tool("idea.tag", "címkék hozzáadása egy ötlethez (id, tags)", "write", {"id": (str, True), "tags": (str, True)}, guard(t_tag)))
    tb.add(Tool("idea.note", "jegyzet hozzáfűzése egy ötlethez (id, text)", "write", {"id": (str, True), "text": (str, True)}, guard(t_note)))
    tb.add(Tool("idea.status", "ötlet állapota (id, status: új/vizsgálom/terv/teendő/kész/elvetve)", "write",
                {"id": (str, True), "status": (str, True)}, guard(t_status)))
    tb.add(Tool("idea.to_task", "ötletből teendő a Friday-listán (id)", "write", I, guard(t_task)))
    tb.add(Tool("idea.to_plan", "ötletből tervvázlat (cél, első lépés, erőforrás, kockázat, mérés, határidő) (id)", "write", I, guard(t_plan)))
    tb.add(Tool("idea.review", "heti ötlet-áttekintés – csak kérésre", "read", {}, guard(t_review), **S))
