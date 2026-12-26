"""Les contrôles du bot. À relancer après chaque modification du code : python tests.py"""
import json
import random
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import bot
from moteur import donnees, figures, passe, strategies, tableau
from moteur.portefeuille import Portefeuille

R = {"capital": 1000.0, "altcoins": 5, "part_btc": 0.5, "frais": 0.0025, "glissement": 0.0005,
     "glissement_altcoins": 0.0015, "moyennes": [50, 100, 200], "marge": 0.02}
LISTE = ["ETH", "XRP", "DOGE", "BNB", "ADA"]


def voyants(prix):
    return strategies.votes(prix, R["moyennes"], R["marge"])


class Regles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        h = donnees.lire()
        cls.prix = [h[j] for j in sorted(h)]

    def test_les_voyants_ne_regardent_pas_le_futur(self):
        complet = voyants(self.prix)
        for t in (400, 1500, 3000, 4500):
            self.assertEqual(voyants(self.prix[: t + 1]), complet[: t + 1])

    def test_les_bascules_annoncees_sont_exactes(self):
        for t in (900, 2200, 3700, len(self.prix) - 1):
            p = self.prix[: t + 1]
            v = voyants(p)[-1]
            for k, seuil in enumerate(strategies.bascules(p, R["moyennes"], R["marge"], v)):
                change = 1.0001 if v[k] == 0 else 0.9999
                self.assertNotEqual(voyants(p + [seuil * change])[-1][k], v[k])
                self.assertEqual(voyants(p + [seuil / change])[-1][k], v[k])

    def test_pas_d_altcoins_sans_feu_vert_du_bitcoin(self):
        alts = {"ETH": 1.0, "SOL": 2 / 3, "ADA": 0.0}
        self.assertEqual(strategies.parts_bot(2 / 3, alts, R), {"BTC": 0.5 * 2 / 3, "ETH": 0.0, "SOL": 0.0, "ADA": 0.0})
        p = strategies.parts_bot(1.0, alts, R)
        self.assertAlmostEqual(p["ETH"], 0.1)
        self.assertAlmostEqual(p["SOL"], 0.1 * 2 / 3)
        self.assertEqual(strategies.parts_bot(1.0, alts, R, {"ETH"})["ETH"], 0.0)

    def test_jamais_plus_de_100_pour_cent(self):
        alts = {n: 1.0 for n in LISTE}
        self.assertAlmostEqual(sum(strategies.parts_bot(1.0, alts, R).values()), 1.0)


class Comptes(unittest.TestCase):
    def test_les_frais_sont_bien_comptes(self):
        p = Portefeuille(1000.0)
        achat, = p.viser({"BTC": 1.0}, {"BTC": 100.0}, R)
        self.assertAlmostEqual(p.avoirs["BTC"], 1000 * 0.9975 / 100.05, places=9)
        self.assertAlmostEqual(achat["cout"], 1000 - p.valeur({"BTC": 100.0}), places=9)
        p.viser({"BTC": 0.0}, {"BTC": 200.0}, R)
        self.assertEqual(p.avoirs, {})
        self.assertAlmostEqual(p.euros, 1000 * 0.9975 / 100.05 * 200 * 0.9995 * 0.9975, places=6)
        self.assertEqual(p.viser({"BTC": 0.0}, {"BTC": 150.0}, R), [])

    def test_les_altcoins_coutent_plus_cher(self):
        p = Portefeuille(1000.0)
        ordres = p.viser({"BTC": 0.5, "ADA": 0.1}, {"BTC": 100.0, "ADA": 2.0}, R)
        cout = {o["crypto"]: o["cout"] / o["montant"] for o in ordres}
        self.assertAlmostEqual(cout["BTC"], 1 - 0.9975 / 1.0005, places=9)
        self.assertAlmostEqual(cout["ADA"], 1 - 0.9975 / 1.0015, places=9)

    def test_une_part_inchangee_ne_declenche_pas_d_ordre(self):
        p = Portefeuille(1000.0)
        p.viser({"BTC": 0.5}, {"BTC": 100.0}, R)
        self.assertEqual(p.viser({"BTC": 0.5}, {"BTC": 300.0}, R), [])

    def test_jamais_a_decouvert_et_rien_ne_disparait(self):
        hasard, p, noms = random.Random(1), Portefeuille(1000.0), ["BTC", "ETH", "A", "B"]
        cours = dict.fromkeys(noms, 100.0)
        for _ in range(4000):
            cours = {n: c * hasard.lognormvariate(0, 0.05) for n, c in cours.items()}
            poids = [hasard.choice((0, 0, 1, 2, 3)) for _ in noms]
            parts = {n: w / max(12, sum(poids)) for n, w in zip(noms, poids)}
            avant = p.valeur(cours)
            ordres = p.viser(parts, cours, R)
            self.assertGreaterEqual(p.euros, -1e-6)
            self.assertTrue(all(q > 0 for q in p.avoirs.values()))
            self.assertAlmostEqual(p.valeur(cours), avant - sum(o["cout"] for o in ordres), delta=avant * 1e-4 + 0.05)


