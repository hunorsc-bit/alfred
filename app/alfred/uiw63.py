"""6.3: Áttekintés – a főoldal három témával.

- Alap (zöld üveg): rendszerállapot, mai teendők, naptár, emlékeztetők, időjárás, rövid hírek, gyors gombok.
- Jarvis és Fekete lyuk: csak ügynökök, hírek és gyors gombok.
Minden szám és szöveg valós forrásból jön (/api/overview → D, /api/team, /api/weather, Rád vár); ami nincs, az
„nincs adat”-ként látszik. Külső szöveg csak textContent-tel (h()), link csak http/https (safeUrl).
A téma a `ui.theme` beállításban él (a Kijelző mód és a telefon is ezt látja); csak olvasás módban helyben vált.
"""

O63_CSS = r"""
#v-home.o63{padding:0}
.o63w{border-radius:26px;padding:22px;min-height:calc(100vh - 150px);box-sizing:border-box}
.o63w h1,.o63w h2,.o63w h3{margin:0}
.o63g{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}
.o63 .s2{grid-column:span 2}.o63 .s3{grid-column:span 3}.o63 .s4{grid-column:1/-1}
.o63-hd{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px;margin-bottom:16px}
.o63-seg{display:inline-flex;gap:3px;padding:4px;border-radius:14px}
.o63-seg button{min-height:38px;padding:0 14px;border:0;border-radius:10px;background:transparent;font:600 13px inherit;cursor:pointer}
.o63-qb{display:inline-flex;align-items:center;gap:8px;min-height:46px;padding:0 16px;border-radius:14px;font:600 14px inherit;cursor:pointer}
.o63-lbl{font-size:12px;font-weight:600;letter-spacing:.06em;text-transform:uppercase}
.o63-row{display:flex;gap:10px;align-items:baseline;padding:9px 11px;border-radius:11px;font-size:13px;min-width:0}
.o63-row b{white-space:nowrap}.o63-row span{min-width:0;overflow-wrap:anywhere}
.o63-news a,.o63-news .tt{text-decoration:none;font-weight:500;overflow-wrap:anywhere}
.o63-news .m{font-size:12px;margin-top:3px}
.o63-empty{font-size:13px;padding:6px 0}
.o63-qrow{display:flex;flex-wrap:wrap;align-items:center;gap:10px}
.o63-city{display:flex;gap:8px;margin-top:6px}.o63-city input{flex:1;min-width:0;min-height:40px;border-radius:10px;padding:0 10px;font:inherit}
/* --- Alap: zöld üveg --- */
.o63w.alap{color:#14231d;background:radial-gradient(900px 600px at 10% 6%,#9cc5ad 0%,transparent 60%),radial-gradient(800px 700px at 92% 30%,#3f8a6b 0%,transparent 62%),radial-gradient(700px 500px at 50% 100%,#dcebdc 0%,transparent 70%),#b9d6c4}
.alap .g{background:rgba(246,252,248,.66);border:1px solid rgba(255,255,255,.72);border-radius:20px;padding:16px 18px;backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);box-shadow:0 8px 28px rgba(18,60,44,.10);min-width:0}
.alap .o63-lbl{color:#4f6359}.alap .dim{color:#3e5249}
.alap .o63-row{background:rgba(255,255,255,.78)}.alap .o63-row b{color:#1f6b4f}
.alap .o63-seg{background:rgba(255,255,255,.6)}.alap .o63-seg button{color:#22332c}.alap .o63-seg button.on{background:#1f6b4f;color:#fff}
.alap .o63-qb{border:1px solid rgba(255,255,255,.8);background:rgba(246,252,248,.75);color:#14231d}
.alap .o63-qb.dark{background:#14231d;border-color:#14231d;color:#fff}
.alap .hero{border-radius:22px;padding:24px 26px;background:linear-gradient(135deg,#2a7a5c,#0f3d2e);color:#fff;display:flex;gap:22px;align-items:center;box-shadow:0 14px 40px rgba(15,61,46,.35);min-width:0}
.alap .hero h2{font-size:28px;font-weight:600;line-height:1.15;margin:12px 0 6px}
.alap .hero em{font-family:'Instrument Serif',Georgia,serif;font-style:italic;font-weight:400;font-size:1.2em}
.alap .hero .pill{display:inline-block;font-size:12px;padding:5px 10px;border-radius:20px;background:rgba(255,255,255,.16)}
.alap .hero p{margin:0;font-size:14px;line-height:1.5;color:rgba(255,255,255,.88)}
.alap .hero .hb{min-height:44px;padding:0 18px;border-radius:22px;border:0;background:#fff;color:#0f3d2e;font:600 14px inherit;cursor:pointer}
.alap .hero .hb.gh{background:transparent;color:#fff;border:1px solid rgba(255,255,255,.55)}
.alap .ring{width:128px;height:128px;border-radius:50%;display:grid;place-items:center;flex:none}
.alap .ring>div{width:104px;height:104px;border-radius:50%;background:#175440;display:grid;place-items:center;text-align:center}
.alap .big{font-size:24px;font-weight:700;margin:8px 0 4px}
.alap .wk{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:4px;text-align:center;font-size:11px;color:#4f6359}
.alap .wk b{display:block;font-size:13px;color:#14231d;border-radius:8px;padding:2px 0}.alap .wk .on b{background:#1f6b4f;color:#fff}
.alap .o63-news a,.alap .o63-news .tt{color:#14231d}.alap .o63-news .m{color:#4f6359}
.alap .o63-news>div{padding:10px 12px;border-radius:12px;background:rgba(255,255,255,.78)}
.alap .dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:8px;vertical-align:middle}
.alap .o63-city input{border:1px solid #c9dccf;background:#fff;color:#14231d}
/* --- Jarvis --- */
.o63w.jarvis{color:#d6f3ff;background:radial-gradient(700px 500px at 50% 45%,#0c3550 0%,transparent 70%),#02080f;font-family:Rajdhani,Inter,system-ui,sans-serif}
.jarvis .p{border:1px solid rgba(91,214,255,.35);background:rgba(6,24,38,.72);border-radius:6px;padding:14px 16px;min-width:0}
.jarvis .o63-lbl{color:#7fe3ff;letter-spacing:.14em}.jarvis .dim{color:#9fd8ea}
.jarvis .o63-seg{background:rgba(6,24,38,.8);border:1px solid rgba(91,214,255,.3)}.jarvis .o63-seg button{color:#9fd8ea}.jarvis .o63-seg button.on{background:#7fe3ff;color:#02080f}
.jarvis .o63-qb{border:1px solid rgba(91,214,255,.5);background:rgba(10,40,60,.8);color:#d6f3ff;border-radius:4px;text-transform:uppercase;letter-spacing:.06em}
.jarvis .ag{display:flex;align-items:center;gap:10px;padding:8px 4px;border-bottom:1px solid rgba(91,214,255,.12);font-size:14px}
.jarvis .st{margin-left:auto;font-size:11px;font-weight:700;letter-spacing:.1em;padding:2px 8px;border-radius:3px;white-space:nowrap}
.jarvis .o63-news>div{padding:10px 0;border-bottom:1px solid rgba(91,214,255,.12)}
.jarvis .o63-news a,.jarvis .o63-news .tt{color:#e6faff}.jarvis .o63-news .m{color:#7fa9ba;text-transform:uppercase;letter-spacing:.06em}
.jarvis .orb{width:min(360px,80vw);aspect-ratio:1;border-radius:50%;border:1px solid rgba(91,214,255,.25);display:grid;place-items:center;box-shadow:inset 0 0 60px rgba(91,214,255,.12)}
.jarvis .orb>div{width:78%;aspect-ratio:1;border-radius:50%;border:2px dashed rgba(91,214,255,.45);display:grid;place-items:center;animation:o63spin 40s linear infinite}
.jarvis .orb>div>div{width:70%;aspect-ratio:1;border-radius:50%;border:6px solid rgba(127,227,255,.75);box-shadow:0 0 40px rgba(127,227,255,.45),inset 0 0 40px rgba(127,227,255,.35);display:grid;place-items:center;text-align:center;animation:o63spin 40s linear infinite reverse}
@keyframes o63spin{to{transform:rotate(360deg)}}
/* --- Fekete lyuk --- */
.o63w.fekete{color:#f1eaff;background:radial-gradient(1.5px 1.5px at 12% 20%,#fff 50%,transparent 51%),radial-gradient(1px 1px at 30% 70%,#fff 50%,transparent 51%),radial-gradient(1.5px 1.5px at 72% 14%,#fff 50%,transparent 51%),radial-gradient(1px 1px at 88% 62%,#fff 50%,transparent 51%),radial-gradient(1px 1px at 55% 88%,#fff 50%,transparent 51%),radial-gradient(900px 600px at 42% 50%,#1b1030 0%,transparent 70%),#05030a}
.fekete .gl{background:rgba(20,16,30,.6);border:1px solid rgba(255,255,255,.12);border-radius:16px;padding:16px 18px;backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);min-width:0}
.fekete .o63-lbl{color:#c9b8e8}.fekete .dim{color:#b3a6c9}
.fekete .o63-seg{background:rgba(30,24,44,.8)}.fekete .o63-seg button{color:#c9b8e8}.fekete .o63-seg button.on{background:#ffcf9a;color:#1a0f05}
.fekete .o63-qb{border:1px solid rgba(255,255,255,.22);background:rgba(30,24,44,.75);color:#f1eaff;border-radius:24px}
.fekete .o63-news>div{padding:10px 12px;border-radius:12px;background:rgba(255,255,255,.06)}
.fekete .o63-news a,.fekete .o63-news .tt{color:#f1eaff}.fekete .o63-news .m{color:#b3a6c9}
.fekete .sky{position:relative;min-height:560px}
.fekete .hole{position:absolute;left:50%;top:50%;width:380px;height:380px;margin:-190px 0 0 -190px;border-radius:50%;background:radial-gradient(circle,#000 0 30%,#2a0d05 33%,#ff9a3d 37%,#ffd9a0 39%,#b8458a 45%,rgba(90,40,140,.5) 55%,transparent 70%);box-shadow:0 0 120px rgba(255,140,60,.25);animation:o63spin 90s linear infinite}
.fekete .core{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);text-align:center}
.fekete .chip{position:absolute;transform:translate(-50%,-50%);display:flex;align-items:center;gap:7px;padding:7px 12px;border-radius:20px;background:rgba(20,16,30,.8);border:1px solid rgba(255,255,255,.18);font-size:13px;white-space:nowrap;color:#f1eaff;cursor:pointer}
.fekete .chip.sl{opacity:.6}
.o63 .sd63{width:8px;height:8px;border-radius:50%;flex:none}
.o63g.j3{grid-template-columns:minmax(0,1fr) minmax(0,1.4fr) minmax(0,1fr)}.o63g.f2{grid-template-columns:minmax(0,2fr) minmax(0,1fr)}
@media (max-width:1100px){.o63g,.o63g.j3{grid-template-columns:repeat(2,minmax(0,1fr))}.o63g.f2{grid-template-columns:minmax(0,1fr)}.o63 .s3{grid-column:1/-1}.jarvis .o63g>.orbc{grid-column:1/-1;order:-1}}
@media (max-width:640px){.o63w{padding:14px;border-radius:18px}.o63g,.o63g.j3,.o63g.f2{grid-template-columns:minmax(0,1fr);gap:12px}.o63 .s2,.o63 .s3{grid-column:auto}
 .alap .hero{padding:18px;gap:14px}.alap .hero h2{font-size:21px}.alap .ring{width:86px;height:86px}.alap .ring>div{width:70px;height:70px}.alap .ring .pc{font-size:18px!important}.alap .hero .acts{display:none}
 .fekete .sky{min-height:0;display:flex;flex-wrap:wrap;gap:8px;justify-content:center;align-items:flex-start;align-content:flex-start;padding-top:300px;overflow:hidden}.fekete .hole{top:140px;width:260px;height:260px;margin:-130px 0 0 -130px}.fekete .core{top:140px}
 .fekete .chip{position:static;transform:none}.o63-qb{min-height:44px;padding:0 13px;font-size:13px}}
"""

