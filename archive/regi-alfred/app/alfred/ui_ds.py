"""U2 (#74): dizájnrendszer – komponenskönyvtár a h() segédre és élő mintaoldal (Gép és ügynökök › Megjelenítés › Dizájnrendszer).

Komponensek (docs/terv/8.0-ui-ux-terv.md 5.5, docs/marka.md): gomb (elsődleges, másodlagos, csendes, romboló), kártya, csempe
(KÉSZ / KORLÁTOZVA / ALSZIK / HIBA / elavult / betölt / üres), lista, űrlapmező, párbeszéd, értesítés.
Csak tokeneket használ (var(--…)); beégetett szín nincs (tests/test_u2_dizajn.py). Külső könyvtár nincs (A5).
A mintaoldalon nincs valós adat: a minták feliratai „Minta”-ként jelöltek, és sehová nem írnak.
"""

DS_CSS = r"""
/* ---------- U2: dizájnrendszer-komponensek ---------- */
.ds-btn{all:unset;box-sizing:border-box;display:inline-flex;align-items:center;justify-content:center;gap:var(--s2);
 min-height:var(--target);min-width:var(--target);padding:0 var(--s4);border-radius:var(--r-s);font:600 var(--fs-m)/1 var(--font);
 cursor:pointer;border:1px solid transparent;transition:transform var(--t-press) var(--ease-out),background-color var(--t-out) var(--ease-out)}
.ds-btn:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
.ds-btn:active:not([disabled]){transform:scale(.97)}
.ds-btn[disabled]{opacity:.45;cursor:not-allowed}
.ds-btn.p{background:var(--acc);color:var(--on-acc)}
.ds-btn.p:hover:not([disabled]){background:color-mix(in srgb,var(--acc) 88%,var(--ink))}
.ds-btn.s{background:var(--surf);color:var(--ink);border-color:var(--line)}
.ds-btn.s:hover:not([disabled]){background:var(--surf2)}
.ds-btn.q{background:transparent;color:var(--acc-ink)}
.ds-btn.q:hover:not([disabled]){background:var(--acc-soft)}
.ds-btn.d{background:transparent;color:var(--crit-ink);text-decoration:underline;text-underline-offset:3px;padding:0 var(--s2)}
.ds-btn.busy{pointer-events:none}
.ds-btn.busy::before{content:"";width:14px;height:14px;border-radius:50%;border:2px solid currentColor;border-right-color:transparent;
 animation:ds-spin .8s linear infinite}
@keyframes ds-spin{to{transform:rotate(360deg)}}
@keyframes ds-pop{from{opacity:0;transform:scale(.95)}to{opacity:1;transform:none}}
.ds-card{background:var(--surf);color:var(--ink);border:var(--border);border-radius:var(--r);box-shadow:var(--shadow);padding:var(--s4);min-width:0}
.ds-card>h3{margin:0 0 var(--s1);font-size:var(--fs-l)}
.ds-card>.sub{color:var(--dim);font-size:var(--fs-s);margin:0 0 var(--s3)}
.ds-card>.act{display:flex;flex-wrap:wrap;gap:var(--s2);align-items:center;margin-top:var(--s3)}
.ds-tile{position:relative;background:var(--surf);color:var(--ink);border:var(--border);border-radius:var(--r);padding:var(--s4);
 display:flex;flex-direction:column;gap:var(--s1);min-height:132px;min-width:0}
.ds-tile .t{font-size:var(--fs-s);color:var(--dim);display:flex;justify-content:space-between;gap:var(--s2);align-items:center}
.ds-tile .v{font:var(--hw) var(--fs-3xl)/1.1 var(--font-head);overflow-wrap:anywhere}
.ds-tile .l{font-size:var(--fs-s);overflow-wrap:anywhere}
.ds-tile .src{margin-top:auto;font-size:var(--fs-xs);color:var(--dim)}
.ds-badge{font:700 var(--fs-xs)/1 var(--font);letter-spacing:.04em;padding:4px 8px;border-radius:999px;background:var(--surf2);color:var(--ink);white-space:nowrap}
.ds-tile[data-state=ok] .ds-badge{background:var(--ok);color:var(--on-ok)}
.ds-tile[data-state=limited] .ds-badge,.ds-tile[data-state=stale] .ds-badge{background:var(--warn);color:var(--on-warn)}
.ds-tile[data-state=error] .ds-badge{background:var(--surf2);color:var(--crit-ink);box-shadow:inset 0 0 0 1px var(--crit)}
.ds-tile[data-state=error]{border-color:var(--crit)}
.ds-tile[data-state=sleep]{border-style:dashed}.ds-tile[data-state=sleep] :is(.t,.src){color:var(--dim)}   /* U7: átlátszóság helyett halvány szín – a kontraszt megmarad */
.ds-tile[data-state=stale] .v{opacity:.6}
.ds-skel{display:block;border-radius:var(--r-s);background:linear-gradient(90deg,var(--surf2),var(--line),var(--surf2));background-size:200% 100%;
 animation:ds-sk 1.2s ease-in-out infinite}
@keyframes ds-sk{to{background-position:-200% 0}}
.ds-list{list-style:none;margin:0;padding:0;border:var(--border);border-radius:var(--r);background:var(--surf);overflow:hidden}
.ds-list>li{display:flex;align-items:center;gap:var(--s3);min-height:var(--target);padding:var(--s2) var(--s4);border-top:1px solid var(--line)}
.ds-list>li:first-child{border-top:0}
.ds-list>li .m{flex:1;min-width:0}.ds-list>li .m small{display:block;color:var(--dim);font-size:var(--fs-xs)}
.ds-field{display:flex;flex-direction:column;gap:var(--s1);min-width:0}
.ds-field>label{font:600 var(--fs-s)/1.3 var(--font);color:var(--ink)}
.ds-field>.hint{font-size:var(--fs-xs);color:var(--dim)}
.ds-field>.err{font-size:var(--fs-xs);color:var(--crit-ink)}
.ds-field input,.ds-field select,.ds-field textarea{box-sizing:border-box;min-height:var(--target);padding:var(--s2) var(--s3);border-radius:var(--r-s);
 border:1px solid var(--line);background:var(--surf);color:var(--ink);font:var(--fs-m) var(--font);width:100%}
.ds-field input:focus-visible,.ds-field select:focus-visible,.ds-field textarea:focus-visible{outline:3px solid var(--acc);outline-offset:1px}
.ds-field[data-invalid=true] input{border-color:var(--crit)}
dialog.ds-dlg{border:var(--border);border-radius:var(--r);background:var(--surf);color:var(--ink);padding:var(--s5);width:min(480px,calc(100vw - 32px));
 box-shadow:var(--shadow)}
dialog.ds-dlg::backdrop{background:var(--black-a55)}
dialog.ds-dlg[open]{animation:ds-pop var(--t-in) var(--ease-out)}
dialog.ds-dlg h3{margin:0 0 var(--s2);font-size:var(--fs-xl)}
dialog.ds-dlg .act{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:var(--s2);margin-top:var(--s5)}
#ds-toasts{position:fixed;right:var(--s4);bottom:var(--s4);display:flex;flex-direction:column;gap:var(--s2);z-index:90;max-width:min(380px,calc(100vw - 32px))}
.ds-toast{all:unset;box-sizing:border-box;cursor:pointer;display:flex;gap:var(--s2);align-items:flex-start;padding:var(--s3) var(--s4);border-radius:var(--r);
 background:var(--surf);color:var(--ink);border:var(--border);box-shadow:var(--shadow);font-size:var(--fs-m);animation:ds-pop var(--t-in) var(--ease-out)}
.ds-toast:focus-visible{outline:3px solid var(--acc)}
.ds-toast[data-kind=ok]{border-left:4px solid var(--ok)}.ds-toast[data-kind=info]{border-left:4px solid var(--acc)}
.ds-toast[data-kind=error]{border-left:4px solid var(--crit)}
/* mintaoldal */
.ds-page{display:flex;flex-direction:column;gap:var(--s6);padding-bottom:var(--s7)}
.ds-page section>h3{margin:0 0 var(--s1);font-size:var(--fs-xl)}
.ds-page section>p{margin:0 0 var(--s3);color:var(--dim);font-size:var(--fs-s)}
.ds-row{display:flex;flex-wrap:wrap;gap:var(--s3);align-items:center}
.ds-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:var(--s3)}
.ds-grid.sw{grid-template-columns:repeat(auto-fill,minmax(140px,1fr))}
.ds-sw{display:flex;flex-direction:column;gap:var(--s1);font-size:var(--fs-xs);color:var(--dim);min-width:0}
.ds-sw i{display:block;height:44px;border-radius:var(--r-s);border:1px solid var(--line)}
.ds-sw code{font-size:var(--fs-xs);color:var(--ink);overflow-wrap:anywhere}
.ds-sp{display:flex;align-items:center;gap:var(--s3);font-size:var(--fs-xs);color:var(--dim)}
.ds-sp i{display:block;height:12px;background:var(--acc);border-radius:2px}
"""

