// U8: üres adatbázissal (demo.py … tiszta) minden nézet ad teendőt vagy magyarázatot.
// node ures.js <mappa az url.txt-vel és views.txt-vel>   Env: SIZES (1280x800,390x844)
// Hiba, ha: oldalhiba; „undefined/null/NaN/[object” a szövegben; 3 mp után is „Betöltés…”; a nézetben alig van szöveg;
// vagy egy „Nincs/Még nincs …” üres állapot mellett se gomb, se magyarázó mondat nincs.
const {chromium}=require('playwright');const fs=require('fs');const dir=process.argv[2];
const SIZES=(process.env.SIZES||'1280x800,390x844').split(',').map(s=>s.split('x').map(Number));
const SKIP=new Set(['soon']);   // a „Hamarosan” oldal szándékosan rövid: a menüpont még nem létező oldalra mutat
(async()=>{const url=fs.readFileSync(dir+'/url.txt','utf8').trim();const views=fs.readFileSync(dir+'/views.txt','utf8').trim().split(',');
 const b=await chromium.launch();let bad=0,n=0;
 for(const [w,hh] of SIZES){const p=await (await b.newContext({viewport:{width:w,height:hh},isMobile:w<600,hasTouch:w<600,reducedMotion:'reduce'})).newPage();
  const errs=[];p.on('pageerror',e=>errs.push(String(e)));await p.goto(url);await p.waitForTimeout(1800);
  for(const v of views){errs.length=0;await p.evaluate(v=>{location.hash='#/'+v},v);await p.waitForTimeout(3000);n++;
   const r=await p.evaluate(()=>{const V=document.querySelector('.view.on');if(!V)return ['nincs aktív nézet'];const t=(V.innerText||'').trim(),o=[];
    if(/\bundefined\b|\bnull\b|\bNaN\b|\[object /.test(t))o.push('gyanús szöveg: '+(t.match(/.{0,40}\b(undefined|null|NaN|\[object).{0,20}/)||[''])[0]);
    if(/^(Betöltés|betöltés)…?$/m.test(t))o.push('3 mp után is „Betöltés…”');
    if(t.length<60)o.push('alig van szöveg ('+t.length+'): '+t.slice(0,60));
    // üres állapot: rövid „nincs” sor magában, a dobozában se gomb, se további mondat
    for(const e of V.querySelectorAll('.empty,.rv-empty,.hempty,.x-card,.ds-empty')){const s=(e.innerText||'').trim();
     if(/^(Még )?[Nn]incs\b/.test(s)&&s.length<40){const box=e.closest('.card,.x-card,.ds-card,section,.rv')||e.parentElement;
      const more=(box.innerText||'').replace(s,'').trim().length>40;const act=box.querySelector('button,a[href]');if(!more&&!act)o.push('üres állapot teendő nélkül: '+s)}}
    return o});
   if(errs.length)r.push('oldalhiba: '+errs[0].slice(0,160));
   if(r.length&&!SKIP.has(v)){bad++;console.log(`HIBA ${w}px #/${v}: `+r.join(' | '))}}
  await p.context().close()}
 await b.close();console.log(`${n} nézetállapot tiszta adatbázissal, ${bad} hibás`);process.exit(bad?1:0)})();
