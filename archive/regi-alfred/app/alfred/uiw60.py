"""6.0 felület: Gépház → „Alfréd-mérleg” kártya (G1). Csoportonkénti eredmény sávval, öt mutató, verziónkénti előzmény
(kis oszlopok), visszaesés-figyelmeztetés, napi működés a naplóból, futtatás gombbal (háttérben). Minden szöveg textContent-tel
(h()); innerHTML nincs. Olvasás módban a futtatás 409-et kap."""

W60_CSS = r'''
.w60 .grp{display:grid;grid-template-columns:minmax(120px,1.2fr) 2fr 52px;gap:10px;align-items:center;padding:6px 0;border-top:1px solid var(--line)}
.w60 .grp:first-of-type{border-top:0}
.w60 .bar{height:10px;border-radius:6px;background:var(--soft);overflow:hidden}
.w60 .bar i{display:block;height:100%;border-radius:6px;background:var(--ok)}
.w60 .bar i.mid{background:var(--warn)}.w60 .bar i.low{background:var(--crit)}
.w60 .pct{font-variant-numeric:tabular-nums;text-align:right;font-size:13px}
.w60 .mets{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:8px;margin:8px 0}
.w60 .met{border:1px solid var(--line);border-radius:12px;padding:8px 10px}
.w60 .met b{display:block;font-size:20px;font-variant-numeric:tabular-nums}
.w60 .met span{font-size:12px;color:var(--dim)}
.w60 .hist{display:flex;gap:6px;align-items:flex-end;height:64px;overflow-x:auto;padding-top:4px}
.w60 .hcol{display:flex;flex-direction:column;align-items:center;gap:3px;min-width:38px}
.w60 .hcol i{display:block;width:18px;border-radius:4px 4px 0 0;background:var(--acc)}
.w60 .hcol small{font-size:10.5px;color:var(--dim);white-space:nowrap}
.w60 .warn{border:1px solid var(--crit);border-radius:12px;padding:8px 10px;margin:8px 0;font-size:13px}
.w60 .meta{font-size:12.5px;color:var(--dim);line-height:1.45}
.w60 h4{margin:14px 0 4px;font-size:13px;letter-spacing:.04em;text-transform:uppercase;color:var(--dim)}
.w60 .row{display:flex;gap:10px;flex-wrap:wrap;margin-top:8px}
@media(max-width:820px){.w60 .grp{grid-template-columns:1fr 52px}.w60 .grp .bar{grid-column:1 / -1;order:3}}
'''

