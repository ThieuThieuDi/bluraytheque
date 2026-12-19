"""Passage de la 1.14 à la 1.15 : une vraie collection de comics et de romans créée avec la 1.14, rouverte avec la 1.15. Rien ne doit disparaître."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.setdefault("PORT", "8784")
from commun import *
from bnf_sim import *
import subprocess, json
OLD = subprocess.run(["git", "-C", os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "show", "cab261c:index.html"], capture_output=True, text=True, check=True).stdout
def routes(page): page.route("https://catalogue.bnf.fr/**", bnf); page.route("https://openapi.bnf.fr/**", cov); page.route("https://covers.openlibrary.org/**", olib)
with sync_playwright() as p:
    br = p.chromium.launch(); db0 = cp(BASE); db0["meta"] = {"settings": {"id": "settings", "tmdbKey": "k", "v110": 1, "lastBackup": 9e12, "lastExport": 9e12}, "info": {"id": "info", "transferredAt": 1}}
    page = session(br, db0); routes(page); page.route("**/index.html*", lambda r: r.fulfill(body=OLD, content_type="text/html")); page.reload(); page.wait_for_timeout(4000)
    ok("1.14" in page.content() and 'VERSION = "1.14"' in page.content(), "c'est bien la 1.14 qui tourne")
    w = page.wait_for_timeout; tap = lambda s, ms=400: (page.locator(s).first.click(timeout=8000), w(ms))
    tap('[data-act="uniSheet"]'); tap('[data-act="setUni"][data-v="books"]'); tap('[data-act="openAdd"]'); tap('[data-act="scanAdd"]')
    for x in (OP[1], OP[2], WD[(0, 1)], WD[(0, 2)], WD[(1, 1)], WD[(1, 2)], WD[(2, 1)], BAT[(0, 1)], BAT[(1, 1)], HP[(0, 1)], HP[(0, 2)], HP[(1, 1)], HP[(1, 2)]): page.fill("#scanCode", x); tap('[data-act="scanCodeOk"]', 500); page.locator('[data-act="bookAdd"]').count() and tap('[data-act="bookAdd"]', 2000)
    page.evaluate("document.querySelector('#backdrop').click()"); w(3000); a = page.evaluate("window.__FAKEDB")
    for s in a["series"].values():
        if s.get("universe") == "books": s["at"] = 1
    mine = {i for i, c in a["copies"].items() if a["elements"][c["elementId"]].get("universe") == "books"}
    e0 = next(a["elements"][a["copies"][i]["elementId"]] for i in mine if a["elements"][a["copies"][i]["elementId"]]["sname"] == "Harry Potter"); e0["rating"] = 4; e0["note"] = "cadeau"
    names = lambda d: {s["name"]: len(s["items"]) for s in d["series"].values() if s.get("universe") == "books"}
    print("  1.14 :", len(mine), "livres", names(a)); page.close()
    page = session(br, a); routes(page); page.wait_for_timeout(1000); w = page.wait_for_timeout; w(9000); b = page.evaluate("window.__FAKEDB"); print("  1.15 :", names(b))
    ok(len(mine) >= 10, "collection de départ bien créée"); ok(set(a["copies"]) <= set(b["copies"]) and set(a["editions"]) <= set(b["editions"]), "tous mes exemplaires sont là")
    ok(all(b["copies"][i]["elementId"] in b["elements"] for i in b["copies"]), "chaque exemplaire a sa fiche"); ok(set(a["elements"]) <= set(b["elements"]), "aucune fiche effacée")
    ok(all(a["elements"][c["elementId"]].get("ean") in (b["elements"][b["copies"][i]["elementId"]].get("ean"), None) for i, c in a["copies"].items() if i in mine), "les codes de mes livres n'ont pas changé")
    ok(b["elements"][e0["id"]]["rating"] == 4 and b["elements"][e0["id"]]["note"] == "cadeau", "note et remarque gardées")
    inser = {i for s in b["series"].values() for i in s["items"]}; was = {i for s in a["series"].values() for i in s["items"]}; ok(was <= inser, "aucun livre sorti de sa série")
    ok(not page.errs, "aucune erreur"); br.close()
import commun; print(f"TOUT EST BON : {commun.n_ok} vérifications")
