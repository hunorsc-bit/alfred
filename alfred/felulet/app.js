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
const LAPOK = [['hud', 'HUD'], ['ma', 'Ma'], ['levelek', 'Levelek'], ['beszelgetes', 'Beszélgetés'], ['admin', 'Admin']];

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
  if (['ma', 'levelek', 'admin'].includes(lap)) torzs.replaceChildren(oldal);
  if (lap === 'hud' || ketto) teendokTolt();
  if (lap === 'ma') maTolt();
  if (lap === 'levelek') levelekTolt();
  if (lap === 'admin') adminTolt();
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
  const kov = (a.hud?.esemenyek || []).filter((e) => e.kezd > Date.now() / 1000).sort((x, y) => x.kezd - y.kezd)[0];
  const [allapot, cim, al] = !a.elerheto ? ['nincs', 'Nem érem el a gépet', 'Ébren van a Legion Go, és be van kapcsolva a Tailscale?']
    : dolgozik && a.dolgozik === 'claude' ? ['claude', 'A Claude dolgozik rajta', 'A kérdés kitakarva ment ki a gépről']
      : dolgozik ? ['helyi', 'Dolgozom rajta', a.dolgozik === 'helyi' ? 'A helyi modell válaszol, a gépen' : 'Sorra veszem']
        : db ? ['var', 'Rád várok', db === 1 ? 'Egy művelet a jóváhagyásodra vár' : `${db} művelet a jóváhagyásodra vár`]
          : ['kesz', 'Készen állok', kov ? `${oraperc(kov.kezd)} ${kov.cim}` : t ? `${t.nyitott} nyitott teendő, ma ${t.ma_kesz} készült el` : ''];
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
    h('p', { class: 'halk apro' }, 'A gömb körül a fehér ívek a mai események, a zöld vonások a mai műveletek.'));
  hudAllapot();
}

function hudTeendok() {
  const nyitott = (a.teendok || []).filter((t) => !t.kesz), { test, jobb } = hud.p.teendok;
  jobb.textContent = nyitott.length ? `${nyitott.length} nyitott` : '';
  test.replaceChildren(nyitott.length ? h('ul', { class: 'teendok' }, nyitott.slice(0, 5).map((s) => h('li', {},
    h('button', { class: 'pipa', 'aria-label': 'Kész: ' + s.szoveg, onclick: () => teendo({ muvelet: 'kesz', szam: s.id }) }), h('p', {}, s.szoveg))))
    : h('p', { class: 'halk' }, a.teendok ? 'Nincs nyitott teendőd.' : ''),
  h('button', { class: 'sor-gomb', onclick: () => lapra('ma') }, nyitott.length > 5 ? `Mind a ${nyitott.length}` : 'Lista megnyitása'));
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
const teendoLatszik = () => a.lap === 'hud' || a.lap === 'ma' || torzs.classList.contains('ketto');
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
    if (v.engedely && a.lap === 'ma') lapra('hud');
    await teendokTolt(); if (a.lap === 'hud') hudTolt();
    return true;
  } catch (e) { hiba.textContent = e.message; return false; }
}

