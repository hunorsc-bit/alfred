"""UI-80 F2: egységes ikoncsalád (24×24, egy path, stroke=currentColor, 1,75 vonal, kerek végek).

Források: az ügynök- és a navigációs ikonok a docs/terv/8.0-ui-ux-terv.md 6.2 és 6.3 JSON-jából; a felület
eszköz-ikonjai a 7.0-s IC-készletből egy path-szá fűzve, ugyanazzal a vonalvastagsággal rajzolva.
Saját kód, külső ikonkönyvtár nincs (A5).
"""
import json

STROKE = 1.75

AGENT_ICONS = {
    'alfred': 'M4.3 6.5a2.2 2.2 0 1 0 4.4 0a2.2 2.2 0 1 0 -4.4 0M15.3 6.5a2.2 2.2 0 1 0 4.4 0a2.2 2.2 0 1 0 -4.4 0M5 13a7 7 0 1 0 14 0a7 7 0 1 0 -14 0M9.5 12h.01M14.5 12h.01M10.5 16h3',
    'friday': 'M9 3h6v3H9zM7 4.5H5V21h14V4.5h-2M8.5 13l2.5 2.5 4.5-5',
    'chronos': 'M4 6h16v14H4zM4 10h16M8 3v5M16 3v5',
    'pepper': 'M3 6h18v12H3zM3 7l9 6 9-6',
    'szerkeszto': 'M4 20h4L19 9l-4-4L4 16zM14 6l4 4',
    'shuri': 'M3 5h11v8H8l-5 3.5zM14 9h7v8.5L17 15h-5v-2M6 11l2.5-4.5L11 11M7 9.5h3',
    'herald': 'M9 6a3 3 0 0 1 6 0v5a3 3 0 0 1-6 0zM5 11a7 7 0 0 0 14 0M12 18v3',
    'oracle': 'M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1',
    'athena': 'M3 8h18v12H3zM8 8V5h8v3M3 13h18',
    'hawkeye': 'M2 4h2.5l2.5 11h11.5L21 7.5H6M7.7 19.5a1.3 1.3 0 1 0 2.6 0a1.3 1.3 0 1 0 -2.6 0M15.7 19.5a1.3 1.3 0 1 0 2.6 0a1.3 1.3 0 1 0 -2.6 0',
    'kassza': 'M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6M9 16h3',
    'zeus': 'M5.5 8a3.5 3.5 0 1 0 7 0a3.5 3.5 0 1 0 -7 0M2.5 20a6.5 6.5 0 0 1 13 0M16 4.5a3.5 3.5 0 0 1 0 7M18 14.5a6.5 6.5 0 0 1 3.5 5.5',
    'stark': 'M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6',
    'docops': 'M4 8V4h4M16 4h4v4M20 16v4h-4M8 20H4v-4M7 12h10',
    'rocket': 'M4 20h16M7 16v-5M12 16V6M17 16V9',
    'spectre': 'M12 4v16M8 20h8M5 7h14M5 7l-3 6a3 3 0 0 0 6 0zM19 7l-3 6a3 3 0 0 0 6 0z',
    'steve': 'M8 8l-4 4 4 4M16 8l4 4-4 4M13.5 5l-3 14',
    'archivum': 'M2 5h7a3 3 0 0 1 3 3v12a2 2 0 0 0-2-2H2zM22 5h-7a3 3 0 0 0-3 3v12a2 2 0 0 1 2-2h8z',
    'rose': 'M4 11a7 7 0 1 0 14 0a7 7 0 1 0 -14 0M20 20l-4-4',
    'thor': 'M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9V16h7v-2.1A6 6 0 0 0 12 3z',
    'fury': 'M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.5-7 10-7 10z',
    'hercules': 'M12 3c1 3 5 5 5 10a5 5 0 0 1-10 0c0-2 1-3.5 2-4.5 0 2 1 3 2 3 0-3-1-5 1-8.5z',
    'jerome': 'M9 18V5l11-2v13M3 18a3 3 0 1 0 6 0a3 3 0 1 0 -6 0M14 16a3 3 0 1 0 6 0a3 3 0 1 0 -6 0',
    'banner': 'M7 7h10v10H7zM10 10h4v4h-4zM9 3v4M15 3v4M9 17v4M15 17v4M3 9h4M3 15h4M17 9h4M17 15h4',
    'hulk': 'M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.4-.6-.6-2.4z',
    'jarvis': 'M3 4h18v12H3zM8 20h8M12 16v4M10 7.5l4.5 2.5-2 .6-1 2z',
    'sentinel': 'M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6zM9 12l2 2 4-4',
    'forge': 'M3 12a9 9 0 1 0 18 0a9 9 0 1 0 -18 0M12 7v5l3 2',
    'ultron': 'M3 12h4l2-5 4 10 2-5h6',
    'quicksilver': 'M3 7h13v11H3zM3 8l6.5 4.5L16 8M17.5 6a2 2 0 1 0 4 0a2 2 0 1 0 -4 0',
    'mimir': 'M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3zM5 17a3 3 0 0 1 3-3h11M9 8h6',
    'storm': 'M7 18a4 4 0 0 1-.5-8 5.5 5.5 0 0 1 10.6 1.5A3.3 3.3 0 0 1 17 18zM8 21l1-1.5M12 21l1-1.5M16 21l1-1.5',
    'falcon': 'M3 17l6-6 4 4 8-8M15 7h6v6',
    'sherlock': 'M4 5h13v14H6a2 2 0 0 1-2-2zM17 9h3v8a2 2 0 0 1-2 2M7 9h7M7 12h7M7 15h4',
    'atlas': 'M5 9h14M5 15h14M10 4L8 20M16 4l-2 16',
    'scout': 'M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6-10-6-10-6zM9 12a3 3 0 1 0 6 0a3 3 0 1 0 -6 0',
    'wong': 'M20 11a8 8 0 0 0-14.3-4.5L4 8M4 4v4h4M4 13a8 8 0 0 0 14.3 4.5L20 16M20 20v-4h-4',
    'antman': 'M3 6h6l2 2h10v11H3zM12 11v5M9.5 13.5L12 16l2.5-2.5',
}

