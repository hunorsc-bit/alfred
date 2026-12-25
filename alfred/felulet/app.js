// Alfréd felülete: króm kezdőlap a főmenüvel, sötét beszélgetés a LED-sisakkal. Külső szöveg mindig textContent-tel kerül a lapra.
import { sisak } from './sisak.js';
import { hangBeall, hangKezelo, magyarHangok } from './hang.js';
import { cegLapok } from './ceg.js';
import { iratLapok } from './iratok.js';
import { maganLapok } from './magan.js';
import { projektLapok } from './projekt.js';

const gyoker = document.getElementById('gyoker');
const a = { nev: '', lap: '', al: '', uzenetek: new Map(), engedelyek: [], hud: null, agy: 'auto', dolgozik: '', elerheto: true, piszkozat: '' };
const szeles = matchMedia('(min-width: 900px)');
let ora = 0, hudOra = 0;

// A főmenü. A harmadik érték: hányadik fejlesztési szakaszban készül el (ha nincs, már működik); a negyedik: mi kerül ide.
const MODULOK = [
  ['alfred', '00', 'Alfréd központ', [['beszelgetes', 'Beszélgetés'], ['feladatok', 'Feladatok'], ['dontesek', 'Döntések'], ['ai', 'AI-koordináció']]],
  ['ceg', '01', 'Céges központ', [['levelek', 'Levelek'], ['ugyfelek', 'Ügyfelek'], ['ajanlatok', 'Ajánlatok'], ['szamlak', 'Számlák'], ['vallalkozas', 'Vállalkozás']]],
  ['magan', '02', 'Magánközpont', [['ma', 'Ma'], ['teendok', 'Teendők'], ['naptar', 'Naptár'], ['bevasarlas', 'Bevásárlás'], ['rutin', 'Rutin'], ['edzes', 'Edzés'], ['jegyzet', 'Jegyzet'], ['penz', 'Pénz'], ['elvek', 'Szabályok'], ['szemelyes', 'Személyes ügyek']]],
  ['tavoli', '03', 'Távoli elérés', [['pc', 'PC'], ['eszkozok', 'Csatlakoztatott eszközök'], ['szerver', 'Szerver', 5, 'A szervered állapota és elérése, a saját zárt hálózatodon át.'], ['nas', 'NAS', 5, 'A hálózati meghajtó mappái és szabad helye.']]],
  ['admin', '04', 'Adminisztráció', [['fiokok', 'Fiókok'], ['felhasznalok', 'Felhasználók'], ['jogok', 'Jogosultságok'], ['biztonsag', 'Biztonság']]],
  ['terv', '05', 'Tervezőműhely', [['rajzok', 'Műszaki rajzok'], ['haromd', '2D és 3D'], ['dokumentacio', 'Dokumentáció']]],
  ['auto', '06', 'Automatizálási központ', [['folyamatok', 'Munkafolyamatok'], ['szabalyok', 'Szabályok'], ['ugynokok', 'AI-ügynökök'], ['fejlesztes', 'Fejlesztés']]],
  ['projekt', '07', 'Projektközpont', [['projektek', 'Projektek'], ['munkalapok', 'Munkalapok'], ['hataridok', 'Határidők']]],
  ['tudas', '08', 'Tudásközpont', [['dokumentumok', 'Dokumentumok'], ['kereses', 'Keresés']]],
  ['rendszer', '09', 'Rendszer\u00ADfelügyelet', [['teljesitmeny', 'Teljesítmény'], ['allapotok', 'Állapotok'], ['naplok', 'Naplók'], ['hibak', 'Hibák'], ['frissites', 'Frissítés']]],
];
const SZAKASZ = { 5: 'Távoli elérés és automatizálás', 6: 'Adminisztráció és rendszerfelügyelet' };
const LAPOK = [['kezdolap', 'Kezdőlap'], ['alfred', 'Alfréd'], ['ertesitesek', 'Értesítések'], ['beallitasok', 'Beállítások']];

function h(cimke, tul = {}, ...gyerekek) {
  const e = document.createElement(cimke);
  for (const [k, v] of Object.entries(tul)) {
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'class') e.className = v;
    else if (k in e && typeof v !== 'string') e[k] = v;
    else if (v !== null && v !== undefined) e.setAttribute(k, v);
  }
  e.append(...gyerekek.flat(9).filter((g) => g !== null && g !== undefined && g !== false));
  return e;
}
class ApiHiba extends Error { constructor(kod, szoveg) { super(szoveg); this.kod = kod; } }

