"""7.0-A4: az Áttekintés (Alap téma) csemperácsa.

A csempék listája, sorrendje, mérete és be/ki állapota a szerverről jön (`GET /api/tiles`), az adatuk
csempénként (`GET /api/tiles/<id>`). „Csempék szerkesztése” módban: húzás egérrel, ◀ ▶ gombok
(billentyűzet, kontroller), méretváltás, elrejtés/visszarakás, alaphelyzet – mentés: `POST /api/tiles/layout`.
Az állapot valós: KORLÁTOZVA / HIBA / ALSZIK jelzés a csempén, az okkal.
"""

T70_CSS = r"""
.o63g.t70g{grid-auto-flow:row dense}
.o63 .t70-1x1{grid-column:span 1}.o63 .t70-2x1{grid-column:span 2}.o63 .t70-2x2{grid-column:span 2;grid-row:span 2}
.t70{position:relative;display:flex;flex-direction:column;gap:8px}
.t70.nav{cursor:pointer}
.t70-st{color:color-mix(in srgb,var(--st,var(--dim)) 55%,var(--ink));align-self:flex-start;font-size:11px;font-weight:700;letter-spacing:.06em;padding:2px 8px;border-radius:6px;background:var(--black-a06)}
.t70-why{font-size:12px;line-height:1.5;overflow-wrap:anywhere}
.t70-bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:6px;margin:-4px -6px 4px;border-radius:12px;background:color-mix(in srgb,var(--ink) 8%,transparent)}
.t70-bar b{font-size:12px;margin-right:auto;padding-left:4px}
.t70-bar button,.t70-hid button{min-height:36px;min-width:36px;padding:0 10px;border-radius:10px;border:1px solid var(--line);background:var(--surf);color:var(--ink);font:600 13px inherit;cursor:pointer}
.t70-bar button:disabled{opacity:.4;cursor:default}
.t70-edit .t70{outline:2px dashed color-mix(in srgb,var(--acc) 45%,transparent);outline-offset:2px}
.t70-edit .t70[draggable=true]{cursor:grab}
.t70.drag{opacity:.45}.t70.over{outline:3px solid var(--acc)}
.t70-hid{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.hero.t70{flex-direction:row}
.hero.t70 .t70-bar{background:var(--white-a16);flex-basis:100%}.t70-edit .hero.t70{flex-wrap:wrap}.hero.t70 .t70-bar b{color:var(--on-strong)}
.t70-2x2 .o63-news>div{padding:12px 14px}
@media (max-width:1100px){.o63 .t70-2x1,.o63 .t70-2x2{grid-column:1/-1}}
@media (max-width:640px){.o63 .t70-1x1,.o63 .t70-2x1,.o63 .t70-2x2{grid-column:auto;grid-row:auto}.hero.t70{flex-wrap:wrap}}
"""

