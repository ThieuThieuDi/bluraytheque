// Précieux — relais et Base Précieux partagée (Cloudflare Worker + base D1 liée sous le nom DB)
// Une fiche par code-barres (EAN), partagée par tous les utilisateurs de Précieux.
// Lecture : libre pour l'appli. Écriture : seulement avec un compte Précieux (jeton Firebase vérifié).
const APP = "https://thieuthieudi.github.io";
const FB_PROJECT = "obsede-5a870";
const JWKS_URL = "https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com";
const MAX_PER_DAY = 200;
const MAX_COVER = 400000;
const FORMATS = ["dvd", "bd", "4k"];
// Jeux vidéo (v1.8) : numéro de la plateforme chez IGDB → code de la console dans Précieux
const PLAT = { 7: "ps1", 8: "ps2", 9: "ps3", 48: "ps4", 167: "ps5", 38: "psp", 46: "vita", 165: "ps4", 390: "ps5", 130: "switch", 508: "switch2", 41: "wiiu", 5: "wii", 21: "gc", 4: "n64",
  19: "snes", 58: "snes", 18: "nes", 99: "nes", 37: "3ds", 137: "3ds", 20: "ds", 159: "ds", 24: "gba", 22: "gbc", 33: "gb", 87: "vboy", 169: "xsx", 49: "xone", 12: "x360", 11: "xbox", 6: "pc", 13: "pc", 14: "mac",
  23: "dc", 32: "saturn", 29: "md", 64: "sms", 35: "gg", 78: "mcd", 30: "32x", 80: "neogeo", 79: "neogeo", 120: "ngpc", 119: "ngpc", 59: "a2600", 60: "a7800", 61: "lynx", 62: "jaguar", 86: "pce", 50: "3do", 57: "ws", 123: "ws", 16: "amiga", 63: "atarist", 15: "c64", 25: "cpc" };
const GAME_FORMATS = [...new Set(Object.values(PLAT)), "autre", "jds", "jdx"];   // jds, jdx (v1.10) : jeu de société, extension
const BOXES = ["standard", "steelbook", "digibook", "mediabook", "collector", "coffret"];