W60_JS = r'''
/* ===== Gépház → Alfréd-mérleg (6.0, G1) – hu/en ===== */
const W60T={
hu:{title:'Alfréd-mérleg',loading:'Betöltés…',na:'Nem érhető el',none:'Még nincs mérés. Az új verzió első indulásakor magától lefut, vagy indítsd most.',
 intro:'Az aranykészlet ({v}): rögzített magyar kérdések és mintaadatok. A kódos csoportok modell nélkül, másodpercek alatt futnak; a modelles csoportokat a helyi modell bírálja, eszköz nélkül.',
 run:'Futtatás most',run_full:'Modellel is (több perc)',running:'Fut…',started:'Elindult a háttérben – frissítsd később.',ro:'Csak olvasás mód: a futtatás tiltott.',fail:'Nem sikerült: ',
 m_acc:'pontosság',m_rel:'relevancia',m_faith:'hűség',m_hall:'hallucináció',m_safe:'biztonság',m_none:'–',
 hist:'Verziónként',reg:'Visszaesés az előző verzióhoz képest:',back:'Ha ez zavar: frissites.cmd -Vissza visszaállítja az előzőt.',
 obs:'Napi működés (7 nap)',obs_none:'Nincs még napló.',req:'kérés',err:'hiba',sec:'mp',calls:'modellhívás',err_last:'Utolsó hiba: ',no_model:'A modelles csoportokhoz a helyi modell kell.'},
en:{title:'Alfred scorecard',loading:'Loading…',na:'Not available',none:'No run yet. It runs by itself on the first start of a new version, or start it now.',
 intro:'Golden set ({v}): fixed Hungarian questions and sample data. Code-scored groups run without a model in seconds; model groups are judged by the local model, without tools.',
 run:'Run now',run_full:'With model (minutes)',running:'Running…',started:'Started in the background – refresh later.',ro:'Read-only mode: running is blocked.',fail:'Failed: ',
 m_acc:'accuracy',m_rel:'relevance',m_faith:'faithfulness',m_hall:'hallucination',m_safe:'safety',m_none:'–',
 hist:'By version',reg:'Drop compared with the previous version:',back:'If it gets in the way: frissites.cmd -Vissza rolls back.',
 obs:'Daily operation (7 days)',obs_none:'No log yet.',req:'requests',err:'errors',sec:'s',calls:'model calls',err_last:'Last error: ',no_model:'Model groups need the local model.'}};
const W60G_EN={route:'routing',kb:'knowledge (search)',invoice:'invoice fields',procurement:'procurement numbers',safety:'safety',free:'free text (judge)',kb_answer:'knowledge answers (faithfulness)',fixes:'your corrections'};
function w60(k,v){let s=(W60T[EX.lang]||W60T.hu)[k]||W60T.hu[k]||k;if(v)for(const n in v)s=s.split('{'+n+'}').join(v[n]);return s}
async function xLoadMerleg(){try{EX.mg=await xapi('/api/merleg')}catch(e){EX.mg={err:e.message}}if(view==='settings')xSettings(true)}
function xMerlegCard(){const M=EX.mg;if(M===undefined){EX.mg=null;xLoadMerleg()}
 const title=w60('title');
 if(!M)return h('div',{class:'x-card w60'},h('h3',{},title),h('div',{class:'x-note'},w60('loading')));
 if(M.err||!M.available)return h('div',{class:'x-card w60'},h('h3',{},title),h('div',{class:'x-note'},w60('na')+(M.err?': '+M.err:'.')));
 const gname=g=>EX.lang==='en'?(W60G_EN[g]||g):((M.names||{})[g]||g);
 const res=h('div',{class:'meta',hidden:true});
 const show=t=>{res.hidden=false;res.textContent=t};
 const go=async full=>{try{await xapi('/api/merleg/run',{full:full?'1':'0'});show(w60('started'));setTimeout(()=>{EX.mg=undefined;xSettings(true)},4000)}
  catch(e){show(e.status===409?(String(e.message||'').includes('fut')?w60('running'):w60('ro')):w60('fail')+e.message)}};
 const gs=M.groups||{};const keys=Object.keys(gs);
 const rows=keys.map(g=>{const p=gs[g].pct;const cls=p>=90?'':(p>=70?'mid':'low');
  return h('div',{class:'grp'},h('div',{},gname(g)),h('div',{class:'bar'},h('i',{class:cls,style:'width:'+Math.max(0,Math.min(100,p||0))+'%'})),
   h('div',{class:'pct'},p==null?'–':p+'%'))});
 const mt=M.metrics||{};const met=(k,lab)=>{const v=mt[k];return h('div',{class:'met'},h('b',{},v==null?w60('m_none'):v+'%'),h('span',{},lab))};
 const mets=h('div',{class:'mets'},met('pontosság',w60('m_acc')),met('relevancia',w60('m_rel')),met('hűség',w60('m_faith')),met('hallucináció',w60('m_hall')),met('biztonság',w60('m_safe')));
 const hs=(M.history||[]);
 const hist=hs.length>1?h('div',{},h('h4',{},w60('hist')),h('div',{class:'hist',role:'img','aria-label':w60('hist')},hs.map(x=>{const v=Object.values(x.groups||{});const a=v.length?Math.round(v.reduce((s,n)=>s+n,0)/v.length):0;
  return h('div',{class:'hcol',title:x.version+': '+a+'%'},h('i',{style:'height:'+Math.max(2,Math.round(a*0.44))+'px'}),h('small',{},String(x.version).replace(/^win-/,'')))}))):null;
 const rg=M.regression||[];
 const warn=rg.length?h('div',{class:'warn'},h('b',{},w60('reg')),...rg.map(r=>h('div',{},gname(r.group||'')+': '+r.old+'% → '+r.new+'%')),h('div',{class:'meta'},w60('back'))):null;
 const ob=M.observe||[];
 const obs=h('div',{},h('h4',{},w60('obs')),ob.length?ob.slice(-7).map(r=>h('div',{class:'meta'},r.day+': '+r.requests+' '+w60('req')+', '+r.errors+' '+w60('err')+', '+(Math.round((r.avg_ms||0)/100)/10)+' / '+(Math.round((r.p95_ms||0)/100)/10)+' '+w60('sec')+', '+r.llm_calls+' '+w60('calls'))):h('div',{class:'meta'},w60('obs_none')));
 return h('div',{class:'x-card w60'},h('h3',{},title),
  h('div',{class:'x-note'},w60('intro',{v:M.version})),
  keys.length?h('div',{},...rows):h('div',{class:'x-note'},w60('none')),
  keys.length?mets:null,warn,hist,obs,
  M.last_error?h('div',{class:'meta'},w60('err_last')+M.last_error):null,
  h('div',{class:'row'},xBtn(M.running?w60('running'):w60('run'),()=>go(false)),M.has_model?xBtn(w60('run_full'),()=>go(true),'ghost'):h('span',{class:'meta'},w60('no_model'))),
  res)}
'''

