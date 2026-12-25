/* Lit les encadrés (« infobox ») de Wikipédia : joueurs, durée, âge, auteurs, éditeur, année, genres.
   Fonctions pures, testées par tests/wiki_test.mjs. On ne garde qu'une valeur lue sans ambiguïté : dans le doute, rien. */
export function infobox(txt){
  const m = /\{\{\s*(Infobox[^|}\n]*)/i.exec(txt || ""); if (!m) return null;
  let i = m.index, d = 0, end = -1;
  for (let k = i; k < txt.length; k++) { if (txt.startsWith("{{", k)) { d++; k++; } else if (txt.startsWith("}}", k)) { d--; k++; if (!d) { end = k - 1; break; } } }
  if (end < 0) return null; const body = txt.slice(i + 2, end), P = {}; let cur = "", a = 0, b = 0; const parts = [];
  for (let k = 0; k < body.length; k++) { const t = body.slice(k, k + 2); if (t === "{{") { a++; cur += t; k++; } else if (t === "}}") { a--; cur += t; k++; } else if (t === "[[") { b++; cur += t; k++; } else if (t === "]]") { b--; cur += t; k++; } else if (body[k] === "|" && !a && !b) { parts.push(cur); cur = ""; } else cur += body[k]; }
  parts.push(cur); parts.slice(1).forEach(p => { const e = p.indexOf("="); if (e > 0) P[p.slice(0, e).trim().toLowerCase().replace(/[_\s]+/g, " ")] = p.slice(e + 1).trim(); });
  return { name: parts[0].trim(), P };
}
export function plain(v){
  v = String(v || "").replace(/<!--[\s\S]*?-->/g, "").replace(/<ref[^>]*\/>/gi, "").replace(/<ref[\s\S]*?<\/ref>/gi, "").replace(/<sup[\s\S]*?<\/sup>/gi, "").replace(/<br\s*\/?>/gi, "\n").replace(/&nbsp;|&#160;|\u00a0|\u202f/g, " ").replace(/&ndash;|&mdash;|[‐‑‒–—−]/g, "-");
  for (let k = 0; k < 6 && v.includes("{{"); k++) v = v.replace(/\{\{([^{}]*)\}\}/g, (m, x) => { const p = x.split("|").map(s => s.trim()), n = p[0].toLowerCase(), arg = p.slice(1).filter(s => !/^[a-zé ]+=/i.test(s));
    if (/^(sfn|refn|efn|cn|citation needed|citation|r|note|référence)/.test(n)) return ""; if (/^(plainlist|ubl|unbulleted list|flatlist|hlist|liste|liste simple|liste éléments)/.test(n)) return arg.join("\n"); if (/^(convert|unité|unit)/.test(n)) return arg.slice(0, 2).join(" "); if (/^(start date|date|date de sortie|film date)/.test(n)) return arg.find(s => /^\d{4}$/.test(s)) || arg.join(" "); return arg[0] || ""; });
  return v.replace(/\[\[(?:[^\]|]*\|)?([^\]]*)\]\]/g, "$1").replace(/\[https?:\S+\s*([^\]]*)\]/g, "$1").replace(/<[^>]+>/g, "").replace(/'{2,}/g, "").replace(/^\s*[*#:]+\s*/gm, "").replace(/[ \t]+/g, " ").trim();
}
const NB = { un: 1, une: 1, deux: 2, trois: 3, quatre: 4, cinq: 5, six: 6, sept: 7, huit: 8, dix: 10, douze: 12, one: 1, two: 2, three: 3, four: 4, five: 5, seven: 7, eight: 8, ten: 10, twelve: 12 };
const digits = s => s.toLowerCase().replace(/\p{L}+/gu, w => NB[w] ?? w);
const first = v => plain(v).split("\n").map(s => s.trim()).filter(Boolean)[0] || "";
export function players(v){
  const s = digits(first(v)).replace(/\([^)]*\)/g, " "); let m;
  if (/\d{3}/.test(s) || /équipe|equipe|team|extension|expansion/.test(s)) return null;
  if ((m = /(\d+)\s*(?:à|a|-|to|ou|or|et|and|\/)\s*(\d+)/.exec(s))) { const a = +m[1], b = +m[2]; return a > 0 && a <= b && b < 100 ? (/\d\s*(\+|et \+|et plus|ou plus|or more|and up)/.test(s.slice(m.index + m[0].length - 1)) ? [a, 99] : [a, b]) : null; }
  if ((m = /(\d+)\s*(?:joueurs?|players?)?\s*(\+|et \+|et plus|ou plus|or more|and up|minimum)/.exec(s)) || (m = /(?:à partir de|au moins|at least|minimum)\s*(\d+)/.exec(s))) return +m[1] > 0 && +m[1] < 40 ? [+m[1], 99] : null;
  if ((m = /^\D*(\d+)\s*(joueurs?|players?)?\s*\.?$/.exec(s)) && !/jusqu|up to|max/.test(s)) return +m[1] > 0 && +m[1] < 40 ? [+m[1], +m[1]] : null;
  return null;
}
export function minutes(v){
  let s = digits(first(v)).replace(/\([^)]*\)/g, " ").replace(/,(?=\d)/g, ".").replace(/1\/2|½/g, ".5"); if (/par joueur|per player|\/\s*joueur|par manche|per round|jour|day|semaine|week/.test(s)) return null;
  s = s.replace(/(\d+)\s*(?:h|hr|heures?|hours?)\s*(?:et |and )?(\d{1,2})\s*(?:min\w*|mn|m|')?(?![\d.])/g, (m, a, b) => +a * 60 + +b + " min").replace(/une demi-?heure|1 demi-?heure|half an hour/g, "30 min");
  const T = [...s.matchAll(/(\d+(?:\.\d+)?)\s*(min\w*|mn|'|h\b|hrs?\b|heures?|hours?)?/g)].map(m => ({ n: +m[1], u: !m[2] ? "" : /^h/.test(m[2]) ? "h" : "m" })); if (!T.length || T.length > 3) return null;
  for (let k = T.length - 2; k >= 0; k--) if (!T[k].u) T[k].u = T[k + 1].u; if (!T.some(t => t.u) && T.some(t => t.n < 10)) return null;
  const l = T.map(t => Math.round(t.n * (t.u === "h" ? 60 : 1))); let a = l[0], b = l.length > 1 ? l[1] : a; if (a > b) return null; if (l.length > 2) return null; return a >= 1 && b <= 1440 && b <= a * 12 ? [a, b] : null;
}
export function ageOf(v){ const s = digits(first(v)); if (/mois|month/.test(s)) return 0; const m = /(\d+)/.exec(s), n = m ? +m[1] : 0; return n >= 2 && n <= 18 ? n : 0; }
export function yearOf(v){ const l = [...plain(v).matchAll(/\b(1[5-9]\d\d|20[0-3]\d)\b/g)].map(m => +m[1]); return l.length ? Math.min(...l) : 0; }
const NAME = /^\p{Lu}[\p{L}'’.-]*(?: (?:\p{Lu}[\p{L}'’.-]*|de|du|von|van|der|den|la|le|di|da)){1,4}$/u;
export function people(v){ return [...new Set(plain(v).replace(/\([^)]*\)/g, "").split(/\n|,|;| & | et | and /).map(s => s.trim()).filter(s => NAME.test(s) && s.length < 40))].slice(0, 3); }
export function publisher(v){ const s = first(v).replace(/\([^)]*\)/g, "").split(/,|;| \/ /)[0].trim(); return s.length > 1 && s.length < 40 && !/\d{3}|inconnu|divers|various|domaine public|public domain/i.test(s) ? s : ""; }
const GEN = [[/coop[ée]r|co-?operati/, "Coopératif"], [/\bcart(e|es)\b|card game|jeu de cartes/, "Cartes"], [/\bd[ée]s\b|\bdice\b/, "Dés"], [/ambiance|party game/, "Ambiance"], [/pour enfants?|jeu enfant|children/, "Enfants"], [/abstrait|abstract/, "Abstrait"], [/tuiles?|tile/, "Tuiles"], [/adresse|dext[ée]rit/, "Adresse"], [/wargame|jeu de guerre/, "Guerre"], [/bluff/, "Bluff"], [/d[ée]duction/, "Déduction"], [/m[ée]moire|memory/, "Mémoire"], [/connaissances?|culture g[ée]n[ée]rale|quiz|trivia/, "Quiz"], [/jeu de lettres|word game|jeu de mots/, "Lettres et mots"], [/ench[èe]res?|auction/, "Enchères"], [/deck-?building|construction de paquet/, "Deck-building"], [/placement d'ouvriers|worker placement/, "Placement d'ouvriers"], [/\bcourses?\b|racing/, "Course"], [/n[ée]gociation|commerce/, "Négociation"], [/jeux? de (gestion|d[ée]veloppement)|gestion de ressources|[ée]conomi/, "Gestion"], [/enqu[êe]te/, "Enquête"], [/lev[ée]es|\bplis\b|trick-taking/, "Cartes"], [/r[ôo]les? cach|identit[ée]s? (secr|cach)|social deduction/, "Rôles cachés"], [/strat[ée]gi/, "Stratégie"]];
export const GENRES = [...new Set(GEN.map(x => x[1]))];
export function genres(v){ const s = plain(v).toLowerCase().replace(/’/g, "'"); return GEN.filter(([r]) => r.test(s)).map(x => x[1]).slice(0, 4); }
/* Un encadré → ce qu'on en garde. Rien si ce n'est pas un encadré de jeu. */
export function facts(txt){
  const b = infobox(txt); if (!b || !/jeu|game/i.test(b.name) || /vid[ée]o|video/i.test(b.name)) return null; const P = b.P, g = (...k) => { for (const x of k) if (P[x] && plain(P[x])) return P[x]; return ""; };
  const all = re => Object.keys(P).filter(k => re.test(k)).sort().map(k => P[k]), num = v => { const m = /^\D*(\d{1,2})(?!\d)/.exec(plain(v)); return m ? m[1] : ""; };
  const lo = num(g("joueurs mini", "joueurs min", "joueur min", "nombre de joueurs min", "min joueurs", "joueurs minimum")), hiv = g("joueurs maxi", "joueurs max", "joueur max", "nombre de joueurs max", "max joueurs", "joueurs maximum"), hi = num(hiv) && /\d\s*(\+|et plus|ou plus)/.test(plain(hiv)) ? "99" : num(hiv);
  return { nb: /^\d+$/.test(lo) && /^\d+$/.test(hi) && +lo > 0 && +lo <= +hi && +hi < 100 ? [+lo, +hi] : players(g("joueurs", "joueur", "nombre de joueurs", "nb joueurs", "nombre joueurs", "players", "num players", "player count")), t: minutes(g("durée", "duree", "durée annoncée", "durée de partie", "durée de jeu", "durée d'une partie", "temps", "temps de jeu", "playing time", "play time", "duration", "time")),
    age: ageOf(g("âge mini", "âge", "age", "âge min", "ages", "age range", "ages range")), y: yearOf(g("date de sortie", "date", "année", "année1", "année0", "sortie", "première édition", "date de 1re édition", "date de première édition", "years", "year", "date released", "publication date", "release date", "released", "date de création")), who: people(all(/^auteurs? ?\d$/).join("\n") || g("auteur", "auteurs", "créateur", "designers", "designer", "designer(s)")), pub: publisher(g("éditeur", "editeur", "éditeurs", "publishers", "publisher", "publisher(s)", "éditeur français")),
    cat: [...new Set([...genres([...all(/^(mécanisme|mécanique|format)s? ?\d*$/), P["genre"], P["genres"], P["type"], P["type de jeu"], P["mechanics"]].filter(Boolean).join(" \n ")), ...(/card game|jeu de cartes|CardGame/i.test(b.name) ? ["Cartes"] : []), ...genres(P["skills"] || P["skill"] || "").filter(c => c === "Coopératif" || c === "Adresse")])].slice(0, 5),
    title: plain(P["nom"] || "").split("\n")[0].replace(/\s*\(.*\)$/, "").trim(), names: all(/^autre ?\d*$|^nom original$/).map(v => plain(v).split("\n")[0].replace(/\s*\(.*?\)/g, "").trim()).filter(s => s.length > 1 && s.length < 60).slice(0, 5), name: b.name, keys: Object.keys(P) };
}
