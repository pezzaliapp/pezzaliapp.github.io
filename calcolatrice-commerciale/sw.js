// Uso offline. A ogni modifica dei file dell'app, aumentare VERSIONE.
// Cancella solo le proprie cache: sul dominio ci sono altre app.
const VERSIONE='ccom-1.0.0';
const FILE=['./','manifest.webmanifest','archivo.woff2','icons/icon.svg','icons/icon-192.png','icons/icon-512.png','icons/icon-maskable-512.png','icons/apple-touch-icon.png'];
self.addEventListener('install',e=>e.waitUntil(caches.open(VERSIONE).then(c=>c.addAll(FILE.map(f=>new Request(f,{cache:'reload'}))))));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n.startsWith('ccom-')&&n!==VERSIONE).map(n=>caches.delete(n)))).then(()=>self.clients.claim())));
self.addEventListener('message',e=>{if(e.data==='aggiorna')self.skipWaiting()});
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET'||new URL(r.url).origin!==location.origin)return;
 e.respondWith(caches.open(VERSIONE).then(async c=>(r.mode==='navigate'?await c.match('./'):await c.match(r,{ignoreSearch:true}))||fetch(r)))});
