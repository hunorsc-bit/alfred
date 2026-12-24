"""2.00-alpha: új nézetek a böngészős felülethez – Postaláda, Brief, Sasfészek/Univerzum, Világ, Gépház (+ Telegram).

Telefon-első (érintés-első, A24/A45): alsó menüsor 5 fő fülön + „Több” lap; minden elem legalább 44 px; egy oszlop.
Csak megjelenítés + irányítás: az adatok az /api/* végpontokról jönnek; semmi nem hajt végre magától.
Nincs innerHTML, nincs külső betöltött forrás; az SVG-t createElementNS építi; külső eredetű szöveg csak textContent.
A webui.py a két darabot a /*@@EXT_CSS@@*/ és /*@@EXT_JS@@*/ jelölők helyére illeszti.
"""

EXT_CSS = r'''
/* ===== 2.00-alpha nézetek ===== */
.navs{scrollbar-width:none}.nb{flex:none}
@media(min-width:821px){.rail{gap:8px}.navs{overflow-y:auto}.nb{width:38px;height:38px}}
.nb.more{display:none}
.x-sheet-bg{position:fixed;inset:0;z-index:60;background:var(--scrim)}
.x-sheet{position:fixed;left:12px;right:12px;bottom:calc(84px + env(safe-area-inset-bottom));z-index:61;background:var(--card);border-radius:26px;padding:14px;box-shadow:var(--shadow);display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;max-width:520px;margin:0 auto}
.x-sheet button{display:flex;flex-direction:column;align-items:center;gap:6px;padding:14px 6px;border-radius:18px;background:var(--soft);min-height:76px;font-size:13px;font-weight:600;position:relative}
.x-sheet button.on{background:linear-gradient(150deg,var(--acc2),var(--acc));color:var(--on-acc)}
.x-sheet .badge{position:absolute;top:6px;right:10px;min-width:18px;height:18px;border-radius:9px;background:var(--crit);color:var(--on-strong);font-size:11px;display:grid;place-items:center;padding:0 5px}
@media(max-width:820px){.nb.nsec{display:none}.nb.more{display:grid}}
.x-stack{display:grid;gap:12px}
.x-card{background:var(--card);border-radius:var(--r);padding:16px;box-shadow:var(--shadow);min-width:0}
.x-card h3{font-size:16px;margin-bottom:8px}
.x-row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;min-height:44px;border-top:1px solid var(--line);padding:8px 0}
.x-row:first-of-type{border-top:0}
.x-row .x-l{flex:1;min-width:140px}
.x-row .x-l small{display:block;color:var(--dim);font-size:12px}
.x-in{min-height:44px;border-radius:14px;border:1px solid var(--line);background:var(--soft);padding:8px 12px;min-width:0;max-width:100%}
.x-in.w{flex:1;min-width:160px}
.x-sw{width:52px;height:32px;border-radius:16px;background:var(--line);position:relative;flex:none;transition:.15s}
.x-sw::after{content:"";position:absolute;top:4px;left:4px;width:24px;height:24px;border-radius:50%;background:var(--on-strong);transition:.15s;box-shadow:0 1px 3px var(--black-a3)}
.x-sw.on{background:var(--ok)}.x-sw.on::after{left:24px}
.x-b{display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:44px;padding:0 16px;border-radius:999px;background:var(--ink);color:var(--card);font-weight:600;font-size:14px}
.x-b.ghost{background:var(--soft);color:var(--ink)}.x-b.warn{background:var(--crit);color:var(--on-strong)}.x-b.ok{background:var(--ok);color:var(--on-ok)}
.x-b:disabled{opacity:.5}
.x-tabs{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px;align-items:center}
.x-tab{min-height:44px;padding:0 16px;border-radius:999px;background:var(--card);box-shadow:var(--shadow);font-weight:600;font-size:14px;color:var(--dim)}
.x-tab.on{background:var(--ink);color:var(--card)}
.x-sp{flex:1}
.x-chip{display:inline-flex;align-items:center;gap:6px;border-radius:999px;padding:3px 10px;font-size:12px;font-weight:600;background:var(--soft);color:var(--dim)}
.x-chip.ok{background:color-mix(in srgb,var(--ok) 16%,var(--surf));color:color-mix(in srgb,var(--ok) 55%,var(--ink))}.x-chip.limited,.x-chip.warn{background:color-mix(in srgb,var(--warn) 18%,var(--surf));color:color-mix(in srgb,var(--warn) 55%,var(--ink))}
.x-chip.error,.x-chip.crit{background:var(--crit-a16);color:color-mix(in srgb,var(--crit) 65%,var(--ink))}.x-chip.sleeping{background:var(--soft);color:var(--dim)}
.x-item{cursor:pointer;border-left:5px solid var(--line)}
.x-item.lv-normal{border-left-color:var(--info)}.x-item.lv-important{border-left-color:var(--warn)}.x-item.lv-critical{border-left-color:var(--crit)}
.x-item.read{opacity:.62}
.x-ih{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.x-ih b{flex:1;min-width:120px;overflow-wrap:anywhere}
.x-body{margin:8px 0 0;font:inherit;white-space:pre-wrap;overflow-wrap:anywhere;max-height:4.4em;overflow:hidden;color:var(--dim)}
.x-item.open .x-body{max-height:none;color:var(--ink)}
.x-sec h3{font-size:15px;margin:0 0 6px}.x-sec pre{margin:0;font:inherit;white-space:pre-wrap;overflow-wrap:anywhere}
.x-tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px}
.x-tile{background:var(--card);border-radius:20px;padding:14px;box-shadow:var(--shadow);text-align:left;display:grid;gap:6px;min-height:118px;align-content:start;position:relative;overflow:hidden}
.x-tile.sleeping{opacity:.62}
.x-tile .x-top{display:flex;gap:10px;align-items:center}
.x-orb.lt{color:var(--rail-on-ink)}
.x-orb{width:40px;height:40px;border-radius:50%;display:grid;place-items:center;color:var(--on-strong);font-weight:700;font-size:19px;flex:none;box-shadow:inset 0 -6px 12px var(--black-a18)}
.x-dot{width:10px;height:10px;border-radius:50%;background:var(--dim);margin-left:auto;flex:none}
.x-dot.ok{background:var(--ok)}.x-dot.limited{background:var(--warn)}.x-dot.error{background:var(--crit)}
.x-tile .x-line{font-size:13px;color:var(--dim);overflow-wrap:anywhere}
.x-modal-bg{position:fixed;inset:0;background:var(--scrim);z-index:90;display:grid;place-items:end center;padding:0}
.x-modal{background:var(--card);border-radius:26px 26px 0 0;padding:18px;width:100%;max-width:560px;max-height:86dvh;overflow:auto;display:grid;gap:10px}
@media(min-width:821px){.x-modal-bg{place-items:center;padding:16px}.x-modal{border-radius:26px}}
.x-map{width:100%;height:auto;display:block;background:var(--soft);border-radius:18px;touch-action:manipulation}
.x-map .land{fill:var(--line);stroke:var(--dim);stroke-width:.25}
.x-map .grat{stroke:var(--dim);stroke-width:.12;opacity:.5;fill:none}
.x-map .ev{cursor:pointer;stroke:var(--surf);stroke-width:.35;opacity:.92}
.x-map .ev.sel{stroke:var(--ink);stroke-width:.8}
.x-code{font-size:38px;letter-spacing:.2em;font-weight:700;text-align:center;padding:10px 0;font-variant-numeric:tabular-nums}
.x-note{font-size:13px;color:var(--dim);overflow-wrap:anywhere}
.x-warnbox{border-radius:14px;padding:10px 12px;background:var(--boot-warn-a16);color:var(--ink);font-size:13px}
.x-uni{width:100%;height:auto;display:block;max-height:78dvh}
.x-uni text{fill:var(--ink);font-size:10px;text-anchor:middle;pointer-events:none}
.x-uni .node{cursor:pointer}
'''

