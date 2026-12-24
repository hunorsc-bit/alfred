// Alfréd felülete. Külső szöveg mindig textContent-tel kerül a lapra.
import { muszer } from './muszer.js';

const gyoker = document.getElementById('gyoker');
const a = { nev: '', lap: 'hud', uzenetek: new Map(), engedelyek: [], teendok: null, hud: null, agy: 'auto', dolgozik: '', elerheto: true, piszkozat: '' };
const szeles = matchMedia('(min-width: 900px)');
let ora = 0, hudOra = 0;

function h(cimke, tul = {}, ...gyerekek) {
  const e = document.createElement(cimke);
  for (const [k, v] of Object.entries(tul)) {
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'class') e.className = v;
    else if (k in e && typeof v !== 'string') e[k] = v;
    else if (v !== null && v !== undefined) e.setAttribute(k, v);
  }
  e.append(...gyerekek.flat().filter((g) => g !== null && g !== undefined && g !== false));
  return e;
}

class ApiHiba extends Error { constructor(kod, szoveg) { super(szoveg); this.kod = kod; } }

async function api(ut, test) {
  let v;
  try {
    v = await fetch('/api/' + ut, test === undefined ? { cache: 'no-store' }
      : { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Alfred': '1' }, body: JSON.stringify(test) });
  } catch { elerheto(false); throw new ApiHiba(0, 'Nem érem el a gépet. Ébren van a Legion Go, és be van kapcsolva a Tailscale?'); }
  elerheto(true);
  const adat = await v.json().catch(() => ({}));
  if (v.status === 401 && ut !== 'belepes') { indul(); throw new ApiHiba(401, 'Lépj be újra.'); }
  if (!v.ok) throw new ApiHiba(v.status, adat.hiba || 'Váratlan hiba történt.');
  return adat;
}

function elerheto(igen) {
  a.elerheto = igen;
  const e = document.querySelector('.elerheto');
  if (e && e.classList.contains('nem') === igen) { e.classList.toggle('nem', !igen); e.textContent = igen ? 'Elérhető' : 'A gép nem érhető el'; }
  if (hud) hudAllapot();
}

const szam = (x, t = 0) => x.toLocaleString('hu-HU', { minimumFractionDigits: t, maximumFractionDigits: t });
const oraperc = (mp) => new Date(mp * 1000).toLocaleTimeString('hu-HU', { hour: '2-digit', minute: '2-digit' });
const ido = (mp) => new Date(mp * 1000).toLocaleString('hu-HU', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });

// --- belépés
async function indul() {
  clearTimeout(ora); clearTimeout(hudOra); hud = null;
  let en;
  try { en = await api('en'); } catch (e) {
    gyoker.replaceChildren(h('main', { class: 'belepes' }, h('h1', {}, 'Alfréd'), h('p', {}, e.message),
      h('button', { class: 'fo-gomb', onclick: indul }, 'Újra')));
    return;
  }
  if (en.bent) { a.nev = en.nev; vaz(); return; }
  const elso = !en.van_pin;
  if (elso && !en.helyi) {
    gyoker.replaceChildren(h('main', { class: 'belepes' }, h('h1', {}, 'Alfréd'),
      h('p', {}, 'Az első PIN-t a Legion Go böngészőjében kell megadni. Utána itt is be tudsz lépni.')));
    return;
  }
  const mezo = h('input', { class: 'mezo', type: 'password', inputmode: 'numeric', autocomplete: elso ? 'new-password' : 'current-password', id: 'pin', maxLength: 12, required: true });
  const hiba = h('p', { class: 'hibas', role: 'alert' });
  const gomb = h('button', { class: 'fo-gomb' }, elso ? 'PIN mentése' : 'Belépés');
  gyoker.replaceChildren(h('main', { class: 'belepes' }, h('div', { class: 'belepes-gomb' }, muszer().elem), h('h1', {}, elso ? 'Válassz PIN-t' : 'Alfréd'),
    h('p', { class: 'halk' }, elso ? '6–12 számjegy. Ezzel lépsz be a telefonodról is.' : 'Add meg a PIN-kódodat.'),
    h('form', { onsubmit: async (e) => {
      e.preventDefault(); gomb.disabled = true; hiba.textContent = '';
      try { await api(elso ? 'kezdo' : 'belepes', { pin: mezo.value }); indul(); } catch (x) { hiba.textContent = x.message; mezo.value = ''; mezo.focus(); gomb.disabled = false; }
    } }, h('label', { for: 'pin', class: 'rejtett' }, 'PIN'), mezo, hiba, gomb)));
  mezo.focus();
}

// --- váz
let folyam, torzs, fulek, beiras, bevitel, oldal, hud, kuld = () => {};
const LAPOK = [['hud', 'HUD'], ['beszelgetes', 'Beszélgetés'], ['teendok', 'Teendők'], ['allapot', 'Állapot']];

function vaz() {
  a.uzenetek.clear(); a.engedelyek = [];
  fulek = h('nav', { class: 'lapfulek', 'aria-label': 'Oldalak' });
  torzs = h('main', { class: 'torzs' });
  folyam = h('div', { class: 'folyam', role: 'log', 'aria-label': 'Beszélgetés' });
  hud = hudEpit();
  bevitelEpit();
  gyoker.replaceChildren(h('div', { class: 'vaz' },
    h('header', { class: 'fej' }, h('h1', {}, 'Alfréd'), h('time', { class: 'most' }, h('span'), h('b')), h('span', { class: 'elerheto', role: 'status' }, 'Elérhető')), torzs, beiras, fulek));
  lapra(a.lap); frissit(true);
}

function fulrajz() {
  const db = a.engedelyek.length;
  fulek.replaceChildren(...LAPOK.map(([k, n]) =>
    h('button', { 'aria-current': a.lap === k ? 'page' : null, onclick: () => lapra(k) }, n,
      k === 'beszelgetes' && db ? h('span', { class: 'jelveny' }, String(db), h('span', { class: 'rejtett' }, ' jóváhagyásra vár')) : null)));
}

function lapra(lap) {
  a.lap = lap; fulrajz();
  oldal = h('section', { class: 'oldal' });
  const ketto = szeles.matches && lap === 'beszelgetes';
  torzs.className = 'torzs lap-' + lap + (ketto ? ' ketto' : '');
  beiras.hidden = lap !== 'hud' && lap !== 'beszelgetes';
  if (lap === 'hud') { torzs.replaceChildren(hud.elem); utolsoRajz(); hudTolt(); } else clearTimeout(hudOra);
  if (lap === 'beszelgetes') { torzs.replaceChildren(folyam, ...(ketto ? [oldal] : [])); folyam.scrollTop = folyam.scrollHeight; }
  if (lap === 'teendok' || lap === 'allapot') torzs.replaceChildren(oldal);
  if (lap === 'hud' || ketto || lap === 'teendok') teendokTolt();
  if (lap === 'allapot') allapotTolt();
}

// --- beírás: a HUD-on és a beszélgetésben ugyanaz a mező
function bevitelEpit() {
  const kuldGomb = h('button', { class: 'fo-gomb' }, 'Küldés');
  bevitel = h('textarea', { rows: '1', id: 'uzenet', placeholder: 'Írj Alfrédnak', enterkeyhint: 'send', oninput: magassag,
    onkeydown: (e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); kuld(); } } });
  bevitel.value = a.piszkozat;
  const hiba = h('p', { class: 'hibas', role: 'alert', hidden: true });
  const agyak = h('fieldset', { class: 'agyak' }, h('legend', { class: 'rejtett' }, 'Ki válaszoljon'),
    [['auto', 'Alfréd dönt'], ['helyi', 'Csak a gépen'], ['claude', 'Claude']].map(([v, n]) =>
      h('label', {}, h('input', { type: 'radio', name: 'agy', value: v, checked: a.agy === v, onchange: () => { a.agy = v; } }), n)));
  let kulcs = null, utolso = '';
  kuld = async (szoveg = bevitel.value) => {
    szoveg = szoveg.trim();
    if (!szoveg || kuldGomb.disabled) return;
    const beirt = szoveg === bevitel.value.trim();
    // Ugyanaz a kulcs megy újraküldéskor, így gyenge térerőn sem dolgozza fel kétszer.
    if (szoveg !== utolso || !kulcs) { kulcs = Array.from(crypto.getRandomValues(new Uint8Array(12)), (b) => b.toString(16).padStart(2, '0')).join(''); utolso = szoveg; }
    kuldGomb.disabled = true; hiba.hidden = true;
    try {
      await api('uzenet', { szoveg, agy: a.agy, kulcs });
      kulcs = null; if (beirt) { bevitel.value = ''; magassag(); }
      kuldGomb.disabled = false; // a következő üzenet ne várjon a frissítésre
      await frissit(true);
      if (a.lap === 'hud') { hud.elem.scrollTop = 0; hudTolt(); }
    } catch (e) { hiba.textContent = e.message + (beirt ? ' Az üzeneted itt maradt.' : ''); hiba.hidden = false; }
    kuldGomb.disabled = false;
  };
  beiras = h('form', { class: 'beiras', onsubmit: (e) => { e.preventDefault(); kuld(); } }, hiba, agyak,
    h('div', { class: 'sor' }, h('label', { for: 'uzenet', class: 'rejtett' }, 'Üzenet'), bevitel, kuldGomb));
}

