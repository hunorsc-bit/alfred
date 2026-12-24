// Alfréd sisakja: a héj kész kép, az arcüveg mögötti LED-ek élőben rajzolódnak.
// Az érzelem Alfréd valódi állapotát mutatja. Nyugalomban áll a kép (csak néha pislog), mozgás munka és válasz közben van.

// --- a LED-kijelző: 41 oszlop, 29 sor; a képek egysége egy LED, a 0,0 az üveg közepe, y lefelé nő
const sima = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const el = (d) => Math.min(1, Math.max(0, 0.75 - d)); // távolságból fényerő
const pont = (x, y, a, b, r) => el(Math.hypot(x - a, y - b) - r);
const vonal = (x, y, a, b, c, d, v) => { const u = c - a, w = d - b, h = Math.min(1, Math.max(0, ((x - a) * u + (y - b) * w) / (u * u + w * w))); return el(Math.hypot(x - a - u * h, y - b - w * h) - v); };
const hasab = (x, y, a, b, w, h, r = 1.8) => { const p = Math.abs(x - a) - w + r, q = Math.abs(y - b) - h + r; return el(Math.hypot(Math.max(p, 0), Math.max(q, 0)) + Math.min(Math.max(p, q), 0) - r); };
const gyuru = (x, y, a, b, r, v) => el(Math.abs(Math.hypot(x - a, y - b) - r) - v);
// ív: fel = 1 a kör felső, -1 az alsó része; nyit: mekkora darab a körből (0 és 1 közt)
const iv = (x, y, a, b, r, v, fel, nyit = 0.8) => { const s = Math.PI * nyit / 2, g = Math.atan2(x - a, -(y - b) * fel); if (Math.abs(g) <= s) return gyuru(x, y, a, b, r, v); const e = Math.sign(g) * s; return pont(x, y, a + r * Math.sin(e), b - r * Math.cos(e) * fel, v); };
const sziv = (x, y, a, b, m) => { const p = Math.abs(x - a) / m, q = -(y - b) / m + 0.15; return el((Math.hypot(p, q * 1.05 - 0.72 * Math.sqrt(p)) - 1) * m * 0.8); };
const max = Math.max, abs = Math.abs, sin = Math.sin;
const veletlen = (n) => { const s = sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };
const SZX = 8.5, SZY = -4; // a szemek helye