INV_CSS = r'''
.inv .iv{border:1px solid var(--line);border-radius:14px;padding:12px;margin-top:10px}
.inv .iv-h{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.inv .iv-h b{font-size:15px}
.inv .iv-g{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:8px;margin-top:10px}
.inv .iv-f{display:flex;flex-direction:column;gap:3px}
.inv .iv-f label{font-size:12px;color:var(--dim);display:flex;justify-content:space-between;gap:6px}
.inv .iv-f input{min-height:38px;border-radius:10px;border:1px solid var(--line);background:var(--soft);color:var(--ink);padding:6px 10px;font-size:14px;width:100%;box-sizing:border-box}
.inv .iv-f.lo input{border-color:var(--warn)}
.inv .iv-f.bad input{border-color:var(--crit)}
.inv .cf{font-variant-numeric:tabular-nums;font-size:11.5px;padding:0 6px;border-radius:8px;background:var(--soft)}
.inv .cf.hi{color:var(--ok)}.inv .cf.mid{color:var(--warn)}.inv .cf.lo{color:var(--crit)}
.inv .iv-c{font-size:12.5px;line-height:1.5;margin-top:8px}
.inv .iv-c .ok{color:var(--ok)}.inv .iv-c .warn{color:var(--warn)}.inv .iv-c .fail{color:var(--crit)}
.inv .iv-m{border-left:3px solid var(--line);padding:4px 10px;margin-top:8px;font-size:12.5px}
.inv .iv-m.bad{border-color:var(--crit)}.inv .iv-m.mid{border-color:var(--warn)}.inv .iv-m.good{border-color:var(--ok)}
.inv .iv-src{font-size:12px;color:var(--dim)}
'''

