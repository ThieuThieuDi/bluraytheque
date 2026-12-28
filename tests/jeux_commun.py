"""Outils des tests de jeux de société : vrai catalogue (extrait), relais simulé avec ou sans clé BoardGameGeek."""
from commun import *
import time
JCAT = open(ROOT + "/tests/jeux.json", encoding="utf8").read(); CAPS = {}; BGG = {}; JLOG = []; POSTS = []; VOTES = []
def jrelais(route):
    u = urllib.parse.urlparse(route.request.url); q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}; send = lambda o, st=200: route.fulfill(status=st, content_type="application/json", body=json.dumps(o), headers=CORS); JLOG.append(u.path + "?" + u.query)
    if u.path == "/caps": return send(CAPS) if CAPS else send({"error": "Adresse inconnue"}, 404)
    if u.path == "/lookup": return send((LOOK.get(q["ean"] + "|board") if q.get("t") == "board" else None) or LOOK.get(q["ean"], {"found": False, "ean": q["ean"]}))
    if u.path == "/warm": return send({"ok": True})
    if u.path == "/upc" and route.request.method == "POST": VOTES.append(json.loads(route.request.post_data)); return send({"ok": True})
    if u.path == "/edition" and route.request.method == "POST": POSTS.append(json.loads(route.request.post_data)); return send({"edition": {"status": "a_verifier"}})
    if u.path == "/bgg":
        if "id" in q: return send({"games": [BGG[int(i)] for i in q["id"].split(",") if int(i) in BGG]})
        if "ext" in q: return send({"games": [b for b in BGG.values() if int(q["ext"]) in b.get("base", [])]})
        return send({"games": [b for b in BGG.values() if nt(q["q"]) in nt(b["title"] + b["name"])]})
    if u.path.startswith("/bimg/"): return route.fulfill(status=200, content_type="image/png", body=PNG, headers=CORS)
    if u.path.startswith("/tmdb/"): JLOG.append("AUTH " + str(route.request.headers.get("authorization"))); return send({"results": [{"id": 603, "media_type": "movie", "title": "Matrix", "original_title": "The Matrix", "release_date": "1999-03-31", "poster_path": "/m.jpg", "popularity": 50}]})
    if u.path == "/games": return send({"games": []})
    send({}, 404)
def jcat(route): return route.fulfill(status=200, content_type="application/json", body=JCAT, headers=CORS) if "/jeux/jeux.json" in route.request.url or "@jeux/jeux.json" in route.request.url else route.fulfill(status=404, body="", headers=CORS)
def jprep(page):
    for h in ("cdn.jsdelivr.net", "raw.githubusercontent.com"): page.route(f"https://{h}/**", jcat)
    page.route("https://precieux-relais.mdieudegard64.workers.dev/**", jrelais); page.route("https://catalogue.bnf.fr/**", lambda r: r.fulfill(status=200, content_type="text/xml", body="<x/>", headers=CORS)); page.route("https://cf.geekdo-images.com/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG, headers=CORS))
NOW = int(time.time() * 1000); DAY = 864e5
def base(uni="boards", **k):
    o = {**cp(BASE), "covers": {}, "meta": {"settings": {"id": "settings", "tmdbKey": "x", "v110": 1, "v113": 1, "v116": 1, "v118": 1, "v123": 1, "v1231": 1, "uni": uni, "lastBackup": NOW, "lastExport": NOW, **k}, "info": {"id": "info", "transferredAt": 1}}, "backups": {}, "backupParts": {}}
    return o
def jeu(o, i, title, mn=2, mx=4, t=45, owned=True, **k):
    c = {kk: k.pop(kk) for kk in ("incomplete", "lack") if kk in k}; pub = k.pop("pub", ""); ean = k.pop("ean", "")
    o["elements"][i] = {"id": i, "universe": "boards", "kind": "board", "title": title, "q": "", "year": 2000, "bggId": None, "mn": mn, "mx": mx, "t1": t, "t2": t, "age": 8, "best": [], "directors": [], "bcats": [], "ext": False, "base": [], "parent": "", "exts": [], "plays": [], "man": [], "wish": False, "note": "", "createdAt": 1, **k}
    f = "jdx" if k.get("ext") else "jds"
    if owned: o["editions"]["e" + i] = {"id": "e" + i, "elementId": i, "format": f, "publisher": pub, "barcode": ean}; o["copies"]["c" + i] = {"id": "c" + i, "elementId": i, "editionId": "e" + i, "format": f, "cover": None, "addedAt": 1, **c}
    return o