EXT_JS = r'''
/* ===== 2.00-alpha nézetek ===== */
const XNS='http://www.w3.org/2000/svg';
const EX={lang:'hu',at:{},inbox:null,unreadOnly:false,brief:{kind:'morning',data:null,err:''},team:null,tab:'eagle',names:'team',plan:null,
 world:null,wf:{type:'',sev:''},wsel:null,set:null,tg:null,mem:null,boot:null,power:null,busyW:false,tgTimer:null};
const TXT={
hu:{nav_universe:'Univerzum',nav_inbox:'Postaláda',nav_brief:'Brief',nav_team:'Sasfészek',nav_world:'Világ',nav_settings:'Gépház',nav_more:'Több',
 loading:'Betöltés…',err:'Nem sikerült',saved:'Mentve',all:'Mind',unread:'Olvasatlan',markall:'Mind olvasott',read:'Olvasott',empty_inbox:'Nincs értesítés.',inbox_what:'Ide gyűlnek az ügynökök értesítései: lejárt teendő, kész kutatás, háttérmunka hibája, frissítés. A fontosak a csengő ikonon is jelzést adnak.',retry:'Újra',
 lv_info:'info',lv_normal:'normál',lv_important:'fontos',lv_critical:'kritikus',
 morning:'Reggeli',evening:'Esti zárás',regen:'Újragenerálás',promises:'Vállalás-javaslatok (jóváhagyás kell)',approve:'Jóváhagyom',dismiss:'Elvetem',
 promises_note:'Ezek csak javaslatok: semmi nem lesz teendő, amíg te nem hagyod jóvá.',next_at:'Ütemezés',last_run:'Utoljára',never:'még nem futott',off:'ki',
 eagle:'Sasfészek',universe:'Univerzum',names_team:'Csapat-nevek',names_func:'Funkció-nevek',active:'aktív',sleeping:'alvó',limited:'korlátozott',okc:'kész',
 st_ok:'KÉSZ',st_limited:'KORLÁTOZVA',st_error:'HIBA',st_sleeping:'ALSZIK',coord:'Koordinátor',coord_hint:'Kinek adnád? (nem hajt végre semmit)',coord_go:'Megnézem',
 handoffs:'Legutóbbi átadások',no_handoffs:'Még nincs átadás.',tools:'eszköz',model:'modell',memory:'memória',wake:'Ébresztés feltétele',why_sleep:'Miért alszik',
 needs_appr:'jóváhagyást kérne',no_appr:'jóváhagyás nélkül futhat',close:'Bezár',offline_ok:'offline is működik',needs_net:'hálózat kell',
 world:'Világ',refresh:'Frissítés',refreshing:'Frissítés…',w_offline:'Offline mód: gyorsítótár látszik, nincs hálózati lekérdezés.',w_stale:'Elavult adat',
 w_empty:'Még nincs adat. A „Frissítés” gomb nyilvános, kulcs nélküli forrásokat kérdez le (USGS, NASA EONET, GDACS).',w_src:'Források',w_all:'Mind',
 w_sev_high:'súlyos',w_sev_medium:'közepes',w_sev_low:'enyhe',w_sev_info:'információ',w_map_note:'Vázlatos térkép – a pontok a tényleges koordináták.',
 w_hours:'órája',w_cached:'gyorsítótárból',w_rel:'Megbízhatóság',w_link:'Forrás megnyitása',
 g_sys:'Rendszer',g_ui:'Megjelenés',g_notify:'Értesítések',g_power:'Energia',g_mode:'Mód',g_brief:'Brief',g_models:'Modellek',g_world:'Világ',g_bg:'Háttér és bővítés',g_tg:'Telegram',g_secrets:'Titkok',g_mem:'Közös memória',
 ready:'kész',lvl_ok:'rendben',lvl_warn:'figyelmeztetés',lvl_fail:'hiba',power_state:'Tápellátás',version:'Verzió',
 g_sec:'Titkosítás',sec_on:'BE',sec_off:'KI',sec_broken:'A KULCS NEM HASZNÁLHATÓ',sec_note:'A közös memória és a napló mezőnként titkosítva (AES-256-GCM); a kulcsot a Windows-fiókod (DPAPI) védi. Bekapcsolás előtt mentés készül.',sec_enable:'Titkosítás bekapcsolása',sec_counts:'titkosított / nyílt mező',sec_code:'HELYREÁLLÍTÁSI KÓD – írd le most, többet nem jelenik meg! Új gépen vagy új Windows-profilon csak ezzel nyitható a titkosított adat.',sec_unavail:'A titkosító könyvtár nem érhető el ebben a telepítésben.',sec_done:'Leírtam',
 g_perm:'Jogosultságok',perm_note:'1 önálló · 2 értesít · 3 jóváhagyás. A pusztító, külső és pénzügyi eszköz mindig 3 (csak tiltható). Minden változás naplózva, visszavonható.',perm_default:'alap',perm_none:'— alap —',pa_allow:'engedélyez (1)',pa_notify:'értesít (2)',pa_approve:'jóváhagy (3)',pa_deny:'tilt',perm_filter:'Szűrés…',perm_md:'Mátrix (PERMISSIONS.md)',
 tg_mode:'Mód',tg_off:'Ki',tg_notify:'Csak értesítés',tg_command:'Parancs-mód',tg_token:'Bot-token',tg_set:'beállítva',tg_unset:'nincs beállítva',tg_pair:'Párosítás indítása',
 tg_code:'Írd be a botnak: /start és ez a kód',tg_pending:'Párosítást kér ez az azonosító',tg_allow:'Engedélyezett azonosítók',tg_test:'Teszt-értesítés',tg_remove:'Eltávolít',
 tg_note:'Parancs-módban is csak vezérelt parancsok futnak; törlés, levélküldés és külső AI Telegramról soha. A token és az engedélylista csak itt módosítható.',
 save:'Mentés',del:'Törlés',sure:'Biztos?',secret_ph:'Új érték (nem olvasható vissza)',mem_add:'Hozzáadás',mem_ph:'Új közös tény…',mem_pending:'Jóváhagyásra vár (idegen forrásból)',
 mem_note:'A pénzügyi névtér külső AI-hoz és Telegramra soha nem megy. Törlés megerősítéssel.',ns_general:'általános',ns_work:'munka',ns_finance:'pénzügy',
 ro_warn:'Csak olvasás mód: a nem olvasó műveletek tiltva (próbafuttatás).',lang_note:'A nyelvváltás a menüt és az új nézeteket érinti; a régi oldalak egyelőre magyarok.',
 ok_toast:'Kész',nothing:'Nincs adat'},
en:{nav_universe:'Universe',nav_inbox:'Inbox',nav_brief:'Brief',nav_team:'Eagle’s nest',nav_world:'World',nav_settings:'Engine room',nav_more:'More',
 loading:'Loading…',err:'Failed',saved:'Saved',all:'All',unread:'Unread',markall:'Mark all read',read:'Read',empty_inbox:'No notifications.',inbox_what:'Agent notifications collect here: overdue tasks, finished research, background job errors, updates. Important ones also show on the bell icon.',retry:'Retry',
 lv_info:'info',lv_normal:'normal',lv_important:'important',lv_critical:'critical',
 morning:'Morning',evening:'Evening wrap-up',regen:'Regenerate',promises:'Commitment proposals (approval needed)',approve:'Approve',dismiss:'Dismiss',
 promises_note:'These are only proposals: nothing becomes a task until you approve it.',next_at:'Schedule',last_run:'Last run',never:'never ran',off:'off',
 eagle:'Eagle’s nest',universe:'Universe',names_team:'Team names',names_func:'Function names',active:'active',sleeping:'sleeping',limited:'limited',okc:'ready',
 st_ok:'READY',st_limited:'LIMITED',st_error:'ERROR',st_sleeping:'ASLEEP',coord:'Coordinator',coord_hint:'Who would take it? (executes nothing)',coord_go:'Check',
 handoffs:'Recent handoffs',no_handoffs:'No handoffs yet.',tools:'tools',model:'model',memory:'memory',wake:'Wake condition',why_sleep:'Why asleep',
 needs_appr:'would ask for approval',no_appr:'can run without approval',close:'Close',offline_ok:'works offline',needs_net:'needs network',
 world:'World',refresh:'Refresh',refreshing:'Refreshing…',w_offline:'Offline mode: showing the cache, no network queries.',w_stale:'Stale data',
 w_empty:'No data yet. “Refresh” queries public, key-free sources (USGS, NASA EONET, GDACS).',w_src:'Sources',w_all:'All',
 w_sev_high:'severe',w_sev_medium:'moderate',w_sev_low:'minor',w_sev_info:'info',w_map_note:'Sketch map – dots use the real coordinates.',
 w_hours:'h ago',w_cached:'from cache',w_rel:'Reliability',w_link:'Open source',
 g_sys:'System',g_ui:'Appearance',g_notify:'Notifications',g_power:'Power',g_mode:'Mode',g_brief:'Brief',g_models:'Models',g_world:'World',g_bg:'Background and extensions',g_tg:'Telegram',g_secrets:'Secrets',g_mem:'Shared memory',
 ready:'ready',lvl_ok:'ok',lvl_warn:'warning',lvl_fail:'failure',power_state:'Power',version:'Version',
 g_sec:'Encryption',sec_on:'ON',sec_off:'OFF',sec_broken:'KEY NOT USABLE',sec_note:'Shared memory and the log are encrypted per field (AES-256-GCM); the key is protected by your Windows account (DPAPI). A backup is made before switching on.',sec_enable:'Turn on encryption',sec_counts:'encrypted / plain fields',sec_code:'RECOVERY CODE – write it down now, it will not be shown again! On a new PC or Windows profile only this code opens the encrypted data.',sec_unavail:'The encryption library is not available in this installation.',sec_done:'I wrote it down',
 g_perm:'Permissions',perm_note:'1 autonomous · 2 notify · 3 approval. Destructive, external and financial tools are always 3 (can only be blocked). Every change is logged and revocable.',perm_default:'default',perm_none:'— default —',pa_allow:'allow (1)',pa_notify:'notify (2)',pa_approve:'approve (3)',pa_deny:'block',perm_filter:'Filter…',perm_md:'Matrix (PERMISSIONS.md)',
 tg_mode:'Mode',tg_off:'Off',tg_notify:'Notifications only',tg_command:'Command mode',tg_token:'Bot token',tg_set:'set',tg_unset:'not set',tg_pair:'Start pairing',
 tg_code:'Send the bot: /start and this code',tg_pending:'This ID asks to pair',tg_allow:'Allowed IDs',tg_test:'Test notification',tg_remove:'Remove',
 tg_note:'Even in command mode only a fixed command set runs; deleting, sending mail and external AI never happen from Telegram. Token and allowlist can only be changed here.',
 save:'Save',del:'Delete',sure:'Sure?',secret_ph:'New value (never shown again)',mem_add:'Add',mem_ph:'New shared fact…',mem_pending:'Awaiting approval (external source)',
 mem_note:'The finance namespace never goes to external AI or Telegram. Deleting needs confirmation.',ns_general:'general',ns_work:'work',ns_finance:'finance',
 ro_warn:'Read-only mode: non-read actions are blocked (dry run).',lang_note:'Language affects the menu and the new views; older pages are still Hungarian.',
 ok_toast:'Done',nothing:'No data'}};
const SETLBL_EN={'ui.lang':'Language','ui.view':'Start view','notify.quiet.enabled':'Quiet hours','notify.quiet.from':'Quiet from','notify.quiet.to':'Quiet until','notify.dnd':'Do not disturb',
 'notify.game':'Game mode (no popups while gaming)','notify.windows':'Windows notification','notify.telegram':'Notify via Telegram','power.keepalive.ac':'Keep model loaded on AC (min)',
 'power.keepalive.battery':'Keep model loaded on battery (min)','power.low_battery':'Low battery threshold %','power.allow_big_model':'Allow big (8B) model','mode.readonly':'Read-only mode',
 'digest.enabled':'Morning brief','digest.time':'Morning brief time','evening.enabled':'Evening wrap-up','evening.time':'Evening wrap-up time','model.quick':'Quick model','model.normal':'Normal model',
 'model.big':'Big model (only if allowed)','model.online':'Allow online AI (no financial data)','world.offline':'World: offline mode','world.auto':'World: auto refresh (30 min)',
 'telegram.details':'Telegram: show details (titles)','update.repo':'Update: GitHub repo','update.auto_download':'Update: download automatically',
 'ultron.enabled':'Ultron background watch','jerome.music_dir':'Music folder','model.vision':'Vision model','model.auto':'Pick chat model by measurement','mcp.readonly':'External MCP: read-only'};
const xt=k=>(TXT[EX.lang]&&TXT[EX.lang][k])||TXT.hu[k]||k;
const VNAME={hu:{home:'Főoldal',hud:'HUD',chat:'Alfréd',tasks:'Teendők',notes:'Jegyzetek',reports:'Jelentések',news:'Hírek',agents:'Ügynökök'},
 en:{home:'Home',hud:'HUD',chat:'Alfréd',tasks:'Tasks',notes:'Notes',reports:'Reports',news:'News',agents:'Agents'}};
Object.assign(IC,{inbox:['M3 13l3-8h12l3 8','M3 13v6h18v-6','M3 13h5l1 3h6l1-3h5'],
 brief:['M12 3v2','M4.2 7.2l1.4 1.4','M19.8 7.2l-1.4 1.4','M7 17a5 5 0 1 1 10 0','M3 17h18','M6 21h12'],
 team:['M12 4a3 3 0 1 0 0 6 3 3 0 0 0 0-6z','M5.5 20a6.5 6.5 0 0 1 13 0','M4 8a2 2 0 1 0 0 4 2 2 0 0 0 0-4z','M20 8a2 2 0 1 0 0 4 2 2 0 0 0 0-4z'],
 world:['M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z','M3 12h18','M12 3c3.2 3 3.2 15 0 18','M12 3c-3.2 3-3.2 15 0 18'],
 settings:['M4 6h9','M17 6h3','M4 12h3','M11 12h9','M4 18h11','M19 18h1','M15 4v4','M9 10v4','M17 16v4'],more:['M5 12h.01','M12 12h.01','M19 12h.01']});
const NEWV=['inbox','brief','team','world','settings'];
for(const id of NEWV){VIEWS.push([id,xt('nav_'+id),id]);const s=document.createElement('section');s.className='view';s.id='v-'+id;$('v-agents').after(s);
 const b=h('button',{class:'nb'+(['inbox','brief'].includes(id)?'':' nsec'),id:'nb-'+id,'aria-label':xt('nav_'+id),onclick:()=>go(id)},ico(id,21),h('span',{class:'tip'},xt('nav_'+id)),h('span',{class:'badge',id:'bd-'+id,hidden:true}));$('navs').appendChild(b)}
for(const id of ['hud','tasks','notes','reports','news','agents'])$('nb-'+id).classList.add('nsec');
$('navs').appendChild(h('button',{class:'nb more',id:'nb-more','aria-label':xt('nav_more'),onclick:()=>xSheet()},ico('more',22),h('span',{class:'tip'},xt('nav_more'))));
function xSheet(){const old=document.querySelector('.x-sheet-bg');if(old){old.remove();const s=document.querySelector('.x-sheet');if(s)s.remove();return}
 const bg=h('div',{class:'x-sheet-bg',onclick:()=>xSheet()});
 const sh=h('div',{class:'x-sheet'},VIEWS.map(([id,label,ic])=>{const b=h('button',{class:id===view?'on':'',onclick:()=>{xSheet();go(id)}},ico(ic,24),label);
  if(id==='inbox'&&EX.inbox&&EX.inbox.unread)b.appendChild(h('span',{class:'badge'},String(EX.inbox.unread)));return b}));
 document.body.append(bg,sh)}
function xApplyLang(){const m=VNAME[EX.lang]||VNAME.hu;
 for(const v of VIEWS){const id=v[0];if(v.orig===undefined)v.orig=v[1];const k='nav_'+id,t=xt(k);v[1]=m[id]||(t!==k?t:(EX.lang==='en'?xTr(v.orig):v.orig));const nb=$('nb-'+id);if(nb){nb.setAttribute('aria-label',v[1]);const tp=nb.querySelector('.tip');if(tp)tp.textContent=v[1]}}
 document.documentElement.lang=EX.lang;const cur=VIEWS.find(v=>v[0]===view);if(cur)$('title').textContent=cur[1];xTrApply()}
async function xapi(path,body){const o=body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)};
 const r=await fetch(path,o);let d={};try{d=await r.json()}catch(e){}if(!r.ok){const e=new Error(d.error||('HTTP '+r.status));e.status=r.status;throw e}return d}
function xs(tag,attrs,...kids){const e=document.createElementNS(XNS,tag);for(const [k,v] of Object.entries(attrs||{})){if(k.startsWith('on'))e[k]=v;else e.setAttribute(k,v)}
 for(const c of kids.flat()){if(c==null||c===false)continue;e.append(c.nodeType?c:document.createTextNode(String(c)))}return e}
function xago(iso){if(!iso)return '';const d=new Date(iso.length<=19?iso:iso);if(isNaN(d))return iso;const m=Math.round((Date.now()-d.getTime())/60000);
 if(m<1)return EX.lang==='en'?'now':'most';if(m<60)return m+(EX.lang==='en'?' min':' perc');if(m<1440)return Math.round(m/60)+(EX.lang==='en'?' h':' óra');return Math.round(m/1440)+(EX.lang==='en'?' d':' nap')}
function xfocusIn(id){const a=document.activeElement,v=$(id);return !!(a&&v&&v.contains(a)&&/^(INPUT|SELECT|TEXTAREA)$/.test(a.tagName))}
function xstale(k,ms){return !EX.at[k]||Date.now()-EX.at[k]>ms}
function xput(v,...kids){v.replaceChildren(...kids.flat().filter(k=>k!=null&&k!==false))}
function xSafeUrl(u){return typeof u==='string'&&/^https:\/\//i.test(u)?u:''}
function xBtn(label,fn,cls){return h('button',{class:'x-b '+(cls||''),onclick:fn},label)}
function xSure(label,fn,cls){let armed=false,t=null;const b=h('button',{class:'x-b '+(cls||'ghost'),onclick:()=>{if(!armed){armed=true;b.textContent=xt('sure');b.classList.add('warn');t=setTimeout(()=>{armed=false;b.textContent=label;b.classList.remove('warn')},4000)}else{clearTimeout(t);fn()}}},label);return b}
function xModal(...kids){const bg=h('div',{class:'x-modal-bg',onclick:e=>{if(e.target===bg)bg.remove()}},h('div',{class:'x-modal'},...kids,h('div',{style:'text-align:right'},xBtn(xt('close'),()=>bg.remove(),'ghost'))));document.body.appendChild(bg);return bg}
function xOrb(color,letter,size){const o=h('span',{class:'x-orb'+(xLight(color)?' lt':''),style:'background:radial-gradient(circle at 30% 25%,color-mix(in srgb,'+color+' 80%,var(--white)),'+color+');'+(size?'width:'+size+'px;height:'+size+'px':'')},letter);return o}
/* U3: a korong két színpontja: a szín és 20%-kal világosított párja. Fehér betű a világosabbon, sötét a sötétebben a gyenge pont –
   amelyik ott jobb kontrasztot ad, az nyer (a fehér a sárgán 2:1 alatti volt). */
function xLight(c){const m=/^#([0-9a-f]{6})$/i.exec(c||'');if(!m)return false;const n=parseInt(m[1],16),f=x=>{x/=255;return x<=.03928?x/12.92:Math.pow((x+.055)/1.055,2.4)};
 const L=k=>.2126*f(k(n>>16))+.7152*f(k(n>>8&255))+.0722*f(k(n&255)),lo=L(x=>x),hi=L(x=>x*.8+51);
 return (lo+.05)/.0585>1.05/(hi+.05)}

/* ---------- Postaláda ---------- */
async function xLoadInbox(){EX.at.inbox=Date.now();try{const d=await xapi('/api/inbox');EX.inbox=d;EX.inboxErr='';xBadge()}catch(e){EX.inboxErr=e.message}if(view==='inbox')xInbox()}
function xBadge(){const n=EX.inbox?EX.inbox.unread:0,b=$('bd-inbox');if(b){b.textContent=n>99?'99+':String(n);b.hidden=!n}}
function xInbox(){const v=$('v-inbox');if(xstale('inbox',15000))xLoadInbox();const d=EX.inbox;
 if(!d){v.replaceChildren(EX.inboxErr?h('div',{class:'x-card'},h('p',{},xt('err')+': '+EX.inboxErr),h('p',{class:'lab'},xt('inbox_what')),xBtn(xt('retry'),()=>{EX.at.inbox=0;xLoadInbox()},'ghost')):h('div',{class:'x-card'},xt('loading')));return}
 const items=EX.unreadOnly?d.items.filter(i=>!i.read):d.items;
 const head=h('div',{class:'x-tabs'},h('button',{class:'x-tab'+(EX.unreadOnly?'':' on'),onclick:()=>{EX.unreadOnly=false;xInbox()}},xt('all')),
  h('button',{class:'x-tab'+(EX.unreadOnly?' on':''),onclick:()=>{EX.unreadOnly=true;xInbox()}},xt('unread')+' ('+d.unread+')'),h('span',{class:'x-sp'}),
  d.unread?xBtn(xt('markall'),async()=>{try{await xapi('/api/inbox/read',{});EX.at.inbox=0;xLoadInbox()}catch(e){toast(e.message,'warn')}},'ghost'):null);
 const list=items.length?items.map(i=>{const it=h('div',{class:'x-card x-item lv-'+i.level+(i.read?' read':''),onclick:()=>it.classList.toggle('open')},
   h('div',{class:'x-ih'},h('span',{class:'x-chip '+(i.level==='critical'?'crit':i.level==='important'?'warn':'')},xt('lv_'+i.level)),h('b',{},i.title),
    i.count>1?h('span',{class:'x-chip'},'×'+i.count):null,h('span',{class:'lab'},xago(i.ts))),
   i.body?h('pre',{class:'x-body'},i.body):null,
   i.read?null:h('div',{style:'margin-top:8px'},xBtn(xt('read'),async e=>{e.stopPropagation();try{await xapi('/api/inbox/read',{id:i.id});EX.at.inbox=0;xLoadInbox()}catch(er){toast(er.message,'warn')}},'ghost')));return it})
  :[h('div',{class:'x-card'},h('p',{},xt('empty_inbox')),h('p',{class:'lab'},xt('inbox_what')))];
 v.replaceChildren(head,h('div',{class:'x-stack'},list))}

/* ---------- Brief ---------- */
async function xLoadBrief(kind){kind=kind||EX.brief.kind;EX.at.brief=Date.now();try{EX.brief.data=await xapi('/api/brief?kind='+kind);EX.brief.kind=kind;EX.brief.err=''}catch(e){EX.brief.err=e.message}if(view==='brief')xBrief()}
function xBrief(){const v=$('v-brief'),B=EX.brief;if(xstale('brief',60000)&&!B.busy){B.busy=true;xLoadBrief().finally(()=>{B.busy=false})}
 const tabs=h('div',{class:'x-tabs'},['morning','evening'].map(k=>h('button',{class:'x-tab'+(B.kind===k?' on':''),onclick:()=>{B.kind=k;B.data=null;xBrief();xLoadBrief(k)}},xt(k))),h('span',{class:'x-sp'}),xBtn(xt('regen'),()=>xLoadBrief(),'ghost'));
 if(B.err){v.replaceChildren(tabs,h('div',{class:'x-card'},xt('err')+': '+B.err));return}
 const d=B.data;if(!d||d.kind!==B.kind){v.replaceChildren(tabs,h('div',{class:'x-card'},xt('loading')));return}
 const st=(d.status||{})[B.kind]||{};
 const info=h('div',{class:'x-note',style:'margin-bottom:10px'},xt('next_at')+': '+(st.enabled?st.time:xt('off'))+' · '+xt('last_run')+': '+(st.last||xt('never')));
 const secs=(d.sections||[]).filter(s=>s.key!=='promises').map(s=>h('div',{class:'x-card x-sec'},h('h3',{},s.title),h('pre',{},s.text)));
 const pend=d.pending||[];
 const pc=B.kind==='evening'&&pend.length?h('div',{class:'x-card'},h('h3',{},xt('promises')),h('div',{class:'x-note',style:'margin-bottom:8px'},xt('promises_note')),
  pend.map(p=>h('div',{class:'x-row'},h('div',{class:'x-l'},p.text),xBtn(xt('approve'),async()=>{try{const r=await xapi('/api/brief/approve',{id:p.id});toast(r.text,'');xLoadBrief()}catch(e){toast(e.message,'warn')}},'ok'),
   xBtn(xt('dismiss'),async()=>{try{await xapi('/api/brief/dismiss',{id:p.id});xLoadBrief()}catch(e){toast(e.message,'warn')}},'ghost')))):null;
 v.replaceChildren(tabs,info,h('div',{class:'x-card',style:'margin-bottom:12px'},h('b',{},d.title)),h('div',{class:'x-stack'},secs,pc))}

/* ---------- Sasfészek + Univerzum ---------- */
async function xLoadTeam(){EX.at.team=Date.now();try{EX.team=await xapi('/api/team')}catch(e){EX.team={err:e.message}}if(view==='team')xTeam()}
const xName=a=>EX.names==='team'?a.team:a.func;
function xTileModal(a){const kids=[h('div',{class:'x-top',style:'display:flex;gap:12px;align-items:center'},xOrb(a.color,xName(a)[0].toUpperCase(),52),
  h('div',{},h('h3',{style:'margin:0'},a.team+' · '+a.func),h('span',{class:'x-chip '+a.state},xt('st_'+a.state)))),h('div',{},a.line),h('div',{class:'x-note'},a.role)];
 if(a.reason)kids.push(h('div',{class:'x-warnbox'},a.reason));
 if(a.state==='sleeping'&&a.wake_when)kids.push(h('div',{class:'x-note'},xt('wake')+': '+a.wake_when));
 if(a.active)kids.push(h('div',{class:'x-note'},a.tools+' '+xt('tools')+' · '+xt('model')+': '+(a.model==='none'?'—':a.model)+' · '+xt('memory')+': '+a.memory.map(n=>xt('ns_'+n)).join(', ')+' · '+(a.offline?xt('offline_ok'):xt('needs_net'))));
 if(a.tool_list&&a.tool_list.length)kids.push(h('div',{class:'x-note'},a.tool_list.join(' · ')));
 xModal(...kids)}
function xTeam(){const v=$('v-team');if(xstale('team',20000)&&!EX.busyT){EX.busyT=true;xLoadTeam().finally(()=>{EX.busyT=false})}
 if(xfocusIn('v-team'))return;const T=EX.team;
 const tabs=h('div',{class:'x-tabs'},['eagle','universe'].map(k=>h('button',{class:'x-tab'+(EX.tab===k?' on':''),onclick:()=>{if(k==='universe'){go('universe');return}EX.tab=k;xTeam()}},xt(k))),h('span',{class:'x-sp'}),
  xBtn(EX.names==='team'?xt('names_func'):xt('names_team'),()=>{EX.names=EX.names==='team'?'func':'team';xTeam()},'ghost'));
 if(!T){v.replaceChildren(tabs,h('div',{class:'x-card'},xt('loading')));return}
 if(T.err){v.replaceChildren(tabs,h('div',{class:'x-card'},xt('err')+': '+T.err));return}
 const s=T.summary,sum=h('div',{class:'x-tabs'},h('span',{class:'x-chip'},s.active+' '+xt('active')),h('span',{class:'x-chip ok'},s.ok+' '+xt('okc')),
  h('span',{class:'x-chip limited'},s.limited+' '+xt('limited')),s.error?h('span',{class:'x-chip error'},s.error+' '+xt('st_error')):null,h('span',{class:'x-chip sleeping'},s.sleeping+' '+xt('sleeping')));
 if(EX.tab==='universe'){v.replaceChildren(tabs,sum,h('div',{class:'x-card'},xUniverse(T)));return}
 const tile=a=>h('button',{class:'x-tile '+a.state,onclick:()=>xTileModal(a)},h('div',{class:'x-top'},xOrb(a.color,xName(a)[0].toUpperCase()),h('b',{},xName(a)),h('span',{class:'x-dot '+a.state,title:xt('st_'+a.state)})),
  h('div',{class:'x-line'},a.line),h('div',{class:'lab'},xt('st_'+a.state)+(a.reason&&a.state!=='sleeping'?' · '+a.reason:'')));
 const inp=h('input',{class:'x-in w',id:'x-plan-in',placeholder:xt('coord_hint'),enterkeyhint:'go'});
 const go1=async()=>{const q=inp.value.trim();if(!q)return;try{EX.plan=await xapi('/api/team/plan?text='+encodeURIComponent(q))}catch(e){EX.plan={error:e.message}}xTeam()};
 inp.onkeydown=e=>{if(e.key==='Enter')go1()};
 const co=h('div',{class:'x-card'},h('h3',{},xt('coord')),h('div',{class:'x-row'},inp,xBtn(xt('coord_go'),go1)),
  EX.plan?h('div',{class:'x-note'},EX.plan.error||(EX.plan.text+' — '+(EX.plan.needs_approval?xt('needs_appr'):xt('no_appr')))):null);
 const ho=h('div',{class:'x-card'},h('h3',{},xt('handoffs')),T.handoffs.length?T.handoffs.slice(0,8).map(x=>h('div',{class:'x-row'},h('b',{class:'x-l'},(T.tiles.find(t=>t.id===x.agent)||{team:x.agent}).team+(x.tools.length?' · '+x.tools[0]:'')),
  h('span',{class:'x-chip '+(x.ok?'ok':'error')},x.ok?'ok':'hiba'),h('span',{class:'lab'},xago(x.ts)))):h('div',{class:'lab'},xt('no_handoffs')));
 v.replaceChildren(tabs,sum,h('div',{class:'x-tiles'},T.tiles.map(tile)),h('div',{class:'x-stack',style:'margin-top:12px'},co,ho))}
function xUniverse(T){const W=640,C=320,svg=xs('svg',{class:'x-uni',viewBox:'0 0 '+W+' '+W,role:'img','aria-label':'Univerzum'});
 const act=T.tiles.filter(t=>t.active&&t.id!=='alfred'),slp=T.tiles.filter(t=>!t.active),cnt={};for(const x of T.handoffs)cnt[x.agent]=(cnt[x.agent]||0)+1;
 const ring=(arr,r,off)=>arr.map((a,i)=>{const ang=off+i/arr.length*Math.PI*2-Math.PI/2;return {a,x:C+r*Math.cos(ang),y:C+r*Math.sin(ang)}});
 const inner=ring(act,170,0),outer=ring(slp,272,.2);
 for(const n of inner)svg.appendChild(xs('line',{x1:C,y1:C,x2:n.x,y2:n.y,stroke:n.a.color,'stroke-width':1+Math.min(5,(cnt[n.a.id]||0)),opacity:n.a.state==='ok'?.7:.3}));
 for(const n of outer)svg.appendChild(xs('line',{x1:C,y1:C,x2:n.x,y2:n.y,stroke:'currentColor','stroke-width':.5,'stroke-dasharray':'3 5',opacity:.25}));
 const node=(n,r)=>{const g=xs('g',{class:'node',onclick:()=>xTileModal(n.a),tabindex:'0',role:'button','aria-label':xName(n.a)});
  g.appendChild(xs('circle',{cx:n.x,cy:n.y,r:r+6,fill:'transparent'}));
  g.appendChild(xs('circle',{cx:n.x,cy:n.y,r,fill:n.a.color,opacity:n.a.state==='sleeping'?.35:n.a.state==='limited'?.65:1,style:n.a.state==='ok'?'stroke:var(--ok)':'stroke:none','stroke-width':2}));
  g.appendChild(xs('text',{x:n.x,y:n.y+r+12},xName(n.a)));return g};
 for(const n of outer)svg.appendChild(node(n,13));for(const n of inner)svg.appendChild(node(n,19));
 const al=T.tiles.find(t=>t.id==='alfred');svg.appendChild(node({a:al,x:C,y:C},30));return svg}

/* ---------- Világ ---------- */
const LAND=[[[-168,66],[-160,70],[-140,70],[-125,70],[-95,72],[-80,73],[-65,62],[-55,52],[-67,45],[-76,38],[-81,31],[-80,25],[-90,29],[-97,26],[-97,19],[-91,18],[-88,16],[-83,10],[-79,8],[-82,8],[-86,11],[-92,14],[-105,20],[-110,24],[-117,32],[-124,40],[-125,49],[-135,58],[-150,60],[-165,60]],
 [[-73,78],[-60,82],[-30,83],[-20,75],[-22,70],[-40,65],[-50,62],[-55,68],[-68,76]],
 [[-78,8],[-72,12],[-62,10],[-52,5],[-50,0],[-35,-5],[-39,-14],[-41,-22],[-48,-26],[-58,-35],[-65,-41],[-66,-48],[-69,-53],[-74,-52],[-73,-40],[-71,-30],[-70,-18],[-76,-14],[-81,-5],[-80,0]],
 [[-10,36],[-9,43],[-2,44],[-5,48],[2,51],[8,54],[10,57],[5,62],[12,66],[20,70],[30,70],[40,68],[40,60],[30,55],[28,46],[35,45],[28,41],[24,38],[19,40],[13,38],[10,44],[3,43],[-5,36]],
 [[-17,21],[-10,30],[-6,36],[10,37],[20,33],[32,31],[34,28],[43,12],[51,12],[40,-3],[40,-15],[35,-25],[30,-34],[20,-35],[15,-27],[12,-15],[9,-1],[9,4],[-8,4],[-16,12]],
 [[28,41],[35,37],[36,30],[43,13],[55,17],[60,25],[67,25],[73,20],[77,8],[80,15],[88,22],[92,20],[98,10],[104,1],[109,12],[106,21],[120,24],[122,31],[121,38],[127,40],[130,43],[142,52],[155,58],[160,62],[180,66],[180,69],[150,71],[110,77],[80,73],[60,70],[40,68],[40,60],[30,55],[28,46],[35,45]],
 [[114,-22],[122,-18],[130,-12],[137,-12],[142,-11],[146,-19],[153,-26],[150,-37],[141,-38],[131,-31],[115,-34]],
 [[130,31],[135,34],[140,36],[142,40],[141,45],[145,44],[142,38],[139,34],[131,31]],[[-6,50],[1,51],[0,55],[-3,58],[-6,56],[-5,52]],[[95,5],[105,-6],[115,-8],[120,-9],[110,-2],[100,2]]];
const SEVCOL={high:'var(--crit)',medium:'var(--warn)',low:'var(--info)',info:'var(--violet)'};
async function xLoadWorld(){EX.at.world=Date.now();try{EX.world=await xapi('/api/world?type='+encodeURIComponent(EX.wf.type)+'&sev='+EX.wf.sev)}catch(e){EX.world={err:e.message}}if(view==='world')xWorld()}
async function xRefreshWorld(){if(EX.busyW)return;EX.busyW=true;xWorld();try{const r=await xapi('/api/world/refresh',{});toast(r.text,r.ok?'':'warn')}catch(e){toast(e.message,'warn')}EX.busyW=false;await xLoadWorld()}
function xMap(items){const svg=xs('svg',{class:'x-map',viewBox:'0 0 360 180',role:'img','aria-label':xt('world')});
 for(let lon=-150;lon<=150;lon+=30)svg.appendChild(xs('line',{class:'grat',x1:lon+180,y1:0,x2:lon+180,y2:180}));for(let lat=-60;lat<=60;lat+=30)svg.appendChild(xs('line',{class:'grat',x1:0,y1:90-lat,x2:360,y2:90-lat}));
 for(const poly of LAND)svg.appendChild(xs('polygon',{class:'land',points:poly.map(p=>(p[0]+180)+','+(90-p[1])).join(' ')}));
 for(const i of items){const r={high:5,medium:4,low:3}[i.sev]||3;svg.appendChild(xs('circle',{class:'ev'+(EX.wsel===i.id?' sel':''),cx:i.lon+180,cy:90-i.lat,r:r+(EX.wsel===i.id?.6:0),style:'fill:'+(SEVCOL[i.sev]||'var(--violet)'),tabindex:'0',role:'button','aria-label':i.title,onclick:()=>{EX.wsel=i.id;xWorld()}}))}
 return svg}
function xWorldItem(i){const u=xSafeUrl(i.url);return h('div',{class:'x-card x-item'+(EX.wsel===i.id?' open':''),style:'border-left-color:'+(SEVCOL[i.sev]||'var(--line)'),onclick:()=>{EX.wsel=i.id;xWorld()}},
 h('div',{class:'x-ih'},h('span',{class:'x-chip'},i.type),h('b',{},i.title),h('span',{class:'lab'},xago(i.ts))),
 h('div',{class:'x-note',style:'margin-top:6px'},xt('w_rel')+': '+i.rel_label+(i.stale?' · '+xt('w_stale'):'')+(i.detail?' · '+i.detail:'')+' · '+xt('w_sev_'+i.sev)),
 u?h('div',{style:'margin-top:6px'},h('a',{href:u,target:'_blank',rel:'noopener noreferrer'},xt('w_link'))):null)}
function xWorld(){const v=$('v-world');if(xstale('world',60000)&&!EX.busyL){EX.busyL=true;xLoadWorld().finally(()=>{EX.busyL=false})}
 const W=EX.world;if(!W){v.replaceChildren(h('div',{class:'x-card'},xt('loading')));return}if(W.err){v.replaceChildren(h('div',{class:'x-card'},xt('err')+': '+W.err));return}
 const top=h('div',{class:'x-tabs'},xBtn(EX.busyW?xt('refreshing'):xt('refresh'),xRefreshWorld,EX.busyW?'ghost':''),
  h('span',{class:'x-note'},W.fetched?((W.stale?xt('w_cached')+', ':'')+(W.age_hours!=null?W.age_hours+' '+xt('w_hours'):'')):''));
 const chips=h('div',{class:'x-tabs'},h('button',{class:'x-tab'+(EX.wf.type?'':' on'),onclick:()=>{EX.wf.type='';EX.at.world=0;xLoadWorld()}},xt('w_all')),
  W.types.map(tp=>h('button',{class:'x-tab'+(EX.wf.type===tp?' on':''),onclick:()=>{EX.wf.type=tp;EX.at.world=0;xLoadWorld()}},tp)));
 const warn=[];if(W.offline)warn.push(h('div',{class:'x-warnbox'},xt('w_offline')));else if(W.stale&&!W.empty)warn.push(h('div',{class:'x-warnbox'},xt('w_stale')+(W.age_hours!=null?' ('+W.age_hours+' '+xt('w_hours')+')':'')));
 if(W.empty){v.replaceChildren(top,...warn,h('div',{class:'x-card lab'},xt('w_empty')),xSrc(W));return}
 const sel=W.items.find(i=>i.id===EX.wsel);
 xput(v,top,...warn,chips,h('div',{class:'x-card'},xMap(W.items),h('div',{class:'x-note',style:'margin-top:6px'},xt('w_map_note'))),
  sel?h('div',{style:'margin-top:12px'},xWorldItem(sel)):null,h('div',{class:'x-stack',style:'margin-top:12px'},W.items.map(xWorldItem)),h('div',{style:'margin-top:12px'},xSrc(W)))}
function xSrc(W){return h('div',{class:'x-card'},h('h3',{},xt('w_src')),W.sources.map(s=>h('div',{class:'x-row'},h('div',{class:'x-l'},s.label,h('small',{},xt('w_rel')+': '+s.kind+(s.at?' · '+xago(s.at):''))),
 h('span',{class:'x-chip '+(s.ok?'ok':s.ok===false?'error':'')},s.ok?(s.n+''):s.ok===false?(s.err||'hiba'):'—'))))}

/* ---------- Gépház (beállítások, Telegram, titkok, közös memória) ---------- */
const SETG=[['g_ui',[['user.name','text'],['ui.lang','choice',['hu','en']],['ui.view','choice',['team','brain','admin','world']]]],
 ['g_notify',[['notify.quiet.enabled','bool'],['notify.quiet.from','time'],['notify.quiet.to','time'],['notify.dnd','bool'],['notify.game','bool'],['notify.windows','bool'],['notify.telegram','bool']]],
 ['g_power',[['power.keepalive.ac','int'],['power.keepalive.battery','int'],['power.low_battery','int'],['power.allow_big_model','bool']]],
 ['g_mode',[['mode.readonly','bool']]],
 ['g_brief',[['digest.enabled','bool'],['digest.time','time'],['evening.enabled','bool'],['evening.time','time']]],
 ['g_models',[['model.quick','text'],['model.normal','text'],['model.big','text'],['model.vision','text'],['model.auto','bool'],['model.online','bool']]],
 ['g_bg',[['ultron.enabled','bool'],['update.auto_download','bool'],['jerome.music_dir','text'],['mcp.readonly','bool']]],
 ['g_world',[['world.offline','bool'],['world.auto','bool']]]];
async function xLoadSettings(){EX.at.settings=Date.now();try{const [s,b,p,tg,m]=await Promise.all([xapi('/api/settings'),xapi('/api/boot'),xapi('/api/power').catch(()=>({})),xapi('/api/telegram').catch(()=>null),xapi('/api/memory').catch(()=>null)]);
 EX.set=s;EX.boot=b;EX.power=p;EX.tg=tg;EX.mem=m;try{EX.perm=await xapi('/api/permissions')}catch(e){EX.perm=null}try{EX.sec=await xapi('/api/security')}catch(e){EX.sec=null}const l=s.settings['ui.lang'];if(l&&l.value!==EX.lang){EX.lang=l.value;xApplyLang()}}catch(e){EX.set={err:e.message}}
 if(view==='settings')xSettings(true);xTgPoll()}
function xTgPoll(){clearInterval(EX.tgTimer);EX.tgTimer=null;if(view==='settings'&&EX.tg&&EX.tg.pairing&&EX.tg.pairing.active){EX.tgTimer=setInterval(async()=>{if(view!=='settings'||document.hidden)return;try{EX.tg=await xapi('/api/telegram');if(!EX.tg.pairing.active){clearInterval(EX.tgTimer);EX.tgTimer=null}xSettings(true)}catch(e){}},3000)}}
async function xSave(key,val){try{await xapi('/api/settings',{key,value:val});toast(xt('saved'),'')}catch(e){toast(e.message,'warn')}await xLoadSettings()}
function xSetRow(key,kind,opts){const S=EX.set.settings[key];if(!S)return null;const label=EX.lang==='en'?(SETLBL_EN[key]||S.label):S.label,val=S.value;let ctl;
 if(kind==='bool'){const on=val==='1';ctl=h('button',{class:'x-sw'+(on?' on':''),role:'switch','aria-checked':String(on),'aria-label':label,onclick:()=>xSave(key,on?'0':'1')})}
 else if(kind==='choice'){ctl=h('select',{class:'x-in',onchange:e=>xSave(key,e.target.value)},opts.map(o=>h('option',{value:o,selected:o===val},o)))}
 else if(kind==='time'){ctl=h('input',{class:'x-in',type:'time',value:val,onchange:e=>{if(e.target.value)xSave(key,e.target.value)}})}
 else if(kind==='int'){ctl=h('input',{class:'x-in',type:'number',inputmode:'numeric',value:val,style:'width:96px',onchange:e=>xSave(key,e.target.value)})}
 else{ctl=h('input',{class:'x-in',type:'text',value:val,autocapitalize:'off',spellcheck:'false',onchange:e=>xSave(key,e.target.value)})}
 return h('div',{class:'x-row'},h('div',{class:'x-l'},label,key==='ui.lang'?h('small',{},xt('lang_note')):key==='mode.readonly'&&val==='1'?h('small',{},xt('ro_warn')):null),ctl)}
function xSecretRow(name){const has=EX.set.secrets[name],inp=h('input',{class:'x-in w',type:'password',autocomplete:'off',placeholder:xt('secret_ph')});
 const save=async()=>{const v=inp.value.trim();if(!v)return;try{await xapi('/api/secret',{name,value:v});inp.value='';toast(xt('saved'),'')}catch(e){toast(e.message,'warn')}xLoadSettings()};
 return h('div',{class:'x-row'},h('div',{class:'x-l'},name,h('small',{},has?xt('tg_set'):xt('tg_unset'))),inp,xBtn(xt('save'),save,'ghost'),has?xSure(xt('del'),async()=>{try{await xapi('/api/secret',{name,delete:true})}catch(e){toast(e.message,'warn')}xLoadSettings()}):null)}
function xTgCard(){const tg=EX.tg;if(!tg)return null;const S=EX.set.settings,mode=S['telegram.mode']?S['telegram.mode'].value:'off';
 const sel=h('select',{class:'x-in',onchange:e=>xSave('telegram.mode',e.target.value)},['off','notify','command'].map(o=>h('option',{value:o,selected:o===mode},xt('tg_'+o))));
 const rows=[h('div',{class:'x-row'},h('div',{class:'x-l'},xt('tg_mode')),sel),xSecretRow('telegram.token'),xSetRow('telegram.details','bool')];
 const pr=tg.pairing||{};
 rows.push(h('div',{class:'x-row'},h('div',{class:'x-l'},xt('tg_allow'),h('small',{},(tg.allow&&tg.allow.length)?'':'—')),(tg.allow_ids||[]).map((id,i)=>h('span',{class:'x-row',style:'border:0;padding:0;min-height:0'},h('span',{class:'x-chip'},tg.allow[i]),
  xSure(xt('tg_remove'),async()=>{try{await xapi('/api/telegram/pair',{action:'remove',id});}catch(e){toast(e.message,'warn')}xLoadSettings()})))));
 if(EX.tgCode&&pr.active)rows.push(h('div',{class:'x-row',style:'display:block'},h('div',{class:'x-note'},xt('tg_code')),h('div',{class:'x-code'},EX.tgCode)));
 for(const p of pr.pending||[])rows.push(h('div',{class:'x-row'},h('div',{class:'x-l'},xt('tg_pending')+': …'+String(p.id).slice(-3)),
  xBtn(xt('approve'),async()=>{try{await xapi('/api/telegram/pair',{action:'approve',id:p.id});EX.tgCode=''}catch(e){toast(e.message,'warn')}xLoadSettings()},'ok'),
  xBtn(xt('dismiss'),async()=>{try{await xapi('/api/telegram/pair',{action:'reject',id:p.id})}catch(e){toast(e.message,'warn')}xLoadSettings()},'ghost')));
 rows.push(h('div',{class:'x-row'},xBtn(xt('tg_pair'),async()=>{try{const r=await xapi('/api/telegram/pair',{action:'start'});EX.tgCode=r.code;await xLoadSettings()}catch(e){toast(e.message,'warn')}},'ghost'),
  xBtn(xt('tg_test'),async()=>{try{const r=await xapi('/api/telegram/pair',{action:'test'});toast(r.text,'')}catch(e){toast(e.message,'warn')}},'ghost')));
 rows.push(h('div',{class:'x-note'},xt('tg_note')));
 return h('div',{class:'x-card'},h('h3',{},xt('g_tg')),rows)}
function xMemCard(){const M=EX.mem;if(!M)return null;const ns=h('select',{class:'x-in',id:'x-mem-ns'},['general','work','finance'].map(n=>h('option',{value:n},xt('ns_'+n)))),inp=h('input',{class:'x-in w',id:'x-mem-in',placeholder:xt('mem_ph'),maxlength:'600'});
 const add=async()=>{const t=inp.value.trim();if(!t)return;try{await xapi('/api/memory/add',{ns:ns.value,text:t});inp.value=''}catch(e){toast(e.message,'warn')}xLoadSettings()};
 const row=(m,pending)=>h('div',{class:'x-row'},h('span',{class:'x-chip'},xt('ns_'+m.ns)),h('div',{class:'x-l'},m.text,h('small',{},m.agent+' · '+xago(m.ts))),
  pending?xBtn(xt('approve'),async()=>{try{await xapi('/api/memory/approve',{id:m.id})}catch(e){toast(e.message,'warn')}xLoadSettings()},'ok'):null,
  xSure(xt('del'),async()=>{try{await xapi('/api/memory/delete',{id:m.id,confirm:true})}catch(e){toast(e.message,'warn')}xLoadSettings()}));
 const items=M.items.filter(i=>i.status==='approved');
 return h('div',{class:'x-card'},h('h3',{},xt('g_mem')),h('div',{class:'x-note',style:'margin-bottom:8px'},xt('mem_note')),
  M.pending.length?h('div',{},h('b',{},xt('mem_pending')),M.pending.map(m=>row(m,true))):null,items.map(m=>row(m,false)),
  h('div',{class:'x-row'},ns,inp,xBtn(xt('mem_add'),add)))}
function xSecCard(){const S=EX.sec;if(!S)return null;const st=S.status||{},c=S.counts||{},enc=Object.values(c).reduce((a,v)=>a+(v.encrypted||0),0),pl=Object.values(c).reduce((a,v)=>a+(v.plain||0),0);
 const lab=st.key_file?(st.usable?xt('sec_on'):xt('sec_broken')):xt('sec_off'),cls=st.key_file?(st.usable?'ok':'error'):'';
 const rows=[h('div',{class:'x-row'},h('div',{class:'x-l'},xt('g_sec'),h('small',{},xt('sec_counts')+': '+enc+' / '+pl)),h('span',{class:'x-chip '+cls},lab)),h('div',{class:'x-note'},st.error||xt('sec_note'))];
 if(EX.secCode)rows.push(h('div',{class:'x-row',style:'display:block'},h('div',{class:'x-note',style:'color:var(--warn)'},xt('sec_code')),h('div',{class:'x-code',style:'font-size:19px;letter-spacing:1px;word-spacing:4px;line-height:1.6;font-family:ui-monospace,Consolas,monospace;user-select:all'},EX.secCode.split('-').join(' - ')),xBtn(xt('sec_done'),()=>{EX.secCode='';xSettings(true)},'ok')));
 else if(!st.key_file)rows.push(st.available?h('div',{class:'x-row'},xSure(xt('sec_enable'),async()=>{try{const r=await xapi('/api/security/enable',{confirm:true});EX.secCode=r.code}catch(e){toast(e.message,'warn')}xLoadSettings()})):h('div',{class:'x-note'},xt('sec_unavail')));
 return h('div',{class:'x-card'},h('h3',{},xt('g_sec')),rows)}
function xPermCard(){const P=EX.perm;if(!P||!P.tools)return null;const flt=h('input',{class:'x-in w',id:'x-perm-f',placeholder:xt('perm_filter'),value:EX.permF||'',oninput:e=>{EX.permF=e.target.value;xSettings(true)}});
 const q=(EX.permF||'').toLowerCase(),list=P.tools.filter(t=>!q||t.tool.toLowerCase().includes(q)||String(t.description).toLowerCase().includes(q));
 const set=async(tool,act)=>{try{if(act)await xapi('/api/permissions/set',{tool,action:act});else await xapi('/api/permissions/revoke',{tool});toast(xt('saved'),'')}catch(e){toast(e.message,'warn')}xLoadSettings()};
 const row=t=>{const opts=[['',xt('perm_none')],['allow',xt('pa_allow')],['notify',xt('pa_notify')],['approve',xt('pa_approve')],['deny',xt('pa_deny')]].filter(([a])=>!a||a==='deny'||({allow:1,notify:2,approve:3}[a]>=t.min));
  const sel=t.fixed?null:h('select',{class:'x-in','aria-label':t.tool,onchange:e=>set(t.tool,e.target.value)},opts.map(([a,l])=>h('option',{value:a,selected:(t.rule||'')===a},l)));
  const cls=t.level===null?'error':t.level===3?'warn':t.level===2?'':'ok';
  return h('div',{class:'x-row'},h('div',{class:'x-l'},t.tool,h('small',{},t.description+' · '+xt('perm_default')+': '+t.default_name)),h('span',{class:'x-chip '+cls},t.level_name),sel)};
 return h('div',{class:'x-card'},h('h3',{},xt('g_perm')),h('div',{class:'x-note',style:'margin-bottom:8px'},xt('perm_note')),
  h('div',{class:'x-row'},flt,h('a',{class:'x-btn ghost',href:'/api/permissions?format=md',target:'_blank',rel:'noopener'},xt('perm_md'))),list.slice(0,200).map(row))}
function xSettings(force){const v=$('v-settings');if(xstale('settings',30000)&&!EX.busyS){EX.busyS=true;xLoadSettings().finally(()=>{EX.busyS=false})}
 if(!force&&xfocusIn('v-settings'))return;const S=EX.set;
 if(!S){v.replaceChildren(h('div',{class:'x-card'},xt('loading')));return}if(S.err){v.replaceChildren(h('div',{class:'x-card'},xt('err')+': '+S.err));return}
 const b=EX.boot||{},p=EX.power||{};
 const sys=h('div',{class:'x-card'},h('h3',{},xt('g_sys')),
  h('div',{class:'x-row'},h('div',{class:'x-l'},xt('version')),h('span',{class:'x-chip'},b.version||'?')),
  h('div',{class:'x-row'},h('div',{class:'x-l'},'Boot'),h('span',{class:'x-chip '+(b.level==='fail'?'error':b.level==='warn'?'warn':'ok')},xt('lvl_'+(b.level||'ok')))),
  (b.events||[]).map(e=>h('div',{class:'x-note'},'• '+e.text)),
  p.state?h('div',{class:'x-row'},h('div',{class:'x-l'},xt('power_state'),h('small',{},p.reason||'')),h('span',{class:'x-chip'},p.state)):null);
 const groups=SETG.map(([g,rows])=>h('div',{class:'x-card'},h('h3',{},xt(g)),rows.map(([k,kind,opts])=>xSetRow(k,kind,opts))));
 const other=Object.keys(S.secrets||{}).filter(n=>!['telegram.token','github.token','backup.password'].includes(n));
 v.replaceChildren(h('div',{class:'x-stack'},sys,groups,xIntegCard(),xW13Card(),xMerlegCard(),xUpdCard(),xTgCard(),h('div',{class:'x-card'},h('h3',{},xt('g_secrets')),other.map(xSecretRow)),xSecCard(),xPermCard(),xMemCard()))}
Object.assign(RENDER,{inbox:xInbox,brief:xBrief,team:xTeam,world:xWorld,settings:xSettings});
setInterval(()=>{if(!document.hidden&&xstale('inbox',20000))xLoadInbox()},10000);xLoadInbox();
document.addEventListener('keydown',e=>{if(e.key==='Escape'){const m=document.querySelector('.x-modal-bg');if(m)m.remove();const s=document.querySelector('.x-sheet-bg');if(s)xSheet()}});
xapi('/api/settings').then(s=>{const l=s.settings&&s.settings['ui.lang'];if(l&&l.value!==EX.lang){EX.lang=l.value;xApplyLang()}}).catch(()=>{});
'''
