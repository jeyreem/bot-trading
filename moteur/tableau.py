"""Fabrique ce que tu regardes : le tableau de bord (une page HTML), et en ligne le README et le fichier pour la veille."""
import base64
import json
import math
import os
from datetime import date
from pathlib import Path

from . import donnees, figures
from .passe import pire_chute

ICI = Path(__file__).resolve().parent
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre")
COURTS = ("janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc.")
NOMS = {"bot": "Le bot", "btc": "Bitcoin seul", "garder": "Garder ses bitcoins"}
CRYPTOS = {"BTC": "Bitcoin", "ETH": "Ether", "SOL": "Solana", "DOGE": "Dogecoin", "ADA": "Cardano", "LINK": "Chainlink",
           "LTC": "Litecoin", "BCH": "Bitcoin Cash", "AVAX": "Avalanche", "DOT": "Polkadot", "TRX": "Tron", "XLM": "Stellar",
           "HBAR": "Hedera", "SUI": "Sui", "NEAR": "Near", "HYPE": "Hyperliquid", "ONDO": "Ondo", "ENA": "Ethena",
           "PEPE": "Pepe", "SHIB": "Shiba Inu", "UNI": "Uniswap", "AAVE": "Aave", "TON": "Toncoin", "FET": "Fetch.ai",
           "ALGO": "Algorand", "XMR": "Monero", "ZEC": "Zcash", "ETC": "Ethereum Classic", "POL": "Polygon", "TAO": "Bittensor"}


# ---------------------------------------------------------------- écriture des nombres et des dates

def date_fr(d, annee=True, court=False):
    jour = "1er" if d.day == 1 else str(d.day)
    return f"{jour} {(COURTS if court else MOIS)[d.month - 1]}" + (f" {d.year}" if annee else "")


def euros(v):
    return f"{v:,.0f}".replace(",", "\u202f") + "\u00a0€"


def cours_fr(v):
    """Un prix, avec quatre chiffres utiles pour les cryptos qui valent moins d'un euro."""
    if v >= 1000:
        return euros(v)
    decimales = 2 if v >= 1 else 3 - math.floor(math.log10(v))
    return f"{v:.{decimales}f}".replace(".", ",") + "\u00a0€"


def pourcent(v, decimales=0):
    return f"{v * 100:.{decimales}f}".replace(".", ",").replace("-", "−") + "\u00a0%"


def espaces(texte):
    """Les espaces insécables de la typographie française, pour ne pas couper une ligne avant « : » ou « » »."""
    for a, b in ((" :", "\u00a0:"), (" ;", "\u00a0;"), ("« ", "«\u00a0"), (" »", "\u00a0»"), ("1er ", "1er\u00a0")):
        texte = texte.replace(a, b)
    return texte


def nom_de(symbole):
    return CRYPTOS.get(symbole, symbole)


def liste_fr(mots):
    mots = list(mots)
    return mots[0] if len(mots) == 1 else ", ".join(mots[:-1]) + " et " + mots[-1]


# ---------------------------------------------------------------- les phrases

def phrase(portefeuille, ordres):
    """La décision du jour en une phrase."""
    detenues = [n for n in portefeuille.avoirs]
    achats = [nom_de(o["crypto"]) for o in ordres if o["sens"] == "achat"]
    ventes = [nom_de(o["crypto"]) for o in ordres if o["sens"] == "vente"]
    if not ordres:
        if not detenues:
            return "Le bot reste en euros."
        return "Le bot garde du bitcoin." if detenues == ["BTC"] else f"Le bot garde {len(detenues)} crypto{'s' if len(detenues) > 1 else ''}."
    if not detenues:
        return "Le bot repasse tout en euros."
    if achats and ventes:
        return f"Le bot passe {len(ordres)} ordres."
    verbe, noms = ("achète", achats) if achats else ("vend", ventes)
    return f"Le bot {verbe} {len(noms)} cryptos." if len(noms) > 2 else f"Le bot {verbe} {liste_fr(noms)}."


def decision(ordres, portefeuille, cours):
    """La même chose en détail, pour le journal."""
    if not ordres:
        en_crypto = 1 - portefeuille.euros / portefeuille.valeur(cours)
        return "Rien à faire, tout en euros" if en_crypto < 0.0005 else f"Rien à faire, {pourcent(en_crypto)} en crypto"
    lots = []
    for sens, titre in (("vente", "Vente"), ("achat", "Achat")):
        lot = [f"{nom_de(o['crypto'])} {euros(o['montant'])}" for o in ordres if o["sens"] == sens]
        if lot:
            lots.append(f"{titre} : {', '.join(lot)}")
    return ". ".join(lots)


