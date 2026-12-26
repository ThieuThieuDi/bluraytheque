"""Précieux 1.12 — cadrage de la photo et de la bannière, trophées gagnés."""
import os, sys, io, base64; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.setdefault("PORT", "8774")
from commun import *
import commun, test_data_111 as TD
from PIL import Image
def quad(w, h):   # 4 zones de couleur : on voit exactement ce qui a été cadré
    im = Image.new("RGB", (w, h)); [im.paste(c, b) for c, b in (((220, 0, 0), (0, 0, w // 2, h // 2)), ((0, 200, 0), (w // 2, 0, w, h // 2)), ((0, 0, 220), (0, h // 2, w // 2, h)), ((230, 220, 0), (w // 2, h // 2, w, h)))]; return im
quad(3000, 4000).save("/tmp/q.jpg", quality=92)
PE = """([type, id, x, y]) => { const b = document.querySelector('#crop'); b.dispatchEvent(new PointerEvent(type, { bubbles: true, clientX: x, clientY: y, pointerId: id, isPrimary: id === 1, button: 0 })); }"""
with sync_playwright() as p:
    br = p.chromium.launch(); page = session(br, TD.data()); w = page.wait_for_timeout; db = lambda: page.evaluate("JSON.parse(JSON.stringify(window.__FAKEDB))"); T = lambda s="#app": page.eval_on_selector(s, "e => e.textContent")
    def tap(s, ms=400, i=0): page.locator(s).nth(i).click(timeout=8000); w(ms)
    close = lambda: (page.evaluate("document.querySelector('#backdrop').click()"), w(350)); pe = lambda *a: page.evaluate(PE, list(a))
    def pic(k): return Image.open(io.BytesIO(base64.b64decode(db()["covers"]["me_" + k]["d"].split(",")[1]))).convert("RGB")
    def near(px, c): return all(abs(a - b) < 40 for a, b in zip(px, c))
    def choose(sel):
        with page.expect_file_chooser() as fc: page.locator(sel).first.click()
        fc.value.set_files("/tmp/q.jpg"); page.wait_for_selector("#crop img"); w(400)
    print("Bannière"); w(8000); tap('#tab-profile'); tap(".pedit"); page.fill("#meBio", "Steelbooks"); choose('[data-act="mePhoto"][data-v="banner"]')
    ok(not db()["covers"].get("me_banner"), "rien n'est changé tant que je n'ai pas validé"); b = page.locator("#crop").bounding_box(); ok(abs(b["width"] / b["height"] - 5 / 3) < .02, "cadre de la même forme que la bannière affichée"); cx, cy = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
    page.screenshot(path="/tmp/v112/c1.png"); page.mouse.move(cx, cy); page.mouse.down(); page.mouse.move(cx, cy + 600, steps=12); page.mouse.up(); w(200); tap('[data-act="cropOk"]', 700); im = pic("banner")
    ok(im.size == (1200, 720) and near(im.getpixel((100, 600)), (220, 0, 0)) and near(im.getpixel((1100, 600)), (0, 200, 0)), "glisser vers le bas : le haut de l'image est gardé, sans bord vide")
    ok(page.input_value("#meBio") == "Steelbooks", "ce que j'ai écrit est toujours là"); tap('[data-act="saveMe"]'); r = page.locator(".pban").bounding_box(); ok(abs(r["width"] / r["height"] - 5 / 3) < .02, "bannière affichée en entier"); page.screenshot(path="/tmp/v112/c2.png")
    tap(".pban"); ok("Mon profil" in T("#sheet"), "toucher la bannière ouvre Modifier"); tap('[data-act="meCrop"][data-v="banner"]', 700); m = page.evaluate("(() => { const g = document.querySelector('#crop img').getBoundingClientRect(), b = document.querySelector('#crop').getBoundingClientRect(); return [g.top - b.top, g.width / b.width, g.height / g.width]; })()"); ok(abs(m[0]) < 1.5 and abs(m[2] - 4 / 3) < .01, f"Ajuster : l'image entière est encore là, au même cadrage {m}")
    pe("pointerdown", 1, cx - 40, cy); pe("pointerdown", 2, cx + 40, cy); pe("pointermove", 1, cx - 80, cy); pe("pointermove", 2, cx + 80, cy); pe("pointerup", 1, cx, cy); pe("pointerup", 2, cx, cy); w(200); z = float(page.input_value("#cropZ")); ok(abs(z - 2) < .05, f"pincer : zoom × {z}")
    page.mouse.move(cx, cy); page.mouse.down(); page.mouse.move(cx - 900, cy - 1500, steps=10); page.mouse.up(); w(200); tap('[data-act="cropOk"]', 700); im = pic("banner"); ok(all(near(im.getpixel(q), (230, 220, 0)) for q in ((20, 20), (1180, 20), (20, 700), (1180, 700))), "zoom + glisser : seulement le coin jaune")
    tap('[data-act="meCrop"][data-v="banner"]', 600); page.evaluate("(() => { const z = document.querySelector('#cropZ'); z.value = 1; z.dispatchEvent(new Event('input', { bubbles: true })); })()"); close(); ok(near(pic("banner").getpixel((20, 20)), (230, 220, 0)), "fermer sans valider ne change rien")
    print("Image large : tous les sens"); quad(3000, 1000).save("/tmp/q.jpg", quality=92); tap('.pedit'); tap('[data-act="meDel"][data-v="banner"]'); choose('[data-act="mePhoto"][data-v="banner"]'); b = page.locator("#crop").bounding_box(); cx, cy = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
    G = "(() => { const g = document.querySelector('#crop img').getBoundingClientRect(), b = document.querySelector('#crop').getBoundingClientRect(); return [g.left - b.left, g.top - b.top, b.right - g.right, b.bottom - g.bottom]; })()"; full = lambda g: all(v < 1.5 for v in g)
    page.mouse.move(cx, cy); page.mouse.down(); page.mouse.move(cx + 60, cy, steps=6); page.mouse.up(); ok(float(page.input_value("#cropZ")) == 1, "gauche / droite : pas de zoom inutile")
    page.mouse.move(cx, cy); page.mouse.down(); page.mouse.move(cx, cy - 25, steps=8); page.mouse.up(); g1 = page.evaluate(G); ok(g1[1] < -20 and full(g1), f"vers le haut : l'image suit {g1}")
    page.mouse.move(cx, cy); page.mouse.down(); page.mouse.move(cx, cy + 60, steps=8); page.mouse.up(); g2 = page.evaluate(G); z = float(page.input_value("#cropZ")); ok(g2[1] > g1[1] + 20 and full(g2) and z < 1.4, f"vers le bas aussi, cadre toujours rempli, zoom léger × {z}"); tap('[data-act="cropOk"]', 600); quad(3000, 4000).save("/tmp/q.jpg", quality=92); close()
    print("Photo"); tap(".pav"); choose('[data-act="mePhoto"][data-v="avatar"]'); page.screenshot(path="/tmp/v112/c3.png"); tap('[data-act="cropOk"]', 700); im = pic("avatar"); ok(im.size == (480, 480) and near(im.getpixel((20, 20)), (220, 0, 0)) and near(im.getpixel((460, 460)), (230, 220, 0)), "photo carrée, centrée"); d = db()["covers"]; ok(all(len(json.dumps(d["me_" + k])) < 1000000 for k in ("avatar", "banner")), "taille acceptée par la base en ligne"); page.screenshot(path="/tmp/v112/c4.png"); close()
    print("Image de la v1.11 (sans original)"); page.evaluate("(() => { const c = window.__FAKEDB.covers.me_avatar; delete c.o; delete c.c; })()"); tap(".pav"); tap('[data-act="meCrop"][data-v="avatar"]', 600); ok(page.locator("#crop img").count() == 1, "elle s'ajuste aussi"); close()
    print("Trophées"); t = db()["meta"]["profile"].get("tro"); ok(t and t["Collectionneur"] == 1, f"paliers déjà atteints enregistrés sans annonce {t}"); ok("on" not in page.get_attribute("#won", "class").split(), "pas de fausse annonce à l'ouverture")
    page.locator("#tab-profile").click(); w(400); tap('#app [data-act="hubGo"][data-v="trophies"]'); n = page.locator(".tgrid button:not(.l0)").count(); ok(n == len([1 for v in t.values() if v]) and n > 0, f"trophées gagnés ({n})"); tap(".tgrid button"); ok(page.locator("#sheet .tiers > div").count() == 4 and "Platine" in T("#sheet"), "toucher un badge : ses 4 paliers"); page.screenshot(path="/tmp/v112/c5.png"); close()
    tap('nav [data-v="collection"]'); lv0 = t.get("Critique", 0); cards = page.locator(".gshelf .c3"); k = 0
    while k < 12 and "on" not in page.get_attribute("#won", "class").split():
        cards.nth(k).click(); w(400); b = page.locator("#sheet .stars").bounding_box(); page.mouse.click(b["x"] + b["width"] * .75, b["y"] + 20); w(1400); page.screenshot(path="/tmp/v112/c6.png"); close(); k += 1
    ok("Trophée" in T("#won") or "trophées" in T("#won"), f"annonce au palier suivant : {T('#won')}"); got = db()["meta"]["profile"]["tro"]; ok(got != t, "palier enregistré"); page.locator("#won").click(); w(400); ok(page.locator("#sheet .tiers").count() == 1, "toucher l'annonce ouvre le trophée"); close(); w(5000); ok("on" not in page.get_attribute("#won", "class").split(), "annoncé une seule fois")
    page.evaluate("document.documentElement.scrollWidth") == 390; ok(not page.errs and not page.evaluate("window.__FAKE_REJECTS || 0"), f"aucune erreur {page.errs}"); br.close()
print(f"\nTOUT EST BON : {commun.n_ok} vérifications")
