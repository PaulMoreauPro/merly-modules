"""Module Juge de Merly : trie et note les offres selon ce qui compte pour l'utilisateur.

Que des règles, aucun accès internet. Trois principes :
- une information absente de l'annonce n'écarte jamais une offre ;
- seules les conditions « Obligatoire » (et la liste noire) écartent, avec la phrase de l'annonce ;
- ce qui est appris des retours reste borné (MAX_APPRIS points) et n'écarte jamais.

Cinq aspects de 0 à 100 (Rapport pro, Salaire, Entreprise, Carrière, Perso), chacun avec ses lignes de détail. Rien trouvé : note vide, jamais une moyenne inventée.
Les mots des métiers sont dans mots.txt. Les réglages d'avant (neuf aspects) sont repris par passer().

Le module ne modifie pas les offres : il renvoie ses verdicts, l'interface les enregistre.
"""
import math
import os
import re
import time
import unicodedata

NET = 0.78          # brut -> net approché, salarié du privé
MAX_APPRIS = 15     # points que les retours peuvent ajouter ou retirer, au total
BESOIN = {1: 10, 2: 10}   # retours demandés avant la version suivante, puis 20
MINI = 3                 # il faut au moins autant de oui, et autant de non, pour comparer

# ---------------------------------------------------------------- texte


class _Lettres(dict):
    """Chaque signe n'est mis à plat qu'une fois."""

    def __missing__(self, n):
        d = unicodedata.normalize("NFD", chr(n))[0].lower()
        self[n] = {"’": "'", "‘": "'", "–": "-", "—": "-", "\u00a0": " ", "\u202f": " "}.get(d, d[0])
        return self[n]


_PLAT = _Lettres()


def plat(t):
    """Minuscules sans accents, même longueur que l'original : les positions servent aux citations."""
    return str(t or "").translate(_PLAT)


def propre(t):
    return re.sub(r"<[^>]{1,300}>", " ", str(t or ""))


def citer(texte, a, b, large=45):
    """Le bout de phrase autour de texte[a:b], coupé sur des mots."""
    d = max((texte.rfind(x, 0, a) for x in ".\n;•!?"), default=-1) + 1
    fins = [p for p in (texte.find(x, b) for x in ".\n;•!?") if p >= 0]
    f = min(fins) if fins else len(texte)
    g, h = d < a - large, f > b + large
    if g:
        d = a - large
        d = texte.find(" ", d, a) + 1 or d
    if h:
        f = b + large
        f = max(texte.rfind(" ", b, f), b)
    return ("…" if g else "") + re.sub(r"\s+", " ", texte[d:f]).strip(" ,:-*") + ("…" if h else "")


VIDES = set("de du des la le les un une et ou a au aux en pour par sur dans avec sans chez d l h f x hf fh m w cdi cdd "
            "poste emploi offre recrute recherche the of and for in to temps plein partiel saisonnier saisonniere interim "
            "stage alternance".split())
GENERIQUES = {"ouvri", "ouvrier", "agent", "responsabl", "assistant", "chef", "employ", "technicien", "charg", "operateur",
              "aid", "manageur", "manager", "directeur", "adjoint", "conseill", "conseiller", "polyvalent", "equip", "senior", "junior"}


def racine(m):
    for a, b in (("trices", "teur"), ("trice", "teur"), ("euses", "eur"), ("euse", "eur"), ("ieres", "ier"), ("iere", "ier"),
                 ("iennes", "ien"), ("ienne", "ien"), ("ives", "if"), ("ive", "if")):
        if m.endswith(a) and len(m) > len(a) + 2:
            return m[:-len(a)] + b
    m = re.sub(r"(ees|ee|es|e|s|x)$", "", m) if len(m) > 4 else m
    return m


def mots(t):
    return [racine(m) for m in re.findall(r"[a-z][a-z+#]*|\d+x\d+", plat(t)) if m not in VIDES and len(m) > 2]


# ---------------------------------------------------------------- lieux
_COM = {}
REG_DEP = {}


def _communes():
    if _COM:
        return _COM
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "communes.txt"), encoding="utf-8") as f:
        for l in f:
            nom, dep, reg, la, lo, pop = l.rstrip("\n").split("|")
            _COM.setdefault(cle_ville(nom), []).append((nom, dep, reg, float(la), float(lo), int(pop)))
    return _COM


def cle_ville(v):
    v = re.sub(r"[^a-z]+", " ", re.sub(r"\bcedex\b.*|\b\d+ ?(er|e|eme)?\b( arrondissement)?", " ", plat(v)))
    v = re.sub(r"\bste\b", "sainte", re.sub(r"\bst\b", "saint", v))
    return v.strip()


REGIONS = {"auvergne rhone alpes": "84", "bourgogne franche comte": "27", "bretagne": "53", "centre val de loire": "24",
           "corse": "94", "grand est": "44", "hauts de france": "32", "ile de france": "11", "normandie": "28",
           "nouvelle aquitaine": "75", "occitanie": "76", "pays de la loire": "52", "provence alpes cote d azur": "93"}


def situer(v, pays="France"):
    """(nom, département, latitude, longitude) d'une commune française, ou None si le lieu est vague ou ambigu."""
    v = str(v or "").strip()
    if not v or (pays and cle_ville(pays) not in ("france", "fr", "fra")):
        return None
    m = re.search(r"\b(\d{5})\b", v) or re.search(r"\((\d{2,3}|2[abAB])\)", v) or re.search(r"\b(\d{2}|2[abAB])\s*[-–]\s", v)
    dep = None
    if m:
        dep = m.group(1).upper()
        if len(dep) == 5:
            dep = dep[:3] if dep.startswith("97") else dep[:2]
    morceaux = [x for x in re.split(r"[,()/|]| [-–] ", v) if x.strip()]
    reg = next((REGIONS[cle_ville(x)] for x in morceaux if cle_ville(x) in REGIONS), None)
    C = _communes()
    for x in morceaux:
        k = cle_ville(x)
        if not k or k in REGIONS or k in ("france", "fr"):
            continue
        L = C.get(k) or []
        if dep:
            exact = [c for c in L if c[1] == dep or (dep == "20" and c[1] in ("2A", "2B"))]
            L = exact
        elif reg:
            L = [c for c in L if c[2] == reg]
        if not L:
            continue
        L = sorted(L, key=lambda c: -c[5])
        if len(L) > 1 and L[0][5] < 10 * max(1, L[1][5]) and km(L[0][3:5], L[1][3:5]) > 30:
            return None     # deux communes du même nom : on ne devine pas
        return L[0][0], L[0][1], L[0][3], L[0][4]
    return None