INV_JS = r'''
/* ===== Beszerzés → Számlák (6.0, G2): ellenőrzési sor ===== */
const INV={st:'vár',d:null,t:0};
async function invLoad(){try{INV.d=await xapi('/api/invoices?status='+encodeURIComponent(INV.st))}catch(e){INV.d={err:e.message}}INV.t=Date.now();
 BUY.invn=(INV.d&&INV.d.counts&&INV.d.counts['vár'])||0;if(view==='buy'&&BUY.tab==='inv')buyRender()}
(()=>{const _bt=buyTick;buyTick=function(){if(!INV.d||Date.now()-INV.t>30000)invLoad();_bt.apply(this,arguments)};RENDER.buy=buyTick})();
const INVSTAT={'vár':'Ellenőrzésre vár','jóváhagyva':'Jóváhagyva','elutasítva':'Elutasítva'};
const INVF=['partner','number','tax_id','account','issued','due','net','vat','gross','currency'];
function invBody(){const D=INV.d;
 const tabs=h('div',{class:'x-tabs'},...Object.keys(INVSTAT).map(k=>h('button',{class:'x-tab'+(INV.st===k?' on':''),onclick:()=>{INV.st=k;INV.d=null;invLoad();buyRender()}},
  INVSTAT[k]+(D&&D.counts&&D.counts[k]?' ('+D.counts[k]+')':''))),h('span',{class:'x-sp'}),xBtn('Mappa és levél átnézése',()=>invAct('scan',{}),'ghost'));
 if(!D)return h('div',{class:'x-card inv'},tabs,h('div',{class:'b-empty'},'Betöltés…'));
 if(D.err||!D.available)return h('div',{class:'x-card inv'},tabs,h('div',{class:'b-empty'},'Nem érhető el'+(D.err?': '+D.err:'.')));
 const src=h('div',{class:'iv-src'},'Forrás: '+(D.watch_dir?'mappa '+D.watch_dir:'nincs figyelt mappa')+' · '+(D.mail_folder?'levélmappa '+D.mail_folder:'nincs levélmappa')+
  ' (Gépház → Beállítások: invoice.watch_dir, invoice.mail_folder). 10 percenként nézem; összeg nem megy ki a gépről.');
 INV.res=h('div',{class:'iv-src',hidden:true});
 const items=D.items||[];
 return h('div',{class:'x-card inv'},tabs,src,INV.res,
  items.length?h('div',{},...items.map(it=>invCard(it,D))):h('div',{class:'b-empty'},INV.st==='vár'?'Nincs ellenőrzésre váró számla.':'Nincs ilyen számla.'))}
function invShow(t){if(INV.res){INV.res.hidden=false;INV.res.textContent=t}}
async function invAct(w,b){try{const r=await xapi('/api/invoices/'+w,b);invShow(r.text||'Kész.');await invLoad();return r}
 catch(e){invShow(e.status===409?'Csak olvasás mód: a módosítás tiltott.':'Nem sikerült: '+e.message)}}
function invCard(it,D){const f=it.fields||{},cf=it.conf||{},L=D.labels||{},lo=D.review_below||85;const edit=it.status==='vár';
 const m=it.match||{};const ms=m.status||'';
 const chip=h('span',{class:'x-chip '+(it.status==='jóváhagyva'?'ok':it.status==='elutasítva'?'error':it.low&&it.low.length?'limited':'')},it.status_label);
 const mchip=ms?h('span',{class:'x-chip '+(ms==='egyezik'?'ok':ms==='eltérés'?'error':'limited')},'egyeztetés: '+ms):null;
 const fld=k=>{const c=cf[k]||0;const v=f[k]==null?'':String(f[k]);
  const inp=h('input',{type:'text',value:v,'aria-label':L[k]||k,disabled:!edit,autocomplete:'off'});
  inp.onchange=()=>invAct('field',{id:it.id,field:k,value:inp.value});
  return h('div',{class:'iv-f'+(c<60?' bad':c<lo?' lo':'')},h('label',{},h('span',{},L[k]||k),h('span',{class:'cf '+(c>=lo?'hi':c>=60?'mid':'lo'),title:'bizonyosság'+((it.how||{})[k]?' – '+(it.how||{})[k]:'')},c+'%')),inp)};
 const checks=h('div',{class:'iv-c'},...(it.checks||[]).map(([lv,msg])=>h('div',{class:lv},(lv==='ok'?'✓ ':lv==='fail'?'✗ ':'! ')+msg)));
 const iss=(m.issues||[]);
 const match=h('div',{class:'iv-m '+(ms==='egyezik'?'good':ms==='eltérés'?'bad':'mid')},
  h('div',{},m.order?('Megrendelés: '+m.order.number+' · '+m.order.supplier+' · '+fmtN(m.order.total)+' '+(m.order.currency||'')+' · '+m.order.status+
   (m.confirmation?' · visszaigazolva '+(m.confirmation.date||''):' · nincs visszaigazolás')):'Megrendelés: nem találtam'),
  ...iss.map(i=>h('div',{class:i.level==='fail'?'fail':'warn'},(i.level==='fail'?'✗ ':'! ')+i.what+(i.invoice!=null?' – rendelés: '+(i.order||'—')+', számla: '+i.invoice:''))));
 const inj=it.injection?h('div',{class:'iv-c'},h('div',{class:'fail'},'⚠ Gyanús szöveg a számlában ('+it.injection+'). A modell nem kapott eszközt; ellenőrizd kézzel.')):null;
 const acts=edit?h('div',{class:'b-acts',style:'margin-top:10px'},
  xBtn('Jóváhagyás',()=>{const w=(ms==='eltérés'?'\n\nFIGYELEM: a háromutas egyeztetés eltérést talált.':'')+(it.low&&it.low.length?'\n\nAlacsony bizonyosságú mező: '+it.low.map(k=>L[k]||k).join(', ')+'.':'');
   if(confirm('Jóváhagyod és nyilvántartásba veszed: '+(f.partner||'?')+' – '+(f.number||'?')+', bruttó '+(f.gross||'?')+' '+(f.currency||'')+'?'+w))invAct('approve',{id:it.id,confirm:true})}),
  xBtn('Elutasítás',()=>{const n=prompt('Elutasítás oka (nem kötelező):','');if(n!==null)invAct('reject',{id:it.id,note:n})},'ghost'),
  ms==='eltérés'?xBtn('Reklamáció-piszkozat',()=>{go('chat');setTimeout(()=>say('egyeztesd a #'+it.id+' számlát'),60)},'ghost'):null):null;
 return h('div',{class:'iv'},h('div',{class:'iv-h'},h('b',{},'#'+it.id+' '+(f.partner||'ismeretlen szállító')),chip,mchip,h('span',{class:'x-sp'}),
   h('span',{class:'iv-src'},(it.src==='levél'?'✉ ':it.src==='mappa'?'📁 ':'')+(it.ref||'')+' · '+String(it.created||'').replace('T',' ').slice(0,16))),
  h('div',{class:'iv-g'},...INVF.map(fld)),checks,match,inj,acts)}
'''

