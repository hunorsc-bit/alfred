"""UI-80 F1: design tokenek és téma-motor (docs/terv/8.0-ui-ux-terv.md, 5.1–5.3 és 6.1).

A THEMES a terv 6.1-es JSON-jából van átvéve (gépi másolás, nem kézi gépelés); a CSS ebből generálódik.
A régi változók (--card, --soft, --accSoft, --acc2, --dark) a téma tokenjeire képződnek le, így a meglévő nézetek nem törnek.
A betűk helyben, vendorolva (app/alfred/fonts, OFL), Google Fonts hivatkozás nincs.
"""
import os

FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")

# A terv 6.1-es JSON-ja (10 téma) – forrás: docs/terv/8.0-ui-ux-terv.md
THEMES = [{'name': 'Mica',
  'layout': 'sidebar',
  'bg': '#f3f5f8',
  'surf': '#ffffff',
  'surf2': '#eef2f6',
  'line': '#dbe3ea',
  'text': '#1b2733',
  'muted': '#576D7F',
  'acc': '#0067C0',
  'onAcc': '#ffffff',
  'acc2': '#e3eefa',
  'accInk': '#0067C0',
  'warn': '#c2410c',
  'ok': '#15803d',
  'font': 'Inter',
  'head': 'Inter',
  'mono': 'JetBrains Mono',
  'r': 8,
  'rs': 6,
  'hw': 700,
  'case': 'none',
  'navBg': '#e8edf2',
  'cmdBg': '#ffffff',
  'cmdText': '#1b2733',
  'border': '1px solid #dbe3ea',
  'shadow': '0 1px 2px rgba(27,39,51,.06)',
  'navLine': '1px solid #dbe3ea',
  'blur': 'none',
  'id': 'mica',
  'label': 'Mica (Windows 11)',
  'source': 'Fluent 2 (inspiráció) · Szabály 17: kékes semlegesek · Inter · Lucide',
  'purpose': 'A Windows 11 saját nyelve: Alfréd a Legion Gón natív alkalmazásnak hat.'},
 {'name': 'Grafit menta',
  'layout': 'rail',
  'bg': '#1c1d21',
  'surf': '#25272C',
  'surf2': '#2f3237',
  'line': '#3a3d44',
  'text': '#eef1f3',
  'muted': '#a3abb3',
  'acc': '#B8F7E4',
  'onAcc': '#16231f',
  'acc2': '#2c3b37',
  'accInk': '#B8F7E4',
  'warn': '#fb923c',
  'ok': '#4ade80',
  'font': 'Geist',
  'head': 'Geist',
  'mono': 'JetBrains Mono',
  'r': 16,
  'rs': 10,
  'hw': 700,
  'case': 'none',
  'navBg': '#17181b',
  'cmdBg': '#25272C',
  'cmdText': '#eef1f3',
  'border': '1px solid #34373d',
  'shadow': 'none',
  'navLine': '1px solid #2a2c31',
  'blur': 'none',
  'id': 'grafitmenta',
  'label': 'Grafit menta (sötét)',
  'source': 'Színpár: Sky Mint + Graphite (12,4:1) · Geist · ikonsáv',
  'purpose': 'Nyugodt esti alaptéma, kevés fénnyel; a menta csak a fő műveleten.'},
 {'name': 'Türkiz fókusz',
  'layout': 'top',
  'bg': '#F0FDFA',
  'surf': '#ffffff',
  'surf2': '#e3f6f2',
  'line': '#c5ebe4',
  'text': '#0F172A',
  'muted': '#3f5a5a',
  'acc': '#0F766E',
  'onAcc': '#ffffff',
  'acc2': '#ccfbf1',
  'accInk': '#0F766E',
  'warn': '#c2410c',
  'ok': '#15803d',
  'font': 'Work Sans',
  'head': 'Outfit',
  'mono': 'JetBrains Mono',
  'r': 14,
  'rs': 10,
  'hw': 700,
  'case': 'none',
  'navBg': '#ffffff',
  'cmdBg': '#ffffff',
  'cmdText': '#0F172A',
  'border': '1px solid #c5ebe4',
  'shadow': '0 4px 14px rgba(15,118,110,.06)',
  'navLine': '1px solid #c5ebe4',
  'blur': 'none',
  'id': 'turkizfokusz',
  'label': 'Türkiz fókusz',
  'source': 'ui-ux-pro-max paletta: Productivity Tool (türkiz + narancs) · Outfit + Work Sans (Geometric Modern) · felső menü',
  'purpose': 'Munkanapokra: friss, koncentrált, sok levegővel.'},
 {'name': 'Okosotthon éj',
  'layout': 'rail',
  'bg': '#0F172A',
  'surf': '#1E293B',
  'surf2': '#273449',
  'line': '#334155',
  'text': '#f1f5f9',
  'muted': '#a5b4c8',
  'acc': '#22C55E',
  'onAcc': '#0F172A',
  'acc2': '#16352a',
  'accInk': '#4ade80',
  'warn': '#fb923c',
  'ok': '#22C55E',
  'font': 'Fira Sans',
  'head': 'Fira Sans',
  'mono': 'Fira Code',
  'r': 18,
  'rs': 12,
  'hw': 700,
  'case': 'none',
  'navBg': '#0b1222',
  'cmdBg': '#1E293B',
  'cmdText': '#f1f5f9',
  'border': '1px solid #2b3a52',
  'shadow': '0 12px 30px rgba(0,0,0,.35)',
  'navLine': '1px solid #1e293b',
  'blur': 'none',
  'id': 'okosotthon',
  'label': 'Okosotthon éj',
  'source': 'ui-ux-pro-max paletta: Smart Home/IoT Dashboard · Fira Sans + Fira Code (Dashboard Data) · Spatial UI rétegzés 3D nélkül',
  'purpose': 'Rétegzett, lebegő panelek: a Kijelző mód és a gépállapot természetes otthona.'},
 {'name': 'Arany',
  'layout': 'sidebar',
  'bg': '#15130f',
  'surf': '#1f1c16',
  'surf2': '#29251d',
  'line': '#3a342a',
  'text': '#f6f1e7',
  'muted': '#b8ae9c',
  'acc': '#F59E0B',
  'onAcc': '#1a1406',
  'acc2': '#3a2d12',
  'accInk': '#fbbf24',
  'warn': '#a78bfa',
  'ok': '#84cc16',
  'font': 'Inter',
  'head': 'Outfit',
  'mono': 'JetBrains Mono',
  'r': 12,
  'rs': 8,
  'hw': 700,
  'case': 'none',
  'navBg': '#110f0c',
  'cmdBg': '#1f1c16',
  'cmdText': '#f6f1e7',
  'border': '1px solid #332e25',
  'shadow': 'none',
  'navLine': '1px solid #2a261f',
  'blur': 'none',
  'id': 'arany',
  'label': 'Arany (prémium sötét)',
  'source': 'ui-ux-pro-max paletta: Fintech (borostyán + ibolya) meleg sötét alapra igazítva · Outfit + Inter',
  'purpose': 'Pénzügyi napokra: számlák, árfolyam, beszerzés – komoly, de meleg.'},
 {'name': 'Napló',
  'layout': 'top',
  'bg': '#FFFBEB',
  'surf': '#fffdf6',
  'surf2': '#fbf0d2',
  'line': '#eadfbf',
  'text': '#2a1d0c',
  'muted': '#6b5a3e',
  'acc': '#92400E',
  'onAcc': '#ffffff',
  'acc2': '#fde7c4',
  'accInk': '#92400E',
  'warn': '#b42318',
  'ok': '#4d7c0f',
  'font': 'Inter',
  'head': 'Newsreader',
  'mono': 'JetBrains Mono',
  'r': 6,
  'rs': 4,
  'hw': 600,
  'case': 'none',
  'navBg': '#fff7df',
  'cmdBg': '#fffdf6',
  'cmdText': '#2a1d0c',
  'border': '1px solid #eadfbf',
  'shadow': 'none',
  'navLine': '1px solid #eadfbf',
  'blur': 'none',
  'id': 'naplo',
  'label': 'Napló (meleg papír)',
  'source': 'ui-ux-pro-max paletta: Diary & Journal · Newsreader + Inter · Minimalism (Stílusok: Igen)',
  'purpose': 'Reggelekre és esti zárásra: olvasós, nyugodt, papírszerű.'},
 {'name': 'Nagy kontraszt',
  'layout': 'top',
  'bg': '#ffffff',
  'surf': '#ffffff',
  'surf2': '#eef2f7',
  'line': '#0F172A',
  'text': '#0F172A',
  'muted': '#334155',
  'acc': '#075985',
  'onAcc': '#ffffff',
  'acc2': '#e0f2fe',
  'accInk': '#075985',
  'warn': '#b42318',
  'ok': '#15803d',
  'font': 'Atkinson Hyperlegible Next',
  'head': 'Atkinson Hyperlegible Next',
  'mono': 'JetBrains Mono',
  'r': 6,
  'rs': 6,
  'hw': 800,
  'case': 'none',
  'navBg': '#ffffff',
  'cmdBg': '#ffffff',
  'cmdText': '#0F172A',
  'border': '2px solid #0F172A',
  'shadow': 'none',
  'navLine': '2px solid #0F172A',
  'blur': 'none',
  'id': 'nagykontraszt',
  'label': 'Nagy kontraszt',
  'source': 'ui-ux-pro-max: Government/Public Service · Atkinson Hyperlegible Next · WCAG 2.2, Szabály 28 és 30',
  'purpose': 'Akadálymentes téma: erős keretek, nagy kontraszt, távolról is olvasható.'},
 {'name': 'Puha kerek',
  'layout': 'sidebar',
  'bg': '#f4f0ff',
  'surf': '#ffffff',
  'surf2': '#efe8ff',
  'line': '#e3d9ff',
  'text': '#241a4d',
  'muted': '#5b4f86',
  'acc': '#583DF5',
  'onAcc': '#ffffff',
  'acc2': '#E8DEFF',
  'accInk': '#583DF5',
  'warn': '#c2410c',
  'ok': '#15803d',
  'font': 'Nunito Sans',
  'head': 'Varela Round',
  'mono': 'JetBrains Mono',
  'r': 24,
  'rs': 16,
  'hw': 700,
  'case': 'none',
  'navBg': '#ffffff',
  'cmdBg': '#ffffff',
  'cmdText': '#241a4d',
  'border': '1px solid #ece4ff',
  'shadow': '0 8px 24px rgba(88,61,245,.10)',
  'navLine': '1px solid #ece4ff',
  'blur': 'none',
  'id': 'puhakerek',
  'label': 'Puha kerek',
  'source': 'Színpár: Electric Indigo + Soft Lilac (4,8:1) · Varela Round + Nunito Sans (Soft Rounded)',
  'purpose': 'Barátságos, lekerekített – az agyaghatás hangulata a túlzásai nélkül.'},
 {'name': 'Neon labor',
  'layout': 'rail',
  'bg': '#160b38',
  'surf': '#2D1B69',
  'surf2': '#3a2680',
  'line': '#4a3596',
  'text': '#f3f0ff',
  'muted': '#cbc0e6',
  'acc': '#C8FF3D',
  'onAcc': '#2D1B69',
  'acc2': '#3a2680',
  'accInk': '#C8FF3D',
  'warn': '#ff7a59',
  'ok': '#C8FF3D',
  'font': 'Geist',
  'head': 'JetBrains Mono',
  'mono': 'JetBrains Mono',
  'r': 3,
  'rs': 2,
  'hw': 700,
  'case': 'uppercase',
  'navBg': '#10082a',
  'cmdBg': '#2D1B69',
  'cmdText': '#f3f0ff',
  'border': '1px solid #4a3596',
  'shadow': 'none',
  'navLine': '1px solid #2D1B69',
  'blur': 'none',
  'id': 'neonlabor',
  'label': 'Neon labor',
  'source': 'Színpár: Neon Lime + Violet Ink (12,1:1) · JetBrains Mono címek · éles sarkok',
  'purpose': 'Fejlesztői és „labor” hangulat: Steve, Sentinel, naplók – a Jarvis HUD testvére.'},
 {'name': 'Orchidea üveg',
  'layout': 'top',
  'bg': 'radial-gradient(700px 480px at 15% 10%, rgba(228,108,255,.5), transparent 70%), radial-gradient(600px 480px at 90% 90%, rgba(88,61,245,.5), '
        'transparent 70%), #2E0F35',
  'surf': '#1d0d22',
  'surf2': '#2a1530',
  'line': 'rgba(255,255,255,.16)',
  'text': '#ffffff',
  'muted': '#d6c4dd',
  'acc': '#E46CFF',
  'onAcc': '#2E0F35',
  'acc2': '#3d1a45',
  'accInk': '#f0b3ff',
  'warn': '#ff8a3d',
  'ok': '#86efac',
  'font': 'Geist',
  'head': 'Geist',
  'mono': 'JetBrains Mono',
  'r': 20,
  'rs': 12,
  'hw': 800,
  'case': 'none',
  'navBg': 'rgba(46,15,53,.5)',
  'cmdBg': '#ffffff',
  'cmdText': '#1d0f22',
  'border': '1px solid rgba(255,255,255,.12)',
  'shadow': '0 16px 40px rgba(20,0,30,.35)',
  'navLine': '1px solid rgba(255,255,255,.18)',
  'blur': 'blur(22px) saturate(1.4)',
  'id': 'orchideauveg',
  'label': 'Orchidea üveg',
  'source': 'Színpár: Electric Orchid + Deep Plum (6,4:1) · Liquid Glass csak a felső sávon (Stílusok: Részben, tömör tartalékkal)',
  'purpose': 'A Fekete lyuk téma utódja: éjszakai, látványos, de a tartalom tömör kártyán.'}]

