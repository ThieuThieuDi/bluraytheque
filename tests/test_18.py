"""Précieux 1.8 (étape 3 : jeux vidéo) — parcours complet avec base, TMDB et relais simulés.
À lancer avec test_17.py et test_15.py (films : rien ne doit bouger)."""
import json, threading, http.server, functools, base64, urllib.parse, os
from playwright.sync_api import sync_playwright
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
def G(i, t, d, pl, dev, genres, coll=None, cover="co"): return {"id": i, "title": t, "name": t, "date": d, "cover": f"{cover}{i}", "platforms": pl, "devs": [dev], "pubs": ["Sony"], "genres": genres, "coll": coll, "type": 0, "pop": 50}
GAMES = [G(1, "Astro Bot", "2024-09-06", ["ps5"], "Team Asobi", ["Platform"]), G(2, "Astro Bot Rescue Mission", "2018-10-02", ["ps4"], "Japan Studio", ["Platform"]),
  G(3, "Cyberpunk 2077", "2020-12-10", ["ps4", "xone", "pc", "ps5", "xsx"], "CD Projekt RED", ["Role-playing (RPG)", "Shooter"]), G(4, "God of War", "2018-04-20", ["ps4", "pc"], "Santa Monica Studio", ["Hack and slash/Beat 'em up"]),
  G(5, "God of War Ragnarök", "2022-11-09", ["ps4", "ps5"], "Santa Monica Studio", ["Adventure"])]
POSTS = []; TMDB = []; DOWN = {"games": False}
LOOK = {"5051889734512": {"found": True, "query": "PS5 : Astro Bot", "platform": "ps5", "box": "standard", "publisher": "SONY"}, "4006381333931": {"found": False}}
BASE = {"3388337129463": {"ean": "3388337129463", "title": "God of War", "tmdb": [{"id": 4, "kind": "game"}], "format": "ps4", "box": "steelbook", "label": "", "publisher": "Sony", "discs": "", "year": 2018, "cover": None, "status": "a_verifier"},
        "5053083261320": {"ean": "5053083261320", "title": "Dune", "tmdb": [{"id": 438631, "kind": "movie"}], "format": "4k", "box": "standard", "label": "", "publisher": "", "discs": "", "year": 2021, "cover": None, "status": "verifiee"}}
