// Base simulée (Firestore + Base Précieux + TMDB) pour les tests de Précieux
window.__FAKEDB = null;
window.__POSTS = [];
window.__PRECIEUX_FAKE__ = () => {
  const now = Date.now();
  const db = window.__FAKEDB = {
    series: { s1: { id: "s1", universe: "films", name: "Terre du Milieu", sub: "", order: 0, items: ["fl1", "fl2"] } },
    elements: {
      fl1: { id: "fl1", universe: "films", kind: "movie", title: "Le Seigneur des anneaux : La Communauté de l'anneau", q: "The Lord of the Rings", year: 2001, tmdbId: 120, poster: "/p120.jpg", infoV: 2, directors: ["Peter Jackson"], cast: [], genres: [], createdAt: now },
      fl2: { id: "fl2", universe: "films", kind: "movie", title: "Le Seigneur des anneaux : Les Deux Tours", q: "The Two Towers", year: 2002, tmdbId: 121, poster: "/p121.jpg", infoV: 2, directors: ["Peter Jackson"], cast: [], genres: [], createdAt: now },
      fdu: { id: "fdu", universe: "films", kind: "movie", title: "Dune", q: "Dune", year: 2021, tmdbId: 438631, poster: "/dune.jpg", infoV: 2, directors: ["Denis Villeneuve"], cast: [], genres: [], createdAt: now }
    },
    editions: {
      e_fdu_bd: { id: "e_fdu_bd", elementId: "fdu", format: "bd", label: "" },
      e_fl1_bd: { id: "e_fl1_bd", elementId: "fl1", format: "bd", label: "" }
    },
    copies: {
      c_fdu_bd: { id: "c_fdu_bd", elementId: "fdu", editionId: "e_fdu_bd", format: "bd", cover: null, addedAt: now },
      c_fl1_bd: { id: "c_fl1_bd", elementId: "fl1", editionId: "e_fl1_bd", format: "bd", cover: null, addedAt: now }
    },
    covers: {},
    meta: { settings: { id: "settings", tmdbKey: "testkey", v13: now, lastBackup: now, lastExport: now }, info: { id: "info", transferredAt: now } },
    backups: {}, backupParts: {}
  };
  const L = [], copy = o => JSON.parse(JSON.stringify(o || {}));
  const emit = c => L.filter(l => l.c === c).forEach(l => setTimeout(() => l.cb(copy(db[c]), false), 0));
  return {
    onAuth: cb => setTimeout(() => cb({ uid: "u1", email: "test@precieux.fr" }), 0),
    signIn: async () => {}, signUp: async () => {}, resetPw: async () => {}, signOut: async () => {},
    idToken: async () => "jeton-test",
    listen: (u, c, cb) => { const l = { c, cb }; L.push(l); setTimeout(() => cb(copy(db[c]), false), 0); return () => L.splice(L.indexOf(l), 1); },
    async write(u, ops){
      // comme Firestore : une liste dans une liste est refusée (invalid-argument)
      const nested = (v, inArr) => Array.isArray(v) ? (inArr || v.some(x => nested(x, true))) : (v && typeof v === "object" ? Object.values(v).some(x => nested(x, false)) : false);
      if (ops.some(o => o.type !== "del" && nested(o.data, false))) { window.__FAKE_REJECTS = (window.__FAKE_REJECTS || 0) + 1; throw Object.assign(new Error("invalid-argument"), { code: "invalid-argument" }); }
      window.__BIG = Math.max(window.__BIG || 0, JSON.stringify(ops).length);
      const t = new Set(); ops.forEach(o => { db[o.col] = db[o.col] || {}; t.add(o.col); if (o.type === "del") delete db[o.col][o.id]; else db[o.col][o.id] = copy(o.data); }); t.forEach(emit); },
    photo: async (u, id) => (db.covers || {})[id] ? copy(db.covers[id]) : null,   // v1.28 : une image à la fois
    /* v1.29 : liens publics. __SHARE_OFF : règles pas encore publiées. */
    share: async (u, id, data, idx) => { if (window.__SHARE_OFF) throw Object.assign(new Error("permission-denied"), { code: "permission-denied" }); const P = window.__SHARES = window.__SHARES || {}; if (data) P[id] = copy(data); else delete P[id]; db.meta.shares = copy(idx); emit("meta"); },
    publicDoc: async id => (window.__SHARES || {})[id] ? copy(window.__SHARES[id]) : null, canShare: async () => !window.__SHARE_OFF,
    serverDocs: async (u, c) => copy(db[c]), serverDoc: async (u, c, id) => (db[c] || {})[id] || null
  };
};
