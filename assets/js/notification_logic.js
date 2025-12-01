console.log("🚀 NOTIFICATION LOGIC LOADING...");

// Registrar Service Worker
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/service-worker.js')
            .then(reg => {
                console.log('✅ SW Registered:', reg.scope);
                console.log('✅ SW State:', reg.active ? 'ACTIVE' : 'NOT ACTIVE');
            })
            .catch(err => console.error('❌ SW Error:', err));
    });
} else {
    console.error('❌ Service Workers NOT supported in this browser');
}

// Función global para mostrar notificaciones
window.showMediConnectNotification = function (title, body, options = {}) {
    console.log("🔔 Notification requested:", title, body);
    console.log("🔔 Notification.permission:", Notification.permission);

    if (!('Notification' in window)) {
        console.error("❌ This browser does not support desktop notification");
        alert("Tu navegador no soporta notificaciones");
        return false;
    }

    if (Notification.permission === 'granted') {
        console.log("✅ Permission granted, showing notification...");

        // Intentar usar Service Worker primero (mejor para móviles/PWA)
        if ('serviceWorker' in navigator) {
            navigator.serviceWorker.ready.then(registration => {
                console.log("✅ SW Ready, showing notification via SW...");
                registration.showNotification(title, {
                    body: body,
                    icon: options.icon || '/icon.png',
                    badge: '/icon.png',
                    vibrate: [200, 100, 200],
                    tag: options.tag || 'mediconnect-notification'
                }).then(() => {
                    console.log("✅ Notification shown via SW!");
                }).catch(err => {
                    console.error("❌ SW notification failed:", err);
                    // Fallback
                    new Notification(title, {
                        body: body,
                        icon: options.icon || '/icon.png',
                        vibrate: [200, 100, 200]
                    });
                });
            }).catch(err => {
                console.error("❌ SW not ready:", err);
                // Fallback a notificación normal
                console.log("⚠️ Using fallback notification...");
                new Notification(title, {
                    body: body,
                    icon: options.icon || '/icon.png',
                    vibrate: [200, 100, 200]
                });
            });
        } else {
            // Fallback para navegadores sin SW
            console.log("⚠️ No SW, using direct notification...");
            new Notification(title, {
                body: body,
                icon: options.icon || '/icon.png',
                vibrate: [200, 100, 200]
            });
        }
        return true;
    } else if (Notification.permission === 'default') {
        console.log("⚠️ Permission not granted yet, requesting...");
        Notification.requestPermission().then(p => {
            console.log("📢 Permission result:", p);
            if (p === 'granted') {
                window.showMediConnectNotification(title, body, options);
            }
        });
        return false;
    } else {
        console.error("❌ Notification permission DENIED");
        alert("Las notificaciones están bloqueadas. Habilítalas en la configuración del navegador.");
        return false;
    }
};

// Polling localStorage con logs detallados
console.log("🔄 Starting localStorage polling...");
setInterval(function () {
    try {
        const pending = localStorage.getItem('pending_notification');
        if (pending) {
            const data = JSON.parse(pending);
            console.log("📬 Pending notification found:", data);

            if (Notification.permission === 'granted') {
                console.log("✅ Showing pending notification...");
                window.showMediConnectNotification(data.title, data.body, data);
                localStorage.removeItem('pending_notification');
                console.log("✅ Pending notification cleared");
            } else if (Notification.permission === 'default') {
                console.log("⚠️ Requesting permission for pending notification...");
                Notification.requestPermission().then(p => {
                    console.log("📢 Permission result:", p);
                    if (p === 'granted') {
                        window.showMediConnectNotification(data.title, data.body, data);
                        localStorage.removeItem('pending_notification');
                    }
                });
            } else {
                console.error("❌ Cannot show notification, permission denied");
            }
        }
    } catch (e) {
        console.error("❌ Error in localStorage polling:", e);
    }
}, 1000);

// Request permission on load
if ('Notification' in window && Notification.permission === 'default') {
    console.log("⚠️ Will request permission in 2 seconds...");
    setTimeout(() => {
        console.log("📢 Requesting notification permission...");
        Notification.requestPermission().then(p => {
            console.log("📢 Permission result:", p);
        });
    }, 2000);
}

console.log("✅ NOTIFICATION LOGIC LOADED SUCCESSFULLY");
console.log("📊 Current permission:", Notification.permission);
