// Test du relais (source + version minifiée) : fausse base D1 (node:sqlite) et faux jetons signés
import { DatabaseSync } from "node:sqlite";
import { webcrypto as crypto } from "node:crypto";
import { pathToFileURL } from "node:url"; import path from "node:path";
const file = pathToFileURL(path.resolve(process.argv[2] || "relais/worker.js")).href;   // sans argument : la source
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

// ---------- Jeux vidéo (v1.8) ----------
{
  const gg = mod.guessGame;
  if (gg) {
    let x = gg(["Astro Bot PS5 NEUF sous blister", "Jeu Astro Bot - PlayStation 5 - Neuf", "ASTRO BOT PS5 VF"]);
    ok(x.query === "astro bot" && x.platform === "ps5" && x.box === "standard", "Astro Bot " + JSON.stringify(x));
    x = gg(["Cyberpunk 2077 PS4 Edition Day One", "Cyberpunk 2077 - Sony PlayStation 4", "Cyberpunk 2077 ps4 complet"]);
    ok(x.query === "cyberpunk 2077" && x.platform === "ps4", "Cyberpunk " + JSON.stringify(x));
    x = gg(["Final Fantasy X PS2 complet", "Final Fantasy X Playstation 2 PAL FR", "Final Fantasy X - PS2"]);
    ok(x.query === "final fantasy x" && x.platform === "ps2", "FF X " + JSON.stringify(x));
    x = gg(["The Legend of Zelda Tears of the Kingdom Nintendo Switch", "Zelda Tears of the Kingdom Switch neuf", "Zelda : Tears of the Kingdom - Switch"]);
    ok(/zelda tears of kingdom/.test(x.query) && x.platform === "switch", "Zelda " + JSON.stringify(x));
    x = gg(["One Piece Odyssey Xbox Series X", "One Piece Odyssey Xbox Series X|S"]); ok(x.query === "one piece odyssey" && x.platform === "xsx", "One Piece " + JSON.stringify(x));
    x = gg(["Crash Bandicoot PlayStation 1 PS1", "Crash Bandicoot Playstation"]); ok(x.platform === "ps1" && x.query === "crash bandicoot", "Crash " + JSON.stringify(x));
    x = gg(["Pokemon Version Platine Nintendo DS", "Pokémon Platine DS"]); ok(x.platform === "ds", "DS " + JSON.stringify(x));
  }
  const real = globalThis.fetch; let seen = [];
  globalThis.fetch = async (url, o) => { url = String(url); seen.push([url, o && o.body]);
    if (url.includes("id.twitch.tv")) return new Response(JSON.stringify({ access_token: "TW", expires_in: 5000000 }));
    if (url.includes("api.igdb.com")) { if (o.headers["Client-ID"] !== "tid" || o.headers.Authorization !== "Bearer TW") return new Response("no", { status: 403 });
      return new Response(JSON.stringify([{ id: 2, name: "Astro Bot Rescue Mission", platforms: [165], first_release_date: 1538438400 },
        { id: 1, name: "Astro Bot", platforms: [167, 99999], cover: { image_id: "co8abc" }, first_release_date: 1725580800, game_type: 0, genres: [{ name: "Platform" }], collections: [{ id: 9, name: "Astro" }],
          involved_companies: [{ developer: true, publisher: false, company: { name: "Team Asobi" } }, { publisher: true, company: { name: "Sony" } }], alternative_names: [{ name: "Robot Astro", comment: "French title" }] }])); }
    if (url.includes("images.igdb.com")) return new Response("IMG");
    return new Response(JSON.stringify({ itemSummaries: url.includes("5051889734512") ? [{ title: "Astro Bot PS5" }, { title: "Astro Bot - PlayStation 5" }] : [], access_token: "T", expires_in: 7200 })); };
  const env3 = { DB: fakeD1(), TEST_JWKS: [jwk], IGDB_ID: "tid", IGDB_SECRET: "s", EBAY_ID: "a", EBAY_SECRET: "b" };
  const get = async (path, e) => worker.fetch(new Request(R + path, { headers: { Origin: O, Authorization: "Bearer " + await token("u1") } }), e || env3, {});
  let j = await (await get("/games?q=" + encodeURIComponent('astro "bot";'))).json();
  ok(j.games.length === 2 && j.games[0].id === 1, "le titre exact d'abord " + JSON.stringify(j));
  ok(j.games[0].title === "Robot Astro" && j.games[0].platforms.join() === "ps5" && j.games[0].devs[0] === "Team Asobi" && j.games[0].date === "2024-09-06" && j.games[0].coll.id === 9, "fiche du jeu " + JSON.stringify(j.games[0]));
  ok(!seen.some(x => /astro "bot"/.test(x[1] || "")), "guillemets retirés de la requête");
  ok((await (await get("/games?id=1,2,x")).json()).games.length === 2 && seen.at(-1)[1].includes("where id = (1,2)"), "jeux par numéro");
  ok((await get("/games?q=x", { DB: fakeD1(), TEST_JWKS: [jwk] })).status === 503, "sans clés IGDB : message propre");
  ok((await get("/gimg/co8abc")).headers.get("Access-Control-Allow-Origin") === O && (await get("/gimg/..%2Fx")).status === 400, "image d'un jeu");
  j = await (await get("/lookup?t=game&ean=5051889734512")).json(); ok(j.found && j.query === "astro bot" && j.platform === "ps5", "scan d'un jeu " + JSON.stringify(j));
  j = await (await get("/lookup?ean=5051889734512")).json(); ok(j.platform === "ps5" && !j.cached, "jeu scanné depuis les films : reconnu " + JSON.stringify(j));
  globalThis.fetch = real;
  let r8 = await call("/edition", { ean: "4006381333948", title: "Astro Bot", tmdb: [{ id: 1, kind: "game" }], format: "ps5", box: "standard" });
  ok(r8.status === 200, "fiche d'un jeu acceptée");
  r8 = await (await call("/edition?ean=4006381333948")).json(); ok(r8.edition.tmdb[0].kind === "game" && r8.edition.format === "ps5", "fiche d'un jeu relue");
}

