"""Outils des tests de musique : MusicBrainz et Cover Art Archive simulés, avec la même forme de réponse que les vrais sites (relevée le 25 déc. 2026)."""
from commun import *
import time, hashlib
NOW = int(time.time() * 1000); DAY = 864e5
MLOG = []; MODE = {"busy": 0, "down": False, "slow": 0, "bad": False}; NOCOV = set(); COVLOG = []
uid_ = lambda s: (lambda h: f"{h[:8]}-{h[8:12]}-4{h[13:16]}-a{h[17:20]}-{h[20:32]}")(hashlib.md5(s.encode()).hexdigest())
VARIOUS = "89ad4ac3-39f7-470e-963a-56509c546377"
A = {}      # artiste : nom → { id, dis, co, aliases, rel }
def art(name, dis="", co="", alias=(), rel=()): A[name] = {"id": VARIOUS if name == "Various Artists" else uid_("a" + name), "name": name, "disambiguation": dis, "country": co, "aliases": [{"name": x} for x in alias], "rel": rel}; return A[name]["id"]
G = {}      # album : clé → groupe de sorties
R = []      # éditions
def credit(l): return [{"name": n, "joinphrase": (" & " if i < len(l) - 1 else ""), "artist": {"id": A[n]["id"], "name": n, "sort-name": n, "disambiguation": A[n]["disambiguation"]}} for i, n in enumerate(l)]
def alb(key, title, who, date, typ="Album", sec=(), count=None, genres=(), inc=()):
    G[key] = {"id": uid_("g" + key), "title": title, "primary-type": typ, "secondary-types": list(sec), "first-release-date": date, "artist-credit": credit(who if isinstance(who, list) else [who]), "disambiguation": "", "_n": count, "genres": [{"name": g, "count": n} for g, n in genres], "_inc": list(inc)}
for _i in range(130): art(f"Groupe {_i}"); alb(f"leg{_i}", "Legend", f"Groupe {_i}", "2015")   # un mot courant : le bon album n'est pas dans les 100 premières réponses
art("Bob Marley & The Wailers", "", "JM"); alb("marley", "Legend: The Best of Bob Marley and The Wailers", "Bob Marley & The Wailers", "1984-05-08", sec=["Compilation"], count=76); art("Legend", "Mickey Jupp's soul band"); art("Metallica", "", "US"); alb("metal", "Metallica", "Metallica", "1991-08-12", count=59); G["metal"]["_al"] = "the black album"; art("Prince"); alb("blackp", "The Black Album", "Prince", "1994", count=2)
def rel(key, fmt, date="", co="", ean="", lab="", cat="", status="Official", dis="", front=True, tracks=0, title=None, pack="Jewel Case"):
    f = fmt if isinstance(fmt, list) else [fmt]; g = G[key]
    R.append({"_g": key, "id": uid_(f"r{len(R)}"), "title": title or g["title"], "status": status, "date": date, "country": co, "barcode": ean, "disambiguation": dis, "packaging": pack, "artist-credit": g["artist-credit"], "label-info": [{"catalog-number": cat, "label": {"name": lab}}] if lab or cat else [],
              "media": [{"format": x, "position": i + 1, "track-count": tracks or 10, "tracks": [{"number": str(k + 1), "position": k + 1, "title": TR.get(key, {}).get(k, f"Titre {i + 1}.{k + 1}"), "length": 200000 + k * 1000, "recording": {"length": 1}} for k in range(tracks or 10)]} for i, x in enumerate(f)], "cover-art-archive": {"front": front, "artwork": front, "count": 1 if front else 0}})
    return R[-1]["id"]
