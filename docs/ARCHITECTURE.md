# Du log signé à la preuve consultable

~~~mermaid
flowchart LR
 G[Générateur DEV] -->|POST signé| A[FastAPI]
 A --> V[Structure et PoW]
 V --> H[Hash, clé, signature et horloge]
 H --> R[Verrou anti-rejeu]
 R --> P[HMAC, AES-GCM et Merkle]
 P --> DB[(TimescaleDB)]
 DB -->|commit durable| OK[202]
 DB --> Q[File persistante]
 Q --> N1[N1 versionné]
 Q --> N2[N2 COMPLIANCE]
 Q --> N3[N3 COMPLIANCE]
 N2 -->|version vérifiée| N1
 DB --> I[Contrôle SHA-256]
 N1 --> I
 I --> J[Incident et audit]
~~~

## Composants à ouvrir pendant la démonstration

| Fichier | Rôle |
|---|---|
| docker-compose.yml | Douze services et limites de ressources. Seules les interfaces API et Grafana publient un port. |
| api/Dockerfile et vendor/wheels | Construction Python sans index de paquets distant. Le processus tourne sans privilèges root. |
| api/app/main.py | Cycle de vie ASGI, pool PostgreSQL, métriques, sondes, lancement et arrêt des tâches. |
| routes.py et pipeline.py | Admission bornée, parsing, fenêtre PoW commune et sept contrôles. La clé du générateur est épinglée par empreinte. |
| hklib.py | Contrat canonique fourni, empreintes SHA-256, pseudonymes et preuves Merkle. |
| writer.py et ledger.py | Coordination transactionnelle, clés des personnes, événements, file, garde et audit. |
| directory.py et access.py | Index compact, recherche limitée, approbations, déchiffrement et destruction logique de clé. |
| init_storage.py et storage.py | Initialisation MinIO, relecture des copies, reprise et traitement des incidents. |
| db/migrations/001 à 006 | Socle SQL, preuves et file, lecteur Grafana, répertoire par lot, LZ4 et report des tentatives. |
| monitoring/ | Prometheus interroge l’API, MinIO et les exporteurs. Grafana interroge Prometheus et PostgreSQL. Les fichiers jury sont fournis. |
| api/tests et scripts | Génération, scénarios, vérification sur les données réelles et commandes PowerShell. |

## Pourquoi une seule chaîne

Un processus Uvicorn maintient le compteur glissant d’une seconde. Le calcul cryptographique de lots distincts peut se chevaucher sur les threads. La validation prépare les feuilles à partir des mêmes octets que la signature. Le consommateur unique prend au plus quatre lots déjà présents, sans minuterie de regroupement. Il verrouille les identifiants triés puis vérifie les rejeux en base. Les clés lues sous verrou partagé ne peuvent pas disparaître au milieu de la préparation.

Les lignes HOT passent par COPY. La même transaction écrit le répertoire, le corps protégé et trois tâches. Le dernier maillon est lu sous verrou transactionnel puis chaque lot prolonge le précédent. L’API confirme après commit. Une panne avant la réponse peut conduire à un 409 lors de la nouvelle tentative du client. Vérifier le batch_id avant de renvoyer.

## Conservation

Le brut personnel est exclu de HOT. Les archives gardent des champs filtrés chiffrés par AES-GCM, avec identifiants du lot et du log comme données authentifiées. La clé aléatoire par personne est elle-même enveloppée. L’effacement laisse une marque empêchant la recréation automatique. Les HMAC sont déterministes et permettent encore des rapprochements.

Une tâche par nœud traite au plus cinq lots à la fois. La file reste en base tant que toutes les copies ne sont pas acquittées. Les versions lues sont comparées aux octets attendus. Les manifestes froids portent les feuilles, la racine et les empreintes. Les événements MinIO donnent la priorité aux versions N1 suspectes. La rotation continue par groupes de huit, jusqu’à 400 par cycle. Une notification manquée peut donc retarder une détection. La valeur de référence reste celle de custody.

