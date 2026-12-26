"""Lire un graphique : bougies japonaises, figures chartistes, supports et résistances.

Chaque figure des manuels d'analyse technique est traduite en règle précise, pour que le programme
voie toujours la même chose, sans « ça ressemble à ». Une figure n'est annoncée qu'à la clôture qui la
confirme : rien ici ne regarde les jours suivants.

Une bougie est une liste [jour, ouverture, plus haut, plus bas, clôture]. Les seuils sont exprimés en
« amplitude habituelle » (la moyenne des 14 dernières bougies), pour que la règle marche sur toutes les cryptos.
La page `lecture.html` refait exactement ces calculs dans le navigateur : toute règle changée ici doit l'être là-bas
(`tests.py` compare les deux).
"""

HAUSSE, BAISSE = 1, -1
VOISINS = 4             # pour les niveaux : un sommet dépasse les 4 bougies d'avant et les 4 d'après
DEMI_TOURS = (1.2, 2.5)  # pour les dessins : un sommet compte quand la clôture en est redescendue de 1,2 amplitude (petits dessins) ou 2,5 (grands)
EGAL = 0.25             # deux sommets sont « au même niveau » à un quart de la hauteur de la figure près

# clé : (nom, sens, ce que le lecteur voit)
FIGURES = {
    # ---- bougies
    "marteau": ("Marteau", HAUSSE, "Après une baisse, une longue mèche vers le bas : les vendeurs ont poussé, les acheteurs ont tout repris."),
    "marteau-inverse": ("Marteau inversé", HAUSSE, "Après une baisse, une longue mèche vers le haut : premier essai des acheteurs."),
    "avalement-haussier": ("Avalement haussier", HAUSSE, "Après une baisse, une grande bougie verte recouvre la rouge de la veille."),
    "penetrante": ("Ligne pénétrante", HAUSSE, "Après une baisse, une bougie verte remonte au-delà de la moitié de la rouge de la veille."),
    "harami-haussier": ("Harami haussier", HAUSSE, "Après une baisse, une petite bougie tient dans la grande rouge de la veille : la chute s'essouffle."),
    "trois-interieur-haut": ("Trois intérieur haussier", HAUSSE, "Un harami haussier, puis une bougie verte qui dépasse toute la grande rouge."),
    "etoile-matin": ("Étoile du matin", HAUSSE, "Grande rouge, petite bougie d'hésitation, puis grande verte : retournement en trois temps."),
    "soldats-blancs": ("Trois soldats blancs", HAUSSE, "Trois grandes bougies vertes d'affilée, chacune finit près de son plus haut."),
    "methode-montante": ("Trois méthodes ascendantes", HAUSSE, "Grande verte, trois petites bougies de pause, puis une grande verte qui repart plus haut."),
    "marubozu-haussier": ("Marubozu haussier", HAUSSE, "Une grande bougie verte presque sans mèche : les acheteurs ont mené du début à la fin."),
    "doji-bas": ("Doji après une baisse", HAUSSE, "Ouverture et clôture au même prix après une baisse : les vendeurs ne dominent plus."),
    "pince-basse": ("Pince basse", HAUSSE, "Deux bougies d'affilée s'arrêtent au même plus bas : un plancher se dessine."),
    "etoile-filante": ("Étoile filante", BAISSE, "Après une hausse, une longue mèche vers le haut : les acheteurs ont poussé, puis lâché."),
    "pendu": ("Pendu", BAISSE, "Après une hausse, une longue mèche vers le bas : des vendeurs commencent à se montrer."),
    "avalement-baissier": ("Avalement baissier", BAISSE, "Après une hausse, une grande bougie rouge recouvre la verte de la veille."),
    "nuage-noir": ("Nuage noir", BAISSE, "Après une hausse, une bougie rouge redescend au-delà de la moitié de la verte de la veille."),
    "harami-baissier": ("Harami baissier", BAISSE, "Après une hausse, une petite bougie tient dans la grande verte de la veille : la hausse s'essouffle."),
    "trois-interieur-bas": ("Trois intérieur baissier", BAISSE, "Un harami baissier, puis une bougie rouge qui efface toute la grande verte."),
    "etoile-soir": ("Étoile du soir", BAISSE, "Grande verte, petite bougie d'hésitation, puis grande rouge : retournement en trois temps."),
    "corbeaux-noirs": ("Trois corbeaux noirs", BAISSE, "Trois grandes bougies rouges d'affilée, chacune finit près de son plus bas."),
    "methode-descendante": ("Trois méthodes descendantes", BAISSE, "Grande rouge, trois petites bougies de pause, puis une grande rouge qui repart plus bas."),
    "marubozu-baissier": ("Marubozu baissier", BAISSE, "Une grande bougie rouge presque sans mèche : les vendeurs ont mené du début à la fin."),
    "doji-haut": ("Doji après une hausse", BAISSE, "Ouverture et clôture au même prix après une hausse : les acheteurs ne dominent plus."),
    "pince-haute": ("Pince haute", BAISSE, "Deux bougies d'affilée butent sur le même plus haut : un plafond se dessine."),
    # ---- figures de retournement
    "double-creux": ("Double creux", HAUSSE, "Le prix rebondit deux fois au même endroit, puis dépasse le sommet du milieu. Un W."),
    "triple-creux": ("Triple creux", HAUSSE, "Trois rebonds au même endroit, puis le prix passe au-dessus."),
    "ete-inverse": ("Tête-épaules inversée", HAUSSE, "Trois creux, celui du milieu plus profond, puis le prix casse la ligne de cou par le haut."),
    "tasse-anse": ("Tasse avec anse", HAUSSE, "Un creux arrondi, une petite pause, puis le prix dépasse le bord de la tasse."),
    "biseau-descendant": ("Biseau descendant", HAUSSE, "Le prix baisse en se resserrant, puis sort par le haut."),
    "double-sommet": ("Double sommet", BAISSE, "Le prix bute deux fois au même endroit, puis casse le creux du milieu. Un M."),
    "triple-sommet": ("Triple sommet", BAISSE, "Trois refus au même endroit, puis le prix passe en dessous."),
    "ete": ("Tête-épaules", BAISSE, "Trois sommets, celui du milieu plus haut, puis le prix casse la ligne de cou par le bas."),
    "biseau-ascendant": ("Biseau ascendant", BAISSE, "Le prix monte en se resserrant, puis sort par le bas."),
    # ---- figures de continuation et sorties
    "drapeau-haussier": ("Drapeau haussier", HAUSSE, "Une forte hausse, une courte pause, puis ça repart au-dessus de la pause."),
    "triangle-ascendant": ("Triangle ascendant", HAUSSE, "Un plafond plat, des creux de plus en plus hauts, puis sortie par le haut."),
    "triangle-sym-haut": ("Triangle symétrique, sortie haute", HAUSSE, "Le prix se resserre des deux côtés, puis sort par le haut."),
    "rectangle-haut": ("Rectangle, sortie haute", HAUSSE, "Le prix rebondit entre un plancher et un plafond, puis passe au-dessus."),
    "canal-baissier-haut": ("Canal baissier cassé par le haut", HAUSSE, "Le prix descendait entre deux lignes parallèles et vient d'en sortir par le haut."),
    "megaphone-haut": ("Mégaphone, sortie haute", HAUSSE, "Les oscillations s'élargissent des deux côtés, puis le prix sort par le haut."),
    "drapeau-baissier": ("Drapeau baissier", BAISSE, "Une forte chute, une courte pause, puis ça repart sous la pause."),
    "triangle-descendant": ("Triangle descendant", BAISSE, "Un plancher plat, des sommets de plus en plus bas, puis sortie par le bas."),
    "triangle-sym-bas": ("Triangle symétrique, sortie basse", BAISSE, "Le prix se resserre des deux côtés, puis sort par le bas."),
    "rectangle-bas": ("Rectangle, sortie basse", BAISSE, "Le prix rebondit entre un plancher et un plafond, puis passe en dessous."),
    "canal-haussier-bas": ("Canal haussier cassé par le bas", BAISSE, "Le prix montait entre deux lignes parallèles et vient d'en sortir par le bas."),
    "megaphone-bas": ("Mégaphone, sortie basse", BAISSE, "Les oscillations s'élargissent des deux côtés, puis le prix sort par le bas."),
    # ---- niveaux, tendance, élan
    "cassure-haute": ("Cassure de résistance", HAUSSE, "Première clôture au-dessus du plus haut des 20 dernières bougies."),
    "retest-haut": ("Retest réussi par le haut", HAUSSE, "Après une cassure, le prix revient toucher l'ancien plafond et repart : il est devenu un plancher."),
    "rebond-support": ("Rebond sur support", HAUSSE, "Le prix touche une zone qui l'a déjà arrêté au moins trois fois, et repart."),
    "fibo-haut": ("Rebond de Fibonacci", HAUSSE, "Après une forte hausse, le prix en rend entre 50 et 62 %, puis repart."),
    "compression-haut": ("Compression, sortie haute", HAUSSE, "Les bandes de Bollinger n'ont jamais été aussi serrées en 120 bougies, et le prix sort par le haut."),
    "croix-doree": ("Croix dorée", HAUSSE, "La moyenne des 50 dernières bougies passe au-dessus de celle des 200."),
    "macd-haut": ("MACD, croisement haussier", HAUSSE, "Sous zéro, le MACD repasse au-dessus de sa ligne de signal."),
    "divergence-haussiere": ("Divergence haussière du RSI", HAUSSE, "Le prix fait un nouveau creux, mais avec moins de force que le précédent."),
    "sortie-survente": ("Sortie de survente", HAUSSE, "Le RSI repasse au-dessus de 30 après une forte baisse."),
    "cassure-basse": ("Cassure de support", BAISSE, "Première clôture sous le plus bas des 20 dernières bougies."),
    "retest-bas": ("Retest réussi par le bas", BAISSE, "Après une cassure, le prix revient toucher l'ancien plancher et repart : il est devenu un plafond."),
    "rejet-resistance": ("Rejet sur résistance", BAISSE, "Le prix touche une zone qui l'a déjà arrêté au moins trois fois, et redescend."),
    "fibo-bas": ("Rejet de Fibonacci", BAISSE, "Après une forte baisse, le prix en reprend entre 50 et 62 %, puis rechute."),
    "compression-bas": ("Compression, sortie basse", BAISSE, "Les bandes de Bollinger n'ont jamais été aussi serrées en 120 bougies, et le prix sort par le bas."),
    "croix-mort": ("Croix de la mort", BAISSE, "La moyenne des 50 dernières bougies passe sous celle des 200."),
    "macd-bas": ("MACD, croisement baissier", BAISSE, "Au-dessus de zéro, le MACD repasse sous sa ligne de signal."),
    "divergence-baissiere": ("Divergence baissière du RSI", BAISSE, "Le prix fait un nouveau sommet, mais avec moins de force que le précédent."),
    "sortie-surachat": ("Sortie de surachat", BAISSE, "Le RSI repasse sous 70 après une forte hausse."),
}
CLES = list(FIGURES)
BOUGIES = CLES[:24]
DESSINS = CLES[24:45]
NIVEAUX = CLES[45:]


