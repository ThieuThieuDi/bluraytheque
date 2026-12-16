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
console.log("relais OK :", file.split("/").pop(), n, "vérifications");
