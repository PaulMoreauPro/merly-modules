"""Module Juge de Merly : trie et note les offres selon ce qui compte pour l'utilisateur.

Que des règles, aucun accès internet. Trois principes :
- une information absente de l'annonce n'écarte jamais une offre ;
- seuls les critères mis en « Rédhibitoire » (et la liste noire) écartent ;
- ce qui est appris des retours reste borné (MAX_APPRIS points) et n'écarte jamais.

Le module ne modifie pas les offres : il renvoie ses verdicts, l'interface les enregistre.
"""
import math
import os
import re
import time
import unicodedata

NET = 0.78          # brut -> net approché, salarié du privé
MAX_APPRIS = 15     # points que les retours peuvent ajouter ou retirer, au total
BESOIN = {1: 50, 2: 40, 3: 30}   # retours demandés avant la version suivante, puis 20
ASPECTS = ("metier", "lieu", "salaire", "exp", "contrat", "permis", "ent", "horaires", "ambiance")
JAMAIS_REDHIB = {"permis", "ent", "ambiance"}

# ---------------------------------------------------------------- texte


def plat(t):
    """Minuscules sans accents, même longueur que l'original : les positions servent aux citations."""
    s = []
    for c in str(t or ""):
        d = unicodedata.normalize("NFD", c)[0].lower()
        s.append({"’": "'", "‘": "'", "–": "-", "—": "-", "\u00a0": " ", "\u202f": " "}.get(d, d[0]))
    return "".join(s)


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


# ---------------------------------------------------------------- ce que dit l'annonce
NOMBRES = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8, "dix": 10,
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
            neg.append((k, nom, citer(texte, m.start(), m.end())))
            break
    s = RE_SEMAINE.search(p)
    return neg, (citer(texte, s.start(), s.end()) if s and not neg else None)


ENVIES = {
    "Manuel, concret": r"\bmanuel|\bconcret|\bde vos mains|\bsur le terrain", "Technique": r"\btechnique|\btechnicit",
    "Créativité": r"\bcreati[fv]|\bcreativit|\bimagin", "Résoudre des problèmes": r"\bresoudre|\bresolution (?:de|des) probleme|\bdiagnosti",
    "Automatisation": r"\bautomatis|\brobotis|\bautomate", "Nouveauté": r"\binnov|\bnouveaux? (?:projet|produit|defi)|\bnouveaute",
    "Variété des tâches": r"\bvariees?\b|\bvariete|\bdiversifie|\bmissions diverses", "Travail de précision": r"\bprecision\b|\bminuti|\bsoigneu",
    "Chiffres, analyse": r"\banalys|\bstatisti|\bchiffre|\bdonnees\b", "Informatique, outils": r"\binformatique|\blogiciel|\bexcel\b",
    "Autonomie": r"\bautonom", "Responsabilités": r"\bresponsabilit", "Prise d'initiative": r"\binitiative|\bforce de proposition",
    "Horaires réguliers": r"\bdu lundi au vendredi|\bhoraires (?:reguliers|fixes|de bureau|de journee)", "Rythme calme": r"\brythme (?:calme|tranquille)|\bserein",
    "Rythme soutenu": r"\brythme soutenu|\bdynamique|\bintense|\bchallenge", "Télétravail": r"\bteletravail|\bremote|\bhybride",
    "Bouger, se déplacer": r"\bdeplacements?\b|\bitineran|\bmobil", "Organisation, rigueur": r"\brigueur|\brigoureu|\borganise",
    "Polyvalence": r"\bpolyvalen", "Travail d'équipe": r"\b(?:travail|esprit) (?:d'|en |de )?equipe|\ben equipe",
    "Contact client": r"\brelation(?:nel)? client|\bcontact (?:client|humain)|\baccueil", "Petite équipe": r"\bpetite equipe|\bequipe de [2-9]\b|\btaille humaine",
    "Grande entreprise": r"\bleader\b|\bgrand groupe|\binternationa|\bmultinationale", "Transmettre, former": r"\btransmettre|\btransmission|\bformer (?:les|des|vos)",
    "Encadrer une équipe": r"\bencadre|\bmanage|\bchef d'equipe", "Travailler seul": r"\bseule?\b(?! interlocut)|\bindependan",
    "Ambiance familiale": r"\bfamilia|\bconvivial", "Travail dehors": r"\bexterieur|\bplein air|\bdehors",
    "Nature, vigne": r"\bnature\b|\bvign|\bvitico|\bforet|\bpaysag|\bjardin", "Atelier": r"\batelier", "Bureau": r"\bbureau",
    "Saisonnier": r"\bsaisonni|\bvendange|\bsaison\b", "Près de chez moi": None, "International": r"\binternational|\betranger|\bexport",
    "Apprendre": r"\bapprendre|\bapprentissage\b|\bcurieu|\bcuriosite", "Se former": r"\bformations? (?:interne|assuree|continue|possible)|\bse former|\bforme\(?e?\)? (?:en|a|sur)",
    "Évoluer vite": r"\bevolution|\bevoluer", "Stabilité": r"\bcdi\b|\bstab(?:le|ilite)|\bperenne", "Monter en compétences": r"\bmontee? en competence|\bdevelopper (?:vos|tes) competence",
    "Utile aux autres": r"\butile|\bsolidar|\bsocia(?:l|ux)\b|\baider\b", "Écologie, bio": r"\bbio\b|\bbiologique|\becolog|\benvironnement(?:al|aux)|\bdurable|\bhve\b|\bbiodynami",
    "Produit local": r"\blocal|\bterroir|\bcircuit court|\bproducteur", "Savoir-faire, artisanat": r"\bsavoir-faire|\bartisan", "Qualité avant tout": r"\bqualit|\bexigen(?:ce|t)|\bexcellence"}
