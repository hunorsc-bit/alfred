"""E3 felület: Gépház → Figyelők. A négy állandó figyelő (Quicksilver, Falcon, Wong, Ant-Man) valós állapota,
be/ki, egyszeri jóváhagyás a külső forráshoz (megerősítéssel), futtatás most. Szöveg textContent-tel (h())."""

E3_CSS = r'''
.e3-w{border:1px solid var(--line,var(--uni-85));border-radius:12px;padding:10px 12px;display:grid;gap:6px;margin-top:8px}
.e3-top{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}.e3-top b{font-size:15px}
.e3-st{font-size:12px;font-weight:700;padding:1px 8px;border-radius:999px;border:1px solid currentColor}
.e3-ok{color:var(--pal-15803d)}.e3-limited{color:var(--pal-b45309)}.e3-paused{color:var(--pal-64748b)}.e3-error{color:var(--pal-b91c1c)}
.e3-meta{font-size:12px;color:var(--ink2,var(--pal-555555))}
'''

E3_JS = r'''
/* ===== E3: Gépház → Figyelők ===== */
const E3={d:null,err:'',busy:''};
const E3L={ok:'KÉSZ',limited:'KORLÁTOZVA',paused:'SZÜNETEL',error:'HIBA'};
async function e3Load(){try{E3.d=await xapi('/api/watch');E3.err=''}catch(e){E3.d=null;E3.err=e.message}e3Card()}
async function e3Do(path,body){E3.busy=body.agent;E3.err='';e3Card();try{await xapi(path,body)}catch(e){E3.err=e.message}E3.busy='';await e3Load()}
function e3W(w){const busy=E3.busy===w.id,acts=[];
 if(w.needs_consent&&!w.consent)acts.push(xBtn(busy?'…':'Jóváhagyom a forrást',()=>{if(confirm(w.name+' a háttérben olvassa: '+w.source+'. Csak olvas; küldeni, törölni nem tud. Jóváhagyod?'))e3Do('/api/watch/consent',{agent:w.id,on:true,confirm:true})}));
 if(w.state==='ok'||w.state==='error')acts.push(xBtn(busy?'…':'Futtatás most',()=>e3Do('/api/watch/run',{agent:w.id}),'ghost'));
 acts.push(xBtn(w.enabled?'Kikapcsolom':'Bekapcsolom',()=>e3Do('/api/watch/enable',{agent:w.id,on:!w.enabled}),'ghost'));
 if(w.needs_consent&&w.consent)acts.push(xBtn('Jóváhagyás visszavonása',()=>e3Do('/api/watch/consent',{agent:w.id,on:false}),'ghost'));
 return h('div',{class:'e3-w',id:'e3-'+w.id},
  h('div',{class:'e3-top'},h('b',{},w.name),h('span',{class:'dim'},w.role),h('span',{class:'e3-st e3-'+w.state},E3L[w.state]||w.state)),
  w.reason?h('div',{class:'e3-meta'},w.reason):null,
  h('div',{class:'e3-meta'},'Ütem: '+w.interval+' perc · utolsó: '+(w.last?w.last.replace('T',' ').slice(0,16):'még nem futott')+' · ide ír: '+w.writes),
  w.text?h('div',{class:'e3-meta'},'Legutóbb: '+w.text):null,
  h('div',{class:'x-acts'},...acts))}
function e3Card(){const v=$('v-settings');const st=v&&v.querySelector('.x-stack');if(!st)return;const old=st.querySelector('#x-e3');const D=E3.d;
 const c=h('div',{class:'x-card',id:'x-e3'},h('h3',{},'Figyelők'),
  h('div',{class:'x-note'},'Négy állandó figyelő, 30 percenként (akkun 60). Csak olvasnak; ha döntés kell, kártyát tesznek a Rád vár sorba. Külső forráshoz egyszer jóvá kell hagynod.'),
  E3.err?h('div',{class:'m1-err',role:'alert'},E3.err):null,
  ...(D?D.watchers.map(e3W):[h('div',{class:'x-note'},'Betöltés…')]));
 if(old)old.replaceWith(c);else st.append(c)}
(()=>{const _xs=xSettings;xSettings=function(f){_xs(f);if(!E3.d)e3Load();else e3Card()};RENDER.settings=xSettings})();
'''
