const CACHE_NAME = "guruji-superstore-app-v13";
const PRECACHE_ASSETS = [
  "/static/images/logo.png",
  "/static/images/logo-mark.png",
  "/static/images/icon-192.png",
  "/static/images/icon-512.png",
  "/static/images/favicon.png",
  "/static/css/styles.css"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      return cache.addAll(PRECACHE_ASSETS).catch(() => {});
    }).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))
      )
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Always network-only for live APIs and WebSockets
  if (url.pathname.startsWith("/api/") || url.pathname.startsWith("/ws/") || url.pathname === "/health") {
    return;
  }

  // Network-first for HTML pages and CSS/JS so users always get fresh app state
  if (req.mode === "navigate" || url.pathname.endsWith(".js") || url.pathname.endsWith(".css")) {
    event.respondWith(
      fetch(req)
        .then((resp) => {
          if (resp && resp.status === 200) {
            const copy = resp.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          }
          return resp;
        })
        .catch(async () => {
          const cached = await caches.match(req);
          if (cached) return cached;
          if (req.mode === "navigate") {
            return new Response(
              `<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Guruji Superstore - Offline</title><style>body{font-family:sans-serif;background:#f5f8fc;color:#08254c;display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0;padding:24px;text-align:center}.card{background:#fff;padding:28px;border-radius:18px;max-width:360px;box-shadow:0 8px 24px rgba(8,37,76,0.1)}button{background:#ff5722;color:#fff;border:none;padding:12px 24px;border-radius:12px;font-weight:800;font-size:15px;cursor:pointer;margin-top:14px}</style></head><body><div class="card"><h2>You're Offline</h2><p>Please check your mobile data or Wi-Fi and retry.</p><button onclick="window.location.reload()">Retry Store</button></div></body></html>`,
              { headers: { "Content-Type": "text/html" } }
            );
          }
        })
    );
    return;
  }

  // Cache-first for static brand icons/images
  if (url.pathname.startsWith("/static/images/")) {
    event.respondWith(
      caches.match(req).then((cached) => {
        if (cached) return cached;
        return fetch(req).then((resp) => {
          if (resp && resp.status === 200) {
            const copy = resp.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          }
          return resp;
        });
      })
    );
  }
});
