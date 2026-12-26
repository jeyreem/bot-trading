"""Bot crypto, en argent fictif : il décide, il note, il ne passe aucun ordre réel.

    python bot.py         fait le point du jour et ouvre le tableau de bord
    python bot.py direct  ouvre le direct : des trades rapides, fictifs, sur les prix à la seconde
    python bot.py test    rejoue le passé avec les réglages actuels (quelques secondes)
    python bot.py auto    active ou coupe le lancement à l'ouverture de Windows
    python bot.py nuage   la ronde faite par GitHub toutes les heures
"""
import csv
import json
import os
import re
import sys
import time
import traceback
import urllib.request
import webbrowser
from datetime import datetime, timedelta, timezone
from pathlib import Path

from moteur import donnees, passe, strategies, tableau
from moteur.portefeuille import Portefeuille

ICI = Path(__file__).resolve().parent
JOURNAL = ICI / "journal"
ETAT = JOURNAL / "etat.json"
RESULTATS = ICI / "donnees" / "test-du-passe.json"
VEILLE = ICI / "veille"
PAGE = ICI / "tableau-de-bord.html"
DIRECT = ICI / "direct.html"
LECTURE = ICI / "lecture.html"
NUAGE = ICI / "page"
LISEZMOI = ICI / "README.md"

NOMS = ("bot", "btc", "garder")                 # les trois portefeuilles fictifs
VERSION = 2
ALTCOINS_DU_DIRECT = ["ETH", "SOL", "XRP", "HYPE", "ADA"]     # tant que le bot n'a pas encore fait sa liste
DUREE_ALERTE = 30                               # jours pendant lesquels une alerte bloque une crypto


class ErreurReglages(Exception):
    pass


def dire(texte="", **options):
    """Affiche dans la fenêtre noire, avec des caractères que toutes les consoles Windows connaissent."""
    for a, b in (("\u202f", " "), ("\u00a0", " "), ("−", "-")):
        texte = texte.replace(a, b)
    print(texte, **options)


# ---------------------------------------------------------------- fichiers

def lire_reglages():
    try:
        r = json.loads((ICI / "reglages.json").read_text(encoding="utf-8-sig"))
        cent = lambda nom: float(r[nom]) / 100
        reglages = {
            "capital": float(r["capital_fictif_euros"]),
            "altcoins": int(r["nombre_altcoins"]),
            "part_btc": cent("part_bitcoin_pourcent"),
            "frais": cent("frais_par_ordre_pourcent"),
            "glissement": cent("glissement_pourcent"),
            "glissement_altcoins": cent("glissement_altcoins_pourcent"),
            "moyennes": [int(n) for n in r["moyennes_en_jours"]],
            "marge": cent("marge_pourcent"),
        }
        discord = os.environ.get("ALERTE_DISCORD") or str(r.get("alerte_discord") or "")
        en_ligne = str(r.get("page_en_ligne") or "").strip()
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise ErreurReglages(f"reglages.json est illisible ({e}). Vérifie les virgules et les guillemets.")
    x = reglages
    correct = (x["capital"] > 0 and 0 <= x["altcoins"] <= 10 and 0 <= x["part_btc"] <= 1
               and all(0 <= x[n] < 0.1 for n in ("frais", "glissement", "glissement_altcoins"))
               and x["moyennes"] and all(2 <= n <= 365 for n in x["moyennes"])
               and 0 <= x["marge"] < 0.5)
    if not correct:
        raise ErreurReglages("Une valeur de reglages.json n'a pas de sens (négative, ou beaucoup trop grande).")
    discord = discord.strip()
    if discord and not discord.startswith(("https://discord.com/api/webhooks/", "https://discordapp.com/api/webhooks/")):
        raise ErreurReglages("alerte_discord doit être une adresse de webhook Discord (https://discord.com/api/webhooks/...).")
    if en_ligne and not en_ligne.startswith("https://"):
        raise ErreurReglages("page_en_ligne doit commencer par https://")
    return reglages, discord, en_ligne


