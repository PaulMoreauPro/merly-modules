"""Lieux : traduire « Gironde », « Bordeaux et alentours (30 km) » ou « France » dans la langue de chaque site.

Sources publiques et gratuites : geo.api.gouv.fr (communes, départements, régions) et l'aide à la saisie du site.
Rien n'est inventé : si un lieu n'est pas reconnu, la recherche se fait sans lieu et l'étape le dit.
"""
import json
import re
import unicodedata
import urllib.parse

from . import reseau

GEO = "https://geo.api.gouv.fr"
_cache = {}


def _norm(x):
    return unicodedata.normalize("NFD", x or "").encode("ascii", "ignore").decode().lower().strip()


def nettoyer(lieu):
    """« Bordeaux et alentours (30 km) » -> (« Bordeaux », 30)."""
    lieu = (lieu or "").strip()
    m = re.search(r"\((\d+)\s*km\)", lieu)
    rayon = int(m.group(1)) if m else 0
    base = re.sub(r"\s*\(.*?\)\s*", " ", lieu)
    base = re.sub(r"\s+et alentours\b", "", base, flags=re.I).strip()
    return base, rayon


def _geo(chemin):
    if chemin not in _cache:
        try:
            page, _ = reseau.ouvrir(GEO + chemin, delai=10)
            _cache[chemin] = json.loads(page)
        except (OSError, ValueError, reseau.Bloque, reseau.Introuvable):
            _cache[chemin] = []
    return _cache[chemin]


def geo(lieu):
    """-> {"type": commune|departement|region|pays, "code": ..., "nom": ...} ou None."""
    base, _ = nettoyer(lieu)
    n = _norm(base)
    if not n:
        return None
    if n in ("france", "toute la france", "partout"):
        return {"type": "pays", "code": "FR", "nom": "France"}
    q = urllib.parse.quote(base)
    for type_, chemin in (("region", f"/regions?nom={q}&fields=code,nom"),
                          ("departement", f"/departements?nom={q}&fields=code,nom"),
                          ("commune", f"/communes?nom={q}&fields=code,nom,codeDepartement&boost=population&limit=3")):
        for x in _geo(chemin) or []:
            if _norm(x.get("nom")) == n:
                return {"type": type_, "code": x["code"], "nom": x["nom"]}
    c = _geo(f"/communes?nom={q}&fields=code,nom,codeDepartement&boost=population&limit=1")
    if c:
        return {"type": "commune", "code": c[0]["code"], "nom": c[0]["nom"]}
    return None


def pour_site(maniere, lieu):
    """Valeur du lieu pour l'adresse de recherche d'un site. -> (valeur, rayon, explication)."""
    base, rayon = nettoyer(lieu)
    if not base:
        return "", 0, "sans lieu"
    if maniere == "francetravail":
        g = geo(lieu)
        if not g:
            return "", 0, f"« {base} » non reconnu : recherche dans toute la France"
        code = {"pays": "01P", "region": g["code"] + "R", "departement": g["code"] + "D"}.get(g["type"], g["code"])
        return code, rayon, g["nom"]
    if maniere == "vitijob":
        try:
            page, _ = reseau.ouvrir("https://www.vitijob.com/zonegeo/" + urllib.parse.quote(_norm(base)), delai=10)
            items = json.loads(page).get("data", {}).get("items", [])
        except (OSError, ValueError, AttributeError, reseau.Bloque, reseau.Introuvable):
            items = []
        bons = [i for i in items if _norm(i.get("value", "")).startswith(_norm(base))] or items
        bons.sort(key=lambda i: {"r": 0, "d": 1}.get(i.get("typ"), 2))
        if bons and bons[0].get("typ") == "c":
            # Vitijob ne cherche que dans la commune exacte (Bordeaux : 0 offre, les vignes sont autour) :
            # on prend tout le département de la ville.
            dep = re.search(r"\((\d[\dAB])\)", bons[0].get("value", ""))
            if dep:
                return "d" + dep.group(1), 0, f"{bons[0].get('value', base)} : tout le département {dep.group(1)}"
        if bons:
            return str(bons[0].get("id", "")), rayon, bons[0].get("value", base)
        return "", 0, f"« {base} » non reconnu par le site : recherche sans lieu"
    return base, rayon, base


def adresse(recette, poste, lieu):
    """Adresse de recherche d'un site pour un métier et un lieu. -> (url, explication)."""
    valeur, rayon, expl = pour_site(recette.get("lieu", "texte"), lieu)
    url = recette["recherche"].replace("{poste}", urllib.parse.quote_plus(poste or "")) \
        .replace("{lieu}", urllib.parse.quote_plus(valeur))
    url = re.sub(r"[?&][a-zA-Z]+=(?=&|$)", "", url).replace("?&", "?")
    if rayon and recette.get("lieu") == "francetravail" and valeur.isdigit():
        url += f"&rayon={rayon}"
    return url, expl
