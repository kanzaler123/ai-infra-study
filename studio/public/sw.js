/* AI Infra x Agent Infra Study Studio — Versioned Offline-First Service Worker */
const BUILD_VERSION = '__STUDIO_BUILD_VERSION__';
const CACHE_PREFIX = 'ai-infra-studio-';
const CACHE_NAME = `${CACHE_PREFIX}${BUILD_VERSION}`;

const CORE_PRECACHE = [
  './',
  './index.html',
  `./styles.css?v=${BUILD_VERSION}`,
  `./app.js?v=${BUILD_VERSION}`,
  './data/workspace.json',
];

function scopeUrl(rel) {
  return new URL(rel, self.registration.scope).href;
}

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches
      .open(CACHE_NAME)
      .then((cache) => cache.addAll(CORE_PRECACHE.map(scopeUrl)))
      .catch(() => {})
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((k) => k.startsWith(CACHE_PREFIX) && k !== CACHE_NAME)
            .map((k) => caches.delete(k))
        )
      )
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  const scopePath = new URL(self.registration.scope).pathname;
  if (!url.pathname.startsWith(scopePath)) return;

  const relPath = url.pathname.slice(scopePath.length);
  if (relPath.startsWith('api/') || relPath === 'sw.js') return;

  // Immutable vendor bundles (KaTeX fonts/CSS, hljs styles, Mermaid): Cache-First
  if (relPath.startsWith('vendor/')) {
    event.respondWith(
      caches.open(CACHE_NAME).then(async (cache) => {
        const hit = await cache.match(req);
        if (hit) return hit;
        const fresh = await fetch(req);
        if (fresh && fresh.ok) cache.put(req, fresh.clone());
        return fresh;
      })
    );
    return;
  }

  const isNavigation = req.mode === 'navigate';
  const isAppShell =
    isNavigation ||
    relPath === '' ||
    relPath === 'index.html' ||
    relPath.endsWith('.css') ||
    relPath.endsWith('.js');
  const cacheKey = isNavigation ? scopeUrl('./index.html') : req;

  // App shell (HTML/CSS/JS): Network-First so new deployments take effect immediately, with offline cache fallback
  if (isAppShell) {
    event.respondWith(
      caches.open(CACHE_NAME).then(async (cache) => {
        try {
          const fresh = await fetch(req);
          if (fresh && fresh.ok) {
            cache.put(cacheKey, fresh.clone());
          }
          return fresh;
        } catch {
          const cached = await cache.match(cacheKey);
          if (cached) return cached;
          return new Response('Offline', { status: 503, statusText: 'Offline' });
        }
      })
    );
    return;
  }

  // Pre-rendered static data JSON: Stale-While-Revalidate (0-RTT local hit + background refresh)
  event.respondWith(
    caches.open(CACHE_NAME).then(async (cache) => {
      const cached = await cache.match(cacheKey);
      const networkPromise = fetch(req)
        .then((fresh) => {
          if (fresh && fresh.ok) {
            cache.put(cacheKey, fresh.clone());
          }
          return fresh;
        })
        .catch(() => null);

      if (cached) {
        event.waitUntil(networkPromise);
        return cached;
      }

      const fresh = await networkPromise;
      if (fresh) return fresh;
      return new Response('Offline', { status: 503, statusText: 'Offline' });
    })
  );
});
