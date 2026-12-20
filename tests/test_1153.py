"""1.15.3 : réponse de la BnF incomplète, appli fermée trop tôt, séries de A à Z."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.setdefault("PORT", "8786")
from commun import *
from bnf_sim import *
def routes(page): page.route("https://catalogue.bnf.fr/**", bnf); page.route("https://openapi.bnf.fr/**", cov); page.route("https://covers.openlibrary.org/**", olib)
with sync_playwright() as p:
    br = p.chromium.launch(); db0 = cp(BASE); db0["meta"] = {"settings": {"id": "settings", "tmdbKey": "k", "v110": 1, "v113": 1, "lastBackup": 9e12, "lastExport": 9e12}, "info": {"id": "info", "transferredAt": 1}}
    def go(db):
        page = session(br, db); routes(page); return page
    page = go(db0); w = lambda ms: page.wait_for_timeout(ms); db = lambda: page.evaluate("window.__FAKEDB"); tap = lambda s, ms=400: (page.locator(s).first.click(timeout=8000), w(ms))
    S = lambda d: {s["name"]: len(s["items"]) for s in d["series"].values() if s.get("universe") == "books"}; own = lambda d: [c for c in d["copies"].values() if d["elements"][c["elementId"]].get("universe") == "books"]
    def scan(*l):
        tap('[data-act="openAdd"]'); tap('[data-act="scanAdd"]')
        for x in l:
            page.fill("#scanCode", x); tap('[data-act="scanCodeOk"]', 600)
            if page.locator('[data-act="bookAdd"]').count(): tap('[data-act="bookAdd"]', 900)
        page.evaluate("document.querySelector('#backdrop').click()")
    tap('[data-act="uniSheet"]'); tap('[data-act="setUni"][data-v="books"]')
    print("Une page de la BnF se perd, puis revient"); LOSE["n"] = 1; scan(NAR[1]); w(4000); ok(LOST and S(db()).get("Naruto") == 130, f"redemandée : série complète {S(db())}")
    page.close()
    print("La page ne revient pas"); LOST.clear(); LOSE["n"] = 99; page = go(db0); tap('[data-act="uniSheet"]'); tap('[data-act="setUni"][data-v="books"]'); scan(NAR[1]); w(4000)
    a = db(); ok(len(LOST) >= 2 and len(own(a)) == 1 and not S(a), "pas de série à trous, et le livre est gardé"); page.close()
    print("Appli rouverte plus tard"); LOSE["n"] = 0; page = go(a); w(14000); b = db(); ok(S(b).get("Naruto") == 130 and len(own(b)) == 1 and set(a["elements"]) <= set(b["elements"]), f"la série se crée toute seule {S(b)}")
    print("Ordre"); scan(OP[1], OP[2], "9782012101333"); w(5000); tap('#app [data-act="view"][data-v="collection"]', 800); L = [x.strip() for x in page.locator("#app .saga-head").all_inner_texts()]; L = [x.split("\n")[0] for x in L]; ok(len(L) >= 3 and L == sorted(L, key=str.lower), f"séries de A à Z {L}")
    ok(not page.errs, f"aucune erreur {page.errs}"); br.close()
import commun; print(f"TOUT EST BON : {commun.n_ok} vérifications")