def km(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


# code|nom|région de chaque département (geo.api.gouv.fr)
DEPS = {c: (n, r) for c, n, r in (x.split("|") for x in (
        "01|Ain|84;02|Aisne|32;03|Allier|84;04|Alpes-de-Haute-Provence|93;05|Hautes-Alpes|93;06|Alpes-Maritimes|93;07|Ardèche|84;08|Ardennes|44;"
        "09|Ariège|76;10|Aube|44;11|Aude|76;12|Aveyron|76;13|Bouches-du-Rhône|93;14|Calvados|28;15|Cantal|84;16|Charente|75;17|Charente-Maritime|75;"
        "18|Cher|24;19|Corrèze|75;21|Côte-d'Or|27;22|Côtes-d'Armor|53;23|Creuse|75;24|Dordogne|75;25|Doubs|27;26|Drôme|84;27|Eure|28;"
        "28|Eure-et-Loir|24;29|Finistère|53;2A|Corse-du-Sud|94;2B|Haute-Corse|94;30|Gard|76;31|Haute-Garonne|76;32|Gers|76;33|Gironde|75;"
        "34|Hérault|76;35|Ille-et-Vilaine|53;36|Indre|24;37|Indre-et-Loire|24;38|Isère|84;39|Jura|27;40|Landes|75;41|Loir-et-Cher|24;42|Loire|84;"
        "43|Haute-Loire|84;44|Loire-Atlantique|52;45|Loiret|24;46|Lot|76;47|Lot-et-Garonne|75;48|Lozère|76;49|Maine-et-Loire|52;50|Manche|28;"
        "51|Marne|44;52|Haute-Marne|44;53|Mayenne|52;54|Meurthe-et-Moselle|44;55|Meuse|44;56|Morbihan|53;57|Moselle|44;58|Nièvre|27;59|Nord|32;"
        "60|Oise|32;61|Orne|28;62|Pas-de-Calais|32;63|Puy-de-Dôme|84;64|Pyrénées-Atlantiques|75;65|Hautes-Pyrénées|76;66|Pyrénées-Orientales|76;"
        "67|Bas-Rhin|44;68|Haut-Rhin|44;69|Rhône|84;70|Haute-Saône|27;71|Saône-et-Loire|27;72|Sarthe|52;73|Savoie|84;74|Haute-Savoie|84;75|Paris|11;"
        "76|Seine-Maritime|28;77|Seine-et-Marne|11;78|Yvelines|11;79|Deux-Sèvres|75;80|Somme|32;81|Tarn|76;82|Tarn-et-Garonne|76;83|Var|93;"
        "84|Vaucluse|93;85|Vendée|52;86|Vienne|75;87|Haute-Vienne|75;88|Vosges|44;89|Yonne|27;90|Territoire de Belfort|27;91|Essonne|11;"
        "92|Hauts-de-Seine|11;93|Seine-Saint-Denis|11;94|Val-de-Marne|11;95|Val-d'Oise|11;971|Guadeloupe|01;972|Martinique|02;973|Guyane|03;"
        "974|La Réunion|04;976|Mayotte|06").split(";"))}
AUTOUR = 50         # km : une ville cherchée couvre son département, et ce qui est à moins de 50 km même dans le département d'à côté


def _dep_nomme(v):
    k = cle_ville(v)
    return next((c for c, (n, _) in DEPS.items() if cle_ville(n) == k), None) if k else None


def _region_nommee(v):
    """« Nouvelle-Aquitaine », ou un ancien nom qui n'est plus que dans une seule région : « Bourgogne »."""
    k = cle_ville(v)
    L = [c for n, c in REGIONS.items() if n == k] or ([c for n, c in REGIONS.items() if f" {k} " in f" {n} "] if len(k) > 5 else [])
    return L[0] if len(L) == 1 else None


def zone_de(lieu):
    """Un lieu cherché -> [(département ou None, région ou None, (lat, lon) ou None, km)], ou None si on ne sait pas le placer (ou toute la France)."""
    m = re.search(r"\((\d+)\s*km\)", str(lieu or ""))
    nom = re.sub(r"\s+et alentours\b", "", re.sub(r"\(\d+\s*km\)", "", str(lieu or "")), flags=re.I).strip()
    d, r, c = _dep_nomme(nom), _region_nommee(nom), situer(nom)
    if r and not d and not (c and cle_ville(c[0]) == cle_ville(nom)):
        c = None
    L = [(d, None, None, 0)] if d else [(None, r, None, 0)] if r else []
    if c:                                                       # « Paris », « Vienne » : une ville et un département, les deux sont acceptés
        L.append((c[1], None, c[2:4], max(AUTOUR, int(m.group(1)) if m else 0)))
    return L or None


def zones_de(lieux):
    """Toutes les zones cherchées, ou [] s'il y a un doute sur une seule : dans ce cas le lieu n'écarte rien."""
    Z = [zone_de(x) for x in lieux]
    return [z for L in Z for z in L] if Z and all(Z) else []


def hors_zone(o, f, zones):
    """Vrai si l'offre, ramenée par une collecte, est clairement en France et hors de toutes les zones cherchées."""
    if not zones or o.get("origine") != "collecte" or cle_ville(o.get("pays") or "France") not in ("france", "fr", "fra"):
        return False
    if f["envies"].get("Télétravail", (0,))[0] >= 95:            # tout à distance : le lieu ne compte pas
        return False
    v, ou = str(o.get("v") or ""), f["ou"]
    m = re.search(r"\((\d{2,3}|2[abAB])\)|\b(\d{2})\d{3}\b", v)
    dep = ou[1] if ou else ((m.group(1) or m.group(2)).upper() if m else _dep_nomme(v))
    reg = DEPS[dep][1] if dep in DEPS else None if dep else _region_nommee(v)
    if not reg:
        return False
    for d, r, c, autour in zones:
        if (r or DEPS[d][1]) == reg and (r or not dep or d == dep):
            return False
        if c and ou and km(c, ou[2:4]) <= autour:
            return False
    return True


# ---------------------------------------------------------------- ce que dit l'annonce
NOMBRES = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8, "neuf": 9, "dix": 10, "douze": 12, "quinze": 15,
           "one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
_N = r"(\d{1,2}|" + "|".join(NOMBRES) + r")"
_AN = r"(ans?|annees?|mois|years?|months?)"
_PLAGE = _N + r"(?:\s*(?:a|-|ou|to|/)\s*" + _N + r")?\s*\+?\s*(?:\(\w+\)\s*)?" + _AN
RE_EXP = [re.compile(_PLAGE + r"\s*(?:minimum\s*|min\.?\s*)?(?:d'|d |de |of |')?\s*(?:\w+\s+){0,2}?(?:experience|exp\b)"),
          re.compile(r"experience[^.;\n\d]{0,45}?(?:de |d'|minimum |min\.? |:|\()\s*(?:au moins |minimum |plus de |at least )?" + _PLAGE)]
RE_DEBUTANT = re.compile(r"debutant[\w()./·-]*\s*(?:est |sont )?(?:accepte|bienvenu|possible)|sans experience(?! s'abstenir)|"
                         r"aucune experience|ouverte? aux debutant|no experience|experience non (?:exigee|requise|necessaire)|"
                         r"experience\W+(?:pas|non) (?:exigee|necessaire|demandee)")
RE_MAISON = re.compile(r"\b(notre|nos|forte? de (?:ses|nos|plus)|riche de|depuis|entreprise|societe|groupe|cabinet|maison|our|we have|acquerir|gagner|apporte\w*|offre\w*)\b[^.;\n]{0,45}$")
RE_MOINS = re.compile(r"\b(?:(?<!pas )moins de|jusqu'a|maximum|less than|up to)\s*$")
RE_PLUS = re.compile(r"\bun (?:\w+ )?(?:plus\b|\+)|serait? un|souhait(?!ez)|appreci|\bideal|preferen|prefere|\batouts?\b|bienvenu|is a plus|"
                     r"nice to have|desirable|\bbonus\b|recommande|\bconseillee?s?\b|ou equivalent|facultati|optionnel|non obligatoire|pas obligatoire")
RE_DUR = re.compile(r"(?<!non )(?<!pas )\b(?:exigee?s?|obligatoires?|imperati\w+|indispensables?|requis\w*|required|mandatory)\b|s'abstenir")
_INUTILE = r"(?:exige|requis|necessaire|demande|indispensable|required|needed)"
RE_NIE_AVANT = re.compile(r"(?:\bnul besoin|\bpeu importe|\bpas (?:besoin|necessaire|exige|demande)\w*|\baucune?|\bsans|\bni|\bno need)(?: (?:de|d'|du|des|le|la|les|un|une|for|a|avoir))*[ ']*$")
RE_NIE_APRES = re.compile(r"^[^.;,\n]{0,25}?\b(?:pas|non|not|ni)\s+" + _INUTILE + r"|^\s*:\s*non\b")
# une négation, une condition ou un « après » dans le même morceau de phrase : l'annonce n'exige rien de clair
RE_DOUTE = re.compile(r"\b(?:pas(?! moins)|aucune?|jamais|sans|ni|not|no|don't|que vous|meme si|apres|au bout de|des que)\b")
RE_REPONSE = re.compile(r"[^.!?\n]{0,40}?\b(?:pas|non|aucun\w*|quand meme|peu importe|facultati\w*)\b")
RE_SUITE = re.compile(r"\s*(?:et )?(?:une?|la|le|les|l'|des|votre|vos|prime|salaire)\b")


RE_TITRE = re.compile(r"niveau|profil|etude|diplome|formation|experience|permis")


def _nombre(x):
    return NOMBRES[x] if x in NOMBRES else int(x)


def _phrase(p, a, b):
    """Les bornes de la phrase autour de p[a:b]."""
    d = max(p.rfind(c, 0, a) for c in ("\n", ". ", ";", "!", "?", "•")) + 1
    f = min([x for x in (p.find(c, b) for c in ("\n", ". ", ";", "!", "?", "•")) if x >= 0] or [len(p)])
    return max(d, a - 300), min(f, b + 300)


def _nie(p, a, b):
    """Vrai si la phrase dit que ce n'est pas demandé : « pas besoin de », « non exigé »."""
    d, f = _phrase(p, a, b)
    if re.search(r"s'abstenir|inutile de postuler|ne pas postuler", p[b:f + 60]):
        return False
    if RE_NIE_AVANT.search(p[max(d, a - 40):a]) or RE_NIE_APRES.search(p[b:f]):
        return True
    return _question(p, f) or bool(RE_DOUTE.search(p[_morceau(p, d, a):a]))


def _question(p, f):
    """« 5 ans d'expérience ? Ce n'est pas indispensable. » ; mais « Un Bac +5 ? Rejoignez-nous » reste une demande."""
    return p[f:f + 1] == "?" and bool(RE_REPONSE.match(p, f + 1))


def _morceau(p, d, a):
    """Le début du morceau de phrase, après la dernière virgule."""
    return max(p.rfind(",", d, a), p.rfind(":", d, a)) + 1 or d


def _ferme(p, a, b, large=300):
    """Vrai seulement si rien, dans la phrase ou l'intitulé au-dessus, ne dit « un plus », « souhaité »… Dans le doute : faux."""
    d, f = _phrase(p, a, b)
    g, h = p.rfind(",", d, a) + 1 or d, p.find(",", b, f)
    if RE_DUR.search(p[g:h if h >= 0 else f]):
        return True
    if h >= 0 and RE_SUITE.match(p, h + 1):     # « 5 ans d'expérience, une connaissance du bio serait un plus »
        f = h
    if RE_PLUS.search(p[max(d, a - large):min(f, b + large)]):
        return False
    # un intitulé juste au-dessus : « Niveau d'études souhaité », puis « Bac » à la ligne
    l = p.rfind("\n", 0, a) + 1
    titre = p[p.rfind("\n", 0, max(0, l - 1)) + 1:max(0, l - 1)].strip()
    return not (len(titre) < 60 and RE_TITRE.search(titre) and RE_PLUS.search(titre))


def lire_experience(texte, p):
    """(années exigées, exigence ferme, citation) ou None."""
    pris = []
    for rx in RE_EXP:
        for m in rx.finditer(p):
            if RE_MAISON.search(p[max(0, m.start() - 60):m.start()]) or _nie(p, m.start(), m.end()):
                continue
            n = _nombre(m.group(1))
            if m.group(3).startswith(("mois", "month")):
                n = n / 12
            if n > 15:
                continue
            if RE_MOINS.search(p[max(0, m.start() - 14):m.start()]):
                n = 0
            pris.append((n, _ferme(p, m.start(), m.end()), citer(texte, m.start(), m.end())))
    d = RE_DEBUTANT.search(p)
    if d:
        return 0, False, citer(texte, d.start(), d.end())
    if not pris:
        return None
    fermes = [x for x in pris if x[1]]
    return max(fermes or pris, key=lambda x: x[0])


CONTRATS = [("CDI", r"\bcdi\b|duree indeterminee|permanent contract"), ("CDD", r"\bcdd\b|duree determinee|fixed[- ]term"),
            ("Saisonnier", r"\bsaisonni|\bseasonal\b|contrat vendange"), ("Intérim", r"\binterim|\bmission d'interim|travail temporaire"),
            ("Alternance", r"\balternance\b|\balternant|\bapprenti|contrat de professionnalisation|contrat pro\b"),
            ("Stage", r"\bstage\b|\bstagiaire|\binternship\b")]


_EN = r"\b(?:embauche\w*|pourvoir|recrut(?:e|ent|ons)|poste|emploi|offre)\b[^.;,\n]{0,25}? en "
CONTRATS_TEXTE = {"Alternance": r"contrat (?:d'apprentissage|d'alternance|en alternance|de professionnalisation)|" + _EN + r"(?:alternance|apprentissage)\b",
                  "Stage": r"(?:offre|convention) de stage|(?:type de )?contrat ?: ?stage\b|\bstage de (?:\d|deux|trois|quatre|cinq|six)|" + _EN + r"stage\b",
                  "Intérim": r"mission (?:d'|en )?interim|contrat (?:d'|en )?interim|contrat ?: ?interim|" + _EN + r"interim\b",
                  "Saisonnier": r"(?:contrat|poste|emploi|job|cdd|mission)s? ?:? ?saisonnier|contrat vendange|\brecrut(?:e|ent|ons) (?:une? |\d+ )?saisonni|seasonal (?:job|contract|position|work)"}
# le mot est là, mais il parle d'autre chose que du contrat proposé
RE_AUTRE = re.compile(r"\bexperience|\bpas\b|\baucun|\bsans\b|\bni\b|\bjamais\b|\bencadr|\bmanag|\brecrut(?:ez|er|ement)|\bgestion|\bgere|\borganis|\bapres\b|\bform(?:er|ez)|\bsuivi|\b(?:nos|vos|des|les|leurs|aux)\s*$")
RE_AUTRE_COURT = re.compile(r"\bexperience|\bpas\b|\baucun|\bsans\b|\bni\b|\bapres\b")
RE_TITRE_AUTRE = re.compile(r"\b(?:charge|responsable|coordinat\w+|recrut\w+|gestionnaire|agence|conseill\w+|encadr\w+|chef)\b.*$")


def lire_contrat(o, p):
    """Contrats possibles : la case de l'offre d'abord, sinon le titre, sinon le texte (type, début, fin)."""
    for source, ou in ((plat(o.get("c")), 0), (plat(o.get("t")), 1), (p, 2)):
        r = []
        for nom, rx in CONTRATS:
            for m in re.finditer(CONTRATS_TEXTE.get(nom, rx) if ou == 2 else rx, source):
                if ou == 1 and nom in CONTRATS_TEXTE and RE_TITRE_AUTRE.search(source[:m.start()]):
                    continue
                if ou == 2:
                    d, f = _phrase(p, m.start(), m.end())
                    if (RE_AUTRE if nom in CONTRATS_TEXTE else RE_AUTRE_COURT).search(p[_morceau(p, d, m.start()):m.start()]) or RE_PLUS.search(p[m.end():f]) or _question(p, f):
                        continue
                r.append((nom, m.start() if ou == 2 else None, m.end() if ou == 2 else None))
                break
        if r:
            return r
    return []


DIPLOMES = [(1, "CAP ou BEP", r"\bC\.?A\.?P\b(?! (?:FERRET|EMPLOI|SUD|\d))(?!['’ ]?D['’ ]AGDE)|\bBEPA?\b|\bCAPA\b"),
            (2, "Bac", r"(?i:\bbac pro\b|\bbaccalaur[ée]at\b|\bniveau bac\b(?! ?\+)|\bbac\b ?(?=\(|,|/|ou\b|minimum))"),
            (3, "Bac +2", r"\bBTSA?\b|\bDUT\b|(?i:\bbac ?\+ ?2)"),
            (4, "Bac +3", r"(?i:\bbac ?\+ ?[34]|\blicence pro|\bniveau licence|\bbachelor\b)|\bBUT\b(?= )"),
            (5, "Bac +5", r"(?i:\bbac ?\+ ?[5-8]|\bmaster ?[12]\b|\bniveau master|\bdipl[ôo]me d['’]ing[ée]nieur|\b[ée]cole d['’]ing[ée]nieur|\bmaster['’]s degree)")]
NIVEAUX = {"CAP": 1, "BEP": 1, "CAP ou BEP": 1, "Bac": 2, "Bac pro": 2, "Bac +2": 3, "BTS": 3, "Bac +3": 4, "Licence": 4, "Bac +5": 5, "Master": 5}
PERMIS = [("Permis B", r"\bpermis (?:de conduire )?(?:\(?b\)?\b|vl\b|voiture)|\bpermis de conduire\b|\bdriving licen[cs]e\b"),
          ("Permis C", r"\bpermis (?:c|pl)\b(?!e)|\bpermis poids lourds?"), ("Permis CE", r"\bpermis (?:ce|ec|spl)\b"),
          ("Permis BE", r"\bpermis (?:be|eb|b96)\b"), ("CACES", r"\bcaces\b"), ("Certiphyto", r"\bcertiphyto|\bcerti-phyto"),
          ("Habilitation électrique", r"\bhabilitations? electriques?")]


def lire_exigences(texte, p):
    """[(nom, ferme, citation)] : permis, habilitations et le diplôme le plus bas accepté."""
    r = []
    for nom, rx in PERMIS:
        m = next((x for x in re.finditer(rx, p) if not _nie(p, x.start(), x.end())), None)
        if m:
            r.append((nom, _ferme(p, m.start(), m.end(), 50), citer(texte, m.start(), m.end())))
    for _, nom, rx in DIPLOMES:
        m = next((x for x in re.finditer(rx, texte) if not _nie(p, x.start(), x.end())), None)
        if m:
            r.append((nom, _ferme(p, m.start(), m.end(), 50), citer(texte, m.start(), m.end())))
            break
    return r


HORAIRES = [("we", "le week-end", r"\bweek-?\s?ends?\b|\bsamedis?\b|\bdimanches?\b"),
            ("nuit", "la nuit", r"\b(?:travail|poste|horaires?|equipe|heures?) (?:de |la )?nuit\b|\bde nuit\b|\bnight shift"),
            ("dec", "en horaires décalés", r"\bhoraires? (?:decales?|atypiques?|variables?|tournants?)\b|\b[235] ?x ?(?:8|12)\b|\bposte en coupure|\bastreintes?\b")]
RE_LIBRE = re.compile(r"\b(pas (?:de |d'|le |la |les )|ferme|sans |aucun|hors |ni |repos |libres?|jamais|non travaill|off\b|conge)")
RE_SEMAINE = re.compile(r"\bdu lundi au vendredi\b|\bmonday to friday\b|\bweek-?\s?ends? (?:libres?|non travailles)|\bhoraires (?:de bureau|reguliers|fixes)\b")

RE_PRESERVE = re.compile(r"\bpreserv|\bprofite\w* (?:du|de (?:vos|votre|tous))\b|\bferme\b|\bmarche\b|\bvisites?\b|\bportes ouvertes|\bpar an\b|\bpas travaill|\bvie (?:privee|personnelle|de famille)")
RE_TRAVAIL_WE = re.compile(r"\btravail|\bdisponib|\bastreinte|\bplanning|\broulement|\bsur (?:deux|trois|2|3)\b|\bpar mois\b|\bhoraires?\b|\bcompris\b|\binclus|\by compris\b|"
                           r"\bdu \w+di au (?:samedi|dimanche)|\b7 ?j|\bpermanence|\bjours feries|\bwork|\bweekend shift|\bservice\b|\bprimes?\b|\bindemnite|\bmajor|\bintervention|\bpresen(?:ce|te?s?\b)|\bassure|\bouvert\w* (?:le|les|du)\b")


def lire_horaires(texte, p):
    neg = []
    for k, nom, rx in HORAIRES:
        for m in re.finditer(rx, p):
            autour = p[max(0, m.start() - 22):m.end() + 16].split("\n")[0]
            if RE_LIBRE.search(autour):
                continue
            d, f = _phrase(p, m.start(), m.end())
            if RE_DOUTE.search(p[_morceau(p, d, m.start()):m.start()]) or _question(p, f) or RE_PRESERVE.search(p[d:f]) or (k == "we" and not RE_TRAVAIL_WE.search(p[d:f])):
                continue
            neg.append((k, nom, citer(texte, m.start(), m.end()), m.start(), m.end()))
            break
    s = RE_SEMAINE.search(p)
    return neg, ((citer(texte, s.start(), s.end()), s.start(), s.end()) if s and not neg else None)


ENVIES = {
    "Manuel, concret": r"\bmanuel|\bconcret|\bde vos mains|\bsur le terrain", "Technique": r"\btechnique|\btechnicit",
    "Créativité": r"\bcreati[fv]|\bcreativit|\bimagin", "Résoudre des problèmes": r"\bresoudre|\bresolution (?:de|des) probleme|\bdiagnosti",
    "Automatisation": r"\bautomatis|\brobotis|\bautomate", "Nouveauté": r"\binnov|\bnouveaux? (?:projet|produit|defi)|\bnouveaute|\bnew (?:products?|projects?|challenges?)",
    "Variété des tâches": r"\bvariees?\b|\bvariete|\bdiversifie|\bmissions diverses", "Travail de précision": r"\bprecision\b|\bminuti|\bsoigneu",
    "Chiffres, analyse": r"\banalys|\bstatisti|\bchiffre|\bdonnees\b", "Informatique, outils": r"\binformatique|\blogiciel|\bexcel\b",
    "Autonomie": r"\bautonom|\bwork independently|\bindependently\b|\bvous (?:organisez|gerez) (?:votre|vos|seul)|\bown your\b", "Responsabilités": r"\bresponsabilit", "Prise d'initiative": r"\binitiative|\bforce de proposition",
    "Horaires réguliers": r"\bdu lundi au vendredi|\bhoraires (?:reguliers|fixes|de bureau|de journee)|\bmonday to friday|\bday shifts? only|\bregular hours|\bclosed on sundays", "Rythme calme": r"\brythme (?:calme|tranquille)|\bserein",
    "Rythme soutenu": r"\brythme soutenu|\bfast[- ]paced|\bdynamique|\bintense|\bchallenge", "Télétravail": r"\bteletravail|\bremote|\bhybride?\b|\bwork from home|\bat home\b",
    "Bouger, se déplacer": r"\bdeplacements?\b|\bitineran|\bmobil(?:e|ite)\b|\btravel", "Organisation, rigueur": r"\brigueur|\brigoureu|\borganise",
    "Polyvalence": r"\bpolyvalen", "Travail d'équipe": r"\b(?:travail|esprit) (?:d'|en |de )?equipe|\ben equipe|\bequipe soudee|\bin a team|\bteam ?work|\bteam player",
    "Contact client": r"\brelation(?:nel)? client|\bcontact (?:client|humain)|\baccueil|\bcustomers?\b", "Petite équipe": r"\bpetite (?:equipe|structure)|\btaille humaine|\bsmall team",
    "Grande entreprise": r"\bleader\b|\bgrand groupe|\binternationa|\bmultinationale", "Transmettre, former": r"\btransmettre|\btransmission|\bformer (?:les|des|vos)",
    "Encadrer une équipe": r"\bencadre|\bmanage|\bchef d'equipe", "Travailler seul": r"\bseule?\b(?! interlocut)|\bindependan",
    "Ambiance familiale": r"\bfamilia|\bconvivial", "Travail dehors": r"\bexterieur|\bplein air|\bdehors",
    "Nature, vigne": r"\bnature\b|\bvign|\bvitico|\bforet|\bpaysag|\bjardin", "Atelier": r"\batelier", "Bureau": r"\bbureau",
    "Saisonnier": r"\bsaisonni|\bvendange|\bsaison\b", "Près de chez moi": None, "International": r"\binternational|\betranger|\bexport",
    "Apprendre": r"\bapprendre|\bapprentissage\b|\bcurieu|\bcuriosite", "Se former": r"\bformations? (?:interne|assuree|continue|possible)|\bse former|\bforme\(?e?\)? (?:en|a|sur)|\b(?:plan|parcours|budget) (?:annuel )?de formation|\bformations? regulieres?|\bvous former|\btraining provided|\blearning budget",
    "Évoluer vite": r"\bevolution|\bevoluer|\bcareer (?:path|progression)", "Stabilité": r"\bcdi\b|\bstab(?:le|ilite)|\bperenne", "Monter en compétences": r"\bmontee? en competence|\bdevelopper (?:vos|tes) competence",
    "Utile aux autres": r"\butile|\bsolidar|\bsocia(?:l|ux)\b|\baider\b", "Écologie, bio": r"\bbio\b|\bbiologique|\becolog|\borganic\b|\benvironnement(?:al|aux)|\bdurable|\bhve\b|\bbiodynami",
    "Produit local": r"\blocal|\bterroir|\bcircuit court|\bproducteur", "Savoir-faire, artisanat": r"\bsavoir-faire|\bartisan|\bhandmade|\bcraft", "Qualité avant tout": r"\bqualit|\bexigen(?:ce|t)|\bexcellence"}
AMBIANCE = [("familial", "entreprise familiale", r"\bfamilia"), ("petite", "petite équipe", r"\bpetite equipe|\btaille humaine|\bequipe de [2-9]\b"),
            ("bio", "bio ou environnement", r"\b(?:agriculture|viticulture|culture|en) bio|\bbiologique|\bbiodynami|\bhve\b|\benvironnemental"),
            ("convivial", "ambiance conviviale", r"\bconvivia|\bbonne ambiance|\bbienveillan|\bbonne humeur"),
            ("valeurs", "engagement social", r"\bsolidaire|\bsociete a mission|\beconomie sociale|\bhandi-?accueil")]

DOUBLONS = {"Ambiance familiale": ("amb:familial", "amb:convivial"), "Petite équipe": ("amb:petite",), "Écologie, bio": ("amb:bio",),
            "Utile aux autres": ("amb:valeurs",), "Saisonnier": ("ct:Saisonnier",), "Stabilité": ("ct:CDI",)}

# ---------------------------------------------------------------- missions : ce qu'on fait vraiment dans ce travail
FAMILLES = {}        # clé -> {"nom", "titres": [formes], "proches": {clés}, "missions": [libellés], "partout": {n° des missions passe-partout}}
_MISSIONS = {}       # première souche -> [(souches, famille, n° de mission)]
_TITRES = {}         # première forme -> [(formes, famille)]
_INDICES = {}        # souche -> ({famille: poids}, formes) : le vocabulaire propre à quelques familles, tiré des lignes du fichier
TIRES = (2, .7)      # au plus deux métiers, et le poids d'un mot tiré des missions
_PASSE = set()       # souches que toutes les annonces emploient : elles ne prouvent aucun métier
_DOMAINES = {}       # première souche -> [(souches, famille)] : le nom du domaine (« comptabilité »), qui ne prouve rien seul mais se nie
_MEMES = {}          # souche -> souches de même sens
_FINS = sorted(("issement ification isation iation ation ateur atrice ement ement iement ment ance ence euse eur iere iers ier ere ielle iel ienne ien "
                "rice ante ant ente ent iez ez ons ion oir ir er ee re ing ed if ive age e").split(), key=len, reverse=True)
_PAREILS = {"conduis": "condui", "conduit": "condui", "construis": "construi", "construit": "construi", "vent": "vend", "ecriv": "ecri", "tenir": "tenu",
            "tenez": "tenu", "suivi": "suiv", "accueill": "accueil", "relis": "reli", "livraison": "livr", "evenement": "even", "decoration": "decor", "travaux": "travail", "travaill": "travail"}
_LIAISON = (VIDES | set("vous nous votre vos notre nos leur leurs son ses ce ces cette qui que se est sont etre avoir tout tous toute toutes plus tres aussi "
                       "you your we our us they their with from as at by is are be will it this that all any more".split())) - {"stage", "recherche", "emploi", "poste", "offre", "temps", "son"}
_JETON = re.compile(r"[a-z][a-z0-9+#]*|[.;:!?\n•]")
RE_PAS = re.compile(r"\b(?:pas|aucune?|sans|ni|jamais|peu|hors|no|not|without|never|non)\b(?:[ ']+(?:de|d|du|des|le|la|l|les|un|une|any|the|a|of|en|beaucoup|vrai|travail|taches?|missions?|interventions?|sur|activites?|notions?|parties?|aspects?|volets?|tasks?|work|duties))*[ ']*$")
_PAS_DEDANS = re.compile(r"\b(?:pas|jamais|aucune?)\b(?! (?:seulement|uniquement|que\b))|\bplus (?:de |d'|a )|\b(?:not|never)\b")
RE_PAS_APRES = re.compile(r"^[^.;,\n]{0,30}?(?:\b(?:est|sont|reste|restent) (?:confiee?s?|externalisee?s?|assuree?s? par|exclue?s?|faite?s? par|geree?s? par)|\bn'(?:est|sont) pas (?:au programme|a votre charge|de votre ressort|concernee?s?|comprise?s?|prevue?s?)|"
                          r"\bne (?:fait|font) pas partie|\b(?:is|are) (?:not part|outsourced|handled by))")


_SOUCHES = {}


def souche(m):
    """Le début commun d'une famille de mots : « organisez », « organisation », « organiser » -> « organis »."""
    if m not in _SOUCHES:
        if len(_SOUCHES) > 50000:
            _SOUCHES.clear()
        _SOUCHES[m] = _couper(m)
    return _SOUCHES[m]


# Mots qui perdraient leur sens s'ils étaient coupés : « chauffeur » n'est pas « chauffage », « career » n'est pas « care ».
_ENTIERS = set("traiteur chauffeur projeteur porteur portier portage compteur cadreur cadre chargeur magasinier imprimeur imprimante pompier pompe metreur routier routeur route "
               "elevateur massif career repas repair reporter tour tourier tourage serveur livre chaud chaudiere direction directeur modele modelage conseil lettre "
               "demarche concrete etable agence agent portefeuille station stationnement mission permission classe classement facteur facture parti partie particulier particule".split())


def forme(m):
    """Un nom de métier ramené au masculin singulier, sans rien couper d'autre : « infirmières » -> « infirmier », mais « projeteur » reste « projeteur »."""
    if len(m) > 3 and m[-1] in "sx":
        m = m[:-1]
    if m in _FORMES:
        return _FORMES[m]
    for a, b in (("trice", "teur"), ("euse", "eur"), ("iere", "ier"), ("ienne", "ien"), ("elle", "el"), ("ante", "ant"), ("ente", "ent"), ("ive", "if"), ("ere", "er"), ("ale", "al"), ("ee", "e")):
        if m.endswith(a) and len(m) - len(a) >= 3:
            return m[:-len(a)] + b
    return m


_FORMES = {"evenement": "evenementiel", "event": "evenementiel", "vente": "vente", "vendeuse": "vendeur", "serveuse": "serveur", "vitre": "vitre", "maitresse": "maitre",
           "hotesse": "hote", "technique": "technique", "matiere": "matiere", "carriere": "carriere", "cliente": "client", "commerciaux": "commercial"}


_SIGLES = {}         # « PL » -> (« poids lourd », sigle qui est aussi un mot courant)
_RE_SIGLE = re.compile(r"(?<![\w'’.])[A-Z]{2,5}(?![\w'’])")


def _deplier(t):
    """« Conducteur PL » -> « Conducteur poids lourd » : seulement un mot entier en majuscules. Dans un titre tout en majuscules,
    un sigle qui est aussi un mot courant (« AS ») reste comme il est, sauf s'il est seul."""
    t = str(t or "")
    if not _SIGLES or not _RE_SIGLE.search(t):
        return t
    crie = not re.search(r"[a-zà-ÿ]{2}", t) and any(m not in _SIGLES and m not in ("CDI", "CDD") for m in re.findall(r"[^\W\d_]{3,}", t))
    return _RE_SIGLE.sub(lambda m: m.group() if m.group() not in _SIGLES or crie and _SIGLES[m.group()][1] else _SIGLES[m.group()][0], t)


def formes(t):
    return tuple(forme(m) for m in re.findall(r"[a-z][a-z0-9+#]*", plat(_deplier(t))) if len(m) > 1 and m not in _LIAISON)


def _couper(m):
    if m == "repas":
        return m
    if len(m) > 3 and m[-1] in "sx":
        m = m[:-1]
    if m == "server":
        return "serveur"
    if m in _ENTIERS:
        return m
    if m in _PAREILS:
        return _PAREILS[m]
    for fin in _FINS:
        if m.endswith(fin) and len(m) - len(fin) >= (3 if fin in ("ez", "er", "e") else 4):     # « posez », « poser », « pose »
            m = m[:-len(fin)]
            break
    return _PAREILS.get(m, m)


def souches(t):
    return tuple(souche(m) for m in re.findall(r"[a-z][a-z0-9+#]*", plat(t)) if len(m) > 1 and m not in _LIAISON)


def _mots_txt():
    if FAMILLES:
        return
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mots.txt"), encoding="utf-8") as f:
        lignes = [x.strip() for x in f]
    F, cle, voc, tires, sigles = {}, None, {}, {}, {}
    for l in lignes:
        if not l or l.startswith("#"):
            continue
        if l.startswith("["):
            cle, _, nom = l[1:].partition("]")
            F[cle] = {"nom": nom.strip(), "titres": [], "proches": set(), "missions": [], "partout": set()}
        elif l.startswith("!"):
            x, _, y = l[1:].partition("=")
            sigles[x.strip(" ?")] = (y.strip(), "?" in x)
        elif l.startswith("="):
            groupe = [formes(x) for x in l[1:].split(",")]
            for x in groupe:
                _MEMES.setdefault(x[0], set()).update(y[0] for y in groupe if len(y) == 1)
        elif l.startswith("titres:"):
            F[cle]["titres"] = list(dict.fromkeys(x for x in map(formes, l[7:].split(",")) if set(x) - _GEN))
            for x in F[cle]["titres"]:
                _TITRES.setdefault(x[0], []).append((x, cle))
        elif l.startswith("indices:"):
            for x in l[8:].split(","):
                for s, y in zip(souches(x), formes(x)):
                    voc.setdefault(s, {}).setdefault(cle, set()).add(y)
        elif l.startswith("passe-partout:"):
            _PASSE.update(souches(l[14:]))
        elif l.startswith("proches:"):
            F[cle]["proches"] = {x.strip() for x in l[8:].split(",")}
        elif l.startswith("domaine:"):
            for x in filter(None, map(souches, l[8:].split(","))):
                _DOMAINES.setdefault(x[0], []).append((x, cle))
        elif l.startswith(("- ", "~ ")):
            nom, _, syn = l[2:].partition(" : ")
            if l[0] == "~":
                F[cle]["partout"].add(len(F[cle]["missions"]))
            F[cle]["missions"].append(nom)
            dits = {}
            for x in syn.split(","):
                if souches(x):
                    dits.setdefault(souches(x), set()).update(formes(x))
                    if l[0] == "-":
                        for s, y in zip(souches(x), formes(x)):
                            tires.setdefault(s, {}).setdefault(cle, set()).add(y)
            for x, f in dits.items():
                _MISSIONS.setdefault(x[0], []).append((x, cle, len(F[cle]["missions"]) - 1, f))
    gen = {souche(x) for x in _GEN} | _PASSE
    for s in gen & set(_MISSIONS):                          # « production », « tickets » tout seuls : pas une mission
        _MISSIONS[s] = [x for x in _MISSIONS[s] if len(x[0]) > 1]
    for s, K in voc.items():                                # un mot partagé par cinq familles ou plus ne désigne plus un métier
        if len(K) <= 4 and s not in gen:
            _INDICES[s] = ({k: 1 / len(K) for k in K}, set().union(*K.values()))
    for s, K in tires.items():                              # un mot tiré des missions : seulement s'il est propre à un ou deux métiers, et il compte moins
        n = len({*K, *voc.get(s, ())})
        if n <= TIRES[0] and s not in gen:
            d, f = _INDICES.get(s, ({}, set()))
            _INDICES[s] = ({**{k: TIRES[1] / n for k in K}, **d}, f.union(*K.values()))
    _SIGLES.update(sigles)
    FAMILLES.update(F)


def _suite(J, i, voulu, col=0, trou=2):
    """La fin de la suite de mots `voulu` à partir du jeton i (`trou` mots au plus peuvent s'intercaler), ou None."""
    j = i
    for m in voulu[1:]:
        for k in range(j + 1, min(j + 2 + trou, len(J))):
            if J[k][3] != J[i][3]:
                return None
            if J[k][col] == m:
                j = k
                break
        else:
            return None
    return J[j][2]


# --- ce qui, dans une annonce, ne décrit pas le travail : l'employeur, les avantages, le recrutement
_TITRE_HORS = re.compile(r"^\W*(?:qui sommes|a propos|l'entreprise\b|l'employeur\b|la societe\b|(?:notre|votre future?) (?:entreprise|societe|histoire|groupe|client|promesse)|(?:presentation|description) (?:de |du )?(?:l'|la |notre )?(?:entreprise|societe|groupe|client|etablissement)"
                         r"|(?:nos |les |vos |tes |conditions et )?avantages|ce que nous (?:vous )?(?:offrons|proposons)|(?:nous|on) (?:vous |t')?(?:offrons|proposons|propose|offre)|pourquoi (?:nous|rejoindre|venir)|remuneration|conditions\b|nos (?:valeurs|engagements)"
                         r"|(?:le |notre |votre )?(?:processus|deroulement|parcours|process)\b.{0,12}recrut|comment (?:postuler|candidater)|pour postuler|(?:les |nos )?(?:prochaines )?etapes|rejoignez|about (?:us|the company|\w+$)|who we are|what we offer|(?:our |the )?(?:benefits|perks|values)|our company|why (?:join|us|work)"
                         r"|how to apply|(?:recruitment|hiring|interview) process|informations? complementaires?)")
_TITRE_TRAVAIL = re.compile(r"^\W*(?:(?:vos|tes|les|nos|votre|ta|la|principales?|en quoi)?\s*(?:principales? )?(?:missions?|responsabilites|activites|taches|fonctions?|quotidien|journee|role|consiste)|(?:le |votre |ton |descripti\w+ d[ue] )?(?:poste|role|metier)\b|au quotidien|ce que (?:vous|tu) (?:ferez|feras)"
                            r"|(?:le |votre |ton )?profil|vous\b|ce que nous (?:attendons|recherchons)|competences|the (?:role|job)|what you|who you are|your (?:role|mission|profile)|you\b|(?:key )?responsibilities|requirements|job description|duties)")
# « vous taillez », « you will clean » : on parle du travail. Pas « vous bénéficiez », « vous serez contacté »
_AGIT = re.compile(r"\b(?:vous|tu) (?:(?:y|en|le|la|les|l'|leur|lui|nous|aussi) ?){0,2}(?!(?:avez|aurez|etes|serez|benefici|rejoi|recev|dispos|souhait|aimez|aimer|cherch|recherch|reconnai|retrouv|pouvez|pourrez|voulez|partag|profit|evolu|integr|rencontr|possed|maitris|justifi|savez|devez|postul|trouv"
                   r"|voyez|envoyez|souhaiter|sentez|connaissez|faites preuve|venez|appreci|correspond|adher)\w*)\w{2,}(?:ez|es)\b|\bvous (?:etes|serez) (?:charge|responsable|en charge|amene|garant)|\bvous aurez (?:en charge|pour (?:mission|role))"
                   r"|\byou(?:'ll| will)? (?!(?:will|have|are|be|get|receive|join|enjoy|need|want|apply|can|could|should|love|like|feel|and|to|in|a|an|the|our|your)\b)[a-z]{3,}")
_EMPLOYEUR = re.compile(r"\b(?:fondee?s?|creee?s?|implantee?s?|presente?s?) (?:en|depuis|dans)\b|\bdepuis (?:plus de |pres de )?(?:\d+|vingt|trente|quarante|cinquante|cent)\w* ans|\bdepuis (?:19|20)\d\d|\bchiffre d'affaires? de\b|\b\d[\d ]*(?:collaborat|salarie|employe|people|employees)"
                        r"|\bacteur (?:majeur|cle|incontournable)|\bleaders?\b|\b(?:demarche|politique|engagements?) (?:rse|qualite|environnement)|\bengagee? (?:dans|pour|en faveur)|\bentreprise (?:familiale|a taille humaine|independante)|\bspecialis\w+ (?:d[ue]s?|dans|en) |\btaille humaine|\bpleine croissance"
                        r"|\b(?:fast-growing|trusted by|award)\b|\bcertifiee? iso|\bs'engage (?:pour|a|en)")
_AVANTAGE = re.compile(r"\bmutuelle|\bprevoyance|\b(?:tickets?|titres?|cheques?|carte)[- ](?:restau\w*|cadeaux?|vacances|repas)|\bbilletterie|\b(?:13|14)e mois|\btreiz\w+ mois|\binteressement|\bprimes? (?:de|sur|d')|\bcomite d'entreprise|\boeuvres sociales|\brtt\b|\bactionnariat|\bconciergerie|\bplan d'epargne"
                       r"|\bremuneration|\bsalaire (?:fixe|selon|attracti|brut|net|mensuel)|\bhealth insurance|\bpension plan|\bmeal vouchers?|\bannual bonus|\bdays of holiday|\bparcours d'integration|\bperspectives? d'evolution|\bcadre de travail|\breductions? sur|\bseminaire annuel|\bafterwork")
_CHERCHE = re.compile(r"\b(?:nous|notre \w+|on) (?:(?:re)?cherch|recrut)|\b(?:we are|we're|is|are) (?:looking for|seeking|hiring|recruiting)|\bneeds? an? ")
_RECRUTE = re.compile(r"\bcandidat(?:ure|er)|\bpostul|\bcv\b|\bresume\b|\bentretien|\bprocessus de recrut|\bhandicap|\begalite des chances|\bcompetences egales|\brgpd\b|\bdonnees personnelles|\brecrutement|\bapply\b|\bapplication\b|\bequal opportunity|\binterview|\bpreselection|\bvotre parcours|\bvos motivations|\bprise de poste")
_ADRESSE_LUI = re.compile(r"\b(?:vous|votre|vos|tu|ton|ta|tes|you|your)\b")
_ADRESSE = re.compile(r"\b(?:vous|votre|vos|nous|notre|nos|you|your|our|we|us)\b")


# « - Gérer les recrutements » : une mission à l'infinitif, même sous un intertitre que Merly ne connaît pas
_INFINITIF = re.compile(r"^\W*(?!(?:benefici|profit|rejoind|integr|evolu|postul|envoy|premier|dernier|metier|atelier|chantier|papier|manager|janvier|fevrier|loyer|partager|travailler)\w*)(?:\w{2,}(?:er|ir)|prendre|mettre|suivre|conduire|produire|vendre|repondre|faire|construire|entreprendre|traduire)\b(?! (?:mois|jour))")


# « • Préparez les commandes » : une consigne en tête de ligne ou de puce
_ORDRE = re.compile(r"^\W*(?!(?:rejoign|postul|envoy|benefici|ven|profit|decouvr|contact|integr|rencontr|partag|souhait|aim|retrouv|adress|transmet|cliqu|recev|av|imagin)ez\b)[a-z]{2,}ez\b")


def hors_travail(p):
    """Les passages qui parlent de l'employeur, des avantages ou du recrutement : [(début, fin)]. Une phrase qui dit ce que la personne fera n'en est jamais."""
    parle = sum(1 for _ in _AGIT.finditer(p)) >= 2          # l'annonce dit « vous ferez » : le travail est là, pas dans les longs paragraphes à la troisième personne
    Z, section = [], ""                                     # section : « travail », « hors », ou rien tant qu'aucun intertitre n'est passé
    pos = 0
    for ligne in p.split("\n"):
        d, pos = pos, pos + len(ligne) + 1
        l = ligne.strip()
        if not l:
            continue
        tete = l.split(":")[0].strip() if ":" in l[:60] else l if len(l) < 70 and l[-1] not in ".;," else ""
        if tete and len(tete.split()) <= 8 and not _AGIT.search(tete):
            section = "hors" if _TITRE_HORS.match(tete) else "travail" if _TITRE_TRAVAIL.match(tete) else section
        if parle and len(l) >= 200 and len(re.findall(r"[a-z)]{2}[.!?](?:\s|$)", l)) >= 2 and not _ADRESSE_LUI.search(l) and not _INFINITIF.match(l) and not _CHERCHE.search(l):
            Z.append((d, d + len(ligne)))
            continue
        suite = False
        for m in re.finditer(r"[^.!?;•]+(?:\.(?=\S)[^.!?;•]*)*[.!?;•]*", ligne):
            x = m.group()
            if _AGIT.search(x) or _INFINITIF.match(x) or (_ORDRE.match(x) and not _RECRUTE.search(x)):
                suite = False
                continue
            hors = section == "hors" or suite or bool(_EMPLOYEUR.search(x) or _AVANTAGE.search(x)) or bool(section != "travail" and _RECRUTE.search(x) and _ADRESSE.search(x))
            hors = hors or bool(re.match(r"\W*(?:notre|nos|our|we|nous)\b", x)) and not _CHERCHE.search(x)
            if hors:
                Z.append((d + m.start(), d + m.end()))
                suite = section != "travail"                # la suite du paragraphe parle de la même chose
    return Z


def lire_missions(p, hors=()):
    """{famille: {n° de mission: (début, fin, nié, force)}}, puis {famille: (début, fin, nié)} pour les noms de métiers et pour les domaines cités,
    {famille: {souche: (début, fin, poids)}} pour le vocabulaire propre, et le nombre de mots pleins.
    force : 1, un peu plus si plusieurs façons différentes de dire la mission sont là (« taille, épamprage, relevage »)."""
    _mots_txt()
    J, ph = [], 0
    for m in _JETON.finditer(p):
        x = m.group()
        if not x[0].isalpha():
            ph += 1
        elif len(x) > 1 and x not in _LIAISON:
            J.append((souche(x), m.start(), m.end(), ph, forme(x)))
    if hors:                                                # l'employeur, les avantages et le recrutement ne disent rien du travail
        N, k = [], 0
        for x in J:
            while k < len(hors) and hors[k][1] <= x[1]:
                k += 1
            if k == len(hors) or x[1] < hors[k][0]:
                N.append(x)
        J = N
    M, T, D, V, vus = {}, {}, {}, {}, {}
    for i, (s, a, fin, _, fo) in enumerate(J):
        x = _INDICES.get(s)
        if x and (len(s) >= 6 or fo in x[1] or p[a:fin].endswith("ez")) and not RE_PAS.search(p[max(0, a - 45):a]):
            for k, w in x[0].items():
                V.setdefault(k, {}).setdefault(s, (a, fin, w))
        for index, mot, col, trou, ou in ((_MISSIONS, s, 0, 2, M), (_TITRES, fo, 4, 0, T), (_DOMAINES, s, 0, 0, D)):
            for x in index.get(mot, ()):
                b = _suite(J, i, x[0], col, trou)
                # un mot seul et court doit être le même mot : « mariage » n'est pas « Marie », « attachage » n'est pas « attaché »
                if ou is T and all(souche(y) in _PASSE for y in x[0]):      # « la qualité », « la production » : pas un nom de métier dans un texte
                    continue
                if b is None or (ou is M and len(x[0]) == 1 and len(s) < 7 and fo not in x[3]):
                    continue
                nie = bool(RE_PAS.search(p[max(0, a - 45):a]) or RE_PAS_APRES.match(p[b:b + 70]) or _PAS_DEDANS.search(p[a:b]))     # « vous ne donnez pas de cours »
                if ou is M:
                    d = M.setdefault(x[1], {})
                    if not nie:
                        vus.setdefault((x[1], x[2]), {}).setdefault(a, x[0])
                    if x[2] not in d or (d[x[2]][2] and not nie):
                        d[x[2]] = (a, b, nie, 1)
                elif x[1] not in ou or (ou[x[1]][2] and not nie):
                    ou[x[1]] = (a, b, nie)
    for (k, i), v in vus.items():
        dits = set(v.values())                              # un seul mot, dit une seule fois, prouve moins qu'une expression
        M[k][i] = (*M[k][i][:3], min(2, 1 + .4 * (len(dits) - 1)) if len(dits) > 1 or len(next(iter(dits))) > 1 else .85)
    return M, T, D, V, len(J)


def familles_de(titre, cherche=False):
    """Les familles d'un intitulé : la dénomination la plus longue gagne ; un mot seul (« Développeur ») prend la famille qui l'emploie le plus."""
    _mots_txt()
    q = formes(titre)
    r = {}
    for i, s in enumerate(q):
        for x, cle in _TITRES.get(s, ()):
            if len(x) <= len(q) - i and all(y in q[i:] for y in x):     # les mots de spécialité comptent d'abord, les mots passe-partout départagent
                r[cle] = max(r.get(cle, 0), len(set(x) - _GEN) + .1 * len(x))
    if r:
        return {k for k, n in r.items() if n == max(r.values())}
    fin = [x for x in q if x not in _GEN]
    if not fin or not cherche:                              # dans une offre, un mot commun (« salon ») ne suffit pas à nommer un métier
        return set()
    n = {k: sum(all(y in t for y in fin) for t in f["titres"]) for k, f in FAMILLES.items()}
    haut = max(n.values())
    return {max(n, key=n.get)} if haut else set()


# Les mots passe-partout d'un titre : ils disent un niveau ou une place, jamais un métier.
_GEN = {forme(x) for x in ("ouvrier agent responsable assistant chef employe technicien charge operateur aide manager directeur adjoint conseiller polyvalent equipe "
                           "senior junior projet confirme debutant lead service gestionnaire coordinateur coordinator specialiste specialist officer consultant expert cadre commis "
                           "second stagiaire alternant apprenti intern internship head associate ingenieur engineer administrateur administrator analyste analyst preparateur conducteur hote "
                           "auxiliaire qualifie intervenant collaborateur referent superviseur supervisor leader general gerant principal poste metier national regional secteur "
                           "departement project clerk advisor director stage emploi offre assistance worker operative homme femme hf fh mission temps plein partiel urgent niveau "
                           "experimente adjointe chargee vacataire remplacant").split()}


def ressemblance(metier, titre):
    """0 à 1 : l'intitulé de l'offre par rapport à un métier cherché, ou None s'il ne dit rien (« Agent polyvalent », ou un nom que Merly ne connaît pas).
    Seulement un indice : ce sont les missions qui décident."""
    _mots_txt()
    q, t = set(formes(metier)), set(formes(titre))
    if not q:
        return None
    tous = q
    q = q - _GEN or q
    la = {x for x in q if x in t or _MEMES.get(x, set()) & t}
    dt = len(la) / len(q)
    dt *= .85 + .15 * len(tous & t | la) / len(tous)              # « Assistant comptable » est un peu moins « Comptable » que « Comptable »
    a, b = familles_de(metier, True), familles_de(titre)
    if a & b:
        return max(dt, .8)
    if a and b:
        return max(min(dt, .3), .4 if any(b & FAMILLES[k]["proches"] for k in a) else 0)
    # un métier connu et un titre inconnu : un mot commun sur deux (« Développeur foncier ») ne rapproche pas
    if dt >= .8:
        return dt
    return dt * .7 if dt and not a else None if not b else 0


# ---------------------------------------------------------------- ce que l'annonce dit du cadre
_NB = {**NOMBRES, "onze": 11, "treize": 13, "quatorze": 14, "seize": 16, "vingt": 20, "trente": 30, "cent": 100, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12}
_NBR = r"(\d{1,3}(?:[ .]\d{3})+|\d{1,6}|" + "|".join(_NB) + r")"
RE_EQUIPE = re.compile(r"\b(?:equipe|agence|structure|brigade|atelier|team|staff)(?: \w+)? (?:de |d'|of )" + _NBR + r"\b(?! (?:ans|mois|jours|years|m2))")
RE_TAILLE = re.compile(_NBR + r"\s+(?:salarie|collaborat|employe|personnes|agents|employees|people)")
RE_FORT = re.compile(r"\b(?:grande?|totale?|toute|forte|pleine|vraie?|reelle?|full|great|real)\s+$")
RE_ATTENDU = re.compile(r"^[^.;\n]{0,30}\b(?:appreci|souhait|requis|exige|attendu|indispensable|required|demande)")
RE_JOURS = re.compile(r"\b(\d|un|une|deux|trois|quatre|cinq|one|two|three|four|five) (?:jours?|days?)[^.;\n]{0,30}?(?:teletravail|home|remote|distance)|(?:teletravail|remote|hybrid)[^.;\n]{0,25}?\b(\d|un|deux|trois|quatre|cinq|one|two|three|four|five) (?:jours?|days?)")
CONTRE = {"Autonomie": r"\bprocedures? strict|\bobjectifs?\b[^.;\n]{0,25}(?:suivis?|controles?) chaque|\bmicro-?manag|\bstrictement encadre",
          "Rythme calme": r"\brythme (?:soutenu|intense|eleve)|\bcadences? (?:elevee|soutenue)|\bfast[- ]paced|\bsous pression",
          "Rythme soutenu": r"\brythme (?:calme|tranquille)",
          "Télétravail": r"\b100 ?% (?:sur site|presentiel|en presentiel)|\bpresence (?:obligatoire )?(?:au bureau|sur site)|\bon[- ]site only|\bfully on[- ]site",
          "Travail d'équipe": r"\bvous (?:etes|serez|travaillez) seule?\b|\bseule? (?:au|a votre) poste"}


def _nbre(x):
    return _NB[x] if x in _NB else int(re.sub(r"\D", "", x))


def lire_envies(t, p, neg, semaine):
    """{envie: (0-100, début, fin)} : au-dessus de 50 l'annonce le promet, plus ou moins nettement ; en dessous elle dit le contraire."""
    r = {}
    for nom, rx in ENVIES.items():
        for m in re.finditer(rx, p) if rx else ():
            if RE_PAS.search(p[max(0, m.start() - 28):m.start()]):
                r.setdefault(nom, (10, m.start(), m.end()))
                continue
            v = 95 if RE_FORT.search(p[max(0, m.start() - 12):m.start()]) else 70 if RE_ATTENDU.search(p[m.end():m.end() + 45]) else 84
            r[nom] = (v, m.start(), m.end())
            break
    for nom, rx in CONTRE.items():
        m = re.search(rx, p)
        if m and not RE_PAS.search(p[max(0, m.start() - 28):m.start()]):
            r[nom] = (14, m.start(), m.end())
    m = RE_JOURS.search(p)
    if m and r.get("Télétravail", (99,))[0] > 50:
        r["Télétravail"] = (min(97, 55 + 9 * _nbre(m.group(1) or m.group(2))), m.start(), m.end())
    elif r.get("Télétravail", (0,))[0] > 50:
        d, f = _phrase(p, *r["Télétravail"][1:])
        libre = re.search(r"\b(?:a volonte|total|full remote|illimite|libre)\b|\b100 ?%", p[d:f])
        partiel = re.search(r"\b(?:partiel|possible|ponctuel|occasionnel|hybrid\w*)\b", p[d:f])
        r["Télétravail"] = (97 if libre else 68 if partiel else 80, *r["Télétravail"][1:])
    m = RE_EQUIPE.search(p)
    if m:
        n = _nbre(m.group(1))
        r["Petite équipe"] = (max(15, 96 - 2.2 * n) if n <= 12 else max(15, 74 - 1.6 * n), m.start(), m.end())
    m = RE_TAILLE.search(p)
    if RE_EQUIPE.search(p):
        r.setdefault("Travail d'équipe", (72, *RE_EQUIPE.search(p).span()))
    if m and _nbre(m.group(1)) >= 50 and "Petite équipe" not in r:
        r["Petite équipe"] = (max(12, 45 - 5 * math.log(_nbre(m.group(1)) / 50 + 1) * 2), m.start(), m.end())
    if m and _nbre(m.group(1)) >= 50:
        r.setdefault("Grande entreprise", (min(95, 60 + 6 * math.log(_nbre(m.group(1)) / 50 + 1) * 2), m.start(), m.end()))
    if neg:
        r["Horaires réguliers"] = (34 if [x[0] for x in neg] == ["we"] else max(6, 26 - 9 * len(neg)), neg[0][3], neg[0][4])     # « du mardi au samedi » reste régulier
    elif semaine:
        r["Horaires réguliers"] = (90, semaine[1], semaine[2])
    return r


# ---------------------------------------------------------------- langue, dates, durée
_LANGUES = {"fr": "le la les des et est une vous nous dans pour avec sur du au aux votre notre par ou de en un",
            "en": "the and of to you we our your with for is are will on as an be have this that in a or",
            "de": "der die das und sie wir ist sind mit fur von zu im den ein eine einen ihre unser bei auf werden wird nach",
            "es": "el los las y es para con una por del nuestro su que se de la en un al como nuestra",
            "it": "il gli e di che per con una sono nel della delle dei la un si alla nostro sul le",
            "pt": "o os as e de para com uma por do da nos que em um voce nossa ao dos das",
            "nl": "de het een en van je wij voor met is zijn op te bij onze jij naar wordt als"}
NOM_LANGUE = {"fr": "français", "en": "anglais", "de": "allemand", "es": "espagnol", "it": "italien", "pt": "portugais", "nl": "néerlandais", "autre": "une autre langue"}
_LG = {k: set(v.split()) for k, v in _LANGUES.items()}


def lire_langue(t, p):
    """(langue, citation), ou None si le texte est court ou mélangé : dans le doute, l'offre reste."""
    lettres = [c for c in t if c.isalpha()]
    if len(lettres) >= 150 and sum(ord(c) > 0x36f for c in lettres) > .7 * len(lettres):
        return "autre", citer(t, 0, 1)
    M = re.findall(r"[a-z]+", p)
    if len(M) < 40:
        return None
    # chaque moitié doit être dans la même langue : une annonce traduite à la suite reste
    choix = set()
    for bout in (M[:len(M) // 2], M[len(M) // 2:]):
        n = {k: sum(x in v for x in bout) / len(bout) for k, v in _LG.items()}
        L = sorted(n, key=n.get, reverse=True)
        if n[L[0]] < .15 or n[L[0]] < 1.25 * n[L[1]]:
            return None
        if L[0] not in ("fr", "en") and max(n["fr"], n["en"]) > .6 * n[L[0]]:
            return None
        choix.add(L[0])
    return (choix.pop(), citer(t, 0, 1, 90)) if len(choix) == 1 else None


_MOIS = {m: i // 2 + 1 for i, m in enumerate("janvier january fevrier february mars march avril april mai may juin june juillet july aout august "
                                               "septembre september octobre october novembre november decembre december".split())}
RE_DEBUT = re.compile(r"\b(?:a partir d[ue']|a compter d[ue']|des(?: le)?|debut(?:ant)?|demarrage|prise de (?:poste|fonction)|date de debut|start(?:ing|s)?(?: date)?|from)\s*:?\s*(?:le |en |au |du |mois de |on |in )*"
                      r"(?:(\d{1,2})/(\d{1,2})/(20\d\d)|(?:(\d{1,2})(?:er|st|nd|rd|th)? )?(" + "|".join(_MOIS) + r")\b(?: (20\d\d))?)")
_NM = r"(\d{1,2}|" + "|".join(_NB) + r")"
RE_DUREE = re.compile(r"\b(?:cdd|stage|contrat|mission|interim|saison\w*|alternance|duree|contract|internship)\b[^.;\n\d]{0,28}?\b(?:de |d'|: ?|of |pour )?" + _NM +
                      r"(?:\s*(?:a|-|to)\s*" + _NM + r")?\s*(mois|semaines?|ans?|months?|weeks?|years?)\b(?! d'exp)|\b" + _NM + r"[- ](month|week|year)s?\b[- ](?:internship|contract|placement)")


def lire_dates(o, t, p):
    """{"debut": (jour tôt, jour tard, citation), "duree": (mois min, mois max, citation)} : seulement ce qui est écrit."""
    r = {}
    m = next((x for x in RE_DEBUT.finditer(p) if not RE_PAS.search(p[max(0, x.start() - 20):x.start()])), None)
    if m:
        if m.group(3):
            j, mo, an = int(m.group(1)), int(m.group(2)), int(m.group(3))
        else:
            j, mo, an = int(m.group(4) or 0), _MOIS[m.group(5)], int(m.group(6) or 0)
        if not an:                      # l'année n'est pas écrite : la prochaine fois que ce mois arrive, vu du jour de l'offre
            ref = time.localtime((o.get("ajoutee") or time.time() * 1000) / 1000)
            an = ref.tm_year + (mo < ref.tm_mon - 1)
        if 1 <= mo <= 12 and j <= 31:
            r["debut"] = (f"{an}-{mo:02d}-{j or 1:02d}", f"{an}-{mo:02d}-{j or 31:02d}", citer(t, m.start(), m.end()))
    if "CDI" not in [x[0] for x in lire_contrat(o, p)]:
        for texte, q in ((str(o.get("c") or ""), re.sub(r"[()]", " ", plat(o.get("c")))), (t, p)):
            m = next((x for x in RE_DUREE.finditer(q) if not re.search(r"essai|experience|preavis|formation", q[x.start():x.end() + 12])), None)
            if m:
                a, b, u = (_nbre(m.group(1)), m.group(2), m.group(3)) if m.group(1) else (_nbre(m.group(4)), None, m.group(5))
                k = 12 if u[0] in "ay" else 1 / 4.345 if u[0] in "sw" else 1
                r["duree"] = (a * k, (_nbre(b) if b else a) * k, citer(texte, m.start(), m.end()))
                break
    return r


_FAITS = {}


def faits(o):
    """Tout ce que l'annonce dit, gardé en mémoire tant que le texte ne change pas."""
    k = (o.get("id"), o.get("t"), o.get("v"), o.get("c"), hash(o.get("texte") or ""))
    f = _FAITS.get(o.get("id"))
    if f and f["k"] == k:
        return f
    # blancs réduits d'abord : des milliers d'espaces à la suite figeraient la lecture
    t = re.sub(r"\s*\n\s*", "\n", re.sub(r"[^\S\n]{2,}", " ", propre(o.get("texte"))))[:30000]
    p = plat(t)
    f = {"k": k, "texte": t, "p": p, "titre": mots(o.get("t")), "corps": set(mots(t)), "exp": lire_experience(t, p),
         "contrat": lire_contrat(o, p), "exiges": lire_exigences(t, p), "ou": situer(o.get("v"), o.get("pays") or "France"),
         "amb": [(a, n, m.start(), m.end()) for a, n, m in ((a, n, next((x for x in re.finditer(rx, p) if not RE_PAS.search(p[max(0, x.start() - 28):x.start()])), None))
                                                            for a, n, rx in AMBIANCE) if m]}
    f["neg"], f["semaine"] = lire_horaires(t, p)
    hors = hors_travail(p)
    f["missions"], f["noms"], f["domaines"], f["mots"], f["pleins"] = lire_missions(p, hors)
    f["hors"] = hors
    f["sac"] = sac(p, hors, o.get("t"))
    f["envies"] = lire_envies(t, p, f["neg"], f["semaine"])
    f["env"] = {n for n, x in f["envies"].items() if x[0] > 50}
    f["langue"], f["dates"] = lire_langue(t, p), lire_dates(o, t, p)
    _FAITS[o.get("id")] = f
    return f


# ---------------------------------------------------------------- réglages, format 2 (départ neutre : seule une langue étrangère écarte)
ASPECTS = (("rap", "Rapport pro"), ("sal", "Salaire"), ("ent", "Entreprise"), ("car", "Carrière"), ("per", "Perso"))
NOM_ASPECT = dict(ASPECTS)
NIVEAU_POIDS = {0: "Ne compte pas", 1: "Un peu", 2: "Moyen", 3: "Beaucoup"}
CONDITIONS = ("contrat", "exp", "dip", "permis", "langue", "dates")
HERITEES = ("metier", "distance", "salaire", "horaires")       # n'existent que si l'ancien réglage était en « Rédhibitoire »


def depart():
    return {"v": 2,
            "asp": [{"k": "rap", "p": 3, "metiers": []}, {"k": "sal", "p": 2, "vise": None, "haut": None}, {"k": "ent", "p": 1}, {"k": "car", "p": 2},
                    {"k": "per", "p": 2, "ville": "", "km": None, "kmin": None, "dist": 1, "env": []}],
            "cond": {"contrat": {"n": 1, "ch": []}, "exp": {"n": 1, "min": None, "max": None}, "dip": {"n": 1, "ch": []}, "permis": {"n": 1, "ch": []},
                     "langue": {"n": 2, "ch": ["fr", "en"]}, "dates": {"n": 0, "debut": "", "fin": "", "dmin": None, "dmax": None}},
            "fav": [], "noir": []}


def nombre(v):
    try:
        x = float(re.sub(r"[^\d.,-]", "", str(v)).replace(",", "."))
        return x if x >= 0 else None
    except ValueError:
        return None


def bornes(a):
    b, h = nombre(a.get("val")), nombre(a.get("val2"))
    m = a.get("mode")
    if m == "min":
        return b, None
    if m == "max":
        return None, h
    return (h, b) if b is not None and h is not None and b > h else (b, h)


# --- l'ancien format : neuf aspects, classés, « Ça compte » ou « Rédhibitoire »
ANCIENS = ("metier", "lieu", "salaire", "exp", "contrat", "permis", "ent", "horaires", "ambiance")
_ANCIEN_DEPART = ["metier", "salaire", "exp", "contrat", "permis", "ent"]


def passer(R):
    """Les anciens réglages dans le nouveau format. Ne modifie pas R ; un réglage déjà au format 2 ressort pareil."""
    if R.get("v") == 2:
        return R
    N = depart()
    N["fav"], N["noir"] = ([str(x) for x in R.get(k) or []] for k in ("fav", "noir"))
    L = [a for a in R.get("asp") or [] if isinstance(a, dict) and a.get("k") in ANCIENS]
    A = {a["k"]: a for a in L}
    if not A:
        return N
    P, C = {a["k"]: a for a in N["asp"]}, N["cond"]
    rouge = lambda k: bool(A.get(k, {}).get("on") and A[k].get("r"))  # noqa: E731
    if "metier" in A:
        P["rap"]["metiers"] = list(A["metier"].get("metiers") or [])
        P["per"]["env"] = list(A["metier"].get("env") or [])
    if "lieu" in A:
        b, h = bornes(A["lieu"])
        P["per"].update(ville=str(A["lieu"].get("ville") or ""), km=h, kmin=b, dist=1 if A["lieu"].get("on") or not A["lieu"].get("ville") else 0)
    if "salaire" in A:
        P["sal"]["vise"], P["sal"]["haut"] = bornes(A["salaire"])
    if A.get("horaires", {}).get("on") and "Horaires réguliers" not in P["per"]["env"]:
        P["per"]["env"].append("Horaires réguliers")
    # l'ordre d'avant donne l'importance ; l'ordre de départ, jamais touché, garde les valeurs de départ
    on = [a["k"] for a in L if a.get("on")]
    if on != _ANCIEN_DEPART:
        rang = []
        for k in on:
            n = {"metier": "rap", "salaire": "sal", "lieu": "per", "horaires": "per", "ent": "ent", "ambiance": "ent"}.get(k)
            if n and n not in rang:
                rang.append(n)
        for i, n in enumerate(rang):
            P[n]["p"] = 3 if i == 0 else 2 if i < 3 else 1
    for vieux, n in (("metier", "rap"), ("salaire", "sal")):
        if vieux in A and not A[vieux].get("on"):
            P[n]["p"] = 0                                      # mis de côté par la personne : ne compte pas non plus maintenant
    niveau = lambda k: 0 if not A[k].get("on") else 2 if A[k].get("r") else 1  # noqa: E731
    if "contrat" in A:
        C["contrat"] = {"n": niveau("contrat"), "ch": list(A["contrat"].get("ch") or [])}
    if "exp" in A:
        b, h = bornes(A["exp"])
        C["exp"] = {"n": niveau("exp"), "min": b, "max": h}
    if "permis" in A:                                          # n'écartait jamais : « Je préfère »
        ch, n = list(A["permis"].get("ch") or []), min(1, niveau("permis"))
        C["dip"], C["permis"] = {"n": n, "ch": [x for x in ch if x in NIVEAUX]}, {"n": n, "ch": [x for x in ch if x not in NIVEAUX]}
    for vieux, k in (("metier", "metier"), ("lieu", "distance"), ("salaire", "salaire"), ("horaires", "horaires")):
        if rouge(vieux):
            C[k] = {"n": 2}
    return N


def fr(n):
    return f"{int(round(n)):,}".replace(",", " ")


def ans(n):
    if n < 1:
        return f"{int(round(n * 12))} mois"
    return f"{n:g} an" + ("s" if n >= 2 else "")


def meme_ent(a, b):
    x, y = (re.sub(r"\b(sas|sarl|sa|eurl|scea|earl|gfa|sasu|snc|groupe)\b", " ", re.sub(r"[^a-z0-9]+", " ", plat(v))).split() for v in (a, b))
    return bool(x) and x == y


# ---------------------------------------------------------------- un aspect = [note 0-100 ou None, une phrase, les lignes du détail]
# une ligne = [signe, ce que Merly comprend, phrase citée] ; signe : p (plus), m (moins), q (à demander)
def _cit(f, a, b):
    return citer(f["texte"], a, b)


def _doux(x):
    """Additionne des plus et des moins sans jamais toucher 0 ni 100. Un petit plus vaut déjà 65 à 70 : une bonne nouvelle ne doit pas tirer la moyenne vers le bas."""
    return 60 + 36 * (1 - math.exp(-x / 30)) if x >= 0 else 60 * math.exp(x / 30)


# --- la base générale : ce qui distingue un métier, tiré des offres présentes dans Merly et des choix de la personne. Aucune liste de métiers.
_BASE = {}           # la dernière lecture des offres : {clé: résultat}
LISIBLES = 80        # mots appris gardés dans une version
HAUT, REFUS, ASSEZ, PRUDENCE = .35, .6, 3, 8     # réglés sur juge_sale.py et juge_general.py (métiers de réglage)


def sac(p, hors, titre):
    """Les mots du travail décrit : {souche: (début, fin) ou None si le mot n'est que dans le titre}. Ni l'employeur, ni les avantages, ni les mots passe-partout."""
    _mots_txt()
    r, k = {}, 0
    for m in _JETON.finditer(p):
        x, a = m.group(), m.start()
        while k < len(hors) and hors[k][1] <= a:
            k += 1
        if len(x) < 3 or x in _LIAISON or not x[0].isalpha() or (k < len(hors) and a >= hors[k][0]):
            continue
        s = souche(x)
        if s not in _PASSE and forme(x) not in _GEN and s not in r:
            r[s] = (a, m.end())
    for s in souches(titre):
        if s not in _PASSE and forme(s) not in _GEN:
            r.setdefault(s, None)
    return r


def _poids_mots(oui, n, fond, force=2):
    """{souche: poids} : combien de fois un mot est plus fréquent dans ces annonces qu'ailleurs, avec prudence quand il y en a peu."""
    return {s: math.log((a + force * fond(s)) / (n + force) / fond(s)) for s, a in oui.items() if a > 0}


def _total(S, W):
    """La somme des poids d'une annonce, ramenée à sa longueur : un long texte n'y gagne rien."""
    return sum(W[s] for s in S if s in W) / math.sqrt(len(S) + 12)


def _echelle(x, bas, haut):
    """0 à 100 : 50 à mi-chemin entre une annonce ordinaire et une annonce du métier."""
    return 6 + 88 / (1 + math.exp(-4.4 * ((x - bas) / max(.15, haut - bas) - .5)))


def _milieu(L, part=.5):
    L = sorted(L)
    return L[min(len(L) - 1, int(len(L) * part))] if L else 0


def lire_base(O, metiers):
    """Pour chaque métier cherché, les mots propres aux offres présentes qui portent son titre : {métier: {"mots", "conf", "bas", "haut", "n"}}.
    Un titre proche mais trompeur (« Développeur commercial ») décrit un autre travail que les autres du même titre : il pèse peu ou rien."""
    F = [(o, faits(o)) for o in O]
    cle = (tuple(metiers), len(F), hash(tuple(f["k"] for _, f in F)))
    if cle in _BASE:
        return _BASE[cle]
    # une annonce recopiée ne compte qu'une fois
    U = {}
    for o, f in F:
        if len(f["sac"]) >= 6:
            U.setdefault(frozenset(s for s, x in f["sac"].items() if x), (o, set(f["sac"])))
    U = list(U.values())
    val = {}
    for m in metiers:
        propres = {souche(x) for x in formes(m)} | set(souches(m))
        G, A, avis = [], [], []
        for o, x in U:
            k = _meme_titre(m, o.get("t"))
            (G if k else A).append(x - propres)
            if k:
                avis.append(k)
        if not G or len(A) < 5:                             # rien à comparer : le titre et les listes suffisent en attendant
            continue
        df = {}
        for x in A:
            for s in x:
                df[s] = df.get(s, 0) + 1
        fond = lambda s, df=df, n=len(A): (df.get(s, 0) + .3) / (n + 3)  # noqa: E731
        c = _accord(G, avis, fond)
        n, a = sum(c), {}
        for x, w in zip(G, c):
            for s in x:
                a[s] = a.get(s, 0) + w
        if n < .3:
            continue
        seuil = 1.4 if n >= 2.5 else .3                     # vu dans deux annonces du métier, dès qu'il y en a assez
        W = {s: w for s, w in _poids_mots({s: v for s, v in a.items() if v >= seuil}, n, fond).items() if w > .35}
        if not W:
            continue
        # chaque annonce du métier est jugée sans ses propres mots : c'est la hauteur qu'atteint une annonce jamais vue
        H = []
        for x, w in zip(G, c):
            if w >= .5 and n - w > .3:
                b = {s: a[s] - w for s in x if a[s] - w >= seuil * (n - w) / n}
                H.append(_total(x, {s: v for s, v in _poids_mots(b, n - w, fond).items() if v > .35}))
        bas = _milieu([_total(x, W) for x in A], .4)
        haut = _milieu(H) if H else bas + .5 * _total(G[0], W)
        if haut <= bas + .1:                                # ces annonces ne se ressemblent pas plus que les autres : rien à en tirer
            continue
        val[m] = {"mots": W, "conf": n / (n + 2) * len(A) / (len(A) + 8), "bas": bas, "haut": haut, "n": len(G)}
    _BASE.clear()
    _BASE[cle] = val
    return val


def _meme_titre(metier, titre):
    """Les mots du métier sont-ils tous dans le titre, sans les listes de métiers ? 0 : non. 1 : le titre commence par eux. ,3 : ils ne font que préciser
    un autre mot (« Juriste droit commercial », « Agent de propreté en laboratoire »), c'est souvent un autre métier."""
    q, L = set(formes(metier)), formes(titre)
    q = q - _GEN or q
    va = lambda x: x in q or any(x in _MEMES.get(y, set()) for y in q)  # noqa: E731
    if not q or not all(x in L or _MEMES.get(x, set()) & set(L) for x in q):
        return 0
    if q - _GEN and not va(next((x for x in L if x not in _GEN), "")):
        return .3
    tete = next((x for x in formes(metier) if x in _GEN), None)     # « Technicien de laboratoire » et « Directeur général de laboratoire »
    return .5 if tete and L[0] in _GEN and L[0] != tete and tete not in L else 1


def _accord(G, avis, fond):
    """0 à 1 par annonce : ce qu'elle a de commun avec les autres du même titre. Trop peu d'annonces pour trancher : ce que dit le titre, à moitié."""
    w = {s: max(0, -math.log(fond(s))) for x in G for s in x}
    lourd = lambda S: sum(w[s] for s in S)  # noqa: E731
    # presque la même annonce, publiée plusieurs fois : ensemble, elles en valent une
    P = [avis[i] / sum(lourd(x & y) >= .4 * lourd(x | y) for y in G) if x else 0 for i, x in enumerate(G)] if len(G) <= 400 else list(avis)
    if len(G) < 3:
        return [.5 * p for p in P]
    c = P
    for _ in range(3):                                      # celles qui se ressemblent se renforcent, les autres s'effacent
        n = {}
        for x, k in zip(G, c):
            for s in x:
                n[s] = n.get(s, 0) + k
        V = [sum(w[s] * max(0, n[s] - k) for s in x) / math.sqrt(len(x) + 12) for x, k in zip(G, c)]
        rang = sorted(zip(V, P))
        moitie, haut = sum(P) * .55, 0
        for v, p in rang:
            moitie -= p
            haut = v
            if moitie <= 0:
                break
        if not haut:
            return [.5 * p for p in P]
        c = [p * max(0, min(1, (v / haut - .3) / .5)) for v, p in zip(V, P)]
    return c


def sans_mots(base, retires):
    """La même base, sans les mots que la personne a retirés."""
    return {m: {**b, "mots": {s: w for s, w in b["mots"].items() if s not in retires}} for m, b in base.items()} if retires else base


def meme_liste(A, B):
    """Deux listes de mots appris disent-elles la même chose ? Oui dès que la moitié des mots gardés de l'une sont dans l'autre."""
    a, b = ({x[0] for x in L if x[2] > 0} for L in (A, B))
    return bool(a and b) and len(a & b) * 2 >= min(len(a), len(b))


def mots_des_choix(L, sans=()):
    """Ce que les annonces gardées et refusées ont de différent : [[souche, mot lisible, poids, gardées, refusées]], avec l'échelle pour noter. None s'il n'y a rien de net."""
    oui, non = ([x for x in L if x["oui"] is b and x["f"]["sac"]] for b in (True, False))
    if len(oui) < 3 or len(non) < 3:
        return None

    def poids(oui, non):
        A, B = {}, {}
        for D, X in ((A, oui), (B, non)):
            for x in X:
                for s in x["f"]["sac"]:
                    D[s] = D.get(s, 0) + 1
        a, b = len(oui), len(non)
        W = {}
        for s in {*A, *B}:
            u, v = A.get(s, 0), B.get(s, 0)
            if u + v < 2 or s in sans:                      # sans : les mots que la personne a retirés
                continue
            w = math.log((u + .5) / (a + 1) / ((v + .5) / (b + 1))) * (1 - 1 / (u + v))
            if abs(w) >= .45:
                W[s] = (w if w > 0 else REFUS * w, u, v)       # une annonce refusée l'est souvent pour autre chose que son métier
        return dict(sorted(W.items(), key=lambda x: (-abs(x[1][0]) * math.sqrt(x[1][1] + x[1][2]), x[0]))[:LISIBLES])
    W = poids(oui, non)
    if not any(w[0] > 0 for w in W.values()):
        return None
    # chaque choix est jugé sans lui-même
    seul = lambda x, D: [y for y in D if y is not x]  # noqa: E731
    note = lambda x: _total(x["f"]["sac"], {s: w[0] for s, w in poids(seul(x, oui), seul(x, non)).items()})  # noqa: E731
    pas = max(1, len(L) // 60)                              # des centaines de choix : un échantillon suffit pour l'échelle
    haut, bas = _milieu([note(x) for x in oui[::pas]]), _milieu([note(x) for x in non[::pas]])
    if haut <= bas + .05:
        return None
    lisible = {}
    for x in L:
        for s, z in x["f"]["sac"].items():
            if s in W and z:
                lisible.setdefault(s, x["f"]["texte"][z[0]:z[1]].lower())
    n = min(len(oui), len(non))
    return {"mots": [[s, lisible.get(s, s), round(w, 2), u, v] for s, (w, u, v) in W.items()], "bas": round(bas, 3), "haut": round(bas + HAUT * (haut - bas), 3), "conf": round(n / (n + PRUDENCE), 3)}


def general(m, f, ctx):
    """(note 0-100, confiance 0-1, mots reconnus) d'après la base générale : les offres au même titre, puis les choix acceptés dans une version."""
    L, M = [], {}
    b = (ctx.get("base") or {}).get(m)
    if b:
        L.append((_echelle(_total(f["sac"], b["mots"]), b["bas"], b["haut"]), b["conf"]))
        M.update(b["mots"])
    a = ctx.get("appris")
    if a:
        W = {x[0]: x[2] for x in a["mots"]}
        vus = sum(s in W for s in f["sac"])                 # aucun mot appris dans l'annonce : les choix n'en disent rien, ni bien ni mal
        L.append((_echelle(_total(f["sac"], W), a["bas"], a["haut"]), a["conf"] * min(1, vus / ASSEZ)))
        for s, w in W.items():
            M[s] = max(w, M.get(s, 0))
    if not L or len(f["sac"]) < 5:
        return 0, 0, []
    c = 1 - math.prod(1 - x[1] for x in L)
    if not c:
        return 0, 0, []
    return sum(x * w for x, w in L) / sum(w for _, w in L), c, [f["sac"][s] for s in sorted(M, key=lambda s: -M[s]) if M[s] > .5 and f["sac"].get(s)]


def _part(f, L):
    """0 à 1 : la part des phrases de travail de l'annonce où tombe au moins un de ces passages. L'employeur et les avantages n'en sont pas."""
    n = dedans = 0
    for m in re.finditer(r"[^.;:!?\n•]+", f["p"]):
        a, b = m.span()
        if len(re.findall(r"[a-z]{3,}", m.group())) >= 3 and not any(x < b and a < y for x, y in f["hors"]):
            n += 1
            dedans += any(a <= x[0] < b for x in L)
    return dedans / n if n else 0


def missions(metier, f):
    """Les missions de l'annonce face à un métier : (note 0-100, confiance 0-1, lignes, hors sujet, ce qui manque, missions citées, contredit,
    autre : un autre métier est vraiment prouvé, par plusieurs missions citables qui occupent la moitié du travail décrit)."""
    fam, M, L = familles_de(metier, True), f["missions"], []
    prises, nies, siennes, o, net = [], [], [], 0, False
    for k in fam:
        propres = communes = 0
        for i, (a, b, nie, force) in M.get(k, {}).items():
            (nies if nie else siennes).append((a, b, FAMILLES[k]["missions"][i]))
            if not nie and i in FAMILLES[k]["partout"]:
                communes += 1
            elif not nie:
                propres += force
        # un budget ou des prestataires à suivre, tous les métiers en ont : seuls, ils ne prouvent rien
        o = max(o, propres + .4 * communes if propres else .3 * min(1, communes))
        for ou, quoi in ((f["noms"], "Ce métier"), (f["domaines"], FAMILLES[k]["nom"][0].upper() + FAMILLES[k]["nom"][1:])):
            if k in ou and ou[k][2]:
                nies.insert(0, (ou[k][0], ou[k][1], quoi))
                net = True
    if o < .5:
        siennes = []
    siennes.sort()
    prises = [(a, b) for a, b, _ in siennes]
    V = [x for k in fam for x in f["mots"].get(k, {}).values() if not any(a <= x[0] < b for a, b in prises)]
    v = sum(x[2] for x in V) if o or len(V) >= 2 else 0     # un mot isolé ne prouve rien
    if v >= 1.2 or (o and v >= .5):                         # le vocabulaire du métier, même sans mission reconnue mot pour mot
        o += min(2.6, .75 * v)
        prises += [x[:2] for x in V]
    o += .5 if any(k in f["noms"] and not f["noms"][k][2] for k in fam) else 0
    if not fam:                                             # métier sans famille : ses propres mots, cherchés dans le texte
        mots_m = {x for x in formes(metier) if x not in _GEN}
        mots_m = {souche(y) for x in mots_m for y in {x} | _MEMES.get(x, set())}
        vus = {}
        for m in _JETON.finditer(f["p"]):
            if m.group()[0].isalpha() and souche(m.group()) in mots_m:
                if RE_PAS.search(f["p"][max(0, m.start() - 30):m.start()]):
                    nies.append((m.start(), m.end(), f["texte"][m.start():m.end()]))
                else:
                    vus.setdefault(_phrase(f["p"], m.start(), m.end())[0], (m.start(), m.end(), "L'annonce parle de « " + f["texte"][m.start():m.end()].lower() + " »"))
        siennes = sorted(vus.values())[:3]
        o = len(siennes)
        prises = [(a, b) for a, b, _ in siennes]
    libre = lambda k: [(a, b, force) for i, (a, b, nie, force) in M.get(k, {}).items() if not nie and i not in FAMILLES[k]["partout"] and not any(a < y and x < b for x, y in prises)]  # noqa: E731
    poids = lambda L: sum(x[2] for x in L)  # noqa: E731

    def autre(k):
        """Tout ce que l'annonce dit d'une autre famille : ses missions, et son vocabulaire hors de ce qui est déjà compté."""
        L = libre(k)
        w = sum(x[2] for x in f["mots"].get(k, {}).values() if not any(a <= x[0] < b for a, b in [*prises, *((y[0], y[1]) for y in L)]))
        return L, poids(L) + (min(2.6, .75 * w) if w >= 1.2 or (L and w >= .5) else 0)
    voisins = {v for k in fam for v in FAMILLES[k]["proches"]} - fam
    mots_v = V if not isinstance(V, tuple) else []
    V = max(((k, *autre(k)) for k in voisins), key=lambda x: x[2], default=(None, [], 0))
    X = max(((k, *autre(k)) for k in {*M, *f["mots"]} if k not in fam and k not in voisins), key=lambda x: x[2], default=(None, [], 0))
    v, x = V[2], X[2]
    # une mission isolée d'un autre métier ne prouve rien
    x = x if x > 1 else x * .4
    oe = o + .35 * v
    part = oe / (oe + x + .4 * max(0, v - o)) if oe else 0
    s = 8 + 90 * (1 - math.exp(-oe / 1.6)) * (.25 + .75 * part) - 16 * min(2, len(nies))
    conf = min(1, (o + v + x + len(nies)) / 2.4)
    if net or (nies and o < 1):                             # « aucune tâche de comptabilité » : c'est net, le titre n'y change rien
        s, conf = min(s, 10), 1
    # un autre travail n'est clair que s'il est dit d'au moins deux façons (deux missions, ou une mission détaillée), et plus fort que tout ce qui rappelle le métier cherché
    clair = 2 if net or (nies and o < 1) else (x >= 2 and poids(X[1]) >= 1.4 and x > o + v)
    # deux missions, ou une seule dite de plusieurs façons avec le vocabulaire de ce métier autour
    plusieurs = len(X[1]) >= 2 or (poids(X[1]) >= 1.4 and len(f["mots"].get(X[0], {})) >= 3)
    autre_dit = clair is True and plusieurs and x > 1.5 * (o + v) and _part(f, X[1]) >= .5
    vus = set()
    for a, b, nom in siennes:
        c = _cit(f, a, b)
        if c not in vus and len(vus) < 3:
            vus.add(c)
            L.append(["p", nom, c])
    for a, b, nom in nies[:1]:
        L.append(["m", nom + " : l'annonce dit que non", _cit(f, a, b)])
    if not siennes and o >= .6:
        a, b, _ = min(mots_v)
        L.append(["p", "Des mots de ce métier : " + ", ".join(dict.fromkeys(f["texte"][x[0]:x[1]].lower() for x in sorted(mots_v)[:4])), _cit(f, a, b)])
    if v >= 2 and v > o and V[1]:
        L.append(["p", f"Un travail voisin du tien : {FAMILLES[V[0]]['nom']}", _cit(f, *min(V[1])[:2])])
    if x >= 2 and plusieurs:                           # une seule mission, ou des mots isolés : trop peu pour l'affirmer
        L.append(["m", f"Une {'grande ' if autre_dit else ''}part d'un autre travail : {FAMILLES[X[0]]['nom']}", _cit(f, *min(X[1])[:2])])
    # trop court, ou écrit mais inconnu de Merly : ce n'est pas la même chose
    quoi = "" if o + v + x + len(nies) >= .7 else "court" if f["pleins"] < 5 else "inconnu"
    return max(3, min(98, s)), conf, L, not o and not v and not any(k in f["noms"] for k in fam), quoi, bool(siennes), clair, autre_dit


_STABLE = {"CDI": 0, "CDD": 1, "Saisonnier": 1.5, "Intérim": 1.7, "Alternance": 3, "Stage": 3.4}


def ecart_contrat(noms, ch):
    """Ce qui sépare un contrat des contrats voulus, de 0 (accepté) à 1. None si l'un des deux est inconnu de Merly (« Freelance ») : sans effet."""
    if set(noms) & set(ch):
        return 0
    E = [abs(_STABLE[a] - _STABLE[b]) for a in noms for b in ch if a in _STABLE and b in _STABLE]
    return min(1, min(E) / 3 + .15) if E else None


def _parcours(o, f, R, ctx):
    """Expérience, diplôme, contrat, permis, dates : [(points, ligne)]. « Peu importe » ne fait rien."""
    C, L = R["cond"], []
    pref = lambda k: C.get(k, {}).get("n", 0)  # noqa: E731
    e = f["exp"]
    if e and pref("exp") and (C["exp"]["max"] is not None or C["exp"]["min"] is not None):
        n, ferme, cit = e
        b, h = C["exp"]["min"], C["exp"]["max"]
        if h is not None and n > h:
            L.append((-min(22, 6 * (n - h)) * (1 if ferme else .55), ["m", f"{ans(n - h)} d'expérience de plus que toi", cit]))
        elif b is not None and n < b:
            L.append((-min(8, 2 * (b - n)), ["m", "Un poste pour quelqu'un de moins expérimenté que toi", cit]))
        else:
            L.append((3 + min(3, (h or n) - n), ["p", "Débutant accepté" if n == 0 else "Ton expérience suffit", cit]))
    if e and e[0]:
        i = f["texte"].find(e[2].strip("…"))                # l'expérience demandée porte sur quel métier ?
        d = [k for k, (a, b, nie) in f["noms"].items() if i >= 0 and i <= a <= i + len(e[2]) + 40 and not nie]
        if d and ctx["fam"]:
            if set(d) & ctx["fam"]:
                L.append((3, ["p", "Expérience demandée dans ton métier", e[2]]))
            elif not any(set(d) & FAMILLES[k]["proches"] for k in ctx["fam"]):
                L.append((-7, ["m", f"Expérience demandée dans un autre métier : {FAMILLES[d[0]]['nom']}", e[2]]))
    niv = max([NIVEAUX.get(x, 0) for x in C["dip"]["ch"]] or [0])
    for nom, ferme, cit in f["exiges"]:
        if nom in NIVEAUX:
            if pref("dip") and niv:
                d = NIVEAUX[nom] - niv
                L.append((4 - min(3, abs(d)), ["p", f"Ton diplôme convient : {nom} demandé", cit]) if d <= 0 else
                         (-(3 + 4 * d) * (1 if ferme else .5), ["m", f"{nom} {'demandé' if ferme else 'souhaité'}, au-dessus de ton diplôme", cit]))
        elif pref("permis") and C["permis"]["ch"]:
            ok = _a_permis(nom, C["permis"]["ch"])
            L.append((1.5, ["p", f"Tu as le nécessaire : {nom}", cit]) if ok else (-6 if ferme else -2.5, ["m", f"{nom} {'demandé' if ferme else 'apprécié'}", cit]))
    noms = [x[0] for x in f["contrat"]]
    if noms and pref("contrat") and C["contrat"]["ch"]:
        x = ecart_contrat(noms, C["contrat"]["ch"])
        cit = _cit(f, *f["contrat"][0][1:]) if f["contrat"][0][1] is not None else str(o.get("c") or o.get("t") or "")
        if x is not None:
            L.append((3, ["p", " ou ".join(noms) + " : ça te va", cit]) if not x else (-15 * x, ["m", f"{' ou '.join(noms)}, alors que tu préfères {' ou '.join(C['contrat']['ch'])}", cit]))
    if pref("langue") and f["langue"] and any(x in NOM_LANGUE for x in C["langue"]["ch"]) and f["langue"][0] not in C["langue"]["ch"]:
        L.append((-6, ["m", f"Annonce en {NOM_LANGUE.get(f['langue'][0], f['langue'][0])}" if f["langue"][0] != "autre" else "Annonce dans une autre langue", f["langue"][1]]))
    if pref("dates"):
        for nom, dedans, cit in _dates(f, C["dates"]):
            L.append((3 if dedans else -8, ["p" if dedans else "m", f"{nom} {'dans' if dedans else 'hors de'} ta fourchette", cit]))
    return L


def _a_permis(nom, ch):
    plus = {"Permis B": ("Permis BE", "Permis C", "Permis CE"), "Permis C": ("Permis CE",)}
    return nom in ch or any(x in ch for x in plus.get(nom, ()))


def _dates(f, c):
    r, D = [], f["dates"]
    if "debut" in D and (c.get("debut") or c.get("fin")):
        a, b, cit = D["debut"]
        r.append(("Début", not ((c.get("debut") and b < c["debut"]) or (c.get("fin") and a > c["fin"])), cit))
    if "duree" in D and (c.get("dmin") is not None or c.get("dmax") is not None):
        a, b, cit = D["duree"]
        r.append(("Durée", not ((c.get("dmin") is not None and b < c["dmin"] - .3) or (c.get("dmax") is not None and a > c["dmax"] + .3)), cit))
    return r


def n_rap(a, o, f, R, ctx):
    met = ctx["metiers"]
    if not met:
        return None, "Dis au Juge quels métiers tu cherches.", []
    mieux, muet = None, True                                # muet : rien de compris, ni comme ton travail, ni clairement comme un autre
    for m in met:
        s, conf, L, hors, quoi, vraie, clair, autre = missions(m, f)
        nie = clair == 2
        T = ressemblance(m, o.get("t"))
        cite = bool(clair) and any(x[0] == "m" and x[2] for x in L)     # un autre travail, clairement dit dans l'annonce et cité
        g, cg, vus = general(m, f, ctx)
        if cg and clair != 2:                               # les listes ne sont qu'un appui : la base générale pèse plus qu'elles
            c = .6 * conf
            s, conf = (c * s + cg * g) / (c + cg), max(conf, cg)
            if g >= 45 and len(vus) >= 2:
                quoi, hors = "", False
                if not any(x[0] == "p" for x in L):
                    z = sorted(vus[:4])
                    L.insert(0, ["p", "Des mots de ce métier : " + ", ".join(dict.fromkeys(f["texte"][a:b].lower() for a, b in z)), _cit(f, *z[0])])
            autre = autre and g < 45                        # l'annonce ressemble à celles du métier : les listes se trompent
        if T is None:                                       # le titre ne dit rien : il ne compte ni pour, ni contre
            v = conf * s + (1 - conf) * 22
            T = -1
        else:
            w = (.78 + .14 * (cg > 0 and T < .4 and g >= 45)) * conf     # un autre titre pèse peu quand le travail est reconnu
            v = w * s + (1 - w) * (8 + 70 * T)
        if quoi == "inconnu":                               # un travail décrit que Merly ne reconnaît pas : le titre seul ne vaut pas une bonne note
            v = 10 + 46 * max(.1, T)
        sauve = T >= .9 and not autre and not nie and v < 8 + 52 * T and (_meme_titre(m, o.get("t")) == 1 or bool(familles_de(m, True) & familles_de(o.get("t"))))   # le bon titre, et rien de clair contre lui : des missions mal reconnues ne l'effacent pas
        if sauve:
            v = 8 + 52 * T
        # une note basse se prouve : le titre d'un autre métier, connu de Merly ou non, ne suffit pas
        muet = muet and T < .6 and not cite and quoi in ("inconnu", "court")
        if mieux is None or v > mieux[0]:
            mieux = (v, m, T, conf, L, hors, s, quoi, vraie, autre, nie, sauve)
    v, m, T, conf, L, hors, s, quoi, vraie, autre, nie, sauve = mieux
    dit = any(x[0] == "p" for x in L)                       # du travail reconnu et cité, avant de parler du titre
    ctx["fam"], ctx["hors"] = familles_de(m, True), hors and T < .3 and autre and not muet      # écarter demande un autre métier prouvé
    ctx["verif"] = muet
    quoi = quoi or ("inconnu" if muet else "")
    titre = str(o.get("t") or "")
    if T >= .95:
        L.insert(0, ["p", f"« {m} » est dans tes métiers", titre])
    elif T >= .6:
        L.insert(0, ["p", f"Un titre proche de « {m} »", titre])
    elif T >= .4 and v >= 40:
        L.insert(0, ["p", f"Un métier voisin de « {m} »", titre])
    elif titre and v < 50 and T >= 0 and not muet:
        L.insert(0, ["m", "Le titre s'éloigne de tes métiers", titre])
    if quoi == "court":
        L.append(["q", "Annonce trop courte pour connaître les missions : à demander", ""])
    elif quoi == "inconnu":
        L.append(["q", "Un travail que Merly ne reconnaît pas : lis l'annonce pour juger", ""])
    P = _parcours(o, f, R, ctx)
    d = sum(x for x, _ in P)
    # plus on est près d'un bord, moins un détail pèse : la note reste nuancée
    v += d * (min(1, (100 - v) / 30) if d > 0 else min(1, v / 40))
    bon = s >= 55
    # chaque phrase ne dit que ce qui est prouvé : sans autre métier reconnu et cité, c'est Merly qui reconnaît peu de choses
    peu = "Peu de points communs avec ce que tu cherches." if autre or nie else "Merly reconnaît peu de points communs avec ce que tu cherches."
    if quoi == "inconnu":
        why = "Le titre correspond, mais Merly ne reconnaît pas le travail décrit." if T >= .6 else "Un travail que Merly ne reconnaît pas, sous un autre titre que les tiens."
    elif quoi == "court" and T >= .4:
        why = "Le titre correspond, mais l'annonce est trop courte pour en savoir plus."
    elif T >= .8 and not bon and nie:
        why = "Le bon titre, mais l'annonce dit que ce travail n'en fait pas partie."
    elif T >= .8 and not bon and autre:
        why = "Le bon titre, mais le travail décrit est surtout autre chose."
    elif quoi != "court" and (sauve or (T >= .8 and not bon) or (T >= .6 and not dit)):
        why = "Le titre correspond, mais Merly reconnaît mal le travail décrit."
    elif T < .4 and not vraie:                              # seulement des mots du métier : ne pas parler de missions
        why = "Quelques points communs avec ce que tu cherches." if v >= 32 else peu
    elif T < .4 and bon:
        why = "Un titre différent du tien, mais des missions proches."
    elif v >= 72:
        why = "Très proche de ce que tu cherches."
    elif v >= 50 and bon:
        why = "Une bonne partie du travail correspond."
    elif v >= 32:
        why = "Quelques points communs avec ce que tu cherches."
    else:
        why = peu
    return None if muet else v, why, L + [x for _, x in P]


AVANTAGES = [("13e mois", r"\b(?:13|treizieme) ?(?:e|eme)? mois|\b13th month"), ("Tickets restaurant", r"\b(?:tickets?|titres?|cheques?)[- ](?:restau\w*|repas)|\bmeal vouchers?"),
             ("Mutuelle", r"\bmutuelle|\bhealth insurance"), ("Primes", r"\bprimes?\b|\bbonus\b"), ("Intéressement", r"\binteressement|\bparticipation aux benefices|\bprofit[- ]sharing"),
             ("Véhicule de fonction", r"\b(?:voiture|vehicule) de fonction|\bcompany car"), ("Logement", r"\b(?:logement|loge) (?:fourni|possible|sur place)|\baccommodation provided")]


def n_sal(a, o, f, R, ctx):
    v, L, plus, moins = nombre(o.get("salV")), [], 0, 0
    av = []
    for nom, rx in AVANTAGES:
        m = re.search(rx, f["p"])
        if m:
            non = bool(RE_PAS.search(f["p"][max(0, m.start() - 28):m.start()]))
            plus, moins = plus + (not non), moins + non
            av.append(["m" if non else "p", ("Pas de : " if non else "Avantage : ") + nom.lower(), _cit(f, m.start(), m.end())])
    if not v:
        return None, "À creuser : l'annonce ne donne pas de salaire. Cela ne baisse pas la note.", [["q", "À demander : le salaire et les primes", ""]] + av[:3]
    dit = str(o.get("sal") or "")
    if str(o.get("dev") or "EUR").upper() not in ("EUR", "€"):
        return None, "Salaire dans une autre monnaie : pas comparé.", [["q", "À convertir toi-même", dit]]
    deja = re.search(r"\bnet", plat(dit))
    net = v if deja else v * NET
    ctx["net"] = net
    vise = nombre(a.get("vise"))
    if not vise:
        return None, f"Environ {fr(net)} € net par mois. Dis au Juge ce que tu vises.", av[:3]
    d = (net - vise) / vise
    s = 62 + 36 * (1 - math.exp(-4 * d)) if d >= 0 else 62 * math.exp(3.2 * d)
    s += (98 - s) * min(.25, .07 * plus) - min(6, 3 * moins)
    e = abs(net - vise)
    est = "" if deja else " (net estimé à partir du brut)"
    L.append(["p", f"{fr(e)} € de plus que ton objectif{est}" if e >= 20 else f"Pile ce que tu vises{est}", dit] if d >= 0 or e < 20 else ["m", f"{fr(e)} € de moins que ton objectif{est}", dit])
    if nombre(a.get("haut")) and net > nombre(a["haut"]):
        L.append(["p", "Au-dessus du haut de ta fourchette", dit])
    L += av[:3] or [["q", "Aucun avantage cité : à demander", ""]]
    why = ("Nettement au-dessus" if d > .12 else "Au-dessus" if d > .03 else "Autour" if d > -.03 else "Un peu en dessous" if d > -.1 else "En dessous" if d > -.3 else "Très en dessous") + " de ce que tu vises."
    return s, why, L


def n_ent(a, o, f, R, ctx):
    p, nom, env = f["p"], str(o.get("e") or ""), set(ctx["env"])
    L = []

    def dire(pts, quoi, m=None, cit=""):
        L.append((pts, ["p" if pts > 0 else "m", quoi, cit or (_cit(f, m.start(), m.end()) if m else "")]))
    if ctx["fav"]:
        dire(55, "Dans tes favorites", cit=nom)
    m = re.search(r"\b(?:cree\w*|fonde\w*|ouvert\w*|installe\w*|existe|depuis|established|founded|since)\s+(?:en |in |depuis )?(1[89]\d\d|20[0-3]\d)\b", p)
    age_e = time.localtime().tm_year - int(m.group(1)) if m else None
    if not m:
        m = re.search(r"\b(?:entreprise|maison|societe|domaine|groupe|association|company)\b[^.;\n]{0,40}\bdepuis (?:plus de |pres de )?(\d{1,3}) ans\b", p)
        age_e = int(m.group(1)) if m else None
    if m and age_e >= 0:
        dire(min(17, 5.5 * math.log(1 + age_e / 3)) if age_e >= 3 else -5, "Installée depuis longtemps" if age_e >= 10 else "Installée depuis quelques années" if age_e >= 3 else "Entreprise toute jeune", m)
    rx = r"\bcollectivite|\bhopital public|\betablissement public|\bservice public|\bfonction publique|\bmairie\b|\bpublic sector|\bfondation reconnue|\bministere\b"
    m = re.search(rx, p)
    if m or re.search(rx, plat(nom)):
        dire(15, "Cadre public, plutôt stable", m, "" if m else nom)
    t = RE_TAILLE.search(p)
    q = RE_EQUIPE.search(p)
    if t and _nbre(t.group(1)) >= 50:
        n = _nbre(t.group(1))
        if "Petite équipe" in env and "Grande entreprise" not in env:
            dire(-min(22, 5 * math.log(n / 20)), f"Grande structure ({fr(n)} personnes), tu en préfères une petite", t)
        else:
            dire((9 if "Grande entreprise" in env else 3) + min(8, 2 * math.log(n / 50 + 1)), f"{fr(n)} personnes" + (", comme tu aimes" if "Grande entreprise" in env else ", plutôt solide"), t)
    elif (q or t) and "Petite équipe" in env:
        m = q or t
        n = _nbre(m.group(1))
        if n <= 20:
            dire(17 - .5 * n, "Petite structure, comme tu aimes", m)
    for k, quoi, voulu, avec, sans in (("familial", "Entreprise familiale", "Ambiance familiale", 16, 6), ("convivial", "Bonne ambiance annoncée", "Ambiance familiale", 9, 4),
                                       ("bio", "Bio ou environnement", "Écologie, bio", 16, 0), ("valeurs", "Engagement social", "Utile aux autres", 15, 5)):
        x = next((y for y in f["amb"] if y[0] == k), None)
        if x and (avec if voulu in env else sans):
            dire(avec if voulu in env else sans, quoi, cit=_cit(f, *x[2:]))
    m = re.search(r"\b(?:forte|pleine) croissance|\bgrowing (?:company|business|fast)|\ben plein developpement|\bcarnet de commandes plein", p)
    if m:
        dire(8, "En croissance", m)
    m = re.search(r"\bredressement judiciaire|\bplan de sauvegarde|\brestructuration|\bliquidation judiciaire", p)
    if m and re.search(r"\b(?:notre|nos|l'entreprise|la societe|our)\b", p[max(0, m.start() - 60):m.start()]):
        dire(-26, "Situation fragile annoncée", m)
    # le secteur : le nom de l'entreprise, ou « spécialiste de », parle du métier cherché
    if ctx["fam"]:
        x = lire_missions(plat(nom))
        m = next((y for y in re.finditer(r"\bspecialis\w+ (?:de|du|des|dans|en|d')[^.;\n]{0,60}", p)), None)
        z = lire_missions(m.group()) if m else ({}, {}, {})
        if ctx["fam"] & (set(x[0]) | set(x[1]) | set(x[2])):
            dire(8, "Dans le secteur que tu cherches", cit=nom)
        elif ctx["fam"] & (set(z[0]) | set(z[1]) | set(z[2])):
            dire(8, "Dans le secteur que tu cherches", m)
    if not L:
        return None, "L'annonce n'en dit pas assez sur l'entreprise.", [["q", "À chercher : la taille et l'ancienneté de l'entreprise", ""]]
    s = _doux(sum(x for x, _ in L))
    L.sort(key=lambda x: -abs(x[0]))
    why = "Dans tes favorites." if ctx["fav"] else L[0][1][1] + (" et " + L[1][1][1][0].lower() + L[1][1][1][1:] if len(L) > 1 else "") + "."
    return s, why, [x for _, x in L]


CARRIERE = [  # (points, ce que Merly comprend, motif, envies qui le font peser plus)
    (22, "Vraie formation prévue", r"\b(?:parcours|plan|programme|budget|cycle) (?:\w+ )?(?:de )?formations?|\bformations? (?:regulieres?|continues?|certifiantes?|diplomantes?|financees?)|\bformations? [^.;\n]{0,12}prises? en charge|"
         r"\bjours? (?:par an )?(?:de formation|pour vous former)|\blearning budget|\btraining (?:programme|program|budget)", ("Se former", "Apprendre", "Monter en compétences")),
    (12, "Formation à l'arrivée", r"\bformations? (?:internes?|assurees?|au poste|a l'arrivee|possibles?|dispensees?)|\bvous former\b|\bnous vous formons|\btraining provided|\bfull training|\bmontee? en competences?|\bdevelopp\w+ (?:vos|tes) competences", ("Se former", "Apprendre", "Monter en compétences")),
    (20, "Évolution annoncée", r"\bevolutions? (?:\w+ ){0,2}(?:vers|possibles?|prevues?|rapides?|internes?|professionnelles?)|\b(?:possibilites?|perspectives?) d'evolution|\bevoluer (?:vers|rapidement|au sein)|\bcareer (?:path|progression|development)|\bpromotion interne", ("Évoluer vite",)),
    (14, "Des responsabilités", r"\bvous (?:encadrez|encadrerez|dirigez|managez|pilotez)|\bmanagement d(?:e|')|\bencadrement d(?:e|')|\byou (?:will )?(?:lead|own|manage a team)|\bvous etes responsable d", ("Responsabilités", "Encadrer une équipe")),
    (10, "Des choses nouvelles à apprendre", r"\bprojets? (?:tres )?(?:varies|divers)|\b(?:missions?|taches?) (?:tres )?(?:variees?|diverses)|\bnouvelles? (?:recettes?|techniques?|technologies)|\bmentor|\bvous apprendrez|\byou will learn|\btutorat", ("Apprendre", "Nouveauté", "Variété des tâches")),
    (15, "Une embauche peut suivre", r"\bembauche (?:possible|a la cle|en fin|envisag)|\bcdi (?:possible|a la cle|envisag)|\bpossibilite (?:de |d')(?:cdi|embauche)|\btitularisation|\bview to permanent", ("Stabilité",)),
    (-15, "Surtout de l'exécution", r"\btaches? (?:de suivi|repetitives?|simples?)|\bvous assistez|\btravail repetitif|\bsimple execution", ())]


def n_car(a, o, f, R, ctx):
    L, vus = [], set()
    for pts, quoi, rx, env in CARRIERE:
        m = re.search(rx, f["p"])
        if not m or (quoi == "Formation à l'arrivée" and "Vraie formation prévue" in vus):
            continue
        vus.add(quoi)
        if RE_PAS.search(f["p"][max(0, m.start() - 28):m.start()]):
            if pts > 0:
                L.append((-pts * .8, ["m", quoi + " : l'annonce dit que non", _cit(f, m.start(), m.end())]))
            continue
        L.append((pts * (1.35 if set(env) & set(ctx["env"]) else 1), ["p" if pts > 0 else "m", quoi, _cit(f, m.start(), m.end())]))
    noms = [x[0] for x in f["contrat"]]
    if L and noms and not {"CDI", "Alternance"} & set(noms) and "Une embauche peut suivre" not in vus:
        c = f["contrat"][0]
        L.append((-10, ["m", "Contrat court, rien sur la suite", _cit(f, *c[1:]) if c[1] is not None else str(o.get("c") or o.get("t") or "")]))
    if not L:
        return None, "L'annonce ne parle ni de formation ni d'évolution.", [["q", "À demander : la formation et l'évolution possible", ""]]
    s = _doux(sum(x for x, _ in L))
    if len(L) < 3 and not {"Évolution annoncée"} & vus:
        L.append((0, ["q", "Aucune évolution citée : à demander", ""]))
    return s, "Un vrai plus pour la suite." if s >= 78 else "Un plus pour la suite." if s >= 60 else "Utile, sans plus, pour la suite." if s >= 42 else "Peu de choses pour la suite.", [x for _, x in L]


_HORS_PERSO = {"Près de chez moi"}


def n_per(a, o, f, R, ctx):
    S, L, d = [], [], ctx["km"]
    dist = a.get("dist", 1)
    if d is not None and dist:
        tele = f["envies"].get("Télétravail", (0,))[0]
        jours = max(0, min(5, (tele - 55) / 9)) if tele > 50 else 0
        e, h, b = d * (1 - .13 * jours), nombre(a.get("km")), nombre(a.get("kmin"))
        # tout près vaut 74 : être à côté est une bonne nouvelle, pas un poste de rêve. Au-dessus, il faut que l'annonce promette ce que la personne aime
        s = (74 - 14 * (e / h) ** 1.2 if e <= h else 60 * math.exp(-1.1 * (e - h) / h)) if h else 74 * math.exp(-e / 65)
        if b is not None and d < b:
            s = 30
        S.append((max(4, min(97, s)), 1.4 if "Près de chez moi" in ctx["env"] else 1))
        loin = d > h if h else d > 40
        L.append(["m" if loin else "p", (f"{fr(d)} km de chez toi" if d >= 1 else "Dans ta commune") + (f", plus que tes {fr(h)} km" if h and d > h else "") + (", moins gênant avec le télétravail" if loin and jours else ""), str(o.get("v") or "")])
    elif ctx["chez"] and dist:
        L.append(["q", "Lieu trop vague : distance à vérifier", str(o.get("v") or "")])
    env = [e for e in ctx["env"] if e not in _HORS_PERSO]
    vues = [(e, f["envies"][e]) for e in env if e in f["envies"]]
    for e, (v, x, y) in vues:
        S.append((v, min(.5, 1.6 / len(vues))))
        L.append(["p" if v > 50 else "m", e if v > 50 else "Travail " + f["neg"][0][1] if e == "Horaires réguliers" and f["neg"] else f"{e} : plutôt le contraire", _cit(f, x, y)])
    if S:
        s = sum(v * p for v, p in S) / sum(p for _, p in S)
        s += (96 - s) * min(.55, .22 * max(0, sum(1 if v > 50 else -1 for _, (v, *_) in vues)))     # chaque envie tenue rapproche du haut
        if "Horaires réguliers" not in env:
            for _, nom, c, *_ in f["neg"]:
                s *= .93
                L.append(["m", "Travail " + nom, c])
    absents = [e for e in env if e not in f["envies"]]
    if absents:
        L.append(["q", ("L'annonce n'en parle pas : " if f["texte"] else "À demander : ") + ", ".join(e.lower() for e in absents[:4]), ""])
    if not S:
        return None, "Dis au Juge d'où tu pars et ce qui compte pour toi." if not ctx["chez"] and not env else "Rien de clair dans l'annonce sur le lieu ou tes envies.", L
    pour, contre = [x[1] for x in L if x[0] == "p"], [x[1] for x in L if x[0] == "m"]
    bas = lambda x: (x[0].lower() + x[1:]).split(", ")[0]  # noqa: E731
    why = (pour[0] + (", " + pour[1][0].lower() + pour[1][1:] if len(pour) > 1 else "") if pour else "") + ((", mais " if pour else "") + (bas(contre[0]) if pour else contre[0].split(", ")[0]) if contre else "") + "."
    return s, why, L


REGLES = {"rap": n_rap, "sal": n_sal, "ent": n_ent, "car": n_car, "per": n_per}


# ---------------------------------------------------------------- conditions : [raison, règle, phrase citée] seulement si l'annonce dit clairement le contraire
def exigences(R, f):
    """[(ok | at | ko, texte)] pour « Ce que demande l'annonce »."""
    dip, per = R["cond"]["dip"]["ch"], R["cond"]["permis"]["ch"]
    niv, r = max([NIVEAUX.get(x, 0) for x in dip] or [0]), []
    for nom, ferme, _ in f["exiges"]:
        d = nom in NIVEAUX
        ok = niv >= NIVEAUX[nom] if d else _a_permis(nom, per)
        r.append(["ok" if ok else "ko" if ferme and (dip if d else per) else "at", nom + ("" if ferme else " (un plus)")])
    return r


def tenues(o, f, R, ctx):
    """Les conditions « Obligatoire » d'une offre qui n'est pas écartée : [[condition, ok | at]]. at = l'annonce n'en parle pas."""
    C, noms = R["cond"], [x[0] for x in f["contrat"]]
    dit = {"contrat": bool(ecart_contrat(noms, C["contrat"]["ch"]) is not None), "exp": bool(f["exp"]), "dip": any(x[0] in NIVEAUX for x in f["exiges"]),
           "permis": any(x[0] not in NIVEAUX for x in f["exiges"]), "langue": bool(f["langue"]), "dates": bool(_dates(f, C["dates"])),
           "metier": not ctx.get("verif"), "distance": ctx["km"] is not None, "salaire": bool(ctx.get("net")), "horaires": "Horaires réguliers" in f["env"]}
    return [[k, "ok" if dit[k] else "at"] for k in (*CONDITIONS, *HERITEES) if C.get(k, {}).get("n") == 2]


def ecarter(o, f, R, ctx):
    C = R["cond"]
    ferme = lambda k: C.get(k, {}).get("n") == 2  # noqa: E731
    if ferme("metier") and ctx["metiers"] and ctx.get("hors"):
        return ["Hors de ton métier", "métier : " + ", ".join(ctx["metiers"][:3]), str(o.get("t") or "")]
    noms, ch = [x[0] for x in f["contrat"]], C["contrat"]["ch"]
    if ferme("contrat") and noms and ecart_contrat(noms, ch):
        c = f["contrat"][0]
        return ["Contrat que tu n'acceptes pas", "contrat : " + ", ".join(ch), _cit(f, *c[1:]) if c[1] is not None else str(o.get("c") or o.get("t") or "")]
    if ferme("exp") and f["exp"]:
        n, dur, cit = f["exp"]
        b, h = C["exp"]["min"], C["exp"]["max"]
        if h is not None and n > h and dur:
            return ["Trop d'expérience demandée", f"expérience : {fr(h)} ans au plus", cit]
        if b is not None and n < b:
            return ["Pas assez d'expérience demandée", f"expérience : au moins {fr(b)} ans", cit]
    niv = max([NIVEAUX.get(x, 0) for x in C["dip"]["ch"]] or [0])
    for nom, dur, cit in f["exiges"]:
        if nom in NIVEAUX and ferme("dip") and niv and dur and NIVEAUX[nom] > niv:
            return ["Diplôme que tu n'as pas", "diplôme : " + ", ".join(C["dip"]["ch"]), cit]
        if nom not in NIVEAUX and ferme("permis") and dur and C["permis"]["ch"] and not _a_permis(nom, C["permis"]["ch"]):
            return ["Permis ou certificat que tu n'as pas", "permis : " + ", ".join(C["permis"]["ch"]), cit]
    if ferme("langue") and f["langue"] and any(x in NOM_LANGUE for x in C["langue"]["ch"]) and f["langue"][0] not in C["langue"]["ch"]:
        return ["Annonce dans une autre langue", "langue de l'annonce : " + " ou ".join(NOM_LANGUE.get(x, x) for x in C["langue"]["ch"]), f["langue"][1]]
    if ferme("dates"):
        for nom, dedans, cit in _dates(f, C["dates"]):
            if not dedans:
                return [f"{nom} hors de ta fourchette", "dates et durée", cit]
    per, sal = _asp(R, "per"), _asp(R, "sal")
    if ferme("distance") and ctx["km"] is not None:
        h, b = nombre(per.get("km")), nombre(per.get("kmin"))
        if (h is not None and ctx["km"] > h) or (b is not None and ctx["km"] < b):
            return ["Trop loin de chez toi" if h is not None and ctx["km"] > h else "Trop près de chez toi", f"distance : {fr(h if h is not None and ctx['km'] > h else b)} km", str(o.get("v") or "")]
    if ferme("salaire") and ctx.get("net") and nombre(sal.get("vise")) and ctx["net"] < nombre(sal["vise"]) * .98:
        return ["Salaire sous ce que tu vises", f"salaire : au moins {fr(nombre(sal['vise']))} € net par mois", str(o.get("sal") or "")]
    if ferme("horaires") and f["neg"]:
        return ["Horaires qui ne te vont pas", "horaires : ni week-end, ni nuit, ni décalés", f["neg"][0][2]]
    return None


# ---------------------------------------------------------------- la note
def _asp(R, k):
    return next(a for a in R["asp"] if a["k"] == k)


def poids_de(R, regles=()):
    """L'importance de chaque aspect, avec ce que la version en place a changé (seulement après accord)."""
    P = {a["k"]: a["p"] for a in R["asp"]}
    for r in regles:
        g, _, k = r["id"].partition(":")
        if g == "poids" and P.get(k):
            P[k] = max(1, min(3, P[k] + r["pts"]))
    return P


def note_finale(V, P, appris=0):
    """Moyenne des aspects connus qui comptent. Le salaire ou le trajet ne remontent pas un poste loin de la recherche : au-dessus de Rapport pro,
    la note ne garde qu'une part de son avance, de presque tout (Rapport pro à 80) à presque rien (à 20), sans marche entre les deux."""
    if all(V.get(k) is None or not P.get(k) for k in ("rap", "sal", "per")):   # rien de la personne à comparer : pas de note inventée
        return None
    L = [(V[k], P[k]) for k in V if V[k] is not None and P.get(k)]
    if not L:
        return None
    m = sum(v * p for v, p in L) / sum(p for _, p in L)
    r = V.get("rap")
    if r is not None and P.get("rap") and m > r:
        m = r + (m - r) * (1 - (1 - 1 / (1 + math.exp((52 - r) / 10))) * {1: .5, 2: .8}.get(P["rap"], 1))
    return int(round(max(1, min(99, m + appris))))


_ASPECT_DU_THEME = {"Le métier": "rap", "Le contrat": "rap", "L'expérience": "rap", "Le salaire": "sal", "L'entreprise": "ent", "La distance": "per", "Les horaires": "per"}


def _appris(t, regles, P):
    """Les points appris pour une offre. Un aspect réglé sur « Ne compte pas » n'en donne aucun : il ne pèse plus du tout."""
    L = [r["pts"] for r in regles if r["id"] in t and P.get(_ASPECT_DU_THEME.get(t[r["id"]][0]), 1)]
    return max(-MAX_APPRIS, min(MAX_APPRIS, sum(L)))


def age(o, mtn):
    a = o.get("age")
    if not isinstance(a, (int, float)):
        return None
    aj = o.get("ajoutee")
    return a + (max(0, int((mtn - aj / 1000) / 86400)) if isinstance(aj, (int, float)) else 0)


def _mots_de(regles):
    """Les mots appris d'une version, ou None."""
    return next((r["mots"] for r in regles if r["id"] == MOTS and r.get("mots")), None)


def _metiers(R, rech=()):
    return list(dict.fromkeys(m for m in [*_asp(R, "rap")["metiers"], *rech] if formes(m)))


def contexte(o, f, R, chez, rech=(), base=None, regles=()):
    _mots_txt()
    return {"base": base, "appris": _mots_de(regles),
            "chez": chez, "km": km(chez[2:4], f["ou"][2:4]) if chez and f["ou"] else None, "fav": any(meme_ent(o.get("e"), x) for x in R["fav"]),
            "metiers": _metiers(R, rech), "env": _asp(R, "per")["env"], "fam": set()}


def juger_un(o, R, regles=(), remis=False, chez=None, mtn=None, rech=(), base=None, zone=((), ())):
    """Le verdict d'une offre : {n, a, rq, ec, frais, connus, peu, verif, cond}. ec = [raison, règle, phrase citée] si elle est écartée.
    a = {aspect: [note ou None, phrase, [[signe, ce que Merly comprend, phrase citée]]]}. frais = jours depuis la parution, pour trier, hors de la note.
    connus = le nombre d'aspects notés parmi ceux qui comptent ; peu = « Peu d'infos » : deux ou moins, alors qu'il en manque.
    verif = « À vérifier » : ni le travail décrit ni le titre ne disent quelque chose à Merly. Pas de note générale (n vide), pas écartée pour autant."""
    R = passer(R)
    f = faits(o)
    ctx = contexte(o, f, R, chez, rech, base, regles)
    A = {}
    for a in R["asp"]:                                          # Rapport pro d'abord : les autres se servent du métier reconnu
        v, why, L = REGLES[a["k"]](a, o, f, R, ctx)
        A[a["k"]] = [None if v is None else int(round(max(2, min(98, v)))), why, L]
    t = traits(o, f, R, ctx)
    P = poids_de(R, regles)
    verif = bool(ctx.get("verif") and P.get("rap"))
    n = None if verif else note_finale({k: x[0] for k, x in A.items()}, P, _appris(t, regles, P))
    su = [A[k][0] is not None for k in A if P.get(k)]            # parmi les aspects qui comptent
    ec = ecarter(o, f, R, ctx)
    if not ec and hors_zone(o, f, zone[1]):
        ec = ["Hors de la zone cherchée", "tes recherches : " + ", ".join(zone[0][:4]), str(o.get("v") or "")]
    cond = [] if ec else tenues(o, f, R, ctx)
    ec = None if remis else ec
    if any(meme_ent(o.get("e"), x) for x in R["noir"]):
        ec = ["Entreprise en liste noire", "liste noire", ""]
    g = age(o, mtn or time.time())
    return {"n": n, "a": A, "rq": exigences(R, f), "ec": ec, "frais": None if g is None else int(g), "connus": sum(su),
            "peu": sum(su) <= 2 and not all(su), "verif": verif, "cond": cond}


# ---------------------------------------------------------------- apprendre des retours
def traits(o, f, R, ctx):
    """Ce qui caractérise une offre : {clé: (thème, phrase)}. C'est là-dessus que les oui et les non se comparent."""
    t = {}
    ailleurs = set(mots(o.get("e"))) | set(mots(o.get("v")))
    for m in set(f["titre"]) - ailleurs - GENERIQUES:
        t["mot:" + m] = ("Le métier", m)
    for e in f["env"]:
        t["env:" + e] = ("Le métier", e)
    for k, M in f["missions"].items():       # beaucoup de vente, beaucoup d'administratif… : au moins deux missions de cette famille
        if sum(not x[2] for x in M.values()) >= 2 and k not in ctx.get("fam", ()):
            t["fam:" + k] = ("Le métier", FAMILLES[k]["nom"])
    if ctx.get("km") is not None:
        for d in (30, 60):
            if ctx["km"] > d:
                t[f"km:{d}"] = ("La distance", f"Plus de {d} km de chez toi")
    for c, *_ in f["contrat"]:
        t["ct:" + c] = ("Le contrat", c)
    for k, nom, *_ in f["neg"]:
        t["hor:" + k] = ("Les horaires", "Le travail " + nom)
    for k, nom, *_ in f["amb"]:
        t["amb:" + k] = ("L'entreprise", nom[0].upper() + nom[1:])
    for env, autres in DOUBLONS.items():     # le même mot ne donne pas deux bonus
        if any(x in t for x in autres):
            t.pop("env:" + env, None)
    v, b = nombre(o.get("salV")), nombre(_asp(R, "sal").get("vise"))
    if v and b and str(o.get("dev") or "EUR").upper() in ("EUR", "€") and v * (1 if re.search(r"\bnet", plat(o.get("sal"))) else NET) < b * .98:
        t["sal:bas"] = PHRASES["sal:bas"]
    if f["exp"]:
        if f["exp"][0] == 0:
            t["exp:deb"] = ("L'expérience", "Les offres ouvertes aux débutants")
        elif f["exp"][0] >= 3:
            t["exp:3"] = ("L'expérience", "3 ans d'expérience ou plus demandés")
    return t


# Les « pourquoi » : [motif, sens, ce que le Juge affiche, trait renforcé]
RAISONS = [(r"\bloin\b|\btrajet|\btransports?\b|\broute\b|\bdistance", "-", "Trajet trop long", "km:30"),
           (r"mal paye|pas assez paye|salaire (?:trop )?(?:bas|faible)|peu paye|sous-?paye", "-", "Salaire trop bas", "sal:bas"),
           (r"bien paye|bon salaire", "+", "Bon salaire", None), (r"trop court", "-", "Contrat trop court", None),
           (r"trop d'experience|pas assez d'experience|\bsenior\b|experience demandee", "-", "Trop d'expérience demandée", "exp:3"),
           (r"\bcaces\b|\bpermis\b|\bdiplome", "-", "Diplôme ou permis qui manque", None),
           (r"\bvente\b|\bvendre\b|\bprospect\w*|\bcommercial\b", "-", "Trop de vente", "fam:prospection"),
           (r"\bweek-?\s?end|\bsamedi|\bdimanche", "-", "Travail le week-end", "hor:we"), (r"\bnuit\b", "-", "Travail de nuit", "hor:nuit"),
           (r"\bhoraires?\b", "-", "Horaires", "hor:dec"), (r"\bfamilial", "+", "Maison familiale", "amb:familial"),
           (r"\bambiance|\bequipe\b|\bsympa", "+", "L'équipe", None), (r"\bbio\b|\becolog", "+", "Bio, environnement", "amb:bio"),
           (r"\bautonom", "+", "Autonomie", "env:Autonomie"), (r"\bdehors\b|\bexterieur|\bplein air", "+", "Travail dehors", "env:Travail dehors"),
           (r"\bbureau\b|\badministratif", "-", "Trop de bureau", "env:Bureau"), (r"\bj'?\s?adore|\bgenial|\bj'?\s?aime\b(?! pas)|\bpassion", "+", "Ça te plaît", None)]
PHRASES = {"km:30": ("La distance", "Plus de 30 km de chez toi"), "sal:bas": ("Le salaire", "Un salaire sous ce que tu vises"),
           "exp:3": ("L'expérience", "3 ans d'expérience ou plus demandés"), "hor:we": ("Les horaires", "Le travail le week-end"),
           "hor:nuit": ("Les horaires", "Le travail la nuit"), "hor:dec": ("Les horaires", "Le travail en horaires décalés"),
           "amb:familial": ("L'entreprise", "Entreprise familiale"), "amb:bio": ("L'entreprise", "Bio ou environnement"), "fam:prospection": ("Le métier", "prospection et vente"),
           "env:Autonomie": ("Le métier", "Autonomie"), "env:Travail dehors": ("Le métier", "Travail dehors"), "env:Bureau": ("Le métier", "Bureau")}


def lire_raisons(texte, oui):
    """Les raisons reconnues, seulement celles qui vont dans le sens du choix (« pas loin » dans un oui n'est pas un reproche)."""
    p = plat(texte)
    r = []
    for rx, s, nom, trait in RAISONS:
        m = re.search(rx, p)
        if m and (s == "+") == bool(oui):
            if re.search(r"\b(pas|jamais|aucun|sans|ni)\s+(?:\w+\s+){0,2}$", p[max(0, m.start() - 20):m.start()]):
                continue
            r.append((s, nom, trait))
    return r


def _paires(oui, non):
    """Sur 1 : combien de fois une offre gardée passe devant une offre refusée. 0,5 = au hasard."""
    L = [(a > b) + .5 * (a == b) for a in oui for b in non]
    return sum(L) / len(L) if L else None


def _lire_retours(offres, R, retours, chez, rech, sans=()):
    base = sans_mots(lire_base(offres, _metiers(R, rech)), sans)
    """Une ligne par offre décidée : les notes par aspect, sans rien d'appris, et ses traits."""
    par, L = {o.get("id"): o for o in offres}, []
    for i, r in retours.items():
        if i in par:
            o, f = par[i], faits(par[i])
            v = juger_un(o, R, (), True, chez, rech=rech, base=base)
            A = v["a"]
            ctx = contexte(o, f, R, chez, rech, base)
            ctx["fam"] = {k for m in ctx["metiers"] for k in familles_de(m, True)}
            L.append({"o": o, "f": f, "ctx": ctx, "verif": v["verif"], "oui": bool(r["oui"]), "V": {k: x[0] for k, x in A.items()}, "t": traits(o, f, R, ctx), "dit": lire_raisons(r.get("t") or "", r["oui"])})
    return L


MOTS = "mots:appris"  # la seule règle qui porte des mots tirés des annonces choisies


def constats(L):
    """Ce que chaque aspect explique des choix : {aspect: 0-1}, 0,5 = rien. Il faut au moins 5 oui et 5 non où il est connu."""
    r = {}
    for k in NOM_ASPECT:
        oui, non = ([x["V"][k] for x in L if x["oui"] == s and x["V"][k] is not None] for s in (True, False))
        if len(oui) >= 5 and len(non) >= 5:
            r[k] = _paires(oui, non)
    return r


def _en_offres(L, k, s):
    """Le constat dit avec des nombres d'offres, à la note qui le montre le mieux :
    « Tu as gardé 18 offres notées 60 ou plus en Perso, et refusé 3. En dessous : 2 gardées, 17 refusées. »"""
    oui, non = ([x["V"][k] for x in L if x["oui"] == b and x["V"][k] is not None] for b in (True, False))
    haut = lambda N, m: sum(v >= m for v in N)  # noqa: E731
    pl = lambda n, mot: f"{n} {mot}" + "s" * (n > 1)  # noqa: E731
    m = max((60, 50, 70, 40, 80), key=lambda m: s * (haut(oui, m) / len(oui) - haut(non, m) / len(non)))
    a, b = haut(oui, m), haut(non, m)
    return f"Tu as gardé {pl(a, 'offre')} {'notées' if a > 1 else 'notée'} {m} ou plus en {NOM_ASPECT[k]}, et refusé {b}. En dessous : {pl(len(oui) - a, 'gardée')}, {pl(len(non) - b, 'refusée')}."


def _regles_apprises(L, R, refus, confirmes, sans=()):
    oui = sum(1 for x in L if x["oui"])
    if oui < MINI or len(L) - oui < MINI:
        return []
    p0 = oui / len(L)
    C, dit = {}, {}
    for x in L:
        t = dict(x["t"])
        for s, _, k in x["dit"]:
            if k:
                t.setdefault(k, PHRASES[k])
                dit[k] = dit.get(k, 0) + 1
        for k, (th, ph) in t.items():
            c = C.setdefault(k, [0, 0, th, ph])
            c[0 if x["oui"] else 1] += 1
    S = []
    for k, (a, b, th, ph) in C.items():
        n = a + b
        if k in refus or n < 4:
            continue
        ecart = (a + 2 * p0) / (n + 2) - p0
        z = abs(a / n - p0) / math.sqrt(p0 * (1 - p0) / n)
        if abs(ecart) < .18 or z < (1.3 if dit.get(k, 0) >= 3 else 1.9):
            continue
        plus = ecart > 0
        pts = int(max(2, min(8, round(abs(ecart) * 18 * (1.4 if k in confirmes else 1))))) * (1 if plus else -1)
        if k.startswith("mot:"):
            exemple = next((m for x in L for m in re.findall(r"[^\W\d_]+", str(x["o"].get("t") or "")) if racine(plat(m)) == ph), ph).lower()
            ph = f"Les offres avec « {exemple} » dans le titre"
        elif k.startswith("env:"):
            ph = f"Les annonces qui parlent de « {ph.lower()} »"
        elif k.startswith("fam:"):
            ph = f"Les postes avec une part de « {ph} »"
        elif k.startswith("ct:"):
            ph = f"Les contrats {ph}"
        d = (f"{a} oui sur {n} offres de ce genre" if plus else f"{b} non sur {n} offres de ce genre") + f", contre {round((p0 if plus else 1 - p0) * 100)} % en général."
        if dit.get(k):
            d += f" Tu l'as écrit {dit[k]} fois."
        S.append((z, {"id": k, "s": "+" if plus else "-", "theme": th, "t": ph, "d": d, "pts": pts}))
    S.sort(key=lambda x: -x[0])
    vus, r = set(), []
    for _, x in S:                       # « plus de 30 km » et « plus de 60 km » : un seul des deux
        g = "km" if x["id"].startswith("km:") else x["id"]
        if g not in vus:
            vus.add(g)
            r.append(x)
    if MOTS not in refus and all("f" in x for x in L):
        M = mots_des_choix(L, sans)
        if M:
            r = [x for x in r if not x["id"].startswith("mot:")]     # les mots appris contiennent déjà ceux des titres : pas deux fois
            titre, fin = _dire_mots(M["mots"])
            dedans = {x[0] for x in M["mots"] if x[2] > 0}
            A = [x for x in L if len(dedans & set(x["f"]["sac"])) >= 2]
            d = f"Tu as gardé {sum(x['oui'] for x in A)} des {len(A)} offres où il y a au moins deux de ces mots." + fin
            r.insert(0, {"id": MOTS, "s": "+", "theme": "Le métier", "t": titre, "d": d, "pts": 0, "mots": M})
    # l'importance : au plus un aspect qui monte et un qui descend, sur un constat net
    if min(oui, len(L) - oui) >= 8:
        P, K = poids_de(R), constats(L)
        haut = [k for k in K if K[k] >= .68 and P[k] in (1, 2) and "poids:" + k not in refus]
        bas = [k for k in K if K[k] <= .32 and P[k] in (2, 3) and "poids:" + k not in refus]
        for k, s, quoi in ([(max(haut, key=K.get), 1, "semble peser plus que tu ne l'as dit")] if haut else []) + ([(min(bas, key=K.get), -1, "semble peser moins que tu ne l'as dit")] if bas else []):
            r.insert(0, {"id": "poids:" + k, "s": "+" if s > 0 else "-", "theme": "Ce qui compte", "t": f"{NOM_ASPECT[k]} {quoi}",
                         "d": _en_offres(L, k, s), "pts": s})
    return r[:12]


def apprendre(offres, R, retours, chez, refus=(), confirmes=(), rech=()):
    """Compare les oui et les non. Il faut des deux, au moins 4 offres par trait, et un écart net : sinon, rien."""
    return _regles_apprises(_lire_retours(offres, passer(R), retours, chez, rech), passer(R), refus, confirmes)


def _note_de(x, R, regles):
    P = poids_de(R, regles)
    appris = _appris(x["t"], regles, P)
    V = x["V"]
    if any(r["id"] == MOTS for r in regles):                # les mots appris changent le Rapport pro : il est relu
        ctx = {**x["ctx"], "appris": next(r["mots"] for r in regles if r["id"] == MOTS)}
        v = n_rap(_asp(R, "rap"), x["o"], x["f"], R, ctx)[0]
        V = {**V, "rap": v}
    if V.get("rap") is None and x.get("verif") and P.get("rap"):
        return 5 + appris                                   # toujours pas compris : à l'écran, elle passe après les offres notées
    n = note_finale(V, P, appris)
    return 50 + appris if n is None else n


def deviner(L, R, avant, refus=(), confirmes=(), sans=()):
    """Essai honnête : on apprend sur quatre cinquièmes des choix et on devine le reste, cinq fois. -> (justesse d'avant, justesse après), de 0 à 1."""
    oui, non = ([x for x in L if x["oui"] is b] for b in (True, False))
    if not oui or not non:
        return None, None
    a = _paires([_note_de(x, R, avant) for x in oui], [_note_de(x, R, avant) for x in non])
    B = []
    for tour in range(3 if len(L) <= 60 else 1):                # peu de choix : trois partages différents, pour qu'un seul ne décide pas
        N = {}
        for D in (oui, non):                                    # oui et non répartis également
            for i, x in enumerate(D):
                x["lot"] = (i * (1, 2, 3)[tour] + i // 5 * tour) % 5
        for lot in range(5):
            neuves = _regles_apprises([x for x in L if x["lot"] != lot], R, refus, confirmes, sans)
            N.update({id(x): _note_de(x, R, neuves) for x in L if x["lot"] == lot})
        B.append(_paires([N[id(x)] for x in oui], [N[id(x)] for x in non]))
    return a, sum(B) / len(B)


# ---------------------------------------------------------------- ce que l'interface appelle
def _textes(v):
    return [x for x in v if isinstance(x, str) and x.strip()] if isinstance(v, (list, tuple)) else []


def _regl(ctx, ranger=False):
    """Les réglages au format 2. ranger : écrit le passage, une seule fois, en gardant l'ancien à côté (regl_v1)."""
    R = ctx.lire("regl")
    if not isinstance(R, dict) or not isinstance(R.get("asp"), list):
        return depart()
    if R.get("v") != 2:
        N = passer(R)
        if ranger:
            ctx.ecrire("regl_v1", R)
            ctx.ecrire("regl", N)
        R = N
    D = depart()
    la = {str(a.get("k")): a for a in R["asp"] if isinstance(a, dict)}
    asp = []
    for a in D["asp"]:                                          # toujours les cinq, dans l'ordre, complets
        x = {**a, **{k: v for k, v in la.get(a["k"], {}).items() if k in a}}
        x["p"] = x["p"] if x["p"] in (0, 1, 2, 3) else a["p"]
        for k in ("metiers", "env"):
            if k in x:
                x[k] = _textes(x[k])
        for k in ("vise", "haut", "km", "kmin"):
            if k in x and not isinstance(x[k], (int, float)):
                x[k] = nombre(x[k])
        asp.append(x)
    C, cond = R.get("cond") if isinstance(R.get("cond"), dict) else {}, {}
    for k in (*CONDITIONS, *HERITEES):
        c, d = C.get(k), D["cond"].get(k, {"n": 0})
        if k in D["cond"] or isinstance(c, dict):
            c = c if isinstance(c, dict) else {}
            cond[k] = {**d, **{x: v for x, v in c.items() if x in d}}
            cond[k]["n"] = cond[k]["n"] if cond[k]["n"] in (0, 1, 2) else d["n"]
            if "ch" in cond[k]:
                cond[k]["ch"] = _textes(cond[k]["ch"])
    for k in ("min", "max"):
        cond["exp"][k] = nombre(cond["exp"][k])
    for k in ("dmin", "dmax"):
        cond["dates"][k] = nombre(cond["dates"][k])
    for k in ("debut", "fin"):
        cond["dates"][k] = cond["dates"][k] if isinstance(cond["dates"][k], str) else ""
    if not cond["langue"]["ch"]:
        cond["langue"]["ch"] = ["fr", "en"]
    return {"v": 2, "asp": asp, "cond": cond, **{k: _textes(R.get(k)) for k in ("fav", "noir")}}


def _chez(R):
    return situer(_asp(R, "per")["ville"])


def _rech(ctx):
    return [x for x in ctx.lire("rech") or [] if isinstance(x, str)]


def _lieux(ctx):
    """(les lieux cherchés, leurs zones), vides si le lieu ne doit rien écarter."""
    L = [x for x in ctx.lire("lieux") or [] if isinstance(x, str)]
    Z = zones_de(L)
    return (L, Z) if Z else ([], [])


def zone(ctx):
    """Les lieux qui écartent une offre, à montrer à l'écran."""
    return _lieux(ctx)[0]


def recherches(ctx, titres, lieux=None):
    """Les titres et les lieux cherchés dans Scrapping, donnés par l'écran : un module ne lit pas les réglages d'un autre. -> vrai si ça a changé.
    Un lieu vide veut dire partout : il est gardé, et le lieu n'écarte alors plus rien."""
    L = list(dict.fromkeys(str(t).strip()[:120] for t in titres or [] if str(t).strip()))[:200]
    V = None if lieux is None else list(dict.fromkeys(str(v or "").strip()[:120] for v in lieux))[:200]
    chg = L != _rech(ctx)
    if chg:
        ctx.ecrire("rech", L)
    if V is not None and V != (ctx.lire("lieux") or []):
        ctx.ecrire("lieux", V)
        chg = True
    return chg


def _versions(ctx):
    V = ctx.lire("versions") or []
    if not V:
        V = [{"n": 1, "quand": int(time.time() * 1000), "r": 0, "e": "Tes réglages de départ", "regles": []}]
        ctx.ecrire("versions", V)
        ctx.ecrire("active", 1)
    return V


def _retires(ctx):
    """Les mots appris que la personne a retirés : {souche: mot lisible}."""
    x = ctx.lire("motsRetires")
    return x if isinstance(x, dict) else {}


def _dire_mots(M):
    """La phrase d'une liste de mots appris, et ce qui vient des refus."""
    bons, mauvais = ([x[1] for x in M if (x[2] > 0) == b] for b in (True, False))
    return "Les annonces avec les mots " + ", ".join(f"« {x} »" for x in bons[:6]) if bons else "Les mots de tes choix", " Mots plutôt dans tes refus : " + ", ".join(mauvais[:5]) + "." if mauvais else ""


def _sans_retires(regles, ret):
    N = []
    for r in regles:
        if ret and r["id"] == MOTS and r.get("mots") and any(x[0] in ret for x in r["mots"]["mots"]):
            M = [x for x in r["mots"]["mots"] if x[0] not in ret]
            t, d = _dire_mots(M)
            r = {**r, "t": t, "d": r["d"].split(" Mots plutôt dans tes refus : ")[0] + d, "mots": {**r["mots"], "mots": M}}
        N.append(r)
    return N


def _regles(ctx, n):
    return _sans_retires(next((v["regles"] for v in _versions(ctx) if v["n"] == n), []), _retires(ctx))


def _base(ctx, O, R):
    return sans_mots(lire_base(O, _metiers(R, _rech(ctx))), _retires(ctx))


def _vraies(ctx):
    return [o for o in ctx.offres() if not o.get("exemple")]


def etat(ctx):
    """Tout ce qu'il faut pour afficher la page. Range aussi les choix déjà faits sur les offres."""
    R = _regl(ctx, True)
    V, act = _versions(ctx), ctx.lire("active", 1)
    ret, chg = ctx.lire("retours", {}) or {}, False
    base = ctx.lire("base", 0) or 0
    la, vus = {o["id"] for o in _vraies(ctx)}, list(ret)[:base]
    for i in [i for i in ret if i not in la]:                   # offre supprimée : son retour ne compte plus
        del ret[i]
        chg = True
    for o in _vraies(ctx):
        choix = False if o.get("statut") == "non" else True if (o.get("et") or 0) >= 1 else None
        r = ret.get(o["id"])
        if choix is None:
            if r:
                del ret[o["id"]]
                chg = True
        elif not r or r["oui"] != choix:
            ret[o["id"]] = {"oui": choix, "t": (r or {}).get("t", "") or (ctx.lire("pq", {}) or {}).get(o["id"], ""), "quand": int(time.time() * 1000)}
            chg = True
    if chg:
        ctx.ecrire("retours", ret)
    vus = [ret[i]["oui"] for i in vus if i in ret]
    neuve = 0 if min(sum(vus), len(vus) - sum(vus)) < MINI else len(vus)     # un calcul fait sans assez de oui ou de non n'a rien pu apprendre : ces retours restent à lire
    if neuve != base:
        base = neuve
        ctx.ecrire("base", base)
    prop = ctx.lire("proposee")
    return {"regl": R, "rech": _rech(ctx), "lieux": ctx.lire("lieux") or [], "zone": zone(ctx), "poids": poids_de(R, _regles(ctx, act)), "versions": [{k: v[k] for k in ("n", "quand", "r", "e")} for v in V], "active": act,
            "retours": max(0, len(ret) - base), "total": len(ret), "oui": sum(1 for r in ret.values() if r["oui"]), "mini": MINI, "besoin": BESOIN.get(len(V), 20), "proposee": prop,
            "tri": ctx.lire("tri"), "exp": ctx.lire("exp", {}) or {}, "remis": ctx.lire("remis", {}) or {}, "pq": ctx.lire("pq", {}) or {},
            "avis": ctx.lire("avis", {}) or {}, "avisC": ctx.lire("avisC", {}) or {}, "com": ctx.lire("com", {}) or {}}


def juger(ctx, ids=None):
    """{id: verdict}. ids vide = toutes les offres."""
    R = _regl(ctx)
    chez, regles, remis, rech = _chez(R), _regles(ctx, ctx.lire("active", 1)), ctx.lire("remis", {}) or {}, _rech(ctx)
    voulu, O = set(ids) if ids else None, _vraies(ctx)
    base = _base(ctx, O, R)
    lieux = _lieux(ctx)
    return {o["id"]: juger_un(o, R, regles, o["id"] in remis, chez, rech=rech, base=base, zone=lieux) for o in O if voulu is None or o["id"] in voulu}


def lire(ctx, ids):
    """Lit des annonces sans les noter : le tri montre son avancement, puis note tout d'un coup avec la même base."""
    voulu = set(ids)
    return sum(1 for o in _vraies(ctx) if o["id"] in voulu and faits(o))


def _lisibles(O):
    """{souche: le mot tel qu'une annonce l'écrit}."""
    dit = {}
    for o in O:
        f = faits(o)
        for s, z in f["sac"].items():
            if z:
                dit.setdefault(s, f["texte"][z[0]:z[1]].lower())
        t = propre(o.get("t"))
        for m in _JETON.finditer(plat(t)):                  # un mot lu seulement dans un titre
            dit.setdefault(souche(m.group()), t[m.start():m.end()].lower())
    return dit


def mots_visibles(ctx):
    """Les mots qui servent vraiment à noter, à montrer et à retirer : {"gardes", "refus", "retires": [[souche, mot]], "metiers": [[métier, [[souche, mot]]]]}."""
    R, O = _regl(ctx), _vraies(ctx)
    dit = _lisibles(O)
    M = _mots_de(_regles(ctx, ctx.lire("active", 1))) or {"mots": []}
    return {"gardes": [x[:2] for x in M["mots"] if x[2] > 0], "refus": [x[:2] for x in M["mots"] if x[2] < 0], "retires": [[s, m] for s, m in _retires(ctx).items()],
            "metiers": [[m, [[s, dit.get(s, s)] for s in sorted(b["mots"], key=lambda s: (-b["mots"][s], s))]] for m, b in _base(ctx, O, R).items() if b["mots"]]}


def mot_retirer(ctx, souche_, mot, oui=True):
    """Un mot retiré ne compte plus, dans aucune version, et ne revient pas tout seul."""
    x = dict(_retires(ctx))
    if oui:
        x[str(souche_)[:60]] = str(mot)[:60]
    else:
        x.pop(str(souche_), None)
    ctx.ecrire("motsRetires", x)


def _refusees(ctx):
    x = ctx.lire("motsNon")
    return x if isinstance(x, list) else []


def mots_non(ctx, oui=True):
    """« Non » sur les mots appris : cette liste-là seulement. Une liste vraiment différente pourra être proposée plus tard. oui=False : annuler."""
    r = next((x for x in _candidates(ctx) if x["id"] == MOTS), None)
    if r:
        N = [x for x in _refusees(ctx) if not meme_liste(x, r["mots"]["mots"])]
        ctx.ecrire("motsNon", (N + [r["mots"]["mots"]])[-20:] if oui else N)


# ---------------------------------------------------------------- « Ajouter ce métier ? »
RE_HF = re.compile(r"[(\[]?\s*\b(?:h|f|m|w|d|x|nb|homme|femme)(?:\s*[/|-]\s*(?:h|f|m|w|d|x|nb|homme|femme)){1,3}\b\s*[)\]]?")
RE_FEMININ = re.compile(r"\((?:e|ne|se|re|ere|rice|trice|euse|ienne|ve|le|te|s)\)|(?<=[a-z])[·•.](?:e|ne|se|re|ere|rice|trice|euse|ienne|ve|le|te)(?:[·•.]?s)?\b")
RE_PAS_METIER = re.compile(r"^(?:(?:en|un|une|de|a|poste|contrat|offre|emploi|recrute|recherche|urgent|cdi|cdd|cdic|interim|saisonnier|stage|alternance|apprentissage|temps|plein|partiel|complet|mois|semaines?|jours?|ans?|"
                           r"ref|reference|n|no|debut|immediat|asap|france|cedex|\d[\w/.-]*|[a-z]{1,4}\d[\w-]*)\b[ .:°#]*)*$")
RE_FIN_CONTRAT = re.compile(r"\s+(?:en\s+)?(?:cdi|cdd|interim|\d{1,3} ?h(?:eures)?|(?:a )?temps (?:plein|partiel|complet)|urgent)(?:\s.*)?$")
RE_REF = re.compile(r"(?:\bref(?:erence)?\b\.?|\bn°)\s*:?\s*[\w/-]*\d[\w/-]*")


def titre_propre(o):
    """Le métier seul, tiré du titre d'une offre : ni H/F, ni ville, ni contrat, ni référence."""
    brut = re.sub(r"\s+", " ", propre(o.get("t"))).strip()[:300]
    t = brut
    for rx in (RE_FEMININ, RE_HF, RE_REF):                  # plat() garde la longueur : ce qui est trouvé dedans se coupe dans le vrai titre
        for m in reversed(list(rx.finditer(plat(t)))):
            t = t[:m.start()] + ("" if rx is RE_FEMININ else " ") + t[m.end():]
    lieux = {cle_ville(x) for x in re.split(r"[,()/|]| [-–] ", str(o.get("v") or "")) if cle_ville(x)}
    lieu = lambda x: cle_ville(x) in lieux or cle_ville(x) in REGIONS  # noqa: E731
    L = [x.strip(" .:-–—*!") for x in re.split(r"\s[-–—|•·/]+\s|[,;:()\[\]|•]|\s[-–—]|[-–—]\s", re.sub(r"\s+", " ", t))]
    L = [x for x in L if len(x) > 1 and not RE_PAS_METIER.match(plat(x)) and not lieu(x)]
    t = L[0] if L else brut
    m = RE_FIN_CONTRAT.search(plat(t))
    t = t[:m.start()] if m and m.start() > 2 else t
    M = t.split(" ")
    for i in range(1, len(M)):                              # « Vendeur à Nantes », « Vendeur Nantes 44 » : le lieu de l'offre, ou une commune après « à »
        suite = " ".join(M[i + 1:])
        apres = plat(M[i]) in ("a", "sur") and bool(suite)
        if lieu(" ".join(M[i:])) or (apres and (lieu(suite) or (suite[0].isupper() and not t.isupper() and cle_ville(suite) in _communes()))):
            t = " ".join(M[:i])
            break
    t = t.strip(" .:-–—*!") or brut
    if len(t) > 5 and t.isupper():
        t = t.lower()
    t = t[:1].upper() + t[1:]
    return t if len(t) <= 60 else t[:61].rsplit(" ", 1)[0]


def _offre(ctx, ident):
    return next((o for o in _vraies(ctx) if o["id"] == ident), None)


def metier_propose(ctx, ident):
    """Le titre à proposer après « Intéressé » sur une offre à vérifier, ou None : déjà dans les métiers, ou déjà refusé."""
    o = _offre(ctx, ident)
    t = titre_propre(o) if o else ""
    if not formes(t) or plat(t) in (ctx.lire("metNon") or []) or plat(t) in {plat(m) for m in _metiers(_regl(ctx), _rech(ctx))}:
        return None
    return t


def metier_non(ctx, ident):
    """« Non » : ce titre ne sera plus jamais proposé."""
    o = _offre(ctx, ident)
    if o:
        ctx.ecrire("metNon", list(dict.fromkeys([*(ctx.lire("metNon") or []), plat(titre_propre(o))])))


def mots_appris(ctx):
    """Tous les mots que le Juge tire des offres et des choix, lisibles : {"metiers": {métier: [mots]}, "gardes": [mots], "refus": [mots]}."""
    R, O = _regl(ctx), _vraies(ctx)
    B, dit = _base(ctx, O, R), _lisibles(O)
    M = next((r["mots"]["mots"] for r in _regles(ctx, ctx.lire("active", 1)) if r["id"] == MOTS and r.get("mots")), [])
    return {"metiers": {m: [dit.get(s, s) for s in sorted(b["mots"], key=lambda s: -b["mots"][s])[:LISIBLES]] for m, b in B.items()},
            "gardes": [x[1] for x in M if x[2] > 0], "refus": [x[1] for x in M if x[2] < 0]}


def ville(ctx, v):
    """Pour confirmer à l'écran la commune reconnue."""
    c = situer(v)
    return {"nom": c[0], "dep": c[1]} if c else None


def pourquoi(ctx, ident, texte):
    """Garde les mots de l'utilisateur ; renvoie ce que le Juge en retient."""
    pq = ctx.lire("pq", {}) or {}
    t = str(texte or "").strip()[:4000]
    if t:
        pq[ident] = t
    else:
        pq.pop(ident, None)
    ctx.ecrire("pq", pq)
    ret = ctx.lire("retours", {}) or {}
    if ident in ret and ret[ident].get("t", "") != t:
        ret[ident]["t"] = t
        ctx.ecrire("retours", ret)


def raisons(ctx, texte, oui):
    return [("+ " if s == "+" else "− ") + n for s, n, _ in lire_raisons(texte, oui)]


def remettre(ctx, ident, oui=True):
    r = ctx.lire("remis", {}) or {}
    if oui:
        r[ident] = 1
    else:
        r.pop(ident, None)
    ctx.ecrire("remis", r)


def _avis(ctx):
    a = ctx.lire("avis", {}) or {}
    return {k for k, v in a.items() if v == 0 and k != MOTS}, {k for k, v in a.items() if v == 1}


def _decides(ctx, R):
    return _lire_retours(_vraies(ctx), R, ctx.lire("retours", {}) or {}, _chez(R), _rech(ctx), _retires(ctx))


def _candidates(ctx):
    R = _regl(ctx)
    return _regles_apprises(_decides(ctx, R), R, (), (), _retires(ctx))


def compris(ctx):
    """Ce que les retours montrent aujourd'hui, avec les points déjà refusés pour pouvoir revenir dessus."""
    N, la = _refusees(ctx), _mots_de(_regles(ctx, ctx.lire("active", 1)))
    return [{**r, "refuse": any(meme_liste(x, r["mots"]["mots"]) for x in N), "place": bool(la) and meme_liste(la["mots"], r["mots"]["mots"])} if r["id"] == MOTS else r for r in _candidates(ctx)]


def constate(ctx):
    """« Ce qui te fait garder une offre » : {aspect: 0-100}, 0 = n'explique rien. Un aspect trop peu connu est absent."""
    return {k: int(round(max(0, v - .5) * 200)) for k, v in constats(_decides(ctx, _regl(ctx))).items()}


def _exigence(oui, non):
    """La justesse qu'une version doit atteindre sur des choix qu'elle n'a pas appris. Avec peu de choix, le hasard devine parfois bien : il faut faire mieux que
    ce qu'il donne presque toujours. Mesuré sur des choix tirés au hasard (tests/juge_hasard.py) : environ une fausse proposition sur cent."""
    return max(.6, min(.97, .5 + 2 * math.sqrt((oui + non + 1) / (12 * oui * non)))) if oui and non else 1


def calculer(ctx):
    """Prépare la version suivante, seulement si elle devine mieux des choix qu'elle n'a pas vus. Rien n'est appliqué ici."""
    etat(ctx)
    R, V = _regl(ctx), _versions(ctx)
    ret, act = ctx.lire("retours", {}) or {}, ctx.lire("active", 1)
    oui = sum(1 for r in ret.values() if r["oui"])
    if min(oui, len(ret) - oui) < MINI:                         # rien à comparer : on le dit, et ces retours restent à lire
        return {"rien": True, "manque": {"oui": max(0, MINI - oui), "non": max(0, MINI - len(ret) + oui)}}
    refus, conf = _avis(ctx)
    L = _decides(ctx, R)
    en_place, sans = _regles(ctx, act), _retires(ctx)
    neuf = _regles_apprises(L, R, refus, conf, sans)
    M = _mots_de(neuf)
    if M and any(meme_liste(x, M["mots"]) for x in _refusees(ctx)):     # cette liste a été refusée : le reste se propose sans elle
        refus = refus | {MOTS}
        neuf = [r for r in en_place if r["id"] == MOTS] + _regles_apprises(L, R, refus, conf, sans)     # celle déjà acceptée reste
    avant = {r["id"]: r for r in en_place}
    apres = {r["id"]: r for r in neuf}
    ch = []
    for k, r in apres.items():
        d = r["pts"] - (avant[k]["pts"] if k in avant else 0)
        if k == MOTS:
            if (avant.get(k) or {}).get("mots") != r["mots"]:
                ch.append({"id": k, "s": "+", "t": r["t"] + (" : mieux notées" if k not in avant else " : liste mise à jour"), "d": r["d"], "pts": 0})
        elif d and k.startswith("poids:"):
            ch.append({"id": k, "s": "+" if d > 0 else "-", "t": r["t"], "d": r["d"], "pts": d})
        elif d:
            verbe = ("gagnent" if d > 0 else "perdent") if r["t"].startswith("Les ") else ("fait gagner" if d > 0 else "fait perdre")
            ch.append({"id": k, "s": "+" if d > 0 else "-", "t": f"{r['t']} {verbe} {abs(d)} point{'s' if abs(d) > 1 else ''}", "d": r["d"], "pts": d})
    for k, r in avant.items():
        if k not in apres:
            ch.append({"id": k, "s": "=", "t": r["t"] + " : ne compte plus", "d": "Tes derniers retours ne le confirment pas.", "pts": -r["pts"]})
    essai = None
    if ch:
        a, b = deviner(L, R, en_place, refus, conf, sans)
        essai = {"avant": round(a * 100), "apres": round(b * 100)} if a is not None else None
        oui = sum(x["oui"] for x in L)
        if essai is None or b < a + .03 or b < _exigence(oui, len(L) - oui):     # elle ne devine pas nettement mieux : la version en place reste
            ch = []
    if not ch:
        ctx.ecrire("base", len(ret))
        ctx.ecrire("proposee", None)
        return {"rien": True, **({"essai": essai} if essai else {})}
    ch.sort(key=lambda x: (not x["id"].startswith("poids:"), -abs(x["pts"])))
    e = ", ".join(x["t"][0].lower() + x["t"][1:] for x in ch[:2])
    P = {"n": max(v["n"] for v in V) + 1, "r": len(ret), "e": e[0].upper() + e[1:], "regles": neuf, "change": ch, "essai": essai}
    ctx.ecrire("proposee", P)
    ctx.ecrire("avisC", {})
    return P


def _refaite(ctx, P):
    """La version proposée, sauf les changements refusés : ceux-là restent comme dans la version en place."""
    non = {k for k, v in (ctx.lire("avisC", {}) or {}).items() if v == 0}
    return [r for r in P["regles"] if r["id"] not in non] + [r for r in _regles(ctx, ctx.lire("active", 1)) if r["id"] in non]


def _retenir_refus(ctx, P):
    """Un ajout refusé ne sera pas reproposé (on peut revenir dessus dans « Ce que j'ai compris »)."""
    avant = {r["id"] for r in _regles(ctx, ctx.lire("active", 1))}
    a = ctx.lire("avis", {}) or {}
    for k, v in (ctx.lire("avisC", {}) or {}).items():
        if v == 0 and k == MOTS and _mots_de(P["regles"]):
            ctx.ecrire("motsNon", (_refusees(ctx) + [_mots_de(P["regles"])["mots"]])[-20:])
        elif v == 0 and k not in avant:
            a[k] = 0
    ctx.ecrire("avis", a)
    ctx.ecrire("avisC", {})


def apercu(ctx, n):
    """Les offres à voir dont la place change le plus avec la version n : {"n": offres comparées, "bouge": combien changent de place,
    "offres": [{id, a, b, ra, rb}]}. a, b : la note avant et après (None = pas comprise). ra, rb : la place dans « À voir »."""
    R = _regl(ctx)
    chez, P, rech, exp = _chez(R), ctx.lire("proposee"), _rech(ctx), ctx.lire("exp", {}) or {}
    A = _regles(ctx, ctx.lire("active", 1))
    B = _refaite(ctx, P) if P and P["n"] == n else _regles(ctx, n)
    O, remis = _vraies(ctx), ctx.lire("remis", {}) or {}
    base, L, lieux = _base(ctx, O, R), [], _lieux(ctx)
    for o in O:
        if o.get("statut") == "non" or o.get("fin") or (o.get("et") or 0) >= 1 or o["id"] in exp:
            continue
        va = juger_un(o, R, A, o["id"] in remis, chez, rech=rech, base=base, zone=lieux)
        if not va["ec"]:
            L.append({"id": o["id"], "a": va["n"], "b": juger_un(o, R, B, True, chez, rech=rech, base=base)["n"]})
    for k, r in (("a", "ra"), ("b", "rb")):                 # à note égale, la même place : aucun départage
        N = sorted((x[k] for x in L if x[k] is not None), reverse=True)
        place = {}
        for i, v in enumerate(N):
            place.setdefault(v, i + 1)
        for x in L:
            x[r] = place[x[k]] if x[k] is not None else len(N) + 1
    C = sorted((x for x in L if x["a"] != x["b"] and x["ra"] != x["rb"]), key=lambda x: (-abs(x["ra"] - x["rb"]), -abs((x["a"] or 0) - (x["b"] or 0)), x["id"]))
    haut, bas = [x for x in C if x["rb"] < x["ra"]], [x for x in C if x["rb"] > x["ra"]]      # des montées et des descentes, pas seulement les unes
    choix = haut[:max(4, 8 - len(bas))] + bas[:max(4, 8 - len(haut))]
    return {"n": len(L), "bouge": len(C), "offres": sorted(choix, key=lambda x: x["rb"])}


def appliquer(ctx):
    P, V = ctx.lire("proposee"), _versions(ctx)
    if not P:
        raise RuntimeError("Aucune version à appliquer.")
    V.append({"n": P["n"], "quand": int(time.time() * 1000), "r": P["r"], "e": P["e"], "regles": _refaite(ctx, P)})
    _retenir_refus(ctx, P)
    ctx.ecrire("versions", V)
    ctx.ecrire("active", P["n"])
    ctx.ecrire("base", P["r"])
    ctx.ecrire("proposee", None)


def attendre(ctx):
    P = ctx.lire("proposee")
    if P:
        _retenir_refus(ctx, P)
    ctx.ecrire("base", len(ctx.lire("retours", {}) or {}))
    ctx.ecrire("proposee", None)


def revenir(ctx, n):
    if n not in [v["n"] for v in _versions(ctx)]:
        raise RuntimeError("Cette version n'existe pas.")
    ctx.ecrire("active", n)


# ---------------------------------------------------------------- profil : ce que le Juge laisse exporter (merly/profil.py)
# Reste ici : retours, pourquoi, remises, offres expirées, métiers refusés, mots retirés ou refusés, tri, version proposée, anciens réglages, recherches de Scrapping.
EXIGENCES = ("Permis B", "Permis BE", "Permis C", "Permis CE", "CACES", "Certiphyto", "Habilitation électrique", "CAP", "BEP", "Bac",
             "Bac pro", "BTS", "Licence", "Master")
_CHOIX = {"contrat": tuple(c for c, _ in CONTRATS), "permis": EXIGENCES}
_CHOIX2 = {"contrat": _CHOIX["contrat"], "dip": tuple(x for x in EXIGENCES if x in NIVEAUX), "permis": tuple(x for x in EXIGENCES if x not in NIVEAUX), "langue": tuple(_LG)}
_NOMS_COND = {"contrat": "Contrat", "exp": "Expérience", "dip": "Diplôme", "permis": "Permis", "langue": "Langue de l'annonce", "dates": "Dates et durée",
              "metier": "Rester dans mes métiers", "distance": "Distance", "salaire": "Salaire visé", "horaires": "Ni week-end, ni nuit, ni décalés"}
_NIVEAU_COND = {0: "peu importe", 1: "je préfère", 2: "obligatoire"}
_THEMES = ("Le métier", "La distance", "Le contrat", "Les horaires", "L'entreprise", "Le salaire", "L'expérience", "Ce qui compte")
_JOUR = r"(?:20\d\d-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01]))?"
VERSION_RECUE = "Réglages d'un profil partagé"
PROFIL = {"format": 2, "cles": ("regl", "versions", "active", "avis", "com"),
          "fixes": {*NOM_ASPECT, *ENVIES, *_CHOIX["contrat"], *EXIGENCES, *_LG, *_THEMES, "+", "-", VERSION_RECUE}}
_TRAIT = r"(?:mots?|env|km|ct|hor|amb|sal|exp|fam|poids):[^<>\"&\n]{1,80}"


def _rond(v):
    n = None if v in (None, "") else nombre(v)
    return int(n) if n is not None and n == int(n) else n


def profil_lire(ctx, p):
    R, laisses = _regl(ctx), []
    asp = []
    for a in R["asp"]:
        x = {"k": a["k"], "p": a["p"]}
        if a["k"] == "rap":
            x["metiers"] = [m for m in (p.propre(m, 120) for m in a["metiers"]) if m][:200]
        elif a["k"] == "sal":
            x.update(vise=_rond(a["vise"]), haut=_rond(a["haut"]))
        elif a["k"] == "per":
            x.update(ville=p.propre(a["ville"], 80), km=_rond(a["km"]), kmin=_rond(a["kmin"]), dist=1 if a["dist"] else 0, env=[e for e in dict.fromkeys(a["env"]) if e in ENVIES][:12])
        asp.append(x)
    cond = {}
    for k, c in R["cond"].items():
        x = {"n": c["n"]}
        if k in _CHOIX2:
            x["ch"] = [y for y in dict.fromkeys(c["ch"] or []) if y in _CHOIX2[k]]
        elif k == "exp":
            x.update(min=_rond(c["min"]), max=_rond(c["max"]))
        elif k == "dates":
            x.update({y: c[y] if re.fullmatch(_JOUR, str(c[y] or "")) else "" for y in ("debut", "fin")}, dmin=_rond(c["dmin"]), dmax=_rond(c["dmax"]))
        cond[k] = x
    V = [{"n": v["n"], "quand": int(v.get("quand") or 0), "r": int(v.get("r") or 0), "e": p.propre(v.get("e"), 400),
          "regles": [{k: r[k] for k in ("id", "s", "theme", "t", "d", "pts", "mots") if k in r} for r in _sans_retires(v.get("regles") or [], _retires(ctx))]} for v in ctx.lire("versions") or []]
    if len(V) > 100:
        laisses.append(f"{len(V) - 100} anciennes versions du Juge")
        act = ctx.lire("active", 1)
        V = [v for v in V[:-99] if v["n"] == act][:1] + V[-99:]
    avis = {k: v for k, v in (ctx.lire("avis") or {}).items() if v in (0, 1)}
    com = {k: p.propre(v, 4000) for k, v in (ctx.lire("com") or {}).items()}
    return {"regl": {"v": 2, "asp": asp, "cond": cond, **{k: [e for e in (p.propre(e, 200) for e in R[k]) if e] for k in ("fav", "noir")}},
            "versions": V, "active": ctx.lire("active", 1) if V else 1, "avis": avis, "com": {k: v for k, v in com.items() if v}}, laisses


def _trait_connu(k):
    """Un trait écrit d'avance dans ce fichier (« env:Autonomie »), pas un mot tiré d'un titre d'offre (« mot:… »)."""
    g, _, x = k.partition(":")
    if g == "fam":
        _mots_txt()
    return k in PHRASES or k in ("km:60", "exp:deb") or (g == "env" and x in ENVIES) or (g == "ct" and x in _CHOIX["contrat"]) \
        or (g == "amb" and x in {a[0] for a in AMBIANCE}) or (g == "fam" and x in FAMILLES) or (g == "poids" and x in NOM_ASPECT)


def profil_partager(d, tri):
    R, ret = d["regl"], []

    def dire(n, un, plusieurs):
        if n:
            ret.append(f"{n} {un if n < 2 else plusieurs}")
    for a in R["asp"]:
        if a.get("ville"):
            ret.append("ta ville")
        if "ville" in a:
            a["ville"] = ""
        if "metiers" in a:
            avis = [(m, tri.libre("Métier du Juge", m)) for m in a["metiers"]]
            dire(sum(ok is False for _, ok in avis), "métier du Juge", "métiers du Juge")
            a["metiers"] = [m for m, ok in avis if ok]
    tri.sur(R["cond"]["dates"]["debut"], R["cond"]["dates"]["fin"])     # des dates contrôlées par un motif, sans texte libre
    dire(len(R["noir"]), "entreprise écartée", "entreprises écartées")
    dire(len(R["fav"]), "entreprise favorite", "entreprises favorites")
    R["noir"], R["fav"] = [], []
    # seulement la version en place : les autres sont l'histoire de la personne. Son titre reprend ses règles, il est remplacé
    V = [v for v in d["versions"] if v["n"] == d["active"]]
    dire(len(d["versions"]) - len(V), "autre version du Juge", "autres versions du Juge")
    regles = {r["id"]: r for v in V for r in v["regles"]}
    ok = {MOTS: False} if MOTS in {*regles, *d["avis"], *d["com"]} else {}      # des mots tirés des annonces choisies : ils ne sortent jamais dans un profil partagé
    for k in dict.fromkeys(k for k in [*regles, *d["avis"], *d["com"]] if k != MOTS):      # une règle, l'avis donné dessus et la phrase écrite dessus partent ou restent ensemble
        r, mot = regles.get(k), "" if _trait_connu(k) else k.partition(":")[2]
        if not r and not mot:
            ok[k] = tri.sur(k)
            continue
        montre = f"Ton avis sur « {mot} »" if not r else r["t"] + (f" ({r['d']})" if r["d"] else "") + ("" if mot.lower() in r["t"].lower() else f" [{mot}]")
        ok[k] = tri.libre("Règle du Juge", montre, mot, *([r["t"], r["d"]] if r else []))
        if ok[k]:
            tri.sur(k)
    dire(sum(x is False for x in ok.values()), "règle apprise", "règles apprises")
    for v in V:
        v["regles"] = [r for r in v["regles"] if ok[r["id"]]]
        v["e"] = VERSION_RECUE
    d["versions"], d["avis"] = V, {k: x for k, x in d["avis"].items() if ok[k]}
    com = {k: (x, tri.libre("Ta phrase", x) if ok[k] else ok[k]) for k, x in d["com"].items()}
    dire(sum(o is False or not ok[k] for k, (_, o) in com.items()), "phrase", "phrases")     # aussi celles d'une règle décochée
    d["com"] = {k: x for k, (x, o) in com.items() if o}
    return d, ret


def _controler_ancien(R, p, partage):
    """Les réglages d'un profil exporté par un Juge d'avant les cinq aspects : contrôlés comme avant, puis passés au nouveau format."""
    asp = []
    for a in p.liste(R.get("asp"), len(ANCIENS)):
        k = p.parmi(p.dico(a).get("k"), ANCIENS)
        x = {"k": k, "on": p.entier(a.get("on"), 0, 1), "r": p.entier(a.get("r"), 0, 1)}
        if k == "metier":
            x["metiers"] = [p.texte(m, 120) for m in p.liste(a.get("metiers"), 200)]
            x["env"] = p.uniques([p.parmi(e, ENVIES) for e in p.liste(a.get("env"), 10)])
        if k in ("lieu", "salaire", "exp"):
            x.update(mode=p.parmi(a.get("mode"), ("min", "max", "entre")), val=p.nombre(a.get("val"), 1e7), val2=p.nombre(a.get("val2"), 1e7))
        if k == "lieu":
            x["ville"] = "" if partage else p.texte(a.get("ville"), 80, vide=True)
        if k in _CHOIX:
            x["ch"] = p.uniques([p.parmi(c, _CHOIX[k]) for c in p.liste(a.get("ch"), 30)])
        asp.append(x)
    p.uniques([a["k"] for a in asp])
    N = passer({"asp": asp})
    return N["asp"], N["cond"]


def _controler_regl(R, p, partage):
    asp, cond = [], {}
    for a in p.liste(R.get("asp"), len(ASPECTS)):
        k = p.parmi(p.dico(a).get("k"), tuple(NOM_ASPECT))
        x = {"k": k, "p": p.entier(a.get("p"), 0, 3)}
        if k == "rap":
            x["metiers"] = [p.texte(m, 120) for m in p.liste(a.get("metiers"), 200)]
        elif k == "sal":
            x.update(vise=p.nombre(a.get("vise"), 1e7), haut=p.nombre(a.get("haut"), 1e7))
        elif k == "per":
            x.update(ville="" if partage else p.texte(a.get("ville"), 80, vide=True), km=p.nombre(a.get("km"), 1e7), kmin=p.nombre(a.get("kmin"), 1e7),
                     dist=p.entier(a.get("dist"), 0, 1), env=p.uniques([p.parmi(e, ENVIES) for e in p.liste(a.get("env"), 12)]))
        asp.append(x)
    if [a["k"] for a in asp] != list(NOM_ASPECT):
        p.liste(None, 0)
    C = p.dico(R.get("cond"))
    for k in C:
        p.parmi(k, (*CONDITIONS, *HERITEES))
    for k in (*CONDITIONS, *(h for h in HERITEES if h in C)):
        c = p.dico(C.get(k))
        x = {"n": p.entier(c.get("n"), 0, 2)}
        if k in _CHOIX2:
            x["ch"] = p.uniques([p.parmi(y, _CHOIX2[k]) for y in p.liste(c.get("ch"), 30)])
        elif k == "exp":
            x.update(min=p.nombre(c.get("min"), 100), max=p.nombre(c.get("max"), 100))
        elif k == "dates":
            x.update(debut=p.motif(c.get("debut"), _JOUR), fin=p.motif(c.get("fin"), _JOUR), dmin=p.nombre(c.get("dmin"), 1200), dmax=p.nombre(c.get("dmax"), 1200))
        cond[k] = x
    return asp, cond


def _controler_mots(M, p):
    def nbr(v, bas, haut):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not bas <= v <= haut:
            p.liste(None, 0)
        return v
    L = []
    for x in p.liste(M.get("mots"), LISIBLES):
        if len(p.liste(x, 5)) != 5:
            p.liste(None, 0)
        L.append([p.motif(x[0], r"[a-z0-9+#]{1,60}"), p.motif(x[1], r"[^<>\"&\s]{1,60}"), nbr(x[2], -20, 20), p.entier(x[3], 0, 10 ** 7), p.entier(x[4], 0, 10 ** 7)])
    p.uniques([x[0] for x in L])
    return {"mots": L, "bas": nbr(M.get("bas"), -100, 100), "haut": nbr(M.get("haut"), -100, 100), "conf": nbr(M.get("conf"), 0, 1)}


def profil_controler(d, p, partage):
    R = p.dico(d.get("regl"))
    if "v" in R:
        p.parmi(p.entier(R["v"], 2, 2), (2,))
        asp, cond = _controler_regl(R, p, partage)
    else:
        asp, cond = _controler_ancien(R, p, partage)
    ent = {k: [] if partage else [p.texte(e, 200) for e in p.liste(R.get(k), 2000)] for k in ("fav", "noir")}
    V = []
    for v in p.liste(d.get("versions"), 100):
        regles = [{"id": p.motif(p.dico(r).get("id"), _TRAIT), "s": p.parmi(r.get("s"), ("+", "-")), "theme": p.parmi(r.get("theme"), _THEMES),
                   "t": p.texte(r.get("t"), 300), "d": p.texte(r.get("d"), 400, vide=True), "pts": p.entier(r.get("pts"), -MAX_APPRIS, MAX_APPRIS)}
                  for r in p.liste(p.dico(v).get("regles"), 60)]
        for x, r in zip(regles, v["regles"]):
            if x["id"] == MOTS:
                if partage:
                    p.liste(None, 0)
                x["mots"] = _controler_mots(p.dico(r.get("mots")), p)
        p.uniques([r["id"] for r in regles])
        V.append({"n": p.entier(v.get("n"), 1, 10 ** 6), "quand": p.entier(v.get("quand"), 0, 10 ** 14), "r": p.entier(v.get("r"), 0, 10 ** 7),
                  "e": p.texte(v.get("e"), 400, vide=True), "regles": regles})
    p.uniques([v["n"] for v in V])
    act = p.entier(d.get("active"), 1, 10 ** 6)
    if V:
        p.parmi(act, [v["n"] for v in V])
    avis, com = p.dico(d.get("avis")), p.dico(d.get("com"))
    if len(avis) > 2000 or len(com) > 2000:
        p.liste(None, 0)
    return {"regl": {"v": 2, "asp": asp, "cond": cond, **ent}, "versions": V, "active": act if V else 1,
            "avis": {p.motif(k, _TRAIT): p.entier(v, 0, 1) for k, v in avis.items()},
            "com": {p.motif(k, _TRAIT): p.texte(v, 4000) for k, v in com.items()}}


def profil_fusionner(ctx, d, partage):
    R = {**d["regl"], "asp": [dict(a) for a in d["regl"]["asp"]]}
    if partage:                                                # un profil partagé ne dit rien de la ville ni des entreprises : les tiennes restent
        ici = _regl(ctx)
        _asp(R, "per")["ville"] = _asp(ici, "per")["ville"]
        R["fav"], R["noir"] = ici["fav"], ici["noir"]
    V = d["versions"] or [{"n": 1, "quand": int(time.time() * 1000), "r": 0, "e": "Tes réglages de départ", "regles": []}]
    # la version proposée ici partait des anciens réglages ; les retours d'ici comptent à partir de maintenant
    return {"regl": R, "versions": V, "active": d["active"], "avis": d["avis"], "com": d["com"],
            "proposee": None, "avisC": {}, "base": len(ctx.lire("retours", {}) or {})}


def _entre(b, h, u):
    return f"de {fr(b)} à {fr(h)} {u}" if b is not None and h is not None else f"au moins {fr(b)} {u}" if b is not None else f"{fr(h)} {u} au plus" if h is not None else "à remplir"


def profil_resumer(d):
    R, r = d["regl"], []
    r.append(["Importance", ", ".join(f"{NOM_ASPECT[a['k']]} : {NIVEAU_POIDS[a['p']].lower()}" for a in R["asp"])])
    rap, sal, per = (_asp(R, k) for k in ("rap", "sal", "per"))
    r += [["Métiers", ", ".join(rap["metiers"]) or "aucun"], ["Envies", ", ".join(per["env"]) or "aucune"],
          ["Salaire visé", _entre(sal["vise"], sal["haut"], "€ net par mois")], ["Distance", _entre(per["kmin"], per["km"], "km") + ("" if per["dist"] else " (ne compte pas)")]]
    for k, c in R["cond"].items():
        if k in _CHOIX2:
            quoi = ", ".join(NOM_LANGUE[x] if k == "langue" else x for x in c["ch"]) or "aucun choix"
        elif k == "exp":
            quoi = _entre(c["min"], c["max"], "ans")
        elif k == "dates":
            quoi = " ".join(x for x in (f"début après le {c['debut']}" if c["debut"] else "", f"début avant le {c['fin']}" if c["fin"] else "",
                                        _entre(c["dmin"], c["dmax"], "mois") if c["dmin"] is not None or c["dmax"] is not None else "") if x) or "à remplir"
        else:
            quoi = ""
        r.append([_NOMS_COND[k], (quoi + ", " if quoi else "") + _NIVEAU_COND[c["n"]]])
    if per["ville"]:
        r.append(["Ta ville", per["ville"]])
    act = next((v for v in d["versions"] if v["n"] == d["active"]), None)
    regles = act["regles"] if act else []
    r.append(["Appris de tes avis", f"version {d['active']}, {len(d['versions']) or 1} en tout, {len(regles)} règle{'s' if len(regles) > 1 else ''}"])
    if regles:
        r.append(["Règles apprises", " ; ".join(f"{x['t']} ({x['pts']:+d})" for x in regles)])
    if d["avis"]:
        r.append(["Règles jugées par toi", f"{sum(d['avis'].values())} confirmée(s), {sum(not v for v in d['avis'].values())} refusée(s)"])
    if d["com"]:
        r.append(["Tes phrases", " ".join(f"« {x} »" for x in d["com"].values())])
    for k, nom in (("noir", "Entreprises écartées"), ("fav", "Entreprises favorites")):
        if R[k]:
            r.append([nom, ", ".join(R[k])])
    return r


FONCTIONS = {"etat": etat, "juger": juger, "lire": lire, "mots_appris": mots_appris, "mots_visibles": mots_visibles, "mot_retirer": mot_retirer, "mots_non": mots_non,
             "metier_propose": metier_propose, "metier_non": metier_non, "ville": ville, "pourquoi": pourquoi, "raisons": raisons, "remettre": remettre, "compris": compris, "constate": constate,
             "recherches": recherches, "zone": zone, "calculer": calculer, "apercu": apercu, "appliquer": appliquer, "attendre": attendre, "revenir": revenir}