// Minden érzelem: név, a kép (x, y, idő, hangerő, pislogás), és a sisak dőlése fokban
export const ERZELEM = {
  nyugodt: { nev: 'Nyugodt', dol: 0, kep: (x, y, t, h, p) => max(hasab(abs(x), y, SZX, SZY, 1.9, max(0.5, 3.6 * p)), 0.7 * iv(x, y, 0, -3, 10, 0.35, -1, 0.26)) },
  orul: { nev: 'Örül', dol: -2, kep: (x, y, t) => { const u = sin(t * 7) * 0.35; return max(iv(abs(x), y, SZX, -2.2 + u, 4, 0.9, 1, 0.92), iv(x, y, 0, 2 + u, 7, 0.9, -1, 0.72)); } },
  figyel: { nev: 'Figyel', dol: 3, kep: (x, y, t, h, p) => { const o = Math.round(x / 3); return max(p * gyuru(abs(x), y, SZX, SZY, 4 + 0.3 * sin(t * 4), 0.75), pont(abs(x), y, SZX, SZY, 1.1), abs(o) <= 3 && abs(x - o * 3) < 0.6 ? el(abs(y - 7.5) - 0.4 - 2.4 * abs(sin(t * 5 + o * 1.7)) * (1 - abs(o) / 5)) : 0); } },
  gondol: { nev: 'Gondolkodik', dol: -4, kep: (x, y, t, h, p) => { const k = 2.4 * sin(t * 0.9), f = (n) => 0.25 + 0.75 * max(0, sin(t * 5 - n * 1.1)); return max(hasab(abs(x - k), y, SZX, SZY - 2, 1.9, max(0.5, 2.6 * p)), pont(x, y, -4.5, 7, 1) * f(0), pont(x, y, 0, 7, 1) * f(1), pont(x, y, 4.5, 7, 1) * f(2)); } },
  dolgozik: { nev: 'Dolgozik', dol: 0, kep: (x, y, t) => { const s = SZY + 3.2 * sin(t * 3.4), k = Math.round((x + 10) / 2.5), all = Math.floor(t * 7) % 12; return max(hasab(abs(x), y, SZX, s, 4, 0.8, 0.8), 0.22 * gyuru(abs(x), y, SZX, SZY, 5, 0.3), k >= 0 && k <= 8 ? hasab(x, y, k * 2.5 - 10, 7.5, 0.8, 1.2, 0.3) * (k <= all ? 1 : 0.18) : 0); } },
  beszel: { nev: 'Beszél', dol: 1, kep: (x, y, t, h, p) => max(hasab(abs(x), y, SZX, SZY, 1.9, max(0.5, 3.4 * p)), abs(x) <= 10 ? el(abs(y - 7) - 0.35 - 4.6 * h * (1 - (x / 11) ** 2) * abs(sin(x * 0.75 + t * 9) * sin(x * 0.31 - t * 5))) : 0) },
  kerdez: { nev: 'Kérdez', dol: 7, kep: (x, y, t, h, p) => { const u = 0.5 * sin(t * 3); return max(hasab(x, y, -SZX, SZY, 1.9, max(0.5, 3 * p)), hasab(x, y, SZX, SZY, 2.2, max(0.5, 3.8 * p)), vonal(x, y, 5.6, -10.6 - u, 12, -11.8 - u, 0.55), iv(x, y, 0, 3.4, 2.7, 0.75, 1, 1.2), vonal(x, y, 0.5, 6.2, 0, 7.4, 0.7), pont(x, y, 0, 10.4, 0.95)); } },
  meglepett: { nev: 'Meglepett', dol: -3, kep: (x, y, t) => { const n = 0.45 * sin(t * 6); return max(gyuru(abs(x), y, SZX, SZY, 4.6 + n, 0.85), pont(abs(x), y, SZX, SZY, 0.7), gyuru(x, y, 0, 7.6, 2.5 + n * 0.6, 0.8)); } },
  aggodik: { nev: 'Aggódik', dol: 3, kep: (x, y, t, h, p) => max(hasab(abs(x), y, SZX - 0.4 + 0.5 * sin(t * 2.2), SZY + 0.6, 1.8, max(0.5, 2.6 * p)), vonal(abs(x), y, 4.6, -10.4, 12, -8, 0.6), abs(x) < 6.5 ? el(abs(y - 7.6 - 0.9 * sin(x * 1.15 + t * 3)) - 0.45) : 0) },
  szomoru: { nev: 'Szomorú', dol: 5, kep: (x, y, t, h, p) => { const a = abs(x), c = (t * 0.55) % 1; return max(hasab(a, y, SZX, SZY + 0.6, 2.2, max(0.5, 3 * p)) * sima(-0.4, 0.8, y - (SZY - 1.6) - (a - SZX) * 0.75), iv(x, y, 0, 13, 7, 0.85, 1, 0.62), pont(x, y, SZX + 1.4, SZY + 5 + c * 9, 0.9) * (1 - c)); } },
  kacsint: { nev: 'Kacsint', dol: -6, kep: (x, y, t) => max(hasab(x, y, -SZX, SZY, 1.9, 3.6), iv(x, y, SZX, SZY + 2.4 - 0.5 * sin(t * 5), 4, 0.9, 1, 0.8), iv(x, y, 1.5, 1.4, 6.4, 0.85, -1, 0.62)) },
  alszik: { nev: 'Alszik', dol: 6, kep: (x, y, t) => { let b = max(iv(abs(x), y, SZX, SZY, 3.8, 0.75, -1, 0.75), 0.7 * hasab(x, y, 0, 7.4, 1.4 + 0.5 * sin(t * 1.4), 0.7 + 0.35 * sin(t * 1.4), 0.7));
    for (let i = 0; i < 2; i++) { const c = ((t * 0.22) + i / 2) % 1, m = 1.0 + c * 0.9, a = 1.5 + c * 10, d = -4.5 - c * 6.5, f = sin(c * Math.PI); b = max(b, f * vonal(x, y, a - m, d - m, a + m, d - m, 0.35), f * vonal(x, y, a + m, d - m, a - m, d + m, 0.35), f * vonal(x, y, a - m, d + m, a + m, d + m, 0.35)); } return b; } },
  hiba: { nev: 'Baj van', dol: 0, kep: (x, y, t) => { const n = Math.floor(t * 9), z = veletlen(Math.round(y) * 3.7 + n) > 0.82 ? 3 * (veletlen(n + y) - 0.5) : 0, a = abs(x + z); return max(vonal(a, y, SZX - 3, SZY - 3, SZX + 3, SZY + 3, 0.75), vonal(a, y, SZX - 3, SZY + 3, SZX + 3, SZY - 3, 0.75), abs(x) < 8 ? el(abs(y - 7.5 - 1.5 * (abs(((x + z + 8) / 2) % 2 - 1) * 2 - 1)) - 0.55) : 0) * (veletlen(Math.round(x) * 7.3 + Math.round(y) * 13.1 + n * 1.7) > 0.93 ? 0.25 : 1); } },
  koszon: { nev: 'Köszöni', dol: -3, kep: (x, y, t) => { const m = 3.9 + 0.45 * max(0, sin(t * 6)); return max(sziv(abs(x), y, SZX, SZY, m), iv(x, y, 0, 2.6, 6, 0.8, -1, 0.68)); } },
};

