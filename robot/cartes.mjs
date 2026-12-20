/* Précieux — robot des cartes à collectionner.
   Lit les catalogues gratuits et prépare des fichiers légers pour l'appli (branche « catalogue »).
   out/index.json            liste des jeux
   out/g/<jeu>.json          séries d'un jeu  [id, nom, date, cartes, code, cartes en français, autre nom, objets scellés]
   out/s/<jeu>/<série>.json  cartes d'une série { t: modèles d'image [petite, grande], c: [[id, n°, nom, image, rareté, versions]], r: [raretés],
                             zt: modèles d'image, z: [[id, type, nom, image]] }   versions : N normale, H holo, R reverse, F brillante, E gravée, 1 1re édition, U illimitée, L limitée
                             type d'un objet scellé : place dans ZK
   out/sets.json             toutes les séries { g: [jeux], e: [[jeu, id, nom, code, date, cartes, autre nom, scellés]] }
   out/z/<jeu>.json          objets scellés { s: [séries], e: [[série, place, type, nom]] }
   out/mots.json             mots des noms de cartes, du plus courant au plus rare (pour corriger les fautes)
   out/r/<jeu>.json          recherche { s: [séries], c: [« n°|nom » par ligne] }
   Aucun prix n'est copié. Si une source tombe en panne, l'ancienne copie est gardée. */
import fs from "node:fs"; import zlib from "node:zlib"; import readline from "node:readline"; import { Readable } from "node:stream";
const OUT = "out", UA = { "User-Agent": "Precieux/1.16 (+https://thieuthieudi.github.io/bluraytheque/)", Accept: "*/*" };
const report = { at: new Date().toISOString(), games: {}, errors: [] }, ONLY = (process.env.JEUX || "").split(",").filter(Boolean);
const wait = ms => new Promise(r => setTimeout(r, ms));
async function get(u, o = {}){
  for (let i = 0; ; i++) {
    try { const r = await fetch(u, { headers: UA, signal: AbortSignal.timeout(o.ms || 60000), ...o.init }); if (!r.ok) throw Object.assign(new Error("HTTP " + r.status + " " + u), { st: r.status }); return o.raw ? r : o.text ? await r.text() : await r.json(); }
    catch (e) { if (i >= 3 || [400, 401, 403, 404].includes(e.st)) throw e; await wait(3000 * (i + 1)); }
  }
}
async function pool(list, n, f){ const out = []; let i = 0; await Promise.all(Array.from({ length: n }, async () => { while (i < list.length) { const k = i++; out[k] = await f(list[k], k); } })); return out; }
const strip = s => String(s ?? "").replace(/&apos;|&#039;/g, "'").replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/[\r\n|]+/g, " ").replace(/\s+/g, " ").trim();
const safe = s => String(s).replace(/[^A-Za-z0-9._-]/g, "_");
const nkey = s => strip(s).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "");
const numCmp = (a, b) => { const p = x => { const m = String(x[1]).match(/^([^\d]*)(\d+)?(.*)$/); return [m[1], m[2] ? +m[2] : 1e9, m[3]]; }, A = p(a), B = p(b); return A[0].localeCompare(B[0]) || A[1] - B[1] || A[2].localeCompare(B[2]) || 0; };
const write = (f, o) => { fs.mkdirSync(f.slice(0, f.lastIndexOf("/")), { recursive: true }); fs.writeFileSync(f, JSON.stringify(o)); };
const old = f => { try { return JSON.parse(fs.readFileSync(f, "utf8")); } catch { return null; } };
const before = old(OUT + "/index.json") || {}; let index = before.games || [], tc = before.tc || "", fmt = before.fmt || 0;
/* ---------- Recherche commune à tous les jeux ----------
   out/q/<début de mot>.json  { g: [jeux], e: [[nom, jeu, [série, carte, n°, …], autre nom]], x: 1 si la liste est coupée }   début = 3 lettres, ou 4 quand il y a trop de cartes (index.json → split)
   out/n/<début de code>.json { g, e: [[code, jeu, série, carte, n°, nom]] }   pour « OP09-001 », « LOB-FR001 » */
