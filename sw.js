// Précieux — fonctionnement hors ligne
const SHELL = "pr-shell-v2.3";
const IMAGES = "bt-images-v1", CARDS = "pr-cartes-v1", CIMG = "pr-cartes-img-v1", LIMG = "pr-lego-img-v1";
/* Au plus 3 000 images de cartes gardées, les plus anciennes partent */
async function trim(c, max = 3000) { const k = await c.keys(); for (const r of k.slice(0, Math.max(0, k.length - max))) await c.delete(r); }
/* v1.28 : outils à nom versionné, gardés d'une mise à jour à l'autre. Le lecteur de codes-barres n'était gardé nulle part : sans réseau, le scanner ne s'ouvrait pas. */
const TOOLS = "pr-outils-v1", NEED = "./fb-10.14.1-2.js", MORE = ["./scan-1.js", "./zxing_reader.wasm"];
const FILES = ["./", "./index.html", "./carte-vue.js", "./geist-1.woff2", "./demo.json", "./manifest.webmanifest", "./icon-192.png", "./icon-512.png", "./apple-touch-icon.png", "./bgg.svg"];

self.addEventListener("install", e => {
  e.waitUntil(Promise.all([caches.open(SHELL).then(c => c.addAll(FILES)), caches.open(TOOLS).then(async c => { if (!(await c.match(NEED))) await c.add(NEED); })]).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(
    keys.filter(k => ![SHELL, TOOLS, IMAGES, CARDS, CIMG, LIMG, "pr-vue-v1"].includes(k)).map(k => caches.delete(k))
  )).then(() => self.clients.claim()));
  // Le lecteur (1 Mo), en arrière-plan : une coupure ici ne gêne ni l'installation ni l'appli
  caches.open(TOOLS).then(async c => { for (const f of MORE) if (!(await c.match(f))) await c.add(f); }).catch(() => {});
});

self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET") return;

  // Images : depuis le cache d'abord, puis Internet
  if (url.hostname === "image.tmdb.org" || url.hostname === "images.igdb.com" || url.hostname === "cf.geekdo-images.com") {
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

  // Couvertures de la BnF et d'Open Library, pochettes de disques (v1.24) : gardées seulement si elles existent (une absence répond « erreur »)
  if (url.hostname === "openapi.bnf.fr" || url.hostname === "covers.openlibrary.org" || url.hostname === "coverartarchive.org") {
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

  // v1.25 : catalogue des sets LEGO, v1.26 : catalogue des figurines, v1.27 : listes d'objets — la copie du téléphone d'abord (ils changent une ou deux fois par semaine), renouvelée en arrière-plan après un jour. « reload » : copie ignorée (abîmée).
  const cata = (url.hostname === "cdn.jsdelivr.net" || url.hostname === "raw.githubusercontent.com") && /\/bluraytheque[@/](lego|figurines|objets)\/(.*)$/.exec(url.pathname);
  if (cata) {
    e.respondWith(caches.open(CARDS).then(async c => {
      const key = `/cartes/${cata[1]}/${cata[2]}`, hit = await c.match(key);
      const get = async () => { const res = await fetch(e.request); if (!res.ok) return res; const b = await res.blob(), h = { "content-type": "application/json", "x-le": String(Date.now()) }; c.put(key, new Response(b, { headers: h })).catch(() => {}); return new Response(b, { headers: h }); };
      if (hit && e.request.cache !== "reload") { if (!(Date.now() - Number(hit.headers.get("x-le")) < 864e5)) e.waitUntil(get().catch(() => {})); return hit; }
      try { const res = await get(); return res.ok || !hit ? res : hit; } catch (err) { if (hit) return hit; throw err; }
    }));
    return;
  }
  // Photos des sets : affichées depuis Rebrickable, gardées une fois vues (1 500 au plus), jamais téléchargées d'avance
  if (url.hostname === "cdn.rebrickable.com" && e.request.destination === "image") {
    e.respondWith(caches.open(LIMG).then(async c => {
      const hit = await c.match(e.request.url); if (hit) return hit;
      const res = await fetch(e.request); if (res.ok || res.type === "opaque") { c.put(e.request.url, res.clone()).catch(() => {}); if (Math.random() < .03) trim(c, 1500).catch(() => {}); } return res;
    }));
    return;
  }

  // v1.16 : catalogue de cartes — Internet d'abord (il change chaque jour), sinon la dernière copie
  if ((url.hostname === "cdn.jsdelivr.net" || url.hostname === "raw.githubusercontent.com") && url.pathname.includes("/bluraytheque") && !/\/v\//.test(url.pathname)) {
    e.respondWith(caches.open(CARDS).then(async c => {
      const key = url.pathname.replace(/^.*\/bluraytheque[@/][^/]+\//, "");
      try { const res = await fetch(e.request); if (res.ok) c.put("/cartes/" + key, res.clone()); return res; }
      catch (err) { const hit = await c.match("/cartes/" + key); if (hit) return hit; throw err; }
    }));
    return;
  }
  // Images de cartes : gardées sur le téléphone une fois vues (les sites demandent de ne pas les recharger sans cesse)
  if (e.request.destination === "image" && ["assets.tcgdex.net", "cards.scryfall.io", "tcgplayer-cdn.tcgplayer.com", "optcgapi.com", "api.lorcana.ravensburger.com", "cmsassets.rgpub.io"].includes(url.hostname)) {
    e.respondWith(caches.open(CIMG).then(async c => {
      const hit = await c.match(e.request); if (hit) return hit;
      let res; try { res = await fetch(e.request.url, { mode: "cors", credentials: "omit" }); } catch (err) { return fetch(e.request); }   // site sans partage : affichée, pas gardée
      if (res.ok) { c.put(e.request, res.clone()).catch(() => {}); if (Math.random() < .02) trim(c); } return res;
    }));
    return;
  }

  // Jaquettes de la Base Précieux (la clé change à chaque nouvelle image) : depuis le cache d'abord
  if (url.hostname === "precieux-relais.mdieudegard64.workers.dev" && /^\/(cover|bimg)\//.test(url.pathname)) {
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
  if (url.origin === location.origin && /\/(fb-10\.14\.1-2\.js|scan-1\.js|zxing_reader\.wasm)$/.test(url.pathname)) {
    e.respondWith(caches.open(TOOLS).then(async c => {
      const hit = await c.match(e.request.url); if (hit) return hit;
      const res = await fetch(e.request.url); if (res.ok) c.put(e.request.url, res.clone()).catch(() => {}); return res;
    }));
    return;
  }

  // Appli : Internet d'abord (pour recevoir les mises à jour), sinon la copie hors ligne.
  // v1.28 : au plus 3,5 s d'attente quand une copie existe (réseau très faible en magasin : l'appli restait blanche jusqu'à la fin du délai). La nouvelle version finit d'arriver derrière, pour la fois suivante.
  if (url.origin === location.origin) {
    const net = fetch(e.request.url, { cache: "no-store" }).then(res => {
      if (res.ok) { const copy = res.clone(); caches.open(SHELL).then(c => c.put(e.request, copy)).catch(() => {}); }   // une page d'erreur du site ne remplace jamais la bonne copie
      return res;
    });
    const mine = () => caches.match(e.request).then(r => r || (e.request.mode === "navigate" ? caches.match("./index.html") : undefined));
    e.waitUntil(net.catch(() => {}));
    e.respondWith(Promise.race([net.catch(() => null), new Promise(ok => setTimeout(ok, 3500))]).then(async res => {
      if (res && res.ok) return res;
      const hit = await mine(); if (hit) return hit;
      return res || net;
    }));
  }
});
