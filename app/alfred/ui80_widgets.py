"""UI-80: Widgetek fül és az ügynök-widgetek közös rajzolója.

- A `tiles80` widgetjei (w-*) egy közös rajzolóval jelennek meg a kezdőlapon is: nagy érték, felirat, legfeljebb 4 sor
  és az ügynök elmúlt 24 órás tevékenysége.
- Widgetek fül (Ma › Widgetek): minden ügynök (33 + a 9.x 4 „hamarosan” figyelője) a roster sorrendjében, élő előnézettel;
  „Kezdőlapra” / „Levétel” és méretváltás – mentés a meglévő elrendezés-mentésbe (`POST /api/tiles/layout`, olvasás módban 409).
- Külső szöveg csak textContent-tel (h()), szín csak #hex formában kerül stílusba.
"""

W80_CSS = r"""
.w80-big{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;margin-top:6px}
.w80-big b{font-size:30px;font-weight:700;line-height:1.1;overflow-wrap:anywhere}
.w80-big span{font-size:13px}
.w80-rows{display:flex;flex-direction:column;gap:6px;margin-top:10px}
.w80-rows .o63-row{justify-content:space-between}
.w80-rows .o63-row span{flex:1 1 45%;min-width:4em;overflow-wrap:anywhere}
.w80-rows .o63-row b{flex:0 1 auto;min-width:0;text-align:right;overflow-wrap:anywhere;white-space:normal}
.w80-rows .o63-row{gap:8px;align-items:flex-start}
.w80-act{font-size:12px;margin-top:10px}
.w80-ag{display:inline-flex;gap:6px;align-items:center;font-size:12px}
.w80-av{flex:none;width:40px;height:40px;border-radius:12px;display:grid;place-items:center;background:color-mix(in srgb,currentColor 14%,transparent)}
.w80-ag i{width:8px;height:8px;border-radius:50%;display:inline-block}
#v-widgets .w80-wrap{display:flex;flex-direction:column;gap:16px;padding-bottom:24px}
#v-widgets .w80-top{display:flex;gap:12px;align-items:flex-end;justify-content:space-between;flex-wrap:wrap}
#v-widgets .w80-top h2{margin:0;font-size:24px}
#v-widgets .w80-top p{margin:4px 0 0;font-size:14px}
#v-widgets .w80-q{min-height:44px;min-width:min(320px,100%);padding:0 14px;border-radius:12px;border:1px solid var(--line);background:var(--surf,var(--card));color:var(--ink)}
.w80-agent{background:var(--surf,var(--card));border:1px solid var(--line);border-radius:var(--r,16px);padding:16px}
.w80-agent>header{display:flex;gap:12px;align-items:center;margin-bottom:12px;flex-wrap:wrap}
.w80-agent>header>div{flex:1 1 220px}
.w80-agent>header h3{margin:0;font-size:16px}
.w80-agent>header .dim{font-size:13px}
.w80-agent>header .chip{margin-left:auto;font-size:12px;font-weight:700;padding:3px 10px;border-radius:999px;background:var(--surf2,var(--soft));white-space:nowrap}
.w80-host.o63w.alap{background:none;padding:0;border-radius:0;min-height:0}
.w80-host .t70:not(.hero){background:#f1f8f4;color:#14231d}
.w80-host .o63g{grid-template-columns:repeat(auto-fill,minmax(240px,1fr))}
.w80-host .t70-2x1,.w80-host .t70-2x2{grid-column:span 2}
.w80-ctl{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}
.w80-host .hero{flex-wrap:wrap}.w80-host .hero>.w80-ctl{flex-basis:100%}
.w80-ctl button{min-height:44px;padding:0 14px;border-radius:12px;font-weight:600;font-size:13px;border:1px solid rgba(0,0,0,.12);background:rgba(255,255,255,.85);color:#14231d;cursor:pointer}
.w80-ctl button[aria-pressed=true]{background:#1f6b4f;color:#fff;border-color:#1f6b4f}
.w80-ctl button:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
@media (max-width:640px){.w80-host .t70-2x1,.w80-host .t70-2x2{grid-column:auto}.w80-host .o63g{grid-template-columns:1fr}}
"""

