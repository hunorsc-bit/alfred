"""Univerzum 3D (ex Agy nézet, A32) – a felület része: Canvas2D, saját 3D-vetítés, külső könyvtár és internet nélkül.

Elrendezés: bal felül márkanév + fps, üdvözlés, összefoglaló, „Következik”; középen fekete lyuk akkréciós koronggal és
csillagmezővel (minden pont egy VALÓS elem, csoportonként); felül „Kezdőlap” és „Elemek” tabletta; alul vezérlő-tabletta
(− + ↺ ⏸ ⛶). Csoportra kattintva odarepül a kamera, elemre kattintva az Elemek-panel megnyitja a részleteit.
A díszítés (por a korong körül, köd, üstökös-ívek) nem adat: halványabb, nem kattintható.
Minden adatból származó szöveg textContent-tel kerül ki (h() segéd), innerHTML nincs.
"""

UNI_CSS = r'''
/* ===== Univerzum 3D ===== */
body.uni-on .side,body.uni-on header,body.uni-on #navs,body.uni-on .topbar{visibility:hidden}
#v-universe{display:none}
body.uni-on #v-universe{display:block;position:fixed;inset:0;z-index:60;background:var(--uni-00);color:var(--uni-90);overflow:hidden;
 font-family:Inter,"Segoe UI",system-ui,-apple-system,sans-serif;-webkit-font-smoothing:antialiased;user-select:none;touch-action:none}
#u-cv{position:absolute;inset:0;width:100%;height:100%;display:block;cursor:grab}
#u-cv.drag{cursor:grabbing}
.u-brand{position:absolute;left:22px;top:20px;z-index:3;cursor:pointer;line-height:1.25}
.u-brand b{display:block;font-size:12.5px;font-weight:600;color:var(--uni-93)}
.u-brand small{font-size:10.5px;color:var(--uni-48)}
.u-brand:hover b::before{content:"← ";color:var(--uni-59)}
.u-greet{position:absolute;left:34px;top:66px;width:300px;z-index:3;transition:opacity .45s}
.u-greet h1{font-size:23px;font-weight:500;letter-spacing:-.2px;margin:0 0 6px;color:var(--uni-97)}
.u-greet .since{font-size:10.5px;color:var(--uni-47);margin-bottom:18px}
.u-greet p{font-size:12.6px;line-height:1.62;color:var(--uni-80);margin:0 0 18px}
.u-greet h6{font-size:9.5px;letter-spacing:.9px;font-weight:600;color:var(--uni-53);margin:0 0 9px;text-transform:uppercase}
.u-cu{display:grid;grid-template-columns:auto 1fr;gap:4px 10px;font-size:11.5px;margin-bottom:18px;line-height:1.45}
.u-cu .d{color:var(--uni-due)}.u-cu .d.late{color:var(--uni-late)}.u-cu .t{color:var(--uni-78);cursor:pointer}.u-cu .t:hover{color:var(--uni-99)}
.u-links{font-size:11.5px;line-height:1.9}
.u-links a{color:var(--uni-link);text-decoration:none;cursor:pointer;margin-right:14px}.u-links a:hover{color:var(--uni-link-hi)}
.u-pill{position:absolute;z-index:4;background:var(--uni-14-a72);border:1px solid var(--white-a06);color:var(--uni-83);
 font-size:11.5px;border-radius:999px;padding:7px 13px;cursor:pointer;backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px)}
.u-pill:hover{background:var(--uni-x-3c3c3c-a85);color:var(--uni-99)}
.u-home{left:50%;top:26px;transform:translateX(-50%)}
.u-pages{right:22px;top:26px}
.u-back{left:22px;top:26px;display:none}
body.u-zoom .u-back{display:block}body.u-zoom .u-brand,body.u-zoom .u-greet{opacity:0;pointer-events:none}
.u-ctl{position:absolute;left:50%;bottom:24px;transform:translateX(-50%);z-index:4;display:flex;gap:2px;padding:5px 8px;
 background:var(--uni-x-1e1e1e-a72);border:1px solid var(--white-a06);border-radius:999px;backdrop-filter:blur(8px)}
.u-ctl button{width:30px;height:30px;border-radius:50%;color:var(--uni-60);display:grid;place-items:center;font-size:13px}
.u-ctl button:hover{color:var(--uni-99);background:var(--white-a07)}.u-ctl button.on{color:var(--uni-99)}
.u-tip{position:absolute;z-index:5;pointer-events:none;background:var(--uni-10-a86);border:1px solid var(--white-a07);
 color:var(--uni-92);font-size:11px;padding:5px 9px;border-radius:7px;white-space:nowrap;max-width:320px;overflow:hidden;text-overflow:ellipsis;display:none}
.u-panel{position:absolute;right:16px;top:62px;bottom:16px;width:360px;z-index:6;background:var(--uni-x-111111-a94);
 border:1px solid var(--white-a08);border-radius:14px;display:none;flex-direction:column;overflow:hidden;user-select:text}
.u-panel.on{display:flex}
.u-ph{display:flex;align-items:center;justify-content:space-between;padding:16px 16px 10px;font-size:12.5px;font-weight:600;color:var(--uni-92)}
.u-x{width:26px;height:26px;border-radius:50%;background:var(--white-a06);color:var(--uni-66);display:grid;place-items:center;font-size:13px}
.u-x:hover{color:var(--uni-99);background:var(--white-a12)}
.u-search{margin:0 16px 10px;display:flex;align-items:center;gap:8px;background:var(--uni-10);border:1px solid var(--white-a08);
 border-radius:9px;padding:9px 11px;color:var(--uni-52);font-size:12px}
.u-search input{flex:1;background:none;border:0;outline:0;color:var(--uni-92);font-size:12px;min-width:0}
.u-sel{margin:0 16px 12px;background:var(--uni-10);border:1px solid var(--white-a08);border-radius:9px;padding:9px 11px;color:var(--uni-85);font-size:12px;width:calc(100% - 32px)}
.u-pb{padding:4px 16px 18px;overflow:auto;flex:1;font-size:12.4px;line-height:1.62;color:var(--uni-80)}
.u-kind{display:inline-block;font-size:9px;letter-spacing:.9px;font-weight:600;text-transform:uppercase;background:var(--uni-14);color:var(--uni-72);
 border-radius:6px;padding:4px 8px;margin:6px 0 10px}
.u-pb h2{font-size:18px;font-weight:600;color:var(--uni-95);margin:0 0 4px;line-height:1.3}
.u-pb .upd{font-size:10.5px;color:var(--uni-47);margin-bottom:10px}
.u-open{display:inline-block;font-size:11px;background:var(--uni-13);border:1px solid var(--white-a08);color:var(--uni-85);border-radius:7px;
 padding:5px 10px;margin-bottom:12px;cursor:pointer}.u-open:hover{color:var(--uni-99)}
.u-pb .meta{color:var(--uni-59);font-size:11.5px;margin-bottom:10px}
.u-pb .body{white-space:pre-wrap;border-top:1px solid var(--white-a06);padding-top:12px}
.u-res{list-style:none;margin:0;padding:0}.u-res li{padding:7px 2px;border-bottom:1px solid var(--white-a05);cursor:pointer;color:var(--uni-85)}
.u-res li small{display:block;color:var(--uni-46);font-size:10px}.u-res li:hover{color:var(--uni-99)}
.u-hp{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:min(780px,94vw);max-height:84vh;z-index:7;
 background:var(--uni-x-141414-a95);border:1px solid var(--white-a08);border-radius:16px;display:none;flex-direction:column;overflow:hidden;user-select:text}
.u-hp.on{display:flex}
.u-hp .u-ph h3{margin:0;font-size:16px;font-weight:600;display:flex;align-items:center;gap:9px}
.u-hp .chip{font-size:9.5px;font-weight:500;color:var(--uni-59);background:var(--uni-14);border-radius:6px;padding:3px 7px}
.u-hb{overflow:auto;padding:0 16px 16px}
.u-cards{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:10px}
.u-card{background:var(--uni-09);border:1px solid var(--white-a06);border-left:2px solid var(--c);border-radius:10px;padding:11px 12px 9px;position:relative;min-height:88px}
.u-card .n{font-size:22px;font-weight:500;color:var(--uni-94)}.u-card .l{font-size:10.5px;color:var(--uni-80)}.u-card .s{font-size:9.5px;color:var(--uni-46)}
.u-card .tag{position:absolute;right:9px;top:10px;font-size:8.5px;color:var(--c);background:color-mix(in srgb,var(--c) 18%,transparent);border-radius:5px;padding:2px 6px}
.u-spark{display:flex;align-items:flex-end;gap:2px;height:22px;margin-top:6px}.u-spark i{flex:1;background:var(--c);border-radius:1px;min-height:1px;opacity:.9}
.u-row3{display:grid;grid-template-columns:1.1fr 1fr 1fr;gap:10px;margin-bottom:10px}
.u-box{background:var(--uni-09);border:1px solid var(--white-a06);border-radius:10px;padding:11px 12px}
.u-box h4{margin:0;font-size:11.5px;font-weight:600;color:var(--uni-92);display:flex;align-items:center;gap:6px}
.u-box h4::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--c)}
.u-box .sub{font-size:9.5px;color:var(--uni-46);margin:2px 0 10px}
.u-bars{display:flex;align-items:flex-end;gap:2px;height:96px;border-bottom:1px solid var(--uni-16)}.u-bars i{flex:1;background:var(--uni-violet);border-radius:1px;min-height:0}
.u-ax{display:flex;justify-content:space-between;font-size:8.5px;color:var(--uni-39);margin-top:3px}
.u-hb .u-list div{display:flex;justify-content:space-between;font-size:10.5px;color:var(--uni-82);margin-top:7px;cursor:pointer}
.u-hb .u-list div:hover{color:var(--uni-99)}
.u-hb .u-list b{display:block;height:3px;border-radius:2px;background:var(--c);margin-top:3px}
.u-row2{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.u-row2 h5{font-size:9px;letter-spacing:.9px;color:var(--uni-53);margin:2px 0 8px;font-weight:600}
.u-row2 .it{font-size:11px;color:var(--uni-87);padding:6px 0;border-bottom:1px solid var(--white-a04);cursor:pointer}
.u-row2 .it small{display:block;color:var(--uni-44);font-size:9.5px}
.u-empty{position:absolute;left:50%;top:62%;transform:translateX(-50%);z-index:3;color:var(--uni-59);font-size:12.5px;text-align:center;max-width:340px}
@media (max-width:760px){
 .u-greet{left:16px;right:16px;top:56px;width:auto;max-height:34vh;overflow:auto;background:linear-gradient(#000c,#0000)}
 .u-greet h1{font-size:19px}.u-greet p{font-size:12px;margin-bottom:10px}
 .u-home{top:auto;bottom:74px}.u-pages{top:16px;right:12px}.u-brand{left:16px;top:16px}
 .u-panel{left:0;right:0;bottom:0;top:auto;height:72vh;width:auto;border-radius:16px 16px 0 0}
 .u-hp{width:100vw;height:100dvh;max-height:none;border-radius:0}
 .u-cards{grid-template-columns:repeat(2,1fr)}.u-row3,.u-row2{grid-template-columns:1fr}
 .u-ctl{bottom:calc(14px + env(safe-area-inset-bottom))}}
'''

