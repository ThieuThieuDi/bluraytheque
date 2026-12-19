// Envois vers Firestore : jamais plus de 400 écritures ni 10 Mo, ordre gardé. Le code testé est celui de index.html.
import { readFileSync } from "node:fs";
const s = readFileSync(new URL("../index.html", import.meta.url), "utf8"), a = s.indexOf("function packs("), src = s.slice(a, s.indexOf("\n}\n", a) + 2);
const packs = new Function(src + "; return packs;")(), ok = (c, t) => { if (!c) { console.log("ÉCHEC :", t); process.exit(1); } console.log("  ✓", t); };
if (!/for \(const pack of packs\(ops\)\)/.test(s)) ok(false, "l'envoi réel utilise packs");
const big = n => Array.from({ length: n }, (_, i) => ({ type: "set", col: "covers", id: "k" + i, data: { d: "x".repeat(130000) } })), size = p => JSON.stringify(p).length;
for (const n of [0, 1, 75, 600]) { const p = packs(big(n)); ok(p.flat().length === n && p.every(x => x.length <= 400 && size(x) < 9.5e6) && p.flat().every((o, i) => o.id === "k" + i), `${n} jaquettes : ${p.length} envoi(s)`); }
const d = packs(Array.from({ length: 1000 }, (_, i) => ({ type: "del", id: "d" + i }))); ok(d.length === 3 && d.every(x => x.length <= 400), "1000 suppressions : 3 envois");
ok(packs([{ type: "set", id: "a", data: { d: "é".repeat(3.1e6) } }, { type: "set", id: "b", data: { d: "é" } }]).length === 2, "accents comptés à leur vraie taille");
