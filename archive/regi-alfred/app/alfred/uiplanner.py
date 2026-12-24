"""Főoldal, Tervező, Naptár – Talmo-stílus (A29): meleg világosszürke, fehér kártyák, fekete tabletták, húzható idővonal
követőkkel és Visszavonással, fekete „Következő” kártya. Sötét módban ugyanez invertálva. Csak valós adat (/api/plan/*);
minden adatból származó szöveg textContent-tel (h() segéd), innerHTML nincs; külső forrás (font, CDN) nincs.
"""

PLAN_CSS = r'''
/* ===== Talmo-stílus: Főoldal / Tervező / Naptár (A29) ===== */
/* UI-80 F8: a Tervező színei a téma tokenjeiből */
:root{--t-bg:var(--bg);--t-card:var(--surf);--t-card2:var(--surf2);--t-ink:var(--ink);--t-mut:var(--dim);--t-line:var(--line);
 --t-solid:var(--ink);--t-on:var(--surf);--t-soft:var(--surf2);--t-sh:var(--shadow)}
html.tal-on,body.tal-on,body.tal-on main,body.tal-on .main{background:var(--t-bg)}
.tal{color:var(--t-ink);font-family:"Segoe UI Variable Display","Segoe UI",Inter,system-ui,sans-serif;padding:6px 2px 90px;max-width:1600px;margin:0 auto}
.tal *{box-sizing:border-box}
.t-head{display:flex;align-items:flex-end;justify-content:space-between;gap:16px;margin:6px 0 22px;flex-wrap:wrap}
.t-head h1{font-size:44px;font-weight:500;letter-spacing:-1px;margin:0 0 4px;line-height:1.05}
.t-head .sub{font-size:15px;color:var(--t-mut)}.t-head .sub a{color:var(--t-ink);text-decoration:underline;text-underline-offset:3px;cursor:pointer}
.t-acts{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.t-btn{display:inline-flex;align-items:center;gap:8px;height:46px;padding:0 20px;border-radius:999px;font-size:15px;font-weight:500;
 background:var(--t-card2);color:var(--t-ink);border:1px solid var(--t-line);box-shadow:var(--t-sh);cursor:pointer}
.t-btn.solid{background:var(--t-solid);color:var(--t-on);border-color:transparent}
.t-btn:hover{filter:brightness(.97)}
.t-chip{display:inline-flex;align-items:center;gap:6px;height:28px;padding:0 11px;border-radius:999px;font-size:12.5px;font-weight:600;
 background:var(--t-card2);border:1px solid var(--t-line);color:var(--t-ink)}
.t-chip.dark{background:var(--t-solid);color:var(--t-on)}
.t-stat{display:flex;align-items:center;gap:10px;background:var(--t-card2);border-radius:18px;padding:8px 16px;font-size:12.5px;color:var(--t-mut);box-shadow:var(--t-sh)}
.t-stat b{display:block;font-size:15px;color:var(--t-ink)}
.t-cards{display:grid;grid-template-columns:repeat(4,1fr);gap:18px;margin-bottom:20px}
.t-card{background:var(--t-card);border-radius:24px;padding:20px 22px;box-shadow:var(--t-sh);border:1px solid var(--t-line);position:relative;min-width:0}
.t-card.dark{background:var(--t-solid);color:var(--t-on);border-color:transparent}
.t-card .lab{display:flex;align-items:center;gap:8px;font-size:14px;color:var(--t-mut)}.t-card.dark .lab{color:color-mix(in srgb,var(--t-on) 70%,transparent)}
.t-card .big{font-size:30px;font-weight:500;margin:14px 0 18px;letter-spacing:-.5px}.t-card .big small{font-size:18px;opacity:.75}
.t-card .foot{max-width:calc(100% - 140px);font-size:13.5px;color:var(--t-mut);display:flex;gap:8px;align-items:center;flex-wrap:wrap}.t-card.dark .foot{color:color-mix(in srgb,var(--t-on) 70%,transparent)}
.t-spark{position:absolute;right:20px;bottom:20px;width:120px;height:40px}
.t-row{display:grid;grid-template-columns:minmax(0,2.15fr) minmax(300px,1fr);gap:18px;margin-bottom:20px}
.t-row-plan{grid-template-columns:minmax(0,3fr) minmax(280px,1fr);align-items:start}
.t-row3{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
.t-ch{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;margin-bottom:14px}
.t-ch h3{margin:0;font-size:18px;font-weight:500}.t-ch .sub{font-size:13.5px;color:var(--t-mut);margin-top:3px}
.t-seg{display:inline-flex;background:var(--t-card2);border:1px solid var(--t-line);border-radius:999px;padding:4px}
.t-seg button{height:34px;padding:0 16px;border-radius:999px;font-size:13.5px;color:var(--t-mut)}.t-seg button.on{background:var(--t-solid);color:var(--t-on)}
.t-seg.light button.on{background:var(--t-card);color:var(--t-ink);box-shadow:var(--t-sh)}
.t-round{width:42px;height:42px;border-radius:50%;background:var(--t-card2);border:1px solid var(--t-line);display:grid;place-items:center;cursor:pointer;flex:none}
/* idővonal */
.t-tl{overflow-x:auto;overflow-y:hidden;-webkit-overflow-scrolling:touch}
.t-grid{position:relative;min-width:860px}
.t-hdr{display:flex;height:34px;align-items:center;font-size:13px;color:var(--t-mut);position:relative}
.t-hdr .who{width:var(--lw);flex:none;padding-left:6px;color:var(--t-ink)}
.t-hdr .tk{position:absolute;transform:translateX(-50%);top:9px}
.t-now{position:absolute;top:0;bottom:0;width:2px;background:var(--t-solid);z-index:3;pointer-events:none}
.t-now span{position:absolute;top:2px;left:50%;transform:translateX(-50%);background:var(--t-solid);color:var(--t-on);font-size:12px;font-weight:600;
 padding:3px 7px;border-radius:999px}
.t-lane{display:flex;align-items:center;height:var(--rh);border-top:1px solid var(--t-line);position:relative}
.t-lane.sel{background:color-mix(in srgb,var(--t-solid) 4%,transparent)}
.t-lane .who{width:var(--lw);flex:none;display:flex;align-items:center;gap:10px;padding-left:6px;font-size:15px;min-width:0}
.t-lane .who small{display:block;font-size:12.5px;color:var(--t-mut)}
.t-av{width:34px;height:34px;border-radius:50%;background:var(--t-solid);color:var(--t-on);display:grid;place-items:center;font-size:11px;font-weight:700;flex:none}
.t-vl{position:absolute;top:34px;bottom:0;width:1px;background:var(--t-line)}
.t-blk{position:absolute;height:var(--bh);top:calc((var(--rh) - var(--bh))/2);border-radius:999px;display:flex;align-items:center;gap:9px;
 padding:0 12px 0 6px;font-size:14px;white-space:nowrap;overflow:hidden;cursor:grab;user-select:none;touch-action:none;
 background:var(--t-solid);color:var(--t-on);box-shadow:0 2px 6px var(--black-a12);z-index:2;transition:box-shadow .15s}
.t-blk.pencilled{background:var(--t-card2);color:var(--t-ink);border:1.5px solid color-mix(in srgb,var(--t-ink) 18%,transparent)}
.t-blk.done{background:var(--t-soft);color:var(--t-mut);box-shadow:none}
.t-blk .ic{width:calc(var(--bh) - 12px);height:calc(var(--bh) - 12px);border-radius:50%;display:grid;place-items:center;flex:none;
 background:color-mix(in srgb,currentColor 14%,transparent)}
.t-blk .tx{min-width:0;overflow:hidden;text-overflow:ellipsis;line-height:1.2}.t-blk .tx small{display:block;font-size:11.5px;opacity:.72}
.t-blk.ext,.t-ev.ext{background:transparent;color:var(--t-ink);border:1.5px dashed color-mix(in srgb,var(--t-ink) 45%,transparent);box-shadow:none;cursor:pointer}
.t-blk.drag{cursor:grabbing;box-shadow:0 10px 26px var(--black-a25);z-index:5}
.t-blk.rem{width:var(--bh)!important;padding:0;justify-content:center}
.t-arrows{position:absolute;inset:0;pointer-events:none;z-index:1}
.t-legend{display:flex;gap:24px;font-size:13.5px;color:var(--t-ink);margin-top:14px;flex-wrap:wrap;align-items:center}
.t-legend i{display:inline-block;width:30px;height:12px;border-radius:999px;margin-right:8px;vertical-align:-1px}
/* Következő */
.t-next{background:var(--t-solid);color:var(--t-on);border-radius:26px;padding:22px;box-shadow:var(--t-sh);min-width:0}
.t-next .sub{color:color-mix(in srgb,var(--t-on) 55%,transparent);font-size:13.5px}
.t-next .in{background:color-mix(in srgb,var(--t-on) 6%,transparent);border:1px solid color-mix(in srgb,var(--t-on) 8%,transparent);border-radius:20px;padding:18px;margin:16px 0 26px}
.t-next .in h2{font-size:26px;font-weight:500;margin:6px 0 8px;letter-spacing:-.3px}
.t-next .meta{font-size:13.5px;color:color-mix(in srgb,var(--t-on) 65%,transparent)}
.t-next .btns{display:flex;justify-content:flex-end;gap:8px;margin-top:18px}
.t-next .btns button{height:38px;padding:0 16px;border-radius:999px;font-size:14px;border:1px solid color-mix(in srgb,var(--t-on) 18%,transparent);color:var(--t-on)}
.t-next .btns button.w{background:var(--t-on);color:var(--t-solid);border-color:transparent}
.t-after{display:flex;align-items:center;gap:16px;padding:12px 0;cursor:pointer}.t-after b{font-size:16px;font-weight:500;width:52px}
.t-after div{flex:1;min-width:0}.t-after small{display:block;color:color-mix(in srgb,var(--t-on) 55%,transparent);font-size:12.5px}
/* lista-kártyák */
.t-li{display:flex;justify-content:space-between;gap:10px;padding:10px 0;border-top:1px solid var(--t-line);font-size:14px}
.t-li small{color:var(--t-mut)}
/* Tervező */
.t-days{display:flex;align-items:center;gap:6px;background:var(--t-card);border-radius:999px;padding:6px;box-shadow:var(--t-sh);border:1px solid var(--t-line)}
.t-day{display:grid;grid-template-columns:auto auto;align-items:center;gap:0 18px;padding:8px 16px 10px;border-radius:999px;cursor:pointer;min-width:104px}
.t-day .dn{font-size:14px}.t-day .dn small{display:block;font-size:11px;opacity:.7}.t-day .num{font-size:20px;text-align:right}
.t-day .bar{grid-column:1/3;height:3px;border-radius:2px;background:color-mix(in srgb,currentColor 16%,transparent);margin-top:6px;overflow:hidden}
.t-day .bar i{display:block;height:100%;background:currentColor}
.t-day.on{background:var(--t-solid);color:var(--t-on)}
.t-tools{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:18px;flex-wrap:wrap}
.t-filters{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.t-filters .f{height:40px;padding:0 16px;border-radius:999px;background:var(--t-card2);border:1px solid var(--t-line);font-size:14px;color:var(--t-ink)}
.t-filters .f.on{background:var(--t-solid);color:var(--t-on)}
.t-side{display:flex;flex-direction:column;gap:18px}
.t-mini{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px}
.t-mini div{background:var(--t-card2);border-radius:16px;padding:12px 14px;font-size:13.5px;color:var(--t-mut)}.t-mini b{display:block;font-size:24px;font-weight:500;color:var(--t-ink);margin-top:6px}
.t-hero{background:var(--t-card2);border-radius:18px;padding:16px;font-size:13.5px;color:var(--t-mut)}.t-hero b{display:block;font-size:40px;font-weight:600;color:var(--t-ink);margin:4px 0}
.t-free{display:flex;align-items:center;gap:12px;padding:9px 0}.t-free .nm{flex:1;font-size:14.5px}.t-free .nm small{display:block;color:var(--t-mut);font-size:12px}
.t-free .tr{width:110px;height:7px;border-radius:4px;background:var(--t-soft)}.t-free .tr i{display:block;height:100%;border-radius:4px;background:var(--t-solid)}
.t-agenda .dh{font-size:14px;font-weight:600;margin:14px 0 4px}
/* Naptár */
.t-cal{display:grid;grid-template-columns:56px repeat(7,1fr);min-width:860px;position:relative}
.t-cal .tc-h{font-size:13px;color:var(--t-mut);padding:6px 8px 10px;border-bottom:1px solid var(--t-line)}.t-cal .tc-h b{font-size:20px;font-weight:500;color:var(--t-ink);margin-left:6px}
.t-cal .tc-h.today b{background:var(--t-solid);color:var(--t-on);border-radius:999px;padding:1px 9px}
.t-cal .tc-hr{font-size:12px;color:var(--t-mut);text-align:right;padding-right:8px;transform:translateY(-7px)}
.t-cal .tc-col{position:relative;border-left:1px solid var(--t-line)}
.t-cal .tc-hrs,.t-cal .tc-corner{position:sticky;left:0;z-index:4;background:var(--t-card)}
.t-cal .tc-c{height:48px;border-top:1px solid var(--t-line)}
.t-ev{position:absolute;left:4px;right:4px;min-width:0;border-radius:14px;padding:6px 10px;font-size:13px;overflow:hidden;cursor:grab;user-select:none;touch-action:none;
 background:var(--t-solid);color:var(--t-on);box-shadow:0 2px 6px var(--black-a12)}
.t-ev.pencilled{background:var(--t-card2);color:var(--t-ink);border:1.5px solid color-mix(in srgb,var(--t-ink) 18%,transparent)}
.t-ev.done{background:var(--t-soft);color:var(--t-mut)}.t-ev small{display:block;opacity:.7;font-size:11.5px}
.t-month{display:grid;grid-template-columns:repeat(7,1fr);gap:8px}
.t-month .md{background:var(--t-card2);border-radius:16px;min-height:104px;padding:8px 10px;font-size:13px;border:1px solid var(--t-line);cursor:pointer}
.t-month .md.out{opacity:.45}.t-month .md.today{outline:2px solid var(--t-solid)}
.t-month .md b{font-size:15px;font-weight:500}.t-month .md .e{margin-top:5px;font-size:12px;background:var(--t-solid);color:var(--t-on);border-radius:999px;padding:2px 8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.t-month .md .e.pencilled{background:transparent;color:var(--t-ink);border:1px solid var(--t-line)}
/* felugró, toast, ablak */
.t-pop{position:fixed;z-index:80;background:var(--t-card2);color:var(--t-ink);border-radius:16px;box-shadow:0 12px 40px var(--black-a2);border:1px solid var(--t-line);padding:8px;min-width:210px}
.t-pop .ti{font-size:14px;font-weight:600;padding:8px 10px 4px}.t-pop .tm{font-size:12.5px;color:var(--t-mut);padding:0 10px 8px}
.t-pop button{display:block;width:100%;text-align:left;padding:9px 10px;border-radius:10px;font-size:14px;color:var(--t-ink)}.t-pop button:hover{background:var(--t-soft)}
.t-pop button.red{color:var(--crit-ink)}
.t-toast{position:fixed;left:50%;bottom:28px;transform:translateX(-50%);z-index:90;background:var(--dark);color:var(--on-strong);border-radius:999px;display:flex;align-items:center;gap:16px;
 padding:10px 10px 10px 22px;font-size:15px;box-shadow:0 12px 36px var(--black-a3);max-width:92vw}
.t-toast button{background:var(--white-a14);color:var(--on-strong);border-radius:999px;height:36px;padding:0 16px;font-size:14px}
.t-modal-bg{position:fixed;inset:0;background:var(--black-a35);z-index:85;display:grid;place-items:center;padding:16px}
.t-modal{background:var(--t-card);color:var(--t-ink);border-radius:24px;padding:22px;width:min(480px,100%);box-shadow:0 20px 60px var(--black-a3)}
.t-modal h3{margin:0 0 14px;font-size:20px;font-weight:500}
.t-modal label{display:block;font-size:13px;color:var(--t-mut);margin:10px 0 4px}
.t-modal input,.t-modal select{width:100%;height:44px;border-radius:12px;border:1px solid var(--t-line);background:var(--t-card2);color:var(--t-ink);padding:0 12px;font-size:15px}
.t-modal .two{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.t-modal .acts{display:flex;justify-content:flex-end;gap:10px;margin-top:18px}
.t-err{color:var(--crit-ink);font-size:13px;margin-top:8px}
@media (max-width:1100px){.t-cards{grid-template-columns:repeat(2,1fr)}.t-row,.t-row-plan{grid-template-columns:1fr}.t-row3{grid-template-columns:1fr}}
@media (max-width:620px){.t-head h1{font-size:34px}.t-cards{grid-template-columns:1fr 1fr;gap:10px}.t-card{padding:16px;border-radius:20px}
 .t-card .big{font-size:24px}.t-spark{display:none}.t-card .foot{max-width:none}.t-chip{white-space:nowrap}.t-days{overflow-x:auto;max-width:100%}.t-day{min-width:88px}}
'''

