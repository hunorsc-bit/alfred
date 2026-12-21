"""A böngészős felület statikus részei (2.3: irányítópult, egyetlen oldal, külső függőség nélkül).
Minden szöveg textContent-tel kerül az oldalra – a külső tartalom (untrusted) soha nem HTML-ként.
Az ikonok createElementNS-sel épülnek, nincs innerHTML."""
from .ui80_tokens import META_BG  # UI-80 F8: a böngészősáv színe is a tokenekből

MANIFEST = '''{"name":"Alfréd","short_name":"Alfréd","id":"/","start_url":"/","scope":"/","display":"standalone",
"lang":"hu","dir":"ltr","orientation":"any","description":"Helyben futó magyar asszisztens",
"shortcuts":[{"name":"Ma","url":"/#/hud80"},{"name":"Rád vár","url":"/#/rad"},{"name":"Beszélgetés","url":"/#/chat"},{"name":"Teendők","url":"/#/tasks"}],
"background_color":"@@BG@@","theme_color":"@@BG@@",
"icons":[{"src":"/brand/ikon.svg","sizes":"any","type":"image/svg+xml","purpose":"any"},
{"src":"/brand/ikon-192.png","sizes":"192x192","type":"image/png","purpose":"any"},
{"src":"/brand/ikon-512.png","sizes":"512x512","type":"image/png","purpose":"any"},
{"src":"/brand/ikon-maskable-512.png","sizes":"512x512","type":"image/png","purpose":"maskable"}]}'''.replace("@@BG@@", META_BG)

# 8.06: telefonos indítás – ha a gép nem érhető el (Tailscale ki, gép alszik), a kezdőképernyő-ikon nem fehér/hibás
# Safari-oldalt ad, hanem a gyorsítótárból egy magyar „mit tegyél” oldalt, ami magától újrapróbál. Csak ezt az egy
# statikus oldalt tárolja (adat, API-válasz soha nem kerül a gyorsítótárba).
SERVICE_WORKER = r"""const C='alfred-offline-1';
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.add('/offline.html')).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==C).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{if(e.request.mode!=='navigate')return;
e.respondWith(fetch(e.request).catch(()=>caches.match('/offline.html').then(r=>r||new Response('Alfréd nem érhető el',{status:503,headers:{'Content-Type':'text/plain; charset=utf-8'}}))))});"""

OFFLINE_HTML = r"""<!doctype html><html lang="hu"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>Alfréd – nem érhető el</title>
<style>body{margin:0;min-height:100vh;background:#0e1116;color:#eef0f3;font:17px/1.5 -apple-system,system-ui,sans-serif;
padding:max(24px,env(safe-area-inset-top)) 22px 24px}h1{font-size:26px;margin:8px 0 6px}ol{padding-left:22px}li{margin:10px 0}
.s{color:#9aa3b2;font-size:15px}button{margin-top:18px;width:100%;min-height:52px;border:0;border-radius:14px;background:#0a5cff;
color:#fff;font:600 18px -apple-system,system-ui,sans-serif}b{color:#fff}</style></head><body>
<img src="/brand/apple-touch-icon.png" alt="" width="64" height="64" onerror="this.remove()">
<h1>Nem érem el a dzsarviszt</h1><p class="s" id="st">Ellenőrzöm a kapcsolatot…</p>
<ol><li><b>Tailscale az iPhone-on:</b> nyisd meg a Tailscale appot, és kapcsold be (Connected).</li>
<li><b>A gép:</b> legyen bekapcsolva és ébren, és fusson rajta az Alfréd (tálca ikon; menü H vagy I).</li>
<li>Ha a gépen most indítottad: várj fél percet.</li></ol>
<button id="b" type="button">Újrapróbálom</button>
<p class="s">Amint a gép válaszol, magától betöltöm az Alfrédet.</p>
<script>{const st=document.getElementById('st');let n=0;
async function t(){n++;try{const r=await fetch('/manifest.webmanifest',{cache:'no-store'});if(r.ok){st.textContent='Megvan, töltöm…';location.replace('/');return}}catch(e){}
st.textContent='Nem válaszol ('+n+'. próba) – 5 mp múlva újra.';setTimeout(t,5000)}
document.getElementById('b').addEventListener('click',()=>{n=0;t()});t()}</script></body></html>"""

import os as _os
import re
BRAND_DIR = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "brand")
with open(_os.path.join(BRAND_DIR, "ikon.svg"), encoding="utf-8") as _f:      # 7.0: a medve-embléma (fekete korong, fehér rajz)
    ICON_SVG = _f.read()

