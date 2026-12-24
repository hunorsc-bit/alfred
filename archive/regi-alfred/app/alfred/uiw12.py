"""W12 felület: Töltőképernyő (élő indulási fázisok), alvó-mód sáv a Főoldalon, hangmód (AirPods) kártya,
Gépház: indulás és hangmód beállításai. Minden szöveg textContent-tel (h()); innerHTML nincs; külső link nincs."""

W12_CSS = r'''
body.boot #navs,body.boot .side,body.boot header,body.boot .top,body.boot .tabbar,body.boot .bnav{display:none!important}
#v-boot{position:relative}
.bt{position:fixed;inset:0;z-index:40;background:var(--boot-bg);color:var(--boot-ink);font-family:ui-monospace,Consolas,"Cascadia Mono",monospace;
 overflow:auto;padding:28px clamp(14px,4vw,48px) 40px;display:flex;flex-direction:column;gap:14px}
.bt-head{display:flex;align-items:baseline;gap:14px;flex-wrap:wrap}.bt-head h1{font-size:clamp(20px,3.2vw,30px);letter-spacing:.06em;color:var(--on-strong);font-weight:700}
.bt-head small{color:var(--boot-dim);font-size:13px}.bt-sp{flex:1}
.bt-bar{height:8px;border-radius:6px;background:var(--boot-track);overflow:hidden}.bt-bar i{display:block;height:100%;background:linear-gradient(90deg,var(--info),var(--boot-ok));transition:width .4s}
.bt-list{display:grid;gap:6px}
.bt-ph{border:1px solid var(--boot-line);border-radius:10px;padding:8px 12px;background:var(--boot-panel)}
.bt-ph.run{border-color:var(--boot-acc);box-shadow:0 0 0 1px var(--info-a25) inset}
.bt-row{display:flex;gap:10px;align-items:baseline;cursor:pointer;min-width:0}
.bt-st{flex:none;width:72px;font-weight:700;white-space:pre}.bt-st.ok{color:var(--boot-ok)}.bt-st.warn{color:var(--boot-warn)}.bt-st.fail{color:var(--boot-fail)}.bt-st.run{color:var(--info)}.bt-st.wait{color:var(--boot-wait)}
.bt-t{flex:none;color:var(--on-strong);font-weight:600}.bt-d{color:var(--boot-ink2);min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:1}.bt-ms{flex:none;color:var(--boot-ms);font-size:12px}
.bt-lines{margin:6px 0 2px 82px;color:var(--boot-log);font-size:12.5px;line-height:1.55;white-space:pre-wrap;word-break:break-word}
.bt-acts{display:flex;gap:10px;flex-wrap:wrap}
.bt-btn{font:inherit;font-size:14px;border-radius:10px;padding:10px 16px;border:1px solid var(--boot-acc);background:var(--boot-btn);color:var(--boot-ink);cursor:pointer}
.bt-btn.main{background:var(--boot-main);border-color:var(--boot-main);color:var(--on-strong);font-weight:700;font-size:16px;padding:12px 22px}
.bt-btn:focus-visible{outline:2px solid var(--info);outline-offset:2px}
.bt-say{border-left:3px solid var(--boot-ok);padding:6px 12px;color:var(--boot-say);white-space:pre-wrap;line-height:1.5;font-family:system-ui,Segoe UI,sans-serif}
.bt-vm{border:1px solid var(--boot-line);border-radius:12px;padding:10px 14px;background:var(--boot-panel);font-size:13px;line-height:1.5}
.bt-vm b{color:var(--on-strong)}.bt-pin{letter-spacing:.2em;font-size:16px}.bt-vm .on{color:var(--boot-ok)}.bt-vm .off{color:var(--boot-dim)}
.bt-log{margin-top:6px;display:grid;gap:2px;color:var(--boot-log);font-size:12.5px}
.bt-cur::after{content:"▋";animation:btc 1s steps(1) infinite;color:var(--info);margin-left:4px}@keyframes btc{50%{opacity:0}}
@media(max-width:820px){.bt{padding:18px 14px 30px}.bt-row{flex-wrap:wrap;gap:4px 8px}.bt-d{flex-basis:100%;white-space:normal;padding-left:0;font-size:13px}.bt-lines{margin-left:0}.bt-st{width:auto;font-size:13px}.bt-ms{margin-left:auto}}
@media(max-width:820px){.w12-sleep span{flex-basis:100%;order:2}.w12-sleep button{order:3}}
.w12-sleep{display:flex;gap:12px;align-items:center;flex-wrap:wrap;background:linear-gradient(90deg,var(--boot-main-a14),var(--boot-ok-a10));
 border:1px solid var(--info-a35);border-radius:var(--r);padding:12px 16px;margin:0 0 14px}
.w12-sleep b{font-size:15px}.w12-sleep span{color:var(--ink);font-size:13px;flex:1;min-width:200px}
'''

