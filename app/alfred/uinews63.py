"""6.3 Hírtérkép a Hírek oldalon (az intellAgents OSINT-irányítópult mintájára, saját kóddal, CDN nélkül).

Térkép fül: Natural Earth körvonal (külön, lustán töltött /api/news/map), helyenként pötty a hírek számával,
kategória-, idő- (6/24/48/72 óra), hely- és régiószűrő (Világ / Európa / Magyarország), húzás és nagyítás.
A hely nélküli hír nem kerül térképre (nincs kitalált koordináta). Összefoglalás csak kérésre, a chatben
(„foglald össze a híreket: …” -> news.brief, helyi modell eszköz nélkül). Külső szöveg csak textContent-tel.
"""

N63_CSS = r"""
#v-news .n63bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:12px 0}
#v-news .n63seg{display:inline-flex;background:var(--soft);border:1px solid var(--line);border-radius:999px;padding:3px;gap:2px}
#v-news .n63seg button{border:0;background:transparent;color:var(--dim);font:inherit;font-size:13px;padding:6px 12px;border-radius:999px;cursor:pointer;min-height:32px}
#v-news .n63seg button.on{background:var(--card);color:var(--ink);box-shadow:0 1px 3px rgba(0,0,0,.12);font-weight:600}
#v-news .n63cats{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 12px}
#v-news .n63cat{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:5px 11px;font:inherit;font-size:13px;cursor:pointer;min-height:32px}
#v-news .n63cat i{width:9px;height:9px;border-radius:50%;display:inline-block;flex:none}
#v-news .n63cat b{font-weight:600;color:var(--dim);font-size:12px}
#v-news .n63cat.on{border-color:var(--ink);box-shadow:inset 0 0 0 1px var(--ink)}
#v-news .n63cat.off{opacity:.45}
#v-news .n63grid{display:grid;grid-template-columns:minmax(0,1.55fr) minmax(0,1fr);gap:14px;align-items:start}
#v-news .n63map{position:relative;padding:0;overflow:hidden}
#v-news .n63svg{display:block;width:100%;height:auto;aspect-ratio:16/10;background:var(--map-sea);touch-action:none;cursor:grab;user-select:none}
#v-news .n63svg.drag{cursor:grabbing}
#v-news .n63svg .land{fill:var(--map-land);stroke:var(--map-coast);stroke-width:.6;vector-effect:non-scaling-stroke}
#v-news .n63svg .hu{fill:var(--map-hu);stroke:var(--map-hu-line);stroke-width:1.2;vector-effect:non-scaling-stroke}
#v-news .n63svg .dot{stroke:var(--map-sea);stroke-width:1.4;vector-effect:non-scaling-stroke;cursor:pointer;opacity:.92}
#v-news .n63svg .dot.sel{stroke:var(--on-strong);stroke-width:2.6;opacity:1}
#v-news .n63svg .dot:focus{outline:none;stroke:var(--on-strong);stroke-width:2.6}
#v-news .n63svg text{fill:var(--map-ink);paint-order:stroke;stroke:var(--map-sea);stroke-linejoin:round;pointer-events:none;font-weight:600}
#v-news .n63zoom{position:absolute;right:10px;top:10px;display:flex;flex-direction:column;gap:6px}
#v-news .n63zoom button{width:36px;height:36px;border-radius:10px;border:1px solid rgba(255,255,255,.18);background:rgba(15,29,42,.82);color:var(--map-ink);font-size:18px;cursor:pointer}
#v-news .n63leg{position:absolute;left:10px;bottom:8px;font-size:11px;color:var(--map-dim);background:rgba(15,29,42,.75);padding:3px 8px;border-radius:8px}
#v-news .n63stat{font-size:13px;color:var(--dim);margin:0 0 10px}
#v-news .n63list{display:flex;flex-direction:column;gap:2px;max-height:640px;overflow:auto}
#v-news .n63it{padding:10px 4px;border-bottom:1px solid var(--line)}
#v-news .n63it:last-child{border-bottom:0}
#v-news .n63it .tt{font-weight:600;color:var(--ink);text-decoration:none;line-height:1.35}
#v-news .n63it .m{font-size:12px;color:var(--dim);margin-top:4px}
#v-news .n63tags{display:flex;gap:5px;flex-wrap:wrap;margin-top:6px}
#v-news .n63tag{font-size:11px;border-radius:999px;padding:2px 8px;background:var(--soft);color:var(--ink);display:inline-flex;gap:5px;align-items:center}
#v-news .n63tag i{width:7px;height:7px;border-radius:50%;display:inline-block}
#v-news .n63tag.pl{background:transparent;border:1px solid var(--line);color:var(--dim)}
#v-news .n63head{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:8px}
#v-news .n63head h2{margin:0;font-size:16px;flex:1;min-width:140px}
#v-news .n63q{flex:1;min-width:160px;max-width:280px}
@media(max-width:1100px){#v-news .n63grid{grid-template-columns:1fr}#v-news .n63list{max-height:none}}
@media(max-width:640px){#v-news .n63svg{aspect-ratio:4/3}#v-news .n63seg button{padding:6px 9px}#v-news .n63cats{flex-wrap:nowrap;overflow-x:auto;padding-bottom:4px;scrollbar-width:none}#v-news .n63cat{flex:none}#v-news .n63q{max-width:none}}
"""

