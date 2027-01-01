/* mehdiaskari.ir — offline cache service worker */
const CACHE = 'mehdiaskari-v65';

const PRECACHE = [
  './',
  './index.html',
  './404.html',
  './blog/',
  './blog/all/',
  './blog/all/index.html',
  './posts.json',
  './blog.css',
  './cover.js',
  './components.css',
  './components.js',
  './lab/lab.css',
  './lab/evm-engine.js',
  './lab/evm/',
  './lab/evm/index.html',
  './lab/evm/app.js',
  './lab/',
  './lab/index.html',
  './lab/wf-engine.js',
  './lab/weight-factor/',
  './lab/weight-factor/index.html',
  './lab/weight-factor/app.js',
  './project-controls/',
  './project-controls/index.html',
  './claude-academy/',
  './claude-academy/index.html',
  './resume/',
  './resume/index.html',
  './resume/Mehdi-Askari-Resume-FA.pdf',
  './resume/Mehdi-Askari-Resume-EN.pdf',
  './assets/apps/expense-ledger-fa.webp',
  './assets/apps/movies-list-fa.webp',
  './assets/apps/pmbok8-offline.webp',
  './assets/apps/arshad-it-offline.webp',
  './assets/apps/fa-invoice.webp',
  './assets/apps/triple-calendar.webp',
  './assets/apps/party-games-fa.webp',
  './fonts/fonts.css',
  './icon.svg',
  './manifest.webmanifest',
  './og-image.png',
  './robots.txt',
  './sitemap.xml',
  './mehdi-askari.vcf',
  './qr-contact.svg',
  './fonts/vazirmatn-arabic.woff2',
  './fonts/vazirmatn-latin.woff2',
  './fonts/ibm-plex-mono-400.woff2',
  './fonts/ibm-plex-mono-600.woff2'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE)
      .then((cache) => cache.addAll(PRECACHE))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;

  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  if (!/^https?:$/.test(url.protocol)) return;

  // same-origin pages: network first, fall back to cache when offline
  if (req.mode === 'navigate') {
    event.respondWith(
      fetch(req)
        .then((res) => {
          // cache only successful page bodies, under their own URL
          if (res && res.ok) {
            const copy = res.clone();
            caches.open(CACHE).then((cache) => cache.put(req, copy));
          }
          return res;
        })
        .catch(() => caches.match(req).then((hit) => hit || caches.match('./index.html')))
    );
    return;
  }

  // same-origin assets: cache first, refresh in the background
  if (url.origin === location.origin) {
    event.respondWith(
      caches.match(req).then((cached) => {
        const refresh = fetch(req)
          .then((res) => {
            if (res && res.ok) {
              const copy = res.clone();
              caches.open(CACHE).then((cache) => cache.put(req, copy));
            }
            return res;
          })
          .catch(() => cached);
        return cached || refresh;
      })
    );
    return;
  }

  // cross-origin (Google Fonts, …): try network, cache opaque responses
  event.respondWith(
    caches.match(req).then((cached) => cached || fetch(req).then((res) => {
      const copy = res.clone();
      caches.open(CACHE).then((cache) => cache.put(req, copy));
      return res;
    }))
  );
});