NAV_ICONS = {
    'ma': 'M3 11l9-7 9 7M5 10v10h14V10M10 20v-6h4v6',
    'rad-var': 'M4 4h16v12H8l-4 4zM9 9h6M9 12h4',
    'beszelgetes': 'M4 5h16v11H9l-5 4z',
    'munka': 'M3 8h18v12H3zM8 8V5h8v3M3 13h18',
    'tudas': 'M2 5h7a3 3 0 0 1 3 3v12a2 2 0 0 0-2-2H2zM22 5h-7a3 3 0 0 0-3 3v12a2 2 0 0 1 2-2h8z',
    'eletem': 'M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.5-7 10-7 10z',
    'figyelok': 'M3 12a9 9 0 1 0 18 0a9 9 0 1 0 -18 0M12 7v5l3 2',
    'gep': 'M7 7h10v10H7zM10 10h4v4h-4zM9 3v4M15 3v4M9 17v4M15 17v4M3 9h4M3 15h4M17 9h4M17 15h4',
}

UI_ICONS = {
    'agents': 'M6 6h12v12H6zM9 9h6v6H9zM9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3',
    'alert': 'M12 3 2 20h20zM12 10v4M12 17.5v.5',
    'arrow': 'M7 17 17 7M8 7h9v9',
    'bell': 'M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9M13.7 21a2 2 0 0 1-3.4 0',
    'bolt': 'M13 2 4 14h7l-1 8 9-12h-7z',
    'boot': 'M12 2v6M12 16v6M4.9 4.9l4.2 4.2M14.9 14.9l4.2 4.2M2 12h6M16 12h6',
    'brief': 'M12 3v2M4.2 7.2l1.4 1.4M19.8 7.2l-1.4 1.4M7 17a5 5 0 1 1 10 0M3 17h18M6 21h12',
    'buy': 'M3 4h2l2.4 11.2a2 2 0 0 0 2 1.6h7.7a2 2 0 0 0 2-1.5L21 8H6.2M10 21a1 1 0 1 0 0-2 1 1 0 0 0 0 2zM17 21a1 1 0 1 0 0-2 1 1 0 0 0 0 2z',
    'cal': 'M4 6h16v14H4zM4 10h16M8 3v4M16 3v4',
    'calendar': 'M4 6h16v14H4zM4 10h16M8 3v4M16 3v4',
    'chat': 'M4 5h16v11H9l-5 4z',
    'hud80': 'M3 5h18v11H3zM8 20h8M12 16v4M9 10.5a3 3 0 1 0 6 0 3 3 0 0 0-6 0',
    'paper': 'M4 5h13v14H6a2 2 0 0 1-2-2zM17 8h3v9a2 2 0 0 1-2 2M7 9h7M7 12h7M7 15h4',
    'talk': 'M4 5h16v11H9l-5 4zM8 10h8',
    'squad': 'M6 12h4M8 10v4M15 11h.01M17 13h.01M7 7h10a5 5 0 0 1 5 5v1a4 4 0 0 1-7 2.6L14 15h-4l-1 .6A4 4 0 0 1 2 13v-1a5 5 0 0 1 5-5z',
    'check': 'M5 12.5l4.5 4.5L19 7',
    'cpu': 'M6 6h12v12H6zM9 9h6v6H9z',
    'home': 'M3 11l9-7 9 7M5 10v10h14V10M10 20v-6h4v6',
    'hud': 'M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18zM12 8.2a3.8 3.8 0 1 0 0 7.6a3.8 3.8 0 0 0 0-7.6zM12 0.8v3M12 20.2v3M0.8 12h3M20.2 12h3',
    'inbox': 'M3 13l3-8h12l3 8M3 13v6h18v-6M3 13h5l1 3h6l1-3h5',
    'kb': 'M4 4h7a3 3 0 0 1 3 3v13a2 2 0 0 0-2-2H4zM20 4h-7a3 3 0 0 0-3 3v13a2 2 0 0 1 2-2h8z',
    'kiosk': 'M3 5h18v11H3zM8 20h8M12 16v4',
    'know': 'M2 5h7a3 3 0 0 1 3 3v12a2 2 0 0 0-2-2H2zM22 5h-7a3 3 0 0 0-3 3v12a2 2 0 0 1 2-2h8z',
    'mem': 'M12 3a7 7 0 0 0-4 12.7V19h8v-3.3A7 7 0 0 0 12 3zM9 22h6',
    'mic': 'M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM5 11a7 7 0 0 0 14 0M12 18v3',
    'moon': 'M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z',
    'more': 'M5 12h.01M12 12h.01M19 12h.01',
    'news': 'M4 5h13v14H6a2 2 0 0 1-2-2zM17 9h3v8a2 2 0 0 1-2 2M7 9h7M7 12h7M7 15h4',
    'notes': 'M6 3h9l4 4v14H6zM14 3v5h5M9 13h7M9 17h5',
    'planner': 'M12 7v5l3 2M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z',
    'plus': 'M12 5v14M5 12h14',
    'rad': 'M4 4h16v12H8l-4 4zM9 9h6M9 12h4',
    'reports': 'M4 19.5A2.5 2.5 0 0 1 6.5 17H20M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z',
    'search': 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM21 21l-4.3-4.3',
    'send': 'M22 2 11 13M22 2l-7 20-4-9-9-4z',
    'settings': 'M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1M15 4v4M9 10v4M17 16v4',
    'spk': 'M4 9h4l5-4v14l-5-4H4zM16 9a4 4 0 0 1 0 6M18.5 6.5a8 8 0 0 1 0 11',
    'stop': 'M6 6h12v12H6z',
    'sun': 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4',
    'sys': 'M7 7h10v10H7zM10 10h4v4h-4zM9 3v4M15 3v4M9 17v4M15 17v4M3 9h4M3 15h4M17 9h4M17 15h4',
    'tasks': 'M9 11l3 3 8-8M20 12v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h9',
    'team': 'M12 4a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM5.5 20a6.5 6.5 0 0 1 13 0M4 8a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM20 8a2 2 0 1 0 0 4 2 2 0 0 0 0-4z',
    'tools': 'M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.4-.6-.6-2.4z',
    'trash': 'M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14',
    'universe': 'M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM2 12c3-2 7-3 10-3s7 1 10 3c-3 2-7 3-10 3S5 14 2 12zM5 5h.01M19 6h.01M18 19h.01M6 18h.01',
    'work': 'M3 8h18v12H3zM8 8V5h8v3M3 13h18',
    'world': 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c3.2 3 3.2 15 0 18M12 3c-3.2 3-3.2 15 0 18',
    'widgets': 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z',
}

