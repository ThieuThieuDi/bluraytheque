"""Précieux 1.9 (étape 3 : jeux vidéo, audit de Mathieu du 19 déc.) — parcours complet avec base, TMDB et relais simulés.
À lancer avec test_17.py et test_15.py (films : rien ne doit bouger)."""
import json, threading, http.server, functools, base64, urllib.parse, os
from playwright.sync_api import sync_playwright
import chemins   # 2.0 : les fonctions qui ont changé de place
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PORT = 8768; SHOTS = os.environ.get("SHOTS")
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
FAKE = open(ROOT + "/tests/fake.js").read()
n_ok = 0
def ok(c, m):
    global n_ok
    if not c: raise SystemExit("ÉCHEC : " + m)
    n_ok += 1; print("  ✓", m)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
def G(i, t, d, pl, dev, genres, coll=None, ty=0, **k): return {"id": i, "title": t, "name": t, "date": d, "cover": f"co{i}", "platforms": pl, "devs": [dev], "pubs": ["Sony"], "genres": genres, "coll": coll, "colls": [{**coll, "n": 5}] if coll else [], "parent": None, "bundles": [], "items": [], "type": ty, "pop": 50, **k}
GOW = {"id": 70, "name": "God of War"}; GTA = {"id": 71, "name": "Grand Theft Auto"}
GAMES = [G(1, "Astro Bot", "2024-09-06", ["ps5"], "Team Asobi", ["Platform"]), G(2, "Astro Bot Rescue Mission", "2018-10-02", ["ps4"], "SIE Japan Studio", ["Platform"]),
  G(3, "Cyberpunk 2077", "2020-12-10", ["ps4", "xone", "pc", "ps5", "xsx"], "CD Projekt RED", ["Role-playing (RPG)", "Shooter"]),
  G(4, "God of War", "2018-04-20", ["ps4", "pc"], "Santa Monica Studio", ["Adventure"], GOW), G(5, "God of War Ragnarök", "2022-11-09", ["ps4", "ps5"], "Santa Monica Studio", ["Adventure"], GOW),
  G(6, "God of War III", "2010-03-16", ["ps3"], "SCE Santa Monica Studio", ["Adventure"], GOW), G(7, "God of War III Remastered", "2015-07-14", ["ps4"], "Wholesale Algorithms", ["Adventure"], GOW, 9, parent=6),
  G(8, "Grand Theft Auto III", "2001-10-22", ["ps2"], "DMA Design", ["Shooter"], GTA), G(9, "Grand Theft Auto V", "2013-09-17", ["ps3", "ps4", "ps5"], "Rockstar North", ["Shooter"], GTA), G(10, "Red Dead Redemption", "2010-05-18", ["ps3"], "Rockstar San Diego", ["Shooter"]), G(11, "Midnight Club", "2000-10-26", ["ps2"], "Rockstar San Diego", ["Racing"])]
POSTS = []; TM = []; DOWN = {"games": False}; OLD = {"v": False}; CALLS = []
LOOK = {"5051889734512": {"found": True, "query": "x", "format": "", "kind": "game", "platform": "ps5", "game": {"query": "PS5 : Astro Bot", "platform": "ps5", "box": "standard", "publisher": "SONY"}},
        "3388337129463": {"found": True, "query": "Dune", "format": "4k", "box": "steelbook", "kind": "film"}, "4006381333931": {"found": False},
        # réponses réelles d'eBay : le code-barres à la place du nom, ou un titre trop bavard
        "0711719506133": {"found": True, "query": "God Of War - Playstation 4", "format": "", "kind": "game", "game": {"query": "0711719506133", "platform": "ps4", "box": "standard", "publisher": "Sony"}},
        "5026555423045": {"found": True, "query": "Red Dead Redemption PS3 Game", "format": "", "kind": "game", "game": {"query": "Red Dead Redemption PS3 Game", "platform": "ps3", "box": "standard", "publisher": ""}}}
