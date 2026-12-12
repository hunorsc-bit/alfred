"""UI-80 F6: nézetmódok – a vászon öt iránya (terv F6, A3 = HUD).

- Kijelző mód = Jarvis HUD (`hud80`, ez nyílik induláskor): Alfréd középen a fő számmal (Rád vár), körben a fő ügynökök,
  bal oldalt rendszer és figyelők, jobb oldalt Rád vár és az aktív ügynök, alul F1–F8 (a főoldal 8 gyorsgombja).
- Napilap (`paper`, Ma › Összefoglalók): reggeli/esti kiadás; rovatok = ügynökök egy mondatos jelentései; figyelő-hírszalag.
- Beszélgetés-első (`talk`, Beszélgetés › Alfréd): nagy kérésmező @ügynök-megszólítással, „Most történik” folyam,
  áttekintő kártya küldés előtt (várható ügynök, eszköz, kockázat), író kérésnél 30 mp-es visszavonás a küldés előtt.
- Csapatszoba (`squad`): Gamepad API; LB/RB csapatváltás, bal kar/irányok ügynökválasztás, A/B/X/Y = a kiválasztott
  ügynök 4 feladata, Vissza (View) gomb kilép. Billentyűzettel: nyilak, Q/E, 1–4, Esc.
- Minden mód ugyanazt az adatot mutatja, mint a főoldal (ugyanaz a csempe-gyorsítótár, Rád vár, /api/agents80); Esc/B kilép.
Kitalált adat nincs: ahol nincs adat, ott „nincs adat” áll. Külső szöveg csak textContent-tel kerül ki.
"""
import json
import re

from .commands import CATALOG
from .roster import owner_of
from .ui80_agents import AGENTS80

_PH = re.compile(r"<[^>]*>|\[[^\]]*\]|\b[A-ZÁÉÍÓÖŐÚÜŰ][A-ZÁÉÍÓÖŐÚÜŰ0-9_-]+\b")
_IDS = {a["id"] for a in AGENTS80}


def _task(pat: str, example: str, risk: str):
    """Katalógus-sor → [felirat, szöveg, súgó|None, kockázat]. Súgó None = azonnal küldhető (csak olvasó, kitöltendő rész nélkül)."""
    m = _PH.search(pat)
    label = re.sub(r"…(?:[\s.,:;]*…)+", "…", _PH.sub("…", pat)).strip()
    if len(label) > 34:
        label = label[:33].rstrip() + "…"
    if m is None and risk == "read":
        return [label, example, None, risk]                # a példamondatot ismeri fel biztosan az útválasztó
    text = pat[:m.start()] if m else pat
    if not text.strip():
        text = ""
    return [label, text, "pl. " + example, risk]


def _squad() -> dict:
    """Ügynökönként legfeljebb 4 feladat a parancskatalógusból (a gazdát az eszköz dönti el; romboló és /parancs nincs benne)."""
    out = {}
    for ag, _cat, pat, ex, _desc, tool, risk in CATALOG:
        if risk == "destructive" or tool.startswith("command:"):
            continue
        own = owner_of(tool) or ag
        own = own if own in _IDS else ag
        if own not in _IDS:
            continue
        lst = out.setdefault(own, [])
        if len(lst) < 4 and all(t[4] != tool for t in lst):
            lst.append(_task(pat, ex, risk) + [tool])
    return {k: [t[:4] for t in v] for k, v in out.items()}


SQUAD80 = _squad()
TEAMS80 = [{"id": a["id"], "name": a["name"], "members": [a["id"]] + [b["id"] for b in AGENTS80 if b["lead"] == a["name"] and b["cat"] == "al"]}
           for a in AGENTS80 if a["cat"] == "fo"]
TEAMS80.append({"id": "allando", "name": "Állandó", "members": [a["id"] for a in AGENTS80 if a["cat"] == "allando"]})


def route_preview(app, text) -> dict:
    """GET /api/route80 – a küldés előtti áttekintő kártyához: a várható ügynök, eszköz és kockázat.
    Modellhívás nincs (a szabályalapú útválasztó fut, LLM nélkül), és semmi nem indul el."""
    from .router import Router
    t = str(text or "").strip()[:500]
    if not t:
        return {"kind": "empty"}
    a = app.alfred
    r = Router(a.router.registry, None, a.clock).route(t)
    names = {x["id"]: x["name"] for x in AGENTS80}
    out = {"kind": r.kind, "tool": "", "agent": "alfred", "risk": "read", "desc": "", "note": r.note or ""}
    if r.kind == "intent":
        out["tool"] = r.name
        out["agent"] = owner_of(r.name) or "alfred"
        try:
            tl = a.toolbox.get(r.name)
            out["risk"], out["desc"] = tl.risk, tl.description[:160]
        except Exception:
            out["risk"] = "unknown"                       # nem eszköztári lépés (pl. levélírás): a felület óvatosan kezeli
    elif r.kind == "agent":
        out["agent"] = r.name if r.name in names else "alfred"
    elif r.kind == "command":
        out["desc"] = "parancs: /" + r.name
    out["agent_name"] = names.get(out["agent"], out["agent"])
    return out


