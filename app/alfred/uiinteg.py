"""Gépház → Integrációk kártya (W5.9–10): beállítás az alkalmazáson belül. A titokmezők csak írhatók (a meglévő érték
soha nem jön vissza a böngészőbe); a külső szövegek textContent-tel (h()); innerHTML nincs."""

INTEG_CSS = r'''
.x-ig{border-top:1px solid var(--line);padding:12px 0}
.x-ig:first-of-type{border-top:0}
.x-ig .hd{display:flex;align-items:center;gap:10px;cursor:pointer}
.x-ig .hd b{flex:1;font-weight:600}
.x-ig .bd{margin-top:10px;display:grid;gap:8px}
.x-ig label{font-size:12.5px;color:var(--dim)}
.x-ig input,.x-ig select,.x-ig textarea{width:100%;min-height:42px;border-radius:10px;border:1px solid var(--line);background:var(--soft);color:var(--ink);padding:8px 11px;font-size:14.5px}
.x-ig textarea{min-height:70px;font-family:inherit}
.x-ig .help{font-size:12.5px;color:var(--dim);line-height:1.45}
.x-ig .acts{display:flex;gap:8px;flex-wrap:wrap;margin-top:4px}
.x-ig .res{font-size:13px;padding:8px 10px;border-radius:10px;background:var(--soft)}
.x-ig .res.ok{color:var(--ok)}.x-ig .res.bad{color:var(--crit-ink)}
'''

