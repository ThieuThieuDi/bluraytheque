/* Précieux — robot des cartes à collectionner.
   Lit les catalogues gratuits et prépare des fichiers légers pour l'appli (branche « catalogue »).
   out/index.json            liste des jeux
   out/g/<jeu>.json          séries d'un jeu  [id, nom, date, cartes, code, cartes en français]
   out/s/<jeu>/<série>.json  cartes d'une série { t: modèles d'image [petite, grande], c: [[id, n°, nom, image]] }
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
const before = old(OUT + "/index.json") || {}; let index = before.games || [], tc = before.tc || "";
/* ---------- Recherche commune à tous les jeux ----------
   out/q/<début de mot>.json  { g: [jeux], e: [[nom, jeu, [série, carte, n°, …], autre nom]], x: 1 si la liste est coupée }   début = 3 lettres, ou 4 quand il y a trop de cartes (index.json → split)
   out/n/<début de code>.json { g, e: [[code, jeu, série, carte, n°, nom]] }   pour « OP09-001 », « LOB-FR001 » */
const words = s => String(s).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().match(/[a-z0-9]+/g) || [];
const codeOf = n => { const c = String(n).split("/")[0].toUpperCase().replace(/-(EN|FR|E|F)(?=[A-Z]{0,2}\d)/, "-").replace(/[^A-Z0-9]/g, "").toLowerCase(); return /[a-z]/.test(c) && /\d/.test(c) && c.length > 4 ? c : ""; };
function searchIndex(){
  const K = new Map(), C = new Map(), push = (m, k, v) => { const l = m.get(k); if (l) l.push(v); else m.set(k, [v]); }, rank = new Map(index.map((g, i) => [g.k, i]));
  for (const g of index) {
    const R = old(`${OUT}/r/${g.k}.json`); if (!R) continue; const N = new Map();
    R.c.forEach((txt, si) => txt.split("\n").forEach((l, ci) => { const [num, name, alt] = l.split("|"), n = num.split("/")[0]; let e = N.get(name); if (!e) N.set(name, e = [name, g.k, [], alt || ""]); if (!e[3] && alt) e[3] = alt; if (e[2].length < 180) e[2].push(si, ci, n);
      const c = codeOf(num); if (c) push(C, c.slice(0, 4), [c, g.k, si, ci, n, name]); }));
    for (const e of N.values()) for (const w of new Set(words(e[0] + " " + e[3]).filter(w => w.length > 1).map(w => w.slice(0, 4)))) push(K, w, e);
  }
  const pack = l => { const gs = [...new Set(l.map(e => e[1]))], at = new Map(gs.map((x, i) => [x, i])); return { g: gs, e: l.map(e => e.map((x, i) => i === 1 ? at.get(x) : x)) }; };
  const order = l => l.sort((a, b) => rank.get(a[1]) - rank.get(b[1]) || a[0].length - b[0].length), three = new Map(); for (const [k, l] of K) push(three, k.slice(0, 3), [k, l]);
  ["q", "n"].forEach(d => fs.rmSync(`${OUT}/${d}`, { recursive: true, force: true })); const split = []; let files = 0;
  const put = (f, l) => { const cut = l.length > 3500; write(`${OUT}/q/${f}.json`, { ...pack(order(l).slice(0, 3500).map(e => e[3] ? e : e.slice(0, 3))), ...(cut ? { x: 1 } : {}) }); files++; };
  for (const [k3, parts] of three) { const all = [...new Set(parts.flatMap(p => p[1]))]; if (all.length <= 900) { put(k3, all); continue; } split.push(k3); for (const [k, l] of parts) put(k, [...new Set(l)]); }
  for (const [k, l] of C) { write(`${OUT}/n/${k}.json`, pack(l)); files++; }
  report.recherche = { fichiers: files, coupes: split.length }; return split;
}
/* Toujours finir proprement : ce qui a réussi est gardé, ce qui a raté est écrit dans rapport.json */
function finish(){ index.sort((a, b) => (b.top || 0) - (a.top || 0) || b.n - a.n); let split = before.split || []; try { split = searchIndex(); } catch (e) { console.error(e); report.errors.push("recherche : " + e.message); }
  write(OUT + "/index.json", { at: report.at, tc, split, games: index }); write(OUT + "/rapport.json", report); console.log(report.errors); process.exit(index.length ? 0 : 1); }
["uncaughtException", "unhandledRejection"].forEach(n => process.on(n, e => { console.error(e); report.errors.push("arrêt : " + (e && e.message)); finish(); }));

