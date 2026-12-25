/* Précieux — robot des jeux de société (v1.23.1).
   Lit Wikidata (données libres, CC0), puis les encadrés de Wikipédia en français et en anglais (faits seulement ; texte sous CC BY-SA, source citée dans l'appli) pour ce qui manque,
   et prépare un seul fichier léger pour l'appli (branche « jeux ») :
   jeux.json { at, n, c: [catégories], g: [[n° BoardGameGeek ou 0, titre, autres noms « a|b », joueurs min, max, minutes min, max, âge, année, auteurs « a|b », éditeur, [places dans c], n° BGG du jeu de base (extension) ou -1 (extension sans base connue) ou 0, [codes-barres], popularité, à vérifier]] }
   « à vérifier » : 1 joueurs, 2 durée, 4 âge (additionnés) quand la valeur vient de PLUS (complétée par Claude, sans source) ; absent sinon.
   rapport.json : ce qui a été rempli, d'où, et les désaccords entre sources.
   Sert de recherche tant que la clé BoardGameGeek n'est pas là, puis hors connexion. Si Wikidata tombe en panne ou répond trop peu, l'ancienne copie est gardée. */
import fs from "node:fs";
import { facts, GENRES } from "./wiki.mjs";
const UA = "Precieux/1.23.1 (https://github.com/ThieuThieuDi/bluraytheque; robot hebdomadaire du catalogue de jeux de societe)";
const wait = ms => new Promise(r => setTimeout(r, ms));
async function ask(name, body){
  for (let i = 0; ; i++) {
    try {
      const r = await fetch("https://query.wikidata.org/sparql", { method: "POST", signal: AbortSignal.timeout(120000), headers: { "User-Agent": UA, Accept: "application/sparql-results+json", "Content-Type": "application/x-www-form-urlencoded" }, body: "query=" + encodeURIComponent(body) });
      const t = await r.text(); if (!r.ok || t[0] !== "{") throw new Error(name + " : HTTP " + r.status + " " + t.slice(0, 120));
      const l = JSON.parse(t).results.bindings.map(b => Object.fromEntries(Object.entries(b).map(([k, v]) => [k, v.value.replace("http://www.wikidata.org/entity/", "")])));
      console.log(name, l.length); await wait(2500); return l;
    } catch (e) { if (i >= 2) throw e; console.warn(e.message); await wait(15000 * (i + 1)); }
  }
}
const SET = "{ SELECT DISTINCT ?g WHERE { { ?g wdt:P2339 ?z } UNION { ?g wdt:P14579 ?z } } }";
/* Une information secondaire qui manque n'empêche pas le reste ; sans les numéros ni les noms, on s'arrête */
const must = ["numéros BGG", "noms français", "noms anglais"];
const q = (name, vars, rest) => ask(name, `SELECT ${vars} WHERE { hint:Query hint:optimizer "None" . ${SET} ${rest} }`).catch(e => { console.log("::" + (must.includes(name) ? "error" : "warning") + "::" + name + " : " + e.message.replace(/\s+/g, " ").slice(0, 200)); if (must.includes(name)) throw e; return []; });
const G = new Map(), at = g => { if (!G.has(g)) G.set(g, { al: new Set(), who: new Set(), cat: new Set(), ean: new Set(), pop: 0 }); return G.get(g); };
const min = (a, b) => a === undefined ? b : Math.min(a, b), max = (a, b) => a === undefined ? b : Math.max(a, b);
const clean = s => String(s || "").replace(/[|\r\n]+/g, " ").replace(/\s+/g, " ").trim();
const up = s => s.replace(/^\p{Ll}/u, c => c.toUpperCase());

