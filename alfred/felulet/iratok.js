// 08 Tudásközpont: a kijelölt mappák iratai és a keresés bennük. A fájlokat csak olvassuk, a szövegük a gépen marad.
import { keszlet } from './keszlet.js';

export function iratLapok(kozos) {
  const { h, api, a, ures, tolt, napSzo, oldal, frissit, FORRAS } = kozos;
  const { ikon, mezo, cimsor, panel, ment, kirak, ablak, torol } = keszlet(kozos, 'irat', () => LAP[a.al]());
  let szo = '', tipus = '', ora = 0, mit = '', kerdesAz = 0;
  const TIPUS = [['', 'Mind'], ['pdf', 'PDF'], ['word', 'Word'], ['tabla', 'Táblázat'], ['kep', 'Kép']];
  const letolt = (x, felirat = 'Megnyitás') => h('a', { class: 'sor-gomb', href: `/api/irat/${x.id}/fajl`, download: '', 'aria-label': `${felirat}: ${x.nev}` }, felirat);
  const allas = (d) => d.most.ossz ? `Olvasom: ${d.most.kesz + 1} / ${d.most.ossz}, ${d.most.nev}` : d.db ? `${d.db - d.ures} irat kereshető` + (d.ures ? `, ${d.ures} nem olvasható` : '') + (d.atnezve ? `. Átnézve: ${napSzo(d.atnezve)}` : '') : d.mappak.length ? 'Mindjárt átnézem.' : '';

  async function dokumentumok(csend = false) {
    clearTimeout(ora); const itt = oldal();
    const d = await tolt(`iratok?szo=${encodeURIComponent(szo)}&tipus=${tipus}`, 'Megnézem az iratokat…'); if (!d) return;
    const megy = d.most.ossz || (d.mappak.length && !d.atnezve); // amíg olvas, két másodpercenként frissül a számláló
    ora = setTimeout(() => { if (itt === oldal() && !document.hidden) dokumentumok(true); }, megy ? 2000 : 20000);
    if (csend === true && document.querySelector('dialog[open]')) return;
    const kep = JSON.stringify([d.iratok, d.mappak, d.javaslat, d.sajat]); // ha csak a számláló változott, nem rajzoljuk újra a lapot
    if (csend === true && itt.dataset.kep === kep && itt.querySelector('.i-allas')) { itt.querySelector('.i-allas').textContent = allas(d); return; }
    itt.dataset.kep = kep;
    const keres = mezo('iratszo', { type: 'search', placeholder: 'Szűrés a fájl nevére', 'aria-label': 'Szűrés a fájl nevére', value: szo, onchange: () => { if (szo !== keres.value) { szo = keres.value; dokumentumok(); } } });
    const ut = mezo('mappaut', { placeholder: 'D:\\Projektek', 'aria-label': 'Mappa elérési útja', autocapitalize: 'none', spellcheck: 'false' }), uzen = h('p', { role: 'status', class: 'halk' });
    const fajl = h('input', { type: 'file', class: 'rejtett', id: 'iratfajl', multiple: true, accept: '.pdf,.docx,.xlsx,.pptx,.odt,.ods,.txt,.csv,.eml,image/jpeg,image/png', onchange: async () => {
      const l = [...fajl.files]; let hiba = '';
      for (const [i, f] of l.entries()) { uzen.textContent = `Feltöltöm és elolvasom: ${i + 1} / ${l.length}`; try { if (f.size > 25e6) throw new Error('legfeljebb 25 MB lehet'); const v = await api('iratok/uj', { fajl: f }); if (v.gond) hiba += ` ${f.name}: ${v.gond}`; } catch (e) { hiba += ` ${f.name}: ${e.message}`; } }
      await dokumentumok(); const u = oldal().querySelector('.i-uzen'); if (u) u.textContent = hiba.trim() || (l.length === 1 ? 'Felvettem.' : `${l.length} iratot felvettem.`);
    } });
    uzen.classList.add('i-uzen');
    const hozzaad = (m) => ment('irat/mappa', { ut: m });
    kirak({}, h('div', { class: 'm-ket' }, panel(cimsor('Iratok', fajl, h('label', { for: 'iratfajl', class: 'sor-gomb i-fel' }, 'Feltöltés')), uzen, d.db > 8 || szo || tipus ? [keres, h('div', { class: 'm-valaszto', role: 'group', 'aria-label': 'Fajta' }, TIPUS.map(([k, n]) => h('button', { type: 'button', 'aria-pressed': String(tipus === k), onclick: () => { tipus = k; dokumentumok(); } }, n)))] : null,
      d.iratok.length ? h('ul', { class: 'm-lista i-lista' }, d.iratok.map((x) => h('li', {}, h('div', {}, h('p', {}, x.nev), h('p', { class: 'halk apro' }, `${x.hol}, ${new Date(x.modositva * 1000).toLocaleDateString('hu-HU', { year: 'numeric', month: 'short', day: 'numeric' })}`), x.gond ? h('p', { class: 'apro i-gond' }, x.gond) : null), letolt(x),
        x.sajat ? ikon('zar', 'Törlés: ' + x.nev, () => { const w = ablak('Irat törlése', h('p', { class: 'hibas' })); torol(w, 'irat/torol', { id: x.id }); }) : null))) : ures(szo || tipus ? 'Erre nincs irat.' : 'Itt jelennek meg a kijelölt mappák iratai, és amit a telefonodról feltöltesz.')),
    h('div', {}, panel(cimsor('Mappák', d.mappak.length ? h('button', { type: 'button', class: 'sor-gomb', onclick: () => ment('irat/atnez', {}) }, 'Átnézés most') : null), h('p', { class: 'i-allas', role: 'status' }, allas(d)),
      d.mappak.length ? h('ul', { class: 'm-lista' }, d.mappak.map((m) => h('li', {}, h('div', {}, h('p', {}, m.nev), h('p', { class: 'halk apro' }, m.ut), h('p', { class: 'apro ' + (m.elerheto ? 'halk' : 'hibas') }, m.elerheto ? `${m.db} irat` : 'most nem érhető el')), h('button', { type: 'button', class: 'sor-gomb', 'aria-label': 'Kiveszem a jegyzékből: ' + m.nev, onclick: () => ment('irat/mappaki', { ut: m.ut }) }, 'Kiveszem')))) : h('p', {}, 'Jelöld ki, melyik mappákban keressek. Csak olvasom őket.'),
      d.javaslat.length ? h('div', { class: 'i-javaslat' }, d.javaslat.map((m) => h('button', { type: 'button', class: 'i-mappa', onclick: () => hozzaad(m) }, h('b', {}, m.split(/[\\/]/).at(-1)), h('span', { class: 'apro' }, m)))) : null,
      h('details', {}, h('summary', {}, 'Másik mappa'), h('form', { class: 'uj', onsubmit: (e) => { e.preventDefault(); if (ut.value.trim()) hozzaad(ut.value).then((v) => { if (v) { const u = oldal().querySelector('[data-f=mappaut]'); if (u) u.value = ''; } }); } }, ut, h('button', { class: 'fo-gomb' }, 'Felveszem'))),
      h('p', { class: 'halk apro' }, 'PDF, Word, Excel, PowerPoint, levél és szövegfájl. Fényképet csak a feltöltött iratoknál olvasok, a felhőben lévő fájlokat nem töltöm le. ', d.tele ? 'A jegyzék megtelt, a legtöbb 20 000 irat lehet.' : ''))))); 
  }

  async function kereses() {
    const itt = oldal(), kerdes = h('input', { class: 'mezo', type: 'search', id: 'iratkeres', placeholder: 'Például: garancia a nyílászárókra', maxLength: 500, enterkeyhint: 'search' }), hely = h('div', { class: 'i-talalatok' }), valasz = h('div', { class: 'i-valasz', 'aria-live': 'polite' }); kerdes.value = mit;
    const keres = async () => {
      mit = kerdes.value.trim(); if (!mit) return;
      hely.replaceChildren(ures('Keresem…')); valasz.replaceChildren();
      let d; try { d = await api('iratok/keres?mit=' + encodeURIComponent(mit)); } catch (e) { hely.replaceChildren(h('p', { class: 'hibas' }, e.message)); return; }
      if (!d.db) { hely.replaceChildren(ures('Még nincs átnézett irat.'), h('a', { class: 'fo-gomb', href: '#tudas/dokumentumok' }, 'Mappa kijelölése')); return; }
      hely.replaceChildren(...(d.talalatok.length ? [h('div', { class: 'gombsor' }, h('button', { type: 'button', class: 'fo-gomb', onclick: felel }, 'Válaszolj belőlük'), h('span', { class: 'halk apro' }, 'Dr. Strange olvassa át, a gépen futó modellel.')), valasz, h('h2', {}, `${d.talalatok.length} irat`), h('ol', { class: 'i-sorok' }, d.talalatok.map((x) => h('li', {}, h('p', {}, h('b', {}, x.nev)), h('p', { class: 'halk apro' }, [x.hol, x.osszes > 1 ? `${x.oldal}. oldal` : '', x.kep ? 'képről olvasva' : ''].filter(Boolean).join(', ')), h('p', { class: 'i-reszlet' }, x.reszlet), letolt(x))))] : [ures('Erre semmit nem találtam. Próbáld kevesebb vagy más szóval.')]));
    };
    const mutat = () => { const u = a.uzenetek.get(kerdesAz); if (!u || itt !== oldal()) return; if (u.allapot === 'dolgozom') { valasz.replaceChildren(ures('Olvasom az iratokat… Ez akár egy perc is lehet.')); setTimeout(mutat, 700); return; } valasz.replaceChildren(h('div', { class: 'eredmeny fo' + (u.allapot === 'hiba' ? ' hibas' : '') }, u.szoveg), u.allapot === 'hiba' ? '' : h('p', { class: 'halk apro' }, FORRAS[u.forras] + '. Ellenőrizd az iratban, mielőtt döntesz belőle.')); };
    const felel = async () => { valasz.replaceChildren(ures('Olvasom az iratokat…')); try { kerdesAz = (await api('uzenet', { szoveg: 'Dr. Strange, ' + mit, agy: 'helyi' })).valasz; await frissit(true); mutat(); } catch (e) { valasz.replaceChildren(h('p', { class: 'hibas' }, e.message)); } };
    itt.replaceChildren(h('form', { class: 'uj i-kereso', role: 'search', onsubmit: (e) => { e.preventDefault(); keres(); } }, h('label', { for: 'iratkeres', class: 'rejtett' }, 'Mit keressek az irataidban?'), kerdes, h('button', { class: 'fo-gomb' }, 'Keresés')), hely);
    if (mit) await keres(); else { hely.replaceChildren(ures('A fájlok szövegében keresek, ékezet és ragok nélkül is. Beszélgetésben így kérheted: „keresd meg az irataimban: …”.')); kerdes.focus(); }
  }

  const LAP = { dokumentumok, kereses };
  return LAP;
}
