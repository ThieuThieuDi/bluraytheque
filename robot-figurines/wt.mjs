/* Lecture du texte source de Wikipédia : tableaux (cellules fusionnées recopiées), listes à puces, liens, modèles. Fonctions pures, testées par tests/figurines_robot_test.mjs. */
export function tables(t){
  t = String(t || "").replace(/<!--[\s\S]*?-->/g, ""); const out = []; let i = 0;
  while ((i = t.indexOf("{|", i)) >= 0) { if (t[i - 1] === "{") { i += 2; continue; } let d = 1, k = i + 2; while (k < t.length && d) { if (t.startsWith("{|", k) && t[k - 1] !== "{") { d++; k += 2; } else if (t.startsWith("|}", k) && t[k + 2] !== "}") { d--; k += 2; } else k++; } out.push({ at: i, src: t.slice(i, k) }); i = k; }
  return out;
}
const span = (a, n) => { const m = new RegExp(n + "\\s*=\\s*[\"']?\\s*(\\d+)", "i").exec(a || ""); return m ? Math.min(400, Math.max(1, +m[1])) : 1; };
/* coupe sur un séparateur hors [[ ]] et {{ }} */
export function cut(s, seps){ const out = []; let a = 0, b = 0, cur = "", kind = ""; for (let k = 0; k < s.length; k++) { const two = s.slice(k, k + 2); if (two === "[[") { a++; cur += two; k++; continue; } if (two === "]]") { a = Math.max(0, a - 1); cur += two; k++; continue; } if (two === "{{") { b++; cur += two; k++; continue; } if (two === "}}") { b = Math.max(0, b - 1); cur += two; k++; continue; } if (!a && !b && seps.includes(two)) { out.push([kind, cur]); cur = ""; kind = two[0]; k++; continue; } cur += s[k]; } out.push([kind, cur]); return out; }
const attr = s => { let a = 0, b = 0; for (let k = 0; k < s.length; k++) { const two = s.slice(k, k + 2); if (two === "[[") { a++; k++; } else if (two === "]]") { a--; k++; } else if (two === "{{") { b++; k++; } else if (two === "}}") { b--; k++; } else if (s[k] === "|" && !a && !b) return [s.slice(0, k), s.slice(k + 1)]; } return ["", s]; };
export function grid(src){
  const L = src.split("\n"), rows = []; let row = null, cell = null, cap = ""; const open = () => { row = []; rows.push(row); cell = null; };
  const add = (h, raw) => { if (!row) open(); let [a, v] = attr(raw); if (a && !/=/.test(a)) { v = raw; a = ""; } cell = { h, a, v }; row.push(cell); };
  let dep = 0;
  for (let n = 1; n < L.length; n++) { const l = L[n], s = l.trimStart(); if (dep <= 0) { if (s.startsWith("|}")) break; if (s.startsWith("|+")) { cap = s.slice(2); cell = null; continue; } if (s.startsWith("|-")) { open(); continue; }
      if (s[0] === "|" || s[0] === "!") { const h = s[0] === "!", P = cut(s.slice(1), h ? ["!!", "||"] : ["||"]); P.forEach(([, x]) => add(h, x)); dep = bal(s); continue; } }
    if (cell) { cell.v += "\n" + l; dep += bal(l); } }
  // étale les cellules fusionnées
  const G = [], hold = []; for (const r of rows.filter(r => r.length)) { const g = []; let c = 0; const put = () => { while (hold[c] && hold[c].n > 0) { g[c] = { ...hold[c].x, dup: true }; hold[c].n--; c++; } }; for (const x of r) { put(); const cs = Math.min(30, span(x.a, "colspan")), rs = span(x.a, "rowspan"); for (let j = 0; j < cs; j++) { g[c] = { h: x.h, v: x.v.trim(), a: x.a, cs }; hold[c] = { n: rs - 1, x: g[c] }; c++; } } put(); while (c < hold.length) { if (hold[c] && hold[c].n > 0) { g[c] = { ...hold[c].x, dup: true }; hold[c].n--; } c++; } G.push(g); }
  return { cap, rows: G };
}
const bal = s => (s.match(/\{\{/g) || []).length - (s.match(/\}\}/g) || []).length;

