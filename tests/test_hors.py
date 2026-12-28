"""Précieux 1.28 — hors réseau avec le vrai sw.js, le vrai SDK Firebase et un vrai navigateur (Chromium) : le serveur est réellement arrêté. Ce n'est pas un iPhone.
REPO=… teste une autre version. N=2 lance une seule partie."""
from reel_commun import *
import commun
import os
import re
VN = re.search(r'const VERSION = "([^"]+)"', open(os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/index.html", encoding="utf-8").read())[1]
SHELL = re.search(r'SHELL = "([^"]+)"', open(os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/sw.js").read())[1]
N_ = os.environ.get("N"); fais = lambda n: not N_ or N_ == str(n); T = int(time.time() * 1000); REPO = os.environ.get("REPO", ROOT); PLAT = lambda p: p.context.set_offline(True)
MOI = {k: T for k in "v13 v18 v19 v110 v113 v116 v118 v123 v1231 v124 v125 v126 v127 v128 v129".split()}
def base(**k):
    D = json.load(open(ROOT + "/demo.json")); d = {c: as_d(D[c]) for c in ("series", "elements", "editions", "copies", "covers")}; d["meta"] = {"settings": {"id": "settings", "lastBackup": T, "lastExport": T, **MOI, **k}, "info": {"id": "info", "transferredAt": T}}; return d
U9 = ["films", "games", "books", "cards", "boards", "music", "lego", "figs", "objects"]
def pret(p): p.wait_for_function("navigator.serviceWorker.controller", timeout=20000); p.wait_for_timeout(2500)
srv = lance(REPO)
try:
  with sync_playwright() as pw:
    if fais(1):
        print("1. Réseau coupé : ouvrir, parcourir, ajouter, modifier"); pose(base(uni="objects")); t = Tel(pw, sw="allow"); p = t.ouvre(3000); pret(p); n = {u: nombre(p, u) for u in U9}; t.ferme(); srv.kill(); srv.wait(); t.net = False; t0 = time.time(); p = t.ouvre(1500); ok(time.time() - t0 < 12, f"serveur arrêté : l'appli s'ouvre ({time.time() - t0 - 1.5:.1f} s)"); ok({u: nombre(p, u) for u in U9} == n, "les neuf collections sont là, au complet")
        for u in U9:
            uni(p, u); V = [b.get_attribute("data-v") for b in p.query_selector_all(".viewchips [data-act=view]")]
            for v in V: p.click(f'.viewchips [data-act=view][data-v="{v}"]'); p.wait_for_timeout(40)
            p.click(".viewchips [data-act=view]"); p.wait_for_timeout(100); e = p.query_selector("#cbody [data-act=openCopy],#cbody .c3 [data-act],#cbody [data-act=deckOpen],#cbody [data-act=openDeck],#cbody button[data-act][data-id]"); e.click(); p.wait_for_timeout(400); ok(len(p.inner_text("#sheet" if u != "cards" else "#app")) > 40 and not p.errs, f"{u} : {len(V)} vues et une fiche"); ferme(p) if u != "cards" else (p.click("#tab-collection"), p.wait_for_timeout(300))
        uni(p, "objects"); objet(p, "Sans réseau du tout", [image(21)]); ok(nombre(p, "objects") == n["objects"] + 1 and vues(p, '.c3.ob[aria-label^="Sans réseau"] img') == 1, "un objet et sa photo ajoutés")
        uni(p, "films"); p.click("[data-act=openAdd]"); p.wait_for_timeout(300); act(p, "manualAdd"); act(p, "addOnly", '[data-v="films"]'); p.fill("#q", "Film du grenier"); p.wait_for_timeout(1500); act(p, "manualPick"); act(p, "fManAdd", '[data-v="dvd"]', 700); ferme(p); ok(nombre(p, "films") == n["films"] + 1, "un film ajouté à la main")
        p.click("[data-act=openAdd]"); p.wait_for_timeout(300); act(p, "scanAdd", "", 2500); r = p.evaluate("import('./scan-1.js').then(m=>'ok',e=>'ko '+e.message)"); w = p.evaluate("fetch('./zxing_reader.wasm').then(r=>r.ok?'ok':'ko',e=>'ko '+e.message)"); ok(r == "ok" and w == "ok", f"le lecteur de codes-barres se charge sans réseau ({r}, {w})"); ferme(p)
        reglages(p, "openBackups"); act(p, "backupNow", "", 12800); ok("réseau" in p.inner_text("#toast").lower(), "copie de sécurité : l'appli dit qu'il faut du réseau"); ferme(p); ok("En attente" in p.inner_text("#app") or "Hors ligne" in p.inner_text("#app"), "Réglages le dit aussi"); ok(not p.errs, "aucune erreur"); t.fin(); srv = lance(REPO)
    if fais(2):
        print("2. Réseau très lent (magasin, sous-sol)"); rq("vide"); pose(base(uni="films")); t = Tel(pw, sw="allow"); p = t.ouvre(3000); pret(p); t.ferme(); rq("mode", {"lent": 25000}); t0 = time.time(); p = t.ouvre(200); d = time.time() - t0; ok(d < 9, f"25 s pour répondre : l'appli s'ouvre quand même en {d:.1f} s, avec la copie du téléphone"); rq("mode", {"lent": 0}); t.fin()
    if fais(3):
        for V, C in (("1.29", "e330be7"), ("2.0.1", "ee94970e")):
            print(f"3. Passage de la {V} à la {VN} sur le même téléphone"); old = "/tmp/pr" + V.replace(".", ""); subprocess.run(f"rm -rf {old}; mkdir -p {old} && git -C {ROOT} archive {C} | tar x -C {old}", shell=True, check=True); srv.kill(); srv.wait(); srv = lance(old); D = base(uni="objects"); [D["meta"]["settings"].pop(k, None) for k in ("v200",)]; pose(D); t = Tel(pw, sw="allow"); p = t.ouvre(3000); pret(p); reglages(p); ok(f"v{V} " in p.inner_text(".version"), f"{V} installée"); p.click("#tab-collection"); p.wait_for_timeout(300); objet(p, f"Ajouté en {V}", [image(31)]); p.wait_for_timeout(1500); A = {c: docs(c) for c in ("series", "elements", "editions", "copies", "covers")}; S0 = docs("backups"); dd = rq("docs"); t.ferme(); srv.kill(); srv.wait(); srv = lance(ROOT); rq("pose", [{"path": k, "data": v} for k, v in dd.items()]); p = t.ouvre(6000); reglages(p); ok(f"v{VN} " in p.inner_text(".version"), "la mise à jour arrive à l'ouverture suivante"); B = {c: docs(c) for c in A}; ok(all(set(A[c]) <= set(B[c]) for c in A) and all(B["copies"][i] == x for i, x in A["copies"].items()) and all(B["covers"][i] == x for i, x in A["covers"].items()), "rien n'est perdu ni modifié"); ok(set(S0) <= set(docs("backups")) and (V != "2.0.1" or set(S0) == set(docs("backups"))), "mes copies de sécurité sont toutes là"); p.click("#tab-collection"); p.wait_for_timeout(500); ok(vues(p, f'.c3.ob[aria-label^="Ajouté en {V}"] img') == 1, f"la photo prise en {V} s'affiche"); K = p.evaluate("caches.keys()"); ok(SHELL in K and f"pr-shell-v{V}" not in K, "ancienne appli retirée du téléphone, catalogues et images gardés"); t.ferme(); srv.kill(); srv.wait(); t.net = False; p = t.ouvre(1500); reglages(p); ok(f"v{VN} " in p.inner_text(".version"), f"et la {VN} s'ouvre sans réseau"); ok(not p.errs, "aucune erreur"); t.fin()
finally: srv.kill()
print(f"TOUT EST BON : {commun.n_ok} vérifications")