async function api(ut, test) {
  let v;
  try {
    v = await fetch('/api/' + ut, test === undefined ? { cache: 'no-store' }
      : test instanceof Blob ? { method: 'POST', headers: { 'Content-Type': 'audio/wav', 'X-Alfred': '1', 'X-Agy': a.agy }, body: test }
        : test.fajl instanceof Blob ? { method: 'POST', headers: { 'Content-Type': 'application/octet-stream', 'X-Alfred': '1', 'X-Fajlnev': encodeURIComponent(test.fajl.name) }, body: test.fajl }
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
  if (arc) allapotRajz();
}

const szam = (x, t = 0) => x.toLocaleString('hu-HU', { minimumFractionDigits: t, maximumFractionDigits: t });
const oraperc = (mp) => new Date(mp * 1000).toLocaleTimeString('hu-HU', { hour: '2-digit', minute: '2-digit' });
const ido = (mp) => new Date(mp * 1000).toLocaleString('hu-HU', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });

// --- belépés
async function indul() {
  clearTimeout(ora); clearTimeout(hudOra); arc = null; tema('vilagos');
  let en;
  try { en = await api('en'); } catch (e) {
    gyoker.replaceChildren(h('main', { class: 'belepes' }, h('h1', {}, 'Alfréd'), h('p', {}, e.message), h('button', { class: 'fo-gomb', onclick: indul }, 'Újra')));
    return;
  }
  if (en.bent) { a.nev = en.nev; vaz(); return; }
  const elso = !en.van_pin;
  if (elso && !en.helyi) {
    gyoker.replaceChildren(h('main', { class: 'belepes' }, h('h1', {}, 'Alfréd'), h('p', {}, 'Az első PIN-t a Legion Go böngészőjében kell megadni. Utána itt is be tudsz lépni.')));
    return;
  }
  const mezo = h('input', { class: 'mezo', type: 'password', inputmode: 'numeric', autocomplete: elso ? 'new-password' : 'current-password', id: 'pin', maxLength: 12, required: true });
  const hiba = h('p', { class: 'hibas', role: 'alert' }), gomb = h('button', { class: 'fo-gomb' }, elso ? 'PIN mentése' : 'Belépés');
  gyoker.replaceChildren(h('main', { class: 'belepes' }, h('img', { class: 'belepes-mag', src: '/mag-allo.webp', alt: '' }), h('h1', {}, elso ? 'Válassz PIN-t' : 'Alfréd'),
    h('p', { class: 'halk' }, elso ? '6–12 számjegy. Ezzel lépsz be a telefonodról is.' : 'Add meg a PIN-kódodat.'),
    h('form', { onsubmit: async (e) => {
      e.preventDefault(); gomb.disabled = true; hiba.textContent = '';
      try { await api(elso ? 'kezdo' : 'belepes', { pin: mezo.value }); indul(); } catch (x) { hiba.textContent = x.message; mezo.value = ''; mezo.focus(); gomb.disabled = false; }
    } }, h('label', { for: 'pin', class: 'rejtett' }, 'PIN'), mezo, hiba, gomb)));
  mezo.focus();
}

function tema(t) {
  document.documentElement.dataset.tema = t;
  document.querySelector('meta[name=theme-color]').content = t === 'sotet' ? '#0A0506' : '#E4E7EA';
}

// --- váz és útvonal: a cím vége (#modul/almenü) mondja meg, mi látszik, így a visszalépés mindenhol működik
let folyam, torzs, fulek, beiras, bevitel, oldal, kezdo, arc, allapotSor, mikrofon, kuld = () => {}, hibaIr = () => {};

function vaz() {
  a.uzenetek.clear(); a.engedelyek = []; a.lap = '';
  fulek = h('nav', { class: 'fomenu', 'aria-label': 'Fő nézetek' });
  torzs = h('main', { class: 'torzs' });
  folyam = h('div', { class: 'folyam', role: 'log', 'aria-label': 'Beszélgetés' });
  kezdo = kezdolapEpit(); arc = sisak(arcHely);
  allapotSor = { cim: h('p', { class: 'all-cim', role: 'status' }), al: h('p', { class: 'all-al' }) };
  bevitelEpit();
  gyoker.replaceChildren(h('div', { class: 'vaz' },
    h('header', { class: 'fej' }, h('a', { class: 'nev', href: '#kezdolap' }, 'Alfréd'), h('time', { class: 'most' }, h('span'), h('b')), h('span', { class: 'elerheto', role: 'status' }, 'Elérhető')), fulek, torzs, beiras));
  mutat(); frissit(true); hudTolt();
}

const lapra = (lap, al = '') => { const cel = '#' + lap + (al ? '/' + al : ''); if (location.hash === cel) mutat(true); else { location.hash = cel; mutat(); } }; // azonnal vált, hogy a beviteli mező rögtön fókuszt kaphasson
window.addEventListener('hashchange', () => { if (kezdo) mutat(); });

function mutat(ujra = false) {
  let [lap, al] = decodeURIComponent(location.hash.slice(1)).split('/');
  const m = MODULOK.find((x) => x[0] === lap);
  if (!m && !LAPOK.some((x) => x[0] === lap)) lap = 'kezdolap';
  if (m && !m[3].some((x) => x[0] === al)) al = m[3][0][0];
  if (!m) al = '';
  if (!ujra && lap === a.lap && al === a.al) return;
  a.lap = lap; a.al = al; tema(lap === 'alfred' ? 'sotet' : 'vilagos'); fulrajz();
  const beszel = lap === 'alfred' && al === 'beszelgetes';
  beiras.hidden = !beszel; torzs.className = 'torzs lap-' + lap + (beszel ? ' beszel' : '');
  oldal = h('section', { class: 'oldal' });
  if (lap === 'kezdolap') { torzs.replaceChildren(kezdo.elem); kezdo.ebred(); kezdolapRajz(); return; }
  if (!m) { torzs.replaceChildren(oldal); (lap === 'ertesitesek' ? ertesitesek : beallitasok)(); return; }
  const almenu = h('nav', { class: 'almenu', 'aria-label': m[2] + ' részei' }, m[3].map(([k, n]) => h('a', { href: `#${lap}/${k}`, 'aria-current': k === al ? 'page' : null }, n, k === 'dontesek' && a.engedelyek.length ? jelveny(a.engedelyek.length) : null)));
  const kozepre = () => almenu.querySelector('[aria-current]').scrollIntoView({ inline: 'center', block: 'nearest' });
  if (lap === 'alfred') {
    torzs.replaceChildren(h('div', { class: 'arc' }, arc.elem), h('div', { class: 'alfred-lap' }, almenu, beszel ? [allapotSor.cim, allapotSor.al, folyam] : oldal));
    if (beszel) { folyamRajz(); folyam.scrollTop = folyam.scrollHeight; } else TARTALOM[al]();
    kozepre(); allapotRajz(); return;
  }
  torzs.replaceChildren(h('nav', { class: 'modulsav', 'aria-label': 'Főmenü' }, MODULOK.map(([k, sz, n]) => h('a', { href: '#' + k, 'aria-current': k === lap ? 'page' : null }, h('b', {}, sz), h('span', {}, n)))),
    h('div', { class: 'modul' }, h('a', { class: 'vissza', href: '#kezdolap' }, 'Kezdőlap'), h('h1', {}, h('b', {}, m[1]), ' ', m[2]), almenu, oldal));
  kozepre();
  const pont = m[3].find((x) => x[0] === al);
  if (pont[2]) oldal.replaceChildren(h('div', { class: 'keszul' }, h('h2', {}, 'Még nem készült el'), h('p', {}, pont[3]), h('p', { class: 'halk' }, `A ${pont[2]}. fejlesztési szakaszban jön: ${SZAKASZ[pont[2]]}.`)));
  else TARTALOM[al]();
}

const jelveny = (n) => h('span', { class: 'jelveny' }, String(n), h('span', { class: 'rejtett' }, ' vár rád'));
const gondok = () => (a.hud?.rendszer || []).filter((s) => !s.jo);
function fulrajz() {
  const db = a.engedelyek.length + gondok().length;
  fulek.replaceChildren(...LAPOK.map(([k, n]) => h('a', { href: '#' + k, 'aria-current': a.lap === k ? 'page' : null }, n, k === 'ertesitesek' && db ? jelveny(db) : null)));
}

// --- kezdőlap: óriási óra, a fémmag Alfrédhoz visz, alatta a kilenc modul
function kezdolapEpit() {
  const o = h('b', {}), p = h('b', {}), mozgo = h('img', { src: '/mag.webp', alt: '' }), allo = h('img', { src: '/mag-allo.webp', alt: '', hidden: true }), nyugodt = matchMedia('(prefers-reduced-motion: reduce)');
  let alvo = 0;
  // egy perc után a mag megáll, hogy ne fogyassza az akkut; érintésre újraindul
  const ebred = () => { clearTimeout(alvo); mozgo.hidden = nyugodt.matches; allo.hidden = !nyugodt.matches; alvo = setTimeout(() => { mozgo.hidden = true; allo.hidden = false; }, 60000); };
  const allapotok = {}, hir = h('p', { class: 'hir' });
  const elem = h('div', { class: 'kezdolap', onpointerdown: ebred },
    h('div', { class: 'hos' }, h('div', { class: 'szamlap', 'aria-hidden': 'true' }, o, p), h('a', { class: 'mag', href: '#alfred', 'aria-label': 'Alfréd központ' }, mozgo, allo)),
    h('div', { class: 'hivo' }, h('button', { class: 'fo-gomb beszelj', onclick: () => { lapra('alfred', 'beszelgetes'); if (a.hud?.kozpont?.hang) hang.indul(); else bevitel.focus(); } }, 'Beszélj hozzám'), hir),
    h('nav', { class: 'modulok', 'aria-label': 'Főmenü' }, MODULOK.slice(1).map(([k, sz, n]) => { const s = h('span', { class: 'all' }); allapotok[k] = s; return h('a', { href: '#' + k }, h('b', {}, sz), h('span', { class: 'cim' }, n), s); })));
  return { elem, o, p, hir, allapotok, ebred };
}

function kezdolapRajz() {
  const d = a.hud; if (!d) return;
  const k = d.kozpont, kov = kovetkezo(), g = gondok(), s = kezdo.allapotok, akku = d.gep.akku;
  const irj = (e, sz, gond = false) => { if (e.textContent !== sz) e.textContent = sz; e.classList.toggle('hibas', gond); };
  irj(kezdo.hir, a.engedelyek.length ? (a.engedelyek.length === 1 ? 'Egy művelet a jóváhagyásodra vár' : `${a.engedelyek.length} művelet a jóváhagyásodra vár`) : kov ? `Következik: ${oraperc(kov.kezd)} ${kov.cim}` : `${d.teendok.nyitott} nyitott teendő, ma ${d.teendok.ma_kesz} készült el`);
  irj(s.ceg, k.ceg.lejart ? `${k.ceg.lejart} lejárt számla` : k.ceg.heten ? `${k.ceg.heten} számla a héten` : k.ceg.utana ? `${k.ceg.utana} ajánlatra rákérdezni` : k.ceg.keres ? `${k.ceg.keres} ajánlatkérés` : !k.gmail ? 'A Gmail nincs bekötve' : k.olvasatlan ? `${k.olvasatlan} olvasatlan levél` : 'Nincs olvasatlan levél', !!k.ceg.lejart);
  irj(s.magan, kov ? `${oraperc(kov.kezd)} ${kov.cim}` : `${d.teendok.nyitott} nyitott teendő`);
  irj(s.tavoli, !a.elerheto ? 'A gép nem érhető el' : akku ? `A gép elérhető, akku ${szam(akku.szazalek)}%` : 'A gép elérhető', !a.elerheto);
  irj(s.admin, `${k.gmail + k.icloud} fiók összekötve`);
  irj(s.auto, `Reggeli lap ${k.reggeli}, napzáró ${k.napzaro}`);
  irj(s.terv, k.projekt.rajz + k.projekt.dokumentum ? `${k.projekt.rajz} rajz, ${k.projekt.dokumentum} dokumentum` : 'Tölts fel egy rajzot'); irj(s.projekt, k.projekt.lejart ? `${k.projekt.lejart} lejárt határidő` : k.projekt.heten ? `${k.projekt.heten} határidő a héten` : k.projekt.fut ? `${k.projekt.fut} projekt fut` : 'Nincs futó projekt', !!k.projekt.lejart); irj(s.tudas, k.irat ? `${szam(k.irat)} irat kereshető` : 'Jelölj ki egy mappát');
  irj(s.rendszer, g.length ? `${g.length} figyelmeztetés` : 'Minden rendben', !!g.length);
}
const kovetkezo = () => (a.hud?.esemenyek || []).filter((e) => e.kezd > Date.now() / 1000).sort((x, y) => x.kezd - y.kezd)[0];

// --- Alfréd: a sisak helye telefonon felül, a Legion Gón a beszélgetéstől jobbra
const arcHely = (w, m) => { if (szeles.matches) { const e = Math.min(m / 2.70, w * .20); return { cx: w * .71, cy: e * 1.30 + 2, m: e }; } const e = Math.min(m / 2.45, w * .36); return { cx: w / 2, cy: e * 1.30 + 4, m: e }; };

function allapotRajz() {
  if (!arc) return;
  const dolgozik = [...a.uzenetek.values()].some((u) => u.allapot === 'dolgozom'), db = a.engedelyek.length, t = a.hud?.teendok, kov = kovetkezo();
  const o = new Date().getHours(), utolso = Math.max(0, ...[...a.uzenetek.values()].map((u) => u.ido)), alszik = (o >= 22 || o < 6) && Date.now() / 1000 - utolso > 600;
  const [allapot, cim, al] = !a.elerheto ? ['nincs', 'Nem érem el a gépet', 'Ébren van a Legion Go, és be van kapcsolva a Tailscale?']
    : hang.mod() === 'figyel' || hang.mod() === 'hall' ? ['figyel', 'Hallgatlak', hang.mod() === 'figyel' ? 'Mondd, mit szeretnél' : 'Ha elhallgatsz, válaszolok']
      : hang.mod() === 'beszel' ? ['beszel', 'Válaszolok', hangBeall().folyamatos ? 'Közbeszólhatsz' : 'Koppints a gombra, ha te jössz']
    : dolgozik && a.dolgozik === 'claude' ? ['claude', 'A Claude dolgozik rajta', 'A kérdés kitakarva ment ki a gépről']
      : dolgozik ? ['helyi', 'Dolgozom rajta', a.dolgozik === 'helyi' ? 'A helyi modell válaszol, a gépen' : 'Sorra veszem']
        : hang.mod() === 'ir' ? ['helyi', 'Leírom, amit mondtál', 'A Legion Gón, a hangod nem megy tovább']
        : db ? ['var', 'Rád várok', db === 1 ? 'Egy művelet a jóváhagyásodra vár' : `${db} művelet a jóváhagyásodra vár`]
          : alszik ? ['alszik', 'Pihenek', 'Írj, ha kellek']
            : ['kesz', 'Készen állok', kov ? `Következik: ${oraperc(kov.kezd)} ${kov.cim}` : t ? `${t.nyitott} nyitott teendő, ma ${t.ma_kesz} készült el` : ''];
  arc.allit(allapot); torzs.dataset.allapot = allapot;
  if (allapotSor.cim.textContent !== cim) allapotSor.cim.textContent = cim;
  if (allapotSor.al.textContent !== al) allapotSor.al.textContent = al;
}

// --- hang: a felvételből a gép szöveget csinál, a választ a készülék mondja ki
const hang = hangKezelo({
  valtozott: (mod) => { mikrofon.dataset.mod = mod; mikrofon.setAttribute('aria-label', { ki: 'Beszéd', figyel: 'Figyelés leállítása', hall: 'Kész, küldd', ir: 'Megszakítás', beszel: 'Elég, én beszélek' }[mod]); allapotRajz(); },
  szint: (v) => arc?.szint(v), hiba: (sz) => hibaIr(sz),
  kuld: async (felvetel) => { a.hangValasz = (await api('hang', felvetel)).valasz; await frissit(true); folyam.scrollTop = folyam.scrollHeight; hangValasz(); return true; },
});
async function hangValasz() {
  const u = a.hangValasz && a.uzenetek.get(a.hangValasz); if (!u || u.allapot === 'dolgozom') return;
  a.hangValasz = 0;
  if (!(await hang.mond(u.szoveg)) && hangBeall().felolvas && !a.hangTipp) { a.hangTipp = true; hibaIr('Ezen a készüléken nincs magyar felolvasóhang. A Beállítások oldalon leírom, hogyan kapcsolod be.'); }
}
document.addEventListener('visibilitychange', () => { if (document.hidden && hang.mod() !== 'ki') hang.leall(); });
function mikrofonRajz() {
  const s = document.createElementNS(SVG, 'svg'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true');
  for (const [o, d] of [['mik', 'M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3ZM6 11a6 6 0 0 0 12 0M12 17v4M8.5 21h7'], ['negyzet', 'M7 7h10v10H7Z']]) { const p = document.createElementNS(SVG, 'path'); p.setAttribute('d', d); p.setAttribute('class', o); s.append(p); }
  return s;
}

// --- beírás; gépelés közben Alfréd figyel
function bevitelEpit() {
  const kuldGomb = h('button', { class: 'fo-gomb kuldo' }, 'Küldés');
  mikrofon = h('button', { type: 'button', class: 'mikrofon', 'aria-label': 'Beszéd', onclick: () => {
    if (!a.hud?.kozpont?.hang && hang.mod() === 'ki') { hibaIr('A magyar hang még nincs telepítve. Indítsd el újra a telepítőt a Legion Gón, és mondj igent a beszédfelismerőre.'); return; }
    if (['ki', 'beszel'].includes(hang.mod())) hang.indul(); else hang.kesz();
  } }, mikrofonRajz());
  bevitel = h('textarea', { rows: '1', id: 'uzenet', placeholder: 'Írj Alfrédnak', enterkeyhint: 'send', oninput: () => { magassag(); arc.erez('figyel', 1600); },
    onkeydown: (e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); kuld(); } } });
  bevitel.value = a.piszkozat;
  const hiba = h('p', { class: 'hibas', role: 'alert', hidden: true });
  hibaIr = (sz) => { hiba.textContent = sz; hiba.hidden = !sz; };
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
      folyam.scrollTop = folyam.scrollHeight;
    } catch (e) { hiba.textContent = e.message + (beirt ? ' Az üzeneted itt maradt.' : ''); hiba.hidden = false; }
    kuldGomb.disabled = false;
  };
  beiras = h('form', { class: 'beiras', onsubmit: (e) => { e.preventDefault(); kuld(); } }, hiba, agyak,
    h('div', { class: 'sor' }, h('label', { for: 'uzenet', class: 'rejtett' }, 'Üzenet'), bevitel, mikrofon, kuldGomb));
}

