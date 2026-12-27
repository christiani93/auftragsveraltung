// Service-Worker für Auftragsverwaltung.
// Cached die App-Shell + statische Assets (network-first für Datenrouten).
// Achtung: Daten sind nicht offline editierbar — der PC-Server muss laufen.

const CACHE_NAME = "auftragsverwaltung-v14";
const APP_SHELL = [
  "/static/style.css",
  "/static/icon.svg",
  "/static/manifest.json",
  "https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css",
  "https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(APP_SHELL))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);

  // POSTs etc. nicht anfassen
  if (event.request.method !== "GET") return;

  // Statisches: cache-first
  if (url.pathname.startsWith("/static/") || url.hostname === "cdn.jsdelivr.net") {
    event.respondWith(
      caches.match(event.request).then((hit) => hit || fetch(event.request))
    );
    return;
  }

  // Dynamisches (HTML/Daten): network-first, Fallback auf Cache (z.B. unterwegs ohne WLAN)
  event.respondWith(
    fetch(event.request)
      .then((response) => {
        const copy = response.clone();
        caches.open(CACHE_NAME).then((cache) => cache.put(event.request, copy));
        return response;
      })
      .catch(() => caches.match(event.request))
  );
});

// ----- Web Push -----
self.addEventListener("push", (event) => {
  let data = {};
  try {
    data = event.data ? event.data.json() : {};
  } catch (e) {
    data = { title: "Auftragsverwaltung", body: event.data ? event.data.text() : "" };
  }
  const title = data.title || "Auftragsverwaltung";
  const options = {
    body: data.body || "",
    icon: "/static/icon.svg",
    badge: "/static/icon.svg",
    data: { url: data.url || "/" },
  };
  event.waitUntil(self.registration.showNotification(title, options));
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const url = (event.notification.data && event.notification.data.url) || "/";
  event.waitUntil(
    clients.matchAll({ type: "window", includeUncontrolled: true }).then((cl) => {
      for (const c of cl) {
        if (c.url.includes(url) && "focus" in c) return c.focus();
      }
      if (clients.openWindow) return clients.openWindow(url);
    })
  );
});
