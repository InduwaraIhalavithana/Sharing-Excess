/* Sharing Excess service worker.
   - Offline: when a page cannot load, show the offline page in the visitor's language.
   - Speed: the site's CSS, scripts, fonts and icons are kept in a cache (their names change with every release).
   - Privacy: pages, photos and anything personal are never stored on the device.
   - Browser notifications (Web Push), and opening the right page on a tap. */
const CACHE = "se-{{ version }}";
const OFFLINE = { en: "/en/offline/", si: "/si/offline/", ta: "/ta/offline/" };
const STATIC = [{% for url in static_urls %}"{{ url }}"{% if not forloop.last %}, {% endif %}{% endfor %}];
const CACHE_STATIC = {{ cache_static|yesno:"true,false" }};

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    // credentials: "omit" so the cached offline pages are the signed-out version, with nothing personal in them.
    await cache.addAll(Object.values(OFFLINE).map((url) => new Request(url, { credentials: "omit" })));
    if (CACHE_STATIC) await cache.addAll(STATIC);
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) if (key !== CACHE) await caches.delete(key);
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  if (request.mode === "navigate") {
    event.respondWith(fetch(request).catch(async () => {
      const lang = (url.pathname.split("/")[1] || "").slice(0, 2);
      return (await caches.match(OFFLINE[lang] || OFFLINE.en)) || Response.error();
    }));
    return;
  }
  if (CACHE_STATIC && url.pathname.startsWith("/static/")) {
    event.respondWith(caches.match(request).then((hit) => hit || fetch(request).then((response) => {
      if (response.ok) { const copy = response.clone(); caches.open(CACHE).then((c) => c.put(request, copy)); }
      return response;
    })));
  }
});

self.addEventListener("push", (event) => {
  let data = {};
  try { data = event.data ? event.data.json() : {}; } catch (e) { data = { title: "Sharing Excess", body: event.data && event.data.text() }; }
  event.waitUntil(self.registration.showNotification(data.title || "Sharing Excess", {
    body: data.body || "",
    icon: "{% static 'img/icon-192.png' %}",
    badge: "{% static 'img/icon-192.png' %}",
    tag: data.tag || "sharing-excess",
    data: { url: data.url || "/" },
  }));
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const url = (event.notification.data && event.notification.data.url) || "/";
  event.waitUntil((async () => {
    const windows = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
    for (const client of windows) {
      if (client.url === url && "focus" in client) return client.focus();
    }
    return self.clients.openWindow(url);
  })());
});
