"""Kockázati szintek és jogosultság-mátrix (W1.11, A40).

Három szint:
  1 = önálló (előre engedélyezett): végrehajtja, naplózza.
  2 = értesít: végrehajtja, naplózza, és a Postaládába „ezt tettem” értesítést tesz.
  3 = jóváhagyás: csak a felhasználó kifejezett, egyszer használható jóváhagyásával fut.
Plusz: „tiltva” – nem fut, akkor sem, ha jóváhagynád (felhasználói szabály).

Alapbesorolás az eszköz kockázatából: read → 1, write → 2, destructive/external → 3; pénzügyi eszköz → mindig 3.
Felhasználói szabály (engedélyez / értesít / jóváhagy / tilt) eszközönként: áttekinthető, visszavonható, naplózott.
A szabály SOHA nem viheti 3 alá a pusztító, külső vagy pénzügyi eszközt (csak szigoríthat vagy tilthat).
Idegen tartalom után az írás továbbra is jóváhagyást kér (taint), ügynök-ciklusban pedig eszköz sem hívható (A21).
A hang és a Telegram szabályai (pusztító művelet onnan soha) változatlanok: azokat a csatornák maguk érvényesítik.
"""
from datetime import datetime

LEVEL_NAMES = {1: "önálló", 2: "értesít", 3: "jóváhagyás"}
ACTIONS = {"allow": 1, "notify": 2, "approve": 3, "deny": None}
ACTION_NAMES = {"allow": "engedélyez", "notify": "értesít", "approve": "jóváhagy", "deny": "tilt"}
ALWAYS_ALLOWED = ("banner.stop",)        # vészleállítás: mindig működik, szabály nem korlátozhatja
FINANCE_PREFIXES = ("finance.", "kassza.", "invoice.", "szamla.", "bank.", "gecko.", "payment.", "debt.")

SCHEMA = """
CREATE TABLE IF NOT EXISTS perm_rules (
    id INTEGER PRIMARY KEY,
    tool TEXT NOT NULL,
    action TEXT NOT NULL,
    created TEXT NOT NULL,
    revoked TEXT,
    note TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS perm_rules_tool ON perm_rules(tool, revoked);
"""


class PermissionError_(Exception):
    pass


def is_financial(tool) -> bool:
    """Pénzügyi MŰVELET (A40: mindig 3): a pénzügyi előtagú, nem olvasó eszköz, vagy a kifejezetten jelölt.
    A pénzügyi adat olvasása nem művelet: 1. szint, de érzékeny (külső AI-hoz és Telegramra nem kerül)."""
    return bool(getattr(tool, "financial", False)) or (tool.name.startswith(FINANCE_PREFIXES) and tool.risk != "read")


def default_level(tool) -> int:
    if tool.risk in ("destructive", "external") or is_financial(tool) or getattr(tool, "confirm", False):
        return 3
    if tool.risk == "write":
        return 2
    return 1


def min_level(tool) -> int:
    """A felhasználói szabály ennél lejjebb nem viheti."""
    return 3 if (tool.risk in ("destructive", "external") or is_financial(tool) or getattr(tool, "confirm", False)) else 1