function magassag() { a.piszkozat = bevitel.value; bevitel.style.height = 'auto'; bevitel.style.height = Math.min(bevitel.scrollHeight + 3, innerHeight * .34) + 'px'; }

function koszontes() {
  const o = new Date().getHours();
  const k = o < 5 ? 'Jó éjt' : o < 10 ? 'Jó reggelt' : o < 18 ? 'Jó napot' : 'Jó estét';
  return h('div', { class: 'koszontes' }, h('h2', {}, k + (a.nev ? ', ' + a.nev : '') + '!'),
    h('p', { class: 'halk' }, 'Írj be egy teendőt vagy egy kérdést.'));
}

// --- HUD: minden szám mérés vagy a saját adattárból megszámolt érték
const SVG = 'http://www.w3.org/2000/svg';
function gorbe(pontok, osztaly) {
  const s = document.createElementNS(SVG, 'svg');
  s.setAttribute('viewBox', '0 0 118 40'); s.setAttribute('preserveAspectRatio', 'none'); s.setAttribute('class', 'gorbe ' + osztaly); s.setAttribute('aria-hidden', 'true');
  const uj = (nev, t) => { const e = document.createElementNS(SVG, nev); for (const [k, v] of Object.entries(t)) e.setAttribute(k, v); s.append(e); };
  for (const y of [1, 20, 39]) uj('path', { d: `M0 ${y}H118`, class: 'racs' });
  for (let x = 0; x <= 118; x += 11.8) uj('path', { d: `M${x} 37V39`, class: 'racs' });
  const xy = pontok.map((v, i) => [118 - (pontok.length - 1 - i) * 2, 39 - v * .38]);
  if (xy.length > 1) {
    const v = xy.map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join('L');
    uj('path', { d: `M${v}V39H${xy[0][0]}Z`, class: 'alj' }); uj('path', { d: 'M' + v, class: 'vonal' });
  }
  return s;
}

