"""M1.4 felület: hordozható módban a titkok zárolva indulnak – jelszó beállítása / feloldása egy ablakban.
Szöveg textContent-tel (h()); a jelszó csak a POST törzsében megy, nem tároljuk a böngészőben."""

M1_CSS = r'''
.m1-ov{position:fixed;inset:0;z-index:60;background:rgba(10,14,22,.55);display:flex;align-items:center;justify-content:center;padding:16px}
.m1-box{background:var(--card,#fff);color:var(--ink,#111);border-radius:16px;max-width:420px;width:100%;padding:20px;box-shadow:0 20px 60px rgba(0,0,0,.35);display:grid;gap:10px}
.m1-box h2{font-size:18px;margin:0}.m1-box p{margin:0;font-size:14px;line-height:1.45;color:var(--ink2,#444)}
.m1-box input{font:inherit;font-size:15px;padding:10px 12px;border-radius:10px;border:1px solid var(--line,#ccc);background:var(--bg,#fff);color:inherit;width:100%;box-sizing:border-box}
.m1-err{color:var(--danger,#b91c1c);font-size:13px;min-height:1em}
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
'''