BASE = {"5053083261320": {"ean": "5053083261320", "title": "Dune", "tmdb": [{"id": 438631, "kind": "movie"}], "format": "4k", "box": "standard", "label": "", "publisher": "", "discs": "", "year": 2021, "cover": None, "status": "verifiee"},
        "5000000000005": {"ean": "5000000000005", "title": "God of War", "tmdb": [{"id": 4, "kind": "game"}], "format": "ps4", "box": "steelbook", "label": "", "publisher": "Sony", "discs": "", "year": 2018, "cover": None, "status": "a_verifier"}}
CORS = {"access-control-allow-origin": "*", "access-control-allow-headers": "*"}
def relais(route):
    rq = route.request; u = urllib.parse.urlparse(rq.url); q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
    send = lambda o, st=200: route.fulfill(status=st, content_type="application/json", body=json.dumps(o), headers=CORS)
    old = lambda g: {k: v for k, v in g.items() if k not in ("colls", "parent", "bundles", "items")} if OLD["v"] else g
    if rq.method == "OPTIONS": return route.fulfill(status=204, headers=CORS)
    if u.path == "/games":
        CALLS.append(q)
        if DOWN["games"]: return send({"off": True}, 503)
        if "id" in q: return send({"games": [old(g) for g in GAMES if str(g["id"]) in q["id"].split(",")]})
        if OLD["v"] and "q" not in q: return send({"games": []})
        if "coll" in q: return send({"games": [g for g in GAMES if g["coll"] and str(g["coll"]["id"]) == q["coll"]]})
        if "studio" in q: ns = q["studio"].lower().split("|"); return send({"games": [g for g in GAMES if any(n in g["devs"][0].lower() for n in ns)]})
        if "by" in q: return send({"games": [g for g in GAMES if q["by"].lower() in g["devs"][0].lower()]})
        return send({"games": [old(g) for g in GAMES if q["q"].lower() in g["title"].lower()]})
    if u.path.startswith("/gimg/"): return route.fulfill(status=200, content_type="image/png", body=PNG, headers=CORS)
    if u.path == "/lookup": return send(LOOK.get(q["ean"], {"found": False}))
    if u.path == "/edition" and rq.method == "GET": return send({"edition": BASE[q["ean"]]}) if q["ean"] in BASE else send({}, 404)
    if rq.method == "POST": b = json.loads(rq.post_data); POSTS.append((u.path, b)); return send({"edition": {**b, "status": "a_verifier", "cover": None}})
    send({}, 404)
DUNES = [{"id": 438631, "media_type": "movie", "title": "Dune", "release_date": "2021-09-15", "poster_path": "/d1.jpg"}]
D2 = {"id": 693134, "title": "Dune : Deuxième partie", "release_date": "2024-02-27", "poster_path": "/d2.jpg"}
def tmdb(route):
    u = urllib.parse.urlparse(route.request.url); q = urllib.parse.parse_qs(u.query).get("query", [""])[0].lower(); TM.append((u.path, q)); o = {"results": []}
    if u.path == "/3/search/multi": o = {"results": DUNES if q == "dune" else [{"id": 120, "media_type": "movie", "title": "Le Seigneur des anneaux", "release_date": "2001-12-18"}] if "seigneur" in q else []}
    elif u.path == "/3/search/person": o = {"results": [{"id": 137427, "name": "Denis Villeneuve"}] if "villeneuve" in q else []}
    elif u.path == "/3/person/137427/combined_credits": o = {"crew": [{**DUNES[0], "job": "Director", "popularity": 9}, {**D2, "media_type": "movie", "job": "Director", "popularity": 20}], "cast": []}
    elif u.path == "/3/collection/726871": o = {"id": 726871, "name": "Dune - Saga", "parts": [DUNES[0], D2]}
    elif u.path in ("/3/movie/438631", "/3/movie/693134"): o = {**(DUNES[0] if "438631" in u.path else D2), "genres": [], "credits": {"crew": [{"id": 137427, "job": "Director", "name": "Denis Villeneuve"}], "cast": []}, "belongs_to_collection": {"id": 726871, "name": "Dune - Saga"}}
    elif u.path.startswith("/3/movie/"): o = {"id": int(u.path.split("/")[3]), "title": "x", "genres": [], "credits": {"crew": [], "cast": []}, "release_date": "2001-12-18", "belongs_to_collection": None}
    route.fulfill(status=200, content_type="application/json", body=json.dumps(o), headers=CORS)

