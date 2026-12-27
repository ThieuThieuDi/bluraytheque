"""Précieux 1.10 — fiche légère, œil, note partout, appui long, sagas 100 % automatiques, « Tu l'as déjà », stabilité.
Utilise la vraie collection de Mathieu (demo.json) avec TMDB et relais simulés. À lancer avec test_15, test_17 et test_18."""
import json, os, re, threading, http.server, functools, base64, urllib.parse, zlib
from playwright.sync_api import sync_playwright
import chemins   # 2.0 : les fonctions qui ont changé de place
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PORT = 8769; SHOTS = os.environ.get("SHOTS")
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
FAKE = open(ROOT + "/tests/fake.js").read(); CORS = {"access-control-allow-origin": "*", "access-control-allow-headers": "*"}
n_ok = 0
def ok(c, m):
    global n_ok
    if not c: raise SystemExit("ÉCHEC : " + m)
    n_ok += 1; print("  ✓", m)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
D = json.load(open(ROOT + "/tests/collection-11dec.json")); as_d = lambda x: {i["id"]: i for i in (x if isinstance(x, list) else x.values())}
BASE = {k: as_d(D[k]) for k in ("series", "elements", "editions", "copies")}
nt = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())
MINE = {(nt(e["q"]), e["kind"]): e for e in BASE["elements"].values() if e.get("tmdbId")}; BYID = {e["tmdbId"]: e for e in BASE["elements"].values() if e.get("tmdbId")}
COLL = {438631: (726871, "Dune - Saga"), 693134: (726871, "Dune - Saga"), 1234821: (328, "Jurassic Park - Saga"), 1726: (131292, "Iron Man - Saga"), 64690: (999, "Seul - Saga")}
LOOK = {}; SEEN = []
def tmdb(route):
    u = urllib.parse.urlparse(route.request.url); q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}; o = {"results": []}; SEEN.append(u.path)
    m = re.match(r"/3/search/(movie|tv)$", u.path)
    if m:
        k = m.group(1); e = MINE.get((nt(q["query"]), k)); y = q.get("primary_release_year") or q.get("first_air_date_year") or "2000"; i = e["tmdbId"] if e else 700000 + zlib.crc32(q["query"].encode()) % 90000
        o = {"results": [{"id": i, "title": e["title"] if e else q["query"], "original_title": q["query"], "release_date": f"{y}-05-01", "poster_path": "/x.jpg"}]}
    elif u.path.startswith("/3/collection/"):
        i = int(u.path.split("/")[-1]); parts = {726871: [(438631, "2021-09-15"), (693134, "2024-02-27")], 328: [(329, "1993-06-11"), (330, "1997-05-23"), (1234821, "2025-07-02")], 999: [(64690, "2011-08-06"), (5, "2099-01-01")]}.get(i, [])
        o = {"id": i, "name": next((n for a, n in COLL.values() if a == i), "x"), "parts": [{"id": a, "title": (BYID.get(a) or {}).get("title", f"Film {a}"), "release_date": d} for a, d in parts]}
    elif re.match(r"/3/(movie|tv)/\d+$", u.path):
        i = int(u.path.split("/")[-1]); c = COLL.get(i); e = BYID.get(i) or {}
        o = {"id": i, "title": e.get("title", "x"), "genres": [], "release_date": f"{e.get('year') or 2010}-05-01", "credits": {"cast": [], "crew": [{"id": 1, "job": "Director", "name": (e.get("directors") or ["Quelqu'un"])[0]}]}, "belongs_to_collection": {"id": c[0], "name": c[1]} if c else None}
        if "/tv/" in u.path: o = {"id": i, "name": "Série", "genres": [], "first_air_date": "2020-01-01", "created_by": [], "aggregate_credits": {"cast": []}, "seasons": [{"season_number": n, "air_date": f"20{10 + n}-01-01", "poster_path": f"/s{n}.jpg"} for n in range(1, 4)]}
    route.fulfill(status=200, content_type="application/json", body=json.dumps(o), headers=CORS)
