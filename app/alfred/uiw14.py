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
.w14 .ok{color:var(--ok)}.w14 .bad{color:var(--crit-ink)}
@media(max-width:820px){.w14 .row{align-items:flex-start}.w14 .grow{flex-basis:100%}}
'''

W14_JS = r'''
/* ===== Gépház → Frissítés és mentés (5.0) – hu/en ===== */
const W14T={
hu:{title:'Frissítés és mentés',loading:'Betöltés…',na:'Nem érhető el',done:'Kész.',ro:'Csak olvasás mód: a módosítás tiltott.',fail:'Nem sikerült: ',
 repo_ph:'tulajdonos/repó',tok_set:'beállítva – új token megadása',tok_ph:'olvasó token (Contents: Read-only)',no_pend:'Nincs várakozó frissítés.',
 no_root:'A program nem a C:\\Alfred\\aktualis szerkezetben fut: távfrissítés itt nem lehetséges.',waits:' vár telepítésre',dl:'Letöltve: ',
 t_ok:'A futtató tesztjei zöldek: ',t_bad:'A futtató tesztjei HIBÁSAK – ezt a csomagot nem telepítem. ',t_none:'A teljes tesztcsomag a telepítéskor fut le (a régi verzió marad, ha nem zöld).',
 install:'Telepítés',install_q:'Telepíted: {v}?\n\nAz Alfréd mentéssel leáll, a frissítő tesztel, cserél és újraindít. Ha az új verzió nem indul el, visszaáll az előzőre.',
 pw_set:'beállítva – új jelszó',pw_ph:'mentési jelszó (legalább 8 karakter)',
 intro:'Futó verzió: {v}. Ultron óránként megnézi a saját repód legújabb kiadását, és ha újabb, letölti és ellenőrzi (sha256){off}. Telepíteni csak itt lehet, a te gombnyomásodra; hangból és Telegramról nem.',
 auto_off:' – az automatikus letöltés KI van kapcsolva',src:'Forrás',save:'Mentés',save_tok:'Token mentése',tok_yes:'Token: beállítva',tok_no:'Token: nincs',expires:' · lejár: ',
 last_check:' · utolsó keresés: ',error:' · hiba: ',check:'Keresés most',pending:'Várakozó frissítés',last:'Utolsó telepítés: ',ok:'sikeres',notok:'nem sikerült',
 usb:'Pendrive-mentés',usb_note:'Titkosított (AES-256-GCM) adatbázis-mentés a kijelölt pendrive-ra – felhő nélkül. Kijelölés: tegyél egy üres ALFRED-MENTES.txt fájlt a pendrive gyökerébe. Bedugáskor Ultron szól.',
 save_pw:'Jelszó mentése',usb_yes:'Kijelölt pendrive: ',usb_no:'Nincs bedugva kijelölt pendrive.',usb_go:'Mentés a pendrive-ra',
 usb_q:'Titkosított mentés a pendrive-ra ({d})? Legfeljebb 5 mentés marad az AlfredMentes mappában.',a_repo:'GitHub-repó',a_tok:'GitHub-token',a_pw:'Mentési jelszó'},
en:{title:'Updates and backup',loading:'Loading…',na:'Not available',done:'Done.',ro:'Read-only mode: changes are blocked.',fail:'Failed: ',
 repo_ph:'owner/repo',tok_set:'set – enter a new token',tok_ph:'read-only token (Contents: Read-only)',no_pend:'No update waiting.',
 no_root:'The program is not running from C:\\Alfred\\aktualis: remote update is not possible here.',waits:' is ready to install',dl:'Downloaded: ',
 t_ok:'Runner tests passed: ',t_bad:'Runner tests FAILED – this package will not be installed. ',t_none:'The full test suite runs during install (the old version stays if it fails).',
 install:'Install',install_q:'Install {v}?\n\nAlfred saves and stops, the updater tests, swaps and restarts. If the new version does not start, it rolls back.',
 pw_set:'set – new password',pw_ph:'backup password (at least 8 characters)',
 intro:'Running version: {v}. Ultron checks your own repo for the latest release every hour and, if newer, downloads and verifies it (sha256){off}. Installing is only possible here, by your click; never by voice or Telegram.',
 auto_off:' – automatic download is OFF',src:'Source',save:'Save',save_tok:'Save token',tok_yes:'Token: set',tok_no:'Token: none',expires:' · expires: ',
 last_check:' · last check: ',error:' · error: ',check:'Check now',pending:'Waiting update',last:'Last install: ',ok:'succeeded',notok:'failed',
 usb:'USB backup',usb_note:'Encrypted (AES-256-GCM) database backup to your marked USB drive – no cloud. To mark it, put an empty ALFRED-MENTES.txt file in the drive root. Ultron tells you when it is plugged in.',
 save_pw:'Save password',usb_yes:'Marked USB drive: ',usb_no:'No marked USB drive plugged in.',usb_go:'Back up to USB',
 usb_q:'Encrypted backup to the USB drive ({d})? At most 5 backups are kept in the AlfredMentes folder.',a_repo:'GitHub repo',a_tok:'GitHub token',a_pw:'Backup password'}};