INDEX_HTML = r'''<!doctype html>
<html lang="hu"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="@@BG@@">
<link rel="manifest" href="/manifest.webmanifest"><link rel="icon" href="/brand/ikon.svg" type="image/svg+xml"><link rel="icon" href="/brand/favicon-32.png" sizes="32x32" type="image/png"><link rel="icon" href="/brand/favicon-16.png" sizes="16x16" type="image/png"><link rel="apple-touch-icon" href="/brand/apple-touch-icon.png">
<title>Alfréd</title>
<style>
:root{--shadow:0 1px 2px var(--shade-a04),0 10px 30px var(--shade-a06);--r:24px;--topH:56px}   /* UI-80 F8: színek a ui80_tokens-ben (téma nélkül: Mica-tartalék) */
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:var(--bg);color:var(--ink);font:15px/1.45 "Outfit",ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;-webkit-tap-highlight-color:transparent}
button,input,textarea{font:inherit;color:inherit}
button{cursor:pointer;border:0;background:none;padding:0}
button:disabled{cursor:default}
h1,h2,h3,p{margin:0}
.shell{display:grid;grid-template-columns:76px minmax(0,1fr);gap:14px;padding:14px;min-height:100dvh;max-width:1500px;margin:0 auto}
/* oldalsáv (laptop) */
.rail{position:sticky;top:14px;height:calc(100dvh - 28px);background:var(--dark);border-radius:32px;width:62px;display:flex;flex-direction:column;align-items:center;padding:14px 0;gap:14px;box-shadow:var(--shadow)}
.logo{width:38px;height:38px;display:grid;place-items:center}.logo img{width:38px;height:38px;display:block}
.navs{display:flex;flex-direction:column;gap:6px;align-items:center;margin-top:8px}
.nb{position:relative;width:42px;height:42px;border-radius:50%;display:grid;place-items:center;color:var(--rail-dim);transition:.15s}
.nb:hover{color:var(--rail-on-bg);background:var(--white-a08)}
.nb.on{background:linear-gradient(150deg,var(--acc2),var(--acc));color:var(--on-acc);box-shadow:0 6px 16px color-mix(in srgb,var(--acc) 45%,transparent)}
.nb .tip{position:absolute;left:52px;top:50%;transform:translateY(-50%);background:var(--hud-bg2);color:var(--on-strong);font-size:12px;padding:3px 9px;border-radius:8px;white-space:nowrap;opacity:0;pointer-events:none;transition:.12s}
.nb:hover .tip{opacity:1}
.nb .badge[hidden]{display:none}
.nb .badge{position:absolute;top:4px;right:3px;min-width:16px;height:16px;border-radius:8px;background:var(--crit);color:var(--on-strong);font-size:10px;font-weight:700;display:grid;place-items:center;padding:0 4px}
.main{min-width:0;display:flex;flex-direction:column;gap:14px}
/* felső sáv */
.top{display:flex;align-items:center;gap:10px;min-height:var(--topH)}
.crumb{min-width:0;flex:0 1 auto}.crumb small{display:block;color:var(--dim);font-size:12px}.crumb h1{font-size:19px;font-weight:600;white-space:nowrap}
.cmd{flex:1;max-width:560px;margin-left:auto;display:flex;align-items:center;gap:8px;background:var(--card);border-radius:999px;padding:0 14px;height:44px;box-shadow:var(--shadow);color:var(--dim)}
.cmd input{flex:1;min-width:0;border:0;outline:0;background:none;font-size:14px}
.cmd kbd{font:11px ui-monospace,monospace;background:var(--soft);border-radius:7px;padding:2px 7px;color:var(--dim)}
.tools{display:flex;align-items:center;gap:8px;margin-left:auto}
.cmd+.tools{margin-left:0}
.ib{position:relative;width:44px;height:44px;border-radius:50%;background:var(--card);box-shadow:var(--shadow);display:grid;place-items:center;color:var(--ink)}
.ib.on{background:var(--ink);color:var(--card)}
.ib .dot{position:absolute;top:10px;right:11px;width:8px;height:8px;border-radius:50%;background:var(--acc);border:2px solid var(--card);display:none}
.ib.has .dot{display:block}
#stop{height:44px;padding:0 16px;border-radius:999px;background:var(--crit);color:var(--on-strong);font-weight:700;display:flex;align-items:center;gap:6px;box-shadow:0 6px 16px var(--crit-a35)}
.me-dot{width:44px;height:44px;border-radius:50%;background:var(--dark);color:var(--on-strong);display:grid;place-items:center;font-weight:700;position:relative;box-shadow:var(--shadow)}
.me-dot i{position:absolute;right:1px;bottom:1px;width:12px;height:12px;border-radius:50%;border:2px solid var(--bg);background:var(--dim)}
.me-dot i.ok{background:var(--ok)}.me-dot i.warn{background:var(--warn)}.me-dot i.crit{background:var(--crit)}
#busybar{position:fixed;left:0;right:0;top:0;height:3px;background:linear-gradient(90deg,transparent,var(--acc),transparent);background-size:40% 100%;background-repeat:no-repeat;animation:slide 1.1s linear infinite;opacity:0;transition:.2s;z-index:50}
body.busy #busybar{opacity:1}
@keyframes slide{from{background-position:-40% 0}to{background-position:140% 0}}
#band{display:none;position:fixed;top:0;left:0;right:0;background:var(--crit);color:var(--on-strong);text-align:center;font-weight:700;padding:9px;z-index:60;letter-spacing:.5px}
#warn{display:none;background:var(--warn);color:var(--on-warn);text-align:center;padding:7px;font-size:14px;border-radius:14px}
#toasts{position:fixed;right:16px;bottom:16px;display:flex;flex-direction:column-reverse;gap:8px;z-index:70;max-width:min(380px,calc(100vw - 32px))}
.toast{background:var(--dark);color:var(--on-strong);padding:11px 14px;border-radius:16px;box-shadow:0 10px 30px var(--black-a25);font-size:14px;white-space:pre-wrap;overflow-wrap:anywhere;animation:in .2s}
.toast.rem{background:linear-gradient(150deg,var(--acc2),var(--acc));color:var(--on-acc)}.toast.warn{background:var(--warn);color:var(--on-warn)}
@keyframes in{from{opacity:0;transform:translateY(-6px)}to{opacity:1;transform:none}}
/* nézetek */
.view{display:none}.view.on{display:block}
.grid{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:14px}
.card{background:var(--card);border-radius:var(--r);padding:20px;box-shadow:var(--shadow);min-width:0}
.card.dark{background:var(--dark);color:var(--on-strong)}
[data-theme=dark] .card.dark{border:1px solid var(--line)}
[data-theme=dark] .rail{box-shadow:inset 0 0 0 1px var(--line)}
.card.hot{background:linear-gradient(160deg,var(--acc2),var(--acc));color:var(--on-acc)}
.card.soft{background:var(--accSoft)}
.ch{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px}
.ch h2{font-size:17px;font-weight:600}
.lab{font-size:12px;color:var(--dim)}.hot .lab,.dark .lab{color:var(--white-a7)}
.round{width:34px;height:34px;border-radius:50%;display:grid;place-items:center;background:var(--soft);color:var(--ink);flex:none}
.hot .round{background:var(--white-a22);color:var(--on-acc)}.dark .round{background:var(--white-a1);color:var(--on-strong)}
.pill{white-space:nowrap;display:inline-flex;align-items:center;gap:6px;border-radius:999px;padding:8px 16px;background:var(--ink);color:var(--card);font-weight:600;font-size:14px}
.span8{grid-column:span 8}.span4{grid-column:span 4}.span6{grid-column:span 6}.span12{grid-column:span 12}.rows2{grid-row:span 2}
.hero h2.big{font-size:clamp(26px,3.4vw,38px);font-weight:500;line-height:1.1;letter-spacing:-.5px}
.hero h2.big em{font-style:normal;color:var(--acc)}
.num{font-size:clamp(44px,6vw,68px);font-weight:500;line-height:1;letter-spacing:-2px}
.num small{font-size:15px;color:var(--dim);letter-spacing:0;font-weight:400;margin-left:8px}
.prog{margin:16px 0 4px;height:12px;border-radius:7px;background:repeating-linear-gradient(135deg,var(--black-a07) 0 2px,transparent 2px 6px)}
[data-theme=dark] .prog{background:repeating-linear-gradient(135deg,var(--white-a09) 0 2px,transparent 2px 6px)}
.prog b{display:block;height:100%;border-radius:7px;background:linear-gradient(90deg,var(--acc2),var(--acc));min-width:6px}
.tiles{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin-top:14px}
.tile{background:var(--soft);border-radius:18px;padding:12px 14px;display:flex;align-items:center;gap:10px;text-align:left}
.tile .t{font-size:22px;font-weight:600;line-height:1.1}.tile .l{font-size:12px;color:var(--dim)}
.week{display:grid;grid-template-columns:repeat(7,1fr);gap:5px;margin-bottom:12px}
.wd{display:flex;flex-direction:column;align-items:center;gap:1px;padding:7px 0 6px;border-radius:14px;background:var(--soft);font-size:11px;color:var(--dim);position:relative}
.wd b{font-size:14px;color:var(--ink);font-weight:600}
.wd.today{background:var(--ink);color:var(--white-a6)}.wd.today b{color:var(--card)}
[data-theme=dark] .wd.today{color:var(--black-a55)}
.wd i{position:absolute;bottom:3px;width:4px;height:4px;border-radius:50%;background:var(--acc)}
.list{display:flex;flex-direction:column}
.row{display:flex;align-items:center;gap:12px;padding:10px 0;border-top:1px solid var(--line);min-width:0}
.row:first-child{border-top:0}
.row .body{flex:1;min-width:0}.row .t{font-weight:500;overflow-wrap:anywhere}.row .m{font-size:12px;color:var(--dim)}
.row .due{font-size:12px;padding:3px 9px;border-radius:999px;background:var(--soft);color:var(--dim);white-space:nowrap;flex:none}
.row .due.late{background:var(--accSoft);color:var(--acc);font-weight:600}
.row.done .t{text-decoration:line-through;color:var(--dim)}
.ck{width:26px;height:26px;border-radius:50%;border:2px solid var(--line);display:grid;place-items:center;color:var(--surf);flex:none}
.ck:hover:not(:disabled){border-color:var(--acc)}.ck.on{background:var(--ok);border-color:var(--ok)}
.tg{width:26px;height:26px;border-radius:50%;background:var(--accSoft);color:var(--acc);display:grid;place-items:center;flex:none}
.empty{color:var(--dim);font-size:14px;padding:10px 0}
.bars{display:flex;flex-direction:column;gap:10px;margin-top:10px}
.bar{display:grid;grid-template-columns:70px 1fr 28px;gap:8px;align-items:center;font-size:12px}
.bar .tr{height:6px;border-radius:4px;background:var(--white-a22);overflow:hidden}.bar .tr b{display:block;height:100%;background:currentColor;border-radius:4px}
.dark .bar .tr{background:var(--white-a14)}.dark .bar .tr b{background:var(--acc2)}
.dark .bar .tr b.warn{background:var(--warn)}.dark .bar .tr b.crit{background:var(--crit)}
.bar span:last-child{text-align:right}
.ag{display:flex;align-items:center;gap:10px;padding:8px 0;border-top:1px solid var(--line);text-align:left;width:100%}
.ag:first-child{border-top:0}
.sd{width:9px;height:9px;border-radius:50%;background:var(--dim);flex:none}.sd.ok{background:var(--ok)}.sd.warn{background:var(--warn)}.sd.crit{background:var(--crit)}
.ag .n{font-weight:600}.ag .d{font-size:12px;color:var(--dim)}
.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin-bottom:14px}
.stat .num{font-size:44px}.stat .lab{margin-bottom:6px}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:14px;align-items:center}
.chip{padding:6px 14px;border-radius:999px;background:var(--card);box-shadow:var(--shadow);font-size:13px;color:var(--dim)}
.chip.on{background:var(--ink);color:var(--card)}
.chips .sp{flex:1}
.cnt{display:inline-block;min-width:20px;text-align:center;font-size:11px;font-weight:700;padding:1px 6px;border-radius:999px;background:var(--soft);color:var(--dim);margin-left:6px}
.two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px}
.note{display:flex;flex-direction:column;gap:10px;min-height:150px;padding:18px}
.note p{display:-webkit-box;-webkit-line-clamp:7;-webkit-box-orient:vertical;overflow:hidden;white-space:pre-wrap;overflow-wrap:anywhere;flex:1}
.note .f{display:flex;align-items:center;justify-content:space-between;font-size:12px;color:var(--dim)}
.note.t1{background:var(--accSoft)}.note.t2{background:var(--dark);color:var(--on-strong)}.note.t2 .f{color:var(--white-a6)}
.xs{width:30px;height:30px;border-radius:50%;display:grid;place-items:center;background:var(--gray-a14);flex:none}.xs:hover{background:var(--crit);color:var(--on-strong)}
.srch{display:flex;align-items:center;gap:8px;background:var(--card);box-shadow:var(--shadow);border-radius:999px;padding:0 14px;height:40px;color:var(--dim);flex:1;max-width:340px}
.srch input{border:0;outline:0;background:none;flex:1;min-width:0}
.rep{display:flex;flex-direction:column;gap:8px;text-align:left;min-height:150px}
.rep h3{font-size:16px;font-weight:600;overflow-wrap:anywhere}.rep p{font-size:13px;color:var(--dim);flex:1;display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden}
.rep .f{font-size:12px;color:var(--dim)}
.agc{display:flex;flex-direction:column;gap:8px}
.agc .top2{display:flex;align-items:center;gap:10px}.agc h3{font-size:17px;font-weight:600}
.tags{display:flex;gap:5px;flex-wrap:wrap}.tag{font-size:11px;padding:2px 8px;border-radius:999px;background:var(--soft);color:var(--dim)}
.tag.b{background:var(--accSoft);color:var(--acc-ink)}
.agc p{font-size:13px;color:var(--dim);flex:1}
.agc .top2 h3{margin:0}
.btn{display:inline-flex;align-items:center;gap:6px;border-radius:999px;padding:8px 14px;background:var(--ink);color:var(--card);font-weight:600;font-size:13px}
.btn.ghost{background:var(--soft);color:var(--ink)}
.big3{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.big3 .num{font-size:38px}
/* chat */
.chat{display:grid;grid-template-columns:250px minmax(0,1fr) 270px;gap:14px;height:calc(100dvh - var(--topH) - 42px)}
.chat>.card{padding:0;overflow:hidden;display:flex;flex-direction:column}
.chat>.cside{padding:16px;overflow-y:auto}
.cside{padding:16px}.cside h3{font-size:15px;margin-bottom:8px}
.cl{display:flex;align-items:center;gap:10px;width:100%;padding:9px 10px;border-radius:16px;text-align:left}
.cl:hover{background:var(--soft)}.cl.on{background:var(--accSoft)}
.av{width:36px;height:36px;border-radius:50%;background:var(--dark);color:var(--on-strong);display:grid;place-items:center;font-weight:700;font-size:14px;flex:none;position:relative}
.cl .n{font-weight:600;font-size:14px}.cl .d{font-size:11px;color:var(--dim);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:150px}
.ch2{display:flex;align-items:center;gap:12px;padding:14px 18px;border-bottom:1px solid var(--line)}
.ch2 .n{font-weight:600}.ch2 .d{font-size:12px;color:var(--dim)}
#log{flex:1;overflow-y:auto;padding:16px 18px;display:flex;flex-direction:column;gap:10px;min-height:0}
.msg{max-width:86%;padding:10px 14px;border-radius:20px;white-space:pre-wrap;overflow-wrap:anywhere}
.me{align-self:flex-end;background:linear-gradient(150deg,var(--acc2),var(--acc));color:var(--on-acc);border-bottom-right-radius:6px}
.bot{align-self:flex-start;background:var(--soft);border-bottom-left-radius:6px}
.sys{align-self:center;font-size:12px;color:var(--dim);padding:0}
.rem{align-self:center;background:var(--accSoft);color:var(--acc);font-weight:600}
.btns{display:flex;gap:8px;margin-top:10px}
.btns button{flex:1;padding:10px;border-radius:999px;font-weight:600}
.yes{background:var(--ink);color:var(--card)}.no{background:var(--card);color:var(--ink);box-shadow:inset 0 0 0 1px var(--line)}
#quick{display:flex;gap:6px;overflow-x:auto;padding:4px 14px 8px;scrollbar-width:none}#quick::-webkit-scrollbar{display:none}
#quick button{white-space:nowrap;background:var(--soft);border-radius:999px;padding:6px 13px;font-size:13px}
#f{display:flex;gap:8px;padding:10px 14px 14px;align-items:center}
#in{flex:1;min-width:0;background:var(--soft);border:0;outline:0;border-radius:999px;padding:12px 16px;font-size:16px}
#mic{width:44px;height:44px;border-radius:50%;background:var(--soft);color:var(--ink);display:none;place-items:center;flex:none;touch-action:none;-webkit-user-select:none;user-select:none}
body.voice-on #mic{display:grid}body:not(.tts-on) #b-spk{display:none!important}#b-spk.off{opacity:.45}#mic.rec{background:var(--crit);color:var(--on-strong);animation:pulse 1s infinite}#mic.wait{opacity:.6}
@keyframes pulse{50%{box-shadow:0 0 0 8px color-mix(in srgb,var(--crit) 25%,transparent)}}
#send{width:44px;height:44px;border-radius:50%;background:linear-gradient(150deg,var(--acc2),var(--acc));color:var(--on-acc);display:grid;place-items:center;flex:none}
#send:disabled,#in:disabled{opacity:.5}
.qa{display:flex;flex-direction:column;gap:6px;margin-top:8px}
.qa button{background:var(--soft);border-radius:14px;padding:9px 12px;text-align:left;font-size:13px}
.qa button:hover{background:var(--accSoft)}
.modal{position:fixed;inset:0;background:var(--scrim);display:grid;place-items:center;padding:16px;z-index:80}
.sheet{background:var(--card);border-radius:28px;width:min(760px,100%);max-height:88dvh;display:flex;flex-direction:column;box-shadow:0 30px 80px var(--black-a4)}
.sheet-h{display:flex;align-items:center;gap:10px;padding:18px 20px;border-bottom:1px solid var(--line)}.sheet-h h3{flex:1;font-size:17px;overflow-wrap:anywhere}
.doc{margin:0;padding:18px 20px 24px;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.55 inherit}
.x svg{transform:rotate(45deg)}
.avatar{border-radius:50%;overflow:hidden;flex:none;display:inline-grid;place-items:center;background:linear-gradient(150deg,var(--g1,var(--dim)),var(--g2,var(--dark)));color:var(--on-strong);font-weight:700;box-shadow:0 2px 8px var(--black-a18)}
.avatar svg{width:100%;height:100%;display:block}
.agc{cursor:pointer;transition:transform .15s,box-shadow .15s}.agc:hover{transform:translateY(-2px);box-shadow:0 2px 4px var(--shade-a06),0 16px 34px var(--shade-a12)}
.agc .live{font-size:12px;color:var(--acc);font-weight:600;display:flex;gap:6px;align-items:center;min-height:18px}
.agc .live.idle{color:var(--dim);font-weight:400}
.pdot{width:8px;height:8px;border-radius:50%;background:var(--acc);flex:none;animation:pl 1.3s ease-in-out infinite}
@keyframes pl{50%{opacity:.25}}
.crumbs{display:flex;align-items:center;gap:10px;margin-bottom:14px}
.dh{display:flex;gap:18px;align-items:center;flex-wrap:wrap}.dh h2{font-size:28px;line-height:1.1}
.dh .meta{flex:1;min-width:210px}
.dh .acts{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}
.dcols{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:14px;align-items:start;margin-top:14px}
.stack{display:flex;flex-direction:column;gap:14px;min-width:0}
.sec h2{font-size:18px;margin-bottom:10px}
.proc{display:flex;gap:10px;padding:11px 0;border-top:1px solid var(--line);align-items:flex-start}.proc:first-of-type{border-top:0}
.ps{font-size:11px;font-weight:700;padding:3px 10px;border-radius:999px;background:var(--soft);color:var(--dim);flex:none;margin-top:1px}
.ps.running{background:var(--accSoft);color:var(--acc)}.ps.waiting{background:color-mix(in srgb,var(--warn) 16%,var(--surf));color:color-mix(in srgb,var(--warn) 70%,var(--ink))}
.duty{padding:10px 0;border-top:1px solid var(--line)}.duty:first-of-type{border-top:0}
.duty h4{margin:0 0 2px;font-size:15px}.duty p,.sec p{margin:0;font-size:14px;color:var(--dim);overflow-wrap:anywhere}
.sec ol,.sec ul{margin:0;padding-left:20px;display:flex;flex-direction:column;gap:7px;font-size:14px}.sec li{overflow-wrap:anywhere}
.ex{display:flex;gap:6px;flex-wrap:wrap}.ex button{background:var(--soft);border-radius:14px;padding:7px 12px;font-size:13px;text-align:left}.ex button:hover{background:var(--accSoft)}
.tool{display:flex;gap:10px;align-items:flex-start;padding:9px 0;border-top:1px solid var(--line)}.tool:first-of-type{border-top:0}
.tool code{font:600 13px ui-monospace,SFMono-Regular,Menlo,monospace;overflow-wrap:anywhere}.tool .d{font-size:12px;color:var(--dim)}
.tool.off{opacity:.5}
.tag.destructive{background:var(--accSoft);color:var(--crit-ink)}.tag.external{background:color-mix(in srgb,var(--warn) 16%,var(--surf));color:color-mix(in srgb,var(--warn) 70%,var(--ink))}.tag.write{background:var(--accSoft);color:var(--acc-ink)}
.dev{width:100%;min-height:96px;border:0;outline:0;background:var(--soft);border-radius:18px;padding:12px 14px;font-size:16px;resize:vertical;display:block}
.dev:focus{box-shadow:0 0 0 2px var(--acc2)}
.devbar{display:flex;gap:8px;align-items:center;margin:10px 0 4px;flex-wrap:wrap}.devbar .lab{flex:1;min-width:120px}
.dr{display:flex;gap:10px;align-items:flex-start;padding:10px 0;border-top:1px solid var(--line)}.dr:first-of-type{border-top:0}
.dr .body{flex:1;min-width:0}.dr .t{overflow-wrap:anywhere;white-space:pre-wrap}.dr .m{font-size:12px;color:var(--dim)}.dr.done .t{color:var(--dim);text-decoration:line-through}
.cmdhint{font:13px ui-monospace,SFMono-Regular,Menlo,monospace;background:var(--soft);border-radius:12px;padding:8px 12px;overflow-wrap:anywhere}
/* sherlock: hírek */
.nfeat{background:var(--accSoft);border-radius:18px;padding:14px 16px;min-height:112px;display:flex;flex-direction:column;gap:6px;animation:in .3s}
.nfeat a,.nfeat .tt{font-size:19px;font-weight:600;line-height:1.25;color:var(--ink);text-decoration:none;overflow-wrap:anywhere}
.nfeat a:hover,.nr a:hover{text-decoration:underline}
.nfeat p{font-size:13px;color:var(--dim);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.nfeat .m{font-size:12px;color:var(--dim)}
.nr{display:flex;gap:10px;align-items:flex-start;padding:9px 0;border-top:1px solid var(--line)}
.nr:first-child{border-top:0}
.nr .rk{width:26px;height:26px;border-radius:50%;background:var(--soft);color:var(--dim);font-size:12px;font-weight:700;display:grid;place-items:center;flex:none}
.nr .rk.t3{background:var(--accSoft);color:var(--acc)}
.nr .body{flex:1;min-width:0}.nr a,.nr .tt{font-weight:500;color:var(--ink);text-decoration:none;overflow-wrap:anywhere}
.nr .m{font-size:12px;color:var(--dim);margin-top:2px;overflow-wrap:anywhere}
.nr p{font-size:13px;color:var(--dim);margin-top:3px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.livedot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--ok);margin-right:6px;animation:pl 1.3s ease-in-out infinite}
.rbar{height:6px;border-radius:4px;background:var(--soft);overflow:hidden;margin:5px 0 3px}.rbar b{display:block;height:100%;background:linear-gradient(90deg,var(--acc2),var(--acc))}
.rbar.est b{background:repeating-linear-gradient(135deg,var(--dim) 0 3px,transparent 3px 6px);opacity:.5}
button.nr{width:100%;text-align:left}button.nr:hover{background:var(--soft)}
.nfoot{font-size:12px;color:var(--dim);margin-top:12px;line-height:1.5}
.nw-q{max-width:none;flex:1;min-width:160px}
/* tablet */
@media(max-width:1180px){.dcols{grid-template-columns:minmax(0,1fr)}.chat{grid-template-columns:230px minmax(0,1fr)}.chat>.cside.r{display:none}.span4,.span8{grid-column:span 6}.hero{grid-column:span 12}.rows2{grid-row:auto}.stats{grid-template-columns:repeat(2,minmax(0,1fr))}}
/* telefon: alsó lebegő menüsor */
@media(max-width:820px){
 .shell{grid-template-columns:minmax(0,1fr);padding:10px 10px calc(92px + env(safe-area-inset-bottom));gap:10px}
 .rail{position:fixed;left:12px;right:12px;bottom:calc(10px + env(safe-area-inset-bottom));top:auto;height:62px;width:auto;flex-direction:row;justify-content:space-around;padding:0 8px;border-radius:31px;z-index:40;gap:0}
 .logo{display:none}.navs{flex-direction:row;margin:0;gap:2px;width:100%;justify-content:space-around}
 .nb{width:44px;height:44px}.nb .tip{display:none}
 .cmd{display:none}.tools{margin-left:auto}.crumb h1{font-size:18px}
 .ib,.me-dot{width:40px;height:40px}.me-dot{display:none}#stop{height:40px;padding:0 12px}#stop span{display:none}
 .span4,.span6,.span8{grid-column:span 12}.stats{grid-template-columns:repeat(2,minmax(0,1fr))}.two{grid-template-columns:1fr}
 .card{padding:16px;border-radius:22px}.tiles{gap:8px}.tile{padding:10px;flex-direction:column;align-items:flex-start;gap:6px}
 .big3{gap:8px}.cards{grid-template-columns:repeat(auto-fill,minmax(150px,1fr))}
 .chat{grid-template-columns:minmax(0,1fr);height:calc(100dvh - var(--topH) - 130px - env(safe-area-inset-bottom))}.chat>.cside{display:none}
 .msg{max-width:92%}
 #toasts{left:12px;right:12px;bottom:calc(84px + env(safe-area-inset-bottom));max-width:none}
 .cards.wide{grid-template-columns:minmax(0,1fr)}
 .dh{gap:14px}.dh .avatar{width:70px!important;height:70px!important}.dh h2{font-size:24px}
}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
/*@@HUD_CSS@@*/
/*@@EXT_CSS@@*/
</style></head><body>
<div id="busybar"></div><div id="band"></div><div id="toasts" role="status" aria-live="polite"></div>
<div class="shell">
 <nav class="rail" aria-label="Menü"><div class="logo"><img src="/brand/logo-feher.svg" alt="Alfréd" width="36" height="36"></div><div class="navs" id="navs"></div></nav>
 <div class="main">
  <header class="top">
   <div class="crumb"><small id="crumb"></small><h1 id="title">Főoldal</h1></div>
   <form class="cmd" id="cmd"><span id="cmd-ic"></span><input id="cmd-in" autocomplete="off" placeholder="Kérdezz vagy parancsolj Alfrédnak…" enterkeyhint="send"><kbd>Ctrl K</kbd></form>
   <div class="tools" id="tools"></div>
  </header>
  <div id="warn"></div>
  <section class="view" id="v-home"></section>
  <section class="view" id="v-hud"></section>
  <section class="view" id="v-chat"></section>
  <section class="view" id="v-tasks"></section>
  <section class="view" id="v-notes"></section>
  <section class="view" id="v-reports"></section>
  <section class="view" id="v-news"></section>
  <section class="view" id="v-agents"></section>
 </div>
</div>
<script>
(()=>{'use strict';
const NS='http://www.w3.org/2000/svg';
const IC={home:['M3 11.5 12 4l9 7.5','M5.5 10v9.5h13V10'],chat:['M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z'],
tasks:['M9 11l3 3 8-8','M20 12v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h9'],
notes:['M6 3h9l4 4v14H6z','M14 3v5h5','M9 13h7','M9 17h5'],
reports:['M4 19.5A2.5 2.5 0 0 1 6.5 17H20','M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z'],
agents:['M6 6h12v12H6z','M9 9h6v6H9z','M9 2v3','M15 2v3','M9 19v3','M15 19v3','M2 9h3','M2 15h3','M19 9h3','M19 15h3'],
sun:['M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z','M12 2v2','M12 20v2','M4.9 4.9l1.4 1.4','M17.7 17.7l1.4 1.4','M2 12h2','M20 12h2','M4.9 19.1l1.4-1.4','M17.7 6.3l1.4-1.4'],
moon:['M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z'],bolt:['M13 2 4 14h7l-1 8 9-12h-7z'],
bell:['M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9','M13.7 21a2 2 0 0 1-3.4 0'],
search:['M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14z','M21 21l-4.3-4.3'],send:['M22 2 11 13','M22 2l-7 20-4-9-9-4z'],
stop:['M6 6h12v12H6z'],mic:['M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3z','M5 11a7 7 0 0 0 14 0','M12 18v3'],spk:['M4 9h4l5-4v14l-5-4H4z','M16 9a4 4 0 0 1 0 6','M18.5 6.5a8 8 0 0 1 0 11'],plus:['M12 5v14','M5 12h14'],trash:['M3 6h18','M8 6V4h8v2','M6 6l1 14h10l1-14'],
check:['M5 12.5l4.5 4.5L19 7'],arrow:['M7 17 17 7','M8 7h9v9'],cal:['M4 6h16v14H4z','M4 10h16','M8 3v4','M16 3v4'],
alert:['M12 3 2 20h20z','M12 10v4','M12 17.5v.5'],cpu:['M6 6h12v12H6z','M9 9h6v6H9z'],
hud:['M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18z','M12 8.2a3.8 3.8 0 1 0 0 7.6a3.8 3.8 0 0 0 0-7.6z','M12 0.8v3','M12 20.2v3','M0.8 12h3','M20.2 12h3'],
news:['M4 5h13v14H6a2 2 0 0 1-2-2z','M17 9h3v8a2 2 0 0 1-2 2','M7 9h7','M7 12h7','M7 15h4']};
function ico(n,s){s=s||20;const v=document.createElementNS(NS,'svg');
 for(const [k,x] of Object.entries({viewBox:'0 0 24 24',width:s,height:s,fill:'none',stroke:'currentColor','stroke-width':1.8,'stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true'}))v.setAttribute(k,x);
 for(const d of IC[n]||[]){const p=document.createElementNS(NS,'path');p.setAttribute('d',d);v.appendChild(p)}return v}
function h(tag,attrs,...kids){const e=document.createElement(tag);
 for(const [k,v] of Object.entries(attrs||{})){if(k==='class')e.className=v;else if(k.startsWith('on'))e[k]=v;else if(v===true)e.setAttribute(k,'');else if(v!==false&&v!=null)e.setAttribute(k,v)}
 for(const c of kids.flat(2)){if(c==null||c===false)continue;e.append(c.nodeType?c:document.createTextNode(String(c)))}return e}
const $=id=>document.getElementById(id);
const MON=['jan','feb','márc','ápr','máj','jún','júl','aug','szept','okt','nov','dec'];
const TYPE={task:'Feladat',reminder:'Emlékeztető',event:'Esemény'};
const VIEWS=[['home','Főoldal','home'],['hud','HUD','hud'],['chat','Alfréd','chat'],['tasks','Teendők','tasks'],['notes','Jegyzetek','notes'],['reports','Jelentések','reports'],['news','Hírek','news'],['agents','Ügynökök','agents']];
const QUICK=['napi lista','mik a teendőim','rendszerállapot','van internet?','/sugo'];
let D=null,view='home',busy=false,filter='all',noteQ='',curAgent='alfred',agentSel='',devFilter='open',devDraft={};
const todayStr=()=>((D&&D.now)||'').slice(0,10);
function fmt(iso,time){if(!iso)return '';const d=iso.slice(0,10);if(d===todayStr())return time||'ma';
 return MON[+d.slice(5,7)-1]+'. '+(+d.slice(8,10))+'.'+(time?' '+time:'')}
const fmtItem=i=>fmt(i.due,i.time);
function card(cls,...k){return h('div',{class:'card '+cls},...k)}
function round(name,onclick,label){return h('button',{class:'round',title:label||'',onclick,'aria-label':label||name},ico(name,16))}


/* ---------- avatárok (beágyazott SVG, külső kép nélkül) ---------- */
/* ILLUSZTRÁCIÓ: ügynök-portrék saját palettával (marka.md 7.) */
const AVC={alfred:['#454b75','#15151c'],chronos:['#38bdf8','#1d4ed8'],jegyzet:['#fcd34d','#f59e0b'],oracle:['#a78bfa','#5b21b6'],rose:['#fda4af','#be123c'],szerkeszto:['#5eead4','#0f766e'],banner:['#fb923c','#991b1b'],sherlock:['#d6b98c','#5a3b1f'],pepper:['#fca5a5','#9f1239']};
const SK={fill:'none','stroke-linecap':'round','stroke-linejoin':'round'};
const AVS={
 alfred:[['path',{d:'M8 64Q10 47 32 47Q54 47 56 64Z',fill:'#1b1c26'}],['path',{d:'M25 47L32 58L39 47Z',fill:'#f4f4f6'}],['rect',{x:28,y:42,width:8,height:8,fill:'#e5b88f'}],
  ['circle',{cx:32,cy:31,r:13,fill:'#f0c8a0'}],['path',{d:'M19 29Q18 14 32 14Q46 14 45 29Q41 21 32 21Q23 21 19 29Z',fill:'#d9dae3'}],
  ['circle',{cx:26.5,cy:31,r:1.8,fill:'#222'}],['circle',{cx:37.5,cy:31,r:1.8,fill:'#222'}],['circle',{cx:37.5,cy:31,r:5,stroke:'#e8b923','stroke-width':1.6,...SK}],
  ['path',{d:'M42 34Q46 42 44 52',stroke:'#e8b923','stroke-width':1,...SK}],['path',{d:'M27.5 38.5Q32 41.5 36.5 38.5',stroke:'#7a5a3a','stroke-width':1.6,...SK}],
  ['path',{d:'M32 53L24 48.5V57.5Z',fill:'#ee4d5a'}],['path',{d:'M32 53L40 48.5V57.5Z',fill:'#ee4d5a'}],['circle',{cx:32,cy:53,r:2.4,fill:'#c0303d'}]],
 chronos:[['circle',{cx:16,cy:19,r:7,fill:'#ffd35c',stroke:'#a8780f','stroke-width':1.5}],['circle',{cx:48,cy:19,r:7,fill:'#ffd35c',stroke:'#a8780f','stroke-width':1.5}],
  ['path',{d:'M20 54L15 60M44 54L49 60',stroke:'#0b2a52','stroke-width':3,...SK}],
  ['circle',{cx:32,cy:35,r:20,fill:'#fff',stroke:'#0b2a52','stroke-width':3}],['path',{d:'M32 19V22M32 48V51M16 35H19M45 35H48',stroke:'#0b2a52','stroke-width':2,...SK}],
  ['path',{d:'M32 35V25',stroke:'#0b2a52','stroke-width':3,...SK}],['path',{d:'M32 35L40 39',stroke:'#e11d48','stroke-width':2.6,...SK}],['circle',{cx:32,cy:35,r:2.5,fill:'#0b2a52'}]],
 jegyzet:[['rect',{x:15,y:11,width:30,height:42,rx:4,fill:'#fffdf5'}],['path',{d:'M21 24H39M21 31H39M21 38H33',stroke:'#d0a94c','stroke-width':2,...SK}],
  ['circle',{cx:22,cy:11,r:2.3,fill:'#7c4a03'}],['circle',{cx:30,cy:11,r:2.3,fill:'#7c4a03'}],['circle',{cx:38,cy:11,r:2.3,fill:'#7c4a03'}],
  ['path',{d:'M40 52L52 27L58 30L46 55Z',fill:'#ee6a5b'}],['path',{d:'M52 27L58 30L59.6 26.6Q57 24 54 25.4Z',fill:'#f8b9b1'}],['path',{d:'M40 52L46 55L38 58Z',fill:'#f0c8a0'}],['path',{d:'M38 58L39.3 55.3L40.7 56.5Z',fill:'#222'}]],
 oracle:[['path',{d:'M19 50H45L42 58H22Z',fill:'#2c1a5e'}],['circle',{cx:32,cy:31,r:19,fill:'#e9ddff','fill-opacity':.28,stroke:'#efe6ff','stroke-width':2}],
  ['path',{d:'M20 31Q32 20 44 31Q32 42 20 31Z',fill:'#fff'}],['circle',{cx:32,cy:31,r:5,fill:'#7c3aed'}],['circle',{cx:32,cy:31,r:2.2,fill:'#12072e'}],['circle',{cx:33.6,cy:29.4,r:1,fill:'#fff'}],
  ['path',{d:'M11 12L12.4 16L16.4 17.4L12.4 18.8L11 22.8L9.6 18.8L5.6 17.4L9.6 16Z',fill:'#ffe08a'}],['path',{d:'M54 6L55.1 9L58.1 10.1L55.1 11.2L54 14.2L52.9 11.2L49.9 10.1L52.9 9Z',fill:'#ffe08a'}],['path',{d:'M55 40L55.8 42.2L58 43L55.8 43.8L55 46L54.2 43.8L52 43L54.2 42.2Z',fill:'#fff'}]],
 rose:[['path',{d:'M10 64Q12 49 32 49Q52 49 54 64Z',fill:'#fff3f5'}],['rect',{x:28,y:42,width:8,height:9,fill:'#e5b88f'}],
  ['path',{d:'M16 41Q12 11 32 11Q52 11 48 41L43 41Q44 22 32 22Q20 22 21 41Z',fill:'#4a2a22'}],['circle',{cx:32,cy:31,r:12.5,fill:'#f4cfae'}],
  ['path',{d:'M19.5 29Q21.5 17 32 17Q42.5 17 44.5 29Q38 22.5 32 23.5Q26 22.5 19.5 29Z',fill:'#4a2a22'}],
  ['circle',{cx:27,cy:32,r:4.3,stroke:'#2a2a33','stroke-width':1.6,...SK}],['circle',{cx:37,cy:32,r:4.3,stroke:'#2a2a33','stroke-width':1.6,...SK}],['path',{d:'M31.3 32H32.7',stroke:'#2a2a33','stroke-width':1.4,...SK}],
  ['path',{d:'M28.5 38.5Q32 41.5 35.5 38.5',stroke:'#c2455a','stroke-width':1.6,...SK}],
  ['circle',{cx:50,cy:46,r:6.5,fill:'#fff','fill-opacity':.3,stroke:'#fff','stroke-width':3}],['path',{d:'M54.8 50.8L60 56',stroke:'#fff','stroke-width':3.6,...SK}]],
 szerkeszto:[['path',{d:'M32 7L45 33L37 48H27L19 33Z',fill:'#f4f6fb',stroke:'#0b3d3a','stroke-width':2.2,'stroke-linejoin':'round'}],['path',{d:'M32 28V46',stroke:'#0b3d3a','stroke-width':2,...SK}],
  ['circle',{cx:32,cy:25,r:3,fill:'#0f766e'}],['rect',{x:25,y:48,width:14,height:5,rx:2,fill:'#0b3d3a'}],['path',{d:'M14 59Q22 55 30 59T46 59T50 59',stroke:'#fff','stroke-width':2.4,...SK}]],
 pepper:[['path',{d:'M9 64Q11 49 32 49Q53 49 55 64Z',fill:'#be123c'}],['rect',{x:28,y:42,width:8,height:9,fill:'#e5b88f'}],['path',{d:'M16 44Q10 20 24 13Q40 8 47 22Q51 33 45 44L40 44Q43 28 33 22Q24 20 22 44Z',fill:'#c2410c'}],
  ['circle',{cx:32,cy:31,r:12,fill:'#f4cfae'}],['path',{d:'M20 28Q24 15 38 17Q46 19 44 29Q38 22 30 23Q24 24 20 28Z',fill:'#c2410c'}],['circle',{cx:27,cy:32,r:1.7,fill:'#222'}],['circle',{cx:37,cy:32,r:1.7,fill:'#222'}],
  ['path',{d:'M28 38Q32 41.5 36 38',stroke:'#c2455a','stroke-width':1.7,...SK}],['rect',{x:41,y:44,width:16,height:12,rx:2,fill:'#fff',stroke:'#9f1239','stroke-width':1.6}],['path',{d:'M41.8 45.5L49 51L56.2 45.5',stroke:'#9f1239','stroke-width':1.5,...SK}]],
 sherlock:[['path',{d:'M6 64Q9 48 32 48Q55 48 58 64Z',fill:'#6b4a2b'}],['path',{d:'M25 48L32 59L39 48Z',fill:'#f4efe4'}],['rect',{x:28,y:41,width:8,height:9,fill:'#e5b88f'}],
  ['circle',{cx:32,cy:32,r:12.5,fill:'#f0c8a0'}],['path',{d:'M17.5 29Q16 14 32 12Q48 14 46.5 29Q40 22 32 22Q24 22 17.5 29Z',fill:'#8a6a3e'}],['path',{d:'M17.5 29Q32 25 46.5 29',stroke:'#5a3b1f','stroke-width':1.6,...SK}],
  ['path',{d:'M26 13Q32 5 38 13Z',fill:'#7a5a30'}],['path',{d:'M12 27Q9 24 12 21Q17 22 18 28Z',fill:'#7a5a30'}],['path',{d:'M52 27Q55 24 52 21Q47 22 46 28Z',fill:'#7a5a30'}],
  ['path',{d:'M26 31.5H29M35 31.5H38',stroke:'#222','stroke-width':2,...SK}],['path',{d:'M28.5 38.5Q32 40.5 35.5 38.5',stroke:'#7a5a3a','stroke-width':1.5,...SK}],
  ['circle',{cx:47,cy:47,r:8.5,fill:'#fff','fill-opacity':.28,stroke:'#f1d9a8','stroke-width':3.2}],['path',{d:'M53 53L60 60',stroke:'#f1d9a8','stroke-width':4,...SK}]],
 banner:[['path',{d:'M32 6L51 13V32Q51 49 32 58Q13 49 13 32V13Z',fill:'#eef1f8'}],['path',{d:'M32 12L45.5 17.2V32Q45.5 44 32 51.5Q18.5 44 18.5 32V17.2Z',fill:'#222a45'}],
  ['rect',{x:21,y:25,width:22,height:8,rx:4,fill:'#5ef0c8'}],['rect',{x:25,y:27.4,width:5,height:3,rx:1.5,fill:'#fff','fill-opacity':.6}],
  ['path',{d:'M26 41H31L33 37L35 44L37 41H40',stroke:'#5ef0c8','stroke-width':1.8,...SK}]]};
function svgEl(t,a){const e=document.createElementNS(NS,t);for(const [k,v] of Object.entries(a))e.setAttribute(k,v);return e}
function avatar(name,label,size){size=size||40;
 const s=h('span',{class:'avatar',style:'width:'+size+'px;height:'+size+'px;font-size:'+Math.round(size*.42)+'px','aria-hidden':'true'});
 const parts=AVS[name];
 if(parts){const c=AVC[name];s.style.setProperty('--g1',c[0]);s.style.setProperty('--g2',c[1]);
  const v=svgEl('svg',{viewBox:'0 0 64 64'});for(const [t,a] of parts)v.appendChild(svgEl(t,a));s.appendChild(v)}
 else{let x=0;for(const ch of String(name))x=(x*31+ch.charCodeAt(0))%360;
  s.style.setProperty('--g1','hsl('+x+' 70% 60%)');s.style.setProperty('--g2','hsl('+((x+40)%360)+' 65% 38%)');s.textContent=(label||name||'?')[0].toUpperCase()}
 return s}
/* /ILLUSZTRÁCIÓ */

/* ---------- navigáció ---------- */
function buildNav(){const n=$('navs');
 for(const [id,label,ic] of VIEWS){n.appendChild(h('button',{class:'nb',id:'nb-'+id,'aria-label':label,onclick:()=>go(id)},ico(ic,21),h('span',{class:'tip'},label),h('span',{class:'badge',id:'bd-'+id,hidden:true})))}}
/* U4 (#76): egységes vissza – minden oldalváltás böngésző-előzmény (Vissza gomb, Alt+←, egér/érintés vissza, kontroller B, Esc a teljes
   képernyős módokban). Ha az előzmény már ezt az URL-t mutatja (indulás, visszalépés, kézzel írt cím), nem kerül új bejegyzés. */
function navState(u){const st=history.state||{},n=st.n||0;
 if(location.hash===u)history.replaceState({n,prev:st.prev||''},'',u);else history.pushState({n:n+1,prev:$('title').textContent},'',u)}
function navCanBack(){return ((history.state||{}).n||0)>0}
function navBack(){if(navCanBack())history.back();else if(view!=='home')go('home')}
function go(v,sub){const was=view+'/'+agentSel;view=v;agentSel=v==='agents'?(sub||''):'';navState('#/'+v+(agentSel?'/'+agentSel:''));
 for(const [id,label] of VIEWS){$('v-'+id).classList.toggle('on',id===v);$('nb-'+id).classList.toggle('on',id===v);if(id===v)$('title').textContent=label}
 if(v==='tasks')$('b-bell').classList.remove('has');
 if(was!==view+'/'+agentSel)window.scrollTo(0,0);
 render();if(v==='chat'&&matchMedia('(min-width:821px)').matches)$('in').focus();
 const lg=$('log');if(lg)lg.scrollTop=lg.scrollHeight;refresh()}
function ask(text){go('chat');say(text)}
function prefill(text,hint){go('chat');const i=$('in');i.value=text;i.placeholder=hint||'Mondd, mit szeretnél…';i.focus();i.setSelectionRange(text.length,text.length)}

/* ---------- főoldal ---------- */
function hero(){const c=D.counts,total=c.today+c.today_done,pct=total?Math.round(c.today_done/total*100):0;
 const head=c.overdue?['Van ',h('em',{},'lejárt'),' teendőd']:c.today?['Mára ',h('em',{},String(c.today)),' tétel van']:['Tiszta ',h('em',{},'nap'),' vár'];
 return card('hero span8',
  h('div',{class:'ch'},h('div',{},h('div',{class:'lab'},D.date_label),h('div',{class:'lab'},D.greeting+(D.name?', '+D.name:'')+' 👋')),
   h('button',{class:'pill',onclick:()=>go('chat')},ico('chat',16),'Beszélj Alfréddal')),
  h('h2',{class:'big'},head),
  h('div',{style:'margin-top:14px'},h('span',{class:'num'},String(c.today),h('small',{},'mai tétel'))),
  h('div',{class:'prog',title:pct+'%'},h('b',{style:'width:'+pct+'%'})),
  h('div',{class:'lab'},c.today_done+' / '+total+' kész ma'),
  h('div',{class:'tiles'},tile('bell','Lejárt',c.overdue,'tasks'),tile('tasks','Közelgő',c.upcoming,'tasks'),tile('notes','Jegyzet',c.notes,'notes')))}
function tile(ic,l,n,to){return h('button',{class:'tile',onclick:()=>go(to)},h('span',{class:'round'},ico(ic,16)),h('span',{},h('div',{class:'t'},String(n)),h('div',{class:'l'},l)))}
function itemRow(i){const done=i.bucket==='done',late=i.bucket==='overdue';
 const lead=i.type==='task'?h('button',{class:'ck'+(done?' on':''),disabled:done,title:done?'Kész':'Kész jelölése','aria-label':'Kész jelölése',onclick:()=>say('feladat '+i.id+' kész',{quiet:true})},done?ico('check',14):null)
  :h('span',{class:'tg'},ico(i.type==='reminder'?'bell':'cal',14));
 return h('div',{class:'row'+(done?' done':'')},lead,h('div',{class:'body'},h('div',{class:'t'},i.title),h('div',{class:'m'},TYPE[i.type]+(i.agent?' · '+i.agent:''))),
  fmtItem(i)?h('span',{class:'due'+(late?' late':'')},(late?'lejárt · ':'')+fmtItem(i)):null)}
function todayCard(){const its=D.items.filter(i=>i.bucket==='today'||(i.bucket==='done'&&(i.due||'').slice(0,10)===todayStr()));
 return card('span4 rows2',h('div',{class:'ch'},h('div',{},h('h2',{},'Ma'),h('div',{class:'lab'},D.date_label)),round('plus',()=>prefill('emlékeztess ','pl. holnap 9-kor, hogy hívjam Pétert'),'Új emlékeztető')),
  h('div',{class:'week'},D.week.map(w=>h('div',{class:'wd'+(w.today?' today':'')},h('span',{},w.dow),h('b',{},String(w.day)),w.n?h('i'):null))),
  its.length?h('div',{class:'list'},its.map(itemRow)):h('div',{class:'empty'},'Mára nincs semmi beütemezve.'),
  D.counts.overdue?h('button',{class:'btn ghost',style:'margin-top:10px',onclick:()=>go('tasks')},ico('alert',15),D.counts.overdue+' lejárt tétel'):null)}
/* ---------- Sherlock: hírek ---------- */
let newsTab='top',newsPortal='',newsQ='',newsIdx=0;
/* külső link csak https */
const safeUrl=u=>/^https:\/\/[^\s<>"']+$/i.test(u||'')?u:null;
function newsLink(r,cls){const u=safeUrl(r.link);return u?h('a',{class:cls||'',href:u,target:'_blank',rel:'noopener noreferrer'},r.title):h('span',{class:cls||'tt'},r.title)}
const newsMeta=r=>r.source+' · '+r.ago+(r.coverage>1?' · '+r.coverage+' portál írja':'');
function newsFeature(){const t=(D.news&&D.news.top||[]).slice(0,10);if(!t.length)return null;const r=t[newsIdx%t.length];
 return h('div',{class:'nfeat',id:'nw-feat'},h('div',{class:'m'},'#'+(D.news.top.indexOf(r)+1)+' · '+newsMeta(r)),newsLink(r,'tt'),r.summary?h('p',{},r.summary):null)}
function newsCard(){const n=D.news;
 if(!n)return card('span8',h('div',{class:'ch'},h('h2',{},'Hírek')),h('div',{class:'empty'},'Sherlock nincs bekötve.'));
 const s=n.status,t=n.top;
 const sub=h('div',{class:'lab'},s.following?h('span',{class:'livedot'}):null,(s.following?'élő követés · '+s.interval_min+' percenként':'követés ki')+' · '+(s.last_age?'frissítve '+s.last_age:'még nem frissült'));
 const head=h('div',{class:'ch'},h('div',{style:'display:flex;align-items:center;gap:10px;min-width:0'},avatar('sherlock','Sherlock',38),h('div',{style:'min-width:0'},h('h2',{},'Hírek · Sherlock'),sub)),round('arrow',()=>go('news'),'Összes hír'));
 if(!t.length)return card('span8',head,h('div',{class:'empty'},'Még nincs betöltött hír. A lekérés jóváhagyást kér (a hírportálok szervereit érinti).'),
  h('div',{style:'display:flex;gap:8px;flex-wrap:wrap'},h('button',{class:'btn',onclick:()=>say('frissítsd a híreket',{quiet:true})},ico('arrow',15),'Hírek betöltése'),
   h('button',{class:'btn ghost',onclick:()=>say('kövesd a híreket',{quiet:true})},ico('bolt',15),'Folyamatos követés')));
 return card('span8',head,h('div',{class:'nw'},newsFeature(),h('div',{class:'list',style:'margin-top:6px'},t.slice(0,4).map((r,k)=>newsRow(r,k+1,false)))),
  h('div',{class:'nfoot'},'Top 50 hír '+s.ok+'/'+s.feeds+' csatornából · népszerűség: becslés'))}
function newsRow(r,rank,full){return h('div',{class:'nr'},h('span',{class:'rk'+(rank<=3?' t3':'')},String(rank)),
 h('div',{class:'body'},newsLink(r,'tt'),h('div',{class:'m'},newsMeta(r)),full&&r.summary?h('p',{},r.summary):null))}
function newsListNodes(){const n=D.news,q=newsQ.trim().toLowerCase();
 const rows=n.top.map((r,k)=>[r,k+1]).filter(([r])=>(!newsPortal||r.portals.includes(newsPortal)||r.source===newsPortal)&&(!q||(r.title+' '+r.summary+' '+r.source).toLowerCase().includes(q)));
 return rows.length?rows.map(([r,k])=>newsRow(r,k,true)):[h('div',{class:'empty'},n.top.length?'Nincs találat erre a szűrésre.':'Még nincs betöltött hír – nyomd meg a Frissítés gombot.')]}
function renderNews(){const v=$('v-news'),n=D.news;
 if(!n){v.replaceChildren(card('',h('div',{class:'empty'},'Sherlock nincs bekötve ebben a példányban.')));return}
 const s=n.status;
 const tab=(id,l)=>h('button',{class:'chip'+(newsTab===id?' on':''),onclick:()=>{newsTab=id;renderNews()}},l);
 const bar=h('div',{class:'chips'},tab('top','Top 50 hír'),tab('portals','Top 25 portál'),h('span',{class:'sp'}),
  h('button',{class:'btn ghost',onclick:()=>say('frissítsd a híreket',{quiet:true})},ico('arrow',15),'Frissítés'),
  h('button',{class:'btn',onclick:()=>say(s.following?'állítsd le a hírkövetést':'kövesd a híreket',{quiet:true})},ico('bolt',15),s.following?'Követés leállítása':'Követés bekapcsolása'));
 const stat=card('',h('div',{style:'display:flex;align-items:center;gap:12px;flex-wrap:wrap'},avatar('sherlock','Sherlock',44),
  h('div',{style:'flex:1;min-width:200px'},h('div',{class:'lab'},s.following?h('span',{class:'livedot'}):null,s.following?'élő követés · '+s.interval_min+' percenként':'követés ki'),
   h('div',{style:'font-weight:600'},s.feeds+' csatorna · '+s.ok+' működik · '+s.failed+' hibás · '+s.unchecked+' ellenőrizetlen'),
   h('div',{class:'lab'},(s.last_age?'utolsó frissítés: '+s.last_age:'még nem frissült')+' · '+s.items+' hír a tárban')),
  h('button',{class:'btn ghost',onclick:()=>prefill('vedd fel ezt az RSS csatornát https://','pl. https://példa.hu/rss.xml')},ico('plus',15),'Saját csatorna')));
 let body;
 if(newsTab==='top'){
  const qi=h('input',{id:'nw-q',autocomplete:'off',placeholder:'Keresés a top 50-ben…',value:newsQ,oninput:e=>{newsQ=e.target.value;const l=$('nlist');if(l)l.replaceChildren(...newsListNodes())}});
  body=card('',h('div',{class:'chips'},h('label',{class:'srch nw-q'},ico('search',16),qi),
    newsPortal?h('button',{class:'chip on',onclick:()=>{newsPortal='';renderNews()}},newsPortal+' ✕'):null),
   h('div',{class:'list',id:'nlist'},newsListNodes()))}
 else{const mx=Math.max(1,...n.portals.map(p=>p.readers||0));
  body=card('',h('div',{class:'list'},n.portals.map(p=>h('button',{class:'nr',title:'Hírek erről a portálról',onclick:()=>{newsPortal=p.name;newsTab='top';renderNews()}},
   h('span',{class:'rk'+(p.rank<=3?' t3':'')},String(p.rank)),
   h('div',{class:'body'},h('div',{style:'display:flex;gap:8px;align-items:center'},h('span',{class:'tt',style:'flex:1;min-width:0'},p.name),
     h('span',{class:'tag'},p.items+' hír'),h('span',{class:'sd '+(p.state==='működik'?'ok':p.state==='hiba'?'crit':'')})),
    h('div',{class:'rbar'+(p.readers?'':' est')},h('b',{style:'width:'+(p.readers?Math.round(p.readers/mx*100):8)+'%'})),
    h('div',{class:'m'},(p.readers?p.readers+' ezer napi valós felhasználó (Gemius)':'becsült hely – nincs mért adat')+' · csatorna: '+p.state+(p.error?' ('+p.error+')':'')))))))}
 v.replaceChildren(bar,stat,h('div',{style:'height:14px'}),body,
  h('div',{class:'nfoot'},'A portálok sorrendje: 1–9. hely a DKT–Gemius 2026. januári mérése (napi valós felhasználók), a 10–25. hely szerkesztői becslés. A hírek rangja becslés: a portál súlya, a frissesség, és az, hogy hány portál közli ugyanazt – valódi kattintásszám nincs benne. A csatornacímek az első frissítéskor igazolódnak.'))}

function agentsCard(){return card('span4',h('div',{class:'ch'},h('h2',{},'Ügynökök'),round('arrow',()=>go('agents'),'Összes')),
  h('div',{class:'list'},D.agents.slice(0,8).map(a=>h('button',{class:'ag',onclick:()=>go('agents',a.name)},avatar(a.name,a.label,34),h('span',{class:'sd '+a.status}),h('span',{style:'min-width:0'},h('div',{class:'n'},a.label),h('div',{class:'d'},a.detail))))))}
function hotCard(){const c=D.counts,mx=Math.max(1,c.overdue,c.today,c.upcoming);
 const bar=(l,n)=>h('div',{class:'bar'},h('span',{},l),h('div',{class:'tr'},h('b',{style:'width:'+Math.round(n/mx*100)+'%'})),h('span',{},String(n)));
 return card('hot span4',h('div',{class:'ch'},h('h2',{},'Sürgős'),round('arrow',()=>go('tasks'),'Teendők')),
  h('div',{class:'num'},String(c.overdue)),h('div',{class:'lab'},c.overdue?'lejárt tétel':'nincs lejárt tétel'),
  h('div',{class:'bars'},bar('Lejárt',c.overdue),bar('Ma',c.today),bar('Közelgő',c.upcoming)),
  nextUp(),
  D.pending?h('button',{class:'pill',style:'margin-top:14px;background:var(--on-acc);color:var(--acc)',onclick:()=>go('chat')},ico('alert',15),'Jóváhagyásra vár valami'):null)}
function nextUp(){const n=D.items.filter(i=>i.bucket==='upcoming'||i.bucket==='today').filter(i=>!i.time||i.due>D.now).slice(0,2);
 if(!n.length)return null;
 return h('div',{style:'margin-top:16px'},h('div',{class:'lab',style:'margin-bottom:6px'},'Következő'),
  n.map(i=>h('div',{style:'display:flex;justify-content:space-between;gap:10px;padding:7px 0;border-top:1px solid var(--white-a25);font-size:14px'},h('span',{style:'min-width:0;overflow-wrap:anywhere'},i.title),h('span',{style:'opacity:.85;white-space:nowrap'},fmtItem(i)))))}
function sysCard(){const s=D.state||{},b=s.banner;const body=[];
 if(b){const t=b.temp,used=b.ram_total_gb&&b.ram_free_gb!=null?Math.round((1-b.ram_free_gb/b.ram_total_gb)*100):null;
  const cls=t>=95?'crit':t>=85?'warn':'';
  body.push(h('div',{class:'num'},t!=null?Math.round(t)+' °C':'—'),h('div',{class:'lab'},'CPU hőmérséklet'));
  body.push(h('div',{class:'bars'},
   h('div',{class:'bar'},h('span',{},'CPU'),h('div',{class:'tr'},h('b',{class:cls,style:'width:'+Math.min(100,t||0)+'%'})),h('span',{},t!=null?Math.round(t):'?')),
   h('div',{class:'bar'},h('span',{},'RAM'),h('div',{class:'tr'},h('b',{class:used>=95?'crit':used>=85?'warn':'',style:'width:'+(used||0)+'%'})),h('span',{},used!=null?used+'%':'?'))));
  body.push(h('div',{class:'lab',style:'margin-top:10px'},(b.ram_free_gb!=null?b.ram_free_gb+' GB szabad · ':'')+'modell: '+(b.model||'üres')));
 }else body.push(h('div',{class:'empty'},'Nincs rendszeradat.'));
 return card('dark span4',h('div',{class:'ch'},h('h2',{},'Rendszer'),h('span',{class:'round'},ico('cpu',16))),body,
  h('div',{class:'lab',style:'margin-top:6px'},(s.online?'online':s.online===false?'offline':'hálózat: ?')+' · '+(s.short?'rövid mód':'normál mód')))}
function repCard(){const r=D.reports.slice(0,3);
 return card('span4',h('div',{class:'ch'},h('h2',{},'Rose jelentések'),round('arrow',()=>go('reports'),'Összes')),
  r.length?h('div',{class:'list'},r.map(x=>h('button',{class:'ag',onclick:()=>openReport(x)},h('span',{style:'min-width:0'},h('div',{class:'n'},x.title),h('div',{class:'d'},x.date))))):h('div',{class:'empty'},'Még nincs jelentés. Próbáld: „Rose, nézz utána: …”'))}
function noteCard(){const r=D.notes.slice(0,3);
 return card('span4',h('div',{class:'ch'},h('h2',{},'Jegyzetek'),round('plus',()=>prefill('jegyezd meg: ','pl. a wifi jelszó a hűtőn van'),'Új jegyzet')),
  r.length?h('div',{class:'list'},r.map(x=>h('button',{class:'ag',onclick:()=>go('notes')},h('span',{style:'min-width:0'},h('div',{class:'n',style:'font-weight:500;overflow-wrap:anywhere'},x.text.slice(0,70)),h('div',{class:'d'},fmt(x.created,x.created.slice(11,16))))))):h('div',{class:'empty'},'Nincs jegyzet.'))}
function renderHome(){const v=$('v-home');v.replaceChildren(h('div',{class:'grid'},hero(),todayCard(),newsCard(),agentsCard(),hotCard(),sysCard(),repCard(),noteCard()))}

/* ---------- teendők ---------- */
function renderTasks(){const c=D.counts,v=$('v-tasks');
 const stat=(l,n,cls)=>card('stat '+(cls||''),h('div',{class:'lab'},l),h('div',{class:'num'},String(n)));
 const F=[['all','Mind'],['task','Feladatok'],['reminder','Emlékeztetők'],['event','Események']];
 const ok=i=>filter==='all'||i.type===filter;
 const sec=(title,list)=>card('',h('div',{class:'ch'},h('h2',{},title,h('span',{class:'cnt'},String(list.length)))),list.length?h('div',{class:'list'},list.map(itemRow)):h('div',{class:'empty'},({'Lejárt':'Nincs lejárt tétel.','Ma':'Mára nincs tétel.','Közelgő':'Nincs közelgő tétel.','Kész':'Még nincs kész tétel.'})[title]));
 const by=b=>D.items.filter(i=>ok(i)&&(Array.isArray(b)?b.includes(i.bucket):i.bucket===b));
 v.replaceChildren(h('div',{class:'stats'},stat('Lejárt',c.overdue,'hot'),stat('Ma',c.today),stat('Közelgő',c.upcoming),stat('Kész',c.done)),
  h('div',{class:'chips'},F.map(([k,l])=>h('button',{class:'chip'+(filter===k?' on':''),onclick:()=>{filter=k;renderTasks()}},l)),h('span',{class:'sp'}),
   h('button',{class:'btn',onclick:()=>prefill('új feladat: ','pl. számla befizetése')},ico('plus',15),'Feladat'),
   h('button',{class:'btn ghost',onclick:()=>prefill('emlékeztess ','pl. holnap 9-kor, hogy hívjam Pétert')},ico('bell',15),'Emlékeztető')),
  ...(D.items.length?[]:[card('',h('p',{},'Még nincs teendőd.'),h('p',{class:'empty'},'Fent a „Feladat” vagy „Emlékeztető” gombbal, vagy írd/mondd: „új feladat: számla befizetése péntekig”, „emlékeztess holnap 9-kor, hogy hívjam Pétert”.'))]),
  ...(D.items.length?[h('div',{class:'two'},h('div',{style:'display:flex;flex-direction:column;gap:14px;min-width:0'},sec('Lejárt',by('overdue')),sec('Ma',by('today'))),
   h('div',{style:'display:flex;flex-direction:column;gap:14px;min-width:0'},sec('Közelgő',by(['upcoming','open'])),sec('Kész',by('done'))))]:[]))}

/* ---------- jegyzetek ---------- */
function renderNotes(){const v=$('v-notes'),q=noteQ.toLowerCase();
 const list=D.notes.filter(n=>!q||n.text.toLowerCase().includes(q));
 const inp=h('input',{placeholder:'Keresés a jegyzetekben…',value:noteQ,oninput:e=>{noteQ=e.target.value;renderNotesGrid()}});
 v.replaceChildren(h('div',{class:'chips'},h('label',{class:'srch'},ico('search',16),inp),h('span',{class:'sp'}),
  h('button',{class:'btn',onclick:()=>prefill('jegyezd meg: ','pl. a wifi jelszó a hűtőn van')},ico('plus',15),'Új jegyzet')),h('div',{class:'cards',id:'ngrid'}));
 renderNotesGrid()}
function renderNotesGrid(){const g=$('ngrid');if(!g)return;const q=noteQ.toLowerCase();
 const list=D.notes.filter(n=>!q||n.text.toLowerCase().includes(q));
 g.replaceChildren(...(list.length?list.map((n,k)=>h('div',{class:'card note t'+(k%3===1?1:k%3===2?2:0)},h('p',{},n.text),
  h('div',{class:'f'},h('span',{},fmt(n.created,n.created.slice(11,16))),h('button',{class:'xs',title:'Törlés (jóváhagyással)','aria-label':'Törlés',onclick:()=>ask('töröld a '+n.id+'. jegyzetet')},ico('trash',14))))):[h('div',{class:'empty'},q?'Nincs találat.':'Még nincs jegyzet. Az „Új jegyzet” gombbal, vagy írd/mondd: „jegyezd meg: a wifi jelszó a hűtőn van”. Később elég rákérdezni: „mit jegyeztem fel a wifiről?”')]))}

/* ---------- jelentések ---------- */
function renderReports(){const v=$('v-reports'),r=D.reports;
 v.replaceChildren(h('div',{class:'chips'},h('span',{class:'lab'},r.length+' jelentés'),h('span',{class:'sp'}),
  h('button',{class:'btn',onclick:()=>prefill('Rose, nézz utána: ','pl. a Duna hossza')},ico('search',15),'Új kutatás')),
  r.length?h('div',{class:'cards wide'},r.map((x,k)=>h('button',{class:'card rep'+(k===0?' soft':''),onclick:()=>openReport(x)},h('h3',{},x.title),h('p',{},x.snippet||'—'),h('div',{class:'f'},x.date+' · '+Math.max(1,Math.round(x.size/1024))+' KB')))):
   card('',h('div',{class:'empty'},'Még nincs Rose-jelentés. Kérd így: „Rose, nézz utána: a Duna hossza”.')))}
async function openReport(x){const body=h('pre',{class:'doc'},'Betöltés…');
 const m=h('div',{class:'modal',onclick:e=>{if(e.target===m)m.remove()}},h('div',{class:'sheet'},
  h('div',{class:'sheet-h'},h('h3',{},x.title),h('button',{class:'ib',title:'Másolás','aria-label':'Másolás',onclick:()=>{try{navigator.clipboard.writeText(body.textContent);toast('Másolva.')}catch(e){toast('A másolás itt nem érhető el.','warn')}}},ico('notes',18)),
   h('button',{class:'ib x',title:'Bezár','aria-label':'Bezár',onclick:()=>m.remove()},ico('plus',18))),body));
 document.body.appendChild(m);
 try{const r=await fetch('/api/report?name='+encodeURIComponent(x.name));const j=await r.json();body.textContent=r.ok?j.text:(j.error||'Nem olvasható.')}catch(e){body.textContent='Kapcsolati hiba: '+e}}

/* ---------- ügynökök ---------- */
const RISK={read:'olvasás',write:'írás',destructive:'törlés',external:'külső hívás'};
const PST={running:'fut',waiting:'vár',watching:'figyel'};
const agentByName=n=>D.agents.find(a=>a.name===n);
function copyText(t){try{if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(t).then(()=>toast('Másolva.'),()=>toast('A másolás nem sikerült.','warn'));return}}catch(e){}
 const ta=h('textarea',{style:'position:fixed;left:-999px;top:0'},t);document.body.appendChild(ta);ta.select();
 let ok=false;try{ok=document.execCommand('copy')}catch(e){}ta.remove();toast(ok?'Másolva.':'A másolás itt nem érhető el.',ok?'':'warn')}
function devRows(agent,st){return (D.dev||[]).filter(d=>(!agent||d.agent===agent)&&(st==='all'||d.status===st))}
function devText(rows,title){const by={};for(const r of rows)(by[r.agent]=by[r.agent]||[]).push(r);
 const out=[title];for(const [k,v] of Object.entries(by)){const a=agentByName(k);out.push('',(a?a.label:k)+':');for(const r of v.slice().reverse())out.push('• #'+r.id+' ['+String(r.created).slice(0,10)+'] '+r.text)}
 return out.join('\n')}
function devRow(r,showAgent){const a=agentByName(r.agent),done=r.status==='done';
 return h('div',{class:'dr'+(done?' done':'')},showAgent&&a?avatar(a.name,a.label,30):null,
  h('div',{class:'body'},h('div',{class:'t'},r.text),h('div',{class:'m'},'#'+r.id+' · '+String(r.created).slice(0,10)+(showAgent&&a?' · '+a.label:''))),
  h('button',{class:'btn ghost',title:done?'Újranyitás':'Lezárás',onclick:()=>say('fejlesztési igény '+r.id+(done?' újra':' kész'),{quiet:true})},done?'Újra':'✓ Kész'))}
async function sendDev(agent){const t=(devDraft[agent]||'').replace(/\s+/g,' ').trim();
 if(t.length<3){toast('Írj le legalább pár szót.','warn');return}
 if(busy){toast('Alfréd épp dolgozik – próbáld újra pár másodperc múlva.','warn');return}
 devDraft[agent]='';const ta=$('dev-in');if(ta){ta.value='';ta.blur()}
 await say('fejlesztési igény '+agent+': '+t,{quiet:true})}
function devCard(a){const rows=devRows(a.name,'all').sort((x,y)=>(x.status==='done')-(y.status==='done')||y.id-x.id);
 const ta=h('textarea',{class:'dev',id:'dev-in',maxlength:1000,rows:4,placeholder:'Mit fejlesszen ez az ügynök? Írd le szabadon – pl. „tudjon heti ismétlődő emlékeztetőt”.',
  oninput:e=>{devDraft[a.name]=e.target.value}});ta.value=devDraft[a.name]||'';
 return card('sec',h('h2',{},'Fejlesztést igényel'),h('p',{style:'margin-bottom:10px'},'Ide írhatod, mit tanuljon még a(z) '+a.label+'. Elmentődik, és később egy paranccsal előhívható.'),ta,
  h('div',{class:'devbar'},h('span',{class:'lab'},'Az Alfréd naplózza, a titkokat kiszűri.'),h('button',{class:'btn',onclick:()=>sendDev(a.name)},ico('send',15),'Küldés')),
  rows.length?h('div',{class:'list',style:'margin-top:8px'},rows.map(r=>devRow(r,false))):h('div',{class:'empty'},'Még nincs fejlesztési igény ehhez az ügynökhöz.'))}
function procRows(a){return a.processes.length?a.processes.map(p=>h('div',{class:'proc'},h('span',{class:'ps '+p.state},PST[p.state]||p.state),
  h('div',{class:'body',style:'flex:1;min-width:0'},h('div',{class:'t',style:'font-weight:500;overflow-wrap:anywhere'},p.title),h('div',{class:'m',style:'font-size:12px;color:var(--dim);overflow-wrap:anywhere'},p.detail+(p.since?' · '+p.since:''))))):[h('div',{class:'empty'},'Most nincs aktív folyamat.')]}
function renderAgentDetail(a){const v=$('v-agents'),p=a.profile;$('title').textContent=a.label;
 const run=a.processes.filter(x=>x.state==='running').length;
 const head=card('',h('div',{class:'dh'},avatar(a.name,a.label,92),
  h('div',{class:'meta'},h('div',{class:'lab'},p.role),h('h2',{},a.label),h('div',{class:'lab',style:'margin-top:4px'},a.description),
   h('div',{class:'tags',style:'margin-top:10px'},h('span',{class:'sd '+a.status}),h('span',{class:'tag'},a.detail||'—'),h('span',{class:'tag b'},a.builtin?'beépített':'egyéni'),h('span',{class:'tag'},a.tools.length+' eszköz'),a.dev_open?h('span',{class:'tag b'},a.dev_open+' nyitott igény'):null),
   h('div',{class:'acts'},h('button',{class:'btn',onclick:()=>a.name==='banner'?ask('rendszerállapot'):prefill(a.prefix,a.hint)},ico('chat',15),'Kérdezd'),
    a.name==='sherlock'?h('button',{class:'btn ghost',onclick:()=>go('news')},ico('news',15),'Hírek megnyitása'):null,
    h('button',{class:'btn ghost',onclick:()=>{const t=$('dev-in');if(t){t.scrollIntoView({behavior:'smooth',block:'center'});t.focus()}}},ico('plus',15),'Fejlesztést igényel')))));
 const proc=card('sec',h('div',{class:'ch'},h('h2',{style:'margin:0'},'Aktív folyamatok'),h('span',{class:'tag'+(run?' b':'')},run?run+' fut':a.processes.length+' figyelt')),...procRows(a));
 const duties=card('sec',h('h2',{},'Küldetés és feladatok'),h('p',{style:'margin-bottom:8px;color:var(--ink)'},p.mission),p.duties.map(d=>h('div',{class:'duty'},h('h4',{},d[0]),h('p',{},d[1]))));
 const steps=card('sec',h('h2',{},'Végrehajtás – lépésről lépésre'),h('ol',{},p.steps.map(x=>h('li',{},x))));
 const limits=card('sec',h('h2',{},'Korlátok'),h('ul',{},p.limits.map(x=>h('li',{},x))));
 const acts=card('sec',h('h2',{},'Legutóbbi tevékenység'),a.activity.length?h('div',{class:'list'},a.activity.map(x=>h('div',{class:'row'},h('span',{class:'tg'},ico('check',13)),h('div',{class:'body'},h('div',{class:'t',style:'font-size:14px'},x.text)),h('span',{class:'due'},String(x.ts).slice(5,16).replace('T',' '))))):h('div',{class:'empty'},'Még nincs rögzített tevékenység. Ha kérsz valamit ettől az ügynöktől (fent: Kérdezd), itt látod, mit csinált és mikor.'));
 const tools=card('sec',h('h2',{},'Eszközök'),a.tools.length?h('div',{},a.tools.map(t=>h('div',{class:'tool'+(t.available?'':' off')},h('div',{style:'flex:1;min-width:0'},h('code',{},t.name),h('div',{class:'d'},t.description)),h('span',{class:'tag '+t.risk},RISK[t.risk]||t.risk)))):h('div',{class:'empty'},'Nincs külön eszköze.'));
 const ex=card('sec',h('h2',{},'Példa-parancsok'),h('div',{class:'ex'},p.examples.map(e=>h('button',{onclick:()=>prefill(e)},e))));
 v.replaceChildren(h('div',{class:'crumbs'},h('button',{class:'btn ghost',onclick:()=>go('agents')},ico('arrow',15),'Vissza az ügynökökhöz')),head,
  h('div',{class:'dcols'},h('div',{class:'stack'},proc,duties,steps,limits),h('div',{class:'stack'},devCard(a),acts,tools,ex)))}
function allDevCard(){const rows=devRows('',devFilter);
 const chips=[['open','Nyitott'],['done','Kész'],['all','Mind']].map(c=>h('button',{class:'chip'+(devFilter===c[0]?' on':''),onclick:()=>{devFilter=c[0];renderAgents()}},c[1]));
 return card('sec',h('div',{class:'ch'},h('h2',{style:'margin:0'},'Összes fejlesztési igény'),h('button',{class:'btn ghost',onclick:()=>copyText(devText(rows,'Fejlesztési igények ('+({open:'nyitott',done:'kész',all:'mind'}[devFilter])+')'))},ico('notes',15),'Másolás')),
  h('div',{class:'chips',style:'margin:10px 0'},chips,h('span',{class:'sp'})),
  rows.length?h('div',{class:'list'},rows.map(r=>devRow(r,true))):h('div',{class:'empty'},'Nincs ilyen fejlesztési igény.'),
  h('div',{style:'margin-top:12px'},h('div',{class:'lab',style:'margin-bottom:6px'},'Parancssorból vagy a csevegőben:'),
   h('div',{class:'cmdhint'},'fejlesztési igények   ·   /fejlesztes oracle   ·   alfred --igenyek'),
   h('div',{style:'margin-top:10px'},h('button',{class:'btn',onclick:()=>ask('fejlesztési igények')},ico('chat',15),'Futtatás a csevegőben'))))}
function renderAgents(){const v=$('v-agents');
 if(agentSel){const a=agentByName(agentSel);if(a)return renderAgentDetail(a);agentSel=''}
 $('title').textContent='Ügynökök';
 const s=D.state||{},b=s.banner||{};
 const live=card('dark',h('div',{class:'ch'},h('div',{},h('h2',{},'Banner – élő rendszeradat'),h('div',{class:'lab'},b.why&&b.why.length?b.why.join('; '):'minden rendben')),h('span',{class:'round'},ico('cpu',16))),
  h('div',{class:'big3'},h('div',{},h('div',{class:'num'},b.temp!=null?Math.round(b.temp)+'°':'—'),h('div',{class:'lab'},'CPU hő')),
   h('div',{},h('div',{class:'num'},b.ram_free_gb!=null?String(b.ram_free_gb):'—'),h('div',{class:'lab'},'GB szabad RAM')),
   h('div',{},h('div',{class:'num',style:'font-size:22px;padding-top:12px;letter-spacing:0'},b.model||'üres'),h('div',{class:'lab'},'betöltött modell'))));
 const ags=h('div',{class:'cards wide',style:'margin-top:14px'},D.agents.map(a=>{const run=a.processes.find(x=>x.state==='running')||a.processes.find(x=>x.state==='waiting');
  const c=card('agc',h('div',{class:'top2'},avatar(a.name,a.label,56),h('div',{style:'flex:1;min-width:0'},h('h3',{},a.label),h('div',{class:'lab'},a.profile.role)),h('span',{class:'sd '+a.status})),
   h('div',{class:'lab'},a.detail),
   h('div',{class:'live'+(run?'':' idle')},run?h('span',{class:'pdot'}):null,run?run.title:'nincs futó folyamat'),
   h('p',{},a.description),
   h('div',{class:'tags'},h('span',{class:'tag b'},a.builtin?'beépített':'egyéni'),h('span',{class:'tag'},a.tools.length+' eszköz'),a.dev_open?h('span',{class:'tag b'},a.dev_open+' igény'):null),
   h('div',{style:'display:flex;gap:8px;flex-wrap:wrap'},h('button',{class:'btn',onclick:e=>{e.stopPropagation();go('agents',a.name)}},'Részletek'),
    h('button',{class:'btn ghost',onclick:e=>{e.stopPropagation();a.name==='banner'?ask('rendszerállapot'):prefill(a.prefix,a.hint)}},ico('chat',15),'Kérdezd')));
  c.onclick=()=>go('agents',a.name);return c}));
 v.replaceChildren(live,ags,h('div',{style:'margin-top:14px'},allDevCard()))}

/* ---------- chat ---------- */
function buildChat(){const v=$('v-chat');
 v.replaceChildren(h('div',{class:'chat'},
  h('aside',{class:'card cside',id:'c-list'}),
  h('section',{class:'card'},h('div',{class:'ch2'},avatar('alfred','Alfréd',38),h('div',{},h('div',{class:'n'},'Alfréd'),h('div',{class:'d',id:'c-sub'},'…'))),
   h('div',{id:'log','aria-live':'polite'}),h('div',{id:'quick'}),
   h('form',{id:'f',onsubmit:e=>{e.preventDefault();const i=$('in');const t=i.value;i.value='';i.placeholder='Mondd, mit szeretnél…';say(t)}},h('input',{id:'in',autocomplete:'off',placeholder:'Mondd, mit szeretnél…',enterkeyhint:'send'}),h('button',{id:'mic',type:'button','aria-label':'Beszéd (tartsd nyomva, vagy F9)',title:'Tartsd nyomva és beszélj (F9)'},ico('mic',19)),h('button',{id:'send','aria-label':'Küld'},ico('send',18)))),
  h('aside',{class:'card cside r',id:'c-side'})));
 for(const q of QUICK)$('quick').appendChild(h('button',{onclick:()=>say(q)},q));
 add('bot','Szia! Írj vagy kérdezz – a „/sugo” mutatja, mit tudok.')}
function renderChatSide(){const l=$('c-list'),r=$('c-side');if(!l)return;
 const ag=D.agents;
 l.replaceChildren(h('h3',{},'Ügynökök'),...ag.map(a=>h('button',{class:'cl'+(curAgent===a.name?' on':''),onclick:()=>{curAgent=a.name;if(a.name==='banner'){say('rendszerállapot')}else{const i=$('in');i.value=a.prefix;i.placeholder=a.hint||'Mondd, mit szeretnél…';i.focus()}renderChatSide()}},
  avatar(a.name,a.label,38),h('span',{style:'min-width:0'},h('div',{class:'n'},a.label),h('div',{class:'d'},a.detail)))));
 const s=D.state||{};
 r.replaceChildren(h('h3',{},'Gyors műveletek'),h('div',{class:'qa'},QUICK.map(q=>h('button',{onclick:()=>say(q)},q)),
  h('button',{onclick:()=>say(s.short?'normál mód':'röviden')},s.short?'Normál mód':'Rövid mód')),
  h('h3',{style:'margin-top:16px'},'Állapot'),h('div',{class:'lab'},(s.online?'online':s.online===false?'offline':'hálózat: ?')+' · '+(s.short?'rövid':'normál')+' mód'),
  h('div',{class:'lab'},s.banner?('modell: '+(s.banner.model||'üres')):''));
 $('c-sub').textContent=(s.online?'online':s.online===false?'offline':'?')+(s.banner&&s.banner.model?' · '+s.banner.model:'')+(s.short?' · rövid mód':'')}
function add(cls,text){const d=h('div',{class:'msg '+cls},text);const lg=$('log');lg.appendChild(d);lg.scrollTop=lg.scrollHeight;return d}
function clearBtns(){document.querySelectorAll('.btns').forEach(b=>b.remove())}
function setBusy(b){busy=b;document.body.classList.toggle('busy',b);for(const id of ['send','in','cmd-in','hud-in','hud-send']){const e=$(id);if(e)e.disabled=b}if(!b&&view==='chat'&&matchMedia('(min-width:821px)').matches)$('in').focus()}
function sys(t){add('sys',t);if($('hud-log'))hudAdd('sys',t)}
function toast(text,cls){const t=h('div',{class:'toast '+(cls||'')},text);$('toasts').appendChild(t);setTimeout(()=>t.remove(),6500)}
async function say(text,opt){opt=opt||{};text=String(text||'').trim();if(busy||!text)return;
 const quiet=!!opt.quiet,hud=!!opt.hud,put=hud?hudAdd:add,box=()=>$(hud?'hud-log':'log');let bot=null,got='';
 if(!quiet){clearBtns();put('me',text);bot=put('bot','…')}
 const fail=m=>{if(bot)bot.textContent=m;else toast(m,'warn')};
 setBusy(true);
 try{const r=await fetch('/api/say',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(opt.voice?{text,voice:true}:{text})});
  if(r.status===401){fail('Nem vagy belépve – nyisd meg újra a terminálban kiírt linket.');return}
  if(r.status===409){const j=await r.json();fail(j.error);return}
  const rd=r.body.getReader(),dec=new TextDecoder();let buf='';
  for(;;){const {done,value}=await rd.read();if(done)break;buf+=dec.decode(value,{stream:true});let i;
   while((i=buf.indexOf('\n'))>=0){const ln=buf.slice(0,i);buf=buf.slice(i+1);if(!ln.trim())continue;const m=JSON.parse(ln);
    if(m.t==='token'){if(bot){got+=m.v;bot.textContent=got;box().scrollTop=box().scrollHeight}}
    else if(m.t==='reply'){
     if(quiet&&m.kind!=='approval'&&m.kind!=='question'){toast(m.text);continue}
     if(quiet){go('chat');clearBtns();add('me',text);bot=add('bot','')}
     bot.textContent=m.text;
     if(m.kind==='approval'){const o=hud?{hud:true}:{},b=h('div',{class:'btns'},h('button',{class:hud?'hud-btn':'yes',onclick:()=>say('igen',o)},'Igen, jóváhagyom'),h('button',{class:hud?'hud-btn warn':'no',onclick:()=>say('nem',o)},'Nem'));bot.appendChild(b)}
     if(opt.voice&&VO.tts&&VO.read)speak(m.text);
     if(m.kind==='exit')put('sys','Az Alfréd bezárt. Indítsd újra: ebredj --web');
     if(m.kind==='wake'&&!hud)setTimeout(()=>go('boot'),500);
     box().scrollTop=box().scrollHeight}}}
 }catch(e){fail('Kapcsolati hiba: '+e)}
 finally{setBusy(false);refresh(true)}}

/* ---------- felső sáv, állapot ---------- */
function buildTools(){const t=$('tools');
 t.append(h('button',{class:'ib',id:'b-short',title:'Rövid mód','aria-label':'Rövid mód',onclick:()=>say(D&&D.state&&D.state.short?'normál mód':'röviden',{quiet:true})},ico('bolt',19)),
  h('button',{class:'ib',id:'b-bell',title:'Emlékeztetők','aria-label':'Emlékeztetők',onclick:()=>go('tasks')},ico('bell',19),h('span',{class:'dot'})),
  h('button',{class:'ib',id:'b-spk',title:'Felolvasás (hangos kérdésre)','aria-label':'Felolvasás be/ki',onclick:()=>{VO.read=!VO.read;try{localStorage.setItem('alfred_tts',VO.read?'1':'0')}catch(e){}$('b-spk').classList.toggle('off',!VO.read);toast(VO.read?'Felolvasás bekapcsolva':'Felolvasás kikapcsolva')}},ico('spk',19)),
  h('button',{class:'ib',id:'b-theme',title:'Téma','aria-label':'Téma',onclick:toggleTheme},ico('moon',19)),
  h('button',{id:'stop',title:'Vészleállítás','aria-label':'STOP – vészleállítás',onclick:stopNow},ico('stop',16),h('span',{},'STOP')),
  h('div',{class:'me-dot',id:'me'},'A',h('i')));
 $('cmd-ic').appendChild(ico('search',17))}
async function stopNow(){try{const r=await fetch('/api/stop',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});const j=await r.json();toast(j.text,'warn');sys(j.text)}catch(e){toast('A leállítás nem ment át: '+e,'warn')}}
function setTheme(t){document.documentElement.dataset.theme=t;const b=$('b-theme');if(b)b.replaceChildren(ico(t==='dark'?'sun':'moon',19));try{localStorage.setItem('alfred_theme',t)}catch(e){}}
function toggleTheme(){setTheme(document.documentElement.dataset.theme==='dark'?'light':'dark')}
function status(s){if(!s)return;$('crumb').textContent=D?D.date_label:'';
 $('b-short').classList.toggle('on',!!s.short);
 const b=s.banner,dot=$('me').lastChild;dot.className=!b?'':b.level==='ok'?(s.online===false?'warn':'ok'):b.level==='warn'?'warn':'crit';
 $('me').title=(s.online?'online':s.online===false?'offline':'?')+' · v'+s.version;
 const w=$('warn');if(b&&b.level!=='ok'){w.style.display='block';w.textContent='⚠ BANNER: '+(b.why||[]).join('; ')}else w.style.display='none';
 const n=D?D.counts.overdue:0,bd=$('bd-tasks');bd.hidden=!n;bd.textContent=n}
const RENDER={home:renderHome,hud:renderHud,tasks:renderTasks,notes:renderNotes,reports:renderReports,news:renderNews,agents:renderAgents};
function render(force){if(!D)return;renderChatSide();
 const ae=document.activeElement&&document.activeElement.id;
 if(!force&&((view==='agents'&&agentSel&&ae==='dev-in')||(view==='news'&&ae==='nw-q')))return;
 if(RENDER[view])RENDER[view]()}
let lastRef=0;
async function refresh(force){const now=Date.now();if(!force&&now-lastRef<700)return;lastRef=now;
 try{const r=await fetch('/api/overview',{headers:(D&&window.__ovTag&&!force)?{'If-None-Match':window.__ovTag}:{}});if(r.status===401){toast('Nem vagy belépve – nyisd meg újra a terminálban kiírt linket.','warn');return}
  if(r.status===304){status(D.state);return}   /* W8: változatlan adat – nincs törzs, nincs újrarajzolás */
  if(!r.ok)throw new Error(r.status);window.__ovTag=r.headers.get('ETag');D=await r.json();render(force);status(D.state)}catch(e){const d=$('me').lastChild;d.className='crit';$('me').title='nincs kapcsolat'}}
function onEvent(ev){const t=ev.topic,d=ev.data||{};
 if(t==='banner.emergency_stop'){const b=$('band');b.style.display='block';b.textContent='██ VÉSZLEÁLLÍTÁS ██ '+(d.reason||'');setTimeout(()=>b.style.display='none',15000);sys('🛑 Vészleállítás: '+(d.reason||''));refresh()}
 else if(t==='banner.warn'){refresh()}
 else if(t==='reminder.fired'){add('rem',d.text||'⏰');if($('hud-log'))hudAdd('rem',d.text||'⏰');toast(d.text||'⏰','rem');$('b-bell').classList.add('has');refresh();
  if(window.Notification&&Notification.permission==='granted')new Notification('Alfréd',{body:d.text})}
 else if(t==='rose.start'){sys('◉ Rose: kutatás indul – '+(d.query||''));toast('Rose: kutatás indul')}
 else if(t==='rose.phase')sys('◉ Rose: '+(d.phase||'')+(d.sources?' ('+d.sources+' forrás)':''));
 else if(t==='rose.done'){sys('◉ Rose: '+(d.ok?'jelentés kész':'nincs találat'));toast('Rose: '+(d.ok?'jelentés kész':'nincs találat'));refresh()}
 else if(t==='inbox.new'||t==='inbox.updated'){EX.at.inbox=0;xLoadInbox();if(t==='inbox.new'&&(d.level==='critical'||d.level==='important'))toast('🔔 '+(d.source||''),'rem')}
 else if(t==='resync'){refresh(true);EX.at.inbox=0;xLoadInbox()}
 else if(t==='news.updated'||t==='news.follow')refresh()
 else if(t==='oracle.network')refresh()}
function connect(){const es=new EventSource('/api/events');es.onmessage=m=>{try{onEvent(JSON.parse(m.data))}catch(e){}};es.onerror=()=>{es.close();setTimeout(connect,3000)}}

/*@@HUD_JS@@*/
/* ---------- indulás ---------- */
let th=null;try{th=localStorage.getItem('alfred_theme')}catch(e){}
buildNav();buildTools();buildChat();setTheme(th||(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light'));
$('cmd').onsubmit=e=>{e.preventDefault();const i=$('cmd-in'),t=i.value;if(!t.trim())return;i.value='';go('chat');say(t)};
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();$('cmd-in').focus()}
 if(e.key==='Escape'){const m=document.querySelector('.modal');if(m)m.remove()}});
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()});
if('serviceWorker' in navigator)navigator.serviceWorker.register('/sw.js').catch(()=>{});
if(window.Notification&&Notification.permission==='default')document.addEventListener('click',()=>Notification.requestPermission(),{once:true});
/* ---------- hang (W6): helyi whisper.cpp + Piper; a böngésző beszédfelismerését NEM használjuk ---------- */
const VO={stt:false,tts:false,read:true,rec:null,pad:3,padDown:false};
try{VO.read=localStorage.getItem('alfred_tts')!=='0';const pb=localStorage.getItem('alfred_ptt_pad');if(pb!==null)VO.pad=parseInt(pb,10)}catch(e){}
async function voiceInit(){try{const r=await fetch('/api/voice');if(!r.ok)return;const j=await r.json();VO.stt=!!j.stt;VO.tts=!!j.tts;
 document.body.classList.toggle('tts-on',VO.tts);const bs=$('b-spk');if(bs)bs.classList.toggle('off',!VO.read);
 document.body.classList.toggle('voice-on',VO.stt&&!!(navigator.mediaDevices&&navigator.mediaDevices.getUserMedia))}catch(e){}}
function wavEncode(chunks,rate){let n=0;for(const c of chunks)n+=c.length;const all=new Float32Array(n);let o=0;for(const c of chunks){all.set(c,o);o+=c.length}
 const ratio=rate/16000,len=Math.floor(n/ratio),buf=new ArrayBuffer(44+len*2),dv=new DataView(buf);
 const ws=(p,s)=>{for(let i=0;i<s.length;i++)dv.setUint8(p+i,s.charCodeAt(i))};
 ws(0,'RIFF');dv.setUint32(4,36+len*2,true);ws(8,'WAVE');ws(12,'fmt ');dv.setUint32(16,16,true);dv.setUint16(20,1,true);dv.setUint16(22,1,true);
 dv.setUint32(24,16000,true);dv.setUint32(28,32000,true);dv.setUint16(32,2,true);dv.setUint16(34,16,true);ws(36,'data');dv.setUint32(40,len*2,true);
 for(let i=0;i<len;i++){const a=Math.floor(i*ratio),b=Math.min(n,Math.floor((i+1)*ratio));let s=0;for(let k=a;k<b;k++)s+=all[k];s=b>a?s/(b-a):0;
  s=Math.max(-1,Math.min(1,s));dv.setInt16(44+i*2,s<0?s*32768:s*32767,true)}
 return new Blob([buf],{type:'audio/wav'})}
async function recStart(){if(spkAudio&&!spkAudio.paused&&!spkAudio.ended){spkAudio.pause();toast('Felolvasás megszakítva.');return}
 if(VO.rec||busy||!VO.stt)return;const m=$('mic');
 try{const st=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:true,noiseSuppression:true}});
  const ac=new (window.AudioContext||window.webkitAudioContext)(),src=ac.createMediaStreamSource(st),pr=ac.createScriptProcessor(4096,1,1),chunks=[];
  pr.onaudioprocess=e=>{chunks.push(new Float32Array(e.inputBuffer.getChannelData(0)));if(chunks.length*4096/ac.sampleRate>59)recStop()};
  src.connect(pr);pr.connect(ac.destination);VO.rec={st,ac,pr,src,chunks,t0:Date.now()};if(m)m.classList.add('rec')}
 catch(e){toast('A mikrofon nem érhető el: '+(e.message||e)+(location.protocol!=='https:'&&location.hostname!=='127.0.0.1'&&location.hostname!=='localhost'?' (telefonon HTTPS kell: Tailscale Serve)':''),'warn')}}
async function recStop(){const r=VO.rec;if(!r)return;VO.rec=null;const m=$('mic');if(m){m.classList.remove('rec');m.classList.add('wait')}
 try{r.pr.disconnect();r.src.disconnect();r.st.getTracks().forEach(t=>t.stop())}catch(e){}
 const rate=r.ac.sampleRate;try{r.ac.close()}catch(e){}
 try{if(Date.now()-r.t0<400){toast('Tartsd nyomva, amíg beszélsz.');return}
  const res=await fetch('/api/voice/stt',{method:'POST',headers:{'Content-Type':'audio/wav'},body:wavEncode(r.chunks,rate)});
  const j=await res.json();if(!res.ok){toast(j.error||'A beszédfelismerés nem sikerült','warn');return}
  if(!j.text){toast('Nem értettem – próbáld újra.');return}
  if(j.unsure){const i=$('cmd-in');if(i){i.value=j.text;i.focus()}toast('Nem vagyok biztos benne, hogy jól értettem ('+j.why+') – nézd át, javítsd, és Enterrel küldd el.','warn');return}
  go('chat');say(j.text,{voice:true})}
 catch(e){toast('Hang: '+e,'warn')}finally{if(m)m.classList.remove('wait')}}
let spkAudio=null;
async function speak(text){try{const r=await fetch('/api/voice/tts',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text})});
 if(!r.ok)return;const b=await r.blob();if(spkAudio){spkAudio.pause();URL.revokeObjectURL(spkAudio.src)}spkAudio=new Audio(URL.createObjectURL(b));spkAudio.play().catch(()=>{})}catch(e){}}
(function(){const m=$('mic');if(m){m.onpointerdown=e=>{e.preventDefault();try{m.setPointerCapture(e.pointerId)}catch(x){}recStart()};
 m.onpointerup=m.onpointercancel=()=>recStop();m.oncontextmenu=e=>e.preventDefault()}
 document.addEventListener('keydown',e=>{if(e.key==='F9'&&!e.repeat){e.preventDefault();recStart()}});
 document.addEventListener('keyup',e=>{if(e.key==='F9'){e.preventDefault();recStop()}});
 setInterval(()=>{if(!VO.stt||!navigator.getGamepads)return;let d=false;for(const g of navigator.getGamepads()){if(g&&g.buttons[VO.pad]&&g.buttons[VO.pad].pressed)d=true}
  if(d&&!VO.padDown){VO.padDown=true;recStart()}else if(!d&&VO.padDown){VO.padDown=false;recStop()}},80);
 voiceInit()})();
/*@@EXT_JS@@*/
function fromHash(){const hm=location.hash.match(/^#\/(\w+)(?:\/([\w-]+))?/)||[],st=hm[1];
 go(VIEWS.some(v=>v[0]===st)?st:VIEWS.some(v=>v[0]==='hud80')?'hud80':'home',st==='agents'?hm[2]:'')}   // UI-80 F6 / A3: alapból a Jarvis HUD
window.addEventListener('popstate',()=>{const hm=location.hash.match(/^#\/(\w+)(?:\/([\w-]+))?/)||[];
 if(hm[1]!==view||(hm[1]==='agents'&&(hm[2]||'')!==agentSel))fromHash()});
window.addEventListener('hashchange',()=>{const hm=location.hash.match(/^#\/(\w+)(?:\/([\w-]+))?/)||[];
 if(hm[1]!==view||(hm[1]==='agents'&&(hm[2]||'')!==agentSel))fromHash()});
fromHash();
setInterval(()=>{if(document.hidden||view!=='home'||!D||!D.news||!D.news.top.length)return;newsIdx++;const f=$('nw-feat'),nf=newsFeature();if(f&&nf)f.replaceWith(nf)},7000);
connect();let tick=0;setInterval(()=>{if(document.hidden)return;tick++;if(view==='agents'||view==='hud'||tick%5===0)refresh()},4000);
})();
</script></body></html>'''