function panel(cim, osztaly = '') {
  const jobb = h('span', { class: 'panel-jobb' }), test = h('div', { class: 'panel-test' });
  return { elem: h('section', { class: 'panel ' + osztaly }, h('header', {}, h('h2', {}, cim), jobb), test), jobb, test };
}

function hudEpit() {
  const m = muszer(), sarok = {};
  const doboz = h('div', { class: 'muszer' }, m.elem, [['cpu', 'Processzor', 'bf'], ['memoria', 'Memória', 'jf'], ['akku', 'Akku', 'ba'], ['tarhely', 'Tárhely', 'ja']].map(([k, n, hely]) => {
    sarok[k] = h('b', {}, '–'); return h('p', { class: 'sarok ' + hely }, h('span', {}, n), sarok[k]);
  }));
  const cim = h('p', { class: 'hud-cim' }), al = h('p', { class: 'halk' });
  const gombok = h('div', { class: 'gombok' }, [['teendőim', 'Teendőim', 'mi vár rád'], ['mentés', 'Mentés most', 'és próba'], ['állapot', 'Állapot', 'mi működik'], ['mit tudsz', 'Mit tudsz?', 'parancsok']].map(([p, n, l]) =>
    h('button', { onclick: () => kuld(p) }, h('b', {}, n), h('span', {}, l))));
  const p = { utolso: panel('Legutóbb', 'utolso'), teendok: panel('Teendők'), agyak: panel('Ki válaszolt ma'), gep: panel('Gép'), rendszer: panel('Rendszer'), naplo: panel('Napló') };
  const elem = h('div', { class: 'hud' },
    h('div', { class: 'kozep' }, doboz, h('div', { class: 'hud-szoveg' }, cim, al), p.utolso.elem, gombok),
    h('div', { class: 'jobb' }, p.teendok.elem, p.agyak.elem, p.naplo.elem),
    h('div', { class: 'bal' }, p.gep.elem, p.rendszer.elem));
  return { elem, m, sarok, cim, al, p };
}

