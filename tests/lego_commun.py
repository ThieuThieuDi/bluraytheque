"""Outils des tests LEGO : extrait du VRAI catalogue (8 500 sets, tests/catalogue_lego.zip, relevé le 25 déc. 2026) et réponses de l'agent de codes-barres,
recopiées des vraies réponses du 25 déc. 2026 quand « vrai » est écrit, inventées sinon."""
from musique_commun import *
import zipfile
LZ = zipfile.ZipFile(os.environ.get("LEGOZIP") or ROOT + "/tests/catalogue_lego.zip"); LCAT = json.loads(LZ.read("lego.json")); LS = {s[0]: s for s in LCAT["s"]}; LF = {}
for n_ in LZ.namelist():
    if n_.startswith("lf/"): LF.update(json.loads(LZ.read(n_)))
LTH = {t[0]: t for t in LCAT["th"]}
def lroot(i):
    while i in LTH and LTH[i][2] in LTH: i = LTH[i][2]
    return i
LMODE = {"down": False, "bad": False, "img": True}; LLOG = []; ILOG = []; EANLOG = []
def lcat(route):
    k = re.sub(r"^.*?/bluraytheque[@/]lego/", "", route.request.url).split("?")[0]; LLOG.append(k)
    if LMODE["down"]: return route.abort()
    if LMODE["bad"] and k == "lego.json": return route.fulfill(status=200, content_type="application/json", body='{"v":1,"th":[],"s":', headers=CORS)
    try: route.fulfill(status=200, content_type="application/json", body=LZ.read(k), headers=CORS)
    except KeyError: route.fulfill(status=404, body="", headers=CORS)
def limg(route):
    ILOG.append(route.request.url); route.fulfill(status=200, content_type="image/png", body=PNG) if LMODE["img"] else route.fulfill(status=404, body="")
