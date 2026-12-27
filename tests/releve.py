"""Relève tous les boutons, filtres, tris et champs proposés, écran par écran, pour les neuf collections.
Sert à prouver que la 2.0 propose tout ce que proposait la 1.29 : fonctions-1.29.json a été relevé une fois sur la 1.29 (commit e330be7) avec ce même parcours."""
U9 = ["films", "games", "boards", "music", "lego", "figs", "objects", "books", "cards"]; de = lambda e: e.get("universe", "films")
JS = """s => { const r = {}; document.querySelectorAll(s + ' [data-act]').forEach(e => { const k = e.dataset.act; (r[k] = r[k] || new Set()).add(['setFilter','setSort','setGsort','view','fmtFilter','boxFilter','plcFilter','setSort'].includes(k) ? e.dataset.v : ''); }); document.querySelectorAll(s + ' input[id],' + s + ' textarea[id],' + s + ' select[id],' + s + ' [data-edf]').forEach(e => { r['#' + (e.id || 'edf:' + e.dataset.edf)] = new Set(['']); }); if (document.querySelector(s + ' .stars')) r['.stars'] = new Set(['']); return Object.fromEntries(Object.entries(r).map(([k, v]) => [k, [...v]])); }"""
def add(R, k, o):
    x = R.setdefault(k, {})
    for a, v in o.items(): x[a] = sorted(set(x.get(a, [])) | set(v))
def releve(pg, db):
    R = {}
    def do(a, v="", id=None, w=220): pg.evaluate("([a,v,i])=>{const b=document.createElement('button');b.dataset.act=a;b.dataset.v=v;b.dataset.id=i===null?v:i;document.body.append(b);b.click();b.remove()}", [a, v, id]); pg.wait_for_timeout(w)
    fin = lambda: (pg.evaluate("document.querySelector('#backdrop').click()"), pg.wait_for_timeout(120))
    see = lambda k, s="#sheet": add(R, k, pg.evaluate(JS, s))
    for u in U9:
        do("goCol", u, w=500); see("coll " + u, "#app"); vs = set()
        do("openSort"); see("coll " + u); vs |= set((R["coll " + u].get("view") or [])); fin()
        for v in sorted(x for x in vs if x):
            do("view", v, w=350); see(f"vue {u}/{v}", "#app"); do("openSort"); see(f"vue {u}/{v}"); fin()
        do("view", "shelf")
    boxes = {i for i, x in db["editions"].items() if len(x.get("items") or []) > 1}; own = {}
    for c in db["copies"].values(): own.setdefault(c["elementId"], c)
    for u in U9[:-1]:
        E = [e for e in db["elements"].values() if de(e) == u]; O = [e for e in E if e["id"] in own][:4]; W = [e for e in E if e["id"] not in own and e.get("wish")][:2]
        O += [e for e in E if e["id"] in own and (own[e["id"]]["editionId"] in boxes or e.get("kind") == "tv" or own[e["id"]].get("lent"))][:3]
        for e in O:
            c = own[e["id"]]; do("openCopy", "", c["id"], 350); see("fiche " + u); do("editCopy", "", c["id"], 350); see("fiche " + u); fin()
        for e in W: do("openEl", "", e["id"], 350); see("envie " + u); do("wishOpen", e["id"]); see("envie " + u); fin()
    for s in db["series"].values():
        if de(s) == "cards" and s.get("cards"):
            do("goCol", "cards"); do("deckOpen", "", s["id"], 700); see("classeur", "#app"); do("deckMore"); see("classeur"); fin()
            for i in list(s["cards"])[:3]: do("cardOpen", i, s["id"], 350); see("carte"); do("cardMore", w=350); see("carte"); fin()
        elif de(s) in ("films", "games", "books") and s.get("items"): do("goCol", de(s)); do("openGroup", "", s["id"]); pg.evaluate("i=>{const b=document.createElement('button');b.dataset.act='openGroup';b.dataset.by='collection';b.dataset.id=i;document.body.append(b);b.click();b.remove()}", s["id"]); pg.wait_for_timeout(350); see("saga " + de(s)); do("openSaga", "", s["id"], 350); see("saga " + de(s)); fin()
    for v in ("wish", "profile", "stats", "favs", "lists", "goals", "trophies", "share", "settings", "search"): do("hubGo", v, w=450); see("page " + v, "#app"); fin()
    do("editProfile"); see("page profile"); fin(); do("goCol", "films"); do("openAdd", w=500); see("ajouter"); do("scanAdd", w=400); see("ajouter"); do("manualAdd", w=500); see("ajouter"); see("ajouter", "#app")
    return R
