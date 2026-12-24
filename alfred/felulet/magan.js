// 02 Magánközpont: a nap, a hét és a hónap lapjai. Az adat a gépen marad; törölni itt is csak a jóváhagyó csúszkával lehet.
export function maganLapok({ h, api, a, resz, ures, tolt, cedula, frissit, lapra, oraperc, napSzo, oldal }) {
  let nap = '', jegyzet = 0, lista = 0, rajzol = false, valasz = '';                     // a kiválasztott nap ('' = ma), nyitott jegyzet és lista
  const NAPOK = ['H', 'K', 'Sze', 'Cs', 'P', 'Szo', 'V'], SZIN = ['s1', 's2', 's3', 's4', 's5', 's6', 's7', 's8'], FONTOS = ['Sima', 'Ráér', 'Közepes', 'Fontos'];
  const datum = (n) => new Date(n + 'T12:00'), iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  const eltol = (n, k) => { const d = datum(n); d.setDate(d.getDate() + k); return iso(d); };
  const ho = (n, k) => { const d = datum(n); d.setDate(1); d.setMonth(d.getMonth() + k); return iso(d); };
  const kiir = (n, t) => datum(n).toLocaleDateString('hu-HU', t), hetnap = (n) => (datum(n).getDay() + 6) % 7;
  const nagyKezdo = (s) => s[0].toUpperCase() + s.slice(1);
  const ft = (x) => (x < 0 ? '−' : '') + Math.abs(x).toLocaleString('hu-HU').replace(/\s/g, '\u00A0') + '\u00A0Ft';
  const perc = (p) => p < 60 ? `${p} perc` : `${Math.floor(p / 60)}:${String(p % 60).padStart(2, '0')} óra`;
  const hete = (h_) => { const [x, y] = [h_[0], h_[6]]; return x.slice(0, 7) === y.slice(0, 7) ? `${nagyKezdo(kiir(x, { month: 'long' }))} ${datum(x).getDate()}–${datum(y).getDate()}.` : `${nagyKezdo(kiir(x, { month: 'short', day: 'numeric' }))} – ${kiir(y, { month: 'short', day: 'numeric' })}`; };
  const ikon = (nev, cimke, onclick, tul = {}) => h('button', { type: 'button', class: 'm-ikon ' + nev, 'aria-label': cimke, onclick, ...tul });
  const pipa = (kesz, cimke, onclick) => h('button', { type: 'button', class: 'pipa' + (kesz ? ' kesz' : ''), 'aria-pressed': String(!!kesz), 'aria-label': cimke, onclick });
  const mezo = (kulcs, t = {}) => { const { value = '', ...tobbi } = t, e = h('input', { class: 'mezo', 'data-f': kulcs, ...tobbi }); e.value = value; return e; };
  const valaszto = (kulcs, lista_, ertek) => { const s = h('select', { class: 'mezo', 'data-f': kulcs }, lista_.map((x) => h('option', { value: x }, x))); s.value = ertek ?? lista_[0]; return s; };
  const cimsor = (cim, ...jobb) => h('header', { class: 'm-cimsor' }, h('h2', {}, cim), jobb);
  const panel = (fej, ...t) => h('section', { class: 'panel' }, fej, h('div', { class: 'panel-test' }, t));

  // --- adat: minden művelet után a lap újraolvassa magát; a félig beírt mezők megmaradnak
  let hibaSor = h('p', { class: 'hibas', role: 'alert' });
  async function ment(ut, test, urit = []) {
    const itt = oldal(); hibaSor.textContent = '';
    try {
      const v = await api(ut, test);
      if (!v.jo) { hibaSor.textContent = v.szoveg; return null; }
      if (v.engedely) return v;
      if (itt === oldal()) {
        const irt = document.activeElement?.matches('input[data-f]'); // aki gépel, az a következő tételt írja: a fókusz az első mezőre ugrik vissza
        for (const k of urit) { const e = itt.querySelector(`[data-f="${k}"]`); if (e) e.value = ''; }
        await LAP[a.al](); if (irt && urit[0]) itt.querySelector(`[data-f="${urit[0]}"]`)?.focus();
      }
      return v;
    } catch (e) { hibaSor.textContent = e.message; return null; }
  }
  const magan = (mit, test, urit) => ment('magan/' + mit, test, urit);
  async function nyit(nev, sajatNap = nap) { return tolt(`magan/${nev}` + (sajatNap ? '?nap=' + sajatNap : ''), 'Összeszedem…'); }
  function kirak(d, ...t) {
    const o = oldal(), regi = {}, aktiv = o.contains(document.activeElement) ? document.activeElement.dataset.f : null;
    for (const e of o.querySelectorAll('[data-f]')) regi[e.dataset.f] = e.value;
    hibaSor = h('p', { class: 'hibas', role: 'alert' }); o.classList.add('magan');
    o.replaceChildren(...t.flat(9).filter(Boolean), hibaSor, kuka(d));
    for (const e of o.querySelectorAll('[data-f]')) if (regi[e.dataset.f] && !e.value) e.value = regi[e.dataset.f];
    if (aktiv) o.querySelector(`[data-f="${aktiv}"]`)?.focus();
  }
  const kuka = (d) => d.kuka?.length ? h('details', { class: 'm-kuka' }, h('summary', {}, `Törölt tételek: ${d.kuka.length}`), h('ul', {}, d.kuka.map((x) => h('li', {}, h('span', {}, x.nev),
    h('button', { class: 'sor-gomb', 'aria-label': 'Visszahozom: ' + x.nev, onclick: () => magan('visszahoz', { id: x.id }) }, 'Visszahozom'))))) : h('span', { hidden: true });

  // --- párbeszédablak: új tétel, szerkesztés, törlés jóváhagyással
  function ablak(cim, ...t) {
    const d = h('dialog', { class: 'm-ablak', 'aria-label': cim, onclose: () => d.remove(), onclick: (e) => { if (e.target === d) d.close(); } }, h('header', {}, h('h2', {}, cim), ikon('zar', 'Bezárás', () => d.close())), t);
    document.body.append(d); d.showModal(); return d;
  }
  // mezők: [kulcs, felirat, típus, további]; a típus: szoveg | ora | nap | szam | napok | hosszu | egy-listából (tömb) | fontos
  function urlap(cim, mezok, ertek, kesz, torles) {
    const ir = {}, hiba = h('p', { class: 'hibas', role: 'alert' });
    const sorok = mezok.map(([k, felirat, tipus, t = {}]) => {
      let e;
      if (tipus === 'napok') {
        const jel = new Set(ertek.napok?.length ? ertek.napok : [0, 1, 2, 3, 4, 5, 6]);
        ir[k] = () => [...jel].sort();
        return h('fieldset', { class: 'm-napok' }, h('legend', {}, felirat), NAPOK.map((n, i) => h('label', {}, h('input', { type: 'checkbox', checked: jel.has(i), onchange: (x) => { if (x.target.checked) jel.add(i); else jel.delete(i); } }), h('span', {}, n))));
      }
      if (tipus === 'fontos') {
        let v = ertek[k] || 0; ir[k] = () => v;
        return h('fieldset', { class: 'm-napok' }, h('legend', {}, felirat), FONTOS.map((n, i) => h('label', {}, h('input', { type: 'radio', name: 'fontos', checked: v === i, onchange: () => { v = i; } }), h('span', {}, n))));
      }
      if (Array.isArray(tipus)) { e = valaszto('', tipus, ertek[k]); ir[k] = () => e.value; } else if (tipus === 'hosszu') { e = h('textarea', { class: 'mezo', rows: '3', ...t }); e.value = ertek[k] || ''; ir[k] = () => e.value; } else {
        e = mezo('', { type: { ora: 'time', nap: 'date' }[tipus] || 'text', inputmode: tipus === 'szam' ? 'numeric' : null, value: ertek[k] ?? '', ...t }); ir[k] = () => e.value;
      }
      e.removeAttribute('data-f'); return h('label', {}, felirat, e);
    });
    const gomb = h('button', { class: 'fo-gomb' }, 'Mentés');
    const d = ablak(cim, h('form', { class: 'beall', onsubmit: async (x) => {
      x.preventDefault(); gomb.disabled = true; hiba.textContent = '';
      const v = await kesz(Object.fromEntries(Object.entries(ir).map(([k, f]) => [k, f()])));
      gomb.disabled = false; if (v) d.close(); else { hiba.textContent = hibaSor.textContent; hibaSor.textContent = ''; }
    } }, sorok, hiba, h('div', { class: 'gombsor' }, gomb, torles ? h('button', { type: 'button', class: 'sor-gomb', onclick: () => torol(d, ...torles) }, 'Törlés') : '')));
    d.querySelector('input,textarea')?.focus();
  }
  async function torol(d, ut, test) {
    const v = await ment(ut, test); if (!v?.engedely) { d.querySelector('.hibas').textContent = hibaSor.textContent; return; }
    await frissit(true);
    const e = a.engedelyek.find((x) => x.id === v.engedely); if (!e) return;
    d.querySelector('form')?.remove(); d.append(cedula(e, async () => { d.close(); await LAP[a.al](); }));
  }
  const MEZOK = {
    napirend: ['Napirendi pont', [['cim', 'Mi legyen?', 'szoveg'], ['ora', 'Mikor', 'ora'], ['jegyzet', 'Megjegyzés', 'szoveg'], ['napok', 'Mely napokon', 'napok']]],
    koveto: ['Követő', [['cim', 'Mit követsz?', 'szoveg', { placeholder: 'Víz' }], ['cel', 'Napi cél', 'szam', { placeholder: '1' }], ['egyseg', 'Egység', 'szoveg', { placeholder: 'pohár' }], ['jegyzet', 'Megjegyzés', 'szoveg']]],
    szokas: ['Szokás', [['cim', 'Mi a szokás?', 'szoveg'], ['napok', 'Mely napokon', 'napok']]],
    lista: ['Lista', [['cim', 'A lista neve', 'szoveg']]], listatetel: ['Listatétel', [['cim', 'Mit?', 'szoveg'], ['mennyiseg', 'Mennyit', 'szoveg']]],
    rutin: ['Rutin', [['cim', 'A rutin neve', 'szoveg', { placeholder: 'Reggeli rutin' }]]], rutinlepes: ['Lépés', [['cim', 'Mi a lépés?', 'szoveg'], ['jegyzet', 'Megjegyzés', 'szoveg'], ['napok', 'Mely napokon', 'napok']]],
    edzes: ['Edzés', [['cim', 'Mit edzettél vagy tervezel?', 'szoveg', { list: 'edzesnevek' }], ['nap', 'Nap', 'nap'], ['ora', 'Mikor', 'ora'], ['perc', 'Hány perc', 'szam'], ['jegyzet', 'Megjegyzés', 'szoveg']]],
    bevetel: ['Bevétel', [['osszeg', 'Összeg (Ft)', 'szam'], ['cim', 'Honnan', 'szoveg'], ['nap', 'Mikor', 'nap']]], elv: ['Szabály', [['cim', 'A szabály', 'hosszu']]],
  };
  const etkezesek = ['Reggeli', 'Ebéd', 'Vacsora', 'Egyéb'];
  let katok = [];
  const mezoi = (f) => f === 'etel' ? ['Étkezés', [['mikor', 'Mikor', etkezesek], ['cim', 'Mi legyen?', 'szoveg']]]
    : f === 'szamla' ? ['Havi számla', [['cim', 'Mi az?', 'szoveg', { placeholder: 'Villany' }], ['osszeg', 'Összeg (Ft)', 'szam'], ['esedekes', 'A hónap hányadik napján', 'szam'], ['kategoria', 'Mire megy', katok]]]
      : f === 'kiadas' ? ['Kiadás', [['osszeg', 'Összeg (Ft)', 'szam'], ['cim', 'Mire', 'szoveg'], ['nap', 'Mikor', 'nap'], ['kategoria', 'Mire ment', katok]]] : MEZOK[f];
  const uj = (fajta, alap = {}) => { const [n, m] = mezoi(fajta); urlap('Új: ' + n.toLowerCase(), m, alap, (v) => magan('uj', { ...alap, ...v, fajta })); };
  const szerk = (t) => { const [n, m] = mezoi(t.fajta); urlap(n, m, t, (v) => magan('modosit', { ...v, id: t.id }), ['magan/torol', { id: t.id }]); };
  const tobb = (t, nev = t.cim) => ikon('tobb', 'Szerkesztés: ' + nev, () => szerk(t));
  const plusz = (cimke, onclick) => ikon('plusz', cimke, onclick);
  const pipal = (t, mikor) => magan('pipa', { id: t.id, nap: mikor, ertek: t.kesz ? 0 : t.cel || 1 });

  // --- lapozók; a hét hét fiola: a fém szintje mutatja, mennyi készült el aznap
  const leptet = (cim, vissza, elore, most, mostFelirat) => h('div', { class: 'm-lapozo' }, ikon('elozo', 'Előző', () => { nap = vissza; LAP[a.al](); }), h('h2', { 'aria-live': 'polite' }, cim), ikon('kovetkezo', 'Következő', () => { nap = elore; LAP[a.al](); }),
    most ? null : h('button', { type: 'button', class: 'sor-gomb', onclick: () => { nap = ''; LAP[a.al](); } }, mostFelirat));
  function het(d) {
    return h('nav', { class: 'm-het', 'aria-label': 'A hét napjai' }, ikon('elozo', 'Előző hét', () => { nap = eltol(d.nap, -7); LAP[a.al](); }),
      h('div', {}, d.het.map((x) => {
        const szint = h('i', {}); szint.style.height = (x.ossz ? 100 * x.kesz / x.ossz : 0) + '%';
        return h('button', { type: 'button', class: (x.nap === d.ma ? 'ma ' : '') + (x.nap > d.ma ? 'jovo' : ''), 'aria-current': x.nap === d.nap ? 'date' : null, 'aria-label': `${kiir(x.nap, { month: 'long', day: 'numeric', weekday: 'long' })}, ${x.ossz ? `${x.ossz} tételből ${x.kesz} kész` : 'nincs tétel'}`,
          onclick: () => { nap = x.nap === d.ma ? '' : x.nap; LAP[a.al](); } }, h('span', {}, NAPOK[hetnap(x.nap)]), h('span', { class: 'fiola' }, szint), h('b', {}, String(datum(x.nap).getDate())));
      })), ikon('kovetkezo', 'Következő hét', () => { nap = eltol(d.nap, 7); LAP[a.al](); }));
  }
  const vissza = (d) => d.nap === d.ma ? null : h('button', { type: 'button', class: 'sor-gomb', onclick: () => { nap = ''; LAP[a.al](); } }, 'Vissza a mához');
  // halmozott sáv felirattal: a szín a tételhez tartozik, az értéke mindig ki is van írva
  const osszsav = (reszek, ossz, kiirt) => [h('div', { class: 'm-sav', 'aria-hidden': 'true' }, reszek.map((r) => { const e = h('i', { class: r.szin, title: `${r.cim}: ${kiirt(r)}` }); e.style.flexGrow = String(r.ertek); return e; }), ossz > 0 ? (() => { const e = h('i', { class: 'maradek' }); e.style.flexGrow = String(ossz); return e; })() : null),
    h('ul', { class: 'm-jel' }, reszek.map((r) => h('li', {}, h('i', { class: r.szin }), h('span', {}, r.cim), h('b', {}, kiirt(r)))))];
  const adat = (cim, ertek, al) => h('div', {}, h('span', {}, cim), h('b', {}, ertek), al ? h('span', { class: 'halk apro' }, al) : null);

  // --- Ma
  async function ma() {
    const d = await nyit('ma'); if (!d) return;
    const ossz = Object.values(d.szamok).reduce(([x, y], [k, n]) => [x + k, y + n], [0, 0]), mai = d.nap === d.ma, most = Date.now() / 1000;
    const nev = mezo('napnev', { class: 'm-napnev', value: d.napja.cim, placeholder: 'Adj nevet a napnak', maxLength: 60, 'aria-label': 'A nap neve', onchange: () => magan('nap', { nap: d.nap, cim: nev.value }) });
    const mp = (ora) => new Date(d.nap + 'T' + ora).getTime() / 1000;
    const sor = [...d.napirend.map((t) => ({ t: t.ora ? mp(t.ora) : Infinity, ora: t.ora, cim: t.cim, al: t.jegyzet, tetel: t })),
      ...d.esemenyek.map((e) => ({ t: e.egesz_nap ? 0 : e.kezd, ora: e.egesz_nap ? 'egész nap' : oraperc(e.kezd), cim: e.cim, al: e.hely || 'iPhone-naptár' })),
      ...d.emlekeztetok.map((e) => ({ t: e.mikor, ora: oraperc(e.mikor), cim: e.szoveg, al: 'emlékeztető' }))].sort((x, y) => x.t - y.t);
    const hol = sor.findIndex((x) => x.t > most), mutato = h('li', { class: 'most-itt', 'aria-label': 'Most ' + oraperc(most) }, h('b', {}, oraperc(most)), h('i', {}));
    const elemek = sor.map((x) => h('li', { class: (mai ? x.t <= most : d.nap < d.ma) ? 'mult' : '' }, h('b', {}, x.ora || ''), x.tetel ? pipa(x.tetel.kesz, 'Kész: ' + x.cim, () => pipal(x.tetel, d.nap)) : h('i', { class: 'gyongy' }),
      h('div', { class: x.tetel?.kesz ? 'kesz' : '' }, h('p', {}, x.cim), x.al ? h('p', { class: 'halk apro' }, x.al) : null), x.tetel ? tobb(x.tetel) : null));
    if (mai && sor.length) elemek.splice(hol < 0 ? sor.length : hol, 0, mutato);
    const koveto = (t) => t.cel > 1 ? h('li', { class: t.ertek >= t.cel ? 'megvan' : '' }, h('div', {}, h('p', {}, t.cim), h('p', { class: 'halk apro' }, `${t.ertek} / ${t.cel} ${t.egyseg}`)), h('div', { class: 'm-adag', 'aria-hidden': 'true' }, Array.from({ length: Math.min(t.cel, 12) }, (_, i) => h('i', { class: i < Math.round(t.ertek * Math.min(t.cel, 12) / t.cel) ? 'tele' : '' }))),
      ikon('minusz', 'Egy vissza: ' + t.cim, () => magan('pipa', { id: t.id, nap: d.nap, ertek: Math.max(0, t.ertek - 1) }), { disabled: !t.ertek }), ikon('plusz', 'Egy hozzá: ' + t.cim, () => magan('pipa', { id: t.id, nap: d.nap, ertek: Math.min(50, t.ertek + 1) })), tobb(t))
      : h('li', { class: t.ertek ? 'megvan' : '' }, pipa(t.ertek, 'Kész: ' + t.cim, () => magan('pipa', { id: t.id, nap: d.nap, ertek: t.ertek ? 0 : 1 })), h('div', {}, h('p', {}, t.cim), t.jegyzet ? h('p', { class: 'halk apro' }, t.jegyzet) : null), tobb(t));
    const skala = (felirat, kulcs, nevek) => h('fieldset', { class: 'm-skala' }, h('legend', {}, felirat), nevek.map((n, i) => h('button', { type: 'button', 'aria-pressed': String(d.napja[kulcs] === i + 1), onclick: () => magan('nap', { nap: d.nap, [kulcs]: d.napja[kulcs] === i + 1 ? 0 : i + 1 }) }, n)));
    const nevek = { napirend: 'Napirend', koveto: 'Követők', szokas: 'Szokások', rutinlepes: 'Rutin', teendo: 'Teendők', edzes: 'Edzés' };
    kirak(d, h('div', { class: 'm-hos' }, h('div', {}, h('h2', {}, nagyKezdo(kiir(d.nap, { weekday: 'long' }))), h('p', {}, kiir(d.nap, { year: 'numeric', month: 'long', day: 'numeric' })), nev, vissza(d)),
      h('div', { class: 'm-arany' }, ossz[1] ? [h('p', {}, h('b', {}, String(ossz[0])), ` / ${ossz[1]} kész`), h('ul', {}, Object.entries(d.szamok).filter(([, x]) => x[1]).map(([k, x]) => h('li', { class: x[0] === x[1] ? 'megvan' : '' }, h('span', {}, nevek[k]), h('b', {}, `${x[0]}/${x[1]}`))))] : h('p', { class: 'halk' }, 'Vegyél fel egy napirendi pontot, szokást vagy követőt, és itt látod, hol tart a napod.'))),
    het(d), h('div', { class: 'm-ket' }, h('div', {}, panel(cimsor('Napirend', plusz('Új napirendi pont', () => uj('napirend'))), sor.length ? h('ol', { class: 'm-szal' }, elemek) : ures('Erre a napra nincs beírva semmi.'), d.icloud ? null : h('p', { class: 'halk apro' }, 'Az iPhone-naptár még nincs bekötve. ', h('a', { href: '#admin/fiokok' }, 'Bekötöm'))),
      panel(cimsor('Teendők erre a napra', h('a', { class: 'sor-gomb', href: '#magan/teendok' }, 'Mind')), d.teendok.length ? h('ul', { class: 'm-lista' }, d.teendok.map((t) => teendoSor(t, d))) : ures('Nincs teendő erre a napra.'))),
    h('div', {}, panel(cimsor('Követők', plusz('Új követő', () => uj('koveto', { cel: 1 }))), d.kovetok.length ? h('ul', { class: 'm-lista m-kovetok' }, d.kovetok.map(koveto)) : ures('Például: víz, 8 pohár.'),
      skala('Közérzet', 'kozerzet', ['Nehéz', 'Lassú', 'Oké', 'Jó', 'Remek']), skala('Energia', 'energia', ['1', '2', '3', '4', '5'])),
    panel(cimsor('Szokások', plusz('Új szokás', () => uj('szokas'))), d.szokasok.length ? h('ul', { class: 'm-lista' }, d.szokasok.map((t) => h('li', { class: t.kesz ? 'megvan' : '' }, pipa(t.kesz, 'Kész: ' + t.cim, () => pipal(t, d.nap)), h('div', {}, h('p', {}, t.cim),
      h('div', { class: 'm-hetnap', role: 'img', 'aria-label': `Az elmúlt hét napból ${t.sor.filter(Boolean).length} kész` }, t.sor.map((x) => h('i', { class: x ? 'tele' : x === null ? 'nincs' : '' })))), tobb(t)))) : ures('Amit naponta vagy bizonyos napokon szeretnél megtenni.')),
    panel(cimsor('Következő napok', h('a', { class: 'sor-gomb', href: '#magan/naptar' }, 'Naptár')), d.jon.length ? h('ul', { class: 'idorend' }, d.jon.map((e) => h('li', {}, h('b', {}, kiir(iso(new Date(e.kezd * 1000)), { month: 'short', day: 'numeric' })), h('p', {}, (e.egesz_nap ? '' : oraperc(e.kezd) + ' ') + e.cim)))) : ures('A következő hét napra nincs esemény.')),
    mai ? panel(cimsor('Napzáró'), h('h3', {}, 'Elkészült'), d.elkeszult.length ? h('ul', { class: 'pontok' }, d.elkeszult.map((x) => h('li', {}, x))) : ures('Ma még nem zártál le teendőt.'), d.elakadt.length ? [h('h3', {}, 'Egy hete áll'), h('ul', { class: 'pontok' }, d.elakadt.map((x) => h('li', {}, x.szoveg)))] : null) : null)));
  }

  // --- Teendők
  const teendo = (test, urit) => ment('teendo', test, urit);
  const teendoSzerk = (t) => urlap('Teendő', [['szoveg', 'Mit kell tenni?', 'hosszu'], ['nap', 'Melyik nap', 'nap'], ['ora', 'Mikor', 'ora'], ['fontos', 'Fontosság', 'fontos']], t, (v) => teendo({ muvelet: 'modosit', szam: t.id, ...v }), ['teendo', { muvelet: 'torol', szam: t.id }]);
  const teendoSor = (t, d, gomb) => h('li', { class: t.kesz ? 'megvan' : '' }, pipa(t.kesz, (t.kesz ? 'Vissza a nyitottak közé: ' : 'Kész: ') + t.szoveg, () => teendo({ muvelet: t.kesz ? 'visszahoz' : 'kesz', szam: t.id })),
    h('div', {}, h('p', {}, t.szoveg), h('p', { class: 'halk apro' }, [t.fontos > 1 ? h('b', { class: 'f' + t.fontos }, FONTOS[t.fontos]) : null, [gomb && t.nap ? kiir(t.nap, { month: 'short', day: 'numeric', weekday: 'short' }) : '', t.ora].filter(Boolean).join(' ')])),
    gomb && t.nap !== d.ma && !t.kesz ? h('button', { type: 'button', class: 'sor-gomb', 'aria-label': 'Legyen mára: ' + t.szoveg, onclick: () => teendo({ muvelet: 'modosit', szam: t.id, nap: d.ma }) }, 'Mára') : null, ikon('tobb', 'Szerkesztés: ' + t.szoveg, () => teendoSzerk(t)));
  let ujFontos = 0;
  async function teendok() {
    const d = await nyit('teendok'); if (!d) return;
    const mit = mezo('teendo', { placeholder: 'Új teendő', 'aria-label': 'Új teendő', maxLength: 500, enterkeyhint: 'done' }), ora = mezo('teendoora', { type: 'time', 'aria-label': 'Időpont' }), napnelkul = h('input', { type: 'checkbox' }), kesz = d.aznap.filter((t) => t.kesz).length;
    const lista_ = (t, sz, gomb = true) => t.length ? h('ul', { class: 'm-lista' }, t.map((x) => teendoSor(x, d, gomb))) : ures(sz);
    kirak(d, leptet(nagyKezdo(kiir(d.nap, { weekday: 'long', month: 'long', day: 'numeric' })), eltol(d.nap, -1), eltol(d.nap, 1), d.nap === d.ma, 'Ma'), h('div', { class: 'm-ket' }, h('div', {}, panel(cimsor(d.nap === d.ma ? 'Mai teendők' : 'Teendők', h('span', { class: 'halk' }, d.aznap.length ? `${kesz} / ${d.aznap.length} kész` : '')),
      h('form', { class: 'm-uj', onsubmit: async (e) => { e.preventDefault(); if (!mit.value.trim()) return; if (await teendo({ muvelet: 'uj', szoveg: mit.value, nap: napnelkul.checked ? '' : d.nap, ora: ora.value, fontos: ujFontos }, ['teendo', 'teendoora'])) ujFontos = 0; } }, h('div', { class: 'm-sor' }, mit, ora),
        h('fieldset', { class: 'm-napok' }, h('legend', { class: 'rejtett' }, 'Fontosság'), [3, 2, 1, 0].map((i) => h('label', {}, h('input', { type: 'radio', name: 'uj-fontos', checked: ujFontos === i, onchange: () => { ujFontos = i; } }), h('span', {}, FONTOS[i])))),
        h('div', { class: 'gombsor' }, h('button', { class: 'fo-gomb' }, 'Felveszem'), h('label', { class: 'm-jelolo' }, napnelkul, 'nap nélkül'))),
      lista_(d.aznap, 'Erre a napra még nincs teendő.', false))),
    h('div', {}, d.attolt.length ? panel(cimsor('Elmaradt', h('button', { class: 'sor-gomb', onclick: () => teendo({ muvelet: 'mara' }) }, 'Mind mára')), lista_(d.attolt, '')) : null, panel(cimsor('A következő hét nap'), lista_(d.jon, 'Nincs beütemezve semmi.')), panel(cimsor('Nap nélkül'), lista_(d.napnelkul, 'Amit Alfrédnak mondasz („új teendő: …”), az ide kerül.')))));
  }

  // --- Naptár: hónap; telefonon a napra koppintva alatta látszik, mi van aznap
  async function naptar() {
    const d = await nyit('naptar'); if (!d) return;
    const napok = {}, tesz = (n, x) => { (napok[n] ||= []).push(x); };
    for (const e of d.esemenyek) for (let n = iso(new Date(e.kezd * 1000)), i = 0; i < 31 && (i === 0 || (n < d.ig && datum(n).setHours(0, 0, 0, 0) / 1000 < e.veg)); n = eltol(n, 1), i++) tesz(n, { ora: e.egesz_nap ? '' : oraperc(e.kezd), cim: e.cim, al: e.hely, f: 'esemeny' });
    for (const e of d.emlekeztetok) tesz(iso(new Date(e.mikor * 1000)), { ora: oraperc(e.mikor), cim: e.szoveg, al: 'emlékeztető', f: 'emlek', az: e.kesz ? 0 : e.id });
    for (const t of d.teendok) tesz(t.nap, { ora: t.ora, cim: t.szoveg, al: t.kesz ? 'teendő, kész' : 'teendő', f: 'teendo' });
    for (const t of d.edzesek) tesz(t.nap, { ora: t.ora, cim: t.cim, al: 'edzés', f: 'edzes' });
    for (const l of Object.values(napok)) l.sort((x, y) => x.ora < y.ora ? -1 : 1);
    const cellak = []; for (let n = d.tol; n < d.ig; n = eltol(n, 1)) cellak.push(n);
    const emlTorol = (x) => { const w = ablak('Emlékeztető törlése', h('p', { class: 'hibas' })); torol(w, 'emlekezteto/torol', { szam: x }); };
    const sor = (x) => h('li', {}, h('b', {}, x.ora || (x.f === 'esemeny' ? 'egész nap' : '')), h('div', {}, h('p', {}, x.cim), x.al ? h('p', { class: 'halk apro' }, x.al) : null), x.az ? h('button', { class: 'sor-gomb', 'aria-label': 'Emlékeztető törlése: ' + x.cim, onclick: () => emlTorol(x.az) }, 'Törlés') : null);
    const mit = mezo('emlek', { placeholder: 'holnap 9-kor: üveges visszahívása', 'aria-label': 'Új emlékeztető', maxLength: 300 }), uzen = h('p', { class: 'halk', role: 'status' }, valasz);
    const lat = d.latszik && d.ig > iso(new Date(d.latszik[1] * 1000));
    kirak(d, leptet(nagyKezdo(kiir(ho(d.nap, 0), { year: 'numeric', month: 'long' })), ho(d.nap, -1), ho(d.nap, 1), d.nap.slice(0, 7) === d.ma.slice(0, 7), 'Ez a hónap'),
      h('div', { class: 'm-honap', role: 'grid', 'aria-label': 'Hónap' }, NAPOK.map((n) => h('span', { class: 'fejnap' }, n)), cellak.map((n) => { const l = napok[n] || []; return h('button', { type: 'button', class: (n.slice(0, 7) !== d.nap.slice(0, 7) ? 'mas ' : '') + (n === d.ma ? 'ma' : ''), 'aria-current': n === d.nap ? 'date' : null, 'aria-label': `${kiir(n, { month: 'long', day: 'numeric' })}, ${l.length ? l.length + ' tétel' : 'üres'}`, onclick: () => { nap = n; naptar(); } },
        h('b', {}, String(datum(n).getDate())), l.slice(0, 3).map((x) => h('span', { class: 'bejegyzes ' + x.f }, x.cim)), l.length > 3 ? h('span', { class: 'meg' }, `+${l.length - 3}`) : null); })),
      h('div', { class: 'm-ket' }, h('div', {}, panel(cimsor(nagyKezdo(kiir(d.nap, { weekday: 'long', month: 'long', day: 'numeric' }))), (napok[d.nap] || []).length ? h('ul', { class: 'idorend' }, napok[d.nap].map(sor)) : ures('Erre a napra nincs beírva semmi.'),
        d.icloud ? (lat ? h('p', { class: 'halk apro' }, `Az iPhone naptárából eddig látok előre: ${kiir(iso(new Date(d.latszik[1] * 1000)), { month: 'long', day: 'numeric' })}`) : null) : h('p', { class: 'halk' }, 'Az iPhone-naptár még nincs bekötve. ', h('a', { href: '#admin/fiokok' }, 'Bekötöm')))),
      h('div', {}, panel(cimsor('Emlékeztető'), h('form', { class: 'uj', onsubmit: async (e) => {
        e.preventDefault(); if (!mit.value.trim()) return;
        const elozo = Math.max(0, ...a.uzenetek.keys());
        try { await api('uzenet', { szoveg: 'emlékeztess ' + mit.value, agy: 'helyi' }); await frissit(true); } catch (x) { uzen.textContent = x.message; return; }
        const v = [...a.uzenetek.values()].filter((u) => u.id > elozo && u.ki === 'alfred').at(-1);
        if (v?.allapot === 'hiba') { uzen.textContent = v.szoveg; return; }
        mit.value = ''; valasz = v?.szoveg || ''; setTimeout(() => { valasz = ''; }, 20000); await naptar();
      } }, mit, h('button', { class: 'fo-gomb' }, 'Emlékeztess')), uzen, d.kesobbi.length ? h('ul', { class: 'idorend' }, d.kesobbi.map((x) => h('li', {}, h('b', {}, napSzo(x.mikor)), h('p', {}, x.szoveg), h('button', { class: 'sor-gomb', 'aria-label': 'Emlékeztető törlése: ' + x.szoveg, onclick: () => emlTorol(x.id) }, 'Törlés')))) : null))));
  }

  // --- Bevásárlás és heti étrend
  async function bevasarlas() {
    const d = await nyit('bevasarlas'); if (!d) return;
    const l = d.listak.find((x) => x.id === lista) || d.listak[0], mit = mezo('tetel', { placeholder: 'Mit?', 'aria-label': 'Új tétel', maxLength: 120, enterkeyhint: 'done' }), db = mezo('db', { placeholder: 'Mennyit', 'aria-label': 'Mennyiség', maxLength: 30, enterkeyhint: 'done' }), kesz = l ? l.tetelek.filter((t) => t.kesz).length : 0;
    const felvesz = async (e) => {
      e.preventDefault(); if (!mit.value.trim()) return; let ide = l?.id;
      if (!ide) { const v = await api('magan/uj', { fajta: 'lista', cim: 'Bevásárlás' }); ide = +v.szoveg; }
      await magan('uj', { fajta: 'listatetel', szulo: ide, cim: mit.value, mennyiseg: db.value }, ['tetel', 'db']);
    };
    kirak(d, panel(cimsor(l ? l.cim : 'Bevásárlólista', h('span', { class: 'halk' }, l?.tetelek.length ? `${kesz} / ${l.tetelek.length}` : ''), l ? tobb(l) : null, plusz('Új lista', () => uj('lista'))),
      d.listak.length > 1 ? h('nav', { class: 'm-valaszto', 'aria-label': 'Listák' }, d.listak.map((x) => h('button', { type: 'button', 'aria-pressed': String(x === l), onclick: () => { lista = x.id; bevasarlas(); } }, x.cim))) : null,
      h('form', { class: 'm-uj', onsubmit: felvesz }, h('div', { class: 'm-sor' }, mit, db, h('button', { class: 'fo-gomb' }, 'Felírom'))),
      l?.tetelek.length ? h('ul', { class: 'm-lista' }, l.tetelek.map((t) => h('li', { class: t.kesz ? 'megvan' : '' }, pipa(t.kesz, 'Megvan: ' + t.cim, () => pipal(t)), h('div', {}, h('p', {}, t.cim), t.mennyiseg ? h('p', { class: 'halk apro' }, t.mennyiseg) : null), tobb(t)))) : ures('A lista üres. Alfrédnak is mondhatod: „bevásárlólista: tej, kenyér”.')),
    panel(cimsor('Heti étrend', d.elozo ? h('button', { class: 'sor-gomb', onclick: () => magan('etrend', { nap: d.nap }) }, 'Előző hét átmásolása') : null), leptet(hete(d.het), eltol(d.nap, -7), eltol(d.nap, 7), d.het.includes(d.ma), 'Ez a hét'),
      h('div', { class: 'm-etrend' }, d.het.map((n) => h('section', { class: n === d.ma ? 'ma' : '' }, h('h3', {}, h('span', {}, kiir(n, { weekday: 'long' })), h('b', {}, String(datum(n).getDate()))),
        d.etelek.filter((t) => t.nap === n).map((t) => h('button', { type: 'button', onclick: () => szerk(t) }, h('span', { class: 'halk apro' }, t.mikor), t.cim)), h('button', { type: 'button', class: 'sor-gomb', 'aria-label': 'Új étkezés: ' + kiir(n, { weekday: 'long' }), onclick: () => uj('etel', { nap: n }) }, 'Új étkezés'))))));
  }

  // --- Rutin
  async function rutin() {
    const d = await nyit('rutin'); if (!d) return;
    const nev = mezo('napnev', { class: 'm-napnev', value: d.napja.cim, placeholder: 'Adj nevet a napnak', maxLength: 60, 'aria-label': 'A nap neve', onchange: () => magan('nap', { nap: d.nap, cim: nev.value }) });
    kirak(d, h('div', { class: 'm-hos kicsi' }, h('div', {}, h('h2', {}, nagyKezdo(kiir(d.nap, { weekday: 'long', month: 'long', day: 'numeric' }))), nev, vissza(d))), het(d),
      h('div', { class: 'm-oszlopok' }, d.rutinok.map((r) => { const l = r.lepesek.filter((x) => x.aznap), mas = r.lepesek.filter((x) => !x.aznap); return panel(cimsor(r.cim, h('span', { class: 'halk' }, l.length ? `${l.filter((x) => x.kesz).length} / ${l.length}` : ''), tobb(r), plusz('Új lépés: ' + r.cim, () => uj('rutinlepes', { szulo: r.id }))),
        l.length ? h('ol', { class: 'm-lista' }, l.map((t) => h('li', { class: t.kesz ? 'megvan' : '' }, pipa(t.kesz, 'Kész: ' + t.cim, () => pipal(t, d.nap)), h('div', {}, h('p', {}, t.cim), t.jegyzet ? h('p', { class: 'halk apro' }, t.jegyzet) : null), tobb(t)))) : ures(r.lepesek.length ? 'Erre a napra nincs lépése.' : 'Vedd fel az első lépést.'),
        mas.length ? h('details', {}, h('summary', {}, `Más napokon: ${mas.length} lépés`), h('ul', { class: 'm-lista' }, mas.map((t) => h('li', {}, h('div', {}, h('p', {}, t.cim), h('p', { class: 'halk apro' }, t.napok.map((x) => NAPOK[x]).join(', '))), tobb(t))))) : null); })),
      d.rutinok.length ? null : ures('A rutin egymás utáni lépések sora, például reggelre vagy estére. A lépések naponként is eltérhetnek.'), h('button', { class: 'fo-gomb m-felvesz', onclick: () => uj('rutin') }, 'Új rutin'));
  }

  // --- Edzés
  async function edzes() {
    const d = await nyit('edzes'); if (!d) return;
    const honap = []; for (let n = eltol(d.honap_tol, -hetnap(d.honap_tol)), v = ho(d.honap_tol, 1); n < v; n = eltol(n, 1)) honap.push(n < d.honap_tol ? null : n);
    const cel = () => urlap('Heti cél', [['cel', 'Hány edzés egy héten', 'szam']], { cel: d.cel }, (v) => magan('edzescel', { cel: v.cel }));
    kirak(d, h('datalist', { id: 'edzesnevek' }, d.nevek.map((n) => h('option', { value: n }))), leptet(hete(d.het), eltol(d.nap, -7), eltol(d.nap, 7), d.het.includes(d.ma), 'Ez a hét'),
      panel(null, h('div', { class: 'm-szamok' }, h('div', { class: 'fo' }, h('b', {}, String(d.kesz), h('small', {}, ` / ${d.cel}`)), h('button', { type: 'button', class: 'sor-gomb', onclick: cel }, `${d.kesz >= d.cel ? 'Megvan a heti cél' : 'Heti cél'}: ${d.cel} edzés`)), adat('Idő', perc(d.perc)), adat('Aktív nap', `${d.aktiv} / 7`), adat('Sorozat', d.sorozat ? `${d.sorozat} hét` : 'még nincs')),
        d.fajtak.length ? osszsav(d.fajtak.map((f, i) => ({ cim: f.cim, ertek: f.perc || 1, szin: SZIN[Math.min(i, 7)], db: f.db, perc: f.perc })), 0, (r) => `${r.db}×` + (r.perc ? `, ${perc(r.perc)}` : '')) : null),
      h('div', { class: 'm-ket' }, h('div', {}, panel(cimsor('A hét', plusz('Új edzés', () => uj('edzes', { nap: d.het.includes(d.ma) ? d.ma : d.het[0] }))), h('ul', { class: 'm-naplo' }, d.het.map((n) => { const l = d.edzesek.filter((t) => t.nap === n); return h('li', { class: n === d.ma ? 'ma' : '' }, h('b', {}, kiir(n, { weekday: 'short' }), h('span', {}, String(datum(n).getDate()))),
        l.length ? h('ul', { class: 'm-lista' }, l.map((t) => h('li', { class: t.kesz ? 'megvan' : '' }, pipa(t.kesz, 'Megvolt: ' + t.cim, () => pipal(t)), h('div', {}, h('p', {}, t.cim), h('p', { class: 'halk apro' }, [t.ora, t.perc ? perc(t.perc) : '', t.jegyzet].filter(Boolean).join(', '))), tobb(t)))) : h('button', { type: 'button', class: 'm-pihen', 'aria-label': 'Új edzés: ' + kiir(n, { weekday: 'long' }), onclick: () => uj('edzes', { nap: n }) }, 'pihenő')); })))),
      h('div', {}, panel(cimsor(nagyKezdo(kiir(d.honap_tol, { month: 'long' }))), h('div', { class: 'm-kishonap', role: 'img', 'aria-label': `Ebben a hónapban ${Object.keys(d.honap).length} napon volt edzés` }, NAPOK.map((x) => h('span', {}, x)), honap.map((n) => n ? h('i', { class: (d.honap[n] ? 'tele ' : '') + (n === d.ma ? 'ma' : '') }, String(datum(n).getDate())) : h('span', {}))), h('p', { class: 'halk apro' }, 'A teli napokon volt edzés.')))));
  }

  // --- Jegyzet: szöveg és kézírás, magától ment
  let mentOra = 0, fuggo = null;
  async function kiment() { clearTimeout(mentOra); if (!fuggo) return true; const m = fuggo; fuggo = null; try { const v = await api('magan/modosit', m.adat); m.jelez(v.jo ? 'Elmentve' : v.szoveg); return v.jo; } catch (e) { fuggo ||= m; m.jelez(e.message + ' A szöveged itt maradt.'); mentOra = setTimeout(kiment, 8000); return false; } }
  addEventListener('pagehide', kiment); document.addEventListener('visibilitychange', () => { if (document.hidden) kiment(); });
  async function jegyzetLap() {
    await kiment(); const d = await nyit('jegyzet', ''); if (!d) return;
    if (fuggo) Object.assign(d.jegyzetek.find((x) => x.id === fuggo.adat.id) || {}, fuggo.adat); // ami még nem ment el, az az érvényes
    const j = d.jegyzetek.find((x) => x.id === jegyzet) || d.jegyzetek[0], valt = async (id) => { if (!(await kiment())) return; jegyzet = id; await jegyzetLap(); };
    const ujLap = async () => { if (!(await kiment())) return; const v = await api('magan/uj', { fajta: 'jegyzet' }); jegyzet = +v.szoveg; await jegyzetLap(); oldal().querySelector('.m-jegycim')?.focus(); };
    const cime = (x) => x.cim || x.szoveg.split('\n')[0].slice(0, 60) || (x.rajz.length ? 'Rajz' : 'Üres jegyzet');
    const lapok = h('section', { class: 'panel m-lapok' }, cimsor('Jegyzetek', plusz('Új jegyzet', ujLap)), h('nav', { 'aria-label': 'Jegyzetek' }, d.jegyzetek.map((x) => h('button', { type: 'button', 'aria-current': x === j ? 'true' : null, onclick: () => valt(x.id) }, h('b', {}, cime(x)), h('span', { class: 'apro' }, kiir(iso(new Date((x.modositva || x.letrehozva) * 1000)), { month: 'short', day: 'numeric' }))))));
    if (!j) { kirak(d, h('div', { class: 'm-jegyzet' }, lapok, h('div', { class: 'm-papir ures' }, ures('Még nincs jegyzeted.'), h('button', { class: 'fo-gomb', onclick: ujLap }, 'Új jegyzet')))); return; }
    const jel = h('span', { class: 'halk apro', role: 'status' }), adat_ = { id: j.id, cim: j.cim, szoveg: j.szoveg, rajz: j.rajz };
    const valtozott = () => { jel.textContent = 'Írod…'; fuggo = { adat: { ...adat_ }, jelez: (sz) => { jel.textContent = sz; } }; clearTimeout(mentOra); mentOra = setTimeout(kiment, 900); };
    const cim = h('input', { class: 'm-jegycim', placeholder: 'Cím', maxLength: 120, 'aria-label': 'A jegyzet címe', oninput: () => { adat_.cim = cim.value; valtozott(); } }), nagyit = () => { sz.style.height = 'auto'; sz.style.height = Math.max(sz.scrollHeight, 380) + 'px'; };
    const sz = h('textarea', { placeholder: 'Írj ide…', 'aria-label': 'A jegyzet szövege', maxLength: 50000, oninput: () => { adat_.szoveg = sz.value; nagyit(); valtozott(); } }); cim.value = j.cim; sz.value = j.szoveg;
    const toll = rajztabla(j.rajz, (r) => { adat_.rajz = r; valtozott(); });
    const mod = (r) => { rajzol = r; papir.classList.toggle('rajzol', r); toll.elem.classList.toggle('elo', r); for (const [g, x] of [[iras, !r], [kez, r]]) g.setAttribute('aria-pressed', String(x)); eszk.hidden = !r; };
    const iras = h('button', { type: 'button', onclick: () => mod(false) }, 'Írás'), kez = h('button', { type: 'button', onclick: () => mod(true) }, 'Rajz'), eszk = h('div', { class: 'm-tollak' }, toll.gombok);
    const papir = h('div', { class: 'm-papir' }, cim, h('div', { class: 'm-lapja' }, sz, toll.elem));
    kirak(d, h('div', { class: 'm-jegyzet' }, lapok, h('div', {}, h('div', { class: 'm-eszkozsor' }, h('div', { class: 'm-valaszto', role: 'group', 'aria-label': 'Mód' }, iras, kez), eszk, jel, h('button', { type: 'button', class: 'sor-gomb', onclick: async () => { await kiment(); const w = ablak('Jegyzet törlése', h('p', { class: 'hibas' })); torol(w, 'magan/torol', { id: j.id }); } }, 'Törlés')), papir)));
    mod(rajzol); nagyit(); toll.meret();
  }
  // Kézírás: vonalak listája [toll, x, y, x, y, …]; 0–2 toll, 3 kiemelő. A szöveg fölött fekszik, ezért rá is lehet rajzolni.
  function rajztabla(vonalak, valtozott) {
    vonalak = vonalak.map((v) => [...v]);
    const c = h('canvas', { class: 'm-rajz', 'aria-label': 'Rajz' }), g = c.getContext('2d'), TOLL = [['#14161A', 2.4, 'Fekete'], ['#0C5687', 2.4, 'Kék'], ['#C43806', 2.4, 'Piros'], ['rgba(255,192,97,.5)', 16, 'Kiemelő']];
    let toll = 0, most = null;
    const huz = (v) => { const [sz, w] = TOLL[v[0]] || TOLL[0]; g.strokeStyle = sz; g.lineWidth = w; g.lineCap = g.lineJoin = 'round'; g.beginPath(); g.moveTo(v[1], v[2]); if (v.length === 3) g.lineTo(v[1] + .1, v[2]); for (let i = 3; i < v.length; i += 2) g.lineTo(v[i], v[i + 1]); g.stroke(); };
    const rajz = () => { g.clearRect(0, 0, c.width, c.height); vonalak.forEach(huz); };
    const meret = () => { const r = c.parentElement?.getBoundingClientRect(); if (!r?.width) return; const s = Math.min(devicePixelRatio || 1, 2); c.width = r.width * s; c.height = r.height * s; g.setTransform(s, 0, 0, s, 0, 0); rajz(); };
    const hol = (e) => { const r = c.getBoundingClientRect(); return [Math.round(e.clientX - r.left), Math.round(e.clientY - r.top)]; };
    const radiroz = (x, y) => { const n = vonalak.length; vonalak = vonalak.filter((v) => { for (let i = 1; i < v.length; i += 2) if (Math.hypot(v[i] - x, v[i + 1] - y) < 14) return false; return true; }); if (vonalak.length !== n) rajz(); };
    c.addEventListener('pointerdown', (e) => { if (e.button) return; e.preventDefault(); c.setPointerCapture(e.pointerId); const p = hol(e); if (toll === 'radir') { most = 'radir'; radiroz(...p); } else { most = [toll, ...p]; huz(most); } });
    c.addEventListener('pointermove', (e) => { if (!most) return; for (const x of e.getCoalescedEvents?.() || [e]) { const p = hol(x); if (most === 'radir') { radiroz(...p); continue; } const n = most.length; if (Math.hypot(most[n - 2] - p[0], most[n - 1] - p[1]) < 2 || n > 3900) continue; most.push(...p); if (toll !== 3) huz([most[0], ...most.slice(-4)]); } if (toll === 3 && most !== 'radir') { rajz(); huz(most); } });
    const vege = () => { if (!most) return; if (most !== 'radir') vonalak.push(most); most = null; valtozott(vonalak); };
    c.addEventListener('pointerup', vege); c.addEventListener('pointercancel', vege);
    new ResizeObserver(() => { if (c.isConnected) meret(); }).observe(c);
    const gombok = [...TOLL.map(([, , n], i) => [i, n]), ['radir', 'Radír']].map(([k, n]) => h('button', { type: 'button', class: 'toll-' + k, 'aria-pressed': String(k === toll), onclick: (e) => { toll = k; for (const b of e.currentTarget.parentElement.children) b.setAttribute('aria-pressed', String(b === e.currentTarget)); } }, n));
    gombok.push(h('button', { type: 'button', onclick: () => { if (vonalak.pop()) { rajz(); valtozott(vonalak); } } }, 'Vissza'));
    return { elem: c, gombok, meret };
  }

  // --- Pénz
  let kat = '';
  async function penz() {
    const d = await nyit('penz'); if (!d) return; katok = d.kategoriak.map((k) => k.cim);
    const szin = (k) => SZIN[katok.indexOf(k)] || 's8', mennyi = mezo('osszeg', { inputmode: 'numeric', placeholder: 'Összeg (Ft)', 'aria-label': 'Összeg forintban', maxLength: 14 }), mire = mezo('mire', { placeholder: 'Mire', 'aria-label': 'Mire ment', maxLength: 120 }), mikor = mezo('mikor', { type: 'date', value: d.nap.slice(0, 7) === d.ma.slice(0, 7) ? d.ma : d.nap, 'aria-label': 'Mikor' });
    if (!katok.includes(kat)) kat = katok[0];
    const koltott = d.kategoriak.filter((k) => k.osszeg).map((k) => ({ cim: k.cim, ertek: k.osszeg, szin: szin(k.cim) })), alap = d.nap.slice(0, 7) === d.ma.slice(0, 7) ? d.ma : ho(d.nap, 0);
    const tetel = (t, al, elol) => h('li', { class: t.kesz ? 'megvan' : '' }, elol, h('div', {}, h('p', {}, t.cim || t.kategoria || 'Bevétel'), h('p', { class: 'halk apro' }, al)), h('b', { class: 'osszeg' }, ft(t.osszeg)), tobb(t, t.cim || t.kategoria || 'bevétel'));
    kirak(d, leptet(nagyKezdo(kiir(d.honap + '-01', { year: 'numeric', month: 'long' })), ho(d.nap, -1), ho(d.nap, 1), d.honap === d.ma.slice(0, 7), 'Ez a hónap'),
      panel(null, h('div', { class: 'm-szamok' }, h('div', { class: 'fo' }, h('b', { class: d.marad < 0 ? 'hibas' : '' }, ft(d.marad)), h('span', {}, d.marad < 0 ? 'hiányzik ebben a hónapban' : 'marad ebben a hónapban')), adat('Bevétel', ft(d.bevetel)), adat('Számlák', ft(d.szamla)), adat('Kiadás', ft(d.kiadas))),
        koltott.length ? osszsav(koltott, Math.max(0, d.marad), (r) => ft(r.ertek)) : null, h('p', { class: 'halk apro' }, 'Ezek az adatok csak ezen a gépen vannak, a Claude-hoz soha nem mennek.')),
      h('div', { class: 'm-ket' }, panel(cimsor('Kiadások', h('span', { class: 'halk' }, d.kiadasok.length ? ft(d.kiadas) : '')), h('form', { class: 'm-uj', onsubmit: (e) => { e.preventDefault(); magan('uj', { fajta: 'kiadas', osszeg: mennyi.value, cim: mire.value, nap: mikor.value, kategoria: kat }, ['osszeg', 'mire']); } }, h('div', { class: 'm-sor' }, mennyi, mikor), mire,
        h('fieldset', { class: 'm-napok kat' }, h('legend', { class: 'rejtett' }, 'Kategória'), katok.map((k) => h('label', {}, h('input', { type: 'radio', name: 'kategoria', checked: k === kat, onchange: () => { kat = k; } }), h('span', {}, h('i', { class: szin(k) }), k)))), h('button', { class: 'fo-gomb' }, 'Beírom')),
      d.kiadasok.length ? h('ul', { class: 'm-lista' }, d.kiadasok.map((t) => tetel(t, `${kiir(t.nap, { month: 'short', day: 'numeric' })}, ${t.kategoria}`))) : ures('Ebben a hónapban még nincs kiadás.')),
      h('div', {}, panel(cimsor('Havi számlák', h('span', { class: 'halk' }, d.szamlak.length ? `${d.szamlak.filter((t) => t.kesz).length} / ${d.szamlak.length} befizetve` : ''), plusz('Új havi számla', () => uj('szamla', { kategoria: 'Rezsi és előfizetés', esedekes: 10 }))), d.szamlak.length ? h('ul', { class: 'm-lista' }, d.szamlak.map((t) => tetel(t, `a hónap ${t.esedekes}. napján`, pipa(t.kesz, 'Befizetve: ' + t.cim, () => pipal(t, d.honap + '-01'))))) : ures('Ami minden hónapban jön: rezsi, telefon, biztosítás.')),
      panel(cimsor('Bevételek', h('span', { class: 'halk' }, d.bevetelek.length ? ft(d.bevetel) : ''), plusz('Új bevétel', () => uj('bevetel', { nap: alap }))), d.bevetelek.length ? h('ul', { class: 'm-lista' }, d.bevetelek.map((t) => tetel(t, kiir(t.nap, { month: 'short', day: 'numeric', weekday: 'short' })))) : ures('Ebben a hónapban még nincs bevétel.')))));
  }

  // --- Szabályok: amihez tartani szeretnéd magad
  async function elvek() {
    const d = await nyit('elvek', ''); if (!d) return;
    const mit = mezo('elv', { placeholder: 'Például: este 9 után nincs munka', 'aria-label': 'Új szabály', maxLength: 300 });
    kirak(d, panel(cimsor('Saját szabályaim'), h('form', { class: 'uj', onsubmit: (e) => { e.preventDefault(); if (mit.value.trim()) magan('uj', { fajta: 'elv', cim: mit.value }, ['elv']); } }, mit, h('button', { class: 'fo-gomb' }, 'Felveszem')),
      d.elvek.length ? h('ul', { class: 'm-elvek' }, d.elvek.map((t) => h('li', {}, h('p', {}, t.cim), tobb(t)))) : ures('Ide azt írd, amihez tartani szeretnéd magad. Ezek emlékeztetnek, de Alfréd nem számon kér.')));
  }

  const LAP = { ma, teendok, naptar, bevasarlas, rutin, edzes, jegyzet: jegyzetLap, penz, elvek };
  return LAP;
}
