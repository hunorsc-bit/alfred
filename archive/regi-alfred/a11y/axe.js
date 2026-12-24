// U7: akadálymentességi mérés (WCAG 2.2 AA) minden nézetre, axe-core-ral + saját ellenőrzések.
// node axe.js <mappa az url.txt-vel> [kimenet.jsonl]   Env: VIEWS, SIZES (1280x800,390x844), TH (témák, vesszővel)
// Kilépési kód 1, ha bármelyik nézetben szabálysértés van.
const {chromium}=require('playwright');const fs=require('fs');
const [dir,out]=process.argv.slice(2);const AXE=fs.readFileSync(require.resolve('axe-core/axe.min.js'),'utf8');
const SIZES=(process.env.SIZES||'1280x800,390x844').split(',').map(s=>s.split('x').map(Number));const TH=(process.env.TH||'mica').split(',');
const TAGS=['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa'];
(async()=>{const url=fs.readFileSync(dir+'/url.txt','utf8').trim();const b=await chromium.launch();const fd=out?fs.openSync(out,'w'):null;
 const views=(process.env.VIEWS||fs.readFileSync(dir+'/views.txt','utf8').trim()).split(',');let bad=0,n=0;
 for(const th of TH)for(const [w,hh] of SIZES){const ctx=await b.newContext({viewport:{width:w,height:hh},isMobile:w<600,hasTouch:w<600,reducedMotion:'reduce'});
  const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(String(e)));
  await p.addInitScript(t=>{localStorage.setItem('alfred_theme',t)},th);await p.goto(url);await p.waitForTimeout(1500);
  for(const v of views){errs.length=0;await p.evaluate(v=>{location.hash='#/'+v},v);await p.waitForTimeout(900);
   if(!await p.evaluate(()=>!!window.axe))await p.addScriptTag({content:AXE});
   const r=await p.evaluate(async tags=>{const res=await axe.run(document,{runOnly:{type:'tag',values:tags},resultTypes:['violations']});
    const v=res.violations.map(x=>({id:x.id,impact:x.impact,n:x.nodes.length,help:x.help,nodes:x.nodes.slice(0,3).map(n=>({t:n.target.join(' '),h:n.html.slice(0,160)}))}));
    // saját: 1.4.10 tördelés – nincs vízszintes görgetés; a felugró értesítés felolvasható
    if(document.documentElement.scrollWidth>innerWidth+1)v.push({id:'alfred-reflow',impact:'serious',n:1,help:'vízszintes görgetés',nodes:[]});
    const t=document.getElementById('toasts');if(!t||t.getAttribute('aria-live')!=='polite')v.push({id:'alfred-toast-live',impact:'serious',n:1,help:'#toasts aria-live hiányzik',nodes:[]});
    return v},TAGS);
   if(errs.length)r.push({id:'alfred-pageerror',impact:'critical',n:errs.length,help:errs[0].slice(0,200),nodes:[]});
   n++;if(r.length){bad++;console.log(`HIBA ${th} ${w}px #/${v}: `+r.map(x=>`${x.id}(${x.n}) ${x.nodes[0]?x.nodes[0].h:x.help}`).join(' | '))}
   if(fd)fs.writeSync(fd,JSON.stringify({k:`${th}/${w}/${v}`,v:r})+'\n')}
  await ctx.close()}
 if(fd)fs.closeSync(fd);await b.close();console.log(`${n} nézetállapot, ${bad} hibás (axe-core ${require('axe-core/package.json').version}, ${TAGS.join(' ')})`);process.exit(bad?1:0)})();