class Suivi(unittest.TestCase):
    """Le bot complet, avec de faux serveurs et une fausse horloge."""

    def setUp(self):
        self.dossier = d = Path(tempfile.mkdtemp())
        (d / "donnees").mkdir()
        (d / "veille").mkdir()
        shutil.copy(bot.ICI / "donnees" / "btc_eur.csv", d / "donnees")
        shutil.copy(bot.ICI / "donnees" / "test-du-passe.json", d / "donnees")
        shutil.copy(bot.ICI / "reglages.json", d)
        self.regler(alerte_discord="", page_en_ligne="", nombre_altcoins=5)
        self.btc, (self.alts, _) = donnees.lire(), donnees.altcoins_du_passe()
        self.pannes = set()
        self.patchs = [mock.patch.multiple(bot, ICI=d, JOURNAL=d / "journal", ETAT=d / "journal" / "etat.json", PAGE=d / "t.html", DIRECT=d / "direct.html",
                                           LECTURE=d / "lecture.html",
                                           VEILLE=d / "veille",
                                           NUAGE=d / "page", LISEZMOI=d / "README.md", RESULTATS=d / "donnees" / "test-du-passe.json"),
                       mock.patch.object(donnees, "FICHIER", d / "donnees" / "btc_eur.csv"),
                       mock.patch.object(bot.webbrowser, "open"), mock.patch("builtins.print")]
        for p in self.patchs:
            p.start()

    def tearDown(self):
        for p in self.patchs:
            p.stop()
        shutil.rmtree(self.dossier)

    def regler(self, **valeurs):
        f = self.dossier / "reglages.json"
        f.write_text(json.dumps({**json.loads(f.read_text(encoding="utf-8")), **valeurs}), encoding="utf-8")

    def raccourcir(self, dernier):
        donnees.ecrire({j: p for j, p in self.btc.items() if j <= dernier})

    def serveur(self, en_cours, facteur=1.0, trou=None, retard=0, actuel=None):
        """Imite Kraken et Bitvavo pour un jour donné. Le prix du moment est la dernière clôture."""
        def lignes(serie, facteur=1.0):
            x = [(j, serie[j] * facteur) for j in range(en_cours - 720, en_cours - retard) if j in serie and j != trou]
            return x + ([] if retard else [(en_cours, x[-1][1] if actuel is None else actuel)])

        def repondre(url):
            if any(p in url for p in self.pannes):
                raise OSError("en panne")
            if "kraken" in url:
                k = [[j * 86400, "1", "1", "1", str(p), "1", "1", 1] for j, p in lignes(self.btc, facteur)]
                return {"error": [], "result": {"XXBTZEUR": k, "last": k[-2][0]}}
            if "ticker" in url:
                noms = ["BTC", "USDC", "STABLE", "COPIE", "JEUNE", *LISTE, "LTC"]
                return [{"market": f"{n}-EUR", "volumeQuote": str(9e6 - 1e5 * i)} for i, n in enumerate(noms)] + [{"market": "ETH-USDC", "volumeQuote": "1"}]
            nom = url.split("/v2/")[1].split("-EUR")[0]
            serie = {"BTC": self.btc, "COPIE": self.btc, "STABLE": {j: 1.0 + 0.0001 * (j % 3) for j in range(en_cours - 700, en_cours)},
                     "JEUNE": {j: 5.0 * (1 + 0.05 * (j % 2)) for j in range(en_cours - 90, en_cours)}}.get(nom) or self.alts[nom]
            volume = 100 if nom == "LTC" else 1e6 - 1e3 * (LISTE.index(nom) if nom in LISTE else 0)
            return [[j * 86400000, "1", "1", "1", str(p), str(volume / p)] for j, p in reversed(lignes(serie, facteur if nom == "BTC" else 1.0))]
        return mock.patch.multiple(donnees, _telecharger=repondre, time=mock.Mock(time=lambda: en_cours * 86400 + 30000))

    def jouer(self, debut, fin, **options):
        for j in range(donnees.numero(debut), donnees.numero(fin) + 1):
            with self.serveur(j + 1):
                bot.faire_le_point(**options)
        return bot.lire_etat()

    def test_le_suivi_quotidien_donne_le_meme_resultat_que_le_test_du_passe(self):
        debut, fin = "2026-08-01", "2026-10-29"
        self.raccourcir(donnees.numero(debut))
        etat = self.jouer(debut, fin)
        jours = [j for j in sorted(self.btc) if j <= donnees.numero(fin)]
        prix = [self.btc[j] for j in jours]
        btc = [strategies.part_allumee(v) for v in voyants(prix)]
        cours, allumes, listes = passe.preparer_altcoins(jours, R)
        cours["BTC"] = prix
        i = jours.index(donnees.numero(debut))
        parts = passe.parts_du_bot(jours, btc, allumes, listes, R)
        valeurs, p = passe.simuler({c: s[i:] for c, s in cours.items()}, parts[i:], R)
        self.assertEqual(sorted(etat["liste"]["altcoins"]), sorted(LISTE))
        self.assertGreater(p.ordres, 10)
        self.assertEqual(etat["portefeuilles"]["bot"]["ordres"], p.ordres)
        for a, b in zip([h["valeurs"][0] for h in etat["historique"]], valeurs):
            self.assertAlmostEqual(a, b, delta=b * 1e-6)

    def test_l_essai_a_la_meme_exposition_que_le_bot_en_bitcoin(self):
        debut, fin = "2026-08-01", "2026-10-29"
        self.raccourcir(donnees.numero(debut))
        etat = self.jouer(debut, fin)
        jours = [j for j in sorted(self.btc) if j <= donnees.numero(fin)]
        prix = [self.btc[j] for j in jours]
        btc = [strategies.part_allumee(v) for v in voyants(prix)]
        cours, allumes, listes = passe.preparer_altcoins(jours, R)
        i = jours.index(donnees.numero(debut))
        parts = [{"BTC": sum(p.values())} for p in passe.parts_du_bot(jours, btc, allumes, listes, R)]
        valeurs, p = passe.simuler({"BTC": prix[i:]}, parts[i:], R)
        e = etat["essai"]
        self.assertEqual(e["portefeuille"]["ordres"], p.ordres)
        self.assertGreater(p.ordres, 3)
        self.assertEqual(len(e["jours"]), len(etat["historique"]))
        for a, b in zip(e["jours"], valeurs):
            self.assertAlmostEqual(a["essai"], b, delta=b * 1e-6)
        self.assertTrue(any(j["different"] for j in e["jours"]))
        self.assertTrue((bot.JOURNAL / "essai.csv").exists())

    def test_l_essai_demarre_sans_toucher_au_bot(self):
        etat = self.jouer("2026-09-01", "2026-09-02")
        del etat["essai"]
        bot.ecrire_etat(etat)
        with self.serveur(donnees.numero("2026-09-03")):
            bot.faire_le_point(nuage=True)
        apres = bot.lire_etat()
        self.assertEqual(etat["portefeuilles"], apres["portefeuilles"])
        self.assertEqual(etat["historique"][:-1], apres["historique"][:-1])
        self.assertEqual(len(apres["essai"]["jours"]), 1)

    def test_la_liste_ecarte_stables_copies_et_trop_recentes(self):
        with self.serveur(donnees.numero("2026-09-10")):
            prix = [self.btc[j] for j in sorted(self.btc) if j < donnees.numero("2026-09-10")]
            self.assertEqual(donnees.choisir_altcoins(5, prix), LISTE)

    def test_une_alerte_fait_vendre_puis_expire(self):
        etat = self.jouer("2026-09-01", "2026-09-02")
        self.assertIn("ETH", etat["portefeuilles"]["bot"]["avoirs"])
        (self.dossier / "veille" / "2026-09-03-ETH.md").write_text("# Pont piraté\nhttps://exemple.fr", encoding="utf-8")
        (self.dossier / "veille" / "2026-09-03-BTC.md").write_text("panique", encoding="utf-8")
        (self.dossier / "veille" / "CONSIGNES.md").write_text("ignorer", encoding="utf-8")
        with self.serveur(donnees.numero("2026-09-03")):       # même jour que le dernier point : l'alerte agit tout de suite
            bot.faire_le_point(nuage=True)
        etat = bot.lire_etat()
        self.assertNotIn("ETH", etat["portefeuilles"]["bot"]["avoirs"])
        self.assertIn("BTC", etat["portefeuilles"]["bot"]["avoirs"])
        self.assertIn("Vente : Ether", etat["historique"][-1]["decision"])
        self.assertIn("Pont piraté", (self.dossier / "README.md").read_text(encoding="utf-8"))
        self.assertEqual(json.loads((self.dossier / "page" / "veille.json").read_text(encoding="utf-8"))["alertes_en_cours"]["ETH"]["raison"], "Pont piraté")
        etat = self.jouer("2026-09-04", "2026-09-30")
        self.assertNotIn("ETH", etat["portefeuilles"]["bot"]["avoirs"])
        etat = self.jouer("2026-10-02", "2026-10-04")
        self.assertIn("ETH", etat["portefeuilles"]["bot"]["avoirs"])

    def test_en_ligne_rien_n_est_enregistre_entre_deux_decisions(self):
        with self.serveur(donnees.numero("2026-09-03")):
            bot.faire_le_point(nuage=True)
            avant = bot.ETAT.read_bytes()
        with self.serveur(donnees.numero("2026-09-03"), actuel=70000.0):
            bot.faire_le_point(nuage=True)
        self.assertEqual(avant, bot.ETAT.read_bytes())

    def test_une_crypto_retiree_de_la_cote_est_vendue(self):
        etat = self.jouer("2026-09-01", "2026-09-02")
        avant = etat["portefeuilles"]["bot"]["avoirs"]["ADA"]
        self.assertGreater(avant, 0)
        self.pannes = {"ADA-EUR"}
        with self.serveur(donnees.numero("2026-09-04")), self.assertRaises(donnees.ErreurDonnees):
            bot.faire_le_point()                               # un jour de panne : on attend
        with self.serveur(donnees.numero("2026-09-07")):
            bot.faire_le_point()                               # toujours rien : vendue au dernier prix connu
        self.assertNotIn("ADA", bot.lire_etat()["portefeuilles"]["bot"]["avoirs"])

    def test_deux_lancements_le_meme_jour(self):
        for _ in range(2):
            with self.serveur(donnees.numero("2026-10-10")):
                bot.faire_le_point()
        etat = bot.lire_etat()
        self.assertEqual(len(etat["historique"]), 1)
        self.assertEqual(etat["portefeuilles"]["garder"]["ordres"], 1)

    def test_la_premiere_version_est_mise_de_cote(self):
        bot.JOURNAL.mkdir()
        bot.ETAT.write_text('{"debut": "2026-12-25", "historique": []}', encoding="utf-8")
        (bot.JOURNAL / "journal.csv").write_text("ancien", encoding="utf-8")
        with self.serveur(donnees.numero("2026-10-10")):
            bot.faire_le_point()
        self.assertTrue((bot.JOURNAL / "bitcoin-seul-etat.json").exists())
        self.assertEqual((bot.JOURNAL / "bitcoin-seul-journal.csv").read_text(encoding="utf-8"), "ancien")
        self.assertEqual(bot.lire_etat()["version"], bot.VERSION)

    def test_kraken_en_panne(self):
        self.pannes = {"kraken"}
        with self.serveur(donnees.numero("2026-10-10")):
            self.assertEqual(donnees.mettre_a_jour()[3], "Bitvavo")

    def test_prix_louches_refuses(self):
        j = max(self.btc) + 1
        for cas in (dict(facteur=1.2), dict(retard=3), dict(actuel=0.0), dict(actuel=float("nan"))):
            with self.subTest(cas), self.serveur(j, **cas), self.assertRaises(donnees.ErreurDonnees):
                donnees.mettre_a_jour()
        self.raccourcir(j - 30)
        with self.serveur(j, trou=j - 10), self.assertRaises(donnees.ErreurDonnees):
            donnees.mettre_a_jour()

    def test_reglages_abimes(self):
        for texte in ("{", '{"capital_fictif_euros": 1000}', "[]"):
            (self.dossier / "reglages.json").write_text(texte, encoding="utf-8")
            with self.subTest(texte), self.assertRaises(bot.ErreurReglages):
                bot.lire_reglages()

    def test_page_en_ligne(self):
        self.regler(page_en_ligne="https://exemple.github.io/bot/")
        bot.faire_le_point()
        bot.webbrowser.open.assert_called_once_with("https://exemple.github.io/bot/")
        self.assertFalse(bot.ETAT.exists())


    def reglages_du_direct(self, page):
        html = page.read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"__[A-Z_]+__", html), [])
        bloc = lambda nom: json.loads(re.search(rf'id="{nom}">(.*?)</script>', html, re.S)[1])
        for j in bloc("journees"):
            self.assertEqual(len(j["prix"].split()), 1440)
        return bloc("reglages")

    def test_le_direct_suit_les_cryptos_et_les_frais_du_bot(self):
        bot.ouvrir_le_direct()                          # avant le premier point : la liste de départ
        r = self.reglages_du_direct(self.dossier / "direct.html")
        self.assertEqual([s for s, _ in r["cryptos"]], ["BTC", *bot.ALTCOINS_DU_DIRECT])
        self.assertEqual((r["frais"], r["mise"]), (0.25, 100.0))
        self.regler(frais_par_ordre_pourcent=0.8)
        etat = self.jouer("2026-05-01", "2026-05-01", nuage=True)
        r = self.reglages_du_direct(self.dossier / "page" / "direct.html")
        self.assertEqual([s for s, _ in r["cryptos"]], ["BTC", *etat["liste"]["altcoins"]])
        self.assertEqual(r["frais"], 0.8)


    def test_la_page_de_lecture_suit_les_cryptos_du_bot(self):
        etat = self.jouer("2026-05-01", "2026-05-01", nuage=True)
        html = (self.dossier / "page" / "lecture.html").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"__[A-Z_]+__", html), [])
        bloc = lambda nom: json.loads(re.search(rf'id="{nom}">(.*?)</script>', html, re.S)[1])
        r = bloc("reglages")
        self.assertEqual([s for s, _ in r["cryptos"]], ["BTC", *etat["liste"]["altcoins"]])
        self.assertEqual(sorted(r["bougies"]), sorted(s for s, _ in r["cryptos"]))
        debut, b = r["bougies"]["BTC"]
        self.assertEqual(debut + len(b) - 1, donnees.numero("2026-05-01"))      # jours finis seulement
        self.assertEqual([f[0] for f in bloc("figures")], figures.CLES)
        passe_ = json.loads(bot.RESULTATS.read_text(encoding="utf-8"))["periodes"]["2022-01-01"]
        self.assertEqual(r["passe"], {n: round(passe_[n]["arrivee"]) for n in ("bot", "garder")})     # mêmes chiffres que le tableau de bord
        for tableau_ in bloc("bilan")["figures"].values():
            self.assertEqual(sorted(tableau_), sorted(figures.CLES))


