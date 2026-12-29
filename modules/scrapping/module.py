"""Module Scrapping de Merly : la partie Python.

L'interface (ui.js) appelle ces fonctions une à une, site par site, pour montrer la progression.
Tout se passe sur l'ordinateur de l'ami : Merly lit les pages publiques des sites qu'il a choisis,
sans compte, sans IA. Rien n'est envoyé ailleurs.
"""
import base64
import ctypes
import hashlib
import importlib
import importlib.util
import os
import re
import sys
import time
from datetime import date, datetime
from datetime import time as dtime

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


def _sous(nom):
    _moteur()
    return importlib.import_module(_PAQUET + "." + nom)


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


# ---------- 1.1 : réglages de l'onglet Mes sources (sites, recherches, moments, historique) ----------
CHAMPS_ETAT = ("sites", "rech", "R", "apJours", "apQuand", "ordre", "parP", "histo", "apify", "dejaVu", "passe", "apEssai", "arretLe")


def etat(ctx):
    """Ce que l'ami a réglé. Les clés Apify ne sortent jamais en entier : seulement les 4 derniers signes."""
    res = {k: ctx.lire(k) for k in CHAMPS_ETAT}
    res["cles"] = [{"nm": c.get("nm"), "mk": c.get("mk"), "reste": c.get("reste"), "max": c.get("max")}
                   for c in _cles(ctx)]
    return res


def sauver(ctx, donnees):
    for k, v in (donnees or {}).items():
        if k in CHAMPS_ETAT:
            ctx.ecrire(k, v)
    return True


# Sites de l'annuaire lus autrement que par une recette : via Apify (ils bloquent les robots) ou par leur API publique.
# Les sites carrière d'une seule entreprise n'y sont pas : l'ami les ajoute en collant l'adresse de leur page d'offres.
# VIE et ONU (moteur/apis.py) ne sont plus proposés dans l'annuaire : réservés, à rendre dispo plus tard.
AUTRES = [
    {"id": "linkedin", "nm": "LinkedIn", "u": "https://www.linkedin.com/jobs/", "how": "apify", "k": "Via Apify", "cat": "gen", "d": "Cadres, commerce, export."},
    {"id": "indeed", "nm": "Indeed", "u": "https://fr.indeed.com/", "how": "apify", "k": "Via Apify", "cat": "gen", "d": "Le plus gros, tous métiers."},
]


def annuaire(ctx):
    """L'annuaire : les sites que Merly sait lire (recettes), puis ceux via Apify ou pas encore lisibles."""
    _, r = _moteur()
    res = [{"id": x["id"], "nm": x.get("nom", x["id"]), "u": x.get("u", ""), "how": "recette" if x.get("recherche") else "auto",
            "k": x.get("k", "Recette Merly"), "cat": x.get("cat", "gen"), "d": x.get("d", ""), "domaines": x["domaines"],
            "recherche": bool(x.get("recherche"))} for x in r.charger()]
    return res + [dict(a) for a in AUTRES]


def adresse(ctx, recette_id, poste, lieu):
    """Adresse de recherche d'un site de l'annuaire pour un métier et un lieu. -> {url, lieu}."""
    _, r = _moteur()
    rec = next((x for x in r.charger() if x["id"] == recette_id and x.get("recherche")), None)
    if not rec:
        raise RuntimeError("Ce site ne sait pas encore chercher par métier.")
    url, expl = _sous("lieux").adresse(rec, poste, lieu)
    return {"url": url, "lieu": expl}


