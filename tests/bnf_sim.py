"""BnF simulée (étape 4) : notices recopiées de vraies réponses du 19 déc. 2026. Sert à test_113.py et au singe."""
from commun import *
from xml.sax.saxutils import escape
def ck(b):
    d = [int(c) for c in b]; return b + str((10 - sum(n * (3 if i % 2 else 1) for i, n in enumerate(d)) % 10) % 10)
def rec(ean, t, pub, d, h="", i="", p=None, c225=None, who=(("Oda", "Eiichirō", "070"),), orig="", k="t", cls="", e205="", size="18 cm", b="Texte imprimé", k608="", x215="1 vol.", x300=""):
    F = [("073", [("a", ean)]), ("101", [("a", "fre")] + ([("c", orig)] if orig else [])), ("105", [("a", f"||||{k}   00|a|")]), ("200", [("a", t), ("b", b)] + ([("h", h)] if h else []) + ([("i", i)] if i else []))]
    if e205: F.append(("205", [("a", e205)]))
    F += [("210", [("a", "Paris"), ("c", pub), ("d", d)]), ("215", [("a", x215), ("d", size)])]
    if c225: F.append(("225", [("a", c225[0])] + ([("v", c225[1])] if len(c225) > 1 else [])))
    if p: F.append(("461", [("0", p[0]), ("t", p[1])] + ([("v", p[2])] if len(p) > 2 else [])))
    if k608: F.append(("608", [("a", k608)]))
    if x300: F.append(("300", [("a", x300)]))
    if cls: F.append(("686", [("a", cls)]))
    F += [("70" + ("0" if n == 0 else "2"), [("a", a), ("b", f), ("4", r)]) for n, (a, f, r) in enumerate(who)]
    return {"ean": ean, "parent": p[0] if p else "", "t": " ".join([t] + ([p[1]] if p else []) + ([c225[0]] if c225 else [])), "pub": pub, "who": " ".join(a + " " + f for a, f, _ in who), "x": "<srw:record><srw:recordData><mxc:record>" + "".join(f'<mxc:datafield tag="{t}">' + "".join(f'<mxc:subfield code="{c}">{escape(v)}</mxc:subfield>' for c, v in l) + "</mxc:datafield>" for t, l in F) + "</mxc:record></srw:recordData></srw:record>"}
OP = [ck(f"97827234{n:04d}") for n in range(1, 30)]
R = [rec(OP[0], "Romance dawn", "Glénat", "impr. 2013", p=("43702987", "One piece", "1"), c225=("One piece", "tome 1"), orig="jpn", cls="805", e205="Nouvelle éd.")]
R += [rec(OP[n], "One Piece", "Glénat", str(2000 + n), h=str(n), p=("38888890", "One piece", str(n)), orig="jpn") for n in range(1, 12) if n != 7]   # le 7 manque au catalogue
R += [rec("9782344068922", "One Piece", "Glénat", "2026", h="12", c225=("Shonen One Piece",), k="z", k608="Bandes dessinées", size="19 cm"),
  rec(OP[20], "One Piece", "Glénat", "04/06/2099", h="13", c225=("Shonen One Piece",), k="z", k608="Bandes dessinées"), rec(OP[21], "One piece party", "Glénat", "2016", h="3", p=("45185938", "One piece party", "3"), orig="jpn"),
  rec(OP[22], "One piece", "Glénat", "2020", h="1 à 3", p=("46972617", "One piece", "1 à 3"), orig="jpn"), rec(OP[23], "One piece, strong words", "Glénat", "2011", p=("38888890", "One piece", "999"), orig="jpn"),
  rec("3701529520181", "One Piece le jeu", "Microids", "2020", b="jeu")]
