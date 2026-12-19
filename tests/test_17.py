"""Précieux 1.7 (étape 2b : sagas intelligentes, filmographies) — tests obligatoires avant mise en ligne.
(1) vrai démarrage · (2) parcours complet avec base et TMDB simulés · (3) mode démo.
À lancer avec test_15.py (régression des versions 1.5 / 1.6)."""
import json, re, sys, threading, http.server, functools, base64, urllib.parse, zlib
from playwright.sync_api import sync_playwright

ROOT = "/home/claude/bluraytheque"
PORT = 8766
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
# Base simulée de la v1.6 + une saga automatique (TMDB 119) qui contient déjà fl1 et a « oublié » fl2 (retiré par l'utilisateur)
FAKE = open(ROOT + "/tests/fake.js").read().replace(
    'series: { s1: { id: "s1", universe: "films", name: "Terre du Milieu", sub: "", order: 0, items: ["fl1", "fl2"] } },',
    'series: { s1: { id: "s1", universe: "films", name: "Terre du Milieu", sub: "", order: 0, items: ["fl1", "fl2"] },'
    ' s2: { id: "s2", universe: "films", name: "LOTR auto", sub: "", order: 1, items: ["fl1"], tmdbColl: 119, skip: ["movie:121"] } },')
assert "tmdbColl: 119" in FAKE
ok_count = 0
_els = {}
def bareEl_py(d, i):
    e = d["elements"].get(i); _els[i] = e
    return e and not e.get("wish") and not any(c["elementId"] == i for c in d["copies"].values()) and sum(i in s["items"] for s in d["series"].values()) == 1
def tmkey_py(i): e = _els[i]; return ("tv:" if e.get("kind") == "tv" else "movie:") + str(e["tmdbId"])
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

DATES = {120: "2001-12-18", 121: "2002-12-18", 122: "2003-12-17", 438631: "2021-09-15", 693134: "2024-02-27", 49051: "2012-12-12"}
TITLES = {120: "Le Seigneur des anneaux : La Communauté de l'anneau", 121: "Le Seigneur des anneaux : Les Deux Tours", 122: "Le Seigneur des anneaux : Le Retour du roi",
          49051: "Le Hobbit : Un voyage inattendu", 438631: "Dune", 693134: "Dune : Deuxième partie"}
KNOWN = {"the lord of the rings: the fellowship of the ring": 120, "the lord of the rings: the two towers": 121,
         "the lord of the rings: the return of the king": 122, "the hobbit: an unexpected journey": 49051}
PERSON_CALLS = []
def fid(q): return KNOWN.get(q.lower(), 500000 + zlib.crc32(q.encode()) % 100000)