const KX = 20, KY = 14, FOK = 0.042, EGYSEG = 2.75, KOZEP = -0.12; // a kép magassága 2,75 egység, közepe y = -0,12
// az arcüveg körvonala: ami pozitív, az kívül esik
const kivul = (x, y) => { x = abs(x); return max(y - (0.56 - 0.085 * x), (x - 0.735) * 0.992 + (y - 0.10) * 0.125, (x - 0.66) * 0.8 - (y + 0.24) * 0.6, (x - 0.24) * 0.52 - (y + 0.735) * 0.855, -0.6 - y); };
const LED = []; // [oszlop, sor, x, y, méret] a sisak egységében
for (let j = -KY; j <= KY; j++) for (let i = -KX; i <= KX; i++) { const x = 0.82 * sin(i * FOK), y = -0.03 - 0.84 * sin(j * FOK); if (kivul(x, y) < -0.05) LED.push([i, j, x, y, Math.cos(i * FOK) * Math.cos(j * FOK)]); }

const MAG = [255, 232, 176]; // a teljes fényű LED közepe: meleg fehér
// Csak a kijelző, a sisak közepéhez igazított vászonra. m: képpont egységenként.
export function ledRajz(g, m, fenyek, szin, halvany = 0.07) {
  const r = (m < 90 ? 0.0200 : 0.0142) * m, uj = Array.from({ length: 6 }, () => new Path2D()), alap = new Path2D();
  LED.forEach(([, , x, y, s], n) => {
    const b = fenyek[n], X = x * m, Y = (KOZEP - y) * m, u = r * (0.55 + 0.45 * s);
    if (b < 0.06) { alap.moveTo(X + u * 0.62, Y); alap.arc(X, Y, u * 0.62, 0, 7); return; }
    const k = Math.min(5, Math.floor(b * 6)); uj[k].moveTo(X + u, Y); uj[k].arc(X, Y, u, 0, 7);
  });
  if (halvany) { g.fillStyle = `rgba(255,240,228,${halvany})`; g.fill(alap); }
  uj.forEach((p, k) => { const b = (k + 0.7) / 6, f = 0.62 * b * b; g.fillStyle = `rgba(${szin.map((c, i) => (c + (MAG[i] - c) * f) | 0).join()},${(0.25 + 0.75 * b).toFixed(2)})`; g.fill(p); });
}
export const fenyKep = (nev, t, hang = 0, pislog = 1) => { const f = ERZELEM[nev].kep; return LED.map(([i, j]) => f(i, j, t, hang, pislog)); };