ICONS80 = {**UI_ICONS, **{"nav-" + k: v for k, v in NAV_ICONS.items()}, **{"ag-" + k: v for k, v in AGENT_ICONS.items()}}

ICON80_JS = (
    "\n/* ---------- UI-80 F2: ikoncsalád ---------- */\n"
    "const ICONS80=" + json.dumps(ICONS80, ensure_ascii=False, separators=(",", ":")) + ";\n"
    # dekoratív ikon: aria-hidden; felirattal (label) role=img + aria-label
    "function ico80(n,s,label){s=s||20;const v=document.createElementNS(NS,'svg');"
    "const d=ICONS80[n]||(IC[n]||[]).join('');"
    "for(const [k,x] of Object.entries({viewBox:'0 0 24 24',width:s,height:s,fill:'none',stroke:'currentColor','stroke-width':" + str(STROKE) + ","
    "'stroke-linecap':'round','stroke-linejoin':'round',class:'i80'}))v.setAttribute(k,x);"
    "if(label){v.setAttribute('role','img');v.setAttribute('aria-label',label)}else v.setAttribute('aria-hidden','true');"
    "if(d){const p=document.createElementNS(NS,'path');p.setAttribute('d',d);v.appendChild(p)}return v}\n"
    "ico=function(n,s){return ico80(n,s)};\n"
)