function magassag() { a.piszkozat = bevitel.value; beiras?.classList.toggle('van-szoveg', !!bevitel.value.trim()); bevitel.style.height = 'auto'; bevitel.style.height = Math.min(bevitel.scrollHeight + 3, innerHeight * .34) + 'px'; }
function koszontes() {
  const o = new Date().getHours(), k = o < 5 ? 'Jó éjt' : o < 10 ? 'Jó reggelt' : o < 18 ? 'Jó napot' : 'Jó estét';
  return h('div', { class: 'koszontes' }, h('h2', {}, k + (a.nev ? ', ' + a.nev : '') + '!'), h('p', { class: 'halk' }, 'Írj be egy teendőt vagy egy kérdést.'));
}
const gyorsgombok = () => h('div', { class: 'gombok' }, [['teendőim', 'Teendőim'], ['mentés', 'Mentés most'], ['állapot', 'Állapot'], ['mit tudsz', 'Mit tudsz?']].map(([p, n]) => h('button', { type: 'button', onclick: () => kuld(p) }, n)));

// --- mérések és rajzok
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
const mennyi = (mp) => mp < 3600 ? `${Math.max(1, Math.round(mp / 60))} perce` : mp < 172800 ? `${Math.floor(mp / 3600)} órája` : `${Math.floor(mp / 86400)} napja`;
const sorElem = (nev, ertek, jo = true) => h('div', { class: 'meres' + (jo === null ? '' : jo ? ' led' : ' led gond') }, // null: nincs mit minősíteni
   h('span', {}, nev), h('span', {}, ertek));
const szaz = (x) => x === null || x === undefined ? 'nincs adat' : szam(x) + '%';

function gepPanel(d) {
  const { cpu, memoria, tarhely, akku, gorbe: gb } = d.gep;
  const mero = (nev, ertek, pontok, osztaly) => {
    const jo = pontok.filter((x) => x !== null);
    return h('div', { class: 'mero' }, h('div', { class: 'mero-fej' }, h('span', {}, nev), h('b', {}, ertek)), gorbe(jo, osztaly),
      h('p', { class: 'halk apro' }, jo.length > 1 ? `Utolsó ${Math.max(1, Math.round((jo.length - 1) * gb.lepes / 60))} perc, csúcs ${szaz(Math.max(...jo))}` : 'A görbe most kezd gyűlni'));
  };
  return resz('Ez a gép', h('p', { class: 'halk' }, `${mennyi(d.most - d.indult)} fut megszakítás nélkül`), mero('Processzor', szaz(cpu), gb.cpu, 'egy'),
    mero('Memória', memoria ? `${szam(memoria.hasznalt, 1)} / ${szam(memoria.ossz, 1)} GB` : 'nincs adat', gb.memoria, 'ketto'),
    sorElem('Tárhely', `${szam(tarhely.hasznalt)} / ${szam(tarhely.ossz)} GB`, tarhely.szazalek <= 92),
    sorElem('Akku', akku ? `${szam(akku.szazalek)}%, ${akku.tolton ? 'töltőn' : 'akkuról'}` : 'nincs adat', akku ? akku.szazalek >= 15 || akku.tolton : null));
}

// a nap szalagja: a mai műveletek félóránként, alattuk az események, a mutató a mostani idő
function napSzalag(d) {
  const csucs = Math.max(...d.aktivitas, 1), hol = (mp) => { const x = new Date(mp * 1000); return (x.getHours() * 60 + x.getMinutes()) / 14.4; };
  const jel = (osztaly, bal, tul = {}) => { const e = h('i', { class: osztaly }); e.style.left = bal + '%'; Object.assign(e.style, tul); return e; };
  return resz('A mai nap', h('div', { class: 'szalag', 'aria-hidden': 'true' }, d.aktivitas.map((n, k) => n ? jel('akt', k / .48, { height: 18 + 72 * Math.sqrt(n / csucs) + '%' }) : null),
    d.esemenyek.map((x) => jel('esem' + (x.veg < d.most ? ' mult' : ''), hol(x.kezd), { width: Math.max(.8, Math.min(100 - hol(x.kezd), (x.veg - x.kezd) / 864)) + '%' })), jel('mutato', hol(d.most))),
  h('p', { class: 'orak', 'aria-hidden': 'true' }, ['0', '6', '12', '18', '24'].map((x) => h('span', {}, x))), h('p', { class: 'halk apro' }, 'Az oszlopok Alfréd mai műveletei félóránként, a vastag vonalak a programjaid.'));
}

function agyakPanel(d) {
  const ossz = Object.values(d.agyak).reduce((x, y) => x + y.db, 0);
  return resz('Ki válaszolt ma', [['szabaly', 'Magyar szabály'], ['helyi', 'Helyi modell'], ['claude', 'Claude']].map(([k, n]) => {
    const v = d.agyak[k], sav = h('i', {}); sav.style.width = (ossz ? 100 * v.db / ossz : 0) + '%';
    return h('div', { class: 'agysor ' + k }, h('span', {}, n), h('b', {}, String(v.db)), h('span', { class: 'halk' }, v.atlag === null ? '' : v.atlag < .1 ? 'azonnal' : `átlag ${szam(v.atlag, 1)} mp`), h('div', { class: 'sav' }, sav));
  }), h('p', { class: 'halk apro' }, d.kimeno.db ? `Kiment a Claude-hoz: ${d.kimeno.db} kérdés, ${d.kimeno.kitakart} adat kitakarva` : 'Ma semmi nem ment ki a gépről'));
}
const rendszerPanel = (sorok, cim = 'Rendszer') => resz(cim, sorok.map((s) => sorElem(s.nev, s.szoveg, s.jo)));
const naploLista = (sorok) => h('ul', { class: 'naplo' }, sorok.map((n) => h('li', {}, h('span', { class: 'halk' }, ido(n.ido)), h('span', {}, esemeny(n)))));

async function hudTolt() {
  clearTimeout(hudOra);
  if (!kezdo) return;
  const kell = !a.hud || a.lap === 'kezdolap' || a.lap === 'alfred' || ELO.has(a.al);
  if (!document.hidden && kell) {
    try { a.hud = await api('hud'); } catch (e) { if (e.kod === 401) return; }
    if (a.lap === 'kezdolap') kezdolapRajz(); else if (ELO.has(a.al)) TARTALOM[a.al]();
    allapotRajz(); fulrajz();
  }
  hudOra = setTimeout(hudTolt, 5000);
}

function ketyeg() {
  const e = document.querySelector('.most'); if (!e) return;
  const d = new Date(), p = [d.toLocaleDateString('hu-HU', { weekday: 'long', month: szeles.matches ? 'long' : 'short', day: 'numeric' }), oraperc(d / 1000)];
  p.forEach((sz, i) => { if (e.children[i].textContent !== sz) e.children[i].textContent = sz; });
  const o = String(d.getHours()), m = String(d.getMinutes()).padStart(2, '0');
  if (kezdo.p.textContent !== m || kezdo.o.textContent !== o) { kezdo.o.textContent = o; kezdo.p.textContent = m; }
  arc?.ketyeg();
}
setInterval(ketyeg, 1000);

// --- beszélgetés
const FORRAS = { szabaly: 'A gépen készült', helyi: 'A helyi modell írta, a gépen', claude: 'A Claude írta' };
const meretez = (n) => n <= 90 ? 'nagy' : n <= 220 ? 'kozepes' : 'kicsi';
function uzenetElem(u) {
  if (u.ki === 'te') return h('p', { class: 'te' }, u.szoveg);
  if (u.allapot === 'dolgozom') return h('div', { class: 'o dolgozom' }, h('p', {}, 'Dolgozom rajta…'));
  return h('article', { class: `o ${u.forras || ''} ${u.allapot}` }, h('p', {}, u.szoveg), u.allapot === 'hiba' ? null : h('footer', {}, (u.szakerto ? u.szakerto + ' válaszolt. ' : '') + (FORRAS[u.forras] || '')));
}