# --- codes-barres --- (query, titres, cached) ; « vrai » = réponse relevée
EL = {"falcon": "5702016370799", "falcon_us": "673419304511"[:11], "mario": "5702017151830"[:12]}
BOX = {}
def box(ean, query="", titles=(), **k): e = ck(ean[:12] + "0") if len(ean) == 13 else ean; BOX[e] = {"found": True, "query": query, "publisher": "LEGO", "titles": list(titles), "kind": "other", "format": "", "platform": "", **k}; return e
E75257 = box("5702016370799", "LEGO STAR WARS 75257 MILLENNIUM FALCON", [], cached=True)   # vrai
E10497 = box("5702017189208", "LEGO Galaxy Explorer 10497", ["LEGO Icons 10497 Galaxy Explorer neuf", "Lego 10497 L'Explorateur Galactique", "LEGO 10497 Galaxy Explorer 1254 pièces"])   # vrai (abrégé)
E21325 = box("5702016911985", "Lego Medieval Blacksmith", ["LEGO Ideas 21325 Le forgeron médiéval neuf scellé", "LEGO 21325 Medieval Blacksmith", "Lego Ideas 21325 - 2164 pièces"])   # vrai (abrégé)
E71772 = box("5702017152042", "LEGO NINJAGO 71772 The Crystal King", ["LEGO Ninjago 71772 Le Roi de Cristal", "Lego 71772 Crystal King 722 pcs"])
E42049 = box("5702015591973", "LEGO Technic 42049 Mine Loader", ["LEGO Technic 42049 chargeuse de la mine", "Lego 42049"])
E21019 = box("5702014973206", "LEGO Architecture 21019 The Eiffel Tower", ["LEGO 21019 Tour Eiffel", "LEGO Architecture 21019"])
E76419 = box("5702017413228", "LEGO Harry Potter Chateau de Poudlard", ["LEGO Harry Potter 76419 Le château et le domaine de Poudlard", "LEGO 76419 Hogwarts Castle and Grounds 2660 pièces"])
E76090 = box("5702016110517", "Lego Mighty Micros", ["LEGO 76090 Mighty Micros Star-Lord vs Nebula", "Lego Marvel 76090"])
E_NONUM = box("5702010000010", "LEGO Harry Potter le chateau", ["Lego Harry Potter chateau lot", "chateau poudlard lego"])       # aucun numéro dans les annonces
E_AMBI = box("5702010000027", "Lego City", ["Lego City 60197 train", "Lego City 60198 train"])                                     # deux numéros, à égalité
E_OLD = box("5702010000034", "Lego 6628", ["lego 6628 shell"])                                                                    # numéro réutilisé par LEGO
E_UNK = ck("5702010000040")                                                                                                       # LEGO, mais inconnu de l'agent
E_LIE = box("5702010000058", "Lego star wars", ["Lego Star Wars faucon 1351 pièces de 2019", "LEGO 7 ans et plus 2019"])             # que des nombres qui ne sont pas des numéros
E_FAKE = box("5702010000065", "Lego 99999", ["Lego 99999 set", "lego 99999"])                                                       # numéro qui n'existe pas
E_US = ck("0673419302852"); BOX[E_US] = {"found": True, "query": "LEGO Millennium Falcon 75257", "publisher": "LEGO", "titles": ["LEGO Star Wars 75257"], "kind": "other"}
E_FILM = ck("5051889640000"); BOX[E_FILM] = {"found": True, "query": "La Grande Aventure LEGO", "format": "bd", "kind": "film", "publisher": "Warner", "titles": ["La Grande Aventure LEGO Blu-ray"]}
E_GAME = ck("5051889640017"); BOX[E_GAME] = {"found": True, "query": "LEGO Star Wars La Saga Skywalker", "platform": "ps5", "kind": "game", "publisher": "Warner", "titles": ["LEGO Star Wars PS5"]}
E_OTHER = ck("4005556000012"); BOX[E_OTHER] = {"found": True, "query": "LEGO 21325 Medieval Blacksmith", "publisher": "LEGO", "titles": ["LEGO Ideas 21325"], "kind": "other"}    # code qui n'a pas le préfixe LEGO (revendeur)
QUOTA = {"n": 0}
def lrelais(route):
    u = urllib.parse.urlparse(route.request.url); q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
    if u.path != "/lookup": return route.fallback()
    EANLOG.append((q.get("ean"), q.get("t", ""))); send = lambda o, st=200: route.fulfill(status=st, content_type="application/json", body=json.dumps(o), headers=CORS)
    if LMODE.get("relay") == "down": return route.abort()
    if LMODE.get("relay") == "limit": return send({"error": "limit"}, 429)
    r = BOX.get(q.get("ean"))
    if r and q.get("t") == "game" and r.get("cached"): r = {**r, "cached": False, "titles": ["LEGO Star Wars 75257 Faucon Millenium", "Lego 75257"]}
    if q.get("ean") in LOOK: return route.fallback()
    send(r or {"found": False})
def lprep(page):
    mprep(page); page.route(re.compile(r".*/bluraytheque[@/]lego/.*"), lcat); page.route("https://cdn.rebrickable.com/**", limg); page.route("https://precieux-relais.mdieudegard64.workers.dev/**", lrelais)
def lbase(uni="lego", **k): return base(uni, **k)
def lset(o, num, owned=True, st="", figs=True, n=1, **k):   # met un vrai set dans la collection
    s = LS[num]; i = "l_" + re.sub(r"[^a-z0-9-]", "_", num.lower()); R = lroot(s[3])
    o["elements"][i] = {"id": i, "universe": "lego", "kind": "set", "num": num, "title": s[1], "year": s[2] or None, "thid": s[3], "theme": LTH[R][1], "sub": LTH[s[3]][1] if R != s[3] else "", "parts": s[4], "nf": s[5], "im": s[6], "inc": s[7] if len(s) > 7 else [], "q": "", "poster": None, "directors": [], "wish": not owned, "note": "", "createdAt": NOW - 1000,
        **({"figs": [dict(zip("inqxm", f)) for f in LF.get(num, [])]} if figs and LF.get(num) else {}), **({"done": True, "doneAt": NOW} if st == "built" else {}), **k}
    if owned:
        for j in range(n): o["editions"][f"e{i}{j or ''}"] = {"id": f"e{i}{j or ''}", "elementId": i, "format": "lego", "box": "standard", "label": "", "publisher": "", "discs": "", "note": "", "barcode": ""}; o["copies"][f"c{i}{j or ''}"] = {"id": f"c{i}{j or ''}", "elementId": i, "editionId": f"e{i}{j or ''}", "format": "lego", "cover": None, "addedAt": NOW - 5000 - len(o["copies"]) * 1000, "st": st if not j else ""}
    return i
