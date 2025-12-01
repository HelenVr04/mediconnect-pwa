// Inicialización de notificaciones PWA para MediConnect
// Este archivo debe ser cargado en el index.html de Flet

console.log("🚀 Iniciando sistema de notificaciones PWA...");

// Registrar Service Worker
if ('serviceWorker' in navigator) {
    window.addEventListener('load', function () {
        navigator.serviceWorker.register('/assets/service-worker.js', { scope: '/' })
            .then(function (registration) {
                console.log('✅ Service Worker registrado:', registration.scope);

                // Solicitar permisos después de registrar
                if ('Notification' in window && Notification.permission === 'default') {
                    setTimeout(function () {
                        Notification.requestPermission().then(function (permission) {
                            console.log('📢 Permiso de notificaciones:', permission);
                        });
                    }, 2000);
                }
            })
            .catch(function (error) {
                console.error('❌ Error registrando Service Worker:', error);
            });
    });
} else {
    console.warn('⚠️ Service Workers no soportados');
}

// Función global para mostrar notificaciones
window.showMediConnectNotification = function (title, body, options = {}) {
    console.log("🔔 showMediConnectNotification llamada:", title, body);

    // Opción 1: Service Worker
    if ('serviceWorker' in navigator && navigator.serviceWorker.controller) {
        navigator.serviceWorker.controller.postMessage({
            type: 'SHOW_NOTIFICATION',
            title: title,
            body: body,
            icon: options.icon || '/assets/icons/icon-192.png',
            tag: options.tag || 'cita-' + Date.now(),
            vibrate: options.vibrate || [200, 100, 200]
        });
        console.log("✅ Mensaje enviado al Service Worker");
        return true;
    }

    // Opción 2: Notification API directa
    if ('Notification' in window && Notification.permission === 'granted') {
        try {
            const notification = new Notification(title, {
                body: body,
                icon: options.icon || '/assets/icons/icon-192.png',
                badge: '/assets/icons/icon-192.png',
                vibrate: options.vibrate || [200, 100, 200],
                requireInteraction: false,
                tag: options.tag || 'mediconnect-' + Date.now()
            });
            console.log("✅ Notificación directa mostrada");
            setTimeout(() => notification.close(), 10000);
            return true;
        } catch (error) {
            console.error("❌ Error mostrando notificación:", error);
        }
    } else if ('Notification' in window && Notification.permission === 'default') {
        Notification.requestPermission().then(function (permission) {
            if (permission === 'granted') {
                new Notification(title, {
                    body: body,
                    icon: options.icon || '/assets/icons/icon-192.png',
                    vibrate: options.vibrate || [200, 100, 200]
                });
            }
        });
        return true;
    }

    console.warn("❌ No se pudo mostrar la notificación");
    return false;
};

// Monitorear localStorage para notificaciones pendientes
if (window.localStorage) {
    let lastCheck = null;

    setInterval(function () {
        try {
            const pending = window.localStorage.getItem('pending_notification');

            if (pending && pending !== lastCheck) {
                lastCheck = pending;
                const data = JSON.parse(pending);
                console.log("📬 Notificación pendiente detectada:", data);

                window.showMediConnectNotification(data.title, data.body, {
                    icon: data.icon,
                    tag: data.tag,
                    vibrate: data.vibrate
                });

                window.localStorage.removeItem('pending_notification');
                lastCheck = null;
            }
        } catch (e) {
            console.error("❌ Error procesando notificación:", e);
        }
    }, 500);
}

console.log("✅ Sistema de notificaciones PWA cargado");
