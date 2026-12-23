"""Sites lus par leur API publique (celle que leur propre page utilise), sans compte et sans navigateur.

- VIE / VIA (Business France) : la page de recherche publique contient la clé que le site envoie à son API ;
  Merly la relit à chaque passage, comme le ferait le navigateur, et ne la garde nulle part.
- ONU (careers.un.org) : API publique de la liste des postes ouverts.
Chaque fonction renvoie le même résultat que le moteur : etat, methode, site, etapes, offres, total, raison.
"""
import html
import json
import re
import unicodedata

from . import reseau

VIE_PAGE = "https://mon-vie-via.businessfrance.fr/offres/recherche"
VIE_API = "https://api-mon-vie-via.businessfrance.fr/api/Offers/search"
VIE_FICHE = "https://mon-vie-via.businessfrance.fr/offres/{id}"
ONU_API = "https://careers.un.org/api/public/opening/jo/list/filteredV2/fr"
ONU_FICHE = "https://careers.un.org/jobSearchDescription/{id}?language=fr"
VIDES = {"les", "des", "une", "pour", "avec", "and", "the", "h/f", "f/h"}


def _norm(t):
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _texte(h):
    t = re.sub(r"<br\s*/?>|</p>|</li>|</div>", "\n", h or "")
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    return re.sub(r"\n\s*\n+", "\n", t).strip()


def _filtre_lieu(offres, lieu, etapes):
    """Ces sites sont surtout à l'étranger : on filtre par lieu seulement s'il donne au moins une offre."""
    l = _norm(lieu)
    if not l:
        return offres
    gardees = [o for o in offres if l in _norm(o["v"] + " " + o["pays"])]
    if gardees:
        etapes.append([f"{len(gardees)} offres à « {lieu} »", "ok"])
        return gardees
    etapes.append([f"Aucune offre à « {lieu} » : Merly garde toutes les destinations", "ok"])
    return offres


def _resultat(site, offres, etapes, maxi):
    offres = offres[:maxi]
    return {"etat": "ok" if offres else "vide", "methode": "api:" + site, "site": site, "etapes": etapes,
            "offres": offres, "total": len(offres),
            "raison": "" if offres else "Le site ne propose aucune offre pour cette recherche en ce moment."}


def vie(poste, lieu, maxi=60):
    etapes = []
    page, _ = reseau.ouvrir(VIE_PAGE)
    m = re.search(r'\bAPI_KEY:"((?:[^"\\]|\\.)+)"', page)
    if not m:
        raise reseau.Bloque("le site VIE a changé : Merly ne trouve plus comment lire ses offres")
    cle = json.loads('"' + m.group(1) + '"')
    etapes.append(["Page de recherche VIE lue", "ok"])
    offres, skip, total = [], 0, None
    while skip < 300:
        corps = {"limit": 100, "skip": skip, "query": poste or "", "activitySectorId": [], "missionsTypesIds": [],
                 "missionsDurations": [], "geographicZones": [], "countriesIds": [], "studiesLevelId": [],
                 "companiesSizes": [], "specializationsIds": [], "entreprisesIds": [0], "missionStartDate": None}
        texte, _ = reseau.ouvrir(VIE_API, json_corps=corps, max_octets=40_000_000,
                                 entetes_en_plus={"X-API-KEY": cle, "Origin": "https://mon-vie-via.businessfrance.fr",
                                                  "Referer": VIE_PAGE})
        d = json.loads(texte)
        total = d.get("count", 0)
        for o in d.get("result") or []:
            infos = (f"Type : {o.get('missionType') or 'VIE'} | Durée : {o.get('missionDuration')} mois | "
                     f"Début : {(o.get('missionStartDate') or '')[:10]} | Indemnité : {o.get('indemnite')} EUR/mois")
            corps_t = "".join(f"\n\n{t}\n{_texte(v)}" for t, v in (("Mission", o.get("missionDescription")),
                              ("Profil", o.get("missionProfile")), ("Entreprise", o.get("organizationPresentation"))) if v)
            offres.append({"t": (o.get("missionTitle") or "").strip(), "e": o.get("organizationName") or "",
                           "v": (o.get("cityName") or "").title(), "pays": (o.get("countryName") or "").title(),
                           "c": o.get("missionType") or "VIE", "lien": VIE_FICHE.format(id=o["id"]),
                           "date": (o.get("startBroadcastDate") or "")[:10], "texte": (infos + corps_t)[:4000]})
        skip += 100
        if skip >= total or not d.get("result"):
            break
    etapes.append([f"{total} offres VIE pour « {poste} »", "ok" if total else "ko"])
    return _resultat("vie", _filtre_lieu(offres, lieu, etapes), etapes, maxi)


def onu(poste, lieu, maxi=60):
    etapes, offres, page = [], [], 0
    while page < 15:
        d = reseau.ouvrir_json(ONU_API, json_corps={"filterConfig": {}, "pagination": {
            "page": page, "itemPerPage": 100, "sortBy": "startDate", "sortDirection": -1}})["data"]
        offres += d["list"]
        if not d["list"] or len(offres) >= d["count"]:
            break
        page += 1
    etapes.append([f"{len(offres)} postes ouverts à l'ONU", "ok" if offres else "ko"])
    mots = [m for m in _norm(poste).split() if len(m) > 2 and m not in VIDES]
    res = []
    for o in offres:
        titre = (o.get("jobTitle") or o.get("postingTitle") or "").strip()
        if mots and not all(re.search(r"\b" + m, _norm(titre)) for m in mots):
            continue
        lieux = [s.get("description") for s in o.get("dutyStation") or [] if s.get("description")]
        dept = (o.get("dept") or {}).get("name")
        res.append({"t": titre, "e": f"ONU - {dept}" if dept else "ONU",
                    "v": ", ".join(x.title() for x in lieux if x.upper() != "OTHER"), "pays": "",
                    "c": (o.get("recrttype") or {}).get("name") or "", "lien": ONU_FICHE.format(id=o["jobId"]),
                    "date": (o.get("startDate") or "")[:10],
                    "texte": (f"Niveau : {o.get('jobLevel')} | Date limite : {(o.get('endDate') or '')[:10]}\n\n"
                              + _texte(o.get("jobDescription")))[:4000]})
    etapes.append([f"{len(res)} postes pour « {poste} »", "ok" if res else "ko"])
    return _resultat("onu", _filtre_lieu(res, lieu, etapes), etapes, maxi)


SITES = {"vie": vie, "onu": onu}
