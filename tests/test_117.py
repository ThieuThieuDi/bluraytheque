"""Précieux 1.17 — ajout repensé : un seul champ pour tout, cartes comprises, fautes tolérées, un toucher pour ajouter."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cartes_commun import *
import commun
with sync_playwright() as p:
    br = p.chromium.launch(); page = ouvrir(br, cp(BASE)); w = page.wait_for_timeout; T = lambda s="#results": page.inner_text(s); tap = lambda s: page.locator(s).first.click()
    K = lambda: {i: s for i, s in page.evaluate("JSON.parse(JSON.stringify(window.__FAKEDB.series))").items() if s.get("universe") == "cards"}
    def q(t, ms=1600): page.fill("#q", t); w(ms); return [x.replace("\n", " | ") for x in page.locator('#results .res:has([data-act="cFind"]) .t').all_inner_texts()]
    tap('[data-act="openAdd"]'); tap('[data-act="manualAdd"]'); w(400); ok(page.locator("#q").count() == 1 and page.locator('.sbar [data-act="scanAdd"]').count() == 1, "+ ouvre directement la recherche, scanner à côté"); SHOTS and page.screenshot(path=f"{SHOTS}/a1.png")
    r = q("Don!!  Card magelan"); ok(r[0].startswith("DON!! Card (Magellan) |") and "One Piece" in r[0], "« Don!!  Card magelan » (la recherche de Mathieu) : trouvée en premier : " + r[0]); SHOTS and page.screenshot(path=f"{SHOTS}/a2.png")
    ok(T().strip().startswith("Cartes à collectionner"), "les cartes passent devant quand c'est une carte")
    ok("Gold" in q("magellan gold")[0], "« magellan gold » : la version dorée"); ok("Magellan" in q("one piece magellan")[0], "nom du jeu accepté dans la recherche"); ok("OP02" in q("magellan paramount")[0], "nom de la série aussi")
    tap('#results [data-act="cFind"][data-v="have"]'); w(500); k = K(); ok(any(c.get("o") for s in k.values() for c in s["cards"].values()) and len(k) == 1, "un toucher : ajoutée"); ok("À toi" in T(), "cochée dans la liste, on peut enchaîner")
    ok(q("OP09-001")[0].startswith("Shanks"), "numéro complet « OP09-001 »"); ok(q("op09001")[0].startswith("Shanks"), "sans tiret"); ok(q("shank")[0].startswith("Shanks"), "début de mot")
    r = q("dracaufeu 4"); ok(r and r[0].startswith("Dracaufeu") and "Set de Base" in r[0], "« dracaufeu 4 » : nom et numéro"); ok(q("dracofeu")[0].startswith("Dracaufeu"), "faute de frappe : dracofeu"); ok("Dracaufeu" in q("dracaufeu set de base")[0], "nom et série")
    tap('#results .res .t[data-act="cFind"]'); w(500); ok("Retour à la recherche" in page.inner_text("#sheet") and "Dracaufeu" in page.inner_text("#sheet"), "toucher la ligne ouvre la fiche"); tap('[data-act="cardBack"]'); w(500); ok(page.input_value("#q") == "dracaufeu set de base" and "Dracaufeu" in T(), "retour : la recherche est toujours là")
    q("dune"); ok(not T().strip().startswith("Cartes"), "« dune » : le film d'abord"); r = q("zzqqxx"); ok(not r, "rien trouvé : pas de fausse carte")
    tap('[data-act="addOnly"][data-v="cards"]'); w(300); ok(len(q("pikachu")) >= 1 and "Films" not in T(), "seulement les cartes"); tap('[data-act="addBy"]'); w(300); page.fill("#q", "villeneuve"); w(900); ok("à collectionner" not in T(), "par personne : sans les cartes"); tap('[data-act="addOnly"][data-v="all"]'); w(900); ok(page.input_value("#q") == "villeneuve", "retour à tout, texte gardé")
    page.fill("#q", ""); w(600); ok("Parcourir les cartes par jeu" in T("#gbody"), "champ vide : raccourcis"); tap('#gbody [data-act="cards"]'); w(500); tap('[data-act="cGame"][data-v="onepiece"]'); w(500); page.fill("#csq", "don magelan"); w(700); ok("DON!! Card (Magellan)" in page.inner_text("#csl"), "même tolérance dans un seul jeu")
    DOWN["on"] = True; page.evaluate("document.querySelector('#backdrop').click()"); w(300); tap('[data-act="openAdd"]'); tap('[data-act="manualAdd"]'); w(300); page.fill("#q", "tortank"); w(3500); ok("réessaie" in T() or "Rien" in T() or "Tortank" in T(), "hors réseau : pas de plantage"); DOWN["on"] = False
    ok(page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), "rien ne déborde"); ok(not page.errs, "aucune erreur " + str(page.errs[:2])); br.close()
print("OK", commun.n_ok, "vérifications")