function folyamRajz() {
  const alul = folyam.scrollHeight - folyam.scrollTop - folyam.clientHeight < 120;
  const lista = [...a.uzenetek.values()].sort((x, y) => x.id - y.id);
  // A még függő kérés szövegét a jóváhagyó cédula mutatja, ne legyen ott kétszer.
  const fuggo = new Set(a.engedelyek.map((e) => e.id)), latszik = lista.filter((u) => !fuggo.has(u.engedely)), elemek = latszik.map(uzenetElem), v = latszik.at(-1);
  if (v?.ki === 'alfred' && v.allapot !== 'dolgozom' && !a.engedelyek.length) elemek.at(-1).classList.add('mondat', meretez(v.szoveg.length));
  folyam.replaceChildren(...(elemek.length || a.engedelyek.length ? elemek : [koszontes()]), ...a.engedelyek.map((e) => cedula(e)), a.engedelyek.length ? '' : gyorsgombok());
  if (alul) folyam.scrollTop = folyam.scrollHeight;
}

function cedula(e, utana = () => {}) {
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
      try { await api('engedely/' + e.id, { dontes: 'igen' }); arc.erez('orul', 2400); } catch (x) { hiba.textContent = x.message; }
      await frissit(true); utana();
    } });
  // hosszú szövegnél látszódjon, hogy van még: jóváhagyni csak azt lehessen, amit el lehetett olvasni
  const szoveg = h('p', {}, e.leiras), tobb = h('button', { class: 'sor-gomb', hidden: true, onclick: () => { szoveg.classList.add('nyitva'); tobb.hidden = true; } }, 'Teljes szöveg');
  new ResizeObserver(() => { tobb.hidden = szoveg.classList.contains('nyitva') || szoveg.scrollHeight <= szoveg.clientHeight + 4; }).observe(szoveg);
  return h('section', { class: 'cedula', 'aria-label': 'Jóváhagyásra vár' }, szoveg, tobb,
    h('div', { class: 'csuszka' }, cs, felirat), hiba,
    h('button', { class: 'sor-gomb', onclick: async () => { try { await api('engedely/' + e.id, { dontes: 'nem' }); } finally { await frissit(true); utana(); } } }, 'Nem kérem'));
}
async function frissit(azonnal = false) {
  clearTimeout(ora);
  if (document.hidden && !azonnal) return;
  let var_ = 4000;
  try {
    const fuggo = [...a.uzenetek.values()].filter((u) => u.allapot === 'dolgozom').map((u) => u.id), utolso = Math.max(0, ...a.uzenetek.keys()), elso = !folyam.childElementCount;
    const v = await api('uzenetek?utan=' + (fuggo.length ? Math.min(...fuggo) - 1 : utolso));
    let valtozott = JSON.stringify(a.engedelyek) !== JSON.stringify(v.engedelyek) || elso, friss = null, kerdes = '';
    for (const u of v.uzenetek) {
      const r = a.uzenetek.get(u.id);
      if (r && r.allapot === u.allapot && r.szoveg === u.szoveg) continue;
      a.uzenetek.set(u.id, u); valtozott = true;
      if (u.ki === 'te') kerdes = u.szoveg; else if (!elso && u.allapot !== 'dolgozom') friss = u;
    }
    a.engedelyek = v.engedelyek; a.dolgozik = v.dolgozik;
    if (valtozott) { folyamRajz(); fulrajz(); if (a.lap === 'magan' && MAGAN[a.al] && a.al !== 'jegyzet' && !elso && !document.querySelector('dialog[open]')) MAGAN[a.al](); if (a.lap === 'kezdolap') kezdolapRajz(); if (a.al === 'dontesek' || a.lap === 'ertesitesek') mutat(true); }
    allapotRajz(); ketyeg();
    hangValasz();
    if (friss && friss.id !== a.hangValasz && !['ir', 'beszel'].includes(hang.mod())) arc.szol(friss.szoveg, friss.allapot === 'hiba' ? 'szomoru' : /^k[öo]sz(i|ke|önöm|onom)?\b/i.test(kerdes) ? 'koszon' : friss.forras === 'szabaly' ? 'kacsint' : '');
    if ([...a.uzenetek.values()].some((u) => u.allapot === 'dolgozom')) var_ = 900;
  } catch (e) { if (e.kod === 401) return; var_ = 6000; if (!folyam.childElementCount) folyamRajz(); }
  ora = setTimeout(frissit, var_);
}

// --- események neve
const ESEMENY = { indulas: 'Elindultam', leallas: 'Leálltam', belepes: 'Belépés', hibas_pin: 'Hibás PIN', pin_beallitva: 'Új PIN', pin_torolve: 'PIN törölve', eszkoz: 'Művelet',
  valasz: 'Válasz', fiok_bekotve: 'Fiók bekötve', fiok_levalasztva: 'Fiók leválasztva', kulcs_mentve: 'Kulcs elmentve', kulcs_torolve: 'Kulcs törölve', eszkoz_kileptetve: 'Eszköz kiléptetve', levelvazlat: 'Levélvázlat', emlekeztetett: 'Emlékeztettelek', lap_reggeli: 'Reggeli lap', lap_napzaro: 'Napzáró', claude_hivas: 'Kérdés a Claude-nak', mentes: 'Mentés', beallitas: 'Beállítás módosult', tiltott: 'Tiltott művelet', engedelykeres: 'Jóváhagyást kértem',
  engedely_megadva: 'Jóváhagytad', engedely_elutasitva: 'Elutasítottad', engedely_lejart: 'Lejárt jóváhagyás', engedely_felbemaradt: 'Félbemaradt művelet', engedely_megvaltozott: 'Megváltozott kérés, elutasítva', munka_terv: 'Terv készült', munka_lepes: 'Egy szakértő elkészült', munka_kesz: 'Feladat elkészült', fejlesztes_valasz: 'A Claude Code üzent', irat_feltoltve: 'Irat feltöltve', frissites_telepit: 'Frissítés indítva', frissites_vissza: 'Visszaállás indítva', frissites_auto: 'Automatikus frissítés', frissites_eredmeny: 'Frissítés vége' };

const MUVELET = { 'teendo.uj': 'Teendő felvéve', 'teendo.lista': 'Teendők listázva', 'teendo.kesz': 'Teendő lezárva', 'teendo.torol': 'Teendő törölve', 'teendo.visszahoz': 'Teendő visszahozva',
  'emlekezteto.uj': 'Emlékeztető felvéve', 'emlekezteto.lista': 'Emlékeztetők listázva', 'emlekezteto.torol': 'Emlékeztető törölve', 'naptar.mutat': 'Naptár megnézve', 'naptar.uj': 'Esemény a naptárba',
  'level.lista': 'Levelek megnézve', 'level.kuld': 'Levél elküldve', 'lap.reggeli': 'Reggeli lap', 'lap.napzaro': 'Napzáró', 'mentes.keszit': 'Mentés kérésre', 'allapot.mutat': 'Állapot lekérve', 'sugo.mutat': 'Súgó', 'ido.most': 'Idő lekérve',
  'teendo.modosit': 'Teendő módosítva', 'teendo.mara': 'Teendők áttéve mára', 'magan.uj': 'Új tétel a Magánközpontban', 'magan.modosit': 'Magánközpont módosítva', 'magan.pipa': 'Kipipálva', 'magan.nap': 'A nap adatai', 'magan.torol': 'Tétel törölve', 'magan.visszahoz': 'Tétel visszahozva',
  'magan.etrend': 'Étrend átmásolva', 'magan.edzescel': 'Edzéscél módosítva', 'lista.bovit': 'Felírva a listára', 'lista.mutat': 'Lista megnézve', 'penz.kiadas': 'Kiadás beírva', 'penz.mutat': 'Pénzügyek megnézve', 'jegyzet.uj': 'Jegyzet felvéve', 'keres.sajat': 'Keresés', 'hang.stop': 'Stop', 'frissites.keres': 'Új változat keresése', 'frissites.telepit': 'Frissítés telepítése', 'frissites.vissza': 'Visszaállás az előző változatra',
  'munka.uj': 'Új feladat', 'munka.indit': 'Feladat elindítva', 'munka.allj': 'Feladat megállítva', 'munka.kihagy': 'Lépés kivéve', 'munka.torol': 'Feladat törölve', 'fejlesztes.uj': 'Fejlesztési kérés', 'fejlesztes.lista': 'Fejlesztések listázva', 'fejlesztes.lezar': 'Fejlesztési kérés lezárva', 'fejlesztes.torol': 'Fejlesztési kérés törölve', 'fejlesztes.indit': 'Claude Code elindítva',
  'ceg.uj': 'Új tétel a Céges központban', 'ceg.modosit': 'Céges központ módosítva', 'ceg.fizetve': 'Számla kifizetve jelölés', 'ceg.masol': 'Ajánlat lemásolva', 'ceg.adatok': 'Cégadatok módosítva', 'ceg.torol': 'Céges tétel törölve', 'ceg.visszahoz': 'Céges tétel visszahozva', 'ceg.ugyfel': 'Új ügyfél', 'projekt.uj': 'Új tétel a Projektközpontban', 'projekt.modosit': 'Projekt módosítva', 'projekt.kesz': 'Határidő teljesítve', 'projekt.torol': 'Projekttétel törölve', 'projekt.visszahoz': 'Projekttétel visszahozva', 'projekt.mondat': 'Új projekt', 'projekt.munkalap': 'Új munkalap', 'projekt.lista': 'Projektek megnézve', 'projekt.hataridok': 'Határidők megnézve', 'ceg.szamlak': 'Számlák megnézve', 'ceg.ajanlatok': 'Ajánlatok megnézve',
  'irat.mappa': 'Mappa kijelölve', 'irat.mappaki': 'Mappa kivéve', 'irat.atnez': 'Mappák átnézése', 'irat.keres': 'Keresés az iratokban', 'irat.torol': 'Feltöltött irat törölve' };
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
const fejreszek = (...t) => { oldal.replaceChildren(...t.flat().filter(Boolean)); };
async function tolt(ut, mit) { // egy oldal adata; ha közben máshová lépett, nem írunk felül semmit
  const sajat = oldal; if (!sajat.childElementCount) sajat.append(ures(mit));
  try { const d = await api(ut); return sajat === oldal ? d : null; } catch (e) { if (sajat === oldal) sajat.replaceChildren(h('p', { class: 'hibas' }, e.message)); return null; }
}

// --- 01 Céges központ: levelek
const levelSor = (l) => h('li', {}, h('button', { onclick: () => { levelNyit(l.uid); } },
  h('b', {}, l.felado), h('span', { class: 'halk apro' }, l.ido ? napSzo(l.ido) : ''), h('span', {}, l.targy)));