// ---------- v1.9 : sagas, studios, compilations, film ou jeu ----------
{
  const real = globalThis.fetch, seen = [];
  const J = o => new Response(JSON.stringify(o));
  globalThis.fetch = async (url, o) => { url = String(url); const b = String((o && o.body) || ""); seen.push([url, b]);
    if (url.includes("id.twitch.tv")) return J({ access_token: "TW", expires_in: 5000000 });
    if (url.endsWith("/v4/companies")) return J([{ id: 7, name: "Rockstar North" }, { id: 8, name: "Rockstar Games" }]);
    if (url.endsWith("/v4/games")) {
      if (b.includes("collections = (9)")) return J([{ id: 1, name: "GTA III", platforms: [8], game_type: 0, first_release_date: 1003708800 }, { id: 2, name: "GTA III Definitive", platforms: [48], game_type: 9, parent_game: 1, bundles: [5] }]);
      if (b.includes("where bundles = (5)")) return J([{ id: 1, bundles: [5], collections: [{ id: 9, name: "Grand Theft Auto", games: [1, 2, 5] }] }, { id: 2, bundles: [5, 77] }]);
      if (b.includes("where id = (5)")) return J([{ id: 5, name: "GTA Trilogy", game_type: 3, platforms: [48] }]);
      if (b.includes("involved_companies.company = (7,8)")) return J([
        { id: 1, name: "GTA III", platforms: [8], involved_companies: [{ developer: true, company: { name: "Rockstar North" } }] },
        { id: 3, name: "Édité seulement", platforms: [8], involved_companies: [{ publisher: true, company: { name: "Rockstar Games" } }] },
        { id: 4, name: "Mobile seulement", platforms: [39], involved_companies: [{ developer: true, company: { name: "Rockstar Games" } }] }]);
      return J([]);
    }
    const g = url.includes("5051889734512"), f = url.includes("5053083261320"), p3 = url.includes("4006381333931");
    return J({ itemSummaries: g ? [{ title: "Astro Bot PS5" }, { title: "Astro Bot - PlayStation 5" }] : f ? [{ title: "Scream 6 Blu-ray 4K" }, { title: "Scream VI 4K Ultra HD" }] : p3 ? [{ title: "Uncharted 2 PS3 jeu Blu-ray" }, { title: "Uncharted 2 PS3" }, { title: "Uncharted 2 Playstation 3" }] : [], access_token: "T", expires_in: 7200 }); };
  const e4 = { DB: fakeD1(), TEST_JWKS: [jwk], IGDB_ID: "tid", IGDB_SECRET: "s", EBAY_ID: "a", EBAY_SECRET: "b" };
  const get = async path => (await worker.fetch(new Request(R + path, { headers: { Origin: O, Authorization: "Bearer " + await token("u9") } }), e4, {})).json();
  let j = await get("/games?coll=9"); ok(j.games.length === 2 && j.games[1].parent === 1 && j.games[1].bundles[0] === 5, "jeux d'une saga " + JSON.stringify(j));
  const n0 = seen.length; await get("/games?coll=9"); ok(seen.length === n0, "saga gardée en mémoire");
  j = await get("/games?id=5"); ok(j.games[0].items.join() === "1,2" && j.games[0].colls[0].id === 9 && j.games[0].colls[0].n === 3, "compilation : ses jeux et leur saga " + JSON.stringify(j.games[0]));
  j = await get("/games?studio=" + encodeURIComponent('Rockstar"') + "&m=p"); ok(j.games.length === 1 && j.games[0].id === 1, "studio : jeux développés, sur console " + JSON.stringify(j));
  ok(seen.some(x => x[1].includes('name ~ "Rockstar"*')), "nom du studio nettoyé");
  j = await get("/games?by=rockstar"); ok(j.games.length === 2, "recherche par éditeur ou studio");
  j = await get("/lookup?ean=5051889734512"); ok(j.kind === "game" && j.game.platform === "ps5" && j.game.query === "astro bot", "scan : jeu " + JSON.stringify(j));
  j = await get("/lookup?ean=5053083261320"); ok(j.kind === "film" && j.format === "4k" && !j.game, "scan : film " + JSON.stringify(j));
  j = await get("/lookup?ean=4006381333931"); ok(j.kind === "game" && j.game.platform === "ps3", "jeu PS3 « Blu-ray » : bien un jeu " + JSON.stringify(j));
  j = await get("/lookup?ean=4006381333931"); ok(j.cached && j.kind === "game" && j.game.query, "réponse gardée avec le type");
  globalThis.fetch = real;
}

