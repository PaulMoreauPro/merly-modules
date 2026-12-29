"""Lecture automatique d'une page de résultats, sans recette et sans IA.

Ordre (conseils de Spider-2 et Spider) :
1. fiches JobPosting (JSON-LD) déjà présentes dans la page de liste ;
2. sinon, les liens d'offres : le groupe de liens qui se répètent avec la même forme d'adresse ;
3. les pages suivantes (rel=next, ?page=2, /page/2...) ;
4. pour chaque offre : sa fiche JobPosting si la page en a une, sinon le texte de la carte dans la liste.
Une recette (dict) peut imposer le motif des liens, le paramètre de page ou l'emplacement de l'employeur.
"""
import html
import json
import re
import urllib.parse
from html.parser import HTMLParser

from . import ats
from . import reseau

MOTS_OFFRE = re.compile(r"emploi|job|offre|poste|career|carriere|annonce|vacanc|position|recrut|opening|stellen", re.I)
MOTS_PAGE = re.compile(r"[?&](page|p|pg|pagenum|start|offset)=\d+|/page/\d+", re.I)
CONTRATS = re.compile(r"^(cdi|cdd|stage|alternance|int[ée]rim|saisonnier|freelance|temps (plein|partiel)|"
                      r"full[- ]time|part[- ]time|apprentissage|vie|v\.i\.e\.?)$", re.I)
DATES = re.compile(r"\b(il y a|publi|aujourd|hier|\d{1,2}/\d{1,2}/\d{2,4}|\d{4}-\d{2}-\d{2}|jours?|days? ago)\b", re.I)


