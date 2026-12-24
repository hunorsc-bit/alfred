"""Z2 (#84) felület: Gép és ügynökök → Kézikönyv. A docs/kezikonyv.md, telepites.md és hibaelharitas.md olvasása a
gépen és telefonon, kereséssel. Saját, szűk Markdown-megjelenítő: minden szöveg textContent-tel (h()), külső link
csak https (safeUrl), a belső .md-hivatkozás a megfelelő fülre vált. Csak olvas (GET /api/manual)."""

Z2_CSS = r'''
#v-manual{max-width:860px;margin:0 auto;padding:16px}
.z2-bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:0 0 12px}
.z2-tabs{display:flex;gap:4px;flex-wrap:wrap}
.z2-tabs button{font:inherit;font-size:14px;padding:6px 12px;border-radius:8px;border:1px solid var(--line);background:var(--surf);color:var(--ink);cursor:pointer;min-height:36px}
.z2-tabs button[aria-pressed="true"]{font-weight:700;border-width:2px;border-color:var(--acc)}
.z2-q{flex:1 1 180px;min-width:0;font:inherit;font-size:14px;padding:8px 10px;border-radius:8px;border:1px solid var(--line);background:var(--surf);color:var(--ink);min-height:36px}
.z2-doc{font-size:15px;line-height:1.55;color:var(--ink);overflow-wrap:anywhere}
.z2-doc h2{font-size:22px;margin:4px 0 10px}.z2-doc h3{font-size:18px;margin:22px 0 8px;padding-top:10px;border-top:1px solid var(--line)}
.z2-doc h4{font-size:16px;margin:16px 0 6px}.z2-doc p{margin:6px 0}.z2-doc ul,.z2-doc ol{margin:6px 0;padding-left:22px}
.z2-doc li{margin:3px 0}.z2-doc code{font-family:ui-monospace,Consolas,monospace;font-size:.92em;padding:1px 4px;border-radius:4px;background:var(--surf2,var(--surf));border:1px solid var(--line)}
.z2-doc .z2-quote{color:var(--dim);font-size:13px;border-left:3px solid var(--line);padding-left:10px}
.z2-tw{overflow-x:auto;margin:8px 0;max-width:100%}.z2-tw:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.z2-doc table{border-collapse:collapse;font-size:13px;min-width:100%}.z2-doc th,.z2-doc td{border:1px solid var(--line);padding:5px 7px;text-align:left;vertical-align:top}
.z2-doc th{background:var(--surf)}
.z2-doc pre{white-space:pre-wrap;font-family:ui-monospace,Consolas,monospace;font-size:13px;padding:8px;border-radius:8px;border:1px solid var(--line);background:var(--surf)}
.z2-doc a,.z2-doc .z2-in{color:var(--acc);text-decoration:underline;background:none;border:0;padding:0;font:inherit;cursor:pointer}
.z2-none{color:var(--dim)}
@media (max-width:600px){#v-manual{padding:12px}.z2-doc{font-size:15px}.z2-doc table{font-size:12px}}
@media (pointer:coarse){.z2-tabs button,.z2-q{min-height:44px}}
'''