def pourquoi(jour, cloture, voyants, reglages):
    allumes, total = sum(v["oui"] for v in voyants), len(voyants)
    debut = f"Le {date_fr(jour, annee=False)}, le bitcoin a clôturé à {euros(cloture)}. "
    coeur = pourcent(reglages["part_btc"])
    if allumes == 0:
        return debut + "Aucun de ses voyants n'est allumé : rien en bitcoin, et pas d'altcoins non plus."
    if allumes == total:
        return debut + f"Tous ses voyants sont allumés : {coeur} du portefeuille en bitcoin, et feu vert pour les altcoins."
    return debut + (f"{allumes} voyant{'s' if allumes > 1 else ''} sur {total} : {pourcent(reglages['part_btc'] * allumes / total)} du portefeuille "
                    "en bitcoin. Les altcoins attendent que tous ses voyants soient allumés.")


def texte_passe(passe):
    """Le résumé chiffré du test du passé, calculé à partir des résultats (rien n'est écrit en dur)."""
    recent, long = passe["periodes"]["2022-01-01"], passe["periodes"]["2016-01-01"]
    annees = passe["annees"]
    resume = (f"1\u202f000\u00a0€ placés début 2022, frais compris : {euros(recent['bot']['arrivee'])} avec le bot, "
              f"{euros(recent['btc']['arrivee'])} avec la même règle sur le bitcoin seul, "
              f"{euros(recent['garder']['arrivee'])} en gardant ses bitcoins.")
    perdues = [a for a in annees["bot"] if annees["bot"][a] < annees["btc"][a]]
    limites = (f"Avec les altcoins, le bot a fait moins bien que le bitcoin seul {len(perdues)} années sur {len(annees['bot'])} "
               f"({liste_fr(perdues)}). " if perdues else "")
    limites += (f"Au pire moment depuis 2016, il était {pourcent(-long['bot']['pire_chute'])} sous son sommet "
                f"({pourcent(-long['btc']['pire_chute'])} avec le bitcoin seul, {pourcent(-long['garder']['pire_chute'])} en gardant).")
    h = long["bot"]["hasard"]
    hasard = (f"Avec les mêmes achats et ventes placés à des dates au hasard, on aurait fait aussi bien {max(1, h):.0f} fois sur 100. "
              + ("C'est encourageant, pas une preuve : le passé ne promet rien." if h < 10
                 else "Le résultat peut donc très bien n'être que de la chance."))
    return resume, limites, hasard


# ---------------------------------------------------------------- le contenu du tableau de bord

def contenu(etat, reglages, portefeuilles, series, cours, prix, jours, alertes, source, maintenant, passe):
    en_date = lambda t: date.fromisoformat(t)
    bot, total = portefeuilles["bot"], portefeuilles["bot"].valeur(cours)
    cloture = {"BTC": prix[-1], **{n: s[-1] for n, s in series.items() if s}}
    fiches = etat["fiches"]
    cryptos = []
    for nom in dict.fromkeys([*fiches, *bot.avoirs]):
        f = fiches.get(nom, {"voyants": [], "part": 0.0})
        cryptos.append({
            "nom": nom_de(nom), "symbole": nom, "voyants": f["voyants"], "cours": cours_fr(cours[nom]),
            "jour": cours[nom] / cloture[nom] - 1 if nom in cloture else None,
            "valeur": bot.avoirs.get(nom, 0.0) * cours[nom], "part": bot.avoirs.get(nom, 0.0) * cours[nom] / total,
            "alerte": nom in alertes})
    historique = etat["historique"]
    page = {
        "phrase": etat["phrase"],
        "pourquoi": pourquoi(donnees.en_date(jours[-1]), prix[-1], fiches["BTC"]["voyants"], reglages),
        "voyants": fiches["BTC"]["voyants"],
        "cryptos": cryptos,
        "euros": bot.euros,
        "liste": (f"Les {len(etat['liste']['altcoins'])} altcoins les plus échangés en euros ce mois-ci. La liste est refaite tous les 1ers du mois."
                  if etat["liste"]["altcoins"] else ""),
        "alertes": [{"nom": nom_de(n), "raison": a["raison"], "jour": date_fr(en_date(a["jour"]), annee=False),
                     "fin": date_fr(en_date(a["fin"]), annee=False)} for n, a in alertes.items()],
        "capital": etat["capital"],
        "depart": (f"Chacun a démarré avec {euros(etat['capital'])} fictifs le {date_fr(en_date(etat['debut']))}. "
                   "« Bitcoin seul » suit la même règle, sans altcoins."),
        "portefeuilles": {n: {"valeur": historique[-1]["valeurs"][k], "ordres": p.ordres}
                          for k, (n, p) in enumerate(portefeuilles.items())},
        "historique": [{"jour": date_fr(en_date(h["date"]), court=True), "valeurs": h["valeurs"]} for h in historique],
        "journal": [{"jour": date_fr(en_date(h["date"]), court=True), "prix": h["prix"], "decision": h["decision"],
                     "valeur": h["valeurs"][0]} for h in reversed(historique[-30:])],
        "pied": (f"Prix : {source} pour le bitcoin, Bitvavo pour les altcoins, clôture à minuit UTC. Frais simulés : "
                 f"{pourcent(reglages['frais'], 2)} par ordre, plus {pourcent(reglages['glissement'], 2)} de glissement "
                 f"({pourcent(reglages['glissement_altcoins'], 2)} pour les altcoins, sauf l'ether). "
                 f"Mis à jour le {date_fr(maintenant.date())} à {maintenant.hour} h {maintenant.minute:02d}."),
        "essai": essai(etat, cours),
        "passe": None,
    }
    if passe:
        resume, limites, hasard = texte_passe(passe)
        if {**passe["reglages"], "capital": 0} != {**reglages, "capital": 0}:
            hasard += " Attention : ce test date d'avant tes derniers réglages, relance TESTER-LE-PASSE."
        page["passe"] = {"annees": passe["annees"], "resume": resume, "limites": limites, "hasard": hasard}
    return page


