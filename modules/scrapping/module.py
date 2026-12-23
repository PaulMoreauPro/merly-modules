"""Module Scrapping de Merly : la partie Python.

L'interface (ui.js) appelle ces fonctions une à une, site par site, pour montrer la progression.
Tout se passe sur l'ordinateur de l'ami : Merly lit les pages publiques des sites qu'il a choisis,
sans compte, sans IA. Rien n'est envoyé ailleurs.
"""
import base64
import ctypes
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
CHAMPS_ETAT = ("sites", "rech", "R", "apJours", "apQuand", "ordre", "parP", "histo", "apify", "dejaVu")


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
AUTRES = [
    {"id": "linkedin", "nm": "LinkedIn", "u": "https://www.linkedin.com/jobs/", "how": "apify", "k": "Via Apify", "cat": "gen", "d": "Cadres, commerce, export."},
    {"id": "indeed", "nm": "Indeed", "u": "https://fr.indeed.com/", "how": "apify", "k": "Via Apify", "cat": "gen", "d": "Le plus gros, tous métiers."},
    {"id": "vie", "nm": "VIE (Business France)", "u": "https://mon-vie-via.businessfrance.fr/offres/recherche", "how": "recette", "k": "Service officiel", "cat": "inter", "d": "Missions de 6 à 24 mois à l'étranger, pour les moins de 29 ans.", "recherche": True},
    {"id": "onu", "nm": "Nations unies", "u": "https://careers.un.org/", "how": "recette", "k": "Service officiel", "cat": "inter", "d": "Postes ouverts au Secrétariat de l'ONU, partout dans le monde.", "recherche": True},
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


def apify(ctx, site, poste, lieu, maxi=50, depuis="semaine", connus=None):
    """Une recherche LinkedIn ou Indeed par Apify, avec la première clé qui a encore du crédit."""
    ap = _sous("apify")
    cles = [c for c in _cles(ctx) if (c.get("reste") or 0) > 0.05]
    if not cles:
        raise RuntimeError("Aucune clé Apify avec du crédit. Ajoute une clé dans Mes sources, onglet Apify.")
    if connus is None:
        connus = [o.get("lien") for o in ctx.offres() if o.get("lien")]
    connus = set(connus)
    derniere = None
    for c in cles:
        try:
            offres = ap.collecter(_clair(c), site, poste, lieu, maxi=maxi, depuis=depuis)
            break
        except ap.CleRefusee as e:
            derniere = e
    else:
        raise RuntimeError(str(derniere))
    nouvelles = [o for o in offres if o["lien"] not in connus]
    try:
        cles_verifier(ctx)
    except Exception:  # noqa: BLE001 (le crédit sera relu la prochaine fois)
        pass
    return {"etat": "ok" if offres else "vide", "methode": "apify:" + site, "site": site, "total": len(offres),
            "offres": nouvelles, "raison": "" if offres else "Apify n'a trouvé aucune offre pour cette recherche.",
            "etapes": [[f"Robot Apify {site} lancé", "ok"], [f"{len(offres)} offres trouvées, {len(nouvelles)} nouvelles", "ok" if offres else "ko"]]}


FONCTIONS = {"tester": tester, "collecter": collecter, "etat": etat, "sauver": sauver, "annuaire": annuaire,
             "adresse": adresse, "chercher": chercher, "cle_ajouter": cle_ajouter, "cle_retirer": cle_retirer,
             "cles_verifier": cles_verifier, "apify": apify}
