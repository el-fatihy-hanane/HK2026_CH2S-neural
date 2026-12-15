# Démonstration de l’équipe

**Avant l’entrée du jury** — Brancher le poste, démarrer Docker et suivre START_HERE, étapes 1 et 3. Conserver le dossier results, la version de rapport et le volume des décisions qui ont servi à la démo. Les autres jeux ou un nouveau rapport ont leur propre contexte. Préparer les onglets ci-dessous et ouvrir le PDF en local. Ne pas relancer l’entraînement pendant la soutenance.

| Étape | Commande PowerShell | Page | Indicateur et résultat du lot mesuré | À dire | Repli |
|---|---|---|---|---|---|
| D1 | Invoke-RestMethod http://127.0.0.1:8080/sante | [Accueil](http://127.0.0.1:8080/) | 1 478 772 événements et 1 000 alertes. Exploiter. | Nous fusionnons les copies avant de compter. Le défaut principal touche 0,86 % du lot. | Diapo 2 et qualite.json |
| D2 | Get-Content rapport_validation.json -First 38 | Accueil, détail D2 | mAP 0,889. Surveiller exfiltration et sqli. | La fréquence du jour indique une dérive possible. Les AP se mesurent sur les jours étiquetés. | Diapo 5 |
| Grafana | Invoke-RestMethod http://127.0.0.1:3000/api/health | [Tableau](http://127.0.0.1:3000/d/neural-sentinelle) | 4 rangées. Quatre journées de mars, décision en tête. | Les séries excluent les dates perdues. | Actualiser, sélectionner mars 2026 ou afficher la console |
| D3 | Start-Process 'http://127.0.0.1:8080/alerte?id=e38e70e1be8f8f99b' | [Alerte et décision](http://127.0.0.1:8080/alerte?id=e38e70e1be8f8f99b) | 386 événements, p95 de 74. Décision ESCALADER. | La liaison temporelle reste probable. Nous examinons la requête sans blocage automatique. | Diapos 7 et 8 |
| Journal | Start-Process 'http://127.0.0.1:8080/journal' | [Décisions](http://127.0.0.1:8080/journal) | Décision 1, le 15 décembre 2026 à 11 h 42 min 20 s UTC, empreinte commençant par 692be3d82ec7. | Montrer auteur, motif et version. Une nouvelle décision s’ajoute. Ne pas ressaisir la première. | Diapo 8. Revenir au jeu initial et au même volume. |
| Phase 1 | Invoke-RestMethod http://127.0.0.1:29443/health | [Preuve](http://127.0.0.1:8080/preuve) | Trois copies concordantes. Merkle, garde et audit valides. | Nous avons archivé une transformation de démonstration. La preuve débute à l’ingestion. | Diapo 9 et reçu ci-dessous |
| D4 | & $py tests/soc.py $env:HK_RESULTATS | Accueil, D4 | Déployer avec réserves. Temps, mémoire, mAP stable. | Le responsable décide si les limites sont acceptables. | Diapo 12 et rapport |

## Reçu de l’ingestion de démonstration
- Alerte type sqli, événement e38e70e1be8f8f99b, le 23 mars 2026 à 10 h 03 min 05,238 s UTC. Score 0,999988795, priorité 1,919988795. Facteurs HTTP associés probables, valeur du paramètre 44,3 (p95 de 7), compte absent ou anonyme et 386 événements de la source (p95 de 74). Baisses de score 0,150644, 0,056523 et 0,013666.
- Ingestion du 15 décembre 2026 à 11 h 36 min 41 s UTC. Deux événements dans le lot 5a9d3fe4-76fb-42c4-8604-96e073be262c. Le premier correspond au log d72d17d8-0421-5ce9-945d-c1690cca80bb. Signature P-256 vérifiée et difficulté de travail 8.
- Racine de Merkle vérifiée 4fd35a0b4a5b7634b3761b35233904a0a135fd09f4c9048dbf2068e330be85e5.
- Recherche masquée autorisée et auditée à 11 h 36 min 44 s UTC. Les trois objets concordent. Les deux copies protégées, la chaîne de garde et la chaîne d’audit ont été vérifiées. La décision D3 a suivi ce contrôle technique. Un nouveau rejeu produira un autre lot.

Le journal et le reçu dynamique restent sur la machine de l’équipe. Une installation neuve ne précharge aucune décision. Le reçu affiché dans la console est produit par l’adaptateur lors du contrôle, sans vérification continue. Sur le lot du jury, choisir une alerte réellement disponible et demander la décision de l’analyste présent.

## Contrôle de persistance
Lancer depuis la soumission, après l’étape 3 du guide.

~~~powershell
docker compose -f dashboard/docker-compose.yml restart admin
Invoke-RestMethod http://127.0.0.1:8080/sante
Start-Process 'http://127.0.0.1:8080/journal'
~~~

Attendre le retour du service si nécessaire. Comparer la référence du lot, l’heure, le motif et le préfixe de l’empreinte. Ouvrir « Toutes les décisions » pour retrouver l’objet initial. Le champ Accord indique si la recommandation a été validée telle quelle. L’escalade correspond à une revue supplémentaire.
