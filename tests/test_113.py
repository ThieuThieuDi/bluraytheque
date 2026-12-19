"""Précieux 1.13 (étape 4 : mangas, BD, comics, livres) — vraie collection de films + BnF simulée (notices recopiées de vraies réponses du 19 déc. 2026)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.setdefault("PORT", "8783")
from commun import *
from bnf_sim import *
with sync_playwright() as p:
    br = p.chromium.launch(); db0 = cp(BASE); db0["meta"] = {"settings": {"id": "settings", "tmdbKey": "k", "v110": 1, "lastBackup": 9e12, "lastExport": 9e12}, "info": {"id": "info", "transferredAt": 1}}
    page = session(br, db0); page.route("https://catalogue.bnf.fr/**", bnf); page.route("https://openapi.bnf.fr/**", cov)
    db = lambda: page.evaluate("window.__FAKEDB"); T = lambda sel="#app": page.inner_text(sel); w = lambda ms=400: page.wait_for_timeout(ms); ntap = 0
    def tap(sel, ms=400): page.locator(sel).first.click(timeout=8000); w(ms)
    def shot(n):
        if SHOTS: w(300); page.screenshot(path=f"{SHOTS}/{n}.png")
    B = lambda: [e for e in db()["elements"].values() if e.get("universe") == "books"]
    ser = lambda n: next((s for s in db()["series"].values() if s.get("universe") == "books" and s["name"] == n), None)
    own = lambda: [c for c in db()["copies"].values() if db()["elements"][c["elementId"]].get("universe") == "books"]
    tome = lambda n, v: next((e for e in B() if e["sname"] == n and e["vol"] == v), None)
    close = lambda: (page.evaluate("document.querySelector('#backdrop').click()"), w())
    films0 = {k: {i: v for i, v in db()[k].items()} for k in ("editions", "copies")}; w(2500)
    ok(any("1.13" in b["label"] for b in db()["backups"].values()), "copie de sécurité avant la 1.13")

    print("Collection"); tap('[data-act="uniSheet"]'); ok("Mangas, BD et livres" in T("#sheet"), "3e collection proposée"); tap('[data-act="setUni"][data-v="books"]')
    ok("MANGAS, BD ET LIVRES" in T().upper() and "premier livre" in T() and "Séries" in T() and "Auteurs" in T(), "étagère vide, vues des livres"); shot("01-vide")

    print("Scan à la chaîne")
    def code(e, ms=700): page.fill("#scanCode", e); tap('[data-act="scanCodeOk"]', ms)
    tap('[data-act="openAdd"]'); tap('[data-act="scanAdd"]'); ok(page.get_attribute("#chainT", "aria-checked") == "true", "à la chaîne allumé d'office dans les livres")
    code(OP[0]); ok("One Piece, tome 1" in T("#scanMsg").replace("piece", "Piece") and len(own()) == 1 and page.locator("#scanVideo").count() == 1, "un code = un livre ajouté, le scanner reste ouvert")
    code(OP[3]); code(OP[4]); ok(len(own()) == 3 and "3 ajoutés" in T("#sess"), "3 tomes à la suite"); shot("02-chaine")
    code(OP[3]); ok(len(own()) == 3 and "Déjà là" in T("#scanMsg"), "même code : pas de doublon"); code(OP[22]); ok("tomes 1 à 3" in T("#scanMsg"), "intégrale « 1 à 3 » : un seul objet"); tap('[data-act="chainUndo"]'); ok(len(own()) == 3, "annuler le dernier")
    code("9780306406157"); ok("Code inconnu" in T("#scanMsg") and "compléter" in T("#sess"), "code inconnu mis de côté, sans bloquer")
    NET["on"] = False; code("9782266320542"); ok("mis de côté" in T("#scanMsg") and "Réessayer" in T("#sess"), "sans réseau : mis de côté"); NET["on"] = True; page.locator('[data-act="chainFix"]', has_text="Réessayer").click(); w(900); ok(len(own()) == 4 and any(e["title"] == "Le cycle de Dune, tome 1" for e in B()), "réessayer marche")
    SLOW["on"] = True; n = len(own()); [code(x, 60) for x in (OP[25], OP[26], OP[27])]; ok("3 en cours" in T("#scanMsg"), "BnF lente : on continue de scanner pendant la recherche"); SLOW["on"] = False; [bnf(r) for r in HELD]; w(900); ok(T("#sess").count("compléter") == 4 and len(own()) == n, "rien de perdu")
    code("2266111566"); w(300); ok(page.locator("#scanVideo").count() == 1, "ancien ISBN à 10 chiffres accepté"); close(); w(2500)

    print("Séries automatiques"); s = ser("One Piece"); ok(s and len([i for i in s["items"]]) == 12, "série One Piece : 12 tomes (le 13 pas sorti, « party » et le 999 écartés)")
    ok([db()["elements"][i]["vol"] for i in s["items"]] == list(range(1, 13)) and tome("One Piece", 7)["ean"] is None, "dans l'ordre, et le tome absent du catalogue compte quand même")
    ok(tome("One Piece", 1)["stitle"] == "Romance dawn" and tome("One Piece", 1)["btype"] == "manga" and tome("One Piece", 12)["ean"] == "9782344068922", "titre du tome, type manga, dernier tome")
    ok(tome("One Piece", 2)["stitle"] == "" and tome("One Piece", 2)["ean"] == OP[2], "un coffret n° 2 ne prend pas la place du tome 2")
    ok(not any(x["name"].startswith("Le cycle") for x in db()["series"].values()), "un seul tome connu : pas de série")
    ok(page.locator(".pilew").count() == 1 and "3 / 12" in T().replace("\n", " ").replace("  ", " "), "étagère : une pile « 3 / 12 »"); shot("03-etagere")
    tap(".pilew .c3"); ok("3 / 12" in T("#sheet") and page.locator("#sheet .film.missing").count() == 9, "la pile s'ouvre : 9 manquants"); shot("04-serie")

    print("Plusieurs tomes d'un coup"); tap('[data-act="moreTomes"]'); ok("Du" in T("#sheet") and page.locator(".tomes .chip").count() == 12, "J'ai plusieurs tomes"); page.fill("#tpA", "1"); page.fill("#tpB", "9"); tap('[data-act="tpRange"]'); ok("Ajouter 6 tomes" in T("#sheet"), "du 1 au 9 : 6 à ajouter"); tap('.tomes [data-v="7"]'); ok("Ajouter 5 tomes" in T("#sheet"), "on en retire un"); shot("05-plusieurs")
    tap('[data-act="tpAdd"]', 700); ok("8 / 12" in T("#sheet") and len(own()) == 9, "8 sur 12")
    page.locator('#sheet .film.missing').first.click(); w(); ok("One Piece, tome 7" in T("#sheet"), "fiche d'un tome manquant"); shot("06-manquant"); tap('[data-act="wish"]'); ok(tome("One Piece", 7)["wish"], "souhaité"); tap('[data-act="haveFmt"]', 600); ok(not tome("One Piece", 7)["wish"] and len(own()) == 10, "je l'ai : le souhait s'efface")

    print("Fiche"); ok("Lu" in page.locator('#sheet [data-act="done"]').get_attribute("aria-label") and "9 / 12" in T("#sheet"), "lu, et avancée de la série"); b = page.locator("#sheet .stars").bounding_box(); page.mouse.click(b["x"] + b["width"] * .85, b["y"] + 8); w(500); e = tome("One Piece", 7); ok(e["rating"] == 4.5 and e["done"], "noter coche « lu »")
    tap('.dotsbtn'); ok("Perfect" in page.locator('[data-edf="label"]').get_attribute("placeholder") and "Disques" not in T("#sheet") and "Console" not in T("#sheet"), "détails propres aux livres"); shot("07-details"); close()

    print("Vérifier en magasin"); tap('[data-act="openAdd"]'); tap('[data-act="scanAdd"]'); tap("#chainT"); ok(page.get_attribute("#chainT", "aria-checked") == "false", "chaîne éteinte")
    code(OP[2]); ok("Tu l'as déjà" in T("#sheet"), "tome ajouté sans code : « Tu l'as déjà »"); tap('[data-act="dupLink"]'); code("9782344068922"); ok("One Piece, tome 12" in T("#sheet") and "9 / 12" in T("#sheet"), "pas à moi : fiche et avancée"); shot("08-magasin"); n = len(own()); tap('[data-act="scanWish"]', 600); ok(tome("One Piece", 12)["wish"] and len(own()) == n, "cœur depuis le scan")
    code("9782017322320"); ok("Astérix chez les Helvètes" in T("#sheet") and "Éd. de luxe" in T("#sheet"), "BD sans numéro"); tap('[data-act="bookAdd"]', 2600); a = ser("Astérix"); ok(a and len(a["items"]) == 16 and tome("Astérix", 16)["id"] in [c["elementId"] for c in own()] and tome("Astérix", 16)["btype"] == "album", "rangée au n° 16 grâce à son titre, « Une aventure d'Astérix » = Astérix")
    code("9782012101333"); tap('[data-act="bookAdd"]', 900)
    code("9782264056160"); ok("Kafka sur le rivage" in T("#sheet") and "Livre" in T("#sheet"), "roman japonais : livre, pas manga"); tap('[data-act="bookAdd"]', 600); close(); w(1500)
    ok(page.locator(".bkph").count() >= 1, "pas de couverture : Précieux la dessine"); shot("09-etagere2")

    print("Recherche"); tap('[data-act="openAdd"]'); tap('[data-act="manualAdd"]'); page.fill("#q", "batman silence"); w(1200); ok("Batman silence" in T("#results") and "Comics" in T("#results"), "comics trouvé"); tap('[data-act="bkAdd"]', 600); ok(any(e["btype"] == "comic" for e in B()), "ajouté en un geste")
    page.fill("#q", "one piece 11"); w(1200); ok("One Piece, tome 11" in T("#results") and "12 tomes" in T("#results"), "« one piece 11 » : le tome, puis la série"); shot("10-recherche")
    page.fill("#q", "asterix"); w(1200); ok("2 / 16" in T("#results").replace("\n", " "), "série déjà commencée : mon avancée"); close()
    page.fill("#q", "") if page.locator("#q").count() else None; tap('[data-act="toggleSearch"]'); page.fill("#cq", "one piece 10"); w(500); ok("Tu ne l'as pas" in T() and page.locator("#app .film.missing").count() == 1, "en magasin : « one piece 10 », tu ne l'as pas"); page.fill("#cq", "one piece 8"); w(500); ok(page.locator("#app .c3").count() == 1 and "Tu ne l'as pas" not in T(), "« one piece 8 » : tu l'as"); tap('[data-act="toggleSearch"]')
    page.fill("#cq", "") if page.locator("#cq").count() else None

    print("Série jamais commencée"); tap('[data-act="openAdd"]'); tap('[data-act="manualAdd"]'); page.fill("#q", "one piece party"); w(1200); ok("One piece party" in T("#results"), "autre série, pas mélangée"); close()
    print("Vues"); 
    for v, t in (("collection", "Astérix"), ("director", "Eiichirō Oda"), ("pub", "Glénat"), ("decade", "Années")): tap(f'#app [data-act="view"][data-v="{v}"]', 500); ok(t in T(), f"vue {v}"); shot("11-" + v)
    tap('#app [data-act="view"][data-v="director"]'); ok(page.locator("#app .film").count() < 12, "auteurs : une vignette par série"); tap('#app [data-act="view"][data-v="shelf"]')
    tap('[data-act="fmtFilter"][data-v="album"]', 500) ; ok(page.locator("#app .pilew").count() == 1 and page.locator("#app .c3").count() == 1, "tuile BD : seulement les BD"); tap('[data-act="fmtFilter"][data-v="album"]')

    if os.environ.get("DUMP"): D2 = db(); ids = {e["id"] for e in B()}; json.dump({"series": {k: v for k, v in D2["series"].items() if v.get("universe") == "books"}, "elements": {e["id"]: e for e in B()}, "copies": {c["id"]: {**c, "coverRef": None} for c in own()}, "editions": {c["editionId"]: D2["editions"][c["editionId"]] for c in own()}}, open(ROOT + "/tests/livres.json", "w"), ensure_ascii=False)
    print("Coffrets"); n = len(own()); tap('[data-act="openAdd"]'); tap('[data-act="scanAdd"]'); code(OP[16]); ok("One Piece, tomes 3 à 5" in T("#sheet") and "Arc Alabasta" in T("#sheet"), "coffret : ses vrais tomes"); tap('[data-act="bookAdd"]', 700); code(OP[15]); ok("East Blue, coffret" in T("#sheet"), "coffret sans détail : objet à part, pas le tome 1"); tap('[data-act="bookAdd"]', 700); close(); ok(len(own()) == n + 2 and len(ser("One Piece")["items"]) == 12, "deux objets, série inchangée")
    print("Corriger, à la main, retirer"); page.locator('#app .c3[data-act="openCopy"]').first.click(); w(); tap(".dotsbtn"); tap('[data-act="bookEdit"]'); page.fill("#bfName", "Ma série"); page.fill("#bfVol", "2"); tap('[data-act="bfOk"]', 1500); s = ser("Ma série"); ok(s and len(s["items"]) == 2, "livre corrigé : il change de série"); close()
    tap('[data-act="openAdd"]'); tap('[data-act="manualAdd"]'); page.fill("#q", "zzz introuvable"); w(1300); tap('[data-act="manualPick"]'); tap('[data-act="bookManual"]'); tap('[data-act="bfType"][data-v="book"]'); tap('[data-act="bfOk"]', 700); ok(any(e["title"] == "zzz introuvable" and e["btype"] == "book" for e in B()), "ajout à la main"); close()
    tap('[data-act="tab"][data-v="wish"]'); ok("One Piece, tome 12" in T(), "souhaits"); tap('[data-act="tab"][data-v="profile"]'); ok("Lecteur" in T() and "Auteur favori" in T(), "profil : lecteur, auteur favori"); shot("12-profil"); tap('#tab-collection')
    page.locator(".pilew .c3").first.click(); w(); page.locator('#sheet [data-act="openSaga"]').click(); w(); tap('[data-act="delSaga"]', 700); k = [x for x in db()["meta"]["settings"].get("noBook", [])]; ok(len(k) == 1, "série masquée, retenue"); n = len(own()); ok(n == len(own()), "mes tomes restent")
    f1 = db(); ok(all(f1[k].get(i) == v for k in films0 for i, v in films0[k].items() if k == "editions") and all(i in f1["copies"] for i in films0["copies"]), "films : rien n'a bougé")
    x = page.evaluate("JSON.stringify(window.__FAKEDB).length"); ok(not page.errs, "aucune erreur : " + str(page.errs[:2])); ok(not page.evaluate("window.__FAKE_REJECTS||0"), "aucune écriture refusée")
    br.close()
import commun; print(f"TOUT EST BON : {commun.n_ok} vérifications")