def session(br, old=False):
    OLD["v"] = old
    ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2); page = ctx.new_page()
    page.route("https://api.themoviedb.org/**", tmdb)
    for h in ("https://image.tmdb.org/**", "https://images.igdb.com/**"): page.route(h, lambda r: r.fulfill(status=200, content_type="image/png", body=PNG, headers=CORS))
    page.route("https://precieux-relais.mdieudegard64.workers.dev/**", relais); page.route("https://musicbrainz.org/**", lambda r: r.fulfill(status=200, content_type="application/json", body="{}", headers={"access-control-allow-origin": "*"})); page.add_init_script(FAKE)   # v1.24
    page.goto(f"http://127.0.0.1:{PORT}/index.html"); page.wait_for_selector(".gshelf"); page.wait_for_timeout(1200)
    return ctx, page

with sync_playwright() as p:
    br = p.chromium.launch(); ctx, page = session(br); errors = []; dialogs = []
    page.on("pageerror", lambda e: errors.append(str(e))); page.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))
    db = lambda: page.evaluate("window.__FAKEDB"); T = lambda sel="#app": page.inner_text(sel); w = lambda ms=350: page.wait_for_timeout(ms)
    def shot(n):
        if SHOTS: w(400); page.screenshot(path=f"{SHOTS}/{n}.png")
    def tap(sel, ms=350): page.locator(sel).first.click(timeout=8000); w(ms)
    def rate(v):
        b = page.locator("#sheet .stars").bounding_box(); page.mouse.click(b["x"] + b["width"] * (v / 5 - .05), b["y"] + b["height"] / 2); w(400)
    def close(): page.evaluate("document.querySelector('#backdrop').click()"); w()
    def view(v): page.locator(f'#app [data-act="view"][data-v="{v}"]').click(); w()
    def game(i): return next((e for e in db()["elements"].values() if e.get("igdbId") == i), None)
    def film(i): return next((e for e in db()["elements"].values() if e.get("tmdbId") == i), None)
    def saga(n): return next((s for s in db()["series"].values() if s["name"] == n), None)
    films0 = {k: json.loads(json.dumps(db()[k])) for k in ("series", "editions", "copies")}
    ok(any("1.10" in b["label"] for b in db()["backups"].values()), "copie de sécurité avant la 1.10")

    print("Barre du bas, profil")
    ok(T("nav").split() == ["Collection", "Chercher", "Envies", "Ajouter"], "barre : Collection, Chercher, Envies, Ajouter (v2.0)"); shot("01-accueil")
    tap('#tab-profile'); ok("Mes objectifs" in T() and "Trophées" in T() and "objet" in T() and "Copies de sécurité" not in T(), "profil : sans les réglages"); shot("02-profil"); tap('#app [data-act="hubGo"][data-v="settings"]'); ok("Copies de sécurité" in T() and "Mes objectifs" not in T(), "réglages à part, derrière l'engrenage")
    tap('nav [data-v="collection"]')

    print("+ : deux portes, recherche partout, à la chaîne")
    tap('[data-act="openAdd"]'); tap('[data-act="manualAdd"]'); ok(page.locator('.sbar [data-act="scanAdd"]').count() == 1 and page.locator("#q").count() == 1, "un champ et le scanner"); shot("03-plus")
    page.fill("#q", "dune"); w(900); ok(("Films et séries" in T("#results") or page.locator('#results [data-act="resMine"]').count() == 1) and "Rien trouvé" not in T("#results") and any(c.get("q") == "dune" for c in CALLS), "films et jeux cherchés ensemble, sans rubrique vide"); shot("04-manuel")
    tap('#results [data-act="addEl"][data-v="4k"]', 1500); ok("1 ajouté" in T("#sheet") and page.input_value("#q") == "dune", "ajouté, on reste sur place")
    page.fill("#q", "god of war"); w(900); tap('#results [data-act="gAdd"][data-v="ps4"][data-id="4"]', 1500); ok("2 ajoutés" in T("#sheet"), "un jeu à la suite, sans quitter l'écran (depuis les films)"); shot("05-chaine")
    s = saga("God of War"); ok(s and s["universe"] == "games" and s["igdbColl"] == 70, "saga de jeux créée toute seule à l'ajout")
    ids = [db()["elements"][i]["igdbId"] for i in s["items"]]; ok(ids == [6, 4, 5], f"manquants compris, par date, sans le remaster {ids}")
    page.fill("#q", "god of war"); w(900); tap('#results [data-act="gAdd"][data-v="ps4"][data-id="7"]', 1500); s = saga("God of War"); ok(game(7)["id"] in s["items"], "le remaster que j'ai rejoint sa saga tout seul")
    page.fill("#q", "astro"); w(900); tap('#results [data-act="gAdd"][data-v="wish"][data-id="2"]')
    tap('[data-act="addBy"][data-v="who"]'); page.fill("#q", "villeneuve"); w(900); ok(page.locator("#results .res").count() == 2 and "Deuxième partie" in page.locator("#results .res").first.inner_text(), "recherche par réalisateur")
    page.fill("#q", "rockstar"); w(900); ok(page.locator("#results .res").count() == 3, "recherche par studio"); shot("06-par-studio")
    tap('[data-act="addBy"][data-v="title"]'); page.fill("#q", "Introuvable"); w(900); tap('[data-act="manualPick"]'); tap('[data-act="gManual"]'); tap('#sheet [data-act="morePlat"]') if page.locator('#sheet [data-act="gAdd"][data-v="dc"]').count() == 0 else None; tap('#sheet [data-act="gAdd"][data-v="dc"]'); ok("4 ajoutés" in T("#sheet"), "jeu ajouté à la main, retour à la recherche")
    page.fill("#q", "Film perdu"); w(900); tap('[data-act="manualPick"]'); tap('[data-act="fManual"]'); tap('[data-act="fManAdd"][data-v="dvd"]'); ok(any(e["title"] == "Film perdu" for e in db()["elements"].values()), "film ajouté à la main"); close()

    print("Scanner : reconnaît tout seul, à la chaîne")
    def scan(code, ms=1300):
        if not page.locator("#scanCode").count(): tap('[data-act="openAdd"]'); tap('[data-act="scanAdd"]')
        page.fill("#scanCode", code); tap('[data-act="scanCodeOk"]', ms)
    tap('[data-act="uniSheet"]'); tap('#sheet [data-v="films"]')
    scan("5051889734512"); ok("Astro Bot" in T("#sheet") and "Trouvé" in T("#sheet") and "Console" in page.eval_on_selector("#sheet", "e => e.textContent"), "jeu reconnu depuis les films"); shot("07-scan-jeu")
    tap('[data-act="scanSubmit"]', 1300); ok(page.locator("#scanCode").count() == 1 and "1 objet ajouté" in T("#sheet"), "le scanner se rouvre, l'objet est listé"); shot("08-scan-chaine")
    ok(POSTS[-1][1]["tmdb"] == [{"id": 1, "kind": "game"}], "fiche partagée")
    scan("5053083261320"); ok("Tu l'as déjà" in T("#sheet") and "Dune" in T("#sheet"), "même film, même format, sans code enregistré : « Tu l'as déjà »"); tap('[data-act="dupAdd"]', 1300); ok("Tu l'as en 4K" in T("#sheet"), "autre édition : rappelle ce que j'ai"); tap('[data-act="addFromBase"]', 1300); ok("2 objets ajoutés" in T("#sheet"), "film ajouté à la suite")
    scan("5053083261320"); ok("Tu l'as déjà" in T("#sheet") and not dialogs, "déjà dans ma collection : dit sans fenêtre grise"); tap('[data-act="scanAdd"]')
    scan("5000000000005"); ok("Tu l'as déjà" in T("#sheet"), "jeu déjà possédé : reconnu"); n_c = len(db()["copies"]); tap('[data-act="dupLink"]', 900); ok(len(db()["copies"]) == n_c and any(e.get("barcode") == "5000000000005" for e in db()["editions"].values()) and page.locator("#scanCode").count() == 1, "« C'est mon exemplaire » : code gardé, pas de doublon")
    scan("0711719506133"); ok("Tu l'as déjà" in T("#sheet") and "God of War" in T("#sheet"), "titre d'annonce nettoyé, et jeu déjà possédé signalé"); tap('[data-act="scanAdd"]')
    scan("5026555423045"); ok("Red Dead Redemption" in T("#sheet") and page.locator("#gscanQ").count() == 0 and page.locator('#sheet [data-act="gScanChange"]').count() == 1, "titre d'annonce nettoyé : Red Dead Redemption choisi tout seul")
    ok(page.locator('#sheet [data-act="scanWish"]').count() == 1, "pas encore à moi : le cœur est proposé"); tap('[data-act="scanWish"]', 900); ok(game(10) and game(10)["wish"] and page.locator("#scanCode").count() == 1, "scanné en magasin → souhait, et le scanner se rouvre")
    scan("4006381333931"); ok(page.locator('#sheet [data-act="scanUni"]').count() == 7, "code inconnu : je peux dire film, jeu vidéo, jeu de société, musique, LEGO, figurine ou autre objet"); tap('[data-act="scanUni"][data-v="films"]'); ok("Le film ou la série" in T("#sheet") or page.locator("#scanQ").count() == 1, "bascule vers film"); close()

    print("Fiche : on coche directement")
    tap('[data-act="uniSheet"]'); tap('#sheet [data-v="games"]'); shot("09-etagere-jeux")
    cid = next(c["id"] for c in db()["copies"].values() if c["elementId"] == game(4)["id"] and c["format"] == "ps4"); page.locator(f'.c3[data-id="{cid}"]').click(); w()
    ok(page.locator("#sheet .ic").count() == 5 and "Pas joué" not in T("#sheet") and page.locator("#sheet .chip, #sheet input").count() == 0 and len(T("#sheet").split()) < 34, "fiche légère : cœur, manette, prêt, boîte, notice, étoiles, saga"); shot("10-fiche-jeu")
    rate(4); tap('[data-act="miss"][data-v="notice"]')
    e = game(4); c = db()["copies"][cid]; ok(e["done"] and e["rating"] == 4 and c["miss"] == ["notice"] and c["incomplete"] and page.locator('#sheet [data-act="miss"][data-v="notice"].on').count() == 0 and page.locator('#sheet [data-act="done"].on').count() == 1, "noter coche « joué » tout seul ; notice éteinte : enregistré"); shot("11-fiche-cochee")
    tap('[data-act="miss"][data-v="notice"]'); ok(db()["copies"][cid]["miss"] == [] and not db()["copies"][cid]["incomplete"], "notice rallumée : complet")
    rate(4); ok(game(4)["rating"] == 0, "retoucher la note l'enlève"); rate(5)
    tap('[data-act="editCopy"]'); tap('[data-act="setBox"][data-v="collector"]'); ok("PlayStation 4" in T("#sheet") and page.locator('[data-edf="barcode"]').count() == 1, "le reste est dans « ⋯ »"); page.fill('[data-edf="label"]', "Day One"); w(900); tap("#sheet .sheet-done .btn"); ok("Day One" in T("#sheet .objline"), "détail enregistré")
    ok("God of War" in T("#sheet") and " sur " in T("#sheet"), "saga affichée avec ma progression"); close()
    tap('[data-act="uniSheet"]'); tap('#sheet [data-v="films"]'); page.locator(".c3").first.click(); w(); ok(page.locator('#sheet [data-act="done"]').get_attribute("aria-checked") == "false" and "Pas vu" not in T("#sheet"), "films : un œil à cocher, plus de « Pas vu »"); tap('[data-act="done"]'); rate(3); shot("12-fiche-film"); close()
    ok(saga("Dune") and saga("Dune")["tmdbColl"] == 726871, "film : saga officielle créée toute seule à l'ajout")
    tap('[data-act="openSort"]'); tap('[data-act="setFilter"][data-v="done"]'); close(); ok(page.locator(".gshelf .c3").count() == 1, "étagère : seulement les films vus"); tap('#app [data-act="setFilter"][data-v="all"]')

    print("Sagas, studios, consoles")
    tap('[data-act="uniSheet"]'); tap('#sheet [data-v="games"]'); view("collection"); t = T("#cbody"); ok("God of War" in t and "Nouvelle saga" not in t and page.locator("#cbody .film.missing").count() >= 1, "saga : manquants visibles, pas de création"); shot("13-sagas")
    g6 = game(6)["id"]; ok(page.locator(f'#cbody [data-id="{g6}"]').count() == 0, "l'original d'un remaster que j'ai n'est pas « manquant »")
    view("director"); t = T("#cbody"); ok("Santa Monica Studio" in t and "SCE" not in t and "Japan Studio" not in t, "studios généraux seulement, ceux dont j'ai un jeu")
    tap('#cbody .saga-head[data-id="Santa Monica Studio"]', 900); t = T("#sheet"); ok("Ses autres jeux" in t and "God of War III" in t, "studio : ses autres jeux"); shot("14-studio"); close()
    tap('[data-act="openAdd"]'); tap('[data-act="manualAdd"]'); page.fill("#q", "theft auto v"); w(900); tap('#results [data-act="gAdd"][data-v="ps4"]', 1500) if page.locator('#results [data-act="gAdd"][data-v="ps4"]').count() else tap('#results [data-act="gAdd"]', 1500); close()
    view("shelf"); view("director"); ok("Rockstar Games" in T("#cbody") and "North" not in T("#cbody"), "Rockstar North → Rockstar Games")
    tap('#cbody .saga-head[data-id="Rockstar Games"]', 900); ok("Red Dead Redemption" in T("#sheet"), "catalogue de toutes les branches"); tap('#sheet [data-act="gTile"]'); ok("Je l'ai sur" in T("#sheet").replace("JE L'AI SUR", "Je l'ai sur"), "fiche d'un jeu du catalogue"); tap('#sheet [data-act="gAdd"][data-v="wish"]', 600); ok("Ses autres jeux" in T("#sheet") and game(11)["wish"], "souhait, puis retour au studio"); close()
    view("platform"); t = T("#cbody"); ok("PlayStation" in t and "Sega" in t and page.locator("#cbody .maker").count() == 2 and t.index("PlayStation") < t.index("Sega"), "consoles rangées par constructeur"); shot("15-consoles")
    tap("#cbody .consh"); ok("PlayStation 5" in T("#sheet"), "ouvrir une console"); close()

    print("Tris propres à chaque vue")
    tap('[data-act="openSort"]'); tap('[data-act="setGsort"][data-v="name"]'); tap('[data-act="setSort"][data-v="rating"]'); close(); ok(page.locator("#cbody .maker").count() == 0, "consoles : autre rangement")
    view("shelf"); tap('[data-act="openSort"]'); tap('[data-act="setSort"][data-v="titleDesc"]'); close(); st = db()["meta"]["settings"]
    ok(st["sorts"] == {"games_platform": "rating", "games_shelf": "titleDesc"} and st["gsort"] == {"g_platform": "name"}, f"chaque vue garde son tri {st['sorts']}")
    view("decade"); tap('[data-act="openSort"]'); tap('[data-act="setGsort"][data-v="old"]'); close(); ok(T("#cbody").index("2010") < T("#cbody").index("2020"), "années : anciennes d'abord")

    print("Souhaits")
    tap('nav [data-v="wish"]'); t = T(); ok("Astro Bot Rescue Mission" in t and "Red Dead Redemption" in t and page.locator('[aria-label="Envoyer ma liste"]').count() == 1, "liste de souhaits"); shot("16-souhaits")
    tap(f'#app [data-act="openEl"][data-id="{game(2)["id"]}"]'); shot("17-fiche-souhait"); tap('#sheet [data-act="haveFmt"][data-v="ps4"]', 900); close(); ok("Rescue Mission" not in T(), "souhait obtenu : il quitte la liste")
    tap('nav [data-v="collection"]')

    print("Panne, export, films intacts"); DOWN["games"] = True
    tap('[data-act="openAdd"]'); tap('[data-act="manualAdd"]'); page.fill("#q", "zelda"); w(900); ok("pas encore branchée" in T("#sheet") and "à la main" in T("#sheet"), "base de jeux en panne : message clair"); close(); DOWN["games"] = False
    tap('#tab-profile'); tap('#app [data-act="hubGo"][data-v="settings"]')
    with page.expect_download() as dl: tap('[data-act="export"]')
    ex = json.load(open(dl.value.path())); ok(len(ex["copies"]) == len(db()["copies"]) and any(e.get("rating") for e in ex["elements"].values()), "export : jeux, notes et vus compris"); shot("18-profil-rempli")
    w(5000); d = db(); core = lambda o: {k: v for k, v in o.items() if k not in ("coverRef", "cover")}
    ok(all(core(d["copies"][k]) == core(v) for k, v in films0["copies"].items()) and all(d["editions"][k] == v for k, v in films0["editions"].items()) and all(d["series"][k]["items"] == v["items"] for k, v in films0["series"].items()), "objets et sagas d'avant : inchangés")
    ok(all(i in d["elements"] for s in d["series"].values() for i in s["items"]) and all(c["elementId"] in d["elements"] and c["editionId"] in d["editions"] for c in d["copies"].values()), "données cohérentes")
    ok(not any("astro" in q for _, q in TM if q not in ("astro",)), "pas de titres de jeux envoyés en boucle à TMDB"); ok(not page.evaluate("window.__FAKE_REJECTS || 0"), "aucune écriture refusée (format Firestore)"); ok(not errors, f"aucune erreur JavaScript {errors}")
    ctx.close()

    print("Avec le relais d'avant (pas encore mis à jour)"); ctx, page = session(br, old=True); errors = []; page.on("pageerror", lambda e: errors.append(str(e)))
    tap('[data-act="openAdd"]'); tap('[data-act="manualAdd"]'); page.fill("#q", "god of war"); w(900); tap('#results [data-act="gAdd"][data-v="ps4"][data-id="4"]', 1800)
    s = saga("God of War"); ok(s and len(s["items"]) == 3, "saga de jeux retrouvée par son nom"); close(); tap('[data-act="uniSheet"]'); tap('#sheet [data-v="games"]'); view("director"); tap("#cbody .saga-head", 900); ok("indisponible pour l'instant" in T("#sheet"), "studio : message clair"); ok(not errors, f"aucune erreur {errors}")
    br.close()
print(f"\nTOUT EST BON : {n_ok} vérifications")