function hudAllapot() {
  const dolgozik = [...a.uzenetek.values()].some((u) => u.allapot === 'dolgozom'), db = a.engedelyek.length, t = a.hud?.teendok;
  const [allapot, cim, al] = !a.elerheto ? ['nincs', 'Nem érem el a gépet', 'Ébren van a Legion Go, és be van kapcsolva a Tailscale?']
    : dolgozik && a.dolgozik === 'claude' ? ['claude', 'A Claude dolgozik rajta', 'A kérdés kitakarva ment ki a gépről']
      : dolgozik ? ['helyi', 'Dolgozom rajta', a.dolgozik === 'helyi' ? 'A helyi modell válaszol, a gépen' : 'Sorra veszem']
        : db ? ['var', 'Rád várok', db === 1 ? 'Egy művelet a jóváhagyásodra vár' : `${db} művelet a jóváhagyásodra vár`]
          : ['kesz', 'Készen állok', t ? `${t.nyitott} nyitott teendő, ma ${t.ma_kesz} készült el` : ''];
  hud.m.allit(allapot); hud.elem.dataset.allapot = allapot;
  if (!a.elerheto && a.hud) hud.p.gep.jobb.textContent = 'utolsó adat: ' + oraperc(a.hud.most);
  if (hud.cim.textContent !== cim) hud.cim.textContent = cim;
  if (hud.al.textContent !== al) hud.al.textContent = al;
}

function utolsoRajz() {
  const lista = [...a.uzenetek.values()].sort((x, y) => x.id - y.id), v = lista.findLast((u) => u.ki === 'alfred'), k = lista.findLast((u) => u.ki === 'te' && (!v || u.id < v.id));
  const { test, jobb } = hud.p.utolso;
  jobb.textContent = v ? oraperc(v.ido) : '';
  if (a.engedelyek.length) { hud.p.utolso.elem.classList.add('var'); test.replaceChildren(...a.engedelyek.map(cedula)); return; }
  hud.p.utolso.elem.classList.remove('var');
  if (!v) { test.replaceChildren(koszontes()); return; }
  const hosszu = v.szoveg.length > 360 || v.szoveg.split('\n').length > 7;
  test.replaceChildren(k ? h('p', { class: 'kerdes' }, k.szoveg) : '', uzenetElem(v), hosszu ? h('button', { class: 'sor-gomb', onclick: () => lapra('beszelgetes') }, 'Teljes válasz') : '');
}

const mennyi = (mp) => mp < 3600 ? `${Math.max(1, Math.round(mp / 60))} perce` : mp < 172800 ? `${Math.floor(mp / 3600)} órája` : `${Math.floor(mp / 86400)} napja`;
const sorElem = (nev, ertek, jo = true) => h('div', { class: 'meres' + (jo ? '' : ' gond') }, h('span', {}, nev), h('span', {}, ertek));