const words = s => String(s).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().match(/[a-z0-9]+/g) || [];
const codeOf = n => { const c = String(n).split("/")[0].toUpperCase().replace(/-(EN|FR|E|F)(?=[A-Z]{0,2}\d)/, "-").replace(/[^A-Z0-9]/g, "").toLowerCase(); return /[a-z]/.test(c) && /\d/.test(c) && c.length > 4 ? c : ""; };
function sideFiles(){
  const S = { g: index.map(g => g.k), e: [] }, W = new Map(); fs.rmSync(`${OUT}/z`, { recursive: true, force: true }); let nz = 0;
  index.forEach((g, gi) => { (old(`${OUT}/g/${g.k}.json`) || []).forEach(x => S.e.push([gi, x[0], x[1], x[4], x[2], x[3], x[6] || "", x[7] || 0]));
    const R = old(`${OUT}/r/${g.k}.json`); if (R) R.c.forEach(t => t.split("\n").forEach(l => { for (const w of new Set(words(l.split("|").slice(1).join(" ")))) if (w.length > 3 && !/\d/.test(w)) W.set(w, (W.get(w) || 0) + 1); }));
    const Z = { s: [], e: [] }; (old(`${OUT}/g/${g.k}.json`) || []).filter(x => x[7]).forEach(x => { const f = old(`${OUT}/s/${g.k}/${x[0]}.json`); if (!f || !f.z) return; const si = Z.s.push(x[0]) - 1; f.z.forEach((z, i) => Z.e.push([si, i, z[1], z[2]])); });
    if (Z.e.length) { write(`${OUT}/z/${g.k}.json`, Z); nz += Z.e.length; } });
  write(OUT + "/sets.json", S); write(OUT + "/mots.json", [...W].filter(x => x[1] > 1).sort((a, b) => b[1] - a[1]).map(x => x[0]));
  report.scelles = nz; report.mots = W.size;
}
function searchIndex(){
  const K = new Map(), C = new Map(), push = (m, k, v) => { const l = m.get(k); if (l) l.push(v); else m.set(k, [v]); }, rank = new Map(index.map((g, i) => [g.k, i]));
  for (const g of index) {
    const R = old(`${OUT}/r/${g.k}.json`); if (!R) continue; const N = new Map();
    R.c.forEach((txt, si) => txt && txt.split("\n").forEach((l, ci) => { const [num, name, alt] = l.split("|"), n = num.split("/")[0]; let e = N.get(name); if (!e) N.set(name, e = [name, g.k, [], alt || ""]); if (!e[3] && alt) e[3] = alt; if (e[2].length < 180) e[2].push(si, ci, n);
      const c = codeOf(num); if (c) push(C, c.slice(0, 4), [c, g.k, si, ci, n, name]); }));
    for (const e of N.values()) for (const w of new Set(words(e[0] + " " + e[3]).filter(w => w.length > 1).map(w => w.slice(0, 4)))) push(K, w, e);
  }
  const pack = l => { const gs = [...new Set(l.map(e => e[1]))], at = new Map(gs.map((x, i) => [x, i])); return { g: gs, e: l.map(e => e.map((x, i) => i === 1 ? at.get(x) : x)) }; };
  sideFiles();
  const order = l => l.sort((a, b) => rank.get(a[1]) - rank.get(b[1]) || a[0].length - b[0].length), three = new Map(); for (const [k, l] of K) push(three, k.slice(0, 3), [k, l]);
  ["q", "n"].forEach(d => fs.rmSync(`${OUT}/${d}`, { recursive: true, force: true })); const split = []; let files = 0;
  const put = (f, l) => { const cut = l.length > 3500; write(`${OUT}/q/${f}.json`, { ...pack(order(l).slice(0, 3500).map(e => e[3] ? e : e.slice(0, 3))), ...(cut ? { x: 1 } : {}) }); files++; };
  for (const [k3, parts] of three) { const all = [...new Set(parts.flatMap(p => p[1]))]; if (all.length <= 900) { put(k3, all); continue; } split.push(k3); for (const [k, l] of parts) put(k, [...new Set(l)]); }
  for (const [k, l] of C) { write(`${OUT}/n/${k}.json`, pack(l)); files++; }
  report.recherche = { fichiers: files, coupes: split.length }; return split;
}
/* Toujours finir proprement : ce qui a réussi est gardé, ce qui a raté est écrit dans rapport.json */
function finish(){ index.sort((a, b) => (b.top || 0) - (a.top || 0) || b.n - a.n); let split = before.split || []; try { split = searchIndex(); } catch (e) { console.error(e); report.errors.push("recherche : " + e.message); }
  write(OUT + "/index.json", { at: report.at, tc, fmt, split, games: index }); write(OUT + "/rapport.json", report); console.log(report.errors); process.exit(index.length ? 0 : 1); }
["uncaughtException", "unhandledRejection"].forEach(n => process.on(n, e => { console.error(e); report.errors.push("arrêt : " + (e && e.message)); finish(); }));

/* Raretés en français ; un sigle inconnu reste tel quel */
const RA = { common: "Commune", commun: "Commune", uncommon: "Peu commune", rare: "Rare", superrare: "Super rare", super: "Super rare", secretrare: "Secrète", secret: "Secrète", ultrarare: "Ultra rare", mythic: "Mythique", mythicrare: "Mythique", special: "Spéciale", bonus: "Bonus", legendary: "Légendaire", legend: "Légendaire", enchanted: "Enchantée", epic: "Épique", iconic: "Iconique", leader: "Leader", treasurerare: "Trésor", promo: "Promo", promotional: "Promo", promotionalcard: "Promo", token: "Jeton", land: "Terrain", basicland: "Terrain",
  c: "Commune", u: "Peu commune", uc: "Peu commune", r: "Rare", sr: "Super rare", sec: "Secrète", scr: "Secrète", l: "Leader", pr: "Promo", p: "Promo", tr: "Trésor", ur: "Ultra rare", lr: "Légendaire", doublerare: "Double rare", hyperrare: "Hyper rare", illustrationrare: "Illustration rare", specialillustrationrare: "Illustration spéciale rare", holorare: "Rare holo", rareholo: "Rare holo", peucommune: "Peu commune", peucommun: "Peu commune", sansrarete: "", none: "", "": "" };
