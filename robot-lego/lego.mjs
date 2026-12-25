/* Précieux — robot des sets LEGO® (v1.25).
   Lit les fichiers que Rebrickable met à télécharger (page « Downloads », mise à jour chaque jour) et prépare un catalogue léger pour l'appli, dans la branche « lego » :
   lego.json   { v, at, n, th: [[n° de thème, nom, n° du thème parent ou 0]], s: [[numéro (sans « -1 »), nom, année, n° de thème, pièces, minifigurines, n° d'image ou 0, [sets contenus]]] }
   lf/NN.json  { numéro: [[n° de minifigurine, nom, combien, dans combien de sets, n° d'image ou 0]] }   (64 fichiers, choisis par bucket())
   rapport.json : ce qui a été lu, ce qui manque, les écarts avec la copie d'avant.
   Conditions lues le 25 déc. 2026 : Rebrickable permet tout usage de ses données, commercial compris, et demande de le citer ; pas de téléchargement automatique d'images : ce robot n'en télécharge aucune,
   il garde seulement leur numéro (l'appli affiche l'image depuis leur site, ce qu'ils permettent). Le contenu ne doit pas servir à entraîner une IA.
   Codes-barres : aucune source libre assez fournie (essai du 25 déc. 2026 : Open Products Facts, 52 438 produits, 32 codes LEGO utilisables). L'appli passe par l'agent du relais, puis par le numéro écrit sur la boîte.
   Un doute sur les fichiers (colonne disparue, trop peu de lignes, set témoin faux) : rien n'est publié, l'ancienne copie reste en ligne et le passage est marqué en erreur. */
import fs from "node:fs";
import zlib from "node:zlib";
const UA = "Precieux/1.25 (https://github.com/ThieuThieuDi/bluraytheque; catalogue de sets, deux fois par semaine)";
const CDN = "https://cdn.rebrickable.com/media/", wait = ms => new Promise(r => setTimeout(r, ms));
export const COLS = { themes: ["id", "name", "parent_id"], sets: ["set_num", "name", "year", "theme_id", "num_parts", "img_url"], minifigs: ["fig_num", "name", "num_parts", "img_url"], inventories: ["id", "version", "set_num"], inventory_minifigs: ["inventory_id", "fig_num", "quantity"], inventory_sets: ["inventory_id", "set_num", "quantity"] };