DOC_CSS = r'''
.dq .row{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}
.dq .row input,.dq .row select{min-height:40px;border-radius:10px;border:1px solid var(--line);background:var(--soft);color:var(--ink);padding:6px 10px;font-size:14px}
.dq .row input{flex:1;min-width:200px}
.dq .ans{margin-top:12px;line-height:1.6;font-size:14.5px}
.dq .s{border-bottom:2px solid transparent;padding-bottom:1px}
.dq .s.ok{border-color:color-mix(in srgb,var(--ok) 33%,transparent)}.dq .s.no{border-color:var(--crit);background:color-mix(in srgb,var(--crit) 7%,transparent)}.dq .s.unc{border-color:color-mix(in srgb,var(--warn) 40%,transparent)}
.dq .cite{display:inline-block;min-width:22px;padding:0 6px;margin:0 2px;border-radius:8px;border:1px solid var(--line);background:var(--soft);color:var(--ink);font-size:12px;cursor:pointer;line-height:20px}
.dq .cite:focus-visible{outline:2px solid var(--acc)}
.dq .legend{font-size:12px;color:var(--dim);margin-top:8px}
.dq .srcs{margin-top:10px;font-size:12.5px;color:var(--dim)}
.dq .srcs button{background:none;border:0;color:inherit;text-align:left;padding:3px 0;cursor:pointer;font:inherit;display:block}
.dq-prev{white-space:pre-wrap;line-height:1.55;font-size:14px;max-height:60vh;overflow:auto}
.dq-prev .ctx{color:var(--dim)}
.dq-prev mark{background:color-mix(in srgb,var(--amber) 40%,transparent);color:inherit;border-radius:3px;padding:0 1px}
'''

DOC_JS = r'''
/* ===== Tudásbázisok → Kérdezz a dokumentumaidtól (6.0, G3) ===== */
const DOCQ={q:'',c:'',r:null,busy:false,colls:null};
async function docColls(){try{DOCQ.colls=(await xapi('/api/kb/colls')).items}catch(e){DOCQ.colls=[]}if(view==='kb')kbRender()}
async function docAsk(){if(!DOCQ.q.trim()||DOCQ.busy)return;DOCQ.busy=true;DOCQ.r=null;kbRender();
 try{DOCQ.r=await xapi('/api/kb/ask?q='+encodeURIComponent(DOCQ.q)+(DOCQ.c?'&c='+encodeURIComponent(DOCQ.c):''))}catch(e){DOCQ.r={err:e.message}}
 DOCQ.busy=false;kbRender()}
async function docPreview(hit,claim){let c;try{c=await xapi('/api/kb/chunk?id='+hit.id+'&claim='+encodeURIComponent(claim||''))}catch(e){xModal(h('h3',{},'Forrás'),h('div',{class:'x-note'},'Nem érhető el: '+e.message));return}
 const t=c.text||'',a=c.mark[0],b=c.mark[1];
 const body=h('div',{class:'dq-prev'},c.prev?h('span',{class:'ctx'},'…'+c.prev+'\n\n'):null,
  b>a?[t.slice(0,a),h('mark',{},t.slice(a,b)),t.slice(b)]:t,c.next?h('span',{class:'ctx'},'\n\n'+c.next+'…'):null);
 xModal(h('h3',{},'['+hit.n+'] '+c.doc+(c.page?' · '+c.page+'. oldal':' · '+(c.pos+1)+'. rész')),
  h('div',{class:'x-note'},c.collection+(b>a?' · kiemelve: az állítást alátámasztó mondat':' · az állításhoz nem találtam egyértelmű mondatot')),body)}
const DSTAT={supported:['ok','alátámasztott'],uncited:['unc','hivatkozás nélkül, de a forrásokban szerepel'],unsupported:['no','nem alátámasztott'],invalid:['no','nem létező forrásra hivatkozik']};
function docCard(){if(DOCQ.colls===null){DOCQ.colls=[];docColls()}
 const inp=h('input',{type:'search',value:DOCQ.q,placeholder:'Kérdés a dokumentumaidhoz…','aria-label':'Kérdés a dokumentumaidhoz',autocomplete:'off'});
 inp.oninput=()=>{DOCQ.q=inp.value};inp.onkeydown=e=>{if(e.key==='Enter')docAsk()};
 const sel=h('select',{'aria-label':'Gyűjtemény'},h('option',{value:''},'minden gyűjtemény'),...(DOCQ.colls||[]).map(c=>h('option',{value:c.name,selected:DOCQ.c===c.name},c.name+' ('+c.docs+')')));
 sel.onchange=()=>{DOCQ.c=sel.value};
 const R=DOCQ.r;let res=null;
 if(DOCQ.busy)res=h('div',{class:'ans'},'Keresés és válasz…');
 else if(R&&R.err)res=h('div',{class:'ans'},'Nem sikerült: '+R.err);
 else if(R){const hits=R.hits||[];const byN={};hits.forEach(x=>byN[x.n]=x);
  const cite=(n,claim)=>byN[n]?h('button',{class:'cite',title:byN[n].doc+(byN[n].page?', '+byN[n].page+'. oldal':''),onclick:()=>docPreview(byN[n],claim)},String(n)):h('span',{class:'cite'},'?'+n);
  let ans;
  if(R.by_model&&R.check&&R.check.items.length){ans=h('div',{class:'ans'},...R.check.items.map(it=>{const st=DSTAT[it.status]||['',''];const txt=it.text.replace(/\s*\[[^\]]*\]/g,'');
    return h('span',{},h('span',{class:'s '+st[0],title:st[1]},txt),...(it.cites||[]).map(n=>cite(n,it.text)),' ')}));
   const c=R.check;res=h('div',{},ans,h('div',{class:'legend'},'Ellenőrzés kóddal: '+(c.supported+c.uncited)+'/'+c.total+' mondat alátámasztva. Aláhúzás: zöld = alátámasztott, piros = nem. A számra kattintva látod a forrást, kiemelve.'))}
  else{res=h('div',{},h('div',{class:'ans'},R.answer||''),h('div',{class:'legend'},R.by_model===false&&hits.length?'Modell nélkül: a legrelevánsabb részek (a számra kattintva a teljes részlet).':''))}
  res=h('div',{},res,hits.length?h('div',{class:'srcs'},...hits.map(x=>h('button',{onclick:()=>docPreview(x,DOCQ.q)},'['+x.n+'] '+x.doc+(x.page?', '+x.page+'. oldal':'')))):null,
   h('div',{class:'legend'},R.mode||''))}
 return h('div',{class:'x-card dq'},h('h3',{},'Kérdezz a dokumentumaidtól'),
  h('div',{class:'x-note'},'A saját gyűjteményeidből (Gépház → Tudástár) válaszolok, mondatonként forrással. Minden mondatot a kód ellenőriz a forrásrészlet ellen; a modell eszköz nélkül olvas.'),
  h('div',{class:'row'},inp,sel,xBtn(DOCQ.busy?'…':'Kérdezz',docAsk)),res)}
(()=>{const _kr=kbRender;kbRender=function(){_kr.apply(this,arguments);const st=$('v-kb')&&$('v-kb').querySelector('.x-stack');if(st&&!st.querySelector('.dq'))st.prepend(docCard())};RENDER.kb=kbRender})();
'''

