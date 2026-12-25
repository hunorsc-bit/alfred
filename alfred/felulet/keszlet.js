// Közös készlet a modulok lapjaihoz: dátum, pénz, gombok, űrlapablak, mentés és törlés a jóváhagyó csúszkával.
// modul: melyik tárból jön vissza a törölt tétel (magan | ceg); ujra: a látható lap újraolvasása.
export function keszlet({ h, api, a, cedula, frissit, oldal }, modul, ujra) {
  const NAPOK = ['H', 'K', 'Sze', 'Cs', 'P', 'Szo', 'V'], SZIN = ['s1', 's2', 's3', 's4', 's5', 's6', 's7', 's8'], FONTOS = ['Sima', 'Ráér', 'Közepes', 'Fontos'];
  const datum = (n) => new Date(n + 'T12:00'), iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  const eltol = (n, k) => { const d = datum(n); d.setDate(d.getDate() + k); return iso(d); };
  const ho = (n, k) => { const d = datum(n); d.setDate(1); d.setMonth(d.getMonth() + k); return iso(d); };
  const kiir = (n, t) => datum(n).toLocaleDateString('hu-HU', t), hetnap = (n) => (datum(n).getDay() + 6) % 7;
  const nagyKezdo = (s) => s[0].toUpperCase() + s.slice(1);
  const ft = (x) => (x < 0 ? '−' : '') + Math.abs(x).toLocaleString('hu-HU').replace(/\s/g, '\u00A0') + '\u00A0Ft';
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
        await ujra(); if (irt && urit[0]) itt.querySelector(`[data-f="${urit[0]}"]`)?.focus();
      }
      return v;
    } catch (e) { hibaSor.textContent = e.message; return null; }
  }
  function kirak(d, ...t) {
    const o = oldal(), regi = {}, aktiv = o.contains(document.activeElement) ? document.activeElement.dataset.f : null;
    for (const e of o.querySelectorAll('[data-f]')) regi[e.dataset.f] = e.value;
    hibaSor = h('p', { class: 'hibas', role: 'alert' }); o.classList.add('magan');
    o.replaceChildren(...t.flat(9).filter(Boolean), hibaSor, kuka(d));
    for (const e of o.querySelectorAll('[data-f]')) if (regi[e.dataset.f] && !e.value) e.value = regi[e.dataset.f];
    if (aktiv) o.querySelector(`[data-f="${aktiv}"]`)?.focus();
  }
  const kuka = (d) => d.kuka?.length ? h('details', { class: 'm-kuka' }, h('summary', {}, `Törölt tételek: ${d.kuka.length}`), h('ul', {}, d.kuka.map((x) => h('li', {}, h('span', {}, x.nev),
    h('button', { class: 'sor-gomb', 'aria-label': 'Visszahozom: ' + x.nev, onclick: () => ment(modul + '/visszahoz', { id: x.id }) }, 'Visszahozom'))))) : h('span', { hidden: true });

  // --- párbeszédablak: új tétel, szerkesztés, törlés jóváhagyással
  function ablak(cim, ...t) {
    const d = h('dialog', { class: 'm-ablak', 'aria-label': cim, onclose: () => d.remove(), onclick: (e) => { if (e.target === d) d.close(); } }, h('header', {}, h('h2', {}, cim), ikon('zar', 'Bezárás', () => d.close())), t);
    document.body.append(d); d.showModal(); return d;
  }
  // mezők: [kulcs, felirat, típus, további]; a típus: szoveg | ora | nap | szam | napok | hosszu | egy-listából (tömb) | fontos. A `gond`: amit ennél a mezőnél ellenőrizni kell.
  function urlap(cim, mezok, ertek, kesz, torles, { elore = null, gombnev = 'Mentés' } = {}) {
    const ir = {}, hiba = h('p', { class: 'hibas', role: 'alert' });
    const sorok = mezok.map(([k, felirat, tipus, { gond = '', ...t } = {}]) => {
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
      e.removeAttribute('data-f'); return h('label', { class: gond ? 'nezd-meg' : '' }, felirat, e, gond ? h('span', { class: 'apro' }, 'Ellenőrizd: ' + gond) : null);
    });
    const gomb = h('button', { class: 'fo-gomb' }, gombnev);
    const d = ablak(cim, h('form', { class: 'beall', onsubmit: async (x) => {
      x.preventDefault(); gomb.disabled = true; hiba.textContent = '';
      const v = await kesz(Object.fromEntries(Object.entries(ir).map(([k, f]) => [k, f()])));
      gomb.disabled = false; if (v) d.close(); else { hiba.textContent = hibaSor.textContent; hibaSor.textContent = ''; }
    } }, elore, sorok, hiba, h('div', { class: 'gombsor' }, gomb, torles ? h('button', { type: 'button', class: 'sor-gomb', onclick: () => torol(d, ...torles) }, 'Törlés') : '')));
    d.querySelector('input,textarea')?.focus(); return d;
  }
  async function torol(d, ut, test) {
    const v = await ment(ut, test); if (!v?.engedely) { d.querySelector('.hibas').textContent = hibaSor.textContent; return; }
    await frissit(true);
    const e = a.engedelyek.find((x) => x.id === v.engedely); if (!e) return;
    d.querySelector('form')?.remove(); d.append(cedula(e, async () => { d.close(); await ujra(); }));
  }
  const hibat = (sz) => { hibaSor.textContent = sz; };

  return { NAPOK, SZIN, FONTOS, datum, iso, eltol, ho, kiir, hetnap, nagyKezdo, ft, ikon, pipa, mezo, valaszto, cimsor, panel, ment, kirak, ablak, urlap, torol, hibat };
}
