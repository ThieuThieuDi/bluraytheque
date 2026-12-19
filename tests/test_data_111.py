"""Vraie collection + 6 jeux, pour les tests."""
from commun import BASE, cp
GM = lambda i, t, f, g, dev: ({"id": f"j{i}", "universe": "games", "kind": "game", "title": t, "igdbId": 9000 + i, "platforms": [f], "gcolls": [], "directors": [dev], "gnames": g, "ginfo": 2, "year": 2010 + i}, f)
def withgames(db):
    for i, (e, f) in enumerate([GM(1, "Jeu A", "ps5", ["Platform"], "Team Asobi"), GM(2, "Jeu B", "ps4", ["Shooter"], "Rockstar North"), GM(3, "Jeu C", "ps4", ["Adventure"], "Rockstar San Diego"), GM(4, "Jeu D", "ps2", ["Shooter"], "DMA Design"), GM(5, "Jeu E", "xone", ["Shooter"], "Bungie"), GM(6, "Jeu F", "switch", ["Platform"], "Nintendo EPD")]):
        db["elements"][e["id"]] = e; db["editions"]["e" + e["id"]] = {"id": "e" + e["id"], "elementId": e["id"], "format": f}; db["copies"]["c" + e["id"]] = {"id": "c" + e["id"], "elementId": e["id"], "editionId": "e" + e["id"], "format": f, "addedAt": i}
    return db
data = lambda: withgames(cp(BASE))
