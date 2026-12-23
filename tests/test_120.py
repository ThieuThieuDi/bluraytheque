"""Précieux 1.20 — objets scellés par leur code-barres : booster et mini-boîte de Mathieu (vrais codes, vraies réponses de l'agent eBay).
Catalogue : copie complète de la branche « catalogue » (CATREPO, par défaut /home/claude/catrepo) ; sans elle, le test est sauté."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import *
import commun
CAT = os.environ.get("CATREPO", "/home/claude/catrepo")
if not os.path.exists(CAT + "/index.json"): print("catalogue absent : test sauté"); sys.exit(0)
def cata(route):
    k = re.sub(r"^.*?(catalogue|[0-9a-f]{40})/", "", route.request.url).split("?")[0]; f = os.path.join(CAT, k)
    route.fulfill(status=200, content_type="application/json", body=open(f, "rb").read(), headers=CORS) if os.path.isfile(f) else route.fulfill(status=404, body="", headers=CORS)
BOOSTER, TIN, FILM = "0196214137134", "0196214139275", "3388337129463"
commun.LOOK.update({
    BOOSTER: {"found": True, "query": "Pokémon ME03 Équilibre Parfait", "format": "", "box": "standard", "publisher": "", "year": 2026, "src": "ebay", "ean": BOOSTER, "cached": True},
    TIN: {"found": True, "query": "Mini Pokébox Pokémon Illumis", "format": "", "box": "standard", "publisher": "The Pokémon Company", "year": None, "src": "ebay", "ean": TIN, "titles": ["Mini-Pokébox Pokémon - Illumis - Méganium & Mistigrix - Version française", "Mini-Pokébox Pokémon - Illumis - Roitiflam & Sepiatop - Version française", "POKÉMON - 5 x Mini Tin Illumis – Boites métal 2 Boosters TCG - FR NEUF SCELLÉS", "Mini tin Pokémon Illumis (mega) scellé français + 1 carte mystère offerte"]},
    "045496420055": {"found": True, "query": "Pokémon Écarlate Nintendo Switch", "format": "", "kind": None, "titles": ["Pokémon Écarlate Switch FR"]},
    FILM: {"found": True, "kind": "film", "query": "Astérix Obélix Mission Cléopâtre", "format": "4k", "box": "standard", "publisher": "Pathé", "titles": ["Astérix et Obélix Mission Cléopâtre 4K"]}})
with sync_playwright() as p:
    br = p.chromium.launch(); page = session(br, cp(BASE), avant=lambda pg: [pg.route(h, cata) for h in ("https://cdn.jsdelivr.net/**", "https://raw.githubusercontent.com/**")] + [pg.route("https://tcgplayer-cdn.tcgplayer.com/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG, headers=CORS))])
    w = page.wait_for_timeout; T = lambda s="#app": page.inner_text(s); tap = lambda s: page.locator(s).first.click(); w(2000)
    seals = lambda: {(sid, cid): c.get("q", 1) for sid, s in page.evaluate("JSON.parse(JSON.stringify(window.__FAKEDB.series))").items() if s.get("universe") == "cards" for cid, c in s["cards"].items() if c.get("z") and c.get("o")}
    zc = lambda: (page.evaluate("JSON.parse(JSON.stringify(window.__FAKEDB.meta||{}))").get("settings") or {}).get("zc", {})
    def code(e):
        page.fill("#scanCode", e); tap('[data-act="scanCodeOk"]')
    def attend(f, s=20):
        for _ in range(s * 5):
            if f(): return True
            w(200)
        return False
    print("Booster Équilibre Parfait, code inconnu")
    tap('[data-act="openAdd"]'); w(300); tap('[data-act="scanAdd"]'); w(600); code(BOOSTER)
    ok(attend(lambda: "C'est lequel ?" in T("#sheet")), "l'agent reconnaît un objet de cartes : « C'est lequel ? »"); first = page.locator('#sheet .res').first.inner_text()
    ok(first.startswith("Booster") and "Équilibre Parfait" in first or "ME03" in first, f"le booster de la bonne série en premier ({first!r})")
    ok("Ce n'est pas un objet de cartes" in T("#sheet") and "Chercher moi-même" in T("#sheet"), "sorties : chercher moi-même, ou ce n'est pas un objet de cartes")
    tap('#sheet [data-act="zPick"]'); ok(attend(lambda: "scellé ajouté" in T("#sheet")), "choisi : retour au scanner, « 1 scellé ajouté »"); s1 = seals()
    ok(len(s1) == 1 and list(s1.values()) == [1] and "me03" in list(s1)[0][0], f"le booster est dans la série Équilibre Parfait ({s1})"); ok(zc().get(BOOSTER, "").startswith("pokemon|me03|"), "le code est retenu")
    ok(page.locator("#scanVideo").count() == 1, "toujours dans le scanner")
    print("Le même code une deuxième fois"); code(BOOSTER); ok(attend(lambda: "2 en tout" in T("#sheet")), "ajouté tout seul : « 2 en tout »"); ok(list(seals().values()) == [2], "une seule pile de 2"); ok(page.locator("#cscan .cscan", has_text="Équilibre Parfait").count() == 1 and "×2" in T("#cscan") and "Booster simple" in T("#cscan") and "Booster Pack" not in T("#cscan"), "une seule ligne « ×2 », libellé en français")
    page.locator('#cscan .cscan').first.locator('[data-act="vBad"]').click(); w(500); ok(list(seals().values()) == [1], "Annuler : la pile revient à 1")
    print("Mini-boîte Illumis (absente du catalogue)"); code(TIN); ok(attend(lambda: "Pas trouvé" in T("#sheet")), "mini-boîte : « Pas trouvé dans le catalogue »")
    ok("Ajouter « Mini Pokébox Pokémon Illumis »" in T("#sheet"), "on peut l'ajouter telle quelle"); tap('#sheet [data-act="zLoose"]'); ok(attend(lambda: "2 scellés ajoutés" in T("#sheet") and "Mini Pokébox Pokémon Illumis" in page.locator("#cscan .cscan b").first.inner_text()), "ajoutée, retour au scanner")
    L = {k: v for k, v in seals().items() if k[0] == "k_pokemon__scelles"}; ok(L == {("k_pokemon__scelles", "zc" + TIN): 1}, f"rangée dans « Autres scellés » de Pokémon ({L})")
    sr = page.evaluate("JSON.parse(JSON.stringify(window.__FAKEDB.series.k_pokemon__scelles))"); c = sr["cards"]["zc" + TIN]; ok(sr.get("loose") and sr["name"] == "Autres scellés" and c["z"] == 5 and c["t"] == "Mini Pokébox Pokémon Illumis", "type « Boîte métal », nom trouvé par l'agent")
    ok(isinstance(zc().get(TIN), dict), "le code est retenu"); ok(page.locator("#cscan .cth.zph").count() >= 1, "vignette de secours « Boîte métal » (pas de case vide)"); code(TIN); ok(attend(lambda: "2 en tout" in T("#cscan")), "rescannée : « 2 en tout »")
    page.evaluate("document.querySelector('#backdrop').click()"); w(400); tap('[data-act="uniSheet"]'); w(400); page.locator("#sheet .uni button", has_text="Cartes").first.click(); w(1500)
    ok("Autres scellés" in T() and "Équilibre Parfait" in T(), "classeurs : Équilibre Parfait et Autres scellés"); ok("scellé" in page.locator(".saga-head").first.inner_text(), "en-tête Pokémon : cartes et scellés"); page.locator('[data-act="deckOpen"]', has_text="Autres scellés").first.click(); w(1200)
    ok("Mini Pokébox" in T() or "Boîte métal" in T(), "la série « Autres scellés » s'ouvre et montre la mini-boîte"); ok("Pas de connexion" not in T() and "introuvable" not in T().lower(), "aucune erreur de catalogue")
    print("Ranger la mini-boîte dans une série")
    page.locator('#dbody [data-act="cardTap"]').first.click(); w(600); ok("Ranger dans une série" in T("#sheet") and "Mini Pokébox Pokémon Illumis" in T("#sheet"), "fiche de la mini-boîte : son nom, « Ranger dans une série »")
    tap('#sheet [data-act="cardMore"]'); w(300); ok(TIN in T("#sheet") and page.locator('#sheet [data-act="zForget"]').count() == 1, "« ⋯ » : le code-barres retenu, avec « Oublier »")
    tap('#sheet [data-act="zMove"]'); w(300); page.fill("#zmq", "me03"); ok(attend(lambda: page.locator('#zmr [data-act="zMoveTo"]').count() > 0, 10), "recherche de la série « me03 »")
    tap('#zmr .t'); ok(attend(lambda: ("k_pokemon_me03", "zc" + TIN) in seals()), "rangée dans Équilibre Parfait"); ok(seals().get(("k_pokemon_me03", "zc" + TIN)) == 2 and not any(k[0] == "k_pokemon__scelles" for k in seals()), "pile de 2 gardée, plus rien dans « Autres scellés »")
    ok(zc()[TIN].get("set") == "me03", "le code mène maintenant à Équilibre Parfait")
    page.evaluate("document.querySelector('#backdrop').click()"); w(300); tap('[data-act="openAdd"]'); w(300); tap('[data-act="scanAdd"]'); w(600); code(TIN); ok(attend(lambda: seals().get(("k_pokemon_me03", "zc" + TIN)) == 3), "rescannée : 3 dans Équilibre Parfait")
    print("Mauvais choix au premier scan"); code(BOOSTER); ok(attend(lambda: "Pas le bon ?" in T("#cscan")), "« Pas le bon ? » sur la ligne d'un code"); bk = ("k_pokemon_me03", "z672398"); n0 = seals().get(bk, 0)
    page.locator("#cscan .cscan", has_text="Booster Équilibre Parfait").locator('[data-act="zWrong"]').click(); ok(attend(lambda: "C'est lequel ?" in T("#sheet")), "la question revient"); ok(seals().get(bk, 0) == n0 - 1 and BOOSTER not in zc(), "l'ajout est retiré et le code oublié")
    page.locator('#sheet .res').nth(1).locator('.t').click(); ok(attend(lambda: "Sous étui" in T("#cscan")), "autre choix : « Sous étui »"); ok(zc().get(BOOSTER, "").endswith("z672412"), "le nouveau choix est retenu")
    print("Ouvrir un booster"); page.evaluate("document.querySelector('#backdrop').click()"); w(400); [tap('[data-act="deckBack"]') for _ in range(2) if page.locator('[data-act="deckBack"]').count()]; w(500); page.locator('[data-act="deckOpen"]', has_text="Équilibre Parfait").first.click(); w(1500)
    tap('[data-act="deckFil"][data-v="seal"]'); w(500); page.locator(f'#dbody [data-act="cardTap"][data-id="z672398"]').click(); w(500); tap('#sheet [data-act="sealOpen"]'); w(1200)
    ok("ouvert" in T() and page.locator('[data-act="openDone"]').count() == 1, "bandeau « Booster … ouvert » avec Terminé et Annuler"); ok(bk not in seals(), "le booster quitte les scellés")
    page.locator('#dbody .card.missing[data-act="cardTap"]').first.click(); w(500); ok("1 carte cochée" in T(), "une carte touchée : « 1 carte cochée »")
    tap('[data-act="openDone"]'); w(600); ok("1 paquet ouvert" in T(), "Terminé : « 1 paquet ouvert » dans la série"); op = page.evaluate("JSON.parse(JSON.stringify(window.__FAKEDB.series.k_pokemon_me03.opened||[]))"); ok(len(op) == 1 and op[0]["n"] == 1, f"historique : 1 ouverture, 1 carte ({op})")
    sk = ("k_pokemon_me03", "z672412"); tap('[data-act="deckFil"][data-v="seal"]'); w(500); page.locator('#dbody [data-act="cardTap"][data-id="z672412"]').click(); w(500); tap('#sheet [data-act="sealOpen"]'); w(1200); ok(sk not in seals(), "un autre ouvert")
    tap('[data-act="openUndo"]'); w(600); ok(seals().get(sk) == 1 and len(page.evaluate("JSON.parse(JSON.stringify(window.__FAKEDB.series.k_pokemon_me03.opened||[]))")) == 1, "Annuler : il revient, l'historique ne bouge pas")
    tap('[data-act="deckBack"]'); w(400); tap('[data-act="uniSheet"]'); w(400); page.locator("#sheet .uni button", has_text="Films").first.click(); w(800)
    print("Un film n'est pas pris pour un scellé"); tap('[data-act="openAdd"]'); w(300); tap('[data-act="scanAdd"]'); w(600); code(FILM)
    ok(attend(lambda: "C'est lequel ?" not in T("#sheet") and "Je cherche" not in T("#sheet"), 10) and "C'est lequel ?" not in T("#sheet"), "film : le parcours habituel")
    page.evaluate("document.querySelector('#backdrop').click()"); w(400); tap('[data-act="openAdd"]'); w(300); tap('[data-act="scanAdd"]'); w(600); code("045496420055")
    ok(attend(lambda: "Je cherche" not in T("#sheet"), 10) and "C'est lequel ?" not in T("#sheet"), "jeu vidéo Pokémon : pas pris pour un scellé")
    ok(not page.errs, "aucune erreur " + str(page.errs[:3])); br.close()
print("OK", commun.n_ok, "vérifications")