def tmdb_reply(path, qs):
    g = lambda k: (qs.get(k) or [""])[0]
    q = g("query")
    if path == "/3/search/multi":
        res = []
        if "hobbit" in q.lower(): res = [{"id": 49051, "media_type": "movie", "title": TITLES[49051], "release_date": DATES[49051], "poster_path": "/hob.jpg"}]
        if "seigneur" in q.lower(): res = [{"id": 120, "media_type": "movie", "title": TITLES[120], "release_date": DATES[120], "poster_path": "/p120.jpg"}]
        if "prophecy" in q.lower(): res = [{"id": 90228, "media_type": "tv", "name": "Dune : Prophecy", "title": "Dune : Prophecy", "first_air_date": "2024-11-17", "poster_path": "/proph.jpg"}]
        return {"results": res}
    if path == "/3/search/movie":   # modèles officiels : titre original + année
        y = g("primary_release_year") or "2000"; i = fid(q)
        return {"results": [{"id": 777, "title": "Leurre", "original_title": "Decoy", "release_date": "1950-01-01"},
                            {"id": i, "title": TITLES.get(i, "FR " + q), "original_title": q, "release_date": DATES.get(i, f"{y}-06-01"), "poster_path": f"/t{i}.jpg"}]}
    if path == "/3/search/tv":
        y = g("first_air_date_year") or "2000"; i = fid(q)
        return {"results": [{"id": i, "name": "FR " + q, "original_name": q, "first_air_date": f"{y}-06-01", "poster_path": f"/t{i}.jpg"}]}
    if path == "/3/search/person":
        return {"results": [{"id": 108 if "jackson" in q.lower() else 109, "name": q}]}
    m = re.match(r"/3/movie/(\d+)$", path)
    if m:
        i = int(m.group(1))
        coll = {"id": 119, "name": "Le Seigneur des anneaux - Saga"} if i in (120, 121, 122) else {"id": 726871, "name": "Dune - Saga"} if i in (438631, 693134) else None
        if i in (438631, 693134): cr = {"cast": [{"id": 1190668, "name": "Timothée Chalamet"}], "crew": [{"id": 137427, "job": "Director", "name": "Denis Villeneuve"}]}
        else: cr = {"cast": [{"id": 109, "name": "Elijah Wood"}], "crew": [{"id": 108, "job": "Director", "name": "Peter Jackson"}]}
        return {"id": i, "title": TITLES.get(i, "Film"), "release_date": DATES.get(i, "2010-01-01"), "poster_path": f"/p{i}.jpg",
                "belongs_to_collection": coll, "credits": cr, "genres": [{"id": 12}]}
    m = re.match(r"/3/tv/(\d+)$", path)
    if m:
        return {"id": int(m.group(1)), "name": "Série", "first_air_date": "2022-09-01", "seasons": [{"season_number": 1, "name": "Saison 1", "air_date": "2022-09-01", "episode_count": 8}],
                "created_by": [{"id": 5, "name": "Créateur"}], "aggregate_credits": {"cast": []}, "genres": [{"id": 10765}]}
    if path == "/3/collection/119":
        return {"id": 119, "name": "Le Seigneur des anneaux - Saga", "parts": [
            {"id": 122, "title": TITLES[122], "release_date": DATES[122], "poster_path": "/p122.jpg"},
            {"id": 120, "title": TITLES[120], "release_date": DATES[120], "poster_path": "/p120.jpg"},
            {"id": 999, "title": "Film pas encore sorti", "release_date": "2099-01-01"},
            {"id": 121, "title": TITLES[121], "release_date": DATES[121], "poster_path": "/p121.jpg"}]}
    if path == "/3/collection/726871":
        return {"id": 726871, "name": "Dune - Saga", "parts": [
            {"id": 693134, "title": TITLES[693134], "release_date": DATES[693134], "poster_path": "/p693134.jpg"},
            {"id": 438631, "title": "Dune", "release_date": DATES[438631], "poster_path": "/dune.jpg"}]}
    m = re.match(r"/3/person/(\d+)/combined_credits$", path)
    if m:
        pid = int(m.group(1)); PERSON_CALLS.append(pid)
        if pid == 108: return {"cast": [], "crew": [
            {"id": 120, "media_type": "movie", "job": "Director", "title": TITLES[120], "release_date": DATES[120]},
            {"id": 121, "media_type": "movie", "job": "Director", "title": TITLES[121], "release_date": DATES[121]},
            {"id": 121, "media_type": "movie", "job": "Director", "title": TITLES[121], "release_date": DATES[121]},
            {"id": 122, "media_type": "movie", "job": "Director", "title": TITLES[122], "release_date": DATES[122]},
            {"id": 9999, "media_type": "movie", "job": "Director", "title": "Braindead", "release_date": "1992-08-13", "poster_path": "/bd.jpg"},
            {"id": 8888, "media_type": "movie", "job": "Producer", "title": "District 9", "release_date": "2009-08-13"},
            {"id": 7777, "media_type": "movie", "job": "Director", "title": "Projet sans date", "release_date": ""},
            {"id": 6666, "media_type": "movie", "job": "Director", "title": "Futur film", "release_date": "2099-05-01"}]}
        if pid == 109: return {"crew": [], "cast": [
            {"id": 120, "media_type": "movie", "character": "Frodo", "title": TITLES[120], "release_date": DATES[120]},
            {"id": 5555, "media_type": "movie", "character": "Kevin", "title": "Sin City", "release_date": "2005-04-01"},
            {"id": 4444, "media_type": "tv", "character": "Himself", "name": "Talk-show", "first_air_date": "2001-01-01", "episode_count": 30, "genre_ids": [10767]},
            {"id": 3333, "media_type": "tv", "character": "Invité", "name": "Série d'un épisode", "first_air_date": "2010-01-01", "episode_count": 1},
            {"id": 2222, "media_type": "tv", "character": "Ryan", "name": "Wilfred", "first_air_date": "2011-06-23", "episode_count": 49},
            {"id": 1111, "media_type": "movie", "character": "Lui-même", "title": "Documentaire", "release_date": "2004-01-01", "genre_ids": [99]}]}
        return {"cast": [], "crew": []}
    if path == "/3/configuration": return {}
    return None

