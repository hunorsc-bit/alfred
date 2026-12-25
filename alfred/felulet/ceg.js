// 01 Céges központ: ügyfelek, ajánlatok, számlák, vállalkozás. Az adat a gépen marad. Alfréd számlát nem állít ki, és nem utal.
import { keszlet } from './keszlet.js';

export function cegLapok(kozos) {
  const { h, api, a, ures, tolt, oldal, lapra, kerd } = kozos;
  const { datum, kiir, ft, ikon, pipa, mezo, valaszto, cimsor, panel, ment, kirak, ablak, urlap, torol, hibat } = keszlet(kozos, 'ceg', () => LAP[a.al]());
  let ugyfel = 0, szo = '', tipus = '', ajanlat = null, jelez = '';                    // nyitott ügyfél; szűrő; szerkesztett ajánlat (null: a lista látszik)
  const ceg = (mit, test, urit) => ment('ceg/' + mit, test, urit), nyit = (nev) => tolt('ceg/' + nev, 'Összeszedem…');
  const rovid = (n) => kiir(n, datum(n).getFullYear() === new Date().getFullYear() ? { month: 'short', day: 'numeric' } : { year: 'numeric', month: 'short', day: 'numeric' });
  const penz = (x, nem = 'HUF') => nem === 'HUF' ? ft(x) : ft(x).replace(/Ft$/, nem === 'EUR' ? '€' : '$');
  const plusz = (cimke, onclick) => ikon('plusz', cimke, onclick), gomb = (n, onclick, fo) => h('button', { type: 'button', class: fo ? 'fo-gomb' : 'sor-gomb', onclick }, n);
  const lista = (l) => h('ul', { class: 'm-lista' }, l), hajt = (s) => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  const szamok = (fo, ...t) => h('div', { class: 'm-szamok c-szamok' }, h('div', { class: 'fo' }, h('b', {}, fo[1]), h('span', {}, fo[0])), t.filter(Boolean).map(([c, e, rossz]) => h('div', {}, h('span', {}, c), h('b', { class: rossz ? 'hibas' : '' }, e))));

  // --- Ügyfelek
  const UGYFEL = (d) => [['cim', 'Név vagy cégnév', 'szoveg'], ['tipus', 'Mi a kapcsolat?', d.tipusok], ['kapcsolat', 'Kapcsolattartó', 'szoveg'], ['telefon', 'Telefon', 'szoveg', { type: 'tel' }], ['email', 'E-mail', 'szoveg', { type: 'email' }], ['hely', 'Cím', 'szoveg'], ['adoszam', 'Adószám', 'szoveg'], ['jegyzet', 'Jegyzet', 'hosszu', { rows: '4' }]];
  async function ugyfelek() {
    const d = await nyit('ugyfelek'); if (!d) return;
    const u = d.ugyfelek.find((x) => x.id === ugyfel), uj = () => urlap('Új ügyfél', UGYFEL(d), { tipus: tipus || 'Érdeklődő' }, async (v) => { const x = await ceg('uj', { ...v, fajta: 'ugyfel' }); if (x) { ugyfel = +x.szoveg; await ugyfelek(); } return x; });
    const keres = mezo('ugyfelszo', { type: 'search', placeholder: 'Név, telefon vagy hely', 'aria-label': 'Ügyfél keresése', value: szo, oninput: () => { szo = keres.value; rajzol(); } }), hely = h('div', {});
    const rajzol = () => {
      const w = hajt(szo).split(/\s+/).filter(Boolean), l = d.ugyfelek.filter((x) => (!tipus || x.tipus === tipus) && w.every((y) => hajt(Object.values(x).filter((z) => typeof z === 'string').join(' ')).includes(y)));
      hely.replaceChildren(l.length ? h('ul', { class: 'c-nevek' }, l.map((x) => h('li', {}, h('button', { type: 'button', 'aria-current': x === u ? 'true' : null, onclick: () => { ugyfel = x.id; ugyfelek().then(() => { if (innerWidth < 900) oldal().parentElement.scrollTo({ top: 0 }); }); } }, h('b', {}, x.cim), h('span', { class: 'halk apro' }, [x.tipus, x.utolso ? 'utoljára ' + rovid(x.utolso) : ''].filter(Boolean).join(', ')))))) : ures(d.ugyfelek.length ? 'Erre senki nem illik.' : 'Még nincs ügyfeled. Alfrédnak is mondhatod: „új ügyfél: Kovács Péter, 06 30 123 4567”.'));
    };
    rajzol();
    const bal = panel(cimsor('Ügyfelek', h('span', { class: 'halk' }, d.ugyfelek.length ? String(d.ugyfelek.length) : ''), plusz('Új ügyfél', uj)), d.ugyfelek.length > 5 ? keres : null,
      d.ugyfelek.length > 5 ? h('div', { class: 'm-valaszto', role: 'group', 'aria-label': 'Szűrés' }, ['', ...d.tipusok].filter((t) => !t || d.ugyfelek.some((x) => x.tipus === t)).map((t) => h('button', { type: 'button', 'aria-pressed': String(tipus === t), onclick: () => { tipus = t; ugyfelek(); } }, t || 'Mind'))) : null, hely);
    kirak(d, h('div', { class: 'c-ugyfelek' + (u ? ' nyitva' : '') }, bal, u ? ugyfelLap(d, u) : h('div', { class: 'c-ures' }, ures(d.ugyfelek.length ? 'Válassz valakit a listából.' : ''))));
  }
  function ugyfelLap(d, u) {
    const mi = mezo('bejegyzes', { placeholder: 'Mi történt? Például: visszahívott, jövő héten dönt', 'aria-label': 'Új bejegyzés', maxLength: 1000 });
    const adat = (nev, ertek, link) => ertek ? h('div', {}, h('dt', {}, nev), h('dd', {}, link ? h('a', { href: link }, ertek) : ertek)) : null;
    return h('div', { class: 'c-lap' }, panel(null, h('button', { type: 'button', class: 'vissza c-vissza', onclick: () => { ugyfel = 0; ugyfelek(); } }, 'Ügyfelek'),
      h('header', { class: 'm-cimsor' }, h('h2', { class: 'c-nev' }, u.cim), ikon('tobb', 'Szerkesztés: ' + u.cim, () => urlap('Ügyfél', UGYFEL(d), u, (v) => ceg('modosit', { ...v, id: u.id }), ['ceg/torol', { id: u.id }]))), h('p', { class: 'halk' }, u.tipus),
      h('dl', { class: 'c-adatok' }, adat('Kapcsolattartó', u.kapcsolat), adat('Telefon', u.telefon, 'tel:' + u.telefon.replace(/[^\d+]/g, '')), adat('E-mail', u.email, 'mailto:' + u.email), adat('Cím', u.hely), adat('Adószám', u.adoszam)), u.jegyzet ? h('p', { class: 'c-jegyzet' }, u.jegyzet) : null,
      h('div', { class: 'gombsor' }, gomb('Új ajánlat', () => { ajanlat = { ugyfel: u.cim }; lapra('ceg', 'ajanlatok'); }, true))),
    panel(cimsor('Napló'), h('form', { class: 'uj', onsubmit: (e) => { e.preventDefault(); if (mi.value.trim()) ceg('uj', { fajta: 'bejegyzes', szulo: u.id, cim: mi.value }, ['bejegyzes']); } }, mi, h('button', { class: 'fo-gomb' }, 'Beírom')),
      u.bejegyzesek.length ? h('ul', { class: 'c-naplo' }, u.bejegyzesek.map((b) => h('li', {}, h('b', {}, rovid(b.nap)), h('p', {}, b.cim), ikon('tobb', 'Szerkesztés: ' + b.cim, () => urlap('Bejegyzés', [['cim', 'Mi történt?', 'hosszu'], ['nap', 'Mikor', 'nap']], b, (v) => ceg('modosit', { ...v, id: b.id }), ['ceg/torol', { id: b.id }]))))) : ures('Hívások, megbeszélések, ígéretek: amire emlékezni kell vele kapcsolatban.')),
    u.ajanlatok.length ? panel(cimsor('Ajánlatai'), lista(u.ajanlatok.map((x) => h('li', {}, h('div', {}, h('p', {}, h('button', { type: 'button', class: 'c-link', onclick: () => { ajanlat = { id: x.id }; lapra('ceg', 'ajanlatok'); } }, x.cim)), h('p', { class: 'halk apro' }, `${x.szam}, ${x.allapot.toLowerCase()}`)), h('b', { class: 'osszeg' }, ft(x.osszeg)))))) : null,
    u.szamlak.length ? panel(cimsor('Számlái'), lista(u.szamlak.map((x) => h('li', {}, h('div', {}, h('p', {}, x.szam || 'szám nélkül'), h('p', { class: 'apro ' + (x.lejart ? 'hibas' : 'halk') }, [x.irany.toLowerCase(), x.fizetve ? 'kifizetve ' + rovid(x.fizetve) : x.hatarido ? 'határidő: ' + rovid(x.hatarido) + (x.lejart ? ', lejárt' : '') : ''].filter(Boolean).join(', '))), h('b', { class: 'osszeg' }, penz(x.brutto, x.penznem)))))) : null);
  }

  // --- Ajánlatok
  async function ajanlatok() {
    const d = await nyit('ajanlatok'); if (!d) return;
    if (ajanlat) { const t = ajanlat.id ? d.ajanlatok.find((x) => x.id === ajanlat.id) : { cim: '', allapot: 'Készül', nap: d.ma, bevezeto: '', sorok: [], ...d.alap, ...ajanlat }; if (t) { szerkeszto(d, t); return; } ajanlat = null; }
    const nyitja = (t) => { ajanlat = t; ajanlatok(); oldal().parentElement.scrollTo({ top: 0 }); };
    const mikor = (x) => x.allapot === 'Elküldve' ? `${x.var ? x.var + ' napja' : 'ma'} ment ki` + (x.lejart ? ', az érvényessége lejárt' : '') : `${x.allapot.toLowerCase()}, ${rovid(x.nap)}`;
    const sor = (x) => h('li', {}, h('button', { type: 'button', class: 'c-sor', onclick: () => nyitja({ id: x.id }) }, h('b', {}, x.ugyfel || 'Ügyfél nélkül'), h('span', {}, x.cim), h('span', { class: 'halk apro' }, `${x.szam}, ${mikor(x)}`)), x.osszeg ? h('b', { class: 'osszeg' }, ft(x.osszeg)) : null);
    const resz = (cim, l, sz) => l.length || sz ? panel(cimsor(cim, h('span', { class: 'halk' }, l.length ? String(l.length) : '')), l.length ? lista(l.map(sor)) : ures(sz)) : null, all = (...x) => d.ajanlatok.filter((y) => x.includes(y.allapot));
    const utana = all('Elküldve').filter((x) => x.utana), lezart = all('Elfogadva', 'Elutasítva');
    kirak(d, h('div', { class: 'c-fej' }, gomb('Új ajánlat', () => nyitja({}), true), gomb('Ajánlatkérés érkezett', () => urlap('Ajánlatkérés', [['ugyfel', 'Ki kéri?', 'szoveg', { list: 'ugyfelnevek' }], ['cim', 'Mit szeretne?', 'szoveg'], ['bevezeto', 'Részletek', 'hosszu']], {}, (v) => ceg('uj', { ...v, fajta: 'ajanlat', allapot: 'Kérés érkezett', ervenyes: '' })))),
      h('datalist', { id: 'ugyfelnevek' }, d.ugyfelek.map((n) => h('option', { value: n }))),
      d.ajanlatok.length ? panel(null, szamok([d.var.db ? `vár válaszra, ${d.var.db} ajánlat` : 'nincs válaszra váró ajánlat', ft(d.var.osszeg)], d.var.utana ? ['Rákérdezni', `${d.var.utana} db`] : null, d.nyert.dontott ? ['Idén elfogadták', `${d.nyert.db} / ${d.nyert.dontott}`] : null, d.nyert.db ? ['Összege', ft(d.nyert.osszeg)] : null)) : null,
      h('div', { class: 'm-ket' }, h('div', {}, resz('Ideje rákérdezni', utana), resz('Válaszra vár', all('Elküldve').filter((x) => !x.utana), 'Amit elküldtél, és még nem döntöttek róla.')), h('div', {}, resz('Dolgod van vele', all('Kérés érkezett', 'Készül'), 'Beérkezett kérések és félkész ajánlatok.'),
        lezart.length ? h('details', { class: 'panel' }, h('summary', {}, `Lezárt ajánlatok: ${lezart.length}`), lista(lezart.map(sor))) : null)), d.sajat ? null : h('p', { class: 'halk' }, 'Az ajánlat fejlécéhez add meg a céged adatait. ', h('a', { href: '#ceg/vallalkozas' }, 'Vállalkozás')));
  }
  const szamma = (s) => { const x = String(s).replace(/\s/g, ''); return +(/^-?\d{1,3}(\.\d{3})+(,\d+)?$/.test(x) ? x.replaceAll('.', '') : x).replace(',', '.') || 0; };
  function szerkeszto(d, t) {
    const kezd = (kulcs, tul = {}) => { const e = tul.rows ? h('textarea', { class: 'mezo', ...tul }) : h('input', { class: 'mezo', ...tul }); e.value = t[kulcs] ?? ''; return e; }, M = { ugyfel: kezd('ugyfel', { list: 'ugyfelnevek', maxLength: 120 }), cim: kezd('cim', { maxLength: 200, required: true, placeholder: 'Például: 86 m²-es ház, szerkezetkész' }), szam: kezd('szam', { maxLength: 30 }), nap: kezd('nap', { type: 'date' }), ervenyes: kezd('ervenyes', { type: 'date' }), bevezeto: kezd('bevezeto', { rows: '3', maxLength: 3000 }), zaro: kezd('zaro', { rows: '4', maxLength: 3000 }) };
    const tetelek = h('ol', { class: 'c-tetelek' }), vegosszeg = h('div', { class: 'c-vege' }), sz = (x) => String(x ?? '').replace('.', ',');
    const olvas = () => [...tetelek.children].map((l) => { const e = (k) => l.querySelector(`[data-k=${k}]`).value; return { nev: e('nev'), menny: szamma(e('menny')), egyseg: e('egyseg'), ar: szamma(e('ar')), afa: +e('afa') }; });
    const szamol = () => {
      const kulcs = {}; let netto = 0;
      olvas().forEach((x, i) => { const o = Math.floor(x.menny * x.ar + .5); netto += o; kulcs[x.afa] = (kulcs[x.afa] || 0) + o; tetelek.children[i].querySelector('.osszeg').textContent = ft(o); });
      const afak = Object.entries(kulcs).filter(([k]) => +k).sort((x, y) => y[0] - x[0]).map(([k, v]) => [k, Math.floor(v * k / 100 + .5)]), ossz = netto + afak.reduce((x, [, v]) => x + v, 0);
      vegosszeg.replaceChildren(h('p', {}, h('span', {}, 'Nettó'), h('b', {}, ft(netto))), ...afak.map(([k, v]) => h('p', {}, h('span', {}, `Áfa ${k}%`), h('b', {}, ft(v)))), h('p', { class: 'fo' }, h('span', {}, 'Bruttó'), h('b', {}, ft(ossz))));
    };
    const ujSor = (x = { nev: '', menny: 1, egyseg: 'db', ar: '', afa: 27 }) => {
      const be = (k, tul) => { const e = h('input', { class: 'mezo', 'data-k': k, oninput: szamol, ...tul }); e.value = k === 'menny' || k === 'ar' ? sz(x[k]) : x[k]; return e; };
      const afa = h('select', { class: 'mezo', 'data-k': 'afa', onchange: szamol, 'aria-label': 'Áfa' }, d.afak.map((k) => h('option', { value: String(k) }, k + '%'))); afa.value = String(x.afa);
      const l = h('li', {}, be('nev', { placeholder: 'Megnevezés', 'aria-label': 'Megnevezés', maxLength: 300 }), be('menny', { inputmode: 'decimal', 'aria-label': 'Mennyiség' }), be('egyseg', { list: 'egysegek', 'aria-label': 'Egység', maxLength: 12 }), be('ar', { inputmode: 'decimal', placeholder: 'Egységár', 'aria-label': 'Nettó egységár, forint' }), afa, h('b', { class: 'osszeg' }), ikon('zar', 'Tétel törlése', () => { l.remove(); szamol(); }));
      tetelek.append(l); return l;
    };
    (t.sorok.length ? t.sorok : [undefined]).forEach((x) => ujSor(x));
    const adat = () => ({ ugyfel: M.ugyfel.value, cim: M.cim.value, szam: M.szam.value, nap: M.nap.value || d.ma, ervenyes: M.ervenyes.value, bevezeto: M.bevezeto.value, zaro: M.zaro.value, sorok: olvas() });
    const kep = () => JSON.stringify(adat()), jel = h('p', { class: 'halk', role: 'status' }, jelez), menti = async (tobbi = {}) => {
      if (!M.cim.value.trim()) { hibat('Írd be, mire szól az ajánlat.'); M.cim.focus(); return false; }
      jelez = 'Elmentve.'; setTimeout(() => { jelez = ''; }, 1500);
      const v = t.id ? await ment('ceg/modosit', { id: t.id, ...adat(), ...tobbi }) : await api('ceg/uj', { fajta: 'ajanlat', allapot: t.allapot, ...adat(), ...tobbi }).catch((e) => ({ szoveg: e.message }));
      if (!t.id && v && !v.jo) { hibat(v.szoveg); return false; }
      if (!v) return false;
      if (!t.id) { ajanlat = { id: +v.szoveg }; await ajanlatok(); }
      return true;
    };
    const mentett = kep();
    const vissza = async () => { if (kep() !== mentett && (t.id || M.cim.value.trim()) && !(await menti())) return; ajanlat = null; await ajanlatok(); };
    const letolt = h('a', { class: 'sor-gomb', href: `/api/ceg/${t.id}/fajl`, download: '', onclick: async (e) => { if (kep() === mentett) return; e.preventDefault(); if (await menti()) location.href = `/api/ceg/${t.id}/fajl`; } }, 'Letöltés Wordben');
    kirak({ kuka: [] }, h('datalist', { id: 'ugyfelnevek' }, d.ugyfelek.map((n) => h('option', { value: n }))), h('datalist', { id: 'egysegek' }, d.egysegek.map((n) => h('option', { value: n }))),
      h('form', { class: 'c-szerk', onsubmit: (e) => { e.preventDefault(); menti(); } }, h('button', { type: 'button', class: 'vissza c-vissza mindig', onclick: vissza }, 'Ajánlatok'),
        h('div', { class: 'm-cimsor' }, h('h2', {}, t.id ? t.szam : 'Új ajánlat'), t.kuldve ? h('span', { class: 'halk' }, `kiment: ${rovid(t.kuldve)}`) : null),
        t.id ? h('div', { class: 'm-valaszto', role: 'group', 'aria-label': 'Hol tart' }, d.allapotok.filter((x) => x !== 'Kérés érkezett' || t.allapot === x).map((x) => h('button', { type: 'button', 'aria-pressed': String(t.allapot === x), onclick: () => { if (t.allapot !== x) menti({ allapot: x }); } }, x))) : null,
        h('div', { class: 'panel beall c-alap' }, h('label', {}, 'Kinek', M.ugyfel), h('label', {}, 'Mire szól', M.cim), h('label', {}, 'Szám', M.szam), h('label', {}, 'Kelte', M.nap), h('label', {}, 'Érvényes', M.ervenyes)),
        panel(cimsor('Tételek'), h('div', { class: 'c-tetelfej', 'aria-hidden': 'true' }, ['Megnevezés', 'Mennyiség', 'Egység', 'Nettó egységár', 'Áfa', 'Nettó'].map((x) => h('span', {}, x))), tetelek, gomb('Új tétel', () => ujSor().querySelector('input').focus()), vegosszeg),
        h('div', { class: 'panel beall' }, h('label', {}, 'Bevezető', M.bevezeto), h('label', {}, 'Feltételek', h('span', { class: 'halk apro' }, 'Fizetés, határidő, mit nem tartalmaz. Az alapszöveget a Vállalkozás résznél adhatod meg.'), M.zaro)),
        h('div', { class: 'gombsor' }, h('button', { class: 'fo-gomb' }, 'Mentés'), t.id ? [letolt, gomb('Másolat', async () => { const v = await api('ceg/masol', { id: t.id }); if (v.jo) { ajanlat = { id: +v.szoveg }; await ajanlatok(); } }),
          t.allapot === 'Elküldve' ? gomb('Teendő: rákérdezni', async () => { const v = await api('teendo', { muvelet: 'uj', szoveg: `Rákérdezni: ${t.ugyfel || t.cim}, ${t.szam}`, nap: d.ma, fontos: 2 }); jel.textContent = v.jo ? 'Felvettem a mai teendők közé.' : v.szoveg; }) : null,
          gomb('Törlés', () => { const w = ablak('Ajánlat törlése', h('p', { class: 'hibas' })); torol(w, 'ceg/torol', { id: t.id }); })] : null), jel));
    szamol();
  }

  // --- Számlák
  const SZAMLA = (d, g = {}) => [['irany', 'Milyen számla?', ['Bejövő', 'Kimenő']], ['cim', 'Partner', 'szoveg', { list: 'partnerek', gond: g.partner }], ['szam', 'Számlaszám', 'szoveg', { gond: g.szam }], ['nap', 'Kelte', 'nap', { gond: g.kelt }], ['teljesites', 'Teljesítés', 'nap', { gond: g.teljesites }], ['hatarido', 'Fizetési határidő', 'nap', { gond: g.hatarido }],
    ['netto', 'Nettó', 'szam', { inputmode: 'decimal', gond: g.netto }], ['afa', 'Áfa', 'szam', { inputmode: 'decimal', gond: g.afa }], ['brutto', 'Fizetendő (bruttó)', 'szam', { inputmode: 'decimal', gond: g.brutto }], ['penznem', 'Pénznem', ['HUF', 'EUR', 'USD']], ['adoszam', 'A partner adószáma', 'szoveg', { gond: g.adoszam }], ['bankszamla', 'Bankszámlaszám', 'szoveg', { gond: g.bankszamla }], ['jegyzet', 'Jegyzet', 'hosszu', { rows: '2' }]];
  const vesszo = (x) => x ? String(x).replace('.', ',') : '';
  async function szamlak() {
    const d = await nyit('szamlak'); if (!d) return;
    const uzen = h('p', { role: 'status', class: 'halk' }), fajl = h('input', { type: 'file', class: 'rejtett', id: 'szamlafajl', accept: 'image/jpeg,image/png,.pdf,.docx,.xlsx', onchange: () => { if (fajl.files[0]) beolvas(d, fajl.files[0], uzen); } });
    const szerk = (s) => urlap('Számla', SZAMLA(d), { ...s, netto: vesszo(s.netto), afa: vesszo(s.afa), brutto: vesszo(s.brutto) }, (v) => ceg('modosit', { ...v, id: s.id }), ['ceg/torol', { id: s.id }], { elore: s.irat ? h('p', {}, h('a', { href: `/api/irat/${s.irat}/fajl`, download: '' }, 'Az eredeti megnyitása')) : null });
    const hat = (s) => s.fizetve ? 'kifizetve ' + rovid(s.fizetve) : s.hatra === null ? 'nincs határideje' : s.hatra < 0 ? `${-s.hatra} napja lejárt` : s.hatra === 0 ? 'ma esedékes' : s.hatra === 1 ? 'holnap esedékes' : `${rovid(s.hatarido)}, ${s.hatra} nap múlva`;
    const sor = (s) => h('li', { class: s.fizetve ? 'megvan' : '' }, pipa(s.fizetve, (s.fizetve ? 'Mégsem fizették ki: ' : 'Kifizetve: ') + s.cim + ' ' + s.szam, () => ceg('fizetve', { id: s.id })), h('div', {}, h('p', {}, s.cim), h('p', { class: 'apro ' + (s.lejart ? 'hibas' : 'halk') }, hat(s)), s.szam ? h('p', { class: 'halk apro' }, s.szam) : null), h('b', { class: 'osszeg' }, penz(s.brutto, s.penznem)), ikon('tobb', 'Szerkesztés: ' + s.cim, () => szerk(s)));
    const db = d.bejovo.length + d.kimeno.length;
    kirak(d, h('datalist', { id: 'partnerek' }, d.partnerek.map((n) => h('option', { value: n }))), h('div', { class: 'c-fej' }, fajl, h('label', { for: 'szamlafajl', class: 'fo-gomb' }, 'Számla beolvasása'), gomb('Kézzel írom be', () => urlap('Új számla', SZAMLA(d), { irany: 'Bejövő', nap: d.ma, penznem: 'HUF' }, (v) => ceg('uj', { ...v, fajta: 'szamla' })))), uzen,
      db || d.fizetve_db ? panel(null, szamok(['kifizetendő', d.osszeg.bejovo], d.bejovo.some((s) => s.lejart) ? ['Ebből lejárt', d.osszeg.lejart, true] : null, ['Neked tartoznak', d.osszeg.kimeno], d.kimeno.some((s) => s.lejart) ? ['Ebből késik', d.osszeg.keses, true] : null)) : h('p', { class: 'halk' }, 'Fotózd le a számlát, vagy válassz PDF-et. Kiolvasom az adatait, a bizonytalanokat megjelölöm, és te rögzíted.'),
      h('div', { class: 'm-ket' }, panel(cimsor('Kifizetendő', h('span', { class: 'halk' }, d.bejovo.length ? String(d.bejovo.length) : '')), d.bejovo.length ? lista(d.bejovo.map(sor)) : ures('Nincs kifizetetlen bejövő számla.')),
        h('div', {}, panel(cimsor('Amit neked fizetnek', h('span', { class: 'halk' }, d.kimeno.length ? String(d.kimeno.length) : '')), d.kimeno.length ? lista(d.kimeno.map(sor)) : ures('A kiállított számláidat is felveheted, hogy lásd, ki késik.')), d.fizetve.length ? h('details', { class: 'panel' }, h('summary', {}, `Kifizetett számlák: ${d.fizetve_db}`), lista(d.fizetve.map(sor))) : null)),
      h('p', { class: 'halk apro' }, 'A pipa csak a nyilvántartást írja: Alfréd nem utal és nem állít ki számlát.'));
  }
  async function beolvas(d, f, uzen) {
    if (f.size > 25e6) { uzen.textContent = 'Ez a fájl túl nagy, legfeljebb 25 MB lehet.'; return; }
    uzen.textContent = 'Olvasom… Fényképnél ez fél perc is lehet.';
    let v; try { v = await api('ceg/szamlabe', { fajl: f }); } catch (e) { uzen.textContent = e.message; return; }
    uzen.textContent = '';
    const eredeti = h('a', { href: `/api/irat/${v.id}/fajl`, download: '' }, 'Az eredeti megnyitása'), kepe = /\.(jpe?g|png)$/i.test(v.nev) ? h('img', { class: 'c-kep', src: `/api/irat/${v.id}/fajl`, alt: 'A lefotózott számla' }) : null;
    if (!v.olvashato) { urlap('Új számla', SZAMLA(d), { irany: 'Bejövő', nap: d.ma, penznem: 'HUF' }, (x) => ceg('uj', { ...x, fajta: 'szamla', fajl: v.nev }), null, { elore: h('div', { class: 'c-olvasat' }, h('p', { class: 'hibas' }, v.gond || 'Ebből nem tudtam szöveget kiolvasni.'), h('p', {}, 'A fájlt elmentettem, az adatokat kérlek írd be. ', eredeti), kepe), gombnev: 'Rögzítem' }); return; }
    const m = v.mezok, b = v.bizonytalan, nezd = ['partner', 'szam', 'kelt', 'teljesites', 'hatarido', 'netto', 'afa', 'brutto', 'adoszam', 'bankszamla'].filter((k) => b[k]).length;
    urlap('Beolvasott számla', SZAMLA(d, b), { irany: v.kimeno ? 'Kimenő' : 'Bejövő', cim: m.partner, szam: m.szam, nap: m.kelt || d.ma, teljesites: m.teljesites, hatarido: m.hatarido, netto: vesszo(m.netto), afa: vesszo(m.afa), brutto: vesszo(m.brutto), penznem: m.penznem, adoszam: m.adoszam, bankszamla: m.bankszamla },
      (x) => ceg('uj', { ...x, fajta: 'szamla', fajl: v.nev }), null, { elore: h('div', { class: 'c-olvasat' }, h('p', {}, h('b', {}, v.kep ? `Képről olvastam. ${nezd} adatot vess össze a képpel.` : nezd ? `${nezd} adatot nézz meg, mielőtt rögzíted.` : 'Minden adat egyértelmű volt. Azért fusd át.')), [v.gond, ...v.gondok].filter(Boolean).map((x) => h('p', { class: 'hibas' }, x)), h('p', {}, eredeti), kepe), gombnev: 'Rögzítem' });
  }

  // --- Vállalkozás: cégadatok, szerződések, marketing
  async function vallalkozas() {
    const d = await nyit('vallalkozas'); if (!d) return;
    const m = {}, be = (k, felirat, t = {}) => { m[k] = t.rows ? h('textarea', { class: 'mezo', ...t }) : h('input', { class: 'mezo', ...t }); m[k].value = d.ceg[k]; return h('label', {}, felirat, m[k]); }, uzen = h('p', { role: 'status', class: 'halk' });
    const SZ = [['cim', 'Mi az?', 'szoveg', { placeholder: 'Telephely bérlete' }], ['partner', 'Kivel', 'szoveg'], ['hatarido', 'Lejár vagy felmondható', 'nap'], ['jegyzet', 'Jegyzet', 'hosszu']], MA = [['cim', 'Miről szól?', 'szoveg'], ['csatorna', 'Hol jelenik meg?', 'szoveg', { list: 'csatornak' }], ['allapot', 'Hol tart?', d.allapotok], ['mikor', 'Mikor jelenjen meg', 'nap'], ['szoveg', 'Szöveg', 'hosszu', { rows: '7' }]];
    const lejar = (s) => s.hatra === null ? '' : `${rovid(s.hatarido)}, ${s.hatra < 0 ? `${-s.hatra} napja lejárt` : s.hatra === 0 ? 'ma' : `${s.hatra} nap múlva`}`;
    kirak(d, h('datalist', { id: 'csatornak' }, ['Facebook', 'Instagram', 'Weboldal', 'Hírlevél', 'Google', 'Szórólap'].map((x) => h('option', { value: x }))), h('div', { class: 'm-ket' },
      h('div', {}, panel(cimsor('Szerződések és határidők', plusz('Új szerződés', () => urlap('Új szerződés', SZ, {}, (v) => ceg('uj', { ...v, fajta: 'szerzodes' })))), d.szerzodesek.length ? lista(d.szerzodesek.map((s) => h('li', {}, h('div', {}, h('p', {}, s.cim), h('p', { class: 'apro ' + (s.hatra !== null && s.hatra < 0 ? 'hibas' : 'halk') }, [s.partner, lejar(s)].filter(Boolean).join(', ')), s.jegyzet ? h('p', { class: 'halk apro' }, s.jegyzet) : null), ikon('tobb', 'Szerkesztés: ' + s.cim, () => urlap('Szerződés', SZ, s, (v) => ceg('modosit', { ...v, id: s.id }), ['ceg/torol', { id: s.id }]))))) : ures('Bérlet, biztosítás, alvállalkozói szerződés. Két héttel a lejárat előtt a reggeli lapon is szólok.')),
        panel(cimsor('Marketing', plusz('Új megjelenés', () => urlap('Új megjelenés', MA, { allapot: 'Ötlet' }, (v) => ceg('uj', { ...v, fajta: 'marketing' })))), d.marketing.length ? lista(d.marketing.map((t) => h('li', { class: t.allapot === 'Közzétéve' ? 'megvan' : '' }, h('div', {}, h('p', {}, t.cim), h('p', { class: 'halk apro' }, [t.allapot.toLowerCase(), t.csatorna, t.mikor ? rovid(t.mikor) : ''].filter(Boolean).join(', ')), t.szoveg ? null : h('button', { type: 'button', class: 'sor-gomb', onclick: () => kerd(`Veronica, írj rövid szöveget ehhez: ${t.cim}` + (t.csatorna ? `. Ide kerül: ${t.csatorna}` : '')) }, 'Veronica írja meg')), ikon('tobb', 'Szerkesztés: ' + t.cim, () => urlap('Megjelenés', MA, t, (v) => ceg('modosit', { ...v, id: t.id }), ['ceg/torol', { id: t.id }]))))) : ures('Posztok, hirdetések, hírlevelek ötlettől a megjelenésig. Közzétenni innen még nem tudok.'))),
      panel(cimsor('A cég adatai'), h('form', { class: 'beall', onsubmit: async (e) => { e.preventDefault(); const v = await ment('ceg/adatok', Object.fromEntries(Object.entries(m).map(([k, x]) => [k, x.value]))); if (v) { const u = oldal().querySelector('.c-mentve'); if (u) u.textContent = 'Elmentve.'; } } }, be('nev', 'Cégnév', { maxLength: 120 }), be('hely', 'Székhely', { maxLength: 200 }), h('div', { class: 'ketto-mezo' }, be('adoszam', 'Adószám', { maxLength: 20 }), be('cegjegyzek', 'Cégjegyzékszám', { maxLength: 30 })), h('div', { class: 'ketto-mezo' }, be('telefon', 'Telefon', { type: 'tel', maxLength: 40 }), be('email', 'E-mail', { type: 'email', maxLength: 120 })), be('web', 'Weboldal', { maxLength: 120 }), be('bankszamla', 'Bankszámlaszám', { maxLength: 40 }), be('zaro', 'Az ajánlatok alapfeltételei', { rows: '5', maxLength: 3000, placeholder: 'Az ár a kelte szerinti anyagárakkal érvényes. Fizetés: 40% előleg, a többi készültség szerint.' }),
        h('button', { class: 'fo-gomb' }, 'Mentés'), h('p', { role: 'status', class: 'halk c-mentve' }), h('p', { class: 'halk apro' }, 'Az ajánlat fejlécébe kerül, és ebből tudom, hogy egy számla neked szól-e. Nem megy ki a gépről.')))));
  }

  const LAP = { ugyfelek, ajanlatok, szamlak, vallalkozas };
  return LAP;
}
