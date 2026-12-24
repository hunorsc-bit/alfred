// Csak a felület vázát tárolja, hogy a gép elérhetetlensége esetén is legyen mit mutatni. Adatot soha.
const TAR = 'alfred-vaz-3';
const VAZ = ['/', '/app.js', '/muszer.js', '/stilus.css', '/barlow-latin-400-normal.woff2', '/barlow-latin-600-normal.woff2',
  '/barlow-latin-ext-400-normal.woff2', '/barlow-latin-ext-600-normal.woff2', '/ikon-180.png'];
self.addEventListener('install', (e) => e.waitUntil(caches.open(TAR).then((t) => t.addAll(VAZ)).then(() => self.skipWaiting())));
self.addEventListener('activate', (e) => e.waitUntil(caches.keys()
  .then((k) => Promise.all(k.filter((n) => n !== TAR).map((n) => caches.delete(n)))).then(() => self.clients.claim())));
self.addEventListener('fetch', (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.pathname.startsWith('/api/')) return;
  e.respondWith(fetch(e.request).then((v) => {
    if (v.ok) { const m = v.clone(); caches.open(TAR).then((t) => t.put(e.request, m)); }
    return v;
  }).catch(() => caches.match(e.request)));
});
