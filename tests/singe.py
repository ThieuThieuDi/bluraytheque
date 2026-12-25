"""Test « singe » : touche l'appli au hasard et cherche les bugs tout seul.
   python3 tests/singe.py <graine> <touches> <largeur> <hauteur>"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SEED, N, LW, LH = (list(map(int, sys.argv[1:])) + [1, 600, 390, 844][len(sys.argv) - 1:])
os.environ["PORT"] = str(8800 + SEED)
from commun import *
import test_data_111 as TD
from bnf_sim import bnf, cov, olib
import musique_commun as MC, lego_commun as LC
LIVRES = json.load(open(ROOT + "/tests/livres.json"))   # quelques mangas, BD, comics et romans (étape 4)
STEP = """async ([seed, n]) => {
  let r = seed * 7919 + 13; const R = k => { r = (r * 1103515245 + 12345) % 2147483648; return Math.floor(r / 2147483648 * k); };
  const bugs = {}, log = window.__log = window.__log || [], bad = /undefined|\\bNaN\\b|\\[object|\\bnull\\b|Infinity(?! War| Gauntlet| Saga| Stone)|\\bfunction\\b/;
  const note = (k) => { if (!bugs[k]) bugs[k] = log.slice(-6).join(" > "); };
  if (!window.__h) { window.__h = 1; window.__er = []; addEventListener("unhandledrejection", e => window.__er.push("promesse : " + (e.reason && e.reason.message || e.reason))); addEventListener("error", e => window.__er.push("erreur : " + e.message)); }
  const vis = e => { const b = e.getBoundingClientRect(); return b.width > 2 && b.height > 2 && getComputedStyle(e).visibility !== "hidden"; };
  const skip = new Set([...(window.__stay ? ["setUni", "uniSheet", "tab", "cards", "cGame"] : []), "signOut", "import", "export", "photoCover", "mePhoto", "scanPhoto", "shareCopy", "wishShare"]);
  for (let i = 0; i < n; i++) {
    const viewer = document.querySelector("#viewer.on"), sh = document.querySelector("#sheet.on"), root = viewer || sh || document.body;
    let els = [...root.querySelectorAll("[data-act],.stars,input:not([type=file]),textarea,select")].filter(e => vis(e) && !skip.has(e.dataset.act) && (sh || viewer || !e.closest("#sheet,#viewer")));
    if (sh && (!els.length || R(9) === 0)) { log.push("fermer"); document.querySelector("#backdrop").click(); }
    else if (els.length) {
      const C = window.__cnt = window.__cnt || {}, key = x => x.dataset.act || x.id || x.className || x.tagName; const G = {}; for (const x of els) (G[key(x)] = G[key(x)] || []).push(x); els = Object.values(G).map(l => l[R(l.length)]);   /* v1.25 : un bouton de chaque sorte, sinon trente minifigurines cachent les autres */ els = [els[R(els.length)], els[R(els.length)], els[R(els.length)], els[R(els.length)]].sort((x, y) => (C[key(x)] || 0) - (C[key(y)] || 0)); const e = els[0]; C[key(e)] = (C[key(e)] || 0) + 1; const a = e.dataset.act || e.id || e.className || e.tagName;
      log.push(a + (e.dataset.v ? ":" + e.dataset.v : "") + (e.dataset.id ? "#" + e.dataset.id : ""));
      if (/INPUT|TEXTAREA/.test(e.tagName) && !/checkbox|radio|range|date/.test(e.type)) { e.focus(); e.value = ["iron", "one piece", "asterix", "catan", "3558380021858", "9782344068922", "", "a", "<b>x</b>", "Zelda", "12", "0045496420055", "é'\\"&", "x".repeat(90), "pink floyd", "discovery", window.__MEAN[0], window.__MEAN[1], window.__MEAN[2], ...window.__LEAN][R(19 + window.__LEAN.length)]; e.dispatchEvent(new Event("input", { bubbles: true })); e.dispatchEvent(new Event("change", { bubbles: true })); }
      else if (e.classList.contains("stars")) { const b = e.getBoundingClientRect(), o = { bubbles: true, clientX: b.x + R(b.width), clientY: b.y + 5, pointerId: 1, isPrimary: true, button: 0 }; e.dispatchEvent(new PointerEvent("pointerdown", o)); o.clientX = b.x + R(b.width * 1.3) - 20; e.dispatchEvent(new PointerEvent("pointermove", o)); e.dispatchEvent(new PointerEvent("pointerup", o)); }
      else if (e.tagName === "SELECT") { e.selectedIndex = R(e.options.length); e.dispatchEvent(new Event("change", { bubbles: true })); }
      else if (R(12) === 0 && e.dataset.id) { const b = e.getBoundingClientRect(), o = { bubbles: true, clientX: b.x + 5, clientY: b.y + 5, pointerId: 1, isPrimary: true, button: 0 }; e.dispatchEvent(new PointerEvent("pointerdown", o)); await new Promise(z => setTimeout(z, 450)); e.dispatchEvent(new PointerEvent("pointerup", o)); log.push("(appui long)"); }
      else e.click();
    }
    await new Promise(z => setTimeout(z, R(6) === 0 ? 350 : 60));
    for (const s of ["#app", "#sheet", "#toast", "#viewer"]) { const q = document.querySelector(s); if (!q) continue; const m = (q.textContent || "").match(bad); if (m) note(`texte « ${m[0]} » dans ${s} : …${q.textContent.slice(Math.max(0, m.index - 40), m.index + 30).replace(/\\s+/g, " ")}`); }
    if (document.documentElement.scrollWidth > innerWidth + 1) note("la page déborde en largeur : " + [...document.querySelectorAll("#app *")].filter(e => e.getBoundingClientRect().right > innerWidth + 1 && !e.closest(".chips,.row,.counters,.troph")).slice(0, 2).map(e => e.className || e.tagName).join(","));
    const s2 = document.querySelector("#sheet.on"); if (s2) {
      if (s2.scrollWidth > s2.clientWidth + 1) { const w = s2.getBoundingClientRect().right; note("la fiche déborde : " + (s2.querySelector("h3,h2") || {}).textContent + " / " + [...s2.querySelectorAll("*")].filter(e => e.getBoundingClientRect().right > w + 1).slice(0, 3).map(e => e.className || e.tagName).join(",")); }
      if (!s2.textContent.trim()) note("fiche vide"); }
    for (const x of (s2 || document.querySelector("#app")).querySelectorAll("button,h1,h2,h3")) if (x.children.length === 0 && x.scrollWidth > x.clientWidth + 2 && getComputedStyle(x).textOverflow !== "ellipsis" && vis(x)) note("texte coupé : " + (x.className || x.tagName) + " « " + x.textContent.slice(0, 30) + " »");
    while (window.__er.length) note(window.__er.shift());
  }
  const d = window.__FAKEDB; for (const c of Object.values(d.copies)) { if (!c.box && c.elementId && !d.elements[c.elementId]) note("objet orphelin " + c.id); } for (const s of Object.values(d.series)) { for (const i of s.items || []) if (!d.elements[i]) note("saga " + s.name + " : titre absent"); if (new Set(s.items).size !== (s.items || []).length) note("saga " + s.name + " : doublon"); }
  for (const [id, e] of Object.entries(d.elements)) if (e.rating != null && (e.rating * 2 % 1 || e.rating < 0 || e.rating > 5)) note("note bizarre " + e.rating);
  // v1.25 : sets LEGO toujours cohérents
  for (const [id, e] of Object.entries(d.elements)) if (e.universe === "lego") { if (e.num && id !== "l_" + e.num.replace(/[^a-z0-9-]/g, "_")) note("set sous le mauvais numéro " + id); if (!e.title) note("set sans nom " + id); if (!isFinite(e.parts || 0) || (e.parts || 0) < 0) note("pièces bizarres " + e.parts); if (e.figs && (!Array.isArray(e.figs) || e.figs.some(f => !f.i || !f.n || f.q < 1))) note("minifigurine abîmée " + id);
    if (!e.wish && !e.done && !e.rating && !e.note && !Object.values(d.copies).some(c => c.elementId === id || ((d.editions[c.editionId] || {}).items || []).includes(id))) note("set oublié là : ni possédé, ni souhaité " + id); }
  for (const c of Object.values(d.copies)) { const e = d.elements[c.elementId]; if (e && e.universe === "lego") { const x = d.editions[c.editionId]; if (c.format !== "lego" || !x) note("exemplaire LEGO abîmé " + c.id); if (!["", undefined, "sealed", "doing", "built", "apart"].includes(c.st)) note("état inconnu " + c.st); if (c.coverRef && /tmdb/.test((d.covers[c.coverRef] || {}).src || "")) note("photo de set recopiée " + c.id);
    for (const [i, n] of Object.entries(c.fm || {})) { const f = (e.figs || []).find(f => String(f.i) === i); if (!f || n < 1 || n > f.q) note("minifigurine manquante impossible " + c.id); } if (x && x.items && (x.items[0] !== c.elementId || x.items.some(i => !d.elements[i]))) note("coffret LEGO abîmé " + c.id); } }
  for (const s of Object.values(d.series)) if (s.universe === "lego" && ((s.items || []).length || s.id !== "lt_" + s.tid)) note("thème abîmé " + s.id);
  // v1.24 : musique toujours cohérente
  const RG = new Set(); for (const e of Object.values(d.elements)) if (e.universe === "music") { if (!Array.isArray(e.artists) || !e.artists.length || !e.title) note("album sans artiste ni titre " + e.id); if (e.rg) { if (RG.has(e.rg)) note("album en double " + e.title); RG.add(e.rg); } if (!e.wish && !Object.values(d.copies).some(c => c.elementId === e.id) && !Object.values(d.editions).some(x => (x.items || []).includes(e.id)) && !e.done && e.rating == null) note("album fantôme " + e.title); }
  for (const c of Object.values(d.copies)) { const e = d.elements[c.elementId]; if (e && e.universe === "music") { if (!["cd", "lp", "k7", "mx"].includes(c.format)) note("support inconnu " + c.format); const x = d.editions[c.editionId]; if (!x) note("disque sans édition " + e.title); else if (x.format !== c.format) note("support différent entre disque et édition " + e.title); } }
  for (const s of Object.values(d.series)) if (s.universe === "music" && ((s.items || []).length || !Array.isArray(s.disc))) note("artiste abîmé " + s.name);
  // v1.23.1 : parties toujours cohérentes
  for (const e of Object.values(d.elements)) if (e.universe === "boards") { const P = e.plays || []; if (new Set(P.map(p => p.id)).size !== P.length) note("partie en double " + e.title); if (e.parent && !d.elements[e.parent]) note("extension d'un jeu disparu " + e.title);
    for (const p of P) { if ((p.win || []).some(w => !p.who.includes(w))) note("gagnant qui n'a pas joué " + e.title); if ((p.sc || []).some(x => !p.who.includes(x.n) || !isFinite(x.s))) note("score sans joueur " + e.title); if (!(p.at > 0) || p.at > Date.now() + 6e4) note("date de partie impossible " + p.at); if (p.co && (p.win || []).length) note("gagné ensemble et un gagnant " + e.title); if (p.min > 1440) note("durée impossible " + p.min); } }
  return [bugs, log.splice(0).map(x => x.split(/[:#]/)[0])]; }"""
import os as _o, re
import zipfile as _z
_Z = _z.ZipFile(_o.path.dirname(_o.path.abspath(__file__)) + "/catalogue18.zip"); _N = set(_Z.namelist())
def cata(r):   # v1.18 ; v1.23 : jeux de société
    if re.search(r"bluraytheque[@/]lego/", r.request.url): return LC.lcat(r)
    if "jeux/jeux.json" in r.request.url: return r.fulfill(status=200, content_type="application/json", body=open(ROOT + "/tests/jeux.json").read(), headers={"access-control-allow-origin": "*"})
    return cata2(r)
def cata2(r):   # v1.18 : extrait du vrai catalogue
    k = re.sub(r"^.*?(catalogue|[0-9a-f]{40})/", "", r.request.url).split("?")[0]; C = {"access-control-allow-origin": "*"}
    r.fulfill(status=200, content_type="application/json", body=_Z.read(k), headers=C) if k in _N else r.fulfill(status=404, body="", headers=C)
DECKS = {"k_onepiece_OP-10": {"id": "k_onepiece_OP-10", "universe": "cards", "name": "Sang Royal", "game": "onepiece", "gname": "One Piece", "set": "OP-10", "code": "OP-10", "items": [], "order": 89, "total": 152, "cards": {"OP10-003": {"n": "OP10-003", "t": "Sugar", "i": "OP10-003", "o": 5, "v": "Holo"}, "zx1": {"n": "", "t": "Un booster au nom interminablement long pour voir", "i": "", "z": 1, "o": 6}, "zx2": {"n": "", "t": "", "i": "", "z": 2, "w": 1}}},
    "k_pokemon_base1": {"id": "k_pokemon_base1", "universe": "cards", "name": "Set de Base", "game": "pokemon", "gname": "Pokémon", "set": "base1", "code": "BS", "items": [], "order": 90, "total": 102, "t": ["https://assets.tcgdex.net/{}/low.webp", "https://assets.tcgdex.net/{}/high.webp"], "cards": {str(i): {"n": str(i), "t": f"Carte {i}", "i": f"fr/base/base1/{i}", **({"o": 1700000000000 + i} if i % 5 else {"w": 1})} for i in range(1, 40)}},
    "k_libre_x": {"id": "k_libre_x", "universe": "cards", "free": True, "name": "Une série au nom vraiment très très long pour voir si ça tient", "game": "libre-dragon-ball", "gname": "Dragon Ball", "set": "", "items": [], "order": 91, "from": 485, "to": 520, "total": 36, "cards": {"n485": {"n": "485", "o": 1700000000000, "r": 3.5}}}}
from jeux_commun import jeu, DAY, NOW
def ludo(D):
    for i in range(14): jeu(D, f"j{i}", ["Catan", "Un jeu au nom vraiment beaucoup trop long pour tenir sur une boîte, avec Anticonstitutionnellement", "Uno", "7 Wonders Duel", "Mon jeu"][i % 5] + (f" {i}" if i > 4 else ""), i % 4, i % 4 + i % 5 if i % 4 else 0, i % 5 * 30, owned=i % 6 != 5, wish=i % 6 == 5, ext=i % 7 == 6, parent="j0" if i % 7 == 6 else "", bggId=13 if i == 0 else None, rating=i % 11 / 2, directors=["Klaus Teuber"], bcats=["Negotiation", "Stratégie"], pub="Asmodee", incomplete=i == 2, lack="un pion", plays=[{"id": f"z{i}{k}", "at": int(NOW - (k * 50 + i) * DAY), "who": ["Moi", "Léo", "Marie-Antoinette-Joséphine"][:k + 1], "win": ["Moi"][:k], "min": k * 30, "x": [], "note": "x" * k * 20} for k in range(i % 5)])
    P = D["elements"]["j3"]["plays"]; P[0].update({"who": ["Moi", "Léo"], "win": ["Léo"], "sc": [{"n": "Moi", "s": -3}, {"n": "Léo", "s": 12.5}], "wa": True}); P[1].update({"win": [], "co": -1}); P[2].update({"live": NOW - 4000000, "min": 0, "win": []}); D["copies"]["cj4"]["lent"] = {"to": "Marie-Antoinette-Joséphine de la Tour", "at": NOW - 9e8}; D["elements"]["j3"]["est"] = ["t", "age"]
    return D
def zik(D):
    K = list(MC.G)
    for i, k in enumerate(["dsotm", "ram", "home", "lc", "civ", "nm", "comp", "ohby", "debut", "mlah", "wtt", "zim1", "jul1", "thriller", "jeru"]):
        if k in K: MC.disque(D, f"z{i}", k, ["cd", "lp", "k7", "mx"][i % 4], owned=i % 6 != 5, wish=i % 6 == 5, rating=i % 11 / 2, done=i % 3 == 0, **({"wf": "lp"} if i % 6 == 5 else {}))
    MC.disque(D, "zlong", "disc", "lp"); D["elements"]["zlong"].update({"title": "Un album au nom vraiment beaucoup trop long pour tenir sous une pochette, Anticonstitutionnellement", "rg": "", "artist": "Un groupe au nom interminable et ses invités très nombreux", "artists": [{"i": "", "n": "Un groupe au nom interminable et ses invités très nombreux"}]})
    D["copies"]["cz0"]["lent"] = {"to": "Marie-Antoinette-Joséphine de la Tour", "at": NOW - 9e8}; return D
def lego(D):
    for i, (n, st) in enumerate([("75257", "built"), ("10497", "sealed"), ("21325", ""), ("42049", "apart"), ("71772", "doing"), ("21019", "built"), ("76419", "sealed"), ("6080", "apart"), ("375-2", "built"), ("71025-2", ""), ("71025-3", ""), ("75192", "sealed"), ("10179", ""), ("66683", "sealed"), ("76090", "sealed")]): LC.lset(D, n, st=st, n=2 if n == "10497" else 1, rating=i % 11 / 2, figs=i % 4 != 2)
    [LC.lset(D, n, owned=False, wish=False) for n in LC.LS["66683"][7]]; D["editions"]["el_66683"]["items"] = ["l_66683"] + ["l_" + n for n in LC.LS["66683"][7]]; [LC.lset(D, n, owned=False, note="sans boîte" if n == "76435" else "") for n in ("76435", "10188", "7140")]
    D["elements"]["l_42049"].update(title="Un set au nom vraiment beaucoup trop long pour tenir quelque part, Anticonstitutionnellement", man=["title"], im=0); D["elements"]["l_x9"] = {"id": "l_x9", "universe": "lego", "kind": "set", "num": "x9", "title": "Fait maison", "year": None, "thid": 0, "theme": "", "sub": "", "parts": 0, "nf": 0, "im": 0, "inc": [], "q": "", "poster": None, "directors": [], "wish": True, "note": "", "createdAt": NOW, "man": ["title"]}
    D["copies"]["cl_6080"].update(incomplete=True, lack="2 drapeaux", miss=["boite"], fm={str(D["elements"]["l_6080"]["figs"][0]["i"]): 1}); return D
with sync_playwright() as p:
    br = p.chromium.launch(); allb = {}; seen = {}; done = 0; k = 0
    while done < N:
        D = lego(zik(ludo(TD.data()))); D["series"].update(__import__("json").loads(__import__("json").dumps(DECKS))); IMG = "data:image/png;base64," + __import__("base64").b64encode(PNG).decode(); [D.setdefault("covers", {}).update({"me_" + q: {"id": "me_" + q, "d": IMG, "src": "profil"}}) for q in ("avatar", "banner")]; [D[c].update(LIVRES[c]) for c in LIVRES]; D.setdefault("meta", {"info": {"id": "info", "transferredAt": 1}}).setdefault("settings", {"id": "settings", "tmdbKey": "k", "v13": 1, "lastBackup": 9e12, "lastExport": 9e12}).update({"v110": 1, "v113": 1, **({"uni": os.environ["UNI"]} if os.environ.get("UNI") else {"uni": "music"} if k % 12 < 4 else {"uni": "books"} if k % 12 < 8 else {})})
        page = session(br, D, LW, LH); page.evaluate("window.__stay = %s" % ("1" if os.environ.get("UNI") else "0")); LC.lprep(page); page.evaluate("window.__LEAN = %s" % json.dumps(["75257", "faucon millenium", "10497 21325 99999", LC.E10497, LC.E_US, LC.E_OLD, LC.E_AMBI, LC.E_UNK, LC.E_NONUM])); page.evaluate("window.__MEAN = %s" % json.dumps([MC.E["nm"], MC.E["ram_lp"], MC.E["dual"]])); page.route("https://catalogue.bnf.fr/**", bnf); page.route("https://openapi.bnf.fr/**", cov); page.route("https://covers.openlibrary.org/**", olib); page.route("https://cdn.jsdelivr.net/**", cata); page.route("https://raw.githubusercontent.com/**", cata); [page.route(f"https://{h}/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG)) for h in ("assets.tcgdex.net", "cards.scryfall.io", "api.lorcana.ravensburger.com")]; page.wait_for_timeout(6000); n = min(200, N - done)
        for j in range(4):
            try: b, lg = page.evaluate(STEP, [SEED * 100 + k, n // 4]); [seen.__setitem__(x, seen.get(x, 0) + 1) for x in lg]
            except Exception as e: b = {"plantage " + str(e)[:200]: ""}
            k += 1; [allb.setdefault(x, y) for x, y in b.items()]
        for e in page.errs: allb.setdefault("erreur JS " + e[:200], "")
        if page.evaluate("window.__FAKE_REJECTS || 0"): allb.setdefault("écriture refusée", "")
        done += n; page.context.close()
    br.close()
print(f"graine {SEED} · {done} touches · {LW}x{LH} · {len(allb)} anomalie(s)"); [print(" ✗", a[:260], "\n      ", b[:300]) for a, b in allb.items()]
print("  boutons différents touchés :", len(seen), sorted(seen))
