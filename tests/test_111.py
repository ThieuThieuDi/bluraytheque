"""Précieux 1.11 — noms officiels, demi-étoiles, studio et genre, tuiles fixes, profil et réglages séparés."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.setdefault("PORT", "8772")
from commun import *
import commun
GM = lambda i, t, f, g, dev: ({"id": f"j{i}", "universe": "games", "kind": "game", "title": t, "igdbId": 9000 + i, "platforms": [f], "gcolls": [], "directors": [dev], "gnames": g, "ginfo": 2, "year": 2010 + i}, f)
def withgames(db):
    for i, (e, f) in enumerate([GM(1, "Jeu A", "ps5", ["Platform"], "Team Asobi"), GM(2, "Jeu B", "ps4", ["Shooter"], "Rockstar North"), GM(3, "Jeu C", "ps4", ["Adventure"], "Rockstar San Diego"), GM(4, "Jeu D", "ps2", ["Shooter"], "DMA Design"), GM(5, "Jeu E", "xone", ["Shooter"], "Bungie"), GM(6, "Jeu F", "switch", ["Platform"], "Nintendo EPD")]):
        db["elements"][e["id"]] = e; db["editions"]["e" + e["id"]] = {"id": "e" + e["id"], "elementId": e["id"], "format": f}; db["copies"]["c" + e["id"]] = {"id": "c" + e["id"], "elementId": e["id"], "editionId": "e" + e["id"], "format": f, "addedAt": i}
    return db
with sync_playwright() as p:
    br = p.chromium.launch(); B = withgames(cp(BASE))
    # comme chez Mathieu : ses deux sagas déjà reliées au modèle officiel, mais avec son ancien nom et son ordre
    sid = list(B["series"]); [B["series"][k].update(tpl=t) for k, t in zip(sorted(sid, key=lambda k: B["series"][k]["name"]), ("mcu1", "mcu2"))]
    a1 = next(s for s in B["series"].values() if s["tpl"] == "mcu1"); a1["items"] = a1["items"][::-1]; mine = next(i for i in B["elements"] if B["elements"][i]["title"] == "Drive"); a1["items"].append(mine)
    page = session(br, B); w = page.wait_for_timeout; db = lambda: page.evaluate("JSON.parse(JSON.stringify(window.__FAKEDB))"); T = lambda s="#app": page.eval_on_selector(s, "e => e.textContent"); close = lambda: (page.evaluate("document.querySelector('#backdrop').click()"), w(350))
    def tap(s, ms=400, i=0): page.locator(s).nth(i).click(timeout=8000); w(ms)
    print("Noms officiels"); w(8000); d = db(); S1 = next(s for s in d["series"].values() if s.get("tpl") == "mcu1"); S2 = next(s for s in d["series"].values() if s.get("tpl") == "mcu2")
    ok(S1["name"] == "La Saga de l'Infini" and S2["name"] == "La Saga du Multivers", f"« Acte 1 » et « Acte 2 » → noms officiels : {S1['name']} / {S2['name']}")
    ok(d["elements"][S1["items"][0]]["tmdbId"] == 1771 and S1["items"][-1] == mine and len(S1["items"]) == 24 and S1["was"]["name"].startswith("Acte 1"), "ordre officiel, mon film en plus gardé à la fin, ancienne version conservée")
    ok("Acte 1" not in T("#app") and "Acte 2" not in T("#app") and len([s for s in d["series"].values() if s.get("tpl")]) == 2, "pas de doublon")

    print("Demi-étoiles"); tap(".gshelf .c3"); st = lambda: page.locator("#sheet .stars").bounding_box(); el = lambda: db()["elements"][page.evaluate("document.querySelector('#sheet .tag') && 0") or cur]
    cur = db()["copies"][page.locator(".gshelf .c3").first.get_attribute("data-id")]["elementId"]; y = lambda b: b["y"] + b["height"] / 2
    def at(v): b = st(); page.mouse.click(b["x"] + b["width"] * (v / 5 - .05), y(b)); w(350)
    for v in (.5, 2.5, 4.5, 5): at(v); ok(db()["elements"][cur]["rating"] == v and page.inner_text("#sheet .rv") == str(v).replace(".", ",").replace(",0", ""), f"toucher : {v}")
    ok(db()["elements"][cur]["done"], "noter coche « vu »"); at(5); ok(not db()["elements"][cur]["rating"] and page.inner_text("#sheet .rv") == "", "retoucher la même note l'enlève")
    b = st(); page.mouse.move(b["x"] + 10, y(b)); page.mouse.down(); page.mouse.move(b["x"] + b["width"] * .68, y(b), steps=8); live = page.inner_text("#sheet .rv"); page.mouse.up(); w(350); ok(live == "3,5" and db()["elements"][cur]["rating"] == 3.5, "glisser le doigt : la note suit (3,5)")
    page.locator("#sheet .stars").focus(); page.keyboard.press("ArrowRight"); w(300); ok(db()["elements"][cur]["rating"] == 4, "réglable aussi au clavier"); at(3.5); close(); ok("★ 3,5" in T(".gshelf .c3"), "3,5 sur la jaquette")

    print("Studio et genre"); tap('[data-act="uniSheet"]'); tap('#sheet [data-v="games"]'); tap('[data-act="openSort"]'); chips = page.eval_on_selector_all("#sheet [data-act=view]", "l => l.map(x => x.textContent)"); close(); ok("Studios" in chips and "Développeurs" not in chips, f"catégorie renommée {chips}")
    tap('.gshelf .c3[data-id="cj2"]'); tags = page.eval_on_selector_all("#sheet .tag", "l => l.map(x => x.textContent)"); ok(tags == ["Rockstar Games", "Tir"], f"fiche d'un jeu : studio et genre {tags}"); tap("#sheet .tag"); ok("Rockstar Games" in T("#sheet h3") and "Jeu C" in T("#sheet"), "toucher le studio : ses autres jeux"); close()
    tap('.gshelf .c3[data-id="cj2"]'); tap("#sheet .tag", i=1); ok("Tir" in T("#sheet h3") and "Jeu E" in T("#sheet"), "toucher le genre : les autres du même genre"); close()

    print("Consoles, dans « Ranger autrement » : fixes"); tap('[data-act="openSort"]'); order = lambda: page.eval_on_selector_all("#sheet [data-act=fmtFilter]", "l => l.map(x => x.dataset.v)"); o0 = order(); ok(o0 == ["ps5", "ps4", "ps2", "switch", "xone"], f"toutes mes consoles {o0}")
    for k in ("ps2", "xone", "ps5"): tap(f'#sheet [data-act="fmtFilter"][data-v="{k}"]'); ok(order() == o0 and page.locator(f'#sheet [data-act="fmtFilter"].on[data-v="{k}"]').count() == 1, f"toucher {k} : rien ne se déplace"); tap(f'#sheet [data-act="fmtFilter"][data-v="{k}"]')
    page.eval_on_selector("#sheet", "e => { e.scrollTop = 40; }"); y0 = page.eval_on_selector("#sheet", "e => e.scrollTop"); tap('#sheet [data-act="fmtFilter"][data-v="ps4"]'); ok(page.eval_on_selector("#sheet", "e => e.scrollTop") == y0, "le panneau reste où je l'ai laissé"); tap('#sheet [data-act="fmtFilter"][data-v="ps4"]'); close(); tap('.gshelf .c3'); at(4); close()
    tap('[data-act="uniSheet"]'); tap('#sheet [data-v="films"]'); tap('#app [data-act="view"][data-v="collection"]'); sp = lambda: page.eval_on_selector_all("#cbody .sp.out", "l => l.map(x => x.dataset.sp)"); bb = page.locator("#cbody .sprs").first.locator(".sp:not(.no)").nth(9).bounding_box(); page.mouse.move(bb["x"] + 6, bb["y"] + 60); page.mouse.down(); w(560); page.mouse.up(); w(300); x = sp(); at(4.5); w(700)
    ok(sp() == x and len(x) == 1, "noter au milieu d'une saga : la tranche touchée reste sortie")
    tap('#app [data-act="view"][data-v="genre"]'); ok(page.locator("#cbody").count() == 1, "films : vue Genres")

    print("Profil"); tap('#tab-profile'); t = T(); ok(all(k in t for k in ("Mes objectifs", "Prêtés", "Trophées", "Mes listes", "Chiffres", "Réglages")), "page complète " + str([k for k in ("Mes objectifs", "Prêtés", "Trophées", "Mes listes", "Chiffres", "Réglages") if k not in t])); ok("Se déconnecter" not in t, "réglages ailleurs")
    tap('#app [data-act="hubGo"][data-v="stats"]'); t = T(); ok("Mes notes" in t and "Bientôt complètes" in t, "statistiques : mes notes, bientôt complètes (v1.29)")
    ok(page.locator(".histo i").count() == 10 and page.locator(".histo i:not(.z)").count() == 3, "graphique des notes par demi-point")
    tap("#tab-profile"); tap('[data-act="favPick"]'); page.fill("#favQ", "iron man"); w(300); n = page.locator('#favRes [data-act="favSet"]').count(); ok(n == 2, f"favori : recherche dans ma collection ({n})"); tap('#favRes [data-act="favSet"]'); ok(page.locator(".favs .film").count() == 1 and len([x for x in db()["meta"]["profile"]["favs"] if x]) == 1, "favori posé"); close(); chemins.syn(page, "goHome"); tap(".hfav .hv .c3, .hfav .hv .film"); ok("Iron Man" in T("#sheet"), "toucher un favori ouvre sa fiche"); close()
    tap('[data-act="favEdit"]'); tap(".favs .film"); tap('#sheet [data-act="favSet"][data-v=""]'); ok(page.locator(".favs .film").count() == 0, "retirer un favori")
    tap(".pedit"); page.fill("#meName", "Mathieu <b>"); page.fill("#meBio", "Steelbooks"); open("/tmp/me.png", "wb").write(PNG)
    for k in ("avatar", "banner"):
        with page.expect_file_chooser() as fc: page.locator(f'[data-act="mePhoto"][data-v="{k}"]').click()
        fc.value.set_files("/tmp/me.png"); page.wait_for_selector("#crop img"); w(400); tap('[data-act="cropOk"]', 700); ok(db()["covers"].get("me_" + k, {}).get("d", "").startswith("data:image/jpeg"), f"image enregistrée : {k}")
    ok(page.input_value("#meName") == "Mathieu <b>", "ce que j'écris n'est pas perdu en choisissant une image"); tap('[data-act="saveMe"]'); ok(page.inner_text(".phead h1") == "Mathieu <b>" and page.locator("#app .pav img").count() == 1 and page.locator(".pban > img").count() == 1 and "Steelbooks" in T(".phead"), "pseudo, phrase, photo, bannière")
    tap(".pedit"); page.fill("#meBio", "x" * 120); tap('[data-act="saveMe"]'); ok(page.evaluate("document.documentElement.scrollWidth") == 390, "un mot très long ne fait plus déborder la page"); tap(".pedit"); page.fill("#meBio", "Steelbooks"); tap('[data-act="saveMe"]')
    tap('#app [data-act="hubGo"][data-v="stats"]'); tap('.hbars [data-v="films"]'); tap('[data-act="goGroup"]'); ok(page.locator("#sheet.on .ggrid").count() >= 1, "« Réalisateur favori » ouvre ses films"); close(); tap('[data-act="goSet"]'); ok("/" in T("#sheet .sub"), "saga presque complète : s'ouvre"); close(); tap("#tab-profile"); tap(".troph button"); ok(page.locator("#sheet .tiers > div").count() == 4, "trophée : ses paliers"); close()
    tap('#app [data-act="hubGo"][data-v="settings"]'); ok("Se déconnecter" in T() and re.search(r"v2\.\d", T()), "réglages derrière l'engrenage")
    with page.expect_download() as dl: tap('[data-act="export"]')
    ex = json.load(open(dl.value.path())); ok(ex["profile"]["bio"] == "Steelbooks" and "me_avatar" in ex["covers"], "l'export contient mon profil")
    old = {k: v for k, v in ex.items() if k != "profile"}; old["covers"] = {k: v for k, v in ex["covers"].items() if not k.startswith("me_")}; json.dump(old, open("/tmp/vieux.json", "w")); page.set_input_files("#importFile", "/tmp/vieux.json"); w(3500); ok("me_avatar" in db()["covers"] and db()["meta"]["profile"]["bio"] == "Steelbooks", "importer un ancien fichier n'efface pas mon profil")
    tap('#tab-profile'); ok(page.locator('.pav img').count() == 1, "ma photo sur le profil"); tap('nav [data-v="collection"]')
    ok(not page.errs and not page.evaluate("window.__FAKE_REJECTS || 0"), f"aucune erreur {page.errs}"); br.close()
print(f"\nTOUT EST BON : {commun.n_ok} vérifications")