# ---------------------------------------------------------------- les mesures de base

def moyenne_mobile(x, n):
    """La moyenne des n dernières valeurs, None tant qu'il en manque."""
    sortie = []
    for i in range(len(x)):
        sortie.append(sum(x[i - n + 1:i + 1]) / n if i >= n - 1 else None)
    return sortie


def moyenne_expo(x, n):
    sortie, m = [], x[0]
    for v in x:
        m += (v - m) * 2 / (n + 1)
        sortie.append(m)
    return sortie


def rsi(c, n=14):
    """L'indice de force relative de Wilder, de 0 à 100."""
    h = b = 0.0
    sortie = [50.0]
    for i in range(1, len(c)):
        d, k = c[i] - c[i - 1], 1 / min(i, n)
        h += (max(d, 0) - h) * k
        b += (max(-d, 0) - b) * k
        sortie.append(100 * h / (h + b) if h + b else 50.0)
    return sortie


def bandes(c, n=20):
    """Bandes de Bollinger : [(haut, bas, largeur)] à 2 écarts types."""
    sortie = []
    for i in range(len(c)):
        if i < n - 1:
            sortie.append(None)
            continue
        x = c[i - n + 1:i + 1]
        m = sum(x) / n
        e = 2 * (sum((v - m) ** 2 for v in x) / n) ** 0.5
        sortie.append((m + e, m - e, 2 * e / m))
    return sortie


