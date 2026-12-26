"""Les prix en euros : bitcoin (historique depuis 2013) et altcoins.

Sources publiques, sans compte ni clé. Bitcoin : Kraken d'abord, Bitvavo sinon.
Altcoins : Bitvavo, qui en cote plusieurs centaines en euros.
Une « clôture » est le prix à minuit UTC (1 h du matin en France l'hiver, 2 h l'été).
Les jours sont numérotés depuis le 1er janvier 1970.
"""
import csv
import json
import math
import os
import statistics
import time
import urllib.request
from datetime import date
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent.parent
FICHIER = DOSSIER / "donnees" / "btc_eur.csv"
ALTCOINS = DOSSIER / "donnees" / "altcoins_eur.csv"
LISTES = DOSSIER / "donnees" / "listes-du-passe.json"
ORIGINE = date(1970, 1, 1).toordinal()

# Ni monnaies calées sur l'euro ou le dollar, ni or, ni copies du bitcoin ou de l'ether.
ECARTES = {"BTC", "USDT", "USDC", "EURC", "EUROP", "EURT", "EURS", "EURCV", "EURR", "DAI", "USDE", "USDS", "FDUSD", "PYUSD", "TUSD",
           "USDP", "USDG", "RLUSD", "USD1", "USDCV", "USDQ", "EURQ", "EURE", "EURI", "PAXG", "XAUT", "WBTC", "CBBTC", "TBTC",
           "WETH", "STETH", "WSTETH", "CBETH", "RETH", "WEETH", "WBETH"}


class ErreurDonnees(Exception):
    """Prix absents ou louches : dans ce cas le bot ne décide rien."""


def en_date(jour):
    return date.fromordinal(ORIGINE + int(jour))


def numero(texte):
    return date.fromisoformat(texte).toordinal() - ORIGINE