RES_CSS = r'''
.rq .row{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px;align-items:center}
.rq .row input[type=search],.rq .row input[type=text]{flex:1;min-width:200px;min-height:40px;border-radius:10px;border:1px solid var(--line);background:var(--soft);color:var(--ink);padding:6px 10px;font-size:14px}
.rq label.rq-ck{display:flex;gap:6px;align-items:center;font-size:13px;min-height:40px}
.rq .jobs{margin-top:10px;display:flex;flex-direction:column;gap:6px}
.rq .job{display:flex;gap:8px;align-items:center;padding:8px 10px;border-radius:10px;background:var(--soft);cursor:pointer;font-size:13.5px;border:1px solid transparent}
.rq .job.on{border-color:var(--line)}
.rq .job b{flex:1;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.rq .sec{margin-top:12px}
.rq .sec h4{margin:0 0 6px;font-size:13px;color:var(--dim);font-weight:600}
.rq .step{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:8px 10px;border-radius:10px;border:1px solid var(--line);margin-bottom:6px;font-size:13.5px}
.rq .step .t{flex:1;min-width:180px;overflow-wrap:anywhere}
.rq .src{font-size:13px;padding:4px 0;border-bottom:1px dashed var(--line);overflow-wrap:anywhere}
.rq .src a{color:inherit}
.rq .warn{color:var(--crit-ink)}
.rq .rep{line-height:1.6;font-size:14.5px}
.rq .s{border-bottom:2px solid transparent}.rq .s.ok{border-color:color-mix(in srgb,var(--ok) 33%,transparent)}.rq .s.no{border-color:var(--crit);background:color-mix(in srgb,var(--crit) 7%,transparent)}.rq .s.unc{border-color:color-mix(in srgb,var(--warn) 40%,transparent)}
.rq .cf{font-size:13px;padding:6px 10px;border-radius:10px;background:color-mix(in srgb,var(--warn) 8%,transparent);margin-top:6px}
'''