class Graphique:
    """Les mesures dont toutes les règles ont besoin. `echelle` corrige l'amplitude quand on n'a que les clôtures."""

    def __init__(self, bougies, echelle=1.0):
        self.J, self.O, self.H, self.B, self.C = ([b[k] for b in bougies] for k in range(5))
        self.envers = [-v for v in self.B], [-v for v in self.H]        # le graphique retourné, pour chercher les drapeaux baissiers
        n = len(self.C)
        vraies = [self.H[0] - self.B[0]] + [max(self.H[i], self.C[i - 1]) - min(self.B[i], self.C[i - 1]) for i in range(1, n)]
        self.A = [v * echelle if v else 0.0 for v in moyenne_mobile(vraies, 14)]
        self.corps = [abs(c - o) for c, o in zip(self.C, self.O)]
        self.corps_moyen = [0.0] + [v or 0.0 for v in moyenne_mobile(self.corps, 14)][:-1]      # sans la bougie du jour
        self.S10, self.S50, self.S200 = (moyenne_mobile(self.C, k) for k in (10, 50, 200))
        self.R = rsi(self.C)
        self.M = [a - b for a, b in zip(moyenne_expo(self.C, 12), moyenne_expo(self.C, 26))]
        self.MS = moyenne_expo(self.M, 9)
        self.bandes = bandes(self.C)
        self.pivots = self._pivots()        # pour les niveaux
        self.tours = [self._tours(d) for d in DEMI_TOURS]       # pour les dessins

    def tendance(self, i):
        """1 si ça montait, -1 si ça baissait, 0 sinon : place du prix et pente de la moyenne sur 10 bougies."""
        if i < 15 or self.S10[i - 5] is None:
            return 0
        if self.C[i] > self.S10[i] > self.S10[i - 5]:
            return HAUSSE
        return BAISSE if self.C[i] < self.S10[i] < self.S10[i - 5] else 0

    def _pivots(self):
        """[(bougie où on le découvre, bougie, prix, 1 pour un sommet et -1 pour un creux)]"""
        k, sortie = VOISINS, []
        for i in range(k, len(self.C) - k):
            avant, apres = slice(i - k, i), slice(i + 1, i + k + 1)
            if self.H[i] > max(self.H[avant]) and self.H[i] >= max(self.H[apres]):
                sortie.append((i + k, i, self.H[i], HAUSSE))
            if self.B[i] < min(self.B[avant]) and self.B[i] <= min(self.B[apres]):
                sortie.append((i + k, i, self.B[i], BAISSE))
        return sortie

    def _tours(self, demi_tour):
        """Sommets et creux en alternance, comme on les relie à l'œil. Même format que `_pivots`."""
        sortie, haut, bas, sens = [], 14, 14, 0
        for i in range(14, len(self.C)):
            if self.H[i] > self.H[haut]:
                haut = i
            if self.B[i] < self.B[bas]:
                bas = i
            seuil = demi_tour * self.A[i]
            if not seuil:
                continue
            if sens >= 0 and self.H[haut] - self.C[i] >= seuil and haut < i:
                sortie.append((i, haut, self.H[haut], HAUSSE))
                sens = BAISSE
                bas = min(range(haut + 1, i + 1), key=lambda k: self.B[k])
                haut = i
            elif sens <= 0 and self.C[i] - self.B[bas] >= seuil and bas < i:
                sortie.append((i, bas, self.B[bas], BAISSE))
                sens = HAUSSE
                haut = max(range(bas + 1, i + 1), key=lambda k: self.H[k])
                bas = i
            elif sens > 0:
                bas = i
            elif sens < 0:
                haut = i
        return sortie


