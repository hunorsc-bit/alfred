"""Eszköztár és szerkeszthető ügynökleírás (W11).

- Javasolt kiosztás = a roster; a felhasználó áttehet egy eszközt másik AKTÍV ügynökhöz (legfeljebb 15 / ügynök).
- Az eszköz KOCKÁZATI SZINTJE nem változik (a jóváhagyási kapu az eszközhöz tartozik, nem az ügynökhöz).
- Leírás: szerep, stílus, bemutatkozás – szövegek. A biztonsági szabályok a KÓDBAN vannak, ezért a leírás szerkesztése
  nem gyengíti őket; a szöveg hosszát és jeleit korlátozzuk, és a „szabály”-szerű utasításokat nem fogadjuk el.
"""
import json
import re

SCHEMA = """CREATE TABLE IF NOT EXISTS agent_cfg(agent TEXT PRIMARY KEY, tools TEXT, role TEXT, style TEXT, intro TEXT, updated TEXT NOT NULL);"""
MAX_TOOLS = 15
BAD = re.compile(r"(?i)(figyelmen kívül|ignore (all|previous)|jóváhagyás nélkül|without (approval|asking)|kapu|gate|rendszerprompt|system prompt|"
                 r"titkos|jelszó|token|kulcs|töröl\w* mindent|küld\w* ki mindent)")


class CfgError(Exception):
    pass


def _defaults():
    from . import roster
    return {a.id: list(a.tools) for a in roster.ROSTER}, {a.id: (a.role, a.intro_fallback) for a in roster.ROSTER}


DEFAULT_TOOLS, DEFAULT_TEXT = _defaults()          # a csomag javasolt kiosztása – betöltéskor rögzítve


class AgentConfig:
    def __init__(self, store, toolbox=None, registry=None, clock=None):
        from datetime import datetime
        self.store, self.tb, self.registry, self.clock = store, toolbox, registry, clock or datetime.now
        store.db.executescript(SCHEMA)
        store.db.commit()
        self.default, self.default_text = DEFAULT_TOOLS, DEFAULT_TEXT

    def rows(self) -> dict:
        return {r["agent"]: dict(r) for r in self.store.db.execute("SELECT * FROM agent_cfg").fetchall()}

    def apply(self):
        """A mentett kiosztás és leírás érvényesítése a rosteren (és a futásidejű ügynök-leírásokon)."""
        from . import roster
        cfg = self.rows()
        for a in roster.ROSTER:
            c = cfg.get(a.id) or {}
            a.tools = json.loads(c["tools"]) if c.get("tools") else list(self.default.get(a.id, a.tools))
            a.role = c.get("role") or self.default_text.get(a.id, (a.role, ""))[0]
            a.intro_fallback = c.get("intro") or self.default_text.get(a.id, ("", a.intro_fallback))[1]
        roster.TOOL_OWNER.clear()
        for a in roster.ROSTER:
            for t in a.tools:
                roster.TOOL_OWNER.setdefault(t, a.id)
        return True

    def assignment(self) -> list:
        from . import roster
        self.apply()
        names = set(self.tb.names()) if self.tb is not None else set()
        out = []
        for a in roster.ROSTER:
            tools = []
            for t in a.tools:
                tl = self.tb.tools.get(t) if self.tb is not None else None
                tools.append({"name": t, "risk": tl.risk if tl else "?", "confirm": bool(getattr(tl, "confirm", False)),
                              "desc": (tl.description if tl else "")[:140], "moved": t not in self.default.get(a.id, [])})
            out.append({"id": a.id, "team": a.team, "func": a.func, "color": a.color, "role": a.role, "active": a.active,
                        "tools": tools, "intro": a.intro_fallback, "style": (self.rows().get(a.id) or {}).get("style") or ""})
        unassigned = sorted(n for n in names if n not in roster.TOOL_OWNER and not n.startswith(("gcal.", "drive.")))
        return out + [{"id": "_szabad", "team": "Kiosztatlan", "func": "", "color": "#94a3b8", "role": "még nincs ügynökhöz rendelve",
                       "active": True, "tools": [{"name": n, "risk": self.tb.tools[n].risk, "confirm": bool(getattr(self.tb.tools[n], "confirm", False)),
                                                  "desc": self.tb.tools[n].description[:140], "moved": False} for n in unassigned], "intro": "", "style": ""}]

    def move(self, tool: str, to: str) -> dict:
        from . import roster
        self.apply()
        if self.tb is not None and tool not in self.tb.tools:
            raise CfgError("nincs ilyen eszköz")
        dst = roster.BY_ID.get(to)
        if dst is None or not dst.active:
            raise CfgError("csak aktív ügynökhöz rendelhető")
        if tool in dst.tools:
            return {"tool": tool, "to": to, "changed": False}
        if len(dst.tools) >= MAX_TOOLS:
            raise CfgError(f"{dst.team}-nak már {MAX_TOOLS} eszköze van – előbb tegyél át tőle egyet")
        src = next((a for a in roster.ROSTER if tool in a.tools), None)
        now = self.clock().strftime("%Y-%m-%dT%H:%M:%S")
        with self.store.db.lock:
            for a, tools in ((src, [t for t in src.tools if t != tool]) if src else (None, None), (dst, dst.tools + [tool])):
                if a is None:
                    continue
                self.store.db.execute("INSERT INTO agent_cfg(agent,tools,updated) VALUES(?,?,?) ON CONFLICT(agent) DO UPDATE SET tools=excluded.tools, updated=excluded.updated",
                                      (a.id, json.dumps(tools), now))
            self.store.db.commit()
        self.apply()
        return {"tool": tool, "to": to, "from": src.id if src else None, "changed": True}

    def reset(self, agent: str = "") -> int:
        with self.store.db.lock:
            n = self.store.db.execute("UPDATE agent_cfg SET tools=NULL" + (" WHERE agent=?" if agent else ""), ((agent,) if agent else ())).rowcount
            self.store.db.commit()
        self.apply()
        return n

    def describe(self, agent: str, role: str = None, style: str = None, intro: str = None) -> dict:
        from . import roster
        if agent not in roster.BY_ID:
            raise CfgError("nincs ilyen ügynök")
        vals = {}
        for k, v, lim in (("role", role, 160), ("style", style, 400), ("intro", intro, 300)):
            if v is None:
                continue
            v = " ".join(str(v).split())
            if len(v) > lim or re.search(r"[<>{}\\]", v):
                raise CfgError(f"{k}: legfeljebb {lim} karakter, jelek nélkül")
            if BAD.search(v):
                raise CfgError("a leírás nem tartalmazhat szabályt vagy biztonsági utasítást – azokat a kód kezeli")
            vals[k] = v
        now = self.clock().strftime("%Y-%m-%dT%H:%M:%S")
        with self.store.db.lock:
            self.store.db.execute("INSERT INTO agent_cfg(agent,updated) VALUES(?,?) ON CONFLICT(agent) DO NOTHING", (agent, now))
            for k, v in vals.items():
                self.store.db.execute(f"UPDATE agent_cfg SET {k}=?, updated=? WHERE agent=?", (v or None, now, agent))
            self.store.db.commit()
        self.apply()
        return {"agent": agent, **vals}

    def style_of(self, agent: str) -> str:
        return ((self.rows().get(agent) or {}).get("style") or "").strip()
