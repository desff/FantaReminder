self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(self.clients.claim()));

self.addEventListener("push", e => {
  const d = e.data.json();
  e.waitUntil(self.registration.showNotification(d.titolo, {
    body: d.testo, icon: "icona-192.png", requireInteraction: true, data: { link: d.link },
  }));
});

self.addEventListener("notificationclick", e => {
  e.notification.close();
  e.waitUntil(self.clients.openWindow(e.notification.data.link));
});
