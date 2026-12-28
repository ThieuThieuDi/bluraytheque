"""Précieux 2.2 — l'accueil en lignes de tranches : une étagère par collection commencée, dans mon ordre, celles que je veux ; mon objectif et mon dernier trophée sous les favoris.
Le doigt est simulé (événements tactiles de Chromium) : ce n'est pas un iPhone. Parties lançables une par une avec N=3."""
import sys, os, subprocess, functools; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.setdefault("PORT", "8890")
from hub_commun import *
import commun, chemins
chemins.sans(); syn = chemins.syn
N_ = os.environ.get("N"); fais = lambda n: not N_ or N_ == str(n)
AV = "0040e121"; NOMS = {"films": "Films et séries", "games": "Jeux vidéo", "music": "Musique", "boards": "Jeux de société", "lego": "LEGO", "figs": "Figurines", "books": "Livres", "cards": "Cartes", "objects": "Objets"}; ORDRE = list(NOMS)
deborde = lambda pg: pg.evaluate("document.documentElement.scrollWidth-innerWidth")
lignes = lambda pg: pg.eval_on_selector_all(".hrow .hrt", "l=>l.map(b=>b.dataset.v)")
sorties = lambda pg, s="#app": pg.evaluate("s=>[...document.querySelectorAll(s+' .sp.out')].map(b=>b.dataset.sp)", s)
home = lambda pg: db(pg, "meta")["settings"].get("home")
def garde(o, U, n=99):
    """Ne garde que ces collections, n objets au plus dans chacune."""
    k = {}
    for i, c in list(o["copies"].items()):
        u = de(o["elements"][c["elementId"]]); k[u] = k.get(u, 0) + 1
        if u not in U or k[u] > n: del o["copies"][i]
    for i in list(o["series"]):
        if de(o["series"][i]) == "cards" and "cards" not in U: del o["series"][i]
    P = possede(o); [o["elements"].pop(i) for i in list(o["elements"]) if i not in P]; return o
def ajoute(o, u, i, at):
    """Un objet de plus dans la collection u."""
    c = next(c for c in base()["copies"].values() if de(DE[c["elementId"]]) == u); o["elements"][i] = {**cp(DE[c["elementId"]]), "id": i, "title": f"Neuf {i}", "sagaId": None, "seriesId": None, "fav": None}; o["editions"]["d" + i] = {**cp(as_d(DJ["editions"])[c["editionId"]]), "id": "d" + i, "elementId": i, "items": None}; o["copies"]["c" + i] = {**cp(c), "id": "c" + i, "elementId": i, "editionId": "d" + i, "addedAt": at, "coverRef": None}
DE = as_d(DJ["elements"])
def doigt(br, o, w=390, h=844):
    vrai = br.new_context
    class B:
        def new_context(self, **k): return vrai(**{**k, "has_touch": True, "is_mobile": True})
        def __getattr__(self, n): return getattr(br, n)
    pg = ouvre_nav(B(), o, 2500, l=w, h=h); c = pg.context.new_cdp_session(pg)
    pg.T = lambda t, x=None, y=None: c.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": [] if x is None else [{"x": x, "y": y}]}); return pg
def milieu(pg, s, n): return pg.evaluate("([s,n])=>{const r=document.querySelectorAll(s)[n].getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}", [s, n])
def glisse(pg, a, b, n=40, d=13, vus=None):
    pg.T("touchStart", *a)
    for k in range(1, n + 1):
        pg.T("touchMove", a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n); pg.wait_for_timeout(d)
        if vus is not None: s = sorties(pg); (s and (not vus or vus[-1] != s[0])) and vus.append(s[0])
    pg.T("touchEnd"); pg.wait_for_timeout(450)
def calme(pg):   # l'appli finit d'abord ce qu'elle fait toute seule à l'ouverture (sagas, artistes, affiches)
    for _ in range(15):
        a = db(pg); pg.wait_for_timeout(2500)
        if a == db(pg): return a
    return db(pg)