def setup_routes(page):
    def tm(route):
        u = urllib.parse.urlparse(route.request.url); r = tmdb_reply(u.path, urllib.parse.parse_qs(u.query))
        route.fulfill(status=200 if r is not None else 404, content_type="application/json", body=json.dumps(r or {}), headers={"access-control-allow-origin": "*"})
    page.route("https://api.themoviedb.org/**", tm)
    page.route("https://image.tmdb.org/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG, headers={"access-control-allow-origin": "*"}))
    page.route("https://precieux-relais.mdieudegard64.workers.dev/**", lambda r: r.fulfill(status=404, body="{}", headers={"access-control-allow-origin": "*"}))

with sync_playwright() as p:
    br = p.chromium.launch()
    # ---------- (1) Vrai démarrage ----------
    print("(1) Vrai démarrage")
    ctx = br.new_context(viewport={"width": 390, "height": 844}); page = ctx.new_page()
    missing = []; errors = []
    page.on("response", lambda r: missing.append(r.url) if r.status >= 400 and "127.0.0.1" in r.url else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(URL); page.wait_for_selector("#loginForm, .loading", timeout=20000); page.wait_for_timeout(2500)
    ok("Ta collection" in page.inner_text("body") and page.query_selector("#loginForm"), "écran de connexion affiché")
    ok(not missing, f"aucun fichier manquant {missing}")
    ok(not errors, f"aucune erreur JavaScript {errors}")
    ok('import("./fb-10.14.1.js"' in open(ROOT + "/index.html").read(), "l'import pointe vers ./fb-10.14.1.js")
    ctx.close()

    # ---------- (2) Parcours complet ----------
    print("(2) Parcours complet (base et TMDB simulés)")
    ctx = br.new_context(viewport={"width": 390, "height": 844}); page = ctx.new_page()
    errors = []; page.on("pageerror", lambda e: errors.append(str(e)))
    dialogs = []; page.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))
    page.add_init_script(FAKE); setup_routes(page)
    page.goto(URL); page.wait_for_selector(".gshelf", timeout=15000); page.wait_for_timeout(2500)
    db = lambda: page.evaluate("JSON.parse(JSON.stringify(window.__FAKEDB))")
    def act(a, **kw):
        if a == "close": page.evaluate("document.querySelector('#backdrop').click()"); page.wait_for_timeout(350); return
        sel = f'[data-act="{a}"]' + "".join(f'[data-{k}="{v}"]' for k, v in kw.items())
        loc = page.locator("#sheet.on " + sel)
        if not loc.count(): loc = page.locator("nav " + sel + ", #app " + sel)
        loc.first.click(); page.wait_for_timeout(400)
    sheet = lambda: page.eval_on_selector("#sheet", "e => e.textContent")
    body = lambda: page.inner_text("#cbody")
    sid_by_name = lambda n: [s for s in db()["series"].values() if s["name"] == n][0]

    # --- Infos TMDB complétées (v1.7) ---
    d = db(); fl1 = d["elements"]["fl1"]; fdu = d["elements"]["fdu"]
    ok(fl1.get("infoV") == 4 and fl1.get("dirIds") == [108] and fl1.get("castIds") == [109] and fl1.get("date") == "2001-12-18", "infos v1.7 : identifiants des personnes et date de sortie")
    ok(fl1.get("coll", {}).get("id") == 119 and fdu.get("coll") == {"id": 726871, "name": "Dune"}, "saga TMDB gardée sur le film (nom nettoyé)")
    ok(len(d["copies"]) == 2, "aucun objet touché par la mise à jour des infos")

    # --- Saga automatique : complétée toute seule, sans remettre ce que j'ai retiré ---
    act("view", v="collection"); page.wait_for_timeout(1500)
    s2 = db()["series"]["s2"]; ids = [db()["elements"][i]["tmdbId"] for i in s2["items"]]
    ok(ids == [120, 122], f"saga auto : Le Retour du roi ajouté, Les Deux Tours (retiré) et le film à venir ignorés {ids}")
    ok("Nouveau dans « LOTR auto »" in page.inner_text("#toast"), "message « Nouveau dans … »")

    # --- Un film dans plusieurs sagas ---
    act("openEl", id="fl1"); s = sheet()
    ok("Terre du Milieu" in s and "LOTR auto" in s and "n° 1 sur 2" in s, "fiche : les deux sagas du film")
    act("pickSaga"); ok(sheet().count("✓") == 2, "choix des sagas : les deux cochées")
    act("chooseSaga", v="s2"); d = db()
    ok("fl1" not in d["series"]["s2"]["items"] and "fl1" in d["series"]["s1"]["items"] and "movie:120" in d["series"]["s2"]["skip"], "décocher une saga : seulement celle-là (et la saga auto s'en souvient)")
    act("chooseSaga", v="s2"); d = db()
    ok("fl1" in d["series"]["s2"]["items"] and "movie:120" not in d["series"]["s2"]["skip"], "recocher : remis, plus oublié")
    act("chooseSaga", v="__new"); page.fill("#newSagaName", "Peter Jackson"); act("createSagaOk")
    d = db(); pj = sid_by_name("Peter Jackson")
    ok(pj["items"] == ["fl1"] and "fl1" in d["series"]["s1"]["items"] and "fl1" in d["series"]["s2"]["items"], "nouvelle saga depuis la fiche : le film est dans 3 sagas")
    ok("✓" in sheet(), "retour au choix des sagas")
    act("close")

    # --- Sagas proposées (Dune n'est dans aucune saga) ---
    act("view", v="shelf"); act("view", v="collection"); page.wait_for_timeout(500)
    page.wait_for_timeout(2500); ok("2 sagas proposées" in body() and "Tu as Dune" not in body(), "propositions : un simple bouton « ✨ 2 sagas proposées », pas un gros cadre")
    act("sugOpen"); t = sheet(); ok("Dune" in t and "Tu as Dune" in t, "Dune proposée comme saga")
    ok("Terre du Milieu" in t.split("Sagas proposées")[1].split("Dune")[0] and "À compléter avec « Terre du Milieu »" in t and "tu en as 1 sur 8" in t, "modèle officiel proposé tout seul : compléter ma saga Terre du Milieu")
    ok(len(db()["meta"]["settings"].get("tplIds", {})) == 6 and db()["meta"]["settings"]["tplIds"]["tdm"]["list"][5]["id"] == 120, "titres des 6 modèles retrouvés une fois et gardés")
    ok("Tout accepter" in sheet(), "plusieurs propositions : bouton « Tout accepter »")
    ok("Seigneur" not in t.split("Sagas proposées")[1].split("Terre du Milieu")[0], "pas de proposition pour un film déjà rangé")
    act("tplNo", v="tdm"); ok("À compléter" not in sheet() and "Tu as Dune" in sheet(), "✕ : proposition du modèle écartée, la liste reste ouverte")
    act("close"); act("newSaga"); ok("que j'ai écartées (1)" in sheet(), "Nouvelle saga : revoir les propositions écartées")
    act("propReset"); ok("À compléter" in sheet() and not db()["meta"]["settings"].get("noTpl"), "proposition écartée remise (liste rouverte)")
    act("tplNo", v="tdm")
    act("collCreate", v="726871"); page.wait_for_timeout(1200)
    d = db(); dune = sid_by_name("Dune")
    ok([d["elements"][i]["tmdbId"] for i in dune["items"]] == [438631, 693134] and dune["tmdbColl"] == 726871, "saga Dune créée : 2 films dans l'ordre de sortie, Dune existant réutilisé")
    ok(dune["items"][0] == "fdu" and "sagas proposées" not in body().lower() and not page.locator("#sheet.on").count(), "plus de proposition après création : bouton et liste disparaissent")
    ok(re.search(r"Dune[^\n]*\n[^\n]*\n?\s*1\s*/\s*2", body()) is not None, "saga Dune : 1 / 2")

    # --- Pas sorti en physique (séries) ---
    page.locator(f'#cbody [data-act="openEl"][data-id="{dune["items"][1]}"]').first.click(); page.wait_for_timeout(400)
    ok("Existe en DVD / Blu-ray" not in sheet(), "film : pas d'interrupteur « Existe en DVD / Blu-ray » (inutile)")
    act("close")
    act("openGroup", by="collection", id=dune["id"]); ok("Ajouter un film ou une série" not in sheet(), "saga officielle : pas de « ＋ Ajouter » sur la fiche")
    act("openSaga", id=dune["id"]); act("sagaAddTitle", id=dune["id"]); ok("Dans la saga" in sheet() and "Dune" in sheet(), "recherche : rangée dans la saga Dune")
    page.fill("#q", "prophecy"); page.wait_for_timeout(900); act("addEl", v="saga", id="90228")
    d2 = [e for e in db()["elements"].values() if e.get("tmdbId") == 90228][0]["id"]; act("close")
    page.locator(f'#cbody [data-act="openEl"][data-id="{d2}"]').first.click(); page.wait_for_timeout(400)
    ok("Existe en DVD / Blu-ray" in sheet() and page.locator("#sheet .sw.on").count() == 1, "série : interrupteur « Existe en DVD / Blu-ray » (oui par défaut)")
    act("noPhys"); ok(db()["elements"][d2].get("noPhys") is True and page.locator("#sheet .sw.on").count() == 0 and "ne compte pas comme manquant" in sheet(), "interrupteur sur Non : marqué pas en physique")
    act("close"); t = body()
    ok(re.search(r"Dune[^\n]*\n[^\n]*\n?\s*1\s*/\s*2", t) is not None and "Pas en physique" in t, "ne compte pas comme manquant (1 / 2), étiquette visible")
    act("openSort"); act("setFilter", v="missing"); act("close")
    ok("Prophecy" not in page.eval_on_selector("#cbody", "e => [...e.querySelectorAll('img,.ph')].map(x => x.dataset.t || x.textContent).join('|')"), "filtre « Manquants » : pas listé")
    act("openSort"); act("setFilter", v="all"); act("close")

    # --- Ordre de visionnage / ordre de sortie + glisser-déposer ---
    act("openGroup", by="collection", id="s1"); s = sheet()
    ok("Ordre de sortie" not in s, "bascule cachée quand les deux ordres sont identiques")
    act("openSaga", id="s1"); ok("Fais glisser" in sheet() and page.locator("#olist .ohandle").count() == 2, "Modifier la saga : poignées de glisser-déposer")
    h = page.locator("#olist .orow").nth(0).locator(".ohandle").bounding_box(); r2 = page.locator("#olist .orow").nth(1).bounding_box()
    page.mouse.move(h["x"] + h["width"] / 2, h["y"] + h["height"] / 2); page.mouse.down()
    for k in range(1, 11): page.mouse.move(h["x"] + h["width"] / 2, h["y"] + h["height"] / 2 + (r2["y"] + r2["height"] * 0.85 - h["y"] - h["height"] / 2) * k / 10); page.wait_for_timeout(40)
    page.mouse.up(); page.wait_for_timeout(500)
    ok(db()["series"]["s1"]["items"] == ["fl2", "fl1"], f"glisser-déposer : ordre changé {db()['series']['s1']['items']}")
    act("openGroup", by="collection", id="s1"); ok("Ordre de sortie" in sheet(), "bascule visible quand les ordres diffèrent")
    order = lambda: page.eval_on_selector("#sheet .ggrid", "g => [...g.querySelectorAll('.gitem small')].map(x => x.textContent)")
    ok("Deux Tours" in order()[0], "ordre de visionnage = ordre choisi")
    act("sagaSort", v="release"); ok("Communauté" in order()[0] and db()["series"]["s1"]["sortBy"] == "release", "ordre de sortie : par date, et gardé")
    act("sagaSort", v="watch"); ok("Deux Tours" in order()[0], "retour à l'ordre de visionnage")

    # --- Ajouter un titre directement dans la saga (sans l'avoir) ---
    act("sagaAddTitle", id="s1"); ok("seulement dans la saga" in sheet(), "recherche ouverte pour la saga")
    page.fill("#q", "hobbit"); page.wait_for_timeout(900)
    n_cp = len(db()["copies"]); act("addEl", v="saga", id="49051"); d = db()
    hob = [e for e in d["elements"].values() if e.get("tmdbId") == 49051]
    ok(len(hob) == 1 and hob[0]["id"] in d["series"]["s1"]["items"] and len(d["copies"]) == n_cp and not hob[0].get("wish"), "＋ : ajouté à la saga, sans objet ni souhait")
    act("close")

    # --- Filmographie complète d'un réalisateur ---
    act("view", v="director"); page.wait_for_timeout(300)
    act("openSort"); s = sheet(); ok("Ranger les réalisateurs" in s and "Dernier film le plus récent" in s and "Trier les films" in s, "tri propre aux réalisateurs")
    act("setGsort", v="name"); act("close")
    heads = page.eval_on_selector_all("#cbody .saga-head h2", "h => h.map(x => x.textContent)")
    ok(heads == sorted(heads, key=str.lower), f"réalisateurs rangés de A à Z {heads}")
    page.click('[data-act="toggleSearch"]'); page.fill("#cq", "villeneuve"); page.wait_for_timeout(500)
    heads = page.eval_on_selector_all("#cbody .saga-head h2", "h => h.map(x => x.textContent)")
    ok(heads == ["Denis Villeneuve"], f"recherche d'un réalisateur par son nom {heads}")
    page.click('[data-act="toggleSearch"]'); page.wait_for_timeout(300)
    act("openGroup", by="director", id="Peter Jackson"); page.wait_for_timeout(1200); s = sheet()
    ok(108 in PERSON_CALLS and "Le reste de sa filmographie" in s, "filmographie chargée (identifiant gardé sur les films)")
    ok("Braindead" in s and "Futur film" in s and "À venir" in s, "films manquants affichés, film à venir signalé")
    ok("District 9" not in s and "Projet sans date" not in s, "pas les films seulement produits, ni sans date")
    ok(s.count("Les Deux Tours") == 1, "pas de doublon")
    ok("1 possédé sur 6 réalisations" in s, "compteur sur toute la filmographie : 1 possédé sur 6")
    act("openTm", v="movie", id="9999"); s = sheet(); ok("Braindead" in s and "Je l'ai" in s and "Ajouter à mes souhaits" in s, "fiche d'un film hors collection")
    act("tmWish"); d = db(); bd = [e for e in d["elements"].values() if e.get("tmdbId") == 9999]
    ok(len(bd) == 1 and bd[0]["wish"] and bd[0]["title"] == "Braindead", "souhait créé depuis la filmographie")
    ok("Possédés" in sheet() and page.locator('#sheet .gitem:has-text("Braindead") .star').count() == 1, "retour à la filmographie, Braindead marqué ★ souhait")
    act("openTm", v="movie", id="6666"); act("tmHave", v="4k"); page.wait_for_timeout(500)
    d = db(); ff = [e for e in d["elements"].values() if e.get("tmdbId") == 6666]
    ok(len(ff) == 1 and any(c["elementId"] == ff[0]["id"] and c["format"] == "4k" for c in d["copies"].values()) and "Nouvel objet" in sheet(), "« Je l'ai » depuis la filmographie : objet 4K créé")
    act("close")

    # --- Filmographie d'un acteur ---
    act("view", v="actor"); act("openGroup", by="actor", id="Elijah Wood"); page.wait_for_timeout(1200); s = sheet()
    ok("Sin City" in s and "Wilfred" in s, "acteur : films et séries où il joue")
    ok("Talk-show" not in s and "Série d'un épisode" not in s and "Documentaire" not in s, "sans talk-shows, apparitions d'un épisode ni documentaires")
    act("close")

    # --- Modèle officiel : nouvelle saga ---
    act("view", v="collection"); act("newSaga"); ok("Partir d'un modèle officiel" in sheet() and "Star Wars" in sheet() and "James Bond" in sheet(), "modèles officiels proposés")
    n_el = len(db()["elements"]); act("tplApply", v="tdm"); page.wait_for_timeout(2500)
    d = db(); tdm = [x for x in d["series"].values() if x.get("tpl") == "tdm" and x["id"] != "s1"][0]
    tids = [d["elements"][i]["tmdbId"] for i in tdm["items"]]
    ok(len(tdm["items"]) == 8 and tids[2] == 49051 and tids[5:] == [120, 121, 122], f"modèle Terre du Milieu : 8 titres dans l'ordre {tids}")
    ok(d["elements"][tdm["items"][0]]["kind"] == "tv" and 777 not in tids, "séries comprises, bon résultat choisi (titre original + année)")
    ok("fl1" in tdm["items"] and "fl2" in tdm["items"] and tdm["items"].count(hob[0]["id"]) == 1, "films déjà dans l'appli réutilisés")
    ok(len(d["elements"]) == n_el + 4, f"seulement les titres absents créés ({len(d['elements']) - n_el})")
    ok("Terre du Milieu" in sheet(), "la saga s'ouvre")
    act("openSaga", id=tdm["id"]); ok("Ordre officiel" in sheet() and page.locator("#olist .ohandle").count() == 0 and "Compléter avec un modèle" not in sheet(), "saga officielle : ordre verrouillé, pas de poignées")
    act("close")

    # --- Modèle officiel : compléter MA saga sans rien perdre ---
    # Dune rangé (par moi) dans Terre du Milieu, après le Hobbit : [fl2, fl1, hobbit, fdu]
    act("openEl", id="fdu"); act("pickSaga"); act("chooseSaga", v="s1"); act("close")
    ok(db()["series"]["s1"]["items"] == ["fl2", "fl1", hob[0]["id"], "fdu"], "Dune ajouté à ma saga Terre du Milieu")
    act("openGroup", by="collection", id="s1"); act("openSaga", id="s1"); act("tplList", id="s1")
    ok("Ton ordre et tes films sont gardés" in sheet(), "écran « Compléter avec un modèle »")
    act("tplApply", v="tdm", id="s1"); page.wait_for_timeout(2500)
    d = db(); res = d["series"]["s1"]["items"]; names = [d["elements"][i]["tmdbId"] for i in res]
    mine = [i for i in res if i in ("fl2", "fl1", hob[0]["id"], "fdu")]
    ok(len(res) == 9 and "fdu" in res, f"mon film en plus (Dune) gardé {names}")
    ok(mine == ["fl2", "fl1", hob[0]["id"], "fdu"], "mon ordre gardé (Deux Tours avant Communauté, Dune après le Hobbit)")
    tv0 = [i for i in res if d["elements"][i]["kind"] == "tv"][0]
    ok(names.index(122) == names.index(121) + 1 and res.index(tv0) < names.index(49051) and names.index(49051) < res.index("fdu"), "titres du modèle insérés à leur place (Retour du roi après Deux Tours, série avant le Hobbit)")
    ok(d["series"]["s1"]["tpl"] == "tdm" and d["series"]["s1"]["name"] == "Terre du Milieu", "nom de ma saga gardé")

    # --- Retirer un titre d'une saga, supprimer une saga ---
    act("openSaga", id="s1"); rop = tv0
    page.locator(f'#sheet [data-act="sagaRemove"][data-id="{rop}"]').click(); page.wait_for_timeout(400)
    d = db(); ok(rop not in d["series"]["s1"]["items"] and rop in d["elements"], "retirer un titre présent dans une autre saga : il reste dans l'appli")
    ok("tv:" + str(d["elements"][rop]["tmdbId"]) in d["series"]["s1"]["skip"], "la saga s'en souvient (pas remis par le modèle)")
    n_cp = len(d["copies"]); bare = [i for i in tdm["items"] if i not in ("fl1", "fl2", hob[0]["id"]) and i not in d["series"]["s1"]["items"]]
    act("close"); act("openGroup", by="collection", id=tdm["id"]); act("openSaga", id=tdm["id"]); dialogs.clear(); act("delSaga"); d = db()
    ok(tdm["id"] not in d["series"] and "possédés ou souhaités restent" in dialogs[-1], "saga supprimée après confirmation claire")
    ok(rop not in d["elements"] and all(i not in d["elements"] for i in bare), "titres « nus » de la saga supprimée retirés")
    ok(all(i in d["elements"] for i in ("fl1", "fl2", "fdu", hob[0]["id"])) and len(d["copies"]) == n_cp, "films possédés et des autres sagas gardés, aucun objet touché")

    # --- v1.7.3 : allègements ---
    act("view", v="shelf"); n_all = page.locator(".gshelf .c3").count()
    page.locator('#app [data-act="fmtFilter"][data-v="4k"]').click(); page.wait_for_timeout(400)
    n4 = page.locator(".gshelf .c3").count(); ok(n4 == len([c for c in db()["copies"].values() if c["format"] == "4k"]) and n4 < n_all and "Seulement : 4K" in page.inner_text("#app"), "toucher « 4K » : l'étagère ne montre que les 4K")
    page.locator('#app [data-act="fmtFilter"][data-v="4k"]').first.click(); page.wait_for_timeout(400); ok(page.locator(".gshelf .c3").count() == n_all, "retoucher : tout revient")
    act("openAdd"); ok("Ranger dans" not in sheet() and "Dans la saga" not in sheet(), "ajout depuis + : plus de « Ranger dans »")
    page.fill("#q", "seigneur"); page.wait_for_timeout(900); act("addEl", v="bd", id="120")
    ok("Modifier" in sheet() and "J'ai une autre édition" in sheet() and len([c for c in db()["copies"].values() if c["elementId"] == "fl1"]) == 1, "format déjà possédé : ouvre mon objet (pas de doublon, ni de question)")
    act("editCopy", id="c_fl1_bd"); ok(sheet().count("OK") == 1 and "Terminé" not in sheet(), "Modifier : un seul bouton OK")
    act("close"); act("openAdd"); act("newBox"); ok("Nouveau coffret" in sheet() and "Boîtier" not in sheet(), "nouveau coffret : pas d'étape « Boîtier » inutile")
    act("close"); act("view", v="director"); ok("possédé" in body() and not re.search(r"\d+ / \d+", body()), "réalisateurs : la carte dit ce que je possède (le total est dans la fiche)")
    # retirer un titre d'une saga officielle : il ne revient pas
    act("view", v="collection"); s1 = db()["series"]["s1"]; nb = [i for i in s1["items"] if bareEl_py(db(), i)][0]
    page.locator(f'#cbody [data-act="openEl"][data-id="{nb}"]').first.click(); page.wait_for_timeout(400)
    ok("de sa saga" in sheet() or "de ses sagas" in sheet(), "titre d'une saga : « Retirer … de l'appli et de sa saga »")
    act("delEl"); d = db(); ok(nb not in d["elements"] and tmkey_py(nb) in d["series"]["s1"]["skip"], "retiré de l'appli, et la saga s'en souvient (il ne reviendra pas)")

    # dernier exemplaire d'un film hors saga et hors souhaits : le film quitte l'appli (pas de « manquant » orphelin)
    ff = [e for e in db()["elements"].values() if e.get("tmdbId") == 6666][0]; cf = [c for c in db()["copies"].values() if c["elementId"] == ff["id"]][0]
    act("close"); act("view", v="shelf"); page.locator(f'.gshelf [data-act="openCopy"][data-id="{cf["id"]}"]').click(); page.wait_for_timeout(400)
    act("editCopy", id=cf["id"]); act("delCopy"); d = db()
    ok(cf["id"] not in d["copies"] and ff["id"] not in d["elements"], "dernier objet d'un film hors saga retiré : le film ne traîne pas en « manquant »")
    # point sur « Sagas » quand il y a des propositions
    act("view", v="shelf"); ok(page.locator('#app [data-act="view"][data-v="collection"] .cdot').count() == 0, "pas de point sur « Sagas » sans proposition")

    # --- v1.7.6 ---
    act("view", v="shelf"); ok(page.locator('#app [data-act="fmtFilter"][data-v="dvd"]').count() == 1, "tuile DVD toujours présente")
    page.locator('#app [data-act="fmtFilter"][data-v="dvd"]').click(); page.wait_for_timeout(300); ok("Seulement : DVD" in page.inner_text("#app"), "tuile DVD : filtre")
    page.locator('#app [data-act="fmtFilter"][data-v="dvd"]').first.click(); page.wait_for_timeout(300)
    act("openSort"); act("setSort", v="titleDesc"); act("close"); ok(page.locator("#app .sortbtn .dot").count() == 0, "plus de point jaune sur le bouton de tri")
    page.eval_on_selector(".viewchips", "e => e.scrollLeft = 400"); sl = page.eval_on_selector(".viewchips", "e => e.scrollLeft")
    page.locator('#app [data-act="view"][data-v="decade"]').click(); page.wait_for_timeout(300)
    ok(page.eval_on_selector(".viewchips", "e => e.scrollLeft") == sl and sl > 0, "Années : la rangée de vues ne revient pas au début")
    act("view", v="shelf")

    # --- Données : cohérence ---
    d = db()
    ok(all(c["elementId"] in d["elements"] and c["editionId"] in d["editions"] for c in d["copies"].values()), "chaque objet pointe vers un film et une édition existants")
    ok(all(all(i in d["elements"] for i in s["items"]) for s in d["series"].values()), "chaque saga ne contient que des titres existants")
    ok("c_fdu_bd" in d["copies"] and "c_fl1_bd" in d["copies"], "les objets de départ sont toujours là")
    ok(not errors, f"aucune erreur JavaScript {errors}")
    ok(not page.evaluate("window.__FAKE_REJECTS || 0"), "aucune écriture refusée par la base (format Firestore)")
    ctx.close()

    # ---------- (3) Mode démo ----------
    print("(3) Mode démo")
    ctx = br.new_context(viewport={"width": 390, "height": 844}); page = ctx.new_page()
    errors = []; page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("https://image.tmdb.org/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.goto(URL.replace("index.html", "?demo")); page.wait_for_selector(".gshelf", timeout=15000); page.wait_for_timeout(1500)
    n = page.locator(".gshelf .c3").count()
    ok(n == len(json.load(open(ROOT + "/demo.json"))["copies"]), f"étagère de démo affichée ({n} objets)")
    page.locator('#app [data-act="view"][data-v="collection"]').click(); page.wait_for_timeout(500)
    ok("Acte 1" in page.inner_text("#cbody"), "démo : sagas affichées")
    keys = page.evaluate("Object.keys(localStorage)")
    ok(not [k for k in keys if k.startswith("precieux")], f"rien écrit dans le téléphone {keys}")
    page.locator('nav [data-act="tab"][data-v="settings"]').click(); page.wait_for_timeout(300)
    ok("Précieux v1.7.6" in page.inner_text("#app"), "version 1.7.6 affichée")
    ok(not errors, f"aucune erreur JavaScript {errors}")
    ctx.close(); br.close()
print(f"\nTOUT EST BON : {ok_count} vérifications")