TR = {"dsotm": {0: "Speak to Me", 5: "Money"}, "ram": {4: "Get Lucky"}, "civ": {1: "L'Odeur de l'essence"}}
art("Pink Floyd", "", "GB", rel=[("member of band", "Roger Waters"), ("member of band", "David Gilmour"), ("tribute", "Personne")]); art("Roger Waters"); art("David Gilmour"); art("Personne")
art("Daft Punk", "French electronic music duo", "FR"); art("Orelsan", "French rapper", "FR", alias=["Aurélien Cotentin"], rel=[("member of band", "Casseurs Flowters")]); art("Casseurs Flowters", "", "FR"); art("Nirvana", "1980s–1990s US grunge band", "US"); art("Nirvana UK", "60s band from the UK", "GB")
art("Michael Jackson", "“King of Pop”", "US"); art("Augustus Pablo"); art("Various Artists"); art("Hans Zimmer", "composer", "DE"); art("Jay-Z"); art("Kanye West"); art("The Clash", "", "GB"); art("Vitamin String Quartet"); art("Megadeth"); art("Jul", "", "FR"); art("Alpha Blondy"); art("The Wailers"); art("Björk", "", "IS"); art("Les Négresses vertes", "", "FR"); art("Quinton Sung")
for k, t, d in [("piper", "The Piper at the Gates of Dawn", "1967-08-05"), ("saucer", "A Saucerful of Secrets", "1968-06-29"), ("umma", "Ummagumma", "1969-10-25"), ("atom", "Atom Heart Mother", "1970-10-10"), ("meddle", "Meddle", "1971-10-30"), ("dsotm", "The Dark Side of the Moon", "1973-03-24"), ("wywh", "Wish You Were Here", "1975-09-12"), ("animals", "Animals", "1977-01-23"), ("wall", "The Wall", "1979-11-30"), ("final", "The Final Cut", "1983-03-21"), ("lapse", "A Momentary Lapse of Reason", "1987-09-07"), ("division", "The Division Bell", "1994-03-28"), ("endless", "The Endless River", "2014-11-07")]: alb(k, t, "Pink Floyd", d, genres=[("progressive rock", 20), ("psychedelic rock", 9), ("ambient", 1)])
alb("more", "More", "Pink Floyd", "1969-06-13", sec=["Soundtrack"]); alb("pulse", "Pulse", "Pink Floyd", "1995-05-29", sec=["Live"]); alb("works", "Works", "Pink Floyd", "1983", sec=["Compilation"]); alb("ohby", "Oh by the Way", "Pink Floyd", "2007-12-10", sec=["Compilation"], inc=["piper", "saucer", "umma", "atom", "meddle", "dsotm", "wywh", "animals", "wall", "final", "lapse", "division", "more"])
for k, t, d in [("home", "Homework", "1997-01-20"), ("disc", "Discovery", "2001-02-26"), ("human", "Human After All", "2005-03-01"), ("ram", "Random Access Memories", "2013-05-17"), ("unch", "Daft Punk - Unchained", "2015")]: alb(k, t, "Daft Punk", d, count={"disc": 25, "ram": 19, "home": 20}.get(k), genres=[("french house", 12), ("electronic", 10), ("disco", 3)])
alb("alive", "Alive 2007", "Daft Punk", "2007-11-19", sec=["Live"]); alb("tron", "Tron: Legacy", "Daft Punk", "2010-12-06", sec=["Soundtrack"]); alb("dpfut", "Un album à venir", "Daft Punk", "2099-01-01")
for k, t, d in [("perdu", "Perdu d’avance", "2009-02-16"), ("chant", "Le Chant des sirènes", "2011-09-26"), ("fete", "La fête est finie", "2017-10-20"), ("civ", "Civilisation", "2021-11-19"), ("fuite", "La Fuite en avant", "2025-11-07")]: alb(k, t, "Orelsan", d, genres=[("hip hop", 5), ("french hip hop", 3)])
alb("civbox", "Civilisation II", "Kanye West", "2021"); alb("wtt", "Watch the Throne", ["Jay-Z", "Kanye West"], "2011-08-08"); alb("nm", "Nevermind", "Nirvana", "1991-09-24", count=100, genres=[("grunge", 30), ("rock", 9)]); alb("grunge", "Grunge Is Dead", "Nirvana", "1994", sec=["Compilation"]); alb("wood", "1999-07-25: Woodstock '99", "Megadeth", "1999", sec=["Live"])
alb("thr", "Thriller", "Michael Jackson", "1982-11-30", count=87, genres=[("pop", 20), ("r&b", 8)]); alb("thr2", "Thriller", "Augustus Pablo", "1975", count=7); alb("thrq", "The String Quartet Tribute to Thriller", "Vitamin String Quartet", "2005", count=2); alb("thrs", "Thriller", "Michael Jackson", "1983", typ="Single")
alb("zim1", "Inception", "Hans Zimmer", "2010-07-13", sec=["Soundtrack"]); alb("zim2", "Interstellar", "Hans Zimmer", "2014-11-17", sec=["Soundtrack"]); alb("zim3", "Gladiator", "Hans Zimmer", "2000-04-25", sec=["Soundtrack"]); alb("zim4", "The Best of Hans Zimmer", "Hans Zimmer", "2011")
alb("lc", "London Calling", "The Clash", "1979-12-14", genres=[("punk rock", 12), ("punk", 8), ("rock", 2)]); alb("jeru", "Jérusalem", ["Alpha Blondy", "The Wailers"], "1986"); alb("comp", "Les Tubes de l'été", "Various Artists", "1998", sec=["Compilation"]); alb("jul1", "My World", "Jul", "2015-12-04"); alb("jul2", "Rien à prouver", "Jul", "2020-12-04"); alb("jul3", "L’ovni", "Jul", "2016-12-02"); alb("jul4", "Album 2004", "Jul", "2003-01-01")
alb("debut", "Debut", "Björk", "1993-07-05"); alb("mlah", "Mlah", "Les Négresses vertes", "1988"); alb("blk", "Kind of Blue Tape", "Björk", "1995"); alb("okc", "OK Computer (8-bit)", "Quinton Sung", "2012", sec=["Remix"], count=2)
V = '12" Vinyl'
E = {"dsotm_cd": "5099902895529", "ram_lp": "0888837168618", "nm": "0720642442524", "lc": "5099749534728", "jeru": "0077774646420", "civ_cd": "3596973191922", "civ_lp": "3596973191939", "comp": "3259119800026", "dual": "3700000000011", "mix": "3700000000028", "k7": "5016958029548", "ohby": "5099951126728", "num": "0886443927087", "s7": "5099902895512", "fete": "0190295851286"}
def ck(c): d = [int(x) for x in c[:-1]]; return c[:-1] + str((10 - sum(x * (3 if i % 2 == 0 else 1) for i, x in enumerate(reversed(d))) % 10) % 10)
E = {k: ck(v) for k, v in E.items()}
rel("dsotm", "CD", "2011-09-26", "XE", E["dsotm_cd"], "EMI", "50999 028955 2 9", tracks=10); rel("dsotm", V, "1973-03-24", "GB", "", "Harvest", "SHVL 804", dis="solid blue triangle"); rel("dsotm", V, "2016-11-04", "XE", "0190295996895", "Pink Floyd Records", "PFRLP8", pack="Gatefold Cover")
rel("ram", [V, V], "2013-05-20", "XE", E["ram_lp"], "Columbia", "88883716861", tracks=7); rel("ram", [V, V], "2021", "US", E["ram_lp"], "Columbia", "88883716861", tracks=7); rel("ram", "CD", "2013-05-17", "XE", "0888837168625", "Columbia", "88883716862", tracks=13); rel("ram", "Digital Media", "2013-05-17", "XW", E["num"], "Columbia"); rel("ram", [V, V, V], "2023-05-12", "XE", "0196587787318", "Columbia", "19658778731", title="Random Access Memories (10th Anniversary Edition)")
for i in range(6): rel("nm", "CD", f"199{i}", ["US", "DE", "XE", "CA", "AU", "JP"][i], E["nm"] if i % 2 else E["nm"][1:], "DGC" if i else "Geffen", f"DGCD-2442{i}", tracks=12)
rel("nm", "Cassette", "1991-09-24", "US", E["k7"], "DGC", "DGCC-24425"); rel("grunge", "CD", "1994", "US", E["nm"], "Seattle Sounds", status="Bootleg"); rel("wood", "CD", "1999", "", E["nm"], status="Bootleg")
rel("lc", "CD", "1999-10-01", "DE", E["lc"], "Columbia", "495347 2", tracks=19); rel("jeru", "CD", "1986", "FR", E["jeru"], "EMI", "7464642"); rel("jeru", "CD", "1995", "FR", E["jeru"], "Pathé Marconi EMI", "7464642")
rel("civ", "CD", "2021-11-19", "FR", E["civ_cd"], "Wagram", "3427322", tracks=15); rel("civ", [V, V], "2021-11-19", "FR", E["civ_lp"], "Wagram", "3427326", front=False, tracks=8); rel("comp", ["CD", "CD"], "1998", "FR", E["comp"], "TF1 Musique"); rel("fete", "CD", "2017-10-20", "FR", E["fete"], "Wagram")
rel("perdu", "CD", "2009-02-16", "FR", E["dual"], "7th Magnitude"); rel("chant", "CD", "2011-09-26", "FR", E["dual"], "7th Magnitude"); rel("home", "CD", "1997", "FR", E["mix"], "Virgin"); rel("home", [V, V], "1997", "FR", E["mix"], "Virgin")
rel("ohby", ["CD"] * 16, "2007-12-10", "XE", E["ohby"], "EMI", "511 2672", pack="Box", tracks=5); rel("wywh", '7" Vinyl', "1975", "FR", E["s7"], "Harvest", tracks=1)
for k in ("home", "disc", "human", "ram", "jul1", "jul3", "division", "endless", "alive", "tron"): rel(k, "CD", G[k]["first-release-date"], "XE", "", "Label")
for k in ("jul2", "unch"): rel(k, "Digital Media", G[k]["first-release-date"], "XW")
rel("perdu", V, "2019", "FR", "", "7th Magnitude", dis="transparent orange vinyl"); rel("mlah", "CD", "1988", "FR", "", "Off the Track")
nrm = lambda s: re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", __import__("unicodedata").normalize("NFD", s.lower()).encode("ascii", "ignore").decode())).strip()
def lev(a, b):
    p = list(range(len(b) + 1))
    for i, x in enumerate(a):
        q = [i + 1]
        for j, y in enumerate(b): q.append(min(q[-1] + 1, p[j + 1] + 1, p[j] + (x != y)))
        p = q
    return p[-1]
