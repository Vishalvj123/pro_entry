const CACHE_NAME = "proentry-v8";

/* =========================
   FILES TO PRE-CACHE
========================= */
const STATIC_ASSETS = [
  "/",
  "/dashboard/",
  "/goods/add/",
  "/goods/items/",
  "/goods/kanban/",
  "/offline/",

  "/static/manifest.json",
  "/static/icons/sdt_3.png",
  "/static/icons/sdt_3_copy.png"
];

/* =========================
   INSTALL
========================= */
self.addEventListener("install", event => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => cache.addAll(STATIC_ASSETS))
  );
  self.skipWaiting();
});

/* =========================
   ACTIVATE
========================= */
self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys().then(keys =>
      Promise.all(
        keys
          .filter(key => key !== CACHE_NAME)
          .map(key => caches.delete(key))
      )
    )
  );
  self.clients.claim();
});

/* =========================
   FETCH
========================= */
self.addEventListener("fetch", event => {

  // Only handle GET requests
  if (event.request.method !== "GET") return;

  const requestUrl = new URL(event.request.url);

  // ❌ Skip API calls completely
  if (requestUrl.pathname.startsWith("/api/")) return;

  /* ======================================
     HTML NAVIGATION (NETWORK FIRST)
  ====================================== */
  if (event.request.mode === "navigate") {

    event.respondWith(
      fetch(event.request)
        .then(response => {
          const copy = response.clone();
          caches.open(CACHE_NAME).then(cache => {
            cache.put(event.request, copy);
          });
          return response;
        })
        .catch(() => {
          return caches.match(event.request)
            .then(cached => cached || caches.match("/offline/"));
        })
    );

    return;
  }

  /* ======================================
     STATIC FILES (CACHE FIRST)
  ====================================== */
  event.respondWith(
    caches.match(event.request)
      .then(cachedResponse => {

        if (cachedResponse) {
          return cachedResponse;
        }

        return fetch(event.request)
          .then(networkResponse => {
            return caches.open(CACHE_NAME).then(cache => {
              cache.put(event.request, networkResponse.clone());
              return networkResponse;
            });
          });
      })
      .catch(() => {
        return null;
      })
  );

});

// const CACHE_NAME = "proentry-v7";

// /* =========================
//    FILES TO PRE-CACHE
// ========================= */
// const STATIC_ASSETS = [
//   "/",
//   "/dashboard/",
//   "/goods/add/",
//   "/goods/items/",
//   "/goods/kanban/",
//   "/offline/",

//   "/static/manifest.json",
//   "/static/icons/sdt_3.png",
//   "/static/icons/sdt_3_copy.png"
// ];

// /* =========================
//    INSTALL
// ========================= */
// self.addEventListener("install", event => {
//   event.waitUntil(
//     caches.open(CACHE_NAME)
//       .then(cache => cache.addAll(STATIC_ASSETS))
//   );
//   self.skipWaiting();
// });

// /* =========================
//    ACTIVATE
// ========================= */
// self.addEventListener("activate", event => {
//   event.waitUntil(
//     caches.keys().then(keys =>
//       Promise.all(
//         keys.map(key => {
//           if (key !== CACHE_NAME) {
//             return caches.delete(key);
//           }
//         })
//       )
//     )
//   );
//   self.clients.claim();
// });

// /* =========================
//    FETCH
// ========================= */
// self.addEventListener("fetch", event => {

//   if (event.request.method !== "GET") return;

//   const requestUrl = new URL(event.request.url);
//   const acceptHeader = event.request.headers.get("accept");

//   // ❌ Never cache API calls
//   if (requestUrl.pathname.startsWith("/api/")) return;

//   /* ======================================
//      HTML NAVIGATION (CACHE FIRST)
//   ====================================== */
//   if (acceptHeader && acceptHeader.includes("text/html")) {

//     event.respondWith(
//       caches.match(event.request).then(cachedResponse => {

//         // ✅ If page already cached → load instantly
//         if (cachedResponse) {
//           return cachedResponse;
//         }

//         // Otherwise fetch from network & cache it
//         return fetch(event.request)
//           .then(networkResponse => {
//             return caches.open(CACHE_NAME).then(cache => {
//               cache.put(event.request, networkResponse.clone());
//               return networkResponse;
//             });
//           })
//           .catch(() => {
//             // If completely offline and not cached
//             return caches.match("/dashboard/");
//           });

//       })
//     );

//     return;
//   }

//   /* ======================================
//      STATIC FILES (CACHE FIRST + UPDATE)
//   ====================================== */
//   event.respondWith(
//     caches.match(event.request).then(cachedResponse => {

//       const fetchPromise = fetch(event.request)
//         .then(networkResponse => {
//           caches.open(CACHE_NAME).then(cache => {
//             cache.put(event.request, networkResponse.clone());
//           });
//           return networkResponse;
//         })
//         .catch(() => cachedResponse);

//       return cachedResponse || fetchPromise;
//     })
//   );

// });
