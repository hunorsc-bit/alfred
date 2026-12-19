"""M3 felület: Gépház → Tanulás. Heti mérés (valós kérésnaplóból), javaslat-rangsor (gyakoriság × hatás)
elfogad / elvet / visszamér gombokkal, a javaslat teljes naplója, tanult szabályok ki/be. Szöveg textContent-tel (h())."""

M3_CSS = r'''
.m3-tbl{width:100%;border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums}
.m3-tbl th,.m3-tbl td{text-align:right;padding:4px 6px;border-bottom:1px solid var(--line)}.m3-tbl th:first-child,.m3-tbl td:first-child{text-align:left}
.m3-wrap{overflow-x:auto}
.m3-s{border:1px solid var(--line,var(--uni-85));border-radius:12px;padding:10px 12px;display:grid;gap:6px;margin-top:8px}
.m3-s .m3-top{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}.m3-score{font-weight:700}
.m3-trail{font-size:12px;color:var(--dim);display:grid;gap:2px;padding-left:4px;border-left:2px solid var(--line,var(--uni-85))}
.m3-kpi{display:flex;gap:16px;flex-wrap:wrap;font-size:13px}.m3-kpi b{font-size:18px;display:block}
'''

M3_JS = r'''
/* ===== M3: Gépház → Tanulás ===== */
const M3={d:null,err:'',busy:false,trail:{}};
async function m3Load(){try{M3.d=await xapi('/api/learning')}catch(e){M3.d=null;M3.err=e.message}m3Card()}
async function m3Do(path,body){M3.busy=true;M3.err='';m3Card();try{await xapi(path,body);await m3Load()}catch(e){M3.err=e.message}M3.busy=false;m3Card()}
async function m3Trail(id){if(M3.trail[id]){delete M3.trail[id];return m3Card()}try{M3.trail[id]=(await xapi('/api/learning?trail='+id)).trail}catch(e){M3.err=e.message}m3Card()}
function m3Pct(m){return !m||m.pct==null?'—':m.pct+'% ('+m.ok+'/'+m.n+')'}
function m3Sug(s){const kids=[h('div',{class:'m3-top'},h('span',{class:'m3-score'},String(s.score)),h('span',{class:'dim'},s.freq+'× · hatás '+s.impact+' · '+s.label),h('span',{class:'m2-pill'+(s.status==='javasolt'?'':' on')},s.status)),
  h('div',{},s.title)];
 if(s.baseline&&s.baseline.n!=null)kids.push(h('div',{class:'m2-tools'},'Előtte: '+m3Pct(s.baseline)+(s.result&&s.result.after?' · utána: '+m3Pct(s.result.after)+' → '+s.result.verdict:'')));
 const acts=[];if(s.status==='javasolt'){acts.push(xBtn(M3.busy?'…':'Elfogadom',()=>m3Do('/api/learning/accept',{id:s.id})),xBtn('Elvetem',()=>m3Do('/api/learning/dismiss',{id:s.id}),'ghost'))}
 else if(s.status!=='elvetve')acts.push(xBtn('Visszamérés',()=>m3Do('/api/learning/measure',{id:s.id}),'ghost'));
 acts.push(xBtn(M3.trail[s.id]?'Napló elrejtése':'Napló',()=>m3Trail(s.id),'ghost'));kids.push(h('div',{class:'x-acts'},...acts));
 if(M3.trail[s.id])kids.push(h('div',{class:'m3-trail'},...M3.trail[s.id].map(e=>h('div',{},e.ts.replace('T',' ').slice(0,16)+' · '+e.what+(e.detail&&e.detail.verdict?' – '+e.detail.verdict:'')))));
 return h('div',{class:'m3-s',id:'m3-s'+s.id},...kids)}
function m3Card(){const v=$('v-settings');const st=v&&v.querySelector('.x-stack');if(!st)return;const old=st.querySelector('#x-m3');const D=M3.d;
 const body=[];
 if(D){const t=D.this||{},p=D.prev||{};
  body.push(h('div',{class:'m3-kpi'},h('div',{},h('b',{},t.hit_pct==null?'—':t.hit_pct+'%'),'útválasztás-találat a héten'),h('div',{},h('b',{},String(t.corrections||0)),'javítás a héten'),h('div',{},h('b',{},String(D.rules)),'tanult szabály')));
  if(!D.has_data)body.push(h('div',{class:'x-note'},'Még nincs mért kérés – a számok a használatból gyűlnek (nincs kitalált adat).'));
  else body.push(h('div',{class:'m3-wrap',tabindex:'0',role:'region','aria-label':'Heti mérés táblázata'},h('table',{class:'m3-tbl'},h('thead',{},h('tr',{},...['Hét','Kérés','Találat','Csevegés','Hiba','Javítás'].map(x=>h('th',{},x)))),
   h('tbody',{},...D.weeks.slice().reverse().filter(w=>w.requests).map(w=>h('tr',{},h('td',{},w.week),h('td',{},String(w.requests)),h('td',{},w.hit_pct==null?'—':w.hit_pct+'%'),h('td',{},String(w.missed)),h('td',{},String(w.errors)),h('td',{},String(w.corrections))))))));
  body.push(h('div',{class:'x-acts'},xBtn(M3.busy?'…':'Javaslatok frissítése',()=>m3Do('/api/learning/scan',{}),'ghost')));
  body.push(...(D.suggestions.length?D.suggestions.map(m3Sug):[h('div',{class:'x-note'},'Nincs javaslat. Ismétlődő átfogalmazásból, hibából vagy kézi kérésből születik.')]));
  if(D.rule_list.length)body.push(h('div',{class:'m2-tools'},'Tanult szabályok:'),...D.rule_list.map(r=>h('label',{class:'m2-perm'},(()=>{const c=h('input',{type:'checkbox'});c.checked=!!r.active;c.onchange=()=>m3Do('/api/learning/rule',{phrase:r.phrase,on:c.checked});return c})(),h('span',{},'„'+r.phrase+'” → „'+r.target+'” · '+r.used+'×'))))}
 else body.push(h('div',{class:'x-note'},'Betöltés…'));
 const c=h('div',{class:'x-card',id:'x-m3'},h('h3',{},'Tanulás'),h('div',{class:'x-note'},'A kérésnaplóból, helyben: mennyi kérés talált célba, hányszor kellett javítanod, és mit javasol Alfréd (gyakoriság × hatás). Elfogadás után visszamérhető, hogy javított-e.'),
  M3.err?h('div',{class:'m1-err',role:'alert'},M3.err):null,...body);
 if(old)old.replaceWith(c);else st.append(c)}
(()=>{const _xs=xSettings;xSettings=function(f){_xs(f);if(!M3.d)m3Load();else m3Card()};RENDER.settings=xSettings})();
'''