INTEG_JS = r'''
/* ===== Gépház → Integrációk (W5.9–10) ===== */
const IG_HELP={
 mail:'Gmail: Google-fiók → Biztonság → Kétlépcsős azonosítás → Alkalmazásjelszavak (16 betű). iCloud: appleid.apple.com → Alkalmazásspecifikus jelszavak. A jelszó csak a gépen, titkosítva tárolódik. Küldés mindig jóváhagyással.',
 ical:'Csak olvasás. Google Naptár: Beállítások → a naptár neve → „Titkos cím iCal-formátumban”. Outlook: Naptár → Beállítások → Megosztott naptárak → Naptár közzététele → ICS-link. Több link: soronként egy. A link titok: aki ismeri, látja a naptárat.',
 caldav:'iCloud: cím https://caldav.icloud.com/, felhasználó az Apple ID, jelszó alkalmazásspecifikus jelszó. Nextcloud: https://SAJÁT-SZERVER/remote.php/dav/. Elég a kiszolgáló címe: a naptárat az Alfréd megkeresi. Új esemény csak jóváhagyással.',
 todoist:'Todoist → Beállítások → Integrációk → Fejlesztő → API-token. Projekt-azonosító (opcionális): ide kerülnek az új feladatok.',
 trello:'Kulcs és token: trello.com/power-ups/admin → új Power-Up → API-kulcs, majd a „Token” link. Tábla-azonosító: a tábla címéből (trello.com/b/AZONOSÍTÓ). Lista-azonosító (új kártyákhoz): a kártya JSON-jából (idList).',
 brave:'Webkeresés a Kutatás oldalhoz. Kulcs: api-dashboard.search.brave.com → API Keys (az ingyenes csomag is elég). A kulcs csak ezen a gépen, titkosítva tárolódik; keresés csak lépésenkénti jóváhagyással megy ki, pénzügyi és beszállítói adat soha.'};
const IG_FIELDS={mail:[['provider','Szolgáltató','select'],['address','E-mail-cím'],['imap','IMAP (kiszolgáló:port)'],['smtp','SMTP (kiszolgáló:port)']],
 ical:[],caldav:[['url','CalDAV-cím'],['user','Felhasználó']],todoist:[['project','Projekt-azonosító (opcionális)']],trello:[['board','Tábla-azonosító'],['list','Lista-azonosító (új kártyákhoz)']],brave:[]};
const IG_SECRETS={'mail.password':'Alkalmazásjelszó','ical.urls':'iCal-link(ek)','caldav.password':'Alkalmazásjelszó','todoist.token':'API-token','trello.key':'API-kulcs','trello.token':'Token','brave.key':'API-kulcs'};
async function xLoadInteg(){try{EX.integ=await xapi('/api/integrations')}catch(e){EX.integ={err:e.message}}if(view==='settings')xSettings(true)}
function xIntegCard(){const I=EX.integ;if(I===undefined){EX.integ=null;xLoadInteg()}
 if(!I)return h('div',{class:'x-card'},h('h3',{},'Integrációk'),h('div',{class:'x-note'},'Betöltés…'));
 if(I.err)return h('div',{class:'x-card'},h('h3',{},'Integrációk'),h('div',{class:'x-note'},'Nem érhető el: '+I.err));
 EX.igOpen=EX.igOpen||{};
 const rows=I.status.map(s=>{const open=!!EX.igOpen[s.adapter],res=h('div',{class:'res',hidden:true});
  const chip=h('span',{class:'x-chip '+(s.enabled?(s.last_ok||!s.last_status?'ok':'warn'):'')},s.enabled?'BE':'ki');
  const head=h('div',{class:'hd',onclick:()=>{EX.igOpen[s.adapter]=!open;xSettings(true)}},h('b',{},s.label),
   s.count?h('span',{class:'x-note'},s.count+' elem'):null,chip,h('span',{},open?'▾':'▸'));
  if(!open)return h('div',{class:'x-ig'},head,s.last_status?h('div',{class:'x-note'},(s.last_ok?'✓ ':'✗ ')+s.last_status):null);
  const inputs={},sec={};
  const fields=(IG_FIELDS[s.adapter]||[]).map(([k,l,t])=>{let el;
   if(t==='select'){el=h('select',{},Object.entries(I.presets).map(([v,p])=>h('option',{value:v,selected:(s.config[k]||'gmail')===v},p.label)));
    el.onchange=()=>{const p=I.presets[el.value];if(p&&p.imap){inputs.imap.value=p.imap;inputs.smtp.value=p.smtp}}}
   else el=h('input',{value:s.config[k]||((k==='imap'||k==='smtp')&&s.adapter==='mail'?(I.presets[s.config.provider||'gmail']||{})[k]||'':''),autocomplete:'off',spellcheck:'false',autocapitalize:'off'});
   inputs[k]=el;return h('div',{},h('label',{},l),el)});
  const secrets=Object.keys(s.secrets).map(n=>{const el=n==='ical.urls'?h('textarea',{placeholder:s.secrets[n]?'megadva – új érték felülírja':'https://…'}):
   h('input',{type:'password',autocomplete:'new-password',placeholder:s.secrets[n]?'•••••• megadva – új érték felülírja':''});sec[n]=el;
   return h('div',{},h('label',{},IG_SECRETS[n]||n),el)});
  const show=(ok,t)=>{res.hidden=false;res.className='res '+(ok?'ok':'bad');res.textContent=(ok?'✓ ':'✗ ')+t};
  const collect=en=>({adapter:s.adapter,enabled:en,config:Object.fromEntries(Object.entries(inputs).map(([k,e])=>[k,e.value])),
   secrets:Object.fromEntries(Object.entries(sec).filter(([k,e])=>e.value.trim()).map(([k,e])=>[k,e.value]))});
  const act=async(path,body,msg)=>{try{const r=await xapi(path,body);if(r.text!==undefined)show(r.ok!==false,r.text);else show(true,msg);
   setTimeout(()=>{EX.integ=undefined;xSettings(true)},r.ok===false?4000:1500)}catch(e){show(false,e.status===409?'Csak olvasás mód: tiltott':e.message)}};
  return h('div',{class:'x-ig'},head,h('div',{class:'bd'},
   h('div',{class:'help'},IG_HELP[s.adapter]||''),s.adapter==='mail'?h('div',{class:'help'},I.outlook):null,
   fields,secrets,
   h('div',{class:'acts'},xBtn(s.enabled?'Mentés':'Mentés és bekapcsolás',()=>act('/api/integrations/save',collect(true),'Mentve.')),
    s.enabled?xBtn('Kapcsolat tesztelése',()=>act('/api/integrations/test',{adapter:s.adapter}),'ghost'):null,
    s.enabled&&s.adapter!=='mail'&&s.adapter!=='brave'?xBtn('Szinkron most',()=>act('/api/integrations/sync',{adapter:s.adapter}),'ghost'):null,
    s.enabled?xBtn('Kikapcsolás',()=>act('/api/integrations/save',Object.assign(collect(false),{secrets:{}}),'Kikapcsolva.'),'ghost'):null,
    (s.enabled||Object.values(s.secrets).some(Boolean))?xBtn('Eltávolítás',()=>{if(confirm('Eltávolítod? A megadott jelszó/token és a letöltött adatok törlődnek a gépről (a szolgáltatásban semmi nem változik).'))act('/api/integrations/remove',{adapter:s.adapter,confirm:true},'Eltávolítva.')},'ghost'):null),
   res,s.last_status?h('div',{class:'x-note'},'Utoljára: '+(s.last_sync||'').replace('T',' ').slice(0,16)+' – '+s.last_status):null))});
 const q=(I.queue||[]).filter(x=>x.status!=='done');
 return h('div',{class:'x-card'},h('h3',{},'Integrációk'),h('div',{class:'x-note'},'Levél, naptár és feladatkezelő bekötése. A jelszavak csak ezen a gépen, titkosítva (DPAPI) tárolódnak. Külső írás (küldés, új esemény, új feladat) mindig jóváhagyással; a szinkron 15 percenként.'),
  rows,q.length?h('div',{class:'x-note'},'Várakozó külső műveletek: '+q.length+' (a következő szinkronnál újrapróbálom)'):null)}
'''
