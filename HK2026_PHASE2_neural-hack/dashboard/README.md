# Console locale et Grafana

À la racine de la soumission, définir HK_RESULTATS sur le chemin absolu contenant predictions.csv, alertes.jsonl et qualite.json. Le rapport se trouve à la racine du projet. Les deux montages sont en lecture seule.

~~~powershell
docker compose -f dashboard/docker-compose.yml up -d --pull never
docker compose -f dashboard/docker-compose.yml ps -a
Invoke-RestMethod http://127.0.0.1:8080/sante
Invoke-RestMethod http://127.0.0.1:3000/api/health
~~~

Le projet neural-sentinelle utilise les images locales de phase 1. Le service secrets doit se terminer avec le code 0. Les secrets sont créés dans des volumes privés. L’installation du pilote se fait depuis wheels avec --no-index. Les ports 8080 et 3000 sont liés à la boucle locale. Service destiné à un poste de jury de confiance, sans authentification personnelle. Un nom saisi ne prouve pas l’identité. Ne pas publier sur un réseau partagé.

Le contexte est le condensat des trois sorties et du rapport, qui contient la version du modèle livré. Une modification crée un autre contexte. Le journal réapparaît pour un lot identique. Pour une nouvelle exécution, changer HK_RESULTATS et lancer la commande suivante.

~~~powershell
docker compose -f dashboard/docker-compose.yml up -d --pull never --force-recreate admin
~~~

Sur la page d’accueil, développer les détails et accepter ou refuser la proposition du tableau. Pour D3 ouvrir une alerte, contrôler les facteurs, choisir valider, rejeter ou escalader, renseigner auteur et motif puis enregistrer. Une correction se fait par un nouvel ajout. L’opérateur peut lire et ajouter des décisions, sans UPDATE, DELETE ni TRUNCATE. Un verrou transactionnel sérialise les écritures. Le déclencheur horodate et chaîne les empreintes SHA-256. Un administrateur SQL privilégié reste une frontière de confiance. Grafana lit des vues limitées. La page Preuve est séparée des calculs D1–D4 et affiche uniquement le reçu facultatif de démonstration correspondant au lot.

Le tableau Grafana couvre mars 2026 en UTC. Les séries utilisent les dates des événements et excluent la catégorie sans date. Une ligne vide dans la vue des décisions signifie qu’aucune décision n’a encore été saisie pour ce contexte. Le journal reste dans le volume db-data après arrêt. Ne jamais ajouter -v à down.

En cas de panne, contrôler les ports, le chemin, les trois fichiers et `docker compose -f dashboard/docker-compose.yml logs --tail 30 admin db`. Ne pas partager les journaux sans relecture. Vérification SQL sans écriture persistante sous PowerShell 7 avec `Get-Content tests/journal.sql -Raw | docker compose -f dashboard/docker-compose.yml exec -T db psql -U sentinelle -v ON_ERROR_STOP=1`.
