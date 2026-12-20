"""Précieux 1.18 — recherche tolérante (sigles écrits comme on veut, fautes), série ou toutes les versions, objets scellés, personnages.
Catalogue d'essai : extrait du vrai catalogue (catalogue18.zip)."""
import sys, os, zipfile; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cartes_commun as cc
from cartes_commun import *
import commun
Z = zipfile.ZipFile(ROOT + "/tests/catalogue18.zip"); NAMES = set(Z.namelist()); LOCK = threading.Lock()
def cata(route):
    if cc.DOWN["on"]: return route.abort()
    k = re.sub(r"^.*?(catalogue|[0-9a-f]{40})/", "", route.request.url).split("?")[0]
    with LOCK: body = Z.read(k) if k in NAMES else None
    route.fulfill(status=200, content_type="application/json", body=body, headers=CORS) if body is not None else route.fulfill(status=404, body="", headers=CORS)
cc.cata = cata
NOW = 1797000000000
def base():
    db = cp(BASE); s = lambda i, n, c, cards, o: {"id": "k_onepiece_" + i, "universe": "cards", "sub": "", "items": [], "order": o, "name": n, "game": "onepiece", "gname": "One Piece", "set": i, "code": i, "date": "", "total": c, "cards": cards, "at": NOW}
    # Données telles que la v1.17 les a enregistrées
    db["series"]["k_onepiece_PRB-01"] = s("PRB-01", "One Piece Card The Best", 379, {"don586482": {"n": "DON!!", "t": "DON!! Card (Magellan) (Gold)", "i": "", "o": NOW, "v": "Holo", "m": "cadeau"}}, 50)
    db["series"]["k_onepiece_OP-10"] = s("OP-10", "Sang Royal", 151, {"OP10-003": {"n": "OP10-003", "t": "Sugar", "i": "OP10-003", "o": NOW}, "OP10-003_p1": {"n": "OP10-003", "t": "Sugar ✦", "i": "OP10-003_p1", "o": NOW, "r": 4.5}, "OP10-022": {"n": "OP10-022", "t": "Trafalgar Law", "i": "OP10-022", "o": NOW}}, 51); return db