async function levelekTolt(frissen = false) {
  const sajat = oldal;
  if (!sajat.childElementCount) sajat.replaceChildren(ures('Megnézem…'));
  let v;
  try { if (frissen) await api('frissit', {}); v = await api('levelek'); } catch (e) { sajat.replaceChildren(h('p', { class: 'hibas' }, e.message)); return; }
  if (sajat !== oldal || sajat.dataset.nyitva) return;
  if (!v.bekotve) {
    sajat.replaceChildren(ures('A Gmail még nincs bekötve.'), h('a', { class: 'fo-gomb', href: '#admin/fiokok' }, 'Bekötöm')); return;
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
        await frissit(true); lapra('alfred', 'beszelgetes');
      } catch (x) { hiba.textContent = x.message; }
    } },
      h('label', {}, 'Mi legyen benne?', keres),
      h('div', { class: 'gombsor' }, h('button', { type: 'button', class: 'fo-gomb', onclick: (e) => ir(e, 'auto') }, 'Fogalmazd meg'), h('button', { type: 'button', class: 'sor-gomb', onclick: (e) => ir(e, 'helyi') }, 'Csak a gépen')), ki,
      h('label', {}, 'Címzett', cimzett), h('label', {}, 'Tárgy', targy), h('label', {}, 'Szöveg', szoveg), hiba,
      h('button', { class: 'fo-gomb' }, 'Tovább a jóváhagyáshoz')));
  sajat.scrollTop = 0;
}
// --- 04 Adminisztráció, Beállítások
const adminKuldo = (ut, adat, hiba, utana) => async () => { try { await api('admin/' + ut, adat()); await utana(); } catch (x) { hiba.textContent = x.message; } };

async function fiokokLap() {
  const v = await tolt('admin', 'Ellenőrzöm a kapcsolatokat…'); if (!v) return;
  const fiok = (tipus, cim, f, sugo, link, linkNev) => {
    const hiba = h('p', { class: 'hibas', role: 'alert' });
    if (f) return h('div', { class: 'fiok' }, h('div', { class: 'meres led' + (f.hiba ? ' gond' : '') }, h('span', {}, cim), h('span', {}, f.hiba ? 'hiba' : 'bekötve')), h('p', {}, f.cim),
      f.hiba ? h('p', { class: 'hibas' }, f.hiba) : ures(f.ido ? `Utolsó frissítés: ${napSzo(f.ido)}` : ''), tipus === 'icloud' ? naptarValaszto(f, hiba) : '', hiba,
      ketlepes('Leválasztás', 'Biztosan leválasztod?', adminKuldo(tipus + '/le', () => ({}), hiba, fiokokLap)));
    const e = h('input', { class: 'mezo', type: 'email', autocomplete: 'off', required: true }), j = h('input', { class: 'mezo', type: 'password', autocomplete: 'off', required: true }), g = h('button', { class: 'fo-gomb' }, 'Bekötés');
    return h('details', { class: 'fiok' }, h('summary', {}, cim, h('span', { class: 'halk' }, 'nincs bekötve')), h('form', { class: 'beall', onsubmit: async (x) => {
      x.preventDefault(); g.disabled = true; g.textContent = 'Kipróbálom…'; hiba.textContent = '';
      try { await api('admin/' + tipus, { cim: e.value, jelszo: j.value }); await fiokokLap(); } catch (y) { hiba.textContent = y.message; g.disabled = false; g.textContent = 'Bekötés'; }
    } }, h('p', {}, sugo, ' ', h('a', { href: link, target: '_blank', rel: 'noreferrer' }, linkNev)), h('label', {}, 'E-mail-cím', e), h('label', {}, 'Alkalmazásjelszó', j), hiba, g));
  };
  const naptarValaszto = (f, hiba) => {
    const s = h('select', { class: 'mezo', onchange: async () => { try { await api('admin/naptar', { cel: s.value }); } catch (x) { hiba.textContent = x.message; } } },
      f.naptarak.filter((n) => n.ir).map((n) => { const o = h('option', { value: n.url }, n.nev); o.selected = n.url === f.cel; return o; }));
    return h('div', { class: 'beall' }, h('label', {}, 'Ebbe a naptárba írok', s));
  };
  const kn = h('input', { class: 'mezo', placeholder: 'például: tárhely', maxLength: 40, required: true }), ke = h('input', { class: 'mezo', type: 'password', autocomplete: 'off', required: true }), kh = h('p', { class: 'hibas', role: 'alert' });
  fejreszek(h('div', { class: 'ket-oszlop' }, resz('Összekapcsolt fiókok',
    fiok('gmail', 'Gmail', v.gmail, 'Alkalmazásjelszó kell, nem a Google-jelszavad. Bekapcsolt kétlépcsős azonosítás mellett itt készíthetsz:', 'https://myaccount.google.com/apppasswords', 'Google alkalmazásjelszavak'),
    fiok('icloud', 'iPhone-naptár', v.icloud, 'Alkalmazásjelszó kell, nem az Apple-fiókod jelszava. A Bejelentkezés és biztonság résznél készíthetsz:', 'https://account.apple.com', 'Apple-fiók')),
  resz('API-kulcsok', v.kulcsok.length ? h('ul', { class: 'kulcsok' }, v.kulcsok.map((k) => h('li', {}, h('b', {}, k.nev), h('span', { class: 'halk' }, k.veg ? '…' + k.veg : 'elmentve'),
    ketlepes('Törlés', 'Biztosan törlöd?', adminKuldo('kulcs/torol', () => ({ nev: k.nev }), kh, fiokokLap))))) : ures('Még nincs elmentett kulcs.'),
  h('details', {}, h('summary', {}, 'Új kulcs'), h('form', { class: 'beall', onsubmit: (e) => { e.preventDefault(); adminKuldo('kulcs', () => ({ nev: kn.value, ertek: ke.value }), kh, fiokokLap)(); } },
    h('label', {}, 'Mihez tartozik?', kn), h('label', {}, 'Kulcs', ke), kh, h('button', { class: 'fo-gomb' }, 'Mentés'))),
  h('p', { class: 'halk apro' }, 'A kulcsokat a Windows titkosítja, a te felhasználódhoz kötve. Elmentés után csak az utolsó négy karakter látszik, és a mentésbe sem kerülnek bele. Most még egyik funkció sem használja őket; a weboldalaknál lesz rájuk szükség.'))));
}

async function felhasznalokLap() {
  const v = await tolt('admin', 'Megnézem, ki van belépve…'); if (!v) return;
  const eh = h('p', { class: 'hibas', role: 'alert' });
  fejreszek(h('div', { class: 'ket-oszlop' }, resz('Belépett eszközök', eszkozLista(v, eh, felhasznalokLap), eh,
    ketlepes('Kilépés minden eszközön', 'Biztosan mindenhol?', async () => { await api('kilepes', { mind: true }); indul(); })),
  resz('Felhasználók', h('div', { class: 'meres led' }, h('span', {}, a.nev || 'Te'), h('span', {}, 'tulajdonos')), h('p', { class: 'halk' }, 'Alfréd most egyetlen emberé: aki tudja a PIN-t, az mindent lát. További felhasználók, külön jogokkal, a 6. fejlesztési szakaszban jönnek.'))));
}
const eszkozLista = (v, hiba, utana) => h('ul', { class: 'kulcsok' }, v.eszkozok.map((x) => h('li', {}, h('b', {}, (x.eszkoz === 'telefon' ? 'Telefon' : 'Számítógép') + (x.ez ? ', ez az' : '')), h('span', { class: 'halk' }, `utoljára ${napSzo(x.utoljara)}`),
  x.ez ? h('button', { class: 'sor-gomb', onclick: async () => { await api('kilepes', {}); indul(); } }, 'Kilépés') : ketlepes('Kiléptetés', 'Biztosan?', adminKuldo('eszkoz/ki', () => ({ az: x.az }), hiba, utana)))));

// egyetlen kapcsoló, azonnal mentve; hibánál visszaáll
function kapcsolo(felirat, ertek, kulcs, magyarazat) {
  const hiba = h('p', { class: 'hibas', role: 'alert' }), p = h('input', { type: 'checkbox', checked: ertek, onchange: async () => { hiba.textContent = ''; try { await api('beallitas', { [kulcs]: p.checked }); } catch (x) { p.checked = !p.checked; hiba.textContent = x.message; } } });
  return h('div', { class: 'beall' }, h('label', { class: 'kapcsolo' }, h('span', {}, felirat, h('span', { class: 'halk apro' }, magyarazat)), p), hiba);
}
async function jogokLap() {
  const v = await tolt('admin', 'Megnézem…'); if (!v) return; const b = v.beallitas;
  fejreszek(h('div', { class: 'ket-oszlop' }, resz('Mit tehet Alfréd magától', kapcsolo('A Claude segíthet nehezebb feladatnál', b.claude_be, 'claude_be', 'Előtte kitakarom a pénzügyi adatokat, jelszavakat és azonosítókat.'),
    v.icloud ? kapcsolo('Az emlékeztetők kerüljenek az iPhone naptárába', b.emlekezteto_naptarba, 'emlekezteto_naptarba', 'Így a telefon is szól. Ezekhez nem kérek külön jóváhagyást.') : ''),
  resz('Amihez mindig a te jóváhagyásod kell', h('ul', { class: 'pontok' }, ['Levél elküldése', 'Esemény beírása a naptárba', 'Bármi törlése'].map((x) => h('li', {}, x))), h('p', { class: 'halk' }, 'Hangból törlés soha nem indul.'))));
}

async function biztonsagLap() {
  const v = await tolt('admin', 'Megnézem…'); if (!v) return;
  const nevek = h('textarea', { class: 'mezo', rows: '4' }), uzen = h('p', { role: 'status', class: 'halk' }); nevek.value = v.beallitas.vedett_nevek.join('\n');
  fejreszek(h('div', { class: 'ket-oszlop' }, resz('Védett nevek', h('form', { class: 'beall', onsubmit: async (e) => { e.preventDefault(); try { await api('beallitas', { vedett_nevek: nevek.value.split('\n') }); uzen.textContent = 'Elmentve.'; } catch (x) { uzen.textContent = x.message; } } },
    h('label', {}, 'Soronként egy név', h('span', { class: 'halk apro' }, 'Ezeket kitakarom, mielőtt bármi a Claude-hoz menne. Összeget, jelszót, számlaszámot, telefonszámot és címet magamtól is kitakarok.'), nevek), h('button', { class: 'fo-gomb' }, 'Mentés'), uzen)),
  resz('Ami a Claude-hoz ment', v.kimeno.length ? v.kimeno.map((k) => h('details', {}, h('summary', {}, `${ido(k.ido)}, ${k.kitakart} kitakart adat` + (k.eredmeny === 'hiba' ? ', nem jött válasz' : '')), h('pre', {}, k.szoveg))) : ures('Még semmi nem ment ki a gépről.'))));
}