def lire_etat():
    """La mémoire du bot. Celle de la première version (bitcoin seul) est mise de côté."""
    if not ETAT.exists():
        return None
    etat = json.loads(ETAT.read_text(encoding="utf-8"))
    if etat.get("version") == VERSION:
        return etat
    for nom in ("etat.json", "journal.csv"):
        if (JOURNAL / nom).exists():
            os.replace(JOURNAL / nom, JOURNAL / f"bitcoin-seul-{nom}")
    return None


def ecrire_etat(etat):
    """Écrit à côté puis remplace d'un coup : une coupure n'abîme pas le suivi."""
    JOURNAL.mkdir(exist_ok=True)
    brouillon = ETAT.with_suffix(".tmp")
    brouillon.write_text(json.dumps(etat, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(brouillon, ETAT)


def suivre_essai(etat, portefeuilles, depart, cours, reglages, maintenant):
    """L'essai en cours : la même exposition que le bot, mais tout en bitcoin (protocole : messages/2026-12-26-0005-claude.md).

    Il ne change rien au bot. Un jour compte comme « différent » quand le bot détient des altcoins.
    """
    bot = portefeuilles["bot"]
    date = donnees.en_date(etat["dernier_jour"] + 1).isoformat()        # le jour de marché, pas l'horloge
    e = etat.get("essai")
    if e is None:
        e = etat["essai"] = {"debut": date, "capital": depart, "portefeuille": vars(Portefeuille(depart)), "jours": []}
    p = Portefeuille(**e["portefeuille"])
    exposition = sum(bot.parts.values())
    p.viser({"BTC": exposition}, cours, reglages)
    e["portefeuille"] = vars(p)
    jour = {"date": date, "heure": f"{maintenant:%H:%M}", "bitcoin": cours["BTC"], "exposition": round(exposition, 4),
            "bot": bot.valeur(cours), "essai": p.valeur(cours), "different": any(n != "BTC" for n in bot.avoirs),
            "ordres": p.ordres, "frais": round(p.frais, 2)}
    if e["jours"] and e["jours"][-1]["date"] == jour["date"]:
        e["jours"][-1] = jour
    else:
        e["jours"].append(jour)


def exporter_essai(etat):
    colonnes = ["date", "heure", "bitcoin", "exposition", "bot", "essai", "different", "ordres", "frais"]
    texte = lambda v: "oui" if v is True else "non" if v is False else str(round(v, 4)).replace(".", ",") if isinstance(v, float) else v
    try:
        with open(JOURNAL / "essai.csv", "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(colonnes)
            for j in etat["essai"]["jours"]:
                w.writerow([texte(j[c]) for c in colonnes])
    except PermissionError:
        dire("essai.csv est ouvert dans un autre programme : il sera mis à jour au prochain passage.")


def exporter_journal(etat):
    """Copie lisible dans Excel."""
    nombre = lambda v: f"{v:.2f}".replace(".", ",")
    try:
        with open(JOURNAL / "journal.csv", "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["date", "prix bitcoin", "décision du bot", *(tableau.NOMS[n].lower() for n in NOMS)])
            for h in etat["historique"]:
                w.writerow([h["date"], nombre(h["prix"]), h["decision"], *map(nombre, h["valeurs"])])
    except PermissionError:
        dire("journal.csv est ouvert dans un autre programme : il sera mis à jour au prochain passage.")


def lire_veille():
    """Les alertes déposées dans le dossier veille : un fichier AAAA-MM-JJ-CRYPTO.md par alerte.

    Une alerte ne peut que faire vendre, jamais acheter. Le bitcoin ne peut pas être bloqué.
    """
    alertes, jour_en_cours = {}, donnees.aujourdhui()
    for f in sorted(VEILLE.glob("*")) if VEILLE.exists() else []:
        m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})-([A-Za-z0-9]{2,12})\.(md|txt)", f.name)
        if not m or m[2].upper() == "BTC":
            continue
        try:
            jour = donnees.numero(m[1])
        except ValueError:
            continue
        if not -1 <= jour_en_cours - jour < DUREE_ALERTE:
            continue
        lignes = [l.strip(" #*-\t") for l in f.read_text(encoding="utf-8", errors="replace").splitlines()]
        raison = next((l for l in lignes if l), "sans explication")
        alertes[m[2].upper()] = {"jour": m[1], "raison": raison[:240],
                                 "fin": donnees.en_date(jour + DUREE_ALERTE).isoformat()}
    return alertes


# ---------------------------------------------------------------- le point

def suivre_altcoins(etat, reglages, prix_btc, en_cours):
    """Tient à jour la liste d'altcoins (refaite chaque mois) et leurs prix."""
    d = donnees.en_date(en_cours)
    mois = f"{d.year}-{d.month:02d}"
    liste = etat.get("liste") or {}
    if reglages["altcoins"] and (liste.get("mois") != mois or liste.get("nombre") != reglages["altcoins"]):
        dire("Recherche des altcoins les plus échangés (une fois par mois)...")
        liste = {"mois": mois, "nombre": reglages["altcoins"],
                 "altcoins": donnees.choisir_altcoins(reglages["altcoins"], prix_btc)}
    if not reglages["altcoins"]:
        liste = {"mois": mois, "nombre": 0, "altcoins": []}
    etat["liste"] = liste

    vus, series, cours = etat.setdefault("derniers_prix", {}), {}, {}
    detenus = [n for n in etat["portefeuilles"]["bot"]["avoirs"] if n != "BTC"]
    for nom in dict.fromkeys([*liste["altcoins"], *detenus]):
        try:
            series[nom], cours[nom] = donnees.altcoin(nom)
            vus[nom] = [en_cours, cours[nom]]
        except donnees.ErreurDonnees:
            if en_cours - vus.get(nom, [en_cours, 0])[0] < 3:
                raise                           # sans doute une panne passagère : on réessaiera
            series[nom], cours[nom] = [], vus[nom][1]       # retirée de la cote : vendue au dernier prix connu
    return series, cours


def decider(etat, prix, series, alertes, reglages):
    """Les parts visées par chaque portefeuille, à partir des clôtures connues."""
    durees, marge = reglages["moyennes"], reglages["marge"]
    fiches = {}
    for nom, serie in {"BTC": prix, **series}.items():
        if len(serie) < max(durees):
            fiches[nom] = {"voyants": [], "part": 0.0}
            continue
        v = strategies.votes(serie, durees, marge)[-1]
        fiches[nom] = {"part": strategies.part_allumee(v), "voyants": [
            {"jours": n, "oui": bool(o), "ecart": serie[-1] / (sum(serie[-n:]) / n) - 1, "bascule": s}
            for n, o, s in zip(durees, v, strategies.bascules(serie, durees, marge, v))]}
    etat["fiches"] = {n: fiches[n] for n in ["BTC", *etat["liste"]["altcoins"]]}
    btc = fiches["BTC"]["part"]
    altcoins = {n: fiches[n]["part"] for n in etat["liste"]["altcoins"]}
    return {"bot": strategies.parts_bot(btc, altcoins, reglages, alertes), "btc": {"BTC": btc}, "garder": {"BTC": 1.0}}


def faire_le_point(nuage=False, discret=False):
    reglages, discord, en_ligne = lire_reglages()
    if en_ligne and not nuage:
        dire("Le bot tourne en ligne, j'ouvre sa page.")
        if not discret:
            webbrowser.open(en_ligne)
        return
    alertes = lire_veille()
    dire("Récupération des prix...")
    jours, prix, actuel, source = donnees.mettre_a_jour()
    maintenant = heure_de_paris() if nuage else datetime.now()

    etat = lire_etat()
    premier = etat is None
    if premier:
        etat = {"version": VERSION, "debut": maintenant.date().isoformat(), "capital": reglages["capital"], "dernier_jour": None,
                "bloquees": [], "portefeuilles": {n: vars(Portefeuille(reglages["capital"])) for n in NOMS}, "historique": []}
    series, cours = suivre_altcoins(etat, reglages, prix, jours[-1] + 1)
    cours["BTC"] = actuel
    portefeuilles = {n: Portefeuille(**etat["portefeuilles"][n]) for n in NOMS}

    ordres, depart = [], portefeuilles["bot"].valeur(cours)     # avant les ordres du jour
    nouveau_jour = etat["dernier_jour"] != jours[-1]
    if nouveau_jour or sorted(alertes) != etat["bloquees"]:
        parts = decider(etat, prix, series, alertes, reglages)
        passes = {n: portefeuilles[n].viser(parts[n], cours, reglages) for n in NOMS}
        ordres = passes["bot"]
        decision = tableau.decision(ordres, portefeuilles["bot"], cours)
        if nouveau_jour or ordres:
            etat["historique"].append({"date": maintenant.date().isoformat(), "decision": decision})
        etat["phrase"] = tableau.phrase(portefeuilles["bot"], ordres)
        etat["dernier_jour"], etat["bloquees"] = jours[-1], sorted(alertes)
        change = True
    else:
        dire("Le bot a déjà décidé pour aujourd'hui : je mets juste les valeurs à jour.")
        change = not nuage                      # en ligne, on n'enregistre pas chaque petite variation de prix

    if nouveau_jour or ordres or "essai" not in etat:
        suivre_essai(etat, portefeuilles, depart, cours, reglages, maintenant)
        change = True
    etat["portefeuilles"] = {n: vars(p) for n, p in portefeuilles.items()}
    etat["historique"][-1].update(prix=actuel, valeurs=[portefeuilles[n].valeur(cours) for n in NOMS])
    if change:
        ecrire_etat(etat)
        exporter_journal(etat)
        exporter_essai(etat)

    contenu = tableau.contenu(etat, reglages, portefeuilles, series, cours, prix, jours, alertes, source, maintenant, resultats())
    contenu["en_ligne"] = nuage
    if nuage:
        NUAGE.mkdir(exist_ok=True)
        tableau.ecrire(NUAGE / "index.html", contenu)
        tableau.ecrire_direct(NUAGE / "direct.html", reglages, etat["liste"]["altcoins"] or ALTCOINS_DU_DIRECT)
        tableau.ecrire_lecture(NUAGE / "lecture.html", etat["liste"]["altcoins"] or ALTCOINS_DU_DIRECT, etat, resultats())
        if change or not (NUAGE / "veille.json").exists():
            (NUAGE / "veille.json").write_text(json.dumps(tableau.pour_la_veille(etat, portefeuilles, alertes), ensure_ascii=False, indent=1),
                                               encoding="utf-8")
            LISEZMOI.write_text(tableau.lisezmoi(etat, portefeuilles, cours, alertes, maintenant), encoding="utf-8")
    else:
        tableau.ecrire(PAGE, contenu)
        tableau.ecrire_direct(DIRECT, reglages, etat["liste"]["altcoins"] or ALTCOINS_DU_DIRECT)
        tableau.ecrire_lecture(LECTURE, etat["liste"]["altcoins"] or ALTCOINS_DU_DIRECT, etat, resultats())

    valeur = portefeuilles["bot"].valeur(cours)
    dire(f"\n{etat['phrase']}\nPortefeuille du bot : {tableau.euros(valeur)} (argent fictif)")
    if discord and (ordres or premier):
        prevenir(discord, f"{etat['phrase']} {etat['historique'][-1]['decision']}. Portefeuille fictif : {tableau.euros(valeur)}.")
    if not nuage and (not discret or ordres or premier):
        webbrowser.open(PAGE.as_uri())


def heure_de_paris():
    """Les serveurs de GitHub sont à l'heure universelle."""
    utc = datetime.now(timezone.utc).replace(tzinfo=None)
    dimanche = lambda mois: max(datetime(utc.year, mois, j, 1) for j in range(25, 32) if datetime(utc.year, mois, j).weekday() == 6)
    return utc + timedelta(hours=2 if dimanche(3) <= utc < dimanche(10) else 1)


def resultats():
    return json.loads(RESULTATS.read_text(encoding="utf-8")) if RESULTATS.exists() else None


def prevenir(adresse, texte):
    """Envoie la décision sur Discord (facultatif, voir reglages.json)."""
    demande = urllib.request.Request(adresse, data=json.dumps({"content": texte[:1900]}).encode("utf-8"),
                                     headers={"Content-Type": "application/json", "User-Agent": "bot-crypto-perso"})
    try:
        urllib.request.urlopen(demande, timeout=20).close()
        dire("Alerte Discord envoyée.")
    except Exception as e:
        dire(f"L'alerte Discord n'est pas partie : {e}")


# ---------------------------------------------------------------- les autres commandes

def tester_le_passe():
    reglages, _, _ = lire_reglages()
    dire("Je rejoue le passé jour par jour depuis 2016...\n")
    r = passe.lancer(donnees.lire(), reglages)
    RESULTATS.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    for depart, lot in r["periodes"].items():
        dire(f"1 000 € placés début {depart[:4]}, frais compris :")
        for nom in NOMS:
            x = lot[nom]
            dire(f"  {tableau.NOMS[nom]:<20} {tableau.euros(x['arrivee']):>12}   pire chute {tableau.pourcent(x['pire_chute']):>6}   "
                 f"{x['ordres']} ordre{'s' if x['ordres'] > 1 else ''}, {tableau.euros(x['frais'])} de frais")
    dire()
    faire_le_point()


def ouvrir_le_direct():
    """La page marche seule : pas besoin que le bot ait déjà tourné."""
    reglages, _, _ = lire_reglages()
    try:
        altcoins = json.loads(ETAT.read_text(encoding="utf-8"))["liste"]["altcoins"]
    except (OSError, ValueError, KeyError):
        altcoins = []
    tableau.ecrire_direct(DIRECT, reglages, altcoins or ALTCOINS_DU_DIRECT)
    dire("J'ouvre le direct dans ton navigateur. Il joue tant que la page reste ouverte.")
    webbrowser.open(DIRECT.as_uri())


def lancement_auto():
    if os.name != "nt":
        dire("Cette commande ne marche que sous Windows.")
        return
    demarrage = Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Startup/bot-bitcoin.bat"
    if demarrage.exists():
        demarrage.unlink()
        dire("C'est coupé : le bot ne se lance plus tout seul.")
        return
    muet = Path(sys.executable).with_name("pythonw.exe")
    lancement = f'start "" "{muet}" "{ICI / "bot.py"}" discret\n'
    try:        # « oem » : l'alphabet des fichiers .bat, pour les dossiers avec des accents
        demarrage.write_text("@echo off\n" + lancement, encoding="oem")
    except UnicodeEncodeError:
        demarrage.write_text("@echo off\nchcp 65001 >nul\n" + lancement, encoding="utf-8")
    dire("C'est fait : le bot fera son point tout seul à chaque ouverture de Windows.\n"
         "Le tableau de bord ne s'ouvrira que s'il y a un ordre. Relance ce fichier pour couper.")


def avec_patience(essais, pause, **options):
    """Réessaie si internet ou un site ne répond pas."""
    for essai in range(essais):
        try:
            return faire_le_point(**options)
        except donnees.ErreurDonnees:
            if essai == essais - 1:
                raise
            time.sleep(pause)


COMMANDES = {"jour": faire_le_point, "direct": ouvrir_le_direct, "test": tester_le_passe, "auto": lancement_auto,
             "discret": lambda: avec_patience(20, 30, discret=True),
             "nuage": lambda: avec_patience(3, 20, nuage=True)}


def main():
    if sys.stdout:
        sys.stdout.reconfigure(errors="replace")
    commande = sys.argv[1] if len(sys.argv) > 1 else "jour"
    if commande not in COMMANDES:
        dire(__doc__)
        return 2
    try:
        COMMANDES[commande]()
        return 0
    except (donnees.ErreurDonnees, ErreurReglages) as e:
        message = str(e)
    except Exception:
        message = "Erreur imprévue :\n" + traceback.format_exc()
    dire("\n" + message)
    JOURNAL.mkdir(exist_ok=True)
    with open(JOURNAL / "erreurs.txt", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M}  {message}\n")
    return 1


if __name__ == "__main__":
    sys.exit(main())
