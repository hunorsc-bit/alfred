// A HUD középső műszere, vászonra rajzolva. Kívülről befelé:
// négy mérő (processzor, memória, tárhely, akku), a nap 24 órája, a mai műveletek, és Alfréd gömbje.
// A gömb csak munka közben forog: nyugalomban nem terheli a gépet.
const TAU = Math.PI * 2;
const SZIN = { kesz: [155, 227, 180], helyi: [155, 227, 180], claude: [124, 196, 232], var: [243, 181, 68], nincs: [255, 158, 138] };
const VILAGOS = [230, 240, 233], GOND = [255, 158, 138];
const rgba = (c, a) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
const MEROK = ['tarhely', 'akku', 'cpu', 'memoria']; // jobb lent, bal lent, bal fent, jobb fent

// Geodéziai gömb: az ikozaéder lapjait f részre osztjuk, a csúcsokat a gömbre toljuk.
function geodezia(f) {
  const t = (1 + Math.sqrt(5)) / 2;
  const cs = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]];
  const lapok = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
    [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]];
  const pont = [], hely = new Map(), el = new Set();
  const uj = (v) => {
    const n = Math.hypot(...v), p = v.map((x) => x / n), k = p.map((x) => x.toFixed(4)).join();
    if (!hely.has(k)) { hely.set(k, pont.length); pont.push(p); }
    return hely.get(k);
  };
  for (const [a, b, c] of lapok) {
    const s = [];
    for (let i = 0; i <= f; i++) for (let j = 0; j <= f - i; j++) {
      s.push([i, j, uj([0, 1, 2].map((d) => (cs[a][d] * (f - i - j) + cs[b][d] * i + cs[c][d] * j) / f))]);
    }
    const ker = (i, j) => s.find((x) => x[0] === i && x[1] === j)?.[2];
    for (const [i, j, p] of s) for (const q of [ker(i + 1, j), ker(i, j + 1), ker(i + 1, j - 1)]) if (q !== undefined) el.add(p < q ? p * 1000 + q : q * 1000 + p);
  }
  const elek = [...el].map((k) => [Math.floor(k / 1000), k % 1000]);
  const szomszed = pont.map(() => []);
  elek.forEach(([p, q], i) => { szomszed[p].push([q, i]); szomszed[q].push([p, i]); });
  return { pont, elek, szomszed };
}
const HALO = { 2: geodezia(2), 3: geodezia(3) };