UNI_JS = r'''
/* ===== Univerzum 3D (ex Agy, A32) ===== */
function uRC(el,...k){el.replaceChildren(...k.flat().filter(x=>x!=null&&x!==false))}
const U={data:null,at:0,yaw:.4,pitch:-.36,dist:1150,tgt:[0,0,0],want:{yaw:null,pitch:-.36,dist:1150,tgt:[0,0,0]},auto:true,paused:false,
 nodes:[],dust:[],groups:[],links:[],adj:[],sel:-1,hov:-1,zoomG:null,fps:60,fpsT:0,fpsN:0,raf:0,last:0,back:'home',neb:null,spr:null,arcs:[]};
VIEWS.push(['universe',EX.lang==='en'?'Universe':'Univerzum','universe']);
(()=>{const s=document.createElement('section');s.className='view';s.id='v-universe';document.body.appendChild(s);
 IC.universe=['M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z','M2 12c3-2 7-3 10-3s7 1 10 3c-3 2-7 3-10 3S5 14 2 12z','M5 5h.01','M19 6h.01','M18 19h.01','M6 18h.01'];
 const b=h('button',{class:'nb nsec',id:'nb-universe','aria-label':'Univerzum',onclick:()=>go('universe')},ico('universe',21),h('span',{class:'tip'},'Univerzum'));
 $('navs').insertBefore(b,$('nb-more'))})();
RENDER.universe=()=>{if(document.body.classList.contains('uni-on')&&$('u-cv')&&U.data&&!U.data.err&&Date.now()-U.at<60000)return;uOpen()};   /* W8: nincs 4 mp-enkénti újraépítés */
U.saver=false;try{if(matchMedia('(prefers-reduced-motion: reduce)').matches){U.saver=true;U.auto=false}}catch(e){}
try{navigator.getBattery&&navigator.getBattery().then(b=>{const f=()=>{U.saver=!b.charging||U.saver===2;};f();b.addEventListener('chargingchange',f)})}catch(e){}
const _uGo=go;go=function(v,sub){if(view!=='universe'&&v==='universe')U.back=view;_uGo(v,sub);document.body.classList.toggle('uni-on',v==='universe');if(v!=='universe')uStop()};
function uRand(seed){let s=seed>>>0||1;return()=>{s^=s<<13;s^=s>>>17;s^=s<<5;return((s>>>0)%100000)/100000}}
function uHash(str){let x=2166136261;for(let i=0;i<str.length;i++){x^=str.charCodeAt(i);x=Math.imul(x,16777619)}return x>>>0}
function uGauss(r){let u=0,v=0;while(!u)u=r();while(!v)v=r();return Math.sqrt(-2*Math.log(u))*Math.cos(2*Math.PI*v)}
/* ILLUSZTRÁCIÓ: Univerzum-vászon (csillagok, fekete lyuk) */
function uSprite(){const c=document.createElement('canvas');c.width=c.height=32;const g=c.getContext('2d'),gr=g.createRadialGradient(16,16,0,16,16,16);
 gr.addColorStop(0,'rgba(255,255,255,1)');gr.addColorStop(.18,'rgba(255,250,240,.85)');gr.addColorStop(.45,'rgba(255,240,220,.18)');gr.addColorStop(1,'rgba(255,240,220,0)');
 g.fillStyle=gr;g.fillRect(0,0,32,32);return c}
function uNebula(w,hh){const c=document.createElement('canvas');c.width=Math.ceil(w/2);c.height=Math.ceil(hh/2);const g=c.getContext('2d'),r=uRand(7);
 g.fillStyle='#000';g.fillRect(0,0,c.width,c.height);
 for(let i=0;i<70;i++){const x=r()*c.width,y=r()*c.height,rad=(.08+r()*.3)*Math.max(c.width,c.height),gr=g.createRadialGradient(x,y,0,x,y,rad);
  const a=.008+r()*.022;gr.addColorStop(0,'rgba(140,140,146,'+a+')');gr.addColorStop(1,'rgba(140,140,146,0)');g.fillStyle=gr;g.fillRect(0,0,c.width,c.height)}
 const id=g.getImageData(0,0,c.width,c.height),d=id.data;for(let i=0;i<d.length;i+=4){const n=(r()-.5)*4;d[i]+=n;d[i+1]+=n;d[i+2]+=n}g.putImageData(id,0,0);
 for(let i=0;i<420;i++){g.fillStyle='rgba(255,255,255,'+(.05+r()*.3)+')';g.fillRect(r()*c.width,r()*c.height,r()<.9?.6:1.1,r()<.9?.6:1.1)}
 return c}
function uLayout(){const D=U.data,ORDER=['tasks','events','notes','docs','memory','outputs','clients','invoices','news','world','talks','skills','agents'];
 const gs=D.groups.slice().sort((a,b)=>ORDER.indexOf(a.id)-ORDER.indexOf(b.id)),n=gs.length,tot=gs.reduce((a,g)=>a+g.n,0)||1;
 /* minden csoport a fekete lyuk körüli gömbhéj egy szelete; a szelet szélessége a csoport méretével arányos (min. 1/14) */
 const share=gs.map(g=>Math.max(1/14,Math.sqrt(g.n/tot))),ss=share.reduce((a,b)=>a+b,0);let acc=.2;
 U.groups=gs.map((g,i)=>{const w=share[i]/ss*Math.PI*2,th=acc+w/2;acc+=w;const el=((i%3)-1)*.32,R=255;
  return Object.assign({},g,{th,w,el,p:[Math.cos(th)*Math.cos(el)*R,Math.sin(el)*R*.8,Math.sin(th)*Math.cos(el)*R]})});
 const gi={};U.groups.forEach(g=>gi[g.id]=g);
 U.nodes=D.nodes.map(nd=>{const g=gi[nd.g],rr=uRand(uHash(nd.ref));const th=g.th+uGauss(rr)*g.w*.3,el=g.el+uGauss(rr)*.32;
  const rad=125+Math.pow(rr(),.65)*330+uGauss(rr)*18;
  return Object.assign({},nd,{p:[Math.cos(th)*Math.cos(el)*rad,Math.sin(el)*rad*.8,Math.sin(th)*Math.cos(el)*rad],deg:0})});
 U.links=D.links;U.adj=U.nodes.map(()=>[]);for(const [a,b] of U.links){U.adj[a].push(b);U.adj[b].push(a);U.nodes[a].deg++;U.nodes[b].deg++}
 U.dust=[];const R=uRand(99);for(let i=0;i<2600;i++){const rad=62+Math.pow(R(),1.4)*300,ang=R()*Math.PI*2;U.dust.push({r:rad,a:ang,y:uGauss(R)*(4+rad*.06),s:.25+R()*.6,b:.3+R()*.6})}
 for(let i=0;i<2400;i++){const v=[uGauss(R),uGauss(R)*.75,uGauss(R)],l=Math.hypot(...v)||1,rad=150+Math.pow(R(),.8)*650;U.dust.push({free:[v[0]/l*rad,v[1]/l*rad,v[2]/l*rad],b:.15+R()*.45,s:.3+R()*.6})}
 U.arcs=[0,1,2,3,4,5].map(i=>({r:.56+i*.055+(i%2)*.03,a:R()*6.28,len:.5+R()*.9,sp:(.012+R()*.02)*(i%2?1:-1),w:.6+R()*.5}))}
function uProj(p){const cy=Math.cos(U.yaw),sy=Math.sin(U.yaw),cp=Math.cos(U.pitch),sp=Math.sin(U.pitch);
 let x=p[0]-U.tgt[0],y=p[1]-U.tgt[1],z=p[2]-U.tgt[2];let x1=x*cy-z*sy,z1=x*sy+z*cy;let y1=y*cp-z1*sp,z2=y*sp+z1*cp;const zz=z2+U.dist;
 if(zz<40)return null;const f=U.F/zz;return [U.cx+x1*f,U.cy+y1*f,zz,f]}
async function uLoad(){try{U.data=await xapi('/api/universe');U.at=Date.now();uLayout();uDom()}catch(e){U.data={err:e.message}}}
function uOpen(){const v=$('v-universe');if(!v.firstChild)uBuild(v);document.body.classList.add('uni-on');
 if(!U.data||Date.now()-U.at>60000)uLoad().then(()=>uStart());else uStart()}
function uBuild(v){const cv=h('canvas',{id:'u-cv'});
 const brand=h('div',{class:'u-brand',title:'Vissza (Esc)',onclick:()=>go(U.back||'home')},h('b',{},'Alfréd'),h('small',{id:'u-sub'},''));
 const greet=h('div',{class:'u-greet',id:'u-greet'});
 const home=h('button',{class:'u-pill u-home',onclick:()=>uHome(true)},'Kezdőlap'),pages=h('button',{class:'u-pill u-pages',onclick:()=>uPages()},'Elemek');
 const back=h('button',{class:'u-pill u-back',id:'u-back',onclick:()=>uReset()},'←');
 const B=(t,l,f,id)=>h('button',{title:l,'aria-label':l,onclick:f,id:id||null},t);
 const ctl=h('div',{class:'u-ctl'},B('−','Távolítás',()=>uZoom(1.25)),B('+','Közelítés',()=>uZoom(.8)),B('↺','Alaphelyzet',()=>uReset()),
  B('⏸','Szünet',()=>{U.paused=!U.paused;$('u-pz').textContent=U.paused?'▶':'⏸';if(!U.paused)uStart()},'u-pz'),
  B('⛶','Teljes képernyő',()=>{if(document.fullscreenElement)document.exitFullscreen();else $('v-universe').requestFullscreen&&$('v-universe').requestFullscreen()}));
 v.append(cv,brand,greet,home,pages,back,ctl,h('div',{class:'u-tip',id:'u-tip'}),h('div',{class:'u-panel',id:'u-panel'}),h('div',{class:'u-hp',id:'u-hp'}),h('div',{class:'u-empty',id:'u-empty',hidden:true}));
 let drag=null,pinch=null;
 cv.addEventListener('pointerdown',e=>{drag={x:e.clientX,y:e.clientY,yaw:U.yaw,pitch:U.pitch,moved:false};cv.setPointerCapture(e.pointerId);cv.classList.add('drag');U.auto=false});
 cv.addEventListener('pointermove',e=>{if(drag){const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>4)drag.moved=true;
   U.yaw=drag.yaw-dx*.005;U.pitch=Math.max(-1.3,Math.min(1.1,drag.pitch-dy*.004));U.want.yaw=null;U.want.pitch=U.pitch;uKick()}else uHover(e.clientX,e.clientY)});
 cv.addEventListener('pointerup',e=>{cv.classList.remove('drag');const d=drag;drag=null;if(d&&!d.moved)uClick(e.clientX,e.clientY)});
 cv.addEventListener('wheel',e=>{e.preventDefault();uZoom(e.deltaY>0?1.12:.89)},{passive:false});
 cv.addEventListener('touchstart',e=>{if(e.touches.length===2){pinch={d:Math.hypot(e.touches[0].clientX-e.touches[1].clientX,e.touches[0].clientY-e.touches[1].clientY),dist:U.want.dist}}},{passive:true});
 cv.addEventListener('touchmove',e=>{if(pinch&&e.touches.length===2){const d=Math.hypot(e.touches[0].clientX-e.touches[1].clientX,e.touches[0].clientY-e.touches[1].clientY);
   U.want.dist=Math.max(260,Math.min(2600,pinch.dist*pinch.d/d));uKick()}},{passive:true});
 cv.addEventListener('touchend',()=>{pinch=null},{passive:true});
 document.addEventListener('keydown',e=>{if(view!=='universe')return;if(e.key==='Escape'){if($('u-hp').classList.contains('on'))uHome(false);else if($('u-panel').classList.contains('on'))uPanel(false);else if(U.zoomG)uReset();else go(U.back||'home')}
  else if(e.key==='/'&&!/^(INPUT|TEXTAREA)$/.test((document.activeElement||{}).tagName||'')){e.preventDefault();uPages()}});
 addEventListener('resize',()=>{if(view==='universe'){uSize();uKick()}});
 document.addEventListener('visibilitychange',()=>{if(!document.hidden&&view==='universe')uStart()})}
function uDom(){const D=U.data,g=$('u-greet');if(!D||D.err){uRC(g,h('h1',{},'Univerzum'),h('p',{},'Nem sikerült betölteni: '+(D&&D.err||'')));return}
 const G=D.greeting;const cu=h('div',{class:'u-cu'});for(const c of G.coming){cu.append(h('span',{class:'d'+(c.late?' late':'')},c.date),h('span',{class:'t',onclick:()=>uSelectRef(c.ref)},c.text))}
 uRC(g,h('h1',{},G.hello),h('div',{class:'since'},G.since||'Üdv az Univerzumban'),h('p',{},G.summary),
  G.coming.length?h('h6',{},'Következik'):null,G.coming.length?cu:null,
  h('div',{class:'u-links'},h('a',{onclick:()=>uHome(true)},G.updated_week+' elem frissült a héten →'),h('a',{onclick:()=>uHome(true)},G.new_week+' új →'),h('br'),
   h('a',{onclick:()=>uPages('')},G.notes+' jegyzet →')));
 const em=$('u-empty');em.hidden=!!D.nodes.length;em.textContent='Még üres az Univerzumod: amint felveszel teendőt, jegyzetet, ügyfelet vagy dokumentumot, itt csillagként jelenik meg.'}
function uSize(){const cv=$('u-cv'),dpr=Math.min(2,devicePixelRatio||1),w=cv.clientWidth,hh=cv.clientHeight;cv.width=w*dpr;cv.height=hh*dpr;
 U.ctx=cv.getContext('2d');U.ctx.setTransform(dpr,0,0,dpr,0,0);U.w=w;U.h=hh;const narrow=w<760;U.cx=narrow?w/2:w*.53;U.cy=narrow?hh*.56:hh*.5;U.F=Math.min(w,hh)*1.05;
 U.neb=uNebula(w,hh);U.spr=U.spr||uSprite()}
function uStart(){if(!$('u-cv'))return;uSize();if(!U.raf){U.last=performance.now();U.raf=requestAnimationFrame(uFrame)}}
function uStop(){if(U.raf)cancelAnimationFrame(U.raf);U.raf=0}
function uKick(){if(!U.raf)U.raf=requestAnimationFrame(uFrame)}
function uZoom(k){U.want.dist=Math.max(260,Math.min(2600,U.want.dist*k));uKick()}
function uReset(){U.zoomG=null;document.body.classList.remove('u-zoom');U.want={yaw:null,pitch:-.36,dist:1150,tgt:[0,0,0]};U.sel=-1;U.auto=true;uKick()}
function uFly(g){U.zoomG=g;document.body.classList.add('u-zoom');$('u-back').textContent='← '+g.label;U.want={yaw:null,pitch:-.25,dist:520,tgt:g.p.slice()};U.auto=false;uKick()}
function uFrame(t){if(U.saver&&t-U.last<31){U.raf=requestAnimationFrame(uFrame);return}   /* takarékos: ~30 fps */
 const dt=Math.min(.05,(t-U.last)/1000);U.last=t;U.raf=0;
 U.fpsN++;if(t-U.fpsT>1000){U.fps=Math.round(U.fpsN*1000/(t-U.fpsT));U.fpsN=0;U.fpsT=t;const s=$('u-sub');if(s){const nm=(U.data&&U.data.greeting&&U.data.greeting.hello||'').replace(/^Szép \S+,? ?/,'').replace(/[.!]$/,'');s.textContent=(nm?nm+' · ':'')+U.fps+' fps'}}
 const k=1-Math.pow(.0015,dt);for(let i=0;i<3;i++)U.tgt[i]+=(U.want.tgt[i]-U.tgt[i])*k;U.dist+=(U.want.dist-U.dist)*k;U.pitch+=(U.want.pitch-U.pitch)*k;
 if(U.auto&&!U.paused)U.yaw+=dt*.045;
 uDraw(t/1000);
 const moving=Math.abs(U.want.dist-U.dist)>.5||Math.hypot(U.want.tgt[0]-U.tgt[0],U.want.tgt[2]-U.tgt[2])>.5;
 if(!document.hidden&&view==='universe'&&(!U.paused||moving))U.raf=requestAnimationFrame(uFrame)}
function uDisk(g,s,front){const x=U.cx_h,y=U.cy_h,rx=290*s,ry=Math.max(3,17*s*(.35+Math.abs(Math.sin(U.pitch))*1.5));g.save();g.translate(x,y);g.rotate(-.045);
 g.beginPath();if(front)g.rect(-rx*1.2,0,rx*2.4,ry*3);else g.rect(-rx*1.2,-ry*3,rx*2.4,ry*3);g.clip();g.globalCompositeOperation='lighter';
 const halo=g.createLinearGradient(-rx,0,rx,0);for(const [o,c] of [[0,'rgba(255,150,70,0)'],[.18,'rgba(220,140,70,.16)'],[.38,'rgba(255,200,140,.42)'],[.5,'rgba(255,225,185,.55)'],[.62,'rgba(255,200,140,.42)'],[.82,'rgba(220,140,70,.16)'],[1,'rgba(255,150,70,0)']])halo.addColorStop(o,c);
 g.fillStyle=halo;g.beginPath();g.ellipse(0,0,rx,ry*2.1,0,0,Math.PI*2);g.fill();
 const core=g.createLinearGradient(-rx,0,rx,0);for(const [o,c] of [[0,'rgba(255,230,200,0)'],[.25,'rgba(255,225,190,.55)'],[.5,'rgba(255,250,240,.95)'],[.75,'rgba(255,225,190,.55)'],[1,'rgba(255,230,200,0)']])core.addColorStop(o,c);
 g.fillStyle=core;g.beginPath();g.ellipse(0,0,rx*.92,Math.max(1.2,ry*.32),0,0,Math.PI*2);g.fill();g.restore()}
function uHole(g){const p=uProj([0,0,0]);if(!p)return;const s=p[3]*1.05;U.cx_h=p[0];U.cy_h=p[1];const x=p[0],y=p[1];
 g.save();g.globalCompositeOperation='lighter';
 const glow=g.createRadialGradient(x,y,30*s,x,y,300*s);glow.addColorStop(0,'rgba(255,195,130,.30)');glow.addColorStop(.35,'rgba(255,170,100,.10)');glow.addColorStop(1,'rgba(255,170,100,0)');
 g.fillStyle=glow;g.beginPath();g.arc(x,y,300*s,0,7);g.fill();g.restore();
 uDisk(g,s,false);
 g.save();g.globalCompositeOperation='lighter';
 /* fénygyűrű: felül erősebb (a korong túloldala „átbukik” a lyuk fölé) */
 for(const [r,a,w] of [[74,.18,22],[64,.55,9],[58,.95,3.4],[54.5,.7,1.4]]){const ring=g.createLinearGradient(x,y-r*s,x,y+r*s);
  ring.addColorStop(0,'rgba(255,238,210,'+a+')');ring.addColorStop(.55,'rgba(255,205,150,'+(a*.55)+')');ring.addColorStop(1,'rgba(255,190,130,'+(a*.35)+')');
  g.strokeStyle=ring;g.lineWidth=w*s;g.beginPath();g.arc(x,y,r*s,0,7);g.stroke()}
 g.restore();
 const hz=g.createRadialGradient(x,y,0,x,y,53*s);hz.addColorStop(0,'#000');hz.addColorStop(.9,'#000');hz.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=hz;g.beginPath();g.arc(x,y,53*s,0,7);g.fill();
 uDisk(g,s,true);return p}
function uDraw(T){const g=U.ctx;if(!g)return;const w=U.w,hh=U.h;g.globalCompositeOperation='source-over';g.fillStyle='#000';g.fillRect(0,0,w,hh);
 if(U.neb)g.drawImage(U.neb,-20+Math.sin(U.yaw)*12,-20,w+40,hh+40);
 /* üstökös-ívek (díszítés) */
 const R0=Math.min(w,hh);g.save();for(const a of U.arcs){if(!U.paused)a.a+=a.sp*(1/60);const r=a.r*R0*.78,st=a.a,en=a.a+a.len;
  const steps=26;for(let i=0;i<steps;i++){const t0=st+(en-st)*i/steps,t1=st+(en-st)*(i+1)/steps,al=Math.pow(i/steps,1.6)*.8;g.strokeStyle='rgba(235,235,235,'+al+')';g.lineWidth=a.w*1.6;
   g.beginPath();g.arc(U.cx,U.cy,r,t0,t1);g.stroke()}const hx=U.cx+Math.cos(en)*r,hy=U.cy+Math.sin(en)*r;g.drawImage(U.spr,hx-7,hy-7,14,14);g.drawImage(U.spr,hx-3,hy-3,6,6)}g.restore();
 /* por a korong körül (díszítés) */
 const dustP=[];for(const d of U.dust){let p;if(d.free)p=uProj(d.free);else{const ang=d.a+(U.paused?0:T*.12*(140/d.r));p=uProj([Math.cos(ang)*d.r,d.y,Math.sin(ang)*d.r])}
  if(p)dustP.push([p,d])}
 g.fillStyle='#fff';for(const [p,d] of dustP){if(p[2]<U.dist)continue;g.globalAlpha=Math.min(1,d.b*.85);const s=Math.min(1.8,Math.max(.9,(d.s||.4)*p[3]*2.2));g.fillRect(p[0],p[1],s,s)}
 /* adat-pontok + élek */
 const P=U.nodes.map(n=>uProj(n.p));
 g.globalAlpha=1;g.lineWidth=.6;for(const [a,b] of U.links){const pa=P[a],pb=P[b];if(!pa||!pb)continue;const hot=U.sel===a||U.sel===b;
  const L=Math.hypot(pa[0]-pb[0],pa[1]-pb[1]),al=Math.max(.025,.26*(1-L/(Math.min(U.w,U.h)*.42)));
  g.strokeStyle=hot?'rgba(255,255,255,.85)':'rgba(225,225,225,'+al.toFixed(3)+')';g.lineWidth=hot?1:.6;g.beginPath();g.moveTo(pa[0],pa[1]);g.lineTo(pb[0],pb[1]);g.stroke()}
 const hole=uHole(g);
 const hr=hole?56*hole[3]*1.05:0,inHole=p=>hole&&(p[0]-hole[0])**2+(p[1]-hole[1])**2<hr*hr;
 g.globalAlpha=1;g.fillStyle='#fff';for(const [p,d] of dustP){if(p[2]>=U.dist||inHole(p))continue;g.globalAlpha=Math.min(1,d.b*.95);const s=Math.min(1.8,Math.max(.9,(d.s||.4)*p[3]*2.2));g.fillRect(p[0],p[1],s,s)}
 g.globalCompositeOperation='lighter';
 for(let i=0;i<P.length;i++){const p=P[i];if(!p||(p[2]>U.dist&&inHole(p)))continue;const n=U.nodes[i],dim=U.zoomG&&n.g!==U.zoomG.id;const sz=(9+Math.min(12,n.deg*2.5))*p[3]*1.25*(i===U.sel||i===U.hov?2.2:1);
  g.globalAlpha=dim?.25:1;g.drawImage(U.spr,p[0]-sz/2,p[1]-sz/2,sz,sz);g.fillRect(p[0]-.7,p[1]-.7,1.4,1.4)}
 g.globalCompositeOperation='source-over';g.globalAlpha=1;
 /* feliratok */
 g.textAlign='center';for(const gr of U.groups){const q=[gr.p[0]*1.45,gr.p[1]*1.3,gr.p[2]*1.45],p0=uProj(q);if(!p0)continue;let p=p0.slice();
  if(hole){const dx=p[0]-hole[0],dy=p[1]-hole[1],d=Math.hypot(dx,dy)||1,min=150*hole[3]*1.05;if(d<min){p[0]=hole[0]+dx/d*min;p[1]=hole[1]+(dy/d||1)*min}}
  gr.sp=p;if(U.zoomG&&U.zoomG!==gr)continue;
  g.font='500 11.5px Inter,"Segoe UI",system-ui,sans-serif';g.fillStyle='#ececec';g.fillText(gr.label,p[0],p[1]-6);
  g.font='10px Inter,"Segoe UI",system-ui,sans-serif';g.fillStyle='#8a8a8a';g.fillText(gr.n+' elem',p[0],p[1]+8)}
 if(hole){const y=hole[1]+70*hole[3]*1.05;g.font='11px Inter,"Segoe UI",system-ui,sans-serif';const tw=g.measureText('Alfréd').width+22;
  g.fillStyle='rgba(40,40,40,.78)';g.beginPath();g.roundRect?g.roundRect(hole[0]-tw/2,y-11,tw,22,11):g.rect(hole[0]-tw/2,y-11,tw,22);g.fill();g.fillStyle='#d9d9d9';g.fillText('Alfréd',hole[0],y+4);U.holeL=[hole[0],y,tw]}
 if(U.sel>=0&&P[U.sel]){const p=P[U.sel],tip=$('u-tip');tip.style.display='block';tip.textContent=U.nodes[U.sel].title;tip.style.left=Math.min(U.w-200,p[0]+12)+'px';tip.style.top=(p[1]-30)+'px'}
 U.P=P}
/* /ILLUSZTRÁCIÓ */
function uHit(x,y){const P=U.P||[];let best=-1,bd=14*14;for(let i=0;i<P.length;i++){const p=P[i];if(!p)continue;const d=(p[0]-x)**2+(p[1]-y)**2;if(d<bd){bd=d;best=i}}return best}
function uGroupHit(x,y){for(const g of U.groups){const p=g.sp;if(p&&Math.abs(p[0]-x)<55&&y>p[1]-20&&y<p[1]+14)return g}return null}
function uHover(x,y){const i=uHit(x,y),tip=$('u-tip');U.hov=i;if(i>=0&&i!==U.sel){tip.style.display='block';tip.textContent=U.nodes[i].title;tip.style.left=(x+14)+'px';tip.style.top=(y-30)+'px'}
 else if(U.sel<0)tip.style.display='none';$('u-cv').style.cursor=i>=0||uGroupHit(x,y)?'pointer':'grab';if(U.paused)uKick()}
function uClick(x,y){const i=uHit(x,y);if(i>=0){uSelect(i);return}const g=uGroupHit(x,y);if(g){uFly(g);return}
 if(U.holeL&&Math.abs(x-U.holeL[0])<U.holeL[2]/2&&Math.abs(y-U.holeL[1])<12){uHome(true);return}
 U.sel=-1;$('u-tip').style.display='none';uKick()}
function uSelectRef(ref){const i=U.nodes.findIndex(n=>n.ref===ref);if(i>=0)uSelect(i)}
async function uSelect(i){U.sel=i;const n=U.nodes[i];U.want.tgt=n.p.slice();U.want.dist=Math.min(U.want.dist,620);U.auto=false;
 U.zoomG=U.groups.find(g=>g.id===n.g)||null;if(U.zoomG){document.body.classList.add('u-zoom');$('u-back').textContent='← '+U.zoomG.label}uKick();
 uPanel(true);const pb=$('u-pb');uRC(pb,h('div',{class:'upd'},'Betöltés…'));
 try{const it=await xapi('/api/universe/item?ref='+encodeURIComponent(n.ref));
  uRC(pb,h('span',{class:'u-kind'},it.kind),h('h2',{},it.title),it.upd?h('div',{class:'upd'},'Frissítve: '+it.upd):null,
   h('span',{class:'u-open',onclick:()=>go(it.view)},'Megnyitás ↗'),it.meta.length?h('div',{class:'meta'},it.meta.join(' · ')):null,
   it.body?h('div',{class:'body'},it.body):null,
   U.adj[i].length?h('div',{},h('h6',{style:'font-size:9.5px;letter-spacing:.9px;color:var(--uni-53);margin:16px 0 6px'},'KAPCSOLÓDIK'),
    h('ul',{class:'u-res'},U.adj[i].slice(0,12).map(j=>h('li',{onclick:()=>uSelect(j)},U.nodes[j].title,h('small',{},(U.groups.find(g=>g.id===U.nodes[j].g)||{}).label||''))))):null)}
 catch(e){uRC(pb,h('div',{class:'upd'},'Nem érhető el: '+e.message))}}
function uPanel(on){const P=$('u-panel');if(on&&!P.firstChild){const inp=h('input',{id:'u-q',placeholder:'Keresés az elemek között (/ bárhol)',autocomplete:'off'});
  const sel=h('select',{class:'u-sel',id:'u-sel',onchange:e=>{const i=+e.target.value;if(i>=0)uSelect(i)}});
  inp.oninput=()=>uSearch(inp.value);
  P.append(h('div',{class:'u-ph'},'Elemek',h('button',{class:'u-x','aria-label':'Bezárás',onclick:()=>uPanel(false)},'×')),
   h('label',{class:'u-search'},'⌕',inp),sel,h('div',{class:'u-pb',id:'u-pb'}))}
 P.classList.toggle('on',on);if(on){const s=$('u-sel');uRC(s,h('option',{value:-1},U.sel>=0?U.nodes[U.sel].title:'Válassz elemet…'),
  ...U.nodes.slice(0,400).map((n,i)=>h('option',{value:i},n.title)));}
 else{U.sel=-1;$('u-tip').style.display='none';uKick()}}
function uPages(q){uPanel(true);const i=$('u-q');if(i){i.value=q||'';i.focus();uSearch(i.value)}}
function uSearch(q){const pb=$('u-pb'),f=s=>(s||'').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'');const Q=f(q);
 const hit=U.nodes.map((n,i)=>[n,i]).filter(([n])=>!Q||f(n.title).includes(Q)).slice(0,80);
 uRC(pb,h('ul',{class:'u-res'},hit.map(([n,i])=>h('li',{onclick:()=>uSelect(i)},n.title,h('small',{},((U.groups.find(g=>g.id===n.g)||{}).label||'')+(n.upd?' · '+n.upd:''))))),
  hit.length?null:h('div',{class:'upd'},'Nincs találat.'))}
function uHome(on){const P=$('u-hp');P.classList.toggle('on',on);if(!on||!U.data||U.data.err)return;const S=U.data.stats,G=U.data.greeting;
 const spark=(arr,c)=>{const m=Math.max(1,...arr);return h('div',{class:'u-spark',style:'--c:'+c},arr.map(v=>h('i',{style:'height:'+Math.round(v/m*100)+'%'})))};
 const card=(c,n,l,s,tag,sp)=>h('div',{class:'u-card',style:'--c:'+c},tag?h('span',{class:'tag'},tag):null,h('div',{class:'n'},String(n)),h('div',{class:'l'},l),h('div',{class:'s'},s),sp||null);
 const last14=S.per_day.slice(-14);
 const pct=S.items?Math.round(S.week/S.items*100):0;
 const inp=h('input',{placeholder:'Keresés minden elemben…',autocomplete:'off'});inp.oninput=()=>{if(inp.value.trim()){uHome(false);uPages(inp.value)}};
 const mx=Math.max(1,...S.per_day),bars=h('div',{class:'u-bars'},S.per_day.map(v=>h('i',{style:'height:'+Math.round(v/mx*100)+'%',title:String(v)})));
 const gmax=Math.max(1,...S.by_group.map(x=>x.n)),cmax=Math.max(1,...S.connected.map(x=>x.n));
 const body=h('div',{class:'u-hb'},h('label',{class:'u-search',style:'margin:0 0 12px'},'⌕',inp),
  h('div',{class:'u-cards'},
   card('var(--uni-orange)',S.items,'Elem',S.groups+' csoportban',S.week?'+'+S.week+' új':'',spark(last14,'var(--uni-orange)')),
   card('var(--uni-green)',S.open_tasks,'Nyitott teendő',S.late_tasks?S.late_tasks+' lejárt':'nincs lejárt',S.late_tasks?S.late_tasks+' lejárt':'',null),
   card('var(--uni-blue)',S.links,'Kapcsolat','elemek között',S.items?(S.links/S.items).toFixed(2)+' / elem':'',null),
   card('var(--uni-purple)',S.week,'Frissült a héten','az elmúlt 7 napban',pct+'%',spark(S.per_day.slice(-7),'var(--uni-purple)'))),
  h('div',{class:'u-row3'},
   h('div',{class:'u-box',style:'--c:var(--uni-violet)'},h('h4',{},'Frissítések'),h('div',{class:'sub'},'Naponta, az elmúlt 30 nap'),bars,h('div',{class:'u-ax'},S.days.map(d=>h('span',{},d.slice(5))))),
   h('div',{class:'u-box u-list',style:'--c:var(--uni-green)'},h('h4',{},'Elemek csoportonként'),h('div',{class:'sub'},'Kattints: odarepül'),
    S.by_group.map(x=>h('div',{onclick:()=>{uHome(false);const g=U.groups.find(g=>g.id===x.g);if(g)uFly(g)}},h('span',{style:'flex:1'},x.label,h('b',{style:'width:'+Math.round(x.n/gmax*100)+'%'})),h('span',{style:'margin-left:8px;color:var(--uni-52)'},String(x.n))))),
   h('div',{class:'u-box u-list',style:'--c:var(--uni-blue)'},h('h4',{},'Legtöbb kapcsolat'),h('div',{class:'sub'},'Kattints: megnyitja'),
    S.connected.length?S.connected.map(x=>h('div',{onclick:()=>{uHome(false);uSelectRef(x.ref)}},h('span',{style:'flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap'},x.title,h('b',{style:'width:'+Math.round(x.n/cmax*100)+'%'})),h('span',{style:'margin-left:8px;color:var(--uni-52)'},String(x.n)))):h('div',{class:'sub'},'Még nincs kapcsolat.'))),
  h('div',{class:'u-row2'},
   h('div',{class:'u-box'},h('h5',{},'LEGUTÓBBI TEVÉKENYSÉG'),S.recent.map(x=>h('div',{class:'it',onclick:()=>{uHome(false);uSelectRef(x.ref)}},x.title,h('small',{},x.kind+' · '+x.upd)))),
   h('div',{class:'u-box'},h('h5',{},'LEGÚJABB JEGYZETEK'),S.notes.length?S.notes.map(x=>h('div',{class:'it',onclick:()=>{uHome(false);uSelectRef(x.ref)}},x.title,h('small',{},'Jegyzet · '+x.upd))):h('div',{class:'it'},'Még nincs jegyzet.'))));
 uRC(P,h('div',{class:'u-ph'},h('h3',{},'Kezdőlap',h('span',{class:'chip'},U.data.today)),h('button',{class:'u-x','aria-label':'Bezárás',onclick:()=>uHome(false)},'×')),body)}
'''
