"""Emlékezet-eszközök (W11): Rólam, ügynökönkénti emlékek, döntésnapló, áttekintés, Markdown-export.

- A felhasználó szava („jegyezd meg rólam: …”, „Hawkeye, jegyezd meg: …”, „döntés: …”) azonnal érvényes.
- Ügynök által javasolt emlék `pending`: csak a felhasználó jóváhagyásával él (Emlékek oldal).
- Új emlék előtt összevetés (új / frissítés / ellentmondás / felesleges) – a mem0 mintájára, szabályokkal.
- A döntésnapló NEM ad jogot: küldés, törlés, külső művelet ettől függetlenül mindig jóváhagyással megy.
"""
import re

AGENT_NAMES = {"hawkeye": "hawkeye", "rocket": "rocket", "shuri": "shuri", "jarvis": "jarvis", "steve": "steve", "atlas": "atlas",
               "spectre": "spectre", "pepper": "pepper", "chronos": "chronos", "friday": "friday", "zeus": "zeus", "stark": "stark",
               "athena": "athena", "rose": "rose", "vision": "sherlock", "sherlock": "sherlock", "veronica": "szerkeszto",
               "gecko": "kassza", "herald": "herald", "banner": "banner", "hulk": "hulk", "oracle": "oracle",
               "dr. strange": "archivum", "strange": "archivum", "alfred": "alfred", "alfréd": "alfred",
               "docops": "docops", "sentinel": "sentinel", "scout": "scout", "forge": "forge", "ultron": "ultron", "jerome": "jerome",
               "hercules": "hercules", "storm": "storm", "fury": "fury", "thor": "thor",
               "quicksilver": "quicksilver", "falcon": "falcon", "wong": "wong", "ant-man": "antman", "antman": "antman"}


def _fold(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def agent_id(name: str) -> str:
    return AGENT_NAMES.get(_fold(name).strip(" ,.:"), "")


def add_tools(tb, mem, output=None, labels=None):
    from .tools import Tool, ToolError
    tb.memory = mem
    labels = labels or {}

    def say_kind(r):
        k = r.get("kind")
        if k == "felesleges":
            return f"Ezt már tudom: „{r.get('text') or r.get('old')}”."
        if k == "frissítés" and r.get("old"):
            return f"Frissítettem (a régi: „{r['old']}”)."
        if k == "ellentmondás" and r.get("old"):
            return f"Figyelem: ellentmond egy korábbinak („{r['old']}”) – " + ("a régit lecseréltem." if r.get("status") == "approved" else "jóváhagyásra vár.")
        return ""

    def t_remember(text, agent="", ns=""):
        ag = agent_id(agent) or ("alfred" if not agent else "")
        if agent and not ag:
            raise ToolError(f"nincs ilyen ügynök: {agent}")
        space = ns or ("agent" if ag and ag != "alfred" else "rolam")
        if space not in ("rolam", "agent", "decision", "general", "work"):
            raise ToolError("névtér: rolam / agent / decision")
        if re.search(r"(?i)\b(jelsz[oóa]\w*|password|pin-?kód\w*|token\w*|api[- ]?kulcs\w*|bankkártya\w*|kártyaszám\w*)", text):
            raise ToolError("titkot (jelszó, PIN, kulcs, kártyaszám) nem jegyzek meg – azt a Gépház titoktára kezeli")
        r = mem.remember(ag or "alfred", space, text, origin="user")
        who = "rólad" if space == "rolam" else (labels.get(ag, ag) + " emlékei közé" if space == "agent" else "a döntésnaplóba")
        extra = say_kind(r)
        return {"text": (extra if r.get("kind") == "felesleges" else f"Megjegyeztem {who}: „{' '.join(text.split())}”. {extra}").strip()}

    def t_review(days=7, agent=""):
        ag = agent_id(agent)
        rows = mem.listing()
        rol = [r for r in rows if r["ns"] == "rolam" and r["status"] == "approved"]
        agm = [r for r in rows if r["ns"] in ("agent", "decision") and r["status"] == "approved" and (not ag or r["agent"] == ag)]
        pend = [r for r in rows if r["status"] == "pending"]
        out = []
        if not ag:
            out.append("Rólad:" + ("".join(f"\n• {r['text']}" for r in rol[:15]) if rol else " még semmit – mondd: „jegyezd meg rólam: …”"))
        if agm:
            out.append("Ügynökök és döntések:" + "".join(f"\n• {labels.get(r['agent'], r['agent'])}{' (döntés)' if r['ns'] == 'decision' else ''}: {r['text']}" for r in agm[:20]))
        if pend:
            out.append(f"Jóváhagyásra vár {len(pend)} javasolt emlék – Emlékek oldal.")
        out.append("Szerkesztés, törlés, export: Emlékek oldal (vagy „exportáld az emlékeket”).")
        return {"text": "\n\n".join(out)}

    def t_export():
        if output is None:
            raise ToolError("nincs Kimenet mappa")
        md = mem.export_markdown(labels)
        dst = output.reserve("Alfréd emlékei.md")
        with open(dst, "w", encoding="utf-8") as f:
            f.write(md)
        return {"text": f"Exportáltam (a pénzügyi rész nélkül): {dst}", "file": dst}

    def t_decision(text, agent=""):
        return t_remember(text, agent or "alfred", "decision")

    def t_decisions(query=""):
        rows = [r for r in mem.listing(ns="decision") if r["status"] == "approved" and (not query or _fold(query) in _fold(r["text"]))]
        if not rows:
            return {"text": "A döntésnapló üres. („döntés: az Acme GmbH-val angolul levelezünk”)"}
        return {"text": "Döntésnapló (ezeket nem kérdezem újra; küldés/törlés ettől még jóváhagyással megy):\n" +
                        "\n".join(f"• {r['ts'][:10]} {labels.get(r['agent'], r['agent'])}: {r['text']}" for r in rows[:30])}

    tb.add(Tool("memory.remember", "megjegyzés: rólam (alap), egy ügynöknek (agent) vagy döntésként (ns=decision) – text", "write",
                {"text": (str, True), "agent": (str, False), "ns": (str, False)}, t_remember, sensitive=True))
    tb.add(Tool("memory.review", "mit tud rólam az Alfréd és az ügynökök (days?, agent?)", "read",
                {"days": (int, False), "agent": (str, False)}, t_review, sensitive=True))
    tb.add(Tool("memory.export", "emlékek exportja Markdownba (Obsidianban is megnyitható) – a pénzügyi rész nélkül", "write", {}, t_export, sensitive=True))
    tb.add(Tool("decision.add", "döntés rögzítése, amit nem kell újra megkérdezni (text, agent?) – jogot nem ad", "write",
                {"text": (str, True), "agent": (str, False)}, t_decision, sensitive=True))
    tb.add(Tool("decision.list", "döntésnapló (query?)", "read", {"query": (str, False)}, t_decisions, sensitive=True))
