"""Précieux 1.19 — scan des cartes : fausse caméra (vidéo d'une carte posée sur une table, de biais), signatures calculées avec le vrai code, sans réseau."""
import sys, os, json, subprocess, tempfile, zipfile, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
import cartes_commun as cc
from cartes_commun import *
import commun
D = tempfile.mkdtemp(); R = np.random.default_rng(5); Z = zipfile.ZipFile(ROOT + "/tests/catalogue18.zip"); NAMES = set(Z.namelist()); LOCK = threading.Lock(); EXTRA = {}
# 60 cartes au dessin inventé (cadre jaune, illustration, texte), comme de vraies cartes d'un même jeu
def carte(k):
    r = np.random.default_rng(1000 + k); im = np.full((616, 441, 3), (60, 200, 235), np.uint8); im[22:594, 20:421] = r.integers(90, 235, 3); art = cv2.resize(r.integers(0, 255, (7, 6, 3), np.uint8), (361, 250), interpolation=cv2.INTER_CUBIC); im[70:320, 40:401] = art
    for _ in range(4): cv2.circle(im, (int(r.integers(70, 370)), int(r.integers(100, 290))), int(r.integers(15, 60)), tuple(int(x) for x in r.integers(0, 255, 3)), -1)
    for i in range(7): cv2.putText(im, "attaque %d" % r.integers(999999), (45, 370 + i * 30), 0, .7, (30, 30, 30), 2)
    return im
C = [carte(k) for k in range(60)]; f = json.loads(Z.read("s/pokemon/sv03.5.json"))["c"][:60]; np.concatenate([cv2.resize(c, (245, 342), interpolation=cv2.INTER_AREA)[:, :, [2, 1, 0]].reshape(-1) for c in C[:59]]).tofile(D + "/c.raw")
NODE = """import fs from 'fs';const {describe,DIM,SIG}=await import(process.argv[2]);const D=process.argv[3],b=fs.readFileSync(D+'/c.raw'),w=245,h=342,n=b.length/(w*h*3),R=[];for(let k=0;k<n;k++){const a=new Uint8ClampedArray(w*h*4);for(let i=0;i<w*h;i++)for(let c=0;c<3;c++)a[i*4+c]=b[(k*w*h+i)*3+c];R.push(describe({data:a,width:w,height:h},[[0,0],[w,0],[w,h],[0,h]]))}
const m=Array(DIM).fill(0),s=Array(DIM).fill(0);R.forEach(r=>r.forEach((x,i)=>m[i]+=x/n));R.forEach(r=>r.forEach((x,i)=>s[i]+=(x-m[i])**2/n));const S=s.map(Math.sqrt);fs.writeFileSync(D+'/norme.json',JSON.stringify({sig:SIG,dim:DIM,m,s:S}));
fs.writeFileSync(D+'/b.bin',Buffer.concat(R.map(r=>{const o=[...r].map((x,i)=>(x-m[i])/S[i]),k=508/Math.hypot(...o);return Buffer.from(Int8Array.from(o,x=>Math.max(-127,Math.min(127,Math.round(x*k)))).buffer)})));console.log(DIM,SIG)"""
open(D + "/n.mjs", "w").write(NODE); DIM, SIG = map(int, subprocess.check_output(["node", D + "/n.mjs", ROOT + "/carte-vue.js", D], text=True).split())
I = json.loads(Z.read("index.json")); [g.update(v="abc") for g in I["games"] if g["k"] == "pokemon"]; EXTRA["index.json"] = json.dumps(I); EXTRA["v/norme.json"] = open(D + "/norme.json").read(); EXTRA["v/pokemon.bin"] = open(D + "/b.bin", "rb").read()
# la carte n° 12 a la même image dans deux séries : l'appli doit demander laquelle
B = EXTRA["v/pokemon.bin"]; EXTRA["v/pokemon.bin"] = B + B[12 * DIM:13 * DIM]; b1 = json.loads(Z.read("s/pokemon/base1.json")); nom = f[12][2]; b1["c"][0][2] = nom; EXTRA["s/pokemon/base1.json"] = json.dumps(b1)
EXTRA["v/pokemon.json"] = json.dumps({"sig": SIG, "dim": DIM, "s": ["sv03.5", "base1"], "k": "\n".join([f"0\t{c[0]}\t{c[3]}" for c in f[:59]] + [f"1\t{b1['c'][0][0]}\tx"])})
CALLS = []
def cata(route):
    if cc.DOWN["on"]: return route.abort()
    k = re.sub(r"^.*?(catalogue|[0-9a-f]{40})/", "", route.request.url).split("?")[0]; CALLS.append(k)
    with LOCK: body = EXTRA.get(k) or (Z.read(k) if k in NAMES else None)
    route.fulfill(status=200, content_type="application/json", body=body, headers=CORS) if body is not None else route.fulfill(status=404, body="", headers=CORS)
cc.cata = cata
# Vidéo de la fausse caméra : table, carte 5 (de biais), table, carte 12, table, carte 59 (inconnue du catalogue), table, carte 5 encore
W, H = 960, 720
def scene(k, t):
    g = np.zeros((H, W, 3), np.uint8); x = np.arange(W); g[:] = (np.stack([70 + 18 * np.sin(x / 23), 95 + 18 * np.sin(x / 23), 130 + 20 * np.sin(x / 23)], 1)).astype(np.uint8)
    if k is not None:
        c = C[k]; h, w = c.shape[:2]; cx, cy, hh = W / 2 + 14 * math.sin(t), H / 2 + 10 * math.cos(t), 470; ww = hh * 63 / 88; a = .07 * math.sin(t * .7 + k); q = []
        for u, v, p in ((-.5, -.5, 12), (.5, -.5, -8), (.5, .5, 6), (-.5, .5, -10)): X, Y = u * ww + p, v * hh + p * .6; q.append([cx + X * math.cos(a) - Y * math.sin(a), cy + X * math.sin(a) + Y * math.cos(a)])
        M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32(q)); wp = cv2.warpPerspective(c, M, (W, H), flags=cv2.INTER_AREA); mk = cv2.warpPerspective(np.full((h, w), 255, np.uint8), M, (W, H)); g[mk > 127] = wp[mk > 127]
    g = cv2.GaussianBlur(g, (3, 3), 0).astype(np.int16); l = (np.linspace(.8, 1.08, W)[None, :, None]); g = np.clip(g * l + R.normal(0, 5, g.shape), 0, 255).astype(np.uint8); return g
