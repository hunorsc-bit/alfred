"""2.6: HUD-nézet (Iron Man-stílusú holografikus irányítóközpont) a böngészős felülethez.

Csak megjelenítés + irányítás: az adatok a /api/overview és /api/hud (csak olvasó) végpontokról jönnek,
minden művelet mondatként megy az Alfrédnak (ugyanaz a router, kapu és napló, mint a chatben).
Nincs innerHTML, nincs külső betöltött forrás; az SVG-t createElementNS építi.
A webui.py a két darabot a /*@@HUD_CSS@@*/ és /*@@HUD_JS@@*/ jelölők helyére illeszti.
"""

HUD_CSS = r'''
/* ===== HUD (2.6) ===== */
.hudv{--hc:var(--hud-c);--ha:var(--hud-a);--hr:var(--hud-x-ff4d5e);--hg:var(--hud-g);--hd:var(--hud-c-a28);--ht:var(--hud-x-cfefff);--hdim:var(--hud-x-6f9db3);
 position:relative;color:var(--ht);border-radius:28px;padding:18px;overflow:hidden;
 background:radial-gradient(ellipse at 50% 22%,var(--hud-bg0) 0,var(--hud-bg1) 52%,var(--hud-bg2) 100%);
 box-shadow:0 0 0 1px var(--hud-c-a16),0 20px 60px var(--black-a35);font-family:"Rajdhani","Orbitron","Segoe UI",system-ui,sans-serif}
.hudv::before{content:"";position:absolute;inset:0;pointer-events:none;opacity:.5;
 background-image:linear-gradient(var(--hud-c-a05) 1px,transparent 1px),linear-gradient(90deg,var(--hud-c-a05) 1px,transparent 1px);background-size:36px 36px;
 -webkit-mask-image:radial-gradient(ellipse at 50% 40%,var(--black) 25%,transparent 78%);mask-image:radial-gradient(ellipse at 50% 40%,var(--black) 25%,transparent 78%)}
.hudv::after{content:"";position:absolute;inset:0;pointer-events:none;background:repeating-linear-gradient(0deg,var(--white-a018) 0 1px,transparent 1px 3px)}
.hudv>*{position:relative;z-index:1}
.hud-top{display:flex;align-items:center;gap:14px;margin-bottom:14px;flex-wrap:wrap}
.hud-brand{display:flex;flex-direction:column;line-height:1.1}
.hud-brand b{font-size:20px;letter-spacing:.32em;color:var(--hc);text-shadow:0 0 12px var(--hud-c-a6);font-weight:600}
.hud-brand span{font-size:12px;letter-spacing:.16em;color:var(--hdim);text-transform:uppercase}
.hud-top .sp{flex:1}
.hud-chip{font:600 11px/1 ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.12em;text-transform:uppercase;padding:7px 11px;border:1px solid var(--hd);border-radius:3px;color:var(--hc);background:var(--hud-c-a06);white-space:nowrap}
.hud-chip.ok{color:var(--hg);border-color:var(--hud-g-a35);background:var(--hud-g-a06)}
.hud-chip.warn{color:var(--ha);border-color:var(--hud-a-a45);background:var(--hud-a-a07)}
.hud-chip.crit{color:var(--hr);border-color:var(--hud-x-ff4d5e-a5);background:var(--hud-x-ff4d5e-a08)}
.hud-chip .ld{display:inline-block;width:7px;height:7px;border-radius:50%;background:currentColor;margin-right:7px;animation:pl 1.3s ease-in-out infinite}
.hud-btn{font:600 12px/1 ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--hc);background:var(--hud-c-a07);border:1px solid var(--hd);border-radius:3px;padding:9px 12px;display:inline-flex;align-items:center;gap:7px;text-align:left;transition:.15s;overflow-wrap:anywhere;min-width:0;line-height:1.25}
.hud-btn:hover:not(:disabled){background:var(--hud-c-a18);box-shadow:0 0 14px var(--hud-c-a25)}
.hud-btn:disabled{opacity:.4}
.hud-btn.crit{color:var(--white);background:var(--hud-x-ff4d5e-a28);border-color:var(--hud-x-ff4d5e-a7)}
.hud-btn.crit:hover:not(:disabled){background:var(--hud-x-ff4d5e-a5);box-shadow:0 0 16px var(--hud-x-ff4d5e-a4)}
.hud-btn.warn{color:var(--ha);border-color:var(--hud-a-a45);background:var(--hud-a-a07)}
.hud-btn.on{background:var(--hud-c-a22);color:var(--white);box-shadow:inset 0 0 0 1px var(--hc)}
.hud-btn small{font-size:9px;letter-spacing:.08em;color:var(--hdim);text-transform:none;display:block;margin-top:3px}
.hud-grid{display:grid;grid-template-columns:minmax(270px,330px) minmax(0,1fr) minmax(290px,350px);gap:14px;align-items:start}
.hud-col{display:flex;flex-direction:column;gap:14px;min-width:0}
.hp{position:relative;border:1px solid var(--hd);background:linear-gradient(180deg,var(--hud-x-092230-a62),var(--hud-x-041018-a62));padding:14px 14px 13px;min-width:0}
.hp::before,.hp::after{content:"";position:absolute;width:12px;height:12px;border:2px solid var(--hc);opacity:.85;pointer-events:none}
.hp::before{left:-1px;top:-1px;border-right:0;border-bottom:0}
.hp::after{right:-1px;bottom:-1px;border-left:0;border-top:0}
.hp-h{display:flex;align-items:center;gap:8px;margin-bottom:10px;font:600 11px/1 ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.2em;text-transform:uppercase;color:var(--hc)}
.hp-h i{width:7px;height:7px;background:var(--hc);box-shadow:0 0 8px var(--hc);flex:none}
.hp-h span{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.hp-h em{font-style:normal;color:var(--hdim);letter-spacing:.08em;text-transform:none;font-size:11px;white-space:nowrap}
.hp.alert{border-color:var(--hud-a-a7);animation:hpal 1.4s ease-in-out infinite}
.hp.alert::before,.hp.alert::after{border-color:var(--ha)}
@keyframes hpal{50%{box-shadow:0 0 22px var(--hud-a-a35)}}
.hud-reactor{width:100%;max-width:640px;display:block;margin:0 auto;overflow:visible}
.hud-reactor text{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;fill:var(--ht)}
.hud-reactor .rot-a{animation:hrot 90s linear infinite}.hud-reactor .rot-b{animation:hrot 140s linear infinite reverse}.hud-reactor .rot-c{animation:hrot 36s linear infinite}
@keyframes hrot{to{transform:rotate(360deg)}}
.hud-reactor .seg{transition:stroke .4s,opacity .4s}
.hud-reactor .gv{transition:stroke-dasharray .8s ease,stroke .4s}
.hud-reactor .agl{cursor:pointer;font-size:10px;letter-spacing:.1em;fill:var(--hdim)}.hud-reactor .agl:hover{fill:var(--hc)}
.hud-quad{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.hq{display:flex;align-items:center;gap:9px;min-width:0}
.hq svg{width:54px;height:54px;flex:none}
.hq .v{font:600 20px/1 ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--ht)}.hq .l{font-size:11px;letter-spacing:.14em;color:var(--hdim);text-transform:uppercase;margin-top:3px}
.hq .v small{font-size:11px;color:var(--hdim);margin-left:2px}
.hud-spark{width:100%;height:30px;display:block}
.hud-sl{display:flex;justify-content:space-between;font:11px ui-monospace,monospace;letter-spacing:.1em;color:var(--hdim);text-transform:uppercase;margin:10px 0 2px}
.hud-sl b{color:var(--ht);font-weight:600}
.hag{display:flex;align-items:center;gap:9px;width:100%;padding:6px 0;border-top:1px solid var(--hud-c-a12);text-align:left;color:var(--ht)}
.hag:first-of-type{border-top:0}
.hag:hover .n{color:var(--hc)}
.hag .n{font-weight:600;font-size:15px;letter-spacing:.04em}
.hag .d{font-size:12px;color:var(--hdim);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.hag .bd{flex:1;min-width:0}
.hst{font:700 10px/1 ui-monospace,monospace;letter-spacing:.14em;padding:4px 7px;border-radius:2px;border:1px solid var(--hd);color:var(--hdim);flex:none}
.hst.running{color:var(--hud-x-02121a);background:var(--hc);border-color:var(--hc);box-shadow:0 0 10px var(--hud-c-a55)}
.hst.waiting{color:var(--ha);border-color:var(--hud-a-a6)}
.hst.watching{color:var(--hc)}
.hud-kv{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 12px}
.hkv .v{font:600 19px/1.1 ui-monospace,monospace;color:var(--ht)}.hkv .l{font-size:11px;letter-spacing:.12em;color:var(--hdim);text-transform:uppercase}
.hkv .v.ok{color:var(--hg)}.hkv .v.bad{color:var(--hr)}
.hud-mini{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px;margin-bottom:10px}
.hmn{border:1px solid var(--hud-c-a2);padding:7px 4px;text-align:center;background:var(--hud-c-a04)}
.hmn b{display:block;font:600 20px/1 ui-monospace,monospace;color:var(--ht)}.hmn span{font-size:10px;letter-spacing:.12em;color:var(--hdim);text-transform:uppercase}
.hmn.late b{color:var(--hr)}.hmn.today b{color:var(--hc)}
.hwk{display:grid;grid-template-columns:repeat(7,1fr);gap:4px;margin-bottom:10px}
.hwd{border:1px solid var(--hud-c-a18);text-align:center;padding:5px 0 6px;font:10px ui-monospace,monospace;letter-spacing:.1em;color:var(--hdim);position:relative}
.hwd b{display:block;font-size:15px;color:var(--ht)}
.hwd.today{background:var(--hc);border-color:var(--hc);color:var(--hud-x-04222c)}.hwd.today b{color:var(--hud-x-02121a)}
.hwd i{position:absolute;left:50%;bottom:2px;width:14px;height:2px;margin-left:-7px;background:var(--ha);box-shadow:0 0 6px var(--ha)}
.hrow{display:flex;gap:9px;align-items:flex-start;padding:7px 0;border-top:1px solid var(--hud-c-a12);min-width:0}
.hrow:first-child{border-top:0}
.hrow .tm{font:600 12px ui-monospace,monospace;color:var(--hc);width:62px;flex:none;padding-top:2px;letter-spacing:.04em}
.hrow.late .tm{color:var(--hr)}
.hrow .bd{flex:1;min-width:0}.hrow .t{font-size:15px;line-height:1.25;overflow-wrap:anywhere}.hrow .m{font-size:11px;letter-spacing:.1em;color:var(--hdim);text-transform:uppercase}
.hck{width:20px;height:20px;border:1px solid var(--hc);color:var(--hc);display:grid;place-items:center;flex:none;margin-top:1px}.hck:hover{background:var(--hc);color:var(--hud-x-02121a)}
.hrow .hk{width:20px;flex:none}
.hrank{font:700 12px ui-monospace,monospace;color:var(--hc);width:22px;flex:none;padding-top:2px}
.hrow a,.hrow .tt{color:var(--ht);text-decoration:none}.hrow a:hover{color:var(--hc);text-decoration:underline}
.hempty{font-size:13px;color:var(--hdim);padding:6px 0}
.hud-log{height:210px;overflow-y:auto;display:flex;flex-direction:column;gap:7px;padding:2px 4px 8px 0;scrollbar-width:thin;scrollbar-color:var(--hd) transparent}
.hmsg{font-size:14.5px;line-height:1.4;white-space:pre-wrap;overflow-wrap:anywhere;padding:7px 10px;border-left:2px solid var(--hdim);background:var(--hud-c-a04)}
.hmsg.me{border-left-color:var(--ha);color:var(--hud-x-ffe2b8);background:var(--hud-a-a06)}
.hmsg.bot{border-left-color:var(--hc)}
.hmsg.sys,.hmsg.rem{border-left-color:var(--hg);color:var(--hg);font-size:12.5px}
.hmsg .btns{display:flex;gap:8px;margin-top:9px}.hmsg .btns button{flex:1}
.hud-in{display:flex;gap:8px;margin-top:6px}
.hud-in input,.hud-qa input{flex:1;min-width:0;background:var(--hud-x-020a0f-a8);border:1px solid var(--hd);color:var(--ht);padding:11px 12px;font:15px ui-monospace,SFMono-Regular,Menlo,monospace;outline:0;border-radius:2px}
.hud-in input:focus,.hud-qa input:focus{border-color:var(--hc);box-shadow:0 0 12px var(--hud-c-a25)}
.hud-in input::placeholder,.hud-qa input::placeholder{color:var(--hud-x-3f6577)}
.hud-qa{display:flex;gap:6px;flex-wrap:wrap;margin-top:10px;align-items:center}
.hud-qa .seg{display:flex;gap:0}.hud-qa .seg button{border:1px solid var(--hd);padding:9px 10px;font:600 11px ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--hdim);margin-left:-1px}
.hud-qa .seg button.on{background:var(--hc);color:var(--hud-x-02121a);border-color:var(--hc)}
.hud-qa input{min-width:120px}
.hud-adm{margin-top:14px}
.hud-auth{display:flex;align-items:center;gap:10px;flex-wrap:wrap;border:1px solid var(--hud-a-a4);background:var(--hud-a-a06);padding:9px 12px;margin-bottom:12px;font:600 12px ui-monospace,monospace;letter-spacing:.08em;color:var(--ha);text-transform:uppercase}
.hud-auth span{color:var(--hdim);text-transform:none;letter-spacing:.02em;font-weight:400;font-size:12.5px}
.hud-ctl{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:8px}
.hud-lib{margin-top:14px;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.2fr);gap:14px}
.hud-chips{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px}
.hud-chips button{border:1px solid var(--hd);padding:6px 10px;font:600 11px ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--hdim)}
.hud-chips button.on{background:var(--hc);color:var(--hud-x-02121a);border-color:var(--hc)}
.hud-ex{display:flex;flex-direction:column;gap:6px}
.hud-q{width:100%;box-sizing:border-box;margin-bottom:10px;padding:9px 10px;border:1px solid var(--hd);background:var(--hud-c-a04);color:var(--ht);font-size:14px}
.hud-q:focus{outline:none;border-color:var(--hc)}
.hud-cat{max-height:430px;overflow-y:auto;scrollbar-width:thin;scrollbar-color:var(--hd) transparent;display:flex;flex-direction:column;gap:6px;padding-right:4px}
.hud-cat h5{margin:10px 0 2px;font:700 10px/1 ui-monospace,monospace;letter-spacing:.18em;text-transform:uppercase;color:var(--ha)}
.hud-cat h5:first-child{margin-top:0}
.hud-cat h5 small{color:var(--hdim);font-weight:400;letter-spacing:.06em;text-transform:none;font-size:11px;margin-left:6px}
.hud-cat button{text-align:left;padding:8px 10px;border:1px solid var(--hud-c-a18);background:var(--hud-c-a04);color:var(--ht);font-size:14px;overflow-wrap:anywhere;display:block;width:100%}
.hud-cat button:hover{border-color:var(--hc);background:var(--hud-c-a12)}
.hud-cat button b{font-weight:600;display:flex;gap:8px;align-items:baseline;justify-content:space-between}
.hud-cat button b span{flex:1;min-width:0}
.hud-cat button small{display:block;margin-top:3px;color:var(--hdim);font-size:12.5px;line-height:1.35}
.hud-ex button{text-align:left;padding:8px 10px;border:1px solid var(--hud-c-a18);background:var(--hud-c-a04);color:var(--ht);font-size:14px;overflow-wrap:anywhere}
.hud-ex button:hover{border-color:var(--hc);background:var(--hud-c-a12)}
.hud-tl{display:flex;flex-direction:column;max-height:230px;overflow-y:auto;scrollbar-width:thin;scrollbar-color:var(--hd) transparent}
.hud-tl div{display:flex;gap:8px;align-items:baseline;padding:5px 0;border-top:1px solid var(--hud-c-a1);font-size:13px}
.hud-tl div:first-child{border-top:0}
.hud-tl code{font:600 12px ui-monospace,monospace;color:var(--ht);overflow-wrap:anywhere;flex:1;min-width:0}
.hud-tl small{color:var(--hdim);font-size:12px}
.hrisk{font:700 9px/1 ui-monospace,monospace;letter-spacing:.1em;padding:3px 6px;border:1px solid var(--hd);color:var(--hdim);text-transform:uppercase;flex:none}
.hrisk.write{color:var(--hc)}.hrisk.external{color:var(--ha);border-color:var(--hud-a-a5)}.hrisk.destructive{color:var(--hr);border-color:var(--hud-x-ff4d5e-a55)}
.hud-foot{margin-top:12px;font-size:12px;color:var(--hdim);line-height:1.5}
@media(max-width:1180px){.hud-grid{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.hud-col.mid{grid-column:1/-1;order:-1}.hud-lib{grid-template-columns:minmax(0,1fr)}}
@media(max-width:820px){.hudv{padding:12px;border-radius:22px}.hud-grid{grid-template-columns:minmax(0,1fr)}.hud-brand b{font-size:17px}.hud-log{height:180px}
 .hud-ctl{grid-template-columns:repeat(2,minmax(0,1fr))}.hud-qa .seg{width:100%}.hud-qa .seg button{flex:1}.hud-qa input{flex:1 1 100%}}
@media(max-width:420px){.nb{width:40px;height:40px}}
'''

