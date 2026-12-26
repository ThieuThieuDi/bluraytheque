import fs from "node:fs"; process.env.CACHE = "out/cache"; const N = await import("./reseau.mjs"), { G } = await import("./gammes.mjs"), { link, plain } = await import("./wt.mjs");
fs.rmSync("out", { recursive: true, force: true }); fs.mkdirSync("out", { recursive: true }); const say = (...a) => { console.log(...a); fs.appendFileSync("out/journal.txt", a.join(" ") + "\n"); };
const all = v => [...String(v || "").matchAll(/\[\[([^\]|#]+)/g)].map(m => m[1].replace(/_/g, " ").trim()).filter(t => !/^(file|image|fichier|ファイル|:)/i.test(t));
try {
  const P = await N.pages(G.flatMap(g => g.pages)); say("pages", P.size); const L = [];
  for (const g of G) try { const R = g.read(g.pages.map(([l, t]) => P.get(l + "|" + t).text)); say(g.id, R.length); R.forEach(r => [r.t, r.l].forEach(x => all(x).forEach(t => L.push([g.pages[0][0], t])))); } catch (e) { say(g.id, "erreur", e.message); }
  const Q = await N.toQ(L); say("liens", new Set(L.map(x => x.join("|"))).size, Q.size);
  const C = await N.characters(); say("personnages", C.size); const ids = [...new Set([...C.keys(), ...Q.values()])]; say("fiches", ids.length);
  const M = await N.names(ids); say("noms", M.size); const K = await N.links(ids, ["P8345", "P1080", "P179", "P1441", "P31"]); say("relations", K.length);
  const W = [...new Set(K.filter(k => k.p !== "P31").map(k => k.w))].filter(i => /^Q\d+$/.test(i)); say("oeuvres", W.length); const K2 = await N.links(W, ["P8345", "P179", "P1080", "P144", "P361", "P31"]); say("relations 2", K2.length); const W2 = [...new Set([...W, ...K2.filter(k => k.p !== "P31").map(k => k.w)])].filter(i => /^Q\d+$/.test(i)); const M2 = await N.names(W2, false); say("noms 2", M2.size);
} catch (e) { say("ERREUR", e.stack); } say("demandes", N.calls());
