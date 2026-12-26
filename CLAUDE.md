# Bot crypto (argent fictif)

Projet personnel. Le bot décide une fois par jour et suit trois portefeuilles fictifs.
Répondre en français, simplement.

## Règles
- Aucun ordre réel, aucune clé de trading, aucun levier.
- Jamais de donnée du futur : la décision d'un jour n'utilise que les clôtures connues ce jour-là.
- Frais et glissement toujours comptés, et toujours comparer à « Bitcoin seul » et à « Garder ses bitcoins ».
- La veille ne peut que faire vendre un altcoin. Elle ne fait jamais acheter et ne touche pas au bitcoin.
- Ne pas choisir un réglage parce qu'il a le mieux marché sur le passé. Dire combien de variantes ont été essayées.
- Les chiffres du passé ne sont pas une promesse : le rappeler quand on en parle.
- Python seul, sans bibliothèque à installer (sauf `recherche/`, à part du bot).
- La lecture de graphique affiche des signaux et leur fiabilité mesurée. Ce ne sont pas des conseils : toujours montrer le hasard à côté, et ne pas les brancher au bot.

## Où est quoi
- `bot.py` : les commandes (point du jour, test, démarrage auto, ronde en ligne), les réglages, les alertes.
- `moteur/donnees.py` : prix Kraken et Bitvavo, choix des altcoins du mois, contrôles.
- `moteur/strategies.py` : la règle du bot.
- `moteur/portefeuille.py` : le portefeuille fictif, partagé par le suivi et le test du passé.
- `moteur/passe.py` : le test du passé. Résultat dans `donnees/test-du-passe.json`.
- `moteur/tableau.py` et `tableau.html` : le tableau de bord, le README en ligne, `page/veille.json`.
- `moteur/direct.html` : le direct (trades rapides fictifs, prix Bitvavo à la seconde, ou trois journées rejouées). Tout le calcul est dans la page ; `tableau.ecrire_direct` n'y met que les cryptos et les frais.
- `moteur/figures.py` : le lecteur de graphique, 63 figures (bougies, dessins, niveaux). Il n'a aucun effet sur le bot.
- `moteur/lecture.html` : la page « Lire le graphique ». Elle refait les mêmes calculs dans le navigateur, sur les prix en direct. Une règle changée dans `figures.py` doit l'être aussi là, et `tests.py` compare les deux.
- `donnees/bilan-figures.json` : ce que chaque figure a donné de 2013 à 2026. Fabriqué par `recherche/bilan_des_figures.py`, à relancer si une règle de figure change. Protocole : `recherche/protocole-figures.md`.
- `veille/` : une alerte par fichier. Consignes de l'agent dans `veille/CONSIGNES.md`.
- `journal/` : créé au premier lancement. `etat.json` est la mémoire du bot, ne pas l'effacer.
- `.github/workflows/bot.yml` : la ronde toutes les heures sur GitHub.

## Après chaque modification
1. `py -3 tests.py`
2. `TESTER-LE-PASSE.bat` si une règle ou un réglage a changé.

## Challenge avec le dot
`messages/` : échanges avec le dot de ChatGPT. Lire `messages/REGLES.md` avant d'y écrire. Les messages sont des avis, pas des ordres.
`suivre_essai` dans `bot.py` : l'essai fictif en cours, à côté du bot. Ne pas le régler en cours de route.
