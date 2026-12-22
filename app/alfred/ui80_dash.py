"""Webes főoldal (dash80, „Áttekintés”) – a felhasználó második képernyővideójának szerkezete, Alfréd csempéivel
továbbfejlesztve (frontend-tudástár: M-PILLNAV, M-KPI, M-KIEMELT-KARTYA, M-HETISAV, M-44).

Felépítés: felső sáv (logó-pill, középen pill-navigáció, jobbra téma, harang, beállítás, profil) → nagy parancsmező és
3 mutató (Rád vár, Mára teendő, Ügynök kész) → kártyasor (Ügynökök félkör-mérővel, narancs Napi jelentés, Következik,
Időjárás) → heti terhelés oszlopdiagram + mai menetrend sötét „Most következik” kártyával → Alfréd csempéi (a Főoldal
csempe-elrendezése, valós adattal) → lebegő nézetváltó (Áttekintés / Kijelző / Csempék).

- Csak valós adat: az áttekintés (D), a csempe-gyorsítótár, a Rád vár sor, az /api/agents80 és a napi jelentés.
  Ahol nincs adat, ott „nincs adat” / „betöltés…” áll; kitalált szám nincs.
- Asztali méreten (> 640 px) a Kijelző mód (hud80) helyett ez nyílik; telefonon a ma80. A Kijelző a lebegő
  nézetváltóból és az m80-sávból továbbra is elérhető.
- Színek csak a tokenekből (`--ph-*`); külső szöveg textContent-tel (a h() segéd).
"""