const rar = s => { const k = nkey(s || ""); return k in RA ? RA[k] : strip(s); };
/* Objets scellés : le type se lit dans le nom. Ordre = celui de l'appli (ZK), ne jamais le changer, seulement ajouter à la fin */
const ZK = ["Booster", "Display", "ETB", "Coffret", "Boîte métal", "Blister", "Bundle", "Deck", "Kit", "Carton", "Accessoire"];
function sealed(name){
  const n = " " + strip(name).toLowerCase() + " ";
  if (/^ code card|\bdigital\b|\bcode\b.*\b(ptcgo|live)\b|\(empty\)/.test(n)) return -1;
  if (/\b(sleeves?|play ?mats?|deck box|dice|portfolio|card case|toploader|album|binder)\b/.test(n) && !/collection|booster|box set/.test(n)) return 10;
  if (/\bcases?\b/.test(n)) return 9; if (/elite trainer|\betb\b/.test(n)) return 2; if (/blister|checklane|3[- ]pack|tripack/.test(n)) return 5; if (/\bbundle\b/.test(n)) return 6;
  if (/\btins?\b/.test(n)) return 4; if (/booster (box|display)|display( box)?\b|boosters? box|\bbooster.* box\b/.test(n)) return 1;
  if (/pre-?release|build (&|and) battle|\bkit\b/.test(n)) return 8; if (/\bdecks?\b/.test(n)) return 7; if (/\bboosters?\b|\bpacks?\b/.test(n)) return 0;
  if (/\b(box|boxes|collection|chest|gift|set|premium|calendar|toolkit)\b/.test(n)) return 3; return -1;
}
const zOf = ps => ps.filter(p => !p.extendedData.some(x => ["Number", "Rarity"].includes(x.name)) && !/^DON!!/i.test(p.name)).map(p => ["z" + p.productId, sealed(p.name), strip(p.name), p.imageCount ? String(p.productId) : ""]).filter(z => z[1] >= 0);
/* Le nom de la série est retiré du nom de l'objet (« Legacy of the Master - Sleeved Booster Pack » → « Sleeved Booster Pack ») : l'appli l'affiche déjà */
function zStrip(z, ...names){
  const K = new Set(names.filter(Boolean).flatMap(n => strip(n).toLowerCase().replace(/[^a-z0-9\u00c0-\u017f]+/g, " ").split(" ")).concat(["the", "of", "and", "a", "tcg", "card", "game"]).filter(Boolean)); ["booster", "box", "deck", "pack", "display", "case", "starter", "collection", "premium", "set", "tin", "bundle"].forEach(w => K.delete(w));
  z.forEach(x => { const p = x[2].split(/(\s+)/); let i = 0; while (i < p.length) { const w = p[i].toLowerCase().replace(/[^a-z0-9\u00c0-\u017f]+/g, " ").trim(); if (w && !w.split(" ").every(y => K.has(y))) break; i++; } const t = p.slice(i).join("").trim(); if (t.length > 2 && sealed(t) === x[1]) x[2] = t; }); return z;
}
/* Scellés d'un rayon du catalogue général, à ranger dans des séries venues d'une autre source. at(groupe) → série, sinon une série à part */
async function addSealed(cat, sets, at){
  const gs = (await get(`${TC}${cat}/groups`)).results, left = [];
  const L = await pool(gs, 3, async g => { await wait(120); try { return zOf((await get(`${TC}${cat}/${g.groupId}/products`)).results); } catch (e) { if (e.st === 403 || e.st === 404) return []; throw e; } });
  gs.forEach((g, i) => { if (!L[i].length) return; const s = at(g); zStrip(L[i], g.name, g.abbreviation, s && s.alt, s && s.name, s && s.code); if (s) (s.z = s.z || []).push(...L[i]); else left.push({ id: "tc" + g.groupId, name: g.name, date: day(g.publishedOn), code: g.abbreviation || "", fr: 0, t: TT, cards: [], z: L[i] }); });
  sets.push(...left);
}

/* sets : [{ id, name, alt, date, code, fr, t, cards: [[id, n°, nom, image, autre nom, rareté, versions]], z }] */
function save(k, name, sets, extra = {}){
  sets = sets.filter(s => s.cards.length || (s.z || []).length); const n = sets.reduce((a, s) => a + s.cards.length, 0), was = index.find(g => g.k === k);
  if (n < 30) { index = index.filter(g => g.k !== k); report.errors.push(`${k} : vide`); return; }
  if (was && n < was.n * .9) { report.errors.push(`${k} : ${n} cartes au lieu de ${was.n}, ancienne copie gardée`); return; }
  fs.rmSync(`${OUT}/s/${k}`, { recursive: true, force: true });
  const seen = new Set(); sets.forEach(s => { let i = safe(s.id); while (seen.has(i.toLowerCase())) i += "_"; seen.add(i.toLowerCase()); s.id = i; });
  sets.sort((a, b) => String(b.date || "").localeCompare(String(a.date || "")) || a.name.localeCompare(b.name));
  sets.forEach(s => { const ids = new Set(); s.cards.forEach(c => { let i = c[0]; while (ids.has(i)) i += "_"; ids.add(i); c[0] = i; }); const L = [], z = (s.z || []).sort((a, b) => a[1] - b[1] || a[2].localeCompare(b[2]));
    const c = s.cards.map(c => { const x = c.slice(0, 4), ra = rar(c[5]), v = c[6] && c[6].length > 1 ? c[6] : ""; if (!ra && !v) return x; if (ra && !L.includes(ra)) L.push(ra); x.push(ra ? L.indexOf(ra) : -1); if (v) x.push(v); return x; });
    write(`${OUT}/s/${k}/${s.id}.json`, { t: s.t, c, ...(L.length ? { r: L } : {}), ...(z.length ? { zt: TT, z } : {}) }); });
  write(`${OUT}/g/${k}.json`, sets.map(s => [s.id, strip(s.name), s.date || "", s.cards.length, s.code || "", s.fr || 0, s.alt && nkey(s.alt) !== nkey(s.name) ? strip(s.alt) : "", (s.z || []).length]));
  write(`${OUT}/r/${k}.json`, { s: sets.map(s => s.id), c: sets.map(s => s.cards.map(c => c[1] + "|" + c[2] + (c[4] && nkey(c[4]) !== nkey(c[2]) ? "|" + c[4] : "")).join("\n")) });
  const fr = sets.reduce((a, s) => a + (s.fr || 0), 0);
  index = index.filter(g => g.k !== k); index.push({ k, name, n, s: sets.length, fr: Math.round(fr / n * 100), ...extra });
  report.games[k] = { cartes: n, series: sets.length, francais: fr }; console.log(k, n, sets.length, fr);
}
async function source(k, f){ if (ONLY.length && !ONLY.includes(k)) return; const t = Date.now(); try { await f(); } catch (e) { console.error(k, e); report.errors.push(`${k} : ${e.message}`); } report.games[k] = { ...(report.games[k] || {}), s: Math.round((Date.now() - t) / 1000) }; }

