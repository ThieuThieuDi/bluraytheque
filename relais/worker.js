// Précieux — relais et Base Précieux partagée (Cloudflare Worker + base D1 liée sous le nom DB)
// Une fiche par code-barres (EAN), partagée par tous les utilisateurs de Précieux.
// Lecture : libre pour l'appli. Écriture : seulement avec un compte Précieux (jeton Firebase vérifié).
const APP = "https://thieuthieudi.github.io";
const FB_PROJECT = "obsede-5a870";
const JWKS_URL = "https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com";
const MAX_PER_DAY = 200;
const MAX_COVER = 400000;
const FORMATS = ["dvd", "bd", "4k"];
const BOXES = ["standard", "steelbook", "digibook", "mediabook", "collector", "coffret"];

const SCHEMA = [
  "CREATE TABLE IF NOT EXISTS editions (ean TEXT PRIMARY KEY, title TEXT, tmdb TEXT, format TEXT, box TEXT, label TEXT, publisher TEXT, discs TEXT, year INTEGER, cover TEXT, status TEXT DEFAULT 'a_verifier', source TEXT DEFAULT 'user', created_by TEXT, created_at INTEGER, updated_at INTEGER, confirms INTEGER DEFAULT 0)",
  "CREATE TABLE IF NOT EXISTS covers (key TEXT PRIMARY KEY, mime TEXT, data TEXT, w INTEGER, h INTEGER, created_by TEXT, created_at INTEGER)",
  "CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY AUTOINCREMENT, ean TEXT, uid TEXT, action TEXT, data TEXT, at INTEGER)",
  "CREATE TABLE IF NOT EXISTS confirms (ean TEXT, uid TEXT, at INTEGER, PRIMARY KEY (ean, uid))",
  "CREATE TABLE IF NOT EXISTS contributors (uid TEXT PRIMARY KEY, total INTEGER DEFAULT 0, day TEXT, day_count INTEGER DEFAULT 0, blocked INTEGER DEFAULT 0)",
  // Agent de recherche (v1.6) : on garde seulement la déduction (titre, format, boîtier), jamais les annonces ni les images eBay
  "CREATE TABLE IF NOT EXISTS lookups (ean TEXT PRIMARY KEY, data TEXT, at INTEGER)",
  "CREATE TABLE IF NOT EXISTS lookup_users (uid TEXT PRIMARY KEY, day TEXT, n INTEGER DEFAULT 0)"
];
let ready = false;
async function init(db, env) { if (ready && !(env && env.TEST_JWKS)) return; await db.batch(SCHEMA.map(s => db.prepare(s))); ready = true; }

const cors = { "Access-Control-Allow-Origin": APP, "Access-Control-Allow-Methods": "GET, POST", "Access-Control-Allow-Headers": "Authorization, Content-Type", "Access-Control-Max-Age": "86400", "Vary": "Origin" };
const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { ...cors, "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" } });
const err = (msg, status) => json({ error: msg }, status);

/* Code-barres EAN-13 / UPC-A (12) / EAN-8 avec contrôle de la clé */
export function validEan(raw) {
  const s = String(raw || "").replace(/\D/g, "");
  if (![8, 12, 13].includes(s.length)) return null;
  const d = s.split("").map(Number), check = d.pop();
  let sum = 0;
  d.reverse().forEach((n, i) => { sum += n * (i % 2 === 0 ? 3 : 1); });
  if ((10 - (sum % 10)) % 10 !== check) return null;
  return s.length === 12 ? "0" + s : s;
}

