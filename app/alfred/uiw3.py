"""W3 maradék: Tudásbázisok (W3.4, K14), első indítási varázsló (W3.3), kontroller-navigáció és képernyő-billentyűzet
(W3.5, A24/A30), Sasfészek-munkafelület: gyorsparancsok + legfeljebb 5 kedvenc ügynökönként (W3.9, A36).
Minden adatból származó szöveg textContent-tel (h()); külső link csak https, új lapon, noopener."""

W3_CSS = r'''
.kb-bar{height:6px;border-radius:4px;background:var(--soft);overflow:hidden;margin:6px 0 2px}.kb-bar>i{display:block;height:100%;width:0;background:var(--acc);transition:width .6s}
.kb-quota{margin:8px 0 4px}.kb-grp h4{margin:14px 0 4px;font-size:13px;color:var(--dim);font-weight:600;text-transform:uppercase;letter-spacing:.04em}
.kb-row{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center}.kb-main{display:flex;gap:12px;align-items:flex-start;flex:1 1 320px;min-width:0;cursor:pointer}
.kb-main input[type=checkbox]{width:20px;height:20px;flex:none;margin-top:2px}.kb-main .x-l{flex:1;min-width:0}.kb-acts{display:flex;gap:8px;align-items:center;flex:none;flex-wrap:wrap}
.kb-go{display:flex;justify-content:flex-end;align-items:center;gap:12px;margin-top:14px;flex-wrap:wrap}.kb-go span{color:var(--dim);font-size:13px}
@media(max-width:600px){.kb-acts{padding-left:32px}.kb-go{justify-content:space-between}}
/* W3.5: jól látható fókusz (kontroller / billentyűzet) */
body.pad-nav :focus,body.pad-nav .pad-cur{outline:3px solid var(--amber)!important;outline-offset:3px!important}
body.kb-open .nav,body.kb-open #navs{display:none!important}
/* varázsló */
.w-bg{position:fixed;inset:0;z-index:95;background:var(--scrim);display:grid;place-items:center;padding:16px}
.w-box{background:var(--card);color:var(--ink);border-radius:26px;width:min(560px,100%);padding:26px;box-shadow:0 24px 70px var(--black-a35)}
.w-box h2{margin:0 0 6px;font-size:26px;font-weight:600}.w-box p{color:var(--dim);line-height:1.5;margin:6px 0 14px}
.w-steps{display:flex;gap:6px;margin-bottom:18px}.w-steps i{flex:1;height:4px;border-radius:3px;background:var(--line)}.w-steps i.on{background:var(--ink)}
.w-st{display:flex;align-items:center;gap:10px;padding:12px 14px;border-radius:14px;background:var(--soft);margin:8px 0;font-size:14.5px}
.w-st b{min-width:22px}.w-acts{display:flex;justify-content:space-between;gap:10px;margin-top:20px}
.w-box input{width:100%;height:46px;border-radius:12px;border:1px solid var(--line);background:var(--soft);color:var(--ink);padding:0 14px;font-size:16px}
/* A36 gyorsparancsok */
.q-list{display:grid;gap:6px;margin-top:6px}
.q-row{display:flex;align-items:center;gap:8px}
.q-row button.q{flex:1;text-align:left;padding:10px 12px;border-radius:12px;background:var(--soft);color:var(--ink);font-size:14px}
.q-row button.q small{display:block;color:var(--dim);font-size:12px}
.x-modal{max-height:86vh;overflow:auto}
.q-row button.star{width:40px;height:40px;border-radius:50%;font-size:18px;color:var(--dim)}.q-row button.star.on{color:var(--amber)}
'''

