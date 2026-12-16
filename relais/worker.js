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
  "CREATE TABLE IF NOT EXISTS contributors (uid TEXT PRIMARY KEY, total INTEGER DEFAULT 0, day TEXT, day_count INTEGER DEFAULT 0, blocked INTEGER DEFAULT 0)"
];
let ready = false;
async function init(db) { if (ready) return; await db.batch(SCHEMA.map(s => db.prepare(s))); ready = true; }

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

export default {
  async fetch(req, env) {
    if (req.method === "OPTIONS") return new Response(null, { headers: cors });
    const u = new URL(req.url), path = u.pathname.replace(/\/+$/, "") || "/";
    if (path === "/") return new Response("Précieux — relais en marche ✓", { headers: { "Content-Type": "text/plain; charset=utf-8" } });
    const db = env.DB;
    if (!db) return err("Base non reliée", 500);
    await init(db);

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