M80_CSS = r'''
/* UI-80 F6: nézetmódok */
.m80{display:flex;flex-direction:column;gap:16px}
.m80-bar{display:flex;gap:6px;flex-wrap:wrap;align-items:center}
.m80-bar button{min-height:40px;padding:0 14px;border-radius:999px;border:1px solid var(--line);background:var(--surf);color:var(--ink);font:inherit;font-size:var(--fs-s);font-weight:600;cursor:pointer}
.m80-bar button.on{background:var(--acc);color:var(--on-acc);border-color:var(--acc)}
.m80-bar button:focus-visible,.m80 button:focus-visible,.m80 textarea:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.m80-esc{margin-left:auto;font-size:var(--fs-xs);color:var(--dim)}
.m80-src{font-size:var(--fs-xs);color:var(--dim);margin-top:auto;padding-top:8px}
/* Jarvis HUD */
.m80-hud{--hc:var(--hud-c);--hg:var(--hud-g);--ha:var(--hud-a);--hr:var(--hud-r);--ht:var(--hud-t);--hdim:var(--hud-dim);--hl:rgba(62,230,255,.28);
 background:radial-gradient(ellipse at 50% 30%,var(--hud-bg0) 0,var(--hud-bg1) 55%,var(--hud-bg2) 100%);color:var(--ht);border-radius:var(--r);padding:16px;gap:14px}
.m80-hud .m80-bar button{background:rgba(62,230,255,.06);color:var(--ht);border-color:var(--hl)}
.m80-hud .m80-bar button.on{background:var(--hc);color:var(--hud-on);border-color:var(--hc)}
.m80-hud .m80-esc,.m80-hud .m80-src{color:var(--hdim)}
.m80-hg{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.5fr) minmax(0,1fr);gap:14px;align-items:stretch}
.m80-pn{border:1px solid var(--hl);border-radius:12px;padding:14px;background:rgba(2,20,28,.55);display:flex;flex-direction:column;gap:10px;min-width:0}
.m80-pn h3{margin:0;font-size:var(--fs-xs);letter-spacing:.14em;text-transform:uppercase;color:var(--hc);font-weight:700}
.m80-kv{display:flex;justify-content:space-between;gap:8px;font-size:var(--fs-s)}.m80-kv b{font-weight:700}
.m80-chips{display:flex;flex-wrap:wrap;gap:6px}
.m80-chip{display:inline-flex;align-items:center;gap:6px;font-size:var(--fs-xs);padding:4px 9px;border-radius:999px;border:1px solid var(--hl)}
.m80-chip::before{content:"";width:7px;height:7px;border-radius:50%;background:var(--hdim)}
.m80-chip[data-st=fresh]::before,.m80-orb[data-st=ok] i{background:var(--hg)}
.m80-chip[data-st=stale]::before,.m80-orb[data-st=limited] i{background:var(--ha)}
.m80-chip[data-st=error]::before,.m80-orb[data-st=error] i{background:var(--hr)}
.m80-ring{position:relative;aspect-ratio:1/1;max-height:440px;width:100%;margin:0 auto}
.m80-ring::before{content:"";position:absolute;inset:14%;border-radius:50%;border:1px dashed var(--hl)}
.m80-core{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:42%;aspect-ratio:1/1;border-radius:50%;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;
 border:2px solid var(--hc);box-shadow:0 0 28px rgba(62,230,255,.35),inset 0 0 22px rgba(62,230,255,.18);background:rgba(2,20,28,.8);cursor:pointer;color:var(--ht);font:inherit;padding:6px}
.m80-core small{font-size:var(--fs-xs);letter-spacing:.2em;color:var(--hc);text-transform:uppercase}
.m80-core b{font-size:clamp(34px,6vw,56px);line-height:1;font-weight:700}
.m80-core span{font-size:var(--fs-xs);color:var(--hdim)}
.m80-orb{position:absolute;transform:translate(-50%,-50%);width:26%;min-height:44px;padding:6px 8px;border-radius:12px;border:1px solid var(--hl);background:rgba(2,20,28,.85);color:var(--ht);font:inherit;cursor:pointer;display:flex;flex-direction:column;align-items:center;gap:2px;text-align:center}
.m80-orb b{font-size:var(--fs-s)}.m80-orb span{font-size:var(--fs-xs);color:var(--hdim);display:flex;align-items:center;gap:5px}
.m80-orb i{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--hdim)}
.m80-orb em{font-style:normal;font-size:var(--fs-xs);color:var(--hc);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:100%}
.m80-rv{display:flex;flex-direction:column;gap:8px}
.m80-rv article{display:flex;flex-direction:column;gap:4px;padding:8px 10px;border-radius:8px;border:1px solid var(--hl)}
.m80-rv .k{font-size:var(--fs-xs);letter-spacing:.12em;color:var(--hc)}.m80-rv .t{font-size:var(--fs-s)}
.m80-rv .b{display:flex;gap:8px;flex-wrap:wrap}
.m80-hud .d80-pri,.m80-hud .d80-link{color:var(--ht)}
.m80-fk{display:grid;grid-template-columns:repeat(8,minmax(0,1fr));gap:8px}
.m80-fk button{min-height:52px;border-radius:10px;border:1px solid var(--hl);background:rgba(62,230,255,.06);color:var(--ht);font:inherit;cursor:pointer;display:flex;flex-direction:column;align-items:flex-start;justify-content:center;gap:2px;padding:6px 10px;text-align:left;min-width:0}
.m80-fk kbd{font:600 var(--fs-xs)/1 ui-monospace,Menlo,monospace;color:var(--hc)}
.m80-fk b{font-size:var(--fs-s);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:100%}
@media (hover:hover){.m80-fk button:hover,.m80-orb:hover{background:rgba(62,230,255,.14)}}
/* Napilap */
.m80-paper{background:var(--surf);border:1px solid var(--line);border-radius:var(--r);padding:20px 24px;font-family:Georgia,"Times New Roman",serif;color:var(--ink)}
.m80-mast{text-align:center;border-bottom:3px double var(--line);padding-bottom:10px}
.m80-mast h1{font-family:inherit;margin:0;font-size:clamp(30px,5vw,40px);letter-spacing:.04em;font-weight:700}
.m80-mast p{margin:6px 0 0;font-size:var(--fs-s);color:var(--dim);font-family:inherit}
.m80-lead{border-bottom:1px solid var(--line);padding:6px 0 14px}
.m80-lead h2{font-family:inherit;margin:0 0 6px;font-size:clamp(24px,4vw,30px);line-height:1.15}
.m80-lead p{margin:0;font-size:var(--fs-m);color:var(--dim)}
.m80-cols{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:0}
.m80-col{padding:12px 14px;border-right:1px solid var(--line);border-bottom:1px solid var(--line);display:flex;flex-direction:column;gap:6px;min-width:0;background:none;color:inherit;font:inherit;text-align:left;cursor:pointer;border-top:0;border-left:0}
.m80-col:nth-child(4n){border-right:0}
.m80-col small{font-family:system-ui,sans-serif;font-size:var(--fs-xs);letter-spacing:.1em;text-transform:uppercase;color:var(--acc-ink)}
.m80-col p{margin:0;font-size:var(--fs-m);line-height:1.4;overflow-wrap:anywhere}
.m80-col .m80-src{font-family:system-ui,sans-serif}
.m80-tick{display:flex;gap:10px;overflow-x:auto;padding:10px 0 2px;font-family:system-ui,sans-serif;scrollbar-width:thin}
.m80-tick>span{flex:none;font-size:var(--fs-xs);padding:4px 10px;border-radius:999px;border:1px solid var(--line);white-space:nowrap}
.m80-tick>span b{margin-right:4px}
/* Beszélgetés-első */
.m80-ask{display:flex;flex-direction:column;gap:10px;background:var(--surf);border:1px solid var(--line);border-radius:var(--r);padding:16px;box-shadow:var(--shadow)}
.m80-ask textarea{width:100%;box-sizing:border-box;min-height:120px;resize:vertical;border:1px solid var(--line);border-radius:var(--r-s);background:var(--surf2);color:var(--ink);font:inherit;font-size:var(--fs-l);padding:12px 14px}
.m80-row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.m80-pill{min-height:40px;padding:0 12px;border-radius:999px;border:1px solid var(--line);background:var(--surf2);color:var(--ink);font:inherit;font-size:var(--fs-s);cursor:pointer}
.m80-pri{min-height:44px;padding:0 20px;border:0;border-radius:var(--r-s);background:var(--acc);color:var(--on-acc);font:inherit;font-weight:700;cursor:pointer}
.m80-sec{min-height:44px;padding:0 16px;border-radius:var(--r-s);border:1px solid var(--line);background:var(--surf);color:var(--ink);font:inherit;font-weight:600;cursor:pointer}
.m80-rev{border:1px solid var(--line);border-left:4px solid var(--acc);border-radius:var(--r-s);padding:12px 14px;background:var(--surf);display:flex;flex-direction:column;gap:8px}
.m80-rev dl{display:grid;grid-template-columns:auto 1fr;gap:4px 12px;margin:0;font-size:var(--fs-s)}.m80-rev dt{color:var(--dim)}.m80-rev dd{margin:0;overflow-wrap:anywhere}
.m80-rev[data-risk=write],.m80-rev[data-risk=external],.m80-rev[data-risk=unknown]{border-left-color:var(--warn)}
.m80-feed{display:flex;flex-direction:column;gap:0;background:var(--surf);border:1px solid var(--line);border-radius:var(--r);padding:6px 16px}
.m80-feed h3{margin:10px 0 6px;font-size:var(--fs-m)}
.m80-feed li{list-style:none;display:flex;gap:10px;padding:8px 0;border-top:1px solid var(--line);font-size:var(--fs-s)}
.m80-feed ul{margin:0;padding:0}.m80-feed time{color:var(--dim);flex:none;min-width:44px}
/* Csapatszoba */
.m80-teams{display:flex;gap:6px;overflow-x:auto;align-items:center}
.m80-teams button{flex:none}
.m80-sq{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);gap:16px;align-items:start}
.m80-ags{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
.m80-ag{min-height:72px;border-radius:var(--r-s);border:1px solid var(--line);background:var(--surf);color:var(--ink);font:inherit;text-align:left;padding:10px 12px;cursor:pointer;display:flex;flex-direction:column;gap:2px;min-width:0}
.m80-ag.on{border-color:var(--acc);box-shadow:0 0 0 2px var(--acc)}
.m80-ag b{font-size:var(--fs-m)}.m80-ag span{font-size:var(--fs-xs);color:var(--dim)}
.m80-tasks{background:var(--surf);border:1px solid var(--line);border-radius:var(--r);padding:14px;display:flex;flex-direction:column;gap:8px}
.m80-tasks h3{margin:0;font-size:var(--fs-l)}
.m80-task{display:flex;align-items:center;gap:10px;min-height:48px;border-radius:var(--r-s);border:1px solid var(--line);background:var(--surf2);color:var(--ink);font:inherit;text-align:left;padding:6px 10px;cursor:pointer}
.m80-task kbd{flex:none;width:28px;height:28px;border-radius:50%;display:grid;place-items:center;font:700 var(--fs-s)/1 system-ui,sans-serif;color:var(--on-strong)}
.m80-task kbd.A{background:var(--pad-a)}.m80-task kbd.B{background:var(--pad-b)}.m80-task kbd.X{background:var(--pad-x)}.m80-task kbd.Y{background:var(--pad-y)}
.m80-task small{display:block;color:var(--dim);font-size:var(--fs-xs)}
.m80-help{font-size:var(--fs-xs);color:var(--dim);display:flex;gap:6px 14px;flex-wrap:wrap}
@media (max-width:1100px){.m80-hg{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.m80-hg>.m80-mid{grid-column:1/-1;order:-2}.m80-hg>.m80-rp{order:-1}.m80-cols{grid-template-columns:repeat(2,minmax(0,1fr))}.m80-col:nth-child(4n){border-right:1px solid var(--line)}.m80-col:nth-child(2n){border-right:0}}
@media (max-width:640px){.m80-hg,.m80-sq{grid-template-columns:minmax(0,1fr)}.m80-fk{grid-template-columns:repeat(4,minmax(0,1fr))}.m80-cols{grid-template-columns:minmax(0,1fr)}.m80-col{border-right:0!important}
 .m80-paper{padding:14px}.m80-ags{grid-template-columns:repeat(2,minmax(0,1fr))}.m80-esc{display:none}.m80-orb{width:30%;padding:4px}.m80-orb em{display:none}.m80-hud{padding:12px}}
@media (prefers-reduced-motion:reduce){.m80 *{transition:none!important;animation:none!important}}
'''