/* Vérification du jeton Firebase (RS256) */
let jwks = null, jwksAt = 0;
const b64u = s => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)), c => c.charCodeAt(0));
async function keys(env) {
  if (env && env.TEST_JWKS) return env.TEST_JWKS;
  if (!jwks || Date.now() - jwksAt > 3600e3) { jwks = (await (await fetch(JWKS_URL)).json()).keys; jwksAt = Date.now(); }
  return jwks;
}
export async function verifyToken(token, env) {
  const parts = String(token || "").split(".");
  if (parts.length !== 3) return null;
  let head, body;
  try { head = JSON.parse(new TextDecoder().decode(b64u(parts[0]))); body = JSON.parse(new TextDecoder().decode(b64u(parts[1]))); } catch (e) { return null; }
  if (head.alg !== "RS256") return null;
  const jwk = (await keys(env)).find(k => k.kid === head.kid); if (!jwk) return null;
  const key = await crypto.subtle.importKey("jwk", jwk, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
  const ok = await crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, b64u(parts[2]), new TextEncoder().encode(parts[0] + "." + parts[1]));
  const now = Math.floor(Date.now() / 1000);
  if (!ok || body.aud !== FB_PROJECT || body.iss !== "https://securetoken.google.com/" + FB_PROJECT || !body.sub || body.exp < now || body.iat > now + 300) return null;
  return body.sub;
}

/* Fiches */
const clean = (v, n = 120) => String(v == null ? "" : v).replace(/[\u0000-\u001f]/g, " ").trim().slice(0, n);
function cleanTmdb(t) {
  if (!Array.isArray(t)) return [];
  // s : saisons d'une série contenues dans l'édition (v1.5), ex. [1, 2, 3]
  return t.slice(0, 40).map(x => {
    const o = { id: Math.floor(Number(x && x.id)), kind: x && x.kind === "tv" ? "tv" : "movie" };
    if (o.kind === "tv" && Array.isArray(x.s)) { const s = [...new Set(x.s.map(n => Math.floor(Number(n))).filter(n => n >= 0 && n < 1000))].sort((a, b) => a - b).slice(0, 100); if (s.length) o.s = s; }
    return o;
  }).filter(x => x.id > 0);
}
function pub(row) {
  if (!row) return null;
  return { ean: row.ean, title: row.title, tmdb: JSON.parse(row.tmdb || "[]"), format: row.format, box: row.box, label: row.label, publisher: row.publisher,
    discs: row.discs, year: row.year, cover: row.cover || null, status: row.status, source: row.source, confirms: row.confirms };
}
async function allow(db, uid) {
  const day = new Date().toISOString().slice(0, 10);
  const c = await db.prepare("SELECT * FROM contributors WHERE uid = ?").bind(uid).first();
  if (c && c.blocked) return "blocked";
  if (c && c.day === day && c.day_count >= MAX_PER_DAY) return "limit";
  if (!c) await db.prepare("INSERT INTO contributors (uid, total, day, day_count) VALUES (?, 1, ?, 1)").bind(uid, day).run();
  else await db.prepare("UPDATE contributors SET total = total + 1, day = ?, day_count = ? WHERE uid = ?").bind(day, c.day === day ? c.day_count + 1 : 1, uid).run();
  return "ok";
}
async function saveCover(db, ean, uid, cover) {
  const m = /^data:(image\/(?:jpeg|png|webp));base64,([A-Za-z0-9+/=]+)$/.exec(String(cover && cover.d || ""));
  if (!m || cover.d.length > MAX_COVER) return null;
  const key = ean + "-" + Date.now().toString(36);
  await db.prepare("INSERT INTO covers (key, mime, data, w, h, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)")
    .bind(key, m[1], m[2], Math.floor(Number(cover.w) || 0), Math.floor(Number(cover.h) || 0), uid, Date.now()).run();
  return key;
}
const getEd = (db, ean) => db.prepare("SELECT * FROM editions WHERE ean = ?").bind(ean).first();
const log = (db, ean, uid, action, data) => db.prepare("INSERT INTO history (ean, uid, action, data, at) VALUES (?, ?, ?, ?, ?)").bind(ean, uid, action, JSON.stringify(data), Date.now()).run();

