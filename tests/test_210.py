"""Précieux 2.1 — l'or, les bandeaux de formats, les vraies images de l'accueil, le nom, « Modifier », « Moi ».
Compare aussi la 2.1 à la 2.0.1 (commit ee94970e) : mêmes fonctions, mêmes données. Base et réseau simulés, navigateur Chromium. Parties lançables une par une avec N=3."""
import sys, os, subprocess, functools, io; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.setdefault("PORT", "8860")
from hub_commun import *
import commun, chemins
chemins.sans(); syn = chemins.syn
N_ = os.environ.get("N"); fais = lambda n: not N_ or N_ == str(n)
AV = "ee94970e"; VIEUX = "/tmp/pr201"; NOMS = {"films": "Films et séries", "games": "Jeux vidéo", "music": "Musique", "boards": "Jeux de société", "lego": "LEGO", "figs": "Figurines", "books": "Livres", "cards": "Cartes", "objects": "Objets"}
def col(pg, u, w=450): syn(pg, "goHome"); tap(pg, f'.hrow [data-v="{u}"]', w)
deborde = lambda pg: pg.evaluate("document.documentElement.scrollWidth-innerWidth")
JPG = "data:image/svg+xml;utf8," + urllib.parse.quote('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="440"><rect width="300" height="440" fill="#357"/></svg>')
def film(o, i, f, t=None, box="standard", **c):
    """Un film (ou un jeu) de plus, dans le format f."""
    jeu = f not in ("bd", "4k", "dvd", "vhs"); o["elements"][i] = {"id": i, "universe": "games" if jeu else "films", "kind": "game" if jeu else "movie", "title": t or f"Essai {i}", "year": 2010, "poster": None if jeu else f"/{i}.jpg", "gcover": f"co{i}" if jeu else None, "tmdbId": None, "noMatch": True, "infoV": 4, "ginfo": 1, "createdAt": T}
    o["editions"]["d" + i] = {"id": "d" + i, "elementId": i, "format": f, "box": box}; o["copies"]["c" + i] = {"id": "c" + i, "elementId": i, "editionId": "d" + i, "format": f, "addedAt": T + len(o["copies"]), **c}; return "c" + i