const SCHEMA = [
  "CREATE TABLE IF NOT EXISTS editions (ean TEXT PRIMARY KEY, title TEXT, tmdb TEXT, format TEXT, box TEXT, label TEXT, publisher TEXT, discs TEXT, year INTEGER, cover TEXT, status TEXT DEFAULT 'a_verifier', source TEXT DEFAULT 'user', created_by TEXT, created_at INTEGER, updated_at INTEGER, confirms INTEGER DEFAULT 0)",
  "CREATE TABLE IF NOT EXISTS covers (key TEXT PRIMARY KEY, mime TEXT, data TEXT, w INTEGER, h INTEGER, created_by TEXT, created_at INTEGER)",
  "CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY AUTOINCREMENT, ean TEXT, uid TEXT, action TEXT, data TEXT, at INTEGER)",
  "CREATE TABLE IF NOT EXISTS confirms (ean TEXT, uid TEXT, at INTEGER, PRIMARY KEY (ean, uid))",
  "CREATE TABLE IF NOT EXISTS contributors (uid TEXT PRIMARY KEY, total INTEGER DEFAULT 0, day TEXT, day_count INTEGER DEFAULT 0, blocked INTEGER DEFAULT 0)",
  // Agent de recherche (v1.6) : on garde seulement la déduction (titre, format, boîtier), jamais les annonces ni les images eBay
  "CREATE TABLE IF NOT EXISTS lookups (ean TEXT PRIMARY KEY, data TEXT, at INTEGER)",
  // Fiches de BoardGameGeek (v1.10) : gardées pour ne pas redemander (t:<id> une fiche, q:<mots> une recherche, x:<id> les extensions d'un jeu)
  "CREATE TABLE IF NOT EXISTS bgg (key TEXT PRIMARY KEY, data TEXT, at INTEGER)",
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
    const o = { id: Math.floor(Number(x && x.id)), kind: x && ["tv", "game", "board"].includes(x.kind) ? x.kind : "movie" };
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
  const f = { title: clean(b.title, 200), tmdb: JSON.stringify(cleanTmdb(b.tmdb)), format: FORMATS.includes(b.format) || GAME_FORMATS.includes(b.format) ? b.format : "",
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
export async function ebayLookup(env, ean, game) {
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
    const v = guessGame(titles, aspects);
    if (game) return { found: !!v.query, query: v.query, format: "", platform: v.platform, box: v.box, publisher: v.publisher, n: items.length, mkt, titles: titles.slice(0, 5) };
    const g = guess(titles, aspects);
    // v1.9 : une seule réponse pour tout ce qui se scanne → film ou jeu, avec les deux fiches devinées
    const film = titles.filter(t => Object.values(FMT_RX).some(rx => rx.test(t))).length / titles.length;
    const jeu = titles.filter(t => BOARD_RX.test(norm(t))).length / titles.length;
    g.kind = !g.format && jeu >= .25 && !(v.platform && v.share >= .4) ? "board" : v.platform && v.share >= .4 && (v.share > film || !g.format) ? "game" : g.format ? "film" : "";
    if (v.platform) { g.game = { query: v.query, platform: v.platform, box: v.box, publisher: v.publisher }; if (!g.format) g.platform = v.platform; }
    return { found: !!g.query, ...g, n: items.length, mkt, titles: titles.slice(0, 5) };
  }
  return { found: false };
}
/* Limite par jour et par personne (« * » = tout le monde) ; renvoie false si elle est atteinte */
async function quota(db, who, max) {
  const day = new Date().toISOString().slice(0, 10), c = await db.prepare("SELECT * FROM lookup_users WHERE uid = ?").bind(who).first();
  if (c && c.day === day && c.n >= max) return false;
  await db.prepare("INSERT OR REPLACE INTO lookup_users (uid, day, n) VALUES (?, ?, ?)").bind(who, day, c && c.day === day ? c.n + 1 : 1).run();
  return true;
}
/* Jeux : la console et le titre, d'après les annonces */
const PLAT_RX = [["ps5", /ps\s?5|play\s?station\s?5/], ["ps4", /ps\s?4|play\s?station\s?4/], ["ps3", /ps\s?3|play\s?station\s?3/], ["ps2", /ps\s?2|play\s?station\s?2/], ["vita", /(ps|play\s?station)\s?vita/], ["psp", /psp/],
  ["switch2", /switch\s?2/], ["switch", /switch/], ["wiiu", /wii\s?u/], ["wii", /wii/], ["gc", /game\s?cube|ngc/], ["n64", /nintendo\s?64|n64/], ["snes", /super\s?nintendo|super\s?nes|snes/], ["3ds", /(new\s)?(nintendo\s)?[23]ds(\s?xl)?/], ["ds", /nintendo\s?dsi?|nds|ds/],
  ["gba", /game\s?boy\s?advance|gba/], ["gbc", /game\s?boy\s?color|gbc/], ["gb", /game\s?boy/], ["nes", /nes/], ["xsx", /xbox\s?series(\s?x)?(\s?[|/&-]?\s?s)?/], ["xone", /xbox\s?one/], ["x360", /xbox\s?360/], ["xbox", /xbox/],
  ["dc", /dreamcast/], ["saturn", /saturn/], ["md", /mega\s?drive|megadrive|genesis/], ["sms", /master\s?system/], ["gg", /game\s?gear/], ["ps1", /ps\s?1|psx|ps\s?one|play\s?station(\s?1)?/], ["pc", /pc(\s?(dvd|cd)(\s?-?\s?rom)?)?/]]
  .map(([k, rx]) => [k, new RegExp("(^|[^a-z0-9])(" + rx.source + ")(?![a-z0-9])", "g")]);
const GAME_NOISE = new Set(("neuf neuve new sealed scelle scellee blister sous emballe etat tbe bon tres comme occasion used vf vostfr version francais francaise french import pal ntsc euro eur fr fra " +
  "edition editions collector limitee limited steelbook standard day jeu jeux video videos game games spiel sony nintendo microsoft sega playstation ps xbox console complet complete cib notice boite boitier sans avec et and the der die das fur für " +
  "lot livraison gratuite offert rapide envoi suivi rare officiel officielle fnac amazon leclerc neu ovp deutsch englisch uk english usk pegi cd dvd disque cartouche le la les de du des").split(" "));
const platsIn = t => { let s = " " + norm(t) + " "; const out = []; for (const [k, rx] of PLAT_RX) { rx.lastIndex = 0; if (rx.test(s)) { out.push(k); rx.lastIndex = 0; s = s.replace(rx, " "); } } return { out, rest: s }; };
export function guessGame(titles, aspects) {
  const T = (titles || []).filter(Boolean).slice(0, 50), n = T.length, A = {};
  (aspects || []).forEach(a => { if (a && a.name && a.value && !A[norm(a.name)]) A[norm(a.name)] = String(a.value); });
  const asp = rx => { const k = Object.keys(A).find(k => rx.test(k)); return k ? A[k] : ""; };
  const P = T.map(platsIn), votes = {};
  P.forEach(p => p.out.forEach(k => { votes[k] = (votes[k] || 0) + 1; }));
  const best = Object.entries(votes).sort((a, b) => b[1] - a[1])[0];
  const ap = platsIn(asp(/^(plateforme|platform|plattform|piattaforma)/)).out[0];
  const share = n ? P.filter(p => p.out.length).length / n : 0;
  const platform = best && best[1] / n >= .3 ? best[0] : ap || "";
  const at = asp(/^(nom du jeu|titre du jeu|game name|spielname|jeu$|nome del gioco)/);
  const words = s => s.replace(/\([^)]*\)|\[[^\]]*\]/g, " ").split(/[^a-z0-9]+/).filter(w => w && !GAME_NOISE.has(w));
  let query = "";
  if (at && words(platsIn(at).rest).length) query = at.replace(/\([^)]*\)|\[[^\]]*\]/g, " ").replace(/\s+/g, " ").trim();
  else if (n) {
    const L = P.map(p => words(p.rest)), df = {};
    L.forEach(l => new Set(l).forEach(w => { df[w] = (df[w] || 0) + 1; }));
    const need = Math.max(1, Math.ceil(n * (n >= 3 ? .4 : .5)));
    const top = L.map(l => ({ l, s: l.length ? l.reduce((a, w) => a + df[w], 0) / l.length : 0 })).sort((a, b) => b.s - a.s)[0];
    query = top ? [...new Set(top.l.filter(w => df[w] >= need))].join(" ") : "";
  }
  const box = n && vote(T, /steel\s?book/i) / n >= .3 ? "steelbook" : n && vote(T, /collector/i) / n >= .5 ? "collector" : "standard";
  return { query: query.slice(0, 120), platform, share, box, publisher: asp(/^(editeur|publisher|herausgeber)/).slice(0, 80) };
}