async function beallitasok() {
  const v = await tolt('admin', 'Betöltöm…'); if (!v) return; const b = v.beallitas;
  const uzen = h('p', { role: 'status', class: 'halk' }), mezo = (ertek, t = {}) => { const e = h('input', { class: 'mezo', ...t }); e.value = ertek; return e; };
  const nev = mezo(b.nev, { maxLength: 40 }), reggel = mezo(b.reggeli_ora, { type: 'time' }), este = mezo(b.napzaro_ora, { type: 'time' });
  const modell = v.modellek?.length ? h('select', { class: 'mezo' }, [...new Set([b.helyi_modell, ...v.modellek])].map((m) => h('option', { value: m }, m + (v.modellek.includes(m) ? '' : ' (nincs letöltve)')))) : mezo(b.helyi_modell, { autocapitalize: 'none', spellcheck: 'false' });
  modell.value = b.helyi_modell;
  fejreszek(h('h1', { class: 'lapcim' }, 'Beállítások'), h('div', { class: 'ket-oszlop' }, resz('Alap', h('form', { class: 'beall', onsubmit: async (e) => {
    e.preventDefault();
    try { await api('beallitas', { nev: nev.value, helyi_modell: modell.value, reggeli_ora: reggel.value, napzaro_ora: este.value }); a.nev = nev.value.trim(); uzen.textContent = 'Elmentve.'; } catch (x) { uzen.textContent = x.message; }
  } }, h('label', {}, 'Így szólítson', nev), h('label', {}, 'Helyi modell', modell), h('div', { class: 'ketto-mezo' }, h('label', {}, 'Reggeli lap', reggel), h('label', {}, 'Napzáró', este)), h('button', { class: 'fo-gomb' }, 'Mentés'), uzen)),
  hangPanel(v.hang), rolamPanel(b), resz('Máshol állítható', h('ul', { class: 'pontok' }, [['Gmail, iPhone-naptár, API-kulcsok', 'admin/fiokok'], ['Mit tehet Alfréd magától', 'admin/jogok'], ['Védett nevek', 'admin/biztonsag'], ['Belépett eszközök, kilépés', 'admin/felhasznalok']].map(([n, u]) => h('li', {}, h('a', { href: '#' + u }, n)))), h('p', { class: 'halk apro' }, `Alfréd ${v.verzio}`))));
}

function rolamPanel(b) {
  const sz = h('textarea', { class: 'mezo', rows: '5', maxLength: 1500, placeholder: 'Például: könnyűszerkezetes házakat építünk, 60–150 négyzetméter között. A stílusunk közvetlen, tegező.' }), uzen = h('p', { role: 'status', class: 'halk' }); sz.value = b.rolam;
  return resz('Amit a szakértők tudhatnak', h('form', { class: 'beall', onsubmit: async (e) => { e.preventDefault(); try { await api('beallitas', { rolam: sz.value }); uzen.textContent = 'Elmentve.'; } catch (x) { uzen.textContent = x.message; } } },
    h('label', {}, 'Rólad és a cégedről', h('span', { class: 'halk apro' }, 'Minden szakértő megkapja, ezért kitakarva a Claude-hoz is kimehet. Jelszót, összeget ide ne írj.'), sz), h('button', { class: 'fo-gomb' }, 'Mentés'), uzen));
}

function hangPanel(hg) {
  const b = hangBeall(), hangok = magyarHangok(), uzen = h('p', { role: 'status', class: 'halk' });
  const pipa = (cim, al, kulcs) => h('label', { class: 'kapcsolo' }, h('span', {}, cim, h('span', { class: 'halk apro' }, al)), h('input', { type: 'checkbox', checked: b[kulcs], onchange: (e) => hangBeall({ [kulcs]: e.target.checked }) }));
  const valaszt = (cim, lista, most, tesz) => { const s = h('select', { class: 'mezo', onchange: () => tesz(s.value) }, lista.map(([v, n]) => h('option', { value: v }, n))); s.value = most; return h('label', {}, cim, s); };
  return resz('Hang', sorElem('Beszédfelismerés', hg.kesz ? 'a gépen fut' : 'nincs telepítve', hg.kesz ? true : null),
    hg.kesz ? null : h('p', { class: 'halk apro' }, 'Indítsd el újra a telepítőt a Legion Gón, és mondj igent a magyar beszédfelismerőre.'),
    sorElem('Magyar felolvasóhang', hangok.length ? 'van ezen a készüléken' : 'nincs ezen a készüléken', hangok.length ? true : null),
    hangok.length ? null : h('p', { class: 'halk apro' }, 'iPhone: Beállítások, Kisegítő lehetőségek, Kimondott tartalom, Hangok, Magyar. Windows: Beállítások, Idő és nyelv, Beszéd, Hangok hozzáadása.'),
    h('div', { class: 'beall' }, pipa('Mondja ki a választ', 'Ha szóban kérdeztél.', 'felolvas'), pipa('Folyamatos beszélgetés', 'A válasz után újra figyelek, és közbe is szólhatsz.', 'folyamatos'),
      hg.modellek.length > 1 ? valaszt('Felismerő', hg.modellek, hg.modell, async (v) => { try { await api('beallitas', { hang_modell: v }); uzen.textContent = 'Elmentve.'; } catch (x) { uzen.textContent = x.message; } }) : null,
      hangok.length > 1 ? valaszt('Felolvasóhang', hangok.map((x) => [x.name, x.name]), hangok.some((x) => x.name === b.hang) ? b.hang : hangok[0].name, (v) => hangBeall({ hang: v })) : null, uzen));
}

// --- 09 Rendszerfelügyelet, Frissítés: új kiadás a GitHubról, csere jóváhagyással
async function frissitesLap() {
  const v = await tolt('frissites', 'Megnézem a frissítést…'); if (!v) return;
  const uzen = h('p', { role: 'status', class: 'halk' });
  const gomb = (felirat, ut, fo = false) => h('button', { class: fo ? 'fo-gomb' : 'sor-gomb', onclick: async (e) => {
    e.target.disabled = true; uzen.textContent = '';
    try {
      const x = await api('frissites/' + ut, {});
      uzen.textContent = x.szoveg.split('\n')[0];
      if (x.engedely) { await frissit(true); lapra('alfred', 'beszelgetes'); return; }
      setTimeout(() => { if (a.al === 'frissites') frissitesLap(); }, 1500);
    } catch (x) { uzen.textContent = x.message; }
    e.target.disabled = false;
  } }, felirat);
  const teszt = { zold: ['zöldek ezen a gépen', true], hibas: ['nem zöldek, ezért nem telepítem', false] }[v.tesztek];
  const kesz = v.kesz && v.tesztek === 'zold' && v.kesz === v.elerheto;
  fejreszek(h('div', { class: 'ket-oszlop' }, resz('Változat',
    sorElem('Most fut', v.most, true),
    sorElem('Legújabb kiadás', v.elerheto ? v.elerheto + ' (új)' : v.legujabb ? v.legujabb + ', ez fut' : 'nincs adat', v.elerheto || !v.legujabb ? null : true),
    sorElem('Utoljára megnézve', v.ellenorizve ? napSzo(v.ellenorizve) : 'még nem', null),
    v.dolgozik ? sorElem('Most', { 'letöltés': 'letöltöm', tesztek: 'futnak a tesztjei', 'telepítés': 'telepítem', vissza: 'visszaállok' }[v.dolgozik] || v.dolgozik, null) : null,
    teszt ? sorElem('Az új változat tesztjei', teszt[0], teszt[1]) : null,
    v.teszt_osszeg ? h('p', { class: 'halk apro' }, v.teszt_osszeg) : null,
    v.hiba ? h('p', { class: 'hibas' }, v.hiba) : null,
    v.megjegyzes && v.elerheto ? h('details', {}, h('summary', {}, 'Mi változott'), h('pre', {}, v.megjegyzes)) : null,
    h('div', { class: 'gombsor' }, gomb('Keresés most', 'keres'), kesz && v.telepitheto ? gomb('Telepítés', 'telepit', true) : null,
      v.elozo && v.telepitheto ? gomb(`Vissza a ${v.elozo} változatra`, 'vissza') : null), uzen,
    v.telepitheto ? null : h('p', { class: 'halk apro' }, 'Telepíteni csak a Legion Gón futó Alfréd tud.')),
  resz('Hogyan frissül', kapcsolo('Félóránként megnézi, van-e új változat', v.kereses, 'frissites_kereses', 'Csak a GitHubról tölt le, ellenőrző összeggel.'),
    kapcsolo('Jóváhagyás nélkül telepítse', v.auto, 'frissites_auto', 'Csak akkor, ha az új változat tesztjei ezen a gépen zöldek. Különben a csúszkával hagyod jóvá.'),
    h('p', { class: 'halk' }, 'Telepítés előtt mentés készül, a régi változat megmarad. Ha az új nem indul el, magától visszaáll a régire.'),
    h('p', { class: 'halk' }, 'Fejlesztést telefonról a Claude Code-ban kérhetsz. Amit a Claude feltölt a GitHubra, az új változatként ide érkezik.'))));
}

function ertesitesek() {
  const g = gondok(), d = a.hud, jon = (d?.esemenyek || []).filter((e) => e.kezd > Date.now() / 1000).sort((x, y) => x.kezd - y.kezd);
  fejreszek(h('h1', { class: 'lapcim' }, 'Értesítések'), h('div', { class: 'ket-oszlop' }, resz('Rád vár', a.engedelyek.length ? [h('ul', { class: 'pontok' }, a.engedelyek.map((e) => h('li', {}, e.leiras.split('\n')[0]))), h('a', { class: 'fo-gomb', href: '#alfred/beszelgetes' }, 'Megnézem és döntök')] : ures('Nincs jóváhagyásra váró művelet.')),
    h('div', {}, resz('Baj van', g.length ? g.map((s) => sorElem(s.nev, s.szoveg, false)) : ures('Minden rendben.')), resz('Ma még jön', jon.length ? h('ul', { class: 'idorend' }, jon.map((e) => h('li', {}, h('b', {}, oraperc(e.kezd)), h('p', {}, e.cim)))) : ures('Mára nincs több programod.')))));
}

