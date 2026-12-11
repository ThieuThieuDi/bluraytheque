// Précieux — relais (Cloudflare Worker, gratuit)
// Sert d'intermédiaire entre l'appli et DVDFr : l'iPhone ne peut pas envoyer la « signature » (User-Agent) que DVDFr exige.
// N'accepte que l'appli Précieux et seulement les adresses ci-dessous.
const APP = "https://thieuthieudi.github.io";
const UA = "Precieux/1.0 (collection personnelle)";
const IMG_HOSTS = ["dvdfr.com", "www.dvdfr.com", "images.static-bluray.com"];

export default {
  async fetch(req) {
    const cors = { "Access-Control-Allow-Origin": APP, "Access-Control-Allow-Methods": "GET", "Vary": "Origin" };
    if (req.method === "OPTIONS") return new Response(null, { headers: cors });
    const path = new URL(req.url).pathname;
    if (path === "/" || path === "") return new Response("Précieux — relais en marche ✓", { headers: { "Content-Type": "text/plain; charset=utf-8" } });
    if (req.method !== "GET" || req.headers.get("Origin") !== APP) return new Response("Accès réservé à Précieux", { status: 403 });
    const u = new URL(req.url), p = u.searchParams;
    let target;
    if (u.pathname === "/ean") {
      const code = (p.get("code") || "").replace(/\D/g, "");
      if (code.length < 8 || code.length > 14) return new Response("Code-barres invalide", { status: 400, headers: cors });
      target = "https://www.dvdfr.com/api/search.php?gencode=" + code;
    } else if (u.pathname === "/titre") {
      const t = (p.get("q") || "").slice(0, 100).trim();
      if (!t) return new Response("Titre manquant", { status: 400, headers: cors });
      target = "https://www.dvdfr.com/api/search.php?title=" + encodeURIComponent(t);
    } else if (u.pathname === "/fiche") {
      const id = (p.get("id") || "").replace(/\D/g, "");
      if (!id) return new Response("Fiche manquante", { status: 400, headers: cors });
      target = "https://www.dvdfr.com/api/dvd.php?id=" + id;
    } else if (u.pathname === "/image") {
      let img; try { img = new URL(p.get("url") || ""); } catch (e) { return new Response("Adresse invalide", { status: 400, headers: cors }); }
      if (img.protocol !== "https:" && img.protocol !== "http:") return new Response("Adresse invalide", { status: 400, headers: cors });
      if (!IMG_HOSTS.includes(img.hostname)) return new Response("Site non autorisé", { status: 403, headers: cors });
      target = img.href;
    } else {
      return new Response("Précieux — relais en marche ✓", { headers: cors });
    }
    const r = await fetch(target, { headers: { "User-Agent": UA }, cf: { cacheTtl: 86400, cacheEverything: true } });
    const h = new Headers(cors);
    h.set("Content-Type", r.headers.get("Content-Type") || "text/plain; charset=utf-8");
    h.set("Cache-Control", "public, max-age=86400");
    return new Response(r.body, { status: r.status, headers: h });
  }
};
