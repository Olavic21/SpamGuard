# Réponses aux questions de cours : SpamGuard

## Étape 1 : évaluation du modèle

### Question 1 : exactitude d'un modèle qui répond toujours « ham »

Sur le jeu de test (1 115 messages, dont 966 ham), ce modèle obtient une exactitude de 966 / 1 115 ≈ 0,866, soit environ 87 %. Sur l'ensemble du dataset, la proportion de ham est la même (environ 87 %).

Cette valeur paraît bonne alors que le modèle ne détecte aucune arnaque : son rappel et sa précision sur la classe spam valent 0. L'exactitude seule est donc trompeuse dès que les classes sont déséquilibrées. Il faut examiner la précision, le rappel et le F1 de la classe minoritaire (spam).

### Question 2 : faux positif ou faux négatif pour un filtre anti-arnaque

Le faux négatif (une arnaque classée comme ham, donc qui passe) est le plus grave. L'utilisateur est directement exposé au risque : vol de données, perte d'argent. Le faux positif (un message légitime bloqué) est gênant, mais réversible, car l'utilisateur peut consulter les messages filtrés.

La métrique à surveiller en priorité est donc le rappel sur la classe spam. Naive Bayes laisse passer 13 arnaques sur 149 (rappel 0,913), la régression logistique en laisse passer 10 (rappel 0,933). Il faut toutefois garder une précision élevée : Naive Bayes bloque un seul message légitime, la régression logistique en bloque 9.

## Étape 5 : que devient l'historique après fermeture de l'application ?

L'historique est stocké dans `AnalyseRepository`, un singleton qui vit en mémoire vive. Quand l'utilisateur ferme l'application, le processus est arrêté et la mémoire est libérée : l'historique disparaît.

Pour le conserver, il faut l'écrire sur le stockage du téléphone, par exemple :
- dans un fichier JSON, en le sérialisant avec Gson (comme pour l'API) ;
- ou dans une base SQLite, avec des requêtes d'insertion et de lecture.

Le principe est celui du TP « Carnet de Personnes » : sauvegarder les données à chaque modification, puis les recharger au démarrage.

## Étape 4 : test d'un SMS d'arnaque en français

[À compléter : indiquer le SMS testé, le verdict et le pourcentage affichés par l'application, puis expliquer ce que ce résultat révèle sur la limite du dataset anglais. Par exemple : le modèle a-t-il reconnu l'arnaque ? Quels mots ont pu le tromper ? Un dataset en français améliorerait-il le résultat ?]