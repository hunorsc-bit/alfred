"""Reggeli beszámoló+ („6 ötlet”, a videó „Personal assistant” pontja): időjárás és emberek blokk – modell és hálózat nélkül.

- Időjárás: a Storm gyorsítótárából (a csempe adata), friss lekérés nincs; ha nincs város vagy adat, a blokk elmarad.
- Emberek: a mai és a 7 napon belüli születésnapok, valamint a régóta nem hívott kapcsolatok (Fury, helyben).
A teendők, naptár, levelek és hírek blokkja a meglévő Digest/Brief része; a leveleknél válasz-tervezetet ajánl (csak piszkozat).
"""


def weather_line(tile: dict) -> str:
    if not tile or not tile.get("configured") or not tile.get("ok"):
        return ""
    now, days = tile.get("now") or {}, tile.get("days") or []
    d0 = days[0] if days and days[0].get("dow") == "Ma" else None
    out = f"{tile.get('place') or tile.get('city')}: most {round(now['temp'])}°, {now.get('text', '')}" if "temp" in now else \
        f"{tile.get('place') or tile.get('city')}"
    if d0:
        out += f"; ma {round(d0['min'])}…{round(d0['max'])}°, {d0['text']}"
        if d0.get("rain_p"):
            out += f", eső {d0['rain_p']}%"
    lines = [out]
    for a in (tile.get("alerts") or [])[:2]:
        lines.append(f"⚠ {a.get('text', '')} (nem hivatalos)")
    if tile.get("outfit"):
        lines.append("Öltözet: " + ", ".join(tile["outfit"][:4]))
    if tile.get("age_min") and tile["age_min"] > 180:
        lines.append(f"(tárolt adat, {tile['age_min'] // 60} órája frissült)")
    return "\n".join(lines)


def people_line(due: list, bdays: list) -> str:
    lines = []
    for b in bdays[:3]:
        when = "MA" if b["in_days"] == 0 else ("holnap" if b["in_days"] == 1 else f"{b['in_days']} nap múlva")
        lines.append(f"🎂 {b['name']} születésnapja {when}" + (f" ({b['age']} éves)" if b.get("age") else ""))
    for d in due[:3]:
        lines.append(f"📞 {d['name']} – " + ("még nem beszéltetek" if d.get("never") else f"{d['since']} napja beszéltetek"))
    return "\n".join(lines)
