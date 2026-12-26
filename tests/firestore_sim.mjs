/* Petit serveur Firestore local (protocole WebChannel du SDK web), pour faire tourner le VRAI SDK Firebase sans toucher à la vraie base.
   Sert aussi les fichiers du dépôt. Compte les lectures et les octets envoyés, comme la facture de Firestore. Rien n'est écrit sur le disque.
   node firestore_sim.mjs <port> <dossier du site>
   Commandes de test : GET /__/etat · POST /__/mode {"off":true} · {"lent":ms} fichiers du site servis en retard · POST /__/raz · GET /__/docs?col=... · POST /__/pose [{path,data}] */
import http from "node:http"; import fs from "node:fs"; import path from "node:path"; import crypto from "node:crypto";
const [PORT, ROOT] = [Number(process.argv[2] || 8899), process.argv[3] || "."];
const DB = "projects/obsede-5a870/databases/(default)", DOCS = DB + "/documents/";
const docs = new Map();            // chemin → { fields, v (n° de version) }
let v = 1, lent = 0, off = false, refuse = null, maxi = 1048576; const st = { reads: 0, writes: 0, deletes: 0, out: 0, byCol: {}, commits: 0, rejects: 0 };
const T0 = Date.now(), iso = n => new Date(T0 + n).toISOString().replace("Z", "000Z"), tok = n => Buffer.from(String(n)).toString("base64");
const listens = new Set(), sess = new Map();
/* v1.29 : mêmes conditions que firestore.rules, récrites ici à la main (le vrai moteur de règles de Google n'est pas joignable depuis les tests). regles : "" = aucune, "1.28" = chacun chez soi, "1.29" = et les liens de partage. */
let regles = ""; const refus = [];
function permis(uid, quoi, p, neuf){
  if (!regles) return true; const x = p.slice(DOCS.length).split("/"), old = docs.get(p), o = old && decF(old.fields); let ok = false;
  if (x[0] === "users") ok = !!uid && x[1] === uid;
  else if (x[0] === "shares" && x.length === 2 && regles === "1.29") { const n = neuf && decF(neuf), valide = d => Object.keys(d).every(k => ["uid", "v", "at", "up", "d"].includes(k)) && d.uid === uid && Number.isInteger(d.v) && typeof d.at === "number" && typeof d.up === "number" && typeof d.d === "string" && d.d.length < 800000;
    ok = quoi === "get" ? true : quoi === "list" || !uid ? false : quoi === "delete" ? !!o && o.uid === uid : o ? o.uid === uid && valide(n) : /^[A-Za-z0-9_-]{22,40}$/.test(x[1]) && valide(n); }
  if (!ok) refus.push([uid || "personne", quoi, p.slice(DOCS.length)]); return ok;
}
const qui = t => { const m = /Authorization:\s*Bearer\s+[^.\s]*\.([^.\s]+)\./i.exec(t || ""); try { return m ? JSON.parse(Buffer.from(m[1], "base64url").toString()).sub || "" : ""; } catch(e){ return ""; } };
const enc = x => x === null || x === undefined ? { nullValue: null } : typeof x === "boolean" ? { booleanValue: x } : typeof x === "number" ? (Number.isInteger(x) ? { integerValue: String(x) } : { doubleValue: x }) : typeof x === "string" ? { stringValue: x } : Array.isArray(x) ? { arrayValue: { values: x.map(enc) } } : { mapValue: { fields: Object.fromEntries(Object.entries(x).map(([k, y]) => [k, enc(y)])) } };
const dec = f => "nullValue" in f ? null : "booleanValue" in f ? f.booleanValue : "integerValue" in f ? Number(f.integerValue) : "doubleValue" in f ? Number(f.doubleValue) : "stringValue" in f ? f.stringValue : "arrayValue" in f ? (f.arrayValue.values || []).map(dec) : "mapValue" in f ? decF(f.mapValue.fields || {}) : null;
const decF = o => Object.fromEntries(Object.entries(o || {}).map(([k, x]) => [k, dec(x)]));
const size = f => Buffer.byteLength(JSON.stringify(f));
class Chan {   // une session WebChannel
  constructor(kind){ this.kind = kind; this.sid = crypto.randomBytes(8).toString("hex"); this.g = crypto.randomBytes(8).toString("hex"); this.n = 0; this.q = []; this.sent = []; this.back = null; this.targets = new Map(); this.dead = false; sess.set(this.sid, this); }
  raw(arr){ const s = JSON.stringify(arr); return `${s.length}\n${s}`; }
  send(o){ const id = ++this.n; this.q.push([id, [o]]); this.flush(); }
  flush(){   // comme le vrai serveur : une réponse est coupée après environ 1 Mo, le SDK en rouvre une
    while (this.back && this.q.length && !off) { let L = [], n = 0; while (this.q.length && n < 256000) { const x = this.q.shift(); this.sent.push(x); L.push(x); n += JSON.stringify(x).length; } const t = this.raw(L); st.out += Buffer.byteLength(t); this.sentNow = (this.sentNow || 0) + t.length; this.back.write(t); if (this.once || this.sentNow > 1e6) { this.back.end(); this.back = null; this.sentNow = 0; } } }
  ack(n){ this.sent = this.sent.filter(x => x[0] > n); }
  close(){ this.dead = true; if (this.back) this.back.end(); sess.delete(this.sid); listens.delete(this); }
}
const colOf = p => { const x = p.slice(DOCS.length).split("/"); return x[x.length - 2]; };
const hits = (t, p) => t.docs ? t.docs.includes(p) : p.startsWith(t.parent) && p.slice(t.parent.length).split("/").length === 1;
function docMsg(p, d, ids){ st.reads++; const c = colOf(p); st.byCol[c] = (st.byCol[c] || 0) + 1; return { documentChange: { document: { name: p, fields: d.fields, createTime: iso(d.v), updateTime: iso(d.v) }, targetIds: ids } }; }
function onListen(ch, m){
  if (m.removeTarget) { ch.targets.delete(m.removeTarget); ch.send({ targetChange: { targetChangeType: "REMOVE", targetIds: [m.removeTarget] } }); return; }
  const a = m.addTarget, id = a.targetId, q = a.query && a.query.structuredQuery, t = a.documents ? { docs: a.documents.documents } : { parent: a.query.parent + "/" + q.from[0].collectionId + "/" };
  if (t.docs ? t.docs.some(p => !permis(ch.uid, "get", p)) : !permis(ch.uid, "list", t.parent + "x")) { ch.send({ targetChange: { targetChangeType: "REMOVE", targetIds: [id], cause: { code: 7, message: "Missing or insufficient permissions." } } }); return; }
  ch.targets.set(id, t); listens.add(ch); ch.send({ targetChange: { targetChangeType: "ADD", targetIds: [id] } });
  // Reprise : Firestore renvoie tout si l'écoute est coupée depuis plus de 30 min ; ici, toujours tout (cas courant : une ouverture d'appli)
  if (t.docs) t.docs.forEach(p => { const d = docs.get(p); d ? ch.send(docMsg(p, d, [id])) : ch.send({ documentDelete: { document: p, readTime: iso(v), removedTargetIds: [id] } }); });
  else { const L = [...docs].filter(([p]) => hits(t, p)); L.forEach(([p, d]) => ch.send(docMsg(p, d, [id]))); if (a.resumeToken || a.readTime) ch.send({ filter: { targetId: id, count: L.length } }); }
  ch.send({ targetChange: { targetChangeType: "CURRENT", targetIds: [id], resumeToken: tok(v), readTime: iso(v) } }); ch.send({ targetChange: { targetChangeType: "NO_CHANGE", targetIds: [], resumeToken: tok(v), readTime: iso(v) } });
}
function tell(changed){ for (const ch of listens) { let any = false; for (const [p, d] of changed) { const ids = [...ch.targets].filter(([, t]) => hits(t, p)).map(([i]) => i); if (!ids.length) continue; any = true; ch.send(d ? docMsg(p, d, ids) : { documentDelete: { document: p, readTime: iso(v), removedTargetIds: ids } }); } if (ch.targets.size) ch.send({ targetChange: { targetChangeType: "NO_CHANGE", targetIds: [], resumeToken: tok(v), readTime: iso(v) } }); } }
function onWrite(ch, m){
  if (!m.writes) { ch.send({ streamId: "s", streamToken: tok(0) }); return; }
  const non = m.writes.some(w => !permis(ch.uid, w.delete ? "delete" : "write", w.update ? w.update.name : w.delete, w.update && w.update.fields));
  if (non) { st.rejects++; ch.send({ error: { code: 403, status: "PERMISSION_DENIED", message: "Missing or insufficient permissions." } }); setTimeout(() => ch.close(), 50); return; }
  const bad = m.writes.length > 500 ? "INVALID_ARGUMENT" : m.writes.some(w => w.update && size(w.update.fields) > maxi) ? "INVALID_ARGUMENT" : refuse && m.writes.some(w => new RegExp(refuse.col).test(colOf(w.update ? w.update.name : w.delete))) ? refuse.status : null;
  if (bad) { st.rejects++; ch.send({ error: { code: { INVALID_ARGUMENT: 400, RESOURCE_EXHAUSTED: 429, PERMISSION_DENIED: 403 }[bad], status: bad, message: "refusé par le serveur de test" } }); setTimeout(() => ch.close(), 50); return; }
  v++; st.commits++; const changed = new Map();
  for (const w of m.writes) { if (w.update) { const d = { fields: w.update.fields || {}, v }; docs.set(w.update.name, d); changed.set(w.update.name, d); st.writes++; } else if (w.delete) { docs.delete(w.delete); changed.set(w.delete, null); st.deletes++; } }
  ch.send({ streamToken: tok(v), writeResults: m.writes.map(() => ({ updateTime: iso(v) })), commitTime: iso(v) }); tell(changed);
}
const MIME = { html: "text/html", js: "text/javascript", json: "application/json", png: "image/png", wasm: "application/wasm", webmanifest: "application/manifest+json" };
http.createServer((req, res) => {
  const u = new URL(req.url, "http://x"), P = u.searchParams; let body = []; req.on("data", b => body.push(b)); req.on("end", () => { body = Buffer.concat(body).toString();
    const J = o => { res.writeHead(200, { "content-type": "application/json" }); res.end(JSON.stringify(o)); };
    if (u.pathname.startsWith("/__/")) { const k = u.pathname.slice(4);
      if (k === "etat") return J({ ...st, docs: docs.size, bytes: [...docs.values()].reduce((n, d) => n + size(d.fields), 0) });
      if (k === "mode") { const m = JSON.parse(body || "{}"); if ("off" in m) { off = m.off; if (off) for (const c of [...sess.values()]) c.close(); } if ("refuse" in m) refuse = m.refuse; if ("lent" in m) lent = m.lent; if ("maxi" in m) maxi = m.maxi; if ("regles" in m) regles = m.regles; return J({ off, refuse }); }
      if (k === "raz") { Object.assign(st, { reads: 0, writes: 0, deletes: 0, out: 0, byCol: {}, commits: 0, rejects: 0 }); return J({}); }
      if (k === "refus") return J(refus.splice(0)); if (k === "vide") { docs.clear(); return J({}); }
      if (k === "docs") { const c = P.get("col"), o = {}; for (const [p, d] of docs) if (!c || colOf(p) === c) o[p.slice(DOCS.length)] = decF(d.fields); return J(o); }
      if (k === "pose") { v++; const ch = new Map(); for (const x of JSON.parse(body)) { const p = DOCS + x.path; if (x.data === null) { docs.delete(p); ch.set(p, null); } else { const d = { fields: enc(x.data).mapValue.fields, v }; docs.set(p, d); ch.set(p, d); } } tell(ch); return J({ n: docs.size }); } }
    const m = /google\.firestore\.v1\.Firestore\/(Listen|Write)\/channel/.exec(u.pathname);
    if (m) {
      if (off) return req.socket.destroy();
      const H = { "content-type": "text/plain; charset=utf-8", "cache-control": "no-cache, no-store" }, sid = P.get("SID");
      if (!sid) { const ch = new Chan(m[1]); ch.uid = qui(P.get("$httpHeaders") || "") || qui(new URLSearchParams(body).get("headers") || "") || qui(decodeURIComponent(body)) || qui("Authorization: " + (req.headers.authorization || "")); res.writeHead(200, { ...H, "X-HTTP-Session-Id": ch.g }); const t = JSON.stringify([[0, ["c", ch.sid, "", 8, 12, 30000]]]); res.end(`${t.length}\n${t}`); read(ch, body); return; }
      const ch = sess.get(sid); if (!ch) { res.writeHead(400, H); return res.end("Unknown SID"); }
      if (P.get("TYPE") === "terminate") { ch.close(); res.writeHead(200, H); return res.end(); }
      if (req.method === "GET") { if (ch.back) ch.back.end(); res.writeHead(200, H); ch.back = res; ch.once = P.get("CI") === "1"; ch.sentNow = 0; ch.ack(Number(P.get("AID") || 0)); ch.q = [...ch.sent, ...ch.q]; ch.sent = [];   /* pas encore reçus par l'appli : renvoyés, comme le vrai serveur */ res.on("close", () => { if (ch.back === res) ch.back = null; }); ch.flush(); return; }
      if (P.has("AID")) ch.ack(Number(P.get("AID")));
      res.writeHead(200, H); const t = JSON.stringify([1, ch.n, 0]); res.end(`${t.length}\n${t}`); read(ch, body); return;
    }
    if (/firestore/i.test(u.pathname)) { res.writeHead(404); return res.end(); }
    let f = path.join(ROOT, decodeURIComponent(u.pathname)); if (f.endsWith("/")) f += "index.html";
    setTimeout(() => fs.readFile(f, (e, b) => { if (e) { res.writeHead(404); return res.end(); } const ext = f.split(".").pop(); if (/index\.html$/.test(f)) b = Buffer.from(b.toString().replace('location.protocol === "https:"', "true").replaceAll("fb.initializeFirestore(app, {", `fb.initializeFirestore(app, { host: "127.0.0.1:${PORT}", ssl: false, `).replace("/* ---------- Démarrage ---------- */", "window.__dbg = () => JSON.stringify({ loaded: sync.loaded, server: sync.server, gen: sync.gen, out: sync.out, bank: bank.on, phase, user: user && user.uid, sheet: ui.sheet && ui.sheet.type });")); res.writeHead(200, { "content-type": MIME[ext] || "application/octet-stream" }); res.end(b); }), lent);
  });
}).listen(PORT, "127.0.0.1", () => console.log("prêt", PORT));
function read(ch, body){ const q = new URLSearchParams(body), n = Number(q.get("count") || 0), o = Number(q.get("ofs") || 0); for (let i = 0; i < n; i++) { const d = q.get(`req${i}___data__`); if (!d) continue; const m = JSON.parse(d); if (process.env.VOIR) console.log(ch.kind, "<", d.slice(0, 300)); ch.kind === "Listen" ? onListen(ch, m) : onWrite(ch, m); } }
setInterval(() => { for (const c of sess.values()) if (c.back && !off) { const s = c.raw([[++c.n, ["noop"]]]); c.back.write(s); } }, 20000);
