"""Module Scrapping de Merly : la partie Python.

L'interface (ui.js) appelle ces fonctions une à une, site par site, pour montrer la progression.
Tout se passe sur l'ordinateur de l'ami : Merly lit les pages publiques des sites qu'il a choisis,
sans compte, sans IA. Rien n'est envoyé ailleurs.
"""
import importlib
import importlib.util
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
_PAQUET = "merly_scrapping_moteur"
# à chaque chargement de ce fichier (installation, mise à jour), on repart du moteur fraîchement installé
for _k in [k for k in sys.modules if k == _PAQUET or k.startswith(_PAQUET + ".")]:
    del sys.modules[_k]


def _moteur():
    """Charge le dossier moteur/ comme un paquet (les fichiers s'importent entre eux)."""
    if _PAQUET + ".moteur" in sys.modules:
        return sys.modules[_PAQUET + ".moteur"], sys.modules[_PAQUET + ".recettes"]
    spec = importlib.util.spec_from_file_location(_PAQUET, os.path.join(ICI, "moteur", "__init__.py"),
                                                  submodule_search_locations=[os.path.join(ICI, "moteur")])
    paquet = importlib.util.module_from_spec(spec)
    sys.modules[_PAQUET] = paquet
    spec.loader.exec_module(paquet)
    return importlib.import_module(_PAQUET + ".moteur"), importlib.import_module(_PAQUET + ".recettes")


def _propre(res):
    """Ce que l'interface reçoit : jamais plus que nécessaire."""
    return {k: res.get(k) for k in ("etat", "methode", "site", "etapes", "offres", "total", "raison")}


def tester(ctx, url):
    """Essai d'une adresse : les étapes, et les 10 premières offres pour comparer avec le site."""
    m, r = _moteur()
    return _propre(m.tester(url, detail_max=10, pages_max=2, recettes=r.charger()))


def collecter(ctx, url, connus=None):
    """Collecte d'un site : les offres dont la fiche n'est pas déjà dans Merly (au plus 60 par recherche)."""
    m, r = _moteur()
    if connus is None:
        connus = [o.get("lien") for o in ctx.offres() if o.get("lien")]
    connus = set(connus)
    res = _propre(m.collecter(url, pages_max=5, detail_max=60, recettes=r.charger(), connus=connus))
    res["offres"] = [o for o in res.get("offres") or [] if o.get("lien") not in connus]
    return res


FONCTIONS = {"tester": tester, "collecter": collecter}
