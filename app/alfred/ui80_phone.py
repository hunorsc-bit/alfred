"""Telefonos főoldal (ma80) – a felhasználó által küldött képernyővideó mintájára (frontend-tudástár: M-LEBEGOSAV,
M-FOMUVELET, M-ALSOLAP, M-REGGELILAP, M-SZAKASZSAV, M-SZURO-CSEMPE, M-44).

Felépítés (felülről lefelé): dátum + köszöntés, harang és profil → sötét kiemelt kártya (állapotcímke, a következő tétel,
napcsík a mai tételek haladásával, 3 mutató, aktív ügynök sora) → 4 gyorsgomb → „Következik” lista → lebegő sötét
alsó sáv (Ma, Teendők, Alfréd, Naptár) és külön narancs + gomb. A + a „Rögzítés” alsó lapot nyitja: nyomva tartott
hangsáv, 6 csempe (a főoldal zárt gyorsgomb-katalógusából) és „Folytasd, ahol abbahagytad”.

- Csak valós adat: a csempe-gyorsítótár (napom, időjárás, levelek, ügynökök), a Rád vár sor és az /api/agents80.
  Ahol nincs adat, ott „nincs adat” áll; kitalált szám nincs.
- Telefonon (≤ 640 px) a „Ma” (hud80) helyett ez nyílik; a Kijelző mód a nézetváltóból továbbra is elérhető.
- Színek csak a tokenekből (`--ph-*`, ui80_tokens); külső szöveg textContent-tel kerül ki (a h() segéd).
"""