// A teljes kép: hanghullámok hátul, sisak, a LED-ek és a visszfényük.
// o: { w, h, cx, cy, m, dpr }  a: { ido, hang, szin, fenyek, dol, ero }  kep: { hej, feny }  seged: két segédvászon
export function sisakRajz(g, o, a, kep, seged) {
  const { w, h, cx, cy, m, dpr } = o, t = a.ido, H = a.hang, [c1, c2] = seged, szin = a.szin.map((x) => x | 0).join(), M = EGYSEG * m, S = M * (kep.hej.naturalWidth || 1) / (kep.hej.naturalHeight || 1);
  g.setTransform(dpr, 0, 0, dpr, 0, 0); g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1; g.clearRect(0, 0, w, h);
  const koz = max(4.6, 0.026 * m), szaj = cy + 0.30 * m;
  for (let y = koz / 2, r = 0; y < h; y += koz, r++) {
    const f = (y - szaj) / m, k = Math.exp(-((f / 0.62) ** 2)); g.beginPath();
    for (let x = 0; x <= w + 7; x += 7) { const d = max(0, abs(x - cx) / m - 0.62), b = Math.min(1, d * 1.8) * Math.exp(-d * 0.4) * (0.35 + 0.65 * k); const e = b * ((0.05 + 0.31 * H) * sin(d * 9 - t * 7 + r * 0.35) * sin(d * 2.3 - t * 2.2 + r * 0.12) + 0.05 * a.ero * sin(d * 4 - t * 5 + r * 0.6)); x ? g.lineTo(x, y - e * m) : g.moveTo(x, y - e * m); }
    g.strokeStyle = `rgba(${szin},${(0.12 + 0.62 * k * Math.min(1, 0.4 + H + 0.4 * a.ero)).toFixed(3)})`; g.lineWidth = 0.7 + 0.9 * k * (0.35 + H); g.stroke();
  }
  if (!kep.hej.complete || !kep.hej.naturalWidth) return;
  g.save(); g.translate(cx, cy + 0.9 * m); g.rotate(a.dol * Math.PI / 180); g.translate(0, -0.9 * m);
  g.drawImage(kep.hej, -S / 2, -M / 2, S, M);
  // a LED-ek fénye a héjon, az állapot színében
  if (kep.feny.complete && kep.feny.naturalWidth) {
    const x = c1.getContext('2d'); if (c1.szin !== szin) { c1.width = 480; c1.height = Math.round(480 * M / S); x.drawImage(kep.feny, 0, 0, c1.width, c1.height); x.globalCompositeOperation = 'source-in'; x.fillStyle = `rgb(${szin})`; x.fillRect(0, 0, c1.width, c1.height); x.globalCompositeOperation = 'source-over'; c1.szin = szin; }
    g.globalCompositeOperation = 'lighter'; g.globalAlpha = Math.min(1, 0.55 + 0.45 * a.atlag / 0.16); g.drawImage(c1, -S / 2, -M / 2, S, M); g.globalAlpha = 1;
  }
  // derengés: a kijelző kicsinyített másolata visszanagyítva
  g.globalCompositeOperation = 'lighter';
  const n = 200, k = c2.getContext('2d'); if (c2.width !== n) c2.width = c2.height = n; else { k.setTransform(1, 0, 0, 1, 0, 0); k.clearRect(0, 0, n, n); }
  k.setTransform(1, 0, 0, 1, n / 2, n / 2); ledRajz(k, n / 1.9, a.fenyek, a.szin, 0);
  g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high';
  for (const [e, al] of [[0, 0.40], [0.022, 0.16], [0.055, 0.10]]) { g.globalAlpha = al; for (const [p, q] of e ? [[1, 0], [-1, 0], [0, 1], [0, -1], [0.7, 0.7], [-0.7, 0.7], [0.7, -0.7], [-0.7, -0.7]] : [[0, 0]]) g.drawImage(c2, (-0.95 + p * e) * m, (-0.95 + q * e) * m, 1.9 * m, 1.9 * m); }
  g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
  ledRajz(g, m, a.fenyek, a.szin); g.restore();
}

// beszédszerű hangerő: szótagok és szünetek
export const beszed = (t) => Math.min(1, max(0, sin(t * 1.1) + 0.72) * (0.30 + 0.70 * abs(sin(t * 7.3) * sin(t * 4.1 + 0.6))));

export const SZIN = { hang: [255, 72, 44], gep: [70, 226, 140], claude: [74, 176, 255], var: [255, 172, 52], nincs: [150, 132, 130] };
// Alfréd állapota: melyik érzelem, milyen színnel. Zöld a gép, kék a Claude, borostyán rád vár, szürke nincs kapcsolat.
const ALLAPOT = { kesz: ['nyugodt', 'hang'], helyi: ['dolgozik', 'gep'], claude: ['gondol', 'claude'], var: ['kerdez', 'var'], nincs: ['hiba', 'nincs'], alszik: ['alszik', 'hang'], figyel: ['figyel', 'hang'], beszel: ['beszel', 'hang'] };