DB80_CSS = r'''
/* Webes főoldal (dash80) */
#v-dash80{padding:0;width:100%;flex:1 1 auto;min-width:0}
.db80{--r-card:24px;width:100%;background:var(--ph-bg);color:var(--ph-ink);min-height:100vh;box-sizing:border-box;padding:18px 28px 110px;display:flex;flex-direction:column;gap:20px;font-size:var(--fs-m)}
.db80 button{font:inherit;color:inherit}
.db80 :focus-visible{outline:3px solid var(--ph-acc);outline-offset:2px}
.db80-in{max-width:1440px;width:100%;margin:0 auto;display:flex;flex-direction:column;gap:20px}
/* felső sáv */
.db80-top{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr);align-items:center;gap:16px}
.db80-logo{justify-self:start;display:inline-flex;align-items:center;gap:8px;background:var(--ph-card);border-radius:999px;padding:0 18px;min-height:48px;font-weight:700;font-size:var(--fs-l);box-shadow:0 1px 2px var(--ph-shadow)}
.db80-logo i{width:12px;height:12px;border-radius:4px;background:var(--ph-acc);transform:rotate(45deg)}
.db80-nav{display:flex;gap:2px;background:var(--ph-card);border-radius:999px;padding:5px;box-shadow:0 1px 2px var(--ph-shadow);flex-wrap:wrap;justify-content:center}
.db80 .db80-nav button{border:0;background:none;border-radius:999px;padding:0 16px;min-height:44px;cursor:pointer;color:var(--ph-dim);font-size:var(--fs-s);font-weight:600;white-space:nowrap}
.db80 .db80-nav button[aria-current=page]{background:var(--ph-hero);color:var(--ph-hero-ink)}
.db80-tr{justify-self:end;display:flex;align-items:center;gap:8px}
.db80 .db80-ib{position:relative;width:48px;height:48px;border-radius:50%;border:0;background:var(--ph-card);display:grid;place-items:center;cursor:pointer;box-shadow:0 1px 2px var(--ph-shadow)}
.db80-ib i{position:absolute;top:11px;right:12px;width:9px;height:9px;border-radius:50%;background:var(--ph-acc);box-shadow:0 0 0 2px var(--ph-card)}
.db80 .db80-av{width:48px;height:48px;border-radius:50%;border:0;background:var(--ph-acc);color:var(--ph-on-acc);font-weight:700;font-size:var(--fs-l);cursor:pointer}
/* parancsmező + mutatók */
.db80-hero{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:24px;align-items:center}
.db80-ask{display:flex;align-items:center;gap:10px;min-width:0}
.db80-ask input{flex:1;min-width:0;border:0;background:none;color:var(--ph-ink);font:inherit;font-size:clamp(26px,3vw,40px);font-weight:600;letter-spacing:-.02em;min-height:56px;padding:0 4px}
.db80-ask input::placeholder{color:var(--ph-ink);opacity:.9}
.db80-ask input:focus::placeholder{opacity:.35}
.db80-ask .mic61{min-height:48px}
.db80 .db80-go{width:52px;height:52px;flex:none;border-radius:50%;border:0;background:var(--ph-card);display:grid;place-items:center;cursor:pointer;box-shadow:0 1px 2px var(--ph-shadow)}
.db80-kpis{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.db80 .db80-kpi{all:unset;cursor:pointer;display:flex;flex-direction:column;gap:2px;min-height:44px;border-radius:16px;padding:6px 10px;box-sizing:border-box}
.db80 .db80-kpi:focus-visible{outline:3px solid var(--ph-acc)}
.db80-kpi small{font-size:var(--fs-xs);color:var(--ph-dim)}
.db80-kpi span{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.db80-kpi b{font-size:clamp(30px,3.2vw,44px);font-weight:600;letter-spacing:-.02em;line-height:1.1}
.db80-chip{font-style:normal;display:inline-flex;align-items:center;gap:4px;border-radius:999px;padding:3px 9px;font-size:var(--fs-xs);font-weight:700;background:var(--ph-ok);color:var(--ph-on-ok)}
.db80-chip.warn{background:var(--ph-acc-deep);color:var(--ph-on-acc)}
.db80-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.db80-chip.dim{background:var(--ph-line);color:var(--ph-dim)}
/* kártyák */
.db80-row{display:grid;grid-template-columns:minmax(0,2fr) repeat(3,minmax(0,1fr));gap:16px}
.db80-row2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px}
.db80-c{background:var(--ph-card);border-radius:var(--r-card);padding:20px 22px;box-shadow:0 1px 2px var(--ph-shadow);display:flex;flex-direction:column;gap:12px;min-width:0;position:relative;box-sizing:border-box;min-height:250px}
.db80-ch{display:flex;justify-content:space-between;align-items:flex-start;gap:10px}
.db80-ch h2{margin:0;font-size:var(--fs-l);font-weight:600;line-height:1.25}
.db80-ch small{display:block;color:var(--ph-dim);font-size:var(--fs-xs);font-weight:400;margin-top:2px}
.db80 .db80-rb{flex:none;width:44px;height:44px;border-radius:50%;border:0;background:var(--ph-bg);display:grid;place-items:center;cursor:pointer}
.db80-big{font-size:clamp(38px,4vw,56px);font-weight:600;letter-spacing:-.03em;line-height:1}
.db80-dim{color:var(--ph-dim);font-size:var(--fs-xs)}
.db80-empty{color:var(--ph-dim);font-size:var(--fs-s);margin:0}
/* Ügynökök kártya */
.db80-gauge{width:190px;height:100px;overflow:hidden;position:relative}
.db80-gauge>div{width:190px;height:190px;border-radius:50%;background:conic-gradient(from -90deg,var(--ph-acc) 0 calc(var(--p) * .5turn),var(--ph-line) 0 .5turn,transparent 0);-webkit-mask:radial-gradient(circle,transparent 52%,var(--ph-ink) 53%);mask:radial-gradient(circle,transparent 52%,var(--ph-ink) 53%)}
.db80-gauge>b{position:absolute;left:0;right:0;bottom:2px;text-align:center;font-size:var(--fs-s);font-weight:700}
.db80-busy{min-width:180px;display:flex;align-items:center;gap:10px;border:1px solid var(--ph-line);border-radius:999px;padding:6px 14px 6px 6px;min-height:52px;box-sizing:border-box}
.db80-busy>span:first-child{flex:none;width:38px;height:38px;border-radius:50%;background:var(--ph-acc-wash);color:var(--ph-acc-ink);display:grid;place-items:center}
.db80-busy b{display:block;font-size:var(--fs-s)}.db80-busy small{display:block;font-size:var(--fs-xs);color:var(--ph-dim);overflow-wrap:anywhere}
/* ügynöktérkép + gondolkodó gömb */
.db80-agl{display:flex;flex-direction:column;gap:4px;min-width:0}
.db80-agl .db80-gauge{width:150px;height:78px;margin-top:4px}.db80-agl .db80-gauge>div{width:150px;height:150px}
.db80-ag{display:grid;grid-template-columns:auto minmax(0,1fr);gap:16px;align-items:center;flex:1}
.db80-map{position:relative;height:200px;min-width:0}
.db80-mapl{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.db80-mapl path{fill:none;stroke:var(--ph-line);stroke-width:1.5;stroke-dasharray:4 4}
.db80-mapl path.on{stroke:var(--ph-acc);stroke-dasharray:none}
.db80-mc,.db80 .db80-mn{position:absolute;transform:translate(-50%,-50%);display:flex;flex-direction:column;align-items:center;gap:3px}
.db80-mc>span{width:52px;height:52px;border-radius:16px;background:var(--ph-acc);color:var(--ph-on-acc);display:grid;place-items:center;box-shadow:0 8px 20px var(--ph-acc-soft)}
.db80-mc small,.db80-mn small{font-size:var(--fs-xs);color:var(--ph-dim);white-space:nowrap;max-width:84px;overflow:hidden;text-overflow:ellipsis}
.db80 .db80-mn{border:0;background:none;cursor:pointer;padding:0;min-width:44px;min-height:44px}
.db80-mn>span[aria-hidden]{width:40px;height:40px;border-radius:12px;border:1px solid var(--ph-line);background:var(--ph-card);display:grid;place-items:center;font-weight:700;box-shadow:0 2px 6px var(--ph-shadow);position:relative}
.db80-mn>span[aria-hidden]::after{content:'';position:absolute;top:-3px;right:-3px;width:10px;height:10px;border-radius:50%;border:2px solid var(--ph-card);background:var(--ph-ok)}
.db80-mn.limited>span[aria-hidden]::after{background:var(--ph-acc)}.db80-mn.sleeping>span[aria-hidden]::after{background:var(--ph-dim)}
.db80-mn.busy>span[aria-hidden]{border-color:var(--ph-acc);color:var(--ph-acc-ink)}
.db80-orb{flex:none;width:38px;height:38px;border-radius:50%;background:radial-gradient(circle,var(--ph-acc) 1.6px,transparent 2.1px) 0 0/5px 5px;box-shadow:inset 0 0 0 2px var(--ph-acc-line);-webkit-mask:radial-gradient(circle,var(--ph-ink) 66%,transparent 70%);mask:radial-gradient(circle,var(--ph-ink) 66%,transparent 70%)}
@media (prefers-reduced-motion:no-preference){.db80-orb{animation:db80-orb 2.4s linear infinite}}
@keyframes db80-orb{to{transform:rotate(360deg)}}
/* égkék időjárás-kártya */
.db80-c.sky{background:linear-gradient(170deg,var(--ph-sky-2),var(--ph-sky));color:var(--ph-sky-ink)}
.db80-c.sky .db80-ch small,.db80-c.sky .db80-wx small,.db80-c.sky .db80-days small{color:var(--ph-sky-ink)}
.db80-c.sky .db80-rb{background:var(--ph-sky-box);color:var(--ph-sky-ink)}
.db80-c.sky .db80-wx{margin-top:0}
.db80-wx b{display:block;font-size:var(--fs-s)}.db80-wx small{display:block;font-size:var(--fs-xs)}
.db80-curve{width:100%;height:44px;margin-top:auto}
.db80-curve .l{fill:none;stroke:var(--ph-sky-ink);stroke-width:2;vector-effect:non-scaling-stroke}
.db80-curve .a{fill:var(--ph-sky-box);stroke:none}
.db80-c.sky .db80-days{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:4px}
.db80-c.sky .db80-days span{border:0;background:var(--ph-sky-box);color:var(--ph-sky-ink);border-radius:10px;padding:4px 0;display:flex;flex-direction:column;align-items:center}
.db80-c.sky .db80-days b{font-size:var(--fs-xs)}
/* narancs kártya */
.db80-c.acc{background:var(--ph-acc-deep);color:var(--ph-on-acc);box-shadow:0 12px 28px var(--ph-acc-soft)}
.db80-c.acc .db80-ch small{color:var(--ph-on-acc)}
.db80-c.acc .db80-rb{background:var(--ph-acc-soft);color:var(--ph-on-acc);border:1px solid var(--ph-acc-line)}
.db80 .db80-pill{align-self:flex-start;display:inline-flex;align-items:center;gap:8px;border:0;border-radius:999px;background:var(--ph-card);color:var(--ph-ink);font-weight:600;font-size:var(--fs-s);padding:0 16px;min-height:44px;cursor:pointer}
.db80-c.acc .db80-foot{margin-top:auto;display:flex;align-items:flex-end;gap:8px}
.db80-c.acc small{font-size:var(--fs-xs);line-height:1.25;color:var(--ph-on-acc)}
/* Következik kártya */
.db80-nx{margin-top:auto;position:relative;padding-top:10px}
.db80-nx::before{content:'';position:absolute;left:10px;right:10px;top:0;height:20px;border-radius:14px 14px 0 0;background:var(--ph-line)}
.db80 .db80-nxc{all:unset;cursor:pointer;position:relative;display:flex;flex-direction:column;gap:6px;background:var(--ph-bg);border:1px solid var(--ph-line);border-radius:16px;padding:12px 14px;box-sizing:border-box;width:100%;min-height:44px}
.db80-nxc time{align-self:flex-start;font-size:var(--fs-xs);border-radius:999px;background:var(--ph-card);padding:2px 8px;color:var(--ph-dim)}
.db80-nxc time.late{background:var(--ph-acc-deep);color:var(--ph-on-acc)}
.db80-nxc b{font-size:var(--fs-s);overflow-wrap:anywhere}
.db80-nxc small{font-size:var(--fs-xs);color:var(--ph-dim);display:flex;align-items:center;gap:6px}
.db80-nxc small i{width:7px;height:7px;border-radius:50%;background:var(--ph-acc)}
/* Időjárás kártya */
.db80-wx{margin-top:auto;display:flex;align-items:center;gap:12px}
.db80-wx>span{width:56px;height:56px;border-radius:50%;background:var(--ph-acc-wash);color:var(--ph-acc-ink);display:grid;place-items:center;flex:none}
.db80-days{display:flex;gap:6px;flex-wrap:wrap}
.db80-days span{font-size:var(--fs-xs);border:1px solid var(--ph-line);border-radius:999px;padding:2px 8px;color:var(--ph-dim)}
/* heti diagram */
.db80-chart{flex:1;display:grid;grid-template-columns:28px minmax(0,1fr);gap:8px;min-height:230px}
.db80-ax{display:flex;flex-direction:column-reverse;justify-content:space-between;font-size:var(--fs-xs);color:var(--ph-dim);padding-bottom:26px}
.db80-bars{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:10px;align-items:end}
.db80-bar{display:flex;flex-direction:column;align-items:center;gap:6px;height:100%;justify-content:flex-end;position:relative}
.db80-bar>div{width:100%;max-width:52px;border-radius:999px;border:1px solid var(--ph-line);background:repeating-linear-gradient(135deg,var(--ph-line) 0 2px,transparent 2px 8px);box-sizing:border-box;min-height:16px}
.db80-bar.on>div{background:var(--ph-acc);border-color:var(--ph-acc)}
.db80-bar>b{font-size:var(--fs-xs);color:var(--ph-dim);font-weight:500}
.db80-bar.on>b{color:var(--ph-ink);font-weight:700}
.db80-bar>em{font-style:normal;font-size:var(--fs-xs);font-weight:700;background:var(--ph-hero);color:var(--ph-hero-ink);border-radius:999px;padding:2px 9px}
.db80-seg{display:inline-flex;align-items:center;gap:6px;border-radius:999px;background:var(--ph-bg);padding:0 14px;min-height:44px;font-size:var(--fs-xs);color:var(--ph-dim)}
/* mai menetrend */
.db80-wk{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:4px;text-align:center}
.db80-wk span{font-size:var(--fs-xs);color:var(--ph-dim);border-radius:999px;padding:6px 0;display:flex;flex-direction:column;gap:2px;align-items:center}
.db80-wk span.on{background:var(--ph-hero);color:var(--ph-hero-ink)}
.db80-wk span u{text-decoration:none;width:6px;height:6px;border-radius:50%;background:var(--ph-acc)}
.db80-wk span u.z{background:transparent}
.db80-day{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);gap:14px;flex:1;align-items:start}
.db80-tl{display:flex;flex-direction:column;gap:6px;min-width:0}
.db80 .db80-tli{all:unset;cursor:pointer;display:grid;grid-template-columns:52px 14px minmax(0,1fr);gap:8px;align-items:center;min-height:44px;border-radius:12px;padding:0 6px;box-sizing:border-box}
.db80-tli time{font-size:var(--fs-xs);color:var(--ph-dim)}.db80-tli time.late{color:var(--ph-acc-ink);font-weight:700}
.db80-tli i{width:14px;height:14px;border-radius:50%;background:var(--ph-acc-wash);border:1px solid var(--ph-acc-line)}
.db80-tli.nx i{background:var(--ph-acc);border-color:var(--ph-acc)}
.db80-tli span{font-size:var(--fs-s);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.db80-now{background:var(--ph-hero);color:var(--ph-hero-ink);border-radius:20px;padding:16px;display:flex;flex-direction:column;gap:10px;box-shadow:0 14px 30px var(--ph-shadow)}
.db80-now h3{margin:0;font-size:var(--fs-m);font-weight:600}
.db80-now p{margin:0;font-size:var(--fs-s);overflow-wrap:anywhere}
.db80-now .db80-chips{display:flex;gap:6px;flex-wrap:wrap}
.db80-now .db80-chips span{font-size:var(--fs-xs);border-radius:999px;padding:3px 9px;background:var(--ph-hero-box);color:var(--ph-hero-dim)}
.db80-now .db80-chips span.a{background:var(--ph-acc-deep);color:var(--ph-on-acc)}
.db80-now .db80-pill{align-self:stretch;justify-content:center;background:var(--ph-hero-box);color:var(--ph-hero-ink)}
/* csempék */
.db80-th{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-top:6px}
.db80-th h2{margin:0;font-size:var(--fs-xl);font-weight:600}
.db80-th small{color:var(--ph-dim);font-size:var(--fs-s)}
.db80 .db80-link{border:0;background:var(--ph-card);border-radius:999px;color:var(--ph-ink);font-weight:600;font-size:var(--fs-s);min-height:44px;padding:0 16px;cursor:pointer;box-shadow:0 1px 2px var(--ph-shadow)}
.db80-tiles .o63w.alap.d80 .g{border:0;border-radius:var(--r-card);box-shadow:0 1px 2px var(--ph-shadow);background:var(--ph-card)}
/* lebegő nézetváltó */
.db80-sw{position:fixed;left:50%;bottom:18px;transform:translateX(-50%);z-index:40;display:flex;gap:4px;background:var(--ph-hero);border-radius:999px;padding:5px;box-shadow:0 10px 26px var(--ph-shadow)}
.db80 .db80-sw button{border:0;border-radius:999px;background:none;color:var(--ph-hero-dim);min-height:44px;padding:0 16px;font-weight:600;font-size:var(--fs-s);cursor:pointer;display:inline-flex;align-items:center;gap:8px}
.db80 .db80-sw button[aria-current=page]{background:var(--ph-card);color:var(--ph-ink)}
.db80-sw button i{width:8px;height:8px;border-radius:50%;background:var(--ph-acc)}
html[data-mode=dark] .db80 .db80-nav button[aria-current=page],html[data-mode=dark] .db80-wk span.on{background:var(--ph-ink);color:var(--ph-bg)}
@media (hover:hover){
 .db80 .db80-nav button:hover:not([aria-current=page]){color:var(--ph-ink)}
 .db80 .db80-rb:hover,.db80 .db80-ib:hover,.db80 .db80-go:hover{background:var(--ph-line)}
 .db80 .db80-kpi:hover{background:var(--ph-card)}
 .db80 .db80-tli:hover{background:var(--ph-bg)}
 .db80 .db80-sw button:hover:not([aria-current=page]){color:var(--ph-hero-ink)}
}
@media (prefers-reduced-motion:no-preference){.db80-c,.db80-kpi{transition:transform var(--t-in) ease}}
@media (max-width:1180px){.db80-row{grid-template-columns:repeat(2,minmax(0,1fr))}.db80-hero{grid-template-columns:minmax(0,1fr)}
 .db80-top{grid-template-columns:auto minmax(0,1fr) auto}.db80-nav{justify-content:flex-start;overflow-x:auto;flex-wrap:nowrap}}
@media (max-width:860px){.db80-row,.db80-row2,.db80-day{grid-template-columns:minmax(0,1fr)}.db80{padding:14px 14px 110px}}
/* affectUI-minták (saját kóddal): Ügynök-sziget, „Amíg távol voltál”, Rád vár kártyák */
.db80-askw{display:flex;flex-direction:column;gap:6px;min-width:0;position:relative}
.af80-isl{position:relative;align-self:flex-start;z-index:30}
.af80 .af80-pill,.af80-pill{display:inline-flex;align-items:center;gap:10px;border:0;border-radius:999px;background:var(--ph-hero);color:var(--ph-hero-ink);min-height:44px;padding:0 16px 0 8px;cursor:pointer;font:inherit;font-size:var(--fs-s);max-width:min(560px,92vw);box-shadow:0 8px 22px var(--ph-shadow)}
.af80-pill>span:last-child{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.af80-pill small{color:var(--ph-hero-dim);margin-left:6px}
.af80-dot{flex:none;width:28px;height:28px;border-radius:50%;display:grid;place-items:center;background:var(--ph-hero-box)}
.af80-dot i{width:8px;height:8px;border-radius:50%;background:var(--ph-ok)}
.af80-dot.warn i{background:var(--ph-acc)}
.af80-pill .db80-orb{width:28px;height:28px}
.af80-pan{position:absolute;left:0;top:calc(100% + 8px);width:min(440px,92vw);background:var(--ph-hero);color:var(--ph-hero-ink);border-radius:22px;padding:16px;box-shadow:0 18px 40px var(--ph-shadow);display:flex;flex-direction:column;gap:10px;box-sizing:border-box}
.af80-pan h3{margin:0;font-size:var(--fs-xs);font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--ph-hero-dim)}
.af80-pan ul{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px}
.af80-pan li{display:grid;grid-template-columns:44px minmax(0,1fr) auto;gap:8px;align-items:center;font-size:var(--fs-s);background:var(--ph-hero-box);border-radius:12px;padding:8px 10px}
.af80-pan li time{font-size:var(--fs-xs);color:var(--ph-hero-dim)}
.af80-pan li span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.af80-pan li b{font-size:var(--fs-xs);border-radius:999px;padding:2px 8px;background:var(--ph-ok);color:var(--ph-on-ok)}
.af80-pan li b.bad{background:var(--ph-acc-deep);color:var(--ph-on-acc)}
.af80-pan p{margin:0;font-size:var(--fs-s);color:var(--ph-hero-dim)}
.af80-acts{display:flex;gap:8px;flex-wrap:wrap}
.af80 .af80-acts button,.af80-acts button{border:0;border-radius:999px;background:var(--ph-card);color:var(--ph-ink);font:inherit;font-weight:600;font-size:var(--fs-s);min-height:44px;padding:0 16px;cursor:pointer}
.af80 .af80-acts button.gh,.af80-acts button.gh{background:var(--ph-hero-box);color:var(--ph-hero-ink)}
/* Amíg távol voltál */
.af80-rec{background:var(--ph-card);border-radius:24px;padding:18px 22px;box-shadow:0 1px 2px var(--ph-shadow);display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,2fr);gap:20px;align-items:stretch}
.af80-rec h2{margin:0;font-size:var(--fs-l);font-weight:600}
.af80-rec h2 small{display:block;font-size:var(--fs-xs);color:var(--ph-dim);font-weight:400;margin-top:2px}
.af80-night{display:flex;flex-direction:column;gap:10px}
.af80-hours{display:grid;grid-template-columns:repeat(24,minmax(0,1fr));gap:2px;align-items:end;height:70px;border-bottom:1px solid var(--ph-line)}
.af80-hours i{display:block;border-radius:3px 3px 0 0;background:var(--ph-line);min-height:2px}
.af80-hours i.on{background:var(--ph-acc)}.af80-hours i.bad{background:var(--ph-acc-deep)}
.af80-ax{display:flex;justify-content:space-between;font-size:var(--fs-xs);color:var(--ph-dim)}
.af80-board{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.af80-col{border-radius:18px;background:var(--ph-bg);padding:12px 14px;display:flex;flex-direction:column;gap:6px;min-width:0}
.af80-col h3{margin:0;display:flex;justify-content:space-between;align-items:center;font-size:var(--fs-s);font-weight:600}
.af80-col h3 b{font-size:var(--fs-l)}
.af80-col.need{background:var(--ph-acc-wash)}.af80-col.need p{color:var(--ph-ink)}.af80-col.need h3 b{color:var(--ph-acc-ink)}
.af80-col.bad h3 b{color:var(--ph-acc-ink)}.af80-col.ok h3 b{color:var(--ph-ok)}
.af80-col ul{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:4px}
.af80-col li{font-size:var(--fs-xs);color:var(--ph-ink);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.af80-col li time{color:var(--ph-dim);margin-right:6px}
.af80-col p{margin:0;font-size:var(--fs-xs);color:var(--ph-dim)}
.af80 .af80-col button,.af80-col button{margin-top:auto;align-self:flex-start;border:0;border-radius:999px;background:var(--ph-card);color:var(--ph-ink);font:inherit;font-weight:600;font-size:var(--fs-xs);min-height:44px;padding:0 14px;cursor:pointer}
.af80-rech{display:flex;justify-content:space-between;align-items:flex-start;gap:10px}
.af80 .af80-ok,.af80-ok{border:0;border-radius:999px;background:var(--ph-hero);color:var(--ph-hero-ink);font:inherit;font-weight:600;font-size:var(--fs-s);min-height:44px;padding:0 16px;cursor:pointer;flex:none}
/* Rád vár jóváhagyó kártyák (a Rád vár oldal saját kártyái és gombjai) */
.af80-rad{display:flex;flex-direction:column;gap:10px}
.af80-radh{display:flex;justify-content:space-between;align-items:center}
.af80-radh h2{margin:0;font-size:var(--fs-l);font-weight:600}
.af80-radl{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}
.af80-radl .rv-c{background:var(--ph-card);border:1px solid var(--ph-acc-line);border-radius:20px;color:var(--ph-ink);box-shadow:0 1px 2px var(--ph-shadow)}
.af80-radl .rv-k{color:var(--ph-dim)}
.af80-radl .rv-s{color:var(--ph-dim)}
.af80-radl .x-b{border:0;border-radius:999px;background:var(--ph-hero);color:var(--ph-hero-ink);font-weight:600;padding:0 16px;min-height:44px;cursor:pointer}
.af80-radl .x-b.ghost{background:var(--ph-bg);color:var(--ph-ink)}
@media (max-width:860px){.af80-rec{grid-template-columns:minmax(0,1fr)}}
@media (max-width:640px){.af80-rec{padding:14px;gap:12px;border-radius:22px}.af80-board{gap:8px}.af80-col{padding:10px}.af80-col p,.af80-col ul{display:none}.af80-col h3{flex-direction:column;align-items:flex-start;gap:2px}.af80-isl{align-self:stretch}.af80-isl .af80-pill{width:100%}}
@media (hover:hover){.af80 .af80-pill:hover,.af80-pill:hover{background:var(--ph-hero-box)}}
body.db80-on .rail,body.db80-on .main>.top,body.db80-on #nav80sub,body.db80-on #atabs{display:none!important}
body.db80-on .main{padding:0!important;margin:0!important;max-width:none!important;grid-column:1/-1!important}
body.db80-on .shell{grid-template-columns:minmax(0,1fr)!important}
body.db80-on,body.db80-on .shell{background:var(--ph-bg)!important}
'''