LEGACY = {"light": "mica", "dark": "grafitmenta"}          # régi data-theme értékek
DEFAULT_LIGHT, DEFAULT_DARK = "mica", "grafitmenta"        # A4: rendszer szerint
SOLID_BG = {"orchideauveg": "#2E0F35"}                     # átmenetes háttér tömör tartaléka

# család -> [(fájl-előtag, súly)]; minden családhoz latin és latin-ext fájl tartozik
FONT_FILES = {
    "Inter": [("inter-{s}-wght-normal", "100 900")],
    "Geist": [("geist-{s}-wght-normal", "100 900")],
    "Work Sans": [("work-sans-{s}-wght-normal", "100 900")],
    "Outfit": [("outfit-{s}-wght-normal", "100 900")],
    "Fira Code": [("fira-code-{s}-wght-normal", "300 700")],
    "Fira Sans": [("fira-sans-{s}-400-normal", "400"), ("fira-sans-{s}-600-normal", "600"), ("fira-sans-{s}-700-normal", "700")],
    "Newsreader": [("newsreader-{s}-wght-normal", "200 800")],
    "Nunito Sans": [("nunito-sans-{s}-wght-normal", "200 1000")],
    "Varela Round": [("varela-round-{s}-400-normal", "400")],
    "Atkinson Hyperlegible Next": [("atkinson-hyperlegible-next-{s}-wght-normal", "200 800")],
    "JetBrains Mono": [("jetbrains-mono-{s}-wght-normal", "100 800")],
}
RANGES = {
    "latin": "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,"
             "U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD",
    "latin-ext": "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,"
                 "U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF",
}


