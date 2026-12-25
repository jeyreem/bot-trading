"""La règle de décision. Une « part » va de 0 (rien) à 1 (tout le portefeuille).

La décision d'un jour n'utilise que les clôtures connues ce jour-là.
"""


def votes(prix, durees, marge):
    """Pour chaque jour, un voyant par moyenne : 1 = allumé (on détient), 0 = éteint (en euros).

    Le voyant s'allume quand le prix dépasse la moyenne de plus de `marge`,
    et s'éteint quand il passe dessous de plus de `marge`. Entre les deux, il ne bouge pas :
    ça évite de payer des frais à chaque petit aller-retour.
    """
    colonnes = []
    for n in durees:
        somme, allume, colonne = 0.0, 0, []
        for t, p in enumerate(prix):
            somme += p - (prix[t - n] if t >= n else 0.0)
            if t >= n - 1:
                moyenne = somme / n
                if p > moyenne * (1 + marge):
                    allume = 1
                elif p < moyenne * (1 - marge):
                    allume = 0
            colonne.append(allume)
        colonnes.append(colonne)
    return [tuple(ligne) for ligne in zip(*colonnes)]


def part_allumee(voyants):
    return sum(voyants) / len(voyants)


def bascules(prix, durees, marge, voyants):
    """Pour chaque moyenne : la clôture de demain à partir de laquelle son voyant change."""
    seuils = []
    for n, v in zip(durees, voyants):
        signe = -marge if v else marge
        seuils.append((1 + signe) * sum(prix[-(n - 1):]) / (n - 1 - signe))
    return seuils


def parts_bot(btc, altcoins, reglages, bloquees=()):
    """La règle du bot. `btc` et `altcoins` donnent la part de voyants allumés : 0, 1/3, 2/3 ou 1.

    Une partie du portefeuille (la moitié par défaut) suit les voyants du bitcoin.
    Le reste est coupé en parts égales, une par altcoin de la liste. Chaque altcoin suit
    ses propres voyants, mais seulement quand ceux du bitcoin sont tous allumés :
    quand le bitcoin va mal, les altcoins tombent en général encore plus.
    Un altcoin bloqué par la veille est vendu, quels que soient ses voyants.
    """
    coeur, nombre = reglages["part_btc"], max(1, reglages["altcoins"])
    parts = {"BTC": coeur * btc}
    feu_vert = btc > 1 - 1e-9
    for nom, v in altcoins.items():
        parts[nom] = (1 - coeur) / nombre * v if feu_vert and nom not in bloquees else 0.0
    return parts
