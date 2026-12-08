"""W13 felület: Gépház → „Tudástár, figyelés, ütemezés” kártya. Gyűjtemények (felelős ügynök kiosztása), Forge-feladatok
(szünet / folytatás / futtatás most), Scout által figyelt oldalak (leállítás megerősítéssel). Minden külső szöveg textContent-tel
(h()); innerHTML nincs; külső link csak https. Törlés (ütemezett feladat) csak a beszélgetésben, jóváhagyással."""

W13_CSS = r'''
.w13 .row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;border-top:1px solid var(--line);padding:10px 0}
.w13 .row:first-of-type{border-top:0}
.w13 .row b{font-weight:600}
.w13 .grow{flex:1;min-width:180px}
.w13 .meta{font-size:12.5px;color:var(--dim);line-height:1.45;word-break:break-word}
.w13 select{min-height:40px;border-radius:10px;border:1px solid var(--line);background:var(--soft);color:var(--ink);padding:6px 10px;font-size:14px;max-width:100%}
.w13 h4{margin:14px 0 4px;font-size:13px;letter-spacing:.04em;text-transform:uppercase;color:var(--dim)}
.w13 .res{font-size:13px;padding:8px 10px;border-radius:10px;background:var(--soft);margin-top:6px}
.w13 a{color:inherit;text-decoration:underline;text-underline-offset:2px;word-break:break-all}
@media(max-width:820px){.w13 .row{align-items:flex-start}.w13 .grow{flex-basis:100%}}
'''

W13_JS = r'''
/* ===== Gépház → Tudástár, figyelés, ütemezés (W13) ===== */
async function xLoadW13(){try{EX.w13=await xapi('/api/w13')}catch(e){EX.w13={err:e.message}}if(view==='settings')xSettings(true)}
function w13Link(u){return /^https:\/\//i.test(u||'')?h('a',{href:u,target:'_blank',rel:'noopener noreferrer'},u):h('span',{},u||'')}
function w13Time(s){return s?String(s).replace('T',' ').slice(0,16):'–'}
function xW13Card(){const W=EX.w13;if(W===undefined){EX.w13=null;xLoadW13()}
 const title='Tudástár, figyelés, ütemezés';
 if(!W)return h('div',{class:'x-card w13'},h('h3',{},title),h('div',{class:'x-note'},'Betöltés…'));
 if(W.err)return h('div',{class:'x-card w13'},h('h3',{},title),h('div',{class:'x-note'},'Nem érhető el: '+W.err));
 const res=h('div',{class:'res',hidden:true});
 const show=t=>{res.hidden=false;res.textContent=t};
 const act=async(path,body)=>{try{const r=await xapi(path,body);show(r.text||'Kész.');setTimeout(()=>{EX.w13=undefined;xSettings(true)},1200)}
  catch(e){show(e.status===409?'Csak olvasás mód: a módosítás tiltott.':'Nem sikerült: '+e.message)}};
 const st=W.status||{};
 const chips=h('div',{class:'x-note'},
  'Szövegfelismerés (OCR): '+(st.ocr?'elérhető':'nem elérhető (csak Windowson)')+' · Szemantikus keresés: '+
  (st.embed===false?'nincs beágyazó modell (menu.cmd → E)':st.embed?'bekapcsolva ('+st.embed_model+')':'még nem próbált ('+st.embed_model+')')+
  ' · Edge (JavaScriptes oldalak, képernyőkép): '+(st.edge?'megvan':'nincs')+' · Ütemező: '+(st.forge?'BE':'KI'));
 const cols=(W.collections||[]).map(c=>{const sel=h('select',{'aria-label':'Felelős ügynök: '+c.name},
   (W.agents||[]).map(a=>h('option',{value:a.id,selected:a.id===c.agent},a.team+' – '+a.func)));
  sel.onchange=()=>act('/api/w13/assign',{collection:c.name,agent:sel.value});
  return h('div',{class:'row'},h('div',{class:'grow'},h('b',{},c.name),
   h('div',{class:'meta'},c.docs+' dokumentum · '+c.chunks+' rész · '+c.embedded+' szemantikusan indexelve'+(c.folder?' · figyelt mappa: '+c.folder:''))),sel)});
 const jobs=(W.jobs||[]).map(j=>h('div',{class:'row'},h('div',{class:'grow'},h('b',{},j.name),
   h('div',{class:'meta'},j.sched_text+' · '+j.tool+(j.enabled?'':' · SZÜNETEL')+' · következő: '+w13Time(j.next_run)+
    (j.last_run?' · utoljára: '+w13Time(j.last_run)+(j.last_ok?' ✓':' ✗'):''))),
  xBtn('Futtatás most',()=>act('/api/w13/forge',{action:'run',name:j.name}),'ghost'),
  j.enabled?xBtn('Szünet',()=>act('/api/w13/forge',{action:'pause',name:j.name}),'ghost'):xBtn('Folytatás',()=>act('/api/w13/forge',{action:'resume',name:j.name}),'ghost')));
 const watches=(W.watches||[]).map(w=>h('div',{class:'row'},h('div',{class:'grow'},h('b',{},w.label),
   h('div',{class:'meta'},w13Link(w.url)),h('div',{class:'meta'},'Utolsó ellenőrzés: '+w13Time(w.checked)+(w.changed?' · utolsó változás: '+w13Time(w.changed):'')+(w.errors?' · '+w.errors+' sikertelen próba':''))),
  xBtn('Leállítás',()=>{if(confirm('Leállítod a figyelést? ('+w.label+')'))act('/api/w13/scout/stop',{url:w.url,confirm:true})},'ghost')));
 return h('div',{class:'x-card w13'},h('h3',{},title),
  h('div',{class:'x-note'},'DocOps tudástára, Scout figyelt oldalai és Forge ütemezett (csak olvasó) feladatai. Új elemet a beszélgetésben adhatsz hozzá – pl. „tedd a Szabványok gyűjteménybe: C:\\Szabvanyok”, „figyeld ezt az oldalt: https://…”, „ütemezd naponta 7:30-ra: hírek – news.top”.'),
  chips,
  h('h4',{},'Gyűjtemények'),cols.length?cols:h('div',{class:'x-note'},'Még nincs gyűjtemény.'),
  h('h4',{},'Ütemezett feladatok'),jobs.length?jobs:h('div',{class:'x-note'},'Nincs ütemezett feladat.'),
  h('h4',{},'Figyelt weboldalak'),watches.length?watches:h('div',{class:'x-note'},'Nem figyelek weboldalt.'),
  res)}
'''