def _rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def luminance(h):
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in _rgb(h)]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    x, y = sorted((luminance(a), luminance(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def is_dark(t):
    return luminance(t["surf"]) < 0.5


def font_files():
    """[(család, fájlnév, súly, alhalmaz)] – csak a ténylegesen meglévő fájlok."""
    out = []
    for fam, items in FONT_FILES.items():
        for pat, w in items:
            for sub in ("latin-ext", "latin"):
                name = pat.format(s=sub) + ".woff2"
                if os.path.exists(os.path.join(FONT_DIR, name)):
                    out.append((fam, name, w, sub))
    return out


def _stack(fam, mono=False):
    tail = "ui-monospace,monospace" if mono else "system-ui,sans-serif"
    return f"'{fam}',{tail}"


def theme_css(t):
    dark = is_dark(t)
    bg = SOLID_BG.get(t["id"], t["bg"])
    v = {
        "--bg": bg, "--surf": t["surf"], "--surf2": t["surf2"], "--line": t["line"],
        "--ink": t["text"], "--dim": t["muted"], "--acc": t["acc"], "--on-acc": t["onAcc"],
        "--acc-soft": t["acc2"], "--acc-ink": t["accInk"], "--warn": t["warn"], "--ok": t["ok"],
        "--on-warn": "#ffffff" if contrast("#ffffff", t["warn"]) >= 4.5 else "#1a1206",
        "--on-ok": "#ffffff" if contrast("#ffffff", t["ok"]) >= 4.5 else "#0b1a10",
        "--nav-bg": t["navBg"], "--cmd-bg": t["cmdBg"], "--cmd-ink": t["cmdText"],
        "--border": t["border"], "--shadow": t["shadow"], "--nav-line": t["navLine"], "--nav-blur": t["blur"],
        "--r": f"{t['r']}px", "--r-s": f"{t['rs']}px", "--hw": str(t["hw"]), "--case": t["case"],
        "--font": _stack(t["font"]), "--font-head": _stack(t["head"]), "--font-mono": _stack(t["mono"], True),
        "--layout": t["layout"],
        # régi változók leképezése (6.x–7.0 rétegek)
        "--card": "var(--surf)", "--soft": "var(--surf2)", "--accSoft": "var(--acc-soft)", "--acc2": "var(--acc)",
        "--dark": t["navBg"] if dark else t["text"],
        "color-scheme": "dark" if dark else "light",
    }
    body = ";".join(f"{k}:{val}" for k, val in v.items())
    css = f"[data-theme={t['id']}]{{{body}}}\n"
    if t["bg"] != bg:
        css += f"[data-theme={t['id']}] body{{background:{t['bg']};background-attachment:fixed}}\n"
    return css


def _font_faces():
    return "".join(f"@font-face{{font-family:'{fam}';font-style:normal;font-display:swap;font-weight:{w};"
                   f"src:url(/fonts/{name}) format('woff2');unicode-range:{RANGES[sub]}}}\n"
                   for fam, name, w, sub in font_files())


META_BG = "#000000"          # böngészősáv / PWA-háttér (manifest, meta theme-color)

BASE_CSS = """:root{--s1:4px;--s2:8px;--s3:12px;--s4:16px;--s5:24px;--s6:32px;--s7:40px;
--fs-xs:12px;--fs-s:13px;--fs-m:14px;--fs-l:16px;--fs-xl:20px;--fs-2xl:24px;--fs-3xl:30px;--fs-4xl:40px;--lh:1.45;--target:44px;
--ease-out:cubic-bezier(0.23,1,0.32,1);--t-in:250ms;--t-out:200ms;--t-press:120ms;--stagger:40ms;--stop-bg:#c52a30;--pad-a:#237032;--pad-b:#c2410c;--pad-x:#1971c2;--pad-y:#8a6a00;
--crit:#e5484d;--crit-ink:color-mix(in srgb,var(--crit) 70%,var(--ink));--on-strong:#ffffff;--info:#38bdf8;--violet:#a78bfa;--amber:#f59e0b;
--rail-ink:#c9c8d0;--rail-ink2:#b9b8c0;--rail-dim:#8c8c99;--rail-on-bg:#ffffff;--rail-on-ink:#16161a;
--hud-c:#3ee6ff;--hud-g:#4dffb0;--hud-a:#ffb347;--hud-r:#ff6b78;--hud-t:#d6f3ff;--hud-dim:#8fb6c8;--hud-on:#02141c;--hud-bg0:#0b2230;--hud-bg1:#05121b;--hud-bg2:#02080d;
--boot-bg:#05070c;--boot-ink:#cfe3ff;--boot-dim:#7f9cc9;--boot-track:#111a2b;--boot-ok:#22c55e;--boot-line:#142036;--boot-panel:#0a101c;--boot-acc:#2a6fb0;--boot-warn:#f0a020;--boot-fail:#ef4444;--boot-wait:#4b5d7a;--boot-ink2:#9fb6d9;--boot-ms:#4f6a93;--boot-log:#8aa3c8;--boot-btn:#0d1a2e;--boot-main:#1d4ed8;--boot-say:#d9f7e4;
--ks-bg0:#0b1730;--ks-bg1:#04070f;--ks-ink:#dbe7ff;--ks-dim:#8fb3ff;--ks-bad:#ff8a8a;--ks-foot:#6f8fc9;--ks-up:#bfe9ff;--map-sea:#0f1d2a;--map-land:#1e3346;--map-coast:#36536b;--map-hu:#2f5f49;--map-hu-line:#7fd1a8;--map-ink:#e8eef3;--map-dim:#b6c4cf;
--jv-c:#7fe3ff;--jv-ink:#e6faff;--jv-dim:#9fd8ea;--jv-bg:#02080f;--jv-m:#7fa9ba;--jv-glow:#0c3550;--fk-ink:#f1eaff;--fk-gold:#ffcf9a;--fk-lbl:#c9b8e8;--fk-dim:#b3a6c9;--fk-h3:#ffd9a0;--fk-h4:#ffc46b;--fk-h2:#ff9a3d;--fk-h5:#b8458a;--fk-h1:#2a0d05;--fk-bg0:#1b1030;--fk-on:#1a0f05;--fk-bg1:#05030a;
--uni-00:#000000;--uni-09:#191919;--uni-10:#1c1c1c;--uni-13:#232323;--uni-14:#262626;--uni-16:#2a2a2a;--uni-39:#666666;--uni-44:#727272;--uni-46:#777777;--uni-47:#7b7b7b;--uni-48:#7d7d7d;--uni-52:#888888;--uni-53:#8a8a8a;--uni-59:#9a9a9a;--uni-60:#9d9d9d;--uni-66:#aaaaaa;--uni-72:#bbbbbb;--uni-78:#c9c9c9;--uni-80:#cfcfcf;--uni-82:#d5d5d5;--uni-83:#d8d8d8;--uni-84:#d9d9d9;--uni-85:#dddddd;--uni-87:#e2e2e2;--uni-90:#e9e9e9;--uni-91:#ececec;--uni-92:#eeeeee;--uni-93:#f2f2f2;--uni-94:#f3f3f3;--uni-95:#f5f5f5;--uni-97:#fafafa;--uni-99:#ffffff;--uni-blue:#3b82f6;--uni-due:#e39a55;--uni-green:#22c55e;--uni-late:#ef6b55;--uni-link:#7fcf9f;--uni-link-hi:#a8f0c4;--uni-orange:#f97316;--uni-purple:#a855f7;--uni-violet:#8b5cf6;--fk-h0:#000000}
html[data-theme] body{font-family:var(--font)}
html[data-theme] h1,html[data-theme] h2,html[data-theme] h3{font-family:var(--font-head);font-weight:var(--hw);text-transform:var(--case)}
html[data-theme] code,html[data-theme] kbd,html[data-theme] pre{font-family:var(--font-mono)}
/* kiemelőszínű háttéren a szöveg a téma on-acc színe (a régi rétegek fix fehéret írtak; menta, lime, arany kiemelőn olvashatatlan) */
html[data-theme] .card.hot,html[data-theme] .me,html[data-theme] #send,html[data-theme] .nb.on,html[data-theme] .x-sheet button.on{color:var(--on-acc)}
html[data-theme] .nb.on{box-shadow:0 6px 16px color-mix(in srgb,var(--acc) 40%,transparent)}
html[data-theme] .hot .lab{color:var(--on-acc);opacity:.75}
html[data-theme] .hot .round{background:color-mix(in srgb,var(--on-acc) 16%,transparent);color:var(--on-acc)}
html[data-theme] .pill[style*="color:var(--acc)"]{background:var(--acc)!important;color:var(--on-acc)!important}
@media (prefers-reduced-motion:reduce){*{animation-duration:1ms!important;transition-duration:1ms!important}}
.t80-wrap>.x-l small{display:block}
.t80-pick{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:var(--s2);margin-top:var(--s2)}
.t80-opt{all:unset;box-sizing:border-box;cursor:pointer;border-radius:12px;padding:var(--s2);min-height:var(--target);
 display:flex;flex-direction:column;gap:6px;border:2px solid transparent;outline-offset:2px}
.t80-opt:focus-visible{outline:3px solid var(--acc)}
.t80-opt[aria-pressed=true]{border-color:var(--acc)}
.t80-opt .pv{border-radius:8px;height:56px;padding:8px;display:flex;flex-direction:column;justify-content:space-between}
.t80-opt .pv i{display:block;height:8px;border-radius:4px;width:70%}
.t80-opt .pv b{align-self:flex-start;font-size:11px;font-weight:700;border-radius:6px;padding:2px 8px}
.t80-opt .nm{font-size:var(--fs-s);font-weight:600;color:var(--ink)}
.t80-opt .ds{font-size:var(--fs-xs);color:var(--dim);line-height:1.35}
"""


def _js_themes():
    import json
    rows = [{"id": t["id"], "label": t["label"], "dark": is_dark(t), "bg": SOLID_BG.get(t["id"], t["bg"]), "surf": t["surf"],
             "text": t["text"], "muted": t["muted"], "acc": t["acc"], "onAcc": t["onAcc"], "font": t["font"], "head": t["head"],
             "r": t["rs"], "purpose": t["purpose"], "layout": t["layout"]} for t in THEMES]
    return json.dumps(rows, ensure_ascii=False)


T80_CSS = (_font_faces() + BASE_CSS
           + theme_css(THEMES[0]).replace("[data-theme=mica]", ":root:not([data-theme])", 1)   # F8: tartalék a téma beállítása előtt
           + "".join(theme_css(t) for t in THEMES))

T80_JS = """
/* ---------- UI-80 F1: téma-motor (10 téma, rendszer szerinti alap) ---------- */
const THEMES80=""" + _js_themes() + """,LEGACY80={light:'mica',dark:'grafitmenta'};
const T80={mq:matchMedia('(prefers-color-scheme:dark)')};
function t80Resolve(v){v=LEGACY80[v]||v;if(THEMES80.some(t=>t.id===v))return v;return T80.mq.matches?'grafitmenta':'mica'}
function t80Pref(){let v=null;try{v=localStorage.getItem('alfred_theme')}catch(e){}return v&&(LEGACY80[v]||THEMES80.some(t=>t.id===v))?(LEGACY80[v]||v):'auto'}
setTheme=function(v){const id=t80Resolve(v),t=THEMES80.find(x=>x.id===id),de=document.documentElement;
 de.dataset.theme=id;de.dataset.mode=t.dark?'dark':'light';de.dataset.layout=t.layout;
 const b=$('b-theme');if(b)b.replaceChildren(ico(t.dark?'sun':'moon',19));
 try{localStorage.setItem('alfred_theme',v==='auto'?'auto':id)}catch(e){}
 document.querySelectorAll('.t80-opt').forEach(o=>o.setAttribute('aria-pressed',String(o.dataset.t===(v==='auto'?'auto':id))))};
toggleTheme=function(){setTheme(document.documentElement.dataset.mode==='dark'?'mica':'grafitmenta')};
T80.mq.addEventListener&&T80.mq.addEventListener('change',()=>{if(t80Pref()==='auto')setTheme('auto')});
setTheme(t80Pref());
function t80Picker(){const cur=t80Pref();
 const opt=(id,name,desc,pv)=>h('button',{class:'t80-opt','data-t':id,'aria-pressed':String(cur===id),onclick:()=>setTheme(id)},pv,
  h('span',{class:'nm'},name),h('span',{class:'ds'},desc));
 const pv=t=>{const p=h('span',{class:'pv'});p.style.background=t.bg;p.style.borderRadius=t.r+'px';
  const bar=h('i');bar.style.background=t.surf;const chip=h('b',{},'Aa');chip.style.background=t.acc;chip.style.color=t.onAcc;chip.style.fontFamily="'"+t.head+"',system-ui";
  p.append(bar,chip);return p};
 const auto=h('span',{class:'pv'});auto.style.background='linear-gradient(135deg,#f3f5f8 0 50%,#1c1d21 50% 100%)';
 return h('div',{class:'t80-wrap'},h('div',{class:'x-l'},h('span',{},'Színtéma'),h('small',{},'Azonnal érvényes, ezen az eszközön.')),
  h('div',{class:'t80-pick',role:'group','aria-label':'Színtéma'},
   opt('auto','Rendszer szerint','Világosban Mica, sötétben Grafit menta',auto),
   THEMES80.map(t=>opt(t.id,t.label,t.purpose,pv(t)))))}
{const _x80=xSettings;xSettings=function(f){_x80(f);const v=$('v-settings');if(!v)return;
 const g=[...v.querySelectorAll('.x-card')].find(c=>{const t=c.querySelector('h3');return t&&t.textContent===xt('g_ui')});
 if(!g)return;const old=g.querySelector('.t80-wrap');old?old.replaceWith(t80Picker()):g.appendChild(t80Picker())};RENDER.settings=xSettings}
"""
