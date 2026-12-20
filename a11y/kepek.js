// U9: képernyőkép-regresszió. Minden nézet × méret × téma; a változó részek (óra, gépállapot, vásznak) takarva.
// node kepek.js alap     <mappa url.txt+views.txt> <képmappa>                → alapképek
// node kepek.js osszevet <mappa url.txt+views.txt> <alapmappa> <kimenet>     → eltérés-képek + jelentes.md, kilépés 1 ha eltér
// Env: SIZES (390x844,1280x800,1920x1200), TH (témák vesszővel), KUSZOB (ennél több eltérő képpont = eltérés; alap 200 – két független futás zaja ≤ 80)
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');const {PNG}=require('pngjs');
const pm=require('pixelmatch');const pixelmatch=pm.default||pm;
const [mode,dir,a,b]=process.argv.slice(2);
const SIZES=(process.env.SIZES||'390x844,1280x800,1920x1200').split(',').map(s=>s.split('x').map(Number));
const TH=(process.env.TH||'mica,nagykontraszt,feketelyuk').split(',');const KUSZOB=+(process.env.KUSZOB||200);
// valós idejű vagy véletlenszerű tartalom: takarjuk (a helyük és méretük így is számít)
const MASK=['canvas','video','time','[data-live]','.clock','.u-clock','.hud-clock','#hud-clock','.ks-clock','.bt-clock','.d80-clock','.m80-tick',
 '.d80-sys','.sys-val','#hp-sys','#hp-ag-b .d','.spark','.hud-spark','.n63map','.w-map','.wx'];
// a stabil képhez: animáció és kurzor ki, a „frissítve X perce” jellegű szöveg semleges
const CSS='*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}';
const key=(v,th,w)=>`${th}_${w}_${v.replace(/\//g,'-')}.png`;
(async()=>{const url=fs.readFileSync(dir+'/url.txt','utf8').trim();const views=fs.readFileSync(dir+'/views.txt','utf8').trim().split(',');
 const out=mode==='alap'?a:b;fs.mkdirSync(out,{recursive:true});const br=await chromium.launch();const rows=[];let n=0,bad=0,uj=0;
 for(const th of TH)for(const [w,h] of SIZES){const ctx=await br.newContext({viewport:{width:w,height:h},isMobile:w<600,hasTouch:w<600,reducedMotion:'reduce',
   timezoneId:'Europe/Budapest',locale:'hu-HU'});
  await ctx.clock.setFixedTime(new Date('2026-11-20T10:00:00+01:00'));   // a demo szerver órájával egyező, rögzített böngészőóra
  const p=await ctx.newPage();await p.addInitScript(t=>{localStorage.setItem('alfred_theme',t);localStorage.removeItem('alfred_scale');
   Math.random=(()=>{let s=42;return()=>(s=(s*16807)%2147483647)/2147483647})()},th);
  await p.goto(url);await p.waitForTimeout(1500);
  for(const v of views){await p.evaluate(v=>{location.hash='#/'+v;window.scrollTo(0,0)},v);await p.waitForTimeout(1200);
   await p.waitForFunction(()=>!/[Bb]etöltés(e)?…/.test((document.querySelector('.view.on')||document.body).innerText),null,{timeout:6000}).catch(()=>{});
   await p.addStyleTag({content:CSS}).catch(()=>{});await p.mouse.move(w-2,h-2);
   await p.evaluate(()=>{document.activeElement&&document.activeElement.blur&&document.activeElement.blur();
    // relatív idők („frissítve most / 3 perce”, „24 óra”) a futás idejétől függnek
    const R=/(frissítve|frissült|utoljára)\s+[^·|\n]{0,24}|\d+\s*(mp|perce|órája|napja)\b/g;
    const tw=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);while(tw.nextNode()){const t=tw.currentNode;if(R.test(t.textContent))t.textContent=t.textContent.replace(R,'…')}});
   const mask=MASK.map(s=>p.locator(s));const f=key(v,th,w);n++;
   const buf=await p.screenshot({animations:'disabled',caret:'hide',mask,maskColor:'#7f7f7f'});
   if(mode==='alap'){fs.writeFileSync(path.join(out,f),buf);continue}
   const ref=path.join(a,f);if(!fs.existsSync(ref)){uj++;rows.push(`| ${th} | ${w} | ${v} | új (nincs alapkép) |`);fs.writeFileSync(path.join(out,'uj_'+f),buf);continue}
   const A=PNG.sync.read(fs.readFileSync(ref)),B=PNG.sync.read(buf);
   if(A.width!==B.width||A.height!==B.height){bad++;rows.push(`| ${th} | ${w} | ${v} | méret: ${A.width}×${A.height} → ${B.width}×${B.height} |`);fs.writeFileSync(path.join(out,'uj_'+f),buf);continue}
   const D=new PNG({width:A.width,height:A.height});const px=pixelmatch(A.data,B.data,D.data,A.width,A.height,{threshold:0.1});const r=px/(A.width*A.height);
   if(px>KUSZOB){bad++;rows.push(`| ${th} | ${w} | ${v} | ${(r*100).toFixed(2)}% (${px} képpont) |`);
    fs.writeFileSync(path.join(out,'elteres_'+f),PNG.sync.write(D));fs.writeFileSync(path.join(out,'uj_'+f),buf);fs.copyFileSync(ref,path.join(out,'regi_'+f))}}
  await ctx.close()}
 await br.close();
 if(mode==='alap'){console.log(`${n} alapkép: ${out}`);return}
 const md=`# Képernyőkép-összevetés\n\n${n} kép, ${bad} eltér (küszöb ${KUSZOB} képpont), ${uj} új.\n\n`+(rows.length?'| téma | szélesség | nézet | eltérés |\n|---|---|---|---|\n'+rows.join('\n')+'\n':'');
 fs.writeFileSync(path.join(out,'jelentes.md'),md);console.log(md);process.exit(bad?1:0)})();
