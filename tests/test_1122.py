"""Précieux 1.12.2 — collection du 19 déc. (demo.json) : sagas de jeux sans les titres jamais sortis en boîte."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.setdefault("PORT", "8776")
from commun import *
import commun
N = json.load(open(ROOT + "/demo.json")); ok("profile" not in N and all(i.startswith("vdemo") for i in N["covers"]) and "@" not in json.dumps({**N, "covers": 0}), "démo : ni photo à moi (six images dessinées, depuis la 1.27), ni phrase, ni adresse")
DB = {k: N[k] for k in ("series", "elements", "editions", "copies", "covers")}
with sync_playwright() as p:
    br = p.chromium.launch(); page = session(br, DB); w = page.wait_for_timeout; db = lambda: page.evaluate("JSON.parse(JSON.stringify(window.__FAKEDB))"); T = lambda s="#app": page.eval_on_selector(s, "e => e.textContent")
    def tap(s, ms=400, i=0): page.locator(s).nth(i).click(timeout=8000); w(ms)
    close = lambda: (page.evaluate("document.querySelector('#backdrop').click()"), w(350)); w(7000)
    tap('[data-act="uniSheet"]'); tap('#sheet [data-v="games"]'); ok(page.locator(".gshelf .c3").count() == 7, "7 jeux sur l'étagère"); tap('#app [data-act="view"][data-v="collection"]', 700); t = T()
    S = {s["name"]: s for s in N["series"].values()}; E = N["elements"]; own = {c["elementId"] for c in N["copies"].values()}; shot = page.screenshot(path="/tmp/v112/g1.png")
    for n, exp in (("Pokémon", 55), ("Grand Theft Auto", 12), ("Assassin's Creed", 21), ("Red Dead Redemption", 3), ("God of War", 9)):
        page.evaluate("id => { const b = document.createElement('button'); b.dataset.act = 'goSaga'; b.dataset.id = id; document.querySelector('#app').append(b); b.click(); b.remove(); }", S[n]["id"]); w(500); s = T("#sheet"); m = re.search(r"(\d+) / (\d+)", s); ok(m and int(m[2]) == exp, f"{n} : {m and m[0]}")
        if n == "Pokémon": ok(not re.search("Home|Bank|Unite|Pokédex 3D|démo|Demo", s) and "Pokémon Épée" in s, "sans applis ni démos"); page.screenshot(path="/tmp/v112/g2.png")
        if n == "God of War":
            page.locator("#sheet .film", has_text="Sons of Sparta").first.click(); w(500); ok("Existe en boîte" in T("#sheet"), "un jeu manquant : interrupteur « Existe en boîte »"); page.screenshot(path="/tmp/v112/g3.png"); tap('#sheet [data-act="noPhys"]'); close()
            page.evaluate("id => { const b = document.createElement('button'); b.dataset.act = 'goSaga'; b.dataset.id = id; document.querySelector('#app').append(b); b.click(); b.remove(); }", S[n]["id"]); w(500); ok("1 / 8" in T("#sheet"), "coupé : il ne compte plus comme manquant")
        close()
    d = db(); ok(set(N["copies"]) <= set(d["copies"]) and set(N["elements"]) <= set(d["elements"]), "rien n'est effacé de mes données"); tap('#app [data-act="tab"][data-v="profile"]', 700); page.screenshot(path="/tmp/v112/g4.png")
    ok(page.evaluate("document.documentElement.scrollWidth") == 390 and not page.errs and not page.evaluate("window.__FAKE_REJECTS || 0"), f"aucune erreur {page.errs}"); br.close()
print(f"\nTOUT EST BON : {commun.n_ok} vérifications")
