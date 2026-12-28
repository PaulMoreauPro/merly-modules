"""Apify : pour les sites qui bloquent les robots (LinkedIn, Indeed), avec le compte Apify de l'ami.

La clé reste sur l'ordinateur de l'ami, elle n'est jamais affichée ni envoyée ailleurs qu'à api.apify.com.
Apify offre 5 $ de crédit gratuit par mois et par compte. Merly ne lance Apify que quand l'ami le décide.
"""
import re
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
DELAI = 330  # secondes, en tout, pour une recherche ; Apify coupe lui-même le robot à 300


class CleRefusee(RuntimeError):
    pass


class SansReponse(RuntimeError):
    """Pas de réponse d'Apify : on ne sait pas s'il a reçu la demande."""


def _url(chemin, **params):
    return f"{API}{chemin}" + (f"?{urllib.parse.urlencode(params)}" if params else "")


def _json(url, cle, **k):
    """La clé part dans un en-tête, jamais dans l'adresse : une adresse peut finir dans un message d'erreur."""
    try:
        return reseau.ouvrir_json(url, entetes_en_plus={"Authorization": "Bearer " + cle}, **k)
    except reseau.Bloque as e:
        if e.code in (401, 403):
            raise CleRefusee("Apify refuse cette clé : vérifie qu'elle est complète.") from None
        if e.code == 402:
            raise CleRefusee("Le crédit Apify de ce compte est épuisé pour ce mois.") from None
        raise RuntimeError(f"Apify ne répond pas ({e.raison}).") from None
    except reseau.Introuvable:
        raise RuntimeError("Ce robot Apify n'existe plus. L'équipe dev de Merly doit mettre à jour le module.") from None
    except OSError as e:
        m = re.search(r"erreur du site \((\d+)\)", str(e))
        if m and m.group(1) == "402":
            raise CleRefusee("Le crédit Apify de ce compte est épuisé pour ce mois.") from None
        if m:
            raise RuntimeError(f"Apify a refusé la demande (erreur {m.group(1)}).") from None
        raise SansReponse("Impossible de joindre Apify. Vérifie ta connexion internet.") from None


def verifier(cle):
    """-> {"compte", "reste", "max"} en dollars, pour le mois en cours."""
    cle = (cle or "").strip()
    if not cle.startswith("apify_api_") or len(cle) < 20:
        raise CleRefusee("Ce n'est pas une clé Apify : elle commence par apify_api_.")
    moi = _json(_url("/users/me"), cle).get("data", {})
    lim = _json(_url("/users/me/limits"), cle).get("data", {})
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


# ---------- un robot : lancer, suivre, lire, arrêter ----------
def lancer(cle, site, poste, lieu, maxi=50, depuis="semaine"):
    """Lance le robot Apify du site, une seule fois, sans attendre la fin. -> {"run", "data"}."""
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
    try:
        d = _json(_url(f"/acts/{ACTEURS[site]}/runs", timeout=300), cle, json_corps=entree, delai=60)
    except SansReponse:
        raise RuntimeError("Apify n'a pas répondu au lancement. Merly ne relance rien tout seul, pour ne pas payer deux fois : "
                           "regarde dans Apify si un robot tourne.") from None
    d = (d.get("data") if isinstance(d, dict) else None) or {}
    if not d.get("id") or not d.get("defaultDatasetId"):
        raise RuntimeError("Apify n'a pas confirmé le lancement du robot.")
    return {"run": str(d["id"]), "data": str(d["defaultDatasetId"])}


def suivre(cle, run):
    """État du robot : READY, RUNNING, SUCCEEDED, FAILED, TIMED-OUT, ABORTED… Lecture gratuite."""
    return str((_json(_url(f"/actor-runs/{run}"), cle).get("data") or {}).get("status") or "")


def lire(cle, data):
    """Les offres trouvées par un robot terminé."""
    items = _json(_url(f"/datasets/{data}/items", clean="true", format="json"), cle, delai=60)
    if not isinstance(items, list):
        raise RuntimeError("Apify n'a rien renvoyé.")
    return [o for o in (_offre(it) for it in items if isinstance(it, dict)) if o["t"] and o["lien"]]


def arreter(cle, run):
    _json(_url(f"/actor-runs/{run}/abort"), cle, json_corps={})