// --- 00 Feladatok: feladatkártyák. Terv, jóváhagyás, lépésenként egy szakértő, közös eredmény.
const MUNKA_ALL = { tervez: 'Készül a terv', terv: 'A terv kész, te indítod', fut: 'Dolgozunk rajta', kesz: 'Elkészült', megallt: 'Megállt', hiba: 'Elakadt' }, LEPES_ALL = { var: 'vár', fut: 'most dolgozik', kesz: 'kész' };
let munkaOra = 0;
async function munkakLap(ut, test) {
  clearTimeout(munkaOra); const sajat = oldal, uzen = sajat.querySelector('.munka-hiba');
  if (ut) {
    try {
      const v = await api('munka/' + ut, test); if (!v.jo) { uzen.textContent = v.szoveg; return false; }
      if (v.engedely) { await frissit(true); const e = a.engedelyek.find((x) => x.id === v.engedely), hol = sajat.querySelector(`[data-munka="${test.id}"]`); if (e && hol) hol.append(cedula(e, () => { delete sajat.dataset.kep; munkakLap(); })); hol?.querySelector('.cedula')?.scrollIntoView({ block: 'center' }); return true; }
    } catch (e) { uzen.textContent = e.message; return false; }
  }
  const d = await tolt('munkak', 'Megnézem…'); if (!d) return false;
  if (d.munkak.some((m) => ['fut', 'tervez'].includes(m.allapot))) munkaOra = setTimeout(() => { if (sajat === oldal && !document.hidden) munkakLap(); }, 1200); // amíg dolgoznak, sűrűbben nézzük
  const kep = JSON.stringify(d.munkak); if (sajat.dataset.kep === kep) return true;
  if (sajat.querySelector('.cedula') && !ut && a.engedelyek.length && sajat.dataset.kep) return true; // döntés közben nem rajzoljuk újra
  const nyitva = new Set([...sajat.querySelectorAll('details[open]')].map((x) => x.dataset.az)), regi = sajat.querySelector('#cel')?.value || '', fokusz = document.activeElement?.id === 'cel';
  sajat.dataset.kep = kep;
  const cel = h('textarea', { class: 'mezo', id: 'cel', rows: '3', maxLength: 4000, placeholder: 'Például: készítsünk akciót tavaszra a nyílászárókra, poszttal és ütemtervvel' }); cel.value = ut === 'uj' ? '' : regi;
  const hiba = h('p', { class: 'hibas munka-hiba', role: 'alert' });
  const szovege = (m, l) => { const x = h('details', { 'data-az': l.id }, h('summary', {}, 'Eredmény'), h('div', { class: 'eredmeny' }, l.eredmeny), h('p', { class: 'halk apro' }, (FORRAS[l.forras] || '') + (l.bizalmas ? '. Saját adatból készült, a Claude nem kapja meg.' : ''))); x.open = nyitva.has(String(l.id)); return x; };
  const kartya = (m) => {
    const kesz = m.lepesek.filter((l) => l.allapot === 'kesz').length, g = (n, t, fo) => h('button', { type: 'button', class: fo ? 'fo-gomb' : 'sor-gomb', onclick: () => munkakLap(t, { id: m.id }) }, n);
    return h('article', { class: 'munka ' + m.allapot, 'data-munka': m.id }, h('p', { class: 'munka-all' }, MUNKA_ALL[m.allapot], m.allapot === 'fut' ? `, ${kesz} / ${m.lepesek.length} lépés kész` : ''), h('h3', {}, m.cel), m.uzenet ? h('p', { class: m.allapot === 'hiba' ? 'hibas' : 'halk' }, m.uzenet) : null,
      m.osszegzes && m.lepesek.length > 1 ? h('div', { class: 'eredmeny fo' }, m.osszegzes) : null, m.ellenorzes ? h('div', { class: 'eredmeny ellenor' }, h('b', {}, 'Az ellenőrző megjegyzése'), '\n' + m.ellenorzes) : null,
      m.lepesek.length ? h('ol', { class: 'lepesek' }, m.lepesek.map((l) => h('li', { class: l.allapot }, h('b', {}, l.ki), h('div', {}, h('p', {}, l.feladat), h('p', { class: 'halk apro' }, LEPES_ALL[l.allapot]), l.eredmeny ? szovege(m, l) : null),
        m.allapot === 'terv' && m.lepesek.length > 1 ? h('button', { type: 'button', class: 'sor-gomb', 'aria-label': `Kiveszem: ${l.ki}, ${l.feladat}`, onclick: () => munkakLap('kihagy', { id: m.id, lepes: l.id }) }, 'Kiveszem') : null))) : null,
      h('div', { class: 'gombsor' }, m.allapot === 'terv' ? g('Indulhat', 'indit', true) : null, ['megallt', 'hiba'].includes(m.allapot) ? g(m.allapot === 'hiba' ? 'Újrapróbálom' : 'Folytassátok', 'indit', true) : null, ['fut', 'tervez'].includes(m.allapot) ? g('Megállítom', 'allj') : null,
        kesz ? h('a', { class: 'sor-gomb', href: `/api/munka/${m.id}/jelentes`, download: '' }, 'Jelentés Wordben') : null, ['fut', 'tervez'].includes(m.allapot) ? null : g('Törlés', 'torol')));
  };
  sajat.replaceChildren(resz('Nagyobb feladat a csapatnak', h('form', { class: 'beall', onsubmit: (e) => { e.preventDefault(); if (cel.value.trim()) munkakLap('uj', { szoveg: cel.value, agy: a.agy }); } }, h('label', { for: 'cel' }, 'Mit csináljunk meg?', h('span', { class: 'halk' }, 'Alfréd lépésekre bontja, és kiosztja a szakértőknek. Előbb mindig a tervet látod.')), cel, hiba, h('button', { class: 'fo-gomb' }, 'Készíts tervet'))),
    ...(d.munkak.length ? d.munkak.map(kartya) : [ures('Még nincs feladatkártya.')]));
  if (fokusz) cel.focus(); return true;
}
const szakertoPanel = (d) => { const l = Object.entries(d.szakertok || {}).sort((x, y) => y[1] - x[1]); return resz('Kihez került ma', l.length ? l.map(([k, n]) => sorElem(SZAKERTO[k] || 'Alfréd', `${n} kérés`, null)) : ures('Ma még nem volt kérdés.')); };
const SZAKERTO = { friday: 'Friday', strange: 'Dr. Strange', rose: 'Rose', steve: 'Steve', zeus: 'Zeus', veronica: 'Veronica' }, PELDA = { friday: 'Hogyan osszam be a holnapi napomat?', strange: 'Mit írtam az üveges ajánlatról?', rose: 'Nézz utána, mire figyeljek hőszivattyú választásakor', steve: 'Milyen menüpontok legyenek az új honlapon?', zeus: 'Számold ki, mennyi szigetelés kell 120 négyzetméter falhoz, 20 centi vastagon', veronica: 'Írj rövid posztot egy most átadott házról' };

// --- 06 AI-ügynökök: ki mihez ért, hol dolgozik, mit nem tud még
async function szakertokLap() {
  const d = await tolt('munkak', 'Megnézem…'); if (!d) return;
  const hol = { helyi: 'Csak a gépen dolgozik, mert a saját adataidat látja', claude: 'Alapból a Claude segít neki, kitakarva', auto: 'A gépen dolgozik, nehezebb feladatnál a Claude segít' };
  fejreszek(h('p', {}, 'Alfréd osztja ki a munkát. Név szerint is szólíthatod őket: „Veronica, írj egy posztot…”. Egyikük sem tud törölni, küldeni vagy fájlt módosítani, csak szöveget írnak.'),
    h('div', { class: 'szakertok' }, d.szakertok.map((s) => h('article', { class: 'panel' }, h('h2', {}, s.nev), h('p', { class: 'terulet' }, s.terulet), h('p', { class: 'halk' }, hol[s.agy]), s.korlat ? h('p', { class: 'halk' }, s.korlat) : null,
      h('button', { type: 'button', class: 'sor-gomb', onclick: () => kerd(PELDA[s.kulcs]) }, 'Kipróbálom egy példával')))), h('p', {}, h('a', { href: '#alfred/feladatok' }, 'Nagyobb feladat a csapatnak')));
}