function teendokRajz() {
  const hova = a.lap === 'ma' ? oldal.querySelector('.teendo-resz') : oldal;
  if (!hova) return;
  const regi = hova.querySelector('.uj input');
  const mezo = h('input', { class: 'mezo', placeholder: 'Új teendő', 'aria-label': 'Új teendő', maxLength: 500, enterkeyhint: 'done' });
  if (regi) mezo.value = regi.value;
  const fokusz = regi && document.activeElement === regi;
  const t = a.teendok || [];
  hova.replaceChildren(h('h2', {}, 'Teendők'),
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
  valasz: 'Válasz', fiok_bekotve: 'Fiók bekötve', fiok_levalasztva: 'Fiók leválasztva', kulcs_mentve: 'Kulcs elmentve', kulcs_torolve: 'Kulcs törölve', eszkoz_kileptetve: 'Eszköz kiléptetve', levelvazlat: 'Levélvázlat', emlekeztetett: 'Emlékeztettelek', lap_reggeli: 'Reggeli lap', lap_napzaro: 'Napzáró', claude_hivas: 'Kérdés a Claude-nak', mentes: 'Mentés', beallitas: 'Beállítás módosult', tiltott: 'Tiltott művelet', engedelykeres: 'Jóváhagyást kértem',
  engedely_megadva: 'Jóváhagytad', engedely_elutasitva: 'Elutasítottad', engedely_lejart: 'Lejárt jóváhagyás', engedely_felbemaradt: 'Félbemaradt művelet', engedely_megvaltozott: 'Megváltozott kérés, elutasítva' };

const MUVELET = { 'teendo.uj': 'Teendő felvéve', 'teendo.lista': 'Teendők listázva', 'teendo.kesz': 'Teendő lezárva', 'teendo.torol': 'Teendő törölve', 'teendo.visszahoz': 'Teendő visszahozva',
  'emlekezteto.uj': 'Emlékeztető felvéve', 'emlekezteto.lista': 'Emlékeztetők listázva', 'emlekezteto.torol': 'Emlékeztető törölve', 'naptar.mutat': 'Naptár megnézve', 'naptar.uj': 'Esemény a naptárba',
  'level.lista': 'Levelek megnézve', 'level.kuld': 'Levél elküldve', 'lap.reggeli': 'Reggeli lap', 'lap.napzaro': 'Napzáró', 'mentes.keszit': 'Mentés kérésre', 'allapot.mutat': 'Állapot lekérve', 'sugo.mutat': 'Súgó', 'ido.most': 'Idő lekérve' };
function esemeny(n) {
  let r = {}; try { r = JSON.parse(n.reszlet); } catch { /* régi sor */ }
  if (n.esemeny === 'eszkoz' && MUVELET[r.eszkoz]) return MUVELET[r.eszkoz] + (r.jo === false ? ', nem sikerült' : '');
  if (n.esemeny === 'valasz') return r.agy === 'claude' ? 'A Claude válaszolt' : 'A helyi modell válaszolt';
  return ESEMENY[n.esemeny] || n.esemeny;
}

// --- közös darabok
const ures = (szoveg) => h('p', { class: 'halk' }, szoveg);
const resz = (cim, ...t) => h('section', { class: 'panel resz' }, h('header', {}, h('h2', {}, cim)), h('div', { class: 'panel-test' }, t));
function ketlepes(felirat, biztos, tedd) {
  let ora_ = 0;
  const g = h('button', { type: 'button', class: 'sor-gomb', onclick: async () => {
    if (!ora_) { g.textContent = biztos; g.classList.add('hibas'); ora_ = setTimeout(() => { ora_ = 0; g.textContent = felirat; g.classList.remove('hibas'); }, 5000); return; }
    clearTimeout(ora_); g.disabled = true; await tedd();
  } }, felirat);
  return g;
}
const napSzo = (mp) => {
  const d = new Date(mp * 1000), m = new Date(), kul = Math.round((new Date(d.toDateString()) - new Date(m.toDateString())) / 864e5);
  return (kul === 0 ? 'ma' : kul === 1 ? 'holnap' : d.toLocaleDateString('hu-HU', { month: 'short', day: 'numeric', weekday: 'short' })) + ' ' + oraperc(mp);
};

// --- Ma: reggeli lap, teendők, napzáró
async function maTolt() {
  const sajat = oldal;
  if (!sajat.childElementCount) sajat.append(ures('Összeszedem a napodat…'));
  let d;
  try { d = await api('ma'); } catch (e) { sajat.replaceChildren(h('p', { class: 'hibas' }, e.message)); return; }
  if (sajat !== oldal) return;
  const most = d.most, este = new Date(most * 1000).setHours(24, 0, 0, 0) / 1000;
  const idorend = [...d.esemenyek.map((e) => ({ t: e.egesz_nap ? 0 : e.kezd, ido: e.egesz_nap ? 'egész nap' : oraperc(e.kezd), cim: e.cim, al: e.hely, mult: e.veg < most })),
    ...d.emlekeztetok.filter((x) => x.mikor < este).map((x) => ({ t: x.mikor, ido: oraperc(x.mikor), cim: x.szoveg, al: 'emlékeztető', az: x.id }))].sort((x, y) => x.t - y.t);
  const sor = (x) => h('li', { class: x.mult ? 'mult' : '' }, h('b', {}, x.ido), h('div', {}, h('p', {}, x.cim), x.al ? h('p', { class: 'halk apro' }, x.al) : ''),
    x.az ? h('button', { class: 'sor-gomb', 'aria-label': 'Emlékeztető törlése: ' + x.cim, onclick: async () => { const v = await api('emlekezteto/torol', { szam: x.az }); await frissit(true); if (v.engedely) lapra('hud'); } }, 'Törlés') : '');
  const mezo = h('input', { class: 'mezo', placeholder: 'holnap 9-kor: üveges visszahívása', 'aria-label': 'Új emlékeztető', maxLength: 300 }), uzen = h('p', { class: 'halk', role: 'status' });
  const kesobbi = d.emlekeztetok.filter((x) => x.mikor >= este);
  const napirend = resz('Napirend', idorend.length ? h('ul', { class: 'idorend' }, idorend.map(sor)) : ures(d.icloud ? 'Mára nincs beírva semmi.' : 'Mára nincs emlékeztetőd.'),
    d.icloud ? '' : h('p', { class: 'halk' }, 'Az iPhone-naptár még nincs bekötve. ', h('button', { class: 'sor-gomb', onclick: () => lapra('admin') }, 'Bekötöm')),
    h('form', { class: 'uj', onsubmit: async (e) => {
      e.preventDefault(); if (!mezo.value.trim()) return;
      const elozo = Math.max(0, ...a.uzenetek.keys());
      try { await api('uzenet', { szoveg: 'emlékeztess ' + mezo.value, agy: 'helyi' }); await frissit(true); } catch (x) { uzen.textContent = x.message; return; }
      const v = [...a.uzenetek.values()].filter((u) => u.id > elozo && u.ki === 'alfred').at(-1);
      if (v?.allapot === 'hiba') { uzen.textContent = v.szoveg; return; }
      await maTolt(); oldal.querySelector('[role=status]').textContent = v?.szoveg || '';
    } }, mezo, h('button', { class: 'fo-gomb' }, 'Emlékeztess')), uzen,
    kesobbi.length ? h('ul', { class: 'idorend' }, kesobbi.map((x) => sor({ ido: napSzo(x.mikor), cim: x.szoveg, az: x.id }))) : '');
  const level = !d.gmail ? '' : resz(`Olvasatlan levelek: ${d.olvasatlan}`, d.levelek.length ? h('ul', { class: 'levelsorok' }, d.levelek.map((l) => levelSor(l))) : ures('Személyes levél nincs köztük.'));
  const lista = (t, sz) => t.length ? h('ul', { class: 'pontok' }, t.map((x) => h('li', {}, x))) : ures(sz);
  const zaro = h('section', { class: 'zaro' }, h('h2', {}, 'Napzáró'), h('div', { class: 'harmas' },
    resz('Elkészült', lista(d.elkeszult.map((x) => x.szoveg), 'Ma még nem zártál le semmit.')),
    resz('Egy hete áll', lista(d.elakadt.map((x) => x.szoveg), 'Semmi.')),
    resz('Holnapra marad', lista([...d.holnapi.map((e) => (e.egesz_nap ? '' : oraperc(e.kezd) + ' ') + e.cim), ...d.legfontosabb.map((x) => x.szoveg)], 'Semmi.'))));
  sajat.classList.add('ma');
  sajat.replaceChildren(h('div', { class: 'ket-oszlop' }, napirend, h('div', { class: 'teendo-resz panel resz' }), level), zaro);
  teendokTolt();
}

// --- Levelek
const levelSor = (l) => h('li', {}, h('button', { onclick: () => { if (a.lap !== 'levelek') lapra('levelek'); levelNyit(l.uid); } },
  h('b', {}, l.felado), h('span', { class: 'halk apro' }, l.ido ? napSzo(l.ido) : ''), h('span', {}, l.targy)));

async function levelekTolt(frissen = false) {
  const sajat = oldal;
  if (!sajat.childElementCount) sajat.replaceChildren(h('h2', {}, 'Levelek'), ures('Megnézem…'));
  let v;
  try { if (frissen) await api('frissit', {}); v = await api('levelek'); } catch (e) { sajat.replaceChildren(h('h2', {}, 'Levelek'), h('p', { class: 'hibas' }, e.message)); return; }
  if (sajat !== oldal || sajat.dataset.nyitva) return;
  if (!v.bekotve) {
    sajat.replaceChildren(h('h2', {}, 'Levelek'), ures('A Gmail még nincs bekötve.'), h('button', { class: 'fo-gomb', onclick: () => lapra('admin') }, 'Bekötöm az Adminban')); return;
  }
  const f = v.levelek.filter((l) => l.fontos), t = v.levelek.filter((l) => !l.fontos);
  sajat.replaceChildren(h('div', { class: 'oldal-fej' }, h('h2', {}, 'Olvasatlan levelek'), h('button', { class: 'sor-gomb', onclick: (e) => { e.target.disabled = true; levelekTolt(true); } }, 'Frissítés')),
    v.hiba ? h('p', { class: 'hibas' }, v.hiba) : ures(v.ido ? `Utoljára megnézve: ${napSzo(v.ido)}` : ''),
    f.length ? h('ul', { class: 'levelsorok' }, f.map(levelSor)) : ures('Nincs olvasatlan személyes leveled.'),
    t.length ? h('details', {}, h('summary', {}, `Hírlevelek és értesítések: ${t.length}`), h('ul', { class: 'levelsorok' }, t.map(levelSor))) : '');
}

async function levelNyit(uid) {
  const sajat = oldal; sajat.dataset.nyitva = uid;
  const vissza = h('button', { class: 'sor-gomb', onclick: () => { delete sajat.dataset.nyitva; levelekTolt(); } }, 'Vissza a levelekhez');
  sajat.replaceChildren(vissza, ures('Megnyitom…'));
  let l;
  try { l = await api('level/' + uid); } catch (e) { sajat.replaceChildren(vissza, h('p', { class: 'hibas' }, e.message)); return; }
  if (sajat.dataset.nyitva !== uid) return;
  const keres = h('input', { class: 'mezo', id: 'keres', placeholder: 'Például: jó a csütörtök 10 óra', maxLength: 2000 }), hiba = h('p', { class: 'hibas', role: 'alert' });
  const cimzett = h('input', { class: 'mezo', id: 'cimzett', type: 'email' }), targy = h('input', { class: 'mezo', id: 'targy' }), szoveg = h('textarea', { class: 'mezo', id: 'valasz', rows: '10' });
  let v = { valasz: l.azonosito, hivatkozas: l.hivatkozas };
  cimzett.value = l.valaszcim; targy.value = /^(re|vá):/i.test(l.targy) ? l.targy : 'Re: ' + l.targy;
  const ki = h('p', { class: 'halk apro' });
  const ir = async (e, agy) => {
    e.target.disabled = true; hiba.textContent = ''; ki.textContent = 'Fogalmazom…';
    try { const x = await api('level/vazlat', { uid, keres: keres.value, agy }); v = x; szoveg.value = x.szoveg; ki.textContent = FORRAS[x.forras] + '. Olvasd át, mielőtt elküldöd.'; } catch (x) { hiba.textContent = x.message; ki.textContent = ''; }
    e.target.disabled = false;
  };
  sajat.replaceChildren(vissza, h('h2', {}, l.targy), h('p', { class: 'halk' }, `${l.felado} (${l.cim}), ${l.ido ? napSzo(l.ido) : ''}`),
    l.mellekletek.length ? h('p', { class: 'halk' }, 'Melléklet: ' + l.mellekletek.join(', ')) : '', h('div', { class: 'levelszoveg' }, l.szoveg || 'Ebben a levélben nincs olvasható szöveg.'),
    h('h3', {}, 'Válasz'), h('form', { class: 'beall', onsubmit: async (e) => {
      e.preventDefault(); hiba.textContent = '';
      try {
        const x = await api('level/kuld', { cimzett: cimzett.value, targy: targy.value, szoveg: szoveg.value, valasz: v.valasz, hivatkozas: v.hivatkozas });
        if (!x.jo) { hiba.textContent = x.szoveg; return; }
        await frissit(true); lapra('hud');
      } catch (x) { hiba.textContent = x.message; }
    } },
      h('label', {}, 'Mi legyen benne?', keres),
      h('div', { class: 'gombsor' }, h('button', { type: 'button', class: 'fo-gomb', onclick: (e) => ir(e, 'auto') }, 'Fogalmazd meg'), h('button', { type: 'button', class: 'sor-gomb', onclick: (e) => ir(e, 'helyi') }, 'Csak a gépen')), ki,
      h('label', {}, 'Címzett', cimzett), h('label', {}, 'Tárgy', targy), h('label', {}, 'Szöveg', szoveg), hiba,
      h('button', { class: 'fo-gomb' }, 'Tovább a jóváhagyáshoz')));
  sajat.scrollTop = 0;
}

// --- Admin: fiókok, kulcsok, modellek, eszközök
async function adminTolt() {
  const sajat = oldal;
  if (!sajat.childElementCount) sajat.replaceChildren(h('h2', {}, 'Admin'), ures('Ellenőrzöm a kapcsolatokat…'));
  let v;
  try { v = await api('admin'); } catch (e) { if (sajat === oldal) sajat.replaceChildren(h('h2', {}, 'Admin'), h('p', { class: 'hibas' }, e.message)); return; }
  if (sajat !== oldal) return;
  const b = v.beallitas;
  const kuldo = (ut, adat, hiba) => async () => { try { await api('admin/' + ut, adat()); await adminTolt(); } catch (x) { hiba.textContent = x.message; } };

  const fiok = (tipus, cim, f, sugo, link, linkNev) => {
    const hiba = h('p', { class: 'hibas', role: 'alert' });
    if (f) return h('div', { class: 'fiok' }, h('div', { class: 'meres led' + (f.hiba ? ' gond' : '') }, h('span', {}, cim), h('span', {}, f.hiba ? 'hiba' : 'bekötve')), h('p', {}, f.cim),
      f.hiba ? h('p', { class: 'hibas' }, f.hiba) : ures(f.ido ? `Utolsó frissítés: ${napSzo(f.ido)}` : ''),
      tipus === 'icloud' ? naptarValaszto(f, hiba) : '', hiba, ketlepes('Leválasztás', 'Biztosan leválasztod?', kuldo(tipus + '/le', () => ({}), hiba)));
    const e = h('input', { class: 'mezo', type: 'email', autocomplete: 'off', required: true }), j = h('input', { class: 'mezo', type: 'password', autocomplete: 'off', required: true });
    const g = h('button', { class: 'fo-gomb' }, 'Bekötés');
    return h('details', { class: 'fiok' }, h('summary', {}, cim, h('span', { class: 'halk' }, 'nincs bekötve')), h('form', { class: 'beall', onsubmit: async (x) => {
      x.preventDefault(); g.disabled = true; g.textContent = 'Kipróbálom…'; hiba.textContent = '';
      try { await api('admin/' + tipus, { cim: e.value, jelszo: j.value }); await adminTolt(); } catch (y) { hiba.textContent = y.message; g.disabled = false; g.textContent = 'Bekötés'; }
    } }, h('p', {}, sugo, ' ', h('a', { href: link, target: '_blank', rel: 'noreferrer' }, linkNev)), h('label', {}, 'E-mail-cím', e), h('label', {}, 'Alkalmazásjelszó', j), hiba, g));
  };
  const naptarValaszto = (f, hiba) => {
    const s = h('select', { class: 'mezo', onchange: async () => { try { await api('admin/naptar', { cel: s.value }); } catch (x) { hiba.textContent = x.message; } } },
      f.naptarak.filter((n) => n.ir).map((n) => { const o = h('option', { value: n.url }, n.nev); o.selected = n.url === f.cel; return o; }));
    const p = h('input', { type: 'checkbox', checked: b.emlekezteto_naptarba, onchange: async () => { try { await api('beallitas', { emlekezteto_naptarba: p.checked }); } catch (x) { hiba.textContent = x.message; } } });
    return h('div', { class: 'beall' }, h('label', {}, 'Ebbe a naptárba írok', s), h('label', { class: 'kapcsolo' }, 'Az emlékeztetők is kerüljenek ide, hogy az iPhone szóljon. Ezekhez nem kérek külön jóváhagyást.', p));
  };

  const kn = h('input', { class: 'mezo', placeholder: 'például: tárhely', maxLength: 40, required: true }), ke = h('input', { class: 'mezo', type: 'password', autocomplete: 'off', required: true }), kh = h('p', { class: 'hibas', role: 'alert' });
  const kulcsok = resz('API-kulcsok', v.kulcsok.length ? h('ul', { class: 'kulcsok' }, v.kulcsok.map((k) => h('li', {}, h('b', {}, k.nev), h('span', { class: 'halk' }, k.veg ? '…' + k.veg : 'elmentve'),
    ketlepes('Törlés', 'Biztosan törlöd?', kuldo('kulcs/torol', () => ({ nev: k.nev }), kh))))) : ures('Még nincs elmentett kulcs.'),
    h('details', {}, h('summary', {}, 'Új kulcs'), h('form', { class: 'beall', onsubmit: (e) => { e.preventDefault(); kuldo('kulcs', () => ({ nev: kn.value, ertek: ke.value }), kh)(); } },
      h('label', {}, 'Mihez tartozik?', kn), h('label', {}, 'Kulcs', ke), kh, h('button', { class: 'fo-gomb' }, 'Mentés'))),
    h('p', { class: 'halk apro' }, 'A kulcsokat a Windows titkosítja, a te felhasználódhoz kötve. Elmentés után csak az utolsó négy karakter látszik, és a mentésbe sem kerülnek bele. Most még egyik funkció sem használja őket; a weboldalas résznél lesz rájuk szükség.'));

  const uzen = h('p', { role: 'status', class: 'halk' }), mezo = (ertek, t = {}) => { const e = h(t.rows ? 'textarea' : 'input', { class: 'mezo', ...t }); e.value = ertek; return e; };
  const nev = mezo(b.nev, { maxLength: 40 }), nevek = mezo(b.vedett_nevek.join('\n'), { rows: '4' }), reggel = mezo(b.reggeli_ora, { type: 'time' }), este = mezo(b.napzaro_ora, { type: 'time' });
  const claude = h('input', { type: 'checkbox', checked: b.claude_be });
  const modell = v.modellek?.length ? h('select', { class: 'mezo' }, [...new Set([b.helyi_modell, ...v.modellek])].map((m) => h('option', { value: m }, m + (v.modellek.includes(m) ? '' : ' (nincs letöltve)')))) : mezo(b.helyi_modell, { autocapitalize: 'none', spellcheck: 'false' });
  modell.value = b.helyi_modell;
  const beall = resz('Beállítások', h('form', { class: 'beall', onsubmit: async (e) => {
    e.preventDefault();
    try {
      await api('beallitas', { nev: nev.value, claude_be: claude.checked, helyi_modell: modell.value, vedett_nevek: nevek.value.split('\n'), reggeli_ora: reggel.value, napzaro_ora: este.value });
      a.nev = nev.value.trim(); uzen.textContent = 'Elmentve.';
    } catch (x) { uzen.textContent = x.message; }
  } },
    h('label', {}, 'Így szólítson', nev), h('label', {}, 'Helyi modell', modell), h('label', { class: 'kapcsolo' }, 'A Claude segíthet nehezebb feladatnál', claude),
    h('div', { class: 'ketto-mezo' }, h('label', {}, 'Reggeli lap', reggel), h('label', {}, 'Napzáró', este)),
    h('label', {}, 'Védett nevek, soronként egy', h('span', { class: 'halk apro' }, 'Ezeket kitakarja, mielőtt bármi a Claude-hoz menne. Összeget, jelszót, számlaszámot, telefonszámot és címet magától is kitakar.'), nevek),
    h('button', { class: 'fo-gomb' }, 'Mentés'), uzen));

  const eh = h('p', { class: 'hibas', role: 'alert' });
  const eszkozok = resz('Belépett eszközök', h('ul', { class: 'kulcsok' }, v.eszkozok.map((x) => h('li', {}, h('b', {}, (x.eszkoz === 'telefon' ? 'Telefon' : 'Számítógép') + (x.ez ? ', ez az' : '')), h('span', { class: 'halk' }, `utoljára ${napSzo(x.utoljara)}`),
    x.ez ? h('button', { class: 'sor-gomb', onclick: async () => { await api('kilepes', {}); indul(); } }, 'Kilépés') : ketlepes('Kiléptetés', 'Biztosan?', kuldo('eszkoz/ki', () => ({ az: x.az }), eh))))), eh,
    ketlepes('Kilépés minden eszközön', 'Biztosan mindenhol?', async () => { await api('kilepes', { mind: true }); indul(); }));

  const fiokok = resz('Összekapcsolt fiókok',
    fiok('gmail', 'Gmail', v.gmail, 'Alkalmazásjelszó kell, nem a Google-jelszavad. Bekapcsolt kétlépcsős azonosítás mellett itt készíthetsz:', 'https://myaccount.google.com/apppasswords', 'Google alkalmazásjelszavak'),
    fiok('icloud', 'iPhone-naptár', v.icloud, 'Alkalmazásjelszó kell, nem az Apple-fiókod jelszava. A Bejelentkezés és biztonság résznél készíthetsz:', 'https://account.apple.com', 'Apple-fiók'));
  const rendszer = resz('Rendszer', v.sorok.map((s) => h('div', { class: 'meres led' + (s.jo ? '' : ' gond') }, h('span', {}, s.nev), h('span', {}, s.szoveg))), h('p', { class: 'halk apro' }, `Alfréd ${v.verzio}`));
  const kimeno = resz('Ami a Claude-hoz ment', v.kimeno.length ? v.kimeno.map((k) => h('details', {}, h('summary', {}, `${ido(k.ido)}, ${k.kitakart} kitakart adat` + (k.eredmeny === 'hiba' ? ', nem jött válasz' : '')), h('pre', {}, k.szoveg)))
    : ures('Még semmi nem ment ki a gépről.'));
  const naplo = resz('Napló', h('ul', { class: 'naplo' }, v.naplo.map((n) => h('li', {}, h('span', { class: 'halk' }, ido(n.ido)), h('span', {}, esemeny(n))))));
  sajat.classList.add('admin');
  sajat.replaceChildren(h('h2', {}, 'Admin'), h('div', { class: 'ket-oszlop' }, h('div', {}, fiokok, kulcsok, eszkozok), h('div', {}, beall, rendszer), h('div', { class: 'szeles' }, kimeno, naplo)));
}

document.addEventListener('visibilitychange', () => { if (!document.hidden && hud) { frissit(true); hudTolt(); } });
szeles.addEventListener('change', () => { if (hud) lapra(a.lap); });
if ('serviceWorker' in navigator && isSecureContext) navigator.serviceWorker.register('/sw.js').catch(() => {});
indul();
