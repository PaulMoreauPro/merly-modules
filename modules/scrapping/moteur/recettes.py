"""Recettes : un fichier de données par site difficile, jamais de code.

Une recette guide la lecture automatique :
  {"id": "vitijob", "nom": "Vitijob", "version": 1, "domaines": ["vitijob.com"],
   "liens": "/emploi/\\d+/",          # motif des adresses d'offres (expression régulière)
   "page": "page",                    # paramètre de page suivante (?page=2)
   "employeur": "carte"}              # l'employeur se lit sur la carte de la liste
Les recettes viennent de l'annuaire (merly-modules/recettes.json), validées par l'équipe dev de Merly et vérifiées par empreinte.
"""
import json
import os
import urllib.parse

ICI = os.path.dirname(os.path.abspath(__file__))
CHAMPS = {"id", "nom", "version", "domaines", "liens", "page", "employeur", "note", "cartes", "recherche", "lieu",
          "cat", "d", "u", "k", "texte", "vide", "texte_api", "ville", "ref", "texte_entre"}


def charger(dossier=None):
    """Recettes installées : celles livrées avec le module puis celles téléchargées (même id -> la plus récente)."""
    res = {}
    for d in (os.path.join(ICI, "recettes"), dossier):
        if not d or not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if f.endswith(".json"):
                try:
                    r = json.load(open(os.path.join(d, f), encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                if valide(r) and r.get("version", 0) >= res.get(r["id"], {}).get("version", 0):
                    res[r["id"]] = r
    return list(res.values())


def valide(r):
    return isinstance(r, dict) and isinstance(r.get("id"), str) and isinstance(r.get("domaines"), list) \
        and set(r) <= CHAMPS


def pour(url, recettes=None):
    hote = (urllib.parse.urlsplit(url).hostname or "").removeprefix("www.")
    for r in recettes if recettes is not None else charger():
        if any(hote == d or hote.endswith("." + d) for d in r["domaines"]):
            return r
    return None