R += [rec(OP[14 + n], "One piece", "Glénat", "2023", h=f"Épisode {n}", i=t, p=("46972617", "One piece", str(n)), orig="jpn", x215="11 vol.", x300=v) for n, t, v in ((1, "East Blue", ""), (2, "Arc Alabasta", "Réunit les volumes 3 à 5 de la série One Piece"))]
AST = [("Astérix le Gaulois", 1), ("La serpe d'or", 2), ("Astérix et les Goths", 3), ("Astérix chez les Helvètes", 16)]; GU = (("Goscinny", "René", "070"), ("Uderzo", "Albert", "440"))
R += [rec("9782012101333" if n == 1 else ck(f"97820121{n:04d}"), t, "Hachette", "1999", p=("43388366", "Une aventure d'Astérix", str(n)), who=GU, cls="805", size="30 cm") for t, n in AST]
R += [rec(ck(f"97820121{n:04d}"), f"Album {n}", "Hachette", "1999", p=("43388366", "Une aventure d'Astérix", str(n)), who=GU, cls="805", size="30 cm") for n in range(4, 16)]
R += [rec("9782017322320", "Astérix chez les Helvètes", "Hachette livre", "DL 2025", p=("44393140", "Astérix"), c225=("Astérix",), who=GU, e205="Éd. de luxe", cls="805", size="38 cm")]
R += [rec("9782266320542", "Dune", "Pocket", "DL 2021", p=("47267239", "Le cycle de Dune", "1"), who=(("Herbert", "Frank", "070"), ("Demuth", "Michel", "730")), orig="eng", k="z", cls="803"),
  rec("9782264056160", "Kafka sur le rivage", "10-18", "DL 2007", c225=("10-18", "4048"), who=(("Murakami", "Haruki", "070"), ("Atlan", "Corinne", "730")), orig="jpn", k="z", cls="803"),
  rec("9791026825302", "Batman silence", "Urban comics", "DL 2025", c225=("Collection DC essentiels",), who=(("Loeb", "Jeph", "070"),), k="z", size="28 cm")]