RGB = "(e,p)=>getComputedStyle(e)[p||'backgroundColor']"
LUM = "const lum=c=>{const a=c.match(/[\\d.]+/g).slice(0,3).map(x=>{x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4});return .2126*a[0]+.7152*a[1]+.0722*a[2]},ct=(a,b)=>(Math.max(lum(a),lum(b))+.05)/(Math.min(lum(a),lum(b))+.05);"
OR = "rgb(227, 180, 92)"
def images(g): g.route(re.compile(r"image\.tmdb|/gimg/|igdb\.com|coverart|rebrickable.*(jpg|png)|tcg.*(webp|png|jpg)|optcg|couv|covers\."), lambda r: r.fulfill(status=200, content_type="image/png", body=PNG, headers=CORS))
with sync_playwright() as p:
    br = p.chromium.launch(); go = functools.partial(ouvre_nav, br)

    if fais(1):
        print("1. L'accueil porte le nom"); o = base(); pg = go(o, 2500); h = pg.locator("#app .hero.home h1"); ok(h.inner_text().strip() == "Précieux" and h.locator("svg").count() == 1, "« Précieux » et sa gemme"); ok(pg.evaluate("e=>getComputedStyle(e).color", h.locator("svg").element_handle()) == OR, "la gemme est dorée")
        n = []
        for u in U9: col(pg, u, 250); n += [(u, u)] * len(re.findall("précieux", txt(pg, "#app").lower()))
        for v in ("wish", "favs", "lists", "stats", "goals", "trophies"): page(pg, v, 250); n += [(v, x) for x in re.findall(".*précieux.*", txt(pg, "#app").lower())]
        ok(not [x for x in n if "date d'achat" not in x[1]], "nulle part ailleurs dans les collections et les pages : une signature, pas une publicité"); syn(pg, "goHome")
        for w in (390, 375, 351, 350, 320):
            pg.set_viewport_size({"width": w, "height": 700}); pg.wait_for_timeout(150); ok("Moi" not in txt(pg, "#app .hero.home") and deborde(pg) <= 0, f"{w} points : la photo seule, sans « Moi » (2.1.1)"); a, b = pg.locator("#app .hero.home h1").bounding_box(), pg.locator("#tab-profile").bounding_box(); ok(a["x"] + a["width"] <= b["x"] and b["x"] + b["width"] <= w and b["height"] >= 44, "   rien ne se touche")
        pg.set_viewport_size({"width": 390, "height": 844}); ok(pg.locator("#tab-profile").get_attribute("aria-label") == "Moi", "lu « Moi » dans tous les cas"); tap(pg, "#tab-profile"); ok(pg.locator("#app .mhead").count() == 1, "le même endroit, la même page"); propre(pg, "accueil")

    if fais(2):
        print("2. L'accueil montre mes vrais objets"); o = base(); pg = go(o, 2500, avant=images); R = pg.evaluate("[...document.querySelectorAll('.hrow button')].map(b=>[b.dataset.v,b.querySelectorAll('.mb').length,b.querySelectorAll('.mb img').length,[...b.querySelectorAll('.mb,.dk')].every(m=>{const a=m.getBoundingClientRect(),z=b.getBoundingClientRect();return a.left>=z.left-1&&a.right<=z.right+3})])"); 
        ok(len(R) == 9 and all(1 <= n <= 3 for _, n, _, _ in R), "neuf collections, un à trois objets chacune"); ok(all(x[3] for x in R), "aucun ne sort de sa place"); ok(sum(1 for x in R if x[2]) >= 6, "de vraies images dès qu'il y en a")
        for i, t in enumerate(("a", "b", "c", "d")): o["elements"]["n" + t] = {**o["elements"][next(i for i, e in o["elements"].items() if de(e) == "films" and e.get("poster"))], "id": "n" + t, "title": "Neuf " + t, "poster": f"/neuf{t}.jpg"}; film(o, "n" + t, "bd", "Neuf " + t); o["elements"]["n" + t]["poster"] = f"/neuf{t}.jpg"; o["copies"]["cn" + t]["addedAt"] = T + 1e6 + i
        pg = go(o, 2200); S = pg.eval_on_selector_all('.hrow [data-v="films"] .mb img', "l=>l.map(i=>i.src)"); ok([re.search(r"neuf(\w)", s)[1] for s in S] == ["d", "c", "b"], "les trois derniers ajoutés, le plus récent devant")
        z = pg.eval_on_selector_all('.hrow [data-v="films"] .mb', "l=>l.map(e=>+getComputedStyle(e).zIndex||0)"); ok(z == sorted(z, reverse=True), "le plus récent n'est pas caché par les autres")
        pg = go(o, 2500, avant=lambda g: g.route("https://image.tmdb.org/**", lambda r: r.fulfill(status=404, body="", headers=CORS))); x = pg.locator('.hrow [data-v="films"]'); ok(x.locator(".mb").count() == 3 and x.locator(".mb img").count() == 0 and x.locator(".mb svg").count() == 3, "image introuvable : le pictogramme de la collection, jamais une image cassée")
        o = base(vide=True); film(o, "u1", "bd", "Tout seul"); pg = go(o, 1800); ok(pg.locator('.hrow [data-v="films"] .mb').count() == 1 and pg.locator('.hrow [data-v="games"] .mini em').count() == 3, "un seul objet : un seul boîtier ; collection vide : les pointillés de la 2.0"); ok("à commencer" in txt(pg, "#app"), "   et « à commencer »")
        o = base(vide=True); pg = go(o, 1500); ok("Ton premier objet" in txt(pg, "#app") and pg.locator(".mb").count() == 0, "rien du tout : la page d'accueil de la 2.0"); ok(pg.evaluate(RGB, pg.locator(".hempty .btn.gold").element_handle()) == OR, "   « Scanner » est l'action dorée")
        o = base(vide=True); K = base(); m = next(c for c in K["copies"].values() if c["format"] == "lp"); 
        for t, i in (("copies", m["id"]), ("editions", m["editionId"]), ("elements", m["elementId"])): o[t][i] = K[t][i]
        pg = go(o, 1800); ok(pg.locator('.hrow [data-v="music"] .dk').count() == 1, "un vinyle récent : son disque dépasse"); propre(pg, "images")
        for w, h in ((320, 568), (375, 667), (430, 932), (768, 1024), (1024, 768)): pg = go(base(), 1600, w, h); ok(deborde(pg) <= 0 and pg.evaluate("[...document.querySelectorAll('.hrow .mb')].every(m=>{const a=m.getBoundingClientRect(),z=m.closest('button').getBoundingClientRect();return a.right<=z.right+3&&a.height>30})"), f"{w} × {h} : tout tient")

    if fais(3):
        print("3. Les bandeaux : chaque format, au bon endroit"); GP = pg0 = None; o = base(vide=True); s = open(ROOT + "/index.html", encoding="utf-8").read(); b = s[s.index("const GP = Object.fromEntries"):s.index("const GPK")]; C = {a or c: d for a, c, d in re.findall(r'(?:"([\w]+)"|\b([a-z]\w*)): \["[^"]+", "([^"]+)", "#', b)}; ok(len(C) >= 45 and "autre" in C, f"{len(C)} consoles connues")
        for f, t in (("bd", "BLU-RAY"), ("4k", "4K ULTRA HD"), ("dvd", "DVD")): film(o, "f" + f, f)
        film(o, "fst", "4k", "Boîtier métal", box="steelbook"); film(o, "fin", "vhs", "Format inconnu"); film(o, "fph", "bd", "Ma photo", coverRef="vph"); o["covers"]["vph"] = {"id": "vph", "d": JPG, "src": "photo", "at": T}; film(o, "fau", "bd", "Affiche recopiée", coverRef="vau"); o["covers"]["vau"] = {"id": "vau", "d": JPG, "src": "tmdb", "at": T}
        for k in C: film(o, "g" + k, k)
        pg = go(o, 2500); col(pg, "films", 700); B = lambda i: pg.evaluate("i=>{const e=document.querySelector(`#cbody .c3[data-id=\"${i}\"]`),b=e&&e.querySelector('.band');return !e?'absent':!b||getComputedStyle(b).display==='none'?'':b.textContent}", i)
        ok([B("c" + x) for x in ("fbd", "f4k", "fdvd")] == ["BLU-RAY", "4K ULTRA HD", "DVD"], "Blu-ray, 4K, DVD"); ok(B("cfst") == "4K ULTRA HD" and "linear-gradient" in pg.evaluate("getComputedStyle(document.querySelector('.c3[data-id=cfst] .band')).backgroundImage"), "steelbook : bandeau métal, format gravé"); ok(B("cfin") == "", "format inconnu : aucun bandeau inventé"); ok(B("cfph") == "", "ma propre photo : telle quelle"); ok(B("cfau") == "BLU-RAY", "affiche recopiée par l'appli : avec son bandeau")
        G = pg.evaluate("[...document.querySelectorAll('#cbody .c3.hb')].map(e=>{const a=e.querySelector('.art').getBoundingClientRect(),b=e.querySelector('.band').getBoundingClientRect(),c=e.getBoundingClientRect();return [a.width/a.height,Math.abs(b.bottom-a.top),b.width-c.width,b.scrollWidth]})"); ok(all(.72 < g[0] < .76 and g[1] < 1 and abs(g[2]) < 1 for g in G), "le boîtier grandit : la jaquette n'est pas plus rognée qu'en 2.0, et le bandeau ne la couvre pas")
        ok(all(x and "," in x for x in pg.eval_on_selector_all("#cbody .c3", "l=>l.map(e=>e.getAttribute('aria-label'))") if "inconnu" not in (x or "")), "lu à voix haute : le titre, puis le format")
        syn(pg, "goCol", "games", 900); 
        for _ in range(12): pg.evaluate("scrollBy(0,900)"); pg.wait_for_timeout(60)
        X = {k: B("cg" + k) for k in C}; ok(X.pop("autre") == "" and all(X[k] == C[k] for k in X), "chaque console a le sien, « autre console » n'en a pas")
        L = pg.evaluate("()=>{" + LUM + "return [...document.querySelectorAll('#cbody .band')].map(b=>{const s=getComputedStyle(b);return [b.textContent,ct(s.color,s.backgroundColor),b.scrollWidth>b.clientWidth+1]})}"); ok(not [x for x in L if x[1] < 4.5], f"tous lisibles (contraste d'au moins 4,5 ; le plus faible {min(x[1] for x in L):.1f})"); ok(not [x for x in L if x[2]], "aucun nom coupé")
        syn(pg, "goCol", "films", 500); L = pg.evaluate("()=>{" + LUM + "return [...document.querySelectorAll('#cbody .hb:not(.steel) .band')].map(b=>ct(getComputedStyle(b).color,getComputedStyle(b).backgroundColor))}"); ok(min(L) >= 4.5, "les films aussi")
        for i, t in (("cf4k", "4K ULTRA HD"), ("cgps5", "PS5")): do(pg, "openCopy", "", i, 450); ok(pg.locator("#sheet .bigcase .band").inner_text() == t, f"sur la fiche : {t}"); syn(pg, "close")
        o = base(); next(e for e in o["elements"].values() if de(e) == "films" and e["id"] in possede(o))["fav"] = T; pg = go(o, 2200); ok(pg.locator(".hfav .band").count() >= 1, "sur mes favoris de l'accueil"); col(pg, "films", 700); tap(pg, "[data-act=trTog]", 600); pg.locator("#cbody .sp").nth(3).click(); pg.wait_for_timeout(300); ok(pg.locator("#cbody .sp.out .band").count() == 1 and pg.locator('#cbody .sp:not(.out)[style*="--k:"]').count() == pg.locator("#cbody .sp:not(.out)").count(), "en tranches : la jaquette sortie a son bandeau, les autres un liseré"); tap(pg, "[data-act=trTog]"); tap(pg, '.vtabs [data-v="collection"]', 600); a = pg.locator("#cbody .sgs .sp:not(.no)").count(); ok(a and pg.locator('#cbody .sgs .sp:not(.no)[style*="--k:"]').count() == a and pg.locator('#cbody .sgs .sp.no[style*="--k:"]').count() == 0, "dans une saga : un liseré sur ce que j'ai, rien sur ce qui manque")
        tap(pg, "#cbody [data-act=openGroup]", 600); a = pg.eval_on_selector_all("#sheet .gitem", "l=>l.map(g=>{const b=g.querySelector('.badge'),n=g.querySelector('.num');if(!b||!n)return null;const x=b.getBoundingClientRect(),y=n.getBoundingClientRect(),z=g.querySelector('.film').getBoundingClientRect();return [getComputedStyle(b).display!=='none',x.left>=y.right-1,x.right<=z.right]}).filter(Boolean)"); ok(a and all(all(x) for x in a), f"saga ouverte : {len(a)} étiquettes de format, à côté du numéro"); syn(pg, "close")
        for u in ("music", "boards", "lego", "figs", "books", "objects"): col(pg, u, 500); ok(pg.locator("#cbody .c3").count() > 0 and pg.locator("#cbody .c3 .band").count() == 0, f"{NOMS[u]} : pas de bandeau, il n'y a pas de format"); 
        propre(pg, "bandeaux")

    if fais(4):
        print("4. L'or reste une liste fermée"); pg = go(base(), 2500); PERMIS = "#nav .plus,#nav .tab.on,.sheet .btn.gold,.hempty .btn.gold,.mk b,.avg,.rv,.hh svg,.vtabs [data-v=fav] svg,.top h1 svg,.hero.home h1 svg,.icw:has(.ic.on[data-act=favTog]),.progbar i,.ring,.band,.badge,.stars"
        Q = "s=>{const o='rgb(227, 180, 92)',out=[];for(const e of document.querySelectorAll('body *')){const r=e.getBoundingClientRect(),c=getComputedStyle(e);if(!r.width||r.bottom<0||r.top>innerHeight||c.visibility==='hidden')continue;const own=c.backgroundColor===o||c.borderTopColor===o&&c.borderTopWidth!=='0px'||(c.color===o&&(e.tagName==='svg'||[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())));if(own&&!e.closest(s))out.push((e.className.baseVal||e.className||e.tagName)+'')}return [...new Set(out)]}"; BL = "()=>[...document.querySelectorAll('.chip.on,.vtabs button.on,.seg button.on,.sw.on')].filter(e=>getComputedStyle(e).backgroundColor==='rgb(227, 180, 92)').length"; V = []
        def voit(n):
            x = pg.evaluate(Q, PERMIS); V.append((n, x)) if x else None; b = pg.evaluate(BL); V.append((n, "choix dorés")) if b else None
        voit("accueil")
        for u in U9: col(pg, u, 350); voit(u); tap(pg, "[data-act=openSort]", 350); voit(u + " trier"); syn(pg, "close"); 
        for u in U8: i = next(c["id"] for c in base()["copies"].values() if de(base()["elements"][c["elementId"]]) == u); do(pg, "openCopy", "", i, 350); voit(u + " fiche"); pg.locator("#sheet .dotsbtn").click(); pg.wait_for_timeout(250); voit(u + " modifier"); syn(pg, "close")
        for v in ("wish", "favs", "lists", "stats", "goals", "trophies", "profile", "settings", "search"): page(pg, v, 350); voit(v)
        ok(not V, f"aucun doré hors de la liste, choix et filtres toujours blancs {V[:4]}"); do(pg, "openCopy", "", next(iter(base()["copies"])), 350); a = pg.locator("#sheet .icw:has([data-act=favTog])"); av = pg.evaluate(RGB, a.element_handle()); tap(pg, "#sheet [data-act=favTog]"); ok((av == OR) != (pg.evaluate(RGB, a.element_handle()) == OR), "le cœur s'allume en or"); syn(pg, "close")
        from PIL import Image
        def part():   # part de l'écran dorée, images masquées
            im = Image.open(io.BytesIO(pg.screenshot())).convert("RGB").resize((195, 422)); return 100 * sum(1 for r, g, b in im.getdata() if abs(r - 227) < 14 and abs(g - 180) < 14 and abs(b - 92) < 18) / (195 * 422)
        pg.add_style_tag(content=".art,.mb img,.sp,.sheet-bg{visibility:hidden!important}"); P = {}
        syn(pg, "goHome"); P["accueil"] = part()
        for u in U9: col(pg, u, 300); P[u] = part()
        ok(max(P.values()) < 3, f"un accent : au plus {max(P.values()):.1f} % d'un écran de collection"); propre(pg, "or")

    if fais(5):
        print("5. « Modifier », dans les neuf collections")
        for w, h in ((390, 844), (375, 667), (320, 568), (768, 1024)):
            o = base(); pg = go(o, 2200, w, h); E = db(pg, "elements"); print(f"   {w} × {h}")
            for u in U9:
                if u == "cards": s, i, c = next((s, i, c) for s, i, c in cartes(o) if c.get("o") and not c.get("z")); do(pg, "cardOpen", i, s, 450)
                else: i = next(c["id"] for c in o["copies"].values() if de(E[c["elementId"]]) == u and not o["editions"][c["editionId"]].get("items")); do(pg, "openCopy", "", i, 450)
                m = pg.locator("#sheet .dotsbtn"); r, x, j, g = pg.evaluate("(()=>{const q=s=>{const e=document.querySelector(s);if(!e)return null;const b=e.getBoundingClientRect();return {x:b.x,y:b.y,width:b.width,height:b.height,top:b.top}};return [q('#sheet .dotsbtn'),q('#sheet .hubi'),q('#sheet .bigcase,#sheet .bigcard>.film,#sheet .obh1>.film,#sheet .obgal'),document.querySelectorAll('#sheet .obgal').length]})()")
                bon = m.count() == 1 and m.inner_text() == "Modifier" and r["height"] >= 44 and r["y"] >= 0 and r["x"] + r["width"] <= w and x["x"] + x["width"] < r["x"] and (g or j["top"] >= r["y"] + r["height"]); haut = pg.evaluate("(()=>{const e=document.querySelector('#sheet .pr');return e?Math.round(e.getBoundingClientRect().bottom-innerHeight):0})()")
                m.click(); pg.wait_for_timeout(350); k = pg.evaluate("(()=>{const s=document.querySelector('#sheet'),e=s.querySelector('.edz'),y=e.getBoundingClientRect(),ok=s.querySelector('.sheet-done .btn').getBoundingClientRect().top;const f=[...s.querySelectorAll('input,textarea,.chip,.seg button,.btn,.lrow,.copyrow button')].filter(x=>e.compareDocumentPosition(x)&4&&!x.closest('.sheet-done')).map(x=>x.getBoundingClientRect()).filter(b=>b.width&&b.top>=y.bottom-6&&b.bottom<=ok);return [y.top,f.length,document.activeElement===e,s.scrollWidth-s.clientWidth]})()")
                ok(bon and 0 <= k[0] < h * .3 and k[1] >= 3 and k[2] and k[3] <= 0, f"{NOMS[u]} : écrit, assez grand, seul ; un toucher et {k[1]} champs ou choix sont sous les yeux" + ("" if bon and 0 <= k[0] < h * .3 and k[1] >= 3 and k[2] and k[3] <= 0 else f" {bon} {k} {r} {x} {j}")); ok(pg.locator("#sheet .dotsbtn").count() == 0 and pg.locator("#sheet .sheet-done .btn").inner_text() == "OK", "   un seul OK"); t = pg.locator("#sheet .sheet-done .btn"); t.click(); pg.wait_for_timeout(350); ok(pg.evaluate("document.querySelector('#sheet').scrollTop") == 0 and pg.locator("#sheet .dotsbtn").inner_text() == "Modifier", "   OK : retour en haut de la fiche")
                if u not in ("figs", "lego"): ok(haut <= 0 or (w, h) == (320, 568), f"   favori et prêté visibles sans défiler ({-haut} points de marge)")
                syn(pg, "close")
            propre(pg, f"{w} × {h}")
        print("   Écrire vraiment"); o = base(); pg = go(o, 2000); i = next(c["id"] for c in o["copies"].values() if de(o["elements"][c["elementId"]]) == "films" and not o["editions"][c["editionId"]].get("items")); do(pg, "openCopy", "", i, 400); tap(pg, "#sheet .dotsbtn"); y = pg.evaluate("document.querySelector('#sheet').scrollTop"); pg.fill('#sheet [data-edf="label"]', "Édition d'essai"); pg.wait_for_timeout(900); ok(db(pg, "editions")[o["copies"][i]["editionId"]]["label"] == "Édition d'essai", "le champ s'enregistre"); tap(pg, '#sheet [data-act=setBox][data-v="steelbook"]', 500); ok(abs(pg.evaluate("document.querySelector('#sheet').scrollTop") - y) < 60, "toucher un choix ne fait pas sauter l'écran"); act(pg, "openCopy", w=400) if pg.locator("#sheet .sheet-done [data-act=openCopy]").count() else None; ok("Édition d'essai" in txt(pg) and "Steelbook" in txt(pg) and pg.locator("#sheet .c3.steel").count() == 1, "OK : le changement se voit tout de suite")
        tap(pg, "#sheet .dotsbtn"); tap(pg, "#sheet [data-act=pickCover]", 500); ok(pg.locator("#sheet .edz").count() == 0, "changer la jaquette : son écran à elle"); syn(pg, "close"); do(pg, "openCopy", "", i, 350); pg.locator("#sheet .dotsbtn").focus(); pg.keyboard.press("Enter"); pg.wait_for_timeout(300); ok(pg.locator("#sheet .edz").count() == 1, "au clavier aussi"); tap(pg, "#sheet .hubi"); ok(pg.locator("#sheet.on").count() == 0, "le chevron ferme toujours")
        print("   Pendant un ajout"); syn(pg, "tab", "search", 300); do(pg, "openAdd", w=400); do(pg, "manualAdd", w=300); do(pg, "openCopy", "", i, 400); b = "Continuer d'ajouter" in txt(pg)
        if b: tap(pg, "#sheet .dotsbtn"); ok(pg.locator("#sheet .dotsbtn").inner_text() == "OK" and "Continuer d'ajouter" in txt(pg), "« Continuer d'ajouter » reste, OK referme les champs"); tap(pg, "#sheet .dotsbtn"); ok(pg.locator("#sheet .edz").count() == 0 and "Continuer d'ajouter" in txt(pg), "   et l'ajout continue"); syn(pg, "close")
        else: ok(False, "fiche ouverte pendant un ajout")
        o = base(); c = next(c for c in o["copies"].values() if de(o["elements"][c["elementId"]]) == "music"); L = "Orchestre philharmonique interminable de la ville de Trifouillis-les-Oies et de tous ses amis réunis"; o["elements"][c["elementId"]].update(artists=[{"i": "", "n": L}], directors=[L]); pg = go(o, 1800); do(pg, "openCopy", "", c["id"], 450); ok(pg.evaluate("(()=>{const s=document.querySelector('#sheet');return s.scrollWidth-s.clientWidth})()") <= 0, "un nom d'artiste interminable ne fait plus déborder la fiche"); syn(pg, "close")
        k = envie(o, "films"); fiche(pg, k); pg.wait_for_timeout(300); ok(pg.locator("#sheet .dotsbtn").count() == 0, "une envie : pas de « Modifier », rien à modifier (comme en 2.0)"); propre(pg, "modifier")

    if fais(6):
        print("6. Rien de perdu : la 2.1 face à la 2.0.1"); subprocess.run(f"rm -rf {VIEUX}; mkdir -p {VIEUX} && git -C {ROOT} archive {AV} | tar x -C {VIEUX}", shell=True, check=True); PV = commun.PORT + 700; s2 = http.server.ThreadingHTTPServer(("127.0.0.1", PV), functools.partial(commun.H, directory=VIEUX)); threading.Thread(target=s2.serve_forever, daemon=True).start()
        ACT = "()=>[...document.querySelectorAll('#app [data-act],#sheet.on [data-act],#nav [data-act]')].map(e=>e.dataset.act+'|'+(e.dataset.v||'').replace(/^blob:.*/,'image')+'|'+(e.dataset.x||''))"
        def tour(port):
            commun.PORT, sauve = port, commun.PORT; o = base(); [o["elements"][i].update(createdAt=T) for i in o["elements"]]; reseau = set()
            pg = go(o, 3000, avant=lambda g: g.on("request", lambda r: reseau.add(urllib.parse.urlparse(r.url).netloc))); commun.PORT = sauve; ok(pg.evaluate("location.port") == str(port), f"version {'2.0.1' if port == PV else '2.1'} ouverte"); [pg.wait_for_timeout(1500) for _ in range(12) if (lambda a: pg.wait_for_timeout(1200) or a != json.dumps(db(pg)))(json.dumps(db(pg)))]; D0 = db(pg); R = {}; f = lambda n: R.__setitem__(n, set(pg.evaluate(ACT)))
            f("accueil")
            for u in U9:
                col(pg, u, 350); f(u); n = pg.locator("#app .vtabs button").count()
                for k in range(n): pg.locator("#app .vtabs button").nth(k).click(); pg.wait_for_timeout(300); f(f"{u} onglet {k}")
                pg.locator("#app .vtabs button").first.click(); pg.wait_for_timeout(200); tap(pg, "[data-act=openSort]", 300); f(u + " trier"); syn(pg, "close")
                if u != "cards":
                    for c in [c for c in o["copies"].values() if de(o["elements"][c["elementId"]]) == u][:4]: do(pg, "openCopy", "", c["id"], 300); f(f"{u} fiche {c['id']}"); pg.locator("#sheet .dotsbtn").click(); pg.wait_for_timeout(250); f(f"{u} modifier {c['id']}"); syn(pg, "close")
                else:
                    for s, i, c in cartes(o)[:6]: do(pg, "cardOpen", i, s, 300); f(f"carte {i}"); pg.locator("#sheet .dotsbtn").click(); pg.wait_for_timeout(250); f(f"carte modifier {i}"); syn(pg, "close")
            for v in ("wish", "favs", "lists", "stats", "goals", "trophies", "profile", "settings", "lent"): page(pg, v, 300); f(v)
            for i in [i for i in o["elements"] if i not in possede(o)][:5]: do(pg, "openEl", "", i, 250); f("titre " + i); syn(pg, "close")
            syn(pg, "tab", "search", 300); f("chercher"); do(pg, "openAdd", w=600); f("ajouter"); propre(pg, "tour complet"); return R, D0, db(pg), reseau, pg.evaluate("Object.keys(localStorage).sort()")
        A, B = tour(PV), tour(commun.PORT); s2.shutdown(); ok(A[0].keys() == B[0].keys() and len(A[0]) > 110, f"{len(A[0])} écrans comparés")
        neuf = {"openCopy||", "editCopy||", "cardMore||"}; perdu = {k: A[0][k] - B[0][k] - neuf for k in A[0] if A[0][k] - B[0][k] - neuf}; plus = {k: B[0][k] - A[0][k] - neuf for k in A[0] if B[0][k] - A[0][k] - neuf}; ok(not perdu, f"aucun bouton, filtre, tri ou choix perdu {list(perdu.items())[:2]}"); ok(not plus, f"aucune fonction ajoutée {list(plus.items())[:2]}")
        ok(sum(len(x) for x in A[0].values()) > 1500, f"   {sum(len(x) for x in A[0].values())} commandes passées en revue")
        def net(d):
            """Les mêmes données, sans les numéros tirés au sort ni les heures : chaque fiche est nommée par ce qu'elle est."""
            nom = {i: f"<{de(e)}|{e.get('title')}|{e.get('year')}|{e.get('vol')}>" for i, e in d["elements"].items()}; nom.update({i: f"<s|{s.get('name')}>" for i, s in d["series"].items()}); nom.update({i: "image de " + i.rsplit("_", 1)[0] for i in d["covers"]}); r = lambda v: nom.get(v, v) if isinstance(v, str) else [r(x) for x in v] if isinstance(v, list) else {nom.get(k, k): r(x) for k, x in v.items() if k not in ("at", "updatedAt", "createdAt", "troAt", "lastBackup", "order")} if isinstance(v, dict) else v
            return {c: sorted(json.dumps([r(i), r(x)], sort_keys=True, ensure_ascii=False) for i, x in d[c].items()) for c in ("series", "elements", "editions", "copies", "covers", "meta")}
        for k, m in ((1, "à l'ouverture : exactement les mêmes données qu'en 2.0.1"), (2, "après le tour complet : exactement les mêmes données, aucun champ nouveau")):
            x, y = net(A[k]), net(B[k]); dif = [(c, z[:300]) for c in x for z in set(x[c]) ^ set(y[c])]; print("   ", len(dif), dif[:4]) if dif else None; ok(not dif, m)
        ok(len(A[2]["backups"]) == len(B[2]["backups"]), "aucune copie de sécurité créée ou effacée en plus"); ok(B[3] - A[3] <= {f"127.0.0.1:{commun.PORT}"}, f"aucun nouveau service contacté"); ok(A[4] == B[4], "rien de neuf sur le téléphone")

    if fais(7):
        print("7. Mes copies de sécurité"); L = {f"b{k}": {"id": f"b{k}", "at": T - k * J1, "label": n, "count": 10, "parts": 1} for k, n in enumerate(["Avant Précieux 2.0", "Avant Précieux 1.29", "Avant Précieux 1.28", "Automatique", "Automatique", "Automatique", "Automatique"])}
        o = base(); o["backups"] = cp(L); pg = go(o, 4500); ok(db(pg, "backups").keys() == L.keys() and any(b.get("label") == "Avant Précieux 1.29" for b in db(pg, "backups").values()), "« Avant Précieux 1.29 » est toujours là après l'ouverture de la 2.1"); ok(not [k for k in db(pg, "meta")["settings"] if k.startswith("v21")], "aucun réglage de version ajouté")
        g = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True).stdout.split(); ch = set(g("diff", "--name-only", AV)) | set(g("ls-files", "--others", "--exclude-standard")); ok(ch <= {"index.html", "sw.js"} | {x for x in ch if x.startswith("tests/")}, f"seuls l'appli, son numéro et les tests changent : ni relais, ni règles, ni robots {sorted(x for x in ch if not x.startswith('tests/'))}")
        d = subprocess.run(["git", "-C", ROOT, "diff", "-U0", AV, "--", "index.html"], capture_output=True, text=True).stdout; ch = [l for l in d.split("\n") if l[:1] in "+-" and l[:3] not in ("+++", "---")]; ok(not [l for l in ch if re.search(r"RELAIS\b|shares|collection\(|firestore|localStorage|saveSettings\(|\bput\(|write\(", l) and not re.search(r"aria-label|dotsbtn", l)], f"{len(ch)} lignes changées, aucune ne touche au relais, au partage ou à l'enregistrement")
print(f"TOUT EST BON : {commun.n_ok} vérifications")