# ---------------------------------------------------------------- les bougies japonaises

def bougies_du_jour(g, i):
    """Les figures de une à cinq bougies qui se terminent à la bougie i."""
    if i < 20 or not g.A[i - 1]:
        return []
    O, H, B, C, corps, moyen = g.O, g.H, g.B, g.C, g.corps, g.corps_moyen[i]
    etendue, a, trouve = H[i] - B[i], g.A[i - 1], []
    if etendue <= 0:
        return []
    haute, basse = H[i] - max(O[i], C[i]), min(O[i], C[i]) - B[i]

    def verte(k):
        return C[k] > O[k]

    def rouge(k):
        return C[k] < O[k]
    p, d, avant, jeu = i - 1, i - 2, g.tendance(i - 1), 0.002 * C[i]    # les cryptos ne ferment jamais : l'ouverture colle à la clôture de la veille

    if etendue >= 0.7 * a and corps[i] > 0.08 * etendue:
        if basse >= 2 * corps[i] and haute <= 0.25 * etendue and avant:
            trouve.append("marteau" if avant < 0 else "pendu")
        if haute >= 2 * corps[i] and basse <= 0.25 * etendue and avant:
            trouve.append("marteau-inverse" if avant < 0 else "etoile-filante")
    if etendue >= 0.7 * a and corps[i] <= 0.08 * etendue and avant:
        trouve.append("doji-bas" if avant < 0 else "doji-haut")
    if corps[i] >= 0.92 * etendue and corps[i] >= 1.5 * moyen:
        trouve.append("marubozu-haussier" if verte(i) else "marubozu-baissier")

    if corps[i] >= 0.8 * moyen and corps[i] > corps[p] > 0:
        if avant < 0 and rouge(p) and verte(i) and O[i] <= C[p] + jeu and C[i] >= O[p]:
            trouve.append("avalement-haussier")
        if avant > 0 and verte(p) and rouge(i) and O[i] >= C[p] - jeu and C[i] <= O[p]:
            trouve.append("avalement-baissier")
    if corps[p] >= 1.2 * moyen:
        milieu = (O[p] + C[p]) / 2
        if avant < 0 and rouge(p) and verte(i) and O[i] <= C[p] + jeu and milieu < C[i] < O[p]:
            trouve.append("penetrante")
        if avant > 0 and verte(p) and rouge(i) and O[i] >= C[p] - jeu and O[p] < C[i] < milieu:
            trouve.append("nuage-noir")
        if corps[i] <= 0.5 * corps[p] and max(O[i], C[i]) <= max(O[p], C[p]) + jeu and min(O[i], C[i]) >= min(O[p], C[p]) - jeu:
            if avant < 0 and rouge(p) and C[i] >= O[i]:
                trouve.append("harami-haussier")
            if avant > 0 and verte(p) and C[i] <= O[i]:
                trouve.append("harami-baissier")
    if abs(B[i] - B[p]) <= 0.05 * a and avant < 0 and rouge(p) and verte(i):
        trouve.append("pince-basse")
    if abs(H[i] - H[p]) <= 0.05 * a and avant > 0 and verte(p) and rouge(i):
        trouve.append("pince-haute")

    plus_tot = g.tendance(d)
    if corps[d] >= moyen and corps[i] >= moyen and corps[p] <= 0.4 * corps[d]:
        milieu = (O[d] + C[d]) / 2
        if plus_tot < 0 and rouge(d) and verte(i) and C[i] > milieu:
            trouve.append("etoile-matin")
        if plus_tot > 0 and verte(d) and rouge(i) and C[i] < milieu:
            trouve.append("etoile-soir")
    if corps[d] >= 1.2 * moyen and corps[p] <= 0.5 * corps[d]:
        if plus_tot < 0 and rouge(d) and C[p] >= O[p] and max(O[p], C[p]) <= O[d] and verte(i) and C[i] > O[d]:
            trouve.append("trois-interieur-haut")
        if plus_tot > 0 and verte(d) and C[p] <= O[p] and min(O[p], C[p]) >= O[d] and rouge(i) and C[i] < O[d]:
            trouve.append("trois-interieur-bas")
    if min(corps[d], corps[p], corps[i]) >= 0.7 * moyen:
        if all(verte(k) and H[k] - C[k] <= 0.3 * (H[k] - B[k]) for k in (d, p, i)) and C[d] < C[p] < C[i]:
            trouve.append("soldats-blancs")
        if all(rouge(k) and C[k] - B[k] <= 0.3 * (H[k] - B[k]) for k in (d, p, i)) and C[d] > C[p] > C[i]:
            trouve.append("corbeaux-noirs")
    m = i - 4
    if corps[m] >= 1.2 * moyen and corps[i] >= moyen and max(corps[m + 1:i]) <= 0.5 * corps[m] and max(H[m + 1:i]) <= H[m] + 0.1 * a and min(B[m + 1:i]) >= B[m] - 0.1 * a:
        if verte(m) and verte(i) and C[i] > C[m] and C[p] < C[m] and g.tendance(m) > 0:
            trouve.append("methode-montante")
        if rouge(m) and rouge(i) and C[i] < C[m] and C[p] > C[m] and g.tendance(m) < 0:
            trouve.append("methode-descendante")
    return [{"cle": c, "points": [(i, H[i] if FIGURES[c][1] < 0 else B[i])]} for c in trouve]


