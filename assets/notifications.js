// Funciones globales para notificaciones del navegador
window.mediconnectNotifications = {
    // Solicitar permiso para notificaciones
    requestPermission: function () {
        if (!("Notification" in window)) {
            console.log("Este navegador no soporta notificaciones");
            return Promise.resolve("unsupported");
        }

        return Notification.requestPermission().then(function (permission) {
            console.log("Permiso de notificación:", permission);
            return permission;
        });
    },

    // Mostrar notificación
    show: function (title, body, icon) {
        if (!("Notification" in window)) {
            console.log("Notificaciones no soportadas");
            return false;
        }

        if (Notification.permission === "granted") {
            new Notification(title, {
                body: body,
                icon: icon || "/icon.png",
                badge: "/icon.png",
                vibrate: [200, 100, 200],
                requireInteraction: false
            });
            return true;
        } else if (Notification.permission !== "denied") {
            Notification.requestPermission().then(function (permission) {
                if (permission === "granted") {
                    new Notification(title, {
                        body: body,
                        icon: icon || "/icon.png",
                        badge: "/icon.png",
                        vibrate: [200, 100, 200]
                    });
                }
            });
        }
        return false;
    }
};

console.log("MediConnect Notifications loaded");
