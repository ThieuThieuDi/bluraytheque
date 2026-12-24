/* Précieux — robot des jeux de société (v1.23).
   Lit Wikidata (données libres, CC0) et prépare un seul fichier léger pour l'appli (branche « jeux ») :
   jeux.json { at, n, c: [catégories], g: [[n° BoardGameGeek ou 0, titre, autres noms « a|b », joueurs min, max, minutes min, max, âge, année, auteurs « a|b », éditeur, [places dans c], n° BGG du jeu de base (extension) ou -1 (extension sans base connue) ou 0, [codes-barres], popularité]] }
   Sert de recherche tant que la clé BoardGameGeek n'est pas là, puis hors connexion. Si Wikidata tombe en panne ou répond trop peu, l'ancienne copie est gardée. */
import fs from "node:fs";
const UA = "Precieux/1.23 (https://github.com/ThieuThieuDi/bluraytheque; robot hebdomadaire du catalogue de jeux de societe)";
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

const cats = [...new Set(Object.values(CAT))], rows = [], seen = new Set();
for (const o of [...G.values()].sort((a, b) => b.pop - a.pop)) {
  const t = o.fr || o.mul || o.en; if (!t || /^Q\d+$/.test(t)) continue;
  const id = o.bgg ? Math.min(...o.bgg) : 0; if (id && seen.has(id)) continue; if (id) seen.add(id);
  const low = new Set([t.toLowerCase()]), al = [o.en, o.mul, ...o.al].filter(x => x && x.length < 80 && !low.has(x.toLowerCase()) && low.add(x.toLowerCase())).slice(0, 6);
  const mn = o.mn && o.mx ? Math.min(o.mn, o.mx) : o.mn || 0, mx = o.mn && o.mx ? Math.max(o.mn, o.mx) : o.mx || 0;
  rows.push([id, up(t), al.join("|"), mn, mx, o.t1 || 0, o.t2 || 0, o.age || 0, o.y || 0, [...o.who].slice(0, 3).join("|"), (o.pub || [""])[0], [...o.cat].map(c => cats.indexOf(c)), o.ext || 0, [...o.ean].slice(0, 8), o.pop]);
}
const old = (() => { try { return JSON.parse(fs.readFileSync("out/jeux.json", "utf8")); } catch { return null; } })();
console.log(rows.length, "jeux ; avant :", old ? old.n : 0);
if (rows.length < 3000 || old && rows.length < old.n * .9) { console.error("Trop peu de jeux : ancienne copie gardée"); process.exit(old ? 0 : 1); }
fs.mkdirSync("out", { recursive: true });
fs.writeFileSync("out/jeux.json", JSON.stringify({ at: new Date().toISOString().slice(0, 10), n: rows.length, c: cats, g: rows }).replace(/\],\[(?=\d+,")/g, "],\n["));
