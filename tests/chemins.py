"""Chemins de la 2.0. Les suites écrites avant la refonte gardent leurs vérifications ; seul le trajet pour arriver à une fonction change ici, une fois pour toutes.
Une fonction qui a changé de place : on fait le geste que ferait Mathieu (ouvrir « Ranger autrement », passer par l'accueil…), jamais un raccourci qui cacherait une fonction perdue."""
import re, os
from playwright.sync_api import Page, Locator, Browser, BrowserType
DIRE = os.environ.get("CHEMINS"); VUES = '[data-act="view"]', '[data-act=view]'
_click, _fill, _lclick, _lfill, _loc, _wait = Page.click, Page.fill, Locator.click, Locator.fill, Page.locator, Page.wait_for_selector
def nom(s):
    """Ce qui a seulement changé de nom : le champ de recherche unique, le crayon du profil."""
    s = re.sub(r"""\[data-act=.?tab.?\]\[data-v=.?(profile|wish|search|collection).?\]""", r"#tab-\1", s)
    s = s.replace(".viewchips [", "#app [").replace(".pedit", "[data-act=editProfile]").replace(".troph button", ".tgrid button").replace('[aria-label="Chercher"]', '[data-act="toggleSearch"]').replace(".phead", ".mhead").replace(".pban > img", ".mban").replace(".pban", ".mban").replace("#app .pav", ".mwho .pav")
    s = re.sub(r"(?<![\w-])#q(?![\w-])", "#gq", s); s = re.sub(r"(?<![\w-])#wq(?![\w-])", "#gq", s)
    return s
SYN = "([a,v])=>{const b=document.createElement('button');b.dataset.act=a;b.dataset.v=v;document.body.append(b);b.click();b.remove()}"
def syn(p, a, v="", w=250): p.evaluate(SYN, [a, v]); p.wait_for_timeout(w)
def accueil(p): return p.evaluate("!!document.querySelector('#app .hero.home')")
def dedans(p):
    """La 2.0 s'ouvre sur l'accueil ; les anciennes suites partent de la dernière collection affichée."""
    if accueil(p): syn(p, "goCol", "", 300)
ACCUEIL = [False]   # True : on reste sur l'accueil (suites de la 2.0)
ENTRE = """(()=>{const o=new MutationObserver(()=>{if(document.querySelector('#app .hero.home')){o.disconnect();setTimeout(()=>{if(!document.querySelector('#app .hero.home'))return;const b=document.createElement('button');b.dataset.act='goCol';b.dataset.v='';document.body.append(b);b.click();b.remove()},0)}else if(document.querySelector('#app .hero'))o.disconnect()});o.observe(document,{childList:true,subtree:true})})()"""
# Les mesures de vitesse cliquent en JavaScript : une vue rangée derrière « Ranger autrement » est appelée par la même action
QS = r"""window.__qs = s => { const e = document.querySelector(s); if (e) return e; const m = /data-act=["']?(view|toggleSearch|openSort|setFilter|fmtFilter)["']?\]/.exec(s); if (!m) return null; const b = document.createElement('button'); b.dataset.act = m[1]; const v = /data-v=["']?([^"'\]]*)/.exec(s); b.dataset.v = v ? v[1] : ''; b.hidden = true; document.body.append(b); b.addEventListener('click', () => setTimeout(() => b.remove(), 0)); return b; };"""
_ctx, _pers = Browser.new_context, BrowserType.launch_persistent_context
def entre(c):
    c.add_init_script(QS)
    if not ACCUEIL[0]: c.add_init_script(ENTRE)
    return c
Browser.new_context = lambda self, *a, **k: entre(_ctx(self, *a, **k)); BrowserType.launch_persistent_context = lambda self, *a, **k: entre(_pers(self, *a, **k))
def mien(p):
    """Chercher montre ce que j'ai tout en haut ; dans « À ajouter », ces lignes sont repliées : on les déplie."""
    if la(p, "[data-act=resMine]"): _lclick(_loc(p, "[data-act=resMine]").first); p.wait_for_timeout(150)
def tout(p):
    """Une très grande étagère s'allonge en descendant : on va jusqu'en bas."""
    for _ in range(12):
        if not _loc(p, ".smore").count(): break
        p.evaluate("scrollTo(0, 1e7)"); p.wait_for_timeout(250)
    p.evaluate("scrollTo(0, 0)"); p.wait_for_timeout(150)
def la(p, s):
    try: l = _loc(p, s); return l.count() and l.first.is_visible() and not l.first.evaluate("e => !!e.closest('#sheet:not(.on)')")   # un panneau qui se ferme ne compte plus
    except Exception: return True
