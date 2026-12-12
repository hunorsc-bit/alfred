"""UI-80 F5: a főoldal – Alfréd dashboard (terv 5.4, 6.5, 6.6).

Rács 1280 px felett: fejléc → parancssor → 8 gyorsgomb → 4 oszlopos csemperács (Rád vár 2×2, Ügynökök most 2×1,
Napom, Időjárás, Árfolyam, Levelek, Figyelők 2×1, …). Telefonon a sorrend: Rád vár → parancs → gyorsgombok → csempék.
- A parancssor a meglévő csevegő-útválasztóra küld (`say`), „Ügynök: automatikus” választóval és hanggombbal.
- A gyorsgombok ügynökhöz kötöttek; a 8 hely cserélhető (`ui.quick80` beállítás, zárt katalógusból).
- Minden csempén forrás és frissítési idő. A „Rád vár” csak egyszer szerepel (a csempén); a fejléc csak a számát mondja.
- A fejlesztői „Bekapcsolási útvonal” a főoldalról a Gép › Ügynökök oldalra került.
- A színek a témából (tokenek), nem a régi zöld panelből. Saját kód, külső könyvtár nincs (A5).
"""
import json

from .ui80_agents import AGENTS80

# Zárt gyorsgomb-katalógus: azonosító → (felirat, ügynök, parancs, súgó). Súgó None = azonnal küldi – csak olvasó kérésnél
# (a teszt ellenőrzi, hogy a parancs a megadott ügynökhöz jut, és a közvetlen küldés csak olvas).
QUICK80 = {
    "level": ("Levél", "pepper", "írj levelet ", "kinek és miről? – küldés csak jóváhagyással"),
    "szamla": ("Számla", "kassza", "mutasd a számlasort", None),
    "ajanlat": ("Ajánlat", "hawkeye", "új beszerzési igény: ", "mit, mennyit, mikorra? – rendelés csak jóváhagyással"),
    "kutatas": ("Kutatás", "rose", "kutass: ", "minek nézzek utána? – kimenő lépés csak jóváhagyással"),
    "emlek": ("Emlékeztető", "chronos", "emlékeztess ", "pl. holnap 9-kor, hogy hívjam Pétert"),
    "szoveg": ("Szöveg", "szerkeszto", "fogalmazd át emberibben: ", "illeszd be a szöveget"),
    "riport": ("Riport", "athena", "heti riport", "Kiadom: elkészíti a heti riportot (fájlba ír)"),
    "pc": ("PC", "jarvis", "nyisd meg ", "pl. a Jegyzettömböt – csak engedélyezett program"),
    "teendo": ("Teendő", "friday", "új teendő: ", "mit kell megcsinálni, és mikorra?"),
    "osszefoglalo": ("Összefoglaló", "friday", "reggeli összefoglaló", None),
    "idopont": ("Szabad időpont", "chronos", "mikor érek rá ma?", None),
    "hirek": ("Hírek", "sherlock", "mutasd a híreket", None),
    "kiadas": ("Kiadás", "kassza", "kiadás ", "pl. 4500 Ft étterem – csak helyben marad"),
    "angol": ("Angol", "shuri", "fordítsd angolra: ", "illeszd be a szöveget"),
    "kod": ("Kód", "steve", "írj Python-szkriptet, ami ", "mit csináljon? – futtatás csak jóváhagyással"),
}
QUICK80_DEFAULT = ["level", "szamla", "ajanlat", "kutatas", "emlek", "szoveg", "riport", "pc"]   # terv 6.5


def parse_quick(raw) -> list:
    """A `ui.quick80` beállítás: legfeljebb 8 különböző, ismert gyorsgomb-azonosító JSON-listában ("" = alap)."""
    if raw in (None, "", "[]"):
        return []
    try:
        lst = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        raise ValueError("gyorsgombok: érvénytelen formátum")
    if not isinstance(lst, list) or len(lst) > 8 or len(set(map(str, lst))) != len(lst):
        raise ValueError("gyorsgombok: legfeljebb 8 különböző elem")
    for x in lst:
        if x not in QUICK80:
            raise ValueError("gyorsgombok: ismeretlen elem: " + str(x)[:30])
    return list(lst)


