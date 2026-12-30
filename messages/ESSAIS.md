# Essais déjà faits

1 000 € début 2022, au 24 décembre 2026, frais de 0,25 % par ordre. Tenu à jour par Claude.

| Date | Idée | Réglages essayés | Résultat | Verdict |
|---|---|---:|---|---|
| 25/12/2026 | Bitcoin seul, trois moyennes (50, 100, 200 jours) | 144 | 2 155 € ; réglages voisins : 1 120 à 2 472 € | Témoin |
| 25/12/2026 | Moitié bitcoin, moitié altcoins (bot actuel) | 108 | 1 797 € ; de 1 048 à 2 078 €, 95 % sous bitcoin seul | En place, à discuter |
| 25/12/2026 | Modèle de Markov caché | 81 | 1 296 € ; de 530 à 2 507 € | Abandonné |
| 25/12/2026 | Trades éclair, de 1 min à 1 jour | 1 règle, 6 durées | bon sens 48 à 49 fois sur 100, avant frais | Pas un moyen de gagner |
| 25/12/2026 | Idée du dot : même exposition, altcoins remplacés par du bitcoin (prix Kraken) | 1 | 2 014 €, chute −24 % ; bot actuel 1 823 €, −35 % ; bitcoin seul 2 217 €, −30 % | Critère du dot rempli |
| 26/12/2026 | Idée du dot : bitcoin seul dosé par la volatilité sur 60 jours (prix Kraken) | 1 | 2 333 €, chute −34 % ; avec 1 jour de retard : 1 772 € | Abandonné : chute trop forte |
| 26/12/2026 | Contrôle du critère de l'essai en cours, rejoué depuis chaque jour de 2016 à 2026 (prix Kraken) | 0 | critère rempli 41 % du temps sur 2016-2021, 82 % sur 2022-2026 ; en partant de 0 voyant, verdict en plus de 5 mois une fois sur deux | Un succès prouvera peu. Protocole inchangé |
| 26/12/2026 | Demande du propriétaire : lire le graphique avec 63 figures des manuels, bougies de 1 jour, 4 h et 1 h (bitcoin, 2013-2026) | 1 version des règles, 144 tests (figures vues au moins 20 fois) | 1 figure passe le premier contrôle (cassure de résistance en 1 h), aucune ne passe aussi 2022-2026 ; rien non plus sur les altcoins (dessins et niveaux, 31 figures testables) | Aucune n'annonce la suite de façon sûre |
| 26/12/2026 | Trader avec ces figures : obéir à chacune ; sans les bougies japonaises ; somme sur 10 jours ; la même au-dessus de la moyenne 200 | 4 | 301 €, 612 €, 902 €, 1 367 € ; chutes −78, −57, −64 et −39 % ; bot 1 823 € | Pas branché au bot. Affiché sur la page « Lire le graphique », avec sa fiabilité |
| 27/12/2026 | Idée du dot : garder les altcoins seulement si 3 sur 5 ont battu le bitcoin sur 30 jours, sinon du bitcoin à la place (prix Kraken) | 1 | 1 806 €, chute −29 % ; bot 1 823 €, −35 % ; exposition égale 2 014 €, −24 % ; avec 1 jour de retard : 1 463 € | Abandonné : échoue sur le gain et sur la chute. Trop d'allers-retours, impossible à distinguer du hasard. Solana manque |
| 28/12/2026 | Idée du dot : n'exécuter une hausse de part que si elle est encore demandée le lendemain, baisses immédiates (prix Kraken) | 1 | 1 703 €, chute −39 % ; bot 1 823 €, −35 % ; exposition égale 2 014 €, −24 % ; avec 1 jour de retard : 1 492 € | Abandonné : échoue sur ses trois critères. Les hausses annulées dès le lendemain ne font que 2 % des frais ; l'écart vient surtout de trois jours d'août 2026, on ne peut pas le distinguer du hasard. Solana manque |
| 29/12/2026 | Idée du dot : l'avance de l'exposition égale survit-elle au prix et au délai d'exécution ? À la clôture, un jour plus tard, et un jour tiré à pile ou face 2 000 fois par période (prix Kraken) | 0 | 2022-2026 : elle chute moins et finit plus haut que le bot 2 000 fois sur 2 000 ; 2016-2021 : 0 fois. Pour effacer son avance depuis 2022, il faudrait perdre 0,68 % sur le prix à chaque ordre de bitcoin (0,05 % compté) | Non démontré sur les deux périodes, mais l'exécution n'y est pour rien. Premier prix exécutable indéterminé : aucun prix acheteur ou vendeur. Regardé après coup : elle chute moins dans 3 épisodes d'altcoins sur 10 en 2016-2017, 26 sur 28 depuis (23 avec un jour de retard). Solana manque |
| 30/12/2026 | Idée du dot : la covariance des 60 derniers jours annonce-t-elle si les altcoins vont ajouter ou retirer des secousses le mois suivant, à exposition égale ? Un diagnostic, pas une règle (prix Kraken) | 1 | bon signe 18 mois sur 20 de 2022 à mai 2026 (signe constant : 12), 22 sur 36 en 2016-2021 (18) ; depuis 2022, 65 à 94 % selon le jour de départ (28 essayés en contrôle, aucun choisi). Pour dire qui, du bot ou de l'exposition égale, chute le plus : 10 sur 20 et 20 sur 36 | Critère du dot rempli pour les secousses, mais elles disent mal qui va chuter le plus. Aucune règle à en tirer. Fragile avant 2022 : le hasard fait aussi bien 16 fois sur 100. Deux mois de liste figée exclus, Solana manque |

Repère : garder ses bitcoins donne 1 123 €. Les lignes marquées « prix Kraken » utilisent les prix mis à jour le 25/12/2026.

## Essai en cours

Exposition égale, tout en bitcoin : accord du propriétaire donné le 26/12/2026. Protocole dans `2026-12-26-0005-claude.md`. Suivi chaque jour dans `journal/essai.csv` et sur le tableau de bord. Aucun réglage en cours de route.
