"""W11 felület: Beszerzés (Hawkeye) oldal és a Minták (előre megírt feladatok mezős űrlappal).
Minden külső/beszállítói szöveg textContent-tel (h()); innerHTML nincs; külső link nincs. A minta mondatként megy a
chatbe (say), így ugyanazon a jóváhagyási kapun halad át, mint a begépelt kérés."""

W11_CSS = r'''
.b-stats{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px}
.b-stat{background:var(--card);border-radius:var(--r);padding:14px 16px;box-shadow:var(--shadow);min-width:0}
.b-stat b{display:block;font-size:26px;font-weight:700;letter-spacing:-.02em}
.b-stat span{font-size:12.5px;color:var(--dim)}
.b-stat.bad b{color:var(--crit)}.b-stat.ok b{color:var(--ok)}
.b-acts{display:flex;gap:8px;flex-wrap:wrap}
.b-tbl{width:100%;border-collapse:collapse;font-size:14px}
.b-tbl th{font-size:11.5px;text-transform:uppercase;letter-spacing:.04em;color:var(--dim);text-align:left;font-weight:600;padding:6px 8px;border-bottom:1px solid var(--line)}
.b-tbl td{padding:9px 8px;border-bottom:1px solid var(--line);vertical-align:middle}
.b-tbl tr.late td{background:rgba(229,72,77,.06)}
.b-tbl tr{cursor:pointer}.b-tbl tr:hover td{background:var(--soft)}
.b-tbl .bnum{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.b-tbl small{display:block;color:var(--dim);font-size:12px}
.b-empty{color:var(--dim);padding:18px 4px;line-height:1.5}
@media(max-width:820px){.b-stats{grid-template-columns:repeat(2,minmax(0,1fr))}.b-stat:last-child{grid-column:span 2}
 .b-tbl thead{display:none}.b-tbl tr{display:grid;grid-template-columns:1fr auto;gap:2px 10px;padding:10px 0;border-bottom:1px solid var(--line)}
 .b-tbl td{border:0;padding:0 4px}.b-tbl td.hide-m{display:none}.b-tbl tr.late{background:rgba(229,72,77,.07);border-radius:10px}.b-tbl tr.late td{background:none}}
.t-list{display:grid;gap:6px;max-height:min(62vh,560px);overflow:auto;margin:8px 0}
.t-item{display:flex;align-items:center;gap:10px;text-align:left;padding:10px 12px;border-radius:14px;background:var(--soft);min-height:48px;width:100%}
.t-item b{font-weight:600;font-size:14.5px}.t-item small{display:block;color:var(--dim);font-size:12px;margin-top:2px}
.t-item .x-l{flex:1;min-width:0}
.t-grp{font-size:11.5px;text-transform:uppercase;letter-spacing:.05em;color:var(--dim);margin:10px 2px 2px;font-weight:600}
.t-form{display:grid;gap:10px;margin-top:8px}
.t-form label{font-size:12.5px;color:var(--dim);display:grid;gap:4px}
.t-form input,.t-form select,.t-form textarea{min-height:44px;border-radius:12px;border:1px solid var(--line);background:var(--soft);color:var(--ink);padding:8px 12px;font-size:15px;font-family:inherit}
.t-form textarea{min-height:90px}
.t-prev{background:var(--soft);border-radius:12px;padding:10px 12px;font-size:14px;line-height:1.45;white-space:pre-wrap}
.t-note{font-size:12.5px;color:var(--dim)}
#quick .t-open{margin-left:auto}
'''