H80_CSS = r'''
/* UI-80 F5: főoldal – Alfréd dashboard (témaszínek) */
.o63w.alap.d80{background:none;color:var(--ink);padding:0;border-radius:0;min-height:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;grid-auto-flow:row dense;align-items:stretch}
.d80>.d80-hd,.d80>.d80-cmd,.d80>.d80-q,.d80>.s4{grid-column:1/-1}
.d80-hd{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;flex-wrap:wrap}
.d80-hd h1{margin:0;font-size:var(--fs-3xl);font-weight:600;line-height:1.15}
.d80-sub{margin:6px 0 0;color:var(--dim);font-size:var(--fs-s);display:flex;gap:4px 14px;flex-wrap:wrap;align-items:center}
.d80-sub button{all:unset;cursor:pointer;color:var(--ink);font-weight:600;border-radius:6px}
.d80-sub button:focus-visible,.d80-link:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.d80-hd-r{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
:is(.d80,.w80-host) .o63-seg{background:var(--surf2)}:is(.d80,.w80-host) .o63-seg button{color:var(--ink)}:is(.d80,.w80-host) .o63-seg button.on{background:var(--acc);color:var(--on-acc)}
.d80-ghost{min-height:44px;padding:0 14px;border-radius:var(--r-s);border:1px solid var(--line);background:var(--surf);color:var(--ink);font:inherit;font-size:var(--fs-s);font-weight:600;cursor:pointer}
.d80-cmd{display:flex;gap:8px;align-items:center;min-height:58px;padding:6px 6px 6px 16px;background:var(--surf);border:1px solid var(--line);border-radius:var(--r);box-shadow:var(--shadow);box-sizing:border-box}
.d80-cmd:focus-within{outline:2px solid var(--acc);outline-offset:2px}
.d80-cmd input{flex:1;min-width:0;border:0;background:none;color:var(--ink);font:inherit;font-size:var(--fs-m);min-height:44px;outline:none}
.d80-cmd select{min-height:44px;border:1px solid var(--line);background:var(--surf2);color:var(--ink);border-radius:var(--r-s);padding:0 10px;font:inherit;font-size:var(--fs-s);max-width:230px}
.d80-cmd .mic61{position:static;inset:auto;transform:none;width:44px;height:44px;min-width:44px;min-height:44px;margin:0;border-radius:var(--r-s);background:var(--surf2);color:var(--ink);box-shadow:none;border:1px solid var(--line);display:grid;place-items:center;padding:0}
.d80-cmd .mic61 svg{width:22px;height:22px}
.d80-cmd .mic61 .lbl{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.d80-go{min-height:44px;padding:0 22px;border:0;border-radius:var(--r-s);background:var(--acc);color:var(--on-acc);font:inherit;font-weight:700;cursor:pointer}
.d80-go:focus-visible,.d80-qb:focus-visible,.d80-ghost:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.d80-q{display:grid;grid-template-columns:repeat(8,minmax(0,1fr));gap:8px}
.d80-qb{display:flex;align-items:center;gap:8px;min-height:50px;padding:6px 10px;border:1px solid var(--line);border-radius:var(--r-s);background:var(--surf);color:var(--ink);font:inherit;cursor:pointer;text-align:left;min-width:0}
@media (hover:hover){.d80-qb:hover,.d80-ghost:hover{background:var(--surf2)}}
.d80-qb>svg{flex:none;color:var(--acc-ink)}
.d80-qb>span{display:flex;flex-direction:column;min-width:0;line-height:1.25}
.d80-qb b{font-size:var(--fs-s);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.d80-qb small{font-size:var(--fs-xs);color:var(--dim);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.d80-qe{display:flex;flex-direction:column;gap:4px;font-size:var(--fs-xs);color:var(--dim)}
.d80-qe select{min-height:44px;border:1px solid var(--line);background:var(--surf);color:var(--ink);border-radius:var(--r-s);font:inherit;font-size:var(--fs-s);padding:0 6px;min-width:0}
.d80-qacts{grid-column:1/-1;display:flex;gap:8px;flex-wrap:wrap}
/* csempék a téma színeivel */
:is(.d80,.w80-host) .g{background:var(--surf);border:1px solid var(--line);box-shadow:var(--shadow);backdrop-filter:none;-webkit-backdrop-filter:none;color:var(--ink);border-radius:var(--r)}
:is(.d80,.w80-host) .dim,:is(.d80,.w80-host) .o63-lbl,:is(.d80,.w80-host) .wk{color:var(--dim)}
:is(.d80,.w80-host) .o63-row{background:var(--surf2)}:is(.d80,.w80-host) .o63-row b{color:var(--ink)}
:is(.d80,.w80-host) .o63-qb{background:var(--surf2);border:1px solid var(--line);color:var(--ink)}
:is(.d80,.w80-host) .wk b{color:var(--ink)}:is(.d80,.w80-host) .wk .on b{background:var(--acc);color:var(--on-acc)}
:is(.d80,.w80-host) .o63-news a,:is(.d80,.w80-host) .o63-news .tt{color:var(--ink)}:is(.d80,.w80-host) .o63-news .m{color:var(--dim)}:is(.d80,.w80-host) .o63-news>div{background:var(--surf2)}
:is(.d80,.w80-host) .big{color:var(--ink)}
:is(.d80,.w80-host) .t70 [style*="color:#1f6b4f"]{color:var(--ink)!important}:is(.d80,.w80-host) .t70 [style*="color:#a1261b"]{color:var(--warn)!important}
:is(.d80,.w80-host) .t70-st{background:var(--surf2)}
:is(.d80,.w80-host) .o63-city input{border:1px solid var(--line);background:var(--surf);color:var(--ink)}
:is(.d80,.w80-host) .hero{background:var(--acc);color:var(--on-acc);box-shadow:var(--shadow);flex-wrap:wrap}
:is(.d80,.w80-host) .hero p,:is(.d80,.w80-host) .hero .pill{color:var(--on-acc)}
:is(.d80,.w80-host) .ring>div{background:var(--acc)}
.d80-src{margin-top:auto;padding-top:6px;font-size:var(--fs-xs);color:var(--dim);flex-basis:100%}
:is(.d80,.w80-host) .hero .d80-src{color:var(--on-acc);opacity:.85}
.d80-rv{display:flex;flex-direction:column;gap:8px}
.d80-rv article{padding:10px 12px;border-radius:var(--r-s);background:var(--surf2);display:flex;flex-direction:column;gap:6px}
.d80-rv .k{font-size:var(--fs-xs);font-weight:700;letter-spacing:.05em;color:var(--dim)}
.d80-rv .t{font-size:var(--fs-s);overflow-wrap:anywhere}
.d80-rv .b{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.d80-pri{min-height:40px;padding:0 14px;border:0;border-radius:var(--r-s);background:var(--acc);color:var(--on-acc);font:inherit;font-size:var(--fs-s);font-weight:700;cursor:pointer}
.d80-link{all:unset;cursor:pointer;color:var(--ink);font-size:var(--fs-s);font-weight:600;min-height:40px;display:inline-flex;align-items:center;border-radius:6px}
.d80-w{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px}
.d80-wc{display:flex;align-items:center;gap:6px;font-size:var(--fs-xs);min-width:0;padding:6px 8px;border-radius:var(--r-s);background:var(--surf2)}
.d80-wc span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.d80-wc i{flex:none;width:9px;height:9px;border-radius:50%;background:var(--dim)}
.d80-wc.fresh i{background:var(--ok)}.d80-wc.stale i{background:var(--warn)}.d80-wc.error i{background:var(--crit,var(--warn));box-shadow:0 0 0 2px var(--surf),0 0 0 3px var(--warn)}
.d80-wc.paused i{background:transparent;border:2px solid var(--dim)}.d80-wc.soon,.d80-wc.nodata{color:var(--dim)}
.d80-legend{display:flex;gap:10px;flex-wrap:wrap;font-size:var(--fs-xs);color:var(--dim)}
@media (max-width:1100px){.o63w.alap.d80{grid-template-columns:repeat(2,minmax(0,1fr))}.d80-q{grid-template-columns:repeat(4,minmax(0,1fr))}.d80-w{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:640px){
 .o63w.alap.d80{grid-template-columns:minmax(0,1fr);gap:12px}
 .d80>.d80-hd{order:0}.d80>[data-tile=radvar]{order:1}.d80>.d80-cmd{order:2}.d80>.d80-q{order:3}.d80>.t70:not([data-tile=radvar]),.d80>.s4{order:4}
 .d80-hd h1{font-size:var(--fs-2xl)}
 .d80-cmd{flex-wrap:wrap;padding:8px}.d80-cmd input{flex-basis:100%;padding:0 6px}.d80-cmd select{flex:1;max-width:none}
 .d80-q{grid-template-columns:repeat(2,minmax(0,1fr))}
}
'''

