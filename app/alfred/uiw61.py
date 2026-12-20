"""6.1 – áttekinthető felület: öt feliratos terület + „Rád vár” döntési sor + telefonos alsó sáv nagy hanggombbal.

A régi nézetek (22 db) megmaradnak; a régi ikongombok rejtve a DOM-ban maradnak (más modulok hivatkoznak rájuk),
a navigáció területekre csoportosítva, a terület oldalai fülekként a fejléc alatt.
"""

NAV61_CSS = r'''
.areas{display:none}
@media(min-width:821px){
 .shell{grid-template-columns:228px minmax(0,1fr)}
 .rail{width:214px;align-items:stretch;padding:16px 12px;border-radius:28px}
 .rail .lrow{display:flex;align-items:center;gap:10px;padding:0 6px 6px}
 .rail .lrow .brand{color:var(--on-strong);font-weight:600;font-size:16px}
 #navs{align-items:stretch;margin-top:0}
 #navs>.nb{display:none!important}
 .areas{display:flex;flex-direction:column;gap:2px}
 .ar{display:flex;align-items:center;gap:12px;height:44px;padding:0 12px;border-radius:12px;color:var(--rail-ink);font-size:15px;text-align:left;position:relative;width:100%}
 .ar:hover{background:var(--white-a08);color:var(--on-strong)}
 .ar.on{background:var(--on-strong);color:var(--rail-on-ink);font-weight:600}
 .ar .a-bd{margin-left:auto;min-width:20px;height:20px;border-radius:10px;background:var(--crit);color:var(--on-strong);font-size:11.5px;font-weight:700;display:grid;place-items:center;padding:0 6px}
 .ar .a-bd[hidden]{display:none}
 .ar-sub{display:flex;flex-direction:column;padding:2px 0 8px 44px}
 .ar-sub button{color:var(--rail-ink2);font-size:14px;text-align:left;padding:7px 0}
 .ar-sub button:hover{color:var(--on-strong)}
 .ar-sub button.on{color:var(--on-strong);font-weight:600}
 .ar.mic61,.ar.more61{display:none}
 .areas .a-hint{color:var(--rail-dim);font-size:12.5px;line-height:1.45;padding:12px 8px 0}
}
@media(min-width:821px) and (max-width:1100px){
 .shell{grid-template-columns:76px minmax(0,1fr)}
 .rail{width:62px;padding:14px 8px;align-items:center}
 .rail .lrow .brand,.ar .lbl,.ar-sub,.areas .a-hint{display:none}
 .ar{width:44px;padding:0;justify-content:center}
 .ar .a-bd{position:absolute;top:2px;right:0;margin:0;min-width:16px;height:16px;font-size:10px}
}
#atabs{display:flex;gap:4px;background:var(--line);padding:4px;border-radius:12px;width:fit-content;max-width:100%;overflow-x:auto;scrollbar-width:none;margin:0 0 14px}
#atabs[hidden]{display:none}
#pair63{display:flex;gap:4px;background:var(--line);padding:4px;border-radius:12px;width:fit-content;max-width:100%;margin:0 0 14px}#pair63[hidden]{display:none}
#pair63 button{min-height:36px;padding:0 16px;border:0;border-radius:9px;background:transparent;color:var(--ink);font:600 13px inherit;cursor:pointer}#pair63 button.on{background:var(--card);box-shadow:0 1px 3px var(--black-a12)}
@media(min-width:1101px){#atabs{display:none}}
#atabs button{height:38px;padding:0 14px;border-radius:9px;font-size:14px;color:var(--dim);white-space:nowrap;flex:none}
#atabs button.on{background:var(--card);color:var(--ink);font-weight:600;box-shadow:0 1px 3px var(--black-a08)}
@media(max-width:820px){
 #navs>.nb,.rail .lrow{display:none!important}
 .areas{display:flex;flex-direction:row;width:100%;justify-content:space-around;align-items:center}
 .ar{display:flex;flex-direction:column;align-items:center;gap:2px;font-size:11px;color:var(--rail-ink2);width:58px;height:54px;justify-content:center;position:relative}
 .ar.on{color:var(--on-strong);font-weight:600}
 .ar[data-a=talk],.ar[data-a=work],.ar[data-a=sys],.ar-sub,.areas .a-hint{display:none}
 .ar .a-bd{position:absolute;top:2px;right:8px;min-width:16px;height:16px;border-radius:8px;background:var(--crit);color:var(--on-strong);font-size:10px;font-weight:700;display:grid;place-items:center;padding:0 4px}
 .ar .a-bd[hidden]{display:none}
 .ar.mic61{width:62px;height:62px;border-radius:50%;background:var(--crit);color:var(--on-strong);margin-top:-30px;box-shadow:0 6px 18px var(--black-a3)}
 .ar.mic61.rec{animation:mic61 1.2s ease-out infinite}
 .ar.mic61 .lbl{display:none}
 #atabs{margin:0 0 10px}
 .apbar .ap-sum{max-height:4.4em;overflow:hidden}
}
@keyframes mic61{0%{box-shadow:0 0 0 0 color-mix(in srgb,var(--crit) 50%,transparent)}100%{box-shadow:0 0 0 16px color-mix(in srgb,var(--crit) 0%,transparent)}}
.a-sheet-bg{position:fixed;inset:0;background:#0006;z-index:70}
.a-sheet{position:fixed;left:0;right:0;bottom:0;z-index:71;background:var(--card);color:var(--ink);border-radius:22px 22px 0 0;padding:18px 16px calc(18px + env(safe-area-inset-bottom));max-height:80vh;overflow:auto;display:flex;flex-direction:column;gap:14px}
.a-sheet h3{font-size:13px;color:var(--dim);font-weight:600;margin:0 0 6px}
.a-sheet .a-row{display:flex;flex-wrap:wrap;gap:8px}
.a-sheet .a-row button{min-height:44px;padding:0 14px;border-radius:12px;background:var(--bg);color:var(--ink);font-size:14px}
.a-sheet .a-row button.on{background:var(--ink);color:var(--card)}
/* Rád vár */
.rv{display:flex;flex-direction:column;gap:12px;max-width:900px}
.rv-head{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}
.rv-head small{color:var(--dim);font-size:14px}
.rv-c{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:16px 18px;display:flex;flex-direction:column;gap:10px}
.rv-c.out{box-shadow:inset 4px 0 0 var(--crit)}
.rv-k{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;font-size:12.5px;font-weight:600;color:var(--dim);letter-spacing:.02em}
.rv-k .warn{color:var(--crit)}
.rv-t{font-size:16.5px;font-weight:600;line-height:1.35}
.rv-s{font-size:14px;color:var(--dim);white-space:pre-wrap;line-height:1.45}
.rv-b{display:flex;gap:8px;flex-wrap:wrap}
.rv-b .x-b{min-height:44px}
.rv-empty{color:var(--dim);font-size:15px;padding:18px 4px}
'''

