# Protocole du test des figures, écrit avant tout calcul de gain (26/12/2026 09:50, règles figées : 675ca3daa039c0e3)

Question : une figure confirmée annonce-t-elle la suite mieux qu'un jour pris au hasard ?

**Données**
- A. Bitcoin en dollars (Bitstamp), bougies d'un jour, 2013 à 2026. C'est le test principal, pour les 63 figures.
- B. Mêmes règles sur les bougies de 4 h et de 1 h.
- C. Altcoins : clôtures du jour seulement, donc pas de bougies japonaises, uniquement les dessins et les niveaux. Une crypto ne compte que les mois où elle était dans la liste de l'époque.

**Mesure principale** : le mouvement sur les 10 bougies qui suivent la clôture de confirmation, dans le sens annoncé.
Comparaison : toutes les bougies de la même crypto, même période. 5 et 20 bougies en contrôle.

**Hasard** : les dates des signaux sont décalées en bloc, 10 000 fois. p = part des décalages qui font aussi bien ou mieux.

**Une figure « a fait ses preuves » si** : au moins 20 cas sur 2013-2021, un avantage positif avec p corrigé (Holm, toutes les figures testées) sous 5 %,
puis, sur 2022-2026 jamais regardé avant, un avantage encore positif avec p sous 5 %. Critère moins sévère noté à part : Benjamini-Hochberg à 10 %.

**Stratégies, cinq en tout, aucune autre** (bitcoin, frais 0,25 % + glissement, 1 000 €, 2016-2021 puis 2022-2026) :
1. Tout le manuel : dedans après un signal haussier, dehors après un baissier, le dernier signal gagne.
2. Sans les bougies japonaises : dessins et niveaux seulement.
3. La balance : somme des signaux des 10 derniers jours, dedans si positive, dehors si négative.
4. La balance, avec achat seulement au-dessus de la moyenne des 200 jours.
5. Seulement les figures qui passent le premier filtre (2013-2021).
À battre : bot actuel, bitcoin seul, garder ses bitcoins.

**Contrôles secondaires** : trade avec stop à 2 amplitudes, objectif à 4, 20 bougies au plus, contre des entrées au hasard ; cassures avec ou sans gros volume.

Une seule version des règles. Elles ont été ajustées à l'œil sur la forme des dessins, jamais sur ce qui se passe après.

**Écarts au protocole** : la stratégie 5 n'a rien à jouer, aucune figure n'ayant passé le premier filtre sur un jour. La page affiche la stratégie 3. J'ai aussi regardé un signal plus exigeant (somme de 2 au lieu de 1) : pas mieux que le hasard non plus.