O63_JS = r"""
/* ---------- 6.3 Áttekintés: témák ---------- */
const O63={theme:'alap',team:null,tt:0,w:null,wt:0,edit:false};
try{const t=localStorage.getItem('alfred_o63_theme');if(['alap','jarvis','fekete'].includes(t))O63.theme=t}catch(e){}
const O63ST={ok:['KÉSZ','#2fbf71'],limited:['KORLÁTOZVA','#f0b44a'],error:['HIBA','#ef6b6b'],sleeping:['ALSZIK','#7d8a90']};
function o63Svg(kind,s){const NS2='http://www.w3.org/2000/svg',v=document.createElementNS(NS2,'svg');
 for(const [k,x] of Object.entries({viewBox:'0 0 24 24',width:s,height:s,fill:'none',stroke:'currentColor','stroke-width':1.6,'stroke-linecap':'round','aria-hidden':'true'}))v.setAttribute(k,x);
 const P={sun:['M12 4v2M12 18v2M4 12h2M18 12h2M6.3 6.3l1.4 1.4M16.3 16.3l1.4 1.4M6.3 17.7l1.4-1.4M16.3 7.7l1.4-1.4','M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z'],
  cloud:['M7 18h10a4 4 0 0 0 0-8 6 6 0 0 0-11.6 1.5A3.3 3.3 0 0 0 7 18z'],fog:['M4 10h16M6 14h12M8 18h8'],
  rain:['M7 15h10a4 4 0 0 0 0-8 6 6 0 0 0-11.6 1.5A3.3 3.3 0 0 0 7 15z','M9 18l-1 2M13 18l-1 2M17 18l-1 2'],
  snow:['M7 15h10a4 4 0 0 0 0-8 6 6 0 0 0-11.6 1.5A3.3 3.3 0 0 0 7 15z','M9 19h.01M13 19h.01M17 19h.01'],
  storm:['M7 15h10a4 4 0 0 0 0-8 6 6 0 0 0-11.6 1.5A3.3 3.3 0 0 0 7 15z','M12 15l-2 4h3l-2 3'],
  mic:['M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0z','M5 11a7 7 0 0 0 14 0M12 18v3']}[kind]||[];
 for(const d of P){const p=document.createElementNS(NS2,'path');p.setAttribute('d',d);v.appendChild(p)}return v}
function o63Quick(set){const Q={
  gpt:['Keresés ChatGPT-vel',()=>prefill('kérdezd meg a ChatGPT-t: ','Írd be a kérdést – elküldés előtt látod, mi megy ki, és jóvá kell hagynod')],
  web:['Webkeresés',()=>prefill('kutass a weben: ','Mit keressek? – minden kimenő lépés külön jóváhagyással')],
  brief:['Reggeli összefoglaló',()=>{go('chat');say('reggeli összefoglaló')}],
  free:['Szabad időpont',()=>{go('chat');say('mikor érek rá ma?')}],
  inv:['Számla ellenőrzése',()=>{try{BUY.tab='inv'}catch(e){}go('buy')}],
  news:['Hírek frissítése',()=>{go('chat');say('frissítsd a híreket')}],
  agents:['Ügynökök',()=>go('agents')],
  kiosk:['Kijelző mód',()=>go('kiosk')]};
 return h('div',{class:'o63-qrow'},h('span',{class:'o63-lbl',style:'margin-right:4px'},'Gyors gombok'),set.map(k=>h('button',{class:'o63-qb','data-q':k,onclick:Q[k][1]},Q[k][0])))}
function o63Seg(){const T=[['alap','Alap'],['jarvis','Jarvis'],['fekete','Fekete lyuk']];
 return h('div',{class:'o63-seg',role:'radiogroup','aria-label':'Téma'},T.map(([id,l])=>h('button',{role:'radio','aria-checked':O63.theme===id?'true':'false',class:O63.theme===id?'on':'',onclick:()=>o63SetTheme(id)},l)))}
async function o63SetTheme(t,remote){if(!['alap','jarvis','fekete'].includes(t))return;O63.theme=t;try{localStorage.setItem('alfred_o63_theme',t)}catch(e){}
 if(view==='home')renderHome();if(remote)return;
 try{await xapi('/api/settings',{key:'ui.theme',value:t})}catch(e){toast('A téma csak ezen az eszközön váltott: '+e.message,'warn')}}
async function o63LoadTeam(){O63.tt=Date.now();try{O63.team=(await xapi('/api/team')).tiles||[]}catch(e){O63.team=O63.team||[]}if(view==='home')o63Draw()}
async function o63LoadW(){O63.wt=Date.now();try{O63.w=await xapi('/api/weather')}catch(e){O63.w={error:e.message}}
 if(O63.w&&O63.w.refreshing)setTimeout(()=>{O63.wt=0;if(view==='home')o63LoadW()},4000);if(view==='home')o63Draw()}
function o63Agents(){const t=(O63.team||[]).filter(x=>x.id!=='alfred');const ord={ok:0,limited:1,error:2,sleeping:3};
 return t.slice().sort((a,b)=>(ord[a.state]??9)-(ord[b.state]??9))}
function o63AgSum(){const t=o63Agents(),n=s=>t.filter(x=>x.state===s).length;return {ok:n('ok'),lim:n('limited')+n('error'),sl:n('sleeping'),all:t.length}}
function o63Sys(){const b=(D.state||{}).banner;if(!b)return {l:'NINCS ADAT',c:'#7d8a90',lines:['Nincs rendszerfigyelő adat.']};
 const lv=b.level||'ok',L={ok:['KÉSZ','#2fbf71'],warn:['FIGYELMEZTETÉS','#f0b44a'],critical:['KRITIKUS','#ef6b6b']}[lv]||[lv,'#7d8a90'];
 const used=b.ram_total_gb&&b.ram_free_gb!=null?(b.ram_total_gb-b.ram_free_gb).toFixed(1).replace('.',',')+' / '+b.ram_total_gb+' GB':null;
 return {l:L[0],c:L[1],lines:['Modell: '+(b.model||'nincs betöltve'),[b.temp!=null?'CPU '+Math.round(b.temp)+' °C':null,used?'memória '+used:null].filter(Boolean).join(' · ')||'—']}}
function o63News(n,cls){const t=(D.news&&D.news.top)||[];
 if(!D.news)return h('div',{class:'o63-empty dim'},'A hírolvasó (Sherlock) nincs bekötve.');
 if(!t.length)return h('div',{},h('div',{class:'o63-empty dim'},'Még nincs betöltött hír. A lekérés a hírportálok szervereit érinti, ezért jóváhagyást kér.'),
  h('button',{class:'o63-qb',onclick:()=>{go('chat');say('frissítsd a híreket')}},'Hírek betöltése'));
 return h('div',{class:'o63-news',style:'display:flex;flex-direction:column;gap:8px'},t.slice(0,n).map(r=>h('div',{},newsLink(r,'tt'),h('div',{class:'m'},newsMeta(r)))))}
function o63NewsHead(){const s=D.news&&D.news.status;return s?(s.last_age?'frissítve '+s.last_age:'még nem frissült')+(s.following?' · élő követés':''):''}
function o63Weather(){const w=O63.w;const box=[];
 const cityForm=()=>{const i=h('input',{type:'text','aria-label':'Város',placeholder:'pl. Budapest',maxlength:60,value:(w&&w.city)||''});
  const save=async()=>{const v=i.value.trim();try{await xapi('/api/settings',{key:'weather.city',value:v});O63.edit=false;O63.w=null;o63LoadW()}catch(e){toast(e.message,'warn')}};
  i.onkeydown=e=>{if(e.key==='Enter')save()};return h('div',{},h('div',{class:'o63-city'},i,h('button',{class:'o63-qb',onclick:save},'Mentés')),
   h('div',{class:'dim',style:'font-size:11px;margin-top:6px'},'A város neve és a koordinátái az Open-Meteo időjárás-szolgáltatáshoz mennek; más nem.'))};
 if(!w)box.push(h('div',{class:'o63-empty dim'},'Betöltés…'));
 else if(w.configured===false||O63.edit)box.push(h('div',{class:'o63-empty dim'},w.configured===false?'Add meg a várost, és itt az aktuális időjárás látszik.':'Új város:'),cityForm());
 else if(!w.ok)box.push(h('div',{class:'o63-empty dim'},w.refreshing?'Lekérés folyamatban…':'Az időjárás most nem érhető el'+(w.error?': '+w.error:'.')));
 else{const n=w.now;
  box.push(h('div',{style:'display:flex;align-items:center;gap:12px'},h('span',{style:'flex:none'},o63Svg(n.kind,44)),
   h('div',{},h('div',{style:'font-size:30px;font-weight:700'},n.temp+' °C'),h('div',{class:'dim',style:'font-size:13px'},n.text+(n.wind!=null?' · szél '+n.wind+' km/h':'')))));
  box.push(h('div',{style:'display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;font-size:12px;text-align:center'},
   w.days.filter(d=>d.dow!=='Ma').slice(0,3).map(d=>h('div',{class:'o63-row',style:'display:block;padding:7px 4px'},h('div',{},o63Dow(d.dow)),h('b',{},d.max+'° / '+d.min+'°')))));
  box.push(h('div',{class:'dim',style:'font-size:11px'},'Open-Meteo · '+(w.age_min!=null?(w.age_min<1?'most':w.age_min+' perce'):'?')+(w.stale?' · régi adat':'')))}
 return h('section',{class:'g',style:'display:flex;flex-direction:column;gap:10px'},
  h('div',{style:'display:flex;justify-content:space-between;align-items:center;gap:8px'},h('span',{class:'o63-lbl'},'Időjárás'),
   w&&w.configured?h('button',{class:'dim',style:'border:0;background:none;font:inherit;font-size:12px;cursor:pointer;min-height:32px',onclick:()=>{O63.edit=!O63.edit;o63Draw()}},(w.place||w.city)+' ✎'):null),box)}
function o63Alap(){const c=D.counts||{today:0,today_done:0,overdue:0},total=c.today+c.today_done,pct=total?Math.round(c.today_done/total*100):0;
 const items=D.items||[],ag=o63AgSum(),rad=(typeof RAD!=='undefined'&&RAD.n)||0;
 const EN=EX.lang==='en',head=c.overdue?(EN?['You have ',h('em',{},'overdue'),' tasks']:['Van ',h('em',{},'lejárt'),' teendőd']):c.today?(EN?[h('em',{},String(c.today)),' items waiting today']:['Mára ',h('em',{},String(c.today)),' tétel vár']):(EN?['A ',h('em',{},'calm'),' day ahead']:['Egy ',h('em',{},'nyugodt'),' nap előtted']);
 const sub=(rad?rad+' döntés vár rád':'Nincs rád váró döntés')+' · '+(O63.team?ag.ok+' ügynök kész'+(ag.lim?', '+ag.lim+' korlátozva':''):'ügynökállapot betöltése…');
 const hero=h('section',{class:'hero s3'},h('div',{style:'flex:1;min-width:0'},h('span',{class:'pill'},total?'Ma '+total+' tételből '+c.today_done+' kész':'Mára nincs ütemezett tétel'),
   h('h2',{},head),h('p',{},sub),
   h('div',{class:'acts',style:'display:flex;gap:10px;margin-top:16px;flex-wrap:wrap'},h('button',{class:'hb',onclick:()=>go('rad')},'Rád vár megnyitása'),h('button',{class:'hb gh',onclick:()=>go('tasks')},'Teendők'))),
  h('div',{class:'ring',role:'img','aria-label':'A mai tételek '+pct+'%-a kész',style:'background:conic-gradient(#fff 0 '+pct+'%,rgba(255,255,255,.2) '+pct+'% 100%)'},
   h('div',{},h('div',{},h('div',{class:'pc',style:'font-size:26px;font-weight:700'},pct+'%'),h('div',{style:'font-size:11px;opacity:.85'},'kész ma')))));
 const tw=(D.week||[]).find(w=>w.today),todayIt=items.filter(i=>i.bucket==='today'&&i.type!=='reminder'&&i.type!=='task').slice(0,4);
 const cal=h('section',{class:'g',style:'display:flex;flex-direction:column;gap:10px'},
  h('div',{style:'display:flex;align-items:baseline;gap:8px'},h('span',{style:'font-size:32px;font-weight:700;color:#1f6b4f'},String(tw?tw.day:new Date().getDate())),h('span',{class:'dim',style:'font-size:13px'},D.date_label||'')),
  h('div',{class:'wk'},(D.week||[]).map(w=>h('div',{class:w.today?'on':''},o63Dow(w.dow),h('b',{},String(w.day))))),
  todayIt.length?todayIt.map(i=>h('div',{class:'o63-row'},h('b',{},fmtItem(i)||'egész nap'),h('span',{},i.title))):h('div',{class:'o63-empty dim'},'Mára nincs naptárbejegyzés.'),
  h('button',{class:'o63-qb',style:'justify-content:center',onclick:()=>go('calendar')},'Naptár'));
 const sys=o63Sys();
 const tile=(lbl,big,lines,col,to)=>h('section',{class:'g',style:'cursor:pointer',role:'link',tabindex:'0',onclick:()=>go(to),onkeydown:e=>{if(e.key==='Enter')go(to)}},
  h('div',{class:'o63-lbl'},lbl),h('div',{class:'big',style:col?'color:'+col:''},big),lines.map(l=>h('div',{class:'dim',style:'font-size:12px;line-height:1.6;overflow-wrap:anywhere'},l)));
 const tasks=items.filter(i=>i.type==='task'&&(i.bucket==='today'||i.bucket==='overdue'));
 const radL=(typeof radItems==='function'?radItems():[]).slice(0,2).map(x=>x.k==='appr'?'Jóváhagyás: '+String(x.sum||'').slice(0,60):x.k==='res'?'Kutatási lépés vár':x.k==='inv'?'Számla ellenőrzése · helyben marad':x.k==='upd'?'Frissítés telepítése':'döntés');
 const t1=h('section',{class:'g',style:'cursor:pointer',role:'link',tabindex:'0',onclick:()=>go('settings')},h('div',{class:'o63-lbl'},'Rendszer'),
  h('div',{class:'big'},h('span',{class:'dot',style:'background:'+sys.c}),sys.l),sys.lines.map(l=>h('div',{class:'dim',style:'font-size:12px;line-height:1.6'},l)));
 const t2=tile('Ügynökök',O63.team?ag.ok+' kész':'…',O63.team?[ag.lim+' korlátozva · '+ag.sl+' alszik']:['betöltés…'],'','agents');
 const t3=tile('Rád vár',rad?rad+' döntés':'Nincs döntés',radL.length?radL:['Minden rendben.'],rad?'#1f6b4f':'','rad');
 const t4=tile('Teendők ma',tasks.length?tasks.length+' hátra':'Nincs hátra',tasks.slice(0,2).map(i=>i.title+(i.bucket==='overdue'?' (lejárt)':'')),c.overdue?'#a1261b':'','tasks');
 const rem=items.filter(i=>i.type==='reminder'&&i.bucket!=='done').sort((a,b)=>(a.due||'9').localeCompare(b.due||'9')).slice(0,3);
 const remC=h('section',{class:'g',style:'display:flex;flex-direction:column;gap:8px'},h('div',{class:'o63-lbl'},'Emlékeztetők'),
  rem.length?rem.map(i=>h('div',{class:'o63-row',style:'display:block'},h('b',{style:'display:block'},fmtItem(i)||''),h('span',{},i.title))):h('div',{class:'o63-empty dim'},'Nincs függő emlékeztető.'),
  h('button',{class:'o63-qb',style:'justify-content:center;margin-top:auto',onclick:()=>prefill('emlékeztess ','pl. holnap 9-kor, hogy hívjam Pétert')},'+ Emlékeztető'));
 const news=h('section',{class:'g s2',style:'display:flex;flex-direction:column;gap:10px'},
  h('div',{style:'display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap'},h('span',{class:'o63-lbl'},'Rövid hírek · Sherlock'),h('span',{class:'dim',style:'font-size:11px'},o63NewsHead())),
  o63News(3),D.news&&D.news.top&&D.news.top.length?h('button',{class:'o63-qb',style:'align-self:flex-start;min-height:38px',onclick:()=>go('news')},'Összes hír →'):null);
 return h('div',{class:'o63w alap'},
  h('header',{class:'o63-hd'},h('div',{},h('h1',{style:'font-size:28px;font-weight:600'},(D.greeting||'Szia')+(D.name?', '+D.name:'')),h('div',{class:'dim',style:'font-size:14px;margin-top:4px'},D.date_label||'')),
   h('div',{style:'display:flex;gap:10px;flex-wrap:wrap;align-items:center'},o63Seg(),h('button',{class:'o63-qb dark',onclick:()=>go('chat')},o63Svg('mic',18),'Beszélj Alfréddal'))),
  h('div',{class:'o63g'},hero,cal,t1,t2,t3,t4,o63Weather(),remC,news,h('section',{class:'g s4'},o63Quick(['gpt','web','brief','free','inv','kiosk']))))}
function o63Jarvis(){const sys=o63Sys(),rad=(typeof RAD!=='undefined'&&RAD.n)||0,ags=o63Agents(),s=D.state||{};
 const now=new Date(),pad=x=>String(x).padStart(2,'0');
 const list=h('section',{class:'p'},h('div',{class:'o63-lbl',style:'padding-bottom:8px'},'Ügynökök'+(O63.team?' · '+o63AgSum().ok+' kész · '+o63AgSum().sl+' alszik':'')),
  O63.team?ags.slice(0,9).map(a=>{const S=O63ST[a.state]||[a.state,'#7d8a90'];return h('div',{class:'ag'},h('span',{class:'sd63',style:'background:'+S[1]}),h('span',{style:'min-width:0'},a.team+' – '+(a.func||'').toLowerCase()),
   h('span',{class:'st',style:'color:'+S[1]+';background:'+S[1]+'22'},S[0]))}):h('div',{class:'o63-empty dim'},'Betöltés…'),
  h('button',{class:'o63-qb',style:'margin-top:10px;min-height:38px',onclick:()=>go('agents')},'Minden ügynök →'));
 const st=D.pending?'JÓVÁHAGYÁSRA VÁR':s.busy?'DOLGOZIK':'FIGYEL';
 const orb=h('section',{class:'orbc',style:'display:grid;place-items:center;gap:10px;min-width:0'},
  h('div',{class:'orb',role:'img','aria-label':'Alfréd állapota: '+st},h('div',{},h('div',{},h('div',{},h('div',{style:'font-size:28px;font-weight:700;letter-spacing:.2em;color:#e6faff'},'ALFRÉD'),h('div',{style:'font-size:13px;letter-spacing:.2em;color:#7fe3ff'},st))))),
  h('div',{class:'dim',style:'font-size:13px;text-align:center'},sys.lines.join(' · ')));
 const news=h('section',{class:'p'},h('div',{style:'display:flex;justify-content:space-between;gap:8px'},h('span',{class:'o63-lbl'},'Hírek · Sherlock'),h('span',{class:'dim',style:'font-size:11px'},o63NewsHead())),o63News(4));
 return h('div',{class:'o63w jarvis'},
  h('header',{class:'o63-hd'},h('div',{style:'font-size:22px;font-weight:700;letter-spacing:.3em;color:#7fe3ff'},'ALFRÉD · JARVIS'),
   h('div',{style:'display:flex;gap:16px;flex-wrap:wrap;align-items:center;font-weight:600;letter-spacing:.1em;font-size:14px'},
    h('span',{class:'dim'},now.getFullYear()+'.'+pad(now.getMonth()+1)+'.'+pad(now.getDate())+' · '+pad(now.getHours())+':'+pad(now.getMinutes())),
    h('span',{},'RENDSZER: ',h('b',{style:'color:'+sys.c},sys.l)),h('button',{style:'border:0;background:none;color:inherit;font:inherit;letter-spacing:inherit;cursor:pointer;min-height:36px',onclick:()=>go('rad')},'RÁD VÁR: ',h('b',{style:'color:#ffc46b'},String(rad))),o63Seg())),
  h('div',{class:'o63g j3',style:'margin-bottom:16px'},list,orb,news),
  h('section',{class:'p'},o63Quick(['gpt','web','news','brief','agents','kiosk'])))}
function o63Fekete(){const sys=o63Sys(),rad=(typeof RAD!=='undefined'&&RAD.n)||0,ags=o63Agents().slice(0,10),n=ags.length;
 const chips=ags.map((a,k)=>{const S=O63ST[a.state]||[a.state,'#776a8c'],ang=(k/Math.max(1,n))*2*Math.PI-Math.PI/2;
  return h('button',{class:'chip'+(a.state==='sleeping'?' sl':''),style:'left:'+(50+42*Math.cos(ang)).toFixed(1)+'%;top:'+(50+44*Math.sin(ang)).toFixed(1)+'%',title:a.reason||S[0],onclick:()=>go('agents')},
   h('span',{class:'sd63',style:'background:'+S[1]}),a.team+' · '+(a.state==='ok'?(a.func||'').toLowerCase():S[0].toLowerCase()))});
 const sky=h('section',{class:'sky','aria-label':'Ügynökök a fekete lyuk körül'},h('div',{class:'hole',role:'img','aria-label':'Fekete lyuk'}),
  h('div',{class:'core'},h('div',{style:'font-size:20px;font-weight:700'},'Alfréd'),h('div',{class:'dim',style:'font-size:12px'},D.pending?'jóváhagyásra vár':(D.state||{}).busy?'dolgozik':'figyel')),
  O63.team?chips:h('div',{class:'core',style:'top:85%'},'Betöltés…'));
 const news=h('section',{class:'gl',style:'align-self:center;display:flex;flex-direction:column;gap:10px'},
  h('div',{style:'display:flex;justify-content:space-between;gap:8px'},h('span',{class:'o63-lbl'},'Hírek · Sherlock'),h('span',{class:'dim',style:'font-size:11px'},o63NewsHead())),o63News(4),
  D.news&&D.news.top&&D.news.top.length?h('button',{class:'o63-qb',style:'align-self:flex-start;min-height:38px',onclick:()=>go('news')},'Összes hír →'):null);
 return h('div',{class:'o63w fekete'},
  h('header',{class:'o63-hd'},h('div',{style:'font-size:22px;font-weight:700'},'Alfréd ',h('span',{class:'dim',style:'font-weight:500'},'· Fekete lyuk')),
   h('div',{style:'display:flex;gap:10px;flex-wrap:wrap;align-items:center;font-size:13px'},h('span',{class:'gl',style:'padding:8px 14px;border-radius:20px'},'Rendszer: ',h('b',{style:'color:'+sys.c},sys.l)),
    h('button',{class:'gl',style:'padding:8px 14px;border-radius:20px;color:inherit;font:inherit;cursor:pointer',onclick:()=>go('rad')},'Rád vár: ',h('b',{style:'color:#ffcf9a'},String(rad))),o63Seg())),
  h('div',{class:'o63g f2',style:'margin-bottom:16px'},sky,news),
  h('section',{class:'gl',style:'border-radius:30px'},o63Quick(['gpt','web','news','brief','agents','kiosk'])))}
const O63DOW={H:'Mo',K:'Tu',Sze:'We',Cs:'Th',P:'Fr',Szo:'Sa',V:'Su'};
function o63Dow(d){return EX.lang==='en'?(O63DOW[d]||d):d}
function o63Draw(){const v=$('v-home');if(!v||!D)return;v.classList.add('o63');
 const body=O63.theme==='jarvis'?o63Jarvis():O63.theme==='fekete'?o63Fekete():o63Alap();
 const keep=[...v.querySelectorAll(':scope>.w11-strip,:scope>.w12-sleep')];v.replaceChildren(...keep.filter(x=>x.classList.contains('w12-sleep')),body,...keep.filter(x=>x.classList.contains('w11-strip')))}
renderHome=function(){try{tOn(false)}catch(e){}o63Draw();
 if(!O63.team||Date.now()-O63.tt>60000)o63LoadTeam();if(!O63.w||Date.now()-O63.wt>300000)o63LoadW();
 try{if(!W11H.t||Date.now()-W11H.t>120000){W11H.t=Date.now();w11HomeLoad()}else w11HomeStrip()}catch(e){}
 try{if(Date.now()-W12H.t>30000)w12HomeLoad();else w12Strip()}catch(e){}};
RENDER.home=renderHome;
(()=>{const _go=go;go=function(v){const r=_go.apply(this,arguments);if(v==='home'){try{tOn(false)}catch(e){}}return r}})();
xapi('/api/settings').then(s=>{const t=s.settings&&s.settings['ui.theme'];if(t&&t.value&&t.value!==O63.theme)o63SetTheme(t.value,true)}).catch(()=>{});
"""
