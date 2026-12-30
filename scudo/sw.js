const CACHE = 'scudo-v1';
const SHELL = ['./', './index.html', './manifest.webmanifest', './icon/scudo-192.png', './icon/scudo-512.png', './icon/apple-touch-icon.png', './avvisi.json'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

// Sullo stesso dominio ci sono altre app: si cancellano solo le vecchie cache di Scudo.
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k.startsWith('scudo-v') && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin) return;
  // Avvisi e pagina: prima la rete (per avere la versione più nuova), poi la copia salvata se sei offline.
  const networkFirst = url.pathname.endsWith('avvisi.json') || e.request.mode === 'navigate' || url.pathname.endsWith('index.html');
  if (networkFirst) {
    e.respondWith(
      fetch(e.request).then(r => {
        const copy = r.clone();
        caches.open(CACHE).then(c => c.put(e.request, copy));
        return r;
      }).catch(() => caches.match(e.request).then(r => r || caches.match('./index.html')))
    );
    return;
  }
  e.respondWith(caches.match(e.request).then(r => r || fetch(e.request)));
});