M80_JS = (
    "\n/* ---------- UI-80 F6: nézetmódok ---------- */\n"
    "const SQUAD80=" + json.dumps(SQUAD80, ensure_ascii=False, separators=(",", ":"))
    + ",TEAMS80=" + json.dumps(TEAMS80, ensure_ascii=False, separators=(",", ":"))
    + ",AG80X=" + json.dumps({a["id"]: {"name": a["name"], "role": a["role"], "cat": a["cat"]} for a in AGENTS80}, ensure_ascii=False, separators=(",", ":"))
    + ";\n" + r'''
const M80={ag:null,agt:0,radt:0,team:0,sel:0,txt:'',hint:'',pick:'',pv:null,hold:null,prev:{},start:'hud80'};
const M80MODES=[['hud80','Kijelző'],['home','Csempék'],['paper','Napilap'],['talk','Beszélgetés-első'],['squad','Csapatszoba']];
const M80IDS=['radvar','ugynokok','napom','idojaras','arfolyam','levelek','figyelok','gep','hirek'];
const M80ST={ok:'KÉSZ',limited:'KORLÁTOZVA',error:'HIBA',sleeping:'ALSZIK',soon:'HAMAROSAN'};
const M80RISK={read:'csak olvas',write:'ír (helyben)',external:'kimenő lépés',destructive:'töröl',unknown:'nem eszköztári lépés'};
w11View('hud80','Kijelző mód','hud80',['M3 5h18v11H3z','M8 20h8','M12 16v4','M9 10.5a3 3 0 1 0 6 0 3 3 0 0 0-6 0']);
w11View('paper','Napilap','paper',['M4 5h13v14H6a2 2 0 0 1-2-2z','M17 8h3v9a2 2 0 0 1-2 2','M7 9h7M7 12h7M7 15h4']);
w11View('talk','Beszélgetés-első','talk',['M4 5h16v11H9l-5 4z','M8 10h8']);
w11View('squad','Csapatszoba','squad',['M6 12h4M8 10v4','M15 11h.01M17 13h.01','M7 7h10a5 5 0 0 1 5 5v1a4 4 0 0 1-7 2.6L14 15h-4l-1 .6A4 4 0 0 1 2 13v-1a5 5 0 0 1 5-5z']);
const m80D=id=>{const t=T70.data[id];return t&&t.state!=='error'&&t.data?t.data:null};
const m80Src=(id,ag,src)=>h('div',{class:'m80-src'},[ag,H80SRC[src]||src,typeof h80Age==='function'?h80Age(id):''].filter(Boolean).join(' · '));
function m80Bar(cur){return h('nav',{class:'m80-bar','aria-label':'Nézetmód'},M80MODES.map(([id,l])=>h('button',{class:id===cur?'on':'','aria-current':id===cur?'page':false,onclick:()=>go(id)},l)),
 h('span',{class:'m80-esc'},'Esc / B: vissza a csempékhez'))}
async function m80Load(force){const now=Date.now(),jobs=[];
 for(const id of M80IDS)if(force||!T70.at[id]||now-T70.at[id]>30000){T70.at[id]=now;jobs.push(xapi('/api/tiles/'+id).then(d=>{T70.data[id]=d}).catch(e=>{T70.data[id]={state:'error',label:'HIBA',reason:e.message}}))}
 if(force||now-M80.agt>20000){M80.agt=now;jobs.push(xapi('/api/agents80').then(d=>{M80.ag=d}).catch(e=>{M80.ag=M80.ag||{agents:[],err:e.message}}))}
 if(typeof radLoad==='function'&&(force||now-M80.radt>30000)){M80.radt=now;jobs.push(Promise.resolve(radLoad()).catch(()=>{}))}
 if(!jobs.length)return;await Promise.all(jobs);m80Redraw()}
function m80Redraw(){const f=RENDER[view];if(['hud80','paper','talk','squad'].includes(view)&&f)f(true)}
const m80Ag=id=>((M80.ag&&M80.ag.agents)||[]).find(a=>a.id===id);
const m80Rad=()=>typeof radItems==='function'?radItems():[];
function m80Watch(){const L=(m80D('figyelok')||{}).items||[],c=s=>L.filter(x=>x.state===s).length;return {L,fresh:c('fresh'),stale:c('stale'),error:c('error'),soon:c('soon')}}
function m80Fire(k){const q=QUICK80[k];if(!q)return;if(q[3]===null){h80Send(q[2]);return}M80.txt=q[2];M80.hint=q[3];M80.pv=null;go('talk')}
/* ---- Kijelző mód: Jarvis HUD ---- */
function m80Hud(loaded){const v=$('v-hud80');if(!v)return;const rad=m80Rad(),n=rad.length,A=(M80.ag&&M80.ag.agents)||[];
 const ring=TEAMS80.filter(t=>t.id!=='allando'&&t.id!=='alfred').map(t=>m80Ag(t.id)||{id:t.id,name:t.name,state:null});
 const orbs=ring.map((a,i)=>{const ang=(i/ring.length)*2*Math.PI-Math.PI/2,x=50+40*Math.cos(ang),y=50+40*Math.sin(ang);
  return h('button',{class:'m80-orb','data-st':a.state||'',style:'left:'+x.toFixed(1)+'%;top:'+y.toFixed(1)+'%',title:(AG80X[a.id]||{}).role||'',onclick:()=>{N80.cat='fo';go('agents')}},
   h('b',{},a.name),h('span',{},h('i',{}),a.state?M80ST[a.state]||a.state:'nincs adat'),a.now?h('em',{},a.now.title||''):null)});
 const core=h('button',{class:'m80-core',onclick:()=>go('rad'),'aria-label':n?n+' döntés vár rád':'Nincs rád váró döntés'},h('small',{},'Alfréd'),h('b',{},String(n)),h('span',{},n?'döntés vár rád':'nincs rád váró döntés'));
 const g=m80D('gep'),w=m80Watch(),u=m80D('ugynokok'),now=(u&&u.now)||[];
 const sys=h('section',{class:'m80-pn'},h('h3',{},'Rendszer'),
  g?[h('div',{class:'m80-kv'},h('span',{},'Modell'),h('b',{},g.model||'nincs betöltve')),h('div',{class:'m80-kv'},h('span',{},'Processzor'),h('b',{},g.cpu!=null?Math.round(g.cpu)+'%':'nincs adat')),
     h('div',{class:'m80-kv'},h('span',{},'Lemez'),h('b',{},g.disk&&g.disk.pct!=null?Math.round(g.disk.pct)+'% foglalt':'nincs adat'))]:h('div',{class:'m80-kv'},'nincs adat'),
  m80Src('gep','Banner','helyi'),
  h('h3',{},'Figyelők'),w.L.length?h('div',{class:'m80-chips'},w.L.map(x=>h('span',{class:'m80-chip','data-st':x.state,title:x.role+': '+H80W[x.state]},x.name))):h('div',{},'nincs adat'),
  h('div',{class:'m80-src'},w.fresh+' friss · '+w.stale+' elavult · '+w.error+' hiba · '+w.soon+' hamarosan'));
 const right=h('section',{class:'m80-pn m80-rp'},h('h3',{},'Rád vár'),
  n?h('div',{class:'m80-rv'},rad.slice(0,3).map(h80RadItem)):h('div',{},'Minden rendben. Ami a jóváhagyásodra vár, itt jelenik meg.'),
  h('h3',{},'Aktív ügynök'),now.length?now.slice(0,3).map(x=>h('div',{class:'m80-kv'},h('b',{},x.name),h('span',{},x.title+(x.since?' · '+x.since+' óta':'')))):h('div',{},'Most egyik ügynök sem dolgozik'),
  m80Src('ugynokok','Alfréd','helyi'));
 const fk=h('div',{class:'m80-fk',role:'group','aria-label':'Gyorsgombok F1–F8'},h80Q().map((k,i)=>{const q=QUICK80[k];
  return h('button',{'data-q':k,title:q[3]||q[2],onclick:()=>m80Fire(k)},h('kbd',{},'F'+(i+1)),h('b',{},q[0]),h('span',{class:'m80-src',style:'padding:0'},h80AgName(q[1])))}));
 v.replaceChildren(h('div',{class:'m80 m80-hud'},m80Bar('hud80'),h('div',{class:'m80-hg'},sys,h('div',{class:'m80-mid'},h('div',{class:'m80-ring'},core,...orbs)),right),fk));
 if(!loaded)m80Load()}
/* ---- Napilap ---- */
function m80Paper(loaded){const v=$('v-paper');if(!v)return;const now=new Date(),ed=now.getHours()<15?'Reggeli kiadás':'Esti kiadás';
 const nd=m80D('napom'),c=(nd&&nd.counts)||null,tk=(nd&&nd.tasks)||null,rad=m80Rad().length,num=x=>Number(x).toLocaleString('hu-HU');
 const head=rad?rad+' döntés vár rád':tk&&tk.n?tk.n+' teendő hátra':nd?'Nyugodt nap':'Nincs adat a mai napról';
 const deck=[rad?'A Rád vár sorban '+rad+' tétel vár a jóváhagyásodra.':'Nincs jóváhagyásra váró döntés.',
  tk?(tk.n?tk.n+' teendő van hátra'+(tk.overdue?', ebből '+tk.overdue+' lejárt.':'.'):'Minden mai teendő kész.'):null].filter(Boolean).join(' ');
 const wx=m80D('idojaras'),fx=m80D('arfolyam'),nw=m80D('hirek'),g=m80D('gep'),w=m80Watch(),lv=T70.data.levelek;
 const ev=nd?(nd.items||[]).filter(i=>i.type==='event'):[];
 const R=[
  ['Friday','Napirend','napom','helyi','tasks',c?(c.today+c.today_done?'Ma '+(c.today+c.today_done)+' tételből '+c.today_done+' kész':'Mára nincs ütemezett tétel')+(c.overdue?', '+c.overdue+' lejárt.':'.'):null],
  ['Chronos','Naptár','napom','helyi','calendar',nd?(ev.length?'Következő: '+ev[0].title+(ev[0].time?' – '+ev[0].time:'')+'.':'Mára nincs naptáresemény.'):null],
  ['Storm','Időjárás','idojaras','nyilvános','home',wx&&wx.ok&&wx.now?(wx.place||wx.city)+': '+wx.now.temp+' °C, '+wx.now.text+(wx.days&&wx.days[1]?'; holnap '+wx.days[1].max+'/'+wx.days[1].min+' °C, '+wx.days[1].text:'')+'.':wx&&wx.configured===false?'Az időjáráshoz add meg a várost.':null],
  ['Gecko','Árfolyam','arfolyam','nyilvános','home',fx&&fx.rows&&fx.rows.length?fx.rows.slice(0,2).map(r=>r.curr+' '+num(r.rate)+' Ft').join(', ')+' (MNB).':null],
  ['Vision','Hírek','hirek','nyilvános','news',nw&&nw.items&&nw.items.length?nw.items[0].title+' ('+nw.items[0].source+')':null],
  ['Pepper','Levelek','levelek','fiókos','inbox',lv&&lv.reason?lv.reason[0].toUpperCase()+lv.reason.slice(1)+'.':null],
  ['Forge','Figyelők','figyelok','helyi','agents',w.L.length?w.fresh+' figyelő friss, '+w.stale+' elavult, '+w.error+' hibás; '+w.soon+' hamarosan érkezik.':null],
  ['Banner','Gép','gep','helyi','settings',g?'Processzor '+(g.cpu!=null?Math.round(g.cpu)+'%':'–')+', lemez '+(g.disk&&g.disk.pct!=null?Math.round(g.disk.pct)+'% foglalt':'–')+(g.model?', modell: '+g.model:', modell nincs betöltve')+'.':null]];
 const cols=h('div',{class:'m80-cols'},R.map(([ag,t,id,src,to,txt])=>h('button',{class:'m80-col',onclick:()=>{if(to==='agents')N80.cat='allando';go(to)}},
  h('small',{},ag+' · '+t),h('p',{},txt||'nincs adat'),m80Src(id,ag,src))));
 const tick=h('div',{class:'m80-tick','aria-label':'Figyelő-hírszalag'},w.L.map(x=>h('span',{'data-st':x.state},h('b',{},x.name),H80W[x.state])),
  ((nw&&nw.items)||[]).slice(0,6).map(x=>h('span',{},h('b',{},x.source),x.title)));
 v.replaceChildren(h('div',{class:'m80'},m80Bar('paper'),h('article',{class:'m80-paper'},
  h('header',{class:'m80-mast'},h('h1',{},'Alfréd Napilap'),h('p',{},ed+' · '+(nd&&nd.date_label||now.toLocaleDateString('hu-HU'))+' · minden rovat a főoldal adataiból')),
  h('section',{class:'m80-lead'},h('h2',{},head),h('p',{},deck)),cols,tick)));
 if(!loaded)m80Load()}
/* ---- Beszélgetés-első ---- */
function m80AtList(val){const m=val.match(/(?:^|\s)@([\p{L}.-]*)$/u);if(!m)return null;const q=n80N(m[1]);
 return AGENTS80X().filter(a=>SQUAD80[a.id]&&(!q||n80N(a.name).startsWith(q)||n80N(a.id).startsWith(q))).slice(0,8)}
function AGENTS80X(){return Object.entries(AG80X).map(([id,a])=>({id,...a}))}
function m80Pick(id){const i=$('m80-in');const v=(i?i.value:M80.txt).replace(/(?:^|\s)@[\p{L}.-]*$/u,'').trimEnd();M80.txt=v?v+' ':'';M80.pick=id;M80.pv=null;m80Talk(true);const j=$('m80-in');if(j){j.focus();j.setSelectionRange(j.value.length,j.value.length)}}
function m80UseTask(t){if(t[2]===null){M80.txt=t[1]}else{M80.txt=t[1];M80.hint=t[2]}M80.pv=null;m80Talk(true);const j=$('m80-in');if(j){j.focus();j.setSelectionRange(j.value.length,j.value.length)}}
async function m80Review(){const i=$('m80-in');const t=(i?i.value:M80.txt).replace(/(?:^|\s)@[\p{L}.-]*\s*/gu,' ').trim();M80.txt=t;if(!t){if(i)i.focus();return}
 let pv;try{pv=await xapi('/api/route80?q='+encodeURIComponent(t))}catch(e){pv={kind:'?',risk:'unknown',agent_name:'Alfréd',desc:'',err:e.message}}
 M80.pv=Object.assign({text:t},pv);m80Talk(true);const b=document.querySelector('.m80-rev .m80-pri');if(b)b.focus()}
function m80Dispatch(t){M80.hold=null;M80.pv=null;M80.txt='';M80.hint='';M80.pick='';toast('Elküldve Alfrédnak – a válasz a Beszélgetésben jön.','');go('chat');say(t)}
function m80Send(){const p=M80.pv;if(!p)return;if(p.risk==='read'){m80Dispatch(p.text);return}
 const until=Date.now()+30000;M80.hold={text:p.text,until,timer:setInterval(()=>{if(!M80.hold)return;if(Date.now()>=M80.hold.until){clearInterval(M80.hold.timer);m80Dispatch(M80.hold.text)}else if(view==='talk')m80Talk(true)},1000)};m80Talk(true)}
function m80Undo(){if(!M80.hold)return;clearInterval(M80.hold.timer);M80.txt=M80.hold.text;M80.hold=null;M80.pv=null;toast('Visszavonva – nem ment el semmi.','');m80Talk(true)}
function m80Feed(){const A=(M80.ag&&M80.ag.agents)||[],out=[];
 for(const a of A){if(a.now)out.push({ts:'9',t:'most',who:a.name,what:a.now.title||'dolgozik'});for(const l of (a.log||[]))out.push({ts:l.ts,t:String(l.ts).slice(11,16),who:a.name,what:l.tool+(l.ok===false?' – hiba':'')})}
 out.sort((x,y)=>x.ts<y.ts?1:x.ts>y.ts?-1:0);return out.slice(0,12)}
function m80Talk(loaded){const v=$('v-talk');if(!v)return;const keep=document.activeElement&&document.activeElement.id==='m80-in';
 const ta=h('textarea',{id:'m80-in',rows:3,'aria-label':'Kérés Alfrédnak',placeholder:M80.hint||'Mit intézzek? Írj @-ot egy ügynök megszólításához.',
  oninput:e=>{M80.txt=e.target.value;M80.pv=null;const l=m80AtList(e.target.value),box=$('m80-at');if(box)box.replaceChildren(...(l||[]).map(a=>h('button',{type:'button',class:'m80-pill',onclick:()=>m80Pick(a.id)},'@'+a.name+' · '+a.role)))},
  onkeydown:e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();m80Review()}}});ta.value=M80.txt;
 const pk=M80.pick&&AG80X[M80.pick];
 const tasks=pk?h('div',{class:'m80-row','aria-label':pk.name+' feladatai'},h('b',{},'@'+pk.name+':'),(SQUAD80[M80.pick]||[]).map(t=>h('button',{type:'button',class:'m80-pill',title:t[2]||'azonnal küldhető',onclick:()=>m80UseTask(t)},t[0])),
  h('button',{type:'button',class:'m80-pill',onclick:()=>{M80.pick='';m80Talk(true)}},'×')):null;
 const mic=typeof micBtn==='function'?micBtn():null;
 const form=h('form',{class:'m80-ask',onsubmit:e=>{e.preventDefault();m80Review()}},ta,h('div',{id:'m80-at',class:'m80-row'}),tasks,
  h('div',{class:'m80-row'},h('button',{type:'submit',class:'m80-pri'},'Áttekintés'),mic,h('span',{class:'m80-esc'},'Enter: áttekintés · Shift+Enter: új sor')));
 let rev=null;const p=M80.pv,hd=M80.hold;
 if(hd){const left=Math.max(0,Math.ceil((hd.until-Date.now())/1000));
  rev=h('section',{class:'m80-rev','data-risk':'write',role:'status','aria-live':'polite'},h('b',{},'Küldés '+left+' mp múlva'),h('p',{style:'margin:0'},hd.text),
   h('p',{class:'m80-src',style:'margin:0'},'Addig semmi nem indul el. Ami ír vagy kimegy, utána is jóváhagyást kér.'),
   h('div',{class:'m80-row'},h('button',{class:'m80-pri',onclick:m80Undo},'Visszavonás'),h('button',{class:'m80-sec',onclick:()=>{clearInterval(hd.timer);m80Dispatch(hd.text)}},'Küldés most')))}
 else if(p){const r=p.risk||'unknown';
  rev=h('section',{class:'m80-rev','data-risk':r,'aria-label':'Áttekintés küldés előtt'},h('b',{},'Áttekintés küldés előtt'),
   h('dl',{},h('dt',{},'Kérés'),h('dd',{},p.text),h('dt',{},'Várható ügynök'),h('dd',{},p.agent_name||'Alfréd'),
    h('dt',{},'Mit csinál'),h('dd',{},p.kind==='intent'?(p.desc||p.tool):p.kind==='chat'?'beszélgetés Alfréddal':p.kind==='clarify'?(p.note||'visszakérdez'):p.desc||p.kind),
    h('dt',{},'Kockázat'),h('dd',{},M80RISK[r]||r)),
   h('p',{class:'m80-src',style:'margin:0'},r==='read'?'Csak olvas – azonnal megy.':'Küldés után még 30 mp-ig visszavonhatod; ami ír vagy kimegy, utána is jóváhagyást kér.'),
   h('div',{class:'m80-row'},h('button',{class:'m80-pri',onclick:m80Send},'Küldés'),h('button',{class:'m80-sec',onclick:()=>{M80.pv=null;m80Talk(true);const j=$('m80-in');if(j)j.focus()}},'Módosítom')))}
 const F=m80Feed();
 const feed=h('section',{class:'m80-feed'},h('h3',{},'Most történik'),F.length?h('ul',{},F.map(x=>h('li',{},h('time',{},x.t),h('b',{},x.who),h('span',{},x.what)))):h('p',{class:'dim'},'Az utolsó 24 órában nem volt ügynöki művelet.'),
  h('div',{class:'m80-src'},'Alfréd · helyi napló · 24 óra'));
 v.replaceChildren(h('div',{class:'m80'},m80Bar('talk'),form,rev,feed));
 if(keep){const j=$('m80-in');if(j){j.focus();j.setSelectionRange(j.value.length,j.value.length)}}
 if(!loaded)m80Load()}
/* ---- Csapatszoba ---- */
function m80Team(){return TEAMS80[(M80.team%TEAMS80.length+TEAMS80.length)%TEAMS80.length]}
function m80SelAg(){const t=m80Team();return t.members[Math.min(M80.sel,t.members.length-1)]}
function m80RunTask(i){const t=(SQUAD80[m80SelAg()]||[])[i];if(!t)return;if(t[2]===null){h80Send(t[1]);return}M80.txt=t[1];M80.hint=t[2];M80.pv=null;go('talk')}
function m80Squad(loaded){const v=$('v-squad');if(!v)return;const T=m80Team(),sel=m80SelAg(),K=['A','B','X','Y'];
 const tabs=h('div',{class:'m80-teams',role:'tablist','aria-label':'Csapatok'},h('span',{class:'m80-esc',style:'margin:0'},'LB ‹'),
  TEAMS80.map((t,i)=>h('button',{role:'tab',class:'m80-pill'+(t===T?' on':''),style:t===T?'background:var(--acc);color:var(--on-acc);border-color:var(--acc)':'','aria-selected':t===T?'true':'false',onclick:()=>{M80.team=i;M80.sel=0;m80Squad(true)}},t.name)),
  h('span',{class:'m80-esc',style:'margin:0'},'› RB'));
 const ags=h('div',{class:'m80-ags',role:'listbox','aria-label':T.name+' csapata'},T.members.map((id,i)=>{const a=m80Ag(id),x=AG80X[id]||{name:id,role:''};
  return h('button',{role:'option',class:'m80-ag'+(id===sel?' on':''),'aria-selected':id===sel?'true':'false',onclick:()=>{M80.sel=i;m80Squad(true)}},
   h('b',{},x.name),h('span',{},x.role),h('span',{},a?(M80ST[a.state]||a.state)+(a.now?' · '+(a.now.title||''):''):'nincs adat'))}));
 const ax=AG80X[sel]||{name:sel},L=SQUAD80[sel]||[];
 const panel=h('section',{class:'m80-tasks'},h('h3',{},ax.name),h('span',{class:'m80-src',style:'padding:0'},ax.role||''),
  L.length?L.map((t,i)=>h('button',{class:'m80-task',onclick:()=>m80RunTask(i)},h('kbd',{class:K[i]},K[i]),h('span',{},t[0],h('small',{},t[2]===null?'azonnal küldi (csak olvas)':'előtölti a kérésmezőt')))):
   h('p',{class:'dim',style:'margin:0'},'Ennek az ügynöknek nincs saját parancsa; a háttérben dolgozik.'));
 const help=h('div',{class:'m80-help'},h('span',{},'LB/RB vagy Q/E: csapat'),h('span',{},'bal kar vagy nyilak: ügynök'),h('span',{},'A/B/X/Y vagy 1–4: feladat'),h('span',{},'Vissza (View) vagy Esc: kilépés'));
 v.replaceChildren(h('div',{class:'m80'},m80Bar('squad'),tabs,h('div',{class:'m80-sq'},ags,panel),help));
 if(!loaded)m80Load()}
function m80Move(dx,dy){const T=m80Team(),n=T.members.length,cols=window.innerWidth<=640?2:3;let i=Math.min(M80.sel,n-1)+dx+dy*cols;if(i<0||i>=n)return;M80.sel=i;m80Squad(true)}
function m80TeamStep(d){M80.team=(M80.team+d+TEAMS80.length)%TEAMS80.length;M80.sel=0;m80Squad(true)}
setInterval(()=>{if(view!=='squad'||!navigator.getGamepads||document.hidden)return;const g=[...navigator.getGamepads()].find(p=>p&&p.connected!==false&&p.mapping==='standard');if(!g)return;
 const b=i=>!!(g.buttons[i]&&g.buttons[i].pressed),ax=g.axes||[],st={l:b(14)||ax[0]<-.6,r:b(15)||ax[0]>.6,u:b(12)||ax[1]<-.6,d:b(13)||ax[1]>.6,lb:b(4),rb:b(5),a:b(0),b:b(1),x:b(2),y:b(3),back:b(8)};
 const e=k=>st[k]&&!M80.prev[k];
 if(e('l'))m80Move(-1,0);else if(e('r'))m80Move(1,0);else if(e('u'))m80Move(0,-1);else if(e('d'))m80Move(0,1);
 if(e('lb'))m80TeamStep(-1);if(e('rb'))m80TeamStep(1);
 if(e('a'))m80RunTask(0);else if(e('b'))m80RunTask(1);else if(e('x'))m80RunTask(2);else if(e('y'))m80RunTask(3);
 if(e('back'))go('home');M80.prev=st},90);
/* billentyűk: Esc kilép; HUD-ban F1–F8; Csapatszobában nyilak, Q/E, 1–4 */
document.addEventListener('keydown',e=>{if(!['hud80','paper','talk','squad'].includes(view)||e.altKey||e.ctrlKey||e.metaKey)return;
 if(document.querySelector('.x-modal-bg,.t-modal-bg,.n80-sheet'))return;
 if(e.key==='Escape'){if(view==='talk'&&M80.hold){e.preventDefault();m80Undo();return}e.preventDefault();go('home');return}
 if(view==='hud80'){const m=e.key.match(/^F([1-8])$/);if(m){const k=h80Q()[+m[1]-1];if(k){e.preventDefault();m80Fire(k)}}return}
 if(view==='squad'&&!/^(INPUT|TEXTAREA|SELECT)$/.test((e.target&&e.target.tagName)||'')){
  const K={ArrowLeft:()=>m80Move(-1,0),ArrowRight:()=>m80Move(1,0),ArrowUp:()=>m80Move(0,-1),ArrowDown:()=>m80Move(0,1),q:()=>m80TeamStep(-1),e:()=>m80TeamStep(1),'1':()=>m80RunTask(0),'2':()=>m80RunTask(1),'3':()=>m80RunTask(2),'4':()=>m80RunTask(3)}[e.key];
  if(K){e.preventDefault();K()}}});
Object.assign(RENDER,{hud80:m80Hud,paper:m80Paper,talk:m80Talk,squad:m80Squad});
setInterval(()=>{if(!document.hidden&&['hud80','paper','talk','squad'].includes(view))m80Load()},15000);
''')
