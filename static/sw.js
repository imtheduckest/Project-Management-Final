/* SDU Hub service worker: offline app shell, network-first for the API. */
const CACHE = "sdu-hub-v3";
const SHELL = ["/", "/static/style.css", "/static/app.js", "/manifest.webmanifest", "/static/icons/icon.svg", "/static/icons/icon-192.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  if (url.pathname.startsWith("/api/")) {
    // Network first; cached FAQ/categories/health keep the shell usable offline.
    e.respondWith(fetch(e.request).then((res) => {
      if (res.ok && /\/api\/(faq|categories|health)$/.test(url.pathname)) caches.open(CACHE).then((c) => c.put(e.request, res.clone()));
      return res;
    }).catch(() => caches.match(e.request)));
    return;
  }
  // Stale-while-revalidate for the app shell
  e.respondWith(caches.match(e.request).then((cached) => {
    const network = fetch(e.request).then((res) => { if (res.ok) caches.open(CACHE).then((c) => c.put(e.request, res.clone())); return res; }).catch(() => cached);
    return cached || network;
  }));
});