/* ---------- Catalogue général : TCGCSV ---------- */
const TC = "https://tcgcsv.com/tcgplayer/", TT = ["https://tcgplayer-cdn.tcgplayer.com/product/{}_200w.jpg", "https://tcgplayer-cdn.tcgplayer.com/product/{}_in_1000x1000.jpg"];
const NOW = [0, 1].map(d => new Date(Date.now() - d * 864e5).toISOString().slice(0, 10)), day = d => { d = String(d || "").slice(0, 10); return NOW.includes(d) ? "" : d; };   // sans date connue, le site met celle du jour
const xd = (p, n) => (p.extendedData.find(x => x.name === n) || {}).value || "";
async function tcg(cat, tr, plus, fin){
  const gs = (await get(`${TC}${cat}/groups`)).results;
  return (await pool(gs, 3, async g => {
    await wait(120); let ps; try { ps = (await get(`${TC}${cat}/${g.groupId}/products`)).results; } catch (e) { if (e.st === 403 || e.st === 404) return null; throw e; }
    const V = {}; if (fin) try { (await get(`${TC}${cat}/${g.groupId}/prices`)).results.forEach(p => { const v = fin[p.subTypeName]; if (v && !(V[p.productId] || "").includes(v)) V[p.productId] = (V[p.productId] || "") + v; }); } catch (e) { if (e.st !== 403 && e.st !== 404) throw e; }   // seulement le nom des versions, jamais le prix
    let fr = 0; const cards = ps.filter(p => !/^code card\b/i.test(p.name) && (p.extendedData.some(x => ["Number", "Rarity"].includes(x.name)) || (plus && plus(p)))).map(p => { const num = strip(xd(p, "Number")), f = tr && tr(num, strip(p.name)); if (f) fr++; return [String(p.productId), num, f || strip(p.name), p.imageCount ? String(p.productId) : "", f ? strip(p.name) : "", xd(p, "Rarity"), V[p.productId] || ""]; }).sort(numCmp);
    return { id: String(g.groupId), name: g.name, date: day(g.publishedOn), code: g.abbreviation || "", fr, t: TT, cards, z: zStrip(zOf(ps.filter(p => !plus || !plus(p))), g.name, g.abbreviation) };
  })).filter(Boolean);
}
/* Rayons qui ne sont pas des cartes */
const NOT = new Set([4, 5, 6, 8, 9, 11, 12, 14, 15, 22, 29, 31, 32, 33, 34, 35, 39, 40, 41, 42, 43, 44, 45, 46, 49, 50, 51, 52, 56, 69, 70, 82]);
const NAMES = { 2: "Yu-Gi-Oh!", 13: "World of Warcraft", 16: "Cardfight!! Vanguard", 23: "Dragon Ball Z (Panini)", 24: "Final Fantasy", 27: "Dragon Ball Super Masters", 62: "Flesh and Blood", 63: "Digimon", 80: "Dragon Ball Super Fusion World", 85: "Pokémon japonais", 86: "Gundam", 88: "Godzilla", 93: "Naruto", 89: "Riftbound" };
const SPECIAL = { 1: "magic", 3: "pokemon", 68: "onepiece", 71: "lorcana", 89: "riftbound" };   // une source française existe

