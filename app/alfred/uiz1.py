"""Z1 felület: a 10.0 KÉSZ-kritérium kártyája a Gépházban – a négy feltétel valós állapota és a TESZTKARTYA pontjainak
jelölése (Működik / Hibás / Nem próbáltam). Szöveg textContent-tel (h()); a jelölés POST, olvasás módban 409."""

Z1_CSS = r'''
.z1-crit{display:grid;gap:6px;margin:8px 0}.z1-row{display:flex;gap:8px;align-items:baseline;font-size:14px}
.z1-row b{flex:none;width:18px}.z1-row span{flex:1 1 0;min-width:0}.z1-row small{color:var(--dim);display:block}
.z1-ok{color:var(--ok)}.z1-todo{color:var(--dim);font-size:12px;display:block}.z1-no{color:var(--dim)}.z1-bad{color:var(--crit-ink)}
.z1-sec{border-top:1px solid var(--line);padding:6px 0}.z1-sec>summary{cursor:pointer;font-size:14px;font-weight:600;padding:6px 0;min-height:32px}
.z1-it{display:grid;grid-template-columns:1fr auto;gap:8px;align-items:center;padding:6px 0;font-size:13px;line-height:1.4}
.z1-it p{margin:0;min-width:0}.z1-seg{display:flex;gap:4px;flex-wrap:wrap;justify-content:flex-end}
.z1-seg button{font:inherit;font-size:12px;padding:6px 10px;border-radius:8px;border:1px solid var(--line);background:var(--surf);color:var(--ink);cursor:pointer;min-height:32px}
.z1-seg button[aria-pressed="true"]{font-weight:700;border-width:2px}
.z1-seg button[aria-pressed="true"].s-ok{border-color:var(--ok);color:var(--ok)}
.z1-seg button[aria-pressed="true"].s-hiba{border-color:var(--crit-ink);color:var(--crit-ink)}
.z1-seg button[aria-pressed="true"].s-nem{border-color:var(--dim)}
@media (max-width:600px){.z1-it{grid-template-columns:1fr}.z1-seg{justify-content:flex-start}}
@media (pointer:coarse){.z1-seg button,.z1-sec>summary{min-height:44px}}
'''

