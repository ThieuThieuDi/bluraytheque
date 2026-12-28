"""Précieux 2.1.1 — rien n'est ouvert en arrivant dans une collection, le doigt parcourt les tranches, le vide referme ; « Moi » retiré ; le cœur, seul signe des favoris.
Le doigt est simulé (événements tactiles de Chromium) : ce n'est pas un iPhone. Parties lançables une par une avec N=3."""
import sys, os, subprocess, functools; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.setdefault("PORT", "8870")
from hub_commun import *
import commun, chemins
chemins.sans(); syn = chemins.syn
N_ = os.environ.get("N"); fais = lambda n: not N_ or N_ == str(n)
AV = "5cc104f6"; NOMS = {"films": "Films et séries", "games": "Jeux vidéo", "music": "Musique", "boards": "Jeux de société", "lego": "LEGO", "figs": "Figurines", "books": "Livres", "objects": "Objets"}
def col(pg, u, w=450): syn(pg, "goHome"); tap(pg, f'.hrow [data-v="{u}"]', w)
TOUT = {u: True for u in NOMS}
def doigt(br, o, w=390, h=844):
    """Une session tactile : pg.T(type, x, y) pose, bouge ou lève le doigt."""
    vrai = br.new_context
    class B:   # commun.session ouvre un contexte : ici, un écran tactile
        def new_context(self, **k): return vrai(**{**k, "has_touch": True, "is_mobile": True})
        def __getattr__(self, n): return getattr(br, n)
    pg = ouvre_nav(B(), o, 2500, l=w, h=h); c = pg.context.new_cdp_session(pg)
    pg.T = lambda t, x=None, y=None: c.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": [] if x is None else [{"x": x, "y": y}]})
    return pg
sorties = lambda pg: pg.evaluate("[...document.querySelectorAll('#app .sp.out')].map(b=>b.dataset.sp)")
feuille = lambda pg: pg.locator("#sheet.on").count()
def milieu(pg, n, s="#cbody .sp"): return pg.evaluate("([s,n])=>{const r=document.querySelectorAll(s)[n].getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}", [s, n])
def glisse(pg, a, b, n=20, d=14, vus=None, leve=True):
    pg.T("touchStart", *a)
    for k in range(1, n + 1):
        pg.T("touchMove", a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n); pg.wait_for_timeout(d)
        if vus is not None: s = sorties(pg); (s and (not vus or vus[-1] != s[0])) and vus.append(s[0]); ok(len(s) <= 1, "deux jaquettes sorties à la fois") if len(s) > 1 else None
    if leve: pg.T("touchEnd"); pg.wait_for_timeout(450)
haut = lambda pg: pg.evaluate("document.querySelector('#app').style.minHeight='2600px'")
def vide(pg):
    """Un endroit de la page où il n'y a rien à toucher."""
    return pg.evaluate("(()=>{for(let y=innerHeight-110;y>200;y-=12)for(const x of [200,300,372]){const e=document.elementFromPoint(x,y);if(e&&!e.closest('.sp,button,[data-act],nav,#sheet'))return [x,y]}})()")