# ---------------------------------------------------------------- les dessins : sommets et creux reliés

def _droite(points):
    """La droite qui passe au mieux par des points : (pente, hauteur en 0, plus grand écart)."""
    n = len(points)
    mx, my = sum(x for x, _ in points) / n, sum(y for _, y in points) / n
    d = sum((x - mx) ** 2 for x, _ in points)
    pente = sum((x - mx) * (y - my) for x, y in points) / d if d else 0.0
    return pente, my - pente * mx, max(abs(y - (my + pente * (x - mx))) for x, y in points)


def retournements(g, i, alt):
    """Double, triple, tête-épaules : la même règle sert pour les sommets (s = 1) et, à l'envers, pour les creux (s = -1).
    Rend les dessins possibles, cassés ou non : `seuils` donne le prix qui les confirme hier et aujourd'hui."""
    sortie = []
    for s in (HAUSSE, BAISSE):
        serie = alt if alt and alt[-1][2] == s else alt[:-1]        # on part du dernier sommet (ou creux)
        if len(serie) < 3 or i - serie[-1][0] > 40:
            continue
        a, autre = g.A[serie[-1][0]], g.B if s > 0 else g.H
        P = [(x, s * y) for x, y, _ in serie[-5:]]
        if not a:
            continue

        def vient_de_loin(x, plancher):                 # il faut une vraie hausse avant un sommet
            return x > 0 and min(s * v for v in autre[max(0, x - 40):x]) < plancher
        if len(P) == 5:
            (x1, h1), (y1, l1), (x2, h2), (y2, l2), (x3, h3) = P
            pente = (l2 - l1) / (y2 - y1)
            haut = h2 - (l1 + pente * (x2 - y1))
            if (haut >= 2.5 * a and h2 - max(h1, h3) >= 0.15 * haut and abs(h1 - h3) <= 0.35 * haut and abs(l1 - l2) <= 0.35 * haut
                    and min(h1, h3) - max(l1, l2) >= 0.2 * haut and 12 <= x3 - x1 <= 150 and vient_de_loin(x1, min(l1, l2))):
                cou = [l1 + pente * (x - y1) for x in (i - 1, i)]
                sortie.append({"cle": "ete" if s > 0 else "ete-inverse", "points": [(x, s * y) for x, y in P], "seuils": [s * v for v in cou],
                               "lignes": [[(y1, s * l1), (i, s * cou[1])]], "cible": s * (cou[1] - haut), "id": (x1, x2, x3)})
                continue
            plancher = min(l1, l2)
            haut = (h1 + h2 + h3) / 3 - plancher
            if haut >= 2.5 * a and max(h1, h2, h3) - min(h1, h2, h3) <= EGAL * haut and 12 <= x3 - x1 <= 150 and vient_de_loin(x1, plancher):
                sortie.append({"cle": "triple-sommet" if s > 0 else "triple-creux", "points": [(x, s * y) for x, y in P], "seuils": [s * plancher] * 2,
                               "lignes": [[(x1, s * plancher), (i, s * plancher)]], "cible": s * (plancher - haut), "id": (x1, x2, x3)})
                continue
        (x1, h1), (_, l1), (x2, h2) = P[-3:]
        haut = (h1 + h2) / 2 - l1
        if haut >= 2.5 * a and abs(h1 - h2) <= EGAL * haut and 8 <= x2 - x1 <= 80 and vient_de_loin(x1, l1):
            sortie.append({"cle": "double-sommet" if s > 0 else "double-creux", "points": [(x, s * y) for x, y in P[-3:]], "seuils": [s * l1] * 2,
                           "lignes": [[(x1, s * l1), (i, s * l1)]], "cible": s * (l1 - haut), "id": (x1, x2)})
    return sortie


