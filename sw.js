// Offline support for IELTS Reading on the phone (same-origin reuse of /english-words-dictionary/data.js).
const CACHE = "reading-v1";
const SCOPE = new URL("./", self.location).pathname;

self.addEventListener("install", (ev) => {
  ev.waitUntil(
    caches.open(CACHE)
      .then((c) => c.addAll(["./", "index.html", "manifest.webmanifest", "icon.svg", "icon-192.png", "icon-512.png", "icon-maskable-512.png"]))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (ev) => ev.waitUntil(self.clients.claim()));

function save(req, res) {
  if (res && res.ok) {
    const copy = res.clone();
    caches.open(CACHE).then((c) => c.put(req, copy));
  }
  return res;
}

self.addEventListener("fetch", (ev) => {
  const req = ev.request;
  const url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== location.origin || url.pathname.endsWith(".mp3")) return;
  if (url.pathname.endsWith("/english-words-dictionary/data.js")) {
    ev.respondWith(caches.match(req, { ignoreSearch: true }).then((hit) => {
      const net = fetch(req).then((res) => save(req, res));
      if (hit) { ev.waitUntil(net.catch(() => {})); return hit; }
      return net;
    }));
    return;
  }
  if (!url.pathname.startsWith(SCOPE)) return;
  ev.respondWith(
    fetch(req).then((res) => save(req, res)).catch(() =>
      caches.match(req, { ignoreSearch: true }).then((hit) => hit || caches.match("index.html"))
    )
  );
});
