"""Catalogue de cartes simulé (test_116, test_117)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import *
import commun
CATJ = ROOT + "/tests/catalogue/"; DOWN = {"on": False}; RECH = json.load(open(CATJ + "recherche.json"))
def cata(route):
    if DOWN["on"]: return route.abort()
    if "jeux/jeux.json" in route.request.url: return route.fulfill(status=200, content_type="application/json", body=open(ROOT + "/tests/jeux.json").read(), headers=CORS)   # v1.23
    if "catalogue/" not in route.request.url: return route.fulfill(status=404, body="", headers={"access-control-allow-origin": "*"})   # v1.25 : catalogue des sets, absent ici
    k = route.request.url.split("catalogue/")[1]
    if k in RECH: return route.fulfill(status=200, content_type="application/json", body=RECH[k], headers=CORS)
    f = CATJ + route.request.url.split("catalogue/")[1].split("?")[0]
    route.fulfill(status=200, content_type="application/json", body=open(f).read(), headers=CORS) if os.path.exists(f) else route.fulfill(status=404, body="", headers=CORS)
def ouvrir(br, db, **k):
    def avant(page):
        for h in ("https://cdn.jsdelivr.net/**", "https://raw.githubusercontent.com/**"): page.route(h, lambda r: cata(r))
        for h in ("optcgapi.com", "assets.tcgdex.net", "cards.scryfall.io", "api.lorcana.ravensburger.com", "tcgplayer-cdn.tcgplayer.com"): page.route(f"https://{h}/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG, headers=CORS))
    page = session(br, db, avant=avant, **k); page.wait_for_timeout(2500); return page