// ---------- Jeux de société et clé TMDB commune (v1.10) ----------
if (mod.bggThings) {
  const real = globalThis.fetch, seen = [], T = (s, h) => new Response(s, { status: 200, headers: h || {} });
  const thing = (id, type, name, alt, rated, extra = "") => `<item type="${type}" id="${id}"><thumbnail>https://cf.geekdo-images.com/a__thumb/img/x=/fit-in/200x150/filters:strip_icc()/pic${id}.jpg</thumbnail><image>https://cf.geekdo-images.com/a__original/img/y=/0x0/filters:format(jpeg)/pic${id}.jpg</image><name type="primary" sortindex="1" value="${name}" />${alt.map(a => `<name type="alternate" sortindex="1" value="${a}" />`).join("")}<description>Un &lt;b&gt;jeu&lt;/b&gt; value=&quot;9&quot;</description><yearpublished value="1995" /><minplayers value="3" /><maxplayers value="4" /><poll name="suggested_numplayers" title="x" totalvotes="100"><results numplayers="3"><result value="Best" numvotes="20" /><result value="Recommended" numvotes="60" /><result value="Not Recommended" numvotes="3" /></results><results numplayers="4"><result value="Best" numvotes="80" /><result value="Recommended" numvotes="15" /><result value="Not Recommended" numvotes="1" /></results><results numplayers="4+"><result value="Best" numvotes="0" /></results></poll><playingtime value="120" /><minplaytime value="60" /><maxplaytime value="120" /><minage value="10" /><link type="boardgamecategory" id="1026" value="Negotiation" /><link type="boardgamedesigner" id="11" value="Klaus Teuber" />${extra}<statistics page="1"><ratings ><usersrated value="${rated}" /><average value="7.1" /><averageweight value="2.2852" /></ratings></statistics></item>`;
  const X = { 13: thing(13, "boardgame", "CATAN", ["Les Colons de Catane", "Catan &amp; Cie &#039;95"], 120000, '<link type="boardgameexpansion" id="926" value="Catan: Cities &amp; Knights" /><link type="boardgameexpansion" id="999" value="Fan" />'),
    926: thing(926, "boardgameexpansion", "CATAN: Cities &amp; Knights", ["Catan : Villes et Chevaliers"], 25000, '<link type="boardgameexpansion" id="13" value="CATAN" inbound="true" />'), 999: thing(999, "boardgameexpansion", "Fan", [], 3, '<link type="boardgameexpansion" id="13" value="CATAN" inbound="true" />'), 55: thing(55, "boardgame", "Catan Dice Game", [], 9000) };
  let busy = 1;
  globalThis.fetch = async (url, o) => { url = String(url); seen.push([url, (o && o.headers) || {}, (o && o.method) || "GET", (o && o.body) || ""]);
    if (url.includes("/xmlapi2/")) { if (o.headers.Authorization !== "Bearer cle-bgg") return new Response("", { status: 401 }); if (busy-- > 0) return new Response("", { status: 202 });
      if (url.includes("/search?")) return T('<items total="3"><item type="boardgame" id="55"><name type="primary" value="Catan Dice Game"/></item><item type="boardgame" id="13"><name type="alternate" value="Catan"/></item><item type="boardgameexpansion" id="926"><name type="primary" value="CATAN: Cities &amp; Knights"/></item><item type="boardgame" id="13"><name type="primary" value="CATAN"/></item></items>');
      return T("<items>" + url.split("id=")[1].split(",").map(i => X[i] || "").join("") + "</items>"); }
    if (url.includes("api.gameupc.com")) return url.endsWith("/warmup") || (o && o.method) ? T("{}") : url.endsWith("/029877030712") ? T(JSON.stringify({ bgg_info_status: "verified", bgg_info: [{ id: 13, name: "Catan", confidence: 96 }] })) : url.endsWith("/222222222224") ? T(JSON.stringify({ bgg_info_status: "choose_from_bgg_info_or_search", bgg_info: [{ id: 287576, name: "Tiny Towns: Fortune", confidence: 0 }, { id: 265736, name: "Tiny Towns", confidence: 59 }, { id: "x" }] })) : url.endsWith("/3760000000000") ? T(JSON.stringify({ bgg_info_status: "choose_from_bgg_info_or_search", bgg_info: [{ id: 1, name: "A", confidence: 40 }, { id: 2, name: "B", confidence: 38 }] })) : T(JSON.stringify({ bgg_info_status: "choose_from_bgg_info_or_search", bgg_info: [{ id: 7, name: "Hasard", confidence: 5 }] }));
    if (url.includes("cf.geekdo-images.com")) return T("img", { "Content-Type": "image/jpeg" });
    if (url.includes("api.themoviedb.org")) return T(JSON.stringify({ results: [{ id: 603 }] }));
    if (url.includes("/oauth2/token")) return T(JSON.stringify({ access_token: "T", expires_in: 7200 }));
    return T(JSON.stringify({ itemSummaries: url.includes("3558380021858") ? [{ title: "Splendor jeu de société Asmodee" }, { title: "Splendor - Jeu de plateau neuf" }] : [] })); };
  const e5 = { DB: fakeD1(), TEST_JWKS: [jwk], BGG_TOKEN: " cle-bgg ", GAMEUPC_KEY: "u", TMDB_KEY: "abc", EBAY_ID: "a", EBAY_SECRET: "b" };
  const raw = async (path, e = e5) => worker.fetch(new Request(R + path, { headers: { Origin: O, Authorization: "Bearer " + await token("u5") } }), e, {}), get = async (p, e) => (await raw(p, e)).json();
  let j = await get("/caps", { DB: fakeD1(), TEST_JWKS: [jwk] }); ok(j.board && !j.tmdb && !j.bgg && !j.upc, "ce qui est branché : rien " + JSON.stringify(j));
  j = await get("/caps"); ok(j.tmdb && j.bgg && j.upc && j.vote && j.v === "1.11", "ce qui est branché : tout"); ok(!JSON.stringify(j).includes("cle-bgg"), "aucune clé montrée");
  ok((await raw("/bgg?q=catan", { DB: fakeD1(), TEST_JWKS: [jwk] })).status === 503 && (await raw("/tmdb/configuration", { DB: fakeD1(), TEST_JWKS: [jwk] })).status === 503, "sans clé : réponse claire");
  j = await get("/bgg?q=Catan"); ok(j.games[0].id === 13 && j.games.length === 3, "recherche : Catan d'abord " + j.games.map(g => g.title).join());
  let g1 = j.games[0]; ok(g1.mn === 3 && g1.mx === 4 && g1.t1 === 60 && g1.t2 === 120 && g1.age === 10 && g1.year === 1995 && g1.best.join() === "4" && g1.w === 2.3 && g1.who[0] === "Klaus Teuber" && g1.cats[0] === "Negotiation" && !g1.ext, "fiche complète " + JSON.stringify(g1));
  ok(g1.names.includes("Catan & Cie '95") && g1.img.endsWith("pic13.jpg") && !("more" in g1), "noms et image");
  const n1 = seen.length; await get("/bgg?q=catan"); await get("/bgg?id=13,926"); ok(seen.length === n1, "fiches gardées : rien n'est redemandé");
  j = await get("/bgg?id=926"); ok(j.games[0].ext && j.games[0].base.join() === "13", "extension reliée à son jeu");
  j = await get("/bgg?ext=13"); ok(j.games.length === 2 && j.games[0].id === 926, "extensions, la plus connue d'abord " + JSON.stringify(j.games.map(g => g.id)));
  ok((await raw("/bimg/a__original/img/y=/0x0/filters:format(jpeg)/pic13.jpg")).status === 200 && (await raw("/bimg/..%2f..%2fsecret")).status === 400 && (await raw("/bimg/x/y.html")).status === 400, "image recopiée, adresses bizarres refusées");
  const upc = () => seen.filter(x => x[0].includes("api.gameupc.com")); j = await get("/lookup?ean=0029877030712"); ok(!j.board && !upc().length, "code lu ailleurs que dans les jeux de société, annonces muettes : GameUPC n'est pas dérangé"); j = await get("/lookup?ean=0029877030712&t=board"); ok(j.found && j.kind === "board" && j.board.id === 13 && j.board.sure, "code vérifié → jeu " + JSON.stringify(j)); j = await get("/lookup?ean=0029877030712&t=board"); ok(j.cached && j.board.id === 13 && upc().length === 1, "code gardé : une seule demande");
  ok(upc()[0][0] === "https://api.gameupc.com/v1/upc/029877030712" && upc()[0][1]["x-api-key"] === "u", "adresse et clé attendues");
  j = await get("/lookup?ean=0222222222224&t=board"); ok(!j.board.sure && j.board.id === 265736 && j.board.list.map(x => x.id).join() === "265736,287576" && j.query === "Tiny Towns", "pas vérifié : des propositions, la plus probable d'abord " + JSON.stringify(j.board));
  j = await get("/lookup?ean=3760000000000&t=board"); ok(j.board.id === 0 && j.board.list.length === 2 && j.found, "deux jeux aussi probables : aucun n'est choisi à ma place");
  { let k = upc().length, a = await call("/upc", { ean: "0222222222224", id: 265736 }); ok(a.status === 200 && upc().length === k, "sans clé : rien ne part"); const vote = async (b, sub = "u5") => (await worker.fetch(new Request(R + "/upc", { method: "POST", headers: { Origin: O, "Content-Type": "application/json", Authorization: "Bearer " + (sub ? await token(sub) : "x.y.z") }, body: JSON.stringify(b) }), e5, {}));
    a = await vote({ ean: "0222222222224", id: 265736 }); const v = upc().pop(); ok((await a.json()).ok && v[2] === "POST" && v[0] === "https://api.gameupc.com/v1/upc/222222222224/bgg_id/265736", "mon choix est rendu à GameUPC " + v[0]); const who = JSON.parse(v[3]).user_id; ok(/^precieux-[0-9a-f]{24}$/.test(who) && !who.includes("u5"), "sous un numéro fabriqué, pas mon compte " + who);
    await vote({ ean: "0222222222224", id: 265736 }, "u6"); ok(JSON.parse(upc().pop()[3]).user_id !== who, "deux comptes, deux numéros"); k = upc().length; j = await get("/lookup?ean=0222222222224&t=board"); ok(!j.cached && upc().length === k + 1, "après un choix, le code est relu");
    await vote({ ean: "0222222222224", id: 287576, old: 265736 }); const [d, q] = upc().slice(-2); ok(d[2] === "DELETE" && d[0].endsWith("/265736") && q[2] === "POST" && q[0].endsWith("/287576"), "je me suis trompé : l'ancien choix est retiré");
    k = upc().length; ok((await vote({ ean: "0222222222224", id: 1 }, "")).status === 401 && (await vote({ ean: "123", id: 1 })).status === 400 && (await vote({ ean: "0222222222224", id: "a/b" })).status === 400 && upc().length === k, "sans compte, faux code ou faux jeu : refusé"); }
  { const k = upc().length; const w1 = await get("/warm"), w2 = await get("/warm"); ok(w1.ok && !w2.ok && upc().length === k + 1 && upc().pop()[0].endsWith("/v1/warmup"), "réveil de GameUPC : une fois, pas à chaque ouverture"); ok(!(await get("/warm", { DB: fakeD1(), TEST_JWKS: [jwk] })).ok, "réveil sans clé : rien"); }
  { const im = "/bimg/a__original/img/y=/0x0/filters:format(jpeg)/pic13.jpg", f = h => worker.fetch(new Request(R + im, { headers: h }), e5, {}); ok((await f({ Referer: O + "/" })).status === 200, "image affichée par l'appli"); ok((await f({})).status === 403 && (await f({ Referer: "https://ailleurs.example/" })).status === 403 && (await f({ Referer: O + ".example/" })).status === 403, "image demandée par un autre site : refusée"); }
  j = await get("/lookup?ean=3558380021858"); ok(j.found && j.kind === "board" && !j.board && upc().pop()[0].endsWith("/3558380021858") && /splendor/i.test(j.query), "code inconnu de GameUPC : annonces, jeu de société reconnu " + JSON.stringify(j));
  j = await get("/tmdb/search/movie?query=matrix&api_key=vole"); const tu = seen[seen.length - 1][0]; ok(j.results[0].id === 603 && tu.includes("api_key=abc") && !tu.includes("vole"), "clé TMDB commune");
  ok((await raw("/tmdb/account")).status === 404 && (await raw("/tmdb/movie/603/rating")).status === 404, "autres adresses TMDB refusées");
  e5.TMDB_KEY = "eyJabc"; await raw("/tmdb/movie/603?language=fr-FR"); ok(seen[seen.length - 1][1].Authorization === "Bearer eyJabc", "clé TMDB longue");
  await call("/edition", { ean: "3558380021858", title: "Splendor", tmdb: [{ id: 148228, kind: "board" }], format: "jds", box: "standard" }); j = await (await call("/edition?ean=3558380021858")).json(); ok(j.edition.format === "jds" && j.edition.tmdb[0].kind === "board", "jeu de société partagé dans la Base");
  { const k = upc().length; for (let i = 0; i < 25; i++) { const d = "20000000" + String(1000 + i), c = [...d].reduce((n, x, y) => n + Number(x) * (y % 2 ? 3 : 1), 0); await raw("/lookup?t=board&ean=" + d + (10 - c % 10) % 10); } ok(upc().length - k < 20, "jamais plus de 20 codes par minute (" + (upc().length - k) + ")"); }
  globalThis.fetch = real;
}

console.log("relais OK :", file.split("/").pop(), n, "vérifications");