/* Texte lisible d'un bout de page */
const TPL = { "date de sortie de jeu vidéo": a => a.join(" "), sort: a => a[1] || a[0], hs: () => "", dts: a => a.join(" "), nowrap: a => a[0], small: a => a[0], abbr: a => a[0], lang: a => a[1], langue: a => a[1], "n°": a => "n° " + a[0], date: a => a.filter(x => !/=/.test(x)).join(" "), mme: () => "Mme", m: () => "M.", "30e": a => "30e " + (a[0] || ""), "ruby": a => a[0], "ルビ": a => a[0], "読み仮名": a => a[0], "start date": a => a[0], "nihongo": a => a[0] };
const DROP = /^(sfn|efn|cn|citation|refn|r\||r$|note|référence|ref|n\/a|dagger|clear|anchor|main|see also|要出典|仮リンク|color box|legend|flagicon|unreferenced|when)/i;
export function plain(v){
  v = String(v || "").replace(/<!--[\s\S]*?-->/g, "").replace(/<ref[^>]*\/>/gi, "").replace(/<ref[\s\S]*?<\/ref>/gi, "").replace(/<sup[\s\S]*?<\/sup>/gi, "").replace(/<span[^>]*display: ?none[^>]*>[\s\S]*?<\/span>/gi, "").replace(/<br\s*\/?>/gi, "\n").replace(/&nbsp;|&#160;|\u00a0|\u202f/g, " ").replace(/&amp;/g, "&").replace(/&ndash;|&mdash;|[‐‑‒–—−]/g, "-").replace(/&quot;/g, '"');
  for (let k = 0; k < 6 && v.includes("{{"); k++) v = v.replace(/\{\{([^{}]*)\}\}/g, (m, x) => { const p = cut(x, ["||"]).length > 1 ? x.split("|") : x.replace(/\[\[([^\]|]*)\|([^\]]*)\]\]/g, "[[$1\u0001$2]]").split("|").map(s => s.replace(/\u0001/g, "|")), n = p[0].trim().toLowerCase(), a = p.slice(1).map(s => s.trim()); if (DROP.test(n)) return ""; return TPL[n] ? TPL[n](a) || "" : a.filter(s => !/^[\w ]+=/.test(s))[0] || ""; });
  return v.replace(/\[\[(?:File|Image|Fichier|ファイル):[^\]]*\]\]/gi, "").replace(/\[\[:?(?:[^\]|]*\|)?([^\]]*)\]\]/g, "$1").replace(/\[https?:\S+\s*([^\]]*)\]/g, "$1").replace(/<hr[^>]*>/gi, " / ").replace(/<[^>]+>/g, "").replace(/'{2,}/g, "").replace(/[ \t]+/g, " ").replace(/ *\n */g, "\n").trim();
}
export const one = v => plain(v).split("\n").map(s => s.trim()).filter(Boolean).join(" ").trim();
/* Première page liée dans un texte (« Thor (Marvel Comics) »), sans l'ancre ; anchor : ce qui suit « # » */
export function link(v){ const m = /\[\[([^\]|#]*)(?:#([^\]|]*))?(?:\|([^\]]*))?\]\]/.exec(String(v || "").replace(/\[\[(?:File|Image|Fichier|ファイル):[^\]]*\]\]/gi, "")); return m ? { page: m[1].replace(/_/g, " ").trim(), anchor: (m[2] || "").replace(/_/g, " ").trim(), text: plain(m[3] || m[2] || m[1]) } : null; }
export function year(v){ const l = [...plain(v).matchAll(/(?:^|\D)(19[4-9]\d|20[0-3]\d)(?!\d)/g)].map(m => +m[1]); return l.length ? l[0] : 0; }
/* Titres d'une page : [{ at, level, text }] */
export const heads = t => [...String(t).matchAll(/^(={2,6})\s*(.*?)\s*\1\s*(?:<!--.*-->)?\s*$/gm)].map(m => ({ at: m.index, level: m[1].length, text: one(m[2]) }));
export const path = (H, at) => { const P = []; for (const h of H) { if (h.at > at) break; while (P.length && P[P.length - 1].level >= h.level) P.pop(); P.push(h); } return P.map(h => h.text); };
export const nocom = t => String(t || "").replace(/<!--[\s\S]*?-->/g, "");
