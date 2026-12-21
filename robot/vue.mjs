/* Signature (petite empreinte chiffrée) de l'image de chaque carte, pour que l'appli reconnaisse une carte filmée. Aucune image n'est gardée ni publiée.
   out/v/<jeu>.bin  DIM octets par carte · out/v/<jeu>.json { sig, dim, s: [séries], k: "place de série|id|image" par ligne } · out/v/norme.json moyenne et échelle (fixées une fois)
   index.json : games[].v = n° de la copie des signatures, games[].vn = cartes reconnaissables */
import fs from "node:fs"; import crypto from "node:crypto"; import sharp from "sharp"; import { describe, DIM, SIG } from "../carte-vue.js";
const OUT = "out", J = f => { try { return JSON.parse(fs.readFileSync(f, "utf8")); } catch { return null; } }, I = J(OUT + "/index.json"), T0 = Date.now(), report = {};
const GAMES = ["pokemon", "onepiece", "lorcana", "riftbound", "cat80", "cat27", "altered", "cat23", "cat85"]; let lent = 0, left = Number(process.env.IMAGES || 34000);
const TT = "https://tcgplayer-cdn.tcgplayer.com/product/{}_200w.jpg";
fs.mkdirSync(OUT + "/v", { recursive: true });
const urlOf = (f, i) => /^https?:/.test(i) ? i : i[0] === "#" ? TT.replace("{}", i.slice(1).split("|")[0]) : f.t && f.t[0] ? f.t[0].replace("{}", i) : "";
async function sig(u){
  for (let k = 0; k < 3; k++) try {
    const r = await fetch(u, { headers: { "User-Agent": "Precieux-catalogue/1.0 (+https://github.com/ThieuThieuDi/bluraytheque)" }, signal: AbortSignal.timeout(20000) }); if (r.status === 404 || r.status === 403) return null; if (!r.ok) throw new Error(r.status);
    const { data, info } = await sharp(Buffer.from(await r.arrayBuffer())).resize({ width: 245, withoutEnlargement: true }).ensureAlpha().raw().toBuffer({ resolveWithObject: true }), w = info.width, h = info.height;
    if (w > h) return null; return describe({ data, width: w, height: h }, [[0, 0], [w, 0], [w, h], [0, h]]);
  } catch (e) { if (k === 2) return undefined; await new Promise(r => setTimeout(r, 1500 * (k + 1))); }
}
let norm = J(OUT + "/v/norme.json"); if (norm && norm.sig !== SIG) norm = null;
const pack = d => { const o = new Float64Array(DIM); let s = 0; for (let i = 0; i < DIM; i++) { o[i] = (d[i] - norm.m[i]) / norm.s[i]; s += o[i] * o[i]; } s = 127 * 4 / Math.sqrt(s || 1); return Int8Array.from(o, x => Math.max(-127, Math.min(127, Math.round(x * s)))); };
for (const k of GAMES) {
  const g = I && I.games.find(g => g.k === k); if (!g) continue; const L = J(`${OUT}/g/${k}.json`) || [], was = J(`${OUT}/v/${k}.json`), bin = was && was.sig === SIG && norm && fs.existsSync(`${OUT}/v/${k}.bin`) ? fs.readFileSync(`${OUT}/v/${k}.bin`) : null, M = new Map();
  if (bin) was.k.split("\n").forEach((l, i) => { const [s, id, im] = l.split("\t"); M.set(was.s[s] + "\t" + id + "\t" + im, bin.subarray(i * DIM, (i + 1) * DIM)); });
  const S = [], all = []; L.forEach(x => { const f = J(`${OUT}/s/${k}/${x[0]}.json`); if (!f || !f.c.length) return; const si = S.push(x[0]) - 1; f.c.forEach(c => { if (c[3]) all.push({ si, id: c[0], im: c[3], u: urlOf(f, c[3]), d: M.get(x[0] + "\t" + c[0] + "\t" + c[3]) }); }); });
  const todo = all.filter(c => !c.d).sort((a, b) => /optcgapi/.test(a.u) - /optcgapi/.test(b.u)).slice(0, left); left -= todo.length; let i = 0, ko = 0; await Promise.all(Array.from({ length: 10 }, async () => { while (i < todo.length && Date.now() - T0 < 25 * 60000) { const c = todo[i++]; if (/optcgapi/.test(c.u) && ++lent > 500) continue; c.raw = await sig(c.u); if (!c.raw) ko++; } }));
  if (!norm) { const R = todo.filter(c => c.raw); if (R.length < 2000) { report[k] = "pas assez d'images pour fixer l'échelle : " + R.length; continue; } const m = new Array(DIM).fill(0), s = new Array(DIM).fill(0); R.forEach(c => { for (let j = 0; j < DIM; j++) m[j] += c.raw[j] / R.length; }); R.forEach(c => { for (let j = 0; j < DIM; j++) s[j] += (c.raw[j] - m[j]) ** 2 / R.length; }); norm = { sig: SIG, dim: DIM, m: m.map(x => +x.toPrecision(6)), s: s.map(x => +Math.sqrt(x).toPrecision(6)) }; fs.writeFileSync(OUT + "/v/norme.json", JSON.stringify(norm)); }
  todo.forEach(c => { if (c.raw) c.d = pack(c.raw); }); const ok = all.filter(c => c.d); if (!ok.length) continue;
  const B = Buffer.concat(ok.map(c => Buffer.from(c.d.buffer, c.d.byteOffset, DIM))), K = ok.map(c => `${c.si}\t${c.id}\t${c.im}`).join("\n"); fs.writeFileSync(`${OUT}/v/${k}.bin`, B); fs.writeFileSync(`${OUT}/v/${k}.json`, JSON.stringify({ sig: SIG, dim: DIM, s: S, k: K }));
  g.v = crypto.createHash("sha1").update(B).update(K).digest("hex").slice(0, 10); g.vn = ok.length; report[k] = { cartes: all.length, reconnaissables: ok.length, nouvelles: todo.length, sansImage: ko };
}
/* v1.20 : les paquets scellés (boosters), pour que le scan les reconnaisse aussi. Image TCGplayer, fond blanc retiré.
   out/v/scelles.bin · out/v/scelles.json { sig, s: ["jeu|série"], k: "place\tid de l'objet\timage" } · index.json : vz, vzn */