W12_JS = r'''
/* ===== W12: Töltőképernyő ===== */
const BT={d:null,seen:'',auto:null,spoken:''};
w11View('boot','Töltőképernyő','boot',['M12 2v6','M12 16v6','M4.9 4.9l4.2 4.2','M14.9 14.9l4.2 4.2','M2 12h6','M16 12h6']);
const BT_ST={ok:'[  OK  ]',warn:'[ FIGY ]',fail:'[ HIBA ]',run:'[  ..  ]',wait:'[      ]'};
async function btLoad(){try{BT.d=await xapi('/api/wake/status')}catch(e){BT.d={err:e.message}}BT.t=Date.now();if(view==='boot')btRender()}
function btTick(){document.body.classList.add('boot');if(!BT.d||Date.now()-(BT.t||0)>700)btLoad();else if(!$('v-boot').firstChild)btRender()}
async function btWake(){try{await xapi('/api/wake',{source:'felület'});BT.seen='';btLoad()}catch(e){toast(e.message,'warn')}}
async function btVoice(on){try{const s=await xapi('/api/voice/mode',{on});if(BT.d)BT.d.voice=s;btRender()}catch(e){toast(e.message,'warn')}}
function btExit(to){document.body.classList.remove('boot');clearTimeout(BT.auto);if(to)go(to);else navBack()}   // U4: célpont nélkül egységes vissza
BT.open={};
function btRender(){const v=$('v-boot');const D=BT.d;
 if(!D){v.replaceChildren(h('div',{class:'bt'},h('div',{class:'bt-cur'},'Betöltés')));return}
 if(D.err){v.replaceChildren(h('div',{class:'bt'},h('div',{},'Az Alfréd nem érhető el: '+D.err),h('div',{class:'bt-acts'},h('button',{class:'bt-btn',onclick:()=>btExit()},'Vissza'))));return}
 const ph=D.phases||[],done=ph.filter(p=>p.status!=='wait'&&p.status!=='run').length,pct=Math.round(done/Math.max(1,ph.length)*100);
 const bad=ph.filter(p=>p.status==='fail').length,warn=ph.filter(p=>p.status==='warn').length;
 const head=h('div',{class:'bt-head'},h('img',{src:'/brand/logo-feher.svg',alt:'',width:44,height:44,style:'flex:none'}),h('h1',{},'ALFRÉD · rendszerindítás'),
  h('small',{},D.state==='asleep'?'alvó mód – csak a mag fut':D.state==='waking'?('indul… '+done+'/'+ph.length+' · forrás: '+D.source):('kész '+(D.finished||'')+' · '+(bad?bad+' hiba, ':'')+(warn?warn+' figyelmeztetés':'minden rendben'))),
  h('span',{class:'bt-sp'}),h('button',{class:'bt-btn','aria-label':'Bezárás – kilépés a töltőképernyőből',onclick:()=>btExit()},'✕ Bezárás'));
 const bar=h('div',{class:'bt-bar'},h('i',{style:'width:'+(D.state==='asleep'?0:pct)+'%'}));
 const list=h('div',{class:'bt-list'},...ph.map(p=>{const open=BT.open[p.id]||(p.status==='run')||(p.status==='fail');
  const row=h('div',{class:'bt-row',role:'button',tabindex:'0','aria-expanded':String(!!open),onclick:()=>{BT.open[p.id]=!open;btRender()}},
   h('span',{class:'bt-st '+p.status},BT_ST[p.status]||p.status),h('span',{class:'bt-t'+(p.status==='run'?' bt-cur':'')},p.title),
   h('span',{class:'bt-d'},p.detail||''),h('span',{class:'bt-ms'},p.ms?(p.ms<1000?p.ms+' ms':(p.ms/1000).toFixed(1)+' mp'):''));
  return h('div',{class:'bt-ph '+p.status},row,open&&p.lines&&p.lines.length?h('div',{class:'bt-lines'},p.lines.join('\n')):null)}));
 const acts=h('div',{class:'bt-acts'});
 if(D.state==='asleep')acts.append(h('button',{class:'bt-btn main',onclick:btWake},'▶ Megjött apu – teljes indítás'));
 if(D.state==='awake'){acts.append(h('button',{class:'bt-btn main',onclick:()=>btExit(D.open==='kiosk'?'kiosk':'home')},D.open==='kiosk'?'Tovább a Kijelző módba':'Tovább a Főoldalra'),
  h('button',{class:'bt-btn',onclick:btWake},'↻ Újraellenőrzés'),h('button',{class:'bt-btn',onclick:()=>btExit('chat')},'Chat'))}
 const say=D.speech?h('div',{class:'bt-say'},D.speech):null;
 const V=D.voice||{};
 const vm=h('div',{class:'bt-vm'},h('div',{},h('b',{},'Hangmód (fülhallgató): '),h('span',{class:V.active?'on':'off'},V.active?'BE':'KI'),
   ' · eszköz: '+(V.device||V.wanted||'nincs beállítva')+(V.active&&V.idle_left!=null?' · kikapcsol '+Math.ceil(V.idle_left/60)+' perc csend után':'')+(V.reason&&!V.active?' · utoljára: '+V.reason:'')),
  h('div',{style:'color:var(--boot-dim);margin-top:2px'},V.button?'Kérdezés: nyomd meg a fülhallgató lejátszás/szünet gombját, sípszó után beszélj. Vége: „hangmód vége”.':'A fülhallgató-gomb ki van kapcsolva (Gépház → Indulás és hangmód).'),
  h('div',{class:'bt-acts',style:'margin-top:8px'},h('button',{class:'bt-btn',onclick:()=>btVoice(!V.active)},V.active?'Hangmód kikapcsolása':'Hangmód bekapcsolása')),
  (V.log&&V.log.length)?h('div',{class:'bt-log'},...V.log.slice(-6).map(l=>h('div',{},l.ts+'  '+(l.who==='me'?'Te: ':l.who==='bot'?'Alfréd: ':'· ')+l.text))):null);
 const P=D.phone||{};
 const tel=P.pin?h('div',{class:'bt-vm'},h('div',{},h('b',{},'Telefon: '),P.url?h('span',{class:'on'},P.url):'a Tailscale-címen',' · PIN: ',h('b',{class:'bt-pin'},P.pin)),
  h('div',{style:'color:var(--boot-dim);margin-top:2px'},'A telefonon nyisd meg a címet, és írd be a PIN-t (telefononként egyszer). A PIN csak itt, a gépen látszik; újraindításkor új PIN készül.')):null;
 v.replaceChildren(h('div',{class:'bt'},head,bar,list,say,acts,vm,tel));
 const key=(D.started||'')+'|'+D.state;
 if(D.state==='awake'&&BT.seen&&BT.seen!==key&&BT.seen.endsWith('|waking')){            /* most fejeződött be: köszöntés + továbblépés */
  if(D.greet&&D.speech&&D.source!=='voice'&&typeof VO!=='undefined'&&VO.tts&&BT.spoken!==D.started){BT.spoken=D.started;speak(D.speech)}
  if(D.open!=='none'){clearTimeout(BT.auto);BT.auto=setTimeout(()=>{if(view==='boot')btExit(D.open==='kiosk'?'kiosk':'home')},9000)}}
 BT.seen=key}
RENDER.boot=btTick;
setInterval(()=>{if(view==='boot')btTick()},800);
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&view==='boot')btExit()});
(()=>{const _go=go;go=function(v){if(v!=='boot'){document.body.classList.remove('boot');clearTimeout(BT.auto)}return _go.apply(this,arguments)}})();
/* ===== W12: alvó mód sáv a Főoldalon ===== */
const W12H={t:0,d:null};
async function w12HomeLoad(){try{W12H.d=await xapi('/api/wake/status')}catch(e){W12H.d=null}W12H.t=Date.now();if(view==='home')w12Strip()}
function w12Strip(){const v=$('v-home');if(!v)return;let o=v.querySelector('.w12-sleep');const D=W12H.d;
 if(!D||D.state!=='asleep'||!D.light){if(o)o.remove();return}
 const n=h('div',{class:'w12-sleep'},h('b',{},'😴 Alvó mód'),h('span',{},'Csak a mag fut (emlékeztetők, értesítések). A modell, a tudásbázis, a szinkron és a Telegram a „megjött apu” paranccsal indul.'),
  xBtn('Töltőképernyő',()=>go('boot'),'ghost'),xBtn('▶ Megjött apu',async()=>{await btWake();go('boot')}));
 o?o.replaceWith(n):v.prepend(n)}
(()=>{const _rh=renderHome;renderHome=function(){const r=_rh.apply(this,arguments);if(Date.now()-W12H.t>30000)w12HomeLoad();else w12Strip();return r};RENDER.home=renderHome})();
/* ===== Gépház: indulás és hangmód ===== */
(()=>{const _xs=xSettings;const card=()=>{const S=EX.set&&EX.set.settings;if(!S||!S['startup.mode'])return null;
 const rows=[['startup.mode','choice',['light','full']],['wake.open','choice',['kiosk','window','none']],['wake.greet','bool'],['voice.device','text'],['voice.button','bool'],['voice.idle_min','int'],['voice.listen','bool']];
 return h('div',{class:'x-card',id:'x-w12set'},h('h3',{},'Indulás és hangmód („megjött apu”)'),
  h('div',{class:'x-note',style:'margin-bottom:6px'},'light: bejelentkezéskor csak a mag indul; a teljes rendszert a „megjött apu” indítja (chat, tálca → Megjöttem, fülhallgató-gomb). A fülhallgató neve a Windows-eszköznév része, pl. AirPods Pro. Folyamatos ébresztőszónál a mikrofon nyitva marad: a zene minősége romlik, és több áramot fogyaszt.'),
  ...rows.map(([k,kind,opts])=>xSetRow(k,kind,opts)),h('div',{class:'x-acts',style:'margin-top:8px'},xBtn('Töltőképernyő',()=>go('boot'),'ghost')))};
 xSettings=function(f){_xs(f);const v=$('v-settings');const st=v&&v.querySelector('.x-stack');if(!st)return;const old=st.querySelector('#x-w12set');const c=card();if(!c)return;old?old.replaceWith(c):st.insertBefore(c,st.children[1]||null)};RENDER.settings=xSettings})();
'''