class Permissions:
    def __init__(self, store, toolbox, clock=datetime.now):
        self.store, self.toolbox, self.clock = store, toolbox, clock
        store.db.executescript(SCHEMA)
        store.db.commit()

    # ---- szabályok
    def _now(self) -> str:
        return self.clock().strftime("%Y-%m-%dT%H:%M:%S")

    def rule(self, tool_name: str):
        r = self.store.db.execute("SELECT id, action, created FROM perm_rules WHERE tool=? AND revoked IS NULL "
                                  "ORDER BY id DESC LIMIT 1", (tool_name,)).fetchone()
        return dict(r) if r else None

    def set_rule(self, tool_name: str, action: str, actor: str = "user", note: str = "") -> dict:
        if action not in ACTIONS:
            raise PermissionError_("ismeretlen szabály: " + action + " (engedélyez=allow, értesít=notify, jóváhagy=approve, tilt=deny)")
        try:
            tool = self.toolbox.get(tool_name)
        except Exception:
            raise PermissionError_("nincs ilyen eszköz: " + tool_name)
        if tool_name in ALWAYS_ALLOWED:
            raise PermissionError_(f"a(z) {tool_name} a vészleállítás: mindig működnie kell, szabály nem adható rá")
        lvl = ACTIONS[action]
        if lvl is not None and lvl < min_level(tool):
            raise PermissionError_(f"a(z) {tool_name} {'pénzügyi' if is_financial(tool) else 'pusztító/külső'} eszköz: "
                                   "mindig jóváhagyás kell (A40), ennél lazább szabály nem adható – tiltani lehet")
        with self.store.db.lock:
            self.store.db.execute("UPDATE perm_rules SET revoked=? WHERE tool=? AND revoked IS NULL", (self._now(), tool_name))
            self.store.db.execute("INSERT INTO perm_rules(tool, action, created, note) VALUES(?,?,?,?)",
                                  (tool_name, action, self._now(), note[:200]))
            self.store.db.commit()
        self.store.audit("perm_rule_set", {"tool": tool_name, "action": action}, actor)
        return self.describe(tool_name)

    def revoke(self, tool_name: str, actor: str = "user") -> bool:
        with self.store.db.lock:
            cur = self.store.db.execute("UPDATE perm_rules SET revoked=? WHERE tool=? AND revoked IS NULL",
                                        (self._now(), tool_name))
            self.store.db.commit()
        n = cur.rowcount
        if n:
            self.store.audit("perm_rule_revoked", {"tool": tool_name}, actor)
        return bool(n)

    def history(self, limit: int = 50) -> list:
        rows = self.store.db.execute("SELECT tool, action, created, revoked FROM perm_rules ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(r) for r in rows]

    # ---- döntés
    def decide(self, tool, origin: str = "user", tainted: bool = False) -> str:
        """-> allow | notify | approve | deny"""
        if tool.name in ALWAYS_ALLOWED:
            return "allow"
        r = self.rule(tool.name)
        if r and r["action"] == "deny":
            return "deny"
        lvl = default_level(tool)
        if r:
            lvl = max(ACTIONS[r["action"]], min_level(tool))
        if tool.risk == "write" and origin != "user" and tainted:
            lvl = 3
        return {1: "allow", 2: "notify", 3: "approve"}[lvl]

    def describe(self, tool_name: str) -> dict:
        tool = self.toolbox.get(tool_name)
        r = self.rule(tool_name)
        d = 1 if tool_name in ALWAYS_ALLOWED else default_level(tool)
        if tool_name in ALWAYS_ALLOWED:
            r = None
        if r and r["action"] == "deny":
            eff, eff_name = None, "tiltva"
        else:
            eff = max(ACTIONS[r["action"]], min_level(tool)) if r else d
            eff_name = LEVEL_NAMES[eff]
        return {"tool": tool_name, "description": tool.description, "risk": tool.risk, "financial": is_financial(tool),
                "default": d, "default_name": LEVEL_NAMES[d], "min": min_level(tool), "fixed": tool_name in ALWAYS_ALLOWED,
                "rule": r["action"] if r else None, "rule_name": ACTION_NAMES[r["action"]] if r else None,
                "level": eff, "level_name": eff_name}

    def matrix(self) -> list:
        return [self.describe(t.name) for t in sorted(self.toolbox.tools.values(), key=lambda t: t.name)]

    def markdown(self) -> str:
        """PERMISSIONS.md – a jelenlegi mátrix (alap + felhasználói szabályok)."""
        rows = self.matrix()
        out = ["# Alfréd – jogosultság-mátrix (A40, W1.11)", "",
               "Szintek: **1 önálló** (végrehajtja, naplózza) · **2 értesít** (végrehajtja, a Postaládába jelzi) · "
               "**3 jóváhagyás** (csak kifejezett, egyszer használható jóváhagyással) · **tiltva**.",
               "A pusztító, külső és pénzügyi eszköz mindig 3 (szabállyal csak tiltható). Hangból és Telegramról "
               "pusztító művelet soha. Idegen tartalom után az írás jóváhagyást kér, ügynök-ciklusban eszköz sem hívható (A21).",
               "", "| Eszköz | Leírás | Kockázat | Alap | Szabály | Érvényes |", "|---|---|---|---|---|---|"]
        for r in rows:
            risk = r["risk"] + (" · pénzügyi" if r["financial"] else "")
            out.append(f"| `{r['tool']}` | {r['description']} | {risk} | {r['default']} {r['default_name']} | "
                       f"{r['rule_name'] or '–'} | **{r['level_name']}** |")
        return "\n".join(out) + "\n"