H80_JS = (
    "\n/* ---------- UI-80 F5: főoldal – Alfréd dashboard ---------- */\n"
    "const QUICK80=" + json.dumps({k: list(v) for k, v in QUICK80.items()}, ensure_ascii=False, separators=(",", ":"))
    + ",QUICK80_DEF=" + json.dumps(QUICK80_DEFAULT)
    + ",H80AG=" + json.dumps({a["id"]: a["name"] for a in AGENTS80}, ensure_ascii=False, separators=(",", ":")) + ";\n"
) + r'''
const H80={q:null,qedit:false,qdraft:null,val:'',agent:'',hint:''};
xapi('/api/settings').then(s=>{const v=s.settings&&s.settings['ui.quick80'];try{const l=v&&v.value?JSON.parse(v.value):[];if(Array.isArray(l)&&l.length)H80.q=l.filter(k=>QUICK80[k])}catch(e){}if(view==='home')o63Draw()}).catch(()=>{});
const h80Q=()=>(H80.q&&H80.q.length?H80.q:QUICK80_DEF).filter(k=>QUICK80[k]).slice(0,8);
const h80AgName=id=>H80AG[id]||id;
function h80Age(id){const t=T70.data[id];if(!t)return 'betöltés…';const s=(t.age_s||0)+Math.max(0,(Date.now()-(T70.at[id]||Date.now()))/1000);
 return s<60?'frissítve most':s<3600?'frissítve '+Math.round(s/60)+' perce':'frissítve '+Math.round(s/3600)+' órája'}
const H80SRC={helyi:'helyi adat',nyilvános:'nyilvános forrás',fiókos:'saját fiók'};
/* parancssor */
function h80Send(text){const i=$('d80-in');let t=(text!==undefined?text:(i?i.value:'')).trim();if(!t){if(i)i.focus();return}
 H80.val='';H80.hint='';H80.agent='';toast('Elküldve Alfrédnak – a válasz a Beszélgetésben jön.','');go('chat');say(t)}
function h80Cmd(){const ags=(D.agents||[]).filter(a=>a.name!=='alfred');
 const inp=h('input',{id:'d80-in',type:'text',autocomplete:'off',enterkeyhint:'send',value:H80.val,
  placeholder:H80.hint||'Mit intézzek? Írd ide, vagy válassz lent egy gyorsgombot.','aria-label':'Parancs Alfrédnak',oninput:e=>{H80.val=e.target.value}});
 const sel=h('select',{id:'d80-ag','aria-label':'Melyik ügynök kapja',title:'Az útválasztó a mondat alapján dönt; a választás a mondat elejét és egy példát ad.',onchange:e=>h80Agent(e.target.value)},
  h('option',{value:''},'Ügynök: automatikus'),...ags.map(a=>h('option',{value:a.name,selected:a.name===H80.agent},'Ügynök: '+a.label)));
 const mic=typeof micBtn==='function'?micBtn():null;
 return h('form',{class:'d80-cmd',role:'search',onsubmit:e=>{e.preventDefault();h80Send()}},inp,sel,mic,h('button',{type:'submit',class:'d80-go'},'Kiadom'))}
/* „Ügynök:” választó – nem kényszerít útvonalat (ilyet a háttér nem tud), csak az ügynök mondatkezdését és példáját adja */
function h80Agent(name){H80.agent=name;const a=(D.agents||[]).find(x=>x.name===name),i=$('d80-in');if(!i)return;
 const starts=(D.agents||[]).map(x=>x.prefix).filter(p=>p&&/[ :,]$/.test(p));
 let v=i.value;for(const p of starts)if(v.startsWith(p)){v=v.slice(p.length);break}
 if(a&&a.prefix&&/[ :,]$/.test(a.prefix))v=a.prefix+v;
 i.value=v;H80.val=v;H80.hint=a?(a.hint||''):'';i.placeholder=H80.hint||'Mit intézzek? Írd ide, vagy válassz lent egy gyorsgombot.';i.focus();i.setSelectionRange(v.length,v.length)}
/* gyorsgombok */
function h80Quick(k){const q=QUICK80[k];if(!q)return;
 if(q[3]===null){h80Send(q[2]);return}
 H80.val=q[2];H80.hint=q[3];const i=$('d80-in');if(i){i.value=q[2];i.placeholder=q[3];i.focus();i.setSelectionRange(q[2].length,q[2].length)}}
function h80QuickRow(){
 if(H80.qedit){const d=H80.qdraft;
  return h('div',{class:'d80-q',role:'group','aria-label':'Gyorsgombok cseréje'},d.map((k,n)=>h('label',{class:'d80-qe'},(n+1)+'. gomb',
    h('select',{onchange:e=>{d[n]=e.target.value}},Object.entries(QUICK80).map(([id,q])=>h('option',{value:id,selected:id===k},q[0]+' · '+h80AgName(q[1])))))),
   h('div',{class:'d80-qacts'},h('button',{class:'d80-go',onclick:h80QSave},'Mentés'),h('button',{class:'d80-ghost',onclick:()=>{H80.qdraft=QUICK80_DEF.slice();o63Draw()}},'Alaphelyzet'),
    h('button',{class:'d80-ghost',onclick:()=>{H80.qedit=false;o63Draw()}},'Mégse')))}
 return h('div',{class:'d80-q',role:'group','aria-label':'Gyorsgombok'},h80Q().map(k=>{const q=QUICK80[k];
  return h('button',{class:'d80-qb','data-q':k,title:q[3]||q[2],onclick:()=>h80Quick(k)},ico80('ag-'+q[1],20),h('span',{},h('b',{},q[0]),h('small',{},h80AgName(q[1]))))}))}
async function h80QSave(){const d=H80.qdraft.filter((k,i,a)=>QUICK80[k]&&a.indexOf(k)===i);
 if(d.length!==H80.qdraft.length){toast('Egy gyorsgomb csak egyszer szerepelhet.','warn');return}
 try{await xapi('/api/settings',{key:'ui.quick80',value:JSON.stringify(d)});H80.q=d;H80.qedit=false;toast('Gyorsgombok mentve','')}
 catch(e){toast(e.status===409?'Csak olvasás mód: tiltott':'Nem mentődött: '+e.message,'warn')}o63Draw()}
/* csempék */
function h80RadT(x){return x.k==='appr'?'Jóváhagyásra vár: '+String(x.sum||''):x.k==='res'?'Kutatási lépés vár: '+String((x.j&&x.j.query)||''):
 x.k==='inv'?'Számla: '+([(x.it.fields||{}).partner,(x.it.fields||{}).number].filter(Boolean).join(' · ')||'#'+x.it.id):x.k==='upd'?x.u.pending+' frissítés vár telepítésre':'döntés'}
function h80RadItem(x){const P={appr:['JÓVÁHAGYÁS','Áttekintem',()=>go('chat')],res:['KIMENŐ LÉPÉS','Megnyitás',()=>{RQ.cur=x.j.id;RQ.job=null;go('kb');rqLoad()}],
  inv:['SZÁMLA · helyben marad','Ellenőrzöm',()=>{BUY.tab='inv';go('buy')}],upd:['FRISSÍTÉS','Frissítés megnyitása',()=>{go('settings');setTimeout(()=>n80Find('Frissítés'),350)}]}[x.k]||['DÖNTÉS','Megnézem',()=>go('rad')];
 return h('article',{},h('span',{class:'k'},P[0]),h('span',{class:'t'},h80RadT(x)),
  h('span',{class:'b'},h('button',{class:'d80-pri',onclick:P[2]},P[1]),h('button',{class:'d80-link',onclick:()=>go('rad')},'Megnézem ›')))}
const H80W={fresh:'friss',stale:'elavult',error:'hiba',paused:'szünetel',soon:'hamarosan',nodata:'nincs adat'};
Object.assign(T70R,{
 radvar(d,sz){const L=typeof radItems==='function'?radItems():[];if(!L.length&&d.pending)L.push({k:'appr',sum:d.pending_summary});const n=L.length;
  if(sz!=='2x2')return {to:'rad',body:[h('div',{class:'big'},n?n+' döntés':'Nincs döntés'),...t70Lines(n?L.slice(0,2).map(h80RadT):['Minden rendben.'])]};
  return {to:'rad',head:n>3?h('button',{class:'d80-link',onclick:()=>go('rad')},'Mind ('+n+') ›'):null,
   body:[h('div',{class:'big'},n?n+' döntés vár rád':'Nincs rád váró döntés'),
    n?h('div',{class:'d80-rv'},L.slice(0,3).map(h80RadItem)):h('p',{class:'dim',style:'margin:0'},'Minden rendben. Ami a jóváhagyásodra vár, itt jelenik meg.'),
    n<=3?h('button',{class:'d80-link',onclick:()=>go('rad')},'Mind ›'):null]}},
 ugynokok(d,sz){const now=d.now||[],lim=(d.limited||0)+(d.error||0),sum=(d.ok||0)+' kész · '+lim+' korlátozva · '+(d.sleeping||0)+' alszik';
  if(sz==='1x1')return {to:'agents',body:[h('div',{class:'big'},now.length?now.length+' dolgozik':(d.ok||0)+' kész'),...t70Lines([sum])]};
  return {to:'agents',head:h('span',{class:'dim',style:'font-size:12px'},sum),
   body:[now.length?h('div',{style:'display:flex;flex-direction:column;gap:6px'},now.slice(0,3).map(x=>h('div',{class:'o63-row'},h('b',{},x.name),h('span',{},x.title+(x.since?' · '+x.since+' óta':''))))):
    h('div',{class:'big'},'Most egyik ügynök sem dolgozik'),...t70Lines(['Haladást csak akkor mutatok, ha az ügynök jelenti.'])]}},
 napom(d,sz){const t=d.tasks||{n:0,overdue:0},c=d.counts||{today:0,today_done:0,overdue:0},total=c.today+c.today_done,pct=total?Math.round(c.today_done/total*100):0,EN=EX.lang==='en';
  const done=total?'Ma '+total+' tételből '+c.today_done+' kész':'Mára nincs ütemezett tétel';
  if(sz==='1x1')return {to:'tasks',body:[h('div',{class:'big'},t.n?t.n+' teendő hátra':'Nincs hátra teendő'),...t70Lines([t.overdue?t.overdue+' lejárt':'nincs lejárt',done])]};
  const head=t.overdue?(EN?['You have ',h('em',{},'overdue'),' tasks']:['Van ',h('em',{},'lejárt'),' teendőd']):t.n?(EN?[h('em',{},String(t.n)),' tasks left']:['Mára ',h('em',{},String(t.n)),' teendő vár']):(EN?['A ',h('em',{},'calm'),' day ahead']:['Egy ',h('em',{},'nyugodt'),' nap előtted']);
  const lf=d.life,sub=lf?[(lf.habits?'szokás: '+lf.habits_done+'/'+lf.habits:null),(lf.journal_today?'napló kész':'napló még üres')].filter(Boolean).join(' · '):'';
  const list=sz==='2x2'?h('div',{style:'display:flex;flex-direction:column;gap:6px;margin-top:14px'},(d.items||[]).map(i=>h('div',{class:'o63-row',style:'background:rgba(255,255,255,.16)'},h('b',{style:'color:inherit'},fmtItem(i)||'–'),h('span',{},i.title)))):null;
  return {cls:'hero',body:[h('div',{style:'flex:1;min-width:0'},h('span',{class:'pill'},done),h('h2',{},head),sub?h('p',{},sub):null,
    h('div',{class:'acts',style:'display:flex;gap:10px;margin-top:16px;flex-wrap:wrap'},h('button',{class:'hb',onclick:()=>go('tasks')},'Teendők')),list),
   h('div',{class:'ring',role:'img','aria-label':'A mai tételek '+pct+'%-a kész',style:'background:conic-gradient(currentColor 0 '+pct+'%,rgba(127,127,127,.3) '+pct+'% 100%)'},
    h('div',{},h('div',{},h('div',{class:'pc',style:'font-size:26px;font-weight:700'},pct+'%'),h('div',{style:'font-size:11px;opacity:.85'},'kész ma'))))]}},
 levelek(d,sz,t){const ok=d&&d.configured;
  return {body:[h('div',{class:'big'},ok?'Postafiók bekötve':'Nincs postafiók'),...t70Lines([t&&t.reason?t.reason:'']),
   h('button',{class:'o63-qb',style:'align-self:flex-start;min-height:40px',onclick:()=>{if(ok){const it=N80I.find(i=>i.label==='Levelezés');it?n80Open(it):go('chat')}else{go('settings');setTimeout(()=>n80Find('Integrációk'),350)}}},ok?'Levelezés ›':'Bekötés ›')],noState:true}},
 figyelok(d,sz){const L=d.items||[],cnt=s=>L.filter(x=>x.state===s).length;
  const tip=x=>x.name+' – '+x.role+': '+H80W[x.state]+(x.last?' · utoljára '+String(x.last).replace('T',' ').slice(0,16):'')+(x.next?' · következő '+String(x.next).replace('T',' ').slice(0,16):'');
  return {head:h('span',{class:'dim',style:'font-size:12px'},cnt('fresh')+' friss · '+cnt('stale')+' elavult · '+cnt('error')+' hiba · '+cnt('soon')+' hamarosan'),
   body:[h('div',{class:'d80-w'},L.map(x=>h('span',{class:'d80-wc '+x.state,title:tip(x),'aria-label':tip(x),role:'img'},h('i',{}),h('span',{},x.name)))),
    h('button',{class:'d80-link',onclick:()=>{N80.cat='allando';go('agents')}},'Állandó ügynökök ›')]}}});
{const _t=t70Tile;t70Tile=function(x){const el=_t.apply(this,arguments),m=T70.meta&&T70.meta[x.id];
 if(m&&!el.querySelector('.d80-src'))el.append(h('div',{class:'d80-src'},[m.agent_name,H80SRC[m.source]||m.source,h80Age(x.id)].filter(Boolean).join(' · ')));return el}}
/* fejléc + rács */
function h80Head(){const rad=(typeof RAD!=='undefined'&&RAD.n)||0,f=T70.data.figyelok&&T70.data.figyelok.data,L=f?f.items||[]:[];
 const live=L.filter(x=>x.state!=='soon'),fr=live.filter(x=>x.state==='fresh').length,bad=live.filter(x=>x.state==='stale'||x.state==='error').length;
 return h('header',{class:'d80-hd'},h('div',{},h('h1',{},(D.greeting||'Szia')+(D.name?', '+D.name:'')),
   h('p',{class:'d80-sub'},h('span',{},D.date_label||''),h('span',{},rad?rad+' döntés vár rád':'Nincs rád váró döntés'),
    f?h('button',{onclick:()=>{N80.cat='allando';go('agents')}},'Figyelők: '+fr+'/'+live.length+' friss'+(bad?' · '+bad+' gond':'')):null,
    T70.edit?null:h('button',{'aria-pressed':H80.qedit?'true':'false',onclick:()=>{H80.qedit=!H80.qedit;H80.qdraft=h80Q().slice();while(H80.qdraft.length<8)H80.qdraft.push(Object.keys(QUICK80).find(k=>!H80.qdraft.includes(k)));o63Draw()}},H80.qedit?'Gyorsgombok: mégse':'Gyorsgombok cseréje'),
    h('button',{'data-t70f':'t70-edit','aria-pressed':T70.edit?'true':'false',onclick:t70Toggle},T70.edit?'Csempék: kész':'Csempék szerkesztése'))),
  h('div',{class:'d80-hd-r'},o63Seg()))}
o63Alap=function(){if(typeof radLoad==='function'&&(!RAD.d||Date.now()-RAD.t>15000)&&!RAD.busy)radLoad().then(()=>{if(view==='home'&&O63.theme==='alap')o63Draw()});
 return h('div',{class:'o63w alap d80'+(T70.edit?' t70-edit':'')},h80Head(),h80Cmd(),h80QuickRow(),...t70Grid())};
{const _d=o63Draw;o63Draw=function(){const a=document.activeElement,keep=a&&a.id==='d80-in'?[a.selectionStart,a.selectionEnd]:null;_d.apply(this,arguments);
 if(keep){const i=$('d80-in');if(i){i.focus();try{i.setSelectionRange(keep[0],keep[1])}catch(e){}}}}}
/* a fejlesztői „Bekapcsolási útvonal” a Gép › Ügynökök oldalra került; a főoldalon nincs sáv */
w11HomeStrip=function(){const v=$('v-home');const s=v&&v.querySelector('.w11-strip');if(s)s.remove()};
function h80Path(){const v=$('v-agents'),P=W11H.path;if(!v||view!=='agents'||agentSel)return;let box=$('ag80-path');
 if(!P){if(!W11H.t){W11H.t=Date.now();w11HomeLoad().then(h80Path)}return}
 const done=P.filter(x=>x.ok).length,tot=P.length;
 const el=h('section',{id:'ag80-path',class:'ag80-card',style:'padding:14px 16px;margin-bottom:12px'},h('h3',{style:'margin:0 0 6px;font-size:var(--fs-m)'},'Bekapcsolási útvonal · '+done+'/'+tot),
  done<tot?h('ul',{class:'ag80-jobs'},P.filter(x=>!x.ok).map(x=>h('li',{},h('span',{},x.title+(x.next||x.detail?' – '+(x.next||x.detail):'')),
   x.action?h('button',{class:'btn ghost',onclick:()=>{x.action==='wizard'?(WZ.step=0,wzShow()):go(x.action)}},'Mehet'):null))):h('p',{class:'dim',style:'margin:0'},'Minden szint kész.'));
 if(box)box.replaceWith(el);else{const w=v.querySelector('.ag80-wrap');if(w)w.insertBefore(el,$('ag80-list'))}}
{const _a=ag80Draw;ag80Draw=function(){const r=_a.apply(this,arguments);h80Path();return r};RENDER.agents=ag80Draw}
'''
