"""W11 felület (2): Emlékek, Eszköztár, napi beszámoló (felolvasással) és bekapcsolási útvonal a Főoldalon, Kijelző mód,
Gépház-beállítások (stílus, megszólítás, hang, beszámoló, fókuszőr, cég), varázsló-interjúk, Univerzum: dolgozó ügynökök.
Minden szöveg textContent-tel (h()); innerHTML nincs; külső link nincs."""

W11B_CSS = r'''
.m-tabs{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px}
.m-row{display:flex;gap:10px;align-items:flex-start;border-top:1px solid var(--line);padding:10px 0}
.m-row:first-child{border-top:0}.m-row .x-l{flex:1;min-width:0;line-height:1.45}.m-row small{display:block;color:var(--dim);font-size:12px;margin-top:2px}
.m-kind{font-size:11px;border-radius:999px;padding:2px 8px;background:var(--boot-warn-a18);color:color-mix(in srgb,var(--warn) 70%,var(--ink));margin-left:6px}
.m-add{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}.m-add .x-in{flex:1;min-width:180px}
.k-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}
.k-card{background:var(--card);border-radius:var(--r);padding:14px;box-shadow:var(--shadow);min-width:0}
.k-head{display:flex;align-items:center;gap:10px;margin-bottom:6px}.k-dot{width:12px;height:12px;border-radius:50%;flex:none}
.k-head b{font-size:15px}.k-head small{color:var(--dim);font-size:12px}.k-role{font-size:12.5px;color:var(--dim);margin-bottom:8px;line-height:1.4}
.k-tools{display:flex;flex-wrap:wrap;gap:6px}
.k-tool{font-size:12px;border-radius:9px;padding:4px 8px;background:var(--soft);border:1px solid transparent;cursor:pointer;font-family:ui-monospace,Consolas,monospace}
.k-tool.r-write{border-color:var(--info-a5)}.k-tool.r-external,.k-tool.r-destructive,.k-tool.c{border-color:var(--crit-a55)}
.k-tool.moved{background:var(--boot-warn-a16)}.k-cnt{margin-left:auto;font-size:12px;color:var(--dim)}
.w11-strip{display:grid;grid-template-columns:1.2fr 1fr;gap:12px;margin:0 0 14px}
.w11-box{background:var(--card);border-radius:var(--r);padding:14px 16px;box-shadow:var(--shadow);min-width:0}
.w11-box h3{font-size:15px;margin-bottom:6px;display:flex;align-items:center;gap:8px}
.w11-box .x-note{font-size:13px}
.p-list{display:grid;gap:4px;margin-top:6px}.p-item{display:flex;gap:8px;align-items:center;font-size:13px;line-height:1.35}
.p-item b{width:18px;flex:none;text-align:center}.p-item .ok{color:var(--ok)}.p-item .no{color:var(--dim)}
.p-item small{color:var(--dim)}
.p-bar{height:6px;border-radius:4px;background:var(--soft);overflow:hidden;margin:6px 0}.p-bar i{display:block;height:100%;background:var(--ok)}
.r-text{white-space:pre-wrap;line-height:1.5;font-size:14.5px;max-height:min(60vh,520px);overflow:auto;background:var(--soft);border-radius:12px;padding:12px}
@media(max-width:820px){.w11-strip{grid-template-columns:1fr}}
body.kiosk #navs,body.kiosk .side,body.kiosk header,body.kiosk .top,body.kiosk .tabbar,body.kiosk .bnav{display:none!important}
#v-kiosk{position:relative}
.ks{position:fixed;inset:0;z-index:80;background:radial-gradient(ellipse at 50% 40%,var(--ks-bg0) 0%,var(--ks-bg1) 70%);color:var(--ks-ink);display:grid;
 grid-template-columns:1fr minmax(320px,30vw);grid-template-rows:auto 1fr auto;gap:18px;padding:22px 26px;font-family:inherit}
.ks-top{grid-column:1/3;display:flex;align-items:baseline;gap:18px}.ks-time{font-size:54px;font-weight:200;letter-spacing:-.02em}
.ks-date{font-size:18px;color:var(--ks-dim)}.ks-sp{flex:1}.ks .x-b{background:var(--white-a08);color:var(--ks-ink)}
.ks-orb{position:relative;min-height:0}.ks-orb canvas{position:absolute;inset:0;width:100%;height:100%}
.ks-side{display:flex;flex-direction:column;gap:12px;min-height:0;overflow:auto}
.ks-kpis{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}
.ks-kpi{background:var(--ks-hl-a08);border:1px solid var(--ks-hl-a18);border-radius:16px;padding:12px 14px}
.ks-kpi b{display:block;font-size:30px;font-weight:300}.ks-kpi span{font-size:12px;color:var(--ks-dim)}.ks-kpi.bad b{color:var(--ks-bad)}
.ks-card{background:var(--ks-hl-a06);border:1px solid var(--ks-hl-a15);border-radius:16px;padding:12px 14px;font-size:14px;line-height:1.5;white-space:pre-wrap}
.ks-card h4{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--ks-dim);margin-bottom:6px;font-weight:600}
.ks-foot{grid-column:1/3;font-size:12px;color:var(--ks-foot);display:flex;gap:16px}
@media(max-width:820px){.ks{grid-template-columns:minmax(0,1fr);grid-template-rows:auto 38vh auto auto;overflow:auto;padding:16px}.ks-top,.ks-foot{grid-column:1;flex-wrap:wrap}.ks-time{font-size:40px}.ks-sp{flex-basis:100%}.ks-side{overflow:visible;min-width:0}.ks-kpis{min-width:0}}
.u-busy{position:absolute;left:16px;bottom:16px;z-index:5;display:flex;gap:6px;flex-wrap:wrap;max-width:60%}
.u-busy span{font-size:12px;padding:4px 10px;border-radius:999px;background:var(--info-a18);color:var(--ks-up);animation:upulse 2s ease-in-out infinite}
@keyframes upulse{0%,100%{box-shadow:0 0 0 0 var(--info-a4)}50%{box-shadow:0 0 0 6px var(--info-a0)}}
'''