CORS = {"access-control-allow-origin": "*", "access-control-allow-headers": "*"}
def relais(route):
    rq = route.request; u = urllib.parse.urlparse(rq.url); q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
    send = lambda o, st=200: route.fulfill(status=st, content_type="application/json", body=json.dumps(o), headers=CORS)
    if rq.method == "OPTIONS": return route.fulfill(status=204, headers=CORS)
    if u.path == "/games":
        if DOWN["games"]: return send({"off": True}, 503)
        if "id" in q: return send({"games": [g for g in GAMES if str(g["id"]) in q["id"].split(",")]})
        return send({"games": [g for g in GAMES if q["q"].lower() in g["title"].lower()]})
    if u.path.startswith("/gimg/"): return route.fulfill(status=200, content_type="image/png", body=PNG, headers=CORS)
    if u.path == "/lookup":
        r = LOOK.get(q["ean"], {"found": False})
        return send(r if q.get("t") == "game" else {"found": True, "query": "astro bot", "format": "", "platform": "ps5"} if r.get("platform") else {"found": False})
    if u.path == "/edition" and rq.method == "GET": return send({"edition": BASE[q["ean"]]}) if q["ean"] in BASE else send({}, 404)
    if rq.method == "POST": b = json.loads(rq.post_data); POSTS.append((u.path, b)); return send({"edition": {**b, "status": "a_verifier", "cover": None}})
    send({}, 404)
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2); page = ctx.new_page()
    errors = []; page.on("pageerror", lambda e: errors.append(str(e))); page.on("dialog", lambda d: d.accept())
    page.route("https://api.themoviedb.org/**", lambda r: (TMDB.append(r.request.url), r.fulfill(status=200, content_type="application/json", body='{"results":[]}', headers=CORS)))
    page.route("https://image.tmdb.org/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG, headers=CORS))
    page.route("https://images.igdb.com/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG, headers=CORS))
    page.route("https://precieux-relais.mdieudegard64.workers.dev/**", relais)
    page.add_init_script(FAKE)
    page.goto(f"http://127.0.0.1:{PORT}/index.html"); page.wait_for_selector(".gshelf"); page.wait_for_timeout(1200)
    db = lambda: page.evaluate("window.__FAKEDB")
    T = lambda sel="#app": page.inner_text(sel)
    w = lambda ms=350: page.wait_for_timeout(ms)
    def shot(n):
        if SHOTS: w(400); page.screenshot(path=f"{SHOTS}/{n}.png")
    def tap(sel): page.locator(sel).first.click(); w()
    films0 = {k: json.loads(json.dumps(db()[k])) for k in ("series", "elements", "editions", "copies")}
    ok(any("jeux vidéo" in b["label"] for b in db()["backups"].values()), "copie de sécurité faite avant la première ouverture")
    print("Changer de collection")
    ok("FILMS ET SÉRIES" in T().upper(), "ouverture sur les films"); tap('[data-act="uniSheet"]'); shot("1-collections")
    ok("2 objets" in T("#sheet") and "0 objet" in T("#sheet"), "liste des collections avec le nombre d'objets")
    tap('#sheet [data-v="games"]'); ok("JEUX VIDÉO" in T().upper() and "premier jeu" in T(), "étagère de jeux vide"); ok(db()["meta"]["settings"]["uni"] == "games", "dernière collection gardée")
    ok("Consoles" in T() and "Acteurs" not in T(), "vues propres aux jeux"); ok(page.locator(".c3").count() == 0, "aucun film dans les jeux")
    print("Ajouter par titre")
    tap('[data-act="openAdd"]'); page.fill("#q", "astro"); w(700); shot("2-recherche")
    ok(page.locator("#results .res").count() == 2, "résultats IGDB")
    tap('#results [data-act="gAdd"][data-v="ps5"]'); ok("ajouté" in T("#toast"), "jeu ajouté en une touche")
    tap('#results [data-act="gAdd"][data-v="wish"][data-id="2"]'); ok(any(e.get("igdbId") == 2 and e["wish"] for e in db()["elements"].values()), "souhait")
    tap('#results [data-act="gAdd"][data-v="ps5"]'); ok("Astro Bot" in T("#sheet") and "PlayStation 5" in T("#sheet"), "retoucher ouvre l'objet, sans doublon"); shot("3-fiche")
    ok(sum(c["format"] == "ps5" for c in db()["copies"].values()) == 1, "un seul exemplaire")
    tap('[data-act="editCopy"]'); shot("4-modifier")
    tap('[data-act="incomplete"]'); tap('[data-act="setBox"][data-v="steelbook"]'); tap('#sheet .sheet-done .btn')
    ok("Steelbook" in T("#sheet") and "Incomplet" in T("#sheet"), "steelbook et incomplet affichés")
    tap('[data-act="editCopy"]'); ok("coffret" not in T("#sheet").lower() and "TMDB" not in T("#sheet"), "pas de mots de film dans la fiche d'un jeu")
    tap('[data-act="incomplete"]'); tap('[data-act="morePlat"]'); ok("Dreamcast" in T("#sheet") and "Neo Geo" in T("#sheet"), "toutes les consoles proposées"); tap('[data-act="morePlat"]')
    tap('[data-act="pickCover"]'); ok("Coller" in T("#sheet") and "Blu-ray" not in T("#sheet"), "jaquette d'un jeu"); shot("5-jaquette")
    w(2600); g1 = next(c for c in db()["copies"].values() if c["format"] == "ps5"); ok(g1.get("coverRef") in db()["covers"], "image recopiée dans la collection")
    page.evaluate("document.querySelector('#backdrop').click()"); w()
    tap('[data-act="openAdd"]'); page.fill("#q", "cyberpunk"); w(700); tap('#results .t.tap'); ok("Xbox Series" in T("#sheet"), "fiche : consoles où le jeu est sorti"); shot("6-choix-console")
    tap('#sheet [data-act="gAdd"][data-v="ps4"]'); ok("Nouvel objet" in T("#sheet"), "objet créé, réglages ouverts"); tap('[data-act="addEdSheet"]'); tap('[data-act="haveFmt"][data-v="pc"]'); tap('#sheet .sheet-done .btn')
    ok("autres éditions de ce jeu" in T("#sheet").lower(), "même jeu sur deux consoles = deux objets"); page.evaluate("document.querySelector('#backdrop').click()"); w()
    tap('[data-act="openAdd"]'); page.fill("#q", "god of guerre ragnarök"); w(1000); ok("Ragnarök" in page.locator("#results .res").first.inner_text(), "titre mal connu : le plus proche d'abord"); page.evaluate("document.querySelector('#backdrop').click()"); w()
    tap('[data-act="openAdd"]'); page.fill("#q", "Jeu introuvable"); w(700); tap('[data-act="gManual"]'); ok("Dreamcast" in T("#sheet"), "jeu inconnu : ajout à la main"); tap('#sheet [data-act="gAdd"][data-v="dc"]'); page.evaluate("document.querySelector('#backdrop').click()"); w()
    print("Scanner")
    def scan(code): tap('[data-act="openAdd"]'); tap('[data-act="scanAdd"]'); page.fill("#scanCode", code); tap('[data-act="scanCodeOk"]'); w(900)
    scan("5051889734512"); ok("préparée automatiquement" in T("#sheet") and "Astro Bot" in T("#sheet"), "code inconnu : fiche préparée"); shot("7-scan")
    ok(page.locator('#sheet [data-act="scanFmt"].on').get_attribute("data-v") == "ps5", "console trouvée"); tap('[data-act="scanSubmit"]'); w(500)
    ok(POSTS[-1][1]["tmdb"] == [{"id": 1, "kind": "game"}] and POSTS[-1][1]["format"] == "ps5", "partagé dans la Base"); page.evaluate("document.querySelector('#backdrop').click()"); w()
    scan("3388337129463"); ok("God of War" in T("#sheet") and "Steelbook" in T("#sheet"), "code connu de la Base"); tap('[data-act="addFromBase"]'); w(600); ok(any(e.get("igdbId") == 4 for e in db()["elements"].values()), "jeu créé depuis la Base"); page.evaluate("document.querySelector('#backdrop').click()"); w()
    scan("5053083261320"); ok("Dune" in T("#sheet") and db()["meta"]["settings"]["uni"] == "films", "un film scanné depuis les jeux : retour aux films"); page.evaluate("document.querySelector('#backdrop').click()"); w()
    scan("5051889734512"); w(900); ok(db()["meta"]["settings"]["uni"] == "games" and "Astro Bot" in T("#sheet"), "un jeu scanné depuis les films : passage aux jeux"); page.evaluate("document.querySelector('#backdrop').click()"); w(); shot("8-etagere")
    print("Vues")
    ok(page.locator(".gshelf .c3").count() == 6, f"6 objets sur l'étagère ({page.locator('.gshelf .c3').count()})")
    def view(v): page.locator(f'#app [data-act="view"][data-v="{v}"]').click(); w()
    view("platform"); ok("PlayStation 5" in T("#cbody") and "Dreamcast" in T("#cbody") and "Pas encore" not in T("#cbody"), "par console"); shot("9-consoles")
    view("director"); ok("Team Asobi" in T("#cbody"), "par développeur"); page.locator('#cbody .saga-head').first.click(); w(); ok("filmographie" not in T("#sheet"), "pas de filmographie pour un studio"); page.evaluate("document.querySelector('#backdrop').click()"); w()
    view("genre"); ok("Plateforme" in T("#cbody"), "par genre, en français"); view("decade"); ok("Années 2020" in T("#cbody"), "par année")
    view("collection"); ok("Terre du Milieu" not in T("#cbody"), "les sagas de films restent chez les films"); tap('[data-act="newSaga"]'); ok("modèle" not in T("#sheet"), "pas de modèles de films"); page.fill("#newSagaName", "God of War"); tap('[data-act="createSagaOk"]')
    sid = next(s for s in db()["series"].values() if s["name"] == "God of War"); ok(sid["universe"] == "games", "saga de jeux")
    page.evaluate("document.querySelector('#backdrop').click()"); w()
    gw = next(e for e in db()["elements"].values() if e.get("igdbId") == 4)
    view("shelf"); page.locator(f'.c3[data-id="{next(c["id"] for c in db()["copies"].values() if c["elementId"] == gw["id"])}"]').click(); w(); tap('[data-act="pickSaga"]'); ok("Terre du Milieu" not in T("#sheet"), "choix : sagas de jeux seulement"); tap('[data-act="chooseSaga"]'); page.evaluate("document.querySelector('#backdrop').click()"); w()
    view("collection"); tap(f'[data-act="openGroup"][data-id="{sid["id"]}"]'); tap('[data-act="sagaAddTitle"]'); page.fill("#q", "ragna"); w(700); tap('#results [data-act="gAdd"][data-v="saga"]'); page.evaluate("document.querySelector('#backdrop').click()"); w()
    ok("1 / 2" in T("#cbody"), "saga : 1 sur 2, le manquant apparaît"); shot("10-saga")
    view("shelf"); tap('[data-act="toggleSearch"]'); page.fill("#cq", "dreamcast"); w(); ok(page.locator(".gshelf .c3").count() == 1, "recherche par console"); page.fill("#cq", ""); tap('[data-act="toggleSearch"]')
    tap('[data-act="openSort"]'); ok("Développeur" in T("#sheet") and "4K" not in T("#sheet"), "tris des jeux"); tap('[data-act="setSort"][data-v="format"]'); page.evaluate("document.querySelector('#backdrop').click()"); w()
    tap('.counter'); n = page.locator(".gshelf .c3").count(); ok(0 < n < 6, "tuile d'une console = filtre"); tap('.counter')
    print("Panne de la base de jeux"); DOWN["games"] = True
    tap('[data-act="openAdd"]'); page.fill("#q", "zelda"); w(700); ok("pas encore branchée" in T("#sheet") and "ajouter" in T("#sheet"), "message clair, ajout à la main possible"); page.evaluate("document.querySelector('#backdrop').click()"); w()
    print("Retirer, exporter, retour aux films")
    tid = next(c["id"] for c in db()["copies"].values() if c["format"] == "dc"); page.locator(f'.c3[data-id="{tid}"]').click(); w(); tap('[data-act="editCopy"]'); tap('[data-act="delCopy"]'); ok(tid not in db()["copies"], "jeu retiré")
    page.locator('nav [data-v="settings"]').click(); w()
    with page.expect_download() as dl: tap('[data-act="export"]')
    ex = json.load(open(dl.value.path())); ok(any(e["universe"] == "games" for e in ex["elements"].values()) and len(ex["copies"]) == len(db()["copies"]), "les jeux partent dans l'export")
    page.locator('nav [data-v="collection"]').click(); w(); tap('[data-act="uniSheet"]'); tap('#sheet [data-v="films"]'); ok(page.locator(".gshelf .c3").count() == 2 and "Blu-ray" in T(), "les films sont intacts à l'écran")
    d = db(); w(6500); d = db()
    core = lambda o: {k: v for k, v in o.items() if k not in ("coverRef", "cover")}
    ok(all(core(d["copies"][k]) == core(v) for k, v in films0["copies"].items()) and all(d["editions"][k] == v for k, v in films0["editions"].items()) and all(d["series"][k]["items"] == v["items"] for k, v in films0["series"].items()), "données des films inchangées")
    ok(all(e.get("tmdbId") is None and not e.get("noMatch") for e in d["elements"].values() if e["universe"] == "games"), "aucun jeu n'a été cherché sur TMDB")
    ok(not page.evaluate("window.__FAKE_REJECTS || 0"), "aucune écriture refusée (format Firestore)"); ok(not errors, f"aucune erreur JavaScript {errors}")
    br.close()
print(f"\nTOUT EST BON : {n_ok} vérifications")