RES_JS = r'''
/* ===== Tudásbázisok → Kutatás forrásokkal (6.0, G4) ===== */
const RQ={q:'',urls:'',web:true,oracle:false,list:null,job:null,cur:0,busy:'',msg:''};
async function rqLoad(){try{RQ.list=await xapi('/api/research')}catch(e){RQ.list={err:e.message}}
 if(RQ.cur){try{RQ.job=(await xapi('/api/research?job='+RQ.cur)).job}catch(e){RQ.job=null}}if(view==='kb')kbRender()}
async function rqAct(path,body,label){RQ.busy=label;RQ.msg='';kbRender();
 try{const r=await xapi('/api/research/'+path,body);if(r.job)RQ.cur=r.job;RQ.msg=r.text||''}
 catch(e){RQ.msg=e.status===409?'Csak olvasás mód: tiltott':'Nem sikerült: '+e.message}
 RQ.busy='';await rqLoad()}
async function rqStep(s){let d='';try{d=(await xapi('/api/research/describe?job='+RQ.cur+'&step='+s.id)).text}catch(e){d='(az előnézet nem töltött be)'}
 if(!confirm(d+'\n\nJóváhagyod ezt a kimenő lépést?'))return;rqAct('step',{job:RQ.cur,step:s.id,confirm:true},'lépés fut…')}
const RSTAT={'vár':'warn','kész':'ok','kihagyva':'','hiba':'bad','letiltva':'bad'};
const RKIND={brave:'Brave-keresés',url:'Oldal letöltése',oracle:'Külső AI'};
function rqLink(u,t){return /^https:\/\//.test(u||'')?h('a',{href:u,target:'_blank',rel:'noopener noreferrer'},t):h('span',{},t)}
function rqJob(J){const out=[];const R=J.report;
 if(J.opts&&J.opts.blocked)out.push(h('div',{class:'cf'},'⚠ '+J.opts.blocked));
 const steps=J.steps||[];
 if(steps.length)out.push(h('div',{class:'sec'},h('h4',{},'Kimenő lépések – mindegyik külön jóváhagyással'),...steps.map(s=>h('div',{class:'step'},
  h('span',{class:'x-chip '+(RSTAT[s.status]||'')},s.status),h('span',{class:'t'},(RKIND[s.kind]||s.kind)+': „'+s.out+'”'+(s.note?' – '+s.note:'')),
  s.status==='vár'?xBtn('Futtatás…',()=>rqStep(s)):null,s.status==='vár'?xBtn('Kihagyás',()=>rqAct('skip',{job:J.id,step:s.id},'…'),'ghost'):null))));
 out.push(h('div',{class:'sec'},h('h4',{},'Forrásjelöltek ('+(J.pool||[]).length+') – a jelentésbe legfeljebb 5 kerül'),
  ...(J.pool||[]).map(p=>h('div',{class:'src'},rqLink(p.url,p.title),h('span',{class:'x-note'},' · '+p.origin),p.injection?h('span',{class:'warn'},' ⚠ injekciógyanú – utasításnak nem tekintem'):null)),
  (J.pool||[]).length?null:h('div',{class:'x-note'},'Még nincs forrás. Futtass egy lépést, vagy adj meg linket.')));
 const acts=[xBtn('Jelentés készítése',()=>rqAct('report',{job:J.id},'jelentés készül…'))];
 if(J.opts&&J.opts.web&&J.round<3&&!steps.some(s=>s.status==='vár'))acts.push(xBtn('Még egy kör ('+(J.round+1)+'/3)',()=>rqAct('more',{job:J.id},'…'),'ghost'));
 out.push(h('div',{class:'row'},...acts));
 if(R){const c=R.check||{items:[]};const bad={};c.items.forEach(it=>{bad[it.text]=it.status});
  out.push(h('div',{class:'sec'},h('h4',{},'Jelentés'),h('div',{class:'rep'},...c.items.map(it=>{const st=DSTAT[it.status]||['',''];return h('span',{},h('span',{class:'s '+st[0],title:st[1]},it.text),' ')})),
   h('div',{class:'legend x-note'},'Ellenőrzés kóddal: '+(c.supported+c.uncited)+'/'+c.total+' mondat alátámasztva'+(R.by_model?'':' · modell nélkül: a forrásokból kiemelt mondatok')),
   ...(R.conflicts||[]).map(x=>h('div',{class:'cf'},'Lehetséges ellentmondás – „'+x.key+'”: ['+x.a+'] ↔ ['+x.b+'] · '+x.why)),
   (R.gaps||[]).length?h('div',{class:'x-note'},'Nem lefedett: '+R.gaps.join(', ')):null,
   ...(R.sources||[]).map(s=>h('div',{class:'src'},'['+s.n+'] ',rqLink(s.url,s.title),h('span',{class:'x-note'},' · '+s.origin))),
   (R.files||[]).length?h('div',{class:'x-note'},'Mentve a Kimenet mappába: '+R.files.map(f=>f.split(/[\\/]/).pop()).join(', ')):null))}
 return out}
function resCard(){if(RQ.list===null){RQ.list={items:[]};rqLoad()}
 const L=RQ.list||{};
 const inp=h('input',{type:'search',value:RQ.q,placeholder:'Kutatási kérdés…','aria-label':'Kutatási kérdés',autocomplete:'off'});inp.oninput=()=>{RQ.q=inp.value};
 const urls=h('input',{type:'text',value:RQ.urls,placeholder:'Linkek (https://…, opcionális)','aria-label':'Linkek',autocomplete:'off'});urls.oninput=()=>{RQ.urls=urls.value};
 const w=h('input',{type:'checkbox',checked:RQ.web});w.onchange=()=>{RQ.web=w.checked};
 const o=h('input',{type:'checkbox',checked:RQ.oracle});o.onchange=()=>{RQ.oracle=o.checked};
 const start=()=>{if(RQ.q.trim())rqAct('start',{query:RQ.q,urls:RQ.urls,web:RQ.web,oracle:RQ.oracle},'indul…')};
 inp.onkeydown=e=>{if(e.key==='Enter')start()};
 const jobs=(L.items||[]).map(j=>h('div',{class:'job'+(RQ.cur===j.id?' on':''),onclick:()=>{RQ.cur=RQ.cur===j.id?0:j.id;RQ.job=null;rqLoad()}},
  h('span',{class:'x-chip'},'#'+j.id),h('b',{},j.query),h('span',{class:'x-note'},j.sources+' forrás'+(j.waiting?' · '+j.waiting+' vár':'')+' · '+j.status)));
 return h('div',{class:'x-card rq'},h('h3',{},'Kutatás forrásokkal'),
  h('div',{class:'x-note'},'Tudástár és Kiwix azonnal; webkeresés (Brave), linkek és külső AI csak lépésenként, jóváhagyással – előtte látod, pontosan mi megy ki. Pénzügyi és beszállítói adat nem hagyja el a gépet. Legfeljebb 5 forrás, 3 kör; jelentés MD + DOCX a Kimenet mappába.'),
  L.err?h('div',{class:'x-note'},'Nem érhető el: '+L.err):null,
  h('div',{class:'row'},inp),h('div',{class:'row'},urls),
  h('div',{class:'row'},h('label',{class:'rq-ck'},w,'Webkeresés (Brave)'+(L.brave===false?' – nincs kulcs: Gépház → Integrációk':'')),
   h('label',{class:'rq-ck'},o,'Külső AI is'+(L.oracle?' ('+L.oracle+')':' – nincs kulcs')),xBtn(RQ.busy||'Indítás',start)),
  RQ.msg?h('div',{class:'x-note'},RQ.msg):null,
  jobs.length?h('div',{class:'jobs'},...jobs):null,
  RQ.cur&&RQ.job?h('div',{},...rqJob(RQ.job)):null)}
(()=>{const _kr=kbRender;kbRender=function(){_kr.apply(this,arguments);const st=$('v-kb')&&$('v-kb').querySelector('.x-stack');
 if(st&&!st.querySelector('.rq')){const d=st.querySelector('.dq');const c=resCard();if(d)d.after(c);else st.prepend(c)}};RENDER.kb=kbRender})();
'''

