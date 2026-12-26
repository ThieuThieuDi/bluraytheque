"""Précieux 1.12.3 — sauvegardes, restauration, import abîmé (après la relecture par ChatGPT et Grok)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.setdefault("PORT", "8778")
from commun import *
import commun
N = json.load(open(ROOT + "/demo.json")); BIG = "data:image/jpeg;base64," + "A" * 130000
def coll(n):   # n exemplaires avec une jaquette automatique de 130 Ko, comme dans l'export de Mathieu, + une jaquette collée et une photo de profil
    d = {k: cp(N[k]) for k in ("series", "elements", "editions", "copies")}; d["covers"] = {}; ids = list(d["copies"])
    for i in range(n):
        c = cp(d["copies"][ids[i % len(ids)]]); c["id"] = f"k{i}"; c["coverRef"] = f"v{i}"; d["covers"][f"v{i}"] = {"id": f"v{i}", "d": BIG, "src": "collee" if i == 0 else "tmdb", "at": 1}
        d["copies"][c["id"]] = c
    for k in ids: del d["copies"][k]
    d["covers"]["me_avatar"] = {"id": "me_avatar", "d": "data:image/jpeg;base64,AAAA", "src": "profil"}; return d
with sync_playwright() as p:
    br = p.chromium.launch(); page = session(br, coll(200)); w = page.wait_for_timeout; J = page.evaluate; T = lambda s="#app": page.eval_on_selector(s, "e => e.textContent")
    def tap(s, ms=400, i=0): page.locator(s).nth(i).click(timeout=8000); w(ms)
    sig = lambda: J("(() => { const d = window.__FAKEDB; return [Object.keys(d.copies).sort().join(), Object.keys(d.elements).length, Object.keys(d.covers).sort().join(), Object.values(d.series).map(s => s.name + s.items.join()).sort().join()]; })()")
    w(8000); print("200 objets, 26 Mo de jaquettes"); tap('#app [data-act="tab"][data-v="profile"]'); tap('#app [data-act="tab"][data-v="settings"]'); ok("SynchronisationÀ jour ✓" in T(), "réglages : synchronisation à jour")
    J("window.__BIG = 0; void 0"); n0 = J("Object.keys(window.__FAKEDB.backups).length"); tap('[data-act="openBackups"]'); tap('[data-act="backupNow"]', 1500); b = J("window.__BIG"); ok(J("Object.keys(window.__FAKEDB.backups).length") == n0 + 1 and b < 2e6, f"copie de sécurité : {b / 1e6:.2f} Mo en ligne (avant : environ 26)")
    parts = J("Object.entries(window.__FAKEDB.backupParts).sort((a, b) => a[0].localeCompare(b[0], 'fr', { numeric: true })).map(x => x[1].d).join('')"); d = json.loads(parts[parts.rindex('{"app"'):]); ok(d["photos"] == ["v0"] and "me_avatar" in d["me"] and not d["covers"] and len(d["copies"]) == 200 and J("Object.values(window.__FAKEDB.backupPhotos)[0].src") == "profil", "elle cite mes jaquettes collées et garde ma photo de profil, pas les images automatiques")
    s0 = sig(); ls = J("JSON.parse(localStorage.getItem('precieux.backup') || 'null')"); ok(ls and len(ls["data"]["copies"]) == 200, "copie sur le téléphone : elle tient maintenant")
    J("(() => { const ids = Object.keys(window.__FAKEDB.copies).slice(0, 50); window.__PRECIEUX_DEL = ids; })()"); page.evaluate("document.querySelector('#backdrop').click()"); w(300)
    # j'abîme tout : import d'une petite collection, puis retour à la copie
    small = {"app": "precieux", "version": "1", **{k: cp(N[k]) for k in ("series", "elements", "editions", "copies")}, "covers": {}}; json.dump(small, open("/tmp/petit.json", "w")); page.set_input_files("#importFile", "/tmp/petit.json"); w(5000); ok(J("Object.keys(window.__FAKEDB.copies).length") == len(N["copies"]), "import d'un autre fichier : tous ses objets")
    tap('[data-act="openBackups"]'); rows = page.locator("#sheet .bk"); i = next(i for i in range(rows.count()) if "manuelle" in rows.nth(i).inner_text()); rows.nth(i).locator("button").click(); w(6000); s1 = sig(); ok(s1[0] == s0[0] and s1[1] >= s0[1] and s1[3] == s0[3] and "v0" in s1[2] and "me_avatar" in s1[2], "restauration : mes 200 objets, sagas, jaquettes collées et photo reviennent")
    print("Fichier abîmé"); bad = cp(small); cid = list(bad["copies"]); sid = list(bad["series"])[0]; bad["elements"]["zz"] = None; bad["copies"][cid[0]]["elementId"] = "inconnu"; del bad["editions"][bad["copies"][cid[1]]["editionId"]]; bad["series"][sid]["items"] += ["absent", bad["series"][sid]["items"][0]]; bad["copies"][cid[2]]["format"] = "format-futur"; bad["elements"][bad["copies"][cid[3]]["elementId"]]["title"] = ""
    msgs = []; page.on("dialog", lambda x: msgs.append(x.message)); json.dump(bad, open("/tmp/abime.json", "w")); page.set_input_files("#importFile", "/tmp/abime.json"); w(5000)
    d = J("JSON.parse(JSON.stringify(window.__FAKEDB))"); ok(msgs and "lignes abîmées" in msgs[0], f"prévenu avant : {msgs and msgs[0].split(chr(10))[2]}"); ok(len(d["copies"]) == len(N["copies"]) - 1 and all(c["elementId"] in d["elements"] and c["editionId"] in d["editions"] for c in d["copies"].values()) and all(x in d["elements"] for s in d["series"].values() for x in s["items"]), "le bon est gardé, rien de relié au vide")
    ok(any(c["format"] == "format-futur" for c in d["copies"].values()), "format inconnu : objet gardé"); page.evaluate("document.querySelector('nav [data-v=collection]').click()"); w(800); ok(page.locator(".gshelf .c3").count() > 15, "l'étagère s'affiche")
    J("document.dispatchEvent(new Event('x')); Object.defineProperty(navigator, 'onLine', { get: () => false, configurable: true }); dispatchEvent(new Event('offline'))"); tap('#app [data-act="tab"][data-v="profile"]'); tap('#app [data-act="tab"][data-v="settings"]'); ok("Hors ligne" in T(), "réglages : hors ligne signalé")
    ok(not page.errs, f"aucune erreur {page.errs}"); br.close()
print(f"\nTOUT EST BON : {commun.n_ok} vérifications")