export function muszer() {
  const vaszon = document.createElement('canvas');
  vaszon.setAttribute('aria-hidden', 'true');
  const g = vaszon.getContext('2d'), hatter = document.createElement('canvas'), hg = hatter.getContext('2d');
  const nyugodt = matchMedia('(prefers-reduced-motion: reduce)');
  let meret = 0, allapot = 'kesz', szin = [...SZIN.kesz], szog = .4, cel = null, elozo = 0, kep = 0, perc = -1, adat = null, jel = [];

  function ivszakasz(c, r, tol, ig, vastag, stilus) { c.strokeStyle = stilus; c.lineWidth = vastag; c.beginPath(); c.arc(0, 0, r, tol, ig); c.stroke(); }
  const irany = (nap) => nap * TAU - Math.PI / 2; // 0 óra fent, óramutató járásával

  // Ami ritkán változik: mérők, óralap, mai műveletek.
  function alaprajz() {
    const R = meret / 2, c = hg, most = new Date(), nap = (most.getHours() * 60 + most.getMinutes()) / 1440, nagy = meret > 200;
    c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, hatter.width, hatter.height);
    const d = hatter.width / meret; c.setTransform(d, 0, 0, d, hatter.width / 2, hatter.height / 2);
    const t = c.createRadialGradient(0, 0, R * .1, 0, 0, R * .84);
    t.addColorStop(0, 'rgba(38,88,70,.34)'); t.addColorStop(1, 'rgba(38,88,70,0)'); c.fillStyle = t; c.beginPath(); c.arc(0, 0, R * .84, 0, TAU); c.fill();

    // négy mérő, mindegyik 28 osással; a kitöltött osások száma a mért érték
    MEROK.forEach((nev, i) => {
      const m = adat?.gep?.[nev], v = m === null || m === undefined ? null : typeof m === 'number' ? m : m.szazalek;
      const db = nagy ? 28 : 14, tol = i * Math.PI / 2 + .19, lep = (Math.PI / 2 - .38) / db;
      const gond = v !== null && (nev === 'akku' ? v < 15 : v > 92);
      for (let k = 0; k < db; k++) {
        const ki = v !== null && k < Math.round(v / 100 * db);
        ivszakasz(c, R * .95, tol + k * lep + lep * .16, tol + (k + 1) * lep - lep * .16, R * (ki ? .052 : .03), ki ? rgba(gond ? GOND : VILAGOS, .55 + .45 * k / db) : rgba(VILAGOS, .13));
      }
      for (const s of [tol - .035, tol + (Math.PI / 2 - .38) + .035]) { c.save(); c.rotate(s); c.fillStyle = rgba(VILAGOS, .5); c.fillRect(R * .915, -.5, R * .07, 1); c.restore(); }
    });

    // óralap: 96 negyedóra, az eltelt rész világosabb
    for (let k = 0; k < 96; k++) {
      const egesz = k % 4 === 0, negyed = k % 24 === 0, elmult = k / 96 <= nap;
      c.save(); c.rotate(irany(k / 96)); c.fillStyle = rgba(VILAGOS, elmult ? (egesz ? .95 : .5) : (egesz ? .4 : .17));
      const h = negyed ? .05 : egesz ? .036 : .02; c.fillRect(R * (.885 - h), -(egesz ? .9 : .5), R * h, egesz ? 1.8 : 1); c.restore();
    }
    ivszakasz(c, R * .895, 0, TAU, .75, rgba(VILAGOS, .16));
    ivszakasz(c, R * .895, irany(0), irany(nap), 1.5, rgba(VILAGOS, .6));

    // mai műveletek félóránként, a legforgalmasabbhoz mérve
    const akt = adat?.aktivitas || [], csucs = Math.max(...akt, 1);
    ivszakasz(c, R * .818, 0, TAU, .75, rgba(VILAGOS, .12));
    akt.forEach((n, k) => {
      if (!n) return;
      c.save(); c.rotate(irany((k + .5) / 48)); const h = R * (.022 + .1 * Math.sqrt(n / csucs)), sz = R * .034;
      c.fillStyle = rgba(SZIN.kesz, .85); c.fillRect(R * .812 - h, -sz / 2, h, sz); c.restore();
    });

    // a mai események és emlékeztetők az óralapon
    for (const e of adat?.esemenyek || []) {
      const resz = (mp) => { const x = new Date(mp * 1000); return (x.getHours() * 60 + x.getMinutes()) / 1440; };
      const tol = Math.max(0, resz(e.kezd)), ig = Math.max(tol + .006, Math.min(1, tol + (e.veg - e.kezd) / 86400));
      ivszakasz(c, R * .835, irany(tol), irany(ig), R * .026, rgba(VILAGOS, ig < nap ? .35 : .95));
    }

    // a mostani pillanat
    c.save(); c.rotate(irany(nap)); c.fillStyle = rgba(VILAGOS, 1);
    c.beginPath(); c.moveTo(R * .885, 0); c.lineTo(R * .925, -R * .02); c.lineTo(R * .925, R * .02); c.fill();
    c.fillRect(R * .7, -.6, R * .185, 1.2); c.restore();

    // belső keret és osztás
    ivszakasz(c, R * .69, 0, TAU, .75, rgba(VILAGOS, .22));
    for (let k = 0; k < 60; k++) { c.save(); c.rotate(k / 60 * TAU); c.fillStyle = rgba(VILAGOS, k % 5 ? .14 : .38); c.fillRect(R * .665, -.5, R * (k % 5 ? .012 : .022), 1); c.restore(); }
    if (nagy) {
      c.fillStyle = rgba(VILAGOS, .8); c.font = `600 ${Math.max(11, R * .068)}px Barlow, sans-serif`; c.textAlign = 'center'; c.textBaseline = 'middle';
      [['0', 0, -1], ['6', 1, 0], ['12', 0, 1], ['18', -1, 0]].forEach(([s, x, y]) => c.fillText(s, x * R * .95, y * R * .95 + 1));
    }
  }

  function gomb() {
    const R = meret / 2, r = R * .5, f = meret > 200 ? 3 : 2, { pont, elek } = HALO[f], d = vaszon.width / meret;
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, vaszon.width, vaszon.height); g.drawImage(hatter, 0, 0);
    g.setTransform(d, 0, 0, d, vaszon.width / 2, vaszon.height / 2);
    const el = allapot === 'nincs' ? .5 : 1;

    // derengés és mag
    let t = g.createRadialGradient(0, 0, r * .55, 0, 0, r * 1.3);
    t.addColorStop(0, rgba(szin, .22 * el)); t.addColorStop(.6, rgba(szin, .09 * el)); t.addColorStop(1, rgba(szin, 0));
    g.fillStyle = t; g.beginPath(); g.arc(0, 0, r * 1.3, 0, TAU); g.fill();
    t = g.createRadialGradient(0, 0, 0, 0, 0, r * .5);
    t.addColorStop(0, rgba([255, 255, 255], .85 * el)); t.addColorStop(.16, rgba(szin, .7 * el)); t.addColorStop(.5, rgba(szin, .2 * el)); t.addColorStop(1, rgba(szin, 0));
    g.fillStyle = t; g.beginPath(); g.arc(0, 0, r * .5, 0, TAU); g.fill();

    // keresőívek: munka közben körbejárnak
    for (const [i, h, sug] of [[0, .9, .625], [2.4, .5, .625], [4.1, 1.3, .59]]) ivszakasz(g, R * sug, i + szog * (sug > .6 ? .9 : -1.4), i + h + szog * (sug > .6 ? .9 : -1.4), sug > .6 ? 2 : 1.2, rgba(szin, .62 * el));

    // a gömb: hátsó élek halványan, elülsők erősen
    const cy = Math.cos(szog), sy = Math.sin(szog), cx = Math.cos(.42), sx = Math.sin(.42);
    const p = pont.map(([x, y, z]) => { const x1 = x * cy + z * sy, z1 = z * cy - x * sy; return [x1 * r, (y * cx - z1 * sx) * r, y * sx + z1 * cx]; });
    g.lineCap = 'round';
    for (const [a, b] of elek) {
      const z = (p[a][2] + p[b][2]) / 2;
      g.strokeStyle = rgba(szin, (z > 0 ? .3 + .6 * z : .07 + .1 * (1 + z)) * el); g.lineWidth = z > 0 ? .7 + z * .9 : .6;
      g.beginPath(); g.moveTo(p[a][0], p[a][1]); g.lineTo(p[b][0], p[b][1]); g.stroke();
    }
    for (const q of p) if (q[2] > -.1) { g.fillStyle = rgba(VILAGOS, (.25 + .7 * Math.max(0, q[2])) * el); g.beginPath(); g.arc(q[0], q[1], (.7 + q[2] * 1.1) * (f === 3 ? 1 : .9), 0, TAU); g.fill(); }

    // munka közben jelek futnak a rudakon
    for (const j of jel) {
      const a = p[j.a], b = p[j.b]; if (!a || !b) continue;
      const x = a[0] + (b[0] - a[0]) * j.t, y = a[1] + (b[1] - a[1]) * j.t, z = a[2] + (b[2] - a[2]) * j.t;
      g.fillStyle = rgba([255, 255, 255], z > 0 ? .95 : .2); g.beginPath(); g.arc(x, y, z > 0 ? 2.3 : 1.2, 0, TAU); g.fill();
    }
  }

  const dolgozik = () => allapot === 'helyi' || allapot === 'claude';
  function lep(t) {
    kep = 0;
    if (!vaszon.isConnected || !meret) return;
    const dt = Math.min(.1, (t - elozo) / 1000);
    if (dt < .03) { kep = requestAnimationFrame(lep); return; } // másodpercenként legfeljebb 30 kép
    elozo = t;
    const c = SZIN[allapot]; let kesz = true;
    szin = szin.map((x, i) => { const u = x + (c[i] - x) * Math.min(1, dt * 7); if (Math.abs(c[i] - u) > 1) { kesz = false; return u; } return c[i]; });
    if (dolgozik()) {
      szog += dt * .8; cel = null;
      const h = HALO[meret > 200 ? 3 : 2];
      while (jel.length < 16) { const a = Math.floor(Math.random() * h.pont.length); jel.push({ a, b: h.szomszed[a][0][0], t: Math.random() }); }
      for (const j of jel) { j.t += dt * 2.6; if (j.t >= 1) { const sz = h.szomszed[j.b] || h.szomszed[0]; const n = sz[Math.floor(Math.random() * sz.length)][0]; j.a = j.b; j.b = n; j.t = 0; } }
    } else {
      jel = [];
      if (cel !== null) { szog += (cel - szog) * Math.min(1, dt * 5); if (Math.abs(cel - szog) > .004) kesz = false; else cel = null; }
    }
    gomb();
    if (dolgozik() || !kesz) kep = requestAnimationFrame(lep);
  }
  function indul() {
    if (nyugodt.matches) { szin = [...SZIN[allapot]]; jel = []; if (meret) gomb(); return; }
    if (!kep) { elozo = performance.now() - 34; kep = requestAnimationFrame(lep); }
  }

  new ResizeObserver(() => {
    const m = Math.round(vaszon.clientWidth); if (!m) return;
    const d = Math.min(devicePixelRatio || 1, 2.5);
    if (m !== meret || vaszon.width !== Math.round(m * d)) { if ((m > 200) !== (meret > 200)) jel = []; meret = m; vaszon.width = vaszon.height = hatter.width = hatter.height = Math.round(m * d); alaprajz(); }
    gomb(); indul();
  }).observe(vaszon);
  document.fonts?.ready.then(() => { if (meret) { alaprajz(); gomb(); } });

  return {
    elem: vaszon,
    allit(uj) { if (uj === allapot) return; allapot = uj; if (!dolgozik()) cel = szog + .5; indul(); },
    mutat(a) { adat = a; if (meret) { alaprajz(); if (!kep) gomb(); } },
    ketyeg() { const p = new Date().getMinutes(); if (p !== perc) { perc = p; if (meret && vaszon.isConnected) { alaprajz(); if (!kep) gomb(); } } },
  };
}
