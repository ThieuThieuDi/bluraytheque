"""Test « singe » : touche l'appli au hasard et cherche les bugs tout seul.
   python3 tests/singe.py <graine> <touches> <largeur> <hauteur>"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SEED, N, LW, LH = (list(map(int, sys.argv[1:])) + [1, 600, 390, 844][len(sys.argv) - 1:])
os.environ["PORT"] = str(8800 + SEED)
from commun import *
import test_data_111 as TD
from bnf_sim import bnf, cov, olib
LIVRES = json.load(open(ROOT + "/tests/livres.json"))   # quelques mangas, BD, comics et romans (étape 4)
STEP = """async ([seed, n]) => {
  let r = seed * 7919 + 13; const R = k => { r = (r * 1103515245 + 12345) % 2147483648; return Math.floor(r / 2147483648 * k); };
  const bugs = {}, log = window.__log = window.__log || [], bad = /undefined|\\bNaN\\b|\\[object|\\bnull\\b|Infinity(?! War)|\\bfunction\\b/;
  const note = (k) => { if (!bugs[k]) bugs[k] = log.slice(-6).join(" > "); };
  if (!window.__h) { window.__h = 1; window.__er = []; addEventListener("unhandledrejection", e => window.__er.push("promesse : " + (e.reason && e.reason.message || e.reason))); addEventListener("error", e => window.__er.push("erreur : " + e.message)); }
  const vis = e => { const b = e.getBoundingClientRect(); return b.width > 2 && b.height > 2 && getComputedStyle(e).visibility !== "hidden"; };
  const skip = new Set(["signOut", "import", "export", "photoCover", "mePhoto", "scanPhoto", "shareCopy", "wishShare"]);
  for (let i = 0; i < n; i++) {
    const viewer = document.querySelector("#viewer.on"), sh = document.querySelector("#sheet.on"), root = viewer || sh || document.body;
    let els = [...root.querySelectorAll("[data-act],.stars,input:not([type=file]),textarea,select")].filter(e => vis(e) && !skip.has(e.dataset.act) && (sh || viewer || !e.closest("#sheet,#viewer")));
    if (sh && (!els.length || R(9) === 0)) { log.push("fermer"); document.querySelector("#backdrop").click(); }
    else if (els.length) {
      const C = window.__cnt = window.__cnt || {}, key = x => x.dataset.act || x.id || x.className || x.tagName; els = [els[R(els.length)], els[R(els.length)], els[R(els.length)], els[R(els.length)]].sort((x, y) => (C[key(x)] || 0) - (C[key(y)] || 0)); const e = els[0]; C[key(e)] = (C[key(e)] || 0) + 1; const a = e.dataset.act || e.id || e.className || e.tagName;
      log.push(a + (e.dataset.v ? ":" + e.dataset.v : "") + (e.dataset.id ? "#" + e.dataset.id : ""));
      if (/INPUT|TEXTAREA/.test(e.tagName) && !/checkbox|radio|range|date/.test(e.type)) { e.focus(); e.value = ["iron", "one piece", "asterix", "9782344068922", "", "a", "<b>x</b>", "Zelda", "12", "0045496420055", "é'\\"&", "x".repeat(90)][R(12)]; e.dispatchEvent(new Event("input", { bubbles: true })); e.dispatchEvent(new Event("change", { bubbles: true })); }
      else if (e.classList.contains("stars")) { const b = e.getBoundingClientRect(), o = { bubbles: true, clientX: b.x + R(b.width), clientY: b.y + 5, pointerId: 1, isPrimary: true, button: 0 }; e.dispatchEvent(new PointerEvent("pointerdown", o)); o.clientX = b.x + R(b.width * 1.3) - 20; e.dispatchEvent(new PointerEvent("pointermove", o)); e.dispatchEvent(new PointerEvent("pointerup", o)); }
      else if (e.tagName === "SELECT") { e.selectedIndex = R(e.options.length); e.dispatchEvent(new Event("change", { bubbles: true })); }
      else if (R(12) === 0 && e.dataset.id) { const b = e.getBoundingClientRect(), o = { bubbles: true, clientX: b.x + 5, clientY: b.y + 5, pointerId: 1, isPrimary: true, button: 0 }; e.dispatchEvent(new PointerEvent("pointerdown", o)); await new Promise(z => setTimeout(z, 450)); e.dispatchEvent(new PointerEvent("pointerup", o)); log.push("(appui long)"); }
      else e.click();
    }
    await new Promise(z => setTimeout(z, R(6) === 0 ? 350 : 60));
    for (const s of ["#app", "#sheet", "#toast", "#viewer"]) { const q = document.querySelector(s); if (!q) continue; const m = (q.textContent || "").match(bad); if (m) note(`texte « ${m[0]} » dans ${s} : …${q.textContent.slice(Math.max(0, m.index - 40), m.index + 30).replace(/\\s+/g, " ")}`); }
    if (document.documentElement.scrollWidth > innerWidth + 1) note("la page déborde en largeur : " + [...document.querySelectorAll("#app *")].filter(e => e.getBoundingClientRect().right > innerWidth + 1 && !e.closest(".chips,.row,.counters,.troph")).slice(0, 2).map(e => e.className || e.tagName).join(","));
    const s2 = document.querySelector("#sheet.on"); if (s2) {
      if (s2.scrollWidth > s2.clientWidth + 1) { const w = s2.getBoundingClientRect().right; note("la fiche déborde : " + (s2.querySelector("h3,h2") || {}).textContent + " / " + [...s2.querySelectorAll("*")].filter(e => e.getBoundingClientRect().right > w + 1).slice(0, 3).map(e => e.className || e.tagName).join(",")); }
      if (!s2.textContent.trim()) note("fiche vide"); }
    for (const x of (s2 || document.querySelector("#app")).querySelectorAll("button,h1,h2,h3")) if (x.children.length === 0 && x.scrollWidth > x.clientWidth + 2 && getComputedStyle(x).textOverflow !== "ellipsis" && vis(x)) note("texte coupé : " + (x.className || x.tagName) + " « " + x.textContent.slice(0, 30) + " »");
    while (window.__er.length) note(window.__er.shift());
  }
  const d = window.__FAKEDB; for (const c of Object.values(d.copies)) { if (!c.box && c.elementId && !d.elements[c.elementId]) note("objet orphelin " + c.id); } for (const s of Object.values(d.series)) { for (const i of s.items || []) if (!d.elements[i]) note("saga " + s.name + " : titre absent"); if (new Set(s.items).size !== (s.items || []).length) note("saga " + s.name + " : doublon"); }
  for (const [id, e] of Object.entries(d.elements)) if (e.rating != null && (e.rating * 2 % 1 || e.rating < 0 || e.rating > 5)) note("note bizarre " + e.rating);
  return [bugs, log.splice(0).map(x => x.split(/[:#]/)[0])]; }"""
with sync_playwright() as p:
    br = p.chromium.launch(); allb = {}; seen = {}; done = 0; k = 0
    while done < N:
        D = TD.data(); IMG = "data:image/png;base64," + __import__("base64").b64encode(PNG).decode(); [D.setdefault("covers", {}).update({"me_" + q: {"id": "me_" + q, "d": IMG, "src": "profil"}}) for q in ("avatar", "banner")]; [D[c].update(LIVRES[c]) for c in LIVRES]; D.setdefault("meta", {"info": {"id": "info", "transferredAt": 1}}).setdefault("settings", {"id": "settings", "tmdbKey": "k", "v13": 1, "lastBackup": 9e12, "lastExport": 9e12}).update({"v110": 1, "v113": 1, **({"uni": "books"} if k % 8 < 4 else {})})
        page = session(br, D, LW, LH); page.route("https://catalogue.bnf.fr/**", bnf); page.route("https://openapi.bnf.fr/**", cov); page.route("https://covers.openlibrary.org/**", olib); page.wait_for_timeout(6000); n = min(200, N - done)
        for j in range(4):
            try: b, lg = page.evaluate(STEP, [SEED * 100 + k, n // 4]); [seen.__setitem__(x, seen.get(x, 0) + 1) for x in lg]
            except Exception as e: b = {"plantage " + str(e)[:200]: ""}
            k += 1; [allb.setdefault(x, y) for x, y in b.items()]
        for e in page.errs: allb.setdefault("erreur JS " + e[:200], "")
        if page.evaluate("window.__FAKE_REJECTS || 0"): allb.setdefault("écriture refusée", "")
        done += n; page.context.close()
    br.close()
print(f"graine {SEED} · {done} touches · {LW}x{LH} · {len(allb)} anomalie(s)"); [print(" ✗", a[:260], "\n      ", b[:300]) for a, b in allb.items()]
print("  boutons différents touchés :", len(seen), sorted(seen))