AMBIANCE = [("familial", "entreprise familiale", r"\bfamilia"), ("petite", "petite équipe", r"\bpetite equipe|\btaille humaine|\bequipe de [2-9]\b"),
            ("bio", "bio ou environnement", r"\b(?:agriculture|viticulture|culture|en) bio|\bbiologique|\bbiodynami|\bhve\b|\benvironnemental"),
            ("convivial", "ambiance conviviale", r"\bconvivia|\bbonne ambiance|\bbienveillan|\bbonne humeur"),
            ("valeurs", "engagement social", r"\bsolidaire|\bsociete a mission|\beconomie sociale|\bhandi-?accueil")]

DOUBLONS = {"Ambiance familiale": ("amb:familial", "amb:convivial"), "Petite équipe": ("amb:petite",), "Écologie, bio": ("amb:bio",),
            "Utile aux autres": ("amb:valeurs",), "Saisonnier": ("ct:Saisonnier",), "Stabilité": ("ct:CDI",)}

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
         "env": {n for n, rx in ENVIES.items() if rx and re.search(rx, p)}, "amb": [(a, n) for a, n, rx in AMBIANCE if re.search(rx, p)]}
    f["neg"], f["semaine"] = lire_horaires(t, p)
    _FAITS[o.get("id")] = f
    return f