function hudRajz() {
  const d = a.hud, { cpu, memoria, tarhely, akku, gorbe: gb } = d.gep, p = hud.p, sz = (x) => x === null || x === undefined ? '–' : szam(x) + '%';
  hud.m.mutat(d);
  for (const [k, v] of [['cpu', cpu], ['memoria', memoria?.szazalek], ['akku', akku?.szazalek], ['tarhely', tarhely.szazalek]]) hud.sarok[k].textContent = sz(v);

  const mero = (nev, ertek, pontok, osztaly) => {
    const jo = pontok.filter((x) => x !== null);
    return h('div', { class: 'mero' }, h('div', { class: 'mero-fej' }, h('span', {}, nev), h('b', {}, ertek)), gorbe(jo, osztaly),
      h('p', { class: 'halk apro' }, jo.length > 1 ? `Utolsó ${Math.max(1, Math.round((jo.length - 1) * gb.lepes / 60))} perc, csúcs ${sz(Math.max(...jo))}` : 'A görbe most kezd gyűlni'));
  };
  p.gep.jobb.textContent = `${mennyi(d.most - d.indult)} fut`;
  p.gep.test.replaceChildren(mero('Processzor', sz(cpu), gb.cpu, 'egy'),
    mero('Memória', memoria ? `${szam(memoria.hasznalt, 1)} / ${szam(memoria.ossz, 1)} GB` : 'nincs adat', gb.memoria, 'ketto'),
    sorElem('Tárhely', `${szam(tarhely.hasznalt)} / ${szam(tarhely.ossz)} GB`, tarhely.szazalek <= 92),
    sorElem('Akku', akku ? `${szam(akku.szazalek)}%, ${akku.tolton ? 'töltőn' : 'akkuról'}` : 'nincs adat', !akku || akku.szazalek >= 15 || akku.tolton));

  const gond = d.rendszer.filter((s) => !s.jo).length;
  p.rendszer.jobb.textContent = gond ? `${gond} figyelmeztetés` : 'minden rendben'; p.rendszer.jobb.classList.toggle('hibas', !!gond);
  p.rendszer.test.replaceChildren(...d.rendszer.map((s) => h('div', { class: 'meres led' + (s.jo ? '' : ' gond') }, h('span', {}, s.nev), h('span', {}, s.szoveg))));

  const ossz = Object.values(d.agyak).reduce((x, y) => x + y.db, 0);
  p.agyak.jobb.textContent = ossz ? `${ossz} válasz` : '';
  p.agyak.test.replaceChildren(...[['szabaly', 'Magyar szabály'], ['helyi', 'Helyi modell'], ['claude', 'Claude']].map(([k, n]) => {
    const v = d.agyak[k], sav = h('i', {}); sav.style.width = (ossz ? 100 * v.db / ossz : 0) + '%';
    return h('div', { class: 'agysor ' + k }, h('span', {}, n), h('b', {}, String(v.db)), h('span', { class: 'halk' }, v.atlag === null ? '' : v.atlag < .1 ? 'azonnal' : `átlag ${szam(v.atlag, 1)} mp`), h('div', { class: 'sav' }, sav));
  }), h('p', { class: 'halk apro' }, d.kimeno.db ? `Kiment a Claude-hoz: ${d.kimeno.db} kérdés, ${d.kimeno.kitakart} adat kitakarva` : 'Ma semmi nem ment ki a gépről'));

  p.naplo.test.replaceChildren(h('ul', { class: 'naplo' }, d.naplo.map((n) => h('li', {}, h('span', { class: 'halk' }, oraperc(n.ido)), h('span', {}, esemeny(n))))),
    h('p', { class: 'halk apro' }, 'A gömb körüli zöld vonások a mai műveletek, félóránként.'));
  hudAllapot();
}

function hudTeendok() {
  const nyitott = (a.teendok || []).filter((t) => !t.kesz), { test, jobb } = hud.p.teendok;
  jobb.textContent = nyitott.length ? `${nyitott.length} nyitott` : '';
  test.replaceChildren(nyitott.length ? h('ul', { class: 'teendok' }, nyitott.slice(0, 5).map((s) => h('li', {},
    h('button', { class: 'pipa', 'aria-label': 'Kész: ' + s.szoveg, onclick: () => teendo({ muvelet: 'kesz', szam: s.id }) }), h('p', {}, s.szoveg))))
    : h('p', { class: 'halk' }, a.teendok ? 'Nincs nyitott teendőd.' : ''),
  h('button', { class: 'sor-gomb', onclick: () => lapra('teendok') }, nyitott.length > 5 ? `Mind a ${nyitott.length}` : 'Lista megnyitása'));
}

async function hudTolt() {
  clearTimeout(hudOra);
  if (a.lap !== 'hud' || !hud) return;
  if (!document.hidden) { try { a.hud = await api('hud'); if (hud) hudRajz(); } catch (e) { if (e.kod === 401) return; } }
  hudOra = setTimeout(hudTolt, 5000);
}

function ketyeg() {
  const e = document.querySelector('.most'); if (!e) return;
  const d = new Date(), resz = [d.toLocaleDateString('hu-HU', { weekday: 'long', month: 'short', day: 'numeric' }), oraperc(d / 1000)];
  resz.forEach((sz, i) => { if (e.children[i].textContent !== sz) e.children[i].textContent = sz; });
  hud?.m.ketyeg();
}
setInterval(ketyeg, 1000);