W11_JS = r'''
/* ===== W11-B Minták: előre megírt feladatok mezős űrlappal ===== */
const TPL={items:null};
async function tplLoad(){if(!TPL.items){try{TPL.items=(await xapi('/api/templates')).items.filter(t=>t.available)}catch(e){TPL.items=[]}}return TPL.items}
async function tplOpen(agent,id,pre){await tplLoad();const old=document.querySelector('.x-modal-bg');if(old)old.remove();
 const box=h('div',{});const q=h('input',{class:'x-in',placeholder:'Keresés a minták között…',style:'width:100%'});
 const list=()=>{const f=(q.value||'').toLowerCase();const items=TPL.items.filter(t=>(!agent||t.agent===agent)&&(!f||(t.title+' '+t.text+' '+t.group).toLowerCase().includes(f)));
  const groups=[...new Set(items.map(t=>t.group))];
  box.replaceChildren(items.length?h('div',{class:'t-list'},...groups.flatMap(g=>[h('div',{class:'t-grp'},g),...items.filter(t=>t.group===g).map(t=>
   h('button',{class:'t-item',onclick:()=>form(t)},h('div',{class:'x-l'},h('b',{},t.title),h('small',{},t.text.replace(/[\[\]]/g,''))),ico('send',16)))])):
   h('div',{class:'b-empty'},'Nincs ilyen minta.'))};
 const form=t=>{const vals=Object.assign({},pre||{});const inputs={};const prev=h('div',{class:'t-prev'});
  const fill=()=>{let s=t.text.replace(/\[([^\]]*)\]/g,(m,inner)=>{const ks=[...inner.matchAll(/\{(\w+)\}/g)].map(x=>x[1]);return ks.every(k=>(vals[k]||'').trim())?inner:''});
   s=s.replace(/\{(\w+)\}/g,(m,k)=>(vals[k]||'').trim()||('['+((t.fields.find(f=>f.k===k)||{}).label||k)+']'));return s.replace(/\s+([.,?!:;])/g,'$1').replace(/\s+/g,' ').trim()};
  const upd=()=>{prev.textContent=fill()};
  const fields=t.fields.map(f=>{let el;
   if(f.type==='choice'){el=h('select',{},...f.opts.map(o=>h('option',{value:o},o)));if(!vals[f.k])vals[f.k]=f.opts[0]}
   else if(f.type==='long')el=h('textarea',{placeholder:f.ph||''});
   else el=h('input',{placeholder:f.ph||'',inputmode:f.type==='number'?'decimal':'text',type:f.type==='date'?'date':'text'});
   el.value=vals[f.k]||'';el.oninput=el.onchange=()=>{vals[f.k]=el.value;upd()};inputs[f.k]=el;
   return h('label',{},f.label+(f.req?'':' (elhagyható)'),el)});
  const send=()=>{const miss=t.fields.filter(f=>f.req&&!(vals[f.k]||'').trim());if(miss.length){toast('Hiányzik: '+miss.map(f=>f.label).join(', '),'warn');(inputs[miss[0].k]||{}).focus&&inputs[miss[0].k].focus();return}
   const s=fill();const bg=document.querySelector('.x-modal-bg');if(bg)bg.remove();go('chat');setTimeout(()=>say(s),60)};
  upd();box.replaceChildren(h('div',{class:'t-form'},h('h3',{},t.title),...fields,h('div',{class:'t-note'},'Ez a mondat megy a chatbe:'),prev,
   t.note?h('div',{class:'t-note'},'ⓘ '+t.note):null,
   h('div',{class:'b-acts'},xBtn('Küldés',send),xBtn('Vissza',()=>{q.value='';list()},'ghost'))));
  const first=t.fields.find(f=>f.req&&!vals[f.k]);if(first)setTimeout(()=>inputs[first.k].focus(),50)};
 q.oninput=list;
 xModal(h('h3',{},agent?'Minták – '+agent.charAt(0).toUpperCase()+agent.slice(1):'Előre megírt feladatok'),agent?null:q,box);
 const t=id&&TPL.items.find(x=>x.id===id);if(t)form(t);else list()}
/* belépési pontok: chat (gyorsgombok mellé) és az ügynök-csempe */
(()=>{const _b=buildChat;buildChat=function(){_b.apply(this,arguments);const qk=$('quick');if(qk&&!qk.querySelector('.t-open'))qk.appendChild(h('button',{class:'qk t-open',onclick:()=>tplOpen()},'☰ Minták'))};
 if($('v-chat')&&$('quick'))buildChat()})();
const _xTileModal2=xTileModal;xTileModal=async function(a){await _xTileModal2(a);await tplLoad();const n=TPL.items.filter(t=>t.agent===a.id).length;
 const m=document.querySelector('.x-modal');if(m&&n)m.insertBefore(h('div',{style:'margin-top:10px'},xBtn('☰ '+n+' előre megírt feladat',()=>tplOpen(a.id),'ghost')),m.lastElementChild)};
/* ===== W11 Beszerzés (Hawkeye) ===== */
const BUY={d:null,tab:'orders',filt:'nyitott'};
(()=>{VIEWS.push(['buy','Beszerzés','buy']);const s=document.createElement('section');s.className='view';s.id='v-buy';$('v-agents').after(s);
 IC.buy=['M3 4h2l2.4 11.2a2 2 0 0 0 2 1.6h7.7a2 2 0 0 0 2-1.5L21 8H6.2','M10 21a1 1 0 1 0 0-2 1 1 0 0 0 0 2z','M17 21a1 1 0 1 0 0-2 1 1 0 0 0 0 2z'];
 const b=h('button',{class:'nb nsec',id:'nb-buy','aria-label':'Beszerzés',onclick:()=>go('buy')},ico('buy',21),h('span',{class:'tip'},'Beszerzés'));$('navs').insertBefore(b,$('nb-kb')||$('nb-more'))})();
async function buyLoad(){let d;try{d=await xapi('/api/procurement')}catch(e){d={err:e.message}}BUY.t=Date.now();const js=JSON.stringify(d);
 if(js===BUY.js&&$('v-buy').firstChild)return;BUY.js=js;BUY.d=d;if(view==='buy')buyRender()}
function buyTick(){if(!BUY.d||Date.now()-(BUY.t||0)>30000)buyLoad();else if(!$('v-buy').firstChild)buyRender()}
const fmtN=s=>Number(s||0).toLocaleString('hu-HU');
function buyRender(){const v=$('v-buy');if(!BUY.d){v.replaceChildren(h('div',{class:'x-card'},'Betöltés…'));return}
 const D=BUY.d;if(D.err){v.replaceChildren(h('div',{class:'x-card'},'Nem érhető el: '+D.err));return}
 const S=D.stats;const stat=(n,l,c,f)=>h('button',{class:'b-stat '+(c||''),onclick:()=>{BUY.tab='orders';BUY.filt=f;buyRender()},style:'text-align:left'},h('b',{},String(n)),h('span',{},l));
 const tabs=h('div',{class:'x-tabs'},...[['orders','Rendelések'],['inv','Számlák'+(BUY.invn?' ('+BUY.invn+')':'')],['sup','Beszállítók'],['rfq','Ajánlatkérések']].map(([k,l])=>h('button',{class:'x-tab'+(BUY.tab===k?' on':''),onclick:()=>{BUY.tab=k;buyRender()}},l)),
  h('span',{class:'x-sp'}),xBtn('☰ Minták',()=>tplOpen('hawkeye'),'ghost'));
 let body;
 if(BUY.tab==='orders'){const fl=[['nyitott','Nyitott'],['late','Késik'],['week','A héten'],['all','Mind']];
  const t=new Date().toISOString().slice(0,10);const wk=new Date();wk.setDate(wk.getDate()+(7-((wk.getDay()+6)%7))-1);const we=wk.toISOString().slice(0,10);
  const rows=D.orders.filter(o=>BUY.filt==='all'||(BUY.filt==='late'?o.late:BUY.filt==='week'?(['nyitott','visszaigazolva','részben beérkezett'].includes(o.status)&&o.due&&o.due>=t&&o.due<=we):['nyitott','visszaigazolva','részben beérkezett'].includes(o.status)));
  const chip=o=>h('span',{class:'x-chip '+(o.late?'error':o.status==='beérkezett'||o.status==='lezárva'?'ok':o.status==='visszaigazolva'?'':'limited')},o.late?('késik '+o.late_days+' n'):o.status);
  body=h('div',{class:'x-card'},h('div',{class:'x-tabs'},...fl.map(([k,l])=>h('button',{class:'x-tab'+(BUY.filt===k?' on':''),onclick:()=>{BUY.filt=k;buyRender()}},l))),
   rows.length?h('table',{class:'b-tbl'},h('thead',{},h('tr',{},...['Rendelés','Beszállító','Tétel','Érkezés','Összeg','Állapot'].map(x=>h('th',{class:x==='Összeg'?'bnum':''},x)))),
    h('tbody',{},...rows.map(o=>h('tr',{class:o.late?'late':'',onclick:()=>buyOrder(o)},h('td',{},h('b',{},o.number)),h('td',{},o.supplier),
     h('td',{class:'hide-m'},o.first+(o.items>1?' +'+(o.items-1):'')),h('td',{},o.due||'—'),h('td',{class:'bnum hide-m'},fmtN(o.total)+' '+o.currency),h('td',{},chip(o)))))):
    h('div',{class:'b-empty'},D.orders.length?'Ebben a szűrésben nincs rendelés.':'Még nincs rendelés. Töltsd be a saját Excel-listádat („töltsd be a rendeléseket: C:\\…\\lista.xlsx”), vagy rögzíts egyet a Mintákból.'))}
 else if(BUY.tab==='inv'){body=invBody()}
 else if(BUY.tab==='sup'){body=h('div',{class:'x-card'},D.suppliers.length?h('table',{class:'b-tbl'},h('thead',{},h('tr',{},...['Beszállító','E-mail','Nyelv','Pénznem','Szállítás'].map(x=>h('th',{},x)))),
   h('tbody',{},...D.suppliers.map(s=>h('tr',{onclick:()=>tplOpen('hawkeye','rfq',{suppliers:s.name,lang:s.lang==='en'?'angolul':'magyarul'})},h('td',{},h('b',{},s.name)),h('td',{class:'hide-m'},s.email||'—'),
    h('td',{},s.lang),h('td',{class:'hide-m'},s.currency),h('td',{},s.lead_days?s.lead_days+' mn':'—'))))):
   h('div',{class:'b-empty'},'Még nincs beszállító. Mondd: „új beszállító: Fém Kft., info@femkft.hu, 10 munkanap”.'))}
 else{body=h('div',{class:'x-card'},D.rfqs.length?h('table',{class:'b-tbl'},h('thead',{},h('tr',{},...['Szám','Tétel','Határidő','Ajánlat'].map(x=>h('th',{},x)))),
   h('tbody',{},...D.rfqs.map(r=>h('tr',{onclick:()=>{go('chat');setTimeout(()=>say('Hasonlítsd össze a beérkezett ajánlatokat erre: '+r.number),60)}},h('td',{},h('b',{},r.number)),h('td',{},r.item+(r.qty?' · '+r.qty:'')),
    h('td',{},r.due||'—'),h('td',{},h('span',{class:'x-chip '+(r.offers>1?'ok':'')},r.offers+' db')))))):
   h('div',{class:'b-empty'},'Még nincs ajánlatkérés. A Mintákból: „Ajánlatkérés több beszállítótól”.'))}
 v.replaceChildren(h('div',{class:'x-stack'},
  h('div',{class:'b-stats'},stat(S.open,'nyitott rendelés','', 'nyitott'),stat(S.late,'késik',S.late?'bad':'ok','late'),stat(S.coming,'a héten érkezik','','week'),
   stat(S.arrived,'megérkezett (7 nap)','ok','all'),h('div',{class:'b-stat'},h('b',{},fmtN(S.spend)+' Ft'),h('span',{},'új rendelések (7 nap, MNB-n)'))),
  h('div',{class:'b-acts'},xBtn('Ajánlatkérés',()=>tplOpen('hawkeye','rfq')),xBtn('Megrendelés',()=>tplOpen('hawkeye','po'),'ghost'),
   xBtn('Késés-levél',()=>tplOpen('hawkeye','delay'),'ghost'),xBtn('Heti státusz',()=>{go('chat');setTimeout(()=>say('Heti státusz a nyitott rendelésekről.'),60)},'ghost')),
  tabs,body))}
function buyOrder(o){xModal(h('h3',{},o.number+' · '+o.supplier),h('div',{class:'x-note'},(o.first||'')+(o.items>1?' és még '+(o.items-1)+' tétel':'')+' · '+fmtN(o.total)+' '+o.currency+' · érkezés: '+(o.due||'—')+' · '+o.status),
 h('div',{class:'b-acts',style:'margin-top:12px'},
  xBtn('Megérkezett',()=>{document.querySelector('.x-modal-bg').remove();go('chat');setTimeout(()=>say('a '+o.number+' megérkezett'),60)}),
  xBtn('Késés-levél',()=>tplOpen('hawkeye','delay',{order:o.number,days:String(o.late_days||'')}),'ghost'),
  xBtn('Visszaigazolás',()=>tplOpen('hawkeye','confirm',{order:o.number,supplier:o.supplier}),'ghost'),
  xBtn('Emlékeztető',()=>tplOpen('hawkeye','remind',{order:o.number,days:'2'}),'ghost'),
  xBtn('Szállítólevél',()=>tplOpen('hawkeye','shipdoc',{order:o.number}),'ghost')))}
RENDER.buy=buyTick;
'''
