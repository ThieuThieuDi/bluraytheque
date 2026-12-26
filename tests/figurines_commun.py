"""Outils des tests Figurines : le VRAI catalogue (tests/catalogue_figurines.zip, relevé le 26 déc. 2026) et les VRAIES réponses de l'agent de codes-barres
(tests/figurines_codes.json, relevées le même jour depuis la démo). Les codes inventés sont fabriqués ici, avec « faux » dans leur nom."""
from lego_commun import *
FZ = zipfile.ZipFile(ROOT + "/tests/catalogue_figurines.zip"); FCAT = json.loads(FZ.read("figurines.json")); FPER = json.loads(FZ.read("persos.json")); FG = [g[0] for g in FCAT["g"]]
FR = {f"{FG[r[0]]}:{r[1]}": r for r in FCAT["f"]}
FMODE = {"down": False, "bad": False, "persos": True}; FLOG = []; FCODES = json.load(open(ROOT + "/tests/figurines_codes.json"))["codes"]
def fcat(route):
    k = re.sub(r"^.*?/bluraytheque[@/]figurines/", "", route.request.url).split("?")[0]; FLOG.append(k)
    if FMODE["down"]: return route.abort()
    if FMODE["bad"] and k == "figurines.json": return route.fulfill(status=200, content_type="application/json", body='{"v":1,"g":[],"f":', headers=CORS)
    if k == "persos.json" and not FMODE["persos"]: return route.fulfill(status=404, body="", headers=CORS)
    try: route.fulfill(status=200, content_type="application/json", body=FZ.read(k), headers=CORS)
    except KeyError: route.fulfill(status=404, body="", headers=CORS)
T_THANOS, T_CHAT, T_PIKA, T_GROGU, T_RUI, T_RAIDEN, T_HARRY, T_GOKU, T_GOHAN, T_EIJI, T_WIL, T_STARS, T_LINK, T_JOHNNY, T_INCONNU = list(FCODES)
FBOX = {e: {**r, "titles": r.get("titles") or []} for e, r in FCODES.items()}
def faux(ean, query="", titles=(), **k): e = ck(ean); FBOX[e] = {"found": bool(query), "query": query, "publisher": "", "titles": list(titles), "kind": "", "format": "", "platform": "", **k}; return e
F_NARUTO = faux("0889698000010", "Funko Pop Naruto 71", ["Funko Pop! Animation Naruto Shippuden Naruto Uzumaki 71", "Figurine Funko Pop Naruto n°71", "POP Naruto #71 neuf"], publisher="Funko")
F_CHASE = faux("0889698000027", "Funko Pop Naruto Kakashi 182 Chase", ["Funko Pop Naruto Kakashi 182 CHASE", "Pop! Kakashi Hatake 182 chase Naruto", "Figurine Pop Kakashi Naruto n°182 Chase"], publisher="Funko")
F_NUMS = faux("0889698000034", "Funko Pop One Piece Luffy", ["Funko Pop One Piece Luffy 98", "Funko Pop One Piece Luffy 926", "Funko Pop One Piece Luffy"], publisher="Funko")        # deux numéros à égalité
F_JEUSOC = faux("0889698434843", "Funkoverse jeu de societe Marvel", ["Funko Funkoverse Marvel jeu de société", "Jeu Funkoverse Marvel 100"], publisher="Funko", kind="board")
F_COFFRET = faux("3700301000011", "Dragon Ball Super Broly", ["Dragon Ball Super Broly Blu-ray collector avec figurine", "DBS Broly Blu-ray + DVD figurine", "Dragon Ball Super Broly Blu-ray"], format="bd", kind="film")
F_MUG = faux("5028486000012", "Mug Pikachu Pokemon", ["Mug Pikachu", "Tasse mug Pokémon Pikachu"])
F_STATUE = faux("4983164000011", "Banpresto One Piece Zoro Grandista", ["Figurine Banpresto Grandista One Piece Roronoa Zoro 27 cm", "Grandista Zoro One Piece Banpresto", "One Piece Roronoa Zoro Grandista Nero figurine"], publisher="Banpresto")
F_POKEMON = faux("0045496380010", "Amiibo Pikachu Super Smash Bros", ["amiibo Pikachu n°10 Super Smash Bros", "Nintendo amiibo Pikachu Smash Bros", "Amiibo Pikachu N°10"], publisher="Nintendo", platform="switch")
F_DISQUE = faux("5099749000016", "Pop greatest hits CD album", ["Pop hits CD", "CD Pop greatest hits"]); F_CARTES = faux("0820650000014", "Pokemon booster ecarlate et violet", ["Booster Pokémon Ecarlate et Violet", "Pokemon TCG booster"])
FEAN = []
def frelais(route):
    u = urllib.parse.urlparse(route.request.url); q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
    if u.path != "/lookup" or q.get("ean") not in FBOX: return route.fallback()
    FEAN.append((q["ean"], q.get("t", ""))); send = lambda o, st=200: route.fulfill(status=st, content_type="application/json", body=json.dumps(o), headers=CORS)
    if LMODE.get("relay") == "down": return route.abort()
    if LMODE.get("relay") == "limit": return send({"error": "limit"}, 429)
    r = FBOX[q["ean"]]
    if FMODE.get("cached") and not q.get("t"): r = {**r, "titles": [], "cached": True}   # le relais ne garde que la phrase, pas les titres
    send(r)
def fprep(page):
    lprep(page); page.route(re.compile(r".*/bluraytheque[@/]figurines/.*"), fcat); page.route("https://precieux-relais.mdieudegard64.workers.dev/**", frelais)
def fbase(uni="figs", **k): return base(uni, **k)
FK0 = dict(who="", lic="", maker="", line="", num="", ref="", ver="", edk="", ty="", serie="", year=None, scale="", size=0, mat="", acc="", al=[], cat="")
def ffig(o, title, owned=True, n=1, st="", show=False, wish=False, copy=None, id=None, **k):   # met une figurine dans la collection
    i = id or "f" + re.sub(r"[^a-z0-9]", "", title.lower()) + str(len(o["elements"])); o["elements"][i] = {"id": i, "universe": "figs", "kind": "fig", "title": title, "poster": None, "directors": [], "wish": wish, "note": "", "createdAt": NOW - 1000, **FK0, "who": title, **k}
    for j in range(n if owned else 0): e, c = f"e{i}{j or ''}", f"c{i}{j or ''}"; o["editions"][e] = {"id": e, "elementId": i, "format": "fig", "box": "standard", "label": "", "publisher": "", "discs": "", "note": "", "barcode": ""}; o["copies"][c] = {"id": c, "elementId": i, "editionId": e, "format": "fig", "cover": None, "addedAt": NOW - 5000 - len(o["copies"]) * 1000, "st": st, "show": show, **(copy or {})}
    return i
def fcata(o, key, **k):   # une figurine venue du vrai catalogue
    r = FR[key]; g = FCAT["g"][r[0]]; return ffig(o, r[3], id="f_" + re.sub(r"[^a-z0-9]+", "_", key), cat=key, lic=FCAT["lic"][r[5]] if r[5] >= 0 else "", maker=r[9] if len(r) > 9 else g[2], line=g[1], num=r[2], ver=r[4], serie=r[6], year=r[7] or None, al=r[8], **k)