// --- beszélgetés
const FORRAS = { szabaly: 'A gépen készült', helyi: 'A helyi modell írta, a gépen', claude: 'A Claude írta' };
function uzenetElem(u) {
  if (u.ki === 'te') return h('p', { class: 'te' }, u.szoveg);
  if (u.allapot === 'dolgozom') return h('div', { class: 'o dolgozom' }, h('p', {}, 'Dolgozom rajta…'));
  return h('article', { class: `o ${u.forras || ''} ${u.allapot}` }, h('p', {}, u.szoveg), u.allapot === 'hiba' ? null : h('footer', {}, FORRAS[u.forras] || ''));
}

function folyamRajz() {
  const alul = folyam.scrollHeight - folyam.scrollTop - folyam.clientHeight < 120;
  const lista = [...a.uzenetek.values()].sort((x, y) => x.id - y.id);
  // A még függő kérés szövegét a jóváhagyó cédula mutatja, ne legyen ott kétszer.
  const fuggo = new Set(a.engedelyek.map((e) => e.id));
  const elemek = lista.filter((u) => !fuggo.has(u.engedely)).map(uzenetElem);
  folyam.replaceChildren(...(elemek.length || a.engedelyek.length ? elemek : [koszontes()]), ...a.engedelyek.map(cedula));
  if (alul) folyam.scrollTop = folyam.scrollHeight;
  if (a.lap === 'hud') utolsoRajz();
}

function cedula(e) {
  const hiba = h('span', { class: 'rejtett', role: 'status' });
  const felirat = h('span', { 'aria-hidden': 'true' }, 'Húzd végig a jóváhagyáshoz');
  let ugrott = false, kuldve = false, billentyu = false;
  const cs = h('input', { type: 'range', min: '0', max: '100', step: '5', value: '0', 'aria-label': 'Jóváhagyás: húzd a végére, vagy nyomd a jobbra nyilat a végéig',
    onpointerdown: () => { ugrott = false; billentyu = false; cs.elozo = 0; },
    onkeydown: () => { billentyu = true; ugrott = false; },
    oninput: () => {
      // A sáv végére koppintás nem számít: végig kell húzni.
      if (!billentyu && cs.valueAsNumber - (cs.elozo || 0) > 45) ugrott = true;
      if (ugrott) { cs.value = 0; return; }
      cs.elozo = cs.valueAsNumber; felirat.style.opacity = String(1 - cs.valueAsNumber / 70);
    },
    onchange: async () => {
      if (billentyu && cs.valueAsNumber < 95) return;
      if (cs.valueAsNumber < 95 || ugrott || kuldve) { cs.value = 0; cs.elozo = 0; felirat.style.opacity = '1'; return; }
      kuldve = true; cs.disabled = true;
      try { await api('engedely/' + e.id, { dontes: 'igen' }); } catch (x) { hiba.textContent = x.message; }
      await frissit(true);
    } });
  return h('section', { class: 'cedula', 'aria-label': 'Jóváhagyásra vár' }, h('p', {}, e.leiras),
    h('div', { class: 'csuszka' }, cs, felirat), hiba,
    h('button', { class: 'sor-gomb', onclick: async () => { try { await api('engedely/' + e.id, { dontes: 'nem' }); } finally { frissit(true); } } }, 'Nem kérem'));
}

async function frissit(azonnal = false) {
  clearTimeout(ora);
  if (document.hidden && !azonnal) return;
  let var_ = 4000;
  try {
    const fuggo = [...a.uzenetek.values()].filter((u) => u.allapot === 'dolgozom').map((u) => u.id);
    const utolso = Math.max(0, ...a.uzenetek.keys());
    const v = await api('uzenetek?utan=' + (fuggo.length ? Math.min(...fuggo) - 1 : utolso));
    const elozo = JSON.stringify(a.engedelyek), uj = JSON.stringify(v.engedelyek);
    let valtozott = elozo !== uj || !folyam.childElementCount;
    for (const u of v.uzenetek) {
      const r = a.uzenetek.get(u.id);
      if (!r || r.allapot !== u.allapot || r.szoveg !== u.szoveg) { a.uzenetek.set(u.id, u); valtozott = true; }
    }
    a.engedelyek = v.engedelyek; a.dolgozik = v.dolgozik;
    if (valtozott) { folyamRajz(); fulrajz(); if (teendoLatszik()) teendokTolt(); }
    hudAllapot(); ketyeg();
    if ([...a.uzenetek.values()].some((u) => u.allapot === 'dolgozom')) var_ = 900;
  } catch (e) { if (e.kod === 401) return; var_ = 6000; if (!folyam.childElementCount) folyamRajz(); }
  ora = setTimeout(frissit, var_);
}

