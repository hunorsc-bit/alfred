"""5.0 felület: Gépház → „Frissítés és mentés” kártya. Távfrissítés (repó, olvasó token, keresés, várakozó csomag, TELEPÍTÉS
megerősítéssel), pendrive-mentés (jelszó, mentés megerősítéssel). Minden külső szöveg (kiadási jegyzet) textContent-tel (h());
innerHTML nincs; a token és a jelszó soha nem jön vissza a felületre."""

W14_CSS = r'''
.w14 .row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;border-top:1px solid var(--line);padding:10px 0}
.w14 .row:first-of-type{border-top:0}
.w14 .grow{flex:1;min-width:180px}
.w14 .meta{font-size:12.5px;color:var(--dim);line-height:1.45;word-break:break-word}
.w14 input{min-height:40px;border-radius:10px;border:1px solid var(--line);background:var(--soft);color:var(--ink);padding:6px 10px;font-size:14px;flex:1;min-width:160px;max-width:100%}
.w14 h4{margin:14px 0 4px;font-size:13px;letter-spacing:.04em;text-transform:uppercase;color:var(--dim)}
.w14 .res{font-size:13px;padding:8px 10px;border-radius:10px;background:var(--soft);margin-top:6px}
.w14 .pend{border:1px solid var(--line);border-radius:12px;padding:10px 12px;margin-top:6px}
.w14 .pend b{font-size:15px}
.w14 .notes{white-space:pre-wrap;font-size:12.5px;color:var(--dim);max-height:180px;overflow:auto;margin-top:6px}
.w14 .ok{color:#16a34a}.w14 .bad{color:#dc2626}
@media(max-width:820px){.w14 .row{align-items:flex-start}.w14 .grow{flex-basis:100%}}
'''

