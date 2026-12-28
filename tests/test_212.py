"""Précieux 2.1.2 — chaque boîtier a sa forme et sa taille : Blu-ray, DVD, Switch, PSP, DS… sur l'étagère, l'accueil, la page Favoris, les tranches et la fiche.
Mesures faites dans l'appli (base et réseau simulés, Chromium). Parties lançables une par une avec N=3."""
import sys, os, subprocess, functools, io; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.setdefault("PORT", "8880")
from hub_commun import *
import commun, chemins
chemins.sans(); syn = chemins.syn
N_ = os.environ.get("N"); fais = lambda n: not N_ or N_ == str(n)
AV = "3b815a38"
def col(pg, u, w=600): syn(pg, "goHome"); tap(pg, f'.hrow [data-v="{u}"]', w)
deborde = lambda pg: pg.evaluate("document.documentElement.scrollWidth-innerWidth")
# vraies dimensions en mm : largeur, hauteur
MM = {"hd": (135, 171.5), "dvd": (135, 190), "sw": (104, 169.5), "psp": (99, 168), "vita": (105, 135), "md": (129, 181), "ds": (135, 122), "gb": (128, 128), "cd": (142, 125), "sn": (182, 129)}
FILMS = {"bd": "hd", "4k": "hd", "dvd": "dvd"}
JEUX = {"ps5": "hd", "ps4": "hd", "ps3": "hd", "xone": "hd", "xsx": "hd", "ps2": "dvd", "wii": "dvd", "wiiu": "dvd", "gc": "dvd", "xbox": "dvd", "x360": "dvd", "switch": "sw", "switch2": "sw", "psp": "psp", "vita": "vita", "nes": "md", "md": "md", "ds": "ds", "3ds": "ds", "gb": "gb", "gbc": "gb", "gba": "gb", "ps1": "cd", "snes": "sn", "n64": "sn", "dc": "dvd", "autre": "dvd"}
DOUX = {"ds", "gb", "cd", "sn"}   # images trouvées toutes en hauteur : forme adoucie
def ajoute(o, i, f, photo=False, box="standard", **el):
    jeu = f in JEUX; o["elements"][i] = {"id": i, "universe": "games" if jeu else "films", "kind": "game" if jeu else "movie", "title": f"Essai {i}", "year": 2010, "poster": None if jeu else f"/{i}.jpg", "gcover": f"co{i}" if jeu else None, "tmdbId": None, "igdbId": None, "noMatch": True, "infoV": 4, "ginfo": 1, "createdAt": T, **el}
    o["editions"]["d" + i] = {"id": "d" + i, "elementId": i, "format": f, "box": box}; c = o["copies"]["c" + i] = {"id": "c" + i, "elementId": i, "editionId": "d" + i, "format": f, "addedAt": T + len(o["copies"])}
    if photo: c["coverRef"] = "v" + i; o["covers"]["v" + i] = {"id": "v" + i, "d": "data:image/png;base64," + base64.b64encode(PNG).decode(), "src": "photo"}
import base64
def seul(o, u):   # ne garde que mes boîtiers d'essai dans cette collection
    for k in [k for k, c in o["copies"].items() if de(o["elements"][c["elementId"]]) == u]: o["copies"].pop(k)
TAILLE = "s=>[...document.querySelectorAll(s)].map(e=>{const r=e.getBoundingClientRect();return [e.dataset.id,r.width,r.height]})"
def etagere(pg, s="#cbody .c3.cs"):
    for _ in range(14): pg.evaluate("scrollBy(0,700)"); pg.wait_for_timeout(50)
    return {i: (w, h) for i, w, h in pg.evaluate(TAILLE, s)}
