"""Précieux 1.16 — cartes à collectionner : jeux, séries, classeurs, recherche, série libre, fiche, souhaits, sauvegarde, hors réseau."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import *
import commun
CATJ = ROOT + "/tests/catalogue/"; DOWN = {"on": False}
def cata(route):
    if DOWN["on"]: return route.abort()
    f = CATJ + route.request.url.split("catalogue/")[1].split("?")[0]
    route.fulfill(status=200, content_type="application/json", body=open(f).read(), headers=CORS) if os.path.exists(f) else route.fulfill(status=404, body="", headers=CORS)
def ouvrir(br, db, **k):
    page = session(br, db, **k)
    for h in ("https://cdn.jsdelivr.net/**", "https://raw.githubusercontent.com/**"): page.route(h, cata)
    for h in ("assets.tcgdex.net", "cards.scryfall.io", "api.lorcana.ravensburger.com"): page.route(f"https://{h}/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG, headers=CORS))
    page.wait_for_timeout(2500); return page
with sync_playwright() as p:
    br = p.chromium.launch(); page = ouvrir(br, cp(BASE)); w = page.wait_for_timeout; J = page.evaluate
    db = lambda: J("JSON.parse(JSON.stringify(window.__FAKEDB))"); tx = lambda s: page.inner_text(s); tap = lambda s: page.locator(s).first.click()
    shot = lambda n: SHOTS and page.screenshot(path=f"{SHOTS}/{n}.png")
    avant = db(); K = lambda: {i: s for i, s in db()["series"].items() if s.get("universe") == "cards"}
    tap('[data-act="openAdd"]'); w(300); tap('[data-act="cards"]'); w(500); t = tx("#sheet"); shot("1_jeux")
    ok("Pokémon" in t and "Magic" in t and "VF" in t and "Série libre" in t, "liste des jeux, avec VF et série libre")
    page.fill("#cgq", "yugi"); w(200); ok("Yu-Gi-Oh!" in tx("#cgl") and "Pokémon" not in tx("#cgl"), "un jeu se cherche par son nom, même mal écrit")
    page.fill("#cgq", ""); w(200); tap('[data-act="cGame"][data-v="pokemon"]'); w(500); ok("Set de Base" in tx("#csl"), "séries du jeu, en français"); shot("2_series")
    page.fill("#csq", "dracaufeu"); w(700); ok("Cartes" in tx("#csl") and "Dracaufeu" in tx("#csl"), "recherche d'une carte par son nom")
    page.fill("#csq", "4/102"); w(700); ok(tx("#csl .res .t b").startswith("Dracaufeu"), "« 4/102 » trouve Dracaufeu du Set de Base"); shot("3_recherche")
    tap('#csl [data-act="cRes"][data-v="have"]'); w(400); k = K(); ok(len(k) == 1 and k["k_pokemon_base1"]["cards"]["4"]["o"] > 0 and k["k_pokemon_base1"]["total"] == 102, "＋ ajoute la carte et crée son classeur")
    page.fill("#csq", "pikachu 58"); w(700); ok("Pikachu" in tx("#csl .res .t b"), "nom et numéro ensemble"); tap('#csl [data-act="cRes"][data-v="wish"]'); w(300); ok(K()["k_pokemon_base1"]["cards"]["58"]["w"] == 1, "cœur : souhait")
    page.fill("#csq", "zzzz"); w(600); ok("Rien trouvé" in tx("#csl"), "recherche sans résultat")
    page.fill("#csq", "set de base"); w(600); tap('[data-act="cSet"]'); w(700)
    ok(page.locator("#dbody .card").count() == 102 and "1 / 102" in tx("#dhead").replace("\n", ""), "classeur : 102 cartes, 1 possédée"); shot("4_classeur")
    tap('#dbody .card[data-id="1"]'); w(200); ok("2 / 102" in tx("#dhead") and K()["k_pokemon_base1"]["cards"]["1"]["o"], "un toucher = je l'ai"); ok(not page.locator("#sheet.on").count(), "sans ouvrir de fiche")
    J("window.__n=document.querySelector('#dbody .card')"); tap('#dbody .card[data-id="2"]'); w(700); ok(J("window.__n.isConnected"), "l'écran n'est pas reconstruit à chaque toucher")
    tap('#dbody .card[data-id="4"]'); w(400); ok("Dracaufeu" in tx("#sheet"), "retoucher ouvre la fiche, sans enlever la carte"); shot("5_fiche")
    J("()=>{const s=document.querySelector('#sheet .stars'),r=s.getBoundingClientRect();const o={bubbles:true,clientX:r.left+r.width*.89,clientY:r.top+5,pointerId:1,button:0};s.dispatchEvent(new PointerEvent('pointerdown',o));document.dispatchEvent(new PointerEvent('pointerup',o));}"); w(300)
    ok(K()["k_pokemon_base1"]["cards"]["4"]["r"] == 4.5, "note au demi-point")
    tap('[data-act="cardMore"]'); w(200); tap('[data-act="cardSet"][data-x="Holo"]'); w(200); tap('[data-act="cardSet"][data-x="Bonne"]'); w(200); page.fill("#cardMemo", "Cadeau"); w(1500); c = K()["k_pokemon_base1"]["cards"]["4"]
    ok(c["v"] == "Holo" and c["e"] == "Bonne" and c.get("m") == "Cadeau" and c["r"] == 4.5 and c["o"], "version, état et mot gardés"); shot("6_details")
    page.set_input_files("#cardFile", files=[{"name": "a.png", "mimeType": "image/png", "buffer": PNG}]); w(900); c = K()["k_pokemon_base1"]["cards"]["4"]; ok(c["p"] in db()["covers"], "ma photo est enregistrée")
    tap('[data-act="cardNoPhoto"]'); w(400); ok(c["p"] not in db()["covers"] and "p" not in K()["k_pokemon_base1"]["cards"]["4"], "photo enlevée proprement")
    J("document.querySelector('#backdrop').click()"); w(400); tap('[data-act="deckFil"][data-v="miss"]'); w(400); ok(page.locator("#dbody .card").count() == 99, "filtre Manquantes")
    tap('[data-act="deckFil"][data-v="all"]'); w(200); tap('[data-act="deckSearch"]'); w(200); page.fill("#dq", "tortank"); w(300); ok(page.locator("#dbody .card").count() == 1, "recherche dans le classeur"); tap('[data-act="deckSearch"]'); w(200)
    tap('[data-act="deckBack"]'); w(500); t = tx("#app"); ok("CARTES" in t.upper() and "Set de Base" in t and "3 / 102" in t, "retour : mes classeurs"); shot("7_mes_classeurs")
    # série libre
    tap('[data-act="openAdd"]'); w(200); tap('[data-act="cards"]'); w(300); tap('[data-act="freeNew"]'); w(200); page.fill("#fG", "Dragon Ball"); page.fill("#fN", "Le Grand Combat"); page.fill("#fA", "485"); page.fill("#fB", "534"); tap('[data-act="freeOk"]'); w(500)
    ok(page.locator("#dbody .card").count() == 50 and "485" in tx("#dbody"), "série libre : 50 numéros, de 485 à 534"); [tap(f'#dbody .card[data-id="n{i}"]') for i in (485, 486)]; w(400); shot("8_libre")
    f = [s for s in K().values() if s.get("free")][0]; ok(len(f["cards"]) == 2, "numéros cochés")
    tap('[data-act="deckMore"]'); w(200); tap('[data-act="freeEdit"]'); w(200); page.fill("#fA", "486"); tap('[data-act="freeOk"]'); w(200); ok(K()[f["id"]]["from"] == 485, "impossible de perdre une carte en réduisant les numéros")
    page.fill("#fA", "480"); tap('[data-act="freeOk"]'); w(400); ok(K()[f["id"]]["from"] == 480 and len(K()[f["id"]]["cards"]) == 2, "série agrandie, cartes gardées"); tap('[data-act="deckBack"]'); w(300)
    # recherche, souhaits, profil
    tap('[data-act="toggleSearch"]'); w(200); page.fill("#cq", "dracau"); w(300); ok("Dracaufeu" in tx("#cbody"), "recherche dans mes cartes"); page.fill("#cq", "mewtwo rare"); w(300); ok("Tu ne l'as pas" in tx("#cbody"), "carte que je n'ai pas"); page.fill("#cq", ""); tap('[data-act="toggleSearch"]'); w(200)
    tap('[data-act="view"][data-v="cards"]'); w(300); ok(page.locator("#cbody .card").count() == 5, "vue Cartes : les 5 miennes, pas les souhaits"); tap('[data-act="view"][data-v="shelf"]'); w(200)
    tap('#tab-wish'); w(400); ok("Pikachu" in tx("#app"), "souhaits : la carte y est"); shot("9_souhaits")
    tap('[data-act="tab"][data-v="profile"]'); w(500); ok("5 cartes" in tx("#app"), "profil : mes cartes comptées"); shot("10_profil")
    # rien d'autre n'a bougé
    d = db(); ok(all(d[c].get(i) is not None for c in ("elements", "editions", "copies") for i in avant[c]) and all(i in d["series"] for i in avant["series"]), "films, jeux et livres intacts")
    # export, import, copie
    exp = J("()=>{const d=window.__FAKEDB;return JSON.stringify({app:'precieux',version:'t',series:d.series,elements:d.elements,editions:d.editions,copies:d.copies,covers:d.covers||{}})}"); br2 = ouvrir(br, {"series": {}, "elements": {}, "editions": {}, "copies": {}})
    br2.set_input_files("#importFile", files=[{"name": "e.json", "mimeType": "application/json", "buffer": exp.encode()}]); br2.wait_for_timeout(3500); s2 = br2.evaluate("JSON.parse(JSON.stringify(window.__FAKEDB.series))"); ok(s2["k_pokemon_base1"]["cards"] == K()["k_pokemon_base1"]["cards"] and s2[f["id"]] == K()[f["id"]], "export puis import : cartes identiques"); ok(not br2.errs, "import sans erreur"); br2.context.close()
    # seulement des cartes
    only = {"series": K(), "elements": {}, "editions": {}, "copies": {}}; only["meta"] = {"settings": {"id": "settings", "uni": "cards"}}
    b3 = ouvrir(br, only); b3.evaluate("()=>1"); ok("Set de Base" in b3.inner_text("#app"), "collection faite seulement de cartes")
    # hors réseau
    DOWN["on"] = True; b3.locator('[data-act="deckOpen"][data-id="k_pokemon_base1"]').click(); b3.wait_for_timeout(700); ok(b3.locator("#dbody .card").count() == 4 and "Sans réseau" in b3.inner_text("#dbody"), "hors réseau : mes cartes restent visibles"); DOWN["on"] = False
    b3.locator('[data-act="deckBack"]').click(); b3.wait_for_timeout(300); b3.locator('[data-act="deckOpen"][data-id="k_pokemon_base1"]').click(); b3.wait_for_timeout(800); ok(b3.locator("#dbody .card").count() == 102, "réseau revenu : série entière")
    b3.locator('[data-act="deckMore"]').click(); b3.wait_for_timeout(200); b3.locator('[data-act="deckAll"]').click(); b3.wait_for_timeout(500); ok("102 / 102" in b3.inner_text("#dhead"), "j'ai toute la série"); c = b3.evaluate("window.__FAKEDB.series.k_pokemon_base1.cards"); ok(c["4"]["r"] == 4.5 and "w" not in c["58"], "notes gardées, souhait obtenu retiré")
    b3.locator('[data-act="deckMore"]').click(); b3.wait_for_timeout(200); b3.locator('[data-act="deckDel"]').click(); b3.wait_for_timeout(900); ok(not b3.evaluate("!!window.__FAKEDB.series.k_pokemon_base1") and b3.evaluate("Object.keys(window.__FAKEDB.backups||{}).length") > 0, "retirer une série : confirmée, avec copie de sécurité"); ok(not b3.errs, "aucune erreur"); b3.context.close()
    # changement de n° de version du catalogue, écriture
    ok(not page.evaluate("window.__FAKE_REJECTS||0"), "aucune écriture refusée"); ok(page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), "rien ne déborde"); ok(not page.errs, "aucune erreur : " + str(page.errs[:2])); br.close()
print("OK", commun.n_ok, "vérifications")
