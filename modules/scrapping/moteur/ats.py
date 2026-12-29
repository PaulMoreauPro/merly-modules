"""Lecteurs des logiciels de recrutement (ATS) qui ont un accès public en JSON.

C'est la partie la plus stable (retours de Crawler et Spider) : ces accès sont faits pour être lus.
Chaque lecteur renvoie une liste d'offres au format commun :
  {t: titre, e: employeur, v: ville, pays, c: contrat, tp: « plein », « partiel » ou vide, lien, date (AAAA-MM-JJ), texte (début de l'annonce)}
"""
import html
import re
import time
import urllib.parse

from . import reseau

TEXTE_MAX = 6000


def _propre(v):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(v or "")))).strip()


def _jour(v):
    """Date ISO ou horodatage en millisecondes -> AAAA-MM-JJ."""
    if isinstance(v, (int, float)) and v > 10**11:
        import datetime
        return datetime.datetime.utcfromtimestamp(v / 1000).strftime("%Y-%m-%d")
    m = re.match(r"\d{4}-\d{2}-\d{2}", str(v or ""))
    return m.group(0) if m else ""


def _mots(textes):
    return re.sub(r"[_\s-]+", " ", " ".join(str(x or "") for x in textes)).lower()


def _contrat(*textes):
    """Type de contrat en français, ou vide. « Full-time » n'en dit rien (voir _temps), « Contract » non plus :
    en anglais, cela peut être un CDD, une mission ou un indépendant."""
    t = _mots(textes)
    for motif, c in ((r"\bcdi\b|\bpermanent\b", "CDI"), (r"\bcdd\b|fixed term|\btemporary\b", "CDD"),
                     (r"\bstage\b|\bstagiaire\b|\bintern(?:ship)?s?\b", "Stage"), (r"altern|apprenti", "Alternance"),
                     (r"saisonn|\bseasonal\b", "Saisonnier"), (r"int[ée]rim", "Intérim")):
        if re.search(motif, t):
            return c
    return ""


def _temps(*textes):
    """Temps de travail : « plein », « partiel », ou vide si rien n'est dit ou si les deux le sont."""
    t = _mots(textes)
    partiel = re.search(r"part ?time|(?:temps|ou) partiel|\bmi temps", t)
    plein = re.search(r"full ?time|temps (?:plein|complet)|plein temps", t)
    return "" if bool(partiel) == bool(plein) else "partiel" if partiel else "plein"


def _offre(t, e, v, lien, date="", texte="", c="", pays="", tp=""):
    return {"t": _propre(t)[:200], "e": _propre(e)[:120], "v": _propre(v)[:120], "pays": pays, "c": c, "tp": tp,
            "lien": lien, "date": _jour(date), "texte": _propre(texte)[:TEXTE_MAX]}


# ---------- reconnaissance par l'adresse ----------
MOTIFS = [
    ("greenhouse", r"(?:job-)?boards(?:\.eu)?\.greenhouse\.io/(?:embed/job_board\?for=)?([\w-]+)"),
    ("lever", r"jobs(?:\.eu)?\.lever\.co/([\w.-]+)"),
    ("ashby", r"jobs\.ashbyhq\.com/([\w.%-]+)"),
    ("workable", r"apply\.workable\.com/([\w-]+)"),
    ("recruitee", r"([\w-]+)\.recruitee\.com"),
    ("smartrecruiters", r"(?:careers|jobs)\.smartrecruiters\.com/([\w-]+)"),
    ("workday", r"([\w-]+)\.(wd\d+)\.myworkdayjobs\.com/(?:[a-z]{2}-[A-Z]{2}/)?([\w-]+)"),
]
NOMS = {"greenhouse": "Greenhouse", "lever": "Lever", "ashby": "Ashby", "workable": "Workable",
        "recruitee": "Recruitee", "smartrecruiters": "SmartRecruiters", "workday": "Workday"}


def reconnaitre(texte):
    """Cherche un ATS connu dans une adresse (ou dans le code d'une page carrière). -> (plateforme, jeton) ou None."""
    for nom, motif in MOTIFS:
        m = re.search(motif, texte or "", re.I)
        if m:
            jeton = "|".join(m.groups()) if nom == "workday" else m.group(1)
            if jeton.lower() in ("embed", "v1", "api", "jobs", "www", "careers"):
                continue
            return nom, jeton
    return None