async function postEdition(db, uid, b) {
  const ean = validEan(b.ean); if (!ean) return err("Code-barres invalide", 400);
  const f = { title: clean(b.title, 200), tmdb: JSON.stringify(cleanTmdb(b.tmdb)), format: FORMATS.includes(b.format) ? b.format : "",
    box: BOXES.includes(b.box) ? b.box : "standard", label: clean(b.label), publisher: clean(b.publisher, 80), discs: clean(b.discs, 4), year: Math.floor(Number(b.year)) || null };
  if (!f.title || !f.format) return err("Titre et format obligatoires", 400);
  const now = Date.now(), cur = await getEd(db, ean);
  if (!cur) {
    const cover = b.cover ? await saveCover(db, ean, uid, b.cover) : null;
    await db.prepare("INSERT INTO editions (ean, title, tmdb, format, box, label, publisher, discs, year, cover, status, source, created_by, created_at, updated_at, confirms) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'a_verifier', 'user', ?, ?, ?, 0)")
      .bind(ean, f.title, f.tmdb, f.format, f.box, f.label, f.publisher, f.discs, f.year, cover, uid, now, now).run();
    await log(db, ean, uid, "create", { ...f, cover });
    return json({ edition: pub(await getEd(db, ean)), created: true });
  }
  // Son auteur peut corriger une fiche pas encore vérifiée ; les autres font une proposition, gardée dans l'historique
  if (cur.created_by === uid && cur.status !== "verifiee") {
    const cover = b.cover ? (await saveCover(db, ean, uid, b.cover)) || cur.cover : cur.cover;
    await db.prepare("UPDATE editions SET title = ?, tmdb = ?, format = ?, box = ?, label = ?, publisher = ?, discs = ?, year = ?, cover = ?, updated_at = ? WHERE ean = ?")
      .bind(f.title, f.tmdb, f.format, f.box, f.label, f.publisher, f.discs, f.year, cover, now, ean).run();
    await log(db, ean, uid, "update", { ...f, cover });
    return json({ edition: pub(await getEd(db, ean)), updated: true });
  }
  let cover = null;
  if (b.cover && !cur.cover) {
    cover = await saveCover(db, ean, uid, b.cover);
    if (cover) await db.prepare("UPDATE editions SET cover = ?, updated_at = ? WHERE ean = ?").bind(cover, now, ean).run();
  }
  await log(db, ean, uid, "propose", { ...f, cover });
  return json({ edition: pub(await getEd(db, ean)), proposed: true });
}

async function confirm(db, uid, b) {
  const ean = validEan(b.ean); if (!ean) return err("Code-barres invalide", 400);
  const cur = await getEd(db, ean);
  if (!cur) return err("Fiche inconnue", 404);
  if (cur.created_by !== uid) {
    await db.prepare("INSERT OR IGNORE INTO confirms (ean, uid, at) VALUES (?, ?, ?)").bind(ean, uid, Date.now()).run();
    const n = (await db.prepare("SELECT COUNT(*) AS n FROM confirms WHERE ean = ?").bind(ean).first()).n;
    await db.prepare("UPDATE editions SET confirms = ?, status = CASE WHEN ? >= 1 THEN 'verifiee' ELSE status END WHERE ean = ?").bind(n, n, ean).run();
  }
  return json({ edition: pub(await getEd(db, ean)) });
}

/* Agent de recherche par code-barres (v1.6) : pour un code inconnu de la Base, on cherche les annonces eBay
   qui portent ce code, et on en déduit le titre à chercher sur TMDB, le format et le boîtier.
   L'utilisateur confirme toujours. On ne garde que cette déduction (pas les annonces, pas les images). */