T70_JS = r"""
/* ---------- 7.0-A4: csemperács ---------- */
const T70={meta:null,lay:null,data:{},at:{},edit:false,drag:null,mt:0,focus:null,loading:false};
const T70SZ={'1x1':'1×1','2x1':'2×1','2x2':'2×2'};
const t70T=m=>EX.lang==='en'?(m.title_en||m.title):m.title;
async function t70Meta(){T70.mt=Date.now();try{const d=await xapi('/api/tiles');T70.meta=Object.fromEntries(d.tiles.map(t=>[t.id,t]));T70.err='';if(!T70.edit||!T70.lay)T70.lay=d.layout}catch(e){T70.err=e.message}}
async function t70Refresh(force){if(T70.loading)return;T70.loading=true;
 try{if(!T70.meta||Date.now()-T70.mt>300000)await t70Meta();
  const ttl=x=>{const s=T70.data[x.id]&&T70.data[x.id].state;return (s==='limited'||s==='error'?30:T70.meta[x.id].refresh)*1000};
  const due=T70.lay?T70.lay.filter(x=>x.on&&T70.meta[x.id]&&(force||!T70.data[x.id]||Date.now()-(T70.at[x.id]||0)>ttl(x))):[];
  await Promise.all(due.map(async x=>{T70.at[x.id]=Date.now();try{T70.data[x.id]=await xapi('/api/tiles/'+encodeURIComponent(x.id))}catch(e){T70.data[x.id]={state:'error',label:'HIBA',reason:e.message}}}))
 }finally{T70.loading=false}if(view==='home'&&O63.theme==='alap')o63Draw()}
setInterval(()=>{if(view==='home'&&O63.theme==='alap'&&!T70.edit&&!document.hidden)t70Refresh()},15000);
/* --- tartalom csempénként (csak a csempe saját adatából; Rád vár/Ügynökök a már élő ügyfél-állapotot is nézi) --- */
function t70Lines(a){return a.map(l=>h('div',{class:'dim',style:'font-size:12px;line-height:1.6;overflow-wrap:anywhere'},l))}
const T70R={
 napom(d,sz){const c=(d.counts)||{today:0,today_done:0,overdue:0},total=c.today+c.today_done,pct=total?Math.round(c.today_done/total*100):0;
  const ag=o63AgSum(),rad=(typeof RAD!=='undefined'&&RAD.n)||0,EN=EX.lang==='en';
  const head=c.overdue?(EN?['You have ',h('em',{},'overdue'),' tasks']:['Van ',h('em',{},'lejárt'),' teendőd']):c.today?(EN?[h('em',{},String(c.today)),' items waiting today']:['Mára ',h('em',{},String(c.today)),' tétel vár']):(EN?['A ',h('em',{},'calm'),' day ahead']:['Egy ',h('em',{},'nyugodt'),' nap előtted']);
  const lf=d.life,sub=(rad?rad+' döntés vár rád':'Nincs rád váró döntés')+' · '+(O63.team?ag.ok+' ügynök kész'+(ag.lim?', '+ag.lim+' korlátozva':''):'ügynökállapot betöltése…')
   +(lf?(lf.habits?' · szokás: '+lf.habits_done+'/'+lf.habits:'')+' · '+(lf.journal_today?'napló kész':'napló még üres'):'');
  const list=sz==='2x2'?h('div',{style:'display:flex;flex-direction:column;gap:6px;margin-top:14px'},(d.items||[]).map(i=>h('div',{class:'o63-row',style:'background:var(--white-a14)'},h('b',{style:'color:inherit'},fmtItem(i)||'–'),h('span',{},i.title)))):null;
  return {cls:'hero',body:[h('div',{style:'flex:1;min-width:0'},h('span',{class:'pill'},total?'Ma '+total+' tételből '+c.today_done+' kész':'Mára nincs ütemezett tétel'),h('h2',{},head),h('p',{},sub),
    h('div',{class:'acts',style:'display:flex;gap:10px;margin-top:16px;flex-wrap:wrap'},h('button',{class:'hb',onclick:()=>go('rad')},'Rád vár megnyitása'),h('button',{class:'hb gh',onclick:()=>go('tasks')},'Teendők')),list),
   h('div',{class:'ring',role:'img','aria-label':'A mai tételek '+pct+'%-a kész',style:'background:conic-gradient(var(--on-strong) 0 '+pct+'%,var(--white-a2) '+pct+'% 100%)'},
    h('div',{},h('div',{},h('div',{class:'pc',style:'font-size:26px;font-weight:700'},pct+'%'),h('div',{style:'font-size:11px;opacity:.85'},'kész ma'))))]}},
 naptar(d){const tw=(d.week||[]).find(w=>w.today),it=d.items||[];
  return {body:[h('div',{style:'display:flex;align-items:baseline;gap:8px'},h('span',{style:'font-size:32px;font-weight:700;color:var(--ink)'},String(tw?tw.day:new Date().getDate())),h('span',{class:'dim',style:'font-size:13px'},d.date_label||'')),
   h('div',{class:'wk'},(d.week||[]).map(w=>h('div',{class:w.today?'on':''},o63Dow(w.dow),h('b',{},String(w.day))))),
   it.length?it.map(i=>h('div',{class:'o63-row'},h('b',{},fmtItem(i)||'egész nap'),h('span',{},i.title))):h('div',{class:'o63-empty dim'},'Mára nincs naptárbejegyzés.'),
   h('button',{class:'o63-qb',style:'justify-content:center',onclick:()=>go('calendar')},'Naptár')]}},
 gep(d){const lv=d.level,L={ok:['KÉSZ','var(--ok)'],warn:['FIGYELMEZTETÉS','var(--warn)'],critical:['KRITIKUS','var(--crit)']}[lv]||(lv?[lv,'var(--dim)']:['NINCS ADAT','var(--dim)']);
  const used=d.ram_total_gb&&d.ram_free_gb!=null?(d.ram_total_gb-d.ram_free_gb).toFixed(1).replace('.',',')+' / '+d.ram_total_gb+' GB':(d.ram_pct!=null?Math.round(d.ram_pct)+'%':null);
  return {to:'settings',body:[h('div',{class:'big'},h('span',{class:'dot',style:'background:'+L[1]}),L[0]),
   ...t70Lines(['Modell: '+(d.model||'nincs betöltve'),[d.temp!=null?'CPU '+Math.round(d.temp)+' °C':null,d.cpu!=null?'terhelés '+Math.round(d.cpu)+'%':null,used?'memória '+used:null].filter(Boolean).join(' · ')||'—'])]}},
 ugynokok(d){const sl=d.sleeping||0,lim=(d.limited||0)+(d.error||0);
  return {to:'agents',body:[h('div',{class:'big'},(d.ok||0)+' kész'),...t70Lines([lim+' korlátozva · '+sl+' alszik'])]}},
 radvar(d){const rad=(typeof RAD!=='undefined'&&RAD.n)||0;
  const L=(typeof radItems==='function'?radItems():[]).slice(0,2).map(x=>x.k==='appr'?'Jóváhagyás: '+String(x.sum||'').slice(0,60):x.k==='res'?'Kutatási lépés vár':x.k==='inv'?'Számla ellenőrzése · helyben marad':x.k==='upd'?'Frissítés telepítése':x.k==='wch'?String(x.c.title||'').slice(0,60):'döntés');
  if(!L.length&&d.pending)L.push('Jóváhagyás: '+String(d.pending_summary||'').slice(0,60));
  const n=rad||(d.pending?1:0);
  return {to:'rad',body:[h('div',{class:'big',style:n?'color:var(--ink)':''},n?n+' döntés':'Nincs döntés'),...t70Lines(L.length?L:['Minden rendben.'])]}},
 teendok(d){return {to:'tasks',body:[h('div',{class:'big',style:d.overdue?'color:var(--warn)':''},d.n?d.n+' hátra':'Nincs hátra'),
   ...t70Lines((d.items||[]).slice(0,2).map(i=>i.title+(i.bucket==='overdue'?' (lejárt)':'')))]}},
 emlekeztetok(d){const r=d.items||[];
  return {body:[r.length?r.map(i=>h('div',{class:'o63-row',style:'display:block'},h('b',{style:'display:block'},fmtItem(i)||''),h('span',{},i.title))):h('div',{class:'o63-empty dim'},'Nincs függő emlékeztető.'),
   h('button',{class:'o63-qb',style:'justify-content:center;margin-top:auto',onclick:()=>prefill('emlékeztess ','pl. holnap 9-kor, hogy hívjam Pétert')},'+ Emlékeztető')]}},
 szokasok(d,sz){const H=d.habits||[];
  if(!H.length)return {body:[h('div',{class:'o63-empty dim'},'Még nincs szokásod.'),h('button',{class:'o63-qb',style:'justify-content:center;margin-top:auto',onclick:()=>prefill('új szokás: ','pl. séta · futás heti 3')},'+ Szokás')]};
  const st=x=>x.streak?' · '+x.streak+' '+x.unit:'';
  return {body:[h('div',{class:'big'},d.done+' / '+d.total+' kész'),
   h('div',{style:'display:flex;flex-direction:column;gap:4px'},H.slice(0,sz==='1x1'?3:5).map(x=>x.done_today
    ?h('div',{class:'dim',style:'font-size:12px;line-height:1.6;overflow-wrap:anywhere'},'✓ '+x.name+st(x))
    :h('button',{class:'o63-qb',style:'min-height:34px;justify-content:flex-start;font-size:12px','aria-label':'Kipipálom: '+x.name,onclick:()=>ask('megvolt: '+x.name)},'○ '+x.name+st(x))))]}},
 otletek(d,sz){const I=d.items||[];
  if(!I.length)return {body:[h('div',{class:'o63-empty dim'},'Még nincs ötleted.'),h('button',{class:'o63-qb',style:'justify-content:center;margin-top:auto',onclick:()=>prefill('ötlet: ','pl. helyi sajtbolt webshoppal #üzlet')},'+ Ötlet')]};
  return {body:[h('div',{class:'big'},d.open+' nyitott'),...t70Lines(I.slice(0,sz==='1x1'?2:4).map(x=>x.id+'. '+x.text+' · '+x.status)),
   h('button',{class:'o63-qb',style:'justify-content:center;margin-top:auto',onclick:()=>prefill('ötlet: ','pl. helyi sajtbolt webshoppal #üzlet')},'+ Ötlet')]}},
 naplo(d,sz){const m=d.mood,M=d.mood7||[];
  const L=[d.today?'Ma '+d.today+' bejegyzés':'Ma még nincs bejegyzés',d.onthisday?'Ezen a napon: '+d.onthisday+' korábbi bejegyzés':null,'Hangulat ma: '+(m?m+'/5':'–')].filter(Boolean);
  const bars=sz==='2x1'&&M.some(v=>v!=null)?h('div',{role:'img','aria-label':'Hangulat az elmúlt 7 napban',style:'display:flex;gap:4px;align-items:flex-end;height:28px'},M.map(v=>h('div',{style:'flex:1;border-radius:3px;background:'+(v==null?'var(--gray-a2)':'var(--ok)')+';height:'+(v==null?4:Math.round(v/5*28))+'px'}))):null;
  const moods=sz==='2x1'?h('div',{style:'display:flex;gap:4px'},[1,2,3,4,5].map(n=>h('button',{class:'o63-qb',style:'flex:1;min-height:34px;justify-content:center;padding:0','aria-label':'Hangulat: '+n,onclick:()=>ask('hangulat: '+n)},String(n)))):null;
  return {body:[...t70Lines(L),bars,moods,h('button',{class:'o63-qb',style:'justify-content:center;margin-top:auto',onclick:()=>prefill('napló: ','pl. jó nap volt, sokat sétáltam')},'+ Napló')]}},
 arfolyam(d,sz,t){const R=d.rows||[];
  if(!R.length)return {body:[h('div',{class:'o63-empty dim'},t.state==='limited'&&t.reason?t.reason.charAt(0).toUpperCase()+t.reason.slice(1)+'.':'Még nincs árfolyam-adat.')],noState:true};
  const fmt=v=>v.toFixed(2).replace('.',','),pc=v=>(v>0?'+':v<0?'−':'±')+Math.abs(v).toFixed(1).replace('.',',')+'%';
  const spark=(S,up)=>{const NS='http://www.w3.org/2000/svg',W=120,H=28,mn=Math.min(...S),mx=Math.max(...S),k=mx-mn||1;
   const v=document.createElementNS(NS,'svg');for(const [a,b] of Object.entries({viewBox:'0 0 '+W+' '+H,width:W,height:H,role:'img','aria-label':'30 napos trend',style:'flex:none;max-width:40%'}))v.setAttribute(a,b);
   const p=document.createElementNS(NS,'polyline');p.setAttribute('points',S.map((y,i)=>(S.length>1?i/(S.length-1)*W:0).toFixed(1)+','+(H-2-(y-mn)/k*(H-4)).toFixed(1)).join(' '));
   p.setAttribute('fill','none');p.style.stroke=up?'var(--warn)':'var(--ok)';p.setAttribute('stroke-width','1.8');p.setAttribute('stroke-linejoin','round');v.appendChild(p);return v};
  const rows=R.slice(0,sz==='1x1'?2:3).map(r=>h('div',{style:'display:flex;align-items:center;gap:8px;justify-content:space-between'},
   h('div',{style:'min-width:0'},h('div',{},h('b',{},r.curr),' '+fmt(r.rate)+' Ft'),h('div',{class:'dim',style:'font-size:11px'},'1 nap '+pc(r.d1)+' · 30 nap '+pc(r.d30))),
   sz==='1x1'?null:spark(r.series||[],r.d30>0)));
  return {head:h('span',{class:'dim',style:'font-size:11px'},'MNB · '+(d.last||'').slice(5).replace('-','. ')+'.'),body:[h('div',{style:'display:flex;flex-direction:column;gap:6px'},rows),
   h('button',{class:'o63-qb',style:'justify-content:center;margin-top:auto',onclick:()=>prefill('mennyi 100 EUR forintban?','pl. mennyi 250 USD forintban?')},'Átváltás')]}},
 kihivni(d,sz){const D=d.due||[],B=d.birthdays||[];
  if(!d.contacts)return {body:[h('div',{class:'o63-empty dim'},'Még nincs kapcsolatod.'),h('button',{class:'o63-qb',style:'justify-content:center;margin-top:auto',onclick:()=>prefill('új kapcsolat: ','pl. Kati (barát)')},'+ Kapcsolat')]};
  const bl=x=>'🎂 '+x.name+' – '+(x.in_days===0?'ma':x.in_days===1?'holnap':x.in_days+' nap múlva')+(x.age?' ('+x.age+')':'');
  return {body:[h('div',{class:'big'},d.n_due?d.n_due+' hívásra vár':'Senkit'),
   h('div',{style:'display:flex;flex-direction:column;gap:4px'},D.slice(0,sz==='1x1'?2:4).map(x=>h('button',{class:'o63-qb',style:'min-height:34px;justify-content:flex-start;font-size:12px','aria-label':'Beszéltem: '+x.name,onclick:()=>ask('beszéltem '+x.name)},
    x.name+' · '+(x.never?'még nem beszéltetek':x.since+' napja')))),...t70Lines(B.slice(0,sz==='1x1'?1:3).map(bl)),
   D.length||B.length?null:h('div',{class:'dim',style:'font-size:12px'},'Mindenkivel rendben vagy, és 14 napon belül nincs születésnap.')]}},
 hatter(d){const c=d.counts||{},J=d.jobs||[],bd=d.backup_days;
  const t=x=>{const v=String(x||'');if(!v)return '–';const td=new Date().toISOString().slice(0,10);return v.slice(0,10)===td?v.slice(11,16):v.slice(5,10).replace('-','. ')+'. '+v.slice(11,16)};
  const big=c.failed?h('div',{class:'big',style:'color:var(--warn)'},c.failed+' hibás'):h('div',{class:'big'},c.enabled?c.enabled+' aktív':'Nincs feladat');
  const L=J.map(j=>j.name+' · '+(j.last_run&&j.last_ok===0?'hiba – Ultron újrapróbálja':'következő: '+t(j.next_run)));
  if(!J.length)L.push(c.paused?c.paused+' szüneteltetett feladat':'Ütemezett feladat még nincs (pl. „minden reggel 7-kor: hírek”).');
  L.push('Ultron: '+(d.ultron_on?'figyel':'kikapcsolva')+' · mentés: '+(bd==null?'nincs adat':bd<0?'még nincs':bd===0?'ma':bd+' napja'));
  return {to:'settings',body:[big,...t70Lines(L)]}},
 feladattabla(d,sz){const L=d.lanes||{},C=d.counts||{};
  const lanes=[['scheduled','Ütemezve'],['running','Fut'],['waiting','Jóváhagyásra vár'],['done','Kész']];
  const it=(k,x)=>h('div',{class:'o63-row',style:'display:block;padding:5px 8px;font-size:12px'},
   k==='done'?(x.ok?'✓ ':'✗ ')+x.at+' '+x.name:k==='waiting'?x.name:x.name+' · '+(x.next||'').slice(11,16));
  const col=([k,t])=>h('div',{style:'display:flex;flex-direction:column;gap:4px;min-width:0'},
   h('div',{class:'dim',style:'font-size:11px;font-weight:700;text-transform:uppercase'},t+' · '+(C[k]||0)),
   ...(L[k]||[]).slice(0,sz==='2x2'?4:2).map(x=>it(k,x)),(L[k]||[]).length?null:h('div',{class:'dim',style:'font-size:12px'},'–'));
  const empty=!Object.values(C).some(Boolean);
  return {body:[h('div',{style:'display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px'},lanes.map(col)),
   empty?h('button',{class:'o63-qb',style:'justify-content:center;margin-top:auto',onclick:()=>prefill('minden reggel 7:30-kor ','pl. nézd meg a híreket')},'+ Ismétlődő feladat'):null]}},
 idojaras(){const s=o63Weather();return {el:s}},
 idojarasplusz(d,sz){if(!d.ok)return {body:[h('div',{class:'o63-empty dim'},'Még nincs előrejelzés.')]};const n=d.now,D7=(d.days||[]).slice(0,sz==='2x2'?7:5);
  const L=[];(d.alerts||[]).forEach(a=>L.push((a.level===2?'⚠⚠ ':'⚠ ')+(a.date===new Date().toISOString().slice(0,10)?'ma':a.date.slice(5).replace('-','. ')+'.')+': '+a.text));
  if(d.outfit&&d.outfit.length)L.push('Mit vegyél fel: '+d.outfit.slice(0,sz==='2x2'?3:2).join(', '));
  if(d.air)L.push('Levegő: '+d.air.text+' ('+d.air.aqi+')');
  return {head:h('span',{class:'dim',style:'font-size:11px'},d.place||''),body:[
   h('div',{style:'display:flex;align-items:center;gap:12px'},h('span',{style:'flex:none'},o63Svg(n.kind,40)),
    h('div',{},h('div',{style:'font-size:26px;font-weight:700'},n.temp+' °C'),h('div',{class:'dim',style:'font-size:12px'},n.text+' · hőérzet '+n.feels+' °C · szél '+n.wind+' km/h'))),
   h('div',{style:'display:grid;grid-template-columns:repeat('+D7.length+',minmax(0,1fr));gap:4px;font-size:11px;text-align:center'},
    D7.map(x=>h('div',{class:'o63-row',style:'display:block;padding:6px 2px'},h('div',{},o63Dow(x.dow)),h('span',{style:'display:block'},o63Svg(x.kind,18)),h('b',{},x.max+'°'),h('div',{class:'dim'},x.min+'°')))),
   ...t70Lines(L),h('div',{class:'dim',style:'font-size:11px'},'Open-Meteo · '+(d.age_min!=null?(d.age_min<1?'most':d.age_min+' perce'):'?')+(d.alerts&&d.alerts.length?' · saját küszöbök, nem hivatalos':''))]}},
 hirterkep(d,sz,t){const T=d.top||[];
  if(!T.length)return {body:[h('div',{class:'o63-empty dim'},t.state==='limited'&&t.reason?t.reason.charAt(0).toUpperCase()+t.reason.slice(1)+'.':'Még nincs betöltött hír.'),
   h('button',{class:'o63-qb',style:'align-self:flex-start',onclick:()=>go('news')},'Hírek →')],noState:true};
  const open=pid=>{if(typeof N63!=='undefined'){N63.tab='map';N63.place=pid}go('news')};
  const L=T.slice(0,sz==='1x1'?2:3).map(p=>h('button',{class:'o63-row',style:'display:flex;gap:8px;align-items:flex-start;text-align:left;font:inherit;color:inherit;border:0;cursor:pointer;width:100%;padding:6px 8px','aria-label':'Térképen: '+p.name,onclick:()=>open(p.id)},
   h('i',{style:'flex:none;width:10px;height:10px;border-radius:50%;margin-top:5px;background:'+(/^#[0-9a-fA-F]{3,8}$/.test(p.color)?p.color:'var(--dim)')}),
   h('div',{style:'min-width:0'},h('div',{},h('b',{},p.name),h('span',{class:'dim',style:'font-size:12px'},' · '+p.n+' hír'+(p.cat?' · '+p.cat:''))),
    sz==='1x1'||!p.title?null:h('div',{class:'dim',style:'font-size:12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap'},p.title))));
  return {head:h('span',{class:'dim',style:'font-size:11px'},'24 óra · '+d.placed+'/'+d.items+' helyhez kötve'),body:[h('div',{style:'display:flex;flex-direction:column;gap:4px'},L),
   h('button',{class:'o63-qb',style:'align-self:flex-start;min-height:38px;margin-top:auto',onclick:()=>open('')},'Térkép →')]}},
 piac(d,sz,t){const R=(d&&d.rows)||[];
  const fmt=x=>x==null?'–':(x>=10000?Math.round(x).toLocaleString('hu-HU'):x.toLocaleString('hu-HU',{maximumFractionDigits:2})),pc=v=>(v>0?'+':'')+String(v).replace('.',',')+'%';
  if(!R.length)return {head:null,body:[h('div',{class:'o63-empty dim'},'Üres a figyelőlista. Kripto vagy részvény: csak a jel megy ki az árért, a lista a gépen marad.'),
   h('button',{class:'o63-qb',style:'align-self:flex-start',onclick:()=>prefill('figyeld a ','pl. figyeld a BTC-t / figyeld az OTP-t / figyeld: aapl.us')},'Jel felvétele')],noState:true};
  const rows=R.slice(0,sz==='1x1'?3:6).map(r=>h('div',{style:'display:flex;justify-content:space-between;gap:8px;align-items:baseline'},
   h('b',{style:'min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap'},r.label),
   r.price==null?h('span',{class:'dim'},'nincs adat'):h('span',{style:'white-space:nowrap'},fmt(r.price)+(r.cur?' '+r.cur:'')+' ',h('span',{style:'color:'+(r.chg>0?'var(--ok)':r.chg<0?'var(--warn)':'var(--dim)')},pc(r.chg)))));
  const ages=R.filter(r=>r.price!=null).map(r=>r.age_min);
  return {head:h('span',{class:'dim',style:'font-size:11px'},ages.length?Math.max(...ages)+' perce · késleltetett lehet':''),body:[h('div',{style:'display:flex;flex-direction:column;gap:6px'},rows),
   h('div',{class:'dim',style:'font-size:11px;margin-top:auto'},'Nyilvános árak (CoinGecko, Stooq). Nem befektetési tanács.')]}},
 olvasolista(d,sz,t){const it=(d&&d.items)||[];
  const hd=h('span',{class:'dim',style:'font-size:11px'},d&&d.feeds?d.feeds+' csatorna'+(d.failed?' · '+d.failed+' hibás':'')+(d.last_age?' · frissítve '+d.last_age:''):'');
  if(!it.length)return {head:hd,body:[h('div',{class:'o63-empty dim'},d&&d.feeds?'Még nincs letöltött tétel. A hírfrissítés (jóváhagyással) a saját csatornáidat is hozza.':'Még nincs saját csatornád. Blogot, szakmai oldalt az RSS-címével vehetsz fel.'),
   h('button',{class:'o63-qb',style:'align-self:flex-start',onclick:()=>d&&d.feeds?(go('chat'),say('frissítsd a híreket')):prefill('rss: https://','pl. rss: https://blog.pelda.hu/feed Szakmai blog')},d&&d.feeds?'Frissítés':'Csatorna felvétele')],noState:true};
  return {head:hd,body:[h('div',{class:'o63-news',style:'display:flex;flex-direction:column;gap:8px'},it.slice(0,sz==='1x1'?2:sz==='2x2'?5:3).map(r=>h('div',{},/^https:\/\/[^\s<>"']+$/.test(r.link||'')?h('a',{class:'tt',href:r.link,target:'_blank',rel:'noopener noreferrer'},r.title):h('span',{class:'tt'},r.title),h('div',{class:'m'},r.feed+' · '+r.ago)))),
   h('button',{class:'o63-qb',style:'align-self:flex-start;min-height:38px',onclick:()=>{go('chat');say('mutasd az olvasólistát')}},'Összes →')]}},
 todoist(d,sz,t){const it=(d&&d.items)||[];
  if(!d||!d.configured)return {body:[h('div',{class:'o63-empty dim'},'A Todoist nincs bekapcsolva. A Gépház → Integrációk alatt egy API-tokennel köthető be (csak olvasva szinkronizál).'),
   h('button',{class:'o63-qb',style:'align-self:flex-start',onclick:()=>go('settings')},'Gépház')],noState:true};
  const hd=h('span',{class:'dim',style:'font-size:11px'},d.last_sync?'szinkron '+d.last_sync:'');
  return {head:hd,body:[h('div',{class:'big',style:d.overdue?'color:var(--warn)':''},d.n?d.n+' feladat':'Nincs feladat'),
   ...t70Lines([[d.today?d.today+' mára':null,d.overdue?d.overdue+' lejárt':null].filter(Boolean).join(' · ')||'—']),
   h('div',{style:'display:flex;flex-direction:column;gap:4px'},it.slice(0,sz==='1x1'?2:4).map(i=>h('div',{style:'display:flex;justify-content:space-between;gap:8px'},
    h('span',{style:'min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap'},i.title),h('span',{class:'dim',style:'white-space:nowrap'},i.due||''))))]}},
 otthon(d,sz,t){const it=(d&&d.items)||[];
  if(!d||!d.configured)return {body:[h('div',{class:'o63-empty dim'},'A Home Assistant nincs bekötve. Gépház → Integrációk: cím (helyi hálózat), token, figyelt entitások. Csak olvas, kapcsolni nem tud.'),
   h('button',{class:'o63-qb',style:'align-self:flex-start',onclick:()=>go('settings')},'Gépház')],noState:true};
  if(!it.length)return {body:[h('div',{class:'o63-empty dim'},'Nincs figyelt entitás. Add meg a Gépházban, pl. sensor.nappali_homerseklet.')],noState:true};
  return {body:[h('div',{style:'display:flex;flex-direction:column;gap:6px'},it.slice(0,sz==='1x1'?3:6).map(r=>h('div',{style:'display:flex;justify-content:space-between;gap:8px;align-items:baseline'},
   h('span',{style:'min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap'},r.name),
   h('b',{style:'white-space:nowrap'+(r.error?';color:var(--warn)':'')},r.error?'?':r.state+(r.unit?' '+r.unit:''))))),
   h('div',{class:'dim',style:'font-size:11px;margin-top:auto'},'Helyi hálózat · csak olvasva')]}},
 ugyfelek(d,sz,t){const it=(d&&d.recent)||[];
  return {body:[h('div',{class:'big'},(d.clients||0)+' ügyfél'),...t70Lines([(d.prices||0)+' árlista-tétel · '+(d.open_quotes||0)+' nyitott ajánlat']),
   h('div',{style:'display:flex;flex-direction:column;gap:4px'},it.slice(0,sz==='1x1'?1:3).map(c=>h('div',{style:'min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap'},c.name+(c.company?' · '+c.company:'')))),
   h('button',{class:'o63-qb',style:'align-self:flex-start;min-height:38px',onclick:()=>{go('chat');say('ügyfelek')}},'Ügyfelek →')]}},
 hirek(d,sz,t){const it=(d&&d.items)||[],st=(d&&d.status)||{};
  const hd=h('span',{class:'dim',style:'font-size:11px'},st.last_age?'frissítve '+st.last_age:(st.feeds?'még nem frissült':''));
  if(!it.length)return {head:hd,body:[h('div',{class:'o63-empty dim'},t.state==='limited'&&/nincs bekötve/.test(t.reason)?'A hírolvasó (Sherlock) nincs bekötve.':'Még nincs betöltött hír. A lekérés a hírportálok szervereit érinti, ezért jóváhagyást kér.'),
   t.reason&&/nincs bekötve/.test(t.reason)?null:h('button',{class:'o63-qb',style:'align-self:flex-start',onclick:()=>{go('chat');say('frissítsd a híreket')}},'Hírek betöltése')],noState:true};
  return {head:hd,body:[h('div',{class:'o63-news',style:'display:flex;flex-direction:column;gap:8px'},it.slice(0,sz==='1x1'?2:sz==='2x2'?5:3).map(r=>h('div',{},newsLink(r,'tt'),h('div',{class:'m'},newsMeta(r))))),
   h('button',{class:'o63-qb',style:'align-self:flex-start;min-height:38px',onclick:()=>go('news')},'Összes hír →')]}}};
/* --- szerkesztés --- */
function t70Move(id,to){const L=T70.lay,i=L.findIndex(x=>x.id===id);if(i<0)return;const [x]=L.splice(i,1);L.splice(Math.max(0,Math.min(L.length,to)),0,x)}
function t70Step(id,d){const vis=T70.lay.filter(x=>x.on),i=vis.findIndex(x=>x.id===id),j=i+d;if(i<0||j<0||j>=vis.length)return;
 const tgt=T70.lay.indexOf(vis[j]);t70Move(id,d<0?tgt:tgt);T70.focus=id+(d<0?':l':':r');t70Save()}
function t70Size(id){const x=T70.lay.find(x=>x.id===id),m=T70.meta[id];if(!x||!m)return;const s=m.sizes,i=s.indexOf(x.size);x.size=s[(i+1)%s.length];T70.focus=id+':s';t70Save()}
function t70Show(id,on){const x=T70.lay.find(x=>x.id===id);if(!x)return;x.on=on;T70.focus=on?id+':s':'t70-done';if(on){T70.data[id]=null;t70Refresh()}t70Save()}
async function t70Save(reset){const f=T70.focus;o63Draw();T70.focus=f;
 try{const r=await xapi('/api/tiles/layout',{layout:reset?[]:T70.lay});T70.lay=r.layout;if(reset){T70.data={};await t70Refresh(true)}}
 catch(e){toast('Az elrendezés nem mentődött: '+e.message,'warn');T70.mt=0;T70.lay=null;await t70Meta()}
 if(view==='home')o63Draw();else T70.focus=null}
function t70Bar(x,m,first,last){const k=a=>({'data-t70f':x.id+':'+a});
 return h('div',{class:'t70-bar'},x.id==='napom'?h('b',{},t70T(m)):h('span',{style:'margin-right:auto'}),
  h('button',{...k('l'),'aria-label':'Előre: '+t70T(m),title:'Előre',disabled:first,onclick:()=>t70Step(x.id,-1)},'◀'),
  h('button',{...k('r'),'aria-label':'Hátra: '+t70T(m),title:'Hátra',disabled:last,onclick:()=>t70Step(x.id,1)},'▶'),
  m.sizes.length>1?h('button',{...k('s'),'aria-label':'Méret: '+T70SZ[x.size],title:'Méret váltása',onclick:()=>t70Size(x.id)},T70SZ[x.size]):null,
  h('button',{...k('h'),'aria-label':'Elrejt: '+t70T(m),onclick:()=>t70Show(x.id,false)},'Elrejt'))}
function t70Tile(x,first,last){const m=T70.meta[x.id],t=T70.data[x.id];const R=T70R[x.id];
 let r={body:[h('div',{class:'o63-empty dim'},'Betöltés…')]};
 if(t&&t.state==='sleeping')r={body:[h('div',{class:'t70-why dim'},t.reason||'')]};
 else if(t&&t.state==='error')r={body:[h('div',{class:'t70-why dim'},'Ez a csempe most nem tölthető be: '+(t.reason||'ismeretlen hiba')),
  h('button',{class:'o63-qb',style:'align-self:flex-start;min-height:38px',onclick:()=>{T70.at[x.id]=0;t70Refresh()}},'Újra')]};
 else if(t&&R&&(t.data||x.id==='idojaras'))r=R(t.data||{},x.size,t);
 else if(t&&t.state==='limited')r={body:[h('div',{class:'t70-why dim'},t.reason||'')]};
 if(!R&&t&&t.state==='ok')r={body:[h('div',{class:'dim'},'Ehhez a csempéhez még nincs felület.')]};
 let el=r.el;
 if(!el){const nav=!T70.edit&&r.to;
  el=h('section',{class:(r.cls||'g')+(nav?' nav':''),...(nav?{role:'link',tabindex:'0',onclick:e=>{if(!e.target.closest('button,a,input'))go(r.to)},onkeydown:e=>{if(e.key==='Enter'&&e.target===e.currentTarget)go(r.to)}}:{})},
   r.cls==='hero'?null:h('div',{style:'display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;align-items:baseline'},h('span',{class:'o63-lbl'},t70T(m)),r.head||null),
   t&&t.state&&t.state!=='ok'&&!r.noState&&x.id!=='idojaras'?h('span',{class:'t70-st',style:'--st:'+((O63ST[t.state]||[])[1]||'var(--dim)')},t.label||t.state):null,
   ...r.body)}
 el.classList.add('t70','t70-'+x.size);el.dataset.tile=x.id;
 if(T70.edit){el.prepend(t70Bar(x,m,first,last));el.setAttribute('draggable','true');
  el.addEventListener('dragstart',e=>{T70.drag=x.id;el.classList.add('drag');try{e.dataTransfer.effectAllowed='move';e.dataTransfer.setData('text/plain',x.id)}catch(_){}});
  el.addEventListener('dragend',()=>{T70.drag=null;el.classList.remove('drag')});
  el.addEventListener('dragover',e=>{if(T70.drag&&T70.drag!==x.id){e.preventDefault();el.classList.add('over')}});
  el.addEventListener('dragleave',()=>el.classList.remove('over'));
  el.addEventListener('drop',e=>{e.preventDefault();el.classList.remove('over');const s=T70.drag;if(!s||s===x.id)return;
   const L=T70.lay,from=L.findIndex(y=>y.id===s),to=L.findIndex(y=>y.id===x.id);t70Move(s,from<to?to:to);T70.focus=s+':l';t70Save()})}
 return el}
function t70Grid(){
 if(!T70.lay||!T70.meta)return [h('section',{class:'g s4'},h('div',{class:'o63-empty dim'},T70.err?'A csempék nem tölthetők be: '+T70.err:'Csempék betöltése…'))];
 const vis=T70.lay.filter(x=>x.on&&T70.meta[x.id]),hid=T70.lay.filter(x=>!x.on&&T70.meta[x.id]);
 const out=vis.map((x,i)=>t70Tile(x,i===0,i===vis.length-1));
 if(!vis.length)out.push(h('section',{class:'g s4'},h('div',{class:'o63-empty dim'},'Minden csempe el van rejtve.')));
 if(T70.edit)out.push(h('section',{class:'g s4'},h('div',{class:'t70-hid'},h('span',{class:'o63-lbl'},'Rejtett csempék'),
  hid.length?hid.map(x=>h('button',{'data-t70f':x.id+':on',onclick:()=>t70Show(x.id,true)},'+ '+t70T(T70.meta[x.id]))):h('span',{class:'dim',style:'font-size:13px'},'nincs'),
  h('span',{style:'flex:1'}),h('button',{onclick:()=>{if(confirm('Visszaállítod a csempék alap elrendezését?')){T70.focus='t70-done';t70Save(true)}}},'Alaphelyzet'),
  h('button',{'data-t70f':'t70-done',onclick:t70Toggle},'Kész'))));
 return out}
function t70Toggle(){T70.edit=!T70.edit;T70.focus=T70.edit?'t70-done':'t70-edit';o63Draw();if(!T70.edit)t70Refresh()}
// UI-80 F8: a 7.0-s o63Alap-felülírás kivezetve – a ui80_home (h80) rajzolja a főoldalt
(()=>{const _d=o63Draw;o63Draw=function(){_d.apply(this,arguments);
 if(T70.focus){const f=T70.focus;T70.focus=null;const e=document.querySelector('[data-t70f="'+f+'"]');if(e&&!e.disabled){e.focus();if(document.body.classList.contains('pad-nav')&&typeof padMark==='function')try{padMark(e)}catch(_){}}}}})();
(()=>{const _r=renderHome;renderHome=function(){_r.apply(this,arguments);if(O63.theme==='alap')t70Refresh()};RENDER.home=renderHome})();
"""
