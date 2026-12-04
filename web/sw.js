// 앱 껍데기는 미리 저장해 두고, 쿠폰 자료는 늘 새로 받되 끊겼을 때만 저장본을 쓴다.
const 판 = "coupon-shell-v1";
const 껍데기 = ["./", "index.html", "style.css", "app.js", "manifest.webmanifest", "icons/icon-192.png", "icons/icon-512.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(판).then((c) => c.addAll(껍데기)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys().then((키들) => Promise.all(키들.filter((k) => k !== 판).map((k) => caches.delete(k)))).then(() => self.clients.claim())
  );
});
self.addEventListener("fetch", (e) => {
  const 주소 = new URL(e.request.url);
  if (e.request.method !== "GET" || 주소.origin !== location.origin) return;
  if (주소.pathname.endsWith("/data/coupons.json")) {
    e.respondWith(
      fetch(e.request)
        .then((응답) => {
          const 사본 = 응답.clone();
          caches.open(판).then((c) => c.put(e.request, 사본));
          return 응답;
        })
        .catch(() => caches.match(e.request))
    );
    return;
  }
  e.respondWith(caches.match(e.request).then((저장) => 저장 || fetch(e.request)));
});