DS_JS = r"""
/* ---------- U2: dizájnrendszer-komponensek ---------- */
const DS={
 // gomb: kind = p (elsődleges, képernyőnként egy) · s (másodlagos) · q (csendes) · d (romboló, piros link)
 btn(o){o=o||{};const b=h('button',{class:'ds-btn '+(o.kind||'s')+(o.busy?' busy':''),type:'button',onclick:o.onclick||null,
   'aria-label':o.aria||null,'aria-busy':o.busy?'true':null},o.icon?ico80(o.icon,18):null,o.label?h('span',{},o.label):null);
  if(o.disabled)b.disabled=true;return b},
 card(o){o=o||{};return h('section',{class:'ds-card'},o.title?h('h3',{},o.title):null,o.sub?h('p',{class:'sub'},o.sub):null,
   ...(o.body||[]),o.actions&&o.actions.length?h('div',{class:'act'},...o.actions):null)},
 // csempe: state = ok · limited · sleep · error · stale · loading · empty; forrás + frissítés ideje mindig
 STATE:{ok:'KÉSZ',limited:'KORLÁTOZVA',sleep:'ALSZIK',error:'HIBA',stale:'ELAVULT',loading:'BETÖLT',empty:'ÜRES'},
 tile(o){o=o||{};const st=o.state||'ok';const t=h('article',{class:'ds-tile','data-state':st,'aria-busy':st==='loading'?'true':null},
   h('div',{class:'t'},h('span',{},o.title||''),h('span',{class:'ds-badge'},DS.STATE[st]||st)));
  if(st==='loading')t.append(h('span',{class:'ds-skel',style:'height:32px;width:60%'}),h('span',{class:'ds-skel',style:'height:12px;width:85%'}));
  else if(st==='empty')t.append(h('div',{class:'l'},o.empty||'Még nincs adat.'),o.action||null);
  else t.append(h('div',{class:'v'},o.value==null?'—':String(o.value)),o.line?h('div',{class:'l'},o.line):null);
  t.append(h('div',{class:'src'},(o.source||'forrás ismeretlen')+(o.updated?' · '+o.updated:'')));return t},
 list(items){return h('ul',{class:'ds-list'},...(items||[]).map(i=>h('li',{},i.icon?ico80(i.icon,20):null,
   h('div',{class:'m'},h('span',{},i.title||''),i.sub?h('small',{},i.sub):null),i.action||null)))},
 _n:0,
 field(o){o=o||{};const id='ds-f'+(++DS._n),hid=id+'-h',eid=id+'-e';
  const inp=o.input||h('input',{type:o.type||'text',placeholder:o.placeholder||''});inp.id=id;
  const desc=[o.hint?hid:null,o.error?eid:null].filter(Boolean).join(' ');if(desc)inp.setAttribute('aria-describedby',desc);
  if(o.error)inp.setAttribute('aria-invalid','true');
  return h('div',{class:'ds-field','data-invalid':o.error?'true':null},h('label',{for:id},o.label||''),inp,
   o.hint?h('span',{class:'hint',id:hid},o.hint):null,o.error?h('span',{class:'err',id:eid,role:'alert'},o.error):null)},
 // párbeszéd: natív <dialog> (fókuszcsapda, Esc), bezáráskor a fókusz visszakerül a kiváltó elemre
 dialog(o){o=o||{};const back=document.activeElement;const d=h('dialog',{class:'ds-dlg','aria-labelledby':'ds-dlg-t'},
   h('h3',{id:'ds-dlg-t'},o.title||''),...(o.body||[]),h('div',{class:'act'},...(o.actions||[DS.btn({label:'Bezárás',kind:'p',onclick:()=>d.close()})])));
  d.addEventListener('close',()=>{d.remove();if(back&&back.focus)back.focus()});document.body.appendChild(d);d.showModal();return d},
 // értesítés: aria-live, 4 mp, kattintásra a részletek
 toast(text,kind,detail){let box=$('ds-toasts');if(!box){box=h('div',{id:'ds-toasts',role:'status','aria-live':'polite'});document.body.appendChild(box)}
  const t=h('button',{class:'ds-toast','data-kind':kind||'info',type:'button',onclick:()=>{if(detail)DS.dialog({title:text,body:[h('p',{},detail)]});t.remove()}},
   ico80(kind==='error'?'alert':kind==='ok'?'check':'bell',18),h('span',{},text));box.appendChild(t);setTimeout(()=>t.remove(),4000);return t}
};
function dsTokens(){const c=getComputedStyle(document.documentElement),g=n=>c.getPropertyValue(n).trim();
 const sw=n=>{const i=h('i');i.style.background='var('+n+')';return h('div',{class:'ds-sw'},i,h('code',{},n),h('span',{},g(n)))};
 return [h('div',{class:'ds-grid sw'},...['--bg','--surf','--surf2','--line','--ink','--dim','--acc','--on-acc','--acc-soft','--ok','--warn','--crit'].map(sw)),
  h('div',{class:'ds-row',style:'margin-top:var(--s4);flex-direction:column;align-items:stretch'},
   ...['--s1','--s2','--s3','--s4','--s5','--s6','--s7'].map(n=>{const i=h('i');i.style.width='var('+n+')';return h('div',{class:'ds-sp'},h('code',{},n),i,h('span',{},g(n)))})),
  h('div',{style:'margin-top:var(--s4)'},...['--fs-4xl','--fs-3xl','--fs-2xl','--fs-xl','--fs-l','--fs-m','--fs-s','--fs-xs'].map(n=>{const p=h('div',{},'Alfréd '+n+' · '+g(n));
   p.style.fontSize='var('+n+')';p.style.lineHeight='1.3';return p}))]}
function dsDraw(){const v=$('v-ds');if(!v)return;const ex='Minta';
 const sec=(t,p,...k)=>h('section',{},h('h3',{},t),p?h('p',{},p):null,...k);
 v.replaceChildren(h('div',{class:'ds-page'},
  h('div',{},h('h2',{},'Dizájnrendszer'),h('p',{class:'dim'},'Az Alfréd komponensei élőben, a mostani témával. Itt minden minta: semmit nem ment, nem küld és nem töröl. Márkakönyv: docs/marka.md.')),
  sec('Tokenek','Színek a témából; térköz, betűméret egy helyen (ui80_tokens).',...dsTokens()),
  sec('Gombok','Képernyőnként egy elsődleges gomb; a romboló művelet piros szöveges link.',
   h('div',{class:'ds-row'},DS.btn({kind:'p',label:'Elsődleges',icon:'check',onclick:()=>DS.toast('Minta: elsődleges gomb','ok')}),
    DS.btn({kind:'s',label:'Másodlagos'}),DS.btn({kind:'q',label:'Csendes'}),DS.btn({kind:'d',label:'Törlés (romboló)'}),
    DS.btn({kind:'p',label:'Betölt…',busy:true}),DS.btn({kind:'s',label:'Tiltott',disabled:true}),DS.btn({kind:'s',icon:'settings',aria:'Beállítások (csak ikon)'}))),
  sec('Csempék','A fő érték a legnagyobb; az állapot mindig szóval is ott van, a forrás és a frissítés ideje mindig.',
   h('div',{class:'ds-grid'},...Object.keys(DS.STATE).map(s=>DS.tile({title:ex+' csempe',state:s,value:s==='error'?'—':'12',line:s==='error'?'A forrás nem válaszolt.':'egy soros magyarázat',
     source:'minta',updated:'most',empty:'Még nincs adat. Kapcsold be a forrást.',action:s==='empty'?DS.btn({kind:'q',label:'Beállítás'}):null})))),
  sec('Kártya és lista','',h('div',{class:'ds-grid',style:'grid-template-columns:repeat(auto-fill,minmax(280px,1fr))'},
   DS.card({title:ex+' kártya',sub:'Egy mondat arról, mire való.',body:[h('p',{},'Törzsszöveg 14 px, 1,45 sormagassággal.')],
    actions:[DS.btn({kind:'p',label:'Megnyitom'}),DS.btn({kind:'q',label:'Később'})]}),
   DS.list([{icon:'tasks',title:ex+' teendő',sub:'holnap 9:00',action:DS.btn({kind:'q',label:'Kész'})},{icon:'cal',title:ex+' esemény',sub:'péntek 14:00'},
    {icon:'inbox',title:ex+' levél',sub:'2 perce'}]))),
  sec('Űrlap','Címke + egysoros súgó; hibánál szöveges üzenet, nem csak piros keret.',h('div',{class:'ds-grid',style:'grid-template-columns:repeat(auto-fill,minmax(260px,1fr))'},
   DS.field({label:'Név',hint:'Így szólít Alfréd.',placeholder:'pl. Anna'}),DS.field({label:'E-mail',type:'email',error:'Ez nem e-mail-cím.'}),
   DS.field({label:'Téma',input:h('select',{},h('option',{},'Rendszer szerint'),h('option',{},'Mica'),h('option',{},'Grafit menta'))}))),
  sec('Párbeszéd és értesítés','A párbeszéd Esc-re bezárul, a fókusz visszatér; az értesítés 4 mp után eltűnik.',
   h('div',{class:'ds-row'},DS.btn({kind:'s',label:'Párbeszéd megnyitása',onclick:()=>DS.dialog({title:ex+' párbeszéd',body:[h('p',{},'Kockázatos lépés előtt: kinek, mit, mi lesz a következménye.')],
     actions:[DS.btn({kind:'q',label:'Mégse',onclick:e=>e.target.closest('dialog').close()}),DS.btn({kind:'p',label:'Rendben',onclick:e=>e.target.closest('dialog').close()})]})}),
    DS.btn({kind:'s',label:'Siker',onclick:()=>DS.toast('Minta: kész.','ok')}),DS.btn({kind:'s',label:'Info',onclick:()=>DS.toast('Minta: tájékoztatás.','info')}),
    DS.btn({kind:'s',label:'Hiba',onclick:()=>DS.toast('Minta: nem sikerült.','error','Részletek: ez csak minta, nem történt semmi.')})))))}
(()=>{VIEWS.push(['ds','Dizájnrendszer','widgets']);const s=document.createElement('section');s.className='view o63';s.id='v-ds';$('v-home').after(s);
 const b=h('button',{class:'nb nsec',id:'nb-ds','aria-label':'Dizájnrendszer',onclick:()=>go('ds')},ico('widgets',21),h('span',{class:'tip'},'Dizájnrendszer'));
 const m=$('nb-more');if(m)m.parentNode.insertBefore(b,m);else{const n=$('navs');if(n)n.appendChild(b)}})();
RENDER.ds=dsDraw;
"""