def relais(route):
    u = urllib.parse.urlparse(route.request.url); q = urllib.parse.parse_qs(u.query); send = lambda o, st=200: route.fulfill(status=st, content_type="application/json", body=json.dumps(o), headers=CORS)
    if u.path == "/lookup": return send(LOOK.get(q["ean"][0], {"found": False}))
    if u.path == "/games": return send({"games": []})
    send({}, 404)
def session(br, db, w=390, h=844):
    ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=2); page = ctx.new_page(); page.errs = []; page.on("pageerror", lambda e: page.errs.append(str(e))); page.on("dialog", lambda d: d.accept())
    page.route("https://api.themoviedb.org/**", tmdb); page.route("https://image.tmdb.org/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG, headers=CORS)); page.route("https://precieux-relais.mdieudegard64.workers.dev/**", relais)
    page.add_init_script(FAKE); page.add_init_script("{const o=window.__PRECIEUX_FAKE__;window.__PRECIEUX_FAKE__=()=>{const a=o();Object.assign(window.__FAKEDB,%s);return a}}" % json.dumps(db))
    page.goto(f"http://127.0.0.1:{PORT}/index.html"); page.wait_for_selector("#app .hero"); return page
cp = lambda o: json.loads(json.dumps(o))

with sync_playwright() as p:
    br = p.chromium.launch(); page = session(br, cp(BASE)); db = lambda: page.evaluate("JSON.parse(JSON.stringify(window.__FAKEDB))"); w = page.wait_for_timeout
    T = lambda s="#app": page.eval_on_selector(s, "e => e.textContent"); close = lambda: (page.evaluate("document.querySelector('#backdrop').click()"), w(350))
    def tap(s, ms=350, i=0): page.locator(s).nth(i).click(timeout=8000); w(ms)
    def shot(n):
        if SHOTS: w(300); page.screenshot(path=f"{SHOTS}/{n}.png")
    def rate(v):
        b = page.locator("#sheet .stars").bounding_box(); page.mouse.click(b["x"] + b["width"] * (v / 5 - .05), b["y"] + b["height"] / 2); w(800)
    def long(s, i=0):
        b = page.locator(s).nth(i).bounding_box(); page.mouse.move(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2); page.mouse.down(); w(560); page.mouse.up(); w(300)

    print("Sagas : la vraie collection se range toute seule"); w(9000); d = db(); by = {s["name"]: s for s in d["series"].values()}
    a1 = by.get("La Saga de l'Infini"); a2 = by.get("La Saga du Multivers")
    ok(a1 and a1["tpl"] == "mcu1" and a1["was"]["name"] == "Acte 1 — Infinity Saga" and len(a1["items"]) == 23, "Acte 1 → saga officielle, 23 titres")
    ok(a2 and a2["tpl"] == "mcu2" and len(a2["items"]) == 32 and set(a2["was"]["items"]) <= set(a2["items"]), f"Acte 2 → saga officielle complétée (séries comprises), rien de perdu {len(a2['items']) if a2 else 0}")
    ok(d["copies"].keys() == BASE["copies"].keys() and set(BASE["elements"]) <= set(d["elements"]) and all(d["elements"][k].get("wish") == v.get("wish") and d["elements"][k].get("rating") == v.get("rating") for k, v in BASE["elements"].items()), "objets, films, souhaits et notes : intacts")
    ok("Dune" in by and "Jurassic Park" in by and by["Dune"]["tmdbColl"] == 726871, "films déjà là : leurs sagas créées sans rien demander")
    ok("Iron Man" not in by and "Seul" not in by and len(d["series"]) == 4, f"pas de doublon Iron Man (déjà dans Marvel), pas de saga d'un seul film sorti {list(by)}")
    ok(any("1.10" in b["label"] for b in d["backups"].values()), "copie de sécurité d'abord")
    ok("proposée" not in page.inner_text("body"), "aucune suggestion")
    w(200)

    print("Appui long, œil et notes"); close()
    long(".gshelf .c3"); ok(page.locator("#sheet.on .quick").count() == 1 and page.locator('#sheet [data-act="done"]').count() == 1 and page.locator('#sheet [data-act="favTog"]').count() == 1 and page.locator("#sheet.fiche").count() == 0, "appui long : petit panneau (note, vu, favori), pas la fiche"); shot("110-appui-long")
    rate(4); ok(page.locator("#sheet.on").count() == 0, "noter referme le panneau"); c0 = page.locator(".gshelf .c3").first; el0 = db()["elements"][db()["copies"][c0.get_attribute("data-id")]["elementId"]]
    ok(el0["rating"] == 4 and el0["done"] and "★ 4" in c0.inner_text() and c0.locator(".mk i svg").count() == 1, "2 gestes : noté, coché « vu », visible sur l'étagère")
    tap(".gshelf .c3"); ok(page.locator("#sheet .bigcase").count() == 1 and len(page.inner_text("#sheet").split()) < 30, "toucher court : la fiche, courte"); close()
    b = page.locator(".gshelf .c3").nth(1).bounding_box(); page.mouse.move(b["x"] + 20, b["y"] + 20); page.mouse.down(); page.mouse.move(b["x"] + 20, b["y"] + 60, steps=4); w(600); page.mouse.up(); ok(page.locator("#sheet.on .quick").count() == 0, "glisser le doigt n'ouvre pas le panneau"); close()
    tap('#app [data-act="view"][data-v="collection"]', 500); ok("★ 4" in page.inner_text("#cbody .saga-head"), "note moyenne dans l'en-tête de la saga"); shot("110-sagas")
    tap('[data-act="openSort"]'); ok(page.locator('#sheet [data-act="setGsort"][data-v="rating"]').count() == 1, "ranger les sagas par note"); tap('#sheet [data-act="setFilter"][data-v="top"]'); close(); ok(page.locator("#cbody .film").count() == 1, "filtre « Notés 4 et plus »"); tap('#app [data-act="setFilter"][data-v="all"]')
    long("#cbody .sp.no"); ok(page.locator('#sheet [data-act="wish"]').count() == 1, "film manquant : œil, cœur, étoiles"); was = page.locator('#sheet [data-act="wish"]').get_attribute("aria-checked"); tap('#sheet [data-act="wish"]'); ok(page.locator('#sheet [data-act="wish"]').get_attribute("aria-checked") != was, "souhait en un geste"); close()
    tap('#app [data-act="view"][data-v="shelf"]'); tap('[aria-label="Chercher"]'); page.fill("#cq", "black panther"); w(300); ok("Tu ne l'as pas" in T("#cbody") and page.locator("#cbody .film.missing").count() >= 1 and page.locator('[data-act="lookFor"]').count() == 1, "en magasin : « Tu ne l'as pas », avec le film manquant"); page.fill("#cq", "dune"); w(300); ok("Tu ne l'as pas" not in T("#cbody") and page.locator("#cbody .c3").count() == 2, "ce que j'ai sort tout de suite"); tap('[aria-label="Chercher"]')

    print("Boîtier"); cid = page.locator(".gshelf .c3").first.get_attribute("data-id"); tap(".gshelf .c3"); tap("#sheet .dotsbtn"); tap('#sheet [data-act="setBox"][data-v="steelbook"]'); close(); tap('[data-act="openSort"]'); ok(page.locator('#sheet [data-act="boxFilter"]').count() == 1, "seulement les boîtiers que j'ai"); tap('#sheet [data-act="boxFilter"][data-v="steelbook"]'); close(); ok(page.locator(".gshelf .c3").count() == 1 and "Steelbook" in T(), "filtre Steelbook"); tap('#app [data-act="boxFilter"]'); ok(page.locator(".gshelf .c3").count() == 18, "tout revient")
    ok(not page.errs and not page.evaluate("window.__FAKE_REJECTS || 0"), f"aucune erreur {page.errs}")

    print("Séries : vu saison par saison"); D2 = cp(BASE); D2["elements"]["tv1"] = {"id": "tv1", "universe": "films", "kind": "tv", "title": "Breaking Bad", "q": "Breaking Bad", "year": 2008, "tmdbId": 1396, "infoV": 4, "directors": [], "cast": [], "genres": [], "seasons": [{"n": i} for i in range(1, 4)]}
    for i in (1, 2): D2["editions"][f"et{i}"] = {"id": f"et{i}", "elementId": "tv1", "format": "bd", "box": "standard", "seasons": [i]}; D2["copies"][f"ct{i}"] = {"id": f"ct{i}", "elementId": "tv1", "editionId": f"et{i}", "format": "bd", "addedAt": 9e12 + i}
    page = session(br, D2); w(1500); tap('.c3[data-id="ct1"]'); tap('#sheet [data-act="done"]'); e = db()["elements"]["tv1"]; ok(e["seenS"] == [1] and not e["done"], "saison 1 vue, la série pas encore")
    tap('#sheet [data-act="openCopy"][data-id="ct2"]'); ok(page.locator('#sheet [data-act="done"]').get_attribute("aria-checked") == "false", "saison 2 : toujours pas vue"); tap('#sheet [data-act="done"]'); e = db()["elements"]["tv1"]; ok(e["seenS"] == [1, 2] and e["done"], "toutes mes saisons vues → série vue"); tap('#sheet [data-act="done"]'); ok(db()["elements"]["tv1"]["seenS"] == [1], "décocher la saison 2 ne touche pas la 1"); close()
    ok(page.locator('.c3[data-id="ct1"] .mk').count() == 1 and page.locator('.c3[data-id="ct2"] .mk').count() == 0, "œil sur la bonne saison")

    print("600 films : l'écran ne bouge plus sous le doigt"); D3 = cp(BASE)
    for i in range(600):
        D3["elements"][f"x{i}"] = {"id": f"x{i}", "universe": "films", "kind": "movie", "title": f"Film numéro {i}", "q": "x", "year": 1970 + i % 56, "tmdbId": 5000000 + i, "poster": "/a.jpg", "directors": [], "createdAt": 1}; D3["editions"][f"ex{i}"] = {"id": f"ex{i}", "elementId": f"x{i}", "format": "bd"}; D3["copies"][f"cx{i}"] = {"id": f"cx{i}", "elementId": f"x{i}", "editionId": f"ex{i}", "format": "bd", "addedAt": i}
    page = session(br, D3); w(1500)
    cnt = page.evaluate("() => { let n = 0; const o = new MutationObserver(m => { if (m.some(x => [...x.removedNodes].some(y => y.matches && y.matches('header')))) n++; }); o.observe(document.querySelector('#app'), { childList: true }); return new Promise(r => setTimeout(() => { o.disconnect(); r(n); }, 5000)); }")
    ok(cnt <= 20, f"redessins de l'écran en 5 s pendant l'arrivée des infos : {cnt} (avant : environ 50)")
    for v in ("collection", "director", "shelf"): tap(f'#app [data-act="view"][data-v="{v}"]', 250); ok(page.locator(f'.vtabs [data-v="{v}"].on').count() == 1 or v == "director" and "Réalisateurs" in page.inner_text(".pills"), f"bouton « {v} » : répond du premier coup pendant le chargement")
    for _ in range(40):
        if all(e.get("infoV") == 4 for e in db()["elements"].values() if e.get("tmdbId")): break
        w(1000)
    ok(all(e.get("infoV") == 4 for e in db()["elements"].values() if e.get("tmdbId")), "toutes les infos sont bien arrivées"); ok(not page.errs, f"aucune erreur {page.errs}")

    print("Petit iPhone"); page = session(br, cp(BASE), 320, 568); w(800); tap(".gshelf .c3")
    ok(page.evaluate("() => { const s = document.querySelector('#sheet').getBoundingClientRect(); return [...document.querySelectorAll('#sheet .starw, #sheet .ic')].every(b => { const r = b.getBoundingClientRect(); return r.left >= s.left && r.right <= s.right; }); }"), "les étoiles tiennent dans la fiche"); close()
    ok(page.evaluate("() => { const r = document.createRange(); r.selectNodeContents(document.querySelector('.universe')); const t = r.getBoundingClientRect(), a = document.querySelector('.hbtn.left').getBoundingClientRect(), b = document.querySelector('.hbtn:not(.left)').getBoundingClientRect(); return t.left >= a.right && t.right <= b.left; }"), "le titre ne touche aucun bouton")
    br.close()
print(f"\nTOUT EST BON : {n_ok} vérifications")
