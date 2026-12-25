"""Un portefeuille FICTIF. Aucun ordre réel ne part d'ici : il n'y a ni clé, ni connexion à un compte.

Le test du passé et le suivi quotidien utilisent tous les deux ce fichier,
donc ils comptent les frais exactement de la même façon.
"""


class Portefeuille:
    def __init__(self, euros, avoirs=None, parts=None, frais=0.0, ordres=0):
        self.euros = euros
        self.avoirs = dict(avoirs or {})    # quantité de chaque crypto
        self.parts = dict(parts or {})      # dernière part visée pour chaque crypto (0 à 1)
        self.frais = frais                  # total des frais et du glissement payés
        self.ordres = ordres

    def valeur(self, prix):
        return self.euros + sum(q * prix[nom] for nom, q in self.avoirs.items())

    def viser(self, parts, prix, reglages):
        """Passe les ordres fictifs qui amènent chaque crypto à sa part. Rend la liste des ordres.

        Un ordre part seulement quand la part visée change, pas à chaque mouvement du prix.
        Les frais et le glissement (prix obtenu un peu moins bon que le prix affiché) sont déduits.
        On vend d'abord, on achète ensuite avec les euros disponibles.
        """
        total = self.valeur(prix)
        ecarts = {}
        for nom in {**self.parts, **parts}:
            part = parts.get(nom, 0.0)
            if abs(part - self.parts.get(nom, 0.0)) > 1e-9:
                ecarts[nom] = part * total - self.avoirs.get(nom, 0.0) * prix[nom]
        frais, ordres = reglages["frais"], []

        for nom, ecart in ecarts.items():
            if ecart >= 0 and parts.get(nom, 0.0) > 0:
                continue
            possede = self.avoirs.get(nom, 0.0)
            quantite = possede if parts.get(nom, 0.0) <= 0 else min(-ecart / prix[nom], possede)
            montant = quantite * prix[nom]
            recu = montant * (1 - glissement(nom, reglages)) * (1 - frais)
            self.avoirs[nom] = possede - quantite
            self.euros += recu
            ordres.append({"sens": "vente", "crypto": nom, "montant": montant, "cout": montant - recu})

        achats = {nom: e for nom, e in ecarts.items() if e > 0 and parts.get(nom, 0.0) > 0}
        besoin = sum(achats.values())
        reduction = min(1.0, self.euros / besoin) if besoin > 0 else 0.0
        for nom, ecart in achats.items():
            montant = min(ecart * reduction, self.euros)
            obtenu = montant * (1 - frais) / (prix[nom] * (1 + glissement(nom, reglages)))
            self.avoirs[nom] = self.avoirs.get(nom, 0.0) + obtenu
            self.euros -= montant
            ordres.append({"sens": "achat", "crypto": nom, "montant": montant, "cout": montant - obtenu * prix[nom]})

        self.parts = {nom: p for nom, p in parts.items() if p > 0}
        self.avoirs = {nom: q for nom, q in self.avoirs.items() if q > 0}
        ordres = [o for o in ordres if o["montant"] >= 0.01]
        self.frais += sum(o["cout"] for o in ordres)
        self.ordres += len(ordres)
        return ordres


def glissement(nom, reglages):
    """Les altcoins s'échangent moins : on y perd un peu plus entre le prix affiché et le prix obtenu."""
    return reglages["glissement"] if nom in ("BTC", "ETH") else reglages["glissement_altcoins"]
