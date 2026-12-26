"""Outils des tests Objets de collection : les VRAIES listes (tests/catalogue_objets.zip, branche « objets » du 26 déc. 2026) et les VRAIES réponses de l'agent de codes-barres
(tests/objets_codes.json, relevées le même jour depuis la démo). Les codes inventés sont fabriqués ici, avec « faux » dans leur nom. Les photos sont dessinées ici."""
from figurines_commun import *
import io
from PIL import Image, ImageDraw
OZ = zipfile.ZipFile(ROOT + "/tests/catalogue_objets.zip"); OCAT = json.loads(OZ.read("objets.json")); OL = [l[0] for l in OCAT["l"]]; OR = {f"{OL[r[0]]}:{r[1]}": r for r in OCAT["o"]}
OMODE = {"down": False, "bad": False}; OLOG = []; OCODES = json.load(open(ROOT + "/tests/objets_codes.json"))["codes"]
def ocat(route):
    k = re.sub(r"^.*?/bluraytheque[@/]objets/", "", route.request.url).split("?")[0]; OLOG.append(k)
    if OMODE["down"]: return route.abort()
    if OMODE["bad"]: return route.fulfill(status=200, content_type="application/json", body='{"v":1,"l":[["a"]],"o":[[5,"x"]]}', headers=CORS)
    try: route.fulfill(status=200, content_type="application/json", body=OZ.read(k), headers=CORS)
    except KeyError: route.fulfill(status=404, body="", headers=CORS)
C_LOTSO, C_MARIO, C_BARBIE, C_R2D2, C_MARIO2, C_PIKA, C_INCONNU, C_BAGUETTE, C_LUNA, C_LETTRES = list(OCODES)
for e_, r_ in OCODES.items(): FBOX[e_] = r_
O_PORTECLE = faux("3665361000014", "Porte cles Zelda triforce", ["Porte-clés Zelda Triforce ABYstyle", "ABYSTYLE - Porte-clés 3D Zelda Triforce", "Porte clé Zelda triforce métal"], publisher="ABYstyle")
O_FILM = faux("3700301000028", "Le Grand Bleu", ["Le Grand Bleu Blu-ray", "Le Grand Bleu blu ray"], format="bd", kind="film")
def photo(seed="a", w=900, h=1200):   # une « photo » d'objet, différente pour chaque mot
    import hashlib; k = hashlib.md5(seed.encode()).digest(); im = Image.new("RGB", (w, h), (225 - k[0] // 6, 220 - k[1] // 6, 210 - k[2] // 6)); d = ImageDraw.Draw(im)
    d.ellipse((w * .12, h * .80, w * .88, h * .93), fill=(150, 145, 138)); d.rounded_rectangle((w * .22, h * .22, w * .78, h * .87), 60, fill=(k[3], k[4], k[5])); d.ellipse((w * .34, h * .36, w * .66, h * .62), fill=(k[6], k[7], k[8])); d.rectangle((w * .30, h * .70, w * .70, h * .74), fill=(k[9], k[10], k[11]))
    b = io.BytesIO(); im.save(b, "JPEG", quality=88); return {"name": seed + ".jpg", "mimeType": "image/jpeg", "buffer": b.getvalue()}
def duri(seed="a", w=520, h=700): return "data:image/jpeg;base64," + base64.b64encode(photo(seed, w, h)["buffer"]).decode()
def oprep(page):
    fprep(page); page.route(re.compile(r".*/bluraytheque[@/]objets/.*"), ocat)
def obase(uni="objects", **k): return base(uni, **k)
OK0 = dict(fam="div", lic="", maker="", line="", num="", ref="", model="", ver="", edk="", year=None, age="", country="", val="", scale="", size="", mat="", color="", run="", acc="", desc="", al=[], tags=[], x={}, cat="")
def oobj(o, title, fam="div", owned=True, n=1, st="", show=False, place="", wish=False, photos=(), copy=None, id=None, **k):   # met un objet dans la collection
    i = id or "o" + re.sub(r"[^a-z0-9]", "", title.lower()) + str(len(o["elements"])); o["elements"][i] = {"id": i, "universe": "objects", "kind": "obj", "title": title, "poster": None, "directors": [], "wish": wish, "note": "", "createdAt": NOW - 1000, **OK0, "fam": fam, **k}
    for j in range(n if owned else 0):
        e, c = f"e{i}{j or ''}", f"c{i}{j or ''}"; P = []
        for m, s in enumerate(photos if not j else ()): v = f"v{i}{m}"; o["covers"][v] = {"id": v, "d": duri(s), "w": 520, "h": 700, "src": "photo", "at": NOW}; P.append(v)
        o["editions"][e] = {"id": e, "elementId": i, "format": "obj", "box": "standard", "label": "", "publisher": "", "discs": "", "note": "", "barcode": ""}; o["copies"][c] = {"id": c, "elementId": i, "editionId": e, "format": "obj", "cover": None, "addedAt": NOW - 5000 - len(o["copies"]) * 1000, "st": st, "show": show, "place": place, **({"coverRef": P[0], "pics": P[1:]} if P else {}), **(copy or {})}
    return i
def oliste(o, key, **k):   # un objet venu d'une vraie liste
    r = OR[key]; l = OCAT["l"][r[0]]; return oobj(o, r[3], fam=l[2], id="o_" + re.sub(r"[^a-z0-9]+", "_", key), cat=key, maker=l[3], line=l[1], num=r[2], ver=r[4], year=r[5], country=l[5], val="2 €" if l[2] == "coin" else "", **k)
def mixte(o):   # une collection variée
    oobj(o, "Mug Zelda", "mug", lic="The Legend of Zelda", maker="Paladone", st="new", show=True, place="Vitrine du salon", photos=("mug1", "mug2")); oobj(o, "Pin's Astérix", "pins", lic="Astérix", maker="Arthus-Bertrand", year=1991, st="good", place="Classeur bleu", num="12")
    oobj(o, "Baguette de Sirius Black", "prop", lic="Harry Potter", maker="The Noble Collection", size="38 cm", acc="Boîte, socle, certificat", st="new", place="Vitrine du salon", photos=("bag",)); oobj(o, "Appareil photo Kodak", "old", maker="Kodak", year=1950, age="années 50", st="worn", place="Grenier", copy={"incomplete": True, "lack": "l'étui"})
    oobj(o, "Fève Astérix", "feve", line="Fèves Astérix 2012", num="1", lic="Astérix", year=2012); oobj(o, "Fève Obélix", "feve", line="Fèves Astérix 2012", num="2", lic="Astérix", year=2012, n=2); oobj(o, "Plaque émaillée Banania", "pub", maker="Banania", mat="tôle", st="bad", tags=["à restaurer"]); oobj(o, "Citroën DS", "mini", maker="Norev", scale="1/43", color="noire", photos=("ds",))
    oobj(o, "Lampe Pokéball", "deco", lic="Pokémon", owned=False, wish=True); oliste(o, "2e-france:2010-70e-anniversaire-de-l-appel-du-18-juin"); oliste(o, "2e-france:2008-presidence-du-conseil-de-l-union-europeenne"); return o