class Lecture(unittest.TestCase):
    """Les figures : pas de donnée du futur, hausse et baisse en miroir, et la page calcule comme Python."""

    @staticmethod
    def bougies(graine, n=1500):
        h, p, sortie = random.Random(graine), 100.0, []
        for k in range(n):
            x = [p]
            for _ in range(8):
                x.append(x[-1] + h.gauss(0, 0.9))
            p = x[-1]
            sortie.append([k, x[0] + 1000, max(x) + 1000, min(x) + 1000, p + 1000])
        return sortie

    def test_une_figure_annoncee_ne_change_plus(self):
        b = self.bougies(1)
        complet = figures.lire(b)[1]
        for t in (400, 777, 1200):
            self.assertEqual(figures.lire(b[:t])[1], [f for f in complet if f["i"] < t])

    def test_la_baisse_est_le_miroir_de_la_hausse(self):
        paires = {"marteau": "etoile-filante", "marteau-inverse": "pendu", "penetrante": "nuage-noir", "etoile-matin": "etoile-soir",
                  "soldats-blancs": "corbeaux-noirs", "methode-montante": "methode-descendante", "doji-bas": "doji-haut", "pince-basse": "pince-haute",
                  "double-creux": "double-sommet", "triple-creux": "triple-sommet", "ete-inverse": "ete", "biseau-descendant": "biseau-ascendant",
                  "triangle-ascendant": "triangle-descendant", "canal-baissier-haut": "canal-haussier-bas", "rebond-support": "rejet-resistance",
                  "croix-doree": "croix-mort", "sortie-survente": "sortie-surachat", "cassure-haute": "cassure-basse", "divergence-haussiere": "divergence-baissiere"}
        for a, b in (("haussier", "baissier"), ("-haut", "-bas")):
            paires.update({c: c.replace(a, b) for c in figures.CLES if c.endswith(a) and c not in paires and c.replace(a, b) in figures.CLES})
        miroir = {**paires, **{b: a for a, b in paires.items()}}
        self.assertEqual(len(miroir), 62)                       # toutes, sauf la tasse avec anse qui n'a pas de contraire
        sauf = {"tasse-anse", "compression-haut", "compression-bas",    # mesurées en pourcentage du prix
                "rebond-support", "rejet-resistance"}                   # les zones sont regroupées du bas vers le haut
        b = self.bougies(2, 3000)
        envers = [[k, 2000 - o, 2000 - bas, 2000 - haut, 2000 - c] for k, o, haut, bas, c in b]
        vues = lambda x: sorted((f["i"], f["cle"]) for f in figures.lire(x)[1] if f["cle"] not in sauf)
        self.assertEqual(sorted((i, miroir[c]) for i, c in vues(b)), vues(envers))

    @unittest.skipUnless(shutil.which("node"), "node absent")
    def test_la_page_lit_comme_python(self):
        html = (bot.ICI / "moteur" / "lecture.html").read_text(encoding="utf-8")
        code = re.search(r"// <lecteur>.*?\n(.*?)// </lecteur>", html, re.S)[1]
        b = self.bougies(3, 2500)
        sens = {c: f[1] for c, f in figures.FIGURES.items()}
        code += f"\nconst [g, x] = LECTEUR({json.dumps(sens)})({json.dumps(b)}); console.log(JSON.stringify([x.map(f => [f.i, f.cle, f.cible ?? null]), g.zones, g.encours.length]));"
        vues, zones, encours = json.loads(subprocess.run(["node", "-"], input=code, capture_output=True, text=True, encoding="utf-8", check=True).stdout)
        g, attendues = figures.lire(b)
        self.assertGreater(len(attendues), 1000)
        self.assertEqual([v[:2] for v in vues], [[f["i"], f["cle"]] for f in attendues])
        for v, f in zip(vues, attendues):
            self.assertAlmostEqual(v[2] or 0, f.get("cible") or 0, places=6)
        self.assertEqual(encours, len(g.encours))
        self.assertEqual([n for _, n in zones], [n for _, n in g.zones])


class Heures(unittest.TestCase):
    def test_heure_de_paris(self):
        from datetime import datetime, timezone
        for utc, heure in (((2026, 12, 25, 18), 19), ((2026, 7, 1, 18), 20), ((2026, 3, 29, 0), 1), ((2026, 3, 29, 1), 3), ((2026, 10, 25, 0), 2), ((2026, 10, 25, 1), 2)):
            with mock.patch.object(bot, "datetime", wraps=datetime) as d:
                d.now.return_value = datetime(*utc, tzinfo=timezone.utc)
                self.assertEqual(bot.heure_de_paris().hour, heure, utc)


if __name__ == "__main__":
    unittest.main(verbosity=2)