const LOOKUP_PER_DAY = 150, LOOKUP_PER_DAY_ANON = 20, LOOKUP_PER_DAY_ALL = 2000;
const LOOKUP_TTL = 30 * 864e5, LOOKUP_TTL_NONE = 3 * 864e5;
const EBAY_MKTS = ["EBAY_FR", "EBAY_DE", "EBAY_GB"];
const FMT_RX = { "4k": /(^|[^a-z0-9])(4k|uhd|ultra[\s-]?hd|2160p)([^a-z0-9]|$)/i, bd: /blu[\s-]?ray|(^|[^a-z0-9])(bluray|bd)([^a-z0-9]|$)/i, dvd: /(^|[^a-z0-9])dvd([^a-z0-9]|$)/i };
// [boîtier, motif, part des annonces qui doivent le mentionner]
const BOX_RX = [["steelbook", /steel\s?book/i, .3], ["digibook", /digi\s?book/i, .3], ["mediabook", /media\s?book/i, .3],
  ["coffret", /(^|[^a-z])(coffret|box\s?set|int[ée]grale|trilogie|t[ée]tralogie|quadrilogie|collection compl[eè]te)([^a-z]|$)/i, .4], ["collector", /collector/i, .5]];
// Mots d'annonce sans rapport avec le titre du film
const NOISE = new Set(("neuf neuve new sealed scelle scellee blister sous emballe emballee etat tbe bon tres comme occasion used vf vostfr vo version francais francaise french " +
  "import zone region pal edition editions restauree restaure remasterisee remastered collector limitee limited speciale special ultime definitive steelbook steel book digibook mediabook " +
  "coffret box set integrale trilogie tetralogie quadrilogie longue longues 4k uhd ultra hd 2160p hdr hdr10 dolby vision atmos dts blu ray bluray bd dvd dvds combo disque disques disc discs film films movie lot livraison gratuite offert offerte " +
  "rare vintage original originale officiel officielle exclusif exclusive exclusivite fnac amazon leclerc cultura zavvi slipcover fourreau avec et with the de du des la le les en au aux un une plus pour " +
  "fr de neu ovp deutsch englisch uk english region2 b2 a b c").split(" "));