def terms(q, W):   # (releasegroup:mot~1 OR artist:mot~1) AND …
    for g in re.findall(r"\((?:releasegroup|artist):([^\s)]+?)(?:~(\d))? OR", q):
        if not any(lev(g[0], w) <= int(g[1] or 0) for w in W): return False
    return True
pub = lambda g: {k: v for k, v in g.items() if k[0] != "_"}
def out(r, full=False):
    g = G[r["_g"]]; o = {k: v for k, v in r.items() if k[0] != "_"}; o["release-group"] = pub(g)
    if not full: o["media"] = [{k: v for k, v in m.items() if k != "tracks"} for m in o["media"]]
    return o
def mb(route):
    u = urllib.parse.urlparse(route.request.url); q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}; p = u.path.replace("/ws/2/", ""); MLOG.append((time.time(), p + "?" + urllib.parse.unquote(u.query)))
    if MODE["down"]: return route.abort()
    if MODE["busy"] > 0: MODE["busy"] -= 1; return route.fulfill(status=503, content_type="application/json", body='{"error": "The MusicBrainz web server is currently busy. Please try again later."}', headers=CORS)
    send = lambda o, st=200: route.fulfill(status=st, content_type="application/json", body=json.dumps(o), headers=CORS)
    if MODE["bad"]: return route.fulfill(status=200, content_type="application/json", body='{"releases": [{"id": 3}, null, {"barcode": "x"}], "release-groups": [{}]', headers=CORS)
    Q = q.get("query", "")
    if p == "release" and "barcode:" in Q:
        c = {x.lstrip("0") for x in re.findall(r"\d{8,}", Q)}; l = [out(r) for r in R if r["barcode"].lstrip("0") in c and r["barcode"]]; [x.pop("cover-art-archive") for x in l]; return send({"count": len(l), "releases": l})
    if p == "release" and "rgid:" in Q:
        ids = set(re.findall(r"[0-9a-f]{8}-[0-9a-f-]{27}", Q)); l = [out(r) for r in R if G[r["_g"]]["id"] in ids and not any(m["format"] == "Digital Media" for m in r["media"])]; return send({"count": len(l), "releases": l[:100]})
    if p == "release" and "release-group" in q: l = [out(r) for r in R if G[r["_g"]]["id"] == q["release-group"]]; [x.pop("release-group") for x in l]; return send({"release-count": len(l), "releases": l})
    m = re.match(r"release/([0-9a-f-]+)$", p)
    if m: r = next((r for r in R if r["id"] == m[1]), None); return send(out(r, True)) if r else send({"error": "Not Found"}, 404)
    m = re.match(r"release-group/([0-9a-f-]+)$", p)
    if m: g = next((g for g in G.values() if g["id"] == m[1]), None); return send({**pub(g), "relations": [{"type": "included in", "direction": "backward", "release_group": {k: v for k, v in pub(G[k]).items() if k not in ("artist-credit", "genres")}} for k in g["_inc"]]})
    if p == "release-group" and "artist" in q:
        o = int(q.get("offset", 0)); l = [pub(g) for g in G.values() if any(c["artist"]["id"] == q["artist"] for c in g["artist-credit"]) and g["primary-type"].lower() in q["type"].split("|")]; return send({"release-group-count": len(l), "release-groups": l[o:o + 100]})
    if p == "release-group":
        l = [{**pub(g), "count": g["_n"] or max(1, sum(r["_g"] == k for r in R)), "score": 100} for k, g in G.items() if terms(Q, (nrm(g["title"]) + " " + " ".join(nrm(c["name"]) for c in g["artist-credit"]) + (" " + g.get("_al", "") if "alias:" in Q else "")).split()) and ("releases:[6 TO" not in Q or (g["_n"] or 1) >= 6) and ("primarytype" not in Q or g["primary-type"] in ("Album", "EP"))]; return send({"count": len(l), "release-groups": l[:100]})
    m = re.match(r"artist/([0-9a-f-]+)$", p)
    if m: a = next((a for a in A.values() if a["id"] == m[1]), {"id": m[1], "name": "?", "rel": []}); return send({"id": a["id"], "name": a["name"], "relations": [{"type": t, "direction": "backward", "artist": {"id": A[n]["id"], "name": n}} for t, n in a["rel"]]})
    if p == "artist":
        W = re.findall(r"\(artist:([^\s)]+?)(?:~(\d))? OR", Q); l = [{**{k: v for k, v in a.items() if k != "rel"}, "score": 100 if nrm(a["name"]) == " ".join(w for w, _ in W) else 60} for a in A.values() if all(any(lev(w, x) <= int(n or 0) for x in (nrm(a["name"]) + " " + " ".join(nrm(y["name"]) for y in a["aliases"])).split()) for w, n in W)]; return send({"count": len(l), "artists": l})
    send({"error": "?"}, 400)