NAVC = lambda s: "tab-collection" in s or re.search(r"nav \[data-v=.?collection", s)
def trajet(p, s):
    """Fait le détour nécessaire et rend le sélecteur à toucher."""
    s0 = s
    if "editProfile" in s and la(p, "#meName"): return ""
    if "scanAdd" in s and la(p, "#sheet.on #scanCode"): return ""   # Ajouter ouvre déjà le scanner
    if la(p, s): return s
    if re.match(r"\s*(\.c3|\.gshelf|#cbody)", s) or any(x in s for x in ("toggleSearch", "openSort", "fmtFilter", "setFilter", 'data-act="view"', "data-act=view")):
        if la(p, "[data-act=srchClose]") and not la(p, "#sheet.on"): _lclick(_loc(p, "[data-act=srchClose]").first); p.wait_for_timeout(250); dedans(p)   # l'étagère est sous la recherche
        if la(p, s): return s
    if NAVC(s): syn(p, "goHome"); return ""                     # la barre du bas n'est pas sur les pages de « Moi »
    if "tab-profile" in s: syn(p, "goHome"); return s
    if re.search(r"openAdd|tab-wish|tab-search|shareNew", s) or s.startswith("nav ") and "#app" not in s:   # Chercher et les pages de « Moi » n'ont pas la barre du bas : on les ferme
        if la(p, "[data-act=srchClose]"): _lclick(_loc(p, "[data-act=srchClose]").first); p.wait_for_timeout(200)
        if not la(p, s): syn(p, "goHome")
        return s
    if re.search(r"hubGo.?\]\[data-v=.?(settings|stats|trophies|lists|goals|lent|profile)", s) and not la(p, "[data-act=editProfile]"):   # ces pages partent de « Moi »
        syn(p, "goHome"); _lclick(_loc(p, "#tab-profile")); p.wait_for_timeout(300); return s
    if any(x in s for x in ("favPick", "favEdit", ".favs")):     # mes 4 préférés se choisissent dans « Modifier mon profil »
        if not la(p, "[data-act=editProfile]"): syn(p, "goHome"); _lclick(_loc(p, "#tab-profile"))
        _lclick(_loc(p, "[data-act=editProfile]").first); p.wait_for_timeout(300); return "" if "favEdit" in s else re.sub(r"^#app ", "#sheet ", s)
    if s.startswith(".tgrid") and la(p, "#app [data-act=hubGo][data-v=trophies]"): _lclick(_loc(p, "#app [data-act=hubGo][data-v=trophies]")); p.wait_for_timeout(300); return s
    if "goGroup" in s or "goSet" in s: suite(p)
    c = _loc(p, s)
    if not c.count() and la(p, "[data-act=resMine]") and re.search(r"#results|addEl|gAdd|mAddF|bookAdd|lgAddR|fgAddR|obAddR", s): _lclick(_loc(p, "[data-act=resMine]").first); p.wait_for_timeout(150); c = _loc(p, s)   # ce que j'ai déjà est replié en bas
    if la(p, s): return s
    if c.count() and p.evaluate("e=>!!e.closest('.res')", c.first.element_handle()):   # le format se choisit après « Je l'ai »
        h = c.first.locator('xpath=ancestor::*[contains(@class,"res")][1]//button[@data-act="resHave"]')
        if h.count(): _lclick(h.first); p.wait_for_timeout(120); return s
    if any(x in s for x in ('data-act="view"', "data-act=view", "toggleSearch", "setFilter", "fmtFilter", "boxFilter", "plcFilter", "wuSet", "wpTog")) or s.startswith(".counter"):
        if la(p, "[data-act=openSort]") and not la(p, "#sheet.on [data-act=setSort]"): _lclick(_loc(p, "[data-act=openSort]").first); p.wait_for_timeout(350)
        s = re.sub(r"^(#app|\.viewchips|#cbody|\.counters?|\.chips|nav)\b(?=[\s\[])\s*", "", s); s = s if s.startswith("#sheet") else "#sheet " + s
        if la(p, s): return s
    for a, b in (("#sheet ", "#app "), ("#app ", "#sheet ")):    # la recherche est une page, la fiche un panneau
        if s0.startswith(a) and la(p, b + s0[len(a):]): return b + s0[len(a):]
    return s0
def suite(p):
    """Chiffres : les détails sont derrière un bouton."""
    if la(p, "[data-act=stMore]"): _lclick(_loc(p, "[data-act=stMore]").first); p.wait_for_timeout(200)