W14_JS = r'''
/* ===== Gépház → Frissítés és mentés (5.0) ===== */
async function xLoadUpd(){try{EX.upd=await xapi('/api/update')}catch(e){EX.upd={err:e.message}}if(view==='settings')xSettings(true)}
function xUpdCard(){const U=EX.upd;if(U===undefined){EX.upd=null;xLoadUpd()}
 const title='Frissítés és mentés';
 if(!U)return h('div',{class:'x-card w14'},h('h3',{},title),h('div',{class:'x-note'},'Betöltés…'));
 if(U.err||!U.available)return h('div',{class:'x-card w14'},h('h3',{},title),h('div',{class:'x-note'},'Nem érhető el'+(U.err?': '+U.err:'.')));
 const res=h('div',{class:'res',hidden:true});
 const show=t=>{res.hidden=false;res.textContent=t};
 const act=async(path,body,reload=true)=>{try{const r=await xapi(path,body);show(r.text||'Kész.');if(reload)setTimeout(()=>{EX.upd=undefined;xSettings(true)},1500)}
  catch(e){show(e.status===409?'Csak olvasás mód: a módosítás tiltott.':'Nem sikerült: '+e.message)}};
 const repo=h('input',{type:'text',value:U.repo||'',placeholder:'tulajdonos/repó','aria-label':'GitHub-repó',autocomplete:'off'});
 const tok=h('input',{type:'password',placeholder:U.has_token?'beállítva – új token megadása':'olvasó token (Contents: Read-only)','aria-label':'GitHub-token',autocomplete:'off'});
 const p=U.pending;
 let pend=h('div',{class:'x-note'},U.root?'Nincs várakozó frissítés.':'A program nem a C:\\Alfred\\aktualis szerkezetben fut: távfrissítés itt nem lehetséges.');
 if(p){const t=p.tests;
  pend=h('div',{class:'pend'},h('b',{},p.version+' vár telepítésre'),
   h('div',{class:'meta'},'Letöltve: '+String(p.downloaded||'').replace('T',' ').slice(0,16)+' · sha256: '+String(p.sha256||'').slice(0,16)+'… · '+Math.round((p.size||0)/1048576)+' MB'),
   h('div',{class:'meta '+(t?(t.ok?'ok':'bad'):'')},t?(t.ok?'A futtató tesztjei zöldek: '+t.summary:'A futtató tesztjei HIBÁSAK – ezt a csomagot nem telepítem. '+t.summary):'A teljes tesztcsomag a telepítéskor fut le (a régi verzió marad, ha nem zöld).'),
   p.notes?h('div',{class:'notes'},p.notes):null,
   h('div',{class:'row'},xBtn('Telepítés',()=>{if(confirm('Telepíted: '+p.version+'?\n\nAz Alfréd mentéssel leáll, a frissítő tesztel, cserél és újraindít. Ha az új verzió nem indul el, visszaáll az előzőre.'))act('/api/update/install',{version:p.version,sha256:p.sha256,confirm:true},false)},t&&!t.ok?'ghost':'')))}
 const lr=U.last_result;
 const pw=h('input',{type:'password',placeholder:U.has_backup_password?'beállítva – új jelszó':'mentési jelszó (legalább 8 karakter)','aria-label':'Mentési jelszó',autocomplete:'new-password'});
 return h('div',{class:'x-card w14'},h('h3',{},title),
  h('div',{class:'x-note'},'Futó verzió: '+U.current+'. Ultron óránként megnézi a saját repód legújabb kiadását, és ha újabb, letölti és ellenőrzi (sha256)'+(U.auto_download?'':' – az automatikus letöltés KI van kapcsolva')+'. Telepíteni csak itt lehet, a te gombnyomásodra; hangból és Telegramról nem.'),
  h('h4',{},'Forrás'),
  h('div',{class:'row'},repo,xBtn('Mentés',()=>act('/api/update/repo',{repo:repo.value}),'ghost')),
  h('div',{class:'row'},tok,xBtn('Token mentése',()=>{if(tok.value.trim())act('/api/update/token',{token:tok.value.trim()})},'ghost')),
  h('div',{class:'meta'},(U.has_token?'Token: beállítva':'Token: nincs')+(U.token_expires?' · lejár: '+String(U.token_expires).slice(0,10):'')+(U.last_check?' · utolsó keresés: '+String(U.last_check).replace('T',' ').slice(0,16):'')+(U.error?' · hiba: '+U.error:'')),
  h('div',{class:'row'},xBtn('Keresés most',()=>act('/api/update/check',{}),'ghost')),
  h('h4',{},'Várakozó frissítés'),pend,
  lr?h('div',{class:'meta '+(String(lr.ok).toLowerCase()==='true'?'ok':'bad')},'Utolsó telepítés: '+lr.version+' – '+(String(lr.ok).toLowerCase()==='true'?'sikeres':'nem sikerült')+' ('+String(lr.ts||'').replace('T',' ').slice(0,16)+')'+(lr.text?': '+lr.text:'')):null,
  h('h4',{},'Pendrive-mentés'),
  h('div',{class:'x-note'},'Titkosított (AES-256-GCM) adatbázis-mentés a kijelölt pendrive-ra – felhő nélkül. Kijelölés: tegyél egy üres ALFRED-MENTES.txt fájlt a pendrive gyökerébe. Bedugáskor Ultron szól.'),
  h('div',{class:'row'},pw,xBtn('Jelszó mentése',()=>{if(pw.value)act('/api/update/password',{password:pw.value})},'ghost')),
  h('div',{class:'row'},h('div',{class:'grow meta'},U.usb&&U.usb.length?'Kijelölt pendrive: '+U.usb.join(', '):'Nincs bedugva kijelölt pendrive.'),
   U.usb&&U.usb.length?xBtn('Mentés a pendrive-ra',()=>{if(confirm('Titkosított mentés a pendrive-ra ('+U.usb[0]+')? Legfeljebb 5 mentés marad az AlfredMentes mappában.'))act('/api/update/usb',{drive:U.usb[0]+'\\',confirm:true})},'ghost'):null),
  res)}
'''
