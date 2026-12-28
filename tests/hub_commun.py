"""Outils des tests de la v1.29 (socle commun) : la démo des neuf collections, base et réseau simulés."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import *
import time, datetime
T = int(time.time() * 1000); J1 = 864e5; DJ = json.load(open(ROOT + "/demo.json")); U9 = ["films", "games", "boards", "music", "lego", "figs", "objects", "books", "cards"]; U8 = U9[:-1]
MOI = {k: T for k in "v13 v18 v19 v110 v113 v116 v118 v123 v1231 v124 v125 v126 v127 v128 v129 v200".split()}; de = lambda e: e.get("universe", "films")
def base(u="films", vide=False, meta=None, **k):
    d = {c: {} if vide else cp(as_d(DJ[c])) for c in ("series", "elements", "editions", "copies", "covers")}; d["meta"] = {"settings": {"id": "settings", "tmdbKey": "k", "lastBackup": T, "lastExport": T, "uni": u, "wv": "list", **MOI, **k}, "info": {"id": "info", "transferredAt": T}, **(meta or {})}; d["backups"] = {}; d["backupParts"] = {}; return d
db = lambda pg, c=None: pg.evaluate("c=>JSON.parse(JSON.stringify(c?window.__FAKEDB[c]:window.__FAKEDB))", c)
def do(pg, a, v="", id=None, w=350): pg.evaluate("([a,v,i])=>{const b=document.createElement('button');b.dataset.act=a;b.dataset.v=v;b.dataset.id=i===null?v:i;document.body.append(b);b.click();b.remove()}", [a, v, id]); pg.wait_for_timeout(w)
def act(pg, a, x="", w=350): pg.locator(f'#sheet [data-act="{a}"]{x}').first.click(timeout=8000); pg.wait_for_timeout(w)
def tap(pg, s, w=350): pg.locator(s).first.click(timeout=8000); pg.wait_for_timeout(w)
def page(pg, v, w=350):
    do(pg, "hubGo", v, w=w)
    if v == "stats": chemins.suite(pg)
def univers(pg, s="#gbody"):   # les collections présentes dans les résultats
    D = db(pg, "elements"); return {("cards" if "|" in (i or "") or a == "cardOpen" else de(D.get(i) or {})) for a, i in pg.eval_on_selector_all(s + " .tmain", "l => l.map(b => [b.dataset.act, b.dataset.id])")}
def ferme(pg): pg.evaluate("document.querySelector('#backdrop').click()"); pg.wait_for_timeout(250)
txt = lambda pg, s="#sheet": pg.inner_text(s).replace("\xa0", " ").replace("\u202f", " ")
def propre(pg, m): ok(not pg.errs and not pg.evaluate("window.__FAKE_REJECTS||0"), f"{m} : aucune erreur, aucune écriture refusée {pg.errs[:2]}")
def ouvre_nav(br, o, w=1800, l=390, h=844, avant=None): pg = session(br, o, w=l, h=h, avant=avant); pg.dial = []; pg.on("dialog", lambda d: pg.dial.append(d.message)); pg.wait_for_timeout(w); return pg
def possede(o): return {i for c in o["copies"].values() for i in (o["editions"].get(c["editionId"], {}).get("items") or [c["elementId"]])}
def cartes(o): return [(s, i, c) for s, x in o["series"].items() if de(x) == "cards" for i, c in x.get("cards", {}).items()]
def envie(o, u, **k):
    """Une envie dans la collection u : une fiche que je n'ai pas. Renvoie sa clé."""
    if u == "cards": s, i, c = next((s, i, c) for s, i, c in cartes(o) if c.get("o") and not c.get("z")); n = dict(c); n.pop("o"); n.update(w=1, **k); o["series"][s]["cards"]["zz" + i] = {**n, "n": "999", "t": "Carte voulue"}; return f"k:{s}|zz{i}"
    p = possede(o); e = next((e for i, e in o["elements"].items() if de(e) == u and i not in p), None)
    if not e: m = next(e for i, e in o["elements"].items() if de(e) == u and i in p); i = "voulu_" + u; e = o["elements"][i] = {**cp(m), "id": i, "title": "Objet voulu " + u, "cat": "", "rg": None, "tmdbId": None, "igdbId": None, "num": "", "rating": 0, "done": False, "doneAt": None}
    e.update(wish=True, note="", rating=0, done=False, **k); return e["id"]
def fiche(pg, key):   # ouvre la fiche d'une chose, comme un toucher sur son image
    if key.startswith("k:"): s, i = key[2:].split("|"); do(pg, "cardOpen", i, s)
    else: do(pg, "openEl", "", key)
# v2.3 : ce que les jeux de société branchés ont le droit de changer (vérifié en détail par test_230) ; tout le reste des anciennes garanties tient toujours
F23 = {"bgg.svg", "LICENCES-tiers.txt", "relais/worker.js", "relais/worker.min.js"}
L23 = lambda l: bool(re.search(r"warmUpc|const bgVia = |/lookup\?ean=|function upcVote", l))
SW23 = lambda w: w.replace(', "./bgg.svg"', "").replace('/^\\/(cover|bimg)\\//.test(url.pathname)', 'url.pathname.startsWith("/cover/")')