def chercher(ctx, recette_id, poste, lieu, connus=None):
    """Une recherche (métier + lieu) sur un site de l'annuaire."""
    apis = _sous("apis")
    if recette_id in apis.SITES:
        if connus is None:
            connus = [o.get("lien") for o in ctx.offres() if o.get("lien")]
        connus = set(connus)
        res = _propre(apis.SITES[recette_id](poste, lieu))
        res["offres"] = [o for o in res["offres"] if o["lien"] not in connus]
        return res
    a = adresse(ctx, recette_id, poste, lieu)
    res = collecter(ctx, a["url"], connus)
    res["etapes"] = [[f"Lieu compris : {a['lieu']}", "ok"]] + (res.get("etapes") or [])
    res["url"] = a["url"]
    zone = re.search(r"[?&]zonegeo=(\w+)", a["url"])
    if zone:
        res["offres"], n = _sous("lieux").hors_departement(zone.group(1), res.get("offres") or [])
        if n:
            res["total"] = max(0, (res.get("total") or 0) - n)
            res["etapes"].append([f"{n} offre{'s' if n > 1 else ''} hors du département demandé, laissée{'s' if n > 1 else ''} de côté", "ok"])
    return res


# ---------- clés Apify : chiffrées par Windows (DPAPI), lisibles seulement par cette session Windows ----------
class _Blob(ctypes.Structure):
    _fields_ = [("cbData", ctypes.c_uint32), ("pbData", ctypes.POINTER(ctypes.c_char))]


_SEL = b"merly-scrapping-apify"


def _dpapi(donnees, chiffrer):
    if os.name != "nt":
        raise RuntimeError("Le chiffrement des clés demande Windows.")
    c32, k32 = ctypes.windll.crypt32, ctypes.windll.kernel32
    tampon, sel = ctypes.create_string_buffer(donnees, len(donnees)), ctypes.create_string_buffer(_SEL, len(_SEL))
    entree = _Blob(len(donnees), ctypes.cast(tampon, ctypes.POINTER(ctypes.c_char)))
    ent = _Blob(len(_SEL), ctypes.cast(sel, ctypes.POINTER(ctypes.c_char)))
    sortie = _Blob()
    f = c32.CryptProtectData if chiffrer else c32.CryptUnprotectData
    if not f(ctypes.byref(entree), None, ctypes.byref(ent), None, None, 0x1, ctypes.byref(sortie)):
        raise RuntimeError("Windows n'a pas pu " + ("chiffrer" if chiffrer else "déchiffrer") + " la clé Apify : ajoute-la de nouveau.")
    try:
        return ctypes.string_at(sortie.pbData, sortie.cbData)
    finally:
        k32.LocalFree(sortie.pbData)


def _chiffrer(cle):
    return "dpapi:" + base64.b64encode(_dpapi(cle.encode(), True)).decode()


def _clair(c):
    return _dpapi(base64.b64decode(c["chif"][6:]), False).decode()


def _cles(ctx):
    """Les clés enregistrées. Une clé d'avant la 1.1.1 (en clair) est chiffrée au passage."""
    cles, change = ctx.lire("cles", []) or [], False
    for c in cles:
        if "cle" in c:
            k = c.pop("cle")
            c["chif"], c["mk"] = _chiffrer(k), k[-4:]
            change = True
    if change:
        ctx.ecrire("cles", cles)
    return cles


def cle_ajouter(ctx, cle):
    """Vérifie une clé Apify auprès d'Apify puis la garde chiffrée sur cet ordinateur."""
    ap = _sous("apify")
    cle = (cle or "").strip()
    info = ap.verifier(cle)
    cles = []
    for c in _cles(ctx):
        try:
            if _clair(c) == cle:
                continue
        except RuntimeError:
            pass
        cles.append(c)
    cles.append({"nm": f"Compte {len(cles) + 1}", "chif": _chiffrer(cle), "mk": cle[-4:], "reste": info["reste"], "max": info["max"]})
    ctx.ecrire("cles", cles)
    return {"mk": cle[-4:], "reste": info["reste"], "max": info["max"]}


def cle_retirer(ctx, i):
    cles = _cles(ctx)
    if 0 <= int(i) < len(cles):
        cles.pop(int(i))
        for n, c in enumerate(cles):
            c["nm"] = f"Compte {n + 1}"
        ctx.ecrire("cles", cles)
    return True