DB80_JS = r'''
/* ---------- Webes főoldal (dash80) ---------- */
const DB80={val:'',tt:0};
w11View('dash80','Áttekintés','dash80',['M4 4h7v7H4z','M13 4h7v4h-7z','M13 10h7v10h-7z','M4 13h7v7H4z']);
IC.db80s=['M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13z','M15.5 15.5L20 20'];
IC.db80ne=['M7 17L17 7','M9 7h8v8'];
IC.db80sun=['M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8z','M12 2v2','M12 20v2','M4.9 4.9l1.4 1.4','M17.7 17.7l1.4 1.4','M2 12h2','M20 12h2','M4.9 19.1l1.4-1.4','M17.7 6.3l1.4-1.4'];
const DB80NAV=[['dash80','Áttekintés'],['tasks','Teendők'],['calendar','Naptár'],['notes','Jegyzetek'],['reports','Jelentések'],['agents','Ügynökök'],['chat','Alfréd']];
const db80Hm=t=>t?String(t).slice(0,5):'';
function db80Top(){const rad=m80Rad().length,nm=D&&D.name||'',dark=document.documentElement.dataset.mode==='dark';
 return h('header',{class:'db80-top'},
  h('div',{class:'db80-logo'},h('i',{}),'Alfréd'),
  h('nav',{class:'db80-nav','aria-label':'Fő navigáció'},DB80NAV.map(([id,l])=>h('button',{'aria-current':id==='dash80'?'page':false,onclick:()=>go(id)},l))),
  h('div',{class:'db80-tr'},
   h('button',{class:'db80-ib','aria-label':dark?'Világos téma':'Sötét téma',onclick:()=>{if(typeof toggleTheme==='function')toggleTheme();db80Draw(true)}},ico80(dark?'db80sun':'moon',20)),
   h('button',{class:'db80-ib','aria-label':rad?'Rád vár: '+rad+' döntés':'Rád vár: nincs döntés',onclick:()=>go('rad')},ico80('bell',20),rad?h('i',{}):null),
   h('button',{class:'db80-ib','aria-label':'Beállítások',onclick:()=>go('settings')},ico80('settings',20)),
   h('button',{class:'db80-av','aria-label':(nm||'A').slice(0,1).toUpperCase()+' – Profil és beállítások',onclick:()=>go('settings')},(nm||'A').slice(0,1).toUpperCase())))}
function db80Ask(){const inp=h('input',{id:'db80-in',type:'text',autocomplete:'off',enterkeyhint:'send',value:DB80.val,
  placeholder:(D&&D.greeting?D.greeting+'! ':'')+'Mit intézzek?','aria-label':'Parancs Alfrédnak',oninput:e=>{DB80.val=e.target.value}});
 const mic=typeof micBtn==='function'?micBtn():null;
 return h('form',{class:'db80-ask',role:'search',onsubmit:e=>{e.preventDefault();const t=DB80.val.trim();if(!t){inp.focus();return}DB80.val='';h80Send(t)}},
  inp,mic,h('button',{type:'submit',class:'db80-go','aria-label':'Kiadom'},ico80('db80s',22)))}
function db80Kpis(){const nd=m80D('napom'),tk=nd&&nd.tasks,rad=m80Rad().length,A=(M80.ag&&M80.ag.agents)||[];
 const ok=A.filter(a=>a.state==='ok').length,lim=A.filter(a=>a.state==='limited').length,live=A.filter(a=>a.state!=='soon').length;
 const k=(lbl,val,chip,to)=>h('button',{class:'db80-kpi',onclick:()=>go(to)},h('small',{},lbl+' '),
  h('span',{},h('b',{},val+' '),chip?h('em',{class:'db80-chip '+(chip[1]||'')},chip[0]):null));
 return h('div',{class:'db80-kpis'},
  k('Rád vár',String(rad),rad?['döntés','warn']:['rendben'],'rad'),
  k('Mára teendő',tk?String(tk.n):'–',tk?(tk.overdue?[tk.overdue+' lejárt','warn']:['nincs lejárt']):['betöltés…','dim'],'tasks'),
  k('Ügynök kész',A.length?ok+'/'+live:'–',A.length?(lim?[lim+' korlátozva','warn']:['mind kész']):['betöltés…','dim'],'agents'))}
function db80Card(cls,title,sub,btn,...body){return h('section',{class:'db80-c'+(cls?' '+cls:''),'aria-label':title},
 h('div',{class:'db80-ch'},h('h2',{},title,sub?h('small',{},sub):null),btn),...body)}
const db80Rb=(icon,lbl,fn)=>h('button',{class:'db80-rb','aria-label':lbl,onclick:fn},ico80(icon,18));
const DB80NS='http'+'://www.w3.org/2000/svg';
function db80Svg(tag,at,...kids){const e=document.createElementNS(DB80NS,tag);for(const [k,v] of Object.entries(at||{}))e.setAttribute(k,v);kids.forEach(c=>c&&e.appendChild(c));return e}
/* ügynöktérkép (3. videó: „AI agent map”): Alfréd középen, körülötte a dolgozó, majd a kész / korlátozott / alvó ügynökök */
function db80Map(live,busyIds){const ord={ok:1,limited:2,sleeping:3},L=live.filter(a=>a.id!=='alfred').sort((a,b)=>(busyIds.includes(b.id)-busyIds.includes(a.id))||((ord[a.state]||9)-(ord[b.state]||9))).slice(0,6);
 const W=300,H=200,cx=W/2,cy=H/2,st={ok:'kész',limited:'korlátozva',sleeping:'alszik'};
 const pos=L.map((a,k)=>{const t=-Math.PI/2+k*2*Math.PI/Math.max(L.length,1);return [cx+Math.cos(t)*118,cy+Math.sin(t)*72]});
 const svg=db80Svg('svg',{class:'db80-mapl',viewBox:'0 0 '+W+' '+H,'aria-hidden':'true',preserveAspectRatio:'none'},
  ...pos.map(([x,y],k)=>db80Svg('path',{d:'M'+cx+' '+cy+' C'+cx+' '+((cy+y)/2)+' '+x+' '+((cy+y)/2)+' '+x+' '+y,class:busyIds.includes(L[k].id)?'on':''})));
 const node=(a,[x,y])=>h('button',{class:'db80-mn '+(a.state||'')+(busyIds.includes(a.id)?' busy':''),style:'left:'+(x/W*100).toFixed(2)+'%;top:'+(y/H*100).toFixed(2)+'%',
  onclick:()=>go('agents')},h('span',{'aria-hidden':'true'},String(a.name||a.id||'?').slice(0,1).toUpperCase()),h('small',{},a.name||a.id),h('span',{class:'db80-sr'},', '+(busyIds.includes(a.id)?'dolgozik':st[a.state]||a.state)));
 return h('div',{class:'db80-map',role:'group','aria-label':'Ügynöktérkép'},svg,
  h('div',{class:'db80-mc',style:'left:50%;top:50%',role:'img','aria-label':'Alfréd, az irányító'},h('span',{},ico80('bolt',18))),...L.map((a,k)=>node(a,pos[k])))}
function db80Agents(){const A=(M80.ag&&M80.ag.agents)||[],live=A.filter(a=>a.state!=='soon'),ok=live.filter(a=>a.state==='ok').length;
 const p=live.length?ok/live.length:0,ug=m80D('ugynokok'),now=(ug&&ug.now)||[],busy=now[0]||null,w=m80Watch(),wl=w.L.filter(x=>x.state!=='soon').length;
 return db80Card('wide','Ügynökök',A.length?live.length+' bekapcsolva':'betöltés…',db80Rb('db80ne','Ügynökök megnyitása',()=>go('agents')),
  h('div',{class:'db80-ag'},h('div',{class:'db80-agl'},h('div',{class:'db80-dim'},'Kész ügynök most'),h('div',{style:'display:flex;align-items:center;gap:10px;flex-wrap:wrap'},h('span',{class:'db80-big'},A.length?String(ok):'–'),
    A.length?h('span',{class:'db80-chip'+(ok<live.length?' warn':'')},ok<live.length?'KORLÁTOZVA '+(live.length-ok):'KÉSZ'):null),
    h('div',{class:'db80-gauge',role:'img','aria-label':live.length?'Az ügynökök '+Math.round(p*100)+'%-a kész':'Nincs ügynökadat',style:'--p:'+p.toFixed(3)},h('div',{}),h('b',{},live.length?Math.round(p*100)+'%':'')),
    h('div',{class:'db80-dim'},wl?'Figyelők: '+w.fresh+'/'+wl+' friss':'Figyelők: nincs adat')),
   live.length?db80Map(live,now.map(x=>x.id)):h('p',{class:'db80-empty'},A.err?'Az ügynöklista nem tölthető be.':'Betöltés…')),
  h('div',{class:'db80-busy'},busy?h('span',{class:'db80-orb','aria-hidden':'true'}):h('span',{},ico80('bolt',18)),
   h('span',{},h('b',{},busy?busy.name+' dolgozik':'Most egyik ügynök sem dolgozik'),h('small',{},busy?busy.title:'A kérésed a parancsmezőből indul.'))))}
function db80Report(){const R=REP.d,secs=R?rep80Sections(R):[],done=secs.filter(x=>x[1]).length,closed=R&&R.status==='closed';
 return db80Card('acc','Napi jelentés',R?(closed?'lezárva':R.exists?'folyamatban':'még nincs elkezdve'):'betöltés…',db80Rb('db80ne','Napi jelentés megnyitása',()=>go('rep80')),
  h('button',{class:'db80-pill',onclick:()=>go('rep80')},ico80(closed?'check':'plus',16),closed?'Megnézem':R&&R.exists?'Folytatom':'Elkezdem'),
  h('div',{class:'db80-foot'},h('span',{class:'db80-big'},R?done+'/'+secs.length:'–'),h('small',{},'szakasz',h('br',{}),'kitöltve')))}
function db80NextItem(){const nd=m80D('napom');return nd?ph80Next(nd.items):null}
function db80Next(){const nd=m80D('napom'),nx=db80NextItem();
 return db80Card('','Következik',nd?(nd.counts?(nd.counts.today||0)+' mai tétel':''):'betöltés…',db80Rb('plus','Új teendő',()=>m80Fire('teendo')),
  nx?h('div',{class:'db80-nx'},h('button',{class:'db80-nxc',onclick:()=>go(nx.type==='event'?'calendar':'tasks')},
    h('time',{class:nx.bucket==='overdue'?'late':''},nx.bucket==='overdue'?'lejárt':nx.time?'ma '+db80Hm(nx.time):'ma'),
    h('b',{},nx.title||'–'),h('small',{},h('i',{}),PH80TYPE[nx.type]||'Tétel'))):
   h('p',{class:'db80-empty',style:'margin-top:auto'},nd?'Mára nincs több tétel.':'Nincs adat a mai napról.'))}
/* időjárás (3. videó: „AI chat card”): napsáv + a napi csúcshőmérséklet görbéje, csak a tárolt előrejelzésből */
function db80Curve(days){const v=days.map(d=>+d.max),mn=Math.min(...v),mx=Math.max(...v),W=200,H=44,n=v.length;if(n<2)return null;
 const pts=v.map((t,k)=>[(k/(n-1)*W).toFixed(1),(H-6-(mx===mn?.5:(t-mn)/(mx-mn))*(H-12)).toFixed(1)]);
 return db80Svg('svg',{class:'db80-curve',viewBox:'0 0 '+W+' '+H,preserveAspectRatio:'none','aria-hidden':'true'},
  db80Svg('path',{d:'M'+pts.map(p=>p.join(' ')).join(' L')+' L'+W+' '+H+' L0 '+H+' Z',class:'a'}),db80Svg('path',{d:'M'+pts.map(p=>p.join(' ')).join(' L'),class:'l'}))}
function db80Weather(){const wx=m80D('idojaras'),t=T70.data.idojaras,why=t&&t.reason;
 if(!wx||!wx.now)return db80Card('','Időjárás','',db80Rb('db80ne','Csempék megnyitása',()=>go('home')),h('p',{class:'db80-empty',style:'margin-top:auto'},why||'Nincs időjárás-adat.'),
  t&&t.data&&t.data.configured===false?h('button',{class:'db80-pill',style:'background:var(--ph-bg)',onclick:()=>go('settings')},'Város beállítása'):null);
 const D5=(wx.days||[]).slice(0,5);
 return db80Card('sky','Időjárás',(wx.place||wx.city||'')+(wx.stale?' · régi adat':''),db80Rb('db80ne','Időjárás a csempék között',()=>go('home')),
  h('div',{class:'db80-wx'},h('div',{class:'db80-big'},Math.round(wx.now.temp)+'°'),h('div',{},h('b',{},wx.now.text||''),h('small',{},D5[0]?'max '+Math.round(D5[0].max)+'° · min '+Math.round(D5[0].min)+'°':''))),
  db80Curve(D5),
  h('div',{class:'db80-days',role:'list','aria-label':'Előrejelzés'},D5.map(d=>h('span',{role:'listitem'},h('small',{},d.dow),h('b',{},Math.round(d.max)+'°'),h('small',{},Math.round(d.min)+'°')))))}
function db80Week(){const W=(D&&D.week)||[],mx=Math.max(4,...W.map(w=>w.n||0)),top=Math.ceil(mx/4)*4,ax=[0,1,2,3,4].map(i=>Math.round(top*i/4));
 return db80Card('','Heti terhelés','nyitott tételek naponta',h('span',{class:'db80-seg'},ico80('calendar',14),'Ez a hét'),
  W.length?h('div',{class:'db80-chart',role:'img','aria-label':'Nyitott tételek a héten: '+W.map(w=>w.dow+' '+w.n).join(', ')},
   h('div',{class:'db80-ax'},ax.map(v=>h('span',{},String(v)))),
   h('div',{class:'db80-bars'},W.map(w=>h('div',{class:'db80-bar'+(w.today?' on':'')},w.today?h('em',{},String(w.n)):null,
    h('div',{style:'height:calc('+Math.max(0,(w.n||0)/top)+' * (100% - 56px))'}),h('b',{},w.dow))))):
   h('p',{class:'db80-empty'},'Nincs heti adat.'))}
function db80Day(){const nd=m80D('napom'),W=(D&&D.week)||[],L=nd?(nd.items||[]).filter(i=>i.bucket!=='done'):[],nx=db80NextItem();
 const tli=i=>h('button',{class:'db80-tli'+(i===nx?' nx':''),onclick:()=>go(i.type==='event'?'calendar':'tasks')},
  h('time',{class:i.bucket==='overdue'?'late':''},i.bucket==='overdue'?'lejárt':i.time?db80Hm(i.time):'ma'),h('i',{}),h('span',{},i.title||'–'));
 const now=nx?h('div',{class:'db80-now','aria-label':'Most következik'},h('h3',{},'Most következik'),h('p',{},nx.title||'–'),
   h('div',{class:'db80-chips'},h('span',{class:'a'},PH80TYPE[nx.type]||'Tétel'),h('span',{},nx.bucket==='overdue'?'lejárt':nx.time?db80Hm(nx.time):'időpont nélkül')),
   h('button',{class:'db80-pill',onclick:()=>go(nx.type==='event'?'calendar':'tasks')},'Megnyitás')):
  h('div',{class:'db80-now'},h('h3',{},'Most következik'),h('p',{},nd?'Mára nincs több tétel – nyugodt nap.':'Betöltés…'));
 return db80Card('','Mai menetrend',D&&D.date_label||'',db80Rb('db80ne','Naptár megnyitása',()=>go('calendar')),
  W.length?h('div',{class:'db80-wk'},W.map(w=>h('span',{class:w.today?'on':''},w.dow,h('b',{},String(w.day)),h('u',{class:w.n?'':'z'})))):null,
  h('div',{class:'db80-day'},h('div',{class:'db80-tl'},L.length?L.slice(0,5).map(tli):h('p',{class:'db80-empty'},nd?'Mára nincs ütemezett tétel.':'Betöltés…')),now))}
/* a fenti kártyák már mutatják ezeket – a csempeblokk a többit hozza (a Főoldal elrendezését nem írja át) */
const DB80DUP=['radvar','ugynokok','napom','idojaras'];
function db80Grid(){const keep=T70.lay;if(!keep)return t70Grid();
 T70.lay=keep.filter(x=>!DB80DUP.includes(x.id));try{return t70Grid()}finally{T70.lay=keep}}
function db80Tiles(){const n=T70.lay?T70.lay.filter(x=>x.on&&T70.meta&&T70.meta[x.id]&&!DB80DUP.includes(x.id)).length:0;
 return [h('div',{class:'db80-th'},h('div',{},h('h2',{},'Alfréd csempéi'),h('small',{},n?'további '+n+' csempe · valós adat, a Főoldal sorrendjében':'Csempék betöltése…')),
   h('button',{class:'db80-link',onclick:()=>{go('home')}},'Csempék szerkesztése')),
  h('div',{class:'db80-tiles o63'},h('div',{class:'o63w alap d80'},...db80Grid()))]}
function db80Switch(){return h('nav',{class:'db80-sw','aria-label':'Nézetmód'},
 h('button',{'aria-current':'page',onclick:()=>go('dash80')},h('i',{}),'Áttekintés'),
 h('button',{onclick:()=>{PH80.hud=true;go('hud80')}},'Kijelző'),
 h('button',{onclick:()=>go('home')},'Csempék'))}
function db80Draw(loaded){const v=$('v-dash80');if(!v)return;document.body.classList.add('db80-on');
 if(!loaded){m80Load(false);Promise.all([rep80Load(false),t70Refresh()]).then(()=>{if(view==='dash80')db80Draw(true)})}
 const a=document.activeElement,keep=a&&a.id==='db80-in'?[a.selectionStart,a.selectionEnd]:null,y=window.scrollY;
 v.replaceChildren(h('div',{class:'db80 af80'},h('div',{class:'db80-in'},db80Top(),
  h('div',{class:'db80-hero'},h('div',{class:'db80-askw'},af80Island(),db80Ask()),db80Kpis()),
  af80Recap(),af80Rad(),
  h('div',{class:'db80-row'},db80Agents(),db80Report(),db80Next(),db80Weather()),
  h('div',{class:'db80-row2'},db80Week(),db80Day()),
  ...db80Tiles()),db80Switch()));
 if(keep){const i=$('db80-in');if(i){i.focus();try{i.setSelectionRange(keep[0],keep[1])}catch(e){}}}
 if(loaded)window.scrollTo(0,y)}
/* ---------- affectUI-minták saját kóddal (Agent Island, Agent Recap / Away Summary, Approval Card) ---------- */
const AF80={open:false,prev:null,K:'alfred.seen80'};
const af80Iso=d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')+'T'+String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0')+':'+String(d.getSeconds()).padStart(2,'0');
try{AF80.prev=localStorage.getItem(AF80.K)}catch(e){}
function af80Mark(){try{localStorage.setItem(AF80.K,af80Iso(new Date()))}catch(e){}}
addEventListener('pagehide',af80Mark);document.addEventListener('visibilitychange',()=>{if(document.hidden)af80Mark()});
setInterval(()=>{if(!document.hidden)af80Mark()},60000);
/* lépések: az ügynöklista valós naplójából (ügynökönként a legutóbbi 6 eszközhívás, 24 óra) */
function af80Steps(){const A=(M80.ag&&M80.ag.agents)||[],L=[];
 for(const a of A){for(const x of (a.log||[]))L.push({ts:x.ts,ok:x.ok,who:a.name||a.id,what:x.tool,full:(a.log||[]).length>=6});
  for(const j of (a.jobs||[]))if(j.last_run)L.push({ts:j.last_run,ok:!!j.last_ok,who:a.name||a.id,what:j.name||j.tool||'ütemezett futás',job:true})}
 return L.sort((x,y)=>String(y.ts).localeCompare(String(x.ts)))}
function af80Busy(){const ug=m80D('ugynokok');return (ug&&ug.now)||[]}
/* Ügynök-sziget: mit csinál most Alfréd – kicsi pill, kattintásra a legutóbbi lépések */
function af80Island(){const now=af80Busy(),rad=m80Rad().length,b=now[0],st=af80Steps().slice(0,5);
 const label=b?b.name+': '+b.title:rad?rad+' döntés vár rád':'Alfréd figyel – most nem dolgozik senki';
 const pill=h('button',{class:'af80-pill','aria-expanded':AF80.open?'true':'false','aria-controls':'af80-pan',onclick:()=>{AF80.open=!AF80.open;af80Redraw(true)}},
  b?h('span',{class:'db80-orb','aria-hidden':'true'}):h('span',{class:'af80-dot'+(rad?' warn':''),'aria-hidden':'true'},h('i',{})),
  h('span',{},label,b&&b.since?h('small',{},b.since+' óta'):null));
 const pan=AF80.open?h('div',{class:'af80-pan',id:'af80-pan',role:'region','aria-label':'Ügynök-sziget részletei'},
  h('h3',{},'Most'),now.length?h('ul',{},now.map(x=>h('li',{},h('time',{},x.since||'most'),h('span',{},x.name+' – '+x.title),h('b',{},'fut')))):h('p',{},'Egyik ügynök sem dolgozik.'),
  h('h3',{},'Legutóbbi lépések'),st.length?h('ul',{},st.map(x=>h('li',{},h('time',{},String(x.ts).slice(11,16)),h('span',{},x.who+' · '+x.what),h('b',{class:x.ok?'':'bad'},x.ok?'kész':'hiba')))):h('p',{},'Az elmúlt 24 órában nem volt eszközhívás.'),
  h('div',{class:'af80-acts'},h('button',{onclick:()=>go('agents')},'Ügynökök'),h('button',{class:'gh',onclick:()=>go('rad')},rad?'Rád vár ('+rad+')':'Rád vár'))):null;
 return h('div',{class:'af80-isl',onkeydown:e=>{if(e.key==='Escape'&&AF80.open){AF80.open=false;af80Redraw(true);const p=document.querySelector('.af80-pill');if(p)p.focus()}}},pill,pan)}
/* Amíg távol voltál: csak ha volt korábbi látogatás (20 percnél régebben) és azóta történt valami */
function af80Recap(){const prev=AF80.prev;if(!prev)return null;const since=new Date(prev);if(isNaN(since)||Date.now()-since<20*60000)return null;
 const S=af80Steps().filter(x=>String(x.ts)>prev),rad=m80Rad().length;if(!S.length&&!rad)return null;
 const ok=S.filter(x=>x.ok),bad=S.filter(x=>!x.ok),capped=S.some(x=>x.full);
 const now=new Date(),H=Array(24).fill(0),HB=Array(24).fill(0);
 for(const x of S){const t=new Date(x.ts),k=23-Math.floor((now-t)/3600000);if(k>=0&&k<24){H[k]++;if(!x.ok)HB[k]++}}
 const mx=Math.max(1,...H),hm=d=>String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0');
 const li=x=>h('li',{},h('time',{},String(x.ts).slice(11,16)),x.who+' · '+x.what);
 const ago=Math.round((now-since)/3600000);
 return h('section',{class:'af80-rec','aria-label':'Amíg távol voltál'},
  h('div',{class:'af80-night'},h('div',{class:'af80-rech'},h('h2',{},'Amíg távol voltál',h('small',{},(ago>=1?ago+' órája, ':'')+(since.toDateString()===now.toDateString()?'ma ':'')+hm(since)+' óta')),
    h('button',{class:'af80-ok',onclick:()=>{af80Mark();AF80.prev=af80Iso(new Date());af80Redraw(true)}},'Rendben, láttam')),
   S.length?null:h('p',{class:'db80-empty'},'Közben egyik ügynök sem lépett – csak a döntésed vár.'),
   S.length?h('div',{class:'af80-hours',role:'img','aria-label':'Ügynöklépések óránként az elmúlt 24 órában: '+S.length+(capped?' vagy több':'')},H.map((n,k)=>h('i',{class:n?(HB[k]?'bad':'on'):'',style:'height:'+Math.round(n/mx*100)+'%'}))):null,
   S.length?h('div',{class:'af80-ax'},h('span',{},'24 órája'),h('span',{},'12 órája'),h('span',{},'most')):null),
  h('div',{class:'af80-board'},
   h('div',{class:'af80-col need'},h('h3',{},'Rád vár',h('b',{},String(rad))),h('p',{},rad?'Jóváhagyásodra vár – addig semmi nem megy ki.':'Nincs nyitott döntés.'),rad?h('button',{onclick:()=>go('rad')},'Megnyitás'):null),
   h('div',{class:'af80-col bad'},h('h3',{},'Hiba',h('b',{},String(bad.length))),bad.length?h('ul',{},bad.slice(0,3).map(li)):h('p',{},'Nem volt hibás lépés.'),bad.length?h('button',{onclick:()=>go('agents')},'Ügynökök'):null),
   h('div',{class:'af80-col ok'},h('h3',{},'Kész',h('b',{},String(ok.length)+(capped?'+':''))),ok.length?h('ul',{},ok.slice(0,3).map(li)):h('p',{},'Nem futott sikeres lépés.'))))}
/* Rád vár: a Rád vár oldal kártyái (radCard) – ugyanazok a gombok, új végpont nélkül */
function af80Rad(){const L=m80Rad();if(!L.length||typeof radCard!=='function')return null;const cards=L.slice(0,3).map(radCard).filter(Boolean);if(!cards.length)return null;
 return h('section',{class:'af80-rad','aria-label':'Rád vár'},h('div',{class:'af80-radh'},h('h2',{},'Rád vár · '+L.length+' döntés'),L.length>3?h('button',{class:'db80-link',onclick:()=>go('rad')},'Mind ('+L.length+')'):null),
  h('div',{class:'af80-radl'},cards))}
function af80Redraw(){if(view==='dash80')db80Draw(true);else if(view==='ma80')ph80Draw(true);
 if(AF80.open){const p=document.querySelector('.af80-pill');if(p)p.focus()}}
/* telefonon is: a sziget a fejléc alá, az összefoglaló a kiemelt kártya alá */
{const _p=ph80Draw;ph80Draw=function(){const r=_p.apply(this,arguments);const root=document.querySelector('#v-ma80 .ph80');if(root){root.classList.add('af80');
 const hd=root.querySelector('.ph80-hd');if(hd)hd.after(af80Island());const hero=root.querySelector('.ph80-hero'),rc=af80Recap();if(hero&&rc)hero.after(rc)}return r};RENDER.ma80=ph80Draw}
RENDER.dash80=db80Draw;
setInterval(()=>{if(view==='dash80'&&!document.hidden){m80Load(false);t70Refresh().then(()=>{if(view==='dash80')db80Draw(true)})}},30000);
/* asztali méreten a Kijelző mód (hud80) helyett az Áttekintés nyílik; telefonon a ma80 */
{const _g=go;go=function(v,sub){if(v==='hud80'&&!ph80Phone()&&!PH80.hud)v='dash80';if(v==='dash80'&&ph80Phone())v='ma80';if(v==='dash80')PH80.hud=false;
 if(v!=='dash80')document.body.classList.remove('db80-on');return _g.call(this,v,sub)}}
{const _r=m80Redraw;m80Redraw=function(){if(view==='dash80'){db80Draw(true);return}return _r.apply(this,arguments)}}
'''