from .hudview import HUD_CSS, HUD_JS  # noqa: E402
from .uiext import EXT_CSS, EXT_JS  # noqa: E402
from .uiuniverse import UNI_CSS, UNI_JS  # noqa: E402
from .uiplanner import PLAN_CSS, PLAN_JS  # noqa: E402
from .uiinteg import INTEG_CSS, INTEG_JS  # noqa: E402
from .uiw13 import W13_CSS, W13_JS  # noqa: E402
from .uiw14 import W14_CSS, W14_JS  # noqa: E402
from .uiw60 import W60_CSS, W60_JS, INV_CSS, INV_JS, DOC_CSS, DOC_JS, RES_CSS, RES_JS, VOX_CSS, VOX_JS  # noqa: E402
from .uiw3 import W3_CSS, W3_JS  # noqa: E402
from .uiw11 import W11_CSS, W11_JS  # noqa: E402
from .uiw11b import W11B_CSS, W11B_JS  # noqa: E402
from .uiw12 import W12_CSS, W12_JS  # noqa: E402
from .uim1 import M1_CSS, M1_JS  # noqa: E402  (M1.4: hordozható mód jelszava)
from .uim2 import M2_CSS, M2_JS  # noqa: E402  (M2.5: Modulok)
from .uim3 import M3_CSS, M3_JS  # noqa: E402  (M3: Tanulás)
from .uie3 import E3_CSS, E3_JS  # noqa: E402  (E3: Figyelők)
from .uim4 import M4_CSS, M4_JS  # noqa: E402  (M4: Önfejlesztés)
from .uiz1 import Z1_CSS, Z1_JS  # noqa: E402  (Z1: 10.0 KÉSZ-kritérium)
from .ui_en import EN_JS  # noqa: E402
from .uiw61 import NAV61_CSS, NAV61_JS  # noqa: E402
from .uiw63 import O63_CSS, O63_JS  # noqa: E402
from .uiw70 import T70_CSS, T70_JS  # noqa: E402
from .uinews63 import N63_CSS, N63_JS  # noqa: E402
from .ui80_tokens import T80_CSS, T80_JS  # noqa: E402  (UI-80 F1: tokenek, 20 téma)
from .ui80_widgets import W80_CSS, W80_JS  # noqa: E402  (UI-80: ügynök-widgetek, Widgetek fül)
from .ui_ds import DS_CSS, DS_JS  # noqa: E402  (U2: dizájnrendszer-komponensek, mintaoldal)
from .uiz2 import Z2_CSS, Z2_JS  # noqa: E402  (Z2: Kézikönyv nézet)
from .ui80_nav import NAV80_CSS, NAV80_JS  # noqa: E402  (UI-80 F3: navigáció)
from .ui80_agents import AG80_CSS, AG80_JS  # noqa: E402  (UI-80 F4: ügynökrendszer)
from .ui80_home import H80_CSS, H80_JS  # noqa: E402  (UI-80 F5: főoldal)
from .ui80_modes import M80_CSS, M80_JS  # noqa: E402  (UI-80 F6: nézetmódok)
from .ui80_phone import PH80_CSS, PH80_JS
from .ui80_dash import DB80_CSS, DB80_JS  # noqa: E402  (webes főoldal)
from .ui80_a11y import A11Y_CSS, A11Y_JS, hover_guard, motion_guard  # noqa: E402  (UI-80 F7)
from .ui80_icons import ICON80_CSS, ICON80_JS  # noqa: E402  (UI-80 F2: egységes ikoncsalád)