PLAN_JS = r'''
/* ===== Főoldal / Tervező / Naptár (A29, Talmo-stílus) ===== */
const TP={ros:[],at:{},home:null,week:null,cal:null,day:'',lane:'all',mode:'tl',calMode:'week',calStart:'',homeF:'all'};
const T_IC={work:['M4 20h4L19 9l-4-4L4 16z','M14 6l4 4'],meeting:['M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6z','M3 20a6 6 0 0 1 12 0','M16 11a3 3 0 1 0 0-6','M17 14a5 5 0 0 1 4 6'],
 site:['M12 21s7-6.3 7-11a7 7 0 0 0-14 0c0 4.7 7 11 7 11z','M12 12a2 2 0 1 0 0-4 2 2 0 0 0 0 4z'],review:['M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z','M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z'],
 call:['M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2'],reminder:['M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9','M13.7 21a2 2 0 0 1-3.4 0'],
 done:['M5 12.5l4.5 4.5L19 7'],cal:['M4 6h16v14H4z','M4 10h16','M8 3v4','M16 3v4'],plan:['M12 7v5l3 2','M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z'],
 up:['M12 19V5','M5 12l7-7 7 7'],clock:['M12 7v5l3 2','M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z'],task:['M9 11l3 3 8-8','M20 12v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h9'],
 file:['M12 15V3','M7 8l5-5 5 5','M5 21h14'],money:['M3 7h18v10H3z','M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z'],left:['M15 18l-6-6 6-6'],right:['M9 18l6-6-6-6'],
 arrow:['M5 12h14','M13 6l6 6-6 6'],plus:['M12 5v14','M5 12h14'],dl:['M12 4v11','M7 10l5 5 5-5','M5 20h14'],list:['M8 6h12','M8 12h12','M8 18h12','M4 6h.01','M4 12h.01','M4 18h.01'],
 tl:['M3 12h18','M7 8v8','M17 8v8']};
Object.assign(IC,{planner:T_IC.plan,calendar:T_IC.cal});
function tIco(n,s){const v=document.createElementNS(NS,'svg');for(const [k,x] of Object.entries({viewBox:'0 0 24 24',width:s||16,height:s||16,fill:'none',stroke:'currentColor','stroke-width':1.8,'stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true'}))v.setAttribute(k,x);
 for(const d of T_IC[n]||[]){const p=document.createElementNS(NS,'path');p.setAttribute('d',d);v.appendChild(p)}return v}
function tRC(el,...k){if(el.querySelector('.t-grid')){for(const r of TP.ros)r.disconnect();TP.ros=[]}el.replaceChildren(...k.flat(3).filter(x=>x!=null&&x!==false))}   /* W8: a régi méretfigyelők leválnak */
function tFresh(key,el){return !!(TP[key]&&!TP[key].err&&Date.now()-(TP.at[key]||0)<60000&&el&&el.querySelector('.tal .t-head'))}   /* W8: a 4 mp-enkénti frissítés nem rajzol újra */
const tN=x=>String(x).replace('.',',');
const tM=s=>+s.slice(0,2)*60+ +s.slice(3,5),tHM=m=>String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0');
const T_MON=['jan.','febr.','márc.','ápr.','máj.','jún.','júl.','aug.','szept.','okt.','nov.','dec.'],T_DS_HU=['H','K','Sze','Cs','P','Szo','V'],T_DS_EN=['Mo','Tu','We','Th','Fr','Sa','Su'],T_MON_EN=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
function tDS(){return EX.lang==='en'?T_DS_EN:T_DS_HU}
function tDate(iso){const d=new Date(iso+'T12:00:00');return EX.lang==='en'?T_MON_EN[d.getMonth()]+' '+d.getDate():T_MON[d.getMonth()]+' '+d.getDate()+'.'}
function tAdd(iso,n){const d=new Date(iso+'T12:00:00');d.setDate(d.getDate()+n);return d.toISOString().slice(0,10)}
async function tapi(path,body){return xapi(path,body)}
/* nézetek: Tervező + Naptár (a Főoldal a meglévő „home”) */
(()=>{for(const [id,label] of [['planner','Tervező'],['calendar','Naptár']]){VIEWS.splice(1,0,[id,label,id]);const s=document.createElement('section');s.className='view';s.id='v-'+id;$('v-home').after(s);
 const b=h('button',{class:'nb nsec',id:'nb-'+id,'aria-label':label,onclick:()=>go(id)},ico(id,21),h('span',{class:'tip'},label));$('nb-home').after(b)}})();
function tOn(on){document.body.classList.toggle('tal-on',on);document.documentElement.classList.toggle('tal-on',on)}
const _tGo=go;go=function(v,sub){if(v!==view&&['home','planner','calendar'].includes(v)){TP.dirty=true;TP[{home:'home',planner:'week',calendar:'cal'}[v]]=null}_tGo(v,sub);tOn(['home','planner','calendar'].includes(v))};
/* ---------- közös: toast + visszavonás, felugró menü, ablak ---------- */
function tToast(text,undo){const o=document.querySelector('.t-toast');if(o)o.remove();
 const t=h('div',{class:'t-toast',role:'status'},h('span',{},'✓ '+text),undo?h('button',{onclick:async()=>{t.remove();try{const r=await tapi('/api/plan/undo',{undo});tToast(r.text)}catch(e){tToast(e.message)}tReload()}},'Visszavonás'):null);
 document.body.appendChild(t);setTimeout(()=>t.remove(),7000)}
function tReload(){TP.home=TP.week=TP.cal=null;TP.dirty=true;if(view==='home')renderHome();else if(view==='planner')tPlanner();else if(view==='calendar'){TP.dirty=true;tCalendar()}}
async function tDo(path,body){try{const r=await tapi(path,body);tToast(r.text||'Kész',r.undo);tReload();return r}catch(e){tToast(e.status===409?'Csak olvasás mód: a módosítás tiltott':e.message);tReload()}}
function tPop(it,x,y){const o=document.querySelector('.t-pop');if(o)o.remove();
 if(it.movable===false){const p=h('div',{class:'t-pop'},h('div',{class:'ti'},it.title),h('div',{class:'tm'},tDate(it.day)+(it.allday?' · egész nap':' · '+it.start+'–'+it.end)+' · külső naptár ('+(it.ext||'')+')'),
   h('div',{class:'tm'},'Csak olvasható: a saját naptáradban (Google, iCloud…) módosítható.'));document.body.appendChild(p);
  const r=p.getBoundingClientRect();p.style.left=Math.max(8,Math.min(innerWidth-r.width-8,x))+'px';p.style.top=Math.max(8,Math.min(innerHeight-r.height-8,y))+'px';
  setTimeout(()=>document.addEventListener('pointerdown',function c(e){if(!p.contains(e.target)){p.remove();document.removeEventListener('pointerdown',c)}}),0);return}
 const B=(t,f,cls)=>h('button',{class:cls||'',onclick:()=>{p.remove();f()}},t);
 const isB=it.ref.startsWith('b:');
 const p=h('div',{class:'t-pop'},h('div',{class:'ti'},it.title),h('div',{class:'tm'},tDate(it.day)+' · '+it.start+'–'+it.end+' · '+({booked:'foglalt',pencilled:'ceruzás',done:'kész'}[it.status]||'')),
  B('+15 perc (a követők is)',()=>tDo('/api/plan/shift',{ref:it.ref,minutes:15})),B('−15 perc',()=>tDo('/api/plan/shift',{ref:it.ref,minutes:-15})),
  isB&&it.status!=='done'?B('✓ Kész',()=>tDo('/api/plan/status',{ref:it.ref,status:'done'})):null,
  isB&&it.status!=='pencilled'?B('Ceruzás (még nem biztos)',()=>tDo('/api/plan/status',{ref:it.ref,status:'pencilled'})):null,
  isB&&it.status!=='booked'?B('Foglalt',()=>tDo('/api/plan/status',{ref:it.ref,status:'booked'})):null,
  isB?B('Törlés…',()=>{if(confirm('Biztosan törlöd ezt a blokkot? ('+it.title+') – visszavonható.'))tDo('/api/plan/delete',{ref:it.ref,confirm:true})},'red'):
   B('Megnyitás a Naptárban',()=>{TP.calStart=it.day;go('calendar')}));
 document.body.appendChild(p);const r=p.getBoundingClientRect();p.style.left=Math.max(8,Math.min(innerWidth-r.width-8,x))+'px';p.style.top=Math.max(8,Math.min(innerHeight-r.height-8,y))+'px';
 setTimeout(()=>document.addEventListener('pointerdown',function c(e){if(!p.contains(e.target)){p.remove();document.removeEventListener('pointerdown',c)}}),0)}
function tModal(kind,pre){pre=pre||{};const bg=h('div',{class:'t-modal-bg',onclick:e=>{if(e.target===bg)bg.remove()}});
 const I=(n,t,v,a)=>h('input',Object.assign({name:n,type:t,value:v||''},a||{}));const err=h('div',{class:'t-err'});
 const day=pre.day||TP.day||new Date().toISOString().slice(0,10),st=pre.start||'09:00',en=pre.end||tHM(Math.min(1439,tM(st)+60));
 const f=h('form',{class:'t-modal',onsubmit:async e=>{e.preventDefault();const d=Object.fromEntries(new FormData(f));
  try{const r=await tapi(kind==='event'?'/api/plan/event':'/api/plan/add',d);bg.remove();tToast((kind==='event'?'Esemény':'Blokk')+' felvéve: '+r.title);tReload()}catch(x){err.textContent=x.message}}},
  h('h3',{},kind==='event'?'Új esemény':'Blokk foglalása'),h('label',{},'Cím'),I('title','text',pre.title,{required:true,maxlength:120,autofocus:true}),
  h('div',{class:'two'},h('div',{},h('label',{},'Nap'),I('day','date',day,{required:true})),h('div',{},h('label',{},'Kezdés – vége'),h('div',{class:'two'},I('start','time',st,{required:true,step:900}),I('end','time',en,{required:true,step:900})))),
  kind==='event'?null:h('div',{class:'two'},h('div',{},h('label',{},'Sáv'),h('select',{name:'lane'},[['munka','Munka'],['ugyfel','Ügyfelek'],['szemelyes','Személyes'],['iroda','Iroda']].map(([v,l])=>h('option',{value:v},l)))),
   h('div',{},h('label',{},'Állapot'),h('select',{name:'status'},h('option',{value:'booked'},'Foglalt'),h('option',{value:'pencilled'},'Ceruzás')))),
  kind==='event'?null:h('div',{class:'two'},h('div',{},h('label',{},'Fajta'),h('select',{name:'kind'},[['work','Munka'],['meeting','Megbeszélés'],['call','Hívás'],['site','Helyszín'],['review','Átnézés']].map(([v,l])=>h('option',{value:v},l)))),
   h('div',{},h('label',{},'Követi (opcionális)'),h('select',{name:'follows'},h('option',{value:''},'–'),((TP.week&&TP.week.items)||[]).filter(i=>i.ref.startsWith('b:')).map(i=>h('option',{value:i.ref},tDate(i.day)+' '+i.start+' '+i.title))))),
  err,h('div',{class:'acts'},h('button',{type:'button',class:'t-btn',onclick:()=>bg.remove()},'Mégse'),h('button',{class:'t-btn solid'},kind==='event'?'Felvétel':'Foglalás')));
 bg.appendChild(f);document.body.appendChild(bg)}
/* ---------- idővonal (Főoldal: sávok; Tervező: napok) ---------- */
function tTimeline(rows,items,o){o=o||{};const H0=o.from||8*60,H1=o.to||19*60+30,LW=o.lw||200,RH=o.rh||64,BH=o.bh||40,GAP=6;
 const grid=h('div',{class:'t-grid',style:'--lw:'+LW+'px;--bh:'+BH+'px;--rh:'+RH+'px'});
 const hdr=h('div',{class:'t-hdr'},h('div',{class:'who'},o.who||'Ki'));grid.appendChild(hdr);
 const body=h('div',{style:'position:relative'});grid.appendChild(body);
 /* alsávok: az egy sorba eső, egymást átfedő elemek külön alsávba kerülnek; a sor magassága ehhez igazodik */
 const slot={},cnt=rows.map(()=>1);rows.forEach((r,ri)=>{const its=items.filter(r.match).sort((a,b)=>tM(a.start)-tM(b.start)),ends=[];
  for(const it of its){let k=ends.findIndex(e=>e<=tM(it.start));if(k<0){k=ends.length;ends.push(0)}ends[k]=tM(it.end);slot[it.ref]=k}cnt[ri]=Math.max(1,ends.length)});
 const rh=cnt.map(c=>Math.max(RH,c*(BH+GAP)+GAP*2)),top=[];let acc=0;for(const x of rh){top.push(acc);acc+=x}
 let W=0;const X=m=>LW+(m-H0)/(H1-H0)*W;
 rows.forEach((r,ri)=>body.appendChild(h('div',{class:'t-lane'+(r.sel?' sel':''),style:'height:'+rh[ri]+'px'},h('div',{class:'who'},r.av?h('div',{class:'t-av'},r.av):null,h('div',{},r.label,r.sub?h('small',{},r.sub):null)))));
 const arrows=document.createElementNS(NS,'svg');arrows.setAttribute('class','t-arrows');body.appendChild(arrows);
 const G={X,H0,H1,W:()=>W,top,rh,o,rows};
 function layout(){W=grid.clientWidth-LW-8;if(W<200)W=600;
  hdr.querySelectorAll('.tk').forEach(e=>e.remove());body.querySelectorAll('.t-vl,.t-blk,.t-now').forEach(e=>e.remove());
  for(let m=Math.ceil(H0/60)*60;m<=H1;m+=60){hdr.appendChild(h('span',{class:'tk',style:'left:'+X(m)+'px'},tHM(m)));body.appendChild(h('div',{class:'t-vl',style:'left:'+X(m)+'px;top:0'}))}
  if(o.now){const nm=tM(o.now);if(nm>=H0&&nm<=H1)body.appendChild(h('div',{class:'t-now',style:'left:'+X(nm)+'px;top:-30px'},h('span',{},o.now)))}
  const pos={};for(const it of items){const ri=rows.findIndex(r=>r.match(it));if(ri<0)continue;const s=Math.max(H0,tM(it.start)),e=Math.min(H1,tM(it.end));if(e<=H0||s>=H1)continue;
   const rem=it.kind==='reminder',x=X(s),w=Math.max(rem?BH:BH+10,X(e)-x-4),n=cnt[ri],k=slot[it.ref]||0;
   const y=n===1?top[ri]+(rh[ri]-BH)/2:top[ri]+GAP+k*(BH+GAP);
   const b=h('div',{class:'t-blk '+it.status+(rem?' rem':'')+(it.movable===false?' ext':''),style:'left:'+x+'px;width:'+w+'px;top:'+y+'px',title:it.title+' · '+it.start+'–'+it.end,tabindex:'0'},
    h('span',{class:'ic'},tIco(it.status==='done'?'done':it.kind,15)),rem?null:h('span',{class:'tx'},it.title,o.times&&w>150?h('small',{},it.start+'–'+it.end):null));
   body.appendChild(b);pos[it.ref]={x,w,y:y+BH/2};tDrag(b,it,ri,G)}
  arrows.replaceChildren();arrows.setAttribute('width',grid.clientWidth);arrows.setAttribute('height',acc);
  for(const it of items){if(!it.follows||!pos[it.ref]||!pos[it.follows])continue;const a=pos[it.follows],b=pos[it.ref],x1=a.x+a.w,y1=a.y,x2=b.x-2,y2=b.y,mx=x1+Math.max(10,(x2-x1)/2);
   const p=document.createElementNS(NS,'path');p.setAttribute('d','M'+x1+' '+y1+' H'+mx+' V'+y2+' H'+x2);p.setAttribute('fill','none');p.setAttribute('stroke','currentColor');p.setAttribute('stroke-width','1.4');p.setAttribute('opacity','.55');arrows.appendChild(p);
   const hd=document.createElementNS(NS,'path');hd.setAttribute('d','M'+(x2-7)+' '+(y2-4)+' L'+x2+' '+y2+' L'+(x2-7)+' '+(y2+4)+'z');hd.setAttribute('fill','currentColor');hd.setAttribute('opacity','.55');arrows.appendChild(hd)}}
 const wrap=h('div',{class:'t-tl',tabindex:'0',role:'region','aria-label':'Napi idővonal'},grid);requestAnimationFrame(layout);const ro=new ResizeObserver(()=>layout());ro.observe(grid);TP.ros.push(ro);return wrap}
function tDrag(b,it,ri,G){let st=null;
 b.onpointerdown=e=>{if(e.button)return;if(it.movable===false){tPop(it,e.clientX,e.clientY);return}st={x:e.clientX,y:e.clientY,moved:false,l:parseFloat(b.style.left),t:parseFloat(b.style.top)};b.setPointerCapture(e.pointerId)};
 b.onpointermove=e=>{if(!st)return;const dx=e.clientX-st.x,dy=e.clientY-st.y;if(!st.moved&&Math.abs(dx)+Math.abs(dy)<5)return;st.moved=true;b.classList.add('drag');
  b.style.left=(st.l+dx)+'px';if(G.o.rowsMove)b.style.top=(st.t+dy)+'px'};
 b.onpointerup=e=>{const s=st;st=null;b.classList.remove('drag');if(!s)return;
  if(!s.moved){tPop(it,e.clientX,e.clientY);return}
  const dm=Math.round((e.clientX-s.x)/G.W()*(G.H1-G.H0)/15)*15;let nr=ri;
  if(G.o.rowsMove){const cy=G.top[ri]+G.rh[ri]/2+(e.clientY-s.y);nr=G.top.findIndex((t,k)=>cy>=t&&cy<t+G.rh[k]);if(nr<0)nr=cy<0?0:G.rows.length-1}
  const day=G.o.rowsMove?G.rows[nr].key:it.day,start=tHM(Math.max(0,Math.min(1440-(tM(it.end)-tM(it.start)),tM(it.start)+dm)));
  if(!dm&&day===it.day){tReload();return}tDo('/api/plan/move',{ref:it.ref,day,start})};
 b.onkeydown=e=>{if(e.key==='Enter'){const r=b.getBoundingClientRect();tPop(it,r.left,r.bottom+6)}}}
function tSpark(vals){const W=130,H=46,m=Math.max(1,...vals),pts=vals.map((v,i)=>[i/(vals.length-1||1)*W,H-4-v/m*(H-10)]);
 const s=document.createElementNS(NS,'svg');s.setAttribute('class','t-spark');s.setAttribute('viewBox','0 0 '+W+' '+H);
 let d='M'+pts[0][0]+' '+pts[0][1];for(let i=1;i<pts.length;i++){const [x0,y0]=pts[i-1],[x1,y1]=pts[i],cx=(x0+x1)/2;d+=' C'+cx+' '+y0+' '+cx+' '+y1+' '+x1+' '+y1}
 const p=document.createElementNS(NS,'path');p.setAttribute('d',d);p.setAttribute('fill','none');p.setAttribute('stroke','currentColor');p.setAttribute('stroke-width','2.2');s.appendChild(p);return s}
const T_LANES=[['naptar','Naptár','NA'],['munka','Munka','MU'],['ugyfel','Ügyfelek','ÜF'],['szemelyes','Személyes','SZ'],['iroda','Iroda','IR']];
/* ---------- Főoldal ---------- */
async function tLoadHome(){TP.at.home=Date.now();try{TP.home=await tapi('/api/plan/home')}catch(e){TP.home={err:e.message}}if(view==='home'){TP.dirty=true;renderHome()}}
renderHome=function(){const v=$('v-home');tOn(true);if(tFresh('home',v)&&!TP.dirty)return;TP.dirty=false;if(TP.home&&Date.now()-(TP.at.home||0)>=60000)TP.home=null;if(!TP.home){tRC(v,h('div',{class:'tal'},h('div',{class:'t-head'},h('h1',{},'Főoldal'))));tLoadHome();return}
 const H=TP.home;if(H.err){tRC(v,h('div',{class:'tal'},h('h1',{},'Főoldal'),h('p',{},'Nem érhető el: '+H.err)));return}
 const st=(D&&D.state)||{},bn=st.banner||{},pend=st.pending;
 const head=h('div',{class:'t-head'},h('div',{},h('h1',{},'Főoldal'),h('div',{class:'sub'},H.date_label+' · '+(H.left_today?'ma még '+H.left_today+' programod van':'ma már nincs több programod'),
   pend?[' · ',h('a',{onclick:()=>go('chat')},'1 jóváhagyásra vár')]:null)),
  h('div',{class:'t-acts'},bn.level?h('div',{class:'t-stat'},tIco('clock',18),h('div',{},h('b',{},(bn.temp!=null?Math.round(bn.temp)+'°':'–')),(bn.model?'modell: '+bn.model:'modell nem fut'))):null,
   h('button',{class:'t-btn solid',onclick:()=>tModal('block',{day:H.today})},tIco('plus',18),'Blokk foglalása')));
 const pct=Math.round(H.week_hours/Math.max(1,H.week_target)*100);
 const cards=h('div',{class:'t-cards'},
  h('div',{class:'t-card dark'},h('div',{class:'lab'},tIco('clock',17),'Foglalt a héten'),h('div',{class:'big'},tN(H.week_hours),h('small',{},' / '+tN(H.week_target)+' ó')),h('div',{class:'foot'},pct+'% a munkaidőből'),tSpark(H.week_days.slice(0,5))),
  h('div',{class:'t-card'},h('div',{class:'lab'},tIco('task',17),'Nyitott teendők'),h('div',{class:'big'},String(H.tasks_open)),h('div',{class:'foot'},h('span',{class:'t-chip'},H.tasks_today+' ma'),h('span',{class:'t-chip'},H.tasks_late+' lejárt'))),
  h('div',{class:'t-card'},h('div',{class:'lab'},tIco('file',17),'Fájlok a héten'),h('div',{class:'big'},String(H.files_week)),h('div',{class:'foot'},H.files_mb+' MB (Kimenet + dokumentumok)')),
  h('div',{class:'t-card'},h('div',{class:'lab'},tIco('money',17),'Kiadás ebben a hónapban'),h('div',{class:'big'},H.money?H.money.total.toLocaleString('hu-HU')+' Ft':'–'),
   h('div',{class:'foot'},H.money?H.money.count+' tétel · '+H.money.open_invoices+' nyitott számla':'Még nincs rögzített kiadás')));
 const lanes=T_LANES.filter(([k])=>TP.homeF==='all'||k!=='naptar').map(([k,l,av])=>({key:k,label:l,av,sub:'',match:i=>i.lane===k}));
 const used=new Set(H.items.map(i=>i.lane));const rows=lanes.filter(r=>used.has(r.key)||['naptar','munka'].includes(r.key));
 const tl=h('div',{class:'t-card'},h('div',{class:'t-ch'},h('div',{},h('h3',{},'Ma az idővonalon'),h('div',{class:'sub'},'Húzd a blokkot az áthelyezéshez · most '+H.now)),
   h('div',{style:'display:flex;gap:10px'},h('div',{class:'t-seg light'},h('button',{class:TP.homeF==='all'?'on':'',onclick:()=>{TP.homeF='all';TP.dirty=true;renderHome()}},'Mind'),h('button',{class:TP.homeF==='plan'?'on':'',onclick:()=>{TP.homeF='plan';TP.dirty=true;renderHome()}},'Csak tervek')),
    h('button',{class:'t-round','aria-label':'Tervező',onclick:()=>go('planner')},tIco('arrow',18)))),
  H.items.length?tTimeline(rows,H.items.filter(i=>TP.homeF==='all'||i.lane!=='naptar'),{now:H.now,who:'Sáv',lw:innerWidth<620?120:170,rh:64,bh:40}):h('div',{class:'t-li'},'Mára még nincs blokk vagy esemény. „Blokk foglalása” → itt jelenik meg.'));
 const N=H.next[0];const nx=h('div',{class:'t-next'},h('div',{class:'t-ch',style:'margin:0'},h('div',{},h('h3',{},'Következő'),h('div',{class:'sub'},'A napod'+(st.user?'':''))),h('span',{style:'width:12px;height:12px;border-radius:50%;background:var(--t-on);opacity:.9;margin-top:6px'})),
  N?h('div',{class:'in'},h('div',{class:'meta'},N.in_min>0?(N.in_min<60?N.in_min+' perc múlva':Math.floor(N.in_min/60)+' óra '+(N.in_min%60)+' perc múlva'):'Most zajlik'),h('h2',{},N.title),
    h('div',{class:'meta'},N.start+'–'+N.end+' · '+(H.lanes[N.lane]||'')),
    h('div',{class:'btns'},h('button',{onclick:()=>tDo('/api/plan/shift',{ref:N.ref,minutes:15})},'+15 perc'),h('button',{class:'w',onclick:()=>{TP.day=N.day;go('planner')}},'Megnyitás'))):
   h('div',{class:'in'},h('div',{class:'meta'},'Ma nincs több programod.'),h('h2',{},'Szabad vagy'),h('div',{class:'btns'},h('button',{class:'w',onclick:()=>tModal('block',{day:H.today})},'Blokk foglalása'))),
  H.next.length>1?h('div',{class:'sub',style:'margin-bottom:6px'},'Utána'):null,
  H.next.slice(1).map(i=>h('div',{class:'t-after',onclick:()=>{TP.day=i.day;go('planner')}},h('b',{},i.start),h('div',{},i.title,h('small',{},(i.day!==H.today?tDate(i.day)+' · ':'')+(H.lanes[i.lane]||''))),tIco('right',18))));
 const L=(t,arr,f,empty)=>h('div',{class:'t-card'},h('div',{class:'t-ch'},h('h3',{},t)),arr.length?arr.map(f):h('div',{class:'t-li'},h('small',{},empty)));
 const bottom=h('div',{class:'t-row3'},L('Teendők',H.tasks,t=>h('div',{class:'t-li',style:'cursor:pointer',onclick:()=>go('tasks')},h('span',{},t.title,t.src?h('span',{class:'t-chip',style:'margin-left:8px;height:22px'},t.src):null),h('small',{},t.due?tDate(t.due):'')),'Nincs nyitott teendő.'),
  L('Ügyfelek',H.clients,c=>h('div',{class:'t-li'},c.name,h('small',{},c.company)),'Még nincs ügyfél.'),
  h('div',{class:'t-card'},h('div',{class:'t-ch'},h('h3',{},'Legutóbbi fájl')),h('div',{class:'t-li'},H.recent_file||h('small',{},'Még nincs fájl a Kimenetben.'))));
 tRC(v,h('div',{class:'tal'},head,cards,h('div',{class:'t-row'},tl,nx),bottom))};
RENDER.home=renderHome;
/* ---------- Tervező ---------- */
async function tLoadWeek(){TP.at.week=Date.now();try{TP.week=await tapi('/api/plan/week?day='+encodeURIComponent(TP.day||''))}catch(e){TP.week={err:e.message}}if(view==='planner'){TP.dirty=true;tPlanner()}}
function tPlanner(){const v=$('v-planner');tOn(true);if(tFresh('week',v)&&!TP.dirty)return;TP.dirty=false;if(TP.week&&Date.now()-(TP.at.week||0)>=60000)TP.week=null;if(!TP.week){tRC(v,h('div',{class:'tal'},h('div',{class:'t-head'},h('h1',{},'Tervező'))));tLoadWeek();return}
 const W=TP.week;if(W.err){tRC(v,h('div',{class:'tal'},h('h1',{},'Tervező'),h('p',{},W.err)));return}TP.day=W.sel;
 const exp=()=>{const rows=[['nap','kezdés','vége','cím','sáv','állapot']].concat(W.items.map(i=>[i.day,i.start,i.end,i.title,W.lanes[i.lane]||i.lane,i.status]));
  const csv=rows.map(r=>r.map(c=>'"'+String(c).replace(/"/g,'""')+'"').join(';')).join('\r\n');const a=h('a',{href:URL.createObjectURL(new Blob(['﻿'+csv],{type:'text/csv'})),download:'alfred-het-'+W.monday+'.csv'});document.body.appendChild(a);a.click();a.remove()};
 const head=h('div',{class:'t-head'},h('div',{},h('h1',{},'Tervező'),h('div',{class:'sub'},W.title+' · húzd a blokkot, a követői vele mozognak')),
  h('div',{class:'t-acts'},h('button',{class:'t-btn',onclick:exp},tIco('dl',18),'Hét exportálása'),h('button',{class:'t-btn solid',onclick:()=>tModal('block',{day:W.sel})},tIco('plus',18),'Blokk foglalása')));
 const wd=W.days.slice(0,5).concat(W.days.slice(5).filter(d=>d.hours>0||d.date===W.sel));
 const strip=h('div',{class:'t-days'},h('button',{class:'t-round','aria-label':'Előző hét',onclick:()=>{TP.day=tAdd(W.monday,-7);TP.week=null;tPlanner()}},tIco('left',18)),
  wd.map(d=>h('div',{class:'t-day'+(d.date===W.sel?' on':''),onclick:()=>{TP.day=d.date;TP.week=null;tPlanner()}},h('div',{class:'dn'},tDS()[wd.indexOf(d)],d.today?h('small',{},'Ma'):null),h('div',{class:'num'},String(d.num)),h('div',{class:'bar'},h('i',{style:'width:'+Math.round(d.fill*100)+'%'})))),
  h('button',{class:'t-round','aria-label':'Következő hét',onclick:()=>{TP.day=tAdd(W.monday,7);TP.week=null;tPlanner()}},tIco('right',18)));
 const F=[['all','Mind'],['naptar','Naptár'],['munka','Munka'],['ugyfel','Ügyfelek'],['szemelyes','Személyes']];
 const tools=h('div',{class:'t-tools'},strip,h('div',{class:'t-filters'},F.map(([k,l])=>h('button',{class:'f'+(TP.lane===k?' on':''),onclick:()=>{TP.lane=k;TP.dirty=true;tPlanner()}},l)),
  h('div',{class:'t-seg light'},h('button',{class:TP.mode==='tl'?'on':'',onclick:()=>{TP.mode='tl';TP.dirty=true;tPlanner()}},tIco('tl',15),' Idővonal'),h('button',{class:TP.mode==='list'?'on':'',onclick:()=>{TP.mode='list';TP.dirty=true;tPlanner()}},tIco('list',15),' Lista'))));
 const items=W.items.filter(i=>TP.lane==='all'||i.lane===TP.lane&&!(TP.lane==='munka'&&false));
 const rows=wd.map(d=>({key:d.date,label:d.name,sub:tN(d.hours)+' ó foglalt',av:tDS()[new Date(d.date+'T12:00:00').getDay()===0?6:new Date(d.date+'T12:00:00').getDay()-1],sel:d.date===W.sel,match:i=>i.day===d.date}));
 const main=TP.mode==='tl'?h('div',{class:'t-card'},tTimeline(rows,items,{now:wd.some(d=>d.today)?W.now:null,who:'Nap',lw:innerWidth<620?130:190,rh:80,bh:48,times:true,rowsMove:true}),
   h('div',{class:'t-legend'},h('span',{},h('i',{style:'background:var(--t-solid)'}),'Foglalt'),h('span',{},h('i',{style:'background:var(--t-card2);border:1.5px solid var(--t-line)'}),'Ceruzás'),
    h('span',{},h('i',{style:'background:var(--t-soft)'}),'Kész'),h('span',{},h('i',{style:'height:2px;background:var(--t-ink);opacity:.55'}),'Követi'))):
  h('div',{class:'t-card t-agenda'},wd.map(d=>{const di=items.filter(i=>i.day===d.date);return [h('div',{class:'dh'},d.name+' · '+tDate(d.date)),
   di.length?di.map(i=>h('div',{class:'t-li',style:'cursor:pointer',onclick:e=>tPop(i,e.clientX,e.clientY)},h('span',{},h('b',{},i.start+'–'+i.end+'  '),i.title),h('small',{},(W.lanes[i.lane]||'')+' · '+({booked:'foglalt',pencilled:'ceruzás',done:'kész'}[i.status])))):h('div',{class:'t-li'},h('small',{},'—'))]}));
 const Nn=W.numbers;const side=h('div',{class:'t-side'},
  h('div',{class:'t-card'},h('h3',{style:'margin:0;font-size:18px;font-weight:500'},Nn.label.split(' – ')[0]+' számokban'),h('div',{class:'sub',style:'color:var(--t-mut);font-size:13.5px'},tDate(Nn.day)),
   h('div',{class:'t-hero',style:'margin-top:14px'},'Foglalt órák',h('b',{},tN(Nn.hours)+' ó'),tN(Nn.target)+' óra munkaidőből ('+Math.round(Nn.hours/Nn.target*100)+'%)'),
   h('div',{class:'t-mini'},h('div',{},'Blokkok',h('b',{},String(Nn.sessions))),h('div',{},'Események',h('b',{},String(Nn.events))),h('div',{},'Kész',h('b',{},String(Nn.done))),h('div',{},'Ceruzás',h('b',{},String(Nn.pencilled))))),
  h('div',{class:'t-card'},h('h3',{style:'margin:0;font-size:18px;font-weight:500'},'Még van hely'),h('div',{style:'color:var(--t-mut);font-size:13.5px;margin-bottom:8px'},'Szabad órák 8 és 18 között'),
   wd.map(d=>h('div',{class:'t-free'},h('div',{class:'t-av'},tDS()[wd.indexOf(d)]||''),h('div',{class:'nm'},d.name,h('small',{},tN(d.free)+' ó szabad')),h('div',{class:'tr'},h('i',{style:'width:'+Math.round(d.free/10*100)+'%'}))))));
 tRC(v,h('div',{class:'tal'},head,tools,h('div',{class:'t-row t-row-plan'},main,side)))}
RENDER.planner=tPlanner;
/* ---------- Naptár ---------- */
async function tLoadCal(){TP.at.cal=Date.now();try{TP.cal=await tapi('/api/plan/cal?mode='+TP.calMode+'&start='+encodeURIComponent(TP.calStart||''))}catch(e){TP.cal={err:e.message}}if(view==='calendar'){TP.dirty=true;tCalendar()}}
function tCalendar(){const v=$('v-calendar');tOn(true);if(tFresh('cal',v)&&!TP.dirty)return;TP.dirty=false;if(TP.cal&&Date.now()-(TP.at.cal||0)>=60000)TP.cal=null;if(!TP.cal){tRC(v,h('div',{class:'tal'},h('div',{class:'t-head'},h('h1',{},'Naptár'))));tLoadCal();return}
 const C=TP.cal;if(C.err){tRC(v,h('div',{class:'tal'},h('h1',{},'Naptár'),h('p',{},C.err)));return}
 const ref=C.ref||C.today,rd=new Date(ref+'T12:00:00'),title=rd.getFullYear()+'. '+['január','február','március','április','május','június','július','augusztus','szeptember','október','november','december'][rd.getMonth()];
 const nav=k=>{TP.calStart=tAdd(ref,k*(TP.calMode==='week'?7:30));TP.cal=null;tCalendar()};
 const nEv=C.items.filter(i=>i.lane==='naptar'&&i.kind!=='reminder').length;
 const head=h('div',{class:'t-head'},h('div',{},h('h1',{},'Naptár'),h('div',{class:'sub'},title+' · '+nEv+' esemény és '+(C.items.length-nEv)+' blokk/emlékeztető '+(TP.calMode==='week'?'ezen a héten':'ebben a nézetben'))),
  h('div',{class:'t-acts'},h('button',{class:'t-round','aria-label':'Előző',onclick:()=>nav(-1)},tIco('left',18)),h('button',{class:'t-btn',onclick:()=>{TP.calStart='';TP.cal=null;tCalendar()}},'Ma'),
   h('button',{class:'t-round','aria-label':'Következő',onclick:()=>nav(1)},tIco('right',18)),
   h('div',{class:'t-seg light'},h('button',{class:TP.calMode==='week'?'on':'',onclick:()=>{TP.calMode='week';TP.cal=null;tCalendar()}},'Hét'),h('button',{class:TP.calMode==='month'?'on':'',onclick:()=>{TP.calMode='month';TP.cal=null;tCalendar()}},'Hónap')),
   h('button',{class:'t-btn solid',onclick:()=>tModal('event',{day:ref})},tIco('plus',18),'Esemény')));
 let body;
 if(TP.calMode==='week'){const H0=7,H1=22,PX=48,g=h('div',{class:'t-cal'});g.appendChild(h('div',{class:'tc-h tc-corner'}));
  const days=[...Array(7)].map((_,k)=>tAdd(C.start,k));
  for(const [k,d] of days.entries())g.appendChild(h('div',{class:'tc-h'+(d===C.today?' today':'')},tDS()[k],h('b',{},String(+d.slice(8)))));
  const hrs=h('div',{class:'tc-hrs'});for(let hh=H0;hh<H1;hh++)hrs.appendChild(h('div',{class:'tc-c tc-hr',style:'border:0'},String(hh).padStart(2,'0')+':00'));g.appendChild(hrs);
  for(const d of days){const col=h('div',{class:'tc-col'});for(let hh=H0;hh<H1;hh++)col.appendChild(h('div',{class:'tc-c',ondblclick:()=>tModal('event',{day:d,start:String(hh).padStart(2,'0')+':00'})}));
   /* egyidejű elemek egymás mellé: átfedő csoportonként oszlopok */
   const di=C.items.filter(i=>i.day===d&&!i.allday).sort((a,b)=>tM(a.start)-tM(b.start)),colOf={},grp={};let g0=[],gEnd=-1,gid=0;
   for(const it of di){if(tM(it.start)>=gEnd){gid++;gEnd=-1;g0=[]}let k=g0.findIndex(e=>e<=tM(it.start));if(k<0){k=g0.length;g0.push(0)}g0[k]=tM(it.end);colOf[it.ref]=k;grp[it.ref]=gid;gEnd=Math.max(gEnd,tM(it.end));
    for(const r of Object.keys(grp))if(grp[r]===gid)colOf[r+'#n']=g0.length}
   for(const it of di){const s=Math.max(H0*60,tM(it.start)),e=Math.min(H1*60,tM(it.end));if(e<=s)continue;const n=colOf[it.ref+'#n']||1,k=colOf[it.ref]||0;
    const ev=h('div',{class:'t-ev '+it.status+(it.movable===false?' ext':''),style:'top:'+((s-H0*60)/60*PX)+'px;height:'+Math.max(22,(e-s)/60*PX-3)+'px;left:calc('+(k/n*100)+'% + 3px);right:auto;width:calc('+(100/n)+'% - 6px)',title:it.title},it.title,(e-s)>=45?h('small',{},it.start+'–'+it.end+' · '+((TP.home&&TP.home.lanes)||{naptar:'Naptár',munka:'Munka',ugyfel:'Ügyfelek',szemelyes:'Személyes',iroda:'Iroda'})[it.lane]):null);
    tCalDrag(ev,it,days,PX,H0);col.appendChild(ev)}
   if(d===C.today){const nm=tM(C.now);if(nm>=H0*60&&nm<=H1*60)col.appendChild(h('div',{class:'t-now',style:'left:0;right:0;width:auto;height:2px;top:'+((nm-H0*60)/60*PX)+'px;bottom:auto'}))}
   g.appendChild(col)}
  body=h('div',{class:'t-card'},h('div',{class:'t-tl',tabindex:'0',role:'region','aria-label':'Napi idővonal'},g),h('div',{class:'t-legend'},'Dupla kattintás egy üres sávra: új esemény · húzd az eseményt az áthelyezéshez (15 perces lépésben)'))}
 else{const m=rd.getMonth();body=h('div',{class:'t-card'},h('div',{class:'t-month'},T_DS.map(d=>h('div',{style:'font-size:13px;color:var(--t-mut);padding:0 6px'},d)),
  [...Array(42)].map((_,k)=>{const d=tAdd(C.start,k),di=C.items.filter(i=>i.day===d);return h('div',{class:'md'+(new Date(d+'T12:00:00').getMonth()!==m?' out':'')+(d===C.today?' today':''),onclick:()=>{TP.calStart=d;TP.calMode='week';TP.cal=null;tCalendar()}},
   h('b',{},String(+d.slice(8))),di.slice(0,3).map(i=>h('div',{class:'e '+i.status},i.start+' '+i.title)),di.length>3?h('div',{style:'font-size:12px;color:var(--t-mut);margin-top:4px'},'+'+(di.length-3)+' további'):null)})))}
 tRC(v,h('div',{class:'tal'},head,body));
 if(TP.calMode==='week'&&innerWidth<820){const tl=v.querySelector('.t-tl'),td=v.querySelector('.t-cal .tc-h.today');if(tl&&td)tl.scrollLeft=Math.max(0,td.offsetLeft-60)}}
function tCalDrag(ev,it,days,PX,H0){let st=null;
 ev.onpointerdown=e=>{if(e.button)return;if(it.movable===false){tPop(it,e.clientX,e.clientY);return}st={x:e.clientX,y:e.clientY,moved:false,t:parseFloat(ev.style.top),cw:ev.parentElement.getBoundingClientRect().width};ev.setPointerCapture(e.pointerId)};
 ev.onpointermove=e=>{if(!st)return;const dy=e.clientY-st.y,dx=e.clientX-st.x;if(!st.moved&&Math.abs(dx)+Math.abs(dy)<5)return;st.moved=true;ev.style.top=(st.t+Math.round(dy/(PX/4))*(PX/4))+'px';ev.style.transform='translateX('+(Math.round(dx/st.cw)*st.cw)+'px)';ev.style.zIndex=5};
 ev.onpointerup=e=>{const s=st;st=null;if(!s)return;if(!s.moved){tPop(it,e.clientX,e.clientY);return}
  const dm=Math.round((e.clientY-s.y)/(PX/4))*15,dd=Math.round((e.clientX-s.x)/s.cw),di=days.indexOf(it.day),day=days[Math.max(0,Math.min(6,di+dd))];
  const start=tHM(Math.max(0,Math.min(1440-(tM(it.end)-tM(it.start)),tM(it.start)+dm)));if(!dm&&day===it.day){tReload();return}tDo('/api/plan/move',{ref:it.ref,day,start})}}
RENDER.calendar=tCalendar;
'''