NAV61_JS = r'''
/* ===== 6.1: öt terület + Rád vár + telefonos alsó sáv ===== */
IC.rad=['M4 4h16v12H8l-4 4z','M9 9h6','M9 12h4'];
IC.work=['M3 7h18v13H3z','M8 7V5h8v2'];
IC.know=['M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z','M4 19V5'];
IC.sys=['M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z','M12 2v3','M12 19v3','M2 12h3','M19 12h3','M5 5l2 2','M17 17l2 2','M5 19l2-2','M17 7l2-2'];
IC.mic61=['M9 6a3 3 0 0 1 6 0v5a3 3 0 0 1-6 0z','M5 11a7 7 0 0 0 14 0','M12 18v3'];
IC.more61=['M4 6h16','M4 12h16','M4 18h16'];
const AREAS=[
 {id:'day',hu:'Ma',en:'Today',ic:'home',views:['hud80','home','widgets','squad','tasks','calendar','planner','brief','paper']},
 {id:'rad',hu:'Rád vár',en:'Waiting for you',ic:'rad',views:['rad']},
 {id:'talk',hu:'Beszélgetés',en:'Conversation',ic:'chat',views:['chat','talk','inbox']},
 {id:'work',hu:'Munka',en:'Work',ic:'work',views:['buy','reports']},
 {id:'know',hu:'Tudás',en:'Knowledge',ic:'know',views:['kb','notes','mem','news','world']},
 {id:'sys',hu:'Gép és ügynökök',en:'Machine & agents',ic:'sys',views:['settings','agents','team','tools','kiosk','hud','universe','boot','soon','ds','manual']}];
/* 6.3: összevont párok (egy menüpont, két fül) és menüből rejtett oldalak (a HUD és az Univerzum az Áttekintés témája lett) */
const PAIR63={calendar:'planner',agents:'team',news:'world'},SUB63=Object.fromEntries(Object.entries(PAIR63).map(([a,b])=>[b,a]));
const HIDE63=['planner','team','world','hud','universe','boot','soon','ds','manual'];
const mView=a=>a.views.filter(id=>!HIDE63.includes(id));
const isOn=id=>id===view||SUB63[view]===id;
const aLbl=a=>EX.lang==='en'?a.en:a.hu;
function areaOf(v){return AREAS.find(a=>a.views.includes(v))||AREAS[AREAS.length-1]}
function vLabel(id){const v=VIEWS.find(x=>x[0]===id);return v?v[1]:id}
const RAD={d:null,t:0,n:0,busy:false};
(()=>{VIEWS.push(['rad','Rád vár','rad']);const s=document.createElement('section');s.className='view';s.id='v-rad';$('v-home').after(s);
 const nb=h('button',{class:'nb',id:'nb-rad','aria-label':'Rád vár',onclick:()=>go('rad')},ico('rad',21));$('navs').prepend(nb);
 for(const v of VIEWS)if(!AREAS.some(a=>a.views.includes(v[0])))AREAS[AREAS.length-1].views.push(v[0]);
 const rail=document.querySelector('.rail'),logo=rail&&rail.querySelector('.logo');
 if(logo){const row=h('div',{class:'lrow'});logo.before(row);row.append(logo,h('span',{class:'brand'},'Alfréd'))}
 $('navs').appendChild(h('div',{class:'areas',id:'areas'}));
 const top=document.querySelector('.main>header.top');if(top)top.after(h('div',{id:'atabs',role:'tablist',hidden:true}));
 navRender()})();
function navRender(){const box=$('areas');if(!box)return;box.textContent='';const cur=areaOf(view);
 for(const a of AREAS){if(a.id==='know'&&!matchMedia('(min-width:821px)').matches){box.appendChild(micBtn())}
  const bd=h('span',{class:'a-bd',hidden:true});if(a.id==='rad'){bd.textContent=String(RAD.n);bd.hidden=!RAD.n}
  box.appendChild(h('button',{class:'ar'+(a===cur?' on':''),'data-a':a.id,'aria-label':aLbl(a),'aria-current':a===cur?'page':false,
   onclick:()=>go(a===cur&&a.views.includes(view)?view:a.views[0])},ico(a.ic,20),h('span',{class:'lbl'},aLbl(a)),bd));
  if(a===cur&&mView(a).length>1)box.appendChild(h('div',{class:'ar-sub'},mView(a).map(id=>h('button',{class:isOn(id)?'on':'',onclick:()=>go(id)},vLabel(id)))))}
 box.appendChild(h('button',{class:'ar more61','aria-label':EX.lang==='en'?'More':'Több',onclick:()=>aSheet()},ico('more61',20),h('span',{class:'lbl'},EX.lang==='en'?'More':'Több')));
 box.appendChild(h('p',{class:'a-hint'},EX.lang==='en'?'Ctrl K: any page or command':'Ctrl K: bármelyik oldal vagy parancs'));
 const t=$('atabs');if(t){t.textContent='';t.hidden=mView(cur).length<2;
  for(const id of mView(cur))t.appendChild(h('button',{role:'tab',class:isOn(id)?'on':'','aria-selected':isOn(id)?'true':'false',onclick:()=>go(id)},vLabel(id)))}
 pairRender()}
function pairRender(){let p=$('pair63');const a=PAIR63[view]?view:SUB63[view];
 if(!p){const top=document.querySelector('.main>header.top');if(!top)return;p=h('div',{id:'pair63',role:'tablist'});($('atabs')||top).after(p)}
 p.textContent='';p.hidden=!a;if(!a)return;
 for(const id of [a,PAIR63[a]])p.appendChild(h('button',{role:'tab',class:id===view?'on':'','aria-selected':id===view?'true':'false',onclick:()=>go(id)},vLabel(id)))}
function micBtn(){const b=h('button',{class:'ar mic61','aria-label':'Hang: nyomd és tartsd; felolvasás közben koppintás leállítja'},ico('mic61',26),h('span',{class:'lbl'},'Hang'));
 b.onpointerdown=e=>{e.preventDefault();try{b.setPointerCapture(e.pointerId)}catch(x){}
  if(typeof spkAudio!=='undefined'&&spkAudio&&!spkAudio.paused&&!spkAudio.ended){recStart();return}
  if(!VO.stt){toast('A hangfelismerés nincs beállítva (menu 9).');return}
  if(view!=='chat')go('chat');b.classList.add('rec');recStart()};
 b.onpointerup=b.onpointercancel=()=>{b.classList.remove('rec');recStop()};b.oncontextmenu=e=>e.preventDefault();return b}
function aSheet(){const old=document.querySelector('.a-sheet');if(old){old.remove();const bg=document.querySelector('.a-sheet-bg');if(bg)bg.remove();return}
 const close=()=>aSheet();
 const sh=h('div',{class:'a-sheet',role:'dialog','aria-label':EX.lang==='en'?'All pages':'Minden oldal'},
  AREAS.map(a=>h('div',{},h('h3',{},aLbl(a)),h('div',{class:'a-row'},mView(a).map(id=>h('button',{class:isOn(id)?'on':'',onclick:()=>{close();go(id)}},vLabel(id)))))));
 document.body.append(h('div',{class:'a-sheet-bg',onclick:close}),sh)}
(()=>{const _go=go;go=function(v){const r=_go.apply(this,arguments);navRender();return r}})();
(()=>{const _xl=typeof xApplyLang==='function'?xApplyLang:null;if(_xl){xApplyLang=function(){_xl.apply(this,arguments);navRender()}}})();
matchMedia('(min-width:821px)').addEventListener('change',()=>navRender());
/* --- Rád vár: valós adatból (jóváhagyás, számlasor, kutatási lépés, frissítés) --- */
async function radLoad(){if(RAD.busy)return;RAD.busy=true;const g=async p=>{try{return await xapi(p)}catch(e){return {err:e.message}}};
 const [inv,res,upd,st,wch]=await Promise.all([g('/api/invoices?status='+encodeURIComponent('vár')),g('/api/research'),g('/api/update'),g('/api/state'),g('/api/watch')]);
 RAD.d={inv,res,upd,st,wch};RAD.t=Date.now();RAD.busy=false;radCount();if(view==='rad')radRender()}
function radSt(){const d=RAD.d||{};return (d.st&&!d.st.err&&d.st)||(D&&D.state)||{}}
function radItems(){const out=[],d=RAD.d||{},st=radSt();
 if(st.pending&&st.pending_summary)out.push({k:'appr',sum:st.pending_summary});
 const jobs=(d.res&&d.res.items)||[];for(const j of jobs)if(j.waiting>0)out.push({k:'res',j});
 const inv=(d.inv&&d.inv.items)||[];for(const it of inv)out.push({k:'inv',it});
 if(d.upd&&d.upd.available&&d.upd.pending)out.push({k:'upd',u:d.upd});
 for(const c of ((d.wch&&d.wch.cards)||[]))out.push({k:'wch',c});return out}
function radCount(){const n=radItems().length;if(n!==RAD.n){RAD.n=n;navRender()}}
function radCard(x){const card=(cls,kind,where,title,sub,btns)=>h('article',{class:'rv-c'+(cls?' '+cls:'')},
  h('div',{class:'rv-k'},h('span',{class:cls==='out'?'warn':''},kind),h('span',{},where)),h('div',{class:'rv-t'},title),sub?h('div',{class:'rv-s'},sub):null,h('div',{class:'rv-b'},btns));
 if(x.k==='appr')return card('','JÓVÁHAGYÁS · csak koppintással','Alfréd','Jóváhagyásra vár',x.sum,
  [xBtn('Jóváhagyom',()=>{go('chat');say('igen');setTimeout(radLoad,1500)}),xBtn('Nem',()=>{go('chat');say('nem')},'ghost')]);
 if(x.k==='res')return card('out','KIMENŐ · elhagyja a gépet','Rose · kutatás #'+x.j.id,x.j.query,
  x.j.waiting+' lépés vár: megnyitva látod, pontosan mi menne ki, és lépésenként indítod.',
  [xBtn('Megnyitás',()=>{RQ.cur=x.j.id;RQ.job=null;go('kb');rqLoad()})]);
 if(x.k==='inv'){const f=x.it.fields||{},L=(RAD.d.inv&&RAD.d.inv.labels)||{};
  const low=(x.it.low||[]).map(k=>L[k]||k);
  return card('','SZÁMLA · helyben marad','Számlasor #'+x.it.id,[f.partner,f.number].filter(Boolean).join(' · ')||('Számla #'+x.it.id),
   low.length?'Bizonytalan: '+low.join(', '):'Ellenőrzésre vár.',
   [xBtn('Ellenőrzöm',()=>{BUY.tab='inv';go('buy')})])}
 if(x.k==='wch')return card('',x.c.kind,x.c.agent_name+' · figyelő',x.c.title,x.c.body,
  [x.c.view?xBtn('Megnézem',()=>{if(x.c.view==='mail'){go('chat');say('válogasd szét a leveleimet')}else go(x.c.view)}):null,xBtn('Rendben',async()=>{try{await xapi('/api/watch/done',{id:x.c.id})}catch(e){}radLoad()},'ghost')].filter(Boolean));
 if(x.k==='upd')return card('','FRISSÍTÉS','Gépház',x.u.pending+' vár telepítésre',x.u.message||'',[xBtn('Megnézem',()=>go('settings'))]);
 return null}
function radRender(){const s=$('v-rad');if(!s)return;
 if(!RAD.d||Date.now()-RAD.t>4000)radLoad();
 const items=radItems();s.textContent='';
 const errs=RAD.d?['inv','res','upd'].filter(k=>RAD.d[k]&&RAD.d[k].err):[];
 s.appendChild(h('div',{class:'rv'},
  h('div',{class:'rv-head'},h('h2',{},'Rád vár'),h('small',{},RAD.d?(items.length?items.length+' döntés':''):'betöltés…')),
  ...(RAD.d&&!items.length?[h('p',{class:'rv-empty'},'Nincs rád váró döntés.'),h('p',{class:'rv-s'},'Ide kerül minden, amihez a jóváhagyásod kell: levél küldése, törlés, számla, kutatási lépés, frissítés telepítése. Addig az ügynök vár, semmi nem történik helyetted.')]:items.map(radCard)),
  errs.length?h('p',{class:'rv-s'},'Nem sikerült betölteni: '+errs.map(k=>({inv:'számlasor',res:'kutatások',upd:'frissítés'})[k]).join(', ')):null))}
RENDER.rad=radRender;
setInterval(()=>{if(!document.hidden)radLoad()},8000);setTimeout(radLoad,1500);
setInterval(()=>{if(!document.hidden&&RAD.d)radCount()},2000);
'''