/* CSV avec guillemets, virgules et retours à la ligne dans les champs */
export function csv(t){
  const out = []; let row = [], f = "", q = false; t = String(t).replace(/^\uFEFF/, "");
  for (let i = 0; i < t.length; i++) { const c = t[i];
    if (q) { if (c === '"') { if (t[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
    else if (c === '"') q = true; else if (c === ",") { row.push(f); f = ""; } else if (c === "\n") { row.push(f); out.push(row); row = []; f = ""; } else if (c !== "\r") f += c; }
  if (f || row.length) { row.push(f); out.push(row); } return out;
}
/* Lignes d'un fichier, par nom de colonne. Une colonne attendue qui manque arrête tout. */
export function table(name, t){
  const L = csv(t), head = (L.shift() || []).map(x => x.trim()), miss = COLS[name].filter(c => !head.includes(c)); if (miss.length) throw new Error(`${name} : colonne disparue (${miss.join(", ")}), colonnes lues : ${head.join(", ").slice(0, 200)}`);
  const at = Object.fromEntries(COLS[name].map(c => [c, head.indexOf(c)])), bad = L.filter(r => r.length !== head.length).length; if (bad > L.length * .001 + 1) throw new Error(`${name} : ${bad} lignes illisibles`);
  return L.filter(r => r.length === head.length).map(r => Object.fromEntries(Object.entries(at).map(([c, i]) => [c, r[i]])));
}
const txt = s => String(s || "").replace(/\s+/g, " ").trim(), int = v => { const n = parseInt(v, 10); return Number.isFinite(n) ? n : 0; };
/* « 75257-1 » → « 75257 » ; « 375-2 » et « kc-1-1 » restent entiers, pour toujours retrouver le numéro complet */
export const short = n => { const k = String(n).toLowerCase(), b = k.replace(/-1$/, ""); return /-\d+$/.test(b) ? k : b; };
/* https://cdn…/media/sets/<numéro>/<n° d'image>.jpg → n° d'image ; ancienne forme <numéro>.jpg → -1 */
export const imgOf = (u, num) => { const m = String(u || "").match(/\/media\/sets\/([^/]+?)(?:\/(\d+))?\.jpg$/i); return !m || m[1].toLowerCase() !== String(num).toLowerCase() ? 0 : m[2] ? Number(m[2]) : -1; };
export const bucket = n => { let h = 7; for (const c of String(n)) h = (h * 31 + c.charCodeAt(0)) >>> 0; return String(h % 64).padStart(2, "0"); };
/* Le contenu le plus récent d'un set (plusieurs versions existent parfois) */
export function lastInv(inv){ const m = new Map(); inv.forEach(x => { const k = x.set_num.toLowerCase(), o = m.get(k); if (!o || int(x.version) > int(o.version)) m.set(k, x); }); return m; }

export function build(T){
  const TH = new Map(T.themes.map(t => [int(t.id), { id: int(t.id), name: txt(t.name), up: int(t.parent_id) }])), FIG = new Map(T.minifigs.map(f => [f.fig_num, f])), inv = lastInv(T.inventories), own = new Map([...inv].map(([k, x]) => [x.id, k])), known = new Set(T.sets.map(s => s.set_num.toLowerCase()));
  const figs = new Map(), inc = new Map(), nb = new Map();
  T.inventory_minifigs.forEach(x => { const k = own.get(x.inventory_id); if (!k || !known.has(k) || !FIG.has(x.fig_num)) return; if (!figs.has(k)) figs.set(k, []); figs.get(k).push([x.fig_num, Math.max(1, int(x.quantity))]); if (!nb.has(x.fig_num)) nb.set(x.fig_num, new Set()); nb.get(x.fig_num).add(k); });
  T.inventory_sets.forEach(x => { const k = own.get(x.inventory_id), c = x.set_num.toLowerCase(); if (!k || !known.has(k) || !known.has(c) || c === k) return; if (!inc.has(k)) inc.set(k, []); for (let i = 0; i < Math.min(12, Math.max(1, int(x.quantity))); i++) inc.get(k).push(c); });
  const seen = new Set(), S = [], F = {}; let noTheme = 0, noImg = 0;
  for (const s of T.sets) { const k = s.set_num.toLowerCase(), name = txt(s.name); if (!k || !name || seen.has(k)) continue; seen.add(k); const th = int(s.theme_id); if (!TH.has(th)) noTheme++; const im = imgOf(s.img_url, k); if (!im) noImg++;
    const f = figs.get(k) || [], r = [short(k), name, int(s.year), TH.has(th) ? th : 0, int(s.num_parts), f.reduce((n, x) => n + x[1], 0), im], c = inc.get(k); if (c) r.push(c.map(short)); S.push(r);
    if (f.length) (F[bucket(short(k))] = F[bucket(short(k))] || {})[short(k)] = f.map(([id, q]) => { const g = FIG.get(id); return [int(id.replace(/^fig-/, "")), txt(g.name), q, nb.get(id).size, imgOf(g.img_url, id)]; }); }
  S.sort((a, b) => b[2] - a[2] || String(a[0]).localeCompare(b[0], "en", { numeric: true }));
  return { th: [...TH.values()].map(t => [t.id, t.name, TH.has(t.up) ? t.up : 0]), s: S, F, info: { sets: S.length, themes: TH.size, minifigs: FIG.size, avecMinifigs: figs.size, coffrets: inc.size, sansTheme: noTheme, sansImage: noImg } };
}
/* Sets témoins : numéro, année, début du thème racine, au moins tant de pièces */
const WIT = [["75257", 2019, "Star Wars", 1300], ["10497", 2022, "", 1200], ["21325", 2021, "", 2100], ["375-2", 1978, "", 700], ["10179", 2007, "Star Wars", 5000], ["71772", 2022, "Ninjago", 700]];
export function check(c, old, min = { s: 24000, th: 400, f: 7000 }, wit = WIT){
  const E = [], by = new Map(c.s.map(r => [r[0], r])), T = new Map(c.th.map(t => [t[0], t])), root = i => { let t = T.get(i), k = 0; while (t && t[2] && k++ < 6) t = T.get(t[2]); return t ? t[1] : ""; };
  if (c.s.length < min.s) E.push(`trop peu de sets : ${c.s.length}`); if (c.th.length < min.th) E.push(`trop peu de thèmes : ${c.th.length}`); if (c.info.avecMinifigs < min.f) E.push(`trop peu de sets avec minifigurines : ${c.info.avecMinifigs}`);
  if (c.info.sansTheme > c.s.length * .01) E.push(`${c.info.sansTheme} sets sans thème`); if (c.info.sansImage > c.s.length * .25) E.push(`${c.info.sansImage} sets sans image`); const y = new Date().getFullYear() + 2, by_ = c.s.filter(r => r[2] < 1940 || r[2] > y).length; if (by_ > 20) E.push(`${by_} années impossibles`);
  for (const [n, yr, th, p] of wit) { const r = by.get(n); if (!r) E.push(`témoin ${n} absent`); else if (r[2] !== yr || r[4] < p || th && !root(r[3]).startsWith(th)) E.push(`témoin ${n} faux : ${JSON.stringify(r)} (${root(r[3])})`); }
  if (old && old.s) { if (c.s.length < old.s.length * .98) E.push(`${old.s.length - c.s.length} sets de moins qu'avant`); const gone = old.s.filter(r => !by.has(r[0])).length; if (gone > old.s.length * .02) E.push(`${gone} numéros disparus`); const a = c.s.reduce((n, r) => n + r[5], 0), b = old.s.reduce((n, r) => n + r[5], 0); if (b && a < b * .95) E.push(`minifigurines : ${b} → ${a}`); }
  return E;
}
/* ---------- Passage du robot ---------- */
async function get(u, tries = 3){ for (let i = 0; ; i++) try { const r = await fetch(u, { headers: { "User-Agent": UA }, signal: AbortSignal.timeout(180000) }); if (!r.ok) throw new Error("HTTP " + r.status); return r; } catch (e) { if (i >= tries - 1) throw new Error(u + " : " + e.message); console.warn(u, e.message); await wait(20000 * (i + 1)); } }
async function main(){
  const read = f => { try { return JSON.parse(fs.readFileSync("out/" + f, "utf8")); } catch { return null; } }, old = read("lego.json"), T = {}, rap = { at: new Date().toISOString(), fichiers: {}, attention: [] };
  for (const n of Object.keys(COLS)) { const r = await get(`${CDN}downloads/${n}.csv.gz`), b = Buffer.from(await r.arrayBuffer()); T[n] = table(n, (b[0] === 0x1f ? zlib.gunzipSync(b) : b).toString("utf8")); rap.fichiers[n] = { lignes: T[n].length, date: r.headers.get("last-modified"), octets: b.length }; console.log(n, T[n].length); await wait(1500); }
  const c = build(T), E = check(c, old); rap.total = c.info; if (E.length) { console.error("::error::Catalogue douteux, ancienne copie gardée : " + E.join(" ; ")); process.exit(1); }
  const was = new Set((old && old.s || []).map(r => r[0])); rap.nouveaux = old ? c.s.filter(r => !was.has(r[0])).map(r => r.slice(0, 3)).slice(0, 200) : [];
  /* L'adresse des images est-elle toujours la bonne ? On demande seulement si elles existent (aucune n'est téléchargée). */
  rap.images = {}; for (const [n] of WIT) { const r = c.s.find(x => x[0] === n), u = `${CDN}sets/${/-\d+$/.test(n) ? n : n + "-1"}${r[6] > 0 ? "/" + r[6] : ""}.jpg`; try { const h = await fetch(u, { method: "HEAD", headers: { "User-Agent": UA }, signal: AbortSignal.timeout(20000) }); rap.images[n] = [h.status, Number(h.headers.get("content-length")) || 0, h.headers.get("cache-control")]; } catch (e) { rap.images[n] = [0, e.message]; } await wait(500); }
  if (!Object.values(rap.images).some(x => x[0] === 200)) { rap.attention.push("aucune image témoin ne répond"); console.log("::warning::aucune image témoin ne répond : l'adresse a peut-être changé"); }
  fs.rmSync("out", { recursive: true, force: true }); fs.mkdirSync("out/lf", { recursive: true });
  const at = rap.at.slice(0, 10), nl = o => JSON.stringify(o).replace(/\],\[(?=")/g, "],\n[");
  fs.writeFileSync("out/lego.json", nl({ v: 1, at, n: c.s.length, th: c.th, s: c.s })); for (const [k, v] of Object.entries(c.F)) fs.writeFileSync(`out/lf/${k}.json`, JSON.stringify(v));
  rap.taille = fs.statSync("out/lego.json").size; fs.writeFileSync("out/rapport.json", JSON.stringify(rap, null, 1));
  fs.writeFileSync("out/README.md", `# Catalogue de sets pour Précieux\n\nFabriqué automatiquement le ${at}, ne pas modifier à la main.\n\n\`lego.json\`, \`lf/\` : d'après les fichiers de [Rebrickable](https://rebrickable.com/downloads/). Les images restent chez eux et appartiennent à leurs ayants droit.\n\nLEGO® est une marque du groupe LEGO, qui ne parraine, n'autorise ni n'approuve ce projet.\n`);
  console.log(JSON.stringify(rap.total), rap.taille, "octets ;", rap.nouveaux.length, "nouveaux ; images", JSON.stringify(rap.images));
}
if (process.argv[1] && import.meta.url === new URL("file://" + process.argv[1]).href) main().catch(e => { console.error("::error::" + e.message.replace(/\s+/g, " ")); process.exit(1); });
