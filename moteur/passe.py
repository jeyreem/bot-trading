"""Le test du passé : que se serait-il passé si le bot avait tourné depuis 2016 ?

Chaque jour est rejoué dans l'ordre, avec seulement les données connues ce jour-là :
la liste d'altcoins de chaque mois est celle des plus échangés à ce moment-là,
y compris ceux qui se sont effondrés depuis. Chaque ordre paie les frais des réglages.
"""
import math
import random

from . import donnees, strategies
from .portefeuille import Portefeuille, glissement

DEPARTS = ("2016-01-01", "2022-01-01")
FIN = "2026-12-24"          # dernier jour des prix d'altcoins livrés avec le bot


def simuler(cours, parts, reglages, capital=1000.0):
    """`cours` : {crypto: [prix de chaque jour]}. `parts` : [{crypto: part}, ...], un élément par jour."""
    p, valeurs = Portefeuille(capital), []
    for t, visees in enumerate(parts):
        prix = {nom: serie[t] for nom, serie in cours.items() if serie[t] > 0}
        p.viser(visees, prix, reglages)
        valeurs.append(p.valeur(prix))
    return valeurs, p


def pire_chute(valeurs):
    """La plus grosse baisse entre un sommet et le creux qui suit."""
    sommet, pire = valeurs[0], 0.0
    for v in valeurs:
        sommet = max(sommet, v)
        pire = min(pire, v / sommet - 1)
    return pire


def part_du_hasard(cours, parts, reglages, essais=300):
    """Sur 100 calendriers tirés au hasard, combien font au moins aussi bien ?

    On garde les mêmes achats et ventes, mais décalés dans le temps au hasard :
    si beaucoup font aussi bien, la règle doit son résultat à la chance.
    """
    noms = sorted(cours)
    n = len(parts) - 1
    gains = [[cours[c][t + 1] / cours[c][t] - 1 if cours[c][t] > 0 else 0.0 for c in noms] for t in range(n)]
    detenus = [[(k, p[c]) for k, c in enumerate(noms) if p.get(c)] for p in parts[:n]]
    couts, avant = [], {}
    for p in parts[:n]:
        couts.append(sum(abs(p.get(c, 0.0) - avant.get(c, 0.0)) * (reglages["frais"] + glissement(c, reglages)) for c in {**p, **avant}))
        avant = p

    def total(decalage):
        somme = 0.0
        for t in range(n):
            i = t - decalage
            r = gains[t]
            somme += math.log1p(sum(part * r[k] for k, part in detenus[i]) - couts[i])
        return somme

    tirage, reference = random.Random(0), total(0)
    return 100 * sum(total(tirage.randint(60, n - 60)) >= reference for _ in range(essais)) / essais


def preparer_altcoins(jours, reglages):
    """Aligne les altcoins sur les jours du bitcoin. Rend leurs prix (0 = pas encore coté) et leurs voyants."""
    series, listes = donnees.altcoins_du_passe()
    cours, voyants = {}, {}
    for nom in sorted({c for liste in listes.values() for c in liste[:reglages["altcoins"]]}):
        cotes = series[nom]
        debut, fin = min(cotes), max(cotes)
        prix = []
        for j in range(debut, fin + 1):
            prix.append(cotes.get(j, prix[-1] if prix else 0.0))
        allumes = [strategies.part_allumee(v) for v in strategies.votes(prix, reglages["moyennes"], reglages["marge"])]
        depart = debut + max(reglages["moyennes"]) - 1
        # après sa dernière cotation, une crypto garde son dernier prix et ses voyants sont éteints
        cours[nom] = [prix[min(j, fin) - debut] if j >= debut else 0.0 for j in jours]
        voyants[nom] = [allumes[j - debut] if depart <= j <= fin else 0.0 for j in jours]
    return cours, voyants, listes


def parts_du_bot(jours, btc, voyants, listes, reglages):
    parts = []
    for k, j in enumerate(jours):
        d = donnees.en_date(j)
        liste = listes.get(f"{d.year}-{d.month:02d}", [])[:reglages["altcoins"]]
        parts.append(strategies.parts_bot(btc[k], {nom: voyants[nom][k] for nom in liste}, reglages))
    return parts


def lancer(histo, reglages):
    """Compare trois portefeuilles sur les mêmes jours. `histo` : {jour: clôture du bitcoin}."""
    jours = [j for j in sorted(histo) if j <= donnees.numero(FIN)]
    prix = [histo[j] for j in jours]
    btc = [strategies.part_allumee(v) for v in strategies.votes(prix, reglages["moyennes"], reglages["marge"])]
    cours, voyants, listes = preparer_altcoins(jours, reglages)
    cours["BTC"] = prix
    parts = {
        "bot": parts_du_bot(jours, btc, voyants, listes, reglages),
        "btc": [{"BTC": v} for v in btc],
        "garder": [{"BTC": 1.0}] * len(jours),
    }

    resultat = {"fin": donnees.en_date(jours[-1]).isoformat(), "reglages": reglages, "periodes": {}, "annees": {}}
    for depart in DEPARTS:
        i = jours.index(donnees.numero(depart) - 1)         # on part de la clôture du 31 décembre
        lot = resultat["periodes"][depart] = {}
        morceau = {c: s[i:] for c, s in cours.items()}
        for nom, x in parts.items():
            valeurs, p = simuler(morceau, x[i:], reglages)
            lot[nom] = {"arrivee": round(valeurs[-1], 2), "pire_chute": round(pire_chute(valeurs), 4),
                        "ordres": p.ordres, "frais": round(p.frais, 2)}
            if depart == DEPARTS[0]:
                fins = {donnees.en_date(j).year: v for j, v in zip(jours[i:], valeurs)}   # dernière valeur de chaque année
                ans = sorted(fins)
                fins[ans[0]] = 1000.0                                                     # la mise de départ
                resultat["annees"][nom] = {str(b): round(fins[b] / fins[a] - 1, 4) for a, b in zip(ans, ans[1:])}
        lot["bot"]["hasard"] = round(part_du_hasard(morceau, parts["bot"][i:], reglages), 1)
    return resultat