def essai(etat, cours):
    """L'essai en cours, comparé au bot depuis le même jour."""
    e = etat["essai"]
    jours, p = e["jours"], e["portefeuille"]
    debut = date.fromisoformat(e["debut"])
    fin = date(debut.year + (debut.month + 2) // 12, (debut.month + 2) % 12 + 1, min(debut.day, 28))
    differents = sum(j["different"] for j in jours)
    en_cours = p["euros"] + p["avoirs"].get("BTC", 0.0) * cours["BTC"]
    bot = etat["portefeuilles"]["bot"]
    lignes = [["Le bot", bot["euros"] + sum(q * cours[n] for n, q in bot["avoirs"].items()), pire_chute([j["bot"] for j in jours])],
              ["L'essai", en_cours, pire_chute([j["essai"] for j in jours])]]
    return {"texte": (f"Une idée de ton dot : garder la même somme investie que le bot, mais tout en bitcoin. Commencé le {date_fr(debut)} avec "
                      f"{euros(e['capital'])} fictifs, sans rien changer au bot."),
            "lignes": lignes,
            "suivi": (f"{differents} jour{'s' if differents > 1 else ''} sur 30 où les deux portefeuilles sont différents. "
                      f"Verdict au plus tôt le {date_fr(fin)}, et pas avant ces 30 jours. "
                      "L'idée est abandonnée si elle finit plus bas que le bot, ou si sa pire chute est plus grande.")}


def _modele(nom, **textes):
    """Remplit un modèle de page : les polices, puis chaque __NOM__."""
    html = (ICI / nom).read_text(encoding="utf-8")
    for repere, fichier in (("__POLICE_NORMALE__", "b612-normal.woff2"), ("__POLICE_GRASSE__", "b612-gras.woff2")):
        html = html.replace(repere, base64.b64encode((ICI / fichier).read_bytes()).decode())
    for repere, texte in textes.items():
        html = html.replace(f"__{repere}__", texte.replace("</", "<\\/"))
    return html


def ecrire(destination, page):
    destination.write_text(_modele("tableau.html", DONNEES=espaces(json.dumps(page, ensure_ascii=False))), encoding="utf-8")


def ecrire_direct(destination, reglages, altcoins):
    """La page du direct : elle va chercher les prix toute seule. On lui donne la liste des cryptos, les frais et trois journées à rejouer."""
    page = {"capital": reglages["capital"], "mise": reglages["capital"] / 10, "frais": round(reglages["frais"] * 100, 4),
            "cryptos": [[s, nom_de(s)] for s in ["BTC", *altcoins][:9]]}
    destination.write_text(_modele("direct.html", REGLAGES=json.dumps(page, ensure_ascii=False),
                                   JOURNEES=(ICI.parent / "donnees" / "journees.json").read_text(encoding="utf-8")), encoding="utf-8")


def ecrire_lecture(destination, altcoins, etat, passe):
    """La page qui lit les graphiques. Elle prend les prix en direct ; on lui laisse les bougies d'un jour pour le cas où ils ne répondent pas."""
    cryptos, bougies = ["BTC", *altcoins][:9], {}
    for s in cryptos:
        try:
            b = donnees.chandelles(s)
        except Exception:                       # la page s'en passera : elle ira les chercher en direct
            continue
        if b:
            bougies[s] = [b[0][0], [[float(f"{v:.7g}") for v in x[1:]] for x in b]]
    voyants = {n: [sum(x["oui"] for x in f["voyants"]), len(f["voyants"])] for n, f in etat.get("fiches", {}).items() if n in cryptos and f.get("voyants")}
    depuis_2022 = passe["periodes"]["2022-01-01"] if passe else {}
    page = {"cryptos": [[s, nom_de(s)] for s in cryptos], "bot": voyants, "bougies": bougies,
            "passe": {n: round(depuis_2022[n]["arrivee"]) for n in ("bot", "garder") if n in depuis_2022}}
    destination.write_text(_modele("lecture.html", REGLAGES=json.dumps(page, ensure_ascii=False),
                                   FIGURES=json.dumps([[c, *f] for c, f in figures.FIGURES.items()], ensure_ascii=False),
                                   BILAN=(ICI.parent / "donnees" / "bilan-figures.json").read_text(encoding="utf-8")), encoding="utf-8")


# ---------------------------------------------------------------- en ligne : pour l'agent de veille et pour GitHub

def pour_la_veille(etat, portefeuilles, alertes):
    return {
        "decision": etat["phrase"],
        "date_de_la_decision": etat["historique"][-1]["date"],
        "a_surveiller": [{"symbole": n, "nom": nom_de(n)} for n in dict.fromkeys([*etat["liste"]["altcoins"], *portefeuilles["bot"].avoirs]) if n != "BTC"],
        "detenues": list(portefeuilles["bot"].avoirs),
        "alertes_en_cours": {n: {"raison": a["raison"], "jusqu_au": a["fin"]} for n, a in alertes.items()},
        "consignes": "veille/CONSIGNES.md",
    }


def lisezmoi(etat, portefeuilles, cours, alertes, maintenant):
    """La page d'accueil du dépôt GitHub."""
    net = lambda t: t.replace("|", "/").replace("<", "").replace(">", "").replace("`", "")
    bot = portefeuilles["bot"]
    lignes = [f"# {etat['phrase']}", "", f"Bot crypto en argent fictif. Point du {date_fr(maintenant.date())} à {maintenant.hour} h {maintenant.minute:02d}, "
              "heure de Paris.", ""]
    depot = os.environ.get("GITHUB_REPOSITORY", "")
    if "/" in depot:
        proprietaire, nom = depot.split("/", 1)
        lignes += [f"**[Ouvrir le tableau de bord](https://{proprietaire.lower()}.github.io/{nom}/)**, remis à jour toutes les heures.", ""]
    lignes += ["| Crypto | Voyants | En portefeuille |", "|---|---|---:|"]
    for nom in dict.fromkeys([*etat["fiches"], *bot.avoirs]):
        v = etat["fiches"].get(nom, {}).get("voyants", [])
        bloquee = " (bloquée par la veille)" if nom in alertes else ""
        lignes.append(f"| {nom_de(nom)}{bloquee} | {sum(x['oui'] for x in v)} sur {len(v)} | {euros(bot.avoirs.get(nom, 0.0) * cours[nom])} |")
    lignes += [f"| Euros | | {euros(bot.euros)} |", "", "| Portefeuille fictif | Valeur | Ordres |", "|---|---:|---:|"]
    lignes += [f"| {NOMS[n]} | {euros(p.valeur(cours))} | {p.ordres} |" for n, p in portefeuilles.items()]
    if alertes:
        lignes += ["", "## Alertes de la veille", ""]
        lignes += [f"- **{nom_de(n)}**, bloquée jusqu'au {date_fr(date.fromisoformat(a['fin']))} : {net(a['raison'])}" for n, a in alertes.items()]
    lignes += ["", "Aucun ordre réel ne part d'ici, et ce n'est pas un conseil en investissement. "
               "Le fonctionnement est expliqué dans [LISEZMOI.txt](LISEZMOI.txt)."]
    return espaces("\n".join(lignes)) + "\n"