SORTIES = {("rectangle", 1): "rectangle-haut", ("rectangle", -1): "rectangle-bas", ("ascendant", 1): "triangle-ascendant",
           ("descendant", -1): "triangle-descendant", ("symetrique", 1): "triangle-sym-haut", ("symetrique", -1): "triangle-sym-bas",
           ("biseau-haut", -1): "biseau-ascendant", ("biseau-bas", 1): "biseau-descendant", ("megaphone", 1): "megaphone-haut",
           ("megaphone", -1): "megaphone-bas", ("canal-haut", -1): "canal-haussier-bas", ("canal-bas", 1): "canal-baissier-haut"}
FORMES = {"rectangle": "Rectangle", "ascendant": "Triangle ascendant", "descendant": "Triangle descendant", "symetrique": "Triangle symétrique",
          "biseau-haut": "Biseau ascendant", "biseau-bas": "Biseau descendant", "megaphone": "Mégaphone", "canal-haut": "Canal haussier", "canal-bas": "Canal baissier"}


def couloir(g, i, alt):
    """Le couloir formé par les 6, 5 ou 4 derniers sommets et creux, si le prix y est resté jusqu'à hier."""
    for n in (6, 5, 4):
        p = alt[-n:]
        if len(p) < n:
            continue
        hauts, bas = [(x, y) for x, y, s in p if s > 0], [(x, y) for x, y, s in p if s < 0]
        x0, a = p[0][0], g.A[p[-1][0]]
        if not a or not 12 <= i - x0 <= 90:
            continue
        dh, db = _droite(hauts), _droite(bas)
        if max(dh[2], db[2]) > 0.6 * a:
            continue

        def y(d, x):
            return d[0] * x + d[1]
        debut, fin = y(dh, x0) - y(db, x0), y(dh, i) - y(db, i)
        if max(debut, fin) < 2.5 * a or min(debut, fin) <= 0.1 * max(debut, fin):
            continue
        if any(g.C[k] > y(dh, k) + 0.5 * a or g.C[k] < y(db, k) - 0.5 * a for k in range(x0, i)):
            continue                                    # le prix en est déjà sorti
        haut = max(debut, fin)
        h, b, serre = (hauts[-1][1] - hauts[0][1]) / haut, (bas[-1][1] - bas[0][1]) / haut, fin <= 0.65 * debut
        nom = None
        if serre and h <= 0.1 and b >= -0.1:            # triangle : qui fait le chemin, le haut, le bas, ou les deux ?
            part = max(-h, 0) / (max(-h, 0) + max(b, 0) or 1)
            nom = "ascendant" if part < 0.25 else "descendant" if part > 0.75 else "symetrique"
        elif serre:
            nom = "biseau-haut" if h > 0 and b > 0 else "biseau-bas" if h < 0 and b < 0 else None
        elif fin >= 1.5 * debut:
            nom = "megaphone" if h > 0.1 and b < -0.1 else None
        elif abs(h) <= 0.15 and abs(b) <= 0.15:
            nom = "rectangle"
        elif abs(h - b) <= 0.3:
            nom = "canal-haut" if h > 0 and b > 0 else "canal-bas" if h < 0 and b < 0 else None
        if nom:
            return {"forme": nom, "points": [(x, v) for x, v, _ in p], "lignes": [[(x0, y(d, x0)), (i, y(d, i))] for d in (dh, db)],
                    "hauts": [y(dh, i - 1), y(dh, i)], "bas": [y(db, i - 1), y(db, i)], "hauteur": haut, "id": tuple(x for x, _, _ in p[-3:])}
    return None


def drapeau(g, i, s):
    """Un mât (forte hausse en 8 bougies ou moins), une pause de 4 à 15 bougies qui rend moins de la moitié."""
    if i < 40:
        return None
    H, B = (g.H, g.B) if s > 0 else g.envers
    haut = i - 15
    for k in range(i - 15, i - 4):
        if H[k] > H[haut]:
            haut = k
    pied = haut - 8
    for k in range(haut - 8, haut):
        if B[k] < B[pied]:
            pied = k
    a, gain, pause = g.A[pied], H[haut] - B[pied], range(haut + 1, i)
    if not a or gain < 4 * a or max(H[k] for k in pause) > H[haut] or min(B[k] for k in pause) < H[haut] - 0.5 * gain:
        return None
    bord = max(H[k] for k in pause)
    return {"cle": "drapeau-haussier" if s > 0 else "drapeau-baissier", "points": [(pied, s * B[pied]), (haut, s * H[haut])], "seuils": [s * bord] * 2,
            "lignes": [[(haut, s * bord), (i, s * bord)]], "cible": s * (bord + gain), "id": (haut,)}