/* ---------- Pokémon : TCGdex, en français, complété par l'anglais ---------- */
async function pokemon(){
  const A = "https://api.tcgdex.net/v2/", [fr, en] = await Promise.all(["fr", "en"].map(l => get(A + l + "/sets"))), F = new Map(fr.map(s => [s.id, s]));
  const ids = [...new Set([...fr, ...en].map(s => s.id))].filter(i => !/^(A\d|B\d|C\d|P-[A-Z])/.test(i));
  const rows = u => get(A + u, { ms: 120000 }).then(l => l.map(c => c.id)), RAR = new Map(), VER = new Map();
  for (const l of ["en", "fr"]) await pool(await get(A + l + "/rarities"), 5, async x => { (await rows(`${l}/cards?rarity=${encodeURIComponent("eq:" + x)}`)).forEach(i => RAR.set(i, x)); });
  for (const l of ["en", "fr"]) for (const [q, v] of [["normal", "N"], ["holo", "H"], ["reverse", "R"], ["firstEdition", "1"]]) (await rows(`${l}/cards?variants.${q}=true`)).forEach(i => { if (!(VER.get(i) || "").includes(v)) VER.set(i, (VER.get(i) || "") + v); });
  const sets = (await pool(ids, 5, async id => {
    const [f, e] = await Promise.all(["fr", "en"].map(l => get(`${A}${l}/sets/${encodeURIComponent(id)}`).catch(x => { if (x.st === 404) return null; throw x; })));
    const m = new Map(); ((e || {}).cards || []).forEach(c => m.set(c.localId, { n: c.name, i: c.image })); let k = 0;
    ((f || {}).cards || []).forEach(c => { k++; m.set(c.localId, { n: c.name, i: c.image || (m.get(c.localId) || {}).i, e: (m.get(c.localId) || {}).n }); });
    const s = f || e; if (!s || /pocket/i.test((s.serie || {}).name || "")) return null;
    return { id, name: s.name, date: (s.releaseDate || (e || {}).releaseDate || ""), code: ((s.abbreviation || {}).official) || id.toUpperCase(), fr: k, t: ["https://assets.tcgdex.net/{}/low.webp", "https://assets.tcgdex.net/{}/high.webp"],
      cards: [...m].map(([l, c]) => [l, l, strip(c.n), c.i ? c.i.replace("https://assets.tcgdex.net/", "") : "", strip(c.e), RAR.get(id + "-" + l) || "", VER.get(id + "-" + l) || ""]).sort(numCmp), alt: (e || {}).name || "", ab: (((e || {}).abbreviation || s.abbreviation || {}).official) || "" };
  })).filter(Boolean);
  // Scellés : rayon anglais du catalogue général, rangé dans la bonne extension (sigle officiel, sinon nom)
  const nk = s => nkey(String(s).replace(/&/g, " and ").replace(/\band\b/gi, "").replace(/^(ME|SV|SWSH|SM|XY|EX|BW|HGSS)\d*\s*[:-]\s*|^EX\s+/i, "").replace(/\bbase set$/i, "")), FIX = { 604: "base1", 605: "base4", 1863: "sm1", 1387: "xy1", 2585: "swsh1", 22873: "sv01", 23237: "sv03.5", 1375: "ecard1" }, byN = new Map(sets.map(s => [nk(s.alt || s.name), s])), byA = new Map(); sets.forEach(s => { if (s.ab) byA.set(s.ab, byA.has(s.ab) ? null : s); });
  await addSealed(3, sets, g => sets.find(s => s.id === FIX[g.groupId]) || byN.get(nk(g.name)) || (g.abbreviation.length > 2 && byA.get(g.abbreviation)) || null);
  save("pokemon", "Pokémon", sets, { top: 1 });
}
/* ---------- One Piece : liste française (punk-records), anglaise pour les séries jamais sorties en français ---------- */
async function onepiece(){
  const R = "https://raw.githubusercontent.com/buhbbl/punk-records/main/", L = {};
  for (const l of ["french", "english"]) {
    const p = await get(`${R}${l}/packs.json`), by = await get(`${R}${l}/index/cards_by_id.json`, { ms: 120000 });
    L[l] = { packs: Array.isArray(p) ? p : Object.values(p), by };
  }
  const code = s => ((strip(s.raw_title).match(/\[([^\]]+)\]\s*$/) || [])[1] || "").replace(/^(OP|EB|ST|PRB)(\d)/, "$1-$2"), nice = s => strip(s.raw_title).replace(/\s*\[[^\]]+\]\s*$/, "").replace(/^(BOOSTER PACK|BOOSTER|EXTRA BOOSTER|PREMIUM BOOSTER) ?-(.*)-$/i, "$2").replace(/^(.*?) ?-(.*)-$/, "$1 : $2");
  const sets = [], done = new Set();
  for (const l of ["french", "english"]) for (const p of L[l].packs) {
    const c = code(p), key = c ? c.split("-").slice(0, 2).join("-") : l === "english" ? "x" + p.id.slice(-3) : "x" + p.id.slice(-3); if (done.has(key)) continue; done.add(key);
    const cards = Object.values(L[l].by).flat().filter(x => String(x.pack_id) === String(p.id)).map(x => ({ ...x, id: x.id || x.card_id })).map(x => [x.id, x.id.replace(/_[pr]\d+$/, ""), strip(x.name) + (/_[pr]\d+$/.test(x.id) ? " ✦" + ({ Special: " SP", TreasureRare: " TR" }[x.rarity] || "") : ""), x.id, l === "french" ? strip((L.english.by[x.id] || L.english.by[x.id.replace(/_[pr]\d+$/, "")] || {}).name) : "", x.rarity === "Special" ? "Spéciale (SP)" : x.rarity]);
    const t = nice(p), en = l === "french" && c && L.english.packs.find(q => code(q) === c); sets.push({ alt: en ? nice(en) : "", id: c || p.id, name: t === t.toUpperCase() ? t.toLowerCase().replace(/(^|[\s(:/'’-])\p{L}/gu, m => m.toUpperCase()) : t, date: "", code: c, fr: l === "french" ? cards.length : 0, t: ["https://optcgapi.com/media/static/Card_Images/{}.jpg", "https://optcgapi.com/media/static/Card_Images/{}.jpg"], cards: cards.sort((a, b) => a[0].localeCompare(b[0], "en", { numeric: true })) });
  }
  // Dates (pour ranger du plus récent au plus ancien) : catalogue général
  const gs = (await get(TC + "68/groups")).results, D = {}; gs.forEach(g => { const m = String(g.abbreviation || "").match(/^([A-Z]+)-?(\d+)/); if (m) D[m[1] + "-" + m[2].padStart(2, "0")] ??= String(g.publishedOn).slice(0, 10); });
  sets.forEach(s => { const m = s.code.match(/^([A-Z]+)-(\d+)/); s.date = m ? D[m[1] + "-" + m[2]] || "" : ""; });
  // La liste officielle n'a ni les cartes DON!!, ni les cartes d'événements, de démonstration… : prises dans le catalogue général
  const ck = c => { const m = String(c || "").match(/^([A-Z]+)-?(\d+)/); return m ? m[1] + "-" + m[2].padStart(2, "0") : ""; }, X = await tcg(68, null, p => /^DON!!/i.test(p.name));
  X.forEach(x => { const own = /^[A-Z]+-?\d+(-[A-Z]+\d+)?$/.test(x.code) && sets.find(s => ck(s.code) === ck(x.code));
    const img = c => [c[0], c[1], c[2], c[3] ? "#" + c[3] : ""], don = x.cards.filter(c => /^DON!!/i.test(c[2])).map(c => ["don" + c[0], "DON!!", c[2], img(c)[3], "", "DON!!"]);
    if (own) {
      // Nom exact d'une version alternative (Manga, Jolly Roger…) quand il n'y a aucun doute : une seule version à nommer, un seul nom possible
      const N = new Map(), Y = new Map(); own.cards.forEach(c => { if (/ ✦$/.test(c[2])) N.set(c[1], [...(N.get(c[1]) || []), c]); });
      x.cards.forEach(c => { const m = c[2].match(/\(([^()]*)\)$/); if (m && !/^[A-Z]+\d*-\d+$/.test(m[1]) && !/^(SP|TR)\b/i.test(m[1]) && !/^\d+$/.test(m[1])) Y.set(c[1], [...(Y.get(c[1]) || []), m[1]]); });
      N.forEach((l, n) => { const y = Y.get(n) || []; if (l.length === 1 && y.length === 1 && !/^(alternate art|parallel|reprint)$/i.test(y[0])) l[0][2] += " " + y[0].replace(/\s*(alternate art|foil)\s*/gi, " ").trim(); });
      // Image : celle du magasin TCGplayer (nette, rapide) quand la carte est reconnue sans aucun doute ; « #produit|image de secours ». Sinon l'image d'optcgapi, plus lente
      const lab = t => (String(t).match(/\(([^()]*)\)/g) || []).map(y => y.slice(1, -1)).filter(y => !/^([A-Z]+\d*-)?\d+$/.test(y)).join(" ").toLowerCase(), by = new Map(); x.cards.forEach(c => { if (c[3] && !/^DON!!/i.test(c[2])) by.set(c[1], [...(by.get(c[1]) || []), { c, l: lab(c[2]) }]); });
      const mine = new Map(); own.cards.forEach(c => mine.set(c[1], [...(mine.get(c[1]) || []), c])); mine.forEach((l, n) => { let P = by.get(n) || [], Q = [...l]; const set = (c, p) => { c[3] = "#" + p.c[3] + "|" + c[3]; P = P.filter(y => y !== p); Q = Q.filter(y => y !== c); }, one = (f, g) => { const a = Q.filter(f), b = P.filter(g); if (a.length === 1 && b.length === 1) set(a[0], b[0]); };
        one(c => !/ ✦/.test(c[2]), p => !p.l); one(c => / ✦ SP$/.test(c[2]), p => /\bsp\b/.test(p.l)); one(c => / ✦ TR$/.test(c[2]), p => /\btr\b|treasure/.test(p.l)); one(c => / ✦/.test(c[2]) && !/ ✦ (SP|TR)$/.test(c[2]), p => p.l && !/\b(sp|tr)\b|treasure/.test(p.l)); if (Q.length === 1 && P.length === 1 && / ✦/.test(Q[0][2]) === !!P[0].l) set(Q[0], P[0]); });
      own.cards.push(...don); own.z = x.z; } else if (x.code !== "OP-PR") sets.push({ ...x, t: TT, fr: 0 }); else { const pr = sets.find(s => /promo/i.test(s.name)); if (pr) pr.cards.push(...don); } });
  save("onepiece", "One Piece", sets, { top: 1 });
}
/* ---------- Lorcana : catalogue français ---------- */
async function lorcana(){
  const d = await get("https://raw.githubusercontent.com/great-illuminary/lorcana-data/main/data_existing/catalog/fr/full.json", { ms: 120000 }), H = "https://api.lorcana.ravensburger.com/images/";
  const all = Object.values(d.cards).flat(), gs = (await get(TC + "71/groups")).results;
  const sets = d.card_sets.map(s => ({ id: s.id, name: s.name, code: s.id.replace(/^set/, "Chapitre "), date: ((gs.find(g => "set" + g.abbreviation === s.id) || {}).publishedOn || "").slice(0, 10), t: [H + "{}", H + "{}"],
    cards: all.filter(c => c.card_sets.includes(s.id)).map(c => { const n = c.card_identifier.split(" ")[0]; return [safe(c.card_identifier.replace(/ FR/, "")), n.split("/")[0], strip(c.name + (c.subtitle ? " - " + c.subtitle : "")), String(((c.variants || [])[0] || {}).detail_image_url || c.thumbnail_url || "").replace(H, ""), "", c.rarity, [...new Set((c.variants || []).map(v => v.variant_id === "Regular" ? "N" : v.variant_id === "Foiled" ? "F" : ""))].join("")]; }).sort(numCmp) })).map(s => ({ ...s, fr: s.cards.length }));
  await addSealed(71, sets, g => sets.find(s => s.id === "set" + g.abbreviation)); save("lorcana", "Disney Lorcana", sets, { top: 1 });
}
/* ---------- Altered : base libre en français ---------- */
async function altered(){
  const R = "https://raw.githubusercontent.com/PolluxTroy0/Altered-TCG-Card-Database/main/", arr = x => Array.isArray(x) ? x : x["hydra:member"] || Object.values(x), L = arr(await get(R + "META/card_sets_fr.json"));
  save("altered", "Altered", (await pool(L.filter(s => s.reference), 3, async s => { let a; try { a = arr(await get(`${R}SETS/${s.reference}/${s.reference}_FR.json`, { ms: 120000 })); } catch (e) { if (e.st === 404) return null; throw e; }
    const cards = a.filter(c => c && c.reference && !/_U(_|$)/.test(c.reference)).map(c => { const n = c.collectorNumber ? String(c.collectorNumber).replace(/^[A-Z0-9]+-/, "").replace(/-FR$/, "") : c.reference.split("_").slice(3).join("-"); return [c.reference, strip(n), strip(c.name), c.reference, "", (c.rarity || {}).name || ""]; }).sort((x, y) => x[0].localeCompare(y[0], "en", { numeric: true }));
    return { id: s.reference, name: s.name || s.reference, code: s.reference, date: String(s.date || "").slice(0, 10), fr: cards.length, t: [`${R}IMAGES/fr/${s.reference}/{}.jpg`, `${R}IMAGES/fr/${s.reference}/{}.jpg`], cards }; })).filter(Boolean), { top: 1 });
}
/* ---------- Riftbound : galerie officielle en français ---------- */
async function riftbound(){
  const pick = async l => { const t = await get(`https://playriftbound.com/${l}/card-gallery/`, { text: true, ms: 120000 }), j = JSON.parse(t.slice(t.indexOf(">", t.indexOf('id="__NEXT_DATA__"')) + 1, t.indexOf("</script>", t.indexOf('id="__NEXT_DATA__"')))); return j.props.pageProps.page.blades.find(b => b.cards && b.sets); };
  const f = await pick("fr-fr"), e = await pick("en-us"), E = new Map(e.cards.items.map(c => [c.id, c])), H = "https://cmsassets.rgpub.io/sanity/images/";
  const gs = (await get(TC + "89/groups")).results;
  const sets = f.sets.items.map(s => { let fr = 0; const cards = f.cards.items.filter(c => c.set.value.id === s.id).map(c => { const x = E.get(c.id); if (!x || x.name !== c.name) fr++; return [c.id, String(c.publicCode || c.collectorNumber).replace(/^[A-Z]+-/, "").split("/")[0], strip(c.name), String((c.cardImage || {}).url || "").split("?")[0].replace(H, ""), "", (((c.rarity || {}).value || {}).label) || ""]; }).sort(numCmp);
    return { id: s.id, name: s.name, code: s.id, date: ((gs.find(g => g.abbreviation === s.id) || {}).publishedOn || "").slice(0, 10), fr, t: [H + "{}?w=250&fm=webp", H + "{}?w=744&fm=webp"], cards }; });
  await addSealed(89, sets, g => sets.find(s => s.id === g.abbreviation)); save("riftbound", "Riftbound", sets, { top: 1 });
}
/* ---------- Magic : Scryfall (toutes les langues, lu ligne par ligne), noms de séries français : MTGJSON ---------- */
async function magic(){
  const b = (await get("https://api.scryfall.com/bulk-data")).data.find(x => x.type === "all_cards"), S = new Map((await get("https://api.scryfall.com/sets")).data.map(s => [s.code, s]));
  const T = {}; try { (await get("https://mtgjson.com/api/v5/SetList.json", { ms: 120000 })).data.forEach(s => { if (s.translations && s.translations.French) T[s.code.toLowerCase()] = s.translations.French; }); } catch (e) { report.errors.push("noms de séries Magic : " + e.message); }
  const r = await get(b.jsonl_download_uri, { raw: true, ms: 1500000 }), M = new Map();
  const add = c => {
    if (c.digital || (c.games && !c.games.includes("paper"))) return; let s = M.get(c.set); if (!s) M.set(c.set, s = new Map());
    const o = s.get(c.collector_number) || {}, img = c.image_status === "missing" || c.image_status === "placeholder" ? "" : c.id;
    if (c.lang === "fr") { o.n = o.n || strip(c.name); o.f = strip(c.printed_name || (c.card_faces || []).map(x => x.printed_name || x.name).join(" // ")); o.fi = img; } else if (c.lang === "en" || !o.n) { o.n = strip(c.name); o.i = img; }
    o.r = c.rarity; (c.finishes || []).forEach(x => { const v = { nonfoil: "N", foil: "F", etched: "E" }[x]; if (v && !(o.v || "").includes(v)) o.v = (o.v || "") + v; });
    s.set(c.collector_number, o);
  };
  let bad = null; const gz = zlib.createGunzip(), src = Readable.fromWeb(r.body); src.on("error", e => { bad = e; gz.end(); }); gz.on("error", e => { bad = bad || e; });
  const rl = readline.createInterface({ input: src.pipe(gz), crlfDelay: Infinity });
  for await (let l of rl) { l = l.trim().replace(/,$/, ""); if (l.startsWith("{")) add(JSON.parse(l)); }
  if (bad) throw bad;   // lecture coupée : on garde l'ancienne copie
  const path = i => i ? `front/${i[0]}/${i[1]}/${i}` : "";
  const sets = [...M].map(([k, m]) => { const s = S.get(k) || {}; let fr = 0; const cards = [...m].map(([n, o]) => { if (o.f) fr++; return [n, n, o.f || o.n, path(o.fi || o.i), o.f ? o.n : "", o.r, o.v]; }).sort(numCmp);
    return { id: k, alt: s.name || "", name: T[k] || s.name || k, date: s.released_at || "", code: k.toUpperCase(), fr, t: ["https://cards.scryfall.io/normal/{}.jpg", "https://cards.scryfall.io/large/{}.jpg"], cards }; });
  const by = new Map(sets.map(s => [s.code, s])), byN = new Map(sets.map(s => [nkey(s.alt), s])); await addSealed(1, sets, g => byN.get(nkey(g.name)) || by.get(g.abbreviation) || null);
  save("magic", "Magic", sets, { top: 1 });
}
/* ---------- Yu-Gi-Oh! : catalogue général + noms français (YGOPRODeck) ---------- */
async function yugioh(){
  const f = (await get("https://db.ygoprodeck.com/api/v7/cardinfo.php?language=fr", { ms: 180000 })).data, N = new Map(), C = new Map(), cd = s => s.toUpperCase().replace(/-(EN|E)(?=\d|[A-Z]*\d)/, "-");
  const q = s => strip(s).replace(/^"(.*)"$/, "$1");
  f.forEach(c => { const n = q(c.name); N.set(nkey(q(c.name_en || "")), n); (c.card_sets || []).forEach(s => C.set(cd(s.set_code), n)); });
  save("yugioh", "Yu-Gi-Oh!", await tcg(2, (num, name) => C.get(cd(num)) || N.get(nkey(name)) || N.get(nkey(name.replace(/\s*\([^)]*\)\s*$/g, "").replace(/\s*\([^)]*\)\s*$/g, ""))), null, { "1st Edition": "1", Unlimited: "U", Limited: "L" }), { top: 1 });
}
/* ---------- Final Fantasy : noms français du site officiel ---------- */
async function ff(){
  let F = null; const tries = [];
  for (const u of ["https://fftcg.square-enix-games.com/en/get-cards", "https://fftcg.square-enix-games.com/na/get-cards"]) if (!F) try {
    const r = await get(u, { raw: true, init: { method: "POST", headers: { ...UA, "Content-Type": "application/json" }, body: JSON.stringify({ language: "fr", text: "", type: [], element: [], cost: [], rarity: [], power: [], category_1: [], set: [], multicard: "", ex_burst: "", code: "", special: "", exactmatch: 0 }) } }); const t = await r.text(); tries.push(t.slice(0, 700)); const j = JSON.parse(t); if (j.cards && j.cards.length) F = j.cards; } catch (e) { tries.push(e.message); }
  const M = new Map(); (F || []).forEach(c => { const n = c.name_fr || c.Name_FR; if (n) M.set(String(c.Code || c.code).toUpperCase(), strip(n)); });
  save("cat24", NAMES[24], await tcg(24, num => M.get(num.toUpperCase().split("/")[0])));
}
/* TCGCSV demande peu de lectures (10 000 par jour au plus, une passe complète en fait environ 4 000) : on ne relit que si le site a changé depuis la dernière copie */
let fresh = ""; try { fresh = (await get("https://tcgcsv.com/last-updated.txt", { text: true })).trim(); } catch (e) { report.errors.push("TCGCSV : " + e.message); }
if (index.length && !tc) tc = fresh;
/* Nouveau format de fichiers : tout relire une fois, mais jamais juste après une modification du robot (LEGER) pour ne pas dépasser la limite de lectures */
const FMT = 18, has = k => index.some(g => g.k === k), same = !fresh || process.env.LEGER === "oui" || (fresh === tc && fmt === FMT);
await source("pokemon", pokemon); await source("onepiece", onepiece); await source("lorcana", lorcana); await source("riftbound", riftbound); await source("altered", altered);
if (!same || !has("yugioh")) await source("yugioh", yugioh); if (!same || !has("cat24")) await source("cat24", ff);
if (process.env.MAGIC !== "non" || !has("magic") || (fmt !== FMT && !same)) await source("magic", magic);
if (!same && (!ONLY.length || ONLY.includes("autres"))) {
  const e0 = report.errors.length; let cats = []; try { cats = (await get(TC + "categories")).results.filter(c => !NOT.has(c.categoryId) && !SPECIAL[c.categoryId] && ![2, 24].includes(c.categoryId)); } catch (e) { report.errors.push("rayons : " + e.message); }
  for (const c of cats) await source("cat" + c.categoryId, async () => save("cat" + c.categoryId, NAMES[c.categoryId] || strip(c.displayName).replace(/\s*(TCG|CCG|(OFFICIAL )?(Trading )?Card Game)$/i, ""), await tcg(c.categoryId)));
  if (cats.length && report.errors.slice(e0).every(x => /vide|404/.test(x))) { tc = fresh; fmt = FMT; }
}
finish();
