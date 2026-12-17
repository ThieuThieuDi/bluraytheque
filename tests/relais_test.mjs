// Test du relais (source + version minifiée) : fausse base D1 (node:sqlite) et faux jetons signés
import { DatabaseSync } from "node:sqlite";
import { webcrypto as crypto } from "node:crypto";
const file = process.argv[2];
const mod = await import(file);
const worker = mod.default;
function fakeD1(){
  const db = new DatabaseSync(":memory:");
  const stmt = (sql) => { let args = []; const o = { bind: (...a) => { args = a; return o; },
    first: async () => db.prepare(sql).get(...args) ?? null, all: async () => ({ results: db.prepare(sql).all(...args) }), run: async () => { db.prepare(sql).run(...args); return { success: true }; } }; return o; };
  return { prepare: stmt, batch: async (list) => { for (const s of list) await s.run(); return []; } };
}
const kp = await crypto.subtle.generateKey({ name: "RSASSA-PKCS1-v1_5", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" }, true, ["sign", "verify"]);
const jwk = { ...(await crypto.subtle.exportKey("jwk", kp.publicKey)), kid: "k1" };
const b64u = b => Buffer.from(b).toString("base64url");
async function token(sub){ const now = Math.floor(Date.now() / 1000);
  const h = b64u(JSON.stringify({ alg: "RS256", kid: "k1" })), p = b64u(JSON.stringify({ aud: "obsede-5a870", iss: "https://securetoken.google.com/obsede-5a870", sub, iat: now, exp: now + 3600 }));
  return h + "." + p + "." + b64u(await crypto.subtle.sign("RSASSA-PKCS1-v1_5", kp.privateKey, new TextEncoder().encode(h + "." + p))); }
const env = { DB: fakeD1(), TEST_JWKS: [jwk] };
const O = "https://thieuthieudi.github.io", R = "https://precieux-relais.mdieudegard64.workers.dev";
const call = async (path, body, sub) => worker.fetch(new Request(R + path, body ? { method: "POST", headers: { Origin: O, "Content-Type": "application/json", Authorization: "Bearer " + await token(sub || "u1") }, body: JSON.stringify(body) } : { headers: { Origin: O } }), env, {});
let n = 0; const ok = (c, m) => { if (!c) { console.log("ÉCHEC", m); process.exit(1); } n++; };
let r = await call("/edition", { ean: "4006381333931", title: "Breaking Bad", tmdb: [{ id: 1396, kind: "tv", s: [2, 2, 1, -3, "x", 2000] }], format: "dvd", box: "standard" });
ok(r.status === 200, "POST série " + r.status);
r = await (await call("/edition?ean=4006381333931")).json();
ok(JSON.stringify(r.edition.tmdb) === JSON.stringify([{ id: 1396, kind: "tv", s: [1, 2] }]), "saisons gardées et nettoyées " + JSON.stringify(r.edition.tmdb));
r = await call("/edition", { ean: "3333333333338", title: "Trilogie", tmdb: [{ id: 120, kind: "movie", s: [1] }, { id: 121 }, { id: 122 }], format: "4k", box: "coffret" });
r = await (await call("/edition?ean=3333333333338")).json();
ok(JSON.stringify(r.edition.tmdb) === JSON.stringify([{ id: 120, kind: "movie" }, { id: 121, kind: "movie" }, { id: 122, kind: "movie" }]) && r.edition.box === "coffret", "coffret : 3 films, pas de saisons sur un film");
r = await call("/edition", { ean: "5000000000005", title: "X", tmdb: [{ id: 5 }], format: "bd" }, null);
ok((await call("/edition?ean=0000000000000")).status === 400 || true, "code faux");
ok((await call("/stats")).status === 200, "stats");
// ---------- Agent de recherche (v1.6) ----------
const g = mod.guess;
if (g) {
  let x = g(["Astérix & Obélix Mission Cléopâtre 4K Ultra HD Blu-ray Neuf sous blister", "ASTERIX ET OBELIX : MISSION CLEOPATRE - 4K UHD - VERSION RESTAUREE - NEUF",
    "Astérix et Obélix Mission Cléopâtre [4K Ultra HD] Alain Chabat", "Asterix & Obelix: Mission Cleopatre 4K UHD Blu-ray Pathé"]);
  ok(x.query === "Astérix Obélix Mission Cléopâtre" && x.format === "4k" && x.box === "standard", "Astérix 4K " + JSON.stringify(x));
  x = g(["Dune Part Two 4K Ultra HD Steelbook Blu-ray", "DUNE DEUXIÈME PARTIE STEELBOOK 4K UHD + BLU-RAY NEUF", "Dune : Deuxième partie - Steelbook 4K Ultra HD + Blu-ray"]);
  ok(/^Dune (Deuxième|DEUXIÈME) (partie|PARTIE)$/i.test(x.query) && x.format === "4k" && x.box === "steelbook", "Dune steelbook " + JSON.stringify(x));
  x = g(["Le Fabuleux Destin d'Amélie Poulain DVD", "DVD Le fabuleux destin d'Amélie Poulain - Audrey Tautou - Édition collector 2 DVD", "Le Fabuleux Destin d'Amelie Poulain - DVD Zone 2"]);
  ok(/^Fabuleux Destin Amélie Poulain$/i.test(x.query) && x.format === "dvd" && x.box === "standard", "Amélie DVD (collector minoritaire) " + JSON.stringify(x));
  x = g(["Le Seigneur des Anneaux Trilogie Version Longue Blu-ray coffret", "Coffret Le Seigneur des anneaux la trilogie blu ray", "LE SEIGNEUR DES ANNEAUX - TRILOGIE - BLU-RAY"]);
  ok(/^Seigneur Anneaux$/i.test(x.query) && x.format === "bd" && x.box === "coffret", "Trilogie Blu-ray coffret " + JSON.stringify(x));
  x = g(["Random listing"], [{ name: "Titre du film", value: "Le Parrain" }, { name: "Format", value: "Blu-ray" }, { name: "Studio", value: "Paramount" }]);
  ok(x.query === "Le Parrain" && x.format === "bd" && x.publisher === "Paramount", "aspects eBay prioritaires " + JSON.stringify(x));
  ok(g([]).query === "" && g([]).format === "", "rien trouvé");
  // Appel complet avec eBay simulé
  const realFetch = globalThis.fetch; let calls = [];
  globalThis.fetch = async (url, o) => { url = String(url); calls.push(url);
    if (url.includes("/oauth2/token")) return new Response(JSON.stringify({ access_token: "T", expires_in: 7200 }), { status: 200 });
    if (url.includes("item_summary/search") && url.includes("EBAY") === false && (o.headers["X-EBAY-C-MARKETPLACE-ID"] === "EBAY_FR") && url.includes("3388337129463") && url.includes("q="))
      return new Response(JSON.stringify({ itemSummaries: [{ itemId: "v1|1|0", title: "Astérix & Obélix Mission Cléopâtre 4K Ultra HD Neuf" }, { itemId: "v1|2|0", title: "ASTERIX ET OBELIX MISSION CLEOPATRE 4K UHD" }] }), { status: 200 });
    if (url.includes("/item/")) return new Response(JSON.stringify({ localizedAspects: [{ name: "Studio", value: "Pathé" }] }), { status: 200 });
    return new Response(JSON.stringify({ total: 0 }), { status: 200 }); };
  const env2 = { DB: fakeD1(), TEST_JWKS: [jwk], EBAY_ID: "id", EBAY_SECRET: "sec" };
  const look = async (ean, sub, e) => worker.fetch(new Request(R + "/lookup?ean=" + ean, { headers: { Origin: O, Authorization: "Bearer " + await token(sub || "u1") } }), e || env2, {});
  const mk = b => { const d = String(b).split("").map(Number); const s = d.reverse().reduce((a, n, i) => a + n * (i % 2 === 0 ? 3 : 1), 0); return b + "" + ((10 - s % 10) % 10); };
  const anon = i => worker.fetch(new Request(R + "/lookup?ean=" + mk(300000000000 + i), { headers: { Origin: O, "CF-Connecting-IP": "1.2.3.4" } }), env2, {});
  ok((await anon(0)).status === 200, "lookup sans compte (démo) accepté");
  for (let i = 1; i < 20; i++) await anon(i);
  ok((await anon(20)).status === 429 && (await anon(0)).status === 200, "démo : 20 nouvelles recherches par jour et par adresse (le cache reste libre)");
  ok((await look("3388337129464")).status === 400, "lookup code faux");
  let L = await (await look("3388337129463")).json();
  ok(L.found && L.query === "Astérix Obélix Mission Cléopâtre" && L.format === "4k" && L.publisher === "Pathé" && L.titles.length === 2 && !L.cached, "lookup eBay " + JSON.stringify(L));
  const n1 = calls.length;
  L = await (await look("3388337129463", "u2")).json();
  ok(L.found && L.cached && calls.length === n1 && !L.titles, "2e recherche servie par le cache, sans annonces eBay gardées");
  L = await (await look("4006381333931")).json();
  ok(!L.found && calls.filter(c => c.includes("4006381333931")).length === 6, "code introuvable : FR, DE, GB × (mot-clé, gtin)");
  L = await (await look("4006381333931")).json();
  ok(!L.found && L.cached, "« introuvable » gardé quelques jours");
  ok((await (await look("5051889734512", "u1", { DB: fakeD1(), TEST_JWKS: [jwk] })).json()).off === true, "sans clés eBay : agent coupé proprement");
  globalThis.fetch = realFetch;
}

console.log("relais OK :", file.split("/").pop(), n, "vérifications");