SEQ = [(None, 1), (5, 5), (None, 2), (12, 5), (None, 2), (59, 4), (None, 2), (5, 4), (None, 30)]; FPS = 5
with open(D + "/cam.y4m", "wb") as o:
    o.write(f"YUV4MPEG2 W{W} H{H} F{FPS}:1 Ip A1:1 C420jpeg\n".encode()); n = 0
    for k, d in SEQ:
        for i in range(d * FPS):
            if k is None and i > 2: fr = last
            else: fr = last = cv2.cvtColor(scene(k, n / FPS), cv2.COLOR_BGR2YUV_I420).tobytes()
            o.write(b"FRAME\n" + fr); n += 1
with sync_playwright() as p:
    br = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", f"--use-file-for-fake-video-capture={D}/cam.y4m"]); page = ouvrir(br, cp(BASE)); w = page.wait_for_timeout; T = lambda s="#app": page.inner_text(s); tap = lambda s: page.locator(s).first.click()
    K = lambda: {i: s for i, s in page.evaluate("JSON.parse(JSON.stringify(window.__FAKEDB.series))").items() if s.get("universe") == "cards"}; got = lambda: [c["t"] for s in K().values() for c in s["cards"].values() if c.get("o")]
    tap('[data-act="openAdd"]'); w(300); ok(page.locator("#sheet #scanCode").count() == 1 and "Par le nom" in T("#sheet") and "Photo" in T("#sheet"), "Ajouter : le scanner tout de suite, le nom et la photo à un doigt"); SHOTS and page.screenshot(path=f"{SHOTS}/d1.png")
    tap('[data-act="scanAdd"]'); w(300); ok("chainT" in page.inner_html("#sheet") and "Ajout direct" in T("#sheet"), "un seul scanner pour tout")
    def attend(f, s=25):
        for _ in range(s * 5):
            if f(): return True
            w(200)
        return False
    ok(attend(lambda: f[5][2] in T("#cscan")), f"carte filmée de biais : reconnue ({f[5][2]})"); SHOTS and page.screenshot(path=f"{SHOTS}/d2.png"); ok(got() == [f[5][2]] and "1 carte ajoutée" in T("#cscan"), "ajoutée toute seule dans la série 151"); w(1500); ok(T("#cscan").count(f[5][2]) == 1, "restée devant la caméra : comptée une fois")
    ok(attend(lambda: "Laquelle ?" in T("#cscan")), "même image dans deux séries : « Laquelle ? »"); ok(len(got()) == 1 and page.locator('#cscan [data-act="vPick"]').count() == 2, "rien n'est ajouté sans mon choix"); SHOTS and page.screenshot(path=f"{SHOTS}/d3.png"); tap('#cscan [data-act="vPick"]'); w(400); ok(len(got()) == 2 and nom in got(), "un toucher : la bonne")
    n = len(got()); ok(attend(lambda: "Tu l'as déjà" in T("#cscan"), 25), "déjà à moi : signalé, pas ajouté en double"); ok(len(got()) == n, f"carte inconnue du catalogue : aucune fausse carte ajoutée {got()}"); ok(page.locator('#cscan .cscan.had [data-act]:not([data-act="vOpen"])').count() == 0 and page.locator('#cscan .cscan.had').count() >= 1, "déjà à moi : juste écrit, aucun bouton")
    page.locator("#cscan .cscan", has_text=nom).locator('[data-act="vBad"]').click(); w(400); ok(got() == [f[5][2]], "Annuler : la carte repart"); page.locator("#cscan .tap").first.click(); w(500); ok("Retour au scan" in T("#sheet"), "toucher la carte : sa fiche"); tap('[data-act="cardBack"]'); w(500); ok(page.locator("#scanVideo").count() == 1, "retour au scan")
    c1 = len([k for k in CALLS if k.startswith("v/")]); ok(c1 == 3, f"signatures téléchargées une seule fois ({c1} fichiers)")
    page.set_input_files("#scanFile", files=[{"name": "c.jpg", "mimeType": "image/jpeg", "buffer": cv2.imencode(".jpg", scene(20, 1)[:, 210:750])[1].tobytes()}]); ok(attend(lambda: f[20][2] in T("#cscan"), 10), "photo d'une carte : reconnue aussi")
    tap("#chainT"); w(200); page.set_input_files("#scanFile", files=[{"name": "c.jpg", "mimeType": "image/jpeg", "buffer": cv2.imencode(".jpg", scene(30, 2)[:, 210:750])[1].tobytes()}]); ok(attend(lambda: "C'est celle-ci ?" in T("#cscan"), 10) and f[30][2] not in got(), "ajout direct éteint : elle demande d'abord"); tap('[data-act="vNo"]'); w(200); tap("#chainT")
    ok(page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), "rien ne déborde"); ok(not page.errs, "aucune erreur " + str(page.errs[:3])); br.close()
print("OK", commun.n_ok, "vérifications")
