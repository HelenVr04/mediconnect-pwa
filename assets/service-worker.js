const CACHE_NAME = "mediconnect-v4";
const STATIC_ASSETS = [
    "/",
    "/offline.html",
    "/manifest.json",
    "/icon.png",
    "/icons/icon-192.png",
    "/icons/icon-512.png",
    "/js/notification_logic.js"
];

// Instalar y precachear recursos estáticos
self.addEventListener("install", (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME).then((cache) => {
            console.log("[SW] Cacheando recursos estáticos...");
            return cache.addAll(STATIC_ASSETS);
        })
    );
    self.skipWaiting();
});

// Activar y limpiar cachés antiguas
self.addEventListener("activate", (event) => {
    event.waitUntil(
        caches.keys().then((cacheNames) =>
            Promise.all(
                cacheNames.map((name) => {
                    if (name !== CACHE_NAME) {
                        console.log("[SW] Eliminando caché antigua:", name);
                        return caches.delete(name);
                    }
                })
            )
        )
    );
    self.clients.claim();
});

// Estrategia de Caching
self.addEventListener("fetch", (event) => {
    // Ignorar peticiones que no sean GET
    if (event.request.method !== "GET") return;

    const url = new URL(event.request.url);

    // Estrategia para recursos estáticos (imágenes, scripts, estilos)
    // Stale-While-Revalidate
    if (
        url.pathname.match(/\.(js|css|png|jpg|jpeg|gif|ico|json|woff2)$/) ||
        STATIC_ASSETS.includes(url.pathname)
    ) {
        event.respondWith(
            caches.match(event.request).then((cachedResponse) => {
                const fetchPromise = fetch(event.request).then((networkResponse) => {
                    caches.open(CACHE_NAME).then((cache) => {
                        cache.put(event.request, networkResponse.clone());
                    });
                    return networkResponse;
                });
                return cachedResponse || fetchPromise;
            })
        );
        return;
    }

    // Estrategia por defecto para navegación y otras peticiones: Network First, falling back to Cache, then Offline Page
    event.respondWith(
        fetch(event.request)
            .then((response) => {
                // Clonar la respuesta para guardarla en caché
                const responseClone = response.clone();
                caches.open(CACHE_NAME).then((cache) => {
                    cache.put(event.request, responseClone);
                });
                return response;
            })
            .catch(() => {
                // Si falla la red, intentar devolver desde caché
                return caches.match(event.request).then((response) => {
                    if (response) {
                        return response;
                    }
                    // Si no está en caché y es una navegación, mostrar página offline
                    if (event.request.mode === 'navigate') {
                        return caches.match('/offline.html');
                    }
                });
            })
    );
});

// ===== NOTIFICACIONES =====

// Escuchar mensajes desde la aplicación para mostrar notificaciones
self.addEventListener("message", (event) => {
    if (event.data && event.data.type === "SHOW_NOTIFICATION") {
        const { title, body, icon, tag } = event.data;

        self.registration.showNotification(title, {
            body: body,
            icon: icon || "/icon.png",
            badge: "/icon.png",
            vibrate: [200, 100, 200],
            tag: tag || "mediconnect-notification",
            requireInteraction: false,
            data: {
                dateOfArrival: Date.now(),
                primaryKey: tag
            }
        }).catch((error) => {
            console.error("[SW] Error mostrando notificación:", error);
        });
    }
});

// Manejar clics en notificaciones
self.addEventListener("notificationclick", (event) => {
    event.notification.close();

    // Abrir o enfocar la ventana de la app
    event.waitUntil(
        clients.matchAll({ type: "window", includeUncontrolled: true }).then((clientList) => {
            // Si hay una ventana abierta, enfocarla
            for (const client of clientList) {
                if (client.url.includes(self.location.origin) && "focus" in client) {
                    return client.focus();
                }
            }
            // Si no hay ventana abierta, abrir una nueva
            if (clients.openWindow) {
                return clients.openWindow("/");
            }
        })
    );
});