# ---------- lecteurs ----------
def greenhouse(jeton, maxi):
    for base in ("https://boards-api.greenhouse.io", "https://boards-api.eu.greenhouse.io"):
        try:
            d = reseau.ouvrir_json(f"{base}/v1/boards/{jeton}/jobs?content=true")
            break
        except reseau.Introuvable:
            continue
    else:
        raise reseau.Introuvable("société inconnue chez Greenhouse")
    nom = ""
    try:
        nom = reseau.ouvrir_json(f"{base}/v1/boards/{jeton}").get("name", "")
    except Exception:  # noqa: BLE001 (le nom est un bonus)
        pass
    return [_offre(j.get("title"), nom or _nom(jeton), (j.get("location") or {}).get("name"), j.get("absolute_url"),
                   j.get("first_published") or j.get("updated_at"), html.unescape(j.get("content") or ""),
                   _contrat(j.get("title")), tp=_temps(j.get("title")))
            for j in d.get("jobs", [])[:maxi]]


def lever(jeton, maxi):
    for base in ("https://api.lever.co", "https://api.eu.lever.co"):
        try:
            d = reseau.ouvrir_json(f"{base}/v0/postings/{jeton}?mode=json")
            break
        except reseau.Introuvable:
            continue
    else:
        raise reseau.Introuvable("société inconnue chez Lever")
    return [_offre(j.get("text"), _nom(jeton), (j.get("categories") or {}).get("location"), j.get("hostedUrl"),
                   j.get("createdAt"), j.get("descriptionPlain"),
                   _contrat((j.get("categories") or {}).get("commitment"), j.get("text")),
                   tp=_temps((j.get("categories") or {}).get("commitment"), j.get("text")))
            for j in d[:maxi]]


def _nom(jeton):
    return jeton.replace("-", " ").title() if jeton.islower() else jeton


def ashby(jeton, maxi):
    d = reseau.ouvrir_json(f"https://api.ashbyhq.com/posting-api/job-board/{jeton}?includeCompensation=true")
    return [_offre(j.get("title"), _nom(jeton), j.get("location"), j.get("jobUrl"), j.get("publishedAt"),
                   j.get("descriptionPlain"), _contrat(j.get("employmentType"), j.get("title")),
                   tp=_temps(j.get("employmentType"), j.get("title")))
            for j in d.get("jobs", []) if j.get("isListed", True)][:maxi]


def workable(jeton, maxi):
    d = reseau.ouvrir_json(f"https://apply.workable.com/api/v1/widget/accounts/{jeton}?details=true")
    nom = d.get("name") or jeton
    return [_offre(j.get("title"), nom, j.get("city") or (j.get("locations") or [{}])[0].get("city"),
                   j.get("url") or j.get("shortlink"), j.get("published_on") or j.get("created_at"),
                   j.get("description"), _contrat(j.get("employment_type"), j.get("title")), j.get("country") or "",
                   _temps(j.get("employment_type"), j.get("title")))
            for j in d.get("jobs", [])[:maxi]]


def recruitee(jeton, maxi):
    d = reseau.ouvrir_json(f"https://{jeton}.recruitee.com/api/offers/")
    return [_offre(j.get("title"), j.get("company_name") or jeton, j.get("city") or j.get("location"),
                   j.get("careers_url"), j.get("published_at") or j.get("created_at"), j.get("description"),
                   _contrat(j.get("employment_type_code"), j.get("title")), j.get("country") or "",
                   _temps(j.get("employment_type_code"), j.get("title")))
            for j in d.get("offers", [])[:maxi]]