def apres(p, s):
    if 'data-v="stats"' in s or "data-v=stats" in s: suite(p)
    if NAVC(s): dedans(p)
    if "deckBack" in s:                                         # classeur ouvert depuis Chercher : on y revient, puis on ferme
        p.wait_for_timeout(120)
        if la(p, "[data-act=srchClose]"): _lclick(_loc(p, "[data-act=srchClose]").first); p.wait_for_timeout(200)
        dedans(p)
def range_(p, s, t):
    """Le détour par « Ranger autrement » se referme derrière lui, comme on le ferait du doigt."""
    if t != s and t.startswith("#sheet ") and not s.startswith("#sheet") and la(p, "#sheet.on [data-act=setSort], #sheet.on [data-act=setGsort], #sheet.on [data-act=setFilter]"): p.evaluate("document.querySelector('#backdrop').click()"); p.wait_for_timeout(250)
def click(self, s, **k):
    s = nom(s); t = trajet(self, s)
    if DIRE and t != s: print("    chemin :", s, "→", t or "déjà là")
    if t: _click(self, t, **k); range_(self, s, t)
    apres(self, s)
def fill(self, s, v, **k):
    s = nom(s)
    if s == "#gq" and not la(self, s): syn(self, "tab", "search")
    _fill(self, s, v, **k)
def selecteur(l):
    m = re.match(r"^(.*?)(?: >> nth=\d+)?$", l._impl_obj._selector); return m.group(1)
def lclick(self, **k):
    s = selecteur(self); p = self.page
    if not s or " >> " in s or s.startswith("internal"): return _lclick(self, **k)
    n = self._impl_obj._selector[len(s):]; t = trajet(p, s)
    if DIRE and t != s: print("    chemin :", s, "→", t or "déjà là")
    if t == s: _lclick(self if n or _loc(p, s).count() < 2 else _loc(p, s).first, **k)
    elif t: _lclick(_loc(p, t).first if "nth=0" in n or not n else _loc(p, t + n), **k); range_(p, s, t)
    apres(p, s)
def lfill(self, v, **k):
    if selecteur(self) == "#gq" and not la(self.page, "#gq"): syn(self.page, "tab", "search")
    return _lfill(self, v, **k)
def attend(self, s, **k):
    r = _wait(self, nom(s), **k)
    if ".hero" in s and k.get("state") != "detached": dedans(self)
    return r
def ou(p, s):
    """« Ajouter par le nom » était un panneau, c'est maintenant la page Chercher : on lit au bon endroit."""
    s = nom(s)
    if s.startswith("#sheet") and not _loc(p, "#sheet.on").count() and _loc(p, "#app .spage").count(): return "#app" + s[6:]
    return s
def renomme(n):
    f = getattr(Page, n); g = ou if n in ("inner_text", "text_content", "inner_html", "eval_on_selector", "eval_on_selector_all", "query_selector", "query_selector_all", "locator") else lambda p, s: nom(s)
    lu = n in ("inner_text", "text_content", "eval_on_selector")
    setattr(Page, n, lambda self, s, *a, **k: (lambda r: r.replace("\u00a0", " ") if lu and isinstance(r, str) else r)(f(self, g(self, s), *a, **k)))   # espaces insécables des titres
_eval = Page.evaluate
def evalue(self, e, *a, **k):
    if isinstance(e, str) and ".click()" in e and "createElement" not in e and re.search(r"querySelector\(s\)|data-act=.{0,3}(view|toggleSearch|openSort)", e): e = e.replace("document.querySelector(", "window.__qs(")
    r = _eval(self, e, *a, **k)
    if isinstance(e, str) and "#tab-collection" in e and "click()" in e: self.wait_for_timeout(120); dedans(self)
    if isinstance(e, str) and "#backdrop" in e and "click()" in e and "createElement" not in e and _loc(self, "[data-act=srchClose]").count(): self.wait_for_timeout(80); syn(self, "srchClose"); _eval(self, "document.querySelector('#backdrop').click()"); self.wait_for_timeout(150)   # fermer l'ajout ramène là d'où on vient
    return r
Page.evaluate = evalue
for n in ("locator", "query_selector", "query_selector_all", "inner_text", "text_content", "inner_html", "get_attribute", "input_value", "is_visible", "is_checked", "eval_on_selector", "eval_on_selector_all", "focus", "press", "type", "hover", "dispatch_event", "set_input_files", "select_option"): renomme(n)
Page.click, Page.fill, Page.wait_for_selector, Locator.click, Locator.fill = click, fill, attend, lclick, lfill
def sans():
    """Suites de la 2.0 : aucun détour, on touche ce qui est à l'écran."""
    ACCUEIL[0] = True; Page.click, Page.fill, Page.wait_for_selector, Locator.click, Locator.fill, Page.evaluate = _click, _fill, _wait, _lclick, _lfill, _eval