def attendu(k): w, h = MM[k]; return .92 if k in DOUX else .77 if k == "hd" else w / h
with sync_playwright() as p:
    br = p.chromium.launch(); go = functools.partial(ouvre_nav, br)

    if fais(1):
        print("1. Sur l'étagère"); o = base(); seul(o, "films"); seul(o, "games"); [ajoute(o, "f" + f, f) for f in FILMS]; [ajoute(o, "g" + f, f) for f in JEUX]; pg = go(o, 2500); col(pg, "films"); F = etagere(pg); col(pg, "games"); G = etagere(pg); ok(len(F) == 3 and len(G) == len(JEUX), f"{len(F)} formats de films, {len(G)} consoles")
        X = {**{f: (F["cf" + f], k) for f, k in FILMS.items()}, **{f: (G["cg" + f], k) for f, k in JEUX.items()}}
        mal = [(f, round(w / h, 3), round(attendu(k), 3)) for f, ((w, h), k) in X.items() if abs(w / h - attendu(k)) > .012]; ok(not mal, f"chaque boîtier a sa forme {mal[:4]}")
        e = X["bd"][0][0] / 135; mal = [(f, round(h / e), MM[k][1]) for f, ((w, h), k) in X.items() if abs(h / e - MM[k][1]) > (12 if k in DOUX else 6)]; ok(not mal, f"et sa taille, à la même échelle que les autres (en mm) {mal[:4]}")
        H = lambda f: X[f][0][1]; ok(H("dvd") > H("bd") * 1.05, f"un DVD dépasse un Blu-ray ({H('dvd'):.0f} contre {H('bd'):.0f} points)"); ok(X["switch"][0][0] < X["ps5"][0][0] * .8 and abs(H("switch") / H("ps5") - 1) < .06, "un jeu Switch est plus étroit qu'un jeu PS5, de la même hauteur"); ok(X["bd"][0] == X["4k"][0] == X["ps5"][0] == X["ps4"][0], "Blu-ray, 4K, PS4 et PS5 : le même boîtier"); ok(abs(X["bd"][0][0] / H("bd") - 135 / 171.5) < .02, "le Blu-ray est à moins de 2 % de sa vraie forme")
        Y = dict(pg.evaluate("[...document.querySelectorAll('#cbody .c3.cs')].map(e=>[e.dataset.id,getComputedStyle(e.querySelector('.art')).getPropertyValue('--y').trim()])")); ok(Y["cgps4"] == Y["cgps5"] == "64%" and Y["cgds"] == "38%", "jeux : la partie de l'image qui garde les titres")
        ok(deborde(pg) <= 0, "rien ne déborde"); propre(pg, "étagère")

    if fais(2):
        print("2. Ma propre photo, un steelbook"); o = base(); seul(o, "films"); seul(o, "games"); [ajoute(o, "p" + f, f, True) for f in ("bd", "dvd", "switch", "ds", "snes", "ps1", "gb")]; ajoute(o, "st", "4k", box="steelbook"); pg = go(o, 2500); col(pg, "games"); G = etagere(pg); mal = [(f, round(w / h, 3)) for f, k in (("switch", "sw"), ("ds", "ds"), ("snes", "sn"), ("ps1", "cd"), ("gb", "gb")) for w, h in [G["cp" + f]] if abs(w / h - MM[k][0] / MM[k][1]) > .012]; ok(not mal, f"sur ma photo, la vraie forme, même en largeur {mal}"); col(pg, "films"); F = etagere(pg); ok(abs(F["cpbd"][0] / F["cpbd"][1] - .787) < .01, "Blu-ray photographié : la forme exacte"); ok(abs(F["cst"][0] / F["cst"][1] - .77) < .01, "un steelbook 4K a la taille d'un 4K"); ok(deborde(pg) <= 0, "rien ne déborde"); propre(pg, "photos")

    if fais(3):
        print("3. Accueil et page Favoris"); o = base(); [e.pop("fav", None) for e in o["elements"].values()]; [c.pop("fv", None) for s in o["series"].values() for c in s.get("cards", {}).values()]; L = ("bd", "dvd", "switch", "ps5", "psp", "ds"); [ajoute(o, "h" + f, f, fav=T + n) for n, f in enumerate(L)]; w = envie(o, "films"); o["elements"][w]["fav"] = T - 9; v = next(c["elementId"] for c in o["copies"].values() if de(o["elements"][c["elementId"]]) == "lego"); o["elements"][v]["fav"] = T - 8
        pg = go(o, 2500); S = {i: (a, b) for i, a, b in pg.evaluate(TAILLE, ".hfavs .c3.cs")}; ok(len(S) == 6, "six boîtiers en favori sur l'accueil"); R = lambda S: {f: S["ch" + f] for f in L}; A = R(S); K = {**FILMS, **JEUX}
        mal = [f for f in L if abs(A[f][0] / A[f][1] - attendu(K[f])) > .02]; ok(not mal, f"chacun sa forme {mal}"); ok(A["dvd"][1] > A["bd"][1] * 1.05 and A["switch"][0] < A["ps5"][0] * .8 and abs(A["bd"][0] - A["ps5"][0]) < 1, "à la même échelle"); b = pg.evaluate("[...document.querySelectorAll('.hfavs .hv')].map(e=>e.getBoundingClientRect().bottom)"); ok(max(b) - min(b) < 1.5, "tous posés sur l'étagère")
        page(pg, "favs", 600); n = pg.locator(".fvg .gitem").count(); ok(n == 8, "la page Favoris montre tout"); S = pg.evaluate("[...document.querySelectorAll('.fvg .gitem')].map(g=>{const a=g.firstElementChild,r=a.getBoundingClientRect(),t=g.querySelector('small').getBoundingClientRect(),q=g.getBoundingClientRect();return {id:a.dataset.id,act:a.dataset.act,w:r.width,h:r.height,b:r.bottom,t:t.top,y:q.top,band:(a.querySelector('.band')||{}).textContent||''}})")
        D = {x["id"]: x for x in S}; mal = [f for f in L if abs(D["h" + f]["w"] / D["h" + f]["h"] - attendu(K[f])) > .02]; ok(not mal, f"les mêmes formes {mal}"); ok(all(D["h" + f]["band"] for f in L), "avec leur bandeau"); ok(D[w]["band"] == "" and abs(D[w]["w"] / D[w]["h"] - .77) < .02, "une envie : son affiche, à la forme d'un Blu-ray, sans bandeau")
        rg = {}; [rg.setdefault(round(x["y"]), []).append(x) for x in S]; ok(len(rg) == 3 and all(max(x["b"] for x in l) - min(x["b"] for x in l) < 1.5 and max(x["t"] for x in l) - min(x["t"] for x in l) < 1.5 for l in rg.values()), "chaque rangée est alignée par le bas, les titres aussi"); ok(all(x["act"] == "openEl" for x in S), "toucher ouvre toujours la fiche"); pg.evaluate("()=>{document.querySelectorAll('.fvg small:first-child')[1].textContent='Anticonstitutionnellement'.repeat(2)}"); pg.set_viewport_size({"width": 320, "height": 568}); pg.wait_for_timeout(200); ok(deborde(pg) <= 0, "un mot interminable ne pousse pas la page, sur le plus petit écran"); pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(200); pg.locator('.fvg [data-id="hswitch"]').click(); pg.wait_for_timeout(500); ok(pg.locator("#sheet.fiche.on").count() == 1 and "Essai hswitch" in txt(pg), "   vérifié"); syn(pg, "close"); ok(deborde(pg) <= 0, "rien ne déborde"); propre(pg, "favoris")

    if fais(4):
        print("4. Les tranches et la fiche"); o = base(tr={"films": True, "games": True}); seul(o, "films"); seul(o, "games"); [ajoute(o, "t" + f, f) for f in list(FILMS) + list(JEUX)]; pg = go(o, 2500); K = {**FILMS, **JEUX}; H = {}
        for u in ("films", "games"): col(pg, u); H.update({i[2:]: h for i, h in pg.evaluate("[...document.querySelectorAll('#cbody .sp')].map(e=>[e.dataset.sp,e.getBoundingClientRect().height])")})
        mal = [(f, round(h), round(MM[K[f]][1] * .834)) for f, h in H.items() if abs(h - MM[K[f]][1] * .834) > 1.5]; ok(len(H) == len(K) and not mal, f"{len(H)} tranches, chacune à sa hauteur {mal[:3]}"); ok(H["dvd"] > H["bd"] > H["switch"] > H["ds"], "DVD, Blu-ray, Switch, DS : du plus haut au plus bas")
        mal = []
        for f in ("bd", "dvd", "switch", "psp", "ds", "snes", "ps5"):
            col(pg, "films" if f in FILMS else "games", 400); pg.locator(f'#cbody .sp[data-sp="ct{f}"]').click(); pg.wait_for_timeout(250); w, h = pg.evaluate("(()=>{const r=document.querySelector('.sp.out .c3').getBoundingClientRect();return [r.width,r.height]})()"); r = pg.evaluate("(()=>{const a=document.querySelector('.sp.out .c3').getBoundingClientRect(),b=document.querySelector('.sp.out').closest('.spr').getBoundingClientRect();return a.top>=b.top-1})()"); mal += [(f, w / h)] if abs(w / h - attendu(K[f])) > .02 or not r else []
        ok(not mal, f"la jaquette sortie a la bonne forme et ne dépasse pas de sa rangée {mal}")
        for w, h, m in ((390, 844, 215), (375, 667, 185), (320, 568, 185)):
            pg.set_viewport_size({"width": w, "height": h}); mal = []
            for f in K: do(pg, "openCopy", "", "ct" + f, 260); a, b = pg.evaluate("(()=>{const r=document.querySelector('#sheet .bigcase .c3').getBoundingClientRect();return [r.width,r.height]})()"); mal += [(f, round(a), round(b))] if abs(a / b - attendu(K[f])) > .02 or b > m or a > w * .62 or pg.evaluate("(()=>{const s=document.querySelector('#sheet');return s.scrollWidth-s.clientWidth})()") > 0 else []; syn(pg, "close")
            ok(not mal, f"la fiche, écran de {w} sur {h} : {len(K)} boîtiers à la bonne forme, jamais trop grands {mal[:3]}")
        propre(pg, "tranches et fiche")

    if fais(5):
        print("5. Lisible partout"); o = base(); seul(o, "films"); seul(o, "games"); [ajoute(o, "l" + f, f, rating=4.5, done=True, doneAt=T) for f in list(FILMS) + list(JEUX)]; pg = go(o, 2500)
        for w in (320, 375, 390, 430, 768, 1024):
            pg.set_viewport_size({"width": w, "height": 900}); mal = []
            for u in ("films", "games"):
                col(pg, u, 500); etagere(pg); mal += pg.evaluate("[...document.querySelectorAll('#cbody .c3.cs')].flatMap(e=>{const c=e.getBoundingClientRect(),n=e.dataset.id,b=e.querySelector('.band'),i=e.querySelector('.mk i'),s=e.querySelector('.mk b'),R=[];if(b&&b.scrollWidth>b.clientWidth+1)R.push(n+' bandeau coupé');if(i&&s){const x=i.getBoundingClientRect(),y=s.getBoundingClientRect();if(x.right>y.left+1||y.right>c.right+1||x.left<c.left-1)R.push(n+' pastilles')}if(c.right>innerWidth+1)R.push(n+' dehors');return R})")
            ok(not mal and deborde(pg) <= 0, f"{w} points : bandeaux entiers, œil et note côte à côte, rien ne dépasse {mal[:3]}")
        propre(pg, "largeurs")

    if fais(6):
        print("6. Rien d'autre n'a bougé"); g = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True).stdout; ch = set(g("diff", "--name-only", AV).split()) | set(g("ls-files", "--others", "--exclude-standard").split()); ok({x for x in ch if not x.startswith("tests/")} <= {"index.html", "sw.js"} | F23, "seuls l'appli, son numéro et les tests changent")
        d = [l for l in g("diff", "-U0", AV, "--", "index.html").split("\n") if l[:1] in "+-" and l[:3] not in ("+++", "---") and not l.startswith("+const saveHome = ") and not L23(l)]; ok(not [l for l in d if re.search(r"RELAIS \+(?! \"/cover)|shares|collection\(|firestore|localStorage|saveSettings\(|saveProfile\(|\bput\(|write\(", l)], f"{len(d)} lignes changées, aucune ne touche au relais, au partage ou à l'enregistrement")
        o = base(); pg = go(o, 3000); T0 = {}
        for u, s in (("music", ".c3"), ("boards", ".c3"), ("lego", ".c3"), ("figs", ".c3"), ("objects", ".c3"), ("books", ".c3")): col(pg, u); T0[u] = sorted({round(a / b, 2) for _, a, b in pg.evaluate(TAILLE, "#cbody " + s)}); ok(pg.locator("#cbody .cs").count() == 0, f"{u} : formes inchangées {T0[u]}")
        propre(pg, "autres collections")
print(f"TOUT EST BON : {commun.n_ok} vérifications")