PH80_CSS = r'''
/* Telefonos főoldal (ma80) */
#v-ma80{padding:0}
.ph80{--r-card:22px;background:var(--ph-bg);color:var(--ph-ink);min-height:100vh;padding:14px 16px 120px;box-sizing:border-box;max-width:520px;margin:0 auto;display:flex;flex-direction:column;gap:14px;font-size:var(--fs-l)}
.ph80 button{font:inherit;color:inherit}
.ph80 :focus-visible{outline:3px solid var(--ph-acc);outline-offset:2px}
.ph80-hd{display:flex;align-items:flex-end;justify-content:space-between;gap:12px;padding:6px 2px 2px}
.ph80-hd small{display:block;font-size:var(--fs-s);color:var(--ph-dim);margin-bottom:2px}
.ph80-hd h1{margin:0;font-size:var(--fs-2xl);line-height:1.15;font-weight:700;letter-spacing:-.01em}
.ph80-hdr{display:flex;align-items:center;gap:8px;flex:none}
.ph80-ib{position:relative;width:44px;height:44px;border-radius:50%;border:0;background:none;display:grid;place-items:center;cursor:pointer}
.ph80-ib i{position:absolute;top:9px;right:10px;width:9px;height:9px;border-radius:50%;background:var(--ph-acc);box-shadow:0 0 0 2px var(--ph-bg)}
.ph80 .ph80-av{width:44px;height:44px;border-radius:50%;border:0;background:var(--ph-hero);color:var(--ph-hero-ink);font-weight:700;cursor:pointer;display:grid;place-items:center}
/* kiemelt kártya */
.ph80-hero{background:var(--ph-hero);color:var(--ph-hero-ink);border-radius:var(--r-card);padding:16px;display:flex;flex-direction:column;gap:12px;box-shadow:0 10px 24px var(--ph-shadow)}
.ph80-hero-top{display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:var(--fs-xs);color:var(--ph-hero-dim)}
.ph80-chip{display:inline-flex;align-items:center;gap:6px;padding:5px 10px;border-radius:8px;background:var(--ph-acc);color:var(--ph-on-acc);font-size:var(--fs-xs);font-weight:700}
.ph80-chip.calm{background:var(--ph-hero-box);color:var(--ph-hero-ink)}
.ph80-hero h2{margin:0;font-size:var(--fs-xl);line-height:1.25;font-weight:700;overflow-wrap:anywhere}
.ph80-hero p{margin:-8px 0 0;font-size:var(--fs-s);color:var(--ph-hero-dim)}
.ph80-bar{position:relative;height:26px;border-radius:13px;background:var(--ph-hero-box);overflow:hidden}
.ph80-bar>b{position:absolute;inset:0 auto 0 0;min-width:26px;border-radius:13px;background:var(--ph-acc);color:var(--ph-on-acc);font-size:var(--fs-xs);font-weight:700;display:flex;align-items:center;justify-content:center;white-space:nowrap;padding:0 10px;box-sizing:border-box}
.ph80-bar>b.empty{background:none;color:var(--ph-hero-dim);justify-content:flex-start}
.ph80-bar>u{position:absolute;right:4px;top:4px;bottom:4px;width:34px;border-radius:10px;border:1.5px solid var(--ph-hero-dim);opacity:.7}
.ph80-bar-l{display:flex;justify-content:space-between;font-size:var(--fs-xs);color:var(--ph-hero-dim);margin-top:-6px}
.ph80-stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.ph80-stats>button{all:unset;cursor:pointer;background:var(--ph-hero-box);border-radius:12px;padding:9px 11px;display:flex;flex-direction:column;gap:2px;min-height:44px;box-sizing:border-box}
.ph80-stats>button:focus-visible{outline:3px solid var(--ph-acc);outline-offset:2px}
.ph80-stats small{font-size:var(--fs-xs);color:var(--ph-hero-dim)}
.ph80-stats b{font-size:var(--fs-l);font-weight:700}
.ph80-foot{display:flex;align-items:center;gap:8px;font-size:var(--fs-s);color:var(--ph-hero-ink);border-top:1px solid var(--ph-hero-box);padding-top:10px}
.ph80-foot svg{flex:none;color:var(--ph-acc)}
/* gyorsgombok */
.ph80-q{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
.ph80-qb{position:relative;border:0;background:var(--ph-card);border-radius:18px;padding:12px 4px 10px;display:flex;flex-direction:column;align-items:center;gap:4px;cursor:pointer;min-height:96px;box-shadow:0 1px 2px var(--ph-shadow)}
.ph80-qi{width:40px;height:40px;border-radius:50%;display:grid;place-items:center;background:var(--ph-bg);color:var(--ph-ink);margin-bottom:4px}
.ph80-qb.pri .ph80-qi{background:var(--ph-acc);color:var(--ph-on-acc)}
.ph80-qb b{font-size:var(--fs-s);font-weight:700}
.ph80-qb small{font-size:var(--fs-xs);color:var(--ph-dim);text-align:center;line-height:1.2}
.ph80-qb>i{position:absolute;top:10px;right:calc(50% - 26px);width:8px;height:8px;border-radius:50%;background:var(--ph-acc)}
/* Következik */
.ph80-next{background:var(--ph-card);border-radius:var(--r-card);padding:14px 14px 6px;box-shadow:0 1px 2px var(--ph-shadow)}
.ph80-next-h{display:flex;justify-content:space-between;align-items:center;margin-bottom:4px}
.ph80-next-h h3{margin:0;font-size:var(--fs-m);font-weight:700}
.ph80 .ph80-link{border:0;background:none;color:var(--ph-acc-ink);font-weight:700;font-size:var(--fs-s);min-height:44px;padding:0 4px;cursor:pointer}
.ph80-row{all:unset;cursor:pointer;display:grid;grid-template-columns:62px 10px minmax(0,1fr);gap:10px;align-items:start;padding:10px 0;border-top:1px solid var(--ph-line);min-height:44px;box-sizing:border-box;width:100%}
.ph80-row:first-of-type{border-top:0}
.ph80-row:focus-visible{outline:3px solid var(--ph-acc);outline-offset:2px;border-radius:8px}
.ph80-row time{font-size:var(--fs-s);font-weight:700;padding-top:1px;white-space:nowrap}
.ph80-row time.late{color:var(--ph-acc-ink)}
.ph80-dot{width:7px;height:7px;border-radius:50%;margin-top:7px;background:var(--ph-dim)}
.ph80-dot.task{background:var(--ph-acc)}.ph80-dot.event{background:var(--ph-ink)}
.ph80-row b{display:block;font-size:var(--fs-s);font-weight:700;overflow-wrap:anywhere}
.ph80-row small{display:block;font-size:var(--fs-xs);color:var(--ph-dim);margin-top:2px}
.ph80-empty{margin:6px 0 10px;font-size:var(--fs-s);color:var(--ph-dim)}
/* lebegő alsó sáv */
.ph80-nav{position:fixed;left:50%;transform:translateX(-50%);bottom:calc(14px + env(safe-area-inset-bottom));width:min(488px,calc(100% - 32px));display:flex;gap:10px;align-items:center;z-index:40}
.ph80-pill{flex:1;display:flex;background:var(--ph-hero);border-radius:30px;padding:5px;gap:2px;box-shadow:0 10px 24px var(--ph-shadow)}
.ph80-pill button{flex:1;border:0;background:none;color:var(--ph-hero-dim);border-radius:24px;min-height:50px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;font-size:var(--fs-xs);font-weight:600;cursor:pointer;padding:0}
.ph80-pill button[aria-current=page]{background:var(--ph-card);color:var(--ph-ink)}
.ph80 .ph80-plus{flex:none;width:60px;height:60px;border-radius:50%;border:0;background:var(--ph-acc);color:var(--ph-on-acc);display:grid;place-items:center;cursor:pointer;box-shadow:0 10px 24px var(--ph-shadow)}
/* Rögzítés alsó lap */
.ph80-bg{position:fixed;inset:0;background:var(--ph-scrim);z-index:60;opacity:0;transition:opacity var(--t-in) var(--ease-out)}
.ph80-sheet{position:fixed;left:0;right:0;bottom:0;margin:0 auto;max-width:520px;background:var(--ph-card);color:var(--ph-ink);border-radius:28px 28px 0 0;z-index:61;padding:10px 16px calc(18px + env(safe-area-inset-bottom));box-sizing:border-box;display:flex;flex-direction:column;gap:14px;transform:translateY(100%);transition:transform var(--t-in) var(--ease-out);max-height:92vh;overflow:auto}
.ph80-open .ph80-bg{opacity:1}.ph80-open .ph80-sheet{transform:none}
.ph80-grab{width:40px;height:5px;border-radius:3px;background:var(--ph-line);margin:0 auto}
.ph80-sh{display:flex;justify-content:space-between;align-items:flex-start;gap:10px}
.ph80-sh h2{margin:0;font-size:var(--fs-xl);font-weight:700}
.ph80-sh small{display:block;font-size:var(--fs-s);color:var(--ph-dim);margin-top:2px}
.ph80-x{width:44px;height:44px;border-radius:50%;border:1px solid var(--ph-line);background:var(--ph-card);display:grid;place-items:center;cursor:pointer;flex:none}
.ph80-voice{display:flex;align-items:center;gap:12px;background:var(--ph-hero);color:var(--ph-hero-ink);border-radius:20px;padding:12px 14px;border:2px solid transparent;cursor:pointer;min-height:64px;box-sizing:border-box;width:100%;text-align:left;touch-action:none;user-select:none;-webkit-user-select:none}
.ph80-voice.rec{border-color:var(--ph-acc);box-shadow:0 0 0 4px var(--ph-acc-soft)}
.ph80-mic{flex:none;width:44px;height:44px;border-radius:50%;background:var(--ph-acc);color:var(--ph-on-acc);display:grid;place-items:center}
.ph80-voice b{display:block;font-size:var(--fs-m)}
.ph80-voice small{display:block;font-size:var(--fs-xs);color:var(--ph-hero-dim);margin-top:2px}
.ph80-wave{display:flex;align-items:center;gap:3px;height:22px;margin-top:4px}
.ph80-wave i{width:3px;border-radius:2px;background:var(--ph-hero-ink);height:30%;animation:ph80w 900ms ease-in-out infinite}
@keyframes ph80w{0%,100%{transform:scaleY(.5)}50%{transform:scaleY(1.6)}}
.ph80-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
.ph80-tile{border:0;background:var(--ph-bg);border-radius:18px;padding:14px 6px 12px;display:flex;flex-direction:column;align-items:center;gap:3px;cursor:pointer;min-height:112px}
.ph80-tile .ph80-qi{background:var(--ph-card);width:46px;height:46px}
.ph80-tile.pri .ph80-qi{background:var(--ph-acc);color:var(--ph-on-acc)}
.ph80-tile b{font-size:var(--fs-s);font-weight:700;text-align:center}
.ph80-tile small{font-size:var(--fs-xs);color:var(--ph-dim);text-align:center;line-height:1.2}
.ph80-cont{display:flex;align-items:center;gap:10px;border:1px solid var(--ph-line);border-radius:16px;background:var(--ph-card);padding:12px 14px;cursor:pointer;text-align:left;min-height:56px;width:100%;box-sizing:border-box}
.ph80-cont span{flex:1;min-width:0}
.ph80-cont b{display:block;font-size:var(--fs-s)}
.ph80-cont small{display:block;font-size:var(--fs-xs);color:var(--ph-dim);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
/* telefonon a régi keret (oldalsáv, fejléc, fülsorok, alsó sáv) helyett a saját sáv */
@media (max-width:640px){
 body.ph80-on .rail,body.ph80-on .main>.top,body.ph80-on #nav80sub,body.ph80-on #atabs{display:none!important}
 body.ph80-on .main{padding:0!important;margin:0!important;max-width:none!important}
 body.ph80-on,body.ph80-on .shell{background:var(--ph-bg)!important}
}
@media (min-width:641px){.ph80-nav{display:none}.ph80{padding-bottom:24px;min-height:0;border-radius:var(--r-card)}}
@media (prefers-reduced-motion:reduce){.ph80-wave i{animation:none}.ph80-sheet,.ph80-bg{transition:none}}
'''

