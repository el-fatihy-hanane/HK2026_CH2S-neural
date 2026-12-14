# Neural_Hack — Chronique de confiance

Phase 1 Dataverse 5.0 · Prouver sans surveiller

**[Démarrer, tester et démontrer depuis PowerShell](START_HERE.md)**

Le projet reçoit des lots signés et archive des preuves vérifiables. Les enquêteurs voient des pseudonymes par défaut. Le déchiffrement exige deux approbations. L’effacement détruit la clé de la personne tout en préservant les preuves d’intégrité.

## Démarrage

Utiliser Docker Desktop Linux amd64 avec Compose v2 et les neuf images locales du kit. Le jury fournit les paramètres HK_ du contrat. Sur le poste de l’équipe, conserver le fichier privé existant. Sur une machine de démonstration neuve, lancer py -3.12 scripts/init_env.py main une fois si aucun secret n’est fourni. Ne jamais remplacer les clés d’une pile existante.

~~~powershell
docker compose build --pull=false api
docker compose up -d --pull never
docker compose ps -a
Invoke-RestMethod http://localhost:19443/health
~~~

L’API et Swagger sont accessibles sur 19443, Grafana sur 19300. Ne pas exposer cette installation DEV au public. Les seuls ports publiés sont ceux de l’API et de Grafana. La base et les archives restent sur le réseau interne. Le script stop conserve les volumes. Sur une installation neuve, PostgreSQL applique les migrations 001 à 006 au premier démarrage. Les volumes de l’équipe possèdent déjà ces migrations.

## Résultats locaux finaux

FastAPI valide les lots signés. PostgreSQL et TimescaleDB conservent les événements minimisés, la chaîne et les tâches durables. MinIO reçoit les trois copies chiffrées. Prometheus et Grafana suivent le traitement.

Au palier court de 60 lots de 500, les 30 000 événements ont été persistés en 9,438 s, soit 3 179 événements/s. La p99 serveur de 3,4 s dépasse la cible de 50 ms. Le pic local B a reçu 100 corps HTTP complets en 0,989 s, avec dix acceptations et 90 refus attendus. Le délai maximal de réplication de 9,528 s dépasse les cinq secondes demandées. Voir PERFORMANCE_REPORT.md et PREUVES.md.

Depuis cette racine après le build, lancer les tests puis arrêter sans supprimer les volumes.

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/test-all.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/stop.ps1
~~~

## Documentation

- [Architecture et trajet d’un log](docs/ARCHITECTURE.md)
- [Conformité et points ouverts](docs/CONFORMITE_SUJET.md)
- [Exécution](docs/GUIDE_EXECUTION.md), [démonstration](docs/GUIDE_DEMONSTRATION.md), [tests](docs/GUIDE_TESTS.md)
- [Grafana](docs/GUIDE_GRAFANA.md), [dépannage](docs/GUIDE_DEPANNAGE.md), [équipe](docs/GUIDE_EQUIPE.md)
- [Qualification](QUALIFICATION.md), [preuves](PREUVES.md), [performance](PERFORMANCE_REPORT.md), [audit](AUDIT_FINAL.md)

Les scripts de démonstration ciblent une pile dédiée. Les tests de panne, de corruption et d’effacement ne doivent jamais viser des données réelles. Les fichiers de mesure de la cinquième passe se trouvent sous preuves/. Les rapports historiques restent hors du rendu.

## Logiciels, licences et assistance

OpenAI Codex a assisté l’équipe pour l’analyse, les modifications du code, les commandes, les tests et la rédaction. L’équipe reste responsable du rendu. Socle, contrats, hklib, vecteurs et générateur DEV fournis par l’organisation.


Python sous PSF-2.0, FastAPI et Pydantic sous MIT, Uvicorn sous BSD-3-Clause, psycopg sous LGPL-3.0, cryptography sous Apache-2.0 ou BSD, client MinIO et prometheus-client sous Apache-2.0. Images TimescaleDB sous licences Apache-2.0 et Timescale, MinIO et Grafana sous AGPL-3.0 avec exceptions des composants, Prometheus et exporteurs sous Apache-2.0. Détails dans les métadonnées des roues et la liste de licences du kit. pytest sous MIT est un outil de développement externe. Aucune dépendance de production téléchargée.

