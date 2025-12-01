// Función global para mostrar notificaciones
window.showMediConnectNotification = function (title, body) {
    console.log("showMediConnectNotification llamada:", title, body);

    // Opción 1: Usar Service Worker si está disponible
    if ('serviceWorker' in navigator && navigator.serviceWorker.controller) {
        navigator.serviceWorker.controller.postMessage({
            type: 'SHOW_NOTIFICATION',
            title: title,
            body: body,
            icon: '/icons/icon-192.png', // Ajustado path
            tag: 'cita-' + Date.now()
        });
        console.log("Mensaje enviado al Service Worker");
        return true;
    }

    // Opción 2: Usar Notification API directamente
    if ('Notification' in window) {
        if (Notification.permission === 'granted') {
            new Notification(title, {
                body: body,
                icon: '/icons/icon-192.png',
                vibrate: [200, 100, 200],
                requireInteraction: false
            });
            console.log("Notificación directa mostrada");
            return true;
        } else if (Notification.permission === 'default') {
            Notification.requestPermission().then(function (permission) {
                if (permission === 'granted') {
                    new Notification(title, {
                        body: body,
                        icon: '/icons/icon-192.png',
                        vibrate: [200, 100, 200]
                    });
                    console.log("Notificación mostrada después de pedir permiso");
                }
            });
            return true;
        }
    }

    console.warn("No se pudo mostrar la notificación");
    return false;
};

// Solicitar permiso al cargar
if ('Notification' in window && Notification.permission === 'default') {
    Notification.requestPermission().then(function (permission) {
        console.log("Permiso de notificaciones:", permission);
    });
}

// Monitorear client_storage para nuevas notificaciones
if (window.localStorage) {
    setInterval(function () {
        const pendingNotif = window.localStorage.getItem('pending_notification');
        if (pendingNotif) {
            try {
                const data = JSON.parse(pendingNotif);
                window.showMediConnectNotification(data.title, data.body);
                window.localStorage.removeItem('pending_notification');
            } catch (e) {
                console.error("Error procesando notificación pendiente:", e);
            }
        }
    }, 1000); // Revisar cada segundo
}

console.log("MediConnect Notification Bridge cargado");