def tasse(g, i, sommets):
    """Un creux arrondi de 30 à 130 bougies, une anse de 4 à 25 qui rend moins de la moitié."""
    for x2, y2 in reversed(sommets):
        if not 4 <= i - x2 <= 25:
            continue
        for x1, y1 in sommets:
            bord, large = max(y1, y2), x2 - x1
            if not 30 <= large <= 130:
                continue
            fond = x1
            for k in range(x1, x2):
                if g.B[k] < g.B[fond]:
                    fond = k
            creux, tiers = min(y1, y2) - g.B[fond], large // 3
            if not 0.12 <= creux / y1 <= 0.5 or abs(y1 - y2) > 0.15 * creux or not 0.25 <= (fond - x1) / large <= 0.75:
                continue
            if max(g.H[x1 + 1:x2]) > bord or min(g.B[x2:i]) < y2 - 0.5 * creux:
                continue
            m = [sum(g.C[q:q + tiers]) / tiers for q in (x1, x1 + tiers, x2 - tiers)]
            if m[1] < min(m[0], m[2]) and bord - m[1] >= 0.6 * creux:
                return {"cle": "tasse-anse", "points": [(x1, y1), (fond, g.B[fond]), (x2, y2)], "seuils": [bord] * 2,
                        "lignes": [[(x1, bord), (i, bord)]], "cible": bord + creux, "id": (x1, x2)}
    return None


def dessins(g, i, alts, sommets):
    """Les dessins en cours à la bougie i, petits et grands. Rend (confirmés aujourd'hui, encore en formation)."""
    faits, encours, pris = [], [], False
    for f in [f for alt in alts for f in retournements(g, i, alt)] + [drapeau(g, i, HAUSSE), drapeau(g, i, BAISSE), tasse(g, i, sommets)]:
        if not f:
            continue
        s, (hier, auj) = FIGURES[f["cle"]][1], f["seuils"]
        if s * g.C[i - 1] <= s * hier:                  # pas encore cassé hier
            if s * g.C[i] > s * auj:
                faits.append(f)
                pris = pris or f["cle"].startswith(("double", "triple", "ete"))
            else:
                encours.append({**f, "nom": FIGURES[f["cle"]][0], "sens": s})
    for alt in alts:
        c, jeu = couloir(g, i, alt), 0.1 * g.A[i - 1]
        if not c:
            continue
        sens = HAUSSE if g.C[i] > c["hauts"][1] + jeu else BAISSE if g.C[i] < c["bas"][1] - jeu else 0
        cle = SORTIES.get((c["forme"], sens))
        if not sens:
            encours.append({**c, "nom": FORMES[c["forme"]], "sens": 0})
        elif cle and not pris:                          # un double sommet cassé est aussi un rectangle cassé : on ne le compte qu'une fois
            faits.append({"cle": cle, "points": c["points"], "lignes": c["lignes"], "cible": g.C[i] + sens * c["hauteur"], "id": c["id"]})
    return faits, encours


# ---------------------------------------------------------------- niveaux, tendance, élan

def zones(g, i, recents, recul=150, contacts=3):
    """Les supports et résistances : des prix où le marché s'est arrêté au moins trois fois. [(prix, nombre de contacts)]"""
    a = g.A[i]
    points = sorted(y for _, x, y, _ in recents if i - x <= recul)
    groupes, k = [], 0
    while k < len(points):
        n = 1
        while k + n < len(points) and points[k + n] - points[k] <= 0.8 * a:
            n += 1
        if n >= contacts:
            groupes.append((sum(points[k:k + n]) / n, n))
            k += n
        else:
            k += 1
    return groupes


