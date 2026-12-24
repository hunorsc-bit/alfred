"""Nyomkövetés és hatékonysági mérőszámok a `traces` táblából (kérésenként egy sor).

Mit mér: a kérés teljes idejét, a modell (Ollama) hívásainak számát, idejét és tokenjeit, az útvonalat, a hívott
eszközöket, a jóváhagyás állapotát. Amit NEM tud mérni: az energiafogyasztást (a gépnek nincs ilyen szenzora, amit
az Alfréd olvasni tudna) – ezért idő, token/mp és (a HUD-on) CPU-hő a mérőszám. Csak olvas; hálózatot nem hív.
"""

import statistics
from datetime import timedelta

KIND_LABEL = {"command": "parancs", "intent": "szabály", "agent": "ügynök", "chat": "beszélgetés",
              "clarify": "visszakérdezés", "approval": "jóváhagyás", "slot": "hiányzó adat", "wizard": "varázsló"}
APPR_LABEL = {"requested": "jóváhagyást kért", "granted": "jóváhagyva", "denied": "elutasítva"}


def _p(vals, q):
    if not vals:
        return 0
    s = sorted(vals)
    return s[min(len(s) - 1, int(round(q * (len(s) - 1))))]


def fmt_ms(ms) -> str:
    ms = int(ms or 0)
    return f"{ms} ms" if ms < 1000 else f"{ms / 1000:.1f} s"


def trace_text(store, n: int = 10) -> str:
    n = max(1, min(int(n or 10), 40))
    rows = store.traces(n)
    if not rows:
        return "Még nincs nyomkövetési bejegyzés."
    L = [f"Nyomkövetés – az utolsó {len(rows)} kérés (a legújabb elöl):"]
    for r in rows:
        route = KIND_LABEL.get(r["kind"], r["kind"] or "?") + (f":{r['name']}" if r["name"] else "")
        mark = "✔" if r["ok"] else "✖"
        L.append(f"#{r['id']} {r['ts'][11:19]} {mark} {route} · {fmt_ms(r['ms'])}")
        L.append(f"    „{r['text'][:90]}”")
        bits = []
        if r["tools"]:
            bits.append("eszköz: " + ", ".join(t["tool"] + ("" if t["ok"] else " ✖") for t in r["tools"]))
        if r["approval"]:
            bits.append(APPR_LABEL.get(r["approval"], r["approval"]))
        if r["llm_calls"]:
            tps = f", {r['tokens'] / (r['llm_ms'] / 1000):.1f} tok/mp" if r["tokens"] and r["llm_ms"] else ""
            bits.append(f"modell: {r['llm_calls']} hívás, {fmt_ms(r['llm_ms'])}{tps}")
        else:
            bits.append("modell nélkül")
        if r["err"]:
            bits.append("hiba: " + r["err"])
        L.append("    " + " · ".join(bits))
    return "\n".join(L)


def summary(store, clock, days: int = 1) -> dict:
    since = (clock() - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S")
    rows = store.traces(5000, since)
    no_llm = [r for r in rows if not r["llm_calls"]]
    llm = [r for r in rows if r["llm_calls"]]
    llm_ms = sum(r["llm_ms"] for r in llm)
    tokens = sum(r["tokens"] for r in llm)
    out = {"days": days, "count": len(rows), "errors": sum(1 for r in rows if not r["ok"]),
           "rules": {"n": len(no_llm), "median": int(statistics.median([r["ms"] for r in no_llm])) if no_llm else 0,
                     "p95": _p([r["ms"] for r in no_llm], 0.95)},
           "model": {"n": len(llm), "median": int(statistics.median([r["ms"] for r in llm])) if llm else 0,
                     "p95": _p([r["ms"] for r in llm], 0.95), "calls": sum(r["llm_calls"] for r in llm),
                     "llm_ms": llm_ms, "tokens": tokens,
                     "tps": round(tokens / (llm_ms / 1000), 1) if tokens and llm_ms else 0},
           "approvals": {k: sum(1 for r in rows if r["approval"] == k) for k in ("requested", "granted", "denied")}}
    tools = {}
    for r in rows:
        for t in r["tools"]:
            tools[t["tool"]] = tools.get(t["tool"], 0) + 1
    out["top_tools"] = sorted(tools.items(), key=lambda kv: -kv[1])[:5]
    out["slowest"] = [{"id": r["id"], "ms": r["ms"], "route": (r["kind"] + (":" + r["name"] if r["name"] else "")),
                       "text": r["text"][:50]} for r in sorted(rows, key=lambda r: -r["ms"])[:3]]
    return out


def summary_text(store, clock, days: int = 1) -> str:
    s = summary(store, clock, days)
    span = "az elmúlt 24 órában" if days == 1 else f"az elmúlt {days} napban"
    if not s["count"]:
        return f"Hatékonyság: {span} még nem volt kérés."
    n = s["count"]
    share = round(100 * s["rules"]["n"] / n)
    L = [f"Hatékonyság – {span}: {n} kérés, {s['errors']} hibás.",
         f"• Szabályalapú (modell nélkül): {s['rules']['n']} kérés ({share} %), medián {fmt_ms(s['rules']['median'])}, "
         f"95. percentilis {fmt_ms(s['rules']['p95'])}",
         f"• Modellel: {s['model']['n']} kérés, medián {fmt_ms(s['model']['median'])}, 95. percentilis {fmt_ms(s['model']['p95'])}; "
         f"{s['model']['calls']} modellhívás, {fmt_ms(s['model']['llm_ms'])} modellidő"
         + (f", {s['model']['tokens']} token, {s['model']['tps']} token/mp" if s["model"]["tokens"] else "")]
    a = s["approvals"]
    L.append(f"• Jóváhagyás: {a['requested']} kérés, {a['granted']} megadva, {a['denied']} elutasítva")
    if s["top_tools"]:
        L.append("• Leggyakoribb eszközök: " + ", ".join(f"{k} ×{v}" for k, v in s["top_tools"]))
    if s["slowest"]:
        L.append("• Leglassabbak: " + "; ".join(f"#{x['id']} {x['route']} {fmt_ms(x['ms'])}" for x in s["slowest"]))
    L.append("Energiafogyasztást nem mérek (nincs hozzá szenzor); a CPU-hő a HUD-on látszik. "
             "A részletek: „nyomkövetés” (/nyomkovetes).")
    return "\n".join(L)