R1 = lambda u, s=".sp": f'.hrow:has([data-v="{u}"]) {s}'
AN = datetime.date.today().year; BUT = {"goals": {"id": "goals", "list": [{"id": "g", "k": "add", "u": "films", "n": 500, "y": AN, "at": T}]}}
with sync_playwright() as p:
    br = p.chromium.launch(); go = functools.partial(ouvre_nav, br)

    if fais(1):
        print("1. Une étagère par collection commencée"); o = base(); pg = go(o, 2500); ok(lignes(pg) == ORDRE, "neuf collections, neuf étagères"); D = db(pg); n = lambda u: sum(1 for c in D["copies"].values() if de(D["elements"][c["elementId"]]) == u)
        for u in U8: ok(pg.locator(R1(u, ".hrt i")).inner_text() == str(n(u)) and 0 < pg.locator(R1(u)).count() <= n(u) and pg.locator(R1(u, ".spr")).count() == 1, f"{NOMS[u]} : {n(u)} objets, une seule ligne de {pg.locator(R1(u)).count()} tranches")
        ok(pg.locator(R1("cards", ".hv")).count() > 3 and pg.locator(R1("cards")).count() == 0, "les cartes, de face, debout sur leur étagère"); ok(not sorties(pg) and pg.locator("#app .m3,#app .mb,#app .mini").count() == 0, "rien de sorti en arrivant, plus de petites jaquettes")
        x = pg.evaluate("[...document.querySelectorAll('.hsp .spr')].map(r=>{const W=innerWidth;return [...r.querySelectorAll('.sp')].every(b=>{const a=b.getBoundingClientRect();return a.left>=15&&a.right<=W-15&&a.width>=12&&a.height>55})})"); ok(len(x) == 8 and all(x), "aucune tranche coupée au bord, aucune trop fine")
        for U in (["films"], ["films", "games"], ["films", "music", "cards"]):
            o = garde(base(), U); pg = go(o, 2200); ok(lignes(pg) == U, f"{len(U)} collection(s) : {len(U)} étagère(s), aucune vide"); t = txt(pg, "#app"); ok("à commencer" not in t and "Pas encore" not in t, "   rien sur les autres"); H = pg.evaluate("document.querySelector('.hrow .sp').offsetHeight"); ok(H > 115 if len(U) < 3 else H < 110, f"   tranches de {H} points"); propre(pg, "accueil")
        pg = go(base(vide=True), 1500); t = txt(pg, "#app"); ok("Ton premier objet" in t and not lignes(pg) and pg.locator(".harr,.hst,.hgoal").count() == 0, "compte vide : seulement « Ton premier objet »"); tap(pg, ".hempty [data-act=openAdd]"); ok(pg.locator("#sheet.scanf.on").count() == 1, "   « Scanner »"); propre(pg, "vide")
        o = garde(base(), ["films"]); ajoute(o, "games", "nj", T + 9e5); pg = go(o, 2200); ok(lignes(pg) == ["films", "games"], "le premier jeu fait arriver l'étagère des jeux")
        for u in ORDRE: pg = go(garde(base(), [u]), 1700) if u != "films" else pg; syn(pg, "goHome"); tap(pg, f'.hrow [data-v="{u}"]', 450); ok(NOMS[u] in txt(pg, ".hero") and not pg.errs, f"{NOMS[u]} seule : son nom ouvre la collection")

    if fais(2):
        print("2. Les plus récents, à gauche"); o = garde(base(), ["films", "games"]); [ajoute(o, "films", f"n{k}", T + 1e6 + k) for k in range(40)]; pg = go(o, 2500); S = pg.eval_on_selector_all(R1("films"), "l=>l.map(b=>b.dataset.sp)"); ok(S[:5] == ["cn39", "cn38", "cn37", "cn36", "cn35"], "le dernier ajouté en premier"); a = len(S); ok(15 <= a <= 23 and pg.locator(R1("films", ".spr")).count() == 1, f"autant que la largeur en tient : {a} sur 62"); ok(pg.locator(R1("films", ".hrt i")).inner_text() == str(sum(1 for c in o["copies"].values() if de(o["elements"][c["elementId"]]) == "films")), "le compte dit tout")
        ok(pg.evaluate("s=>{const L=[...document.querySelectorAll(s)];return Math.max(...L.map(b=>b.getBoundingClientRect().right))<=innerWidth-14}", R1("films")), "la dernière tranche entière"); propre(pg, "récents")
        im = lambda g: g.route(re.compile(r"image\.tmdb|/gimg/|igdb\.com|coverart|covers\."), lambda r: r.fulfill(status=200, content_type="image/png", body=PNG, headers=CORS)); C = "[...document.querySelectorAll('.hrow:has([data-v=\"films\"]) .sp')].map(b=>b.style.getPropertyValue('--c'))"; o = garde(base(), ["films", "games"]); pg = go(o, 1200, avant=im); pg.evaluate("window.RP=0;new MutationObserver(m=>{RP+=m.length}).observe(document.querySelector('#app'),{childList:true})"); pg.wait_for_timeout(5000); c = pg.evaluate(C); ok(len(set(c)) <= 2 and len(c) > 15, f"la couleur de chaque tranche vient de sa jaquette {sorted(set(c))[:3]}"); pg.evaluate("RP=0"); [(pg.evaluate("dispatchEvent(new Event('resize'))"), pg.wait_for_timeout(500)) for _ in range(3)]; ok(pg.evaluate("RP") == 0 and pg.evaluate(C) == c, "et l'accueil ne se redessine pas pour ça"); propre(pg, "couleurs")

    if fais(3):
        print("3. Le même geste que dans la collection"); o = garde(base(), ["films", "games", "lego"]); [ajoute(o, "films", f"g{k}", T + k) for k in range(20)]; pg = doigt(br, o); s = R1("films"); a = milieu(pg, s, 0); vus = []; glisse(pg, a, (372, a[1]), 90, 12, vus)
        ok(len(vus) >= 10, f"le doigt glisse : {len(vus)} jaquettes l'une après l'autre"); ok(sorties(pg) == vus[-1:] and pg.locator("#sheet.on").count() == 0 and pg.evaluate("scrollY") == 0, "la dernière reste, aucune fiche, la page n'a pas bougé"); x = pg.locator(R1("films", ".sp.out .c3")); ok(x.count() == 1 and x.locator(".band").count() == 1, "une vraie jaquette, avec son bandeau")
        b = pg.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect(),h=document.querySelector(s).closest('.hrow').getBoundingClientRect();return [r.left,r.right,r.top-h.top,innerWidth]}", R1("films", ".sp.out .c3")); ok(b[0] >= 0 and b[1] <= b[3] and b[2] > 20, "elle tient dans la page, sous le nom")
        a = milieu(pg, R1("games"), 2); glisse(pg, a, (a[0] + 40, a[1]), 12); ok(len(sorties(pg)) == 1 and pg.locator(R1("games", ".sp.out")).count() == 1 and pg.locator(R1("films", ".sp.out")).count() == 0, "je passe à une autre étagère : la première se range"); i = sorties(pg)[0]; pg.touchscreen.tap(*milieu(pg, R1("games", ".sp.out"), 0)); pg.wait_for_timeout(500); ok(pg.locator("#sheet.fiche.on").count() == 1 and o["elements"][o["copies"][i]["elementId"]]["title"][:8] in txt(pg), "toucher la jaquette sortie : sa fiche"); syn(pg, "close"); pg.wait_for_timeout(400)
        syn(pg, "goHome"); pg.evaluate("scrollTo(0,0)"); pg.wait_for_timeout(200); sorties(pg) or (pg.touchscreen.tap(*milieu(pg, s, 3)), pg.wait_for_timeout(300)); h = pg.locator(".hero.home h1").bounding_box(); pg.touchscreen.tap(h["x"] + 40, h["y"] + 12); pg.wait_for_timeout(300); ok(not sorties(pg), "toucher ailleurs : elle rentre")
        pg.evaluate("document.querySelector('#app').style.minHeight='2600px'"); a = milieu(pg, s, 5); glisse(pg, a, (a[0] + 5, a[1] - 170), 12); ok(not sorties(pg) and pg.evaluate("scrollY") > 90, "faire défiler l'accueil depuis une étagère n'ouvre rien"); pg.evaluate("scrollTo(0,0)")
        pg.wait_for_timeout(200); pg.touchscreen.tap(*milieu(pg, s, 4)); pg.wait_for_timeout(300); ok(len(sorties(pg)) == 1, "un toucher sort la jaquette"); tap(pg, '.hrow [data-v="films"]', 500); syn(pg, "goHome"); pg.wait_for_timeout(300); ok(not sorties(pg), "je pars, je reviens : tout est rangé"); propre(pg, "geste")
        pg = doigt(br, base()); pg.wait_for_timeout(1500); pg.evaluate("s=>document.querySelector(s).scrollIntoView({block:'center'})", R1("cards", ".hfav")); pg.wait_for_timeout(250); q = R1("cards", ".hfav>div"); q = q if pg.evaluate("s=>{const e=document.querySelector(s);return e.scrollWidth>e.clientWidth+20&&getComputedStyle(e).overflowX!=='visible'}", q) else R1("cards", ".hfav"); m = pg.evaluate("s=>{const e=document.querySelector(s);e.scrollLeft=120;return e.scrollLeft}", q); ok(m > 60, "les cartes défilent de côté"); syn(pg, "goHome"); pg.wait_for_timeout(200); pg.locator(R1("cards", ".hv .c3, .hv .film, .hv [data-act]")).first.click(); pg.wait_for_timeout(450); ok(pg.locator("#sheet.on").count() == 1, "toucher une carte : sa fiche"); propre(pg, "cartes")

    if fais(4):
        print("4. Arranger mon accueil"); o = garde(base(), ["films", "games", "music", "lego"]); pg = go(o, 2500); avant = calme(pg); tap(pg, ".harr"); t = txt(pg); ok("Arranger mon accueil" in t and pg.locator("#olist .orow").count() == 4 and pg.locator("#olist .sw.on").count() == 4, "mes quatre collections, toutes montrées"); ok(pg.locator("#sheet .chips .chip").count() == 5 and "Pas encore commencées" in t, "les cinq autres, à commencer"); ok(all(b["height"] >= 44 and b["width"] >= 40 for b in [x.bounding_box() for x in pg.locator("#olist .hsw,#olist .ohandle").all()]), "poignées et boutons assez grands pour le doigt")
        h = pg.locator("#olist .ohandle"); a, b = h.nth(3).bounding_box(), h.nth(0).bounding_box(); pg.mouse.move(a["x"] + 12, a["y"] + 20); pg.mouse.down(); pg.mouse.move(b["x"] + 12, b["y"] + 4, steps=14); pg.wait_for_timeout(200); pg.mouse.up(); pg.wait_for_timeout(450)
        ok(pg.eval_on_selector_all("#olist .orow", "l=>l.map(e=>e.dataset.id)") == ["lego", "films", "games", "music"] and lignes(pg) == ["lego", "films", "games", "music"], "LEGO tiré en haut : l'accueil suit tout de suite"); ok(home(pg)["ord"][:4] == ["lego", "films", "games", "music"] and sorted(home(pg)["ord"]) == sorted(ORDRE), "l'ordre est enregistré, les neuf y sont")
        tap(pg, '#olist [data-act=hmTog][data-v="games"]'); ok(lignes(pg) == ["lego", "films", "music"] and pg.locator('#olist [data-v="games"]').get_attribute("aria-checked") == "false", "« Jeux vidéo » éteint : il quitte l'accueil, la feuille reste ouverte"); syn(pg, "close"); pg.wait_for_timeout(300); ok("1 cachée" in txt(pg, ".harr"), "le bouton rappelle « 1 cachée »")
        fin = db(pg); sans = lambda D: {c: {i: x for i, x in v.items() if not i.startswith("ar_")} for c, v in D.items() if c != "meta"}   # ar_ : la discographie d'un artiste, que l'appli complète toute seule
        ok(sans(fin) == sans(avant) and {k: v for k, v in fin["meta"]["settings"].items() if k != "home"} == {k: v for k, v in avant["meta"]["settings"].items() if k != "home"}, "aucun objet, aucun autre réglage touché"); ok(set(fin["meta"]) == set(avant["meta"]), "rien d'autre d'écrit")
        page(pg, "search"); pg.fill("#gq", "a"); pg.wait_for_timeout(600); ok("games" in univers(pg), "une collection cachée reste dans la recherche"); page(pg, "stats"); ok("Jeux vidéo" in txt(pg, "#app"), "   et dans mes chiffres"); propre(pg, "arranger")
        pg = go(cp(fin), 2500); ok(lignes(pg) == ["lego", "films", "music"], "je rouvre l'appli : même ordre, même choix")
        z = cp(fin); ajoute(z, "games", "nj", z["meta"]["settings"]["home"]["off"]["games"] + 5000); pg = go(z, 2500); t = txt(pg, ".hnew"); ok(pg.locator(".hnew").count() == 1 and "Jeux vidéo" in t and "1 nouvel objet" in t, "un jeu ajouté depuis : une ligne le dit"); tap(pg, ".hnew"); ok(lignes(pg) == ["lego", "films", "games", "music"] and pg.locator(".hnew").count() == 0 and "games" not in home(pg)["off"], "« Afficher » la remet à sa place"); propre(pg, "cachée")
        pg = go(cp(fin), 2500); tap(pg, ".harr"); [tap(pg, f'#olist [data-act=hmTog][data-v="{u}"]', 200) for u in ("lego", "films", "music")]; syn(pg, "close"); ok(not lignes(pg) and "4 cachées" in txt(pg, ".harr") and "Ton premier objet" not in txt(pg, "#app"), "tout caché : l'accueil reste propre, le bouton est là"); tap(pg, ".harr"); [tap(pg, f'#olist [data-act=hmTog][data-v="{u}"]', 200) for u in ("lego", "films", "games", "music")]; syn(pg, "close"); ok(len(lignes(pg)) == 4, "et tout revient")
        tap(pg, ".harr"); tap(pg, '#sheet .chip[data-v="books"]', 500); ok("Livres" in txt(pg, ".hero") and pg.locator("#sheet.on").count() == 0, "une collection à commencer s'ouvre d'un toucher"); propre(pg, "tout caché")
        pg = go(garde(base(), ["films"]), 2200); tap(pg, ".harr"); ok(pg.locator("#olist .ohandle").count() == 0 and "glisser" not in txt(pg), "une seule collection : rien à ranger, pas de poignée")
        for bad in (5, "x", {"ord": "films", "off": []}, {"ord": ["zz", "lego", "lego", None], "off": {"zz": 1}}): z = base(home=bad); pg = go(z, 2000); ok(sorted(lignes(pg)) == sorted(ORDRE) and not pg.errs, f"réglage abîmé {str(bad)[:38]} : l'accueil s'affiche quand même")
        pg = doigt(br, base(), 375, 667); tap(pg, ".harr", 500); m = pg.evaluate("(()=>{const s=document.querySelector('#sheet');s.scrollTop=9999;return s.scrollTop})()"); pg.wait_for_timeout(150); pg.locator('#olist [data-act=hmTog][data-v="objects"]').tap(); pg.wait_for_timeout(350); ok(abs(pg.evaluate("document.querySelector('#sheet').scrollTop") - m) < 4, "petit écran : la feuille ne remonte pas quand j'éteins la dernière")

    if fais(5):
        print("5. Mon objectif et mon dernier trophée"); pg = go(base(meta=BUT), 2500); B = pg.locator(".hst button"); ok(B.count() == 2 and "sur 500" in B.nth(0).inner_text().replace("\u202f", " ") and "Trophée" in B.nth(1).inner_text(), f"côte à côte : {B.nth(0).inner_text().split(chr(10))[0]} · {B.nth(1).inner_text().split(chr(10))[0]}"); y = pg.evaluate("['.hfavs','.hst','.hrow'].map(s=>document.querySelector(s).getBoundingClientRect().y)"); ok(y == sorted(y) and y[1] < 420, "juste sous les favoris, avant les étagères"); H = pg.evaluate("document.querySelector('.hst').offsetHeight"); ok(H <= 76, f"{H:.0f} points de haut"); ok(pg.locator(".hgoal").count() == 0, "plus de barre en bas de page")
        B.nth(0).click(); pg.wait_for_timeout(400); ok("Mes objectifs" in txt(pg, ".top"), "l'un ouvre mes objectifs"); syn(pg, "goHome"); pg.locator(".hst button").nth(1).click(); pg.wait_for_timeout(400); ok("Mes trophées" in txt(pg, ".top"), "l'autre, mes trophées"); propre(pg, "bandeau")
        o = base(meta={**BUT, "profile": {"id": "profile", "troV": 2, "tro": {"Critique": 1, "Collectionneur": 2}, "troAt": {"Collectionneur|2": T - 5e8, "Critique|1": T - 1e6}}}); pg = go(o, 2500); d = calme(pg)["meta"]["profile"].get("troAt", {}); der = max(d, key=lambda k: (d[k], int(k.split("|")[1]))); nv = int(der.split("|")[1]); ex = {k.split("|")[0] for k in d if (d[k], int(k.split("|")[1])) == (d[der], nv)}; ok(any(x in txt(pg, ".hst") for x in ex) and ["", "bronze", "argent", "or", "platine"][nv] in txt(pg, ".hst"), f"le dernier gagné, le plus haut en cas d'égalité : {der}")
        o["meta"]["profile"]["tro"] = {t.split("|")[0]: int(t.split("|")[1]) for t in d}; o["meta"]["profile"]["troAt"] = {**{k: T - 9e8 for k in d}, "Critique|1": T - 1e6}; o["meta"]["profile"]["tro"]["Critique"] = max(1, o["meta"]["profile"]["tro"].get("Critique", 1)); k = f'Critique|{o["meta"]["profile"]["tro"]["Critique"]}'; o["meta"]["profile"]["troAt"][k] = T - 1e6; pg = go(o, 2500); ok("Critique" in txt(pg, ".hst"), "un trophée de bronze gagné hier passe devant un vieux platine")
        for hide, n in ((["goals"], 1), (["tro"], 1), (["goals", "tro"], 0)): pg = go(base(meta={**BUT, "profile": {"id": "profile", "hide": hide}}), 2200); x = pg.locator(".hst button"); ok(x.count() == n and (not n or x.first.bounding_box()["width"] > 340), f"caché dans le profil {hide} : {n} tuile" + (", sur toute la largeur" if n else ""))
        pg = go(base(), 2200); ok("Idée d'objectif" in txt(pg, ".hst"), "sans objectif : une idée"); pg = go(garde(base(), ["films"], 1), 2000); ok("Idée d'objectif" not in txt(pg, "#app"), "un seul objet : on ne propose rien"); propre(pg, "sans objectif")
        long = {"goals": {"id": "goals", "list": [{"id": "g", "k": "free", "t": "Terminer l'anticonstitutionnellementissime collection complète de tous les films du monde", "at": T}]}}; pg = go(base(meta=long), 2200, 320, 568); ok(deborde(pg) <= 0 and pg.locator(".hst").bounding_box()["height"] < 100, "un nom interminable, sur petit écran : tout tient")

    if fais(6):
        print("6. Tous les écrans"); o = base(meta=BUT); pg = go(o, 2200)
        for w, h in ((320, 568), (350, 700), (375, 667), (390, 844), (440, 956), (600, 900), (768, 1024), (1024, 768), (1280, 900), (844, 390)):
            pg.set_viewport_size({"width": w, "height": h}); pg.wait_for_timeout(500); x = pg.evaluate("(()=>{const L=[...document.querySelectorAll('.hsp .spr')].map(r=>{const S=[...r.querySelectorAll('.sp')],a=r.getBoundingClientRect();return Math.max(...S.map(b=>b.getBoundingClientRect().right))<=a.right-14&&Math.min(...S.map(b=>b.getBoundingClientRect().width))>=12});return [L.length,L.every(Boolean),document.querySelector('.hrow').getBoundingClientRect().width]})()"); ok(deborde(pg) <= 0 and x[0] == 8 and x[1] and x[2] <= 760, f"{w} × {h}")
            pg.locator(R1("films")).nth(3).click(); pg.wait_for_timeout(200); ok(deborde(pg) <= 0 and len(sorties(pg)) == 1, "   une jaquette sortie : rien ne déborde"); pg.locator(R1("films")).nth(0).click(); pg.wait_for_timeout(120)
        propre(pg, "écrans"); x = pg.evaluate("[...document.querySelectorAll('.hrt,.harr,.hst button')].map(b=>b.getBoundingClientRect().height)"); ok(pg.locator(".hrow h2").count() == 9 and min(x) >= 43.9, f"des titres pour VoiceOver, des boutons assez hauts ({min(x):.0f} points au moins)"); pg.locator(R1("films")).nth(2).focus(); pg.keyboard.press("Enter"); pg.wait_for_timeout(250); ok(pg.locator(R1("films", ".sp.out")).count() == 1, "au clavier aussi")

    if fais(7):
        print("7. 3 000 objets"); o = garde(base(), U9); K = [c for c in o["copies"].values()]
        for k in range(3000): c = K[k % len(K)]; e = o["elements"][c["elementId"]]; i = f"m{k}"; o["elements"][i] = {**e, "id": i, "title": f"{e['title']} {k}", "sagaId": None, "seriesId": None}; o["copies"][f"c{i}"] = {**c, "id": f"c{i}", "elementId": i, "addedAt": T - k * 1000}
        pg = go(o, 5000); ms = pg.evaluate("(()=>{const t=[];for(let k=0;k<6;k++){let b=document.createElement('button');b.dataset.act='hubGo';b.dataset.v='wish';document.body.append(b);b.click();b.remove();b=document.createElement('button');b.dataset.act='goHome';document.body.append(b);const a=performance.now();b.click();document.body.offsetHeight;t.push(performance.now()-a);b.remove()}return Math.max(...t.slice(1))})()"); ok(ms < 250, f"revenir à l'accueil : {ms:.0f} ms"); n = pg.evaluate("document.querySelectorAll('#app *').length"); ok(n < 2500, f"une page légère : {n} éléments"); ok(len(lignes(pg)) == 9, "neuf étagères"); propre(pg, "3 000 objets")

    if fais(8):
        print("8. Rien d'autre n'a changé"); g = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True).stdout; F = [f for f in g("diff", "--name-only", AV).split() if not f.startswith("tests/")]; ok({"index.html", "sw.js"} <= set(F) <= {"index.html", "sw.js"} | F23, f"seuls l'appli et ce qui sert aux jeux de société changent {F}")
        s = open(ROOT + "/index.html", encoding="utf-8").read(); v = g("show", f"{AV}:index.html"); A, B = [set(re.findall(r"^  (\w+): (?:async )?(?:\(?[\w, ]*\)?) =>", x, re.M)) for x in (v, s)]; ok(A <= B and B - A == {"homeArr", "hmTog"}, f"toutes les actions sont là, deux de plus {B - A}")
        d = [l for l in g("diff", "-U0", AV, "--", "index.html").split("\n") if l[:1] in "+-" and l[:3] not in ("+++", "---") and not L23(l)]; x = [l for l in d if re.search(r"RELAIS \+(?! \"/cover)|shares|collection\(|firestore|localStorage|saveSettings\(|saveProfile\(|\bput\(|write\(", l)]; ok(len(x) == 1 and x[0].startswith("+const saveHome = ") and "saveSettings({ home })" in x[0], f"{len(d)} lignes changées, une seule enregistre quelque chose : l'arrangement de l'accueil")
        for m in ("miniOf", "homeGoal", "HROWS", ".m3", ".mb{", ".hgoal"): ok(m not in s, f"« {m} » : plus aucune trace")
        w = open(ROOT + "/sw.js", encoding="utf-8").read(); V = re.search(r'const VERSION = "([\d.]+)"', s)[1]; ok(f'pr-shell-v{V}"' in w, f"version {V}, la même dans sw.js"); q = lambda x: re.sub(r"pr-shell-v[\d.]+", "", x); ok(q(SW23(w)) == q(g("show", f"{AV}:sw.js")), "le hors connexion n'a pas changé")
print(f"TOUT EST BON : {commun.n_ok} vérifications")