for (const x of await q("numéros BGG", "?g ?b", "?g wdt:P2339 ?b")) { const o = at(x.g), n = Number(x.b); if (n > 0) (o.bgg = o.bgg || []).push(n); }
for (const x of await q("popularité", "?g ?n", "?g wikibase:sitelinks ?n")) at(x.g).pop = Number(x.n) || 0;
for (const x of await q("noms français", "?g ?l", '?g rdfs:label ?l FILTER(lang(?l) = "fr")')) at(x.g).fr = clean(x.l);
for (const x of await q("noms anglais", "?g ?l", '?g rdfs:label ?l FILTER(lang(?l) = "en")')) at(x.g).en = clean(x.l);
for (const x of await q("noms communs", "?g ?l", '?g rdfs:label ?l FILTER(lang(?l) = "mul")')) at(x.g).mul = clean(x.l);
for (const l of ["fr", "en"]) for (const x of await q("autres noms " + l, "?g ?l", `?g skos:altLabel ?l FILTER(lang(?l) = "${l}")`)) at(x.g).al.add(clean(x.l));
for (const x of await q("joueurs min", "?g ?n", "?g wdt:P1872 ?n")) { const n = Math.round(Number(x.n)); if (n > 0 && n < 100) at(x.g).mn = min(at(x.g).mn, n); }
for (const x of await q("joueurs max", "?g ?n", "?g wdt:P1873 ?n")) { const n = Math.round(Number(x.n)); if (n > 0) at(x.g).mx = max(at(x.g).mx, Math.min(n, 99)); }
for (const x of await q("durée (secondes)", "?g ?n", "?g p:P2047/psn:P2047/wikibase:quantityAmount ?n")) { const n = Math.round(Number(x.n) / 60); if (n > 0 && n <= 1440) { const o = at(x.g); o.t1 = min(o.t1, n); o.t2 = max(o.t2, n); } }
for (const x of await q("âge", "?g ?n", "?g wdt:P2899 ?n")) { const n = Math.round(Number(x.n)); if (n > 0 && n < 100) at(x.g).age = min(at(x.g).age, n); }
for (const x of await q("année", "?g ?d", "?g wdt:P577|wdt:P571 ?d")) { const n = Number(String(x.d).slice(0, 4)); if (n > 0 && n < 2100) at(x.g).y = min(at(x.g).y, n); }
const NAME = 'OPTIONAL { ?w rdfs:label ?f FILTER(lang(?f) = "fr") } OPTIONAL { ?w rdfs:label ?m FILTER(lang(?m) = "mul") } OPTIONAL { ?w rdfs:label ?e FILTER(lang(?e) = "en") } BIND(COALESCE(?f, ?m, ?e) AS ?l) FILTER(BOUND(?l))';
for (const x of await q("auteurs", "DISTINCT ?g ?l", `VALUES ?p { wdt:P287 wdt:P178 wdt:P50 wdt:P170 wdt:P61 } ?g ?p ?w . ?w wdt:P31 wd:Q5 . ${NAME}`)) at(x.g).who.add(clean(x.l));
for (const x of await q("éditeurs", "DISTINCT ?g ?l", `?g wdt:P123 ?w . ${NAME}`)) { const o = at(x.g); (o.pub = o.pub || []).push(clean(x.l)); }
for (const x of await q("codes-barres", "?g ?n", "?g wdt:P3962 ?n")) { const n = String(x.n).replace(/\D/g, "").replace(/^0(?=\d{13}$)/, ""); if (n.length >= 12) at(x.g).ean.add(n.padStart(13, "0")); }
/* Catégories en français (le reste est ignoré) */
const CAT = { Q142714: "Cartes", Q51: "Cartes", Q3177859: "Cartes", Q1509934: "Enfants", Q1515156: "Dés", Q1783817: "Coopératif", Q573573: "Abstrait", Q1272194: "Tuiles", Q734698: "Cartes", Q1368898: "Adresse", Q839864: "Ambiance", Q14947863: "Ambiance", Q1191150: "Cartes", Q1150710: "Stratégie", Q4931403: "Guerre", Q1501543: "Guerre" }, EXT = "Q60474521";
for (const x of await q("types", "?g ?c", "?g wdt:P31 ?c")) { const o = at(x.g); if (x.c === EXT) o.ext = -1; else if (CAT[x.c]) o.cat.add(CAT[x.c]); }
for (const x of await q("extension de", "?g ?b", "?g wdt:P8646 ?h . ?h wdt:P2339 ?b")) at(x.g).ext = Number(x.b) || -1;