W3_JS = r'''
/* ===== W3.4 Tudásbázisok ===== */
const KB={d:null};
(()=>{VIEWS.push(['kb','Tudásbázisok','kb']);const s=document.createElement('section');s.className='view';s.id='v-kb';$('v-agents').after(s);
 IC.kb=['M4 4h7a3 3 0 0 1 3 3v13a2 2 0 0 0-2-2H4z','M20 4h-7a3 3 0 0 0-3 3v13a2 2 0 0 1 2-2h8z'];
 const b=h('button',{class:'nb nsec',id:'nb-kb','aria-label':'Tudásbázisok',onclick:()=>go('kb')},ico('kb',21),h('span',{class:'tip'},'Tudásbázisok'));$('navs').insertBefore(b,$('nb-more'))})();
async function kbLoad(){try{KB.d=await xapi('/api/knowledge')}catch(e){KB.d={err:e.message}}if(view==='kb')kbRender()}
function kbRender(){const v=$('v-kb');if(!KB.d){v.replaceChildren(h('div',{class:'x-card'},'Betöltés…'));kbLoad();return}
 const D=KB.d;if(D.err){v.replaceChildren(h('div',{class:'x-card'},'Nem érhető el: '+D.err));return}
 const msg=h('div',{class:'x-note'});const say2=(ok,t)=>{msg.textContent=(ok?'✓ ':'✗ ')+t};
 const act=async(p,b)=>{try{const r=await xapi(p,b);say2(true,r.text||'Kész');KB.d=null;setTimeout(kbRender,900)}catch(e){say2(false,e.status===409?'Csak olvasás mód: tiltott':e.message)}};
 const inp=h('input',{class:'x-in',placeholder:'pl. E:\\zim\\wikipedia_hu_all_nopic_2026-10.zim',style:'flex:1;min-width:0'});
 const list=D.items.length?D.items.map(z=>h('div',{class:'x-row'},h('div',{class:'x-l'},z.name,h('small',{},z.mb.toLocaleString('hu-HU')+' MB')),
   xBtn('Eltávolítás',()=>{if(confirm('Eltávolítod a(z) '+z.name+' tudásbázist? A fájl törlődik a gépről.'))act('/api/knowledge/remove',{name:z.name,confirm:true})},'ghost'))):
  [h('div',{class:'x-note'},'Még nincs tudásbázis. Adj hozzá egy ZIM-fájlt (lent), vagy tölts le a lenti listából.')];
 v.replaceChildren(h('div',{class:'x-stack'},
  h('div',{class:'x-card'},h('h3',{},'Tudásbázisok (offline)'),h('div',{class:'x-note'},'A Rose ezekből internet nélkül is forrással válaszol. Hely: '+D.dir),
   h('div',{class:'x-row'},h('div',{class:'x-l'},'Kiwix-kiszolgáló',h('small',{},D.installed?'telepítve':'nincs telepítve – menu.cmd → K')),
    h('span',{class:'x-chip '+(D.running?'ok':'')},D.running?'fut':'nem fut'),D.installed&&!D.running?xBtn('Indítás',()=>act('/api/knowledge/start',{})):null),list,msg),
  h('div',{class:'x-card'},h('h3',{},'Hozzáadás fájlból vagy pendrive-ról'),h('div',{class:'x-note'},'Másolat készül a tudásbázis-mappába; csak valódi ZIM-fájl fogadható el.'),
   h('div',{style:'display:flex;gap:8px;margin-top:8px'},inp,xBtn('Hozzáadás',()=>{if(inp.value.trim())act('/api/knowledge/add',{path:inp.value.trim()})}))),
  kbDlCard(D.download,act)))}
const KBST={queued:'sorban',resolving:'keresés…',downloading:'letöltés',waiting:'vár',verifying:'ellenőrzés',paused:'szünetel',error:'hiba',consent:'elfogadásra vár',done:'kész'};
const gbf=b=>(b/1073741824).toLocaleString('hu-HU',{maximumFractionDigits:b<1073741824?2:1})+' GB';
function kbDlCard(dl,act){if(!dl)return null;if(!KB.sel){KB.sel=new Set(dl.catalog.filter(c=>!c.installed).map(c=>c.id))}
 const quota=dl.quota_gb*1073741824,pct=Math.min(100,dl.used/quota*100);
 const sumSel=()=>dl.catalog.filter(c=>KB.sel.has(c.id)&&!c.installed&&!(c.job&&KBA.has(c.job.state))).reduce((a,c)=>a+c.approx_gb,0);
 const sumEl=h('span',{});const upd=()=>{sumEl.textContent='Kijelölve kb. '+sumSel().toLocaleString('hu-HU',{maximumFractionDigits:1})+' GB'};upd();
 const groups=[...new Set(dl.catalog.map(c=>c.group))];
 const row=c=>{const j=c.job,st=j?j.state:'';const busy=KBA.has(st);
  const cb=h('input',{type:'checkbox','aria-label':c.name});cb.checked=KB.sel.has(c.id);cb.disabled=busy||!!c.installed;cb.onchange=()=>{cb.checked?KB.sel.add(c.id):KB.sel.delete(c.id);upd()};
  const info=[c.desc+' · kb. '+c.approx_gb.toLocaleString('hu-HU')+' GB'];
  if(c.installed)info.push('telepítve: '+c.installed);
  const prog=h('div',{class:'kb-bar'},h('i',{'data-kb':c.id}));const meta=h('small',{'data-kbm':c.id});
  const btns=[];if(j){if(busy)btns.push(xBtn('Szünet',()=>act('/api/knowledge/job',{id:c.id,action:'pause'}),'ghost'));
   if(st==='paused'||st==='error')btns.push(xBtn('Folytatás',()=>act('/api/knowledge/job',{id:c.id,action:'resume'})));
   if(st==='consent')btns.push(xBtn('Elfogadom',()=>{if(confirm('A Kiwix ehhez a fájlhoz nem közölt ellenőrzőösszeget. Ennek ellenére telepíted?'))act('/api/knowledge/job',{id:c.id,action:'accept'})}));
   if(st!=='done')btns.push(xBtn('Mégse',()=>{if(confirm('Megszakítod? A félkész fájl törlődik.'))act('/api/knowledge/job',{id:c.id,action:'cancel'})},'ghost'))}
  if(c.installed&&!busy&&st!=='consent')btns.push(xBtn('Frissítés keresése',()=>act('/api/knowledge/fetch',{ids:[c.id]}),'ghost'));
  const el=h('div',{class:'x-row kb-row'},h('label',{class:'kb-main'},cb,h('div',{class:'x-l'},c.name,h('small',{},info.join(' · ')),j&&st!=='done'?prog:null,j&&st!=='done'?meta:null)),
   h('div',{class:'kb-acts'},j?h('span',{class:'x-chip '+(st==='done'?'ok':st==='error'?'error':st==='consent'?'warn':'')},KBST[st]||st):null,...btns));kbProg(c);return el};
 KB.sig=kbSig(dl);
 return h('div',{class:'x-card',id:'kb-dl'},h('h3',{},'Letölthető tudásbázisok'),
  h('div',{class:'x-note'},'Forrás: a Kiwix hivatalos tárhelye (download.kiwix.org), sha256-ellenőrzéssel. A letöltés a háttérben fut, játék közben és akkun szünetel. Régebbi változatot nem töröl magától.'),
  h('div',{class:'kb-quota'},h('div',{class:'kb-bar'},h('i',{style:'width:'+pct.toFixed(1)+'%'})),
   h('small',{},'Felhasználva '+gbf(dl.used)+' / '+dl.quota_gb+' GB'+(dl.free!=null?' · szabad a lemezen: '+gbf(dl.free):''))),
  ...groups.map(g=>h('div',{class:'kb-grp'},h('h4',{},g),...dl.catalog.filter(c=>c.group===g).map(row))),
  h('div',{class:'kb-go'},sumEl,xBtn('Kijelöltek letöltése',()=>{const ids=[...KB.sel].filter(i=>{const c=dl.catalog.find(x=>x.id===i);return c&&!c.installed});if(ids.length)act('/api/knowledge/fetch',{ids})})))}
const KBA=new Set(['queued','resolving','downloading','waiting','verifying']);
const kbSig=dl=>dl.catalog.map(c=>c.id+':'+(c.job?c.job.state+(c.job.reason||''):'')+':'+c.installed).join('|');
function kbProg(c){setTimeout(()=>{const j=c.job;if(!j)return;const i=document.querySelector('[data-kb="'+c.id+'"]'),m=document.querySelector('[data-kbm="'+c.id+'"]');
 const p=j.size?Math.min(100,j.done/j.size*100):0;if(i)i.style.width=p.toFixed(1)+'%';
 if(m){let t=j.size?gbf(j.done)+' / '+gbf(j.size)+' ('+p.toFixed(0)+'%)':'';if(j.bps>0){t+=' · '+(j.bps/1048576).toFixed(1)+' MB/s';const r=(j.size-j.done)/j.bps;t+=' · még kb. '+(r>5400?(r/3600).toFixed(1)+' óra':Math.ceil(r/60)+' perc')}
  if(j.reason)t+=(t?' · ':'')+j.reason;m.textContent=t}},0)}
setInterval(async()=>{if(view!=='kb'||!KB.d||!KB.d.download||document.hidden)return;const dl=KB.d.download;if(!dl.active&&!dl.catalog.some(c=>c.job&&c.job.state==='verifying'))return;
 try{const d=await xapi('/api/knowledge');if(d.download&&kbSig(d.download)===KB.sig){KB.d=d;d.download.catalog.forEach(kbProg)}else{KB.d=d;kbRender()}}catch(e){}},2000);
RENDER.kb=kbRender;
/* ===== W3.3 első indítási varázsló (valós állapotokkal) ===== */
const WZ={step:0,data:{}};
async function wzCheck(){try{const s=await xapi('/api/settings');const o=s.settings&&s.settings['ui.onboarded'];if(o&&o.value==='1')return;WZ.name=(s.settings['user.name']||{}).value||'';wzShow()}catch(e){}}
async function wzDone(){try{await xapi('/api/settings',{key:'ui.onboarded',value:'1'})}catch(e){}const b=document.querySelector('.w-bg');if(b)b.remove()}
async function wzShow(){const old=document.querySelector('.w-bg');if(old)old.remove();
 const steps=['Üdv','Munkastílus','Beszerzés','Modell','Hang','Szolgáltatások','Biztonság','Telefon'];const k=WZ.step;
 const bar=h('div',{class:'w-steps'},steps.map((_,i)=>h('i',{class:i<=k?'on':''})));
 const st=(ok,t)=>h('div',{class:'w-st'},h('b',{},ok?'✓':'•'),t);let body=[];
 if(k===0){const inp=h('input',{value:WZ.name||'',placeholder:'pl. Péter',maxlength:40});WZ.inp=inp;
  body=[h('h2',{},'Szia! Én az Alfréd vagyok.'),h('p',{},'Helyben futó asszisztensed vagyok: a teendőid, a naptárad, a leveleid és a fájljaid ezen a gépen maradnak. Hogyan szólítsalak?'),inp]}
 else if(k===1){body=await wzStyleStep()}
 else if(k===2){body=await wzBuyStep()}
 else if(k===3){const S=(D&&D.state)||{},bn=S.banner||{};body=[h('h2',{},'A helyi modell'),h('p',{},'A gondolkodást a gépen futó modell (Ollama) végzi.'),
  st(!!bn.model,bn.model?'Betöltve: '+bn.model:'Most nincs betöltve – az első kérdésnél betöltöm. Ha lassú: menu.cmd → 7 (integrált GPU).')]}
 else if(k===4){let v={};try{v=await xapi('/api/voice')}catch(e){}body=[h('h2',{},'Hang'),h('p',{},'Nyomva tartott mikrofon vagy F9: beszélhetsz hozzám. Minden helyben fut.'),
  st(v.stt,v.stt?'Beszédfelismerés kész ('+v.model+')':'Beszédfelismerés nincs telepítve – menu.cmd → 9'),st(v.tts,v.tts?'Felolvasás kész':'Felolvasás nincs telepítve – menu.cmd → 9')]}
 else if(k===5){let I={status:[]};try{I=await xapi('/api/integrations')}catch(e){}const on=I.status.filter(s=>s.enabled).map(s=>s.label);
  body=[h('h2',{},'Levél, naptár, feladatok'),h('p',{},'Gmail, iCloud, Google/Outlook-naptár, Todoist, Trello: a Gépház → Integrációk alatt kötheted be, alkalmazásjelszóval vagy tokennel.'),
   st(on.length>0,on.length?'Bekötve: '+on.join(', '):'Még nincs bekötve semmi.'),xBtn('Megnyitom az Integrációkat',()=>{wzDone();go('settings')},'ghost')]}
 else if(k===6){let s={};try{s=await xapi('/api/security')}catch(e){}const on=s.status&&s.status.key_file;
  body=[h('h2',{},'Biztonság'),h('p',{},'Törlés, küldés és külső művelet csak a jóváhagyásoddal történik. A jegyzetek és a memória titkosíthatók is (a Windows védi a kulcsot).'),
   st(!!on,on?'Titkosítás BE':'Titkosítás KI – a Gépház → Biztonság alatt kapcsolható be (egyszer kapsz egy helyreállító kódot: írd le!)')]}
 else{body=[h('h2',{},'Telefonról is'),h('p',{},'A Tailscale-lel a telefonodról is elérsz, a saját hálózatodon belül.'),h('p',{},'Indítás: menu.cmd → 5 (HTTPS) vagy 6 (PIN), és nyisd meg a kiírt címet a telefonon.'),
  h('p',{},'Tipp: a tálcán az „A” ikon, Ctrl+Alt+A megnyit, az asztalon „Alfréd” és „Alfréd frissítése”.')]}
 const next=async()=>{if(k===0&&WZ.inp){const n=WZ.inp.value.trim();if(n)try{await xapi('/api/settings',{key:'user.name',value:n})}catch(e){}}
  if(k===1&&WZ.saveStyle)await WZ.saveStyle();if(k===2&&WZ.saveBuy)await WZ.saveBuy();
  if(k>=7){wzDone();toast('Kész! Kérdezz bármit. A következő lépéseket a Gép és ügynökök → Ügynökök oldalon a „Bekapcsolási útvonal” mutatja.');return}WZ.step++;wzShow()};
 const box=h('div',{class:'w-box',role:'dialog','aria-modal':'true'},bar,body,h('div',{class:'w-acts'},xBtn('Kihagyom',()=>wzDone(),'ghost'),
  h('div',{style:'display:flex;gap:8px'},k>0?xBtn('Vissza',()=>{WZ.step--;wzShow()},'ghost'):null,xBtn(k>=7?'Kezdjük':'Tovább',next))));
 document.body.appendChild(h('div',{class:'w-bg'},box))}
setTimeout(wzCheck,1200);
/* ===== W3.5 képernyő-billentyűzet: a fókuszban lévő mező látható marad (visualViewport) ===== */
if(window.visualViewport){const vv=visualViewport;const f=()=>{const open=vv.height<innerHeight*0.78;document.body.classList.toggle('kb-open',open);
  const a=document.activeElement;if(open&&a&&/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName))setTimeout(()=>a.scrollIntoView({block:'center',behavior:'smooth'}),60)};
 vv.addEventListener('resize',f);document.addEventListener('focusin',()=>setTimeout(f,250))}
/* ===== W3.5 kontroller-navigáció (Gamepad API): D-pad/bal kar = kijelölés, jobb kar = görgetés, A = választ, B = vissza,
   LB/RB = előző/következő nézet. (A Y gomb a push-to-talk, lásd a hang részt.)
   3.61: csak SZABVÁNYOS kiosztású kontroller; a karok nyugalmi helyzete kalibrálva (a Legion Go egyes eszközei nyugalomban is
   kitérést jeleznek); a tartósan „beragadt” irány nem lépked; szövegmezőt csak az A gomb aktivál (különben felugrana a billentyűzet). ===== */
const PADN={prev:{},t:0,rest:{},cur:null,held:0};
const isText=e=>e&&(e.tagName==='TEXTAREA'||e.tagName==='INPUT'&&!/^(checkbox|radio|button|submit|range|color|file)$/i.test(e.type||'text'));
function padFocusables(){const m=document.querySelector('.w-bg,.x-modal-bg,.t-modal-bg,.t-pop');const root=m||document;
 return [...root.querySelectorAll('button,a[href],input,select,textarea,[tabindex="0"]')].filter(e=>!e.disabled&&!e.closest('[inert]')&&e.offsetParent!==null&&e.getBoundingClientRect().width>0)}
function padMark(e){if(PADN.cur&&PADN.cur!==e)PADN.cur.classList.remove('pad-cur');PADN.cur=null;
 if(isText(e)){const a=document.activeElement;if(a&&a!==document.body&&a.blur)a.blur();e.classList.add('pad-cur');PADN.cur=e}else e.focus({preventScroll:true});
 e.scrollIntoView({block:'nearest',inline:'nearest'})}
function padMove(dx,dy){const els=padFocusables();if(!els.length)return;const a=PADN.cur&&PADN.cur.isConnected?PADN.cur:document.activeElement;const cur=a&&els.includes(a)?a:null;
 if(!cur){const main=els.find(e=>!e.closest('nav,#navs,header,.top')&&!isText(e))||els[0];padMark(main);return}
 const C=els.filter(e=>e!==cur).map(e=>[e,e.getBoundingClientRect()]),r=cur.getBoundingClientRect(),g=padReg(cur);
 const best=padNext(r,C.filter(x=>g.contains(x[0])),dx,dy,cur)||padNext(r,C,dx,dy,cur);if(best)padMark(best)}
/* U6: előbb a saját területen belül lép (oldalsáv, fejléc, nézet), csak onnan kifelé – így a lefelé lépés nem csúszik át a menübe */
const padReg=e=>e.closest('#nav80,nav,header,.top,.view,.main')||document.body;
/* U6: térbeli lépés élek szerint – előbb a teljesen abban az irányban lévő elemek (rés + oldalirányú eltérés, átfedés = 0),
   így a különböző szélességű gombok (címkék, eszközchipek) sem maradnak ki; ha nincs ilyen, a régi középpont-szabály */
function padNext(r,C,dx,dy,cur){const cx=r.left+r.width/2,cy=r.top+r.height/2;let best=null,bd=1e9;
 for(const [e,q] of C){const nest=cur&&(cur.contains(e)||e.contains(cur));   // egymásba ágyazott (kártya és a gombja): a kezdő élhez mérünk
  const gap=nest?(dx>0?q.left-r.left:dx<0?r.right-q.right:dy>0?q.top-r.top:r.bottom-q.bottom):dx>0?q.left-r.right:dx<0?r.left-q.right:dy>0?q.top-r.bottom:r.top-q.bottom;if(nest?gap<1:gap<-2)continue;
  const side=dx?Math.max(0,Math.max(r.top,q.top)-Math.min(r.bottom,q.bottom)):Math.max(0,Math.max(r.left,q.left)-Math.min(r.right,q.right));
  const c=dx?Math.abs(q.top+q.height/2-cy):Math.abs(q.left+q.width/2-cx),d=Math.max(0,gap)+side*2.5+c*.1;if(d<bd){bd=d;best=e}}
 if(best)return best;
 for(const [e,q] of C){const vx=q.left+q.width/2-cx,vy=q.top+q.height/2-cy;
  if(dx&&Math.sign(vx)!==dx||dy&&Math.sign(vy)!==dy)continue;const along=dx?Math.abs(vx):Math.abs(vy),side=dx?Math.abs(vy):Math.abs(vx),d=along+side*2.5;if(d<bd){bd=d;best=e}}
 return best}
function padView(d){const ids=VIEWS.map(v=>v[0]);const i=ids.indexOf(view);go(ids[(i+d+ids.length)%ids.length])}
function padScroller(){let e=document.querySelector('.view.on');while(e&&e!==document.body){const cs=getComputedStyle(e);if(/(auto|scroll)/.test(cs.overflowY)&&e.scrollHeight>e.clientHeight+4)return e;e=e.parentElement}return document.scrollingElement}
function padPick(){const pads=[...navigator.getGamepads()].filter(g=>g&&g.connected!==false&&g.mapping==='standard');return pads.find(g=>g.buttons.some(x=>x.pressed))||pads[0]||null}
setInterval(()=>{if(!navigator.getGamepads||document.hidden||view==='squad')return;const g=padPick();   // a Csapatszoba saját kiosztást használ
if(!g)return;
 const R=PADN.rest[g.index+g.id]||(PADN.rest[g.index+g.id]=[...(g.axes||[])].map(v=>Math.abs(v)>.3?v:0));   // nyugalmi helyzet (kalibrálás)
 const ax=[...(g.axes||[])].map((v,i)=>v-(R[i]||0)),b=i=>!!(g.buttons[i]&&g.buttons[i].pressed);const now=performance.now();
 const st={up:b(12)||ax[1]<-.6,down:b(13)||ax[1]>.6,left:b(14)||ax[0]<-.6,right:b(15)||ax[0]>.6,a:b(0),bb:b(1),lb:b(4),rb:b(5)};
 const dir=st.up||st.down||st.left||st.right;if(dir&&!['up','down','left','right'].some(k=>st[k]&&!PADN.prev[k])){PADN.held+=90}else PADN.held=0;
 const stuck=PADN.held>4000;                                                    // 4 mp-nél tovább tartott irány: beragadt, nem lépked
 const edge=k=>st[k]&&(!PADN.prev[k]||(!stuck&&now-PADN.t>380));let acted=false;
 if(edge('up')){padMove(0,-1);acted=true}else if(edge('down')){padMove(0,1);acted=true}else if(edge('left')){padMove(-1,0);acted=true}else if(edge('right')){padMove(1,0);acted=true}
 const sy=ax[3]||0;if(Math.abs(sy)>.25){const sc=padScroller();if(sc)sc.scrollBy(0,sy*28)}                  // jobb kar: görgetés
 if(st.a&&!PADN.prev.a){if(PADN.cur&&PADN.cur.isConnected){const t=PADN.cur;t.classList.remove('pad-cur');PADN.cur=null;t.focus()}
  else{const a=document.activeElement;if(a&&a!==document.body)a.click()}acted=true}
 if(st.bb&&!PADN.prev.bb){const a=document.activeElement;if(isText(a)){a.blur();acted=true}else{const v0=view,o0=document.querySelector('.n80-sheet,.x-sheet-bg,.x-modal-bg,.modal,dialog[open]');   // U4: B = Esc, ha nincs mit bezárni: vissza
  document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}));const m=document.querySelector('.x-modal-bg,.t-modal-bg,.t-pop');if(m)m.remove();else if(view===v0&&!o0)navBack();acted=true}}
 if(st.lb&&!PADN.prev.lb){padView(-1);acted=true}if(st.rb&&!PADN.prev.rb){padView(1);acted=true}
 if(acted){PADN.t=now;document.body.classList.add('pad-nav')}PADN.prev=st},90);
document.addEventListener('pointerdown',()=>{document.body.classList.remove('pad-nav');if(PADN.cur){PADN.cur.classList.remove('pad-cur');PADN.cur=null}});
/* ===== W3.9 / A36 Sasfészek-munkafelület: gyorsparancsok + legfeljebb 5 kedvenc ügynökönként ===== */
const QC={all:null,favs:null};
async function qcLoad(){if(!QC.all){try{QC.all=(await xapi('/api/commands')).items}catch(e){QC.all=[]}}
 if(!QC.favs){try{const s=await xapi('/api/settings');QC.favs=JSON.parse((s.settings['ui.favs']||{}).value||'{}')}catch(e){QC.favs={}}}}
async function qcSaveFavs(){try{await xapi('/api/settings',{key:'ui.favs',value:JSON.stringify(QC.favs)})}catch(e){toast(e.message,'warn')}}
const _xTileModal=xTileModal;xTileModal=async function(a){_xTileModal(a);if(!a.active||!a.tool_list||!a.tool_list.length)return;await qcLoad();
 const modal=document.querySelector('.x-modal');if(!modal)return;const cmds=QC.all.filter(c=>a.tool_list.includes(c.expect));if(!cmds.length)return;
 const favs=QC.favs[a.id]||[];
 const run=ex=>{const bg=document.querySelector('.x-modal-bg');if(bg)bg.remove();go('chat');say(ex)};
 const row=c=>{const on=favs.includes(c.ex);return h('div',{class:'q-row'},h('button',{class:'q',onclick:()=>run(c.ex)},c.ex,h('small',{},c.desc)),
  h('button',{class:'star'+(on?' on':''),'aria-label':on?'Kedvenc törlése':'Kedvencnek jelölöm',title:on?'Kedvenc törlése':'Kedvenc (legfeljebb 5)',onclick:async()=>{
   const L=QC.favs[a.id]||[];if(on)QC.favs[a.id]=L.filter(x=>x!==c.ex);else{if(L.length>=5){toast('Legfeljebb 5 kedvenc ügynökönként.','warn');return}QC.favs[a.id]=L.concat([c.ex])}
   await qcSaveFavs();const ob=document.querySelector('.x-modal-bg');if(ob)ob.remove();xTileModal(a)}},on?'★':'☆'))};
 const favRows=cmds.filter(c=>favs.includes(c.ex)),rest=cmds.filter(c=>!favs.includes(c.ex));
 modal.insertBefore(h('div',{},favRows.length?[h('h4',{style:'margin:14px 0 4px'},'Kedvencek'),h('div',{class:'q-list'},favRows.map(row))]:null,
  h('h4',{style:'margin:14px 0 4px'},'Gyorsparancsok'),h('div',{class:'x-note'},'A parancs mondatként megy, a jóváhagyási kapun át.'),h('div',{class:'q-list'},rest.slice(0,12).map(row))),modal.lastElementChild)};
/* ===== W8: a felület váratlan hibái a diagnosztikai naplóba (maszkolva, munkamenetenként legfeljebb 20) ===== */
let CLOG=0;function clog(msg,src,line){if(++CLOG>20)return;try{fetch('/api/clientlog',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({msg:String(msg).slice(0,300),src:String(src||'').slice(-80),line:line||0})}).catch(()=>{})}catch(e){}}
window.addEventListener('error',e=>clog(e.message,e.filename,e.lineno));
window.addEventListener('unhandledrejection',e=>{const r=e.reason;if(r&&r.status)return;clog('promise: '+(r&&r.message||r),'',0)});
'''
