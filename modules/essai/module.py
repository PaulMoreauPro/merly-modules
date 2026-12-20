"""Module d'essai de Merly : prouve qu'un module téléchargé s'installe et tourne.
Il compte les offres (sans les offres d'essai) et retient combien de fois on l'a lancé."""


def bonjour(ctx):
    offres = [o for o in ctx.offres() if not o.get("exemple")]
    fois = (ctx.lire("fois", 0) or 0) + 1
    ctx.ecrire("fois", fois)
    return {"offres": len(offres), "candidatures": sum(1 for o in offres if (o.get("et") or 0) >= 2), "fois": fois}


FONCTIONS = {"bonjour": bonjour}
