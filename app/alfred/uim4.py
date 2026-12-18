"""M4 felület: Gépház → Önfejlesztés. Feladat Steve-nek → folt elkülönített másolatban → teljes tesztcsomag →
diff, tesztkimenet, kockázat → Alkalmazás (megerősítéssel) → Visszavonás. Csak itt hagyható jóvá; szöveg textContent-tel."""

M4_CSS = r'''
.m4-p{border:1px solid var(--line,var(--uni-85));border-radius:12px;padding:10px 12px;display:grid;gap:6px;margin-top:8px}
.m4-top{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}
.m4-pre{font:12px/1.4 ui-monospace,Consolas,monospace;white-space:pre;overflow:auto;max-height:260px;background:var(--chip,var(--pal-f4f4f5));border-radius:8px;padding:8px;margin:0}
.m4-pre .add{color:var(--ok,var(--pal-15803d))}.m4-pre .del{color:var(--bad,var(--pal-b91c1c))}
.m4-risk.alacsony{color:var(--ok,var(--pal-15803d))}.m4-risk.közepes{color:var(--warn,var(--pal-92400e))}.m4-risk.magas{color:var(--bad,var(--pal-b91c1c))}
.m4-in{width:100%;min-height:64px;box-sizing:border-box;border-radius:10px;border:1px solid var(--line,var(--uni-85));padding:8px;font:inherit}
'''

M4_JS = r'''
/* ===== M4: Gépház → Önfejlesztés ===== */
const M4={d:null,err:'',busy:false,open:{},task:''};
async function m4Load(){try{M4.d=await xapi('/api/selfdev')}catch(e){M4.d=null;M4.err=e.message}m4Card();
 if(M4.d&&M4.d.patches.some(p=>p.status==='tesztelés'||p.status==='készül'))setTimeout(()=>{if($('x-m4'))m4Load()},5000)}
async function m4Do(path,body){M4.busy=true;M4.err='';m4Card();try{const r=await xapi(path,body);if(r&&r.text)M4.err='';await m4Load();if(r&&r.text)alert(r.text)}catch(e){M4.err=e.message}M4.busy=false;m4Card()}
function m4Diff(t){const pre=h('pre',{class:'m4-pre'});for(const l of (t||'').split('\n')){const s=h('span',{class:l.startsWith('+')&&!l.startsWith('+++')?'add':(l.startsWith('-')&&!l.startsWith('---')?'del':'')},l+'\n');pre.append(s)}return pre}
function m4Patch(p){const r=p.risk||{};const o=M4.open[p.id];
 const kids=[h('div',{class:'m4-top'},h('b',{},'#'+p.id),h('span',{class:'m2-pill'+(p.status==='alkalmazva'?' on':(p.status==='elutasítva'?' off':''))},p.status),
   r.level?h('span',{class:'m4-risk '+r.level},'kockázat: '+r.level):null,h('span',{class:'dim'},(p.files||[]).join(', '))),
  h('div',{},p.task)];
 if(p.error)kids.push(h('div',{class:'m1-err'},p.error));
 if(r.reasons)kids.push(h('div',{class:'m2-tools'},'Kockázat: '+r.reasons.join(' · ')+(r.added!=null?' · +'+r.added+' / −'+r.removed+' sor':'')));
 if(o){kids.push(h('div',{class:'m2-tools'},'Változás (diff):'),m4Diff(p.diff),h('div',{class:'m2-tools'},'Tesztkimenet (a másolatban):'),h('pre',{class:'m4-pre'},p.tests||'(még fut…)'))}
 const acts=[xBtn(o?'Részletek elrejtése':'Diff és tesztek',()=>{M4.open[p.id]=!o;m4Card()},'ghost')];
 if(p.status==='jóváhagyásra vár'){acts.unshift(xBtn(M4.busy?'…':'Alkalmazás…',()=>{const v=prompt('A folt a program fájljait módosítja (előtte visszaállítási pont készül). Megerősítés: írd be: ALKALMAZ');if(v==='ALKALMAZ')m4Do('/api/selfdev/apply',{id:p.id,sha:p.patch_sha,confirm:'ALKALMAZ'})}));
  acts.push(xBtn('Elvetem',()=>m4Do('/api/selfdev/reject',{id:p.id}),'ghost'))}
 if(p.status==='alkalmazva')acts.unshift(xBtn('Visszavonás',()=>{if(confirm('Visszaállítod a fájlokat az alkalmazás előtti állapotra?'))m4Do('/api/selfdev/undo',{id:p.id})}));
 kids.push(h('div',{class:'x-acts'},...acts));return h('div',{class:'m4-p',id:'m4-p'+p.id},...kids)}
function m4Card(){const v=$('v-settings');const st=v&&v.querySelector('.x-stack');if(!st)return;const old=st.querySelector('#x-m4');const D=M4.d;
 const ta=h('textarea',{class:'m4-in',placeholder:'Mit javítson Steve? (pl. a heti beszámolóban legyen a teendők száma is)','aria-label':'Feladat Steve-nek'});ta.value=M4.task;ta.oninput=()=>{M4.task=ta.value};
 const c=h('div',{class:'x-card',id:'x-m4'},h('h3',{},'Önfejlesztés'),
  h('div',{class:'x-note'},'Steve a program másolatában készít foltot, ott lefut a teljes tesztcsomag. Csak zöld folt kerülhet ide jóváhagyásra; alkalmazás előtt visszaállítási pont készül, egy kattintással visszavonható. Hangból és Telegramról nem hagyható jóvá.'),
  D?h('div',{class:'m2-tools'},'Védett fájlok (soha nem módosítja): '+D.protected.map(x=>x.replace('alfred/','')).join(', ')):null,
  ta,h('div',{class:'x-acts'},xBtn(M4.busy?'…':'Folt készítése',()=>{if(M4.task.trim().length>4)m4Do('/api/selfdev/propose',{task:M4.task}).then(()=>{if(!M4.err)M4.task=''})})),
  M4.err?h('div',{class:'m1-err',role:'alert'},M4.err):null,
  ...(D?(D.patches.length?D.patches.map(m4Patch):[h('div',{class:'x-note'},'Még nincs folt.')]):[h('div',{class:'x-note'},'Betöltés…')]));
 if(old)old.replaceWith(c);else st.append(c)}
(()=>{const _xs=xSettings;xSettings=function(f){_xs(f);if(!M4.d)m4Load();else m4Card()};RENDER.settings=xSettings})();
'''
