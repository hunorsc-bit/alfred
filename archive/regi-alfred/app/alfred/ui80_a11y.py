"""UI-80 F7: mozgás, akadálymentesség, telefon (terv F7, 5.3, 5.6).

A felület összeállításakor (webui) a kész CSS-en fut le, így minden régi és új réteg egyszerre kapja meg:
- `hover_guard`: minden `:hover` szabály a `@media (hover:hover)` alá kerül (érintőképernyőn nem ragad be a kiemelés);
  vegyes szelektorlistánál (pl. `:hover,:focus-visible`) csak a hover-ág kerül a feltétel alá.
- `motion_guard`: átmenet legfeljebb 250 ms (a terv: minden UI-mozgás < 300 ms); a property nélküli rövidítés
  (`transition:.2s` = mindenre) helyett felsorolt tulajdonságok. A végtelen állapotjelzők (pörgő, pulzáló) maradnak,
  de csökkentett mozgásnál megállnak.
- A11Y_CSS: látható fókuszkeret, 44×44 px-es célpontok érintőn, `touch-action:manipulation` (nincs 300 ms-os késés),
  biztonságos sávok, gombnyomás-visszajelzés és lépcsőzött belépés (40 ms).
- A11Y_JS: a toastok `aria-live` régiója, címke nélküli mezők `aria-label`-je a placeholderből.
"""
import re

_PROPS = "color,background-color,border-color,opacity,transform,box-shadow"
MAX_MS = 250


def _split_top(s: str, sep: str = ",") -> list:
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if ch == sep and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return out


def _blocks(css: str):
    """Felső szintű elemek: (előtag, törzs) párok; a megjegyzéseket átugorja (szövegként megtartja)."""
    i, n = 0, len(css)
    while i < n:
        if css.startswith("/*", i):
            j = css.find("*/", i + 2)
            j = n if j < 0 else j + 2
            yield ("comment", css[i:j], None)
            i = j
            continue
        j = css.find("{", i)
        if j < 0:
            yield ("text", css[i:], None)
            return
        sel = css[i:j]
        depth, k = 1, j + 1
        while k < n and depth:
            if css.startswith("/*", k):
                e = css.find("*/", k + 2)
                k = n if e < 0 else e + 2
                continue
            if css[k] == "{":
                depth += 1
            elif css[k] == "}":
                depth -= 1
            k += 1
        yield ("rule", sel, css[j + 1:k - 1])
        i = k


def hover_guard(css: str, inside_hover: bool = False) -> str:
    out = []
    for kind, a, body in _blocks(css):
        if kind != "rule":
            out.append(a)
            continue
        sel = a.strip()
        if sel.startswith("@"):
            hov = bool(re.match(r"@media\s*\(\s*hover\s*:\s*hover\s*\)", sel))
            inner = body if sel.startswith(("@keyframes", "@-webkit-keyframes", "@font-face")) else hover_guard(body, inside_hover or hov)
            out.append(f"{a}{{{inner}}}")
            continue
        if inside_hover or ":hover" not in sel:
            out.append(f"{a}{{{body}}}")
            continue
        parts = [p.strip() for p in _split_top(sel)]
        hp = [p for p in parts if ":hover" in p]
        rest = [p for p in parts if ":hover" not in p]
        if rest:
            out.append(f"{','.join(rest)}{{{body}}}")
        out.append(f"@media (hover:hover){{{','.join(hp)}{{{body}}}}}")
    return "".join(out)


def _ms(v: str, u: str) -> float:
    return float(v) * (1 if u == "ms" else 1000)


def _fix_transition(val: str) -> str:
    items = []
    for it in _split_top(val):
        it = it.strip()
        if not it:
            continue
        toks = it.split()
        fixed = []
        for t in toks:
            m = re.fullmatch(r"(\d*\.?\d+)(ms|s)", t)
            if m and _ms(*m.groups()) > MAX_MS and not fixed_has_duration(fixed):
                t = f"{MAX_MS}ms"
            fixed.append(t)
        if re.fullmatch(r"(\d*\.?\d+)(ms|s)", fixed[0]) or fixed[0] in ("all",):
            rest = fixed[1:] if fixed[0] == "all" else fixed
            items.extend(f"{p} {' '.join(rest)}" for p in _PROPS.split(","))
        else:
            items.append(" ".join(fixed))
    return ",".join(items)


def fixed_has_duration(toks) -> bool:
    return any(re.fullmatch(r"(\d*\.?\d+)(ms|s)", t) for t in toks)


def motion_guard(css: str) -> str:
    return re.sub(r"(?<![-\w])transition:([^;{}]+)", lambda m: "transition:" + _fix_transition(m.group(1)), css)