// --- 06 Fejlesztés: közös lista a Claude Code-dal, aki Alfrédot fejleszti
async function fejlesztesLap() {
  const sajat = oldal, d = await tolt('fejlesztes', 'Megnézem…'); if (!d) return;
  const kep = JSON.stringify(d); if (sajat.dataset.kep === kep || (sajat.querySelector('.cedula') && a.engedelyek.length && sajat.dataset.kep)) return;
  const regi = sajat.querySelector('#fejl')?.value || '', fokusz = document.activeElement?.id === 'fejl'; sajat.dataset.kep = kep;
  const mit = h('textarea', { class: 'mezo', id: 'fejl', rows: '3', maxLength: 2000, placeholder: 'Például: a kezdőlapon látszódjon a holnapi első programom is' }), hiba = h('p', { class: 'hibas', role: 'alert' }), dontes = h('div', {}); mit.value = regi;
  const kuldd = async (ut, test, hova = dontes) => {
    hiba.textContent = '';
    try { const v = await api('fejlesztes/' + ut, test); if (!v.jo) { hiba.textContent = v.szoveg; return; } if (v.engedely) { await frissit(true); const e = a.engedelyek.find((x) => x.id === v.engedely); if (e) hova.replaceChildren(cedula(e, () => { hova.replaceChildren(); delete sajat.dataset.kep; fejlesztesLap(); })); return; } if (ut === 'uj') mit.value = ''; await fejlesztesLap(); } catch (e) { hiba.textContent = e.message; }
  };
  const nyitott = d.keresek.filter((k) => !['kesz', 'elvetve'].includes(k.allapot)), kesz = d.keresek.filter((k) => ['kesz', 'elvetve'].includes(k.allapot));
  const sor = (k) => { const hova = h('div', {}); return h('li', {}, h('p', {}, h('b', {}, `${k.id}. `), k.szoveg), h('p', { class: 'halk' }, nagyKezdo(d.allapotok[k.allapot]), k.valasz ? ': ' + k.valasz : ''), h('div', { class: 'gombsor' }, h('button', { type: 'button', class: 'sor-gomb', 'aria-label': (kesz.includes(k) ? 'Újranyitom: ' : 'Lezárom: ') + k.szoveg, onclick: () => kuldd('lezar', { id: k.id, ujra: kesz.includes(k) }) }, kesz.includes(k) ? 'Újranyitom' : 'Lezárom'), h('button', { type: 'button', class: 'sor-gomb', 'aria-label': 'Törlés: ' + k.szoveg, onclick: () => kuldd('torol', { id: k.id }, hova) }, 'Törlés')), hova); };
  const masol = h('button', { type: 'button', class: 'fo-gomb', onclick: async () => {
    const sz = 'Alfréd fejlesztési kérései:\n' + [...nyitott].reverse().map((k) => `${k.id}. ${k.szoveg}`).join('\n') + '\n\nA CLAUDE.md szerint dolgozz rajtuk, és emeld a verziót, hogy Alfréd frissülhessen.';
    try { await navigator.clipboard.writeText(sz); masol.textContent = 'Kimásolva'; setTimeout(() => { masol.textContent = 'Kérések másolása'; }, 2500); } catch { hiba.textContent = 'A másolást a böngésző nem engedte.'; }
  } }, 'Kérések másolása');
  sajat.replaceChildren(h('div', { class: 'ket-oszlop' }, h('div', {}, resz('Mit fejlesszünk Alfrédon?', h('form', { class: 'beall', onsubmit: (e) => { e.preventDefault(); if (mit.value.trim()) kuldd('uj', { szoveg: mit.value }); } }, h('label', { for: 'fejl' }, 'Kérés vagy hiba', h('span', { class: 'halk' }, 'Mondani is lehet: „fejlesztési kérés, …”. Steve gyűjti, a Claude Code dolgozik rajta.')), mit, hiba, h('button', { class: 'fo-gomb' }, 'Felveszem'))),
    resz('Nyitott kérések', nyitott.length ? [h('ul', { class: 'fejl-lista' }, nyitott.map(sor)), masol] : ures('Nincs nyitott kérés.')), kesz.length ? h('details', {}, h('summary', {}, `Lezárt kérések: ${kesz.length}`), h('ul', { class: 'fejl-lista' }, kesz.map(sor))) : null),
  h('div', {}, resz('Telefonról, a felhőben', h('ol', { class: 'lepes-lista' }, ['Másold ki a kéréseket.', 'Nyisd meg a telefonodon a Claude alkalmazást, a Code résznél válaszd az alfred tárolót, és illeszd be.', 'Ha elkészült, Alfréd fél órán belül megtalálja az új változatot, és jóváhagyást kér a telepítéshez.'].map((x) => h('li', {}, x))), h('p', {}, h('a', { href: '#rendszer/frissites' }, 'Frissítés'))),
  resz('A Legion Gón', sorElem('Claude Code', d.claude ? 'telepítve' : 'nincs telepítve', d.claude), sorElem('Fejlesztői mappa', d.mappa ? 'kész' : 'nincs beállítva', d.mappa ? true : null),
    d.mappa ? [h('button', { type: 'button', class: 'fo-gomb', onclick: () => kuldd('indit', {}) }, 'Elindítom a Legion Gón'), dontes, h('p', { class: 'halk' }, 'Utána a Claude alkalmazás Code részében, „Alfréd fejlesztése” néven éred el, a telefonodról is. Ott te engedélyezed, mit módosíthat.')]
      : h('p', {}, 'Egyszer kell beállítani a Legion Gón: indítsd el a letöltött mappában a fejlesztes.cmd fájlt.'), h('p', { class: 'halk' }, 'Itt a Claude Code magától látja a kéréseket, és visszaírja, hol tart. Külön program, saját másolaton dolgozik; Alfréd modelljei nem kapnak jogot a gépedhez.')))));
  if (fokusz) mit.focus();
}
const nagyKezdo = (sz) => sz[0].toUpperCase() + sz.slice(1);
const kerd = (sz) => { lapra('alfred', 'beszelgetes'); bevitel.value = sz; magassag(); bevitel.focus(); }; // egy kérdés a beviteli mezőbe; elküldeni a felhasználó fogja
const KOZOS = { h, api, a, ures, tolt, cedula, frissit, lapra, oraperc, napSzo, kerd, FORRAS, oldal: () => oldal };
const MAGAN = maganLapok(KOZOS), CEG = cegLapok(KOZOS), IRAT = iratLapok(KOZOS), PROJEKT = projektLapok(KOZOS);

// --- az almenük tartalma. Az ELO oldalai öt másodpercenként frissülnek.
const ELO = new Set(['pc', 'teljesitmeny', 'allapotok', 'ai', 'feladatok', 'fejlesztes']);
const TARTALOM = {
  feladatok: munkakLap, ugynokok: szakertokLap, fejlesztes: fejlesztesLap, ...MAGAN, ...CEG, ...IRAT, ...PROJEKT,
  async dontesek() {
    const v = await tolt('admin', 'Megnézem…'); if (!v) return;
    const e = v.naplo.filter((n) => /^engedely/.test(n.esemeny));
    fejreszek(resz('Most rád vár', a.engedelyek.length ? a.engedelyek.map((e) => cedula(e)) : ures('Nincs jóváhagyásra váró művelet.')), resz('Korábbi döntések', e.length ? naploLista(e) : ures('A legutóbbi műveletek között nem volt döntés.')));
  },
  ai() { const d = a.hud; if (d) fejreszek(agyakPanel(d), szakertoPanel(d), rendszerPanel(d.rendszer.filter((s) => ['Helyi modell', 'Claude'].includes(s.nev)), 'Ki tud most dolgozni'), resz('Hogyan dönt Alfréd', h('p', {}, 'Az ismert magyar parancsot szabály intézi el. A többi kérés ahhoz a szakértőhöz kerül, akinek a területe; ha senkié, Alfréd maga válaszol.'), h('p', {}, 'Ami a saját adataidból készül, azt csak a gépen futó modell látja. A többi nehezebb feladat kitakarva mehet a Claude-hoz.'), h('p', {}, h('a', { href: '#auto/ugynokok' }, 'Kik a szakértők?')))); },
  levelek: () => levelekTolt(),
  pc() { if (a.hud) fejreszek(h('div', { class: 'ket-oszlop' }, gepPanel(a.hud), resz('Elérés', sorElem('Legion Go', a.elerheto ? 'elérhető' : 'nem érhető el', a.elerheto), h('p', { class: 'halk' }, 'Alfréd ezen a gépen fut. Kívülről csak a saját Tailscale-hálózatodból érhető el, a nyílt internetről nem.')))); },
  async eszkozok() { const v = await tolt('admin', 'Megnézem…'); if (!v) return; const eh = h('p', { class: 'hibas', role: 'alert' }); fejreszek(resz('Alfrédhoz csatlakozó eszközök', eszkozLista(v, eh, TARTALOM.eszkozok), eh)); },
  fiokok: fiokokLap, felhasznalok: felhasznalokLap, jogok: jogokLap, biztonsag: biztonsagLap,
  folyamatok() {
    const k = a.hud?.kozpont; if (!k) return;
    fejreszek(resz('Ami magától fut', sorElem('Reggeli lap', k.reggeli, null), sorElem('Napzáró', k.napzaro, null), sorElem('Levelek és naptár frissítése', k.gmail || k.icloud ? 'folyamatos' : 'nincs bekötött fiók', !!(k.gmail || k.icloud)), sorElem('Biztonsági mentés', k.mentes ? 'utoljára ' + napSzo(k.mentes) : 'még nem volt', !!k.mentes),
      h('p', { class: 'halk' }, 'Az időpontokat a Beállításokban módosíthatod. ', h('a', { href: '#beallitasok' }, 'Beállítások'))));
  },
  szabalyok() {
    fejreszek(resz('Parancsok, amiket szabály intéz el', h('ul', { class: 'pontok' }, ['„új teendő: …”, „kész a 2”, „töröld a 3-at”', '„bevásárlólista: tej, kenyér”, „költöttem 5400 forintot tankolásra”', '„jegyzet: …”, „keresd meg a jegyzeteimben: …”', '„új ügyfél: …”, „számláim”, „ajánlataim”', '„új projekt: …”, „munkalap, Kovács-ház: 8 óra zsaluzás”, „projektjeim”, „projekthatáridők”', '„keresd meg az irataimban: …”', '„dolgozz rajta: …” vagy „szakértők: …”, „indulhat”, „hogy állnak a szakértők?”', '„fejlesztés: …”, „van frissítés?”, „telepítsd a frissítést”', '„emlékeztess holnap 9-kor: …”', '„mi van ma?”, „reggeli lap”, „napzáró”', '„írd be a naptárba: …”', '„leveleim”, „mentés”, „állapot”'].map((x) => h('li', {}, x))),
      h('button', { class: 'sor-gomb', onclick: () => { lapra('alfred', 'beszelgetes'); kuld('mit tudsz'); } }, 'Teljes lista Alfrédtól')), resz('Saját szabályok', ures('Saját, időzített szabályokat az 5. fejlesztési szakaszban tudsz majd felvenni.')));
  },
  teljesitmeny() { if (a.hud) fejreszek(h('div', { class: 'ket-oszlop' }, gepPanel(a.hud), napSzalag(a.hud))); },
  allapotok() { if (a.hud) fejreszek(rendszerPanel(a.hud.rendszer, 'Állapotok')); },
  frissites: frissitesLap,
  async naplok() { const v = await tolt('admin', 'Megnézem…'); if (v) fejreszek(resz('Az utolsó műveletek', naploLista(v.naplo))); },
  async hibak() {
    const v = await tolt('admin', 'Megnézem…'); if (!v) return;
    const rossz = v.naplo.filter((n) => /hiba|tiltott|felbemaradt|lejart/.test(n.esemeny) || /"jo": ?false/.test(n.reszlet || '')), g = v.sorok.filter((s) => !s.jo);
    fejreszek(resz('Most hibás', g.length ? g.map((s) => sorElem(s.nev, s.szoveg, false)) : ures('Minden rendben.')), resz('Hibák a naplóban', rossz.length ? naploLista(rossz) : ures('Az utolsó negyven művelet között nem volt hiba.')));
  },
};

document.addEventListener('visibilitychange', () => { if (!document.hidden && kezdo) { frissit(true); hudTolt(); if (a.lap === 'kezdolap') kezdo.ebred(); } });
if ('serviceWorker' in navigator && isSecureContext) navigator.serviceWorker.register('/sw.js').catch(() => {});
indul();