class _Liens(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.liens, self._pile, self.suivante = [], [], None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self._pile.append([a["href"], [], self.getpos()])
            if "next" in (a.get("rel") or "").lower().split():
                self.suivante = a["href"]
        elif tag == "link" and "next" in (a.get("rel") or "").lower().split() and a.get("href"):
            self.suivante = a["href"]
        if tag in ("br", "div", "p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "span", "td") and self._pile:
            self._pile[-1][1].append("\n")

    def handle_endtag(self, tag):
        if tag == "a" and self._pile:
            href, morceaux, pos = self._pile.pop()
            self.liens.append((href, "".join(morceaux), pos, self.getpos()))

    def handle_data(self, data):
        for p in self._pile:
            p[1].append(data)


def _lignes(texte):
    return [x for x in (re.sub(r"\s+", " ", l).strip() for l in texte.split("\n")) if x]


def _texte_html(bout):
    bout = re.sub(r"^[^<]*?>", "", bout, count=1) if bout.find(">") < bout.find("<") or "<" not in bout else bout
    bout = re.sub(r"<[^>]*$", "", bout)
    bout = re.sub(r"<(script|style|svg)[^>]*>.*?</\1>", " ", bout, flags=re.S | re.I)
    bout = re.sub(r"<(br|/div|/p|/li|/h\d|/span|/td)[^>]*>", "\n", bout, flags=re.I)
    return html.unescape(re.sub(r"<[^>]+>", " ", bout))


def _forme(url):
    """Forme d'une adresse : chiffres -> #, dernier morceau « titre-de-l-offre » -> *."""
    p = urllib.parse.urlsplit(url)
    morceaux = [re.sub(r"\d+", "#", m) for m in p.path.strip("/").split("/") if m]
    if morceaux and re.search(r"[a-z].*-.*[a-z]", morceaux[-1], re.I) and len(morceaux[-1]) > 12:
        morceaux[-1] = "*"
    q = urllib.parse.parse_qs(p.query)
    cles = sorted(k for k in q if re.search(r"id|job|offre|ref", k, re.I))
    return p.hostname.removeprefix("www.") + "/" + "/".join(morceaux) + ("?" + "&".join(cles) if cles else "")


def _meme_site(a, b):
    ha, hb = (urllib.parse.urlsplit(x).hostname or "" for x in (a, b))
    ra, rb = (".".join(h.split(".")[-2:]) for h in (ha, hb))
    return ra == rb


def lire_liste(url, page, recette=None):
    """-> (liens_offres [(url, texte_carte, titre_lien)], url_page_suivante, fiches_jsonld)"""
    recette = recette or {}
    if recette.get("cartes"):
        return [], None, cartes(url, page, recette["cartes"])
    fiches = list(fiches_jsonld(page, url))
    p = _Liens()
    try:
        p.feed(page)
    except Exception:  # noqa: BLE001 (HTML cassé : on garde ce qui a été lu)
        pass
    lignes_src = page.split("\n")
    decal = [0]
    for l in lignes_src:
        decal.append(decal[-1] + len(l) + 1)
    pos = lambda lc: decal[lc[0] - 1] + lc[1]  # noqa: E731

    liens = []
    for href, texte, debut, fin in p.liens:
        if href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        absolu = urllib.parse.urljoin(url, html.unescape(href)).split("#")[0]
        if absolu.startswith("http") and _meme_site(absolu, url) and absolu.rstrip("/") != url.rstrip("/"):
            liens.append((absolu, texte, pos(debut), pos(fin)))

    if recette.get("liens"):
        groupe = [l for l in liens if re.search(recette["liens"], l[0])]
    else:
        groupes = {}
        for l in liens:
            if MOTS_PAGE.search(l[0]):
                continue
            groupes.setdefault(_forme(l[0]), []).append(l)
        def note(item):
            forme, ls = item
            n = len({x[0] for x in ls})
            bonus = (2 if MOTS_OFFRE.search(forme) else 1) * (1.5 if ("#" in forme or "*" in forme) else 1)
            return n * bonus if n >= 3 else 0
        meilleur = max(groupes.items(), key=note, default=(None, []))
        groupe = meilleur[1] if note(meilleur) else []

    vus, offres = set(), []
    for i, (u, texte, debut, fin) in enumerate(groupe):
        if u in vus:
            continue
        vus.add(u)
        lignes = _lignes(texte)
        if len(lignes) < 2:   # le lien ne contient que le titre : on lit la carte, d'abord après le lien puis avant
            apres = groupe[i + 1][2] if i + 1 < len(groupe) else fin + 1500
            avant = groupe[i - 1][3] if i > 0 else debut - 600
            lignes = _lignes(_texte_html(page[debut:min(apres, fin + 1500)])) + \
                _lignes(_texte_html(page[max(avant, debut - 600, 0):debut]))
        offres.append((u, lignes, " ".join(_lignes(texte))[:200]))

    suivante = None
    if recette.get("page"):
        m = re.search(recette["page"] + r"=(\d+)", url)
        n = int(m.group(1)) + 1 if m else 2
        suivante = re.sub(recette["page"] + r"=\d+", f"{recette['page']}={n}", url) if m else \
            url + ("&" if "?" in url else "?") + f"{recette['page']}={n}"
    elif p.suivante:
        suivante = urllib.parse.urljoin(url, html.unescape(p.suivante))
    else:
        m = MOTS_PAGE.search(url)
        actuelle = int(re.search(r"\d+", m.group(0)).group(0)) if m else 1
        for u, *_ in liens:
            mm = MOTS_PAGE.search(u)
            if mm and int(re.search(r"\d+", mm.group(0)).group(0)) == actuelle + 1 and \
                    MOTS_PAGE.sub("", u).rstrip("?&/") == MOTS_PAGE.sub("", url).rstrip("?&/"):
                suivante = u
                break
    return offres, suivante, fiches


# ---------- fiches JobPosting ----------
def _postes(bloc):
    if isinstance(bloc, list):
        for b in bloc:
            yield from _postes(b)
    elif isinstance(bloc, dict):
        t = bloc.get("@type")
        if t == "JobPosting" or (isinstance(t, list) and "JobPosting" in t):
            yield bloc
        for cle in ("@graph", "itemListElement"):
            if isinstance(bloc.get(cle), list):
                yield from _postes(bloc[cle])
        if isinstance(bloc.get("item"), dict):
            yield from _postes(bloc["item"])


def fiches_jsonld(page, url=""):
    for m in re.finditer(r'<script[^>]+application/ld(?:\+|&#x2B;|&#43;)json[^>]*>(.*?)</script>', page, re.S | re.I):
        try:
            bloc = json.loads(m.group(1).strip())
        except ValueError:
            continue
        for p in _postes(bloc):
            lieu = p.get("jobLocation")
            lieu = lieu[0] if isinstance(lieu, list) and lieu else lieu
            adr = (lieu or {}).get("address", {}) if isinstance(lieu, dict) else {}
            adr = adr if isinstance(adr, dict) else {}
            org = p.get("hiringOrganization")
            org = org.get("name", "") if isinstance(org, dict) else (org or "")
            ty = p.get("employmentType")
            ty = " ".join(ty) if isinstance(ty, list) else ty
            o = ats._offre(p.get("title"), org, adr.get("addressLocality"), p.get("url") or url,
                           p.get("datePosted"), p.get("description"), ats._contrat(ty, p.get("title")),
                           adr.get("addressCountry") if isinstance(adr.get("addressCountry"), str) else "",
                           ats._temps(ty, p.get("title")))
            o["fin"] = ats._jour(p.get("validThrough"))
            ident = p.get("identifier")
            ident = ident.get("value") if isinstance(ident, dict) else ident
            if isinstance(ident, (str, int)) and str(ident).strip():
                o["ref"] = str(ident).strip()[:40]
            yield o


def _marque(url):
    return (urllib.parse.urlsplit(url).hostname or "").removeprefix("www.").split(".")[0].replace("-", "")


def employeur_carte(lignes, offre):
    """Devine l'employeur dans le texte de la carte : la ligne qui n'est ni le titre, ni le contrat, ni le lieu, ni une date."""
    titre = (offre.get("t") or "").lower()
    ville = (offre.get("v") or "").lower()
    for l in lignes:
        b = l.lower()
        if len(l) < 2 or len(l) > 80 or b == titre or (titre and (b in titre or titre in b)) or CONTRATS.match(l) \
                or DATES.search(l) or (ville and ville in b) or re.fullmatch(r"[\d\s€$.,/kK-]+", l) \
                or re.search(r"\(\d{2,3}\)|\b\d{5}\b|€|salaire|voir l'offre|postuler|en savoir", b):
            continue
        return l
    return ""


def _lisible(h):
    """Un morceau de page en texte : une ligne par paragraphe, un tiret par point de liste."""
    h = re.sub(r"<(script|style|svg|button)\b.*?</\1>", "", h, flags=re.S | re.I)
    h = re.sub(r"<li[^>]*>", "\n- ", h, flags=re.I)
    h = re.sub(r"<br\s*/?>|</p>|</li>|</div>|</h\d>", "\n", h, flags=re.I)
    h = re.sub(r"<[a-z!/](?:[^<>\"']|\"[^\"]*\"|'[^']*')*>", "", h, flags=re.I)     # un « > » écrit dans un attribut ne ferme pas la balise
    t = html.unescape(re.sub(r"<[^>]+>", "", h)).replace("\xa0", " ")
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r"\s*\n\s*(\n\s*)*", "\n", t).strip()


def texte_entre(page, bornes):
    """Texte entre deux repères de la page (recette « texte_entre » : [débuts possibles, dans l'ordre de préférence..., motif de fin])."""
    d = next((m for m in (re.search(b, page, re.S) for b in bornes[:-1]) if m), None)
    f = re.search(bornes[-1], page[d.start():], re.S) if d else None
    return _lisible(re.sub(r"<[^>]*$", "", page[d.start():d.start() + f.start()])) if f else ""


PUBLIEE = re.compile(r"\b(?:publi[ée]+e?s?|mise? en ligne|post[ée]+e?|posted|published)\b(?:\s+(?:le|on|depuis))?\s*:?\s*"
                     r"(\d{1,2}/\d{1,2}/\d{4}|\d{4}-\d{2}-\d{2}|aujourd.hui|hier|il y a (?:plus de )?\d+ (?:heures?|minutes?|jours?)|\d+ days? ago)", re.I)
SEULE = re.compile(r"^(?:aujourd.hui|hier|il y a (?:plus de )?\d+ (?:heures?|minutes?|jours?)|\d+ days? ago)$", re.I)


def date_publication(page, lignes=()):
    """La date de publication écrite sur la page, sinon sur la carte de la liste. Jamais devinée : "" si rien ne le dit."""
    import datetime
    h = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", page or "", flags=re.S | re.I)
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h)))
    m = PUBLIEE.search(t) or PUBLIEE.search(" ".join(lignes))
    dit = m.group(1) if m else next((l for l in lignes if SEULE.match(l.strip())), "")
    d = _date_relative(dit)
    return d if d and d <= datetime.date.today().isoformat() else ""