def mom(id, t, label="", e="", y="1993", size="18 cm", pub="Glénat"): return {"ean": "", "parent": "", "t": t, "pub": pub, "who": "Toriyama Akira", "x": f'<srw:record><srw:recordData><mxc:record id="ark:/12148/cb{id}x">' + "".join(f'<mxc:datafield tag="{a}"><mxc:subfield code="{c}">{escape(v)}</mxc:subfield></mxc:datafield>' for a, c, v in (("200", "a", t), ("200", "e", e), ("205", "a", label), ("210", "d", y + "-"), ("215", "d", size)) if v) + "</mxc:record></srw:recordData></srw:record>"}
TO = (("Toriyama", "Akira", "070"),); DB = {}
for j, (pid, k, y, size) in enumerate((("34338439", 12, 1993, "18 cm"), ("38839216", 9, 2001, "18 cm"), ("47488055", 4, 2024, "21 cm"))):   # vraies éditions de Dragon Ball : d'origine, 2001, full color
    R.append(mom(pid, "Dragon Ball", e="full color" if j == 2 else "", y=str(y), size=size))
    for n in range(1, k + 1): DB[(j, n)] = ck(f"97827235{j}{n:03d}"); R.append(rec(DB[(j, n)], "Dragon Ball", "Glénat", str(y + n // 4), h=str(n), p=(pid, "Dragon Ball", str(n)), who=TO, orig="jpn", size=size))
R += [rec(ck("978272359001"), "Dr Slump", "Glénat", "1995", h="1", p=("35000001", "Dr Slump", "1"), who=TO, orig="jpn"), rec(ck("978272359002"), "Dr Slump", "Glénat", "1995", h="2", p=("35000001", "Dr Slump", "2"), who=TO, orig="jpn"), rec(ck("978272359003"), "Sand land", "Glénat", "2002", who=TO, orig="jpn", cls="805")]
# vrais pièges vus le 19 déc. (Coffrets 2004) : une édition vendue en coffrets de 2 tomes, un « color walk » plus grand, un seul tome « collector » dans la série normale
R += [rec(ck(f"97827236{n:04d}"), "Dragon Ball", "Glénat", "2004", h=str(n), p=("39250101", "Dragon Ball", str(n)), who=TO, orig="jpn", x215="2 vol. (178, 177 p.)") for n in (1, 2, 3)]
R += [mom("40924513", "One piece", e="color walk", y="2006", size="30 cm")] + [rec(ck(f"97827237{n:04d}"), "One piece", "Glénat", "2006", h=str(n), p=("40924513", "One piece", str(n)), orig="jpn", size="30 cm") for n in (1, 2, 3)]
R += [rec(ck("978272380001"), "One piece", "Glénat", "2020", h="4", p=("38888890", "One piece", "4"), orig="jpn", e205="Éd. collector 20 ans")]
# étape 4, v1.15 : comics (même nom, éditions ou auteurs différents) et romans (poche, grand format)
KI = (("Kirkman", "Robert", "070"),); SN = (("Snyder", "Scott", "070"),); LO = (("Loeb", "Jeph", "070"),); RO = (("Rowling", "J. K.", "070"), ("Ménard", "Jean-François", "730")); WD = {}; BAT = {}; HP = {}
def serie(D, j, pid, name, pub, nb, y, who, size, e="", lab="", **o):
    R.append({**mom(pid, name, label=lab, e=e, y=str(y), size=size, pub=pub), "who": who[0][0] + " " + who[0][1]})
    for n in range(1, nb + 1): D[(j, n)] = ck(f"9782{pid[-6:]}{n:02d}"); R.append(rec(D[(j, n)], name, pub, str(y + n // 3), h=str(n), p=(pid, name, str(n)), who=who, size=size, orig="eng", **o))
serie(WD, 0, "41073139", "Walking dead", "Delcourt", 6, 2007, KI, "26 cm"); serie(WD, 1, "45173549", "Walking dead", "Delcourt", 4, 2017, KI, "30 cm", lab="Éd. prestige"); serie(WD, 2, "47363458", "Walking dead", "Delcourt", 3, 2022, KI, "26 cm", e="Clementine")
serie(BAT, 0, "42707071", "Batman", "Urban comics", 5, 2012, SN, "27 cm"); serie(BAT, 1, "43912021", "Batman", "Urban comics", 3, 2014, LO, "27 cm")
serie(HP, 0, "37012608", "Harry Potter", "Gallimard", 4, 1998, RO, "18 cm", k="z", cls="823", k608="Romans", x215="275 p.", c225=("Folio junior",)); serie(HP, 1, "45694519", "Harry Potter", "Gallimard", 3, 2017, RO, "22 cm", k="z", cls="809", c225=("Grand format",))
R += [rec(ck("978207057001"), "Harry Potter illustré", "Gallimard", "2016", who=RO, orig="eng", k="t", x215="1 vol. (247 p.)", size="28 cm")]
R += [rec(ck(f"9782130{n:05d}"), f"Le guide numéro {n} de Harry Potter", "Puf", str(2000 + n), who=(("Smadja", f"Isa{n}", "070"),), k="z", cls="803") for n in range(1, 13)]
LN = (("Kishimoto", "Masashi", "070"),); NAR = {}
R += [mom("38946213", "Naruto", label="", e="", y="2002", size="18 cm", pub="Kana")]
for n in range(1, 131): NAR[n] = ck(f"97825050{n:04d}"); R.append(rec(NAR[n], "Naruto", "Kana", "2002", h=str(n), p=("38946213", "Naruto", str(n)), who=LN, orig="jpn"))
NOCOV = {"9782012101333", "9782017322320"}; OL = {"9782012101333"}; OLQ = []; NET = {"on": True}; Q = []; SLOW = {"on": False}; HELD = []; LOSE = {"n": 0}; LOST = []
import unicodedata
fl = lambda s: " ".join(re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()).split())
def bnf(route):
    if not NET["on"]: return route.abort()
    if SLOW["on"]: return HELD.append(route)
    u = urllib.parse.urlparse(route.request.url); q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}; s = q["query"]; Q.append(s); L = R
    for idx, v in re.findall(r'bib\.(\w+) (?:adj|all|any) "([^"]+)"', s):
        if idx in ("ean", "isbn"): L = [r for r in L if r["ean"] == v]
        elif idx == "ens2bib": L = [r for r in L if r["parent"] and "cb" + r["parent"] in v]
        elif idx != "doctype": k = {"title": "t", "publisher": "pub", "author": "who"}[idx]; L = [r for r in L if all(w in fl(r[k]) for w in fl(v).split())]
    st = int(q["startRecord"]) - 1
    if st >= 100 and LOSE["n"] > 0: LOSE["n"] -= 1; LOST.append(s); return route.abort()   # une page se perd en route
    route.fulfill(status=200, content_type="text/xml", headers=CORS, body=f'<?xml version="1.0"?><srw:r xmlns:srw="a" xmlns:mxc="b"><srw:numberOfRecords>{len(L)}</srw:numberOfRecords>' + "".join(r["x"] for r in L[st:st + int(q["maximumRecords"])]) + "</srw:r>")
def cov(route):
    e = re.search(r"EAN=(\d+)", route.request.url).group(1)
    route.fulfill(status=500, body="", headers=CORS) if e in NOCOV else route.fulfill(status=200, content_type="image/png", body=PNG, headers=CORS)
def olib(route):
    e = re.search(r"isbn/(\d+)", route.request.url).group(1); OLQ.append(e)
    route.fulfill(status=200, content_type="image/png", body=PNG, headers=CORS) if e in OL else route.fulfill(status=404, body="", headers=CORS)