def aujourdhui():
    """Le jour en cours, en heure universelle."""
    return int(time.time() // 86400)


def _telecharger(url):
    demande = urllib.request.Request(url, headers={"User-Agent": "bot-crypto-perso"})
    with urllib.request.urlopen(demande, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


# ---------------------------------------------------------------- bitcoin

def lire():
    with open(FICHIER, encoding="utf-8", newline="") as f:
        return {numero(l["date"]): float(l["cloture_eur"]) for l in csv.DictReader(f)}


def ecrire(histo):
    """Écrit à côté puis remplace d'un coup : une coupure de courant n'abîme pas le fichier."""
    brouillon = FICHIER.with_suffix(".tmp")
    with open(brouillon, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "cloture_eur"])
        w.writerows((en_date(j).isoformat(), f"{histo[j]:.2f}") for j in sorted(histo))
    os.replace(brouillon, FICHIER)


def _kraken():
    """720 derniers jours + le jour en cours."""
    d = _telecharger("https://api.kraken.com/0/public/OHLC?pair=XBTEUR&interval=1440")
    if d.get("error"):
        raise ErreurDonnees(", ".join(d["error"]))
    lignes = next(v for k, v in d["result"].items() if k != "last")
    return [(int(b[0]) // 86400, float(b[4])) for b in lignes]


def _bitvavo():
    return [(j, p) for j, p, _ in bougies("BTC")]


SOURCES = {"Kraken": _kraken, "Bitvavo": _bitvavo}


def _fusionner(histo, lignes, en_cours):
    """Ajoute les jours terminés à l'historique, après contrôle."""
    if len(lignes) < 2 or not all(math.isfinite(p) and p > 0 for _, p in lignes):
        raise ErreurDonnees("prix illisibles")
    if lignes[-1][0] > en_cours:
        raise ErreurDonnees("l'horloge de l'ordinateur retarde, remets-la à l'heure")
    finis = {j: p for j, p in lignes if j < en_cours}
    if not finis or max(finis) < en_cours - 1:
        raise ErreurDonnees("il manque la clôture d'hier (ou l'horloge de l'ordinateur avance)")
    communs = [abs(p / histo[j] - 1) for j, p in finis.items() if j in histo]
    if communs and statistics.median(communs) > 0.03:
        raise ErreurDonnees("les prix reçus ne collent pas avec l'historique")
    fusion = {j: p for j, p in {**histo, **finis}.items() if j < en_cours}
    if max(fusion) - min(fusion) + 1 != len(fusion):
        raise ErreurDonnees("il manque des jours dans l'historique")
    return fusion


def mettre_a_jour():
    """Bitcoin : rend (jours, clôtures, prix en ce moment, nom de la source)."""
    histo, en_cours, echecs = lire(), aujourdhui(), []
    for nom, source in SOURCES.items():
        try:
            lignes = source()
            fusion = _fusionner(histo, lignes, en_cours)
        except Exception as e:      # réseau coupé, site en panne, format changé...
            echecs.append(f"{nom} : {e}")
            continue
        if fusion != histo:
            ecrire(fusion)
        jours = sorted(fusion)
        return jours, [fusion[j] for j in jours], lignes[-1][1], nom
    raise ErreurDonnees("Pas de prix fiables pour l'instant. " + " / ".join(echecs))


# ---------------------------------------------------------------- altcoins

def bougies(symbole, limite=1440):
    """[(jour, clôture, volume échangé en euros)], du plus ancien au plus récent."""
    d = _telecharger(f"https://api.bitvavo.com/v2/{symbole}-EUR/candles?interval=1d&limit={limite}")
    return sorted((int(b[0]) // 86_400_000, float(b[4]), float(b[5]) * float(b[4])) for b in d)


def chandelles(symbole, limite=500):
    """Pour lire le graphique : [[jour, ouverture, plus haut, plus bas, clôture]], jours terminés seulement."""
    d = _telecharger(f"https://api.bitvavo.com/v2/{symbole}-EUR/candles?interval=1d&limit={limite}")
    lignes = {int(b[0]) // 86_400_000: [float(v) for v in b[1:5]] for b in d if int(b[0]) // 86_400_000 < aujourdhui()}
    if not lignes or not all(math.isfinite(v) and v > 0 for x in lignes.values() for v in x):
        raise ErreurDonnees(f"{symbole} : bougies illisibles")
    sortie = []
    for j in range(min(lignes), max(lignes) + 1):
        sortie.append([j, *lignes.get(j, [sortie[-1][4]] * 4 if sortie else [])])       # jour sans échange : bougie plate
    return sortie


def _nettoyer(symbole, lignes, en_cours):
    """Sépare les jours terminés du prix en ce moment. Un jour sans échange reprend la clôture de la veille."""
    if not lignes or not all(math.isfinite(p) and p > 0 for _, p, _ in lignes):
        raise ErreurDonnees(f"{symbole} : prix illisibles")
    finis = {j: p for j, p, _ in lignes if j < en_cours}
    if not finis or max(finis) < en_cours - 3:
        raise ErreurDonnees(f"{symbole} : pas de prix récent")
    jours, prix = list(range(min(finis), en_cours)), []
    for j in jours:
        prix.append(finis.get(j, prix[-1] if prix else None))
    return prix, lignes[-1][1]


def altcoin(symbole):
    """Clôtures jusqu'à hier et prix en ce moment."""
    try:
        return _nettoyer(symbole, bougies(symbole), aujourdhui())
    except ErreurDonnees:
        raise
    except Exception as e:
        raise ErreurDonnees(f"{symbole} : prix introuvables ({e})")


def _rendements(prix):
    return [math.log(b / a) for a, b in zip(prix, prix[1:])]


def _copie(a, b):
    """Vrai si deux cryptos bougent exactement pareil (jeton adossé au bitcoin, ether « emballé »...)."""
    n = min(len(a), len(b), 90)
    return n >= 60 and statistics.correlation(a[-n:], b[-n:]) > 0.97


def choisir_altcoins(nombre, prix_btc):
    """Les altcoins les plus échangés en euros sur 30 jours, avec au moins 200 jours d'historique."""
    en_cours = aujourdhui()
    try:
        marches = _telecharger("https://api.bitvavo.com/v2/ticker/24h")
    except Exception as e:
        raise ErreurDonnees(f"la liste des cryptos est introuvable ({e})")
    volumes = {}
    for m in marches:
        nom, _, monnaie = m["market"].partition("-")
        if monnaie == "EUR" and nom not in ECARTES and m.get("volumeQuote"):
            volumes[nom] = float(m["volumeQuote"])
    candidats = sorted(volumes, key=volumes.get, reverse=True)[:40]

    retenus, series = [], {"BTC": _rendements(prix_btc[-91:])}
    for nom in candidats:
        try:
            lignes = bougies(nom, 260)
            prix, _ = _nettoyer(nom, lignes, en_cours)
        except Exception:
            continue                            # une crypto illisible n'empêche pas d'étudier les autres
        r = _rendements(prix[-91:])
        if len(prix) < 200 or statistics.stdev(r) * math.sqrt(365) < 0.25:
            continue                            # trop récente, ou calée sur une monnaie
        mois = [v for j, _, v in lignes if en_cours - 30 <= j < en_cours]
        retenus.append((statistics.median(mois) if mois else 0.0, nom))
        series[nom] = r
    liste = []
    for _, nom in sorted(retenus, reverse=True):
        if len(liste) < nombre and not any(_copie(series[nom], series[a]) for a in ["BTC", *liste]):
            liste.append(nom)
    if len(liste) < nombre:
        raise ErreurDonnees("pas assez d'altcoins lisibles pour faire la liste")
    return liste


def altcoins_du_passe():
    """Pour le test du passé : {crypto: {jour: clôture}} et {mois: [cryptos les plus échangées ce mois-là]}."""
    series = {}
    with open(ALTCOINS, encoding="utf-8", newline="") as f:
        for l in csv.DictReader(f):
            j = numero(l.pop("date"))
            for nom, v in l.items():
                if v:
                    series.setdefault(nom, {})[j] = float(v)
    return series, json.loads(LISTES.read_text(encoding="utf-8"))
