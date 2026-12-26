"""v1.28 : le VRAI SDK Firebase (fb-10.14.1-2.js), face à un petit serveur Firestore local (firestore_sim.mjs). Rien de simulé entre l'appli et le réseau :
file d'attente hors réseau, base du téléphone, reprise, refus. Seule la connexion au compte est imitée. Ce n'est PAS la vraie base de Mathieu, ni un vrai iPhone."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import *
import commun, time, tempfile, shutil, subprocess, urllib.request
FP = int(os.environ.get("FPORT", str(PORT + 700))); U = f"http://127.0.0.1:{FP}"
b64 = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip("=")
def jwt(u): n = int(time.time()); return b64({"alg": "none"}) + "." + b64({"user_id": u, "sub": u, "iat": n, "exp": n + 3600, "email": u + "@b.fr", "auth_time": n, "firebase": {"sign_in_provider": "password", "identities": {}}}) + ".x"
def ident(r):
    u = r.request.url; J = lambda o: r.fulfill(status=200, content_type="application/json", body=json.dumps(o), headers=CORS); b = r.request.post_data or ""
    who = re.search(r'"email":"(\w+)@', b); who = who and who[1] or (re.search(r"refresh_token=r(\w+)", b) or [0, None])[1]
    if "lookup" in u: t = re.search(r'"idToken":"[^.]+\.([^.]+)\.', b); who = json.loads(base64.urlsafe_b64decode(t[1] + "==="))["sub"]; return J({"users": [{"localId": who, "email": who + "@b.fr"}]})
    if "signIn" in u or "signUp" in u: return J({"localId": who, "email": who + "@b.fr", "idToken": jwt(who), "refreshToken": "r" + who, "expiresIn": "3600"})
    if "securetoken" in u: return J({"id_token": jwt(who), "access_token": jwt(who), "refresh_token": "r" + who, "expires_in": "3600", "user_id": who})
    return J({})
def lance(repo=ROOT): p = subprocess.Popen(["node", ROOT + "/tests/firestore_sim.mjs", str(FP), repo], stdout=subprocess.PIPE); p.stdout.readline(); return p
def rq(k, body=None): return json.loads(urllib.request.urlopen(urllib.request.Request(f"{U}/__/{k}", data=json.dumps(body).encode() if body is not None else None), timeout=60).read())
etat = lambda: rq("etat")
def pose(db, u="u1"):
    L = [{"path": f"users/{u}/{c}/{i}", "data": x} for c, m in db.items() for i, x in m.items()]; [rq("pose", L[i:i + 100]) for i in range(0, len(L), 100)]
def docs(c, u="u1"): return {k.split("/")[-1]: v for k, v in rq("docs?col=" + c).items() if k.startswith(f"users/{u}/")}
class Tel:
    """Un téléphone : son propre stockage, qui reste quand on ferme l'appli."""
    def __init__(s, pw, nom="u1", sw="block"): s.pw, s.nom, s.d, s.ctx, s.net, s.sw = pw, nom, tempfile.mkdtemp(), None, True, sw   # sw="allow" : avec le vrai sw.js
    def ouvre(s, attend=2500, connexion=None, page="index.html"):
        s.ctx = s.pw.chromium.launch_persistent_context(s.d, viewport={"width": 390, "height": 844}, service_workers=s.sw, accept_downloads=True); s.p = p = s.ctx.pages[0]; p.errs = []; p.dial = []; p.on("pageerror", lambda e: p.errs.append(str(e))); p.on("dialog", lambda x: (p.dial.append(x.message), x.accept()))
        s.ctx.route(re.compile(r"^https://"), lambda r: ident(r) if s.net and re.search("identitytoolkit|securetoken", r.request.url) else r.abort())
        p.goto(f"{U}/{page}"); p.wait_for_selector("#email, #app .hero", timeout=40000)
        if p.query_selector("#email"): p.fill("#email", (connexion or s.nom) + "@b.fr"); p.fill("#pw", "secret1"); p.click("[data-act=signIn]")
        try: p.wait_for_selector("#app .hero", timeout=int(os.environ.get("TMO", 60000)))
        except Exception: p.screenshot(path="/tmp/bloque.png"); raise SystemExit("ÉCHEC : l'appli ne s'ouvre pas : " + p.inner_text("body")[:300] + str(p.errs) + str(etat()))
        p.wait_for_timeout(attend); return p
    def ferme(s): s.ctx.close(); s.ctx = None
    def fin(s): s.ctx and s.ctx.close(); shutil.rmtree(s.d, ignore_errors=True)
def ferme(p): p.evaluate("document.querySelector('#backdrop').click()"); p.wait_for_timeout(300)
def act(p, a, x="", w=450): p.locator(f'#sheet [data-act="{a}"]{x}').first.click(); p.wait_for_timeout(w)
def uni(p, u): p.click("[data-act=uniSheet]"); p.wait_for_timeout(350); act(p, "setUni", f'[data-v="{u}"]', 600)
def nombre(p, u): p.click("[data-act=uniSheet]"); p.wait_for_timeout(350); t = p.inner_text(f'#sheet [data-act=setUni][data-v={u}] .val'); ferme(p); return int(re.match(r"\d+", t.replace("\u202f", "").replace("\xa0", ""))[0])
def objet(p, nom, photos=()):
    p.click("[data-act=openAdd]"); p.wait_for_timeout(300); act(p, "manualAdd"); act(p, "addOnly", '[data-v="objects"]'); act(p, "obNew")
    if photos: p.set_input_files("#objMany", list(photos)); p.wait_for_timeout(900)
    p.fill('#sheet [data-ok="title"]', nom); p.wait_for_timeout(250); act(p, "obOk", '[data-v=""]', 700); ferme(p)
def liste(p, noms):
    p.click("[data-act=openAdd]"); p.wait_for_timeout(300); act(p, "manualAdd"); act(p, "addOnly", '[data-v="objects"]'); act(p, "obList"); p.fill("#olT", "\n".join(noms)); p.wait_for_timeout(1000)
def reglages(p, quoi=None):
    if p.query_selector("#tab-profile"): p.click("#tab-profile"); p.wait_for_timeout(400); p.click('#app [data-act=hubGo][data-v=settings]'); p.wait_for_timeout(400)
    else: p.evaluate("document.querySelector('.hero .hbtn').click()"); p.wait_for_timeout(400); p.click('#app [data-act=tab][data-v=settings]'); p.wait_for_timeout(400)   # avant la 1.29
    if quoi: p.click(f'#app [data-act={quoi}]'); p.wait_for_timeout(500)
def image(i, w=900, h=1200):   # une vraie photo JPEG, différente à chaque fois
    import numpy as np, cv2; r = np.random.default_rng(i); im = np.zeros((h, w, 3), np.float32)
    for k, a in ((4, 90), (14, 45), (60, 20), (300, 10)): im += cv2.resize(r.standard_normal((k + 2, k + 2, 3)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * a
    return {"name": f"p{i}.jpg", "mimeType": "image/jpeg", "buffer": cv2.imencode(".jpg", np.clip(im + 118, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()}
vues = lambda p, s="#app .c3 img": p.evaluate("s=>[...document.querySelectorAll(s)].filter(i=>i.complete&&i.naturalWidth>1).length", s)