A11Y_CSS = r'''
/* UI-80 F7: akadálymentesség és telefon */
:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
/* U6: nagy asztali kijelzőn (1920 px, 100% nagyítás) a keret szélesebb – kevesebb üres sáv, több oszlop fér el */
@media (min-width:1800px){.shell{max-width:1840px}}
/* U6: a keret nélküli beviteli mezők (keresők, csevegés) is látható fókuszt kapnak; a parancssoroké a dobozon van (focus-within) */
html[data-theme] :is(input,textarea,select,#in):not([id=cmd-in],[id=d80-in]):focus-visible{outline:2px solid var(--acc);outline-offset:2px}
button,[role=button],[role=tab],[role=option],a,select,summary,label{touch-action:manipulation;-webkit-tap-highlight-color:transparent}
button:not(:disabled):active,[role=button]:active,.t70:active{transform:scale(.97);transition:transform var(--t-press) var(--ease-out)}
.ib{width:44px;height:44px}
#atabs button,#nav80sub button,.n80-star,.btn,.o63-qb,.chip,.m80-pill,.d80-link,.n63cat,.qk,.x-btn,.t-round{min-height:var(--target)}
.t-round{min-width:var(--target)}
#cmd-in{min-height:var(--target)}
#cmd:focus-within{outline:2px solid var(--acc);outline-offset:2px}
@media (max-width:820px){.ib{width:44px;height:44px}#stop{height:44px;min-width:44px}}
@media (pointer:coarse){
 .k-tool,.n63tag,.ck{min-height:var(--target)}.ck{min-width:var(--target)}
 button,[role=button],[role=tab],[role=option],select,input:not([type=checkbox]):not([type=radio]):not([type=range]),summary{min-height:var(--target,44px)}
 button,[role=button],[role=tab]{min-width:var(--target,44px)}
 input[type=checkbox],input[type=radio]{width:24px;height:24px}
 /* U5 (#77): a 44 px-es alsó határ erősebb szelektorral – a nézetek tömör szabályai (pl. .n63seg button, .m80-bar button) ne írják felül */
 html[data-theme] :is(button,[role=button],[role=tab],[role=option],select,summary,input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=hidden])){min-height:var(--target,44px)}
 html[data-theme] .o63-qb{min-height:var(--target,44px)!important}
 html[data-theme] #v-news .n63seg button{min-height:var(--target,44px)}
 html[data-theme] label:has(>input:is([type=checkbox],[type=radio])){min-height:var(--target,44px);display:inline-flex;align-items:center;gap:8px}
}
#stop{background:var(--stop-bg)}
.app,.main{padding-left:env(safe-area-inset-left);padding-right:env(safe-area-inset-right)}
.toast-live{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
@keyframes a80-in{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
.a80-enter :is(.a80-stg,.o63g,.m80-feed,.m80-cols,.m80-row,.o63-row,.ag80-log)>*{animation:a80-in var(--t-in,250ms) var(--ease-out) both}
.a80-enter :is(.a80-stg,.o63g,.m80-feed,.m80-cols,.m80-row,.o63-row,.ag80-log)>:nth-child(2){animation-delay:40ms}.a80-enter :is(.a80-stg,.o63g,.m80-feed,.m80-cols,.m80-row,.o63-row,.ag80-log)>:nth-child(3){animation-delay:80ms}.a80-enter :is(.a80-stg,.o63g,.m80-feed,.m80-cols,.m80-row,.o63-row,.ag80-log)>:nth-child(4){animation-delay:120ms}.a80-enter :is(.a80-stg,.o63g,.m80-feed,.m80-cols,.m80-row,.o63-row,.ag80-log)>:nth-child(5){animation-delay:160ms}.a80-enter :is(.a80-stg,.o63g,.m80-feed,.m80-cols,.m80-row,.o63-row,.ag80-log)>:nth-child(6){animation-delay:200ms}.a80-enter :is(.a80-stg,.o63g,.m80-feed,.m80-cols,.m80-row,.o63-row,.ag80-log)>:nth-child(7){animation-delay:240ms}
.a80-enter :is(.a80-stg,.o63g,.m80-feed,.m80-cols,.m80-row,.o63-row,.ag80-log)>:nth-child(n+8){animation-delay:280ms}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation-duration:1ms!important;animation-iteration-count:1!important;animation-delay:0ms!important;transition-duration:1ms!important;scroll-behavior:auto!important}}
'''

A11Y_JS = r'''
/* ---------- UI-80 F7: akadálymentesség ---------- */
(()=>{const live=h('div',{id:'a80-live',class:'toast-live',role:'status','aria-live':'polite','aria-atomic':'true'});document.body.append(live);
 const _go=go;go=function(v){const was=view;const r=_go.apply(this,arguments);if(v!==was){const sec=document.getElementById('v-'+v);if(sec){sec.classList.remove('a80-enter');void sec.offsetWidth;sec.classList.add('a80-enter');setTimeout(()=>sec.classList.remove('a80-enter'),700)}}return r};
 const _t=toast;toast=function(m){const r=_t.apply(this,arguments);try{live.textContent='';setTimeout(()=>{live.textContent=String(m||'')},40)}catch(e){}return r};
 const lab=root=>{for(const e of (root||document).querySelectorAll('input:not([type=hidden]):not([aria-label]),select:not([aria-label]),textarea:not([aria-label])')){
   if(e.labels&&e.labels.length)continue;const t=e.getAttribute('placeholder')||e.getAttribute('title')||(e.closest('label,.x-row,.x-l')||{}).textContent||e.name||'';
   const s=String(t).trim().replace(/\s+/g,' ').slice(0,80);if(s)e.setAttribute('aria-label',s)}};
 lab();new MutationObserver(ms=>{for(const m of ms)for(const n of m.addedNodes)if(n.nodeType===1)lab(n)}).observe(document.body,{childList:true,subtree:true})})();
'''