def niveaux(g, i, recents, alt, memoire):
    C, O, H, B, a, trouve = g.C, g.O, g.H, g.B, g.A[i], []
    if i < 25 or not a:
        return []

    def noter(cle, points, lignes=()):
        trouve.append({"cle": cle, "points": points, "lignes": [list(l) for l in lignes]})
    haut, bas = max(H[i - 20:i]), min(B[i - 20:i])
    for cle, vrai, prix in (("cassure-haute", C[i] > haut, haut), ("cassure-basse", C[i] < bas, bas)):
        if vrai and i - memoire.get(cle, -99) > 10:
            noter(cle, [(i, C[i])], [[(i - 20, prix), (i, prix)]])
            memoire["niveau " + cle] = (i, prix)
        if vrai:
            memoire[cle] = i
    for s, cle, origine in ((HAUSSE, "retest-haut", "cassure-haute"), (BAISSE, "retest-bas", "cassure-basse")):
        j, prix = memoire.get("niveau " + origine, (-99, 0))
        if 3 <= i - j <= 20:
            pointe = B[i] if s > 0 else H[i]
            if s * pointe <= s * prix + 0.25 * a and s * C[i] > max(s * prix, s * O[i]) and min(s * v for v in C[j:i]) >= s * prix - 0.5 * a:
                noter(cle, [(i, prix)], [[(j, prix), (i, prix)]])
                memoire["niveau " + origine] = (-99, 0)
    for prix, _ in zones(g, i, recents):
        if B[i] <= prix + 0.25 * a and C[i] > max(prix, O[i]) and C[i - 1] > prix - 0.25 * a and g.tendance(i - 1) < 0:
            cle = "rebond-support"
        elif H[i] >= prix - 0.25 * a and C[i] < min(prix, O[i]) and C[i - 1] < prix + 0.25 * a and g.tendance(i - 1) > 0:
            cle = "rejet-resistance"
        else:
            continue
        if i - memoire.get(cle, -99) > 5:
            noter(cle, [(i, prix)], [[(max(0, i - 60), prix), (i, prix)]])
            memoire[cle] = i
    for s, cle in ((HAUSSE, "fibo-haut"), (BAISSE, "fibo-bas")):
        q = alt if alt and alt[-1][2] == s else alt[:-1]            # du creux au sommet, puis le repli
        if len(q) < 2:
            continue
        (x0, y0, _), (x1, y1, _) = q[-2:]
        course = s * (y1 - y0)
        if course < 5 * a or not 3 <= i - x1 <= 40 or memoire.get(cle) == x1:
            continue
        creux = min(s * (B[k] if s > 0 else H[k]) for k in range(x1 + 1, i + 1))
        rendu = (s * y1 - creux) / course
        if 0.5 <= rendu <= 0.65 and s * C[i] > s * (H[i - 1] if s > 0 else B[i - 1]) and s * C[i] > s * O[i]:
            noter(cle, [(x0, y0), (x1, y1), (i, C[i])], [[(x0, y0), (x1, y1)]])
            memoire[cle] = x1
    if g.bandes[i - 1] and i >= 145:
        serre = min(g.bandes[k][2] for k in range(i - 5, i))
        if serre <= min(g.bandes[k][2] for k in range(i - 125, i - 5)):
            for cle, vrai in (("compression-haut", C[i] > g.bandes[i][0]), ("compression-bas", C[i] < g.bandes[i][1])):
                if vrai and i - memoire.get("compression", -99) > 10:
                    noter(cle, [(i, C[i])])
                    memoire["compression"] = i
    if g.S200[i - 1] is not None:
        avant, apres = g.S50[i - 1] - g.S200[i - 1], g.S50[i] - g.S200[i]
        if avant <= 0 < apres or apres < 0 <= avant:
            noter("croix-doree" if apres > 0 else "croix-mort", [(i, g.S50[i])])
    if i >= 40:
        avant, apres = g.M[i - 1] - g.MS[i - 1], g.M[i] - g.MS[i]
        if avant <= 0 < apres and g.M[i] < 0:
            noter("macd-haut", [(i, B[i])])
        if avant >= 0 > apres and g.M[i] > 0:
            noter("macd-bas", [(i, H[i])])
    if g.R[i - 1] < 30 <= g.R[i]:
        noter("sortie-survente", [(i, B[i])])
    if g.R[i - 1] > 70 >= g.R[i]:
        noter("sortie-surachat", [(i, H[i])])
    for s, cle in ((BAISSE, "divergence-haussiere"), (HAUSSE, "divergence-baissiere")):
        p = [(d, x, y) for d, x, y, t in recents if t == s][-2:]
        if len(p) == 2 and p[1][0] == i and 5 <= p[1][1] - p[0][1] <= 60:
            (_, x1, y1), (_, x2, y2) = p
            if s * (y2 - y1) > 0 and s * (g.R[x2] - g.R[x1]) < -3 and (g.R[x1] > 60 if s > 0 else g.R[x1] < 40):
                noter(cle, [(x1, y1), (x2, y2)], [[(x1, y1), (x2, y2)]])
    return trouve


# ---------------------------------------------------------------- la lecture complète

def lire(bougies, echelle=1.0, chandeliers=True):
    """Relit tout le graphique bougie par bougie, sans jamais regarder la suivante.
    Rend le graphique (avec `encours`, les dessins en formation, et `zones`, à la dernière bougie) et les figures confirmées."""
    g = Graphique(bougies, echelle)
    trouvees, vues, memoire, recents, alts, kp, kt = [], {}, {}, [], [[], []], 0, [0, 0]
    g.encours, g.zones = [], []
    for i in range(len(bougies)):
        while kp < len(g.pivots) and g.pivots[kp][0] <= i:
            recents.append(g.pivots[kp])
            kp += 1
        for q, tours in enumerate(g.tours):
            while kt[q] < len(tours) and tours[kt[q]][0] <= i:
                alts[q] = alts[q][-7:] + [tours[kt[q]][1:]]
                kt[q] += 1
        if i < 30:
            continue
        recents = [p for p in recents if i - p[1] <= 170]
        faits, g.encours = dessins(g, i, alts, [(x, y) for _, x, y, s in recents if s > 0])
        lot = faits + niveaux(g, i, recents, alts[1], memoire) + (bougies_du_jour(g, i) if chandeliers else [])
        for f in lot:
            dessin = f.pop("id", None)                  # un même dessin n'est annoncé qu'une fois, même vu en petit et en grand
            if dessin:
                if (f["cle"], dessin) in vues or i - vues.get(f["cle"], -99) <= 5:
                    continue
                vues[f["cle"]] = vues[f["cle"], dessin] = i
            trouvees.append({**f, "i": i, "sens": FIGURES[f["cle"]][1]})
    if len(bougies) > 30:
        g.zones = zones(g, len(bougies) - 1, recents)
    return g, trouvees
