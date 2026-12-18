"""M1.4 + M5.3 felület: hordozható módban a titkok zárolva indulnak – jelszó beállítása / feloldása egy ablakban.
Szöveg textContent-tel (h()); a jelszó csak a POST törzsében megy, nem tároljuk a böngészőben."""

M1_CSS = r'''
.m1-ov{position:fixed;inset:0;z-index:60;background:var(--pal-0a0e16-a55);display:flex;align-items:center;justify-content:center;padding:16px}
.m1-box{background:var(--card,var(--white));color:var(--ink,var(--pal-111111));border-radius:16px;max-width:420px;width:100%;padding:20px;box-shadow:0 20px 60px var(--black-a35);display:grid;gap:10px}
.m1-box h2{font-size:18px;margin:0}.m1-box p{margin:0;font-size:14px;line-height:1.45;color:var(--ink2,var(--pal-444444))}
.m1-box input{font:inherit;font-size:15px;padding:10px 12px;border-radius:10px;border:1px solid var(--line,var(--pal-cccccc));background:var(--bg,var(--white));color:inherit;width:100%;box-sizing:border-box}
.m1-err{color:var(--danger,var(--pal-b91c1c));font-size:13px;min-height:1em}
.m5-list{display:grid;gap:4px;margin:6px 0}.m5-row{display:flex;gap:8px;align-items:baseline;font-size:14px}.m5-row b{flex:none;width:18px}.m5-row span{flex:1 1 0;min-width:0}.m5-row small{color:var(--ink2,var(--pal-555555))}
@media (max-width:600px){.m5-row{flex-wrap:wrap;row-gap:0}.m5-row small{flex-basis:100%;padding-left:26px}}
.m5-ok{color:var(--ok,var(--pal-15803d))}.m5-warn{color:var(--warn,var(--pal-b45309))}.m5-fail{color:var(--danger,var(--pal-b91c1c))}.m5-info{color:var(--ink2,var(--uni-39))}
.m1-acts{display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap}
'''

M1_JS = r'''
/* ===== M1.4: hordozható mód – jelszó ===== */
const M1={st:null,skip:false};
async function m1Check(){try{M1.st=await xapi('/api/security/portable')}catch(e){M1.st=null}m1Show()}
function m1Show(){const old=document.querySelector('.m1-ov');const S=M1.st;
 if(!S||!S.active||!S.locked||M1.skip){if(old)old.remove();return}if(old)return;
 const first=!S.has_password;const p1=h('input',{type:'password',autocomplete:first?'new-password':'current-password',placeholder:'Jelszó','aria-label':'Jelszó'});
 const p2=first?h('input',{type:'password',autocomplete:'new-password',placeholder:'Jelszó még egyszer','aria-label':'Jelszó még egyszer'}):null;
 const err=h('div',{class:'m1-err',role:'alert'});
 const go1=async()=>{err.textContent='';try{M1.st=await xapi('/api/security/portable',first?{action:'set',password:p1.value,confirm:p2.value}:{action:'unlock',password:p1.value});p1.value='';if(p2)p2.value='';m1Show()}catch(e){err.textContent=e.message}};
 p1.onkeydown=e=>{if(e.key==='Enter'&&!first)go1()};if(p2)p2.onkeydown=e=>{if(e.key==='Enter')go1()};
 const box=h('div',{class:'m1-box',role:'dialog','aria-modal':'true','aria-label':'Hordozható mód'},
  h('h2',{},first?'🔑 Hordozható mód – jelszó beállítása':'🔒 Hordozható mód – zárolva'),
  h('p',{},first?'A pendrive-on lévő titkokat (tokenek, titkosítási kulcs) ez a jelszó védi, gépfüggetlenül. Legalább 10 karakter. Ha elfelejted, a titkokat újra meg kell adni.'
   :'A titkok (Gépház-tokenek, titkosított adatok) csak a jelszóval nyílnak meg ezen a gépen.'),
  p1,p2,err,h('div',{class:'m1-acts'},xBtn('Később',()=>{M1.skip=true;m1Show()},'ghost'),xBtn(first?'Beállítás':'Feloldás',go1)));
 const ov=h('div',{class:'m1-ov'},box);document.body.append(ov);setTimeout(()=>p1.focus(),50)}
setTimeout(m1Check,400);
/* ===== M5.3: telepítés utáni ellenőrzés a Gépházban ===== */
const M5={r:undefined,busy:false};
async function m5Load(){try{M5.r=(await xapi('/api/install/report')).report}catch(e){M5.r=null}m5Card()}
function m5Card(){const v=$('v-settings');const st=v&&v.querySelector('.x-stack');if(!st)return;const old=st.querySelector('#x-m5');
 const R=M5.r;const ic={ok:'✓',warn:'⚠',fail:'✗',info:'·'};
 const body=R?h('div',{class:'m5-list'},...R.items.map(i=>h('div',{class:'m5-row'},h('b',{class:'m5-'+i.level},ic[i.level]||'·'),h('span',{},i.name),i.detail?h('small',{},i.detail):null)))
  :h('div',{class:'x-note'},M5.r===undefined?'Betöltés…':'Még nem futott. A telepítés végén magától lefut (menu.cmd → A), vagy indítsd itt.');
 const c=h('div',{class:'x-card',id:'x-m5'},h('h3',{},'Telepítés utáni ellenőrzés'+(R?' – '+R.state:'')),
  R?h('div',{class:'x-note'},'Utoljára: '+R.at.replace('T',' ')+' · '+R.fails+' hiba, '+R.warns+' figyelmeztetés'):null,body,
  h('div',{class:'x-acts',style:'margin-top:8px'},xBtn(M5.busy?'Fut…':'Ellenőrzés most',async()=>{if(M5.busy)return;M5.busy=true;m5Card();
   try{M5.r=(await xapi('/api/install/check',{})).report}catch(e){alert(e.message)}M5.busy=false;m5Card()},'ghost')));
 old?old.replaceWith(c):st.append(c)}
(()=>{const _xs=xSettings;xSettings=function(f){_xs(f);if(M5.r===undefined)m5Load();else m5Card()};RENDER.settings=xSettings})();
'''
