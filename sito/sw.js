self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(self.clients.claim()));

self.addEventListener("push", e => {
  const d = e.data.json();
  e.waitUntil(self.registration.showNotification(d.titolo, {
    body: d.testo, icon: "icona-192.png", requireInteraction: true,
  }));
});

// Apre FantaReminder: da lì il pulsante giallo porta a Leghe FC
// (i browser permettono di aprire un'app solo dopo un tocco nella pagina).
self.addEventListener("notificationclick", e => {
  e.notification.close();
  e.waitUntil((async () => {
    const [aperta] = await self.clients.matchAll({ type: "window" });
    return aperta ? aperta.focus() : self.clients.openWindow("./");
  })());
});
