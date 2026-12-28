"""Accès réseau du module Scrapping : poli, prudent, jamais d'échec silencieux.

Règles reprises des retours de Spider et Crawler :
- au plus une requête à la fois par site, avec une pause entre deux (PAUSE secondes) ;
- 401, 403, 429 = le site bloque : on s'arrête sur ce site, on ne réessaie pas en boucle ;
- 200 avec une page vide ou un « vérifiez que vous êtes humain » = blocage aussi.
"""
import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0 Safari/537.36")
PAUSE = 1.0
_dernier = {}
_verrou = threading.Lock()

SIGNES_ROBOT = ("captcha", "cf-chl", "challenge-platform", "are you a robot", "vérifiez que vous êtes",
                "access denied", "datadome", "px-captcha", "just a moment")


class Bloque(Exception):
    """Le site refuse Merly (code 401/403/429 ou page anti-robot)."""

    def __init__(self, raison, code=None):
        super().__init__(raison)
        self.raison, self.code = raison, code


class Introuvable(Exception):
    """404 / 410 : adresse fausse ou page retirée."""


def _attendre(hote):
    with _verrou:
        reste = _dernier.get(hote, 0) + PAUSE - time.monotonic()
        if reste > 0:
            time.sleep(reste)
        _dernier[hote] = time.monotonic()


def ouvrir(url, donnees=None, json_corps=None, delai=15, max_octets=4_000_000, entetes_en_plus=None):
    """Renvoie (texte, url_finale). Lève Bloque, Introuvable ou OSError (pas d'internet, délai...)."""
    hote = urllib.parse.urlsplit(url).hostname or ""
    _attendre(hote)
    entetes = {"User-Agent": UA, "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.6",
               "Accept": "text/html,application/json;q=0.9,*/*;q=0.8"}
    corps = None
    if json_corps is not None:
        corps = json.dumps(json_corps).encode()
        entetes["Content-Type"] = "application/json"
        entetes["Accept"] = "application/json"
    elif donnees is not None:
        corps = urllib.parse.urlencode(donnees).encode()
    entetes.update(entetes_en_plus or {})
    secret = entetes.pop("Authorization", None)
    req = urllib.request.Request(url, data=corps, headers=entetes)
    if secret:  # une clé ne suit jamais une redirection vers un autre site
        req.add_unredirected_header("Authorization", secret)
    try:
        with urllib.request.urlopen(req, timeout=delai) as r:
            brut = r.read(max_octets)
            texte = brut.decode(r.headers.get_content_charset() or "utf-8", "replace")
            finale = r.geturl()
    except urllib.error.HTTPError as e:
        if e.code in (404, 410):
            raise Introuvable(f"page introuvable ({e.code})") from None
        if e.code in (401, 403, 429, 503):
            raise Bloque({429: "trop de requêtes, le site demande d'attendre",
                          503: "site indisponible ou protégé"}.get(e.code, "le site refuse les robots"), e.code) from None
        raise OSError(f"erreur du site ({e.code})") from None
    bas = texte[:20000].lower()
    if len(texte) < 3000 and any(s in bas for s in SIGNES_ROBOT):
        raise Bloque("page anti-robot")
    return texte, finale


def ouvrir_json(url, **k):
    k.setdefault("max_octets", 40_000_000)
    texte, _ = ouvrir(url, **k)
    try:
        return json.loads(texte)
    except ValueError:
        raise Bloque("réponse inattendue (pas des données)") from None