/* sets : [{ id, name, date, code, fr, t, cards }] */
function save(k, name, sets, extra = {}){
  sets = sets.filter(s => s.cards.length); const n = sets.reduce((a, s) => a + s.cards.length, 0), was = index.find(g => g.k === k);
  if (n < 30) { index = index.filter(g => g.k !== k); report.errors.push(`${k} : vide`); return; }
  if (was && n < was.n * .9) { report.errors.push(`${k} : ${n} cartes au lieu de ${was.n}, ancienne copie gardée`); return; }
  fs.rmSync(`${OUT}/s/${k}`, { recursive: true, force: true });
  const seen = new Set(); sets.forEach(s => { let i = safe(s.id); while (seen.has(i.toLowerCase())) i += "_"; seen.add(i.toLowerCase()); s.id = i; });
  sets.sort((a, b) => String(b.date || "").localeCompare(String(a.date || "")) || a.name.localeCompare(b.name));
  sets.forEach(s => { const ids = new Set(); s.cards.forEach(c => { let i = c[0]; while (ids.has(i)) i += "_"; ids.add(i); c[0] = i; }); write(`${OUT}/s/${k}/${s.id}.json`, { t: s.t, c: s.cards.map(c => c.slice(0, 4)) }); });
  write(`${OUT}/g/${k}.json`, sets.map(s => [s.id, strip(s.name), s.date || "", s.cards.length, s.code || "", s.fr || 0]));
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
async function tcg(cat, tr, plus){
  const gs = (await get(`${TC}${cat}/groups`)).results;
  return (await pool(gs, 3, async g => {
    await wait(120); let ps; try { ps = (await get(`${TC}${cat}/${g.groupId}/products`)).results; } catch (e) { if (e.st === 403 || e.st === 404) return null; throw e; }
    let fr = 0; const cards = ps.filter(p => p.extendedData.some(x => ["Number", "Rarity"].includes(x.name)) || (plus && plus(p))).map(p => { const num = strip(xd(p, "Number")), f = tr && tr(num, strip(p.name)); if (f) fr++; return [String(p.productId), num, f || strip(p.name), p.imageCount ? String(p.productId) : "", f ? strip(p.name) : ""]; }).sort(numCmp);
    return { id: String(g.groupId), name: g.name, date: day(g.publishedOn), code: g.abbreviation || "", fr, t: TT, cards };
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
  save("pokemon", "Pokémon", (await pool(ids, 5, async id => {
    const [f, e] = await Promise.all(["fr", "en"].map(l => get(`${A}${l}/sets/${encodeURIComponent(id)}`).catch(x => { if (x.st === 404) return null; throw x; })));
    const m = new Map(); ((e || {}).cards || []).forEach(c => m.set(c.localId, { n: c.name, i: c.image })); let k = 0;
    ((f || {}).cards || []).forEach(c => { k++; m.set(c.localId, { n: c.name, i: c.image || (m.get(c.localId) || {}).i, e: (m.get(c.localId) || {}).n }); });
    const s = f || e; if (!s || /pocket/i.test((s.serie || {}).name || "")) return null;
    return { id, name: s.name, date: (s.releaseDate || (e || {}).releaseDate || ""), code: ((s.abbreviation || {}).official) || id.toUpperCase(), fr: k, t: ["https://assets.tcgdex.net/{}/low.webp", "https://assets.tcgdex.net/{}/high.webp"],
      cards: [...m].map(([l, c]) => [l, l, strip(c.n), c.i ? c.i.replace("https://assets.tcgdex.net/", "") : "", strip(c.e)]).sort(numCmp) };
  })).filter(Boolean), { top: 1 });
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
    const cards = Object.values(L[l].by).flat().filter(x => String(x.pack_id) === String(p.id)).map(x => ({ ...x, id: x.id || x.card_id })).map(x => [x.id, x.id.replace(/_[pr]\d+$/, ""), strip(x.name) + (/_[pr]\d+$/.test(x.id) ? " ✦" : ""), x.id, l === "french" ? strip((L.english.by[x.id] || L.english.by[x.id.replace(/_[pr]\d+$/, "")] || {}).name) : ""]);
    const t = nice(p); sets.push({ id: c || p.id, name: t === t.toUpperCase() ? t.toLowerCase().replace(/(^|[\s(:/'’-])\p{L}/gu, m => m.toUpperCase()) : t, date: "", code: c, fr: l === "french" ? cards.length : 0, t: ["https://optcgapi.com/media/static/Card_Images/{}.jpg", "https://optcgapi.com/media/static/Card_Images/{}.jpg"], cards: cards.sort((a, b) => a[0].localeCompare(b[0], "en", { numeric: true })) });
  }
  // Dates (pour ranger du plus récent au plus ancien) : catalogue général
  const gs = (await get(TC + "68/groups")).results, D = {}; gs.forEach(g => { const m = String(g.abbreviation || "").match(/^([A-Z]+)-?(\d+)/); if (m) D[m[1] + "-" + m[2].padStart(2, "0")] ??= String(g.publishedOn).slice(0, 10); });
  sets.forEach(s => { const m = s.code.match(/^([A-Z]+)-(\d+)/); s.date = m ? D[m[1] + "-" + m[2]] || "" : ""; });
  // La liste officielle n'a ni les cartes DON!!, ni les cartes d'événements, de démonstration… : prises dans le catalogue général
  const ck = c => { const m = String(c || "").match(/^([A-Z]+)-?(\d+)/); return m ? m[1] + "-" + m[2].padStart(2, "0") : ""; }, X = await tcg(68, null, p => /^DON!!/i.test(p.name));
  X.forEach(x => { const own = /^[A-Z]+-?\d+(-[A-Z]+\d+)?$/.test(x.code) && sets.find(s => ck(s.code) === ck(x.code));
    const img = c => [c[0], c[1], c[2], c[3] ? TT[0].replace("{}", c[3]) : ""], don = x.cards.filter(c => /^DON!!/i.test(c[2])).map(c => ["don" + c[0], "DON!!", c[2], img(c)[3]]);
    if (own) own.cards.push(...don); else if (x.code !== "OP-PR") sets.push({ ...x, t: TT, fr: 0 }); else { const pr = sets.find(s => /promo/i.test(s.name)); if (pr) pr.cards.push(...don); } });
  save("onepiece", "One Piece", sets, { top: 1 });
}
/* ---------- Lorcana : catalogue français ---------- */
async function lorcana(){
  const d = await get("https://raw.githubusercontent.com/great-illuminary/lorcana-data/main/data_existing/catalog/fr/full.json", { ms: 120000 }), H = "https://api.lorcana.ravensburger.com/images/";
  const all = Object.values(d.cards).flat(), gs = (await get(TC + "71/groups")).results;
  save("lorcana", "Disney Lorcana", d.card_sets.map(s => ({ id: s.id, name: s.name, code: s.id.replace(/^set/, "Chapitre "), date: ((gs.find(g => "set" + g.abbreviation === s.id) || {}).publishedOn || "").slice(0, 10), t: [H + "{}", H + "{}"],
    cards: all.filter(c => c.card_sets.includes(s.id)).map(c => { const n = c.card_identifier.split(" ")[0]; return [safe(c.card_identifier.replace(/ FR/, "")), n.split("/")[0], strip(c.name + (c.subtitle ? " - " + c.subtitle : "")), String(((c.variants || [])[0] || {}).detail_image_url || c.thumbnail_url || "").replace(H, "")]; }).sort(numCmp) })).map(s => ({ ...s, fr: s.cards.length })), { top: 1 });
}
/* ---------- Altered : base libre en français ---------- */
async function altered(){
  const R = "https://raw.githubusercontent.com/PolluxTroy0/Altered-TCG-Card-Database/main/", arr = x => Array.isArray(x) ? x : x["hydra:member"] || Object.values(x), L = arr(await get(R + "META/card_sets_fr.json"));
  save("altered", "Altered", (await pool(L.filter(s => s.reference), 3, async s => { let a; try { a = arr(await get(`${R}SETS/${s.reference}/${s.reference}_FR.json`, { ms: 120000 })); } catch (e) { if (e.st === 404) return null; throw e; }
    const cards = a.filter(c => c && c.reference && !/_U(_|$)/.test(c.reference)).map(c => { const n = c.collectorNumber ? String(c.collectorNumber).replace(/^[A-Z0-9]+-/, "").replace(/-FR$/, "") : c.reference.split("_").slice(3).join("-"); return [c.reference, strip(n), strip(c.name), c.reference]; }).sort((x, y) => x[0].localeCompare(y[0], "en", { numeric: true }));
    return { id: s.reference, name: s.name || s.reference, code: s.reference, date: String(s.date || "").slice(0, 10), fr: cards.length, t: [`${R}IMAGES/fr/${s.reference}/{}.jpg`, `${R}IMAGES/fr/${s.reference}/{}.jpg`], cards }; })).filter(Boolean), { top: 1 });
}
/* ---------- Riftbound : galerie officielle en français ---------- */
async function riftbound(){
  const pick = async l => { const t = await get(`https://playriftbound.com/${l}/card-gallery/`, { text: true, ms: 120000 }), j = JSON.parse(t.slice(t.indexOf(">", t.indexOf('id="__NEXT_DATA__"')) + 1, t.indexOf("</script>", t.indexOf('id="__NEXT_DATA__"')))); return j.props.pageProps.page.blades.find(b => b.cards && b.sets); };
  const f = await pick("fr-fr"), e = await pick("en-us"), E = new Map(e.cards.items.map(c => [c.id, c])), H = "https://cmsassets.rgpub.io/sanity/images/";
  const gs = (await get(TC + "89/groups")).results;
  save("riftbound", "Riftbound", f.sets.items.map(s => { let fr = 0; const cards = f.cards.items.filter(c => c.set.value.id === s.id).map(c => { const x = E.get(c.id); if (!x || x.name !== c.name) fr++; return [c.id, String(c.publicCode || c.collectorNumber).replace(/^[A-Z]+-/, "").split("/")[0], strip(c.name), String((c.cardImage || {}).url || "").split("?")[0].replace(H, "")]; }).sort(numCmp);
    return { id: s.id, name: s.name, code: s.id, date: ((gs.find(g => g.abbreviation === s.id) || {}).publishedOn || "").slice(0, 10), fr, t: [H + "{}?w=250&fm=webp", H + "{}?w=744&fm=webp"], cards }; }), { top: 1 });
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
    s.set(c.collector_number, o);
  };
  let bad = null; const gz = zlib.createGunzip(), src = Readable.fromWeb(r.body); src.on("error", e => { bad = e; gz.end(); }); gz.on("error", e => { bad = bad || e; });
  const rl = readline.createInterface({ input: src.pipe(gz), crlfDelay: Infinity });
  for await (let l of rl) { l = l.trim().replace(/,$/, ""); if (l.startsWith("{")) add(JSON.parse(l)); }
  if (bad) throw bad;   // lecture coupée : on garde l'ancienne copie
  const path = i => i ? `front/${i[0]}/${i[1]}/${i}` : "";
  save("magic", "Magic", [...M].map(([k, m]) => { const s = S.get(k) || {}; let fr = 0; const cards = [...m].map(([n, o]) => { if (o.f) fr++; return [n, n, o.f || o.n, path(o.fi || o.i), o.f ? o.n : ""]; }).sort(numCmp);
    return { id: k, name: T[k] || s.name || k, date: s.released_at || "", code: k.toUpperCase(), fr, t: ["https://cards.scryfall.io/normal/{}.jpg", "https://cards.scryfall.io/large/{}.jpg"], cards }; }), { top: 1 });
}
/* ---------- Yu-Gi-Oh! : catalogue général + noms français (YGOPRODeck) ---------- */
async function yugioh(){
  const f = (await get("https://db.ygoprodeck.com/api/v7/cardinfo.php?language=fr", { ms: 180000 })).data, N = new Map(), C = new Map(), cd = s => s.toUpperCase().replace(/-(EN|E)(?=\d|[A-Z]*\d)/, "-");
  const q = s => strip(s).replace(/^"(.*)"$/, "$1");
  f.forEach(c => { const n = q(c.name); N.set(nkey(q(c.name_en || "")), n); (c.card_sets || []).forEach(s => C.set(cd(s.set_code), n)); });
  save("yugioh", "Yu-Gi-Oh!", await tcg(2, (num, name) => C.get(cd(num)) || N.get(nkey(name)) || N.get(nkey(name.replace(/\s*\([^)]*\)\s*$/g, "").replace(/\s*\([^)]*\)\s*$/g, "")))), { top: 1 });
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
const has = k => index.some(g => g.k === k), same = !fresh || fresh === tc;
await source("pokemon", pokemon); await source("onepiece", onepiece); await source("lorcana", lorcana); await source("riftbound", riftbound); await source("altered", altered);
if (!same || !has("yugioh")) await source("yugioh", yugioh); if (!same || !has("cat24")) await source("cat24", ff);
if (process.env.MAGIC !== "non" || !has("magic")) await source("magic", magic);
if (!same && (!ONLY.length || ONLY.includes("autres"))) {
  const e0 = report.errors.length; let cats = []; try { cats = (await get(TC + "categories")).results.filter(c => !NOT.has(c.categoryId) && !SPECIAL[c.categoryId] && ![2, 24].includes(c.categoryId)); } catch (e) { report.errors.push("rayons : " + e.message); }
  for (const c of cats) await source("cat" + c.categoryId, async () => save("cat" + c.categoryId, NAMES[c.categoryId] || strip(c.displayName).replace(/\s*(TCG|CCG|(OFFICIAL )?(Trading )?Card Game)$/i, ""), await tcg(c.categoryId)));
  if (cats.length && report.errors.slice(e0).every(x => /vide|404/.test(x))) tc = fresh;
}
finish();