/* ---------- IGDB (v1.8) : la base des jeux vidéo. Clés IGDB_ID / IGDB_SECRET, 4 appels par seconde au plus ---------- */
let igTok = null, igExp = 0;
async function igToken(env) {
  if (igTok && Date.now() < igExp) return igTok;
  const r = await fetch("https://id.twitch.tv/oauth2/token", { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: "grant_type=client_credentials&client_id=" + encodeURIComponent(String(env.IGDB_ID).trim()) + "&client_secret=" + encodeURIComponent(String(env.IGDB_SECRET).trim()) });
  if (!r.ok) throw new Error("jeton Twitch " + r.status);
  const j = await r.json(); igTok = j.access_token; igExp = Date.now() + Math.max(60, (j.expires_in || 3600) - 600) * 1000;
  return igTok;
}
async function igdb(env, what, body) {
  for (let k = 0; ; k++) {
    const r = await fetch("https://api.igdb.com/v4/" + what, { method: "POST", headers: { "Client-ID": String(env.IGDB_ID).trim(), Authorization: "Bearer " + await igToken(env), Accept: "application/json" }, body });
    if (r.ok) return r.json();
    if (r.status === 401) igTok = null;
    if (k < 2 && (r.status === 429 || r.status === 401)) { await new Promise(f => setTimeout(f, 400 * (k + 1))); continue; }
    throw new Error("IGDB " + r.status + " " + (await r.text()).slice(0, 200));
  }
}
const IG_FIELDS = "fields name,first_release_date,cover.image_id,platforms,game_type,total_rating_count,genres.name,collections.name,involved_companies.developer,involved_companies.publisher,involved_companies.company.name,alternative_names.name,alternative_names.comment;";
// Jeux principaux, compilations, extensions autonomes, remakes, remasters, versions enrichies, portages (pas les DLC, mods, saisons…)
const IG_TYPES = [0, 3, 4, 8, 9, 10, 11];
export function cleanGame(g) {
  const ic = g.involved_companies || [], co = k => [...new Set(ic.filter(c => c[k] && c.company).map(c => c.company.name))].slice(0, 3);
  const fr = (g.alternative_names || []).find(a => /french|fran[cç]ais/i.test(a.comment || "") && /[a-z]/i.test(a.name || ""));
  const c = (g.collections || [])[0];
  return { id: g.id, title: fr ? fr.name : g.name, name: g.name, date: g.first_release_date ? new Date(g.first_release_date * 1000).toISOString().slice(0, 10) : "",
    colls: (g.collections || []).filter(x => x && x.id).map(x => ({ id: x.id, name: x.name, n: (x.games || []).length })), parent: g.parent_game || null, bundles: g.bundles || [], items: g.items || [],
    cover: (g.cover && g.cover.image_id) || null, platforms: [...new Set((g.platforms || []).map(p => PLAT[typeof p === "object" ? p.id : p]).filter(Boolean))],
    devs: co("developer"), pubs: co("publisher"), genres: (g.genres || []).map(x => x.name).slice(0, 4), coll: c ? { id: c.id, name: c.name } : null, type: g.game_type || 0, pop: g.total_rating_count || 0 };
}
/* v1.9 : fiches complètes par numéro. Une compilation sans saga prend les sagas de ses jeux, et la liste de ses jeux (items). */
const IG_FULL = IG_FIELDS.replace(/;$/, ",collections.games,parent_game,bundles;");
async function gamesById(env, ids) {
  const list = await igdb(env, "games", IG_FULL + " where id = (" + ids.join(",") + "); limit 50;");
  const packs = list.filter(g => g.game_type === 3).map(g => g.id);
  if (packs.length) {
    const inside = await igdb(env, "games", "fields bundles,collections.name,collections.games; where bundles = (" + packs.join(",") + "); limit 200;").catch(() => []);
    list.filter(g => g.game_type === 3).forEach(g => {
      const mine = inside.filter(x => (x.bundles || []).includes(g.id)); g.items = mine.map(x => x.id);
      if (!(g.collections || []).length) { const m = new Map(); mine.forEach(x => (x.collections || []).forEach(c => m.set(c.id, c))); g.collections = [...m.values()].slice(0, 6); }
    });
  }
  return list.map(cleanGame);
}
/* Tous les jeux d'une saga (collection IGDB), par date de sortie */
const gamesOfColl = async (env, id) => (await igdb(env, "games", IG_FIELDS.replace(/;$/, ",parent_game,bundles;") + " where collections = (" + id + ") & version_parent = null & game_type = (" + IG_TYPES.join(",") + "); sort first_release_date asc; limit 300;")).map(cleanGame);
/* Jeux d'un studio ou d'un éditeur. names : un ou plusieurs noms ; mode "c" = le nom peut être au milieu ; dev = seulement les jeux développés */
async function gamesOfStudio(env, names, mode, dev) {
  const safe = names.map(n => n.replace(/["\\;]/g, " ").replace(/\s+/g, " ").trim()).filter(n => n.length > 1).slice(0, 5); if (!safe.length) return [];
  const cs = await igdb(env, "companies", "fields id,name; where " + safe.map(n => "name ~ " + (mode === "c" && n.length > 3 ? "*" : "") + "\"" + n + "\"*").join(" | ") + "; limit 100;");
  if (!cs.length) return [];
  const list = await igdb(env, "games", IG_FIELDS + " where involved_companies.company = (" + cs.map(c => c.id).join(",") + ") & version_parent = null & game_type = (" + IG_TYPES.join(",") + "); sort total_rating_count desc; limit 250;");
  const ok = new Set(cs.map(c => c.name));
  return list.filter(g => (g.involved_companies || []).some(c => c.company && ok.has(c.company.name) && (!dev || c.developer))).map(cleanGame).filter(g => g.platforms.length).slice(0, 150);
}
const gameCache = new Map();
/* Garde une réponse en mémoire (le relais est partagé : chaque saga n'est demandée qu'une fois de temps en temps) */
async function keep(key, make) { if (gameCache.has(key)) return gameCache.get(key); const v = await make(); if (gameCache.size > 300) gameCache.clear(); gameCache.set(key, v); return v; }
async function searchGames(env, q) {
  const key = norm(q); if (gameCache.has(key)) return gameCache.get(key);
  const safe = q.replace(/["\\;]/g, " ").replace(/\s+/g, " ").trim(); if (!safe) return [];
  const ok = " & game_type = (" + IG_TYPES.join(",") + ")";
  let list = await igdb(env, "games", "search \"" + safe + "\"; " + IG_FIELDS + " where version_parent = null" + ok + "; limit 40;");
  // Peu de résultats : on cherche aussi dans les autres noms du jeu (titres français…)
  if (list.length < 5) {
    const more = await igdb(env, "games", IG_FIELDS + " where (name ~ *\"" + safe + "\"* | alternative_names.name ~ *\"" + safe + "\"*) & version_parent = null" + ok + "; sort total_rating_count desc; limit 20;").catch(() => []);
    list = list.concat(more.filter(m => !list.some(g => g.id === m.id)));
  }
  const flat = s => norm(s).replace(/[^a-z0-9]+/g, " ").trim(), w = flat(safe);
  const score = g => { const names = [g.name, g.title].map(flat); return (names.includes(w) ? 4 : names.some(n => n.startsWith(w)) ? 2 : names.some(n => n.includes(w)) ? 1 : 0) + Math.min(1.9, Math.log10(1 + g.pop) * .7) + (g.platforms.length ? .5 : 0) + (g.cover ? .3 : 0); };
  const out = list.map(cleanGame).map((g, i) => ({ g, s: score(g) - i * .01 })).sort((a, b) => b.s - a.s).map(x => x.g).slice(0, 25);
  if (gameCache.size > 300) gameCache.clear();
  gameCache.set(key, out); return out;
}
async function games(db, env, uid, u) {
  if (!env.IGDB_ID || !env.IGDB_SECRET) return json({ error: "Recherche de jeux pas encore branchée", off: true }, 503);
  const ids = (u.searchParams.get("id") || "").split(",").map(Number).filter(n => Number.isInteger(n) && n > 0).slice(0, 50), q = clean(u.searchParams.get("q"), 100);
  const coll = Math.floor(Number(u.searchParams.get("coll"))) || 0, studio = clean(u.searchParams.get("studio"), 200), by = clean(u.searchParams.get("by"), 80);
  if (!ids.length && !q && !coll && !studio && !by) return json({ games: [] });
  if (!await quota(db, "g:" + uid, uid.startsWith("ip:") ? 150 : 1500)) return err("Limite de recherches du jour atteinte", 429);
  try {
    if (ids.length) return json({ games: await gamesById(env, ids) });
    if (coll > 0) return json({ games: await keep("coll:" + coll, () => gamesOfColl(env, coll)) });
    if (studio) return json({ games: await keep("studio:" + norm(studio) + u.searchParams.get("m"), () => gamesOfStudio(env, studio.split("|"), u.searchParams.get("m"), true)) });
    if (by) return json({ games: await keep("by:" + norm(by), () => gamesOfStudio(env, [by], "c", false)) });
    return json({ games: await searchGames(env, q) });
  } catch (e) { return json({ error: "Base de jeux indisponible", why: String(e && e.message) }, 502); }
}

/* ---------- Jeux de société (v1.10, v1.11) : BoardGameGeek (clé BGG_TOKEN) et GameUPC (clé GAMEUPC_KEY, code-barres → n° BoardGameGeek) ---------- */
const BOARD_RX = /jeux? de (societe|plateau|cartes)|board ?game|brettspiel|gesellschaftsspiel|kartenspiel|(^|[^a-z])(asmodee|iello|ravensburger|gigamic|libellud|matagot|djeco|kosmos|days of wonder|cocktail games|space cowboys)([^a-z]|$)/;
const ENT = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'" };
const unx = t => String(t || "").replace(/&(#x?[0-9a-f]+|[a-z]+);/gi, (m, e) => e[0] === "#" ? String.fromCodePoint(e[1].toLowerCase() === "x" ? parseInt(e.slice(2), 16) : Number(e.slice(1))) : ENT[e.toLowerCase()] || m).trim();
const attrs = t => { const o = {}; for (const m of t.matchAll(/([a-z_]+)="([^"]*)"/gi)) o[m[1]] = unx(m[2]); return o; };
/* Une page XML de BoardGameGeek → les fiches de l'appli */
export function bggThings(xml) {
  return [...String(xml).matchAll(/<item\b([^>]*)>([\s\S]*?)<\/item>/g)].map(([, head, x]) => {
    const h = attrs(head), val = k => Number((x.match(new RegExp("<" + k + "\\b[^>]*value=\"([^\"]*)\"")) || [])[1]) || 0, txt = k => unx((x.match(new RegExp("<" + k + ">([^<]*)</" + k + ">")) || [])[1]);
    const N = [...x.matchAll(/<name\b([^>]*)\/>/g)].map(m => attrs(m[1])), name = (N.find(n => n.type === "primary") || N[0] || {}).value || "", L = [...x.matchAll(/<link\b([^>]*)\/>/g)].map(m => attrs(m[1])), of = t => L.filter(l => l.type === t);
    const poll = (x.match(/<poll\b[^>]*name="suggested_numplayers"[\s\S]*?<\/poll>/) || [""])[0], best = [...poll.matchAll(/<results\b[^>]*numplayers="(\d+)"[^>]*>([\s\S]*?)<\/results>/g)].map(([, n, y]) => {
      const v = k => Number((y.match(new RegExp('value="' + k + '"\\s+numvotes="(\\d+)"')) || [])[1]) || 0; return { n: Number(n), b: v("Best"), r: v("Recommended"), no: v("Not Recommended") }; }).filter(z => z.b > 2 && z.b > z.r && z.b > z.no).map(z => z.n);
    const t1 = val("minplaytime") || val("playingtime"), t2 = val("maxplaytime") || val("playingtime"), ext = h.type === "boardgameexpansion";
    return { id: Number(h.id), title: name, name, names: N.filter(n => n.type !== "primary").map(n => n.value).slice(0, 40), year: val("yearpublished") || null, mn: val("minplayers"), mx: Math.max(val("maxplayers"), val("minplayers")), t1: Math.min(t1, t2), t2: Math.max(t1, t2), age: val("minage"),
      who: of("boardgamedesigner").map(l => l.value).filter(n => n !== "(Uncredited)").slice(0, 4), cats: of("boardgamecategory").map(l => l.value).slice(0, 6), ext, base: ext ? of("boardgameexpansion").filter(l => l.inbound === "true").map(l => Number(l.id)).slice(0, 20) : [], more: of("boardgameexpansion").filter(l => l.inbound !== "true").map(l => Number(l.id)),
      img: txt("image") || null, th: txt("thumbnail") || null, best, w: Math.round(val("averageweight") * 10) / 10, pop: val("usersrated"), src: "bgg" };
  }).filter(g => g.id && g.title);
}
let bggLast = 0;
/* Une demande à la fois, espacées ; BoardGameGeek répond parfois « patientez » (202, 429, 5xx) */
async function bggAsk(env, path) {
  for (let k = 0; ; k++) {
    const gap = bggLast + 1000 - Date.now(); bggLast = Math.max(Date.now(), bggLast + 1000); if (gap > 0) await new Promise(f => setTimeout(f, gap));
    const r = await fetch("https://boardgamegeek.com/xmlapi2/" + path, { headers: { Authorization: "Bearer " + String(env.BGG_TOKEN).trim(), Accept: "application/xml" } });
    if (r.status === 200) return r.text();
    if (k < 3 && (r.status === 202 || r.status === 429 || r.status >= 500)) { await new Promise(f => setTimeout(f, 1200 * (k + 1))); continue; }
    throw new Error("BGG " + r.status);
  }
}
const BGG_TTL = 30 * 864e5;
const held = async (db, key, ttl) => { const c = await db.prepare("SELECT data, at FROM bgg WHERE key = ?").bind(key).first(); return c && Date.now() - c.at < ttl ? JSON.parse(c.data) : null; };
const hold = (db, key, v) => db.prepare("INSERT OR REPLACE INTO bgg (key, data, at) VALUES (?, ?, ?)").bind(key, JSON.stringify(v), Date.now()).run();
async function bggByIds(db, env, ids) {
  const got = new Map(); for (const i of ids) { const c = await held(db, "t:" + i, BGG_TTL); if (c) got.set(i, c); }
  const miss = ids.filter(i => !got.has(i));
  for (let i = 0; i < miss.length; i += 20) for (const g of bggThings(await bggAsk(env, "thing?stats=1&id=" + miss.slice(i, i + 20).join(",")))) { got.set(g.id, g); await hold(db, "t:" + g.id, g); }
  return ids.map(i => got.get(i)).filter(Boolean);
}
const slim = ({ more, ...g }) => ({ ...g, names: g.names.slice(0, 6) });
async function bggSearch(db, env, q) {
  const flat = s => norm(s).replace(/[^a-z0-9]+/g, " ").trim(), w = flat(q), key = "q:" + w; if (w.length < 2) return [];
  let ids = await held(db, key, 7 * 864e5);
  if (!ids) {
    const xml = await bggAsk(env, "search?type=boardgame,boardgameexpansion&query=" + encodeURIComponent(q)), by = new Map();
    for (const [, head, x] of xml.matchAll(/<item\b([^>]*)>([\s\S]*?)<\/item>/g)) { const id = Number(attrs(head).id), n = flat(attrs((x.match(/<name\b([^>]*)\/>/) || [])[1] || "").value || ""), s = n === w ? 3 : n.startsWith(w + " ") ? 2 : 1; if (id && s > ((by.get(id) || {}).s || 0)) by.set(id, { s, l: n.length }); }
    ids = [...by].sort((a, b) => b[1].s - a[1].s || a[1].l - b[1].l || a[0] - b[0]).slice(0, 40).map(x => x[0]); await hold(db, key, ids);
  }
  const L = await bggByIds(db, env, ids);
  return L.map(g => { const hit = [g.name, ...g.names].find(n => flat(n) === w); return { ...g, title: hit || g.name, s: (hit ? 6 : [g.name, ...g.names].some(n => flat(n).startsWith(w)) ? 2 : 0) + Math.log10(1 + g.pop) * 1.6 - (g.ext ? 1.5 : 0) }; }).sort((a, b) => b.s - a.s).slice(0, 25).map(({ s, ...g }) => slim(g));
}
async function boards(db, env, uid, u) {
  if (!env.BGG_TOKEN) return json({ error: "BoardGameGeek pas encore branché", off: true }, 503);
  const P = u.searchParams, ids = [...new Set((P.get("id") || "").split(",").map(Number).filter(n => Number.isInteger(n) && n > 0))].slice(0, 20), ext = Math.floor(Number(P.get("ext"))) || 0, q = clean(P.get("q"), 80);
  if (!ids.length && !ext && !q) return json({ games: [] });
  if (!await quota(db, "b:" + uid, uid.startsWith("ip:") ? 80 : 800)) return err("Limite de recherches du jour atteinte", 429);
  try {
    if (ids.length) return json({ games: (await bggByIds(db, env, ids)).map(slim) });
    if (ext > 0) {
      let l = await held(db, "x:" + ext, BGG_TTL);
      if (!l) { const g = (await bggByIds(db, env, [ext]))[0]; l = g ? (await bggByIds(db, env, (g.more || []).slice(0, 100))).filter(x => x.ext).sort((a, b) => b.pop - a.pop).filter((x, i) => i < 12 || x.pop > 30).slice(0, 60).map(slim) : []; await hold(db, "x:" + ext, l); }
      return json({ games: l });
    }
    return json({ games: await bggSearch(db, env, q) });
  } catch (e) { return json({ error: "BoardGameGeek indisponible", why: String(e && e.message) }, 502); }
}
/* GameUPC est offert par son auteur, qui paie ses propres sources à chaque code jamais vu : on ne lui demande que ce qui ressemble à un jeu de société, 20 codes par minute au plus */
const UPC = "https://api.gameupc.com/v1", upcOf = ean => ean.replace(/^0(?=\d{12}$)/, ""), upcHead = env => ({ "x-api-key": String(env.GAMEUPC_KEY).trim(), Accept: "application/json" }), upcAt = [];
/* Code-barres → jeu. Certain (sure) seulement si la communauté l'a vérifié ; sinon des propositions (list), les plus probables d'abord */
async function gameUpc(env, ean) {
  const now = Date.now(); while (upcAt.length && now - upcAt[0] > 6e4) upcAt.shift(); if (upcAt.length >= 20) return null; upcAt.push(now);
  const r = await fetch(UPC + "/upc/" + upcOf(ean), { headers: upcHead(env) });
  if (!r.ok) return null; const j = await r.json(), sure = j.bgg_info_status === "verified";
  const L = (j.bgg_info || []).map(x => ({ id: Math.floor(Number(x && x.id)) || 0, name: clean(x && x.name, 160), c: Number(x && x.confidence) || 0 })).filter(x => x.id > 0 && x.name), a = L[0];
  if (!a) return null; if (sure) return { id: a.id, name: a.name, sure };
  const list = L.sort((x, y) => y.c - x.c).slice(0, 6), top = list[0]; return top.c < 20 ? null : { ...(top.c >= 50 && top.c >= 2 * ((list[1] || {}).c || 0) ? { id: top.id, name: top.name } : { id: 0, name: "" }), sure, list };
}
/* La caméra s'ouvre : GameUPC dort quand personne ne s'en sert, on le réveille (une fois toutes les 4 minutes au plus) */
let warmAt = 0;
async function warmUpc(env) {
  if (!env.GAMEUPC_KEY || Date.now() - warmAt < 24e4) return json({ ok: false }); warmAt = Date.now();
  const r = await fetch(UPC + "/warmup", { headers: upcHead(env) }).catch(() => null); return json({ ok: !!(r && r.ok) });
}
/* J'ai dit moi-même quel jeu porte ce code : on le rend à GameUPC, pour tout le monde. old : le jeu que j'avais choisi avant, par erreur. Un numéro fabriqué à la place du compte : rien de personnel ne part. */
async function voteUpc(db, env, uid, b) {
  const ean = validEan(b.ean), id = Math.floor(Number(b.id)); if (!ean) return err("Code-barres invalide", 400); if (!(id > 0 && id < 1e7)) return err("Jeu inconnu", 400);
  if (!env.GAMEUPC_KEY) return json({ ok: false, off: true });
  const h = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode("precieux:" + uid))), who = "precieux-" + [...h].slice(0, 12).map(x => x.toString(16).padStart(2, "0")).join("");
  const send = (method, i) => fetch(UPC + "/upc/" + upcOf(ean) + "/bgg_id/" + i, { method, headers: { ...upcHead(env), "Content-Type": "application/json" }, body: JSON.stringify({ user_id: who }) }).catch(() => null), old = Math.floor(Number(b.old)) || 0;
  if (old > 0 && old < 1e7 && old !== id) await send("DELETE", old); const r = await send("POST", id);
  await db.prepare("DELETE FROM lookups WHERE ean IN (?, ?)").bind("b:" + ean, "3:" + ean).run();   // la prochaine lecture du code redemande : le jeu est peut-être vérifié
  return json({ ok: !!(r && r.ok) });
}

/* ---------- Clé TMDB commune (v1.10, secret TMDB_KEY) : personne n'a de clé à coller. Seulement les adresses dont l'appli se sert. ---------- */
const TM_OK = /^\/(search\/(movie|tv|multi|person|company|collection)|discover\/(movie|tv)|(movie|tv|person|collection)\/\d+(\/(images|credits|aggregate_credits|combined_credits|season\/\d+))?|configuration)$/;
const tmUse = new Map();
async function tmdbProxy(env, uid, path, u) {
  if (!env.TMDB_KEY) return json({ error: "Clé TMDB commune pas encore en place", off: true }, 503);
  if (!TM_OK.test(path)) return err("Adresse TMDB inconnue", 404);
  const day = new Date().toISOString().slice(0, 10), c = tmUse.get(uid), n = c && c.day === day ? c.n + 1 : 1; if (n > (uid.startsWith("ip:") ? 400 : 6000)) return err("Limite de recherches du jour atteinte", 429);
  if (tmUse.size > 5000) tmUse.clear(); tmUse.set(uid, { day, n });
  const t = new URL("https://api.themoviedb.org/3" + path), key = String(env.TMDB_KEY).trim(), h = { Accept: "application/json" };
  u.searchParams.forEach((v, k) => { if (k !== "api_key") t.searchParams.set(k, v.slice(0, 200)); });
  if (key.startsWith("eyJ")) h.Authorization = "Bearer " + key; else t.searchParams.set("api_key", key);
  const r = await fetch(t.toString(), { headers: h, cf: { cacheTtl: 21600, cacheEverything: true } });
  return new Response(r.body, { status: r.status, headers: { ...cors, "Content-Type": "application/json; charset=utf-8", "Cache-Control": r.ok ? "private, max-age=3600" : "no-store" } });
}

/* board : le code est lu depuis les jeux de société. Sinon GameUPC n'est interrogé que si les annonces parlent d'un jeu de société. */
async function lookup(db, env, uid, ean, game, board) {
  const upc = !game && !!env.GAMEUPC_KEY, key = (game ? "g:" : upc && board ? "b:" : upc ? "3:" : "2:") + ean;
  const row = await db.prepare("SELECT data, at FROM lookups WHERE ean = ?").bind(key).first();
  if (row) { const d = JSON.parse(row.data); if (Date.now() - row.at < (d.board && !d.board.sure ? 864e5 : d.found ? LOOKUP_TTL : LOOKUP_TTL_NONE)) return json({ ...d, ean, cached: true }); }
  if (!env.EBAY_ID || !env.EBAY_SECRET) return json({ found: false, ean, off: true });
  // Limites par jour : compte Précieux, visiteur (mode démo, par adresse IP), et total (« * ») pour ménager le quota eBay
  for (const [who, max] of [[uid, uid.startsWith("ip:") ? LOOKUP_PER_DAY_ANON : LOOKUP_PER_DAY], ["*", LOOKUP_PER_DAY_ALL]])
    if (!await quota(db, who, max)) return err("Limite de recherches du jour atteinte", 429);
  let res, bd = null, down = "";
  if (upc && board) bd = await gameUpc(env, ean).catch(() => null);
  if (bd && bd.sure) { const keep = { found: true, query: bd.name, format: "", box: "", publisher: "", year: null, src: "gameupc", kind: "board", board: bd }; await db.prepare("INSERT OR REPLACE INTO lookups (ean, data, at) VALUES (?, ?, ?)").bind(key, JSON.stringify(keep), Date.now()).run(); return json({ ...keep, ean, titles: [] }); }
  try { res = await ebayLookup(env, ean, game); } catch (e) { down = String(e && e.message); if (!bd) return json({ found: false, ean, error: "eBay indisponible", why: down }, 502); res = { found: false }; }   // GameUPC a déjà des propositions : on les garde
  const keep = { found: res.found, query: res.query || "", format: res.format || "", box: res.box || "", publisher: res.publisher || "", year: res.year || null, src: "ebay" };
  ["platform", "kind", "game"].forEach(k => { if (res[k]) keep[k] = res[k]; });
  if (upc && !board && keep.kind === "board") bd = await gameUpc(env, ean).catch(() => null);
  if (bd && (!keep.kind || keep.kind === "board" || bd.sure)) { keep.board = bd; keep.kind = "board"; if (bd.sure) keep.query = bd.name; else if (!keep.found) { keep.found = true; keep.query = bd.name || bd.list[0].name; } }
  if (!down) await db.prepare("INSERT OR REPLACE INTO lookups (ean, data, at) VALUES (?, ?, ?)").bind(key, JSON.stringify(keep), Date.now()).run();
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
    // Image d'un jeu de société (v1.11) : BoardGameGeek demande que ses images passent par le serveur de l'appli et soient gardées. Une balise d'image n'envoie pas « Origin », seulement l'adresse de la page.
    if (req.method === "GET" && path.startsWith("/bimg/")) {
      if (req.headers.get("Origin") !== APP && !(req.headers.get("Referer") || "").startsWith(APP + "/")) return new Response("Accès réservé à Précieux", { status: 403 });
      const id = path.slice(6); if (!env.BGG_TOKEN || !/^[\w=\-]+\/[\w=\-/().:,%]+\.(jpe?g|png|webp)$/i.test(id) || id.includes("..")) return err("Image inconnue", 400);
      const r = await fetch("https://cf.geekdo-images.com/" + id, { cf: { cacheEverything: true, cacheTtl: 2592000 } }); if (!r.ok || !/^image\//.test(r.headers.get("Content-Type") || "")) return err("Image introuvable", 404);
      return new Response(r.body, { headers: { ...cors, "Content-Type": r.headers.get("Content-Type"), "Cache-Control": "public, max-age=31536000, immutable" } });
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
    // Image d'un jeu (IGDB), seulement pour la recopier dans la collection de l'utilisateur
    if (req.method === "GET" && path.startsWith("/gimg/")) {
      const id = path.slice(6); if (!/^[a-z0-9]{3,20}$/.test(id)) return err("Image inconnue", 400);
      const r = await fetch("https://images.igdb.com/igdb/image/upload/t_cover_big_2x/" + id + ".jpg");
      if (!r.ok) return err("Image introuvable", 404);
      return new Response(r.body, { headers: { ...cors, "Content-Type": "image/jpeg", "Cache-Control": "public, max-age=31536000, immutable" } });
    }
    // Ce qui est branché : l'appli s'adapte toute seule (v1.10)
    if (req.method === "GET" && path === "/caps") return json({ v: "1.11", board: true, tmdb: !!env.TMDB_KEY, bgg: !!env.BGG_TOKEN, upc: !!env.GAMEUPC_KEY, vote: !!env.GAMEUPC_KEY });
    if (req.method === "GET" && (path === "/bgg" || path.startsWith("/tmdb/"))) {
      const auth = (req.headers.get("Authorization") || "").replace(/^Bearer\s+/i, ""), uid = (auth && await verifyToken(auth, env)) || "ip:" + (req.headers.get("CF-Connecting-IP") || "?");
      return path === "/bgg" ? boards(db, env, uid, u) : tmdbProxy(env, uid, path.slice(5), u);
    }
    if (req.method === "GET" && path === "/games") {
      const auth = (req.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
      return games(db, env, (auth && await verifyToken(auth, env)) || "ip:" + (req.headers.get("CF-Connecting-IP") || "?"), u);
    }
    if (req.method === "GET" && path === "/lookup") {
      // Avec un compte Précieux : 150 recherches / jour ; sans (mode démo) : 20 par adresse IP
      const auth = (req.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
      const uid = (auth && await verifyToken(auth, env)) || "ip:" + (req.headers.get("CF-Connecting-IP") || "?");
      const ean = validEan(u.searchParams.get("ean"));
      if (!ean) return err("Code-barres invalide", 400);
      return lookup(db, env, uid, ean, u.searchParams.get("t") === "game", u.searchParams.get("t") === "board");
    }
    if (req.method === "GET" && path === "/warm") return warmUpc(env);
    if (req.method === "POST" && (path === "/edition" || path === "/confirm" || path === "/upc")) {
      const uid = await verifyToken((req.headers.get("Authorization") || "").replace(/^Bearer\s+/i, ""), env);
      if (!uid) return err("Compte non reconnu", 401);
      let b; try { b = await req.json(); } catch (e) { return err("Demande illisible", 400); }
      const ok = await allow(db, uid);
      if (ok === "blocked") return err("Contributions désactivées pour ce compte", 403);
      if (ok === "limit") return err("Limite d'envois du jour atteinte", 429);
      return path === "/edition" ? postEdition(db, uid, b) : path === "/upc" ? voteUpc(db, env, uid, b || {}) : confirm(db, uid, b);
    }
    return err("Adresse inconnue", 404);
  }
};
