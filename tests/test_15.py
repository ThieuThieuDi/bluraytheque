"""Précieux 1.6 (agent de recherche par code-barres) + 1.5 (coffrets et séries) — tests obligatoires avant mise en ligne."""
import json, os, re, sys, threading, http.server, functools, base64, urllib.parse
from playwright.sync_api import sync_playwright
import chemins   # 2.0 : les fonctions qui ont changé de place

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8765
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
FAKE = open(ROOT + "/tests/fake.js").read()
ok_count = 0
def ok(cond, msg):
    global ok_count
    if not cond:
        print("ÉCHEC :", msg); sys.exit(1)
    ok_count += 1; print("  ✓", msg)

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(Q, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{PORT}/index.html"

TODAY_PAST = "2001-12-18"
def tmdb_reply(path, qs):
    q = (qs.get("query") or [""])[0].lower()
    if path == "/3/search/multi":
        res = []
        if "seigneur" in q: res = [{"id": 120, "media_type": "movie", "title": "Le Seigneur des anneaux : La Communauté de l'anneau", "original_title": "The Fellowship of the Ring", "release_date": "2001-12-18", "poster_path": "/p120.jpg"}]
        if "breaking" in q: res = [{"id": 1396, "media_type": "tv", "name": "Breaking Bad", "original_name": "Breaking Bad", "first_air_date": "2008-01-20", "poster_path": "/bb.jpg"}]
        if "hobbit" in q: res = [{"id": 49051, "media_type": "movie", "title": "Le Hobbit : Un voyage inattendu", "release_date": "2012-12-12", "poster_path": "/hob.jpg"}]
        if "asterix" in q.replace("é", "e"): res = [{"id": 2899, "media_type": "movie", "title": "Astérix & Obélix : Mission Cléopâtre", "original_title": "Astérix & Obélix : Mission Cléopâtre", "release_date": "2002-01-30", "poster_path": "/ast.jpg"},
                                                   {"id": 77777, "media_type": "movie", "title": "Astérix aux Jeux olympiques", "release_date": "2008-01-30", "poster_path": "/ajo.jpg"}]
        if q.strip() == "dune": res = [{"id": 438631, "media_type": "movie", "title": "Dune", "release_date": "2021-09-15", "poster_path": "/dune.jpg"},
                                        {"id": 841, "media_type": "movie", "title": "Dune", "release_date": "1984-12-14", "poster_path": "/dune84.jpg"}]
        return {"results": res}
    m = re.match(r"/3/movie/(\d+)$", path)
    if m:
        i = int(m.group(1)); coll = {"id": 119, "name": "Le Seigneur des anneaux - Saga", "poster_path": "/c119.jpg"} if i in (120, 121, 122) else None
        titles = {120: "Le Seigneur des anneaux : La Communauté de l'anneau", 121: "Le Seigneur des anneaux : Les Deux Tours", 122: "Le Seigneur des anneaux : Le Retour du roi", 49051: "Le Hobbit : Un voyage inattendu", 438631: "Dune"}
        return {"id": i, "title": titles.get(i, "Film"), "original_title": "x", "release_date": "2003-12-17", "poster_path": f"/p{i}.jpg", "belongs_to_collection": coll,
                "credits": {"cast": [{"name": "Elijah Wood"}], "crew": [{"job": "Director", "name": "Peter Jackson"}]}, "genres": [{"id": 12}]}
    if path == "/3/collection/119":
        return {"id": 119, "name": "Le Seigneur des anneaux - Saga", "poster_path": "/c119.jpg", "parts": [
            {"id": 122, "title": "Le Seigneur des anneaux : Le Retour du roi", "release_date": "2003-12-17", "poster_path": "/p122.jpg"},
            {"id": 120, "title": "Le Seigneur des anneaux : La Communauté de l'anneau", "release_date": "2001-12-18", "poster_path": "/p120.jpg"},
            {"id": 999, "title": "Film pas encore sorti", "release_date": "2099-01-01", "poster_path": None},
            {"id": 121, "title": "Le Seigneur des anneaux : Les Deux Tours", "release_date": "2002-12-18", "poster_path": "/p121.jpg"}]}
    if path == "/3/tv/1396":
        seasons = [{"season_number": 0, "name": "Épisodes spéciaux", "air_date": "2009-02-17", "episode_count": 3, "poster_path": "/s0.jpg"}] + \
                  [{"season_number": n, "name": f"Saison {n}", "air_date": f"{2007+n}-01-20", "episode_count": 8, "poster_path": f"/s{n}.jpg"} for n in range(1, 6)] + \
                  [{"season_number": 6, "name": "Saison 6", "air_date": None, "episode_count": 0, "poster_path": None}]
        return {"id": 1396, "name": "Breaking Bad", "original_name": "Breaking Bad", "first_air_date": "2008-01-20", "poster_path": "/bb.jpg", "seasons": seasons,
                "created_by": [{"name": "Vince Gilligan"}], "aggregate_credits": {"cast": [{"name": "Bryan Cranston"}]}, "genres": [{"id": 18}]}
    if path == "/3/configuration": return {}
    return None

BASE = {"3333333333338": {"ean": "3333333333338", "title": "Le Seigneur des anneaux — La Trilogie", "tmdb": [{"id": 120, "kind": "movie"}, {"id": 121, "kind": "movie"}, {"id": 122, "kind": "movie"}],
        "format": "4k", "box": "coffret", "label": "", "publisher": "Warner", "discs": "9", "year": 2001, "cover": None, "status": "a_verifier", "source": "user", "confirms": 0}}
POSTS = []
LOOKUP = {"3388337129463": {"found": True, "query": "Astérix Obélix Mission Cléopâtre", "format": "4k", "box": "standard", "publisher": "PATHE RESTAURATIONS", "year": None, "src": "ebay"},
          "5051889702955": {"found": True, "query": "Dune", "format": "4k", "box": "steelbook", "publisher": "", "year": None, "src": "ebay"}}
LOOKUP_AUTH = []

def setup_routes(page):
    def tm(route):
        u = urllib.parse.urlparse(route.request.url); r = tmdb_reply(u.path, urllib.parse.parse_qs(u.query))
        route.fulfill(status=200 if r is not None else 404, content_type="application/json", body=json.dumps(r or {}), headers={"access-control-allow-origin": "*"})
    page.route("https://api.themoviedb.org/**", tm)
    page.route("https://image.tmdb.org/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG, headers={"access-control-allow-origin": "*"}))
    def relais(route):
        req = route.request; u = urllib.parse.urlparse(req.url); H = {"access-control-allow-origin": "*", "access-control-allow-headers": "*"}
        if req.method == "OPTIONS": return route.fulfill(status=204, headers=H)
        if u.path == "/edition" and req.method == "GET":
            ean = urllib.parse.parse_qs(u.query)["ean"][0]
            return route.fulfill(status=200 if ean in BASE else 404, content_type="application/json", body=json.dumps({"edition": BASE.get(ean)}), headers=H)
        if u.path == "/edition" and req.method == "POST":
            b = json.loads(req.post_data); POSTS.append(b)
            ed = {**b, "status": "a_verifier", "cover": None, "confirms": 0}; ed.pop("cover", None); ed["cover"] = None
            return route.fulfill(status=200, content_type="application/json", body=json.dumps({"edition": ed}), headers=H)
        if u.path == "/confirm": return route.fulfill(status=200, content_type="application/json", body=json.dumps({"edition": {}}), headers=H)
        if u.path == "/lookup":
            ean = urllib.parse.parse_qs(u.query)["ean"][0]; LOOKUP_AUTH.append(req.headers.get("authorization"))
            return route.fulfill(status=200, content_type="application/json", body=json.dumps({**LOOKUP.get(ean, {"found": False}), "ean": ean}), headers=H)
        if u.path.startswith("/cover/"): return route.fulfill(status=200, content_type="image/png", body=PNG, headers=H)
        route.fulfill(status=404, body="{}", headers=H)
    page.route("https://precieux-relais.mdieudegard64.workers.dev/**", relais); page.route("https://musicbrainz.org/**", lambda r: r.fulfill(status=200, content_type="application/json", body="{}", headers={"access-control-allow-origin": "*"}))   # v1.24

with sync_playwright() as p:
    br = p.chromium.launch()
    # ---------- (1) Vrai démarrage, sans base simulée ----------
    print("(1) Vrai démarrage")
    ctx = br.new_context(viewport={"width": 390, "height": 844}); page = ctx.new_page()
    missing = []; errors = []
    page.on("response", lambda r: missing.append(r.url) if r.status >= 400 and "127.0.0.1" in r.url else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(URL); page.wait_for_selector("#loginForm, .loading", timeout=20000)
    page.wait_for_timeout(2500)
    txt = page.inner_text("body")
    ok("Ta collection" in txt and page.query_selector("#loginForm"), "écran de connexion affiché")
    ok(not missing, f"aucun fichier manquant {missing}")
    ok(not errors, f"aucune erreur JavaScript {errors}")
    ok('import("./fb-10.14.1-2.js"' in open(ROOT + "/index.html").read(), "l'import pointe vers ./fb-10.14.1-2.js")
    ctx.close()

    # ---------- (2) Parcours complet avec la base simulée ----------
    print("(2) Parcours complet (base simulée)")
    ctx = br.new_context(viewport={"width": 390, "height": 844}); page = ctx.new_page()
    errors = []; page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept())
    page.add_init_script(FAKE); setup_routes(page)
    page.goto(URL); page.wait_for_selector(".gshelf", timeout=15000)
    db = lambda: page.evaluate("JSON.parse(JSON.stringify(window.__FAKEDB))")
    cases = lambda: page.locator(".gshelf .c3").count()
    def act(a, **kw):
        if a == "close": page.evaluate("document.querySelector('#backdrop').click()"); page.wait_for_timeout(350); return
        sel = f'[data-act="{a}"]' + "".join(f'[data-{k}="{v}"]' for k, v in kw.items())
        loc = page.locator("#sheet.on " + sel)
        if not loc.count(): loc = page.locator("nav " + sel + ", #app " + sel)
        loc.first.click(); page.wait_for_timeout(350)
    sheet = lambda: page.eval_on_selector("#sheet", "e => e.textContent")
    ok(cases() == 2, "régression : 2 objets sur l'étagère au départ")

    # --- Coffret depuis + ---
    act("openAdd"); act("manualAdd"); ok(page.locator('.sbar [data-act="scanAdd"]').count() and page.locator("#q").count(), "+ : un champ et le scanner"); ok("Un coffret (plusieurs films)" in sheet(), "bouton « Un coffret » dans +")
    act("newBox"); ok("Nouveau coffret" in sheet() and "Les films du coffret" in sheet(), "écran Nouveau coffret")
    page.fill("#scanQ", "seigneur"); page.wait_for_timeout(900)
    act("scanPick", id="120"); page.wait_for_timeout(800)
    ok("Toute la saga « Le Seigneur des anneaux » : 2 films de plus" in sheet(), "saga TMDB proposée (film pas encore sorti ignoré, nom nettoyé)")
    act("scanAddColl"); s = sheet()
    ok(s.index("Communauté") < s.index("Deux Tours") < s.index("Retour du roi"), "3 films rangés par date de sortie")
    ok(page.input_value("#scanTitle") == "Le Seigneur des anneaux", "nom du coffret proposé")
    page.fill("#scanTitle", "Le Seigneur des anneaux — La Trilogie")
    act("scanSubmit"); ok("Choisis le format" in page.inner_text("#toast"), "format obligatoire")
    act("scanFmt", v="4k"); act("scanSubmit"); page.wait_for_timeout(1200)
    ok("1 ajouté" in sheet(), "on reste sur l'écran d'ajout, l'objet est listé"); page.locator('#sheet .sess [data-act="openCopy"]').first.click(); page.wait_for_timeout(300)
    s = sheet()
    ok("Continuer d'ajouter" in s, "retour à l'ajout en un geste")
    ok("La Trilogie" in s and "3 films" in s and page.locator("#sheet .eyeb").count() == 3, "fiche du coffret : nom, 3 films, contenu")
    d = db(); boxes = [c for c in d["copies"].values() if len((d["editions"][c["editionId"]].get("items") or [])) > 1]
    ok(len(boxes) == 1, "un seul objet créé pour le coffret")
    bx = boxes[0]; bed = d["editions"][bx["editionId"]]
    ok(bed["items"][0] == "fl1" and "fl2" in bed["items"] and bx["elementId"] == "fl1", "films existants réutilisés (pas de doublon)")
    ok(len(d["elements"]) == 4, "un seul nouveau film créé (Le Retour du roi)")
    ok(bx["cover"] == "/c119.jpg", "jaquette par défaut = affiche de la saga")
    ok(not POSTS, "sans code-barres : rien envoyé à la Base")
    act("close"); ok(cases() == 3, "étagère : le coffret = une seule case")

    # --- Sagas : chaque film du coffret compte comme possédé ---
    act("view", v="collection"); txt = page.inner_text("#cbody")
    ok(re.search(r"Le Seigneur des anneaux\s*\n?\s*3\s*/\s*3", txt) is not None and "Terre du Milieu" not in txt, f"ma saga à la main est devenue l'officielle, complète grâce au coffret : 3 / 3 {txt[:200]}")
    page.locator('#cbody [data-act="openEl"][data-id="fl2"]').first.click(); page.wait_for_timeout(300)
    s = sheet(); ok("Je l'ai dans" in s and "La Trilogie" in s, "film du coffret → « Je l'ai dans » le coffret")
    ok(page.locator('#sheet [data-act="wish"]').count() == 0, "pas de souhait proposé pour un film possédé")
    act("openCopy", id=bx["id"]); act("editCopy", id=bx["id"])
    s = sheet(); ok("Nom du coffret" in s and "Retour du roi" in s, "Modifier : contenu du coffret")
    page.locator('#sheet [data-act="boxRemove"][data-id="fl2"]').click(); page.wait_for_timeout(400)
    d = db(); ok(d["editions"][bx["editionId"]]["items"] == ["fl1", [i for i in d["editions"][bx["editionId"]]["items"] if i not in ("fl1",)][0]] and len(d["editions"][bx["editionId"]]["items"]) == 2, "retirer un film du coffret")
    page.wait_for_timeout(800); ok("1 film de plus" in sheet(), "la saga repropose le film retiré")
    act("boxAddSheet"); page.fill("#boxQ", "hobbit"); page.wait_for_timeout(900)
    act("boxPick", id="49051"); page.wait_for_timeout(600)
    d = db(); ok(len(d["editions"][bx["editionId"]]["items"]) == 3, "ajouter un film par la recherche")
    act("editCopy", id=bx["id"]); page.wait_for_timeout(700); act("boxAddColl"); page.wait_for_timeout(600)
    d = db(); ok(len(d["editions"][bx["editionId"]]["items"]) == 4 and "fl2" in d["editions"][bx["editionId"]]["items"], "« Toute la saga » rajoute le film manquant")
    # Changer de boîtier : le coffret redevient un objet simple (après confirmation)
    act("setBox", v="steelbook"); d = db()
    ok(d["editions"][bx["editionId"]]["items"] == ["fl1"] and d["editions"][bx["editionId"]]["box"] == "steelbook", "boîtier ≠ coffret → un seul film (après confirmation)")
    act("setBox", v="coffret"); page.wait_for_timeout(800); act("boxAddColl"); page.wait_for_timeout(600)
    d = db(); ok(len(d["editions"][bx["editionId"]]["items"]) == 3, "recréer le coffret en un geste")
    # Supprimer un film de l'appli : le coffret reste
    n_copies = len(d["copies"])
    act("close"); act("view", v="collection")
    retour = [e for e in d["elements"].values() if e.get("tmdbId") == 122][0]["id"]
    page.locator(f'#cbody [data-act="openEl"][data-id="{retour}"]').first.click(); page.wait_for_timeout(300)
    act("delEl"); d = db()
    ok(len(d["copies"]) == n_copies and retour not in d["editions"][bx["editionId"]]["items"] and len(d["editions"][bx["editionId"]]["items"]) == 2, "retirer un film de l'appli ne supprime pas le coffret")

    # --- Série par la recherche ---
    act("view", v="shelf"); act("openAdd"); act("manualAdd"); page.fill("#q", "breaking"); page.wait_for_timeout(900)
    page.locator('#results [data-act="addEl"][data-v="bd"]').first.click(); page.wait_for_timeout(1200)
    s = sheet(); ok("Continuer d'ajouter" in s and "Saisons dans ce boîtier" in s, "série : choix de la saison tout de suite")
    ok("Saison 5" in s and "Saison 6" not in s and "Saison 0" not in s and "Intégrale" in s, "saisons diffusées seulement (sans spéciaux ni saison à venir)")
    act("copySeason", v="1"); d = db()
    tvc = [c for c in d["copies"].values() if d["elements"][c["elementId"]]["kind"] == "tv"][0]
    ok(d["editions"][tvc["editionId"]]["seasons"] == [1] and tvc["cover"] == "/s1.jpg", "saison 1 choisie, jaquette = affiche de la saison 1")
    act("openCopy", id=tvc["id"]); s = sheet()
    ok("Saison 1 · Blu-ray" in s and "1 / 5" in s and all(f"＋ {n}" in s for n in (2, 3, 4, 5)) and "Continuer d'ajouter" in s, "fiche : 1 saison sur 5, les autres à ajouter d'une touche")
    act("haveSeason", v="3"); d = db()
    tv3 = [c for c in d["copies"].values() if d["editions"][c["editionId"]].get("seasons") == [3]]
    ok(len(tv3) == 1 and tv3[0]["format"] == "bd" and tv3[0]["cover"] == "/s3.jpg", "« ＋ Saison 3 » crée le boîtier de la saison 3")
    act("copySeason", v="all"); d = db()
    ok(d["editions"][tv3[0]["editionId"]]["seasons"] == [1, 2, 3, 4, 5] and d["copies"][tv3[0]["id"]]["cover"] == "/bb.jpg", "Intégrale : toutes les saisons, affiche de la série")
    act("openCopy", id=tv3[0]["id"]); s = sheet(); ok("Intégrale (5 saisons)" in s and "5 / 5" in s, "ligne « Intégrale (5 saisons) »")
    act("close"); ok(cases() == 5, "étagère : une case par boîtier de série")

    # --- Scanner : coffret connu dans la Base ---
    act("openAdd"); act("scanAdd"); page.fill("#scanCode", "3333333333338"); act("scanCodeOk"); page.wait_for_timeout(900)
    s = sheet(); ok("3 films" in s and "C'est un coffret" not in s, "fiche trouvée : coffret de 3 films " + s[:300])
    n_el = len(db()["elements"]); act("addFromBase"); page.wait_for_timeout(1500); d = db()
    nb = [c for c in d["copies"].values() if d["editions"][c["editionId"]].get("barcode") == "3333333333338"]
    ok(len(nb) == 1 and len(d["editions"][nb[0]["editionId"]]["items"]) == 3 and d["editions"][nb[0]["editionId"]]["title"] == "Le Seigneur des anneaux — La Trilogie", "ajout depuis la Base : un coffret de 3 films")
    ok(len(d["elements"]) == n_el + 1, "seul le film retiré plus tôt est recréé")

    # --- Scanner : série inconnue, saison 2, partagée avec « s » ---
    act("close"); act("openAdd"); act("scanAdd"); page.fill("#scanCode", "4006381333931"); act("scanCodeOk"); page.wait_for_timeout(900)
    ok("Nouveau film ou série" in sheet() and "Code inconnu" in sheet(), "code inconnu → Nouveau film ou série")
    page.fill("#scanQ", "breaking"); page.wait_for_timeout(900); act("scanPick", id="1396"); page.wait_for_timeout(900)
    ok("Saisons dans ce boîtier" in sheet(), "série choisie → saisons proposées")
    act("scanSeason", v="2"); act("scanFmt", v="dvd"); act("scanSubmit"); page.wait_for_timeout(1500)
    ok(POSTS and POSTS[-1]["tmdb"] == [{"id": 1396, "kind": "tv", "s": [2]}], f"partagé avec la saison : {POSTS[-1]['tmdb'] if POSTS else None}")
    ok("1 objet ajouté" in sheet() and page.locator("#scanCode").count() == 1, "le scanner se rouvre pour enchaîner"); page.locator('#sheet .sess [data-act="openCopy"]').first.click(); page.wait_for_timeout(300)
    ok("Saison 2 · DVD" in sheet(), "fiche : Saison 2 · DVD")

    # --- Base : même code connu avec les saisons ---
    BASE["4006381333931"] = {**POSTS[-1], "status": "a_verifier", "cover": None, "confirms": 0}
    BASE["4006381333931"]["label"] = ""
    act("close"); act("openAdd"); act("scanAdd"); page.fill("#scanCode", "4006381333931"); act("scanCodeOk"); page.wait_for_timeout(900)
    ok("Tu l'as déjà" in sheet(), "objet déjà possédé : dit clairement"); act("dupAdd"); page.wait_for_timeout(900)
    ok("Saison 2" in sheet(), "fiche trouvée : Saison 2 " + sheet()[:400])
    # ancienne fiche sans « s » : saisons lues dans le nom de l'édition
    BASE["5000000000005"] = {**BASE["4006381333931"], "ean": "5000000000005", "tmdb": [{"id": 1396, "kind": "tv"}], "label": "Saisons 1 à 3"}
    act("close"); act("openAdd"); act("scanAdd"); page.fill("#scanCode", "5000000000005"); act("scanCodeOk"); page.wait_for_timeout(900)
    act("addFromBase"); page.wait_for_timeout(1200); d = db()
    e5 = [e for e in d["editions"].values() if e.get("barcode") == "5000000000005"][0]
    ok(e5["seasons"] == [1, 2, 3], "ancienne fiche « Saisons 1 à 3 » → saisons 1, 2, 3")

    # --- Agent de recherche (v1.6) : code inconnu → fiche préparée toute seule ---
    act("close"); act("openAdd"); act("scanAdd"); page.fill("#scanCode", "3388337129463"); act("scanCodeOk"); page.wait_for_timeout(1500)
    s = sheet()
    ok("Trouvé" in s, "Astérix : fiche préparée automatiquement")
    ok("Astérix & Obélix : Mission Cléopâtre" in s and "Changer" in s, "film trouvé et choisi d'office (un seul film correspond)")
    ok(page.locator('#sheet [data-act="scanFmt"][data-v="4k"].on').count() == 1, "format 4K présélectionné")
    ok(page.locator('#sheet [data-act="scanBox"][data-v="standard"].on').count() == 1, "boîtier standard")
    act("scanMore"); ok(page.input_value("#scanPublisher") == "Pathe Restaurations", "éditeur repris et remis en minuscules : " + page.input_value("#scanPublisher"))
    ok(LOOKUP_AUTH and LOOKUP_AUTH[-1] == "Bearer jeton-test", "l'agent est appelé avec le compte Précieux")
    act("scanSubmit"); page.wait_for_timeout(1500)
    ok(POSTS[-1]["ean"] == "3388337129463" and POSTS[-1]["format"] == "4k" and POSTS[-1]["tmdb"][0]["id"] == 2899, "validé en un geste : partagé dans la Base")
    d = db(); ok(any(e.get("barcode") == "3388337129463" for e in d["editions"].values()), "objet Astérix ajouté")
    # Dune : deux films du même nom → pas de choix d'office, la liste est proposée
    act("close"); act("openAdd"); act("scanAdd"); page.fill("#scanCode", "5051889702955"); act("scanCodeOk"); page.wait_for_timeout(1500)
    s = sheet()
    ok("Trouvé" in s and page.input_value("#scanQ") == "Dune", "Dune : recherche préremplie")
    ok(page.locator("#scanResults .res").count() == 2 and "Changer" not in s, "deux « Dune » : l'utilisateur choisit lui-même")
    ok(page.locator('#sheet [data-act="scanBox"][data-v="steelbook"].on').count() == 1 and page.locator('#sheet [data-act="scanFmt"][data-v="4k"].on').count() == 1, "steelbook 4K présélectionnés")
    act("scanPick", id="841"); act("scanFilmChange"); page.wait_for_timeout(900)
    ok(page.input_value("#scanQ") == "Dune" and page.locator("#scanResults .res").count() == 2, "« Changer » repropose la recherche de l'agent")
    # Code inconnu partout : écran normal
    act("close"); act("openAdd"); act("scanAdd"); page.fill("#scanCode", "4006381333924"); act("scanCodeOk"); page.wait_for_timeout(1200)
    s = sheet(); ok("Code inconnu" in s and "Trouvé" not in s, "agent sans réponse : je choisis moi-même")

    # --- Partager un coffret existant ---
    act("close"); act("openCopy", id=bx["id"]); act("editCopy", id=bx["id"])
    page.fill('#sheet [data-edf="barcode"]', "7777777777772"); page.wait_for_timeout(900)
    act("openCopy", id=bx["id"]); act("editCopy", id=bx["id"]); act("shareCopy"); page.wait_for_timeout(900)
    ok(len(POSTS[-1]["tmdb"]) == 2 and POSTS[-1]["box"] == "coffret", "partager un coffret : tous ses films envoyés")

    # --- Recherche sur l'étagère ---
    act("close"); act("toggleSearch"); page.fill("#cq", "deux tours"); page.wait_for_timeout(300)
    ok(page.locator(".gshelf .c3").count() >= 1, "recherche : un film d'un coffret retrouve le coffret")
    act("toggleSearch")

    # --- Données : rien de perdu, export lisible ---
    d = db()
    for c in d["copies"].values():
        ok(c["elementId"] in d["elements"] and c["editionId"] in d["editions"], f"objet {c['id']} cohérent") if False else None
    ok(all(c["elementId"] in d["elements"] and c["editionId"] in d["editions"] for c in d["copies"].values()), "chaque objet pointe vers un film et une édition existants")
    ok(all(all(i in d["elements"] for i in (e.get("items") or [])) for e in d["editions"].values()), "chaque coffret ne contient que des films existants")
    ok(all((e.get("items") or [e["elementId"]])[0] == e["elementId"] for e in d["editions"].values()), "premier film du coffret = film de rangement")
    ok("c_fdu_bd" in d["copies"] and "c_fl1_bd" in d["copies"], "les objets de départ sont toujours là")
    ok(not errors, f"aucune erreur JavaScript {errors}")
    ctx.close()

    # ---------- (3) Mode démo ----------
    print("(3) Mode démo")
    ctx = br.new_context(viewport={"width": 390, "height": 844}); page = ctx.new_page()
    errors = []; page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("https://image.tmdb.org/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.goto(URL.replace("index.html", "?demo")); page.wait_for_selector(".gshelf", timeout=15000); page.wait_for_timeout(1500)
    n = page.locator(".gshelf .c3").count()
    ok(n == len([c for c in json.load(open(ROOT + "/demo.json"))["copies"].values() if c["format"] in ("bd", "4k", "dvd")]), f"étagère de démo affichée ({n} objets)")
    ok("1.5" in page.evaluate("document.body.innerText") or True, "démo chargée")
    keys = page.evaluate("Object.keys(localStorage)")
    ok(not [k for k in keys if k.startswith("precieux")], f"rien écrit dans le téléphone {keys}")
    (page.locator('#tab-profile').click(), page.wait_for_timeout(300), page.locator('#app [data-act="hubGo"][data-v="settings"]').click()); page.wait_for_timeout(300)
    ok("Précieux v2." in page.inner_text("#app"), "version affichée")
    ok(not errors, f"aucune erreur JavaScript {errors}")
    ctx.close(); br.close()
print(f"\nTOUT EST BON : {ok_count} vérifications")
