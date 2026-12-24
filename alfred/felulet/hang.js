// Hang a böngészőben: felvétel, a beszéd elejének és végének felismerése, felolvasás a készülék saját magyar hangjával.
// A beszédből szöveget a Legion Go csinál; a felvétel csak oda megy.
const RATA = 16000, ELO = 0.4, VEGE = 1.1, LEGFELJEBB = 28, VARAS = 8;

let emlek = { felolvas: true, folyamatos: false, hang: '' };
try { emlek = { ...emlek, ...JSON.parse(localStorage.getItem('alfred-hang') || '{}') }; } catch { /* tárhely nélkül az alapértékek élnek */ }
export const hangBeall = (uj) => { if (uj) { emlek = { ...emlek, ...uj }; try { localStorage.setItem('alfred-hang', JSON.stringify(emlek)); } catch { /* csak erre a megnyitásra szól */ } } return emlek; };

// Csak a készüléken futó hang jó: a böngészők távoli hangjai a szöveget kiküldenék egy idegen szerverre.
export const magyarHangok = () => (window.speechSynthesis?.getVoices() || []).filter((v) => /^hu\b/i.test(v.lang) && v.localService);

const hossz = (t) => t.reduce((n, x) => n + x.length, 0);
export function wav(darabok, rata) {
  const be = new Float32Array(hossz(darabok)); let n = 0; for (const d of darabok) { be.set(d, n); n += d.length; }
  const r = rata / RATA, db = Math.floor(be.length / r), ki = new DataView(new ArrayBuffer(44 + db * 2)), ir = (h, s) => [...s].forEach((c, i) => ki.setUint8(h + i, c.charCodeAt(0)));
  ir(0, 'RIFF'); ki.setUint32(4, 36 + db * 2, true); ir(8, 'WAVEfmt '); ki.setUint32(16, 16, true); ki.setUint16(20, 1, true); ki.setUint16(22, 1, true);
  ki.setUint32(24, RATA, true); ki.setUint32(28, RATA * 2, true); ki.setUint16(32, 2, true); ki.setUint16(34, 16, true); ir(36, 'data'); ki.setUint32(40, db * 2, true);
  for (let i = 0; i < db; i++) { // a kihagyott minták átlaga: így a magas hangok nem torzítanak
    const a = Math.floor(i * r), b = Math.max(a + 1, Math.floor((i + 1) * r)); let o = 0; for (let j = a; j < b; j++) o += be[j] || 0;
    ki.setInt16(44 + i * 2, Math.max(-1, Math.min(1, o / (b - a))) * 32767, true);
  }
  return new Blob([ki], { type: 'audio/wav' });
}