Z1_JS = r'''
/* ===== Z1: 10.0 KÉSZ-kritérium a Gépházban ===== */
const Z1={d:undefined,open:{},busy:false,err:''};
async function z1Load(){try{Z1.d=await xapi('/api/ready10');Z1.err=''}catch(e){Z1.d=null;Z1.err=e.message}z1Card()}
async function z1Mark(id,s){if(Z1.busy)return;Z1.busy=true;try{Z1.d=await xapi('/api/ready10/mark',{id:id,state:s});Z1.err=''}catch(e){Z1.err=e.message}Z1.busy=false;z1Card()}
function z1Card(){const v=$('v-settings');const st=v&&v.querySelector('.x-stack');if(!st)return;const old=st.querySelector('#x-z1');const D=Z1.d;
 const lbl={ok:'Működik',hiba:'Hibás',nem:'Nem próbáltam'};
 let body;
 if(D===undefined)body=[h('div',{class:'x-note'},'Betöltés…')];
 else if(!D)body=[h('div',{class:'x-note'},'Nem sikerült betölteni: '+Z1.err),h('div',{class:'x-acts'},xBtn('Újra',z1Load,'ghost'))];
 else{
  const crit=h('div',{class:'z1-crit'},...D.criteria.map(c=>h('div',{class:'z1-row'},h('b',{class:c.done?'z1-ok':'z1-no','aria-hidden':'true'},c.done?'✓':'·'),
   h('span',{},(c.done?'Teljesül: ':'Még nem: ')+c.name,h('small',{},c.text)))));
  const secs=D.card.sections.map(s=>{const det=h('details',{class:'z1-sec'},h('summary',{},s.code+'. '+s.title+' – '+s.ok+'/'+s.total+' működik'),
   ...s.items.map(it=>h('div',{class:'z1-it'},h('p',{},it.text),
    h('div',{class:'z1-seg',role:'group','aria-label':'Eredmény'},...['ok','hiba','nem'].map(k=>h('button',{type:'button',class:'s-'+k,'aria-pressed':String(it.state===k),
     onclick:()=>z1Mark(it.id,it.state===k?'torol':k)},lbl[k]))))));
   if(Z1.open[s.code])det.open=true;det.addEventListener('toggle',()=>{Z1.open[s.code]=det.open});return det});
  body=[h('div',{class:'x-note'},D.ready?'Minden feltétel teljesül – a 10.0 kiadható.':D.done+'/'+D.total+' feltétel teljesül. A célgépen igazolt pontot itt jelöld: a jelölés ezen a gépen marad.'),
   crit,Z1.err?h('div',{class:'x-note z1-bad',role:'alert'},Z1.err):null,
   h('h4',{style:'margin:10px 0 4px;font-size:14px'},(D.card.title||'TESZTKARTYA')+' – '+D.card.ok+'/'+D.card.total+' pont működik'+(D.card.bad?', '+D.card.bad+' hibás':'')),
   ...(D.card.sections.length?secs:[h('div',{class:'x-note'},'Nincs TESZTKARTYA a program mappájában.')])];
 }
 const c=h('div',{class:'x-card',id:'x-z1'},h('h3',{},'10.0 KÉSZ-kritérium'+(D?' – '+D.done+'/'+D.total:'')),...body);
 old?old.replaceWith(c):st.insertBefore(c,st.children[0]||null)}
/* ===== Üzembe helyezési lista ===== */
const DP={d:undefined,err:''};
async function dpLoad(){try{DP.d=await xapi('/api/deploy');DP.err=''}catch(e){DP.d=null;DP.err=e.message}dpCard()}
function dpCard(){const v=$('v-settings');const st=v&&v.querySelector('.x-stack');if(!st)return;const old=st.querySelector('#x-dp');const D=DP.d;
 let body;
 if(D===undefined)body=[h('div',{class:'x-note'},'Betöltés…')];
 else if(!D)body=[h('div',{class:'x-note'},'Nem sikerült betölteni: '+DP.err),h('div',{class:'x-acts'},xBtn('Újra',dpLoad,'ghost'))];
 else body=[h('div',{class:'x-note'},(D.ready?'Az alap kész. ':'Az alaphoz még hiányzik: '+(D.needed_total-D.needed_ok)+' lépés. ')+'Ami „nincs beállítva”, az csak az adott ügynökhöz kell.'),
  h('div',{class:'z1-crit'},...D.rows.map(r=>h('div',{class:'z1-row'},h('b',{class:r.ok?'z1-ok':(r.needed?'z1-bad':'z1-no'),'aria-hidden':'true'},r.ok?'✓':(r.needed?'✗':'·')),
   h('span',{},r.name+' – '+r.state+(r.detail?' ('+r.detail+')':''),r.todo?h('small',{class:'z1-todo'},r.todo):null)))),
  h('div',{class:'x-acts'},xBtn('Frissítés',dpLoad,'ghost'))];
 const c=h('div',{class:'x-card',id:'x-dp'},h('h3',{},'Üzembe helyezés'+(D?' – alap '+D.needed_ok+'/'+D.needed_total+', összesen '+D.ok+'/'+D.total:'')),...body);
 if(old){old.replaceWith(c);return}const z=st.querySelector('#x-z1');z?z.after(c):st.insertBefore(c,st.children[0]||null)}
(()=>{const _xs=xSettings;xSettings=function(f){_xs(f);if(Z1.d===undefined&&!Z1.busy){Z1.busy=true;z1Load().finally(()=>{Z1.busy=false})}z1Card();
 if(DP.d===undefined&&!DP.busy){DP.busy=true;dpLoad().finally(()=>{DP.busy=false})}dpCard()};RENDER.settings=xSettings})();
'''