def cles_verifier(ctx):
    """Met à jour le crédit restant de chaque clé. Une clé refusée est signalée, pas effacée."""
    ap = _sous("apify")
    cles, res = _cles(ctx), []
    for c in cles:
        try:
            info = ap.verifier(_clair(c))
            c["reste"], c["max"], err = info["reste"], info["max"], ""
        except RuntimeError as e:
            err = str(e)
        res.append({"nm": c["nm"], "mk": c.get("mk"), "reste": c.get("reste"), "max": c.get("max"), "erreur": err})
    ctx.ecrire("cles", cles)
    return res


# Robots Apify en route : la clé (chiffrée) reste ici, l'interface ne connaît que le numéro du robot.
_ROBOTS = {}
_FIN = ("SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT")
_FERME = {"oui": False, "lancements": 0}


def _marque(c):
    """Reconnaît une clé enregistrée sans rien écrire de la clé."""
    return hashlib.sha256(c["chif"].encode()).hexdigest()[:12]


def _noter(ctx, run, note):
    """Garde dans la base un robot payé tant que ses offres ne sont pas rangées, au cas où Merly se ferme. Jamais la clé."""
    ctx.ecrire("robots", {**(ctx.lire("robots") or {}), run: note})


def apify_rangees(ctx, runs):
    """Les offres de ces robots sont dans la base : il n'y a plus rien à reprendre."""
    ctx.ecrire("robots", {k: v for k, v in (ctx.lire("robots") or {}).items() if k not in set(runs or [])})
    return True


def apify_lancer(ctx, site, poste, lieu, maxi=50, depuis="semaine", nom=""):
    """Lance UNE recherche LinkedIn ou Indeed, avec la première clé qui a encore du crédit.
    On n'essaie la clé suivante que si Apify a refusé la précédente : rien n'a alors été lancé."""
    if _FERME["oui"]:
        raise RuntimeError("Merly se ferme.")
    _FERME["lancements"] += 1
    try:
        return _lancer(ctx, site, poste, lieu, maxi, depuis, nom)
    finally:
        _FERME["lancements"] -= 1


def _lancer(ctx, site, poste, lieu, maxi, depuis, nom):
    ap = _sous("apify")
    cles = [c for c in _cles(ctx) if (c.get("reste") or 0) > 0.05]
    if not cles:
        raise RuntimeError("Aucune clé Apify avec du crédit. Ajoute une clé dans Mes sources, onglet Apify.")
    derniere = None
    for c in cles:
        try:
            r = ap.lancer(_clair(c), site, poste, lieu, maxi=maxi, depuis=depuis)
            break
        except ap.CleRefusee as e:
            derniere = e
    else:
        raise RuntimeError(str(derniere))
    _ROBOTS[r["run"]] = {"chif": c["chif"], "data": r["data"], "site": site, "debut": time.monotonic()}
    _noter(ctx, r["run"], {"data": r["data"], "site": site, "nom": str(nom or site)[:60], "cle": _marque(c), "quand": int(time.time())})
    return {"run": r["run"]}


def _robot(run):
    if run not in _ROBOTS:
        raise RuntimeError("Merly ne suit plus ce robot Apify.")
    return _ROBOTS[run]