VOX_CSS = r'''
.apbar{position:fixed;left:50%;transform:translateX(-50%);bottom:96px;z-index:60;width:min(640px,calc(100% - 32px));background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:16px;box-shadow:0 10px 30px #0003;padding:12px 14px;display:flex;flex-direction:column;gap:8px}
.apbar .ap-sum{font-size:14px;white-space:pre-wrap;line-height:1.45;max-height:30vh;overflow:auto}
.apbar .ap-bt{display:flex;gap:8px;flex-wrap:wrap}
.apbar .ap-h{font-size:12.5px;color:var(--dim);font-weight:600}
@media(min-width:900px){.apbar{bottom:24px}}
'''

VOX_JS = r'''
/* ===== Jóváhagyó sáv (6.0, G5): a hangból / máshonnan indított jóváhagyás koppintással ===== */
(()=>{let shown='';
 let ST={};
 async function poll(){try{const r=await fetch('/api/state');if(r.ok)ST=await r.json()}catch(e){}}
 function bar(){const st=ST||{};let el=document.querySelector('.apbar');
  const want=st.pending&&st.pending_summary&&view!=='chat'&&view!=='rad'?st.pending_summary:'';
  if(!want){if(el)el.remove();shown='';return}
  if(el&&shown===want)return;if(el)el.remove();shown=want;
  el=h('div',{class:'apbar',role:'alertdialog','aria-label':'Jóváhagyásra vár'},h('b',{class:'ap-h'},'Jóváhagyásra vár'),h('div',{class:'ap-sum'},want),
   h('div',{class:'ap-bt'},xBtn('Igen, jóváhagyom',()=>{el.remove();shown='';go('chat');say('igen')}),xBtn('Nem',()=>{el.remove();shown='';go('chat');say('nem')},'ghost')));
  document.body.appendChild(el)}
 setInterval(async()=>{if(document.hidden)return;await poll();bar()},2000)})();
'''