# ---------------------------------------------------------------- réglages de départ (neutres : rien n'écarte)
def depart():
    A = lambda k, on, **x: dict({"k": k, "on": on, "r": 0}, **x)  # noqa: E731
    return {"asp": [A("metier", 1, metiers=[], env=[]), A("lieu", 0, mode="max", val=None, val2=None, ville=""),
                    A("salaire", 1, mode="min", val=None, val2=None), A("exp", 1, mode="max", val=None, val2=None),
                    A("contrat", 1, ch=[]), A("permis", 1, ch=[]), A("ent", 1), A("horaires", 0), A("ambiance", 0)],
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


def fr(n):
    return f"{int(round(n)):,}".replace(",", " ")


def ans(n):
    if n < 1:
        return f"{int(round(n * 12))} mois"
    return f"{n:g} an" + ("s" if n >= 2 else "")


def meme_ent(a, b):
    x, y = (re.sub(r"\b(sas|sarl|sa|eurl|scea|earl|gfa|sasu|snc|groupe)\b", " ", re.sub(r"[^a-z0-9]+", " ", plat(v))).split() for v in (a, b))
    return bool(x) and x == y


# ---------------------------------------------------------------- un aspect = (note 0-100 ou None, pourquoi, écart ou None)
def n_metier(a, o, f, ctx):
    met = [m for m in a.get("metiers") or [] if mots(m)]
    env = a.get("env") or []
    base, pourquoi, ecart = None, "", None
    if met:
        titre, corps = set(f["titre"]), f["corps"]
        meilleur = (-1, "", 0)
        for m in met:
            q = mots(m)
            poids = {x: (.35 if x in GENERIQUES else 1) for x in q}
            tot = sum(poids.values())
            dt = sum(w for x, w in poids.items() if x in titre) / tot
            dc = sum(w for x, w in poids.items() if x in corps or x in titre) / tot
            s = 100 if dt == 1 else max(30 + 60 * dt if dt >= .5 else 20 + 30 * dt if dt else 0, 58 * dc if dc >= .7 else 25 * dc)
            if s > meilleur[0]:
                meilleur = (s, m, dt)
        base = max(5, meilleur[0])
        if meilleur[2] == 1:
            pourquoi = f"« {meilleur[1]} » est dans tes métiers."
        elif base >= 55:
            pourquoi = f"Proche de « {meilleur[1]} »."
        elif base >= 25:
            pourquoi = f"Un peu de « {meilleur[1]} » dans l'annonce."
        else:
            pourquoi = "Loin de tes métiers."
            if f["texte"] or base <= 5:
                ecart = ("Hors de ton métier", "métier : " + ", ".join(met[:3]), str(o.get("t") or ""))
    if env and f["texte"]:
        vus = [e for e in env if e in f["env"] or (e == "Près de chez moi" and ctx.get("km") is not None and ctx["km"] <= 15)]
        s = min(100, 40 + 60 * len(vus) / min(3, len(env)))
        pourquoi += (" " if pourquoi else "") + ("Elle parle de : " + ", ".join(v.lower() for v in vus[:3]) + "." if vus else "Aucune de tes envies n'est citée.")
        base = s if base is None else base * .75 + s * .25
    return base, pourquoi or "Dis au Juge quels métiers tu cherches.", ecart


def n_lieu(a, o, f, ctx):
    if not ctx.get("chez"):
        return None, "Dis au Juge d'où tu pars.", None
    if ctx.get("km") is None:
        return None, "Lieu trop vague ou à l'étranger : distance inconnue.", None
    d = ctx["km"]
    b, h = bornes(a)
    t = f"{fr(d)} km à vol d'oiseau." if d >= 1 else "Dans ta commune."
    if h is not None:
        s = 100 - 40 * d / max(1, h) if d <= h else max(3, 50 - 60 * (d - h) / max(10, h))
        if d > h:
            t += f" Plus que tes {fr(h)} km."
    elif b is not None and d < b:
        s = 30
    else:
        s = max(5, 100 - d)
    hors = (h is not None and d > h) or (b is not None and d < b)
    return s, t, ("Trop loin de chez toi" if h is not None and d > h else "Trop près de chez toi", "distance : " + det(a), f"{f['ou'][0]} ({f['ou'][1]}), {fr(d)} km") if hors else None


def n_salaire(a, o, f, ctx):
    v = nombre(o.get("salV"))
    if not v:
        return None, "Salaire non indiqué.", None
    if str(o.get("dev") or "EUR").upper() not in ("EUR", "€"):
        return None, "Salaire dans une autre monnaie : pas comparé.", None
    deja = re.search(r"\bnet", plat(o.get("sal")))
    net = v if deja else v * NET
    dit = f"{fr(net)} € net par mois" + ("" if deja else f", estimés sur {fr(v)} € brut")
    b, h = bornes(a)
    ctx["net"] = net
    if b is None and h is None:
        return None, dit[0].upper() + dit[1:] + ". Dis au Juge ta fourchette.", None
    bas = b if b is not None else 0
    if net < bas * .98:
        s = max(5, 55 - 200 * (bas - net) / bas)
        return s, f"{dit} : sous ta fourchette.", ("Salaire sous ta fourchette", "salaire : " + det(a), str(o.get("sal") or ""))
    if h is not None and b is not None and h > b:
        s = min(100, 70 + 30 * (net - b) / (h - b))
    else:
        s = min(100, 75 + 100 * (net - bas) / bas) if bas else 80
    return s, f"{dit} : " + ("au-dessus de ta fourchette." if h is not None and net > h else "ça te va."), None


def n_exp(a, o, f, ctx):
    e = f["exp"]
    if not e:
        return None, "L'annonce ne dit pas combien d'expérience il faut.", None
    n, ferme, cit = e
    b, h = bornes(a)
    dit = ("Débutant accepté" if "ebutant" in cit else "Peu ou pas d'expérience demandée") if n == 0 else f"{ans(n)} d'expérience " + ("demandés" if ferme else "souhaités")
    if b is None and h is None:
        return None, dit + ". Dis au Juge combien tu en as.", None
    if h is not None and n > h:
        s = max(5, 60 - 20 * (n - h)) + (0 if ferme else 20)
        return s, dit + " : plus que ta limite.", ("Trop d'expérience demandée", "expérience : " + det(a), cit) if ferme else None
    if b is not None and n < b:
        return 55, dit + " : moins que ce que tu vises.", ("Pas assez d'expérience demandée", "expérience : " + det(a), cit)
    return 95, dit + ".", None


def n_contrat(a, o, f, ctx):
    r = f["contrat"]
    if not r:
        return None, "Contrat non précisé.", None
    noms = [x[0] for x in r]
    ch = a.get("ch") or []
    if not ch:
        return None, " ou ".join(noms) + ". Dis au Juge ce que tu acceptes.", None
    bons = [x for x in noms if x in ch]
    if bons:
        return 100 if len(bons) == len(noms) else 80, " ou ".join(bons) + " : accepté.", None
    cit = citer(f["texte"], r[0][1], r[0][2]) if r[0][1] is not None else str(o.get("c") or o.get("t") or "")
    return 10, " ou ".join(noms) + " : pas dans ta liste.", ("Contrat que tu n'acceptes pas", "contrat : " + det(a), cit)


def exigences(a, f):
    """[(ok | at | ko, texte)] pour « Ce que demande l'annonce »."""
    ai = (a or {}).get("ch") or []
    niv = max([NIVEAUX.get(x, 0) for x in ai] or [0])
    r = []
    for nom, ferme, _ in f["exiges"]:
        ok = nom in ai or (nom == "Permis C" and "Permis CE" in ai) or (nom in NIVEAUX and niv >= NIVEAUX[nom])
        r.append(["ok" if ok else "ko" if ferme and ai else "at", nom + ("" if ferme else " (un plus)")])
    return r


def n_permis(a, o, f, ctx):
    r = exigences(a, f)
    if not r:
        return None, "Rien d'exigé dans l'annonce.", None
    if not a.get("ch"):
        return None, "Demandé : " + ", ".join(x[1] for x in r) + ". Dis au Juge ce que tu as.", None
    ko = [x[1] for x in r if x[0] == "ko"]
    if ko:
        return max(10, 45 - 15 * len(ko)), "Il te manque : " + ", ".join(ko) + ".", None
    at = [x[1] for x in r if x[0] == "at"]
    return (75, "À vérifier : " + ", ".join(at) + ".", None) if at else (100, "Tu as tout ce qui est demandé.", None)


def n_ent(a, o, f, ctx):
    return (100, "Dans tes favorites.", None) if ctx["fav"] else (None, "Ni favorite, ni en liste noire.", None)


def n_horaires(a, o, f, ctx):
    if f["neg"]:
        noms = [x[1] for x in f["neg"]]
        return max(8, 40 - 15 * (len(noms) - 1)), "Travail " + ", ".join(noms) + ".", ("Horaires qui ne te vont pas", "horaires : ni week-end, ni nuit, ni décalés", f["neg"][0][2])
    return (95, "Horaires de semaine.", None) if f["semaine"] else (None, "Horaires non précisés.", None)


def n_ambiance(a, o, f, ctx):
    v = [n for _, n in f["amb"]]
    return (min(100, 65 + 12 * len(v)), "L'annonce parle de : " + ", ".join(v) + ".", None) if v else (None, "L'annonce n'en parle pas.", None)


REGLES = {"metier": n_metier, "lieu": n_lieu, "salaire": n_salaire, "exp": n_exp, "contrat": n_contrat, "permis": n_permis,
          "ent": n_ent, "horaires": n_horaires, "ambiance": n_ambiance}
UNITE = {"lieu": "km", "salaire": "€ net par mois", "exp": "ans"}


def det(a):
    if a["k"] in UNITE:
        b, h = bornes(a)
        u = UNITE[a["k"]]
        if b is not None and h is not None:
            return f"de {fr(b)} à {fr(h)} {u}"
        return f"au moins {fr(b)} {u}" if b is not None else f"{fr(h)} {u} au plus" if h is not None else "à remplir"
    return ", ".join(a.get("ch") or [])


def age(o, mtn):
    a = o.get("age")
    if not isinstance(a, (int, float)):
        return None
    aj = o.get("ajoutee")
    return a + (max(0, int((mtn - aj / 1000) / 86400)) if isinstance(aj, (int, float)) else 0)


def juger_un(o, R, regles=(), remis=False, chez=None, mtn=None):
    """Le verdict d'une offre : {n, a, rq, ec}. ec = [raison, règle, citation] si elle est écartée."""
    f = faits(o)
    ctx = {"chez": chez, "km": km(chez[2:4], f["ou"][2:4]) if chez and f["ou"] else None,
           "fav": any(meme_ent(o.get("e"), x) for x in R.get("fav") or [])}
    A, ec, s, w, plafond = {}, None, 0.0, 0.0, 99
    ordre = [a for a in R["asp"] if a.get("k") in REGLES]
    rang = connus = 0
    for a in ordre:
        v, why, e = REGLES[a["k"]](a, o, f, ctx)
        if v is not None:
            v = int(round(max(1, min(100, v))))
        if not a.get("on"):
            A[a["k"]] = [None, "Tu as mis cet aspect de côté."]
            continue
        A[a["k"]] = [v, why]
        rang += 1
        if a["k"] == "ent":
            continue                     # favorite : bonus à part, pas une moyenne
        if a["k"] == "metier" and v is not None and v < 25 and rang <= 3:
            plafond = 45                 # tout le reste peut aller, ce n'est pas le métier cherché
        p = 1 / (rang ** .6)
        connus += v is not None
        s += (v if v is not None else 55) * (p if v is not None else p * .35)
        w += p if v is not None else p * .35
        if e and a.get("r") and a["k"] not in JAMAIS_REDHIB and not ec:
            ec = list(e)
    g = age(o, mtn or time.time())
    A["frais"] = [None, "Date de publication inconnue."] if g is None else \
        [int(max(10, 100 - 3 * g)), "Publiée aujourd'hui." if g < 1 else f"Publiée il y a {int(g)} jour{'s' if g >= 2 else ''}."]
    if g is not None:
        s += A["frais"][0] * .2
        w += .2
    n = None
    if connus:
        t = traits(o, f, R, ctx)
        appris = max(-MAX_APPRIS, min(MAX_APPRIS, sum(r["pts"] for r in regles if r["id"] in t)))
        n = int(round(max(1, min(plafond, s / w + appris + (8 if ctx["fav"] and any(a["k"] == "ent" and a.get("on") for a in ordre) else 0)))))
    noir = next((x for x in R.get("noir") or [] if meme_ent(o.get("e"), x)), None)
    if noir:
        ec = ["Entreprise en liste noire", "liste noire", ""]
    elif remis:
        ec = None
    return {"n": n, "a": A, "rq": exigences(next((a for a in ordre if a["k"] == "permis"), None), f), "ec": ec}


# ---------------------------------------------------------------- apprendre des retours
def traits(o, f, R, ctx):
    """Ce qui caractérise une offre : {clé: (thème, phrase)}. C'est là-dessus que les oui et les non se comparent."""
    t = {}
    ailleurs = set(mots(o.get("e"))) | set(mots(o.get("v")))
    for m in set(f["titre"]) - ailleurs - GENERIQUES:
        t["mot:" + m] = ("Le métier", m)
    for e in f["env"]:
        t["env:" + e] = ("Le métier", e)
    if ctx.get("km") is not None:
        for d in (30, 60):
            if ctx["km"] > d:
                t[f"km:{d}"] = ("La distance", f"Plus de {d} km de chez toi")
    for c, *_ in f["contrat"]:
        t["ct:" + c] = ("Le contrat", c)
    for k, nom, _ in f["neg"]:
        t["hor:" + k] = ("Les horaires", "Le travail " + nom)
    for k, nom in f["amb"]:
        t["amb:" + k] = ("L'entreprise", nom[0].upper() + nom[1:])
    for env, autres in DOUBLONS.items():     # le même mot ne donne pas deux bonus
        if any(x in t for x in autres):
            t.pop("env:" + env, None)
    a = {x["k"]: x for x in R["asp"]}
    v, b = nombre(o.get("salV")), bornes(a["salaire"])[0] if "salaire" in a else None
    if v and b and str(o.get("dev") or "EUR").upper() in ("EUR", "€") and v * NET < b * .98:
        t["sal:bas"] = ("Le salaire", "Un salaire sous ta fourchette")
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
           (r"\bweek-?\s?end|\bsamedi|\bdimanche", "-", "Travail le week-end", "hor:we"), (r"\bnuit\b", "-", "Travail de nuit", "hor:nuit"),
           (r"\bhoraires?\b", "-", "Horaires", "hor:dec"), (r"\bfamilial", "+", "Maison familiale", "amb:familial"),
           (r"\bambiance|\bequipe\b|\bsympa", "+", "L'équipe", None), (r"\bbio\b|\becolog", "+", "Bio, environnement", "amb:bio"),
           (r"\bautonom", "+", "Autonomie", "env:Autonomie"), (r"\bdehors\b|\bexterieur|\bplein air", "+", "Travail dehors", "env:Travail dehors"),
           (r"\bbureau\b|\badministratif", "-", "Trop de bureau", "env:Bureau"), (r"\bj'?\s?adore|\bgenial|\bj'?\s?aime\b(?! pas)|\bpassion", "+", "Ça te plaît", None)]