with sync_playwright() as p:
    br = p.chromium.launch(); go = functools.partial(ouvre_nav, br)

    if fais(1):
        print("1. Rien d'ouvert en arrivant"); pg = doigt(br, base(tr=TOUT))
        for u in NOMS: col(pg, u); ok(pg.locator("#cbody .sp").count() > 0 and not sorties(pg) and not feuille(pg), f"{NOMS[u]} : des tranches, aucune sortie")
        col(pg, "films"); pg.touchscreen.tap(*milieu(pg, 2)); pg.wait_for_timeout(350); ok(len(sorties(pg)) == 1, "une jaquette sortie"); col(pg, "games"); col(pg, "films"); ok(not sorties(pg), "je pars, je reviens : tout est rangé")
        pg.touchscreen.tap(*milieu(pg, 2)); pg.wait_for_timeout(350); tap(pg, '.vtabs [data-v="fav"]'); tap(pg, '.vtabs [data-v="shelf"]'); ok(not sorties(pg), "un autre onglet, et retour : rangé aussi")
        tap(pg, '.vtabs [data-v="collection"]', 500); ok(pg.locator("#cbody .sgs .sp").count() > 0 and not sorties(pg), "dans les longues sagas non plus"); propre(pg, "arrivée")

    if fais(2):
        print("2. Le doigt parcourt l'étagère"); o = base(tr=TOUT)
        for i in range(14): k = next(k for k, c in o["copies"].items() if de(o["elements"][c["elementId"]]) == "films"); c = o["copies"][k]; e = o["elements"][c["elementId"]]; o["elements"][f"x{i}"] = {**e, "id": f"x{i}", "title": f"Film {i}", "sagaId": None, "seriesId": None}; o["copies"][f"cx{i}"] = {**c, "id": f"cx{i}", "elementId": f"x{i}"}
        pg = doigt(br, o); col(pg, "films"); haut(pg); n = pg.locator("#cbody .sp").count(); a = milieu(pg, 0); vus = []; glisse(pg, a, (375, a[1]), 90, 12, vus)
        ok(len(vus) >= 10, f"de gauche à droite : {len(vus)} jaquettes l'une après l'autre sur {n}"); ok(sorties(pg) == vus[-1:] and not feuille(pg), "le doigt se lève : la dernière reste, aucune fiche"); ok(pg.evaluate("scrollY") == 0, "la page n'a pas bougé")
        vus = []; b = milieu(pg, 0, "#cbody .sp.out"); glisse(pg, b, (18, b[1]), 90, 12, vus); ok(len(vus) >= 8, f"repartir de la jaquette sortie, vers la gauche : {len(vus)} jaquettes"); ok(len(sorties(pg)) == 1, "la dernière reste")
        pg.touchscreen.tap(*vide(pg)); pg.wait_for_timeout(300); ok(not sorties(pg), "toucher le vide : elle rentre"); a = milieu(pg, 1); vus = []; glisse(pg, a, (a[0] + 200, a[1] + 60), 40, 30, vus); ok(len(vus) >= 5 and pg.evaluate("scrollY") == 0, f"lentement et de travers : {len(vus)} jaquettes, la page ne part pas")
        pg.touchscreen.tap(*vide(pg)); pg.wait_for_timeout(300); a = milieu(pg, 4); glisse(pg, a, (a[0] + 5, a[1] + 3), 4); ok(len(sorties(pg)) <= 1 and not feuille(pg), "un tremblement de 5 points n'ouvre pas de fiche"); pg.touchscreen.tap(*vide(pg)); pg.wait_for_timeout(300)
        print("   Un long arrêt, l'appli reçoit des nouvelles"); a = milieu(pg, 1); glisse(pg, a, (a[0] + 60, a[1]), 12, leve=False); x = sorties(pg); [(pg.wait_for_timeout(700), pg.T("touchMove", a[0] + 60 + k % 2, a[1])) for k in range(6)]; pg.evaluate("dispatchEvent(new Event('resize'))"); vus = []
        for k in range(30): pg.T("touchMove", a[0] + 60 + k * 6, a[1]); pg.wait_for_timeout(14); s = sorties(pg); vus += s if s and s != vus[-1:] else []
        pg.T("touchEnd"); pg.wait_for_timeout(400); ok(x and len(vus) >= 4, f"après 4 secondes sans lever le doigt, le glissement continue ({len(vus)} jaquettes)"); propre(pg, "glissement")

    if fais(3):
        print("3. Faire défiler la page n'ouvre rien"); pg = doigt(br, base(tr=TOUT))
        for u in NOMS:
            col(pg, u); haut(pg); a = milieu(pg, min(2, pg.locator("#cbody .sp").count() - 1)); glisse(pg, a, (a[0] + 4, a[1] - 170), 12); ok(not sorties(pg) and pg.evaluate("scrollY") > 90, f"{NOMS[u]} : la page descend, rien ne sort"); pg.evaluate("scrollTo(0,0)"); pg.wait_for_timeout(150)
        col(pg, "films"); haut(pg); pg.touchscreen.tap(*milieu(pg, 3)); pg.wait_for_timeout(350); x = sorties(pg); a = vide(pg); glisse(pg, a, (a[0], a[1] - 150), 12); ok(sorties(pg) == x and len(x) == 1, "une jaquette sortie le reste pendant que je fais défiler"); a = milieu(pg, 5); pg.evaluate("scrollTo(0,0)"); pg.wait_for_timeout(200)
        a = milieu(pg, 1); glisse(pg, a, (a[0] + 40, a[1] - 150), 14); ok(sorties(pg) == x, "un défilement un peu penché ne change rien"); propre(pg, "défilement")

    if fais(4):
        print("4. Toucher"); o = base(tr=TOUT); pg = doigt(br, o)
        for u in NOMS:
            col(pg, u); i = pg.locator("#cbody .sp").nth(0).get_attribute("data-sp"); pg.touchscreen.tap(*milieu(pg, 0)); pg.wait_for_timeout(350); ok(sorties(pg) == [i] and not feuille(pg), f"{NOMS[u]} : un toucher, la jaquette sort"); pg.touchscreen.tap(*milieu(pg, 0, "#cbody .sp.out")); pg.wait_for_timeout(450); ok(feuille(pg) == 1, "   un second, la fiche s'ouvre")
            syn(pg, "close"); pg.wait_for_timeout(300); ok(sorties(pg) == [i], "   fiche fermée : je retrouve l'objet où je l'ai laissé"); pg.touchscreen.tap(*vide(pg)); pg.wait_for_timeout(300); ok(not sorties(pg), "   le vide la range")
        col(pg, "films"); pg.touchscreen.tap(*milieu(pg, 1)); pg.wait_for_timeout(300); pg.touchscreen.tap(*milieu(pg, 6)); pg.wait_for_timeout(300); ok(len(sorties(pg)) == 1 and not feuille(pg), "une autre tranche : elle prend la place")
        for s, m in (("#app h1", "le titre"), ("#app header", "le haut de la page")): col(pg, "films"); pg.touchscreen.tap(*milieu(pg, 6)); pg.wait_for_timeout(300); b = pg.locator(s).first.bounding_box(); pg.touchscreen.tap(b["x"] + b["width"] - 4, b["y"] + b["height"] - 2); pg.wait_for_timeout(300); ok(not sorties(pg), f"toucher {m} : elle rentre"); syn(pg, "close")
        col(pg, "films"); pg.touchscreen.tap(*milieu(pg, 2)); pg.wait_for_timeout(300); tap(pg, "[data-act=openSort]"); ok(feuille(pg) == 1 and not sorties(pg), "un bouton ailleurs : elle rentre, et le bouton marche du premier coup"); syn(pg, "close")
        a = milieu(pg, 4); i = pg.locator("#cbody .sp").nth(4).get_attribute("data-sp"); pg.T("touchStart", *a); pg.wait_for_timeout(560); pg.T("touchEnd"); pg.wait_for_timeout(350); ok(pg.locator("#sheet.on .quick").count() == 1 and sorties(pg) == [i], "appui long : le petit panneau, et on voit de quel objet il parle"); syn(pg, "close"); pg.wait_for_timeout(250); ok(sorties(pg) == [i], "panneau fermé : elle reste")
        pg.touchscreen.tap(*vide(pg)); pg.wait_for_timeout(250); a = milieu(pg, 3); pg.touchscreen.tap(*a); pg.touchscreen.tap(*a); pg.wait_for_timeout(500); ok(len(sorties(pg)) == 1, "double toucher rapide : rien de bloqué"); syn(pg, "close"); propre(pg, "toucher")

    if fais(5):
        print("5. Sagas, clavier, souris, lecture d'écran"); pg = doigt(br, base(tr=TOUT)); col(pg, "films"); tap(pg, '.vtabs [data-v="collection"]', 500); S = "#cbody .sgs .sp"; a = milieu(pg, 0, S); vus = []; glisse(pg, a, (370, a[1]), 60, 12, vus); ok(len(vus) >= 5, f"une longue saga : {len(vus)} jaquettes, manquants compris"); pg.touchscreen.tap(*vide(pg)); pg.wait_for_timeout(300); ok(not sorties(pg), "le vide referme"); propre(pg, "saga")
        o = base(tr=TOUT); pg = go(o, 2200); col(pg, "films"); L = pg.locator("#cbody .sp"); ok(L.first.get_attribute("aria-expanded") == "false" and L.first.get_attribute("role") == "button" and L.first.get_attribute("aria-label"), "lue comme un bouton, avec son titre, fermée"); L.nth(2).focus(); pg.keyboard.press("Enter"); ok(L.nth(2).get_attribute("aria-expanded") == "true" and not feuille(pg), "Entrée : sortie, et c'est dit"); pg.keyboard.press("Enter"); pg.wait_for_timeout(400); ok(feuille(pg) == 1, "Entrée encore : la fiche, sans jamais glisser"); syn(pg, "close"); pg.wait_for_timeout(250)
        b = [pg.locator("#cbody .sp").nth(k).bounding_box() for k in (0, 1)]; pg.mouse.click(200, 700); pg.wait_for_timeout(250); ok(not sorties(pg), "à la souris : le vide referme"); pg.mouse.move(b[0]["x"] + 5, b[0]["y"] + 60); pg.mouse.down(); vus = set()
        for k in range(50): pg.mouse.move(b[0]["x"] + 5 + k * 6, b[0]["y"] + 60); vus.update(sorties(pg))
        pg.mouse.up(); pg.wait_for_timeout(300); ok(len(vus) >= 4 and not feuille(pg), f"et glisser marche aussi ({len(vus)})"); pg.locator("#cbody .sp.out").click(); pg.wait_for_timeout(400); ok(feuille(pg) == 1, "le clic suivant n'est pas perdu"); syn(pg, "close"); propre(pg, "souris")

    if fais(6):
        print("6. « Moi » et le cœur"); o = base(meta={"profile": {"id": "profile", "name": "Mathieu", "avatar": ""}}); pg = go(o, 2200); b = pg.locator("#tab-profile"); ok(b.inner_text().strip() == "M" and b.get_attribute("aria-label") == "Moi", "ma photo ou mon initiale seule ; le lecteur d'écran dit toujours « Moi »"); r = b.bounding_box(); ok(r["width"] == r["height"] == 44, "ronde, 44 points"); tap(pg, "#tab-profile"); ok(pg.locator("#app .mhead").count() == 1, "elle ouvre toujours mon profil")
        H = "e=>e.querySelector('svg path').getAttribute('d')"; syn(pg, "goHome"); k = pg.evaluate(H, pg.locator(".hh").element_handle()) if pg.locator(".hh svg").count() else None; D = set()
        for u in list(NOMS) + ["cards"]: col(pg, u, 300); t = pg.locator('.vtabs [data-v="fav"]'); D.add(pg.evaluate(H, t.element_handle())); ok(t.inner_text().strip() == "Favoris" and pg.evaluate("e=>e.scrollWidth<=e.clientWidth", t.element_handle()), f"{u} : le cœur sur l'onglet Favoris"); tap(pg, '.vtabs [data-v="fav"]', 250); ok("préféré" not in txt(pg, "#app").lower(), "   le mot « favori », pas « préféré »")
        page(pg, "favs"); D.add(pg.evaluate(H, pg.locator("#app .top h1").element_handle())); ok(txt(pg, "#app .top h1").strip() == "Favoris", "la page Favoris porte le cœur"); c = next(c for c in o["copies"].values()); do(pg, "openCopy", "", c["id"], 400); D.add(pg.evaluate(H, pg.locator("#sheet [data-act=favTog]").element_handle())); syn(pg, "close"); ok(len(D | ({k} if k else set())) == 1, "partout exactement le même dessin"); propre(pg, "cœur")

    if fais(7):
        print("7. Rien d'autre n'a bougé"); g = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True).stdout; ch = set(g("diff", "--name-only", AV).split()) | set(g("ls-files", "--others", "--exclude-standard").split()); ok({x for x in ch if not x.startswith("tests/")} <= {"index.html", "sw.js"} | F23, "seuls l'appli, son numéro et les tests changent")
        d = [l for l in g("diff", "-U0", AV, "--", "index.html").split("\n") if l[:1] in "+-" and l[:3] not in ("+++", "---") and not l.startswith("+const saveHome = ") and not L23(l)]; ok(not [l for l in d if re.search(r"RELAIS\b|shares|collection\(|firestore|localStorage|saveSettings\(|saveProfile\(|\bput\(|write\(", l)], f"{len(d)} lignes changées, aucune ne touche au relais, au partage ou à l'enregistrement")
        o = base(tr=TOUT); pg = go(o, 3500); [pg.wait_for_timeout(1500) for _ in range(14) if (lambda a: pg.wait_for_timeout(1500) or a != json.dumps(db(pg)))(json.dumps(db(pg)))]; col(pg, "films"); pg.wait_for_timeout(2500); D0 = db(pg); col(pg, "films"); [(pg.locator("#cbody .sp").nth(k).click(), pg.wait_for_timeout(120)) for k in range(3)]; pg.mouse.click(200, 700); pg.wait_for_timeout(1500); D1 = db(pg); ok(all(D0[c] == D1[c] for c in ("elements", "copies", "editions", "series")), "parcourir les tranches n'écrit rien dans ma collection"); propre(pg, "données")
print(f"TOUT EST BON : {commun.n_ok} vérifications")
