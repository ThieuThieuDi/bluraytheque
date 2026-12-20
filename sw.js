// Précieux — fonctionnement hors ligne
const SHELL = "pr-shell-v1.15.3";
const IMAGES = "bt-images-v1";
const FILES = ["./", "./index.html", "./fb-10.14.1.js", "./demo.json", "./manifest.webmanifest", "./icon-192.png", "./icon-512.png", "./apple-touch-icon.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(SHELL).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(
    keys.filter(k => k !== SHELL && k !== IMAGES).map(k => caches.delete(k))
  )).then(() => self.clients.claim()));
});

self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET") return;

  // Images : depuis le cache d'abord, puis Internet
  if (url.hostname === "image.tmdb.org" || url.hostname === "images.igdb.com") {
    // Recopie d'une jaquette dans la collection (v1.3) : demande « cors », jamais servie depuis l'ancien cache
    if (e.request.mode === "cors") { e.respondWith(fetch(e.request)); return; }
    e.respondWith(caches.open(IMAGES).then(async c => {
      const hit = await c.match(e.request);
      if (hit) return hit;
      const res = await fetch(e.request);
      if (res.ok || res.type === "opaque") c.put(e.request, res.clone());
      return res;
    }));
    return;
  }

  // Couvertures de la BnF et d'Open Library : gardées seulement si elles existent (une absence répond « erreur 500 »)
  if (url.hostname === "openapi.bnf.fr" || url.hostname === "covers.openlibrary.org") {
    if (e.request.mode === "cors") return;
    e.respondWith(caches.open(IMAGES).then(async c => {
      const hit = await c.match(e.request.url);
      if (hit) return hit;
      const res = await fetch(e.request.url, { mode: "cors", credentials: "omit" });
      if (res.ok) c.put(e.request.url, res.clone());
      return res;
    }));
    return;
  }

  // Jaquettes de la Base Précieux (la clé change à chaque nouvelle image) : depuis le cache d'abord
  if (url.hostname === "precieux-relais.mdieudegard64.workers.dev" && url.pathname.startsWith("/cover/")) {
    e.respondWith(caches.open(IMAGES).then(async c => {
      const hit = await c.match(e.request);
      if (hit) return hit;
      const res = await fetch(e.request);
      if (res.ok || res.type === "opaque") c.put(e.request, res.clone());
      return res;
    }));
    return;
  }

  // Fichiers à nom versionné (Firebase, lecteur de codes-barres) : depuis le cache d'abord
  if (url.origin === location.origin && /\/(fb-10\.14\.1\.js|scan-1\.js|zxing_reader\.wasm)$/.test(url.pathname)) {
    e.respondWith(caches.match(e.request).then(r => r || fetch(e.request)));
    return;
  }

  // Appli : Internet d'abord (pour recevoir les mises à jour), sinon la copie hors ligne
  if (url.origin === location.origin) {
    e.respondWith(fetch(e.request.url, { cache: "no-store" }).then(res => {
      const copy = res.clone();
      caches.open(SHELL).then(c => c.put(e.request, copy));
      return res;
    }).catch(() => caches.match(e.request).then(r => r || caches.match("./index.html"))));
  }
});