def texte_bloc(page, id_bloc):
    """Texte lisible d'un bloc de la fiche (id HTML donné par la recette), jusqu'à la fin de sa section."""
    m = re.search(r'id="' + re.escape(id_bloc) + r'"[^>]*>', page)
    if not m:
        return ""
    fin = page.find("</section>", m.end())
    return _lisible(page[m.end(): fin if fin > 0 else m.end() + 30000])


def texte_api(o, recette):
    """Description complète lue sur l'adresse publique du site (recette « texte_api »), si elle existe."""
    api = (recette or {}).get("texte_api")
    mi = re.search(api["id"], o.get("lien") or "") if api else None
    if not mi:
        return
    try:
        d = reseau.ouvrir_json(api["url"].format(id=mi.group(1)))
        complet = "\n\n".join(str(d.get(k) or "").strip() for k in api["champs"] if d.get(k))
        if len(complet) > len(o.get("texte") or ""):
            o["texte"] = complet[:6000]
    except (reseau.Bloque, reseau.Introuvable, OSError, ValueError):
        pass


def champ_bloc(page, id_bloc):
    """Texte court d'un élément de la fiche (ex. la ville affichée), jusqu'à la fin de son bloc."""
    m = re.search(r'id="' + re.escape(id_bloc) + r'"[^>]*>(.*?)</div>', page, re.S)
    if not m:
        return ""
    t = html.unescape(re.sub(r"<[^>]+>", " ", m.group(1))).replace("\xa0", " ")
    return re.sub(r"\s+", " ", t).strip()[:120]