def _jpg(seed):
    from PIL import Image, ImageDraw; import io; h = hashlib.md5(seed.encode()).digest(); im = Image.new("RGB", (250, 250), (h[0] // 2 + 40, h[1] // 2 + 40, h[2] // 2 + 40)); d = ImageDraw.Draw(im); d.ellipse((60, 50, 190, 180), fill=(h[3], h[4], h[5])); d.rectangle((0, 205, 250, 250), fill=(h[6] // 3, h[7] // 3, h[8] // 3)); b = io.BytesIO(); im.save(b, "JPEG", quality=80); return b.getvalue()
def caa(route):
    k = re.search(r"org/(release(?:-group)?/[^/]+)", route.request.url)[1]; COVLOG.append(k)
    if MODE["down"]: return route.abort()
    r = next((r for r in R if k == "release/" + r["id"]), None); no = k in NOCOV or (k.startswith("release/") and (not r or not r["cover-art-archive"]["front"]))
    route.fulfill(status=404, body="", headers=CORS) if no else route.fulfill(status=200, content_type="image/jpeg", body=_jpg(k), headers=CORS)
def mprep(page):
    page.route("https://musicbrainz.org/**", mb); page.route("https://coverartarchive.org/**", caa); page.route("https://catalogue.bnf.fr/**", lambda r: r.fulfill(status=200, content_type="text/xml", body="<x/>", headers=CORS))
    for h in ("cdn.jsdelivr.net", "raw.githubusercontent.com"): page.route(f"https://{h}/**", lambda r: r.fulfill(status=404, body="", headers=CORS))
def base(uni="music", **k):
    return {**cp(BASE), "covers": {}, "meta": {"settings": {"id": "settings", "tmdbKey": "x", "v110": 1, "v113": 1, "v116": 1, "v118": 1, "v123": 1, "v1231": 1, "v124": 1, "v125": 1, "v126": 1, "v127": 1, "v128": 1, "uni": uni, "lastBackup": NOW, "lastExport": NOW, **k}, "info": {"id": "info", "transferredAt": 1}}, "backups": {}, "backupParts": {}}
def disque(o, i, key, f="cd", owned=True, mi=1, ed=None, **k):
    g = G[key]; a = [{"i": c["artist"]["id"], "n": "Artistes divers" if c["name"] == "Various Artists" else c["name"]} for c in g["artist-credit"]]; s = g["secondary-types"]
    o["elements"][i] = {"id": i, "universe": "music", "kind": "album", "title": g["title"], "q": "", "year": int(g["first-release-date"][:4]), "date": g["first-release-date"], "rg": g["id"], "mk": "c" if "Compilation" in s else "l" if "Live" in s else "o" if "Soundtrack" in s else "a", "artist": " & ".join(x["n"] for x in a), "artists": a, "directors": [x["n"] for x in a], "mgen": [], "poster": None, "wish": False, "note": "", "createdAt": 1, **k}
    if owned: o["editions"]["e" + i] = {"id": "e" + i, "elementId": i, "format": f, "box": "standard", "label": "", "publisher": "", "discs": "", "barcode": "", "note": "", "mi": mi, **(ed or {})}; o["copies"]["c" + i] = {"id": "c" + i, "elementId": i, "editionId": "e" + i, "format": f, "cover": None, "addedAt": 1}
    return o
def scan(page, ean, wait=900):   # tape le code dans l'écran du scanner
    if not page.query_selector("#scanCode"): page.evaluate("document.querySelector('.plus').click()"); page.wait_for_timeout(150); page.click('[data-act="scanAdd"]'); page.wait_for_timeout(200)
    page.fill("#scanCode", ean); page.click('[data-act="scanCodeOk"]'); page.wait_for_timeout(wait)
