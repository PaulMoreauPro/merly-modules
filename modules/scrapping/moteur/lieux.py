"""Lieux : traduire « Gironde », « Bordeaux et alentours (30 km) » ou « France » dans la langue de chaque site.

Sources publiques et gratuites : geo.api.gouv.fr (communes, départements, régions) et l'aide à la saisie du site.
Rien n'est inventé : si un lieu n'est pas reconnu, la recherche ne part pas et Merly le dit (LieuInconnu).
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


def _cle(x):
    """« Côte-d'Or » et « cote d or » : le même lieu."""
    return re.sub(r"[^a-z0-9]+", " ", _norm(x)).strip()


def _geo(chemin):
    if chemin not in _cache:
        try:
            page, _ = reseau.ouvrir(GEO + chemin, delai=10)
            _cache[chemin] = json.loads(page)
        except (OSError, ValueError, reseau.Bloque, reseau.Introuvable):
            return []                       # une panne ne se garde pas : la recherche suivante réessaie
    return _cache[chemin]


def geo(lieu):
    """-> {"type": commune|departement|region|pays, "code": ..., "nom": ..., "dep": département d'une commune} ou None."""
    base, _ = nettoyer(lieu)
    n = _cle(base)
    if not n:
        return None
    if n in ("france", "toute la france", "partout"):
        return {"type": "pays", "code": "FR", "nom": "France"}
    q = urllib.parse.quote(base)
    regions = _geo(f"/regions?nom={q}&fields=code,nom") or []
    communes = f"/communes?nom={q}&fields=code,nom,codeDepartement&boost=population&limit="
    commune = lambda x: {"type": "commune", "code": x["code"], "nom": x["nom"], "dep": x.get("codeDepartement", "")}  # noqa: E731
    for type_, L in (("region", regions), ("departement", _geo(f"/departements?nom={q}&fields=code,nom") or [])):
        for x in L:
            if _cle(x.get("nom")) == n:
                return {"type": type_, "code": x["code"], "nom": x["nom"]}
    for x in _geo(communes + "3") or []:
        if _cle(x.get("nom")) == n:
            return commune(x)
    # « Bourgogne », « Aquitaine » : le nom d'une seule région d'aujourd'hui
    r = [x for x in regions if len(n) > 5 and f" {n} " in f" {_cle(x.get('nom'))} "]
    if len(r) == 1:
        return {"type": "region", "code": r[0]["code"], "nom": r[0]["nom"]}
    c = _geo(communes + "1")
    return commune(c[0]) if c else None


class LieuInconnu(RuntimeError):
    """Le lieu demandé n'a pas pu être traduit : mieux vaut ne rien chercher que chercher dans toute la France."""

    def __init__(self, base):
        super().__init__(f"Lieu « {base} » non reconnu, ou service des lieux en panne : Merly n'a pas cherché, pour ne pas ramener des offres de toute la France. "
                         "Écris une seule ville, un département ou une région, ou réessaie plus tard.")


def _vitijob(nom):
    """Les lieux que Vitijob propose pour ce nom, seulement ceux qui portent exactement ce nom."""
    n = re.sub(r"\s+", "-", _norm(nom))
    try:
        page, _ = reseau.ouvrir("https://www.vitijob.com/zonegeo/" + urllib.parse.quote(n), delai=10)
        items = json.loads(page).get("data", {}).get("items", [])
    except (OSError, ValueError, AttributeError, reseau.Bloque, reseau.Introuvable):
        return []
    bons = [i for i in items if _cle(re.sub(r"\(.*?\)", "", i.get("value", ""))) == _cle(nom)]
    return sorted(bons, key=lambda i: {"r": 0, "d": 1}.get(i.get("typ"), 2))


def pour_site(maniere, lieu):
    """Valeur du lieu pour l'adresse de recherche d'un site. -> (valeur, rayon, explication)."""
    base, rayon = nettoyer(lieu)
    if not base:
        return "", 0, "sans lieu"
    if maniere == "francetravail":
        g = geo(lieu)
        if not g:
            raise LieuInconnu(base)
        code = {"pays": "01P", "region": g["code"] + "R", "departement": g["code"] + "D"}.get(g["type"], g["code"])
        return code, rayon, g["nom"]
    if maniere == "vitijob":
        # Vitijob ne cherche que dans la commune exacte (Bordeaux : 0 offre, les vignes sont autour) :
        # pour une ville, on prend tout son département.
        g = geo(lieu)
        if g and g["type"] == "pays":
            return "", 0, g["nom"]
        if g and g["type"] == "departement":
            return "d" + g["code"], 0, g["nom"]
        if g and g["type"] == "commune" and g["dep"]:
            return "d" + g["dep"], 0, f"{g['nom']} : tout le département {g['dep']}"
        for i in _vitijob(g["nom"] if g else base):         # une région (numéro propre à Vitijob), ou geo.api.gouv.fr en panne
            if i.get("typ") != "c":
                return str(i.get("id", "")), 0, i.get("value", base)
            dep = re.search(r"\((\d[\dAB]|\d{3})\)", i.get("value", ""))
            if dep:
                return "d" + dep.group(1), 0, f"{i['value']} : tout le département {dep.group(1)}"
        raise LieuInconnu(base)
    return base, rayon, base


def hors_departement(valeur, offres):
    """Vitijob glisse des annonces d'ailleurs (une de Hyères pour la Gironde) : -> (offres gardées, nombre d'écartées).
    Un lieu sans numéro de département est gardé."""
    if not re.fullmatch(r"d\w{2,3}", valeur):
        return offres, 0
    def ailleurs(o):
        m = re.search(r"\((\d[\dAB]|\d{3})\)\s*$", o.get("v") or "")
        return bool(m) and m.group(1) != valeur[1:]
    gardees = [o for o in offres if not ailleurs(o)]
    return gardees, len(offres) - len(gardees)


RAYONS_FT = (5, 20, 30, 40, 50, 60, 70, 80, 90, 100)


def adresse(recette, poste, lieu):
    """Adresse de recherche d'un site pour un métier et un lieu. -> (url, explication)."""
    valeur, rayon, expl = pour_site(recette.get("lieu", "texte"), lieu)
    url = recette["recherche"].replace("{poste}", urllib.parse.quote_plus(poste or "")) \
        .replace("{lieu}", urllib.parse.quote_plus(valeur))
    url = re.sub(r"[?&][a-zA-Z]+=(?=&|$)", "", url).replace("?&", "?")
    if recette.get("lieu") == "francetravail":
        # Sans rayon, ou avec 10 km, le site renvoie vers une page « métier + ville » souvent supprimée (410). Les autres rayons marchent.
        ville = bool(re.fullmatch(r"\d[\dAB]\d{3}", valeur))
        url += "&rayon=" + str(next((r for r in RAYONS_FT if r >= (rayon or 20)), 100) if ville else 0)
    return url, expl
