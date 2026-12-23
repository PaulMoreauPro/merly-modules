"""Apify : pour les sites qui bloquent les robots (LinkedIn, Indeed), avec le compte Apify de l'ami.

La clé reste sur l'ordinateur de l'ami, elle n'est jamais affichée ni envoyée ailleurs qu'à api.apify.com.
Apify offre 5 $ de crédit gratuit par mois et par compte. Merly ne lance Apify que quand l'ami le décide.
"""
import urllib.parse

from . import ats
from . import lieux
from . import reseau

API = "https://api.apify.com/v2"
ACTEURS = {
    # LinkedIn : offres publiques, recherche par mots-clés et lieu
    "linkedin": "curious_coder~linkedin-jobs-scraper",
    # Indeed France
    "indeed": "borderline~indeed-scraper",
}
DATES = {"24h": ("past24Hours", "1"), "semaine": ("pastWeek", "7"), "mois": ("pastMonth", "30")}


class CleRefusee(RuntimeError):
    pass


def _url(chemin, cle, **params):
    params["token"] = cle
    return f"{API}{chemin}?{urllib.parse.urlencode(params)}"


def _json(url, **k):
    try:
        return reseau.ouvrir_json(url, **k)
    except reseau.Bloque as e:
        if e.code in (401, 403):
            raise CleRefusee("Apify refuse cette clé : vérifie qu'elle est complète.") from None
        if e.code == 402:
            raise CleRefusee("Le crédit Apify de ce compte est épuisé pour ce mois.") from None
        raise RuntimeError(f"Apify ne répond pas ({e.raison}).") from None
    except reseau.Introuvable:
        raise RuntimeError("Ce robot Apify n'existe plus. L'équipe dev de Merly doit mettre à jour le module.") from None
    except OSError as e:
        if "402" in str(e):
            raise CleRefusee("Le crédit Apify de ce compte est épuisé pour ce mois.") from None
        raise RuntimeError(f"Impossible de joindre Apify ({e}).") from None


def verifier(cle):
    """-> {"compte", "reste", "max"} en dollars, pour le mois en cours."""
    cle = (cle or "").strip()
    if not cle.startswith("apify_api_") or len(cle) < 20:
        raise CleRefusee("Ce n'est pas une clé Apify : elle commence par apify_api_.")
    moi = _json(_url("/users/me", cle)).get("data", {})
    lim = _json(_url("/users/me/limits", cle)).get("data", {})
    maxi = float(lim.get("limits", {}).get("maxMonthlyUsageUsd") or 5)
    dep = float(lim.get("current", {}).get("monthlyUsageUsd") or 0)
    return {"compte": moi.get("username") or "compte Apify", "reste": round(max(0.0, maxi - dep), 2), "max": round(maxi, 2)}


def _champ(it, *noms):
    for n in noms:
        v = it.get(n)
        if isinstance(v, dict):
            v = v.get("name") or v.get("text") or v.get("formattedAddressShort") or ""
        if v:
            return str(v).strip()
    return ""


def _offre(it):
    lien = _champ(it, "link", "jobUrl", "url", "applyUrl")
    lien = lien.split("?")[0] if "linkedin.com" in lien else lien
    contrat = _champ(it, "jobType", "employmentType")  # souvent en anglais : « Full-time », « Temporary »
    date = _champ(it, "postedAt", "publishedAt", "datePublished", "listedAt")[:10]
    return {"t": _champ(it, "title", "jobTitle", "positionName"), "e": _champ(it, "companyName", "company"),
            "v": _champ(it, "location", "jobLocation"), "pays": "", "c": ats._contrat(contrat), "tp": ats._temps(contrat),
            "lien": lien, "date": date if len(date) == 10 and date[4] == "-" else "",
            "texte": _champ(it, "descriptionText", "description")[:4000]}


def collecter(cle, site, poste, lieu, maxi=50, depuis="semaine"):
    """Lance le robot Apify du site et attend la fin (5 minutes au plus). -> liste d'offres."""
    if site not in ACTEURS:
        raise RuntimeError("Ce site ne passe pas par Apify.")
    ville, _ = lieux.nettoyer(lieu)
    d_li, d_in = DATES.get(depuis, DATES["semaine"])
    if site == "linkedin":
        entree = {"keywords": poste, "location": ville or "France", "datePosted": d_li,
                  "limitPerSource": int(maxi), "scrapeCompany": False}
    else:
        entree = {"country": "fr", "query": poste, "location": ville, "maxRows": int(maxi), "fromDays": d_in,
                  "sort": "date", "enableUniqueJobs": True}
    url = _url(f"/acts/{ACTEURS[site]}/run-sync-get-dataset-items", cle, timeout=300, clean="true", format="json")
    items = _json(url, json_corps=entree, delai=330)
    if isinstance(items, dict):  # erreur rendue en JSON
        raise RuntimeError((items.get("error") or {}).get("message") or "Apify n'a rien renvoyé.")
    return [o for o in (_offre(it) for it in items if isinstance(it, dict)) if o["t"] and o["lien"]]
