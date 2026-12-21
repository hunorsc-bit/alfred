// Alfréd csapatkézikönyv: ki/kezikonyv.html → ki/Alfred-csapatkezikonyv-<build>.pdf
// Előtte: python docs/csapat/build.py   ·   Playwright: a11y/node_modules (cd a11y && npm ci)
const path = require('path');
const fs = require('fs');
const { chromium } = require(path.join(__dirname, '..', '..', 'a11y', 'node_modules', 'playwright'));

(async () => {
  const ki = path.join(__dirname, 'ki');
  const build = fs.readFileSync(path.join(ki, 'build.txt'), 'utf8').trim();
  const out = process.argv[2] || path.join(ki, `Alfred-csapatkezikonyv-${build}.pdf`);
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.goto('file://' + path.join(ki, 'kezikonyv.html'), { waitUntil: 'networkidle' });
  const st = 'font-size:7pt;color:#8a99a6;width:100%;padding:0 16mm;font-family:sans-serif';
  await p.pdf({
    path: out, format: 'A4', printBackground: true, displayHeaderFooter: true,
    headerTemplate: `<div style="${st}">Alfréd – csapatkézikönyv · ${build} · belső használatra</div>`,
    footerTemplate: `<div style="${st};text-align:right"><span class="pageNumber"></span> / <span class="totalPages"></span></div>`,
    margin: { top: '18mm', bottom: '18mm', left: '16mm', right: '16mm' },
  });
  await b.close();
  console.log('PDF:', out);
})();
