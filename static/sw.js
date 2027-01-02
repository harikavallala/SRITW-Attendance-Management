const CACHE_NAME = "sritw-attendance-v1";

self.addEventListener("install", event => {
    self.skipWaiting();
});

self.addEventListener("activate", event => {
    event.waitUntil(self.clients.claim());
});

self.addEventListener("fetch", event => {
    if (event.request.method !== "GET") return;

    const url = new URL(event.request.url);

    if (url.origin !== self.location.origin) return;

    if (event.request.mode === "navigate") {
        event.respondWith(
            fetch(event.request).catch(() => {
                return new Response(
                    "You are offline. Please reconnect to the internet.",
                    { headers: { "Content-Type": "text/plain" } }
                );
            })
        );
    }
});