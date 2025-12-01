// MediConnect Browser Notification Bridge
console.log("🚀 MediConnect Notification Bridge Loading...");

// Request notification permission on load
if ('Notification' in window && Notification.permission === 'default') {
    setTimeout(() => {
        Notification.requestPermission().then(permission => {
            console.log("📢 Notification permission:", permission);
            if (permission === 'granted') {
                new Notification("MediConnect", {
                    body: "¡Notificaciones activadas correctamente!",
                    icon: '/icon.png'
                });
            }
        });
    }, 2000);
}

// Poll localStorage for pending notifications
setInterval(function () {
    try {
        const pending = localStorage.getItem('pending_notification');
        if (pending) {
            const data = JSON.parse(pending);
            console.log("📬 Pending notification found:", data);

            if ('Notification' in window) {
                if (Notification.permission === 'granted') {
                    console.log("✅ Showing browser notification...");
                    new Notification(data.title, {
                        body: data.body,
                        icon: '/icon.png',
                        badge: '/icon.png',
                        vibrate: [200, 100, 200],
                        requireInteraction: false
                    });
                    localStorage.removeItem('pending_notification');
                    console.log("✅ Notification shown and cleared!");
                } else if (Notification.permission === 'default') {
                    console.log("⚠️ Requesting permission...");
                    Notification.requestPermission().then(p => {
                        if (p === 'granted') {
                            new Notification(data.title, {
                                body: data.body,
                                icon: '/icon.png'
                            });
                            localStorage.removeItem('pending_notification');
                        }
                    });
                } else {
                    console.error("❌ Notification permission denied");
                    localStorage.removeItem('pending_notification');
                }
            }
        }
    } catch (e) {
        console.error("❌ Notification error:", e);
    }
}, 1000);

console.log("✅ MediConnect Notification Bridge Ready");
console.log("📊 Current permission:", Notification.permission);