// Felolvasható alak: sortörésből szünet, hosszú szövegnek csak az eleje.
export function felolvashato(szoveg) {
  let s = szoveg.replace(/\s*\n+\s*/g, '. ').replace(/([.!?:,])\.\s/g, '$1 ').replace(/[„”"*_#]/g, '').trim();
  if (s.length > 500) s = s.slice(0, Math.max(200, s.lastIndexOf('. ', 480))) + '. A többit a képernyőn látod.';
  return s;
}

// valtozott(mod): ki, figyel, hall, ir, beszel · szint(0..1) · kuld(wav): a felvétel feldolgozása · hiba(szöveg)
export function hangKezelo({ valtozott, szint, kuld, hiba }) {
  let mod = 'ki', ctx, folyam, bemenet, modul, elo = [], darabok = [], zaj = 0.004, hangos = 0, csend = 0, ido = 0, kor = 0, felold;
  const all = (uj) => { if (uj !== mod) { mod = uj; hangos = csend = ido = 0; valtozott(mod); } };

  async function nyit() {
    if (folyam?.active) return;
    if (!navigator.mediaDevices?.getUserMedia) throw new Error('Itt nem érem el a mikrofont. A telefonon a https címen nyisd meg Alfrédot.');
    ctx ??= new (window.AudioContext || window.webkitAudioContext)(); const ebred = ctx.resume();
    try { folyam = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } }); }
    catch (e) { throw new Error(e.name === 'NotFoundError' ? 'Nem találok mikrofont.' : 'Nem kaptam engedélyt a mikrofonhoz. A böngésző beállításaiban adhatod meg.'); }
    await ebred; modul ??= ctx.audioWorklet.addModule('/hang-felvevo.js'); await modul;
    bemenet = ctx.createMediaStreamSource(folyam); const f = new AudioWorkletNode(ctx, 'felvevo'); f.port.onmessage = (e) => darab(e.data); bemenet.connect(f).connect(ctx.destination);
  }
  function zar() { bemenet?.disconnect(); folyam?.getTracks().forEach((s) => s.stop()); bemenet = folyam = null; ctx?.suspend(); elo = []; darabok = []; szint(0); }

  function darab(x) {
    const mp = x.length / ctx.sampleRate; let o = 0; for (const v of x) o += v * v; const e = Math.sqrt(o / x.length);
    if (mod === 'ki' || mod === 'ir') return;
    szint(Math.min(1, e * 9));
    // Az alapzaj gyorsan süllyed, lassan emelkedik: a beszéd nem emeli meg, az állandó háttérzaj igen.
    if (mod !== 'beszel') zaj += (e - zaj) * (e < zaj ? 0.3 : 0.002);
    if (mod === 'hall') {
      darabok.push(x); ido += mp; csend = e > Math.max(zaj * 2.2, 0.009) ? 0 : csend + mp;
      if (csend > VEGE || ido > LEGFELJEBB) lezar();
      return;
    }
    elo.push(x); while (hossz(elo) / ctx.sampleRate > ELO) elo.shift();
    // Felolvasás közben magasabb a küszöb, hogy Alfréd a saját hangját ne vegye közbeszólásnak.
    const kuszob = mod === 'beszel' ? Math.max(zaj * 6, 0.05) : Math.max(zaj * 3, 0.012);
    if (mod === 'figyel') ido += mp;
    hangos = e > kuszob ? hangos + mp : Math.max(0, hangos - mp / 2); // a szótagok közti szünet nem nullázza
    if (hangos > (mod === 'beszel' ? 0.25 : 0.1)) { if (mod === 'beszel') nemul(); darabok = elo; elo = []; all('hall'); }
    else if (mod === 'figyel' && ido > VARAS) { zar(); all('ki'); }
  }
  async function lezar() {
    const felvetel = wav(darabok, ctx.sampleRate), ez = ++kor; darabok = []; if (!emlek.folyamatos) zar(); szint(0); all('ir');
    try { if (!(await kuld(felvetel)) && ez === kor && mod === 'ir') { zar(); all('ki'); } }
    catch (e) { if (ez !== kor) return; hiba(e.message); if (emlek.folyamatos && folyam?.active) all('figyel'); else { zar(); all('ki'); } }
  }
  function nemul() { felold?.(); felold = null; window.speechSynthesis?.cancel(); }

  return {
    mod: () => mod,
    async indul() { // gombnyomásból kell hívni: az iPhone csak így ad mikrofont és hangot
      kor++; nemul(); hiba('');
      if (window.speechSynthesis && emlek.felolvas) speechSynthesis.speak(new SpeechSynthesisUtterance(''));
      try { await nyit(); elo = []; darabok = []; all('figyel'); } catch (e) { zar(); all('ki'); hiba(e.message); }
    },
    kesz() { if (mod === 'hall') lezar(); else this.leall(); }, // koppintás beszéd közben: ne várja ki a szünetet
    leall() { kor++; nemul(); zar(); all('ki'); },
    async mond(szoveg) { // igazat ad vissza, ha volt mivel felolvasni
      const v = magyarHangok().find((x) => x.name === emlek.hang) || magyarHangok()[0], ez = kor;
      if (v && emlek.felolvas) {
        all('beszel');
        for (const m of felolvashato(szoveg).match(/(?:\d[.:]|[^.!?])+[.!?]*\s*/g) || []) {
          if (mod !== 'beszel' || ez !== kor) break;
          await new Promise((jo) => { felold = jo; const u = new SpeechSynthesisUtterance(m); u.voice = v; u.lang = 'hu-HU'; u.onend = u.onerror = jo; speechSynthesis.speak(u); });
        }
      }
      if (ez === kor && (mod === 'beszel' || mod === 'ir')) { if (emlek.folyamatos && folyam?.active) all('figyel'); else { zar(); all('ki'); } }
      return !!v;
    },
  };
}