# A régi rajzolók (Tervező T_IC, időjárás-ábrák) is ugyanazt a vonalat kapják; a CSS felülírja a megjelenítési attribútumot.
ICON80_CSS = (
    "\n/* UI-80 F2: egy ikoncsalád */\n"
    "svg[viewBox='0 0 24 24'][stroke=currentColor],svg.i80{stroke-width:" + str(STROKE) + ";stroke-linecap:round;stroke-linejoin:round}\n"
)


def sprite_svg() -> str:
    """U1 (#73): az ikoncsalád egy SVG-fájlban (brand/ikonkeszlet.svg) – <symbol>-onként, szkript és külső hivatkozás nélkül."""
    rows = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="%s" '
            'stroke-linecap="round" stroke-linejoin="round">' % STROKE,
            "<!-- Alfréd ikoncsalád: 24×24, %s vonal, kerek végek, currentColor. Generálva: python -m alfred.ui80_icons -->" % STROKE]
    for name in sorted(ICONS80):
        rows.append(f'<symbol id="{name}" viewBox="0 0 24 24"><path d="{ICONS80[name]}"/></symbol>')
    rows.append("</svg>")
    return "\n".join(rows) + "\n"


SPRITE_PATH = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),
                                         "brand", "ikonkeszlet.svg")

if __name__ == "__main__":
    with open(SPRITE_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(sprite_svg())
    print(f"{len(ICONS80)} ikon → {SPRITE_PATH}")