function w14(k,v){let s=(W14T[EX.lang]||W14T.hu)[k]||W14T.hu[k]||k;if(v)for(const n in v)s=s.split('{'+n+'}').join(v[n]);return s}
async function xLoadUpd(){try{EX.upd=await xapi('/api/update')}catch(e){EX.upd={err:e.message}}if(view==='settings')xSettings(true)}
function xUpdCard(){const U=EX.upd;if(U===undefined){EX.upd=null;xLoadUpd()}
 const title=w14('title');
 if(!U)return h('div',{class:'x-card w14'},h('h3',{},title),h('div',{class:'x-note'},w14('loading')));
 if(U.err||!U.available)return h('div',{class:'x-card w14'},h('h3',{},title),h('div',{class:'x-note'},w14('na')+(U.err?': '+U.err:'.')));
 const res=h('div',{class:'res',hidden:true});
 const show=t=>{res.hidden=false;res.textContent=t};
 const act=async(path,body,reload=true)=>{try{const r=await xapi(path,body);show(r.text||w14('done'));if(reload)setTimeout(()=>{EX.upd=undefined;xSettings(true)},1500)}
  catch(e){show(e.status===409?w14('ro'):w14('fail')+e.message)}};
 const repo=h('input',{type:'text',value:U.repo||'',placeholder:w14('repo_ph'),'aria-label':w14('a_repo'),autocomplete:'off'});
 const tok=h('input',{type:'password',placeholder:U.has_token?w14('tok_set'):w14('tok_ph'),'aria-label':w14('a_tok'),autocomplete:'off'});
 const p=U.pending;
 let pend=h('div',{class:'x-note'},U.root?w14('no_pend'):w14('no_root'));
 if(p){const t=p.tests;
  pend=h('div',{class:'pend'},h('b',{},p.version+w14('waits')),
   h('div',{class:'meta'},w14('dl')+String(p.downloaded||'').replace('T',' ').slice(0,16)+' · sha256: '+String(p.sha256||'').slice(0,16)+'… · '+((p.size||0)>=1048576?Math.round(p.size/1048576)+' MB':Math.max(1,Math.round((p.size||0)/1024))+' KB')),
   h('div',{class:'meta '+(t?(t.ok?'ok':'bad'):'')},t?(t.ok?w14('t_ok')+t.summary:w14('t_bad')+t.summary):w14('t_none')),
   p.notes?h('div',{class:'notes'},p.notes):null,
   h('div',{class:'row'},xBtn(w14('install'),()=>{if(confirm(w14('install_q',{v:p.version})))act('/api/update/install',{version:p.version,sha256:p.sha256,confirm:true},false)},t&&!t.ok?'ghost':'')))}
 const lr=U.last_result;const lok=lr&&String(lr.ok).toLowerCase()==='true';
 const pw=h('input',{type:'password',placeholder:U.has_backup_password?w14('pw_set'):w14('pw_ph'),'aria-label':w14('a_pw'),autocomplete:'new-password'});
 return h('div',{class:'x-card w14'},h('h3',{},title),
  h('div',{class:'x-note'},w14('intro',{v:U.current,off:U.auto_download?'':w14('auto_off')})),
  h('h4',{},w14('src')),
  h('div',{class:'row'},repo,xBtn(w14('save'),()=>act('/api/update/repo',{repo:repo.value}),'ghost')),
  h('div',{class:'row'},tok,xBtn(w14('save_tok'),()=>{if(tok.value.trim())act('/api/update/token',{token:tok.value.trim()})},'ghost')),
  h('div',{class:'meta'},(U.has_token?w14('tok_yes'):w14('tok_no'))+(U.token_expires?w14('expires')+String(U.token_expires).slice(0,10):'')+(U.last_check?w14('last_check')+String(U.last_check).replace('T',' ').slice(0,16):'')+(U.error?w14('error')+U.error:'')),
  h('div',{class:'row'},xBtn(w14('check'),()=>act('/api/update/check',{}),'ghost')),
  h('h4',{},w14('pending')),pend,
  lr?h('div',{class:'meta '+(lok?'ok':'bad')},w14('last')+lr.version+' – '+(lok?w14('ok'):w14('notok'))+' ('+String(lr.ts||'').replace('T',' ').slice(0,16)+')'+(lr.text?': '+lr.text:'')):null,
  h('h4',{},w14('usb')),
  h('div',{class:'x-note'},w14('usb_note')),
  h('div',{class:'row'},pw,xBtn(w14('save_pw'),()=>{if(pw.value)act('/api/update/password',{password:pw.value})},'ghost')),
  h('div',{class:'row'},h('div',{class:'grow meta'},U.usb&&U.usb.length?w14('usb_yes')+U.usb.join(', '):w14('usb_no')),
   U.usb&&U.usb.length?xBtn(w14('usb_go'),()=>{if(confirm(w14('usb_q',{d:U.usb[0]})))act('/api/update/usb',{drive:U.usb[0]+'\\',confirm:true})},'ghost'):null),
  res)}
'''