const norm = s => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
function vote(list, rx) { return list.filter(t => rx.test(t)).length; }
export function guess(titles, aspects) {
  const T = (titles || []).filter(Boolean).slice(0, 50), n = T.length;
  const A = {}; (aspects || []).forEach(a => { if (a && a.name && a.value && !A[norm(a.name)]) A[norm(a.name)] = String(a.value); });
  const asp = rx => { const k = Object.keys(A).find(k => rx.test(k)); return k ? A[k] : ""; };
  // Format : l'aspect « Format » de l'annonce d'abord, sinon le vote des titres (4K prioritaire : un 4K contient souvent aussi un Blu-ray)
  const af = asp(/^(format|formato|medienformat)/);
  let format = "";
  const n4 = vote(T, FMT_RX["4k"]), nb = vote(T, FMT_RX.bd), nd = vote(T, FMT_RX.dvd);
  if (FMT_RX["4k"].test(af) || (n && n4 / n >= .3)) format = "4k";
  else if (/blu/i.test(af) || (nb && nb >= nd)) format = "bd";
  else if (/dvd/i.test(af) || nd) format = "dvd";
  let box = "standard";
  for (const [k, rx, min] of BOX_RX) if (n && vote(T, rx) / n >= min) { box = k; break; }
  // Titre : l'aspect « Titre du film » s'il existe, sinon les mots que la plupart des annonces ont en commun
  const at = asp(/^(titre|title|movie\/tv title|film(-|\/)?tv-?titel|titolo)/);
  const words = s => norm(s).replace(/\([^)]*\)|\[[^\]]*\]|\{[^}]*\}/g, " ").split(/[^a-z0-9]+/).filter(w => (w.length > 1 || /\d/.test(w)) && !NOISE.has(w) && !/^(19|20)\d\d$/.test(w) && !/^\d+(go|gb|p|cm|mm)$/.test(w));
  let query = "";
  if (at && words(at).length) query = at.replace(/\([^)]*\)|\[[^\]]*\]/g, " ").replace(/\s+/g, " ").trim();
  else if (n) {
    const lists = T.map(words), df = {};
    lists.forEach(l => new Set(l).forEach(w => { df[w] = (df[w] || 0) + 1; }));
    const need = Math.max(1, Math.ceil(n * (n >= 3 ? .4 : .5)));
    const best = lists.map(l => ({ l, s: l.length ? l.reduce((a, w) => a + df[w], 0) / l.length : 0 })).sort((a, b) => b.s - a.s)[0];
    const keep = best ? [...new Set(best.l.filter(w => df[w] >= need))] : [];
    // On reprend les mots dans leur forme d'origine (accents) depuis la meilleure annonce
    const orig = best ? T[lists.indexOf(best.l)] : "";
    const toks = String(orig).split(/[^\p{L}\p{N}]+/u).filter(Boolean);
    query = keep.map(w => toks.find(t => norm(t) === w) || w).join(" ");
  }
  const publisher = asp(/^(studio|editeur|label|distributeur|marque|brand|publisher)/).slice(0, 80);
  const yr = asp(/^(annee|year|erscheinungsjahr|release year)/).match(/(19|20)\d\d/);
  return { query: query.slice(0, 120), format, box, publisher, year: yr ? Number(yr[0]) : null };
}
let ebayTok = null, ebayTokExp = 0;
async function ebayToken(env) {
  if (ebayTok && Date.now() < ebayTokExp) return ebayTok;
  const r = await fetch("https://api.ebay.com/identity/v1/oauth2/token", { method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded", Authorization: "Basic " + btoa(env.EBAY_ID + ":" + env.EBAY_SECRET) },
    body: "grant_type=client_credentials&scope=" + encodeURIComponent("https://api.ebay.com/oauth/api_scope") });
  if (!r.ok) throw new Error("jeton eBay " + r.status + " " + (await r.text()).slice(0, 200));
  const j = await r.json(); ebayTok = j.access_token; ebayTokExp = Date.now() + Math.max(60, (j.expires_in || 7200) - 300) * 1000;
  return ebayTok;
}
async function ebayGet(env, path, mkt) {
  const r = await fetch("https://api.ebay.com/buy/browse/v1" + path, { headers: { Authorization: "Bearer " + await ebayToken(env), "X-EBAY-C-MARKETPLACE-ID": mkt, "Accept-Language": "fr-FR" } });
  if (r.status === 401) { ebayTok = null; }
  return r.ok ? r.json() : null;
}
export async function ebayLookup(env, ean) {
  for (const mkt of EBAY_MKTS) {
    let items = ((await ebayGet(env, "/item_summary/search?q=" + ean + "&limit=50", mkt)) || {}).itemSummaries || [];
    if (!items.length) items = ((await ebayGet(env, "/item_summary/search?gtin=" + ean + "&limit=50", mkt)) || {}).itemSummaries || [];
    if (!items.length) continue;
    const aspects = [];
    for (const it of items.slice(0, 2)) {
      const d = it.itemId ? await ebayGet(env, "/item/" + encodeURIComponent(it.itemId), mkt) : null;
      if (d && Array.isArray(d.localizedAspects)) aspects.push(...d.localizedAspects);
    }
    const titles = items.map(i => i.title);
    const g = guess(titles, aspects);
    return { found: !!g.query, ...g, n: items.length, mkt, titles: titles.slice(0, 5) };
  }
  return { found: false };
}
async function lookup(db, env, uid, ean) {
  const row = await db.prepare("SELECT data, at FROM lookups WHERE ean = ?").bind(ean).first();
  if (row) { const d = JSON.parse(row.data); if (Date.now() - row.at < (d.found ? LOOKUP_TTL : LOOKUP_TTL_NONE)) return json({ ...d, ean, cached: true }); }
  if (!env.EBAY_ID || !env.EBAY_SECRET) return json({ found: false, ean, off: true });
  // Limites par jour : compte Précieux, visiteur (mode démo, par adresse IP), et total (« * ») pour ménager le quota eBay
  const day = new Date().toISOString().slice(0, 10);
  for (const [who, max] of [[uid, uid.startsWith("ip:") ? LOOKUP_PER_DAY_ANON : LOOKUP_PER_DAY], ["*", LOOKUP_PER_DAY_ALL]]) {
    const c = await db.prepare("SELECT * FROM lookup_users WHERE uid = ?").bind(who).first();
    if (c && c.day === day && c.n >= max) return err("Limite de recherches du jour atteinte", 429);
    await db.prepare("INSERT OR REPLACE INTO lookup_users (uid, day, n) VALUES (?, ?, ?)").bind(who, day, c && c.day === day ? c.n + 1 : 1).run();
  }
  let res;
  try { res = await ebayLookup(env, ean); } catch (e) { return json({ found: false, ean, error: "eBay indisponible", why: String(e && e.message) }, 502); }
  const keep = { found: res.found, query: res.query || "", format: res.format || "", box: res.box || "", publisher: res.publisher || "", year: res.year || null, src: "ebay" };
  await db.prepare("INSERT OR REPLACE INTO lookups (ean, data, at) VALUES (?, ?, ?)").bind(ean, JSON.stringify(keep), Date.now()).run();
  return json({ ...keep, ean, n: res.n || 0, mkt: res.mkt || "", titles: res.titles || [] });
}