def apify_suivre(ctx, run):
    """-> {"fini"}, avec "trop" quand le délai est dépassé, ou "rate" (une phrase) quand le robot
    s'est arrêté avant la fin. Dans ces deux cas, appeler apify_finir : ce qui est trouvé est déjà payé."""
    ap, x = _sous("apify"), _robot(run)
    try:
        etat = ap.suivre(_clair(x), run)
    except ap.CleRefusee as e:  # crédit épuisé ou clé retirée pendant la recherche
        return {"fini": False, "rate": str(e)}
    except RuntimeError:  # coupure passagère : le robot tourne toujours, on relit au prochain tour
        etat = ""
    if etat == "SUCCEEDED":
        return {"fini": True}
    if etat == "TIMED-OUT" or time.monotonic() - x["debut"] > ap.DELAI:
        x["mort"] = etat == "TIMED-OUT"
        return {"fini": False, "trop": True}
    if etat in ("FAILED", "ABORTED"):
        x["mort"] = True
        return {"fini": False, "rate": "Le robot Apify a échoué. Merly ne le relance pas, pour garder ton crédit." if etat == "FAILED"
                else "Le robot Apify a été arrêté avant la fin, depuis Apify ou faute de crédit."}
    return {"fini": False}


def apify_lire(ctx, run, connus=None):
    """Les offres d'un robot terminé. Lire est gratuit : en cas de coupure, on réessaie deux fois."""
    ap, x = _sous("apify"), _robot(run)
    if connus is None:
        connus = [o.get("lien") for o in ctx.offres() if o.get("lien")]
    connus, site = set(connus), x["site"]
    for reste in (2, 1, 0):
        try:
            offres = ap.lire(_clair(x), x["data"])
            break
        except RuntimeError:
            if not reste:
                raise
    _ROBOTS.pop(run, None)
    return _resultat(ctx, site, offres, connus)


def _resultat(ctx, site, offres, connus):
    nouvelles = [o for o in offres if o["lien"] not in connus]
    try:
        cles_verifier(ctx)
    except Exception:  # noqa: BLE001 (le crédit sera relu la prochaine fois)
        pass
    return {"etat": "ok" if offres else "vide", "methode": "apify:" + site, "site": site, "total": len(offres),
            "offres": nouvelles, "raison": "" if offres else "Apify n'a trouvé aucune offre pour cette recherche.",
            "etapes": [[f"Robot Apify {site} lancé", "ok"], [f"{len(offres)} offres trouvées, {len(nouvelles)} nouvelles", "ok" if offres else "ko"]]}


def _stopper(ap, x, run):
    """Arrête le robot chez Apify. True s'il ne tourne plus."""
    for _ in range(2):
        try:
            ap.arreter(_clair(x), run)
            return True
        except RuntimeError:
            pass
    try:  # refus d'Apify : le robot était peut-être déjà fini
        return ap.suivre(_clair(x), run) in _FIN
    except RuntimeError:
        return False


def apify_finir(ctx, run, connus=None):
    """Délai dépassé, robot en échec ou « Arrêter » : arrête le robot, puis lit UNE fois ce qu'il avait déjà trouvé (déjà payé).
    -> {"arrete", "lu"} et, si la lecture a marché, les mêmes champs qu'apify_lire. Ne lance jamais rien."""
    ap, x = _sous("apify"), _robot(run)
    if connus is None:
        connus = [o.get("lien") for o in ctx.offres() if o.get("lien")]
    arrete = bool(x.get("mort")) or _stopper(ap, x, run)
    _ROBOTS.pop(run, None)
    try:
        offres = ap.lire(_clair(x), x["data"])
    except RuntimeError:
        return {"arrete": arrete, "lu": False}
    return {"arrete": arrete, "lu": True, **_resultat(ctx, x["site"], offres, set(connus))}


def fermer(ctx):
    """Merly se ferme : demander à Apify d'arrêter le robot en route. Ses offres seront lues au prochain démarrage."""
    _FERME["oui"] = True
    ap = _sous("apify")
    while _FERME["lancements"]:  # un lancement attend encore son numéro de robot
        time.sleep(0.05)
    for run, x in list(_ROBOTS.items()):
        if not x.get("mort"):
            _stopper(ap, x, run)