PH80_JS = r'''
/* ---------- Telefonos főoldal (ma80) ---------- */
const PH80={hud:false,sheet:false,t0:0,tick:null};
const ph80Phone=()=>matchMedia('(max-width:640px)').matches;
w11View('ma80','Ma','ma80',['M3 11l9-7 9 7','M5 10v10h14V10']);
IC.ph80x=['M6 6l12 12','M18 6L6 18'];IC.ph80r=['M5 12h14','M13 6l6 6-6 6'];
const PH80Q=['teendo','emlek','level','ajanlat','kiadas','kutatas'];
const PH80TYPE={task:'Teendő',event:'Esemény',reminder:'Emlékeztető'};
function ph80Next(items){const now=new Date(),hm=String(now.getHours()).padStart(2,'0')+':'+String(now.getMinutes()).padStart(2,'0');
 const open=(items||[]).filter(i=>i.bucket!=='done');
 return open.find(i=>i.bucket==='overdue')||open.find(i=>i.time&&String(i.time).slice(0,5)>=hm)||open.find(i=>!i.time)||null}
function ph80Hero(){const nd=m80D('napom'),c=(nd&&nd.counts)||null,tk=(nd&&nd.tasks)||null,rad=m80Rad().length,A=(M80.ag&&M80.ag.agents)||[];
 const wx=m80D('idojaras'),nx=nd?ph80Next(nd.items):null,total=c?c.today+c.today_done:0,pct=total?Math.round(c.today_done/total*100):0;
 const chip=rad?h('span',{class:'ph80-chip'},ico80('alert',14),rad+' döntés vár'):tk&&tk.overdue?h('span',{class:'ph80-chip'},ico80('alert',14),tk.overdue+' lejárt teendő'):
  h('span',{class:'ph80-chip calm'},ico80('check',14),nd?'Nyugodt nap':'Nincs adat');
 const place=wx&&wx.now?(wx.place||wx.city)+' · '+Math.round(wx.now.temp)+' °C':'';
 const title=nx?nx.title:nd?'Mára nincs több tétel':'Betöltés…';
 const sub=nx?[PH80TYPE[nx.type]||'Tétel',nx.bucket==='overdue'?'lejárt':nx.time?'ma '+String(nx.time).slice(0,5):'ma, időpont nélkül'].join(' · '):
  nd?(total?'Ma '+total+' tételből '+c.today_done+' kész':'Mára nincs ütemezett tétel'):'';
 const now=new Date(),hm=String(now.getHours()).padStart(2,'0')+':'+String(now.getMinutes()).padStart(2,'0');
 const bar=h('div',{class:'ph80-bar',role:'img','aria-label':total?'A mai tételek '+pct+'%-a kész':'Mára nincs ütemezett tétel'},
  h('b',{class:total&&c.today_done?'':'empty',style:total&&c.today_done?'width:'+Math.max(pct,28)+'%':''},total?'Ma '+c.today_done+'/'+total+' kész':'Nincs mai tétel'),h('u',{}));
 const ok=A.filter(a=>a.state==='ok').length,live=A.filter(a=>a.state!=='soon').length;
 const st=(lbl,val,to)=>h('button',{onclick:()=>go(to),'aria-label':lbl+': '+val},h('small',{},lbl),h('b',{},val));
 const ug=m80D('ugynokok'),busy=ug&&ug.now&&ug.now.length?ug.now[0]:null,w=m80Watch(),wl=w.L.filter(x=>x.state!=='soon').length;
 const foot=busy?busy.name+' dolgozik: '+busy.title:'Most egyik ügynök sem dolgozik'+(wl?' · figyelők '+w.fresh+'/'+wl+' friss':'');
 return h('section',{class:'ph80-hero','aria-label':'Mai állapot'},
  h('div',{class:'ph80-hero-top'},chip,h('span',{},place)),
  h('div',{},h('h2',{},title)),sub?h('p',{},sub):null,bar,
  h('div',{class:'ph80-bar-l'},h('span',{},'Most '+hm),h('span',{},c&&c.upcoming?'Később: '+c.upcoming+' tétel':'')),
  h('div',{class:'ph80-stats'},st('Rád vár',String(rad),'rad'),st('Mára teendő',tk?String(tk.n):'–','tasks'),st('Ügynök kész',A.length?ok+'/'+live:'–','agents')),
  h('div',{class:'ph80-foot'},ico80('bolt',16),h('span',{},foot)))}
function ph80Quick(){const rad=m80Rad().length,lv=T70.data.levelek,wx=m80D('idojaras');
 const q=(icon,lbl,sub,fn,dot,pri)=>h('button',{class:'ph80-qb'+(pri?' pri':''),onclick:fn,'aria-label':lbl+', '+sub},h('span',{class:'ph80-qi'},ico80(icon,20)),h('b',{},lbl),h('small',{},sub),dot?h('i',{}):null);
 return h('div',{class:'ph80-q',role:'group','aria-label':'Gyorsgombok'},
  q('brief','Összegzés','napi áttekintés',()=>h80Send('reggeli összefoglaló'),false,true),
  q('rad','Rád vár',rad?rad+' döntés':'nincs döntés',()=>go('rad'),rad>0),
  q('inbox','Levél',lv&&lv.data&&lv.data.configured?'bekötve':'nincs fiók',()=>m80Fire('level')),
  q('sun','Időjárás',wx&&wx.now?Math.round(wx.now.temp)+' °C':'nincs adat',()=>{PH80.hud=true;go('home')}))}
function ph80List(){const nd=m80D('napom'),L=nd?(nd.items||[]).filter(i=>i.bucket!=='done'):[];
 const row=i=>h('button',{class:'ph80-row',onclick:()=>go(i.type==='event'?'calendar':'tasks')},
  h('time',{class:i.bucket==='overdue'?'late':''},i.bucket==='overdue'?'lejárt':i.time?String(i.time).slice(0,5):'ma'),
  h('span',{class:'ph80-dot '+(i.type||'')}),h('span',{},h('b',{},i.title||'–'),h('small',{},PH80TYPE[i.type]||'Tétel')));
 return h('section',{class:'ph80-next','aria-label':'Következik'},
  h('div',{class:'ph80-next-h'},h('h3',{},'Következik'),h('button',{class:'ph80-link',onclick:()=>go('tasks')},'Mind')),
  L.length?L.map(row):h('p',{class:'ph80-empty'},nd?'Mára nincs több teendő, esemény vagy emlékeztető.':'Nincs adat a mai napról.'))}
function ph80Nav(cur){const b=(id,icon,lbl,to)=>h('button',{'aria-current':cur===id?'page':false,onclick:()=>go(to||id)},ico80(icon,20),h('span',{},lbl));
 return h('nav',{class:'ph80-nav','aria-label':'Fő navigáció'},h('div',{class:'ph80-pill'},b('ma80','home','Ma'),b('tasks','tasks','Teendők'),b('chat','chat','Alfréd'),b('calendar','calendar','Naptár')),
  h('button',{class:'ph80-plus','aria-label':'Rögzítés: hang, teendő, emlékeztető','aria-haspopup':'dialog',onclick:ph80Open},ico80('plus',26)))}
function ph80Draw(loaded){const v=$('v-ma80');if(!v)return;document.body.classList.add('ph80-on');
 if(!loaded){m80Load(false)}
 const nm=D.name||'',gr=(D.greeting||'Szia')+(nm?', '+nm:''),rad=m80Rad().length;
 v.replaceChildren(h('div',{class:'ph80'},
  h('header',{class:'ph80-hd'},h('div',{},h('small',{},D.date_label||''),h('h1',{},gr)),
   h('div',{class:'ph80-hdr'},h('button',{class:'ph80-ib',onclick:()=>go('rad'),'aria-label':rad?'Rád vár: '+rad+' döntés':'Rád vár: nincs döntés'},ico80('bell',22),rad?h('i',{}):null),
    h('button',{class:'ph80-av',onclick:()=>go('settings'),'aria-label':'Beállítások'},(nm||'A').slice(0,1).toUpperCase()))),
  ph80Hero(),ph80Quick(),ph80List(),ph80Nav('ma80')))}
/* Rögzítés alsó lap */
function ph80Last(){const L=document.querySelectorAll('#log .me');const t=L.length?L[L.length-1].textContent.trim():'';return t}
function ph80Close(){const w=document.querySelector('.ph80-sw');if(!w)return;PH80.sheet=false;if(PH80.tick){clearInterval(PH80.tick);PH80.tick=null}
 w.classList.remove('ph80-open');setTimeout(()=>w.remove(),260);const p=document.querySelector('.ph80-plus');if(p)p.focus()}
function ph80VoiceBody(rec){if(rec){const s=Math.floor((Date.now()-PH80.t0)/1000);
  return [h('span',{class:'ph80-mic'},ico80('mic',22)),h('span',{},h('b',{},'Figyelek '+Math.floor(s/60)+':'+String(s%60).padStart(2,'0')),
   h('span',{class:'ph80-wave','aria-hidden':'true'},Array.from({length:22},(_,i)=>h('i',{style:'animation-delay:'+((i*137)%900)+'ms'}))))]}
 return [h('span',{class:'ph80-mic'},ico80('mic',22)),h('span',{},h('b',{},'Tartsd nyomva a beszédhez'),h('small',{},'Kérés, teendő, jegyzet vagy emlékeztető'))]}
function ph80Voice(){const b=h('button',{class:'ph80-voice','aria-label':'Hang: nyomd és tartsd, amíg beszélsz'},...ph80VoiceBody(false));
 b.onpointerdown=e=>{e.preventDefault();try{b.setPointerCapture(e.pointerId)}catch(x){}
  if(typeof VO==='undefined'||!VO.stt){toast('A hangfelismerés nincs beállítva (menü 9).');return}
  PH80.t0=Date.now();b.classList.add('rec');b.replaceChildren(...ph80VoiceBody(true));
  PH80.tick=setInterval(()=>{if(b.isConnected)b.replaceChildren(...ph80VoiceBody(true))},1000);recStart()};
 b.onpointerup=b.onpointercancel=()=>{if(!b.classList.contains('rec'))return;b.classList.remove('rec');if(PH80.tick){clearInterval(PH80.tick);PH80.tick=null}
  b.replaceChildren(...ph80VoiceBody(false));recStop();ph80Close();go('chat')};
 b.oncontextmenu=e=>e.preventDefault();return b}
function ph80Open(){if(document.querySelector('.ph80-sw'))return;PH80.sheet=true;
 const tile=(k,i)=>{const q=QUICK80[k];if(!q)return null;const sub=h80AgName(q[1]);
  return h('button',{class:'ph80-tile'+(i===0?' pri':''),onclick:()=>{ph80Close();m80Fire(k)},'aria-label':q[0]+', '+sub},h('span',{class:'ph80-qi'},ico80('ag-'+q[1],22)),h('b',{},q[0]),h('small',{},sub))};
 const last=ph80Last();
 const sh=h('div',{class:'ph80-sheet',role:'dialog','aria-modal':'true','aria-labelledby':'ph80-st'},h('div',{class:'ph80-grab'}),
  h('div',{class:'ph80-sh'},h('div',{},h('h2',{id:'ph80-st'},'Rögzítés'),h('small',{},'Alfréd · '+(D.date_label||''))),h('button',{class:'ph80-x','aria-label':'Bezárás',onclick:ph80Close},ico80('ph80x',18))),
  ph80Voice(),h('div',{class:'ph80-grid'},PH80Q.map(tile)),
  h('button',{class:'ph80-cont',onclick:()=>{ph80Close();go('chat')}},h('span',{},h('b',{},'Folytasd, ahol abbahagytad'),h('small',{},last?'„'+last.slice(0,80)+'”':'Beszélgetés Alfréddal')),ico80('ph80r',18)));
 const w=h('div',{class:'ph80-sw'},h('div',{class:'ph80-bg',onclick:ph80Close}),sh);
 w.onkeydown=e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();ph80Close()}};
 document.body.append(w);requestAnimationFrame(()=>{w.classList.add('ph80-open');const f=sh.querySelector('.ph80-voice');if(f)f.focus()})}
RENDER.ma80=ph80Draw;
/* telefonon a „Ma” (Kijelző mód) helyett ez nyílik; a nézetváltóból a Kijelző továbbra is elérhető */
{const _g=go;go=function(v,sub){if(v==='hud80'&&ph80Phone()&&!PH80.hud)v='ma80';if(v==='ma80')PH80.hud=false;
 if(v!=='ma80'){document.body.classList.remove('ph80-on');const s=document.querySelector('.ph80-sw');if(s)s.remove()}
 return _g.call(this,v,sub)}}
{const _b=m80Bar;m80Bar=function(cur){const n=_b.apply(this,arguments);n.addEventListener('click',()=>{PH80.hud=true},true);return n}}
{const _r=m80Redraw;m80Redraw=function(){if(view==='ma80'){ph80Draw(true);return}return _r.apply(this,arguments)}}
'''