// --- teendők
const teendoLatszik = () => a.lap === 'hud' || a.lap === 'teendok' || torzs.classList.contains('ketto');
async function teendokTolt() {
  try { a.teendok = (await api('teendok')).teendok; } catch { /* a fejléc jelzi */ }
  if (a.lap === 'hud') hudTeendok(); else if (teendoLatszik()) teendokRajz();
}

async function teendo(test) {
  const hiba = oldal.querySelector('.hibas') || {};
  try {
    const v = await api('teendo', test);
    if (!v.jo) { hiba.textContent = v.szoveg; return false; }
    await frissit(true);
    if (v.engedely && a.lap === 'teendok') lapra('hud');
    await teendokTolt(); if (a.lap === 'hud') hudTolt();
    return true;
  } catch (e) { hiba.textContent = e.message; return false; }
}

function teendokRajz() {
  const regi = oldal.querySelector('.uj input');
  const mezo = h('input', { class: 'mezo', placeholder: 'Új teendő', 'aria-label': 'Új teendő', maxLength: 500, enterkeyhint: 'done' });
  if (regi) mezo.value = regi.value;
  const fokusz = regi && document.activeElement === regi;
  const t = a.teendok || [];
  oldal.replaceChildren(h('h2', {}, 'Teendők'),
    h('form', { class: 'uj', onsubmit: async (e) => { e.preventDefault(); const s = mezo.value.trim(); if (s) { mezo.value = ''; if (!(await teendo({ muvelet: 'uj', szoveg: s }))) mezo.value = s; } } },
      mezo, h('button', { class: 'fo-gomb' }, 'Felvétel')),
    h('p', { class: 'hibas', role: 'alert' }),
    t.length ? h('ul', { class: 'teendok' }, t.map((s) => h('li', { class: s.kesz ? 'kesz' : '' },
      h('button', { class: 'pipa', 'aria-label': (s.kesz ? 'Vissza a nyitottak közé: ' : 'Kész: ') + s.szoveg, onclick: () => teendo({ muvelet: s.kesz ? 'visszahoz' : 'kesz', szam: s.id }) }),
      h('p', {}, s.szoveg),
      h('button', { class: 'sor-gomb', 'aria-label': 'Törlés: ' + s.szoveg, onclick: () => teendo({ muvelet: 'torol', szam: s.id }) }, 'Törlés'))))
      : h('p', { class: 'halk' }, a.teendok ? 'Nincs nyitott teendőd. Írd be fent, vagy mondd Alfrédnak: „új teendő: …”' : ''));
  if (fokusz) mezo.focus();
}

// --- állapot
const ESEMENY = { indulas: 'Elindultam', leallas: 'Leálltam', belepes: 'Belépés', hibas_pin: 'Hibás PIN', pin_beallitva: 'Új PIN', pin_torolve: 'PIN törölve', eszkoz: 'Művelet',
  valasz: 'Válasz', claude_hivas: 'Kérdés a Claude-nak', mentes: 'Mentés', beallitas: 'Beállítás módosult', tiltott: 'Tiltott művelet', engedelykeres: 'Jóváhagyást kértem',
  engedely_megadva: 'Jóváhagytad', engedely_elutasitva: 'Elutasítottad', engedely_lejart: 'Lejárt jóváhagyás', engedely_felbemaradt: 'Félbemaradt művelet', engedely_megvaltozott: 'Megváltozott kérés, elutasítva' };

const MUVELET = { 'teendo.uj': 'Teendő felvéve', 'teendo.lista': 'Teendők listázva', 'teendo.kesz': 'Teendő lezárva', 'teendo.torol': 'Teendő törölve', 'teendo.visszahoz': 'Teendő visszahozva',
  'mentes.keszit': 'Mentés kérésre', 'allapot.mutat': 'Állapot lekérve', 'sugo.mutat': 'Súgó', 'ido.most': 'Idő lekérve' };
