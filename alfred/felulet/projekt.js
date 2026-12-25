// 07 Projektközpont és 05 Tervezőműhely: projektek (építkezés, felújítás, weboldal), munkalapok, határidők, rajzok és dokumentáció projektenként.
// Az adat a gépen marad; az órákat és a határidőket a gép számolja. Külső szöveg csak textContent-tel (h()).
import { keszlet } from './keszlet.js';

export function projektLapok(kozos) {
  const { h, api, a, ures, tolt, oldal, lapra } = kozos;
  const { datum, kiir, ikon, pipa, mezo, valaszto, cimsor, panel, ment, kirak, urlap } = keszlet(kozos, 'projekt', () => LAP[a.al]());
  let nyitott = 0, szuro = 0;                                                       // nyitott projekt; a munkalapok, rajzok szűrője
  const pr = (mit, test, urit) => ment('projekt/' + mit, test, urit), nyit = (nev) => tolt('projekt/' + nev, 'Összeszedem…');
  const rovid = (n) => n ? kiir(n, datum(n).getFullYear() === new Date().getFullYear() ? { month: 'short', day: 'numeric' } : { year: 'numeric', month: 'short', day: 'numeric' }) : '';
  const ora = (x) => String(x).replace('.', ',') + ' óra';
  const plusz = (cimke, onclick) => ikon('plusz', cimke, onclick), gomb = (n, onclick, fo) => h('button', { type: 'button', class: fo ? 'fo-gomb' : 'sor-gomb', onclick }, n);
  const lista = (l) => h('ul', { class: 'm-lista' }, l);
  const hatra = (n) => n === null || n === undefined ? '' : n < 0 ? `${-n} napja lejárt` : n === 0 ? 'ma' : n === 1 ? 'holnap' : `${n} nap múlva`;
  const projektValaszto = (d) => d.projektek.map((p) => p.cim);
  const pid = (d, cim) => d.projektek.find((p) => p.cim === cim)?.id || 0;
  const szamok = (...t) => h('div', { class: 'm-szamok c-szamok' }, t.filter(Boolean).map(([c, e, rossz], i) => h('div', { class: i ? '' : 'fo' }, i ? [h('span', {}, c), h('b', { class: rossz ? 'hibas' : '' }, e)] : [h('b', {}, e), h('span', {}, c)])));

  // --- Projektek
  const PROJEKT = (d, web) => [['cim', 'Név', 'szoveg', { placeholder: 'Például: Kovács-ház vagy pekseg.hu' }], ['tipus', 'Milyen projekt?', d.tipusok], ['allapot', 'Hol tart?', d.allapotok], ['ugyfel', 'Kinek készül?', 'szoveg', { list: 'projektugyfelek' }],
    ['hely', web ? 'Megjegyzés a helyről' : 'Helyszín', 'szoveg'], ['kezdes', 'Kezdés', 'nap'], ['hatarido', 'Határidő', 'nap'],
    ...(web ? [['web', 'Webcím', 'szoveg', { placeholder: 'pekseg.hu' }], ['tarhely', 'Tárhely', 'szoveg'], ['domain_lejar', 'A domain lejár', 'nap']] : []), ['jegyzet', 'Jegyzet', 'hosszu', { rows: '4' }]];
  const ujProjekt = (d) => urlap('Új projekt', PROJEKT(d, true), { tipus: 'Építkezés', allapot: 'Előkészítés' }, async (v) => { const x = await pr('uj', { ...v, fajta: 'projekt' }); if (x) { nyitott = +x.szoveg; await projektek(); } return x; });
  async function projektek() {
    const d = await nyit('projektek'); if (!d) return;
    a.maNap = d.ma;
    const p = d.projektek.find((x) => x.id === nyitott);
    const sor = (x) => h('li', {}, h('button', { type: 'button', 'aria-current': x === p ? 'true' : null, onclick: () => { nyitott = x.id; projektek().then(() => { if (innerWidth < 900) oldal().parentElement.scrollTo({ top: 0 }); }); } },
      h('b', {}, x.cim), h('span', { class: 'apro ' + (x.kovetkezo && x.kovetkezo.hatra < 0 ? 'hibas' : 'halk') }, [x.tipus, x.allapot.toLowerCase(), x.kovetkezo ? `${x.kovetkezo.fajta === 'projekt' ? 'határidő' : x.kovetkezo.cim}: ${hatra(x.kovetkezo.hatra)}` : ''].filter(Boolean).join(', '))));
    const fut = d.projektek.filter((x) => x.allapot !== 'Kész'), kesz = d.projektek.filter((x) => x.allapot === 'Kész');
    const bal = panel(cimsor('Projektek', h('span', { class: 'halk' }, fut.length ? String(fut.length) : ''), plusz('Új projekt', () => ujProjekt(d))),
      fut.length ? h('ul', { class: 'c-nevek' }, fut.map(sor)) : ures(kesz.length ? 'Minden projekt kész.' : 'Még nincs projekted. Alfrédnak is mondhatod: „új projekt: Kovács-ház, Szeged” vagy „új weboldal projekt: pekseg.hu”.'),
      kesz.length ? h('details', {}, h('summary', {}, `Kész projektek: ${kesz.length}`), h('ul', { class: 'c-nevek' }, kesz.map(sor))) : null);
    kirak(d, h('datalist', { id: 'projektugyfelek' }, d.ugyfelek.map((n) => h('option', { value: n }))), h('div', { class: 'c-ugyfelek' + (p ? ' nyitva' : '') }, bal, p ? projektLap(d, p) : h('div', { class: 'c-ures' }, ures(d.projektek.length ? 'Válassz egy projektet a listából.' : ''))));
  }
  function projektLap(d, p) {
    const web = p.tipus === 'Weboldal', adat = (nev, ertek, link) => ertek ? h('div', {}, h('dt', {}, nev), h('dd', {}, link ? h('a', { href: link, rel: 'noopener noreferrer', target: '_blank' }, ertek) : ertek)) : null;
    const mi = mezo('mlcim', { placeholder: 'Mi készült el? Például: zsaluzás, födém', 'aria-label': 'Mi készült el?', maxLength: 1000 }), ki = mezo('mlki', { placeholder: 'Ki', 'aria-label': 'Ki csinálta?', maxLength: 80 }), orak = mezo('mlora', { placeholder: 'Óra', inputmode: 'decimal', 'aria-label': 'Hány óra?' });
    const hcim = mezo('hcim', { placeholder: 'Például: födém betonozása', 'aria-label': 'Új határidő', maxLength: 200 }), hnap = mezo('hnap', { type: 'date', 'aria-label': 'Mikorra?' });
    const webcim = /^[\w-]+(\.[\w-]+)+$/.test(p.web) ? 'https://' + p.web : '';
    return h('div', { class: 'c-lap' }, panel(null, h('button', { type: 'button', class: 'vissza c-vissza', onclick: () => { nyitott = 0; projektek(); } }, 'Projektek'),
      h('header', { class: 'm-cimsor' }, h('h2', { class: 'c-nev' }, p.cim), ikon('tobb', 'Szerkesztés: ' + p.cim, () => urlap('Projekt', PROJEKT(d, web), p, (v) => pr('modosit', { ...v, id: p.id }), ['projekt/torol', { id: p.id }]))),
      h('p', { class: 'halk' }, `${p.tipus}, ${p.allapot.toLowerCase()}`),
      h('dl', { class: 'c-adatok' }, adat('Kinek', p.ugyfel), adat(web ? 'Megjegyzés' : 'Helyszín', p.hely), adat('Kezdés', rovid(p.kezdes)), adat('Határidő', p.hatarido ? `${rovid(p.hatarido)}` : ''), adat('Webcím', p.web, webcim || null), adat('Tárhely', p.tarhely), adat('A domain lejár', rovid(p.domain_lejar))),
      p.jegyzet ? h('p', { class: 'c-jegyzet' }, p.jegyzet) : null,
      szamok(['munkaóra összesen', p.ora ? ora(p.ora) : '0 óra'], ['Munkalap', String(p.munkalap_db)], ['Rajz', String(p.rajz_db)], ['Dokumentum', String(p.dokumentum_db)]),
      h('div', { class: 'gombsor' }, gomb('Rajzok', () => { szuro = p.id; lapra('terv', 'rajzok'); }), gomb('Dokumentáció', () => { szuro = p.id; lapra('terv', 'dokumentacio'); }))),
    panel(cimsor('Határidők'), h('form', { class: 'uj', onsubmit: (e) => { e.preventDefault(); if (hcim.value.trim()) pr('uj', { fajta: 'hatarido', szulo: p.id, cim: hcim.value, nap: hnap.value || d.ma }, ['hcim', 'hnap']); } }, hcim, hnap, h('button', { class: 'fo-gomb' }, 'Felveszem')),
      p.hataridok.length ? lista(p.hataridok.map((t) => hataridoSor(t))) : ures('Részhatáridők: betonozás, átadás, engedély beadása.')),
    panel(cimsor('Munkalapok', h('span', { class: 'halk' }, p.munkalap_db ? String(p.munkalap_db) : '')),
      h('form', { class: 'uj ml-uj', onsubmit: (e) => { e.preventDefault(); if (mi.value.trim()) pr('uj', { fajta: 'munkalap', szulo: p.id, cim: mi.value, ki: ki.value, ora: orak.value, nap: d.ma }, ['mlcim', 'mlora']); } }, mi, ki, orak, h('button', { class: 'fo-gomb' }, 'Beírom')),
      p.munkalapok.length ? h('ul', { class: 'c-naplo' }, p.munkalapok.map((m) => munkalapSor(m))) : ures('Mi készült el, ki csinálta, mennyi ideig tartott. Mondani is lehet: „munkalap, ' + p.cim + ': 8 óra zsaluzás, Feri”.')));
  }
  const MUNKALAP = (d) => [['cim', 'Mi készült el?', 'hosszu'], ['nap', 'Mikor', 'nap'], ['ki', 'Ki csinálta?', 'szoveg', { list: 'munkalapkik' }], ['ora', 'Hány óra?', 'szam', { inputmode: 'decimal' }], ['anyag', 'Felhasznált anyag', 'hosszu', { placeholder: 'Például: 12 zsák cement, 3 m³ beton' }]];
  const munkalapSor = (m, projektnev) => h('li', {}, h('b', {}, rovid(m.nap)), h('div', {}, h('p', {}, m.cim), h('p', { class: 'halk apro' }, [projektnev, m.ki, m.ora ? ora(m.ora) : ''].filter(Boolean).join(', ')), m.anyag ? h('p', { class: 'halk apro' }, 'Anyag: ' + m.anyag) : null),
    ikon('tobb', 'Szerkesztés: ' + m.cim, () => urlap('Munkalap', MUNKALAP(), { ...m, ora: String(m.ora || '').replace('.', ',') }, (v) => pr('modosit', { ...v, id: m.id }), ['projekt/torol', { id: m.id }])));
  const hataridoSor = (t, projektnev) => h('li', { class: t.kesz ? 'megvan' : '' }, pipa(t.kesz, (t.kesz ? 'Újra nyitom: ' : 'Kész: ') + t.cim, () => pr('kesz', { id: t.id })),
    h('div', {}, h('p', {}, t.cim), h('p', { class: 'apro ' + (!t.kesz && t.nap < a.maNap ? 'hibas' : 'halk') }, [projektnev, t.kesz ? 'kész ' + rovid(t.kesz) : rovid(t.nap)].filter(Boolean).join(', '))),
    ikon('tobb', 'Szerkesztés: ' + t.cim, () => urlap('Határidő', [['cim', 'Mi?', 'szoveg'], ['nap', 'Mikorra?', 'nap']], t, (v) => pr('modosit', { ...v, id: t.id }), ['projekt/torol', { id: t.id }])));

  // --- Munkalapok
  async function munkalapok() {
    const d = await nyit('munkalapok'); if (!d) return;
    if (!d.projektek.some((p) => p.id === szuro)) szuro = 0;
    const l = szuro ? d.munkalapok.filter((m) => m.szulo === szuro) : d.munkalapok, honap = kiir(d.honap + '-01', { month: 'long' });
    const uj = () => d.projektek.length ? urlap('Új munkalap', [['projekt', 'Melyik projekt?', projektValaszto(d)], ...MUNKALAP(d)], { projekt: d.projektek.find((p) => p.id === szuro)?.cim, nap: d.ma }, (v) => pr('uj', { ...v, fajta: 'munkalap', szulo: pid(d, v.projekt) })) : lapra('projekt', 'projektek');
    const tablazat = (cim, sorok) => sorok.length ? panel(cimsor(cim), lista(sorok.map((x) => h('li', {}, h('div', {}, h('p', {}, x.nev), h('p', { class: 'halk apro' }, `${x.db} munkalap`)), h('b', { class: 'osszeg' }, ora(x.ora)))))) : null;
    kirak(d, h('datalist', { id: 'munkalapkik' }, d.kik.map((n) => h('option', { value: n }))), h('div', { class: 'c-fej' }, gomb(d.projektek.length ? 'Új munkalap' : 'Előbb vegyél fel egy projektet', uj, true),
      d.projektek.length > 1 ? h('div', { class: 'm-valaszto', role: 'group', 'aria-label': 'Szűrés projektre' }, [{ id: 0, cim: 'Mind' }, ...d.projektek].map((p) => h('button', { type: 'button', 'aria-pressed': String(szuro === p.id), onclick: () => { szuro = p.id; munkalapok(); } }, p.cim))) : null),
    d.db ? panel(null, szamok([`munkaóra ${honap}ban`, ora(d.havi.ora)], ['Munkalap ebben a hónapban', String(d.havi.db)], ['Összes munkalap', String(d.db)])) : null,
    h('div', { class: 'm-ket' }, panel(cimsor('Munkalapok', h('span', { class: 'halk' }, l.length ? String(l.length) : '')), l.length ? h('ul', { class: 'c-naplo' }, l.map((m) => munkalapSor(m, szuro ? '' : m.projekt))) : ures('Még nincs munkalap. A projekt lapján vagy itt veheted fel; mondani is lehet: „munkalap, Kovács-ház: 8 óra zsaluzás, Feri”.')),
      h('div', {}, tablazat(`Projektenként, ${honap}`, d.havi.projektenkent), tablazat(`Ki mennyit dolgozott, ${honap}`, d.havi.kinkent))));
  }

  // --- Határidők
  async function hataridok() {
    const d = await nyit('hataridok'); if (!d) return;
    a.maNap = d.ma;
    const lejart = d.hataridok.filter((x) => x.hatra < 0), kozel = d.hataridok.filter((x) => x.hatra >= 0 && x.hatra <= d.kozel), kesobb = d.hataridok.filter((x) => x.hatra > d.kozel);
    const FAJTA = { projekt: 'projekt', domain: 'domain', hatarido: 'részhatáridő', dokumentum: 'dokumentum' };
    const sor = (x) => h('li', {}, x.fajta === 'hatarido' ? pipa(false, 'Kész: ' + x.cim, () => pr('kesz', { id: x.id })) : h('span', { class: 'pipa-hely' }),
      h('div', {}, h('p', {}, h('button', { type: 'button', class: 'c-link', onclick: () => { nyitott = x.pid; lapra('projekt', 'projektek'); } }, x.projekt), ': ' + x.cim), h('p', { class: 'apro ' + (x.hatra < 0 ? 'hibas' : 'halk') }, `${rovid(x.nap)}, ${hatra(x.hatra)}, ${FAJTA[x.fajta]}`)));
    const resz = (cim, l, sz) => panel(cimsor(cim, h('span', { class: 'halk' }, l.length ? String(l.length) : '')), l.length ? lista(l.map(sor)) : ures(sz));
    const uj = () => d.projektek.length ? urlap('Új határidő', [['projekt', 'Melyik projekt?', projektValaszto(d)], ['cim', 'Mi?', 'szoveg'], ['nap', 'Mikorra?', 'nap']], { nap: d.ma }, (v) => pr('uj', { fajta: 'hatarido', szulo: pid(d, v.projekt), cim: v.cim, nap: v.nap })) : lapra('projekt', 'projektek');
    kirak(d, h('div', { class: 'c-fej' }, gomb(d.projektek.length ? 'Új határidő' : 'Előbb vegyél fel egy projektet', uj, true)),
      lejart.length ? resz('Lejárt', lejart) : null, h('div', { class: 'm-ket' }, resz(`A következő ${d.kozel} nap`, kozel, 'Nincs közeli határidő.'), h('div', {}, resz('Később', kesobb, 'A projektek, a részhatáridők, a dokumentumok és a domainek határideje mind itt látszik.'),
        d.kesz.length ? h('details', { class: 'panel' }, h('summary', {}, `Teljesített: ${d.kesz.length}`), lista(d.kesz.map((t) => hataridoSor(t, t.projekt)))) : null)));
  }

  // --- Tervezőműhely: rajzok, képek, dokumentáció projektenként (házanként)
  function feltolto(id, uzen, kesz) {
    const f = h('input', { type: 'file', class: 'rejtett', id, accept: '.pdf,image/jpeg,image/png,.docx,.xlsx,.txt', onchange: async () => {
      const x = f.files[0]; if (!x) return;
      if (x.size > 25e6) { uzen.textContent = 'Ez a fájl túl nagy, legfeljebb 25 MB lehet.'; return; }
      uzen.textContent = 'Feltöltöm…';
      try { const v = await api('iratok/uj', { fajl: x }); uzen.textContent = ''; kesz(v, x.name); } catch (e) { uzen.textContent = e.message; } f.value = '';
    } });
    return f;
  }
  function tervLap(fajta, cim, sz, csakKep) {
    return async function lap() {
      const d = await nyit(csakKep ? 'haromd' : fajta === 'rajz' ? 'rajzok' : 'dokumentacio'); if (!d) return;
      if (!d.projektek.some((p) => p.id === szuro)) szuro = 0;
      const uzen = h('p', { role: 'status', class: 'halk' }), alap = d.projektek.find((p) => p.id === szuro)?.cim || d.projektek[0]?.cim;
      const MEZOK = () => [['projekt', 'Melyik projekthez?', projektValaszto(d)], ['cim', 'Mi ez?', 'szoveg', { placeholder: fajta === 'rajz' ? 'Például: földszinti alaprajz' : 'Például: építési engedély' }], ['tipus', 'Fajtája', d.tipusok],
        ...(fajta === 'rajz' ? [['valtozat', 'Változat', 'szoveg', { placeholder: 'Például: B' }]] : [['hatarido', 'Határidő (ha van)', 'nap']]), ['jegyzet', 'Jegyzet', 'hosszu']];
      const felvesz = (v, nev) => urlap(fajta === 'rajz' ? 'Új rajz' : 'Új dokumentum', MEZOK(), { projekt: alap, cim: nev.replace(/\.[^.]+$/, ''), tipus: fajta === 'rajz' ? (v.kep ? 'Fénykép' : 'Alaprajz') : 'Műszaki leírás' },
        (x) => pr('uj', { ...x, fajta, szulo: pid(d, x.projekt), fajl: v.nev }), null, { gombnev: 'Felveszem' });
      const fajl = d.projektek.length ? feltolto('tervfajl', uzen, felvesz) : null;
      const megnyit = (t) => t.irat ? h('a', { class: 'sor-gomb', href: `/api/irat/${t.irat}/fajl`, download: '', 'aria-label': 'Megnyitás: ' + t.cim }, 'Megnyitás') : t.fajl ? h('span', { class: 'halk apro' }, 'a fájl nincs meg') : null;
      const szerk = (t, csoport) => urlap(fajta === 'rajz' ? 'Rajz' : 'Dokumentum', MEZOK(), { ...t, projekt: csoport.cim }, (v) => pr('modosit', { ...v, id: t.id, szulo: pid(d, v.projekt) }), ['projekt/torol', { id: t.id }]);
      const tetel = (t, cs) => csakKep ? h('figure', { class: 'p-kep' }, h('img', { src: `/api/irat/${t.irat}/fajl`, alt: t.cim, loading: 'lazy' }), h('figcaption', {}, h('b', {}, t.cim), h('span', { class: 'halk apro' }, [t.tipus, t.valtozat && 'változat: ' + t.valtozat].filter(Boolean).join(', ')), megnyit(t)))
        : h('li', {}, h('div', {}, h('p', {}, t.cim), h('p', { class: 'apro ' + (t.hatarido && t.hatarido < d.ma ? 'hibas' : 'halk') }, [t.tipus, t.valtozat && 'változat: ' + t.valtozat, t.hatarido && 'határidő: ' + rovid(t.hatarido)].filter(Boolean).join(', ')), t.jegyzet ? h('p', { class: 'halk apro' }, t.jegyzet) : null),
          megnyit(t), ikon('tobb', 'Szerkesztés: ' + t.cim, () => szerk(t, cs)));
      const cs = szuro ? d.csoportok.filter((c) => c.id === szuro) : d.csoportok;
      kirak(d, h('div', { class: 'c-fej' }, fajl, d.projektek.length ? h('label', { for: 'tervfajl', class: 'fo-gomb' }, csakKep ? 'Kép feltöltése' : 'Fájl feltöltése') : gomb('Előbb vegyél fel egy projektet', () => lapra('projekt', 'projektek'), true),
        d.projektek.length && !csakKep ? gomb('Fájl nélkül veszem fel', () => urlap(fajta === 'rajz' ? 'Új rajz' : 'Új dokumentum', MEZOK(), { projekt: alap }, (x) => pr('uj', { ...x, fajta, szulo: pid(d, x.projekt) }))) : null,
        d.projektek.length > 1 ? h('div', { class: 'm-valaszto', role: 'group', 'aria-label': 'Szűrés projektre' }, [{ id: 0, cim: 'Mind' }, ...d.projektek].map((p) => h('button', { type: 'button', 'aria-pressed': String(szuro === p.id), onclick: () => { szuro = p.id; lap(); } }, p.cim))) : null), uzen,
      cs.length ? cs.map((c) => panel(cimsor(c.cim, h('span', { class: 'halk' }, String(c.tetelek.length))), csakKep ? h('div', { class: 'p-kepek' }, c.tetelek.map((t) => tetel(t, c))) : lista(c.tetelek.map((t) => tetel(t, c))))) : ures(sz),
      h('p', { class: 'halk apro' }, cim));
    };
  }
  const rajzok = tervLap('rajz', 'PDF, fénykép (JPG, PNG), Word vagy Excel tölthető fel, legfeljebb 25 MB. CAD-fájlt (DWG) Alfréd nem olvas: abból PDF-et ments. A fájlok a gépen maradnak, a Tudásközpontban kereshetők.', 'Még nincs rajz. Tölts fel PDF-et vagy fényképet, és válaszd ki, melyik házhoz tartozik.');
  const haromd = tervLap('rajz', 'A képként feltöltött rajzok, látványtervek és fényképek projektenként. 3D-modellt (például SketchUp vagy IFC) Alfréd nem jelenít meg: abból képet vagy PDF-et ments.', 'Még nincs kép. A Műszaki rajzoknál vagy itt tölthetsz fel JPG vagy PNG képet.', true);
  const dokumentacio = tervLap('dokumentum', 'Műszaki leírás, kimutatás, engedély, szerződés, jegyzőkönyv. A határidővel felvett dokumentum a Projektközpont határidői között is látszik.', 'Még nincs dokumentum. Feltöltheted a fájlt, vagy fájl nélkül is felveheted, hogy a határideje számon legyen tartva.');

  const LAP = { projektek, munkalapok, hataridok, rajzok, haromd, dokumentacio };
  return LAP;
}
