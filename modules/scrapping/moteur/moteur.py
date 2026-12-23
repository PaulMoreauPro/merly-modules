"""Moteur du module Scrapping : tester une adresse, puis collecter.

Ordre pour une adresse collée par l'ami :
  1. un ATS connu (Greenhouse, Lever...) -> son accès public ;
  2. une recette existe pour ce site -> lecture guidée ;
  3. sinon lecture automatique ;
  4. sinon « non lisible » : l'ami peut demander un approfondissement.
Jamais d'échec silencieux : chaque étape est racontée (etapes) et la raison d'un échec est donnée.
"""
import re
import urllib.parse

from . import ats
from . import generique
from . import recettes as R
from . import reseau


def _domaine(url):
    return (urllib.parse.urlsplit(url).hostname or "").removeprefix("www.")


def tester(url, detail_max=10, pages_max=3, recettes=None):
    """Test d'une adresse : renvoie {etat, methode, site, etapes, offres (<= detail_max), total, raison}.
    etat : ok | douteux | vide | bloque | introuvable | erreur."""
    return _lire(url, detail_max=detail_max, pages_max=pages_max, recettes=recettes)


def collecter(url, pages_max=5, detail_max=60, recettes=None, connus=()):
    """connus : adresses d'offres déjà dans Merly, leurs fiches ne sont pas relues."""
    return _lire(url, detail_max=detail_max, pages_max=pages_max, recettes=recettes, connus=set(connus or ()))


def _lire(url, detail_max, pages_max, recettes, connus=frozenset()):
    url = (url or "").strip()
    res = {"etat": "erreur", "methode": "", "site": _domaine(url), "etapes": [], "offres": [], "total": 0, "raison": ""}
    et = lambda texte, ok=True: res["etapes"].append([texte, "ok" if ok else "ko"])  # noqa: E731
    if not re.match(r"https?://", url, re.I):
        res["raison"] = "L'adresse doit commencer par https://"
        return res
    try:
        # 1. ATS reconnu par l'adresse
        a = ats.reconnaitre(url)
        if a:
            et(f"Logiciel de recrutement reconnu : {ats.NOMS[a[0]]}")
            return _ats(res, a, et, detail_max if detail_max < 60 else 500)
        recette = R.pour(url, recettes)
        page, finale = reseau.ouvrir(url)
        et("Lecture de la page")
        # 1 bis. page carrière qui intègre un ATS connu
        a = ats.reconnaitre(page) if not recette else None
        if a:
            et(f"La page utilise {ats.NOMS[a[0]]}, Merly lit directement ses offres")
            return _ats(res, a, et, detail_max if detail_max < 60 else 500)
        if recette:
            et(f"Recette Merly pour ce site (version {recette.get('version', 1)})")
            res["methode"] = "recette:" + recette.get("id", "")
        else:
            res["methode"] = "auto"
        # 2-3. liens d'offres + pages suivantes
        cartes, fiches_liste, adresse, n_page = [], [], finale, 1
        vide = (recette or {}).get("vide")
        if vide and vide.lower() in page.lower():
            et("Le site n'a aucune offre pour cette recherche (il propose d'autres annonces, Merly les ignore)")
            res["etat"], res["raison"] = "vide", "Le site n'a aucune offre pour cette recherche en ce moment."
            return res
        while True:
            lot, suivante, fiches = generique.lire_liste(adresse, page, recette)
            nouvelles = [c for c in lot if c[0] not in {x[0] for x in cartes}]
            cartes += nouvelles
            fiches_liste += fiches
            if n_page == 1:
                if lot:
                    et(f"{len(lot)} liens d'offres repérés sur la page")
                elif fiches:
                    et(f"{len(fiches)} fiches d'offres dans la page")
                else:
                    et("Aucun lien d'offre repéré", False)
            if not suivante or n_page >= pages_max or not nouvelles:
                break
            try:
                page, adresse = reseau.ouvrir(suivante)
            except (reseau.Bloque, reseau.Introuvable, OSError):
                break
            n_page += 1
        if n_page > 1:
            et(f"{n_page - 1} page{'s' if n_page > 2 else ''} suivante{'s' if n_page > 2 else ''} lue{'s' if n_page > 2 else ''}")
        res["total"] = len(cartes) or len(fiches_liste)
        raisons = {}
        if not cartes and fiches_liste:
            res["offres"] = fiches_liste[:detail_max]
            if (recette or {}).get("texte_api"):
                for o in res["offres"]:
                    if o.get("lien") not in connus:
                        generique.texte_api(o, recette)
        else:
            cartes = [c for c in cartes if c[0] not in connus] if connus else cartes
            if connus and not cartes:
                et("Aucune nouvelle offre depuis la dernière recherche")
            for u, lignes, titre in cartes[:detail_max]:
                o, raison = generique.detail(u, lignes, titre, url, recette)
                if o and o.get("t"):
                    res["offres"].append(o)
                if raison:
                    raisons[raison] = raisons.get(raison, 0) + 1
            if cartes:
                lues = len(cartes[:detail_max])
                avec = lues - raisons.get("pas de fiche", 0) - sum(v for k, v in raisons.items() if k != "pas de fiche")
                et(f"Lecture des fiches des offres : {len(res['offres'])} sur {lues}"
                   + (f" (dont {lues - avec} sans fiche détaillée)" if lues - avec else ""), bool(res["offres"]))
        sans_fiche = cartes and res["offres"] and raisons.get("pas de fiche", 0) >= len(cartes[:detail_max])
        if sans_fiche:
            res["etat"] = "douteux"
            res["raison"] = ("Merly a trouvé des liens, mais pas de vraies fiches d'offres. Vérifie que la liste "
                             "ressemble aux offres du site, sinon demande un approfondissement.")
        elif res["offres"] or (connus and res["total"]):
            res["etat"] = "ok"
        else:
            res["etat"] = "vide"
            res["raison"] = ("Merly n'a trouvé aucune offre sur cette page. Elle est peut-être affichée par un programme, "
                             "ou la recherche ne donne aucun résultat.")
    except reseau.Bloque as e:
        et(f"Le site bloque Merly ({e.raison})", False)
        res["etat"], res["raison"] = "bloque", "Ce site refuse les robots. Une recette ou Apify peut aider."
    except reseau.Introuvable as e:
        et(f"Page introuvable ({e})", False)
        res["etat"], res["raison"] = "introuvable", "Cette adresse ne mène à aucune page. Vérifie-la dans ton navigateur."
    except OSError as e:
        et(f"Impossible d'ouvrir la page ({e})", False)
        res["etat"], res["raison"] = "erreur", "Merly n'a pas pu ouvrir la page (pas d'internet, ou site trop lent)."
    return res


def _ats(res, a, et, maxi):
    plateforme, jeton = a
    res["methode"] = "ats:" + plateforme
    offres = ats.lire(plateforme, jeton, maxi)
    res["total"] = len(offres)
    res["offres"] = offres
    et(f"{len(offres)} offres lues", bool(offres))
    res["etat"] = "ok" if offres else "vide"
    if not offres:
        res["raison"] = "Cette société n'a aucune offre ouverte en ce moment."
    return res