N63_JS = r"""
const N63={lr:undefined,tab:'map',h:24,cats:[],place:'',reg:'europa',vb:null,data:null,map:null,busy:false,at:0,q:''};
const n63Old=renderNews;
const N63NS='http://www.w3.org/2000/svg';
function n63s(tag,attrs,...kids){const e=document.createElementNS(N63NS,tag);for(const [k,v] of Object.entries(attrs||{})){if(k.startsWith('on'))e[k]=v;else e.setAttribute(k,v)}for(const c of kids)if(c!=null)e.appendChild(typeof c==='string'?document.createTextNode(c):c);return e}
function n63Ago(m){if(m==null)return '';if(m<1)return 'most';if(m<60)return m+' perce';const h=Math.floor(m/60);return h<48?h+' órája':Math.floor(h/24)+' napja'}
async function n63Load(force){if(N63.busy)return;if(!force&&N63.data&&Date.now()-N63.at<60000)return;N63.busy=true;
 try{const [d,m]=await Promise.all([xapi('/api/news/intel?h='+N63.h),N63.map?Promise.resolve(N63.map):xapi('/api/news/map')]);
  N63.data=d;N63.map=m;N63.at=Date.now();if(!N63.vb)n63Fit(N63.reg)}
 catch(e){N63.data={err:e.message}}
 N63.busy=false;if(view==='news'&&N63.tab==='map')n63Render()}
function n63Cat(id){return (N63.data&&N63.data.cats||[]).find(c=>c.id===id)||{label:id,color:'var(--dim)'}}
function n63PlaceRec(id){return (N63.data&&N63.data.places||[]).find(p=>p.id===id)}
function n63Match(it){const d=N63.data;
 if(N63.cats.length&&!it.cats.some(c=>N63.cats.includes(c)))return false;
 if(N63.place){const sel=n63PlaceRec(N63.place);if(!sel)return false;
  const whole=sel.name===sel.country;
  if(!it.places.some(pid=>{if(pid===N63.place)return true;if(!whole)return false;const p=n63PlaceRec(pid);return p&&p.country===sel.country}))return false}
 const q=N63.q.trim().toLowerCase();if(q&&!(it.title+' '+it.summary+' '+it.source).toLowerCase().includes(q))return false;
 return true}
function n63Places(){const d=N63.data,agg={};
 for(const it of d.items){if(N63.cats.length&&!it.cats.some(c=>N63.cats.includes(c)))continue;
  const q=N63.q.trim().toLowerCase();if(q&&!(it.title+' '+it.summary+' '+it.source).toLowerCase().includes(q))continue;
  for(const pid of it.places){const p=n63PlaceRec(pid);if(!p)continue;const a=agg[pid]||(agg[pid]={p,n:0,cats:{}});a.n++;
   for(const c of it.cats)a.cats[c]=(a.cats[c]||0)+1}}
 return Object.values(agg).map(a=>{let top=null;for(const c of Object.keys(a.cats))if(!top||a.cats[c]>a.cats[top])top=c;return Object.assign({},a.p,{n:a.n,top})}).sort((a,b)=>b.n-a.n)}
function n63SetVb(vb){const m=N63.map;const w=Math.max(20,Math.min(m.w,vb[2])),hh=w*vb[3]/vb[2];
 N63.vb=[Math.max(-m.w*.1,Math.min(m.w*1.1-w,vb[0])),Math.max(-m.h*.1,Math.min(m.h*1.1-hh,vb[1])),w,hh];
 const s=$('n63svg');if(s){s.setAttribute('viewBox',N63.vb.join(' '));n63Dots(s)}}
function n63Fit(reg){const v=N63.map.views[reg],ar=10/16,w=Math.max(v[2],v[3]/ar);N63.reg=reg;
 n63SetVb([v[0]+v[2]/2-w/2,v[1]+v[3]/2-w*ar/2,w,w*ar])}
function n63Zoom(f,cx,cy){const v=N63.vb;cx=cx==null?v[0]+v[2]/2:cx;cy=cy==null?v[1]+v[3]/2:cy;
 n63SetVb([cx-(cx-v[0])*f,cy-(cy-v[1])*f,v[2]*f,v[3]*f])}
function n63Dots(svg){const g=svg.querySelector('#n63dots');if(!g)return;const rc=svg.getBoundingClientRect(),v=N63.vb;const k=rc.width>0?Math.max(v[2]/rc.width,v[3]/rc.height):v[2]/760,ps=n63Places();
 const nodes=[];
 ps.forEach((p,i)=>{const r=(4.5+2.8*Math.sqrt(p.n))*k,col=n63Cat(p.top).color;
  nodes.push(n63s('circle',{class:'dot'+(N63.place===p.id?' sel':''),cx:p.x,cy:p.y,r:r.toFixed(2),style:'fill:'+col,tabindex:'0',role:'button',
   'aria-label':p.name+': '+p.n+' hír',onclick:ev=>{ev.stopPropagation();N63.place=N63.place===p.id?'':p.id;n63Render()},
   onkeydown:ev=>{if(ev.key==='Enter'){N63.place=N63.place===p.id?'':p.id;n63Render()}}},n63s('title',{},p.name+' – '+p.n+' hír')));
  if(i<10||v[2]<500||N63.place===p.id)nodes.push(n63s('text',{x:(p.x+r+3*k).toFixed(2),y:(p.y+4*k).toFixed(2),'font-size':(12*k).toFixed(2),'stroke-width':(3*k).toFixed(2)},p.name+' '+p.n))});
 g.replaceChildren(...nodes)}
function n63Svg(){const m=N63.map;if(!N63.vb)N63.vb=m.views[N63.reg].slice();
 const svg=n63s('svg',{id:'n63svg',class:'n63svg',viewBox:N63.vb.join(' '),role:'img','aria-label':'Hírtérkép',preserveAspectRatio:'xMidYMid meet'},
  n63s('path',{class:'land',d:m.world}),n63s('path',{class:'hu',d:m.hu}),n63s('g',{id:'n63dots'}));
 let drag=null;
 const pt=ev=>{const r=svg.getBoundingClientRect(),v=N63.vb,s=Math.max(v[2]/r.width,v[3]/r.height),ox=(r.width-v[2]/s)/2,oy=(r.height-v[3]/s)/2;
  return [v[0]+(ev.clientX-r.left-ox)*s,v[1]+(ev.clientY-r.top-oy)*s,s]};
 svg.onpointerdown=ev=>{if(ev.target.classList&&ev.target.classList.contains('dot'))return;drag={x:ev.clientX,y:ev.clientY,vb:N63.vb.slice(),s:pt(ev)[2],moved:false};svg.classList.add('drag');try{svg.setPointerCapture(ev.pointerId)}catch(e){}};
 svg.onpointermove=ev=>{if(!drag)return;const dx=ev.clientX-drag.x,dy=ev.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>3)drag.moved=true;
  n63SetVb([drag.vb[0]-dx*drag.s,drag.vb[1]-dy*drag.s,drag.vb[2],drag.vb[3]])};
 svg.onpointerup=svg.onpointercancel=ev=>{if(drag&&!drag.moved&&N63.place&&ev.type==='pointerup'){N63.place='';n63Render()}drag=null;svg.classList.remove('drag')};
 svg.onwheel=ev=>{ev.preventDefault();const p=pt(ev);n63Zoom(ev.deltaY>0?1.25:0.8,p[0],p[1])};
 svg.ondblclick=ev=>{const p=pt(ev);n63Zoom(0.6,p[0],p[1])};
 n63Dots(svg);return svg}
function n63Item(it){const u=safeUrl(it.link);
 return h('div',{class:'n63it'},u?h('a',{class:'tt',href:u,target:'_blank',rel:'noopener noreferrer'},it.title):h('span',{class:'tt'},it.title),
  h('div',{class:'m'},it.source+' · '+n63Ago(it.age_min)+(it.coverage>1?' · '+it.coverage+' portál írja':'')),
  h('div',{class:'n63tags'},...it.cats.map(c=>{const k=n63Cat(c);return h('span',{class:'n63tag'},h('i',{style:'background:'+k.color}),k.label)}),
   ...it.places.map(pid=>{const p=n63PlaceRec(pid);return p?h('button',{class:'n63tag pl',style:'cursor:pointer;font:inherit;font-size:11px',onclick:()=>{N63.place=pid;n63Render()}},'📍 '+p.name):null})))}
function n63Brief(){const p=N63.place?n63PlaceRec(N63.place):null,c=N63.cats.length===1?n63Cat(N63.cats[0]):null;
 const topic=p?p.name:c?c.label:(N63.q.trim()||'');go('chat');say('foglald össze a híreket'+(N63.h!==24?' '+N63.h+' óra':'')+(topic?': '+topic:''))}
function n63Bar(){const tab=(id,l)=>h('button',{class:'chip'+(N63.tab===id?' on':''),onclick:()=>{N63.tab=id;if(id!=='map')newsTab=id;renderNews()}},l);
 const s=D.news?D.news.status:null;
 return h('div',{class:'chips'},tab('map','Térkép'),tab('top','Top 50 hír'),tab('portals','Top 25 portál'),h('span',{class:'sp'}),
  h('button',{class:'btn ghost',onclick:()=>say('frissítsd a híreket',{quiet:true})},ico('arrow',15),'Frissítés'),
  s?h('button',{class:'btn',onclick:()=>say(s.following?'állítsd le a hírkövetést':'kövesd a híreket',{quiet:true})},ico('bolt',15),s.following?'Követés leállítása':'Követés bekapcsolása'):null)}
function n63Render(){const v=$('v-news');const d=N63.data;
 if(!d||!N63.map){v.replaceChildren(n63Bar(),card('',h('div',{class:'empty'},'Hírtérkép betöltése…')));n63Load();return}
 if(d.err){v.replaceChildren(n63Bar(),card('',h('div',{class:'empty'},'A hírtérkép nem töltődött be: '+d.err)));return}
 const seg=(opts,cur,fn)=>h('div',{class:'n63seg'},...opts.map(([k,l])=>h('button',{class:cur===k?'on':'',onclick:()=>fn(k)},l)));
 const time=seg(d.windows.map(w=>[w,w+' óra']),N63.h,w=>{N63.h=w;N63.place='';N63.data=null;n63Render();n63Load(true)});
 const reg=seg([['vilag','Világ'],['europa','Európa'],['magyar','Magyarország']],N63.reg,r=>{N63.reg=r;n63Fit(r);n63Render()});
 const qi=h('input',{autocomplete:'off',placeholder:'Szűrés szóra…',value:N63.q,oninput:e=>{N63.q=e.target.value;n63ListOnly()}});
 const bar2=h('div',{class:'n63bar'},time,reg,h('label',{class:'srch n63q'},ico('search',16),qi));
 const cats=h('div',{class:'n63cats'},h('button',{class:'n63cat'+(N63.cats.length?'':' on'),onclick:()=>{N63.cats=[];n63Render()}},'Mind ',h('b',{},String(d.items.length))),
  ...d.cats.filter(c=>c.n>0).map(c=>h('button',{class:'n63cat'+(N63.cats.includes(c.id)?' on':N63.cats.length?' off':''),title:'Kattintás: szűrés; több is választható',
   onclick:()=>{N63.cats=N63.cats.includes(c.id)?N63.cats.filter(x=>x!==c.id):N63.cats.concat([c.id]);n63Render()}},h('i',{style:'background:'+c.color}),c.label+' ',h('b',{},String(c.n)))));
 const mapCard=card('n63map',n63Svg(),h('div',{class:'n63zoom'},h('button',{'aria-label':'Nagyítás',onclick:()=>n63Zoom(0.7)},'+'),h('button',{'aria-label':'Kicsinyítés',onclick:()=>n63Zoom(1.4)},'−')),
  h('div',{class:'n63leg'},'Húzd a térképet · görgő/+ − nagyít · '+N63.map.source));
 const right=card('',h('div',{id:'n63right'}));
 if(!d.items.length){v.replaceChildren(n63Bar(),bar2,card('',h('div',{class:'empty'},'Ebben az időablakban nincs letöltött hír. A letöltés jóváhagyást kér (a hírportálok szervereit érinti).'),
   h('button',{class:'btn',onclick:()=>say('frissítsd a híreket',{quiet:true})},ico('arrow',15),'Hírek betöltése')));return}
 v.replaceChildren(n63Bar(),bar2,cats,h('div',{class:'n63grid'},mapCard,right));n63ListOnly()}
function n63ListOnly(){const box=$('n63right');if(!box)return;const d=N63.data;const rows=d.items.filter(n63Match);
 const p=N63.place?n63PlaceRec(N63.place):null;
 const svg=$('n63svg');if(svg)n63Dots(svg);
 box.replaceChildren(h('div',{class:'n63head'},h('h2',{},p?'📍 '+p.name:N63.cats.length===1?n63Cat(N63.cats[0]).label:'Hírek'),
   p?h('button',{class:'chip on',onclick:()=>{N63.place='';n63Render()}},p.name+' ✕'):null,
   h('button',{class:'btn ghost',title:'A helyi modell foglalja össze a chatben, csak ezekből a címekből',onclick:n63Brief},ico('chat',15),'Összefoglalás')),
  h('div',{class:'n63stat'},rows.length+' hír · '+d.placed+' helyhez kötve, '+d.unplaced+' hely nélkül (az nem kerül térképre) · elmúlt '+d.hours+' óra'),
  h('div',{class:'n63list'},...(rows.length?rows.slice(0,80).map(n63Item):[h('div',{class:'empty'},'Nincs találat erre a szűrésre.')])))}
renderNews=function(){const lr=D&&D.news&&D.news.status?D.news.status.last_refresh:null;if(lr!==N63.lr){const first=N63.lr===undefined;N63.lr=lr;if(!first)N63.at=0}
 if(N63.tab!=='map'){n63Old();const v=$('v-news'),bar=v.firstChild;if(bar&&bar.classList&&bar.classList.contains('chips'))v.replaceChild(n63Bar(),bar);return}
 n63Render();n63Load()};
RENDER.news=renderNews;
"""