export default {
  async fetch(req, env) {
    if (req.method === "OPTIONS") return new Response(null, { headers: cors });
    const u = new URL(req.url), path = u.pathname.replace(/\/+$/, "") || "/";
    if (path === "/") return new Response("Précieux — relais en marche ✓", { headers: { "Content-Type": "text/plain; charset=utf-8" } });
    const db = env.DB;
    if (!db) return err("Base non reliée", 500);
    await init(db, env);

    if (req.method === "GET" && path.startsWith("/cover/")) {
      const row = await db.prepare("SELECT mime, data FROM covers WHERE key = ?").bind(decodeURIComponent(path.slice(7))).first();
      if (!row) return new Response("Introuvable", { status: 404, headers: cors });
      return new Response(Uint8Array.from(atob(row.data), c => c.charCodeAt(0)), { headers: { ...cors, "Content-Type": row.mime, "Cache-Control": "public, max-age=31536000, immutable" } });
    }
    if (req.headers.get("Origin") !== APP) return new Response("Accès réservé à Précieux", { status: 403 });

    if (req.method === "GET" && path === "/edition") {
      const ean = validEan(u.searchParams.get("ean"));
      if (!ean) return err("Code-barres invalide", 400);
      const row = await getEd(db, ean);
      return row ? json({ edition: pub(row) }) : json({ edition: null, ean }, 404);
    }
    if (req.method === "GET" && path === "/stats") {
      const r = await db.prepare("SELECT COUNT(*) AS editions, SUM(CASE WHEN status = 'verifiee' THEN 1 ELSE 0 END) AS verifiees FROM editions").first();
      return json({ editions: r.editions || 0, verifiees: r.verifiees || 0 });
    }
    if (req.method === "GET" && path === "/lookup") {
      // Avec un compte Précieux : 150 recherches / jour ; sans (mode démo) : 20 par adresse IP
      const auth = (req.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
      const uid = (auth && await verifyToken(auth, env)) || "ip:" + (req.headers.get("CF-Connecting-IP") || "?");
      const ean = validEan(u.searchParams.get("ean"));
      if (!ean) return err("Code-barres invalide", 400);
      return lookup(db, env, uid, ean);
    }
    if (req.method === "POST" && (path === "/edition" || path === "/confirm")) {
      const uid = await verifyToken((req.headers.get("Authorization") || "").replace(/^Bearer\s+/i, ""), env);
      if (!uid) return err("Compte non reconnu", 401);
      let b; try { b = await req.json(); } catch (e) { return err("Demande illisible", 400); }
      const ok = await allow(db, uid);
      if (ok === "blocked") return err("Contributions désactivées pour ce compte", 403);
      if (ok === "limit") return err("Limite d'envois du jour atteinte", 429);
      return path === "/edition" ? postEdition(db, uid, b) : confirm(db, uid, b);
    }
    return err("Adresse inconnue", 404);
  }
};