def apify_reprendre(ctx, connus=None):
    """Au démarrage : lit les offres des robots laissés en route quand Merly s'est fermé. Ne lance jamais rien.
    -> une entrée par robot, comme apify_finir, avec "run" et "nom". Sans internet, le robot attend le démarrage suivant."""
    notes = ctx.lire("robots") or {}
    if not notes:
        return []
    ap, cles, res = _sous("apify"), {_marque(c): c for c in _cles(ctx)}, []
    if connus is None:
        connus = [o.get("lien") for o in ctx.offres() if o.get("lien")]
    for run, n in notes.items():
        if run in _ROBOTS:
            continue
        d = {"run": run, "nom": n["nom"], "arrete": True, "lu": False}
        x = cles.get(n["cle"])
        if x:
            try:
                try:
                    fini = ap.suivre(_clair(x), run) in _FIN
                except ap.SansReponse:
                    raise
                except RuntimeError:
                    fini = False
                d["arrete"] = fini or _stopper(ap, x, run)
                offres = ap.lire(_clair(x), n["data"])
                d.update(_resultat(ctx, n["site"], offres, set(connus)), lu=True)
            except ap.SansReponse:
                if time.time() - n["quand"] < 7 * 86400:
                    continue
            except RuntimeError:
                pass
        res.append(d)
    return res


# ---------------------------------------------------------------- profil : ce que Scrapping laisse exporter (merly/profil.py)
# Reste ici : historique, chiffres des sites et des recherches, liens déjà vus, robots en route.
_DEPART = {"quand": "demande", "heure": "09:00", "plafond": "0,50 $", "prio": "li", "pauseVide": "3", "pal": 1, "ageMax": "30"}   # SCD dans ui.js
_VALEURS = {"quand": {"demande": "Quand je clique", "ouverture": "À l'ouverture", "jour": "Chaque jour"}, "plafond": ("0,25 $", "0,50 $", "1 $"),
            "prio": {"li": "LinkedIn d'abord", "in": "Indeed d'abord", "eg": "Moitié-moitié"}, "pauseVide": ("2", "3", "5"), "pal": {1: "Miel", 3: "Miel et sauge"},
            "ageMax": {"7": "7 jours", "30": "30 jours", "90": "3 mois", "0": "toutes"}}
_ORDRE = {"garde": "Les plus gardées d'abord", "trouve": "Le plus d'offres d'abord", "tour": "Chacune son tour", "manuel": "Mon ordre",
          "nouv": "Nouvelles d'abord", "mix": "Mélange"}
