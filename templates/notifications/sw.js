/* Sharing Excess service worker: shows browser notifications (Web Push) and opens the right page on a tap.
   Offline pages and caching arrive with the installable app in Phase 7. */
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));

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