with sync_playwright() as p:
    br = p.chromium.launch(); page = ouvrir(br, base()); w = page.wait_for_timeout; T = lambda s="#app": page.inner_text(s); tap = lambda s: page.locator(s).first.click()
    DB = lambda c="series": page.evaluate(f"JSON.parse(JSON.stringify(window.__FAKEDB.{c}||{{}}))"); K = lambda i: DB()["k_onepiece_" + i]
    shut = lambda: (page.evaluate("document.querySelector('#backdrop').click()"), w(400))
    print("Données de la v1.17"); page.evaluate("0"); tap('[data-act="uniSheet"]'); w(400); page.locator("#sheet .uni button", has_text="Cartes").first.click(); w(2200)
    c = K("PRB-01")["cards"]["don586482"]; ok(c["o"] == NOW and c["m"] == "cadeau" and c["v"] == "Holo", "carte, note écrite et ancienne version gardées"); ok(K("OP-10")["cards"]["OP10-003_p1"]["r"] == 4.5 and len(K("OP-10")["cards"]) == 3, "notes gardées, rien perdu")
    ok(any("1.18" in str(b.get("why", b.get("label", b))) for b in DB("backups").values()), "copie de sécurité « Avant Précieux 1.18 »"); ok(K("OP-10")["base"] == 119 and K("OP-10")["total"] == 152 and K("PRB-01")["base"] == 111, "totaux : 119 cartes dans Sang Royal, 152 avec toutes les versions ; 111 dans The Best")
    ok("2 / 119 · +1" in T() and "0 / 111 · +1" in T(), "classeurs : 2 / 119, et +1 version en plus")
    print("Recherche"); tap('[data-act="openAdd"]'); w(300); tap('[data-act="addOnly"][data-v="cards"]'); w(300)
    def q(t):
        page.fill("#q", t); w(550)
        for _ in range(60):
            if "Recherche…" not in T("#results"): break
            w(60)
        w(80); return [x.replace("\n", " | ") for x in page.locator("#results .res").all_inner_texts()]
    for t in ("op10", "op 10", "op-10", "OP-10", "op_10", "Op  10"): r = q(t); ok(r and r[0].startswith("Sang Royal") and "Série" in r[0], f"« {t} » : la série Sang Royal en premier")
    for t in ("op10 003", "op 10 003", "op10-003", "OP10 3", "op10003", "op-10-003"): r = q(t); ok(r and r[0].startswith("Sugar") and "OP10-003" in r[0], f"« {t} » : Sugar OP10-003")
    ok("Shanks" in q("op9 1")[0], "« op9 1 » (zéros oubliés) : Shanks"); ok("Sugar" in q("sugar op 10")[0] and "Leader" in q("op10 sugar")[0], "nom et sigle, dans les deux sens, avec la rareté")
    for t, x in (("sang royal", "Sang Royal"), ("royal blood", "Sang Royal"), ("mgellan", "Magellan"), ("majellan gold", "Magellan"), ("shancks", "Shanks"), ("drakofeu", "Dracaufeu"), ("dracofeu 4", "Dracaufeu"), ("4/102", "Dracaufeu"), ("4 / 102", "Dracaufeu")): r = q(t); ok(r and any(x in y for y in r[:3]), f"« {t} » : {x} {r[:2]}")
    ok("Résultats pour" in (q("mgellan") and T("#results")), "la correction est annoncée"); r = q("magelan op10"); ok(r and "Magellan" in r[0], "bon nom, mauvaise série : trouvé quand même"); ok("Jeu" in q("one piece")[0], "nom d'un jeu : le jeu"); ok(not q("zzqqxxww"), "rien : pas de fausse carte")
    print("Scellés"); r = q("booster op10"); ok(r[0].startswith("Booster · Sang Royal") and "étui" not in r[0] and "étui" in r[1], "« booster op10 » : le booster, puis celui sous étui"); ok(q("display sang royal")[0].startswith("Display · Sang Royal"), "« display sang royal »"); ok("ETB · 151" in q("etb 151")[0], "« etb 151 »"); ok(len(q("booster eb-02")) and "Anime 25th" in q("booster eb-02")[0], "« booster eb-02 »")
    q("booster op10"); tap('#results [data-act="cFind"][data-v="have"]'); w(400); q("display op 10"); tap('#results [data-act="cFind"][data-v="have"]'); w(400); z = [c for c in K("OP-10")["cards"].values() if c.get("z")]; ok(len(z) == 2 and {c["z"] for c in z} == {1, 2}, "un toucher : booster et display ajoutés"); ok("✓" in T("#results"), "cochés dans la liste")
    tap('#results .setr, #results [data-act="cFind"][data-v="open"]'); w(400); ok("Display · Sang Royal" in T("#sheet") and "Je l'ai ouvert" in T("#sheet") and page.locator("#sheet .stars").count() == 0, "fiche d'un scellé"); SHOTS and page.screenshot(path=f"{SHOTS}/b1.png"); shut()
    ok("2 / 119 · +1" in T(), "un scellé ne compte pas comme une carte"); tap('[data-act="view"][data-v="sealed"]'); w(400); ok("Booster" in T("#cbody") and "Display" in T("#cbody"), "vue Scellés"); SHOTS and page.screenshot(path=f"{SHOTS}/b2.png")
    page.locator("#cbody .ccell", has_text="Booster").locator(".card").click(); w(400); tap('[data-act="sealOpen"]'); w(700); ok("Sang Royal" in T(".hero") and "coché" not in T(".hero"), "« Je l'ai ouvert » : la série s'ouvre"); ok(len([c for c in K("OP-10")["cards"].values() if c.get("z")]) == 1, "le booster ouvert quitte les scellés")
    print("Une série"); ok("2 / 119" in T("#dhead") and "3 / 152" in T("#dhead"), "deux compteurs : la série, toutes les versions"); n1 = page.locator("#dbody .card").count(); tap('[data-act="deckGoal"][data-v="all"]'); w(400); n2 = page.locator("#dbody .card").count(); ok(n1 == 120 and n2 == 152, f"la série : 119 cases (et ma version en plus) ; toutes les versions : 152 ({n1}, {n2})"); ok(K("OP-10")["goal"] == "all", "objectif retenu"); tap('[data-act="deckGoal"][data-v="base"]'); w(300)
    tap('[data-act="deckFil"][data-v="miss"]'); w(300); ok(page.locator("#dbody .card").count() == 117, "manquantes : 117, selon l'objectif"); tap('[data-act="deckFil"][data-v="all"]'); w(200)
    tap('[data-act="deckSearch"]'); w(300)
    for t in ("op10 3", "op-10-003", "003", "sugar", "suggar"): page.fill("#dq", t); w(150); ok("Sugar" in T("#dbody") and page.locator("#dbody .card").count() <= 4, f"dans la série, « {t} »")
    tap('[data-act="deckSearch"]'); w(300); tap('[data-act="deckMore"]'); w(400); page.locator('#sheet [data-act="deckRar"]', has_text="Leader").click(); w(300); shut(); ok("Leader · tout voir" in T() and page.locator("#dbody .card").count() < 12, "filtre par rareté"); tap('.linkish[data-act="deckRar"]'); w(200)
    tap('[data-act="deckMore"]'); w(400); tap('[data-act="deckPage"][data-v="9"]'); w(300); shut(); ok(page.locator(".pageh").count() == 14 and page.locator("#dbody .cgrid").first.locator(".card").count() == 9, "pages de classeur de 9 cases"); SHOTS and page.screenshot(path=f"{SHOTS}/b3.png"); tap('[data-act="deckMore"]'); w(400); tap('[data-act="deckPage"][data-v="0"]'); w(200)
    tap('[data-act="deckNums"]'); w(500); page.fill("#numsT", "5, OP10-007 10-12, 999"); tap('[data-act="numsOk"]'); w(400); k = K("OP-10")["cards"]; ok(all(f"OP10-{n:03}" in k for n in (5, 7, 10, 11, 12)) and "OP10-008" not in k and len([c for c in k.values() if not c.get("z")]) == 8, "« 5, OP10-007 10-12, 999 » : les 5 bonnes cartes")
    tap('#dbody [data-act="cardTap"][data-id="OP10-003"]'); w(400); ok("Leader" in T("#sheet") and "Toutes les cartes « Sugar »" in T("#sheet"), "fiche : rareté et personnage"); tap('[data-act="cardMore"]'); w(300); tap('[data-act="cardGrade"][data-v="PSA"]'); w(200); page.locator('#sheet [data-act="cardGrade"][data-x="9.5"]').click(); w(200); ok(K("OP-10")["cards"]["OP10-003"]["g"] == "PSA 9.5", "carte gradée")
    print("Personnage"); tap('[data-act="cardChar"]'); w(900); ok("Sugar" in T(".hero") and "2 / " in T("#dhead"), "toutes les cartes Sugar, toutes séries"); n = page.locator("#dbody .card").count(); ok(n >= 3, f"{n} cartes trouvées"); page.locator("#dbody .card.missing").first.click(); w(400); ok(T("#dhead").startswith("3 / "), "un toucher : ajoutée dans sa vraie série"); tap('[data-act="deckBack"]'); w(400); tap('[data-act="view"][data-v="chars"]'); w(400); ok("Sugar" in T("#cbody") and "Magellan" in T("#cbody"), "vue Personnages"); tap('#cbody [data-act="charOpen"]'); w(900); ok("Sugar" in T(".hero"), "du personnage à ses cartes"); tap('[data-act="deckBack"]'); w(300)
    print("Versions (Pokémon)"); tap('[data-act="openAdd"]'); w(300); q("151 bulbizarre"); r = q("mew 1"); ok("Bulbizarre" in r[0], "« mew 1 » : sigle officiel de la série 151 : " + r[0]); tap('#results [data-act="cFind"][data-v="open"]'); w(500); ok("mes versions" in T("#sheet").lower() and "Reverse" in T("#sheet"), "versions connues affichées sans « ⋯ » " + T('#sheet')[:300]); tap('[data-act="cardVer"][data-v="N"]'); w(200); tap('[data-act="cardVer"][data-v="R"]'); w(200); P = DB()["k_pokemon_sv03.5"]; ok(P["cards"]["001"]["f"] == "NR" and P["cards"]["001"]["o"], "normale et reverse, toutes les deux à moi"); ok(P["base"] == 207 and P["vtot"] == 362, "151 : 207 cartes, 362 avec les reverse"); SHOTS and page.screenshot(path=f"{SHOTS}/b4.png")
    tap('[data-act="cardDeck"]'); w(800); tap('[data-act="deckGoal"][data-v="all"]'); w(300); ok("2 / 362" in T("#dhead") and page.locator("#dbody .vs i.on").count() == 2, "toutes les versions : 2 / 362, pastilles N et R"); page.locator('#dbody [data-id="002"]').click(); w(300); ok(page.locator('#dbody [data-id="002"] .vs i.on').count() == 1, "un toucher = version normale"); SHOTS and page.screenshot(path=f"{SHOTS}/b5.png")
    tap('[data-act="deckFil"][data-v="seal"]'); w(300); ok("ETB" in T("#dbody"), "scellés de la série 151"); tap('[data-act="sealNew"]'); w(400); tap('[data-act="sealType"][data-v="4"]'); w(200); page.fill("#sealN", "Coffret maison"); tap('[data-act="sealOk"]'); w(400); ok("Coffret maison" in T("#dbody"), "objet scellé hors catalogue")
    print("Reste"); tap('[data-act="deckBack"]'); w(300); tap('[data-act="toggleSearch"]'); w(300)
    for t, x in (("op 10", "Sang Royal"), ("magelan", "Magellan"), ("booster", "Aucun"), ("coffret", "Coffret")): page.fill("#cq", t); w(300); ok(x in T("#cbody") if x != "Aucun" else "Tu ne l'as pas" in T("#cbody"), f"dans ma collection, « {t} »")
    DOWN["on"] = True; page.reload(); page.wait_for_selector("#app .hero"); w(1200); ok("Sang Royal" in T() or "Précieux" in T(), "hors réseau : l'appli s'ouvre"); DOWN["on"] = False
    ok(page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), "rien ne déborde"); ok(not page.errs, "aucune erreur " + str(page.errs[:3])); br.close()
print("OK", commun.n_ok, "vérifications")
