/* Précieux — reconnaître une carte par son image (v1.19). Écrit pour Précieux, sans bibliothèque.
   Le même code sert au robot (signature de chaque carte du catalogue) et à l'appli (signature de ce que voit la caméra) : ne jamais changer « describe » sans refaire toutes les signatures (SIG).
   img = { data: RGBA, width, height } ; quad = 4 coins [x, y] : haut gauche, haut droit, bas droit, bas gauche. */
export const SIG = 1, W = 48, H = 66;
const KY = [], KC = [], MX = 13, MY = 15, MC = 6;
for (let v = 0; v < MY; v++) for (let u = 0; u < MX; u++) if (u + v > 0 && (u / MX) ** 2 + (v / MY) ** 2 < 1) KY.push([u, v]);
for (let v = 0; v < MC; v++) for (let u = 0; u < MC; u++) if (u + v > 0 && u + v < MC + 1) KC.push([u, v]);
export const DIM = KY.length + 2 * KC.length;
const cosT = (n, m) => { const t = new Float32Array(n * m); for (let k = 0; k < m; k++) for (let i = 0; i < n; i++) t[k * n + i] = Math.cos(Math.PI * (i + .5) * k / n); return t; };
const CX = cosT(W, MX), CY = cosT(H, MY);
/* Carré unité → quadrilatère */
export function homog(q){
  const [[x0, y0], [x1, y1], [x2, y2], [x3, y3]] = q, dx1 = x1 - x2, dx2 = x3 - x2, sx = x0 - x1 + x2 - x3, dy1 = y1 - y2, dy2 = y3 - y2, sy = y0 - y1 + y2 - y3, d = dx1 * dy2 - dx2 * dy1 || 1e-9, g = (sx * dy2 - dx2 * sy) / d, h = (dx1 * sy - sx * dy1) / d;
  return [x1 - x0 + g * x1, x3 - x0 + h * x3, x0, y1 - y0 + g * y1, y3 - y0 + h * y3, y0, g, h];
}
/* Signature d'une carte : formes (luminosité) et couleurs, seulement les grandes lignes ; marge de 2,5 % ignorée (bords, coins ronds) */
const M = .025, N = 3, bY = new Float32Array(W * H), bB = new Float32Array(W * H), bR = new Float32Array(W * H), tmp = new Float32Array(MX * H);
function dct(p, K, out, o, gain){
  const mx = p === bY ? MX : MC; for (let y = 0; y < H; y++) for (let u = 0; u < mx; u++) { let s = 0; const a = u * W, b = y * W; for (let x = 0; x < W; x++) s += p[b + x] * CX[a + x]; tmp[y * MX + u] = s; }
  for (let i = 0; i < K.length; i++) { const [u, v] = K[i]; let s = 0; const a = v * H; for (let y = 0; y < H; y++) s += tmp[y * MX + u] * CY[a + y]; out[o + i] = s * gain; }
}
export function describe(img, quad){
  const h = homog(quad), { data: D, width: w, height: ht } = img, out = new Float32Array(DIM); let mean = 0;
  for (let y = 0, i = 0; y < H; y++) for (let x = 0; x < W; x++, i++) { let r = 0, g = 0, b = 0;
    for (let a = 0; a < N; a++) for (let c = 0; c < N; c++) { const u = M + (1 - 2 * M) * (x + (c + .5) / N) / W, v = M + (1 - 2 * M) * (y + (a + .5) / N) / H, z = h[6] * u + h[7] * v + 1; let X = (h[0] * u + h[1] * v + h[2]) / z | 0, Y = (h[3] * u + h[4] * v + h[5]) / z | 0; X = X < 0 ? 0 : X >= w ? w - 1 : X; Y = Y < 0 ? 0 : Y >= ht ? ht - 1 : Y; const j = (Y * w + X) * 4; r += D[j]; g += D[j + 1]; b += D[j + 2]; }
    const l = .299 * r + .587 * g + .114 * b; bY[i] = Math.sqrt(l); const s = l + 60 * N * N; bB[i] = (b - l) / s; bR[i] = (r - l) / s; mean += bY[i]; }
  mean /= W * H; let v = 0; for (let i = 0; i < W * H; i++) { bY[i] -= mean; v += bY[i] * bY[i]; } const k = 1 / (Math.sqrt(v / (W * H)) + 1);
  dct(bY, KY, out, 0, k / Math.sqrt(W * H)); dct(bB, KC, out, KY.length, 3 / Math.sqrt(W * H)); dct(bR, KC, out, KY.length + KC.length, 3 / Math.sqrt(W * H));
  return out;
}
/* Bords de la carte autour du cadre. g = niveaux de gris (w × h), box = cadre attendu [x, y, largeur, hauteur]. Renvoie plusieurs quadrilatères plausibles. */
export function findQuads(g, w, h, box, max = 14, ar = 63 / 88){   // ar : largeur / hauteur attendue (carte, ou paquet scellé)
  const [bx, by, bw, bh] = box, R = Math.round(bw * .17), P = 44, sides = [];
  const at = (x, y) => g[(y < 0 ? 0 : y >= h ? h - 1 : y) * w + (x < 0 ? 0 : x >= w ? w - 1 : x)];
  for (let s = 0; s < 4; s++) {   // 0 haut, 1 droite, 2 bas, 3 gauche
    const hor = s % 2 === 0, base = s === 0 ? by : s === 1 ? bx + bw : s === 2 ? by + bh : bx, a0 = hor ? bx : by, len = hor ? bw : bh, G = new Float32Array(P * (2 * R + 1));
    for (let i = 0; i < P; i++) { const t = Math.round(a0 + len * (.06 + .88 * i / (P - 1))); let m = 0; for (let o = -R; o <= R; o++) { const c = Math.round(base + o); let d = 0; for (let k = -1; k <= 1; k++) d += hor ? at(t + k, c + 2) - at(t + k, c - 2) : at(c + 2, t + k) - at(c - 2, t + k); d = Math.abs(d); d = d > 90 ? 90 : d; G[i * (2 * R + 1) + o + R] = d; m += d; } }
    const L = [], S = Math.round(bw * .07); for (let a = -R; a <= R; a++) for (let b = Math.max(-R, a - S * 2); b <= Math.min(R, a + S * 2); b++) { let sc = 0; for (let i = 0; i < P; i++) sc += G[i * (2 * R + 1) + Math.round(a + (b - a) * i / (P - 1)) + R]; L.push([sc, a, b]); }
    L.sort((x, y) => y[0] - x[0]); const top = []; for (const l of L) { if (top.length === 3 || l[0] < L[0][0] * .45) break; if (!top.some(t => Math.abs(t[1] - l[1]) + Math.abs(t[2] - l[2]) < bw * .035)) top.push(l); }
    sides.push(top.map(([sc, a, b]) => { const e = o => base + o, k = .06, d = (b - a) / .88, A = a - k * d, B = b + k * d; return { sc: sc / P, l: hor ? [a0, e(A), a0 + len, e(B)] : [e(A), a0, e(B), a0 + len] }; }));
  }
  const X = (p, q) => { const [a, b, c, d] = p, [e, f, i, j] = q, D = (a - c) * (f - j) - (b - d) * (e - i) || 1e-9, u = a * d - b * c, v = e * j - f * i; return [(u * (e - i) - (a - c) * v) / D, (u * (f - j) - (b - d) * v) / D]; }, dst = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1]), out = [];
  for (const t of sides[0]) for (const r of sides[1]) for (const b of sides[2]) for (const l of sides[3]) {
    const q = [X(t.l, l.l), X(t.l, r.l), X(b.l, r.l), X(b.l, l.l)], wa = (dst(q[0], q[1]) + dst(q[3], q[2])) / 2, ha = (dst(q[0], q[3]) + dst(q[1], q[2])) / 2, ra = wa / ha / ar;
    if (ra < (ar < .65 ? .8 : .86) || ra > (ar < .65 ? 1.22 : 1.16)) continue; out.push({ q, sc: t.sc + r.sc + b.sc + l.sc - 40 * Math.abs(Math.log(ra)) * 4 });
  }
  return out.sort((a, b) => b.sc - a.sc).slice(0, max);
}
export const gray = img => { const { data: D, width: w, height: h } = img, g = new Float32Array(w * h); for (let i = 0, j = 0; i < w * h; i++, j += 4) g[i] = .299 * D[j] + .587 * D[j + 1] + .114 * D[j + 2]; return g; };