// hely(szeles, magas) megmondja, hol és mekkora legyen a sisak a vásznon: { cx, cy, m }
export function sisak(hely) {
  const vaszon = document.createElement('canvas'); vaszon.setAttribute('aria-hidden', 'true');
  const g = vaszon.getContext('2d'), nyugodt = matchMedia('(prefers-reduced-motion: reduce)'), kep = { hej: new Image(), feny: new Image() }, seged = [document.createElement('canvas'), document.createElement('canvas')];
  const most = { szin: [...SZIN.hang], fenyek: fenyKep('nyugodt', 0), dol: 0, ido: 2, hang: 0, ero: 0, atlag: 0.1 };
  let kulso = 0, allapot = 'kesz', atmenet = null, meret = null, kep_ = 0, elozo = 0, pislogas = 0, ora = 0;

  const kell = (t) => atmenet && t < atmenet.meddig ? [atmenet.mi, atmenet.szin] : ALLAPOT[allapot];
  const rajz = () => { if (meret) sisakRajz(g, meret, most, kep, seged); };
  function lep(t) {
    kep_ = 0; if (!vaszon.isConnected || !meret || document.hidden) return;
    if (t - elozo < 30) { kep_ = requestAnimationFrame(lep); return; } // másodpercenként legfeljebb 30 kép
    const dt = Math.min(0.1, (t - elozo) / 1000), [mi, sz] = kell(t); elozo = t; let kesz = true;
    if (atmenet && t >= atmenet.meddig) atmenet = atmenet.utana ? { mi: atmenet.utana, szin: 'hang', meddig: t + 1800 } : null;
    const meg = !!atmenet || ['helyi', 'claude', 'figyel', 'beszel'].includes(allapot);
    if (meg) most.ido += dt;
    const fele = (x, y, k, e = 0.01) => { const u = x + (y - x) * Math.min(1, dt * k); if (abs(y - u) > e) { kesz = false; return u; } return y; };
    most.hang = mi === 'beszel' ? most.hang + (beszed(most.ido) - most.hang) * Math.min(1, dt * 16) : fele(most.hang, allapot === 'figyel' ? kulso : 0, allapot === 'figyel' ? 14 : 7);
    const p = pislogas ? abs((t - pislogas) / 90 - 1) : 1; if (pislogas && t - pislogas > 180) pislogas = 0;
    const cel = fenyKep(mi, most.ido, most.hang, Math.min(1, p)); let ossz = 0;
    most.fenyek = most.fenyek.map((x, i) => { const y = fele(x, cel[i], 15, 0.03); ossz += y; return y; }); most.atlag = ossz / LED.length;
    most.szin = most.szin.map((x, i) => fele(x, SZIN[sz][i], 6, 1.5)); most.dol = fele(most.dol, ERZELEM[mi].dol, 5, 0.05); most.ero = fele(most.ero, meg ? 1 : 0, 4);
    rajz(); if (meg || !kesz || pislogas) kep_ = requestAnimationFrame(lep);
  }
  function indul() {
    if (nyugodt.matches) { const [mi, sz] = ALLAPOT[allapot]; Object.assign(most, { szin: SZIN[sz], fenyek: fenyKep(mi, 2), dol: ERZELEM[mi].dol, hang: 0, ero: 0 }); rajz(); return; }
    if (!kep_) { elozo = performance.now() - 34; kep_ = requestAnimationFrame(lep); }
  }
  kep.hej.onload = kep.feny.onload = () => { rajz(); indul(); }; kep.hej.src = '/sisak.webp'; kep.feny.src = '/sisak-feny.webp';
  new ResizeObserver(() => {
    const w = vaszon.clientWidth, h = vaszon.clientHeight; if (!w || !h) return;
    const dpr = Math.min(devicePixelRatio || 1, 2.5);
    if (!meret || meret.w !== w || meret.h !== h || meret.dpr !== dpr) { meret = { w, h, dpr, ...hely(w, h) }; vaszon.width = Math.round(w * dpr); vaszon.height = Math.round(h * dpr); }
    rajz(); indul();
  }).observe(vaszon);

  const erez = (mi, ezred, utana = '') => { if (nyugodt.matches || allapot === 'nincs') return; atmenet = { mi, szin: 'hang', meddig: performance.now() + ezred, utana }; indul(); };
  return {
    elem: vaszon,
    allit(uj) { if (uj !== allapot) { allapot = uj; indul(); } },
    szint(v) { kulso = v; }, // figyelés közben a hullámok a te hangodat követik
    erez, // rövid érzelem, utána vissza az állapothoz
    szol(szoveg, utana) { erez('beszel', Math.min(5000, 900 + szoveg.length * 22), utana); }, // új válasz: a hosszával arányos ideig beszél, aztán jöhet egy érzelem
    ketyeg() { if (++ora % 7 === 0 && !nyugodt.matches && !kep_ && (allapot === 'kesz' || allapot === 'var') && meret && vaszon.isConnected && !document.hidden) { pislogas = performance.now(); indul(); } },
  };
}