function esemeny(n) {
  let r = {}; try { r = JSON.parse(n.reszlet); } catch { /* régi sor */ }
  if (n.esemeny === 'eszkoz' && MUVELET[r.eszkoz]) return MUVELET[r.eszkoz] + (r.jo === false ? ', nem sikerült' : '');
  if (n.esemeny === 'valasz') return r.agy === 'claude' ? 'A Claude válaszolt' : 'A helyi modell válaszolt';
  return ESEMENY[n.esemeny] || n.esemeny;
}

async function allapotTolt() {
  const sajat = oldal;
  sajat.replaceChildren(h('h2', {}, 'Állapot'), h('p', { class: 'halk' }, 'Ellenőrzöm…'));
  let v;
  try { v = await api('allapot'); } catch (e) { if (sajat === oldal) sajat.replaceChildren(h('h2', {}, 'Állapot'), h('p', { class: 'hibas' }, e.message)); return; }
  if (sajat !== oldal) return;
  const b = v.beallitas, uzen = h('p', { role: 'status', class: 'halk' });
  const nev = h('input', { class: 'mezo', maxLength: 40 }), nevek = h('textarea', { class: 'mezo', rows: '4' }), modell = h('input', { class: 'mezo', autocapitalize: 'none', spellcheck: 'false' });
  nev.value = b.nev; nevek.value = b.vedett_nevek.join('\n'); modell.value = b.helyi_modell;
  const claude = h('input', { type: 'checkbox', checked: b.claude_be });
  sajat.replaceChildren(h('h2', {}, 'Állapot'),
    ...v.sorok.map((s) => h('div', { class: 'meres' + (s.jo ? '' : ' gond') }, h('span', {}, s.nev), h('span', {}, s.szoveg))),
    h('h3', {}, 'Beállítások'),
    h('form', { class: 'beall', onsubmit: async (e) => {
      e.preventDefault();
      try {
        await api('beallitas', { nev: nev.value, claude_be: claude.checked, helyi_modell: modell.value, vedett_nevek: nevek.value.split('\n') });
        a.nev = nev.value.trim(); uzen.textContent = 'Elmentve.';
      } catch (x) { uzen.textContent = x.message; }
    } },
      h('label', {}, 'Így szólítson', nev),
      h('label', { class: 'kapcsolo' }, 'A Claude segíthet nehezebb feladatnál', claude),
      h('label', {}, 'Védett nevek, soronként egy', h('span', { class: 'halk' }, 'Ezeket kitakarja, mielőtt bármi a Claude-hoz menne. Összeget, jelszót, számlaszámot, telefonszámot és címet magától is kitakar.'), nevek),
      h('label', {}, 'Helyi modell', modell), h('button', { class: 'fo-gomb' }, 'Beállítások mentése'), uzen),
    h('h3', {}, 'Ami a Claude-hoz ment'),
    v.kimeno.length ? h('div', {}, v.kimeno.map((k) => h('details', {}, h('summary', {}, `${ido(k.ido)}, ${k.kitakart} kitakart adat` + (k.eredmeny === 'hiba' ? ', nem jött válasz' : '')), h('pre', {}, k.szoveg))))
      : h('p', { class: 'halk' }, 'Még semmi nem ment ki a gépről.'),
    h('h3', {}, 'Napló'),
    h('ul', { class: 'naplo' }, v.naplo.map((n) => h('li', {}, h('span', { class: 'halk' }, ido(n.ido)), h('span', {}, esemeny(n))))),
    h('p', { class: 'halk' }, `Alfréd ${v.verzio}`),
    h('button', { class: 'sor-gomb', onclick: async () => { await api('kilepes', {}); indul(); } }, 'Kilépés'),
    ' ', h('button', { class: 'sor-gomb', onclick: async () => { await api('kilepes', { mind: true }); indul(); } }, 'Kilépés minden eszközön'));
}

document.addEventListener('visibilitychange', () => { if (!document.hidden && hud) { frissit(true); hudTolt(); } });
szeles.addEventListener('change', () => { if (hud) lapra(a.lap); });
if ('serviceWorker' in navigator && isSecureContext) navigator.serviceWorker.register('/sw.js').catch(() => {});
indul();
