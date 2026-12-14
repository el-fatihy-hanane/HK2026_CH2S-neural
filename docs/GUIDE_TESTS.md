# Lire les tests

Les commandes se trouvent dans START_HERE.md. Distinguer un test unitaire de la mesure de bout en bout. test_hklib.py compare les fonctions de référence aux vecteurs du kit. check_local.py teste aussi la validation, le masquage et la fenêtre. Les tests d’intégration exigent les services actifs.

- routes5.py utilise le générateur officiel et vérifie les dix routes. corpus_local.py utilise les huit cas publics sur le port principal, ajoute des lots et ne doit être lancé que sur des données DEV.
- scenarios.py réalise C, D, F et G sur le laboratoire. replica_test.py mesure les temps à partir de PostgreSQL et de la relance de N2. scale5.py ajoute des lots si nécessaire et maintient l’ingestion pendant une altération.
- archive_check.py compare les marqueurs du lot aux logs et aux objets. cold_read.py substitue une table temporaire vide à HOT dans une transaction, sans attendre une journée. fresh_keys.py annule ses écritures.
- load_local.py préfabrique B. Pour A il produit les lots à l’envoi. profile_local.py préfabrique chaque palier puis enregistre les réponses, les temps et les ressources. snapshot.py exige pg_stat_statements créé dans le laboratoire.
- panels.py lit les requêtes provisionnées par Grafana. Une série vide et une valeur nulle sont deux observations différentes.

Relever le nombre de lots avant et après chaque essai. Un timeout ne signifie pas que la transaction a échoué. Comparer les identifiants et la chaîne avant de répéter une requête. Aucun script de panne ne doit être adapté au port principal.

