"""Précieux 1.28 — les neuf collections au même niveau : recherche, « Annuler », endroit, prêt, incomplets, mauvais titre corrigé, donnée abîmée, premier contact.
Collection de la démo (neuf univers), base et réseau simulés. Parties lançables une par une avec N=3. Données et photos avec le vrai SDK : test_vrai.py."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.setdefault("PORT", "8828")
from commun import *
import commun, time
N_ = os.environ.get("N"); fais = lambda n: not N_ or N_ == str(n); T = int(time.time() * 1000); DJ = json.load(open(ROOT + "/demo.json"))
MOI = {k: T for k in "v13 v18 v19 v110 v113 v116 v118 v123 v1231 v124 v125 v126 v127 v128 v129".split()}
def base(u="films", **k):
    d = {c: cp(as_d(DJ[c])) for c in ("series", "elements", "editions", "copies", "covers")}; d["meta"] = {"settings": {"id": "settings", "tmdbKey": "k", "lastBackup": T, "lastExport": T, "uni": u, **MOI, **k}, "info": {"id": "info", "transferredAt": T}}; d["backups"] = {}; d["backupParts"] = {}; return d
U = ["films", "games", "books", "boards", "music", "lego", "figs", "objects"]; de = lambda e: e.get("universe", "films")
with sync_playwright() as p:
    br = p.chromium.launch()
    def go(o, w=1800, avant=None): pg = session(br, o, avant=avant); pg.dial = []; pg.on("dialog", lambda d: pg.dial.append(d.message)); pg.wait_for_timeout(w); return pg
    db = lambda pg, c=None: pg.evaluate("c=>JSON.parse(JSON.stringify(c?window.__FAKEDB[c]:window.__FAKEDB))", c)
    def act(pg, a, x="", w=350): pg.locator(f'#sheet [data-act="{a}"]{x}').first.click(timeout=8000); pg.wait_for_timeout(w)
    def ferme(pg): pg.evaluate("document.querySelector('#backdrop').click()"); pg.wait_for_timeout(250)
    def uni(pg, u): pg.click("[data-act=uniSheet]"); pg.wait_for_timeout(250); act(pg, "setUni", f'[data-v="{u}"]', 450)
    txt = lambda pg, s="#sheet": pg.inner_text(s)
    def ouvre(pg, cid, more=True):
        if not pg.query_selector(f'#app [data-act=openCopy][data-id="{cid}"]'): pg.evaluate("id=>{const b=document.createElement('button');b.dataset.act='openCopy';b.dataset.id=id;b.id='zz';document.body.append(b);b.click();b.remove()}", cid)
        else: pg.locator(f'#app [data-act=openCopy][data-id="{cid}"]').first.click()
        pg.wait_for_timeout(350); more and pg.query_selector('#sheet [data-act=editCopy]') and act(pg, "editCopy")
    propre = lambda pg, m: ok(not pg.errs and not pg.evaluate("window.__FAKE_REJECTS||0"), f"{m} : aucune erreur {pg.errs[:2]}")
    sag = lambda d: {i: s for i, s in d["series"].items() if not i.startswith("ar_")}   # les fiches d'artistes se remplissent seules en arrière-plan pendant le test
    def premier(o, u): E = o["elements"]; return next(c for c in o["copies"].values() if de(E[c["elementId"]]) == u and not o["editions"][c["editionId"]].get("items"))

    if fais(1):
        print("1. Chercher dans mes collections, comme on tape vraiment"); pg = go(base())
        for u, L in {"films": ["spiderman", "captain america civil war", "civil war captain", "avengers endgam", "dune villeneuve"], "games": ["god war", "assassins creed mirage", "gta iv" if 0 else "grand theft auto 4", "ps5 god", "pokemon pikachu", "rockstar redemption"], "books": ["asterix 1", "goscinny asterix", "cycle dune"], "boards": ["aventuriers rail", "loup garou", "sky jo"], "music": ["daft punk discovery", "thriler"], "lego": ["tour eiffel", "75257"], "figs": ["naruto 71"], "objects": ["marianne timbre"]}.items():
            uni(pg, u); pg.click("[data-act=toggleSearch]"); pg.wait_for_timeout(200); bad = []
            for q in L: pg.fill("#cq", q); pg.wait_for_timeout(110); (len(pg.query_selector_all("#cbody .c3, #cbody .film")) or bad.append(q))
            ok(not bad, f"{u} : {', '.join(L)} {bad or ''}"); pg.fill("#cq", "zzqx"); pg.wait_for_timeout(110); ok(not pg.query_selector_all("#cbody .c3"), f"{u} : un mot inconnu ne trouve rien"); pg.click("[data-act=toggleSearch]")
        propre(pg, "recherche")

    if fais(2):
        print("2. « Annuler » après un retrait, dans les huit collections d'objets"); o = base(); pg = go(o, 5000); A = db(pg)
        for u in U:
            uni(pg, u); a = db(pg); c = premier(a, u); photo = c.get("coverRef") in a["covers"] and a["covers"][c["coverRef"]].get("src") not in (None, "tmdb"); pg.dial.clear(); ouvre(pg, c["id"]); act(pg, "delCopy", "", 500); b = db(pg); parti = c["id"] not in b["copies"] and c["editionId"] not in b["editions"]; q = bool(pg.dial); pg.click("#undo", timeout=4000); pg.wait_for_timeout(700); z = db(pg)
            ok(parti and q == photo and all(z[k] == a[k] for k in ("copies", "editions", "elements")) and sag(z) == sag(a) and all(z["covers"].get(i, {}).get("d") == v["d"] for i, v in a["covers"].items()), f"{u} : retiré{' (question posée : une photo)' if q else ' sans question'}, puis tout revient à l'identique")
        # coffret, fiche entière, saga
        uni(pg, "films"); a = db(pg); s = next(x for x in a["series"].values() if de(x) == "films" and len(x["items"]) > 5); pg.click('.viewchips [data-act=view][data-v=collection]'); pg.wait_for_timeout(300); pg.evaluate("id=>{const b=document.createElement('button');b.dataset.act='openSaga';b.dataset.id=id;document.body.append(b);b.click();b.remove()}", s["id"]); pg.wait_for_timeout(300); act(pg, "delSaga", "", 500); b = db(pg); ok(s["id"] not in b["series"], "saga masquée"); pg.click("#undo"); pg.wait_for_timeout(600); z = db(pg); ok(sag(z) == sag(a) and z["elements"] == a["elements"], "« Annuler » : la saga et ses titres reviennent"); propre(pg, "annuler")

    if fais(3):
        print("3. Où il est, prêté à qui : partout"); pg = go(base(), 2500)
        for u in U:
            uni(pg, u); c = premier(db(pg), u); ouvre(pg, c["id"])
            if u == "objects": act(pg, "openCopy"); act(pg, "obPlace"); pg.fill("#opQ", "Grenier"); act(pg, "obPlaceOk"); act(pg, "editCopy")
            else: pg.fill("#fgPlace", "Grenier")
            pg.query_selector("#bLent") or act(pg, "obLent") if u == "objects" and not pg.query_selector("#bLent") else None; pg.fill("#bLent", "Marie"); pg.wait_for_timeout(900); d = db(pg, "copies")[c["id"]]; ok(d.get("place") == "Grenier" and d["lent"]["to"] == "Marie", f"{u} : endroit et prêt enregistrés"); act(pg, "openCopy") if pg.query_selector('#sheet .sheet-done [data-act=openCopy]') else None; t = txt(pg); ok("Marie" in t and "Grenier" in t and "Rendu" in t, f"{u} : visibles sur la fiche"); ferme(pg)
            ok(pg.locator(f'#app [data-id="{c["id"]}"] .lentb').count() == 1 or u == "books", f"{u} : « Prêté » sur l'étagère"); pg.click('[data-act=openSort]'); pg.wait_for_timeout(250); act(pg, "setFilter", '[data-v="lent"]'); ferme(pg); n = len(pg.query_selector_all("#cbody .c3")); D_ = db(pg); ok(n == sum(1 for x in D_["copies"].values() if (x.get("lent") or {}).get("to") and de(D_["elements"][x["elementId"]]) == u) > 0, f"{u} : filtre « Prêtés »"); pg.click('#app [data-act=setFilter][data-v=all]'); pg.wait_for_timeout(250)
            pg.click('[data-act=openSort]'); pg.wait_for_timeout(250); act(pg, "plcFilter", '[data-v="Grenier"]'); ferme(pg); ok(len({c["elementId"] for c in db(pg, "copies").values() if c.get("place") == "Grenier" and de(D_["elements"][c["elementId"]]) == u}) == len(pg.query_selector_all("#cbody .c3")) > 0 and "Grenier" in txt(pg, "#app"), f"{u} : filtre par endroit"); pg.click('#app [data-act=plcFilter]'); pg.wait_for_timeout(250); pg.click("[data-act=toggleSearch]"); pg.wait_for_timeout(150); pg.fill("#cq", "marie"); pg.wait_for_timeout(200); ok(len(pg.query_selector_all("#cbody .c3")) >= 1, f"{u} : « marie » retrouve ce que je lui ai prêté"); pg.click("[data-act=toggleSearch]")
            ouvre(pg, c["id"], False); act(pg, "bBack"); ok(not (db(pg, "copies")[c["id"]].get("lent") or {}).get("to"), f"{u} : rendu"); ferme(pg)
        propre(pg, "endroit et prêt")

    if fais(4):
        print("4. Jeux vidéo : incomplets"); pg = go(base("games")); c = premier(db(pg), "games"); ouvre(pg, c["id"], False); act(pg, "miss", '[data-v="notice"]'); ferme(pg); pg.click('[data-act=openSort]'); pg.wait_for_timeout(250); act(pg, "setFilter", '[data-v="part"]'); ferme(pg); D_ = db(pg); ok({x.get_attribute("data-id") for x in pg.query_selector_all("#cbody .c3")} == {i for i, x in D_["copies"].items() if x.get("incomplete") and de(D_["elements"][x["elementId"]]) == "games"} and D_["copies"][c["id"]]["incomplete"], "filtre « Incomplets » : le jeu sans notice"); propre(pg, "incomplets")

    if fais(5):
        print("5. « Ce n'est pas le bon film », « ce n'est pas le bon jeu »"); o = base(); c = premier(o, "films"); E = o["elements"][c["elementId"]]; E.update(rating=4.5, done=True); o["covers"]["vmoi"] = {"id": "vmoi", "d": next(iter(o["covers"].values()))["d"], "w": 10, "h": 10, "src": "photo", "at": 1}; o["copies"][c["id"]].update(coverRef="vmoi", place="Salon"); o["editions"][c["editionId"]].update(barcode="3388337129463", label="Collector")
        def tm(r):
            u = urllib.parse.urlparse(r.request.url)
            if u.path.endswith("/search/multi"): return r.fulfill(status=200, content_type="application/json", headers=CORS, body=json.dumps({"results": [{"id": 777001, "media_type": "movie", "title": "Le Bon Film", "original_title": "The Right One", "release_date": "1999-03-03", "poster_path": "/bon.jpg"}, {"id": E["tmdbId"], "media_type": "movie", "title": E["title"], "release_date": "2011-01-01"}]}))
            return tmdb(r)
        pg = go(o, 2500); pg.unroute("https://api.themoviedb.org/**"); pg.route("https://api.themoviedb.org/**", tm); ouvre(pg, c["id"]); a = db(pg); act(pg, "rkOpen"); pg.fill("#rkQ", "le bon"); pg.wait_for_timeout(900); ok("✓" in txt(pg, "#rkRes") and "Le Bon Film" in txt(pg, "#rkRes"), "la recherche propose, et dit lequel est l'actuel"); act(pg, "rkPick", '[data-id="777001"]', 1200); b = db(pg); x = b["copies"][c["id"]]; e = b["elements"][x["elementId"]]; ed = b["editions"][x["editionId"]]
        ok(e["tmdbId"] == 777001 and e["rating"] == 4.5 and e["done"] and x["coverRef"] == "vmoi" and x["place"] == "Salon" and ed["barcode"] == "3388337129463" and ed["label"] == "Collector" and ed["elementId"] == e["id"], "bon film ; ma photo, mon code, mon édition, ma note et l'endroit restent"); old = b["elements"].get(E["id"]); ok(not old or not old.get("rating") and not old.get("done"), "l'ancien titre ne garde pas ma note"); pg.click("#undo"); pg.wait_for_timeout(900); z = db(pg); ok(z["copies"][c["id"]] == a["copies"][c["id"]] and z["elements"][E["id"]]["rating"] == 4.5, "« Annuler » le remet comme avant"); ferme(pg)
        ouvre(pg, c["id"]); act(pg, "rkOpen"); pg.fill("#rkT", "Mon titre à moi"); pg.fill("#rkY", "20"); act(pg, "rkOk"); ok(db(pg)["elements"][E["id"]]["title"] == E["title"], "année impossible refusée"); pg.fill("#rkY", "2012"); act(pg, "rkOk", "", 600); e = db(pg)["elements"][E["id"]]; ok((e["title"], e["year"]) == ("Mon titre à moi", 2012), "nom et année corrigés à la main"); ferme(pg)
        g = premier(db(pg), "games"); uni(pg, "games"); pg.unroute("https://precieux-relais.mdieudegard64.workers.dev/**"); pg.route("https://precieux-relais.mdieudegard64.workers.dev/**", lambda r: r.fulfill(status=200, content_type="application/json", headers=CORS, body=json.dumps({"games": [{"id": 424242, "title": "Le Bon Jeu", "name": "Good Game", "date": "2001-02-02", "platforms": ["ps2"], "devs": ["Studio X"], "genres": [], "cover": "abc"}]})) if "/games?q" in r.request.url else relais(r))
        ouvre(pg, g["id"]); act(pg, "rkOpen"); pg.fill("#rkQ", "bon jeu"); pg.wait_for_timeout(900); act(pg, "rkPick", '[data-id="424242"]', 900); b = db(pg); x = b["copies"][g["id"]]; ok(b["elements"][x["elementId"]]["igdbId"] == 424242 and x["format"] == g["format"] and len(b["copies"]) == len(a["copies"]), "le jeu aussi, sur la même console"); propre(pg, "mauvais titre")

    if fais(6):
        print("6. Une fiche abîmée n'empêche plus la collection de s'afficher"); o = base(); K = {"directors": 7, "cast": "abc", "genres": {"a": 1}, "gnames": 7, "bcats": 5, "artists": [None, 1], "plays": "x", "figs": [None], "tags": None, "eans": 3, "alt": 7, "gitems": 7, "mgen": "x"}
        for u in U: e = o["elements"][premier(o, u)["elementId"]]; [e.__setitem__(k, v) for k, v in K.items() if k in e]; e.pop("title") if u in ("films", "books") else None
        s = next(x for x in o["series"].values() if de(x) == "films"); s["items"] = 7; s.pop("name"); a = cp(o); pg = go(o, 2500)
        for u in U:
            uni(pg, u); V = (pg.click("[data-act=openSort]"), pg.wait_for_timeout(300), ["shelf"] + [b.get_attribute("data-v") for b in pg.query_selector_all("#app .vtabs [data-act=view], #sheet [data-act=view]") if b.get_attribute("data-v") != "shelf"], ferme(pg))[2]
            for v in V: pg.click(f'.viewchips [data-act=view][data-v="{v}"]'); pg.wait_for_timeout(60)
            pg.click('.viewchips [data-act=view][data-v=shelf]'); pg.wait_for_timeout(60); ok(len(pg.query_selector_all("#cbody .c3")) > 0 and not pg.errs, f"{u} : {len(V)} vues affichées"); ouvre(pg, premier(a, u)["id"]); ok(len(txt(pg)) > 20 and not pg.errs, f"{u} : la fiche abîmée s'ouvre"); ferme(pg)
        propre(pg, "données abîmées")

    if fais(7):
        print("7. Premier contact, sans clé TMDB"); o = {k: {} for k in ("series", "elements", "editions", "copies", "covers", "backups", "backupParts")}; o["meta"] = {"settings": {"id": "settings"}}; commun.LOOK["3388337129463"] = {"found": True, "kind": "film", "query": "ASTERIX OBELIX MISSION CLEOPATRE", "format": "4k", "box": "standard", "publisher": "PATHE"}
        pg = go(o); t = txt(pg, "#app"); commun.chemins.syn(pg, "goHome"); h = txt(pg, "#app"); ok("Ajouter mon premier objet" in h and "premier film" in t and "disque." not in t, "accueil : ajouter d'abord, et le bon mot"); pg.click('#app [data-act=openAdd]'); pg.wait_for_timeout(300); act(pg, "scanAdd", "", 500); pg.fill("#scanCode", "3388337129463"); act(pg, "scanCodeOk", "", 1500); ok(pg.input_value("#scanName") == "Asterix Obelix Mission Cleopatre", "Blu-ray scanné : le nom trouvé est proposé"); act(pg, "scanSubmit", "", 1200); d = db(pg); e = next(iter(d["elements"].values()), {}); c = next(iter(d["copies"].values()), {}); ok(e.get("title") == "Asterix Obelix Mission Cleopatre" and c.get("format") == "4k" and d["editions"][c["editionId"]]["barcode"] == "3388337129463", "ajouté, sans impasse"); ferme(pg); commun.chemins.dedans(pg); ok(pg.locator("#cbody .c3").count() == 1, "sur l'étagère"); propre(pg, "sans clé")

    if fais(8):
        print("8. Affiches : une image disparue ne bloque plus les autres ; une photo pas encore arrivée n'est jamais remplacée"); o = base(); F = [c for c in o["copies"].values() if de(o["elements"][c["elementId"]]) == "films"]; o["elements"][F[0]["elementId"]]["poster"] = "/morte.jpg"; o["copies"][F[0]["id"]]["cover"] = None; o["copies"][F[1]["id"]]["coverRef"] = "vailleurs"
        pg = go(o, 200, avant=lambda g: g.route("https://image.tmdb.org/**/morte.jpg", lambda r: r.fulfill(status=404, body="", headers=CORS))); pg.wait_for_timeout(9000); d = db(pg); n = sum(1 for c in F if d["copies"][c["id"]].get("coverRef") in d["covers"]); ok(n >= len(F) - 2, f"{n} affiches gardées sur {len(F)}, malgré une disparue"); ok(d["copies"][F[1]["id"]]["coverRef"] == "vailleurs", "photo encore en route : sa place est gardée"); propre(pg, "affiches")
    if fais(9):
        print("9. Le champ de recherche garde le doigt (iPhone) : l'écran autour suit quand même"); pg = go(base()); tap = lambda sel: (pg.evaluate("s=>document.querySelector(s).click()", sel), pg.wait_for_timeout(450)); titre = lambda: pg.inner_text(".universe").lower(); vues = lambda: (pg.click("[data-act=openSort]"), pg.wait_for_timeout(300), pg.evaluate("[...document.querySelectorAll('.vtabs button, #sheet [data-act=view]')].map(x=>x.textContent.trim()).join('/')"), ferme(pg), pg.wait_for_timeout(200))[2]; foc = lambda: pg.evaluate("document.activeElement.id")
        tap("[data-act=toggleSearch]"); pg.keyboard.type("dune", delay=40); pg.wait_for_timeout(200); ok(foc() == "cq" and pg.input_value("#cq") == "dune", "j'écris « dune » sans perdre le clavier"); nb = len(pg.query_selector_all("#cbody .c3, #cbody .film"))
        tap("[data-act=view][data-v=director]"); ok("Réalisateurs" in txt(pg, ".pills") and foc() == "cq" and pg.input_value("#cq") == "dune", "autre vue pendant la recherche : la pastille le dit, le texte et le clavier restent"); pg.keyboard.type("s"); pg.wait_for_timeout(200); ok(pg.input_value("#cq") == "dunes", "je continue à écrire au bon endroit"); tap("[data-act=view][data-v=shelf]")
        for u, t, v in (("games", "jeux vidéo", "Consoles"), ("music", "musique", "Artistes"), ("films", "films", "Acteurs")): tap("[data-act=uniSheet]"); tap(f'#sheet [data-act=setUni][data-v="{u}"]'); ok(t in titre() and v in vues(), f"{t} : titre et vues de la bonne collection ({titre().strip()})"); pg.query_selector("#cq") or tap("[data-act=toggleSearch]")
        tap("[data-act=toggleSearch]"); ok(not pg.query_selector("#cq") and nb, "recherche fermée : le champ disparaît")
        tap("[data-act=uniSheet]"); tap('#sheet [data-act=setUni][data-v="cards"]'); tap("#app [data-act=deckOpen]"); tap("[data-act=deckSearch]"); ok(foc() == "dq", "recherche dans une série de cartes"); tap(".viewchips [data-v=have]"); ok("on" in pg.get_attribute(".viewchips [data-v=have]", "class"), "série de cartes : le filtre s'allume pendant la recherche"); propre(pg, "recherche active")
    br.close()
print(f"TOUT EST BON : {commun.n_ok} vérifications")