const ZG = ["pokemon", "onepiece", "lorcana", "riftbound", "magic"], ZBAD = /bundle|set of|case|double|box|display|lot\b|kit|deck|tin/i;
async function zsig(u){
  for (let k = 0; k < 3; k++) try {
    const r = await fetch(u, { headers: { "User-Agent": "Precieux-catalogue/1.0 (+https://github.com/ThieuThieuDi/bluraytheque)" }, signal: AbortSignal.timeout(20000) }); if (r.status === 404 || r.status === 403) return null; if (!r.ok) throw new Error(r.status);
    const t = await sharp(Buffer.from(await r.arrayBuffer())).flatten({ background: "#ffffff" }).trim({ background: "#ffffff", threshold: 30 }).toBuffer();
    const { data, info } = await sharp(t).resize({ height: 300, withoutEnlargement: true }).ensureAlpha().raw().toBuffer({ resolveWithObject: true }), w = info.width, h = info.height, ra = w / h;
    if (ra < .42 || ra > .8) return null; return describe({ data, width: w, height: h }, [[0, 0], [w, 0], [w, h], [0, h]]);
  } catch (e) { if (k === 2) return undefined; await new Promise(r => setTimeout(r, 1500 * (k + 1))); }
}
if (norm && I) {
  const was = J(OUT + "/v/scelles.json"), bin = was && was.sig === SIG && fs.existsSync(OUT + "/v/scelles.bin") ? fs.readFileSync(OUT + "/v/scelles.bin") : null, M = new Map(), S = [], all = [];
  if (bin) was.k.split("\n").forEach((l, i) => { const [s, id, im] = l.split("\t"); M.set(was.s[s] + "\t" + id + "\t" + im, bin.subarray(i * DIM, (i + 1) * DIM)); });
  for (const k of ZG) { const Z = J(`${OUT}/z/${k}.json`); if (!Z) continue; const sets = new Map(); Z.e.forEach(([si, zi, t, n]) => { if (t !== 0 || ZBAD.test(n)) return; const set = Z.s[si]; if (!sets.has(set)) sets.set(set, J(`${OUT}/s/${k}/${set}.json`)); const f = sets.get(set), z = f && f.z && f.z[zi]; if (!z || !z[3]) return; const key = k + "|" + set; let s = S.indexOf(key); if (s < 0) s = S.push(key) - 1; all.push({ si: s, id: z[0], im: z[3], u: `https://tcgplayer-cdn.tcgplayer.com/product/${z[3]}_in_1000x1000.jpg`, d: M.get(key + "\t" + z[0] + "\t" + z[3]) }); }); }
  const todo = all.filter(c => !c.d); let i = 0, ko = 0; await Promise.all(Array.from({ length: 8 }, async () => { while (i < todo.length && Date.now() - T0 < 40 * 60000) { const c = todo[i++]; c.raw = await zsig(c.u); if (!c.raw) ko++; } }));
  todo.forEach(c => { if (c.raw) c.d = pack(c.raw); }); const ok = all.filter(c => c.d);
  if (ok.length) { const B = Buffer.concat(ok.map(c => Buffer.from(c.d.buffer, c.d.byteOffset, DIM))), K = ok.map(c => `${c.si}\t${c.id}\t${c.im}`).join("\n"); fs.writeFileSync(OUT + "/v/scelles.bin", B); fs.writeFileSync(OUT + "/v/scelles.json", JSON.stringify({ sig: SIG, dim: DIM, s: S, k: K })); I.vz = crypto.createHash("sha1").update(B).update(K).digest("hex").slice(0, 10); I.vzn = ok.length; }
  report.scelles = { paquets: all.length, reconnaissables: ok.length, nouveaux: todo.length, sansImage: ko };
}
fs.writeFileSync(OUT + "/index.json", JSON.stringify(I)); const R = J(OUT + "/rapport.json") || {}; R.vue = report; fs.writeFileSync(OUT + "/rapport.json", JSON.stringify(R)); console.log(report);
