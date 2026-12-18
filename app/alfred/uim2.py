"""M2.5 felület: Gépház → Modulok. Telepítés (jogosultságok egyenkénti jóváhagyásával), ki/be, eltávolítás –
az adat törlése külön megerősítéssel. Szöveg textContent-tel (h()); natív gombok (kontrollerrel is fókuszálhatók)."""

M2_CSS = r'''
.m2-mod{border:1px solid var(--line,var(--uni-85));border-radius:12px;padding:12px;display:grid;gap:6px;margin-top:8px}
.m2-top{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}.m2-top b{font-size:15px}.m2-top .dim{font-size:12px}
.m2-pill{font-size:11px;border-radius:999px;padding:2px 8px;background:var(--chip,var(--pal-eeeeff))}.m2-pill.on{background:var(--ok-bg,var(--pal-dcfce7));color:var(--ok,var(--pal-15803d))}.m2-pill.off{background:var(--warn-bg,var(--pal-fef3c7));color:var(--warn,var(--pal-92400e))}
.m2-perm{display:flex;gap:8px;align-items:center;font-size:13px;min-height:32px}.m2-perm input{width:20px;height:20px}
.m2-tools{font-size:12px;color:var(--ink2,var(--pal-555555));word-break:break-word}
'''

M2_JS = r'''
/* ===== M2.5: Gépház → Modulok ===== */
const M2={d:null,open:null,busy:false,err:''};
async function m2Load(){try{M2.d=await xapi('/api/modules')}catch(e){M2.d={modules:[],problems:[e.message]}}m2Card()}
async function m2Do(path,body){M2.busy=true;M2.err='';m2Card();try{await xapi(path,body);await m2Load()}catch(e){M2.err=e.message}M2.busy=false;m2Card()}
function m2Mod(m){if(m.error)return h('div',{class:'m2-mod'},h('b',{},m.name),h('div',{class:'m1-err'},m.error));
 const st=m.installed?(m.enabled?['on','bekapcsolva']:['off','kikapcsolva']):['','nincs telepítve'];
 const kids=[h('div',{class:'m2-top'},h('b',{},m.title),h('span',{class:'dim'},'v'+m.version+' · gazda: '+m.host_name),h('span',{class:'m2-pill '+st[0]},st[1])),
  h('div',{class:'x-note'},m.description),h('div',{class:'m2-tools'},'Eszközök ('+m.tools.length+'): '+m.tools.join(', ')),
  m.tables.length?h('div',{class:'m2-tools'},'Táblák: '+m.tables.join(', ')):null];
 if(!m.installed){const chk=m.permissions.map(p=>{const c=h('input',{type:'checkbox',id:'m2p-'+m.name+'-'+p.id});return [p,c]});
  kids.push(h('div',{},h('div',{class:'x-note'},'Jogosultságok – egyenként hagyd jóvá:'),...chk.map(([p,c])=>h('label',{class:'m2-perm',for:c.id},c,h('span',{},p.label+' ('+p.id+')')))),
   h('div',{class:'x-acts'},xBtn(M2.busy?'…':'Telepítés',()=>m2Do('/api/modules/install',{name:m.name,approve:chk.filter(([p,c])=>c.checked).map(([p])=>p.id)}))))}
 else{const acts=[xBtn(m.enabled?'Kikapcsolás':'Bekapcsolás',()=>m2Do('/api/modules/enable',{name:m.name,on:!m.enabled}),'ghost'),
   xBtn('Eltávolítás',()=>{if(confirm('Eltávolítod a(z) '+m.title+' modult? Az eszközei és a csempéje eltűnnek; az adatai MEGMARADNAK.'))m2Do('/api/modules/uninstall',{name:m.name})},'ghost')];
  if(m.tables.length)acts.push(xBtn('Eltávolítás adatokkal…',()=>{const v=prompt('Az adatok ('+m.tables.join(', ')+') is törlődnek (előtte mentés készül). Megerősítés: írd be: TÖRLÉS');
   if(v==='TÖRLÉS')m2Do('/api/modules/uninstall',{name:m.name,delete_data:true,confirm:'TÖRLÉS'})},'ghost'));
  kids.push(h('div',{class:'m2-tools'},'Jóváhagyott jogosultságok: '+(m.granted.join(', ')||'—')),h('div',{class:'x-acts'},...acts))}
 return h('div',{class:'m2-mod',id:'m2-'+m.name},...kids)}
function m2Card(){const v=$('v-settings');const st=v&&v.querySelector('.x-stack');if(!st)return;const old=st.querySelector('#x-m2');const D=M2.d;
 const c=h('div',{class:'x-card',id:'x-m2'},h('h3',{},'Modulok'),
  h('div',{class:'x-note'},'Üzleti modulok: eszközök, csempe és saját táblák egy csomagban. A mag nélkülük is fut. Telepítés előtt sha256- és jogosultság-ellenőrzés; ügynökönként legfeljebb 15 eszköz.'),
  M2.err?h('div',{class:'m1-err',role:'alert'},M2.err):null,
  ...(D?((D.problems||[]).map(p=>h('div',{class:'m1-err'},p))):[]),
  ...(D?D.modules.map(m2Mod):[h('div',{class:'x-note'},'Betöltés…')]));
 if(old){const f=document.activeElement&&old.contains(document.activeElement)?document.activeElement.textContent:null;old.replaceWith(c);
  if(f){const b=[...c.querySelectorAll('button')].find(x=>x.textContent===f);if(b)b.focus()}}else st.append(c)}
(()=>{const _xs=xSettings;xSettings=function(f){_xs(f);if(!M2.d)m2Load();else m2Card()};RENDER.settings=xSettings})();
'''