PHRASES = {"km:30": ("La distance", "Plus de 30 km de chez toi"), "sal:bas": ("Le salaire", "Un salaire sous ta fourchette"),
           "exp:3": ("L'expérience", "3 ans d'expérience ou plus demandés"), "hor:we": ("Les horaires", "Le travail le week-end"),
           "hor:nuit": ("Les horaires", "Le travail la nuit"), "hor:dec": ("Les horaires", "Le travail en horaires décalés"),
           "amb:familial": ("L'entreprise", "Entreprise familiale"), "amb:bio": ("L'entreprise", "Bio ou environnement"),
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


def apprendre(offres, R, retours, chez, refus=(), confirmes=()):
    """Compare les oui et les non. Il faut des deux, au moins 4 offres par trait, et un écart net : sinon, rien."""
    par = {o.get("id"): o for o in offres}
    L = [(par[i], r) for i, r in retours.items() if i in par]
    oui = sum(1 for _, r in L if r["oui"])
    if oui < 3 or len(L) - oui < 3:
        return []
    p0 = oui / len(L)
    C, dit = {}, {}
    for o, r in L:
        f = faits(o)
        ctx = {"km": km(chez[2:4], f["ou"][2:4]) if chez and f["ou"] else None}
        t = traits(o, f, R, ctx)
        for s, _, k in lire_raisons(r.get("t") or "", r["oui"]):
            if k:
                t.setdefault(k, PHRASES[k])
                dit[k] = dit.get(k, 0) + 1
        for k, (th, ph) in t.items():
            c = C.setdefault(k, [0, 0, th, ph])
            c[0 if r["oui"] else 1] += 1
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
            exemple = next((m for o, _ in L for m in re.findall(r"[^\W\d_]+", str(o.get("t") or "")) if racine(plat(m)) == ph), ph).lower()
            ph = f"Les offres avec « {exemple} » dans le titre"
        elif k.startswith("env:"):
            ph = f"Les annonces qui parlent de « {ph.lower()} »"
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
    return r[:12]


# ---------------------------------------------------------------- ce que l'interface appelle
def _regl(ctx):
    R = ctx.lire("regl")
    D = depart()
    if not isinstance(R, dict) or not isinstance(R.get("asp"), list):
        return D
    vus = {a.get("k") for a in R["asp"] if isinstance(a, dict)}
    R["asp"] = [a for a in R["asp"] if isinstance(a, dict) and a.get("k") in ASPECTS] + [a for a in D["asp"] if a["k"] not in vus]
    for k in ("fav", "noir"):
        R[k] = [str(x) for x in R.get(k) or []]
    return R


def _chez(R):
    return situer(next((a.get("ville") for a in R["asp"] if a["k"] == "lieu"), ""))


def _versions(ctx):
    V = ctx.lire("versions") or []
    if not V:
        V = [{"n": 1, "quand": int(time.time() * 1000), "r": 0, "e": "Tes réglages de départ", "regles": []}]
        ctx.ecrire("versions", V)
        ctx.ecrire("active", 1)
    return V


def _regles(ctx, n):
    return next((v["regles"] for v in _versions(ctx) if v["n"] == n), [])


def _vraies(ctx):
    return [o for o in ctx.offres() if not o.get("exemple")]


def etat(ctx):
    """Tout ce qu'il faut pour afficher la page. Range aussi les choix déjà faits sur les offres."""
    V, act = _versions(ctx), ctx.lire("active", 1)
    ret, chg = ctx.lire("retours", {}) or {}, False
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
    base = ctx.lire("base", 0) or 0
    prop = ctx.lire("proposee")
    return {"regl": _regl(ctx), "versions": [{k: v[k] for k in ("n", "quand", "r", "e")} for v in V], "active": act,
            "retours": max(0, len(ret) - base), "total": len(ret), "besoin": BESOIN.get(len(V), 20), "proposee": prop,
            "tri": ctx.lire("tri"), "remis": ctx.lire("remis", {}) or {}, "pq": ctx.lire("pq", {}) or {},
            "avis": ctx.lire("avis", {}) or {}, "avisC": ctx.lire("avisC", {}) or {}, "com": ctx.lire("com", {}) or {}}


def juger(ctx, ids=None):
    """{id: verdict}. ids vide = toutes les offres."""
    R = _regl(ctx)
    chez, regles, remis = _chez(R), _regles(ctx, ctx.lire("active", 1)), ctx.lire("remis", {}) or {}
    voulu = set(ids) if ids else None
    return {o["id"]: juger_un(o, R, regles, o["id"] in remis, chez) for o in _vraies(ctx) if voulu is None or o["id"] in voulu}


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
    return {k for k, v in a.items() if v == 0}, {k for k, v in a.items() if v == 1}


def compris(ctx):
    """Ce que les retours montrent aujourd'hui, avec les points déjà refusés pour pouvoir revenir dessus."""
    R = _regl(ctx)
    return apprendre(_vraies(ctx), R, ctx.lire("retours", {}) or {}, _chez(R))


def calculer(ctx):
    """Prépare la version suivante. Rien n'est appliqué ici."""
    R, V = _regl(ctx), _versions(ctx)
    etat(ctx)
    ret, act = ctx.lire("retours", {}) or {}, ctx.lire("active", 1)
    refus, conf = _avis(ctx)
    neuf = apprendre(_vraies(ctx), R, ret, _chez(R), refus, conf)
    avant = {r["id"]: r for r in _regles(ctx, act)}
    apres = {r["id"]: r for r in neuf}
    ch = []
    for k, r in apres.items():
        d = r["pts"] - (avant[k]["pts"] if k in avant else 0)
        if d:
            verbe = ("gagnent" if d > 0 else "perdent") if r["t"].startswith("Les ") else ("fait gagner" if d > 0 else "fait perdre")
            ch.append({"id": k, "s": "+" if d > 0 else "-", "t": f"{r['t']} {verbe} {abs(d)} point{'s' if abs(d) > 1 else ''}", "d": r["d"], "pts": d})
    for k, r in avant.items():
        if k not in apres:
            ch.append({"id": k, "s": "=", "t": r["t"] + " : ne compte plus", "d": "Tes derniers retours ne le confirment pas.", "pts": -r["pts"]})
    if not ch:
        ctx.ecrire("base", len(ret))
        ctx.ecrire("proposee", None)
        return {"rien": True}
    ch.sort(key=lambda x: -abs(x["pts"]))
    e = ", ".join(x["t"][0].lower() + x["t"][1:] for x in ch[:2])
    P = {"n": max(v["n"] for v in V) + 1, "r": len(ret), "e": e[0].upper() + e[1:], "regles": neuf, "change": ch}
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
        if v == 0 and k not in avant:
            a[k] = 0
    ctx.ecrire("avis", a)
    ctx.ecrire("avisC", {})


def apercu(ctx, n):
    """10 dernières offres déjà traitées : note avec la version en place et avec la version n."""
    R = _regl(ctx)
    chez, ret, P = _chez(R), ctx.lire("retours", {}) or {}, ctx.lire("proposee")
    A = _regles(ctx, ctx.lire("active", 1))
    B = _refaite(ctx, P) if P and P["n"] == n else _regles(ctx, n)
    par = {o["id"]: o for o in _vraies(ctx)}
    # moitié oui, moitié non quand c'est possible : sinon la comparaison ne dirait rien
    tri = sorted((i for i in ret if i in par), key=lambda i: -ret[i]["quand"])
    o5, n5 = [i for i in tri if ret[i]["oui"]], [i for i in tri if not ret[i]["oui"]]
    choisis = (o5[:max(5, 10 - len(n5))] + n5[:max(5, 10 - len(o5))])[:10]
    L = []
    for i in choisis:
        a, b, oui = juger_un(par[i], R, A, True, chez)["n"], juger_un(par[i], R, B, True, chez)["n"], ret[i]["oui"]
        if a is not None and b is not None:
            L.append({"id": i, "a": a, "b": b, "oui": oui, "sa": (a >= 60) == oui, "sb": (b >= 60) == oui})
    return L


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
# Reste ici : retours, pourquoi, remises, tri, version proposée. Ils parlent des offres de cette base.
EXIGENCES = ("Permis B", "Permis BE", "Permis C", "Permis CE", "CACES", "Certiphyto", "Habilitation électrique", "CAP", "BEP", "Bac",
             "Bac pro", "BTS", "Licence", "Master")
_CHOIX = {"contrat": tuple(c for c, _ in CONTRATS), "permis": EXIGENCES}
_NOMS = {"metier": "Métiers", "lieu": "Distance", "salaire": "Salaire", "exp": "Expérience", "contrat": "Contrats", "permis": "Diplômes, permis",
         "ent": "Entreprise", "horaires": "Horaires", "ambiance": "Ambiance"}
_THEMES = ("Le métier", "La distance", "Le contrat", "Les horaires", "L'entreprise", "Le salaire", "L'expérience")
VERSION_RECUE = "Réglages d'un profil partagé"
PROFIL = {"format": 1, "cles": ("regl", "versions", "active", "avis", "com"),
          "fixes": {*ASPECTS, *ENVIES, *_CHOIX["contrat"], *EXIGENCES, *_THEMES, "min", "max", "entre", "+", "-", "val2", VERSION_RECUE}}
_TRAIT = r"(?:mot|env|km|ct|hor|amb|sal|exp):[^<>\"&\n]{1,80}"


def profil_lire(ctx, p):
    R, laisses = _regl(ctx), []
    asp = []
    for a in R["asp"]:
        x = {"k": a["k"], "on": 1 if a.get("on") else 0, "r": 1 if a.get("r") else 0}
        if a["k"] == "metier":
            x["metiers"] = [m for m in (p.propre(m, 120) for m in a.get("metiers") or []) if m]
            x["env"] = [e for e in dict.fromkeys(a.get("env") or []) if e in ENVIES]
        if a["k"] in UNITE:
            x["mode"] = a.get("mode") if a.get("mode") in ("min", "max", "entre") else "max"
            for k in ("val", "val2"):
                n = None if a.get(k) in (None, "") else nombre(a[k])
                x[k] = int(n) if n is not None and n == int(n) else n
        if a["k"] == "lieu":
            x["ville"] = p.propre(a.get("ville"), 80)
        if a["k"] in _CHOIX:
            x["ch"] = [c for c in dict.fromkeys(a.get("ch") or []) if c in _CHOIX[a["k"]]]
        asp.append(x)
    V = [{"n": v["n"], "quand": int(v.get("quand") or 0), "r": int(v.get("r") or 0), "e": p.propre(v.get("e"), 400),
          "regles": [{k: r[k] for k in ("id", "s", "theme", "t", "d", "pts")} for r in v.get("regles") or []]} for v in ctx.lire("versions") or []]
    if len(V) > 100:
        laisses.append(f"{len(V) - 100} anciennes versions du Juge")
        act = ctx.lire("active", 1)
        V = [v for v in V[:-99] if v["n"] == act][:1] + V[-99:]
    avis = {k: v for k, v in (ctx.lire("avis") or {}).items() if v in (0, 1)}
    com = {k: p.propre(v, 4000) for k, v in (ctx.lire("com") or {}).items()}
    return {"regl": {"asp": asp, **{k: [e for e in (p.propre(e, 200) for e in R[k]) if e] for k in ("fav", "noir")}},
            "versions": V, "active": ctx.lire("active", 1) if V else 1, "avis": avis, "com": {k: v for k, v in com.items() if v}}, laisses


def _trait_connu(k):
    """Un trait écrit d'avance dans ce fichier (« env:Autonomie »), pas un mot tiré d'un titre d'offre (« mot:… »)."""
    g, _, x = k.partition(":")
    return k in PHRASES or k in ("km:60", "exp:deb") or (g == "env" and x in ENVIES) or (g == "ct" and x in _CHOIX["contrat"]) \
        or (g == "amb" and x in {a[0] for a in AMBIANCE})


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
    dire(len(R["noir"]), "entreprise écartée", "entreprises écartées")
    dire(len(R["fav"]), "entreprise favorite", "entreprises favorites")
    R["noir"], R["fav"] = [], []
    # seulement la version en place : les autres sont l'histoire de la personne. Son titre reprend ses règles, il est remplacé
    V = [v for v in d["versions"] if v["n"] == d["active"]]
    dire(len(d["versions"]) - len(V), "autre version du Juge", "autres versions du Juge")
    regles = {r["id"]: r for v in V for r in v["regles"]}
    ok = {}
    for k in dict.fromkeys([*regles, *d["avis"], *d["com"]]):      # une règle, l'avis donné dessus et la phrase écrite dessus partent ou restent ensemble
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


def profil_controler(d, p, partage):
    R, asp = p.dico(d.get("regl")), []
    for a in p.liste(R.get("asp"), len(ASPECTS)):
        k = p.parmi(p.dico(a).get("k"), ASPECTS)
        x = {"k": k, "on": p.entier(a.get("on"), 0, 1), "r": p.entier(a.get("r"), 0, 1)}
        if k == "metier":
            x["metiers"] = [p.texte(m, 120) for m in p.liste(a.get("metiers"), 200)]
            x["env"] = p.uniques([p.parmi(e, ENVIES) for e in p.liste(a.get("env"), 10)])
        if k in UNITE:
            x.update(mode=p.parmi(a.get("mode"), ("min", "max", "entre")), val=p.nombre(a.get("val"), 1e7), val2=p.nombre(a.get("val2"), 1e7))
        if k == "lieu":
            x["ville"] = "" if partage else p.texte(a.get("ville"), 80, vide=True)
        if k in _CHOIX:
            x["ch"] = p.uniques([p.parmi(c, _CHOIX[k]) for c in p.liste(a.get("ch"), 30)])
        asp.append(x)
    p.uniques([a["k"] for a in asp])
    ent = {k: [] if partage else [p.texte(e, 200) for e in p.liste(R.get(k), 2000)] for k in ("fav", "noir")}
    V = []
    for v in p.liste(d.get("versions"), 100):
        regles = [{"id": p.motif(p.dico(r).get("id"), _TRAIT), "s": p.parmi(r.get("s"), ("+", "-")), "theme": p.parmi(r.get("theme"), _THEMES),
                   "t": p.texte(r.get("t"), 300), "d": p.texte(r.get("d"), 400, vide=True), "pts": p.entier(r.get("pts"), -MAX_APPRIS, MAX_APPRIS)}
                  for r in p.liste(p.dico(v).get("regles"), 60)]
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
    return {"regl": {"asp": asp, **ent}, "versions": V, "active": act if V else 1,
            "avis": {p.motif(k, _TRAIT): p.entier(v, 0, 1) for k, v in avis.items()},
            "com": {p.motif(k, _TRAIT): p.texte(v, 4000) for k, v in com.items()}}


def profil_fusionner(ctx, d, partage):
    R = {**d["regl"], "asp": [dict(a) for a in d["regl"]["asp"]]}
    if partage:                                                # un profil partagé ne dit rien de la ville ni des entreprises : les tiennes restent
        ici = _regl(ctx)
        ville = next((a.get("ville") or "" for a in ici["asp"] if a["k"] == "lieu"), "")
        for a in R["asp"]:
            if a["k"] == "lieu":
                a["ville"] = ville
        R["fav"], R["noir"] = ici["fav"], ici["noir"]
    V = d["versions"] or [{"n": 1, "quand": int(time.time() * 1000), "r": 0, "e": "Tes réglages de départ", "regles": []}]
    # la version proposée ici partait des anciens réglages ; les retours d'ici comptent à partir de maintenant
    return {"regl": R, "versions": V, "active": d["active"], "avis": d["avis"], "com": d["com"],
            "proposee": None, "avisC": {}, "base": len(ctx.lire("retours", {}) or {})}


def profil_resumer(d):
    R, r = d["regl"], []
    on = [a for a in R["asp"] if a["on"]]
    r.append(["Ce qui compte, dans l'ordre", ", ".join(_NOMS[a["k"]].lower() + (" (rédhibitoire)" if a["r"] else "") for a in on) or "rien"])
    for a in R["asp"]:
        if a["k"] == "metier":
            r += [["Métiers", ", ".join(a["metiers"]) or "aucun"], ["Envies", ", ".join(a["env"]) or "aucune"]]
        elif a["k"] in UNITE:
            r.append([_NOMS[a["k"]], det(a)])
            if a.get("ville"):
                r.append(["Ta ville", a["ville"]])
        elif a["k"] in _CHOIX:
            r.append([_NOMS[a["k"]], ", ".join(a["ch"]) or "aucun"])
    r.sort(key=lambda x: x[0] == "Ta ville")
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


FONCTIONS = {"etat": etat, "juger": juger, "ville": ville, "pourquoi": pourquoi, "raisons": raisons, "remettre": remettre, "compris": compris,
             "calculer": calculer, "apercu": apercu, "appliquer": appliquer, "attendre": attendre, "revenir": revenir}