def smartrecruiters(jeton, maxi):
    d = reseau.ouvrir_json(f"https://api.smartrecruiters.com/v1/companies/{jeton}/postings?limit={min(maxi, 100)}")
    res = []
    for j in d.get("content", [])[:maxi]:
        lieu = j.get("location") or {}
        res.append(_offre(j.get("name"), (j.get("company") or {}).get("name") or jeton, lieu.get("city"),
                          f"https://jobs.smartrecruiters.com/{jeton}/{j.get('id')}", j.get("releasedDate"), "",
                          _contrat((j.get("typeOfEmployment") or {}).get("label"), j.get("name")),
                          (lieu.get("country") or "").upper(),
                          _temps((j.get("typeOfEmployment") or {}).get("label"), j.get("name"))))
    return res


def workday(jeton, maxi):
    tenant, serveur, site = jeton.split("|")
    hote = f"https://{tenant}.{serveur}.myworkdayjobs.com"
    res, offset = [], 0
    while len(res) < maxi:
        d = reseau.ouvrir_json(f"{hote}/wday/cxs/{tenant}/{site}/jobs",
                               json_corps={"appliedFacets": {}, "limit": 20, "offset": offset, "searchText": ""})
        lot = d.get("jobPostings", [])
        for j in lot:
            res.append(_offre(j.get("title"), _nom(tenant), j.get("locationsText"),
                              f"{hote}/{site}{j.get('externalPath', '')}", "", "", _contrat(j.get("title")),
                              tp=_temps(j.get("title"))))
        offset += 20
        if not lot or offset >= d.get("total", 0):
            break
    return res[:maxi]


def _fiche_smartrecruiters(jeton, lien):
    d = reseau.ouvrir_json(f"https://api.smartrecruiters.com/v1/companies/{jeton}/postings/{lien.rsplit('/', 1)[-1]}")
    s = (d.get("jobAd") or {}).get("sections") or {}
    textes = [(s.get(k) or {}).get("text") or "" for k in ("jobDescription", "qualifications", "additionalInformation", "companyDescription")]
    return "\n\n".join(t for t in textes if t), ""


def _fiche_workday(jeton, lien):
    tenant, _, site = jeton.split("|")
    hote, chemin = lien.split(f"/{site}/", 1)
    i = reseau.ouvrir_json(f"{hote}/wday/cxs/{tenant}/{site}/{chemin}").get("jobPostingInfo") or {}
    return i.get("jobDescription") or "", i.get("startDate") or ""


PAUSE, ATTENTE = .4, 6    # secondes entre deux fiches, et avant de redemander une fiche refusée
FICHES = {"smartrecruiters": _fiche_smartrecruiters, "workday": _fiche_workday}


def completer(plateforme, jeton, offres, connus=(), maxi=60):
    """Ces logiciels ne donnent pas la description dans leur liste : Merly ouvre la fiche des offres nouvelles, `maxi` au plus.
    -> (offres nouvelles lues, nombre laissé pour le prochain plumage). Une fiche illisible rend l'offre sans texte.
    Si le site demande de ralentir, Merly attend une fois, puis remet la suite au prochain plumage."""
    lire_fiche = FICHES.get(plateforme)
    if not lire_fiche:
        return offres, 0
    neuves = [o for o in offres if o["lien"] not in connus]
    attendu = False
    for i, o in enumerate(neuves[:maxi]):
        time.sleep(PAUSE)
        try:
            try:
                texte, date = lire_fiche(urllib.parse.unquote(jeton), o["lien"])
            except reseau.Bloque:
                if attendu:
                    raise
                attendu = True
                time.sleep(ATTENTE)
                texte, date = lire_fiche(urllib.parse.unquote(jeton), o["lien"])
        except reseau.Bloque:
            if not i:
                raise                       # aucune fiche lue : le site refuse, et le plumage le dit
            return neuves[:i], len(neuves) - i
        except (OSError, ValueError, AttributeError, reseau.Introuvable):
            continue
        o["texte"], o["date"] = _propre(texte)[:TEXTE_MAX], o["date"] or _jour(date)
    return neuves[:maxi], len(neuves[maxi:])


LECTEURS = {"greenhouse": greenhouse, "lever": lever, "ashby": ashby, "workable": workable,
            "recruitee": recruitee, "smartrecruiters": smartrecruiters, "workday": workday}


def lire(plateforme, jeton, maxi=500):
    return LECTEURS[plateforme](urllib.parse.unquote(jeton), maxi)