INDEX_HTML = (INDEX_HTML.replace("@@BG@@", META_BG).replace("/*@@HUD_CSS@@*/", HUD_CSS).replace("/*@@HUD_JS@@*/", HUD_JS)
              .replace("/*@@EXT_CSS@@*/", EXT_CSS + UNI_CSS + PLAN_CSS + INTEG_CSS + W3_CSS + W11_CSS + W11B_CSS + W12_CSS + M1_CSS + M2_CSS + M3_CSS + M4_CSS + Z1_CSS + E3_CSS + W13_CSS + W14_CSS + W60_CSS + INV_CSS + DOC_CSS + RES_CSS + VOX_CSS + NAV61_CSS + O63_CSS + N63_CSS + T70_CSS + W80_CSS + ICON80_CSS + NAV80_CSS + AG80_CSS + H80_CSS + M80_CSS + PH80_CSS + DB80_CSS + T80_CSS + DS_CSS + Z2_CSS + A11Y_CSS).replace("/*@@EXT_JS@@*/", EXT_JS + EN_JS + INTEG_JS + PLAN_JS + UNI_JS + W3_JS + W11_JS + W11B_JS + W12_JS + M1_JS + M2_JS + M3_JS + M4_JS + Z1_JS + E3_JS + W13_JS + W14_JS + W60_JS + INV_JS + DOC_JS + RES_JS + VOX_JS + NAV61_JS + O63_JS + N63_JS + T70_JS + W80_JS + DS_JS + Z2_JS + T80_JS + NAV80_JS + AG80_JS + H80_JS + M80_JS + PH80_JS + DB80_JS + A11Y_JS)
              # UI-80 F1: a régi sötét szabályok a téma világos/sötét módjához kötődnek (data-mode), nem a téma nevéhez
              .replace("[data-theme=dark]", "[data-mode=dark]")
              # UI-80 F2: az ico() rögtön a definíciója után az új ikoncsaládra vált (az induló gombok is)
              .replace("return v}\nfunction h(tag", "return v}\n" + ICON80_JS + "function h(tag", 1))
# UI-80 F7: a kész CSS-en – hover csak (hover:hover) alatt, átmenet legfeljebb 250 ms, felsorolt tulajdonságokkal
INDEX_HTML = re.sub(r"(<style[^>]*>)(.*?)(</style>)", lambda m: m.group(1) + hover_guard(motion_guard(m.group(2))) + m.group(3), INDEX_HTML, flags=re.S)