def detail(url_offre, lignes, titre_lien, site, recette=None):
    """Une offre complète : fiche JobPosting de sa page si possible, sinon la carte de la liste."""
    o, raison, page = None, "", ""
    try:
        page, _ = reseau.ouvrir(url_offre)
        o = next(fiches_jsonld(page, url_offre), None)
        if not o:
            mt = re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I)
            o = ats._offre(titre_lien or (mt.group(1) if mt else ""), "", "", url_offre)
            raison = "pas de fiche"
    except reseau.Introuvable:
        return None, "offre retirée"
    except reseau.Bloque as e:
        o, raison = ats._offre(titre_lien, "", "", url_offre), e.raison
    except OSError as e:                                        # une fiche trop lente ne fait pas perdre toute la recherche
        o, raison = ats._offre(titre_lien, "", "", url_offre), f"fiche illisible ({e})"
    o["lien"] = url_offre
    if recette and recette.get("texte") and not raison:
        complet = texte_bloc(page, recette["texte"])
        if len(complet) > len(o.get("texte") or ""):
            o["texte"] = complet[:6000]
    if recette and recette.get("texte_entre") and page and len(o.get("texte") or "") < 200:
        complet = texte_entre(page, recette["texte_entre"])
        if len(complet) > len(o.get("texte") or ""):
            o["texte"], raison = complet[:6000], ""
    if not o.get("date"):
        o["date"] = date_publication(page, lignes)
    texte_api(o, recette)
    if recette and recette.get("ville") and not raison:
        v = champ_bloc(page, recette["ville"])
        if v:
            o["v"] = v
    if recette and recette.get("ref") and not o.get("ref"):
        m = re.search(recette["ref"], url_offre)
        if m:
            o["ref"] = m.group(1)
    if not o["t"]:
        o["t"] = titre_lien or (lignes[0] if lignes else "")
    e = (o.get("e") or "").lower().replace(" ", "").replace("-", "")
    if recette and recette.get("employeur") == "carte" or not e or _marque(site) in e:
        o["e"] = employeur_carte(lignes, o) or o.get("e", "")
    if not o["c"]:
        o["c"] = ats._contrat(" ".join(lignes))
    if not o["tp"]:
        o["tp"] = ats._temps(" ".join(lignes))
    return o, raison


def _date_relative(txt):
    """« Publié il y a 3 jours », « aujourd'hui », « hier », « 12/11/2026 » -> AAAA-MM-JJ (ou "")."""
    import datetime
    t = (txt or "").lower()
    auj = datetime.date.today()
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", t)
    if m:
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    if "aujourd" in t:
        return auj.isoformat()
    if re.search(r"\d+\s*(heure|minute|hour)", t):
        return auj.isoformat()
    m = re.search(r"\d{4}-\d{2}-\d{2}", t)
    if m:
        return m.group(0)
    if "hier" in t:
        return (auj - datetime.timedelta(days=1)).isoformat()
    m = re.search(r"(\d+)\s*(jour|day)", t)
    if m:
        return (auj - datetime.timedelta(days=int(m.group(1)))).isoformat()
    m = re.search(r"plus de (\d+)", t)
    if m:
        return (auj - datetime.timedelta(days=int(m.group(1)))).isoformat()
    return ""


def cartes(url, page, regle):
    """Lecture guidée par une recette : chaque carte de la liste est un bloc, chaque champ une expression.
    regle = {"bloc": motif du bloc, "lien": motif (groupe 1 = adresse), "t"/"e"/"v"/"c"/"date"/"texte": motifs}."""
    res = []
    propre = lambda s: re.sub(r"\s+", " ", _texte_html(s or "")).strip()  # noqa: E731
    for m in re.finditer(regle["bloc"], page, re.S | re.I):
        bloc = m.group(0)
        champ = {}
        for k in ("lien", "t", "e", "v", "c", "date", "texte"):
            if regle.get(k):
                x = re.search(regle[k], bloc, re.S | re.I)
                champ[k] = propre(x.group(1)) if x else ""
        if not champ.get("lien") or not champ.get("t"):
            continue
        lien = urllib.parse.urljoin(url, html.unescape(champ["lien"]))
        e = champ.get("e", "")
        v = champ.get("v", "")
        if regle.get("e_avant_lieu"):  # « Employeur - 33 - Ville » ou « 33 - Ville »
            x = re.match(r"^(.*?) - ((?:\d[\dAB]?|\d{3}) - .*)$", v)
            if x:
                e, v = x.group(1), x.group(2)
        res.append({"t": champ["t"], "e": e, "v": v, "pays": "", "c": champ.get("c", ""), "tp": ats._temps(champ.get("c")),
                    "lien": lien, "date": _date_relative(champ.get("date")), "texte": champ.get("texte", "")})
    return res
