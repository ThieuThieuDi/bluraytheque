"""Outils communs (1.11) ; ancien en-tête : Précieux 1.10 — fiche légère, œil, note partout, appui long, sagas 100 % automatiques, « Tu l'as déjà », stabilité.
Utilise la vraie collection de Mathieu (demo.json) avec TMDB et relais simulés. À lancer avec test_15, test_17 et test_18."""
import json, os, re, threading, http.server, functools, base64, urllib.parse, zlib
from playwright.sync_api import sync_playwright
import chemins   # 2.0 : les fonctions qui ont changé de place
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PORT = int(os.environ.get("PORT", "8771")); SHOTS = os.environ.get("SHOTS")
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
FAKE = open(ROOT + "/tests/fake.js").read(); CORS = {"access-control-allow-origin": "*", "access-control-allow-headers": "*"}
n_ok = 0
TYPES = ()
def ok(c, m):
    global n_ok
    if not c:
        if os.environ.get("SOFT"): return print("ÉCHEC :", m)   # pour tout voir d'un coup ; jamais pour valider une version
        raise SystemExit("ÉCHEC : " + m)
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
def session(br, db, w=390, h=844, avant=None):
    ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, service_workers="block"); page = ctx.new_page(); page.errs = []; page.on("pageerror", lambda e: page.errs.append(str(e))); page.on("dialog", lambda d: d.accept())
    page.route("https://api.themoviedb.org/**", tmdb); page.route("https://image.tmdb.org/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG, headers=CORS)); page.route("https://precieux-relais.mdieudegard64.workers.dev/**", relais)
    page.route("https://musicbrainz.org/**", lambda r: r.fulfill(status=200, content_type="application/json", body="{}", headers=CORS)); page.route("https://coverartarchive.org/**", lambda r: r.fulfill(status=404, body="", headers=CORS))   # v1.24 : remplacés dans musique_commun.py
    page.route(re.compile(r"bluraytheque[@/]lego/"), lambda r: r.fulfill(status=404, body="", headers=CORS))   # v1.25 : le vrai catalogue de sets ne doit pas entrer dans les autres tests
    page.route(re.compile(r"bluraytheque[@/]figurines/"), lambda r: r.fulfill(status=404, body="", headers=CORS))   # v1.26 : pareil pour les figurines
    page.route(re.compile(r"bluraytheque[@/]objets/"), lambda r: r.fulfill(status=404, body="", headers=CORS))   # v1.27 : pareil pour les listes d'objets
    page.add_init_script(FAKE); page.add_init_script("{const o=window.__PRECIEUX_FAKE__;window.__PRECIEUX_FAKE__=()=>{const a=o();Object.assign(window.__FAKEDB,%s);return a}}" % json.dumps(db))
    if avant: avant(page)
    page.goto(f"http://127.0.0.1:{PORT}/index.html"); page.wait_for_selector("#app .hero"); return page
cp = lambda o: json.loads(json.dumps(o))