/* Encadrés de Wikipédia : seulement pour ce que Wikidata ne dit pas. Une panne n'arrête rien. */
const rap = { at: new Date().toISOString(), wiki: {}, remplis: {}, desaccords: {}, exemples: {} }, need = ["nb", "t", "age", "y", "who", "pub", "cat"];
const have = o => ({ nb: o.mn && o.mx ? [o.mn, o.mx] : null, t: o.t1 ? [o.t1, o.t2] : null, age: o.age || 0, y: o.y || 0, who: [...o.who], pub: (o.pub || [""])[0], cat: [...o.cat] });
const full = v => Array.isArray(v) ? v.length > 0 : !!v;
for (const lg of ["fr", "en"]) {
  const W = new Map(); for (const x of await q("pages " + lg, "?g ?t", `?a schema:about ?g ; schema:isPartOf <https://${lg}.wikipedia.org/> ; schema:name ?t .`)) if (!W.has(x.t)) W.set(x.t, x.g);
  const T = [...W.keys()], st = rap.wiki[lg] = { pages: T.length, encadres: 0, erreurs: 0, noms: {}, champs: {} }, ex = rap.exemples[lg] = [], des = rap.desaccords[lg] = [];
  for (let i = 0; i < T.length; i += 50) {
    let j = null; for (let k = 0; k < 3 && !j; k++) try {
      const r = await fetch(`https://${lg}.wikipedia.org/w/api.php`, { method: "POST", signal: AbortSignal.timeout(60000), headers: { "User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded" }, body: new URLSearchParams({ action: "query", prop: "revisions", rvprop: "content", rvslots: "main", titles: T.slice(i, i + 50).join("|"), redirects: "1", format: "json", formatversion: "2", maxlag: "5" }) });
      const d = await r.json(); if (!r.ok || d.error) throw new Error(d.error ? d.error.code : "HTTP " + r.status); j = d; } catch (e) { st.erreurs++; console.warn(lg, i, e.message); await wait(6000 * (k + 1)); }
    await wait(700); if (!j) continue;
    const back = new Map([...(j.query.normalized || []), ...(j.query.redirects || [])].map(x => [x.to, x.from]));
    for (const p of j.query.pages || []) {
      let t = p.title; for (let k = 0; k < 3 && !W.has(t) && back.has(t); k++) t = back.get(t); const g = W.get(t), txt = p.revisions && p.revisions[0].slots.main.content; if (!g || !txt) continue;
      const f = facts(txt.slice(0, 20000)); if (!f) continue; st.encadres++; st.noms[f.name] = (st.noms[f.name] || 0) + 1; f.keys.forEach(k => { st.champs[k] = (st.champs[k] || 0) + 1; });
      const o = G.get(g), h = have(o); if (ex.length < 12 && i % 200 === 0) ex.push({ t, encadre: txt.slice(txt.search(/\{\{\s*Infobox/i)).slice(0, 900), lu: { ...f, keys: undefined } });
      (o.wk = o.wk || {})[lg] = { nb: f.nb, t: f.t, age: f.age };
      for (const k of need) { const v = f[k]; if (!full(v)) continue; const c = k + " " + lg;
        if (!full(h[k])) { rap.remplis[c] = (rap.remplis[c] || 0) + 1; if (k === "nb") [o.mn, o.mx] = v; else if (k === "t") [o.t1, o.t2] = v; else if (k === "age") o.age = v; else if (k === "y") o.y = v; else if (k === "who") v.forEach(x => o.who.add(x)); else if (k === "pub") o.pub = [v]; else v.forEach(x => o.cat.add(x)); }
        else if (["nb", "t", "age"].includes(k)) { rap.wiki[lg]["compares " + k] = (rap.wiki[lg]["compares " + k] || 0) + 1; if (JSON.stringify(v) !== JSON.stringify(h[k])) { rap.wiki[lg]["differents " + k] = (rap.wiki[lg]["differents " + k] || 0) + 1; if (des.length < 60) des.push([t, k, h[k], v]); } } }
    }
  }
  /* Jeux qui ont un encadré sur Wikipédia en français mais que Wikidata ne relie pas à BoardGameGeek */
  if (lg === "fr") try {
    const api = async o => { const r = await fetch("https://fr.wikipedia.org/w/api.php", { method: "POST", signal: AbortSignal.timeout(60000), headers: { "User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded" }, body: new URLSearchParams({ action: "query", format: "json", formatversion: "2", maxlag: "5", ...o }) }), d = await r.json(); if (!r.ok || d.error) throw new Error(d.error ? d.error.code : "HTTP " + r.status); await wait(700); return d; };
    const L = []; for (let c = {}; ;) { const d = await api({ list: "embeddedin", eititle: "Modèle:Infobox Jeu", einamespace: "0", eilimit: "500", ...c }); L.push(...d.query.embeddedin.map(x => x.title)); if (!d.continue || L.length > 6000) break; c = d.continue; }
    const seenT = new Set(T), miss = L.filter(t => !seenT.has(t)); st.autresPages = miss.length; st.ajoutes = 0; rap.exemples.ajoutes = [];
    for (let i = 0; i < miss.length; i += 50) { const d = await api({ prop: "revisions", rvprop: "content", rvslots: "main", titles: miss.slice(i, i + 50).join("|") });
      for (const p of d.query.pages || []) { const txt = p.revisions && p.revisions[0].slots.main.content, f = txt && facts(txt.slice(0, 20000)); if (!f || !f.nb && !f.t) continue; if (/flipper|baby-foot|bi[èe]re-pong|laser|chaises musicales|t[ée]l[ée]phone arabe|[ée]vasion|billard|mourre|jeu de kim|^roulette|vid[ée]o poker|soir[ée]e de meurtre/i.test(p.title)) continue;   // pas des jeux en boîte
        const t = clean(f.title && f.title.length < 70 && !/\dpx|\.(png|jpe?g|svg)/i.test(f.title) ? f.title : p.title.replace(/\s*\([^)]*\)$/, "")); if (!t) continue;
        const o = at("w:" + p.title); o.fr = t; o.pop = 2; o.seul = true; f.names.forEach(n => o.al.add(clean(n))); if (f.nb) [o.mn, o.mx] = f.nb; if (f.t) [o.t1, o.t2] = f.t; if (f.age) o.age = f.age; if (f.y) o.y = f.y; f.who.forEach(x => o.who.add(x)); if (f.pub) o.pub = [f.pub]; f.cat.forEach(x => o.cat.add(x)); st.ajoutes++; if (rap.exemples.ajoutes.length < 80) rap.exemples.ajoutes.push(t); } }
  } catch (e) { st.erreurs++; rap.exemples.panne = e.message; console.warn("autres pages", e.message); }
  st.champs = Object.fromEntries(Object.entries(st.champs).sort((a, b) => b[1] - a[1]).slice(0, 60)); console.log("Wikipédia", lg, st.encadres, "encadrés");
}

/* Wikipédia en français et en anglais disent la même chose, Wikidata autre chose : deux contre un */
rap.tranches = []; for (const o of G.values()) { const a = o.wk && o.wk.fr, b = o.wk && o.wk.en; if (!a || !b) continue; for (const k of ["nb", "t", "age"]) { const h = have(o)[k]; if (full(a[k]) && JSON.stringify(a[k]) === JSON.stringify(b[k]) && JSON.stringify(a[k]) !== JSON.stringify(h)) { rap.tranches.push([o.fr || o.en, k, h, a[k]]); if (k === "nb") [o.mn, o.mx] = a[k]; else if (k === "t") [o.t1, o.t2] = a[k]; else o.age = a[k]; } } }
/* Pas de doublon : un jeu venu seulement de Wikipédia s'efface devant celui qui porte déjà ce nom */
const key = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/^(le|la|les|l'|the) ?/, "").replace(/[^a-z0-9]/g, ""), names = new Set([...G.values()].filter(o => !o.seul).flatMap(o => [o.fr, o.en, o.mul, ...o.al]).filter(Boolean).map(key));
for (const [g, o] of G) if (o.seul && names.has(key(o.fr))) { G.delete(g); rap.doublonsEcartes = (rap.doublonsEcartes || 0) + 1; }
const cats = [...new Set([...Object.values(CAT), ...GENRES])], rows = [], seen = new Set();
for (const o of [...G.values()].sort((a, b) => b.pop - a.pop)) {
  const t = o.fr || o.mul || o.en; if (!t || /^Q\d+$/.test(t)) continue;
  const id = o.bgg ? Math.min(...o.bgg) : 0; if (id && seen.has(id)) continue; if (id) seen.add(id);
  const low = new Set([t.toLowerCase()]), al = [o.en, o.mul, ...o.al].filter(x => x && x.length < 80 && !low.has(x.toLowerCase()) && low.add(x.toLowerCase())).slice(0, 6);
  const mn = o.mn && o.mx ? Math.min(o.mn, o.mx) : o.mn || 0, mx = o.mn && o.mx ? Math.max(o.mn, o.mx) : o.mx || 0;
  rows.push([id, up(t), al.join("|"), mn, mx, o.t1 || 0, o.t2 || 0, o.age || 0, o.y || 0, [...o.who].slice(0, 3).join("|"), (o.pub || [""])[0], [...o.cat].map(c => cats.indexOf(c)), o.ext || 0, [...o.ean].slice(0, 8), o.pop]);
}
/* Compléments de Claude (de mémoire, d'après les boîtes) : durée, joueurs et âge des grands classiques quand Wikidata ne les a pas. Ne remplacent jamais une donnée présente.
   n° BGG : [joueurs min, max, minutes min, max, âge] */
const PLUS = { 39856: [3, 8, 30, 30, 8], 63268: [2, 8, 15, 15, 6], 230802: [2, 4, 30, 45, 8], 590: [2, 6, 30, 45, 7], 1353: [4, 12, 40, 40, 12], 822: [2, 5, 30, 45, 7], 30549: [2, 4, 45, 45, 8], 1406: [2, 8, 60, 180, 8], 1294: [2, 6, 45, 60, 8],
  320: [2, 4, 90, 90, 10], 2223: [2, 10, 30, 30, 7], 2952: [2, 6, 60, 90, 16], 25821: [8, 18, 30, 30, 10], 8098: [2, 10, 10, 15, 7], 204583: [2, 4, 15, 20, 8], 432: [2, 10, 30, 45, 10], 25669: [2, 4, 45, 45, 6], 1797: [2, 6, 45, 60, 8], 3737: [1, 6, 10, 15, 6],
  2719: [2, 2, 10, 10, 6], 4143: [2, 2, 15, 20, 6], 45: [2, 6, 15, 30, 8], 478: [2, 8, 30, 60, 10], 172225: [2, 5, 15, 15, 7], 181304: [2, 7, 42, 42, 10], 98778: [2, 5, 25, 25, 8], 70323: [2, 6, 30, 30, 8], 40692: [2, 5, 40, 80, 8], 31260: [1, 5, 30, 150, 12],
  200680: [1, 4, 30, 120, 12], 36218: [2, 4, 30, 30, 13], 163412: [2, 2, 15, 30, 8], 28023: [2, 6, 30, 60, 8], 70919: [2, 4, 45, 45, 8], 295947: [1, 4, 30, 45, 10], 342942: [1, 4, 90, 150, 14], 352515: [3, 6, 15, 15, 7], 385761: [2, 6, 25, 25, 10], 2281: [3, 16, 60, 90, 8],
  204135: [2, 8, 30, 30, 8], 199792: [1, 4, 40, 80, 10], 150145: [2, 8, 30, 30, 8], 129622: [2, 4, 20, 20, 10], 173346: [2, 2, 30, 30, 10], 4040: [2, 6, 30, 30, 6], 1219: [2, 4, 20, 20, 7], 1502: [2, 4, 60, 90, 8], 2921: [2, 6, 45, 60, 8], 2392: [2, 2, 20, 20, 8], 2425: [2, 2, 30, 30, 7],
  171: [2, 2, 10, 60, 6], 463: [2, 2, 20, 20, 13], 9209: [2, 5, 30, 60, 8] };
rap.aVerifier = [];
rows.forEach(r => { const p = PLUS[r[0]]; if (!p) return; let v = 0; if (!(r[3] && r[4])) { [r[3], r[4]] = [p[0], p[1]]; v |= 1; } if (!r[5]) { [r[5], r[6]] = [p[2], p[3]]; v |= 2; } if (!r[7]) { r[7] = p[4]; v |= 4; } if (v) { r[15] = v; rap.aVerifier.push([r[1], v]); } });
const amb = [cats.indexOf("Ambiance")];
for (const [t, al, ...p] of [["Unlock!", "", 1, 6, 60, 60, 10], ["Blanc-manger Coco", "", 3, 20, 30, 45, 18], ["Mölkky", "", 2, 12, 30, 30, 6]]) if (!rows.some(r => r[1].toLowerCase() === t.toLowerCase())) rows.push([0, t, al, ...p, 0, "", "", amb, 0, [], 1, 7]);

const old = (() => { try { return JSON.parse(fs.readFileSync("out/jeux.json", "utf8")); } catch { return null; } })();
console.log(rows.length, "jeux ; avant :", old ? old.n : 0);
if (rows.length < 3000 || old && rows.length < old.n * .9) { console.error("Trop peu de jeux : ancienne copie gardée"); process.exit(old ? 0 : 1); }
fs.mkdirSync("out", { recursive: true });
const N = f => rows.filter(f).length, top = rows.slice().sort((a, b) => b[14] - a[14]).slice(0, 300), NT = f => top.filter(f).length;
rap.total = { jeux: rows.length, joueurs: N(r => r[3]), duree: N(r => r[5]), age: N(r => r[7]), auteurs: N(r => r[9]), editeur: N(r => r[10]), genres: N(r => r[11].length), codes: N(r => r[13].length) };
rap.top300 = { joueurs: NT(r => r[3]), duree: NT(r => r[5]), age: NT(r => r[7]), auteurs: NT(r => r[9]), genres: NT(r => r[11].length), sansJoueurs: top.filter(r => !r[3]).slice(0, 60).map(r => r[1]), sansDuree: top.filter(r => !r[5]).slice(0, 80).map(r => r[1]) };
fs.writeFileSync("out/rapport.json", JSON.stringify(rap, null, 1)); console.log(JSON.stringify(rap.total), JSON.stringify({ ...rap.top300, sansJoueurs: undefined, sansDuree: undefined }));
fs.writeFileSync("out/jeux.json", JSON.stringify({ at: new Date().toISOString().slice(0, 10), n: rows.length, c: cats, g: rows }).replace(/\],\[(?=\d+,")/g, "],\n["));