W80_JS = r"""
/* ---------- UI-80: ügynök-widgetek + Widgetek fül ---------- */
const W80={q:'',busy:false,ag:null,err:''};
const w80Col=c=>/^#[0-9a-fA-F]{3,8}$/.test(c||'')?c:'#7d8a90';
function w80Body(d){const a=d.act||{};
 return [h('div',{class:'w80-big'},h('b',{},String(d.big===undefined||d.big===null?'–':d.big)),h('span',{class:'dim'},d.cap||'')),
  (d.rows||[]).length?h('div',{class:'w80-rows'},(d.rows||[]).map(r=>h('div',{class:'o63-row'},h('span',{},r.t),r.v?h('b',{},r.v):null))):null,
  h('div',{class:'w80-act dim'},a.n?'24 óra: '+a.n+' művelet'+(a.last?' · utoljára '+a.last:''):'24 óra: nem dolgozott')]}
function w80R(d,sz,t){const m=(T70.meta&&T70.meta[t.id])||{};
 return {head:h('span',{class:'w80-ag'},h('i',{style:'background:'+w80Col(m.color)}),m.agent_name||''),body:w80Body(d)}}
function w80Reg(){if(T70.meta)for(const id in T70.meta)if(id.startsWith('w-')&&!T70R[id])T70R[id]=w80R}
{const _m=t70Meta;t70Meta=async function(){await _m.apply(this,arguments);w80Reg()}}
(()=>{VIEWS.push(['widgets','Widgetek','home']);const s=document.createElement('section');s.className='view o63';s.id='v-widgets';$('v-home').after(s);
 const b=h('button',{class:'nb nsec',id:'nb-widgets','aria-label':'Widgetek',onclick:()=>go('widgets')},ico('home',21),h('span',{class:'tip'},'Widgetek'));const m=$('nb-more');if(m)m.parentNode.insertBefore(b,m);
 if(typeof navRender==='function')navRender()})();
async function w80Load(force){if(W80.busy)return;W80.busy=true;
 try{if(force||!T70.meta||!W80.ag||Date.now()-T70.mt>300000){const d=await xapi('/api/tiles');T70.mt=Date.now();
   T70.meta=Object.fromEntries(d.tiles.map(t=>[t.id,t]));if(!T70.edit)T70.lay=d.layout;W80.ag=d.agents||[];W80.err='';w80Reg()}
  const ttl=id=>{const s=T70.data[id]&&T70.data[id].state;return (s==='limited'||s==='error'?30:T70.meta[id].refresh)*1000};
  const due=Object.keys(T70.meta).filter(id=>force||!T70.data[id]||Date.now()-(T70.at[id]||0)>ttl(id));
  await Promise.all(due.map(async id=>{T70.at[id]=Date.now();try{T70.data[id]=await xapi('/api/tiles/'+encodeURIComponent(id))}catch(e){T70.data[id]={state:'error',label:'HIBA',reason:e.message}}}))}
 catch(e){W80.err=e.message}finally{W80.busy=false}
 if(view==='widgets')w80List()}
async function w80Set(id,fn){const x=T70.lay&&T70.lay.find(y=>y.id===id);if(!x)return;fn(x);W80.focus=document.activeElement&&document.activeElement.dataset.w80f;
 await t70Save();w80List()}
function w80Size(id){w80Set(id,x=>{const s=T70.meta[id].sizes,i=s.indexOf(x.size);x.size=s[(i+1)%s.length]})}
const W80ST={ok:'KÉSZ',sleeping:'ALSZIK',soon:'HAMAROSAN'};
function w80Agent(a){const ms=Object.values(T70.meta).filter(m=>m.agent===a.id);if(!ms.length)return null;
 const onN=ms.filter(m=>{const x=T70.lay.find(y=>y.id===m.id);return x&&x.on}).length;
 const cells=ms.map(m=>{const x=T70.lay.find(y=>y.id===m.id)||{id:m.id,size:m.size,on:false};
  const el=t70Tile({id:x.id,size:x.size,on:x.on},true,true);el.classList.remove('nav');el.removeAttribute('role');el.removeAttribute('tabindex');el.onclick=null;el.onkeydown=null;
  el.append(h('div',{class:'w80-ctl'},
   h('button',{'data-w80f':m.id+':on','aria-pressed':String(!!x.on),'aria-label':(x.on?'Levétel a kezdőlapról: ':'Kezdőlapra: ')+t70T(m),
    onclick:()=>w80Set(m.id,y=>{y.on=!y.on;if(y.on)T70.data[m.id]=T70.data[m.id]||null})},x.on?'✓ A kezdőlapon':'+ Kezdőlapra'),
   m.sizes.length>1?h('button',{'data-w80f':m.id+':s','aria-label':'Méret: '+T70SZ[x.size]+' – '+t70T(m),onclick:()=>w80Size(m.id)},'Méret: '+T70SZ[x.size]):null));
  return el});
 return h('section',{class:'w80-agent','data-agent':a.id},
  h('header',{},h('span',{class:'w80-av',style:'color:'+w80Col(a.color)},ico80('ag-'+a.id,22)),h('div',{style:'min-width:0'},h('h3',{},a.name),h('div',{class:'dim'},a.role)),
   h('span',{class:'chip'},(W80ST[a.state]||a.state)+(onN?' · '+onN+' a kezdőlapon':''))),
  h('div',{class:'o63w alap w80-host'},h('div',{class:'o63g t70g'},cells)))}
function w80List(){const box=$('w80-list');if(!box)return;
 if(!T70.meta||!T70.lay||!W80.ag){box.replaceChildren(h('div',{class:'dim'},W80.err?'A widgetek nem tölthetők be: '+W80.err:'Widgetek betöltése…'));return}
 const q=(W80.q||'').toLowerCase().trim();
 const ag=W80.ag.filter(a=>!q||(a.name+' '+a.role+' '+Object.values(T70.meta).filter(m=>m.agent===a.id).map(m=>m.title+' '+m.title_en).join(' ')).toLowerCase().includes(q));
 const n=Object.keys(T70.meta).length,on=T70.lay.filter(x=>x.on&&T70.meta[x.id]).length;
 $('w80-sum').textContent=W80.ag.length+' ügynök · '+n+' widget · '+on+' a kezdőlapon';
 const cards=ag.map(w80Agent).filter(Boolean);
 box.replaceChildren(...(cards.length?cards:[h('div',{class:'dim'},'Nincs találat.')]));
 if(W80.focus){const f=box.querySelector('[data-w80f="'+W80.focus+'"]');if(f)f.focus();W80.focus=null}}
function w80Draw(){const v=$('v-widgets');if(!v)return;
 if(!$('w80-list')){const q=h('input',{class:'w80-q',type:'search',placeholder:'Keresés: ügynök vagy widget','aria-label':'Keresés: ügynök vagy widget',
   oninput:()=>{W80.q=q.value;w80List()}});
  v.replaceChildren(h('div',{class:'w80-wrap'},h('div',{class:'w80-top'},h('div',{},h('h2',{},'Widgetek'),
    h('p',{class:'dim'},'Minden ügynök élő csempéi. Tedd a kezdőlapra, amelyiket látni szeretnéd.'),h('p',{class:'dim',id:'w80-sum'},'')),q),
   h('div',{id:'w80-list',style:'display:flex;flex-direction:column;gap:16px'})))}
 w80List();w80Load()}
RENDER.widgets=w80Draw;
setInterval(()=>{if(view==='widgets'&&!document.hidden)w80Load()},15000);
"""