HUD_JS = r'''
/* ---------- HUD (2.6): holografikus irányítóközpont ---------- */
let H=null,hudBuilt=false,hudErr=false,hudAg='*',hudQ='',qaKind='reminder',hudClock=null;
const HC=(()=>{const c=getComputedStyle(document.documentElement),g=n=>c.getPropertyValue(n).trim();   // U2: tokenből
 return {cy:g('--hud-c'),am:g('--hud-a'),rd:g('--hud-x-ff4d5e'),gr:g('--hud-g')}})();
function S(tag,attrs,...kids){const e=svgEl(tag,attrs||{});for(const c of kids.flat())if(c)e.append(c);return e}
const pol=(r,deg)=>{const a=(deg-90)*Math.PI/180;return [r*Math.cos(a),r*Math.sin(a)]};
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
const num1=v=>v==null?'–':String(Math.round(v*10)/10).replace('.',',');
function lvlColor(kind,v){if(v==null)return HC.cy;
 if(kind==='temp')return v>=95?HC.rd:v>=85?HC.am:HC.cy;
 return v>=95?HC.rd:v>=85?HC.am:HC.cy}
function hp(id,title,right,...body){return h('div',{class:'hp',id},h('div',{class:'hp-h'},h('i'),h('span',{},title),right?h('em',{},right):null),h('div',{class:'hp-b',id:id+'-b'},...body))}
const hudSig={};
function upd(id,sig,fn){if(hudSig[id]===sig)return;hudSig[id]=sig;setBody(id,fn())}
function setBody(id,...kids){const b=$(id+'-b');if(b)b.replaceChildren(...kids.flat().filter(x=>x!=null&&x!==false))}
function spark(vals,min,max,color){const w=120,ht=28;vals=vals||[];
 const n=Math.max(vals.length-1,1),pts=[];vals.forEach((v,i)=>{if(v!=null)pts.push([i/n*w,ht-2-(clamp(v,min,max)-min)/(max-min)*(ht-4)])});
 const sv=S('svg',{viewBox:'0 0 '+w+' '+ht,class:'hud-spark',preserveAspectRatio:'none','aria-hidden':'true'});
 if(pts.length>1){const ps=pts.map(p=>p[0].toFixed(1)+','+p[1].toFixed(1)).join(' ');
  sv.append(S('polygon',{points:ps+' '+pts[pts.length-1][0].toFixed(1)+','+ht+' '+pts[0][0].toFixed(1)+','+ht,fill:color,'fill-opacity':.13}),
   S('polyline',{points:ps,fill:'none',stroke:color,'stroke-width':1.5,'vector-effect':'non-scaling-stroke'}))}
 return sv}
function ring(pct,color,txt,label,sub){const p=pct==null?0:clamp(pct,0,100);
 const sv=S('svg',{viewBox:'0 0 64 64','aria-hidden':'true'},
  S('circle',{cx:32,cy:32,r:26,fill:'none',stroke:HC.cy,'stroke-opacity':.16,'stroke-width':6}),
  S('g',{transform:'rotate(-90 32 32)'},S('circle',{cx:32,cy:32,r:26,fill:'none',stroke:color,'stroke-width':6,pathLength:100,'stroke-dasharray':p+' '+(100-p)})));
 return h('div',{class:'hq'},sv,h('div',{},h('div',{class:'v'},txt,sub?h('small',{},sub):null),h('div',{class:'l'},label)))}

/* --- központi reaktor --- */
const GAUGES=[['cpu',212,'CPU'],['ram',190,'RAM'],['temp',168,'HŐ'],['disk',146,'LEMEZ']];
function buildReactor(){
 const R={segs:[],labs:[],gv:{},gl:{}};
 const svg=S('svg',{viewBox:'-300 -300 600 600',class:'hud-reactor',role:'img','aria-label':'Reaktor: ügynökök állapota és a rendszer élő mérőszámai'});
 svg.append(S('defs',{},S('radialGradient',{id:'hcore'},S('stop',{offset:'0','stop-color':HC.cy,'stop-opacity':.28}),S('stop',{offset:'1','stop-color':HC.cy,'stop-opacity':0}))));
 svg.append(S('g',{class:'rot-a'},S('circle',{r:292,fill:'none',stroke:HC.cy,'stroke-opacity':.4,'stroke-width':8,pathLength:360,'stroke-dasharray':'0.6 2.4'})));
 svg.append(S('circle',{r:283,fill:'none',stroke:HC.cy,'stroke-opacity':.22}));
 svg.append(S('g',{class:'rot-b'},S('circle',{r:272,fill:'none',stroke:HC.cy,'stroke-opacity':.5,'stroke-width':2,pathLength:360,'stroke-dasharray':'70 50'})));
 R.agWrap=S('g',{});svg.append(R.agWrap);
 R.gwrap=S('g',{});svg.append(R.gwrap);
 for(const [k,r] of GAUGES){
  const g=S('g',{transform:'rotate(-90)'},S('circle',{r,fill:'none',stroke:HC.cy,'stroke-opacity':.13,'stroke-width':10}));
  R.gv[k]=S('circle',{r,fill:'none',stroke:HC.cy,'stroke-width':10,pathLength:100,'stroke-dasharray':'0 100',class:'gv'});g.append(R.gv[k]);R.gwrap.append(g);
  R.gl[k]=S('text',{x:-9,y:-r+3.5,'text-anchor':'end','font-size':10,'letter-spacing':'.06em'});R.gwrap.append(R.gl[k])}
 svg.append(S('g',{class:'rot-c'},S('circle',{r:126,fill:'none',stroke:HC.cy,'stroke-opacity':.55,pathLength:360,'stroke-dasharray':'6 4'}),
  ...[0,90,180,270].map(d=>{const a=pol(110,d),b=pol(134,d);return S('line',{x1:a[0],y1:a[1],x2:b[0],y2:b[1],stroke:HC.cy,'stroke-width':2,'stroke-opacity':.8})})));
 svg.append(S('circle',{r:112,fill:'url(#hcore)'}),S('circle',{r:104,fill:'none',stroke:HC.cy,'stroke-opacity':.35}));
 R.top=S('text',{y:-58,'text-anchor':'middle','font-size':11,'letter-spacing':'.42em'});R.top.textContent='ALFRÉD';
 R.clock=S('text',{y:-12,'text-anchor':'middle','font-size':36,'font-weight':600,'letter-spacing':'.04em'});
 R.date=S('text',{y:14,'text-anchor':'middle','font-size':12,'letter-spacing':'.12em'});
 R.state=S('text',{y:40,'text-anchor':'middle','font-size':12,'letter-spacing':'.2em'});
 R.ver=S('text',{y:66,'text-anchor':'middle','font-size':10,'letter-spacing':'.2em','fill-opacity':.55});
 svg.append(R.top,R.clock,R.date,R.state,R.ver);
 R.svg=svg;return R}
function agState(a){const p=a.processes||[];return p.some(x=>x.state==='running')?'running':p.some(x=>x.state==='waiting')?'waiting':p.some(x=>x.state==='watching')?'watching':'idle'}
const AGS={running:'FUT',waiting:'VÁR',watching:'FIGYEL',idle:'ÜRES'};
function updReactor(){const R=hudR;if(!R||!D)return;
 const ags=D.agents,n=Math.max(ags.length,1),seg=360/n,dash=Math.max(seg-5,1);
 const nsig=ags.map(a=>a.name+a.label).join('|');if(R.nsig!==nsig){R.nsig=nsig;R.n=n;R.agWrap.replaceChildren();R.segs=[];
  const wrap=S('g',{transform:'rotate(-90)'});R.agWrap.append(wrap);
  ags.forEach((a,i)=>{const c=S('circle',{r:240,fill:'none','stroke-width':14,pathLength:360,'stroke-dasharray':dash+' '+(360-dash),'stroke-dashoffset':-(i*seg+2.5),class:'seg'});wrap.append(c);R.segs.push(c);
   const mid=i*seg+seg/2,p=pol(262,mid),t=S('text',{x:p[0].toFixed(1),y:(p[1]+3).toFixed(1),'text-anchor':p[0]<-12?'end':p[0]>12?'start':'middle',class:'agl'});
   t.textContent=a.label.toUpperCase();t.onclick=()=>go('agents',a.name);R.agWrap.append(t)})}
 ags.forEach((a,i)=>{const c=R.segs[i];if(!c)return;const st=agState(a);
  c.setAttribute('stroke',st==='waiting'?HC.am:HC.cy);
  c.setAttribute('stroke-opacity',st==='running'?1:st==='waiting'?.95:st==='watching'?.5:.16);
  c.style.filter=st==='running'?'drop-shadow(0 0 6px '+HC.cy+')':st==='waiting'?'drop-shadow(0 0 6px '+HC.am+')':''});
 const now=(H&&H.t&&H.t.now)||{},mem=now.mem,disk=now.disk;
 const vals={cpu:now.cpu,ram:mem?mem.pct:null,temp:now.temp==null?null:clamp((now.temp-30)/70*100,0,100),disk:disk?disk.pct:null};
 const txt={cpu:'CPU '+(now.cpu==null?'–':Math.round(now.cpu)+'%'),ram:'RAM '+(mem?num1(mem.used_gb)+'/'+num1(mem.total_gb)+'G':'–'),
  temp:'HŐ '+(now.temp==null?'–':Math.round(now.temp)+'°C'),disk:'LEMEZ '+(disk&&disk.pct!=null?Math.round(disk.pct)+'%':'–')};
 for(const [k] of GAUGES){const raw=k==='temp'?now.temp:vals[k],col=lvlColor(k==='temp'?'temp':'p',raw),v=vals[k]==null?0:clamp(vals[k],0,100);
  R.gv[k].setAttribute('stroke-dasharray',v.toFixed(1)+' '+(100-v).toFixed(1));R.gv[k].setAttribute('stroke',col);R.gl[k].textContent=txt[k];R.gl[k].setAttribute('fill',col)}
 const s=D.state||{},b=s.banner;
 R.state.textContent=(s.online===false?'OFFLINE':s.online?'ONLINE':'—')+' · '+(D.pending?'JÓVÁHAGYÁS VÁR':s.busy?'DOLGOZIK':'KÉSZENLÉT');
 R.state.setAttribute('fill',D.pending||(b&&b.level==='warn')?HC.am:b&&b.level==='critical'?HC.rd:HC.gr);
 R.ver.textContent='v'+(s.version||'')+' · HUD';tickClock()}
function tickClock(){const R=hudR;if(!R||!D)return;const d=new Date();
 R.clock.textContent=String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0')+':'+String(d.getSeconds()).padStart(2,'0');
 R.date.textContent=(D.date_label||'').toUpperCase()}

/* --- csempék --- */
function tSys(){const t=H&&H.t,now=t&&t.now;if(!now)return [h('div',{class:'hempty'},hudErr?'A mérőszámok nem olvashatók.':'Mérőszámok betöltése…')];
 const mem=now.mem,disk=now.disk,se=t.series;
 const free=mem?mem.total_gb-mem.used_gb:null;
 return [h('div',{class:'hud-quad'},
   ring(now.cpu,lvlColor('p',now.cpu),now.cpu==null?'–':String(Math.round(now.cpu)),'CPU','%'),
   ring(now.temp==null?null:clamp((now.temp-30)/70*100,0,100),lvlColor('temp',now.temp),now.temp==null?'–':String(Math.round(now.temp)),'Hőfok','°C'),
   ring(mem?mem.pct:null,mem&&free<1?HC.rd:mem&&free<2?HC.am:HC.cy,mem?num1(free):'–','Szabad RAM','GB'),
   ring(disk?disk.pct:null,lvlColor('p',disk&&disk.pct),disk&&disk.pct!=null?String(Math.round(disk.pct)):'–','Lemez','%')),
  h('div',{class:'hud-sl'},h('span',{},'CPU-terhelés'),h('b',{},num1(now.load)+' / '+now.cores+' mag')),spark(se.cpu,0,100,HC.cy),
  h('div',{class:'hud-sl'},h('span',{},'CPU-hőmérséklet'),h('b',{},now.temp==null?'–':Math.round(now.temp)+' °C')),spark(se.temp,30,100,now.temp>=85?HC.am:HC.cy),
  h('div',{class:'hud-sl'},h('span',{},'Memória'),h('b',{},mem?num1(mem.used_gb)+' / '+num1(mem.total_gb)+' GB':'–')),spark(se.ram,0,100,HC.cy),
  h('div',{class:'hud-foot'},'Gép működik: '+upt(now.uptime_s)+(disk?' · lemez szabad: '+num1(disk.free_gb)+' GB':''))]}
function upt(s){if(s==null)return '–';const d=Math.floor(s/86400),hh=Math.floor(s%86400/3600),m=Math.floor(s%3600/60);return (d?d+' nap ':'')+hh+' ó '+m+' p'}
function tAgents(){const st=D.state||{};
 return D.agents.map(a=>{const s=agState(a),p=(a.processes||[]).find(x=>x.state==='running')||(a.processes||[])[0];
  return h('button',{class:'hag',onclick:()=>go('agents',a.name),title:a.description},avatar(a.name,a.label,28),
   h('span',{class:'bd'},h('div',{class:'n'},a.label),h('div',{class:'d'},p?p.title+(p.detail?' – '+p.detail:''):a.detail)),
   h('span',{class:'hst '+s},AGS[s]))})}
function tVitals(){const a=H&&H.a;if(!a)return [h('div',{class:'hempty'},'Betöltés…')];
 const kv=(l,v,c)=>h('div',{class:'hkv'},h('div',{class:'v'+(c?' '+c:'')},v),h('div',{class:'l'},l));
 return [h('div',{class:'hud-kv'},
  kv('Eszközhívás / óra',String(a.tools_1h)),kv('Eszközhívás / 24 ó',String(a.tools_24h)),
  kv('Jóváhagyva / elutas. (24 ó)',a.approved_24h+' / '+a.denied_24h),kv('Napló-bejegyzés',String(a.audit_total)),
  kv('Napló hash-lánca',a.chain_ok==null?'–':a.chain_ok?'ÉRVÉNYES':'SÉRÜLT #'+a.chain_bad,a.chain_ok==null?'':a.chain_ok?'ok':'bad'),
  kv('Adatbázis',a.db_kb==null?'–':a.db_kb>=1024?num1(a.db_kb/1024)+' MB':a.db_kb+' KB'),
  kv('Ügynökök / eszközök',a.agents_total+' / '+a.tools_total),
  kv('Mentések',a.backups+' db'+(a.last_backup?' · '+a.last_backup.slice(5,16).replace('T',' '):'')),
  kv('Kérés (24 ó) · hiba',a.perf?a.perf.n+' · '+a.perf.errors:'–'),
  kv('Válaszidő: szabály / modell (medián)',a.perf&&a.perf.n?msf(a.perf.rule_ms)+' / '+(a.perf.model_ms?msf(a.perf.model_ms)+(a.perf.tps?' · '+a.perf.tps+' tok/s':''):'–'):'–'))]}
function msf(ms){return ms<1000?ms+' ms':(ms/1000).toFixed(1)+' s'}
function tAgenda(){const c=D.counts;
 const open=D.items.filter(i=>['overdue','today','upcoming','open'].includes(i.bucket));
 const rows=open.slice(0,9);
 const mini=(l,n,cls)=>h('div',{class:'hmn '+(cls||'')},h('b',{},String(n)),h('span',{},l));
 return [h('div',{class:'hud-mini'},mini('Lejárt',c.overdue,c.overdue?'late':''),mini('Ma',c.today,'today'),mini('Közelgő',c.upcoming),mini('Jegyzet',c.notes)),
  h('div',{class:'hwk'},D.week.map(w=>h('div',{class:'hwd'+(w.today?' today':''),title:w.date},w.dow,h('b',{},String(w.day)),w.n&&!w.today?h('i'):null))),
  rows.length?h('div',{},rows.map(i=>{const late=i.bucket==='overdue',lead=i.type==='task'?h('button',{class:'hck',title:'Kész jelölése','aria-label':'Kész jelölése',onclick:()=>say('feladat '+i.id+' kész',{quiet:true})},ico('check',12)):h('span',{class:'hk'});
   return h('div',{class:'hrow'+(late?' late':'')},h('span',{class:'tm'},fmtItem(i)||'–'),h('div',{class:'bd'},h('div',{class:'t'},i.title),h('div',{class:'m'},(late?'lejárt · ':'')+TYPE[i.type]+(i.agent?' · '+i.agent:''))),lead)})):h('div',{class:'hempty'},'Nincs közelgő tétel.'),
  open.length>rows.length?h('div',{class:'hud-foot'},'+ még '+(open.length-rows.length)+' tétel a Teendők nézetben'):null,
  h('div',{class:'hud-qa'},h('button',{class:'hud-btn',onclick:()=>say('napi lista',{hud:true})},'Napi lista'),h('button',{class:'hud-btn',onclick:()=>say('heti terv',{hud:true})},'Heti terv'),h('button',{class:'hud-btn',onclick:()=>go('tasks')},'Összes'))]}
function tNotes(){const n=D.notes.slice(0,4);
 return n.length?n.map(x=>h('div',{class:'hrow'},h('span',{class:'tm'},(x.created||'').slice(5,10).replace('-','. ')+'.'),h('div',{class:'bd'},h('div',{class:'t'},x.text.length>110?x.text.slice(0,108)+'…':x.text)))):[h('div',{class:'hempty'},'Még nincs jegyzet.')]}
function tNews(){const t=(D.news&&D.news.top)||[];
 if(!t.length)return [h('div',{class:'hempty'},'Még nincs betöltött hír.'),h('button',{class:'hud-btn',onclick:()=>say('frissítsd a híreket',{hud:true})},'Hírek frissítése')];
 return t.slice(0,6).map((r,i)=>h('div',{class:'hrow'},h('span',{class:'hrank'},String(i+1)),h('div',{class:'bd'},h('div',{class:'t'},newsLink(r,'tt')),h('div',{class:'m'},newsMeta(r)))))}

/* --- admin vezérlőpult --- */
function adminButtons(){const s=D.state||{},fol=D.news&&D.news.status&&D.news.status.following;
 const B=(t,fn,cls,sub)=>h('button',{class:'hud-btn '+(cls||''),onclick:fn},h('span',{},t,sub?h('small',{},sub):null));
 const q=(t,cmd,cls,sub)=>B(t,()=>say(cmd,{hud:true}),cls,sub);
 return [B('■ Vészleállítás',()=>stopNow(),'crit','azonnal, jóváhagyás nélkül'),
  q('Rendszerellenőrzés','ellenőrizd a rendszert'),q('Mentés most','mentés most',null,'konzisztens másolat'),q('Napló-ellenőrzés','/audit',null,'hash-lánc'),
  q('Rendszerállapot','rendszerállapot'),q('Hálózat','van internet?'),
  q('Hírek frissítése','frissítsd a híreket','warn','jóváhagyással'),
  fol?q('Hírkövetés le','állítsd le a hírkövetést',null,'most: követ'):q('Hírkövetés be','kövesd a híreket 15 percenként','warn','jóváhagyással'),
  q(s.short?'Rövid mód: be':'Rövid mód: ki',s.short?'normál mód':'röviden',s.short?'on':''),
  q('Napi lista','napi lista'),q('Heti terv','heti terv'),q('Fejlesztési igények','fejlesztési igények'),
  q('Új ügynök','hozz létre egy új ügynököt',null,'varázsló, jóváhagyással'),q('Súgó','/sugo'),
  B('Ügynökök nézet',()=>go('agents')),B('Jelentések',()=>go('reports'))]}
const FOLD=t=>String(t||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
function catFilter(){const q=FOLD(hudQ).split(/\s+/).filter(Boolean),box=$('hud-cat');if(!box)return;let shown=0;
 box.querySelectorAll('button').forEach(b=>{const ok=q.every(w=>b.dataset.q.indexOf(w)>=0);b.style.display=ok?'':'none';if(ok)shown++});
 box.querySelectorAll('h5').forEach(g=>{let n=g.nextElementSibling,any=false;while(n&&n.tagName==='BUTTON'){if(n.style.display!=='none')any=true;n=n.nextElementSibling}g.style.display=any?'':'none'});
 const e=$('hud-cat-empty');if(e)e.style.display=shown?'none':''}
function catList(a){const all=hudAg==='*',list=all?D.agents:[a],out=[];
 list.forEach(x=>{const c=x.catalog||[];if(!c.length&&!all){(x.profile.examples||[]).forEach(e=>out.push(h('button',{type:'button','data-q':FOLD(e),onclick:()=>hudFill(e)},h('b',{},h('span',{},e)))));return}
  let g=null;c.forEach(e=>{const key=x.label+'|'+e.group;if(key!==g){g=key;out.push(h('h5',{},(all?x.label+' · ':'')+e.group))}
   out.push(h('button',{type:'button',title:e.ex,'data-q':FOLD([x.name,x.label,e.group,e.cmd,e.ex,e.desc].join(' ')),onclick:()=>hudFill(e.ex)},
    h('b',{},h('span',{},e.cmd),h('span',{class:'hrisk '+e.risk,style:'flex:none'},RISK[e.risk]||e.risk)),h('small',{},e.desc)))})});
 return out}
function tAdmin(){const all=hudAg==='*',a=all?D.agents[0]:(D.agents.find(x=>x.name===hudAg)||D.agents[0]);
 const seen={},tools=all?[].concat(...D.agents.map(x=>x.tools||[])).filter(t=>seen[t.name]?false:(seen[t.name]=1)):(a.tools||[]),
  total=D.agents.reduce((n,x)=>n+(x.catalog||[]).length,0);
 const inp=h('input',{class:'hud-q',type:'search',placeholder:'Keresés a parancsok között… (pl. emlékeztető, hír, törlés)','aria-label':'Keresés a parancstárban',autocomplete:'off',value:hudQ,oninput:e=>{hudQ=e.target.value;catFilter()}});
 const node=[h('div',{class:'hud-auth'},'ADMIN · teljes irányítás',h('span',{},'minden ügynök és eszköz elérhető innen; a törlés és a külső hívás ettől még mindig Igen/Nem jóváhagyásra vár – ez a biztonsági kapu, nem korlát.')),
  h('div',{class:'hud-ctl'},adminButtons()),
  h('div',{class:'hud-lib'},
   h('div',{},h('div',{class:'hp-h'},h('i'),h('span',{},'Parancstár'),h('em',{},total+' parancs')),
    h('div',{class:'hud-chips'},[h('button',{class:all?'on':'',onclick:()=>{hudAg='*';hudSig['hp-adm']=null;hudUpdate()}},'Mind')].concat(D.agents.map(x=>h('button',{class:(!all&&x.name===a.name)?'on':'',onclick:()=>{hudAg=x.name;hudSig['hp-adm']=null;hudUpdate()}},x.label)))),
    inp,h('div',{class:'hud-cat',id:'hud-cat'},catList(a)),h('div',{class:'hempty',id:'hud-cat-empty',style:'display:none'},'Nincs találat.'),
    h('div',{class:'hud-foot'},'Kattintásra a parancs a konzol mezőbe kerül; te küldöd el. A színes jelzés a kapu szintje: a TÖRLÉS és a KÜLSŐ mindig jóváhagyást kér.')),
   h('div',{},h('div',{class:'hp-h'},h('i'),h('span',{},(all?'Összes':a.label)+' eszköz'),h('em',{},tools.length+' db')),
    h('div',{class:'hud-tl',tabindex:'0',role:'region','aria-label':'Eszközök listája'},tools.map(t=>h('div',{class:t.available?'':'off',title:t.description},h('code',{},t.name),h('span',{class:'hrisk '+t.risk},RISK[t.risk]||t.risk)))),
    h('div',{class:'hud-foot'},all?'Egy ügynök eszközei: válaszd ki fent. Részletek: ':'Az eszközök leírása és példái az ügynök részletező oldalán: ',h('a',{href:'#/agents/'+(all?'':a.name),style:'color:var(--hc)'},all?'Ügynökök nézet':a.label))))];
 setTimeout(catFilter,0);return node}
function hudFill(t){const i=$('hud-in');if(!i)return;i.value=t;i.focus();i.setSelectionRange(t.length,t.length)}

/* --- konzol + gyors felvétel --- */
function hudAdd(cls,text){const d=h('div',{class:'hmsg '+cls},text),lg=$('hud-log');lg.appendChild(d);while(lg.children.length>60)lg.firstChild.remove();lg.scrollTop=lg.scrollHeight;return d}
const QA={reminder:['Emlékeztető','mikor? pl. holnap 9-kor','mit? pl. hívjam fel Pétert',(w,t)=>'emlékeztess '+w+', hogy '+t,true],
 event:['Esemény','mikor? pl. hétfőn 14:00','mi? pl. fogorvos',(w,t)=>'vegyél fel a naptárba '+w+' '+t,true],
 note:['Jegyzet','','mit jegyezzek meg?',(w,t)=>'jegyezd meg, hogy '+t,false],
 task:['Feladat','','mi a teendő?',(w,t)=>'új feladat: '+t,false]};
function qaBuild(){const q=QA[qaKind],box=$('hud-qa');if(!box)return;
 const w=h('input',{id:'qa-w',placeholder:q[1],autocomplete:'off','aria-label':'Mikor'}),t=h('input',{id:'qa-t',placeholder:q[2],autocomplete:'off','aria-label':'Szöveg'});
 if(!q[4])w.style.display='none';
 const go1=()=>{const tv=t.value.trim(),wv=w.value.trim();if(!tv||(q[4]&&!wv)){toast(q[4]?'Add meg az időpontot és a szöveget.':'Írd be a szöveget.','warn');return}
  say(q[3](wv,tv),{hud:true});t.value='';w.value=''};
 t.onkeydown=w.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();go1()}};
 box.replaceChildren(h('div',{class:'seg'},Object.entries(QA).map(([k,v])=>h('button',{class:k===qaKind?'on':'',type:'button',onclick:()=>{qaKind=k;qaBuild()}},v[0]))),w,t,h('button',{class:'hud-btn',type:'button',onclick:go1},ico('plus',14),'Hozzáad'))}
function hudPend(){const p=$('hp-con');if(!p)return;p.classList.toggle('alert',!!(D&&D.pending));
 const old=$('hud-pend');if(old)old.remove();
 if(D&&D.pending&&!document.querySelector('#hud-log .btns')){const m=h('div',{class:'hmsg bot',id:'hud-pend'},'⚠ Jóváhagyásra váró művelet van. Engedélyezed?',
   h('div',{class:'btns'},h('button',{class:'hud-btn',onclick:()=>say('igen',{hud:true})},'Igen, jóváhagyom'),h('button',{class:'hud-btn warn',onclick:()=>say('nem',{hud:true})},'Nem')));
  $('hud-log').appendChild(m);$('hud-log').scrollTop=1e9}}

/* --- felépítés és frissítés --- */
let hudR=null;
function hudBuild(){const v=$('v-hud');hudR=buildReactor();
 const full=()=>{const el=document.documentElement;try{if(document.fullscreenElement)document.exitFullscreen();else el.requestFullscreen&&el.requestFullscreen()}catch(e){}};
 const con=hp('hp-con','Konzol','minden mondat az Alfrédhoz megy',
  h('div',{class:'hud-log',id:'hud-log'},h('div',{class:'hmsg sys'},'HUD kész. Írj parancsot, vagy használd a gombokat. A műveletek ugyanazon a kapun mennek át, mint a chatben.')),
  h('form',{class:'hud-in',id:'hud-cmd',onsubmit:e=>{e.preventDefault();const i=$('hud-in'),t=i.value;if(!t.trim())return;i.value='';say(t,{hud:true})}},
   h('input',{id:'hud-in',autocomplete:'off',placeholder:'Parancs vagy kérdés az Alfrédnak…',enterkeyhint:'send','aria-label':'Parancs'}),h('button',{class:'hud-btn',type:'submit',id:'hud-send'},ico('send',14),'Küld')),
  h('div',{class:'hud-qa',id:'hud-qa'}));
 v.replaceChildren(h('div',{class:'hudv'},
  h('div',{class:'hud-top'},h('div',{class:'hud-brand'},h('b',{},'ALFRÉD · HUD'),h('span',{id:'hud-sub'},'')),h('div',{class:'sp'}),
   h('span',{class:'hud-chip',id:'hud-net'},'—'),h('span',{class:'hud-chip',id:'hud-bn'},'—'),h('span',{class:'hud-chip ok'},h('i',{class:'ld'}),'ÉLŐ'),
   h('button',{class:'hud-btn',onclick:full,title:'Teljes képernyő'},'⛶ Teljes kép')),
  h('div',{class:'hud-grid'},
   h('div',{class:'hud-col'},hp('hp-sys','Rendszer','élő'),hp('hp-ag','Ügynökök','kattints a részletekért'),hp('hp-vit','Alfréd életjelek','24 óra')),
   h('div',{class:'hud-col mid'},h('div',{class:'hp',style:'padding:8px'},hudR.svg),con),
   h('div',{class:'hud-col'},hp('hp-agenda','Határidőnapló',''),hp('hp-notes','Jegyzetek',''),hp('hp-news','Hírek · Sherlock',''))),
  h('div',{class:'hud-adm'},hp('hp-adm','Admin vezérlőpult','teljes ökoszisztéma'))));
 qaBuild();hudBuilt=true}
function hudUpdate(){if(!hudBuilt||!D)return;
 const s=D.state||{},b=s.banner;
 $('hud-sub').textContent=D.greeting+(D.name?', '+D.name:'')+' · '+D.date_label;
 const net=$('hud-net');net.textContent=s.online===false?'OFFLINE':s.online?'ONLINE':'HÁLÓZAT ?';net.className='hud-chip '+(s.online===false?'warn':s.online?'ok':'');
 const bn=$('hud-bn');bn.textContent='BANNER · '+(!b?'—':b.level==='ok'?'RENDBEN':b.level==='warn'?'FIGYELEM':'KRITIKUS');bn.className='hud-chip '+(!b?'':b.level==='ok'?'ok':b.level==='warn'?'warn':'crit');
 updReactor();
 upd('hp-sys',JSON.stringify([H&&H.t,hudErr]),tSys);
 upd('hp-ag',D.agents.map(a=>a.name+agState(a)+((a.processes||[]).map(p=>p.title+p.detail).join())+a.detail).join('|'),tAgents);
 upd('hp-vit',JSON.stringify(H&&H.a),tVitals);
 upd('hp-agenda',JSON.stringify([D.counts,D.week,D.items.slice(0,12),(D.now||'').slice(0,16)]),tAgenda);
 upd('hp-notes',JSON.stringify(D.notes.slice(0,4)),tNotes);
 upd('hp-news',JSON.stringify(((D.news&&D.news.top)||[]).slice(0,6).map(r=>[r.title,r.ago,r.coverage])),tNews);
 upd('hp-adm',[hudAg,D.agents.reduce((n,a)=>n+(a.catalog||[]).length,0),!!(D.news&&D.news.status&&D.news.status.following),!!s.short,D.agents.map(a=>a.name+a.tools.length).join()].join('|'),tAdmin);
 hudPend()}
function renderHud(){if(!D)return;if(!hudBuilt)hudBuild();hudUpdate()}
async function hudPoll(){if(view!=='hud'||document.hidden)return;
 try{const r=await fetch('/api/hud');if(!r.ok)throw new Error(r.status);H=await r.json();hudErr=false}catch(e){hudErr=true}
 if(view==='hud')hudUpdate()}
setInterval(hudPoll,2500);
setInterval(()=>{if(view==='hud'&&!document.hidden)tickClock()},1000);
'''