Z2_JS = r'''
/* ===== Z2: Kézikönyv nézet ===== */
const Z2={d:undefined,part:'kezikonyv',q:'',err:''};
const Z2F={'kezikonyv.md':'kezikonyv','telepites.md':'telepites','hibaelharitas.md':'hibaelharitas'};
function z2Inline(s){const out=[];const re=/(`[^`]+`|\*\*[^*]+\*\*|\*[^*\s][^*]*\*|\[[^\]]+\]\([^)\s]+\))/g;let i=0,m;
 while((m=re.exec(s))){if(m.index>i)out.push(s.slice(i,m.index));const t=m[0];
  if(t[0]==='`')out.push(h('code',{},t.slice(1,-1)));
  else if(t.startsWith('**'))out.push(h('strong',{},t.slice(2,-2)));
  else if(t[0]==='*')out.push(h('em',{},t.slice(1,-1)));
  else{const lm=/^\[([^\]]+)\]\(([^)]+)\)$/.exec(t);const lab=lm[1],url=lm[2];const f=url.split('#')[0].split('/').pop();
   if(Z2F[f])out.push(h('button',{type:'button',class:'z2-in',onclick:()=>{Z2.part=Z2F[f];Z2.q='';z2Draw()}},lab));
   else{const u=safeUrl(url);out.push(u?h('a',{href:u,target:'_blank',rel:'noopener noreferrer'},lab):lab)}}
  i=m.index+t.length}
 if(i<s.length)out.push(s.slice(i));return out}
function z2Cells(l){return l.trim().replace(/^\|/,'').replace(/\|$/,'').split(/(?<!\\)\|/).map(c=>c.trim().replace(/\\\|/g,'|'))}
function z2Md(text){const L=text.split('\n'),out=[];let i=0;
 while(i<L.length){const l=L[i];
  if(!l.trim()){i++;continue}
  if(l.startsWith('```')){const b=[];i++;while(i<L.length&&!L[i].startsWith('```'))b.push(L[i++]);i++;out.push(h('pre',{},b.join('\n')));continue}
  const hm=/^(#{1,4})\s+(.*)$/.exec(l);if(hm){out.push(h('h'+Math.min(hm[1].length+1,4),{},...z2Inline(hm[2])));i++;continue}
  if(l.startsWith('>')){const b=[];while(i<L.length&&L[i].startsWith('>'))b.push(L[i++].replace(/^>\s?/,''));out.push(h('p',{class:'z2-quote'},...z2Inline(b.join(' '))));continue}
  if(l.trim().startsWith('|')){const rows=[];while(i<L.length&&L[i].trim().startsWith('|'))rows.push(L[i++]);
   const head=z2Cells(rows[0]),body=rows.slice(1).filter(r=>!/^\s*\|?\s*:?-{2,}/.test(r)).map(z2Cells);
   out.push(h('div',{class:'z2-tw',tabindex:'0',role:'region','aria-label':'Táblázat: '+head.join(', ')},h('table',{},h('thead',{},h('tr',{},...head.map(c=>h('th',{},...z2Inline(c))))),
    h('tbody',{},...body.map(r=>h('tr',{},...r.map(c=>h('td',{},...z2Inline(c)))))))));continue}
  if(/^\s*([-*]|\d+\.)\s+/.test(l)){const ord=/^\s*\d+\./.test(l);const items=[];
   while(i<L.length&&(/^\s*([-*]|\d+\.)\s+/.test(L[i])||(/^\s{2,}\S/.test(L[i])&&items.length))){const x=L[i++];
    if(/^\s*([-*]|\d+\.)\s+/.test(x))items.push(x.replace(/^\s*([-*]|\d+\.)\s+/,''));else items[items.length-1]+=' '+x.trim()}
   out.push(h(ord?'ol':'ul',{},...items.map(t=>h('li',{},...z2Inline(t)))));continue}
  const b=[];while(i<L.length&&L[i].trim()&&!/^(#{1,4}\s|>|\s*\||```|\s*([-*]|\d+\.)\s)/.test(L[i]))b.push(L[i++].trim());
  out.push(h('p',{},...z2Inline(b.join(' '))))}
 return out}
function z2Filter(text,q){if(!q)return text;const n=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');const qq=n(q);
 const secs=text.split(/\n(?=#{2,3} )/);const hit=secs.filter(s=>n(s).includes(qq));return hit.join('\n\n')}
async function z2Load(){try{Z2.d=await xapi('/api/manual');Z2.err=''}catch(e){Z2.d=null;Z2.err=e.message}z2Draw()}
function z2Draw(){const v=$('v-manual');if(!v)return;const D=Z2.d;v.replaceChildren();
 if(D===undefined){v.appendChild(h('p',{class:'z2-none'},'Betöltés…'));z2Load();return}
 if(!D){v.append(h('p',{class:'z2-none',role:'alert'},'Nem sikerült betölteni: '+Z2.err),xBtn('Újra',()=>{Z2.d=undefined;z2Draw()},'ghost'));return}
 const parts=D.parts||[];if(!parts.some(p=>p.id===Z2.part)&&parts.length)Z2.part=parts[0].id;
 const cur=parts.find(p=>p.id===Z2.part);
 const q=h('input',{class:'z2-q',type:'search',placeholder:'Keresés a kézikönyvben…','aria-label':'Keresés a kézikönyvben',value:Z2.q});
 let t=null;q.addEventListener('input',()=>{clearTimeout(t);t=setTimeout(()=>{Z2.q=q.value.trim();z2Body()},250)});
 v.appendChild(h('div',{class:'z2-bar'},h('div',{class:'z2-tabs',role:'group','aria-label':'Dokumentum'},...parts.map(p=>h('button',{type:'button','aria-pressed':String(p.id===Z2.part),
  onclick:()=>{Z2.part=p.id;z2Draw()}},p.title))),q));
 const doc=h('div',{class:'z2-doc',id:'z2-doc'});v.appendChild(doc);
 function z2Body(){const txt=cur?z2Filter(cur.text,Z2.q):'';doc.replaceChildren(...(txt?z2Md(txt):[h('p',{class:'z2-none'},cur?'Nincs találat erre: '+Z2.q:'Nincs kézikönyv a csomagban.')]))}
 z2Body()}
(()=>{VIEWS.push(['manual','Kézikönyv','kb']);
 const s=document.createElement('section');s.className='view o63';s.id='v-manual';$('v-home').after(s);
 const b=h('button',{class:'nb nsec',id:'nb-manual','aria-label':'Kézikönyv',onclick:()=>go('manual')},ico('kb',21),h('span',{class:'tip'},'Kézikönyv'));
 const m=$('nb-more');if(m)m.parentNode.insertBefore(b,m);else{const n=$('navs');if(n)n.appendChild(b)}})();
RENDER.manual=z2Draw;
'''