_PARP = ("1", "3", "5", "toutes")
_TYPES = ("recette", "auto", "direct", "apify", "attente")
_JOURS = ("dimanche", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi")
_ID = r"[A-Za-z0-9][A-Za-z0-9_-]{0,59}"
PROFIL = {"format": 1, "cles": ("sites", "rech", "R", "ordre", "parP", "apJours", "apQuand"),
          "fixes": {*_TYPES, *_ORDRE, *_PARP, *(x for V in _VALEURS.values() for x in V if isinstance(x, str)), "main", "jours"}}


def _sans_site(n, pourquoi):
    return [f"{n} site{'s' if n > 1 else ''} {pourquoi}"] if n else []


def _ou(r):
    return re.sub(r"(?i)\s*et alentours.*$", "", str(r.get("l") or ""))


def profil_lire(ctx, p):
    sites, rate = [], 0
    for s in ctx.lire("sites") or []:
        if s.get("retire"):
            continue
        try:
            sites.append(_site({"id": s.get("id"), "ann": s.get("ann") or None, "url": s.get("url") or None, "nm": p.propre(s.get("nm"), 200),
                                "type": s.get("type"), "rech": 1 if s.get("rech") else 0, "on": 1 if s.get("on") else 0}, p))
        except p.Refus:
            rate += 1
    rech = [{"t": p.propre(r.get("t"), 200), "l": p.propre(_ou(r), 120), "pause": 1 if r.get("pause") else 0}
            for r in ctx.lire("rech") or [] if not r.get("retire")]
    R = {**_DEPART, **{k: v for k, v in (ctx.lire("R") or {}).items() if k in _DEPART and v is not None}}
    R["pal"] = 3 if str(R["pal"]) == "3" else 1
    R.update({k: _DEPART[k] for k in _VALEURS if R[k] not in _VALEURS[k]})   # valeur vide ou inconnue : celle de départ, comme à l'écran
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", str(R["heure"])):
        R["heure"] = _DEPART["heure"]
    ordre, par = ctx.lire("ordre"), str(ctx.lire("parP") or "3")
    return {"sites": sites, "rech": [r for r in rech if r["t"]], "R": R, "ordre": ordre if ordre in _ORDRE else "garde", "parP": par if par in _PARP else "3",
            "apJours": sorted({j for j in ctx.lire("apJours", [1]) if j in range(7)}),
            "apQuand": "jours" if ctx.lire("apQuand") == "jours" else "main"}, _sans_site(rate, "à l'adresse inhabituelle")


def profil_partager(d, tri):
    connus, sites, rate = {a["id"]: a for a in annuaire(None)}, [], 0
    for s in d["sites"]:
        a = connus.get(s["ann"])
        if a and s["url"] in (None, a["u"]):                   # site de l'annuaire : rien ne vient de la personne
            tri.sur(a["id"], a["nm"], a["u"])
            ok, s = True, {**s, "nm": a["nm"]}
        else:                                                  # adresse collée : montrée, ou retirée. Jamais coupée, elle ne marcherait plus
            ok = bool(s["url"]) and tri.libre("Site", f"{s['nm']} : {s['url']}", s["nm"], adresse=s["url"])
            s = {**s, "ann": a["id"] if a else None}
            a and tri.sur(a["id"])
        rate += ok is False
        if ok:
            tri.sur(f"s{len(sites) + 1}")
            sites.append({**s, "id": f"s{len(sites) + 1}"})    # numéro neutre
    ret = [f"{rate} site{'s' if rate > 1 else ''}"] * bool(rate)
    lieux = {r["l"] for r in d["rech"] if r["l"]}
    if lieux:
        ret.append(f"{len(lieux)} lieu{'x' if len(lieux) > 1 else ''} de recherche")
    avis = {t: tri.libre("Recherche", t) for t in dict.fromkeys(r["t"] for r in d["rech"])}
    n = sum(ok is False for ok in avis.values())
    if n:
        ret.append(f"{n} métier{'s' if n > 1 else ''} de recherche")
    # sans les lieux, « Caviste à A » et « Caviste à B » ne font plus qu'une recherche, en pause seulement si les deux l'étaient
    rech = {}
    for r in d["rech"]:
        if avis[r["t"]]:
            rech.setdefault(r["t"], {"t": r["t"], "l": "", "pause": 1})["pause"] &= r["pause"]
    d["sites"], d["rech"] = sites, list(rech.values())
    tri.sur(d["R"]["heure"])
    return d, ret


def _site(s, p):
    x = {"id": p.motif(p.dico(s).get("id"), _ID), "ann": None if s.get("ann") is None else p.motif(s["ann"], _ID),
         "url": None if s.get("url") is None else p.adresse(s["url"]), "nm": p.texte(s.get("nm"), 200), "type": p.parmi(s.get("type"), _TYPES),
         "rech": p.entier(s.get("rech"), 0, 1), "on": p.entier(s.get("on"), 0, 1)}
    if not x["ann"] and not x["url"]:
        raise p.Refus("Un site n'a pas d'adresse.")
    return x


def profil_controler(d, p, partage):
    R = p.dico(d.get("R"))
    sites = [_site(s, p) for s in p.liste(d.get("sites"), 500)]
    p.uniques([s["id"] for s in sites])
    rech = [{"t": p.texte(p.dico(r).get("t"), 200), "l": "" if partage else p.texte(r.get("l"), 120, vide=True), "pause": p.entier(r.get("pause"), 0, 1)}
            for r in p.liste(d.get("rech"), 500)]
    return {"sites": sites, "rech": rech, "ordre": p.parmi(d.get("ordre"), _ORDRE), "parP": p.parmi(d.get("parP"), _PARP),
            "R": {**{k: p.parmi(R.get(k), v) for k, v in _VALEURS.items()}, "heure": p.motif(R.get("heure"), r"(?:[01]\d|2[0-3]):[0-5]\d")},
            "apJours": p.uniques([p.entier(j, 0, 6) for j in p.liste(d.get("apJours"), 7)]), "apQuand": p.parmi(d.get("apQuand"), ("main", "jours"))}


def profil_fusionner(ctx, d, partage):
    """Remplace les sites et les recherches. Ceux qui sont déjà ici gardent leurs chiffres ; ceux retirés d'ici restent « retirés »."""
    ici_s, ici_r = ctx.lire("sites") or [], ctx.lire("rech") or []
    voulus = d["sites"]
    if partage:                                                # numéros neutres (s1, s2) : même adresse, c'est le site d'ici ; sinon il reçoit un numéro à lui
        memes, voulus, t0 = {(s.get("url") or None, s.get("ann") or None): s.get("id") for s in ici_s}, [], int(time.time() * 1000)
        for i, s in enumerate(d["sites"]):
            voulus.append({**s, "id": memes.pop((s["url"], s["ann"]), None) or f"n{t0:x}p{i}"})
    par, sites, pris = {s.get("id"): s for s in ici_s}, [], set()
    for s in voulus:
        v = par.get(s["id"])
        if v and (v.get("url") or None, v.get("ann") or None) != (s["url"], s["ann"]):
            v = None                                           # même numéro, autre site : pas les mêmes chiffres
        n = dict(v or {"etat": ["nv", "pas encore plumé"], "total": 0, "methode": "", "neuf": 0, "jours": {}, "hist": [], "dur": 0, "dern": "",
                       "q": ("Avec tes recherches" if s["rech"] else "Page carrière (adresse collée)") + (" · via Apify" if s["type"] == "apify" else "")})
        n.update(s)
        n.pop("retire", None)
        sites.append(n)
        pris.add(s["id"])
    sites += [s for s in ici_s if s.get("retire") and s.get("id") not in pris]
    voulu = d["rech"]
    if partage:                                                # un profil partagé n'a pas de lieu : les tiens restent
        lieux = list(dict.fromkeys(_ou(r) for r in ici_r if not r.get("retire") and r.get("l"))) or [""]
        if len(lieux) * len(voulu) > 100:
            lieux = lieux[:1]
        voulu = [{**r, "l": x} for r in voulu for x in lieux]
    rech, prises = [], set()
    for i, r in enumerate(voulu):
        v = next((x for x in ici_r if (x.get("t"), _ou(x)) == (r["t"], r["l"]) and x.get("id") not in prises), None)
        n = dict(v or {"id": f"r{int(time.time() * 1000):x}p{i}", "d": 99, "nouv": 1, "f": {}, "g": {}})
        n.update(t=r["t"], l=r["l"], pause=r["pause"])
        n.pop("retire", None)
        rech.append(n)
        prises.add(n["id"])
    rech += [r for r in ici_r if r.get("retire") and r.get("id") not in prises]
    # un import ne lance rien : Apify attend un clic, et le plumage gratuit automatique est arrêté jusqu'à la fin de la journée (scMoments, ui.js)
    soir = int(datetime.combine(date.today(), dtime(23, 59, 59)).timestamp() * 1000)
    return {"sites": sites, "rech": rech, "R": {**(ctx.lire("R") or {}), **d["R"]}, "ordre": d["ordre"], "parP": d["parP"], "apJours": d["apJours"],
            "apQuand": "main", "arretLe": soir}


def profil_resumer(d):
    def liste(L, rien):
        return ", ".join(dict.fromkeys(L)) or rien
    R, V = d["R"], _VALEURS
    lieux = [r["l"] for r in d["rech"] if r["l"]]
    noms = [s["nm"] + (f" ({s['url'].split('://', 1)[1]})" if s["url"] and not s["ann"] else "") + ("" if s["on"] else " (en pause)") for s in d["sites"]]
    r = [["Métiers", liste([x["t"] + (" (en pause)" if x["pause"] else "") for x in d["rech"]], "aucun")]]
    if lieux:
        r.append(["Lieux", liste(lieux, "")])
    r += [["Sites", f"{len(noms)} : {', '.join(noms)}" if noms else "aucun"],
          ["Plumage", V["quand"][R["quand"]] + (f", {R['heure']}" if R["quand"] == "jour" else "")],
          ["Collecte Apify", "Quand je clique" if d["apQuand"] == "main" else "Certains jours : " + liste([_JOURS[j] for j in d["apJours"]], "aucun")],
          ["Apify, au plus", f"{R['plafond']} par plumage, {V['prio'][R['prio']]}"],
          ["Ordre des recherches", f"{_ORDRE[d['ordre']]}, {d['parP']} par plumage"], ["Offres publiées depuis", V["ageMax"][R["ageMax"]]],
          ["Prévenir d'un site vide", f"après {R['pauseVide']} plumages"], ["Couleurs", V["pal"][R["pal"]]]]
    return r


def profil_prevenir(d):
    r = ["Collecte Apify : « Certains jours » dans le fichier, remise à « Quand je clique »."] if d["apQuand"] == "jours" else []
    if d["R"]["quand"] == "jour":
        r.append(f"Plumage chaque jour à {d['R']['heure']} : rien aujourd'hui, le premier partira demain à {d['R']['heure']} si Merly est ouvert.")
    elif d["R"]["quand"] == "ouverture":
        r.append("Plumage à l'ouverture : rien aujourd'hui, le premier partira la prochaine fois que tu ouvriras Merly, à partir de demain.")
    return r


def profil_cles(ctx):
    """-> (clés en clair, nombre de clés que cette session Windows ne sait plus lire). Pour le fichier « Pour moi », jamais pour l'écran."""
    L, rate = [], 0
    for c in _cles(ctx):
        try:
            L.append(_clair(c))
        except (RuntimeError, ValueError, KeyError):
            rate += 1
    return list(dict.fromkeys(L)), rate


def profil_ajouter_cles(ctx, neuves):
    """Les clés du fichier, chiffrées par Windows, à la suite de celles d'ici. Leur crédit sera lu par la page Mes sources."""
    cles, la = _cles(ctx), set(profil_cles(ctx)[0])
    for k in neuves:
        if k not in la:
            cles.append({"nm": f"Compte {len(cles) + 1}", "chif": _chiffrer(k), "mk": k[-4:], "reste": None, "max": None})
    return {"cles": cles, "apify": 1, "apQuand": "main"}


def calmer(ctx):
    """Une ancienne sauvegarde vient d'être remise : elle ne sait pas ce qui a déjà tourné aujourd'hui. Rien ne repart tout seul, surtout pas de payant."""
    for k in ("arretLe", "apEssai"):
        ctx.ecrire(k, int(time.time() * 1000))


FONCTIONS = {"tester": tester, "collecter": collecter, "etat": etat, "sauver": sauver, "annuaire": annuaire,
             "adresse": adresse, "chercher": chercher, "cle_ajouter": cle_ajouter, "cle_retirer": cle_retirer,
             "cles_verifier": cles_verifier, "apify_lancer": apify_lancer, "apify_suivre": apify_suivre,
             "apify_lire": apify_lire, "apify_finir": apify_finir,
             "apify_rangees": apify_rangees, "apify_reprendre": apify_reprendre}