W11B_JS = r'''
/* ===== W11 közös: nézet-regisztráció ===== */
function w11View(id,label,icon,paths){VIEWS.push([id,label,id]);const s=document.createElement('section');s.className='view';s.id='v-'+id;$('v-agents').after(s);
 IC[id]=paths;const b=h('button',{class:'nb nsec',id:'nb-'+id,'aria-label':label,onclick:()=>go(id)},ico(id,21),h('span',{class:'tip'},label));$('navs').insertBefore(b,$('nb-more'))}
const AGN={};async function w11Agents(){if(!AGN.list){try{AGN.list=(await xapi('/api/agents/cfg')).agents}catch(e){AGN.list=[]}}return AGN.list}
const agLabel=id=>{const a=(AGN.list||[]).find(x=>x.id===id);return a?a.team:id};
/* ===== Emlékek ===== */
const MEM={d:null,tab:'rolam',ag:''};
w11View('mem','Emlékek','mem',['M12 3a7 7 0 0 0-4 12.7V19h8v-3.3A7 7 0 0 0 12 3z','M9 22h6']);
async function memLoad(){try{const [m,s]=await Promise.all([xapi('/api/memory'),xapi('/api/flows/suggest').catch(()=>({items:[]}))]);await w11Agents();MEM.d={m,s:s.items||[]}}catch(e){MEM.d={err:e.message}}MEM.t=Date.now();if(view==='mem')memRender()}
function memTick(){if(!MEM.d||Date.now()-(MEM.t||0)>30000)memLoad();else if(!$('v-mem').firstChild)memRender()}
function memRender(){const v=$('v-mem');if(!MEM.d){v.replaceChildren(h('div',{class:'x-card'},'Betöltés…'));return}if(MEM.d.err){v.replaceChildren(h('div',{class:'x-card'},'Nem érhető el: '+MEM.d.err));return}
 const all=MEM.d.m.items||[],pend=MEM.d.m.pending||[],sug=MEM.d.s;
 const act=async(p,b,msg)=>{try{const r=await xapi(p,b);if(msg)toast(typeof msg==='function'?msg(r):msg,'')}catch(e){toast(e.status===409?'Csak olvasás mód: tiltott':e.message,'warn')}memLoad()};
 const kindChip=m=>m.kind&&m.kind!=='új'&&m.kind!==''?h('span',{class:'m-kind'},m.kind):null;
 const row=(m,pending)=>h('div',{class:'m-row'},h('div',{class:'x-l'},m.text,kindChip(m),h('small',{},(m.ns==='agent'||m.ns==='decision'?agLabel(m.agent)+' · ':'')+(m.origin==='user'?'te':'javaslat: '+agLabel(m.agent))+' · '+String(m.ts||'').slice(0,10))),
  pending?xBtn('Jóváhagyom',()=>act('/api/memory/approve',{id:m.id},'Jóváhagyva'),'ok'):null,
  xBtn('Szerkeszt',()=>{const t=prompt('Az emlék szövege:',m.text);if(t&&t.trim()&&t!==m.text)act('/api/memory/update',{id:m.id,text:t.trim()},'Mentve')},'ghost'),
  xBtn('Töröl',()=>{if(confirm('Törlöd ezt az emléket?\n\n'+m.text))act('/api/memory/delete',{id:m.id,confirm:true},'Törölve')},'ghost'));
 const tabs=[['rolam','Rólam'],['agent','Ügynökök'],['decision','Döntések'],['pend','Jóváhagyásra vár ('+pend.length+')'],['sug','Láncjavaslatok ('+sug.length+')']];
 let body;
 if(MEM.tab==='pend')body=pend.length?pend.map(m=>row(m,true)):[h('div',{class:'b-empty'},'Nincs jóváhagyásra váró emlék. Az ügynökök javaslatai ide kerülnek – csak a te igened után élnek.')];
 else if(MEM.tab==='sug')body=sug.length?sug.map(x=>h('div',{class:'m-row'},h('div',{class:'x-l'},'„'+x.text+'”',h('small',{},x.count+'× kérted · javaslat: '+(x.weekday!=null?['hétfő','kedd','szerda','csütörtök','péntek','szombat','vasárnap'][x.weekday]+'enként':'naponta')+' '+(x.hour||8)+':00 · eszköz: '+x.tool)),
   xBtn('Lánc legyen',()=>act('/api/flows/suggest/accept',{id:x.id},r=>r.text),'ok'),xBtn('Nem kell',()=>act('/api/flows/suggest/dismiss',{id:x.id}),'ghost'))):[h('div',{class:'b-empty'},'Most nincs javaslat. Ha valamit 14 napon belül legalább háromszor ugyanúgy kérsz, itt felajánlom láncnak.')];
 else{let rows=all.filter(m=>m.ns===MEM.tab&&m.status==='approved');if(MEM.tab==='agent'&&MEM.ag)rows=rows.filter(m=>m.agent===MEM.ag);
  body=rows.length?rows.map(m=>row(m,false)):[h('div',{class:'b-empty'},MEM.tab==='rolam'?'Még semmit nem tudok rólad. Írd be lent, vagy mondd: „jegyezd meg rólam: …”.':MEM.tab==='agent'?'Az ügynököknek még nincs saját emléke. Pl. „Hawkeye, jegyezd meg: a Fém Kft. pénteken nem szállít”.':'A döntésnapló üres. Pl. „döntés: az Acme GmbH-val angolul levelezünk”.')]}
 const agSel=MEM.tab==='agent'?h('select',{class:'x-in','aria-label':'Melyik ügynök emlékei',onchange:e=>{MEM.ag=e.target.value;memRender()}},h('option',{value:''},'Minden ügynök'),...(AGN.list||[]).filter(a=>a.active&&a.id!=='_szabad').map(a=>h('option',{value:a.id,selected:a.id===MEM.ag},a.team))):null;
 const tgt=h('select',{class:'x-in','aria-label':'Hová mentsem',style:'flex:none;min-width:150px'},h('option',{value:'rolam|'},'Rólam'),h('option',{value:'decision|alfred'},'Döntés'),...(AGN.list||[]).filter(a=>a.active&&a.id!=='_szabad'&&a.id!=='alfred').map(a=>h('option',{value:'agent|'+a.id,selected:MEM.tab==='agent'&&MEM.ag===a.id},a.team+' emléke')));
 const inp=h('input',{class:'x-in','aria-label':'Új emlék',placeholder:'pl. a beszállítóknak magázva írok',maxlength:'600'});
 const add=()=>{const t=inp.value.trim();if(!t)return;const [ns,ag]=tgt.value.split('|');act('/api/memory/add',{ns,agent:ag||undefined,text:t},r=>r.kind==='felesleges'?'Ezt már tudom.':r.kind==='ellentmondás'?'Mentve – ellentmondott egy régebbinek, azt lecseréltem.':'Megjegyeztem.');inp.value=''};
 v.replaceChildren(h('div',{class:'x-stack'},h('div',{class:'x-card'},h('div',{class:'m-tabs'},...tabs.map(([k,l])=>h('button',{class:'x-tab'+(MEM.tab===k?' on':''),onclick:()=>{MEM.tab=k;memRender()}},l)),h('span',{class:'x-sp'}),agSel,
   xBtn('Export (Markdown)',()=>act('/api/memory/export',{},r=>r.text),'ghost')),
  h('div',{},...body),MEM.tab!=='pend'&&MEM.tab!=='sug'?h('div',{class:'m-add'},tgt,inp,xBtn('Megjegyzem',add)):null,
  h('div',{class:'x-note',style:'margin-top:10px'},'Új emléket a gép összevet a régiekkel (új / frissítés / ellentmondás / felesleges). Az ügynökök javaslatai csak a jóváhagyásod után élnek. Titkot (jelszó, PIN) nem jegyez meg. A döntésnapló nem ad jogot: küldés, törlés továbbra is jóváhagyással.'))))}
RENDER.mem=memTick;
/* ===== Eszköztár ===== */
const KT={d:null};
w11View('tools','Eszköztár','tools',['M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.4-.6-.6-2.4z']);
async function ktLoad(){try{KT.d=await xapi('/api/agents/cfg');AGN.list=KT.d.agents}catch(e){KT.d={err:e.message}}KT.t=Date.now();if(view==='tools')ktRender()}
function ktTick(){if(!KT.d||Date.now()-(KT.t||0)>60000)ktLoad();else if(!$('v-tools').firstChild)ktRender()}
function ktRender(){const v=$('v-tools');if(!KT.d){v.replaceChildren(h('div',{class:'x-card'},'Betöltés…'));return}if(KT.d.err){v.replaceChildren(h('div',{class:'x-card'},'Nem érhető el: '+KT.d.err));return}
 const A=KT.d.agents,act=async(p,b,msg)=>{try{const r=await xapi(p,b);toast(msg||'Mentve','')}catch(e){toast(e.status===409?'Csak olvasás mód: tiltott':e.message,'warn')}ktLoad()};
 const moveDlg=(t,from)=>{const sel=h('select',{class:'x-in'},...A.filter(a=>a.active&&a.id!=='_szabad'&&a.id!==from.id).map(a=>h('option',{value:a.id},a.team+' ('+a.tools.length+'/'+KT.d.max+')')));
  xModal(h('h3',{},t.name),h('div',{class:'x-note'},t.desc),h('div',{class:'x-note',style:'margin:8px 0'},'Kockázat: '+t.risk+(t.confirm?' · mindig előnézet + jóváhagyás':'')+' – áthelyezéskor nem változik.'),
   h('div',{class:'b-acts'},sel,xBtn('Áthelyezés',()=>{document.querySelector('.x-modal-bg').remove();act('/api/agents/move',{tool:t.name,to:sel.value},'Áthelyezve')})))};
 const descDlg=a=>{const role=h('input',{class:'x-in',value:a.role,maxlength:'160'}),style=h('textarea',{class:'x-in',style:'min-height:80px;width:100%',placeholder:'pl. Röviden, táblázatosan válaszol; a beszállítóknak magázva ír.'}),intro=h('input',{class:'x-in',value:a.intro||'',maxlength:'300'});style.value=a.style||'';
  xModal(h('h3',{},a.team+' – leírás'),h('div',{class:'t-form'},h('label',{},'Szerep (egy sor)',role),h('label',{},'Stílus (hangnem)',style),h('label',{},'Bemutatkozás',intro),
   h('div',{class:'t-note'},'Csak szöveg és hangnem. A biztonsági szabályok (jóváhagyás, tiltások) a kódban vannak, ezt a leírás nem írhatja felül.'),
   h('div',{class:'b-acts'},xBtn('Mentés',()=>{document.querySelector('.x-modal-bg').remove();act('/api/agents/describe',{agent:a.id,role:role.value,style:style.value,intro:intro.value})}))))};
 v.replaceChildren(h('div',{class:'x-stack'},h('div',{class:'x-card'},h('h3',{},'Eszköztár'),h('div',{class:'x-note'},'A javasolt kiosztás az ügynökök szerint. Koppints egy eszközre az áthelyezéshez (ügynökönként legfeljebb '+KT.d.max+'). Kék keret: írás; piros: jóváhagyást kér; sárga háttér: áthelyezett.'),
   h('div',{class:'b-acts',style:'margin-top:8px'},xBtn('Javasolt kiosztás visszaállítása',()=>{if(confirm('Visszaállítod az összes eszköz javasolt kiosztását?'))act('/api/agents/reset',{},'Visszaállítva')},'ghost'))),
  h('div',{class:'k-grid'},...A.filter(a=>a.active||a.tools.length).map(a=>h('div',{class:'k-card'},h('div',{class:'k-head'},h('span',{class:'k-dot',style:'background:'+a.color}),h('div',{},h('b',{},a.team),h('small',{},' '+a.func)),
   h('span',{class:'k-cnt'},a.tools.length+'/'+KT.d.max)),h('div',{class:'k-role'},a.role+(a.style?' · stílus: '+a.style:'')),
   h('div',{class:'k-tools'},...a.tools.map(t=>h('button',{class:'k-tool r-'+t.risk+(t.confirm?' c':'')+(t.moved?' moved':''),title:t.desc,onclick:()=>moveDlg(t,a)},t.name))),
   a.id!=='_szabad'?h('div',{style:'margin-top:10px'},xBtn('Leírás szerkesztése',()=>descDlg(a),'ghost')):null)))))}
RENDER.tools=ktTick;
/* ===== Napi beszámoló (felolvasással) + bekapcsolási útvonal a Főoldalon ===== */
const W11H={path:null,t:0};
async function w11HomeLoad(){try{W11H.path=(await xapi('/api/path')).levels}catch(e){W11H.path=null}W11H.t=Date.now();w11HomeStrip()}
async function reportOpen(){let r;try{r=await xapi('/api/insights/daily')}catch(e){toast(e.message,'warn');return}
 const txt=h('div',{class:'r-text'},r.text);
 xModal(h('h3',{},'Napi beszámoló'),txt,h('div',{class:'b-acts',style:'margin-top:10px'},xBtn('🔊 Felolvasás',()=>{try{speak(r.speech||r.text)}catch(e){toast('A felolvasás nincs telepítve (menu 9).','warn')}}),
  xBtn('Kijelző mód',()=>{document.querySelector('.x-modal-bg').remove();go('kiosk')},'ghost'),xBtn('A chatbe',()=>{document.querySelector('.x-modal-bg').remove();go('chat');setTimeout(()=>say('napi beszámoló'),60)},'ghost')))}
function w11HomeStrip(){const v=$('v-home');if(!v||view!=='home')return;let s=v.querySelector('.w11-strip');const P=W11H.path;
 const done=P?P.filter(x=>x.ok).length:0,tot=P?P.length:0;
 const pathBox=P&&done<tot?h('div',{class:'w11-box'},h('h3',{},'Bekapcsolási útvonal',h('span',{class:'x-chip'},done+'/'+tot)),h('div',{class:'p-bar'},h('i',{style:'width:'+(tot?done/tot*100:0)+'%'})),
  h('div',{class:'p-list'},...P.map(x=>h('div',{class:'p-item'},h('b',{class:x.ok?'ok':'no'},x.ok?'✓':'○'),h('div',{},x.title+' ',h('small',{},x.ok?x.detail:(x.next||x.detail))),
   !x.ok&&x.action?h('button',{class:'x-b ghost',style:'min-height:32px;padding:0 10px;margin-left:auto;font-size:12px',onclick:()=>{x.action==='wizard'?(WZ.step=0,wzShow()):go(x.action)}},'Mehet'):null)))):null;
 const rep=h('div',{class:'w11-box'},h('h3',{},'Napi beszámoló'),h('div',{class:'x-note'},'Mi történt, mit csináltak az ügynökök, mi vár döntésre – számokkal, az előző héthez mérve. Csak kérésre vagy a beállított időpontban (Gépház).'),
  h('div',{class:'b-acts',style:'margin-top:10px'},xBtn('Beszámoló most',reportOpen),xBtn('Kijelző mód',()=>go('kiosk'),'ghost')));
 const strip=h('div',{class:'w11-strip'},rep,pathBox||h('div',{class:'w11-box'},h('h3',{},'Minden be van kapcsolva ✓'),h('div',{class:'x-note'},'Az összes szint kész. Az Eszköztárban átrendezheted az ügynökök eszközeit.')));
 if(s)s.replaceWith(strip);else{const first=v.querySelector('.tal')||v.firstChild;if(first&&first.classList&&first.classList.contains('tal')){const hd=first.querySelector('.t-head');hd?hd.after(strip):first.prepend(strip)}else v.prepend(strip)}}
(()=>{const _rh=renderHome;renderHome=function(){const r=_rh.apply(this,arguments);if(!W11H.t||Date.now()-W11H.t>120000){W11H.t=Date.now();w11HomeLoad()}else w11HomeStrip();return r};RENDER.home=renderHome})();
/* ===== Kijelző mód (Jarvis-képernyő) ===== */
const KS={timer:null,d:null};
w11View('kiosk','Kijelző mód','kiosk',['M3 5h18v11H3z','M8 20h8','M12 16v4']);
async function ksLoad(){try{const [r,b]=await Promise.all([xapi('/api/insights/daily'),xapi('/api/procurement').catch(()=>null)]);KS.d={r,b}}catch(e){KS.d={err:e.message}}KS.t=Date.now();if(view==='kiosk')ksRender()}
function ksTick(){document.body.classList.add('kiosk');if(!KS.d||Date.now()-(KS.t||0)>60000)ksLoad();else if(!$('v-kiosk').firstChild)ksRender()}
function ksRender(){const v=$('v-kiosk');const now=new Date();const D=KS.d;
 const tm=h('div',{class:'ks-time'},now.toLocaleTimeString('hu-HU',{hour:'2-digit',minute:'2-digit'}));
 const cv=h('canvas',{});const kp=[];
 if(D&&D.b&&D.b.stats){const S=D.b.stats;kp.push(['nyitott rendelés',S.open,''],['késik',S.late,S.late?'bad':''],['a héten érkezik',S.coming,''],['megérkezett (7 nap)',S.arrived,''])}
 const sec=D&&D.r?D.r.sections||[]:[];const cal=sec.find(s=>s[0]==='Mai napirend');
 const exit=()=>{document.body.classList.remove('kiosk');try{if(document.fullscreenElement)document.exitFullscreen()}catch(e){}navBack()};
 v.replaceChildren(h('div',{class:'ks'},h('div',{class:'ks-top'},tm,h('div',{class:'ks-date'},now.toLocaleDateString('hu-HU',{weekday:'long',month:'long',day:'numeric'})),h('span',{class:'ks-sp'}),
   xBtn('🔊 Beszámoló',()=>{if(D&&D.r)try{speak(D.r.speech||D.r.text)}catch(e){}}),xBtn('Teljes képernyő',()=>{try{document.documentElement.requestFullscreen()}catch(e){}}),xBtn('Kilépés',exit)),
  h('div',{class:'ks-orb'},cv),
  h('div',{class:'ks-side'},kp.length?h('div',{class:'ks-kpis'},...kp.map(([l,n,c])=>h('div',{class:'ks-kpi '+c},h('b',{},String(n)),h('span',{},l)))):null,
   cal?h('div',{class:'ks-card'},h('h4',{},'Ma'),cal[1].join('\n')):null,
   ...sec.filter(s=>s[0]!=='Mai napirend').slice(0,3).map(s=>h('div',{class:'ks-card'},h('h4',{},s[0]),s[1].join('\n')))),
  h('div',{class:'ks-foot'},h('span',{},'Frissítés percenként'),h('span',{},D&&D.err?'⚠ '+D.err:''),h('span',{},'Esc: kilépés'))));
 ksOrb(cv,(D&&D.r&&D.r.activity)||[])}
/* ILLUSZTRÁCIÓ: kijelző-gömb (vászon) */
function ksOrb(cv,act){if(KS.raf)cancelAnimationFrame(KS.raf);const ctx=cv.getContext('2d');const ag=(AGN.list||[]).filter(a=>a.active&&a.id!=='_szabad');
 const busy=new Set(act.map(a=>a.agent));let t0=performance.now();
 const draw=now=>{if(!cv.isConnected){return}const r=cv.getBoundingClientRect(),dpr=Math.min(2,window.devicePixelRatio||1);if(cv.width!==r.width*dpr){cv.width=r.width*dpr;cv.height=r.height*dpr}
  const W=cv.width,H=cv.height,cx=W/2,cy=H/2,R=Math.min(W,H)*0.22,t=(now-t0)/1000;ctx.clearRect(0,0,W,H);
  const g=ctx.createRadialGradient(cx,cy,R*0.1,cx,cy,R*1.6);g.addColorStop(0,'rgba(120,200,255,.95)');g.addColorStop(0.35,'rgba(40,120,255,.55)');g.addColorStop(1,'rgba(10,30,80,0)');
  ctx.fillStyle=g;ctx.beginPath();ctx.arc(cx,cy,R*(1.6+0.05*Math.sin(t*1.3)),0,7);ctx.fill();
  ctx.strokeStyle='rgba(140,190,255,.18)';ctx.lineWidth=dpr;for(let k=1;k<=3;k++){ctx.beginPath();ctx.ellipse(cx,cy,R*(1.5+k*0.42),R*(0.55+k*0.16),-0.25,0,7);ctx.stroke()}
  ag.forEach((a,i)=>{const k=1+i%3,sp=0.12/k*(busy.has(a.id)?2.2:1),ang=t*sp+i*2.399,x=cx+Math.cos(ang)*R*(1.5+k*0.42),y=cy+Math.sin(ang)*R*(0.55+k*0.16);
   const b=busy.has(a.id);ctx.beginPath();ctx.fillStyle=a.color;ctx.globalAlpha=b?1:.55;ctx.arc(x,y,(b?7:4.5)*dpr,0,7);ctx.fill();
   if(b){ctx.globalAlpha=.35+.25*Math.sin(t*4);ctx.beginPath();ctx.arc(x,y,14*dpr,0,7);ctx.fill();ctx.globalAlpha=1;ctx.strokeStyle='rgba(180,220,255,.35)';ctx.beginPath();ctx.moveTo(cx,cy);ctx.lineTo(x,y);ctx.stroke()}
   ctx.globalAlpha=b?1:.6;ctx.fillStyle='#cfe0ff';ctx.font=(b?13:11)*dpr+'px system-ui';ctx.fillText(a.team,x+9*dpr,y+4*dpr);ctx.globalAlpha=1});
  KS.raf=requestAnimationFrame(draw)};KS.raf=requestAnimationFrame(draw);
/* /ILLUSZTRÁCIÓ */
 clearInterval(KS.timer);KS.timer=setInterval(()=>{if(view!=='kiosk'){clearInterval(KS.timer);document.body.classList.remove('kiosk');return}const el=document.querySelector('.ks-time');if(el)el.textContent=new Date().toLocaleTimeString('hu-HU',{hour:'2-digit',minute:'2-digit'});if(Date.now()-(KS.t||0)>60000)ksLoad()},5000)}
RENDER.kiosk=ksTick;
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&view==='kiosk'){document.body.classList.remove('kiosk');navBack()}});
(()=>{const _go=go;go=function(v){if(v!=='kiosk')document.body.classList.remove('kiosk');return _go.apply(this,arguments)}})();
/* ===== Gépház: W11-beállítások ===== */
(()=>{const _xs=xSettings;const card=()=>{const S=EX.set&&EX.set.settings;if(!S||!S['assistant.style'])return null;
 const rows=[['assistant.style','choice',['formalis','barati','tomor']],['user.address','text'],['reply.auto_short','bool'],['text.autopolish','bool'],['voice.piper_voice','text'],
  ['report.daily_at','time'],['focus.guard','bool'],['focus.apps','text'],['company.name','text'],['company.currency','choice',['HUF','EUR','USD']],
  ['company.incoterm','choice',['','EXW','FCA','CPT','CIP','DAP','DPU','DDP','FAS','FOB','CFR','CIF']],['company.payment_days','text'],['steve.model','text'],['calendar.workday_swaps','text']];
 return h('div',{class:'x-card',id:'x-w11set'},h('h3',{},'Alfréd stílusa, beszámoló, beszerzés'),h('div',{class:'x-note',style:'margin-bottom:6px'},'Stílus: formális inas / barátságos társ / tömör munkatárs. A hangot a telepített Piper-hangok közül válaszd (pl. anna, berta, imre). Ctrl+Alt+P: a vágólap szövegének csiszolása bármelyik programból.'),
  ...rows.map(([k,kind,opts])=>xSetRow(k,kind,opts)))};
 xSettings=function(f){_xs(f);const v=$('v-settings');const st=v&&v.querySelector('.x-stack');if(!st)return;const old=st.querySelector('#x-w11set');const c=card();if(!c)return;old?old.replaceWith(c):st.insertBefore(c,st.children[1]||null)};RENDER.settings=xSettings})();
/* ===== Univerzum: éppen dolgozó ügynökök (keringő jelzés) ===== */
(()=>{const _ru=RENDER.universe;if(!_ru)return;RENDER.universe=function(){_ru.apply(this,arguments);const v=$('v-universe');if(!v)return;
 const nodes=(typeof U!=='undefined'&&U.data&&U.data.nodes)||[];const busy=nodes.filter(n=>n.busy&&n.kind==='agent').map(n=>n.title.split(' – ')[0]);
 let o=v.querySelector('.u-busy');if(!busy.length){if(o)o.remove();return}const nw=h('div',{class:'u-busy'},...busy.map(b=>h('span',{},'● '+b+' dolgozik')));o?o.replaceWith(nw):v.appendChild(nw)}})();
/* ===== Varázsló: munkastílus- és beszerzői interjú (a Jarvis-videó mintájára – a válaszokból Rólam-adat és beállítás lesz) ===== */
async function wzStyleStep(){let S={};try{S=(await xapi('/api/settings')).settings||{}}catch(e){}const g=k=>(S[k]||{}).value||'';
 const sel=(opts,val)=>{const e=h('select',{class:'x-in',style:'width:100%'},...opts.map(([v,l])=>h('option',{value:v,selected:v===val},l)));return e};
 const style=sel([['formalis','Formális inas (magázó, választékos)'],['barati','Barátságos társ (tegező, közvetlen)'],['tomor','Tömör munkatárs (lényegre törő)']],g('assistant.style')||'formalis');
 const addr=h('input',{class:'x-in',style:'width:100%',placeholder:'pl. Péter',value:g('user.address')||WZ.name||'',maxlength:40});
 const len=sel([['röviden','Röviden, a lényeget'],['részletesen','Részletesebben, magyarázattal']],'röviden');
 const letters=sel([['magázva','A partnereknek magázva írok'],['tegezve','A partnereknek tegezve írok']],'magázva');
 const hours=h('input',{class:'x-in',style:'width:100%',placeholder:'pl. 8:00–16:30, hétfő–péntek',maxlength:60});
 const prio=h('input',{class:'x-in',style:'width:100%',placeholder:'pl. a késő rendelések, aztán a levelek',maxlength:120});
 WZ.saveStyle=async()=>{try{await xapi('/api/settings',{key:'assistant.style',value:style.value});if(addr.value.trim())await xapi('/api/settings',{key:'user.address',value:addr.value.trim()});
  const facts=['A válaszokat '+len.value+' kérem.',letters.value==='magázva'?'A beszállítóknak és partnereknek magázva írok.':'A partnereknek tegezve írok.'];
  if(hours.value.trim())facts.push('Munkaidőm: '+hours.value.trim()+'.');if(prio.value.trim())facts.push('A prioritásaim: '+prio.value.trim()+'.');
  for(const t of facts)await xapi('/api/memory/add',{ns:'rolam',text:t})}catch(e){toast(e.message,'warn')}};
 return [h('h2',{},'Hogyan dolgozzunk együtt?'),h('p',{},'Ebből tudom, milyen hangon és milyen hosszan válaszoljak. Bármikor átírhatod (Gépház, Emlékek).'),
  h('div',{class:'t-form'},h('label',{},'Stílusom',style),h('label',{},'Megszólítás',addr),h('label',{},'Válaszok hossza',len),h('label',{},'Levelek hangneme',letters),
   h('label',{},'Munkaidő (elhagyható)',hours),h('label',{},'Mi a legfontosabb a napodban? (elhagyható)',prio))]}
async function wzBuyStep(){let S={};try{S=(await xapi('/api/settings')).settings||{}}catch(e){}const g=k=>(S[k]||{}).value||'';
 const comp=h('input',{class:'x-in',style:'width:100%',placeholder:'pl. Minta Kft.',value:g('company.name'),maxlength:80});
 const sups=h('textarea',{class:'x-in',style:'width:100%;min-height:70px',placeholder:'soronként: név, e-mail (pl. Fém Kft., rendeles@femkft.hu)'});
 const cur=h('select',{class:'x-in',style:'width:100%'},...['HUF','EUR','USD'].map(c=>h('option',{value:c,selected:c===(g('company.currency')||'HUF')},c)));
 const inc=h('select',{class:'x-in',style:'width:100%'},...['','EXW','FCA','DAP','DDP','FOB','CIF','CPT','CIP','DPU','FAS','CFR'].map(c=>h('option',{value:c,selected:c===g('company.incoterm')},c||'(nincs alapértelmezett)')));
 const pay=h('input',{class:'x-in',style:'width:100%',placeholder:'pl. 30',value:g('company.payment_days'),inputmode:'numeric',maxlength:4});
 const unit=h('input',{class:'x-in',style:'width:100%',placeholder:'pl. db, kg, m',value:g('company.unit')||'db',maxlength:20});
 WZ.saveBuy=async()=>{try{for(const [k,v] of [['company.name',comp.value.trim()],['company.currency',cur.value],['company.incoterm',inc.value],['company.payment_days',pay.value.trim()],['company.unit',unit.value.trim()]])
   if(v||k==='company.incoterm')await xapi('/api/settings',{key:k,value:v});
  for(const line of sups.value.split('\n').map(x=>x.trim()).filter(Boolean).slice(0,30)){try{await xapi('/api/say',{text:'új beszállító: '+line})}catch(e){}}}catch(e){toast(e.message,'warn')}};
 return [h('h2',{},'Beszerzés – pár adat'),h('p',{},'Ebből töltöm ki előre a megrendeléseket, az ajánlatkéréseket és a mintákat. Ami nem kell, hagyd üresen.'),
  h('div',{class:'t-form'},h('label',{},'Cégnév',comp),h('label',{},'Fő beszállítók',sups),h('label',{},'Alap pénznem',cur),h('label',{},'Szokásos szállítási feltétel (Incoterms)',inc),
   h('label',{},'Fizetési határidő a megrendelésen (nap)',pay),h('label',{},'Leggyakoribb mértékegység',unit))]}
'''
