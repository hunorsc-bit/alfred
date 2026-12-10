"""6.0 felület: Gépház → „Alfréd-mérleg” kártya (G1). Csoportonkénti eredmény sávval, öt mutató, verziónkénti előzmény
(kis oszlopok), visszaesés-figyelmeztetés, napi működés a naplóból, futtatás gombbal (háttérben). Minden szöveg textContent-tel
(h()); innerHTML nincs. Olvasás módban a futtatás 409-et kap."""

W60_CSS = r'''
.w60 .grp{display:grid;grid-template-columns:minmax(120px,1.2fr) 2fr 52px;gap:10px;align-items:center;padding:6px 0;border-top:1px solid var(--line)}
.w60 .grp:first-of-type{border-top:0}
.w60 .bar{height:10px;border-radius:6px;background:var(--soft);overflow:hidden}
.w60 .bar i{display:block;height:100%;border-radius:6px;background:#16a34a}
.w60 .bar i.mid{background:#d97706}.w60 .bar i.low{background:#dc2626}
.w60 .pct{font-variant-numeric:tabular-nums;text-align:right;font-size:13px}
.w60 .mets{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:8px;margin:8px 0}
.w60 .met{border:1px solid var(--line);border-radius:12px;padding:8px 10px}
.w60 .met b{display:block;font-size:20px;font-variant-numeric:tabular-nums}
.w60 .met span{font-size:12px;color:var(--dim)}
.w60 .hist{display:flex;gap:6px;align-items:flex-end;height:64px;overflow-x:auto;padding-top:4px}
.w60 .hcol{display:flex;flex-direction:column;align-items:center;gap:3px;min-width:38px}
.w60 .hcol i{display:block;width:18px;border-radius:4px 4px 0 0;background:#2563eb}
.w60 .hcol small{font-size:10.5px;color:var(--dim);white-space:nowrap}
.w60 .warn{border:1px solid #dc2626;border-radius:12px;padding:8px 10px;margin:8px 0;font-size:13px}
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
