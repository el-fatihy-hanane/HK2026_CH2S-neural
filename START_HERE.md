# Neural_Hack — Chronique de confiance

## Point de départ unique · Windows PowerShell 5.1

Le nom technique neural-hack respecte les minuscules et tirets du kit. Les scripts se lancent depuis le dossier ci-dessous. Conserver le kit officiel voisin pour le générateur et les validateurs. Sur ce poste le fichier .env existant conserve le nom du projet Docker et donc les volumes. Ne pas le remplacer. Sur une installation vierge sans aucune donnée, fournir les variables du jury ou créer des secrets DEV une seule fois avec py -3.12 scripts/init_env.py main. Les neuf images locales sont nécessaires.

~~~powershell
Set-Location "$HOME\Downloads\Phase 1 HK_2026\HK2026_neural-hack"
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONPATH='api;api/tests'
docker version
docker compose version
py -3.12 -c "import cryptography; print(cryptography.__version__)"
if (!(Test-Path .env)) { py -3.12 scripts/init_env.py main }
docker image ls --filter 'reference=hk2026/*'
docker context show
docker compose config --images
docker compose build --pull=false api
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/start.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/status.ps1 -Stats
Invoke-RestMethod http://localhost:19443/health
(Invoke-WebRequest -UseBasicParsing http://localhost:19443/metrics).Content
Start-Process http://localhost:19300
Start-Process http://localhost:19443/docs
docker compose logs --tail 20 -f api hot
~~~

Quitter les logs avec Ctrl+C. Le navigateur montre la Synthèse puis Swagger. Onze services tournent et storage-init est sorti avec le code 0. Vérifier les quatre healthy, les nombres SQL, la file, l’inventaire, fsync et synchronous_commit. Les statistiques sont instantanées. Si le port est occupé, identifier l’autre projet avant d’agir. Les tests unitaires utilisent les roues Linux de l’image API et montent les tests et le kit en lecture seule. Le client Windows nécessite Python 3.12 avec cryptography du kit déjà installé. Si une image manque, charger les images homologuées hors ligne avant le build.

## Laboratoire de démonstration

Arrêter la pile principale avant toute autre pile. Les commandes suivantes utilisent des ports et volumes distincts. La première exécution génère un fichier privé tmp/.env dans le projet si nécessaire. Le conserver avec les volumes. Le générateur DEV du kit reste l’autorité de test. Keys vérifie aussi une nouvelle clé P-256.

~~~powershell
function Invoke-NeuralScript([string]$ScriptName) {
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File "scripts/$ScriptName.ps1" @args
    if ($LASTEXITCODE) { throw "Echec du script $ScriptName" }
}
Invoke-NeuralScript stop
Invoke-NeuralScript start -Lab -Build
Invoke-NeuralScript status -Lab -Stats
Start-Process http://localhost:29300
Start-Process http://localhost:29443/docs
Invoke-NeuralScript demo Routes
Invoke-NeuralScript demo D
Invoke-NeuralScript demo G
Invoke-NeuralScript demo Cold
Invoke-NeuralScript demo Worm
Invoke-NeuralScript demo Keys
Invoke-NeuralScript demo Refusals
Invoke-NeuralScript demo C
Invoke-NeuralScript demo F
Invoke-NeuralScript demo Dash
~~~

| Commande demo | Ce que fait le script | Résultat et observation | Si échec |
|---|---|---|---|
| Routes | Génère, signe et poste deux lots via le générateur officiel, recherche, vérification, approbations et effacement de test | 202 puis 429, dix routes PASS dans la console | Vérifier heure, empreinte DEV et fichier privé du lab |
| D | Clé, signature, horloge, rejeu concurrent, 100 lots distincts | D PASS et chaîne unique | Examiner les codes et les logs API |
| G | Recherche par log_id, dossier, motif, limite et approbations, effacement et audit | G PASS, vue masquée puis autorisée puis illisible | Ne pas réutiliser des clés de la pile principale |
| Cold | Lecture indépendante des trois versions sans HOT visible | SHA, Merkle, audit et garde valides | Attendre une réplication complète |
| Worm | Inspection des objets et manifestes, suppression de sondes uniquement | COMPLIANCE 365, suppression refusée, SHA et racine | Vérifier storage-init |
| Keys | Transaction annulée avec nouveaux secrets | PASS dans la console | Contrôler les dépendances du conteneur |
| Refusals | Comparaison SQL et inventaire de toutes les versions | Aucun UUID refusé hors rejeu dans les archives | Vérifier les versions historiques du laboratoire |
| C | Modifie un octet N1 et son hash voisin sur un lot neuf | C PASS, incident puis restauration | Examiner integrity/status et le temps de relecture |
| F | Arrête N2 et redémarre l’API du laboratoire | F PASS après reprise, consulter F3 et F7 | Relancer N2 selon GUIDE_DEPANNAGE |
| Dash | Interroge les 29 séries et les cibles Grafana | Lignes avec nombre, minimum et maximum | None désigne une série vide |

## Mesures et contrôles approfondis

Exécuter les commandes suivantes dans la même fenêtre. Pour économiser du temps, test-all -Lab remplace les démonstrations individuelles. Ne pas rejouer toutes les charges par défaut. Chaque lot valide ajoute des objets à rétention longue.

~~~powershell
Invoke-NeuralScript test-all
py -3.12 scripts/neural_generator.py Valid
py -3.12 scripts/neural_generator.py Invalid
Invoke-NeuralScript benchmark B
Invoke-NeuralScript benchmark Short
Invoke-NeuralScript demo Scale
~~~

B propose 50 000 événements et imprime les refus, la difficulté et la latence de santé. Short écrit les cinq paliers dans preuves/profile-run*.json. Scale complète le stock à 2 000 lots puis teste une corruption pendant l’ingestion. Vérifier la file avant de conclure à un retard. La commande facultative pour la charge longue est **Invoke-NeuralScript benchmark A**. Elle est réservée au laboratoire lorsque les paliers sont satisfaisants. Le mode de profilage ajoute un coût. Pour les contrôles SQL et Grafana complémentaires, lancer les commandes suivantes dans un processus PowerShell dédié au laboratoire.

~~~powershell
. ./scripts/common.ps1
Assert-Lab
py -3.12 api/tests/replica_test.py
py -3.12 api/tests/grafana5.py
py -3.12 api/tests/live_panels.py
Get-Content -Raw api/tests/diagnostic.py | docker compose exec -T api python -
Get-Content -Raw api/tests/lag5.py | docker compose exec -T api python -
~~~

replica_test chronomètre C et F. grafana5 lit les variations sur quarante minutes. live_panels émet des rejeux et des accès refusés pendant les requêtes. diagnostic interroge Prometheus et les exporteurs par le réseau interne. lag5 exige 60 lots de 500 déjà répliqués, vérifie leurs SHA et leurs manifestes. Fermer cette fenêtre ensuite.

## Retour à la pile principale et remise

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/stop.ps1 -Lab
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/start.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/status.ps1
Set-Location '../Phase 1 HK_2026'
py -3.12 KIT/validator-public/validate.py --submission ../HK2026_neural-hack --base-url http://localhost:19443 --report ../HK2026_neural-hack/preuves/validation/live.json
py -3.12 KIT/scripts/preflight-submission.py ../HK2026_neural-hack --stage final
Set-Location ../HK2026_neural-hack
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/pack.ps1 -Label version-suivante
~~~

La validation publique doit réussir. Le préflight retourne un échec tant que des cases restent ouvertes. Le script pack appelle remettre.py dans un répertoire neuf, vérifie le ZIP puis l’extrait. Choisir un nouveau libellé à chaque essai. Ne transmettre aucun dossier extrait, aucun fichier .env ni les répertoires de travail. La remise officielle exige une décision de l’équipe.


## Test hors ligne de la copie extraite

Depuis le projet principal, arrêter la pile, puis se placer dans le dossier de l’extrait neuf créé par pack.ps1. Le test refuse un .env existant et des volumes déjà utilisés. Choisir un identifiant neuf commençant par hk2026-check-. Les deux réseaux sont internes et la construction est sans réseau. Le test lit health, tente une connexion TCP extérieure sans envoyer de données, contrôle l’absence de route par défaut et arrête la pile de vérification. Conserver le .env généré uniquement avec ses volumes privés.

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/stop.ps1
Push-Location ../version-suivante/extrait/HK2026_neural-hack
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/offline.ps1 -ProjectId hk2026-check-repetition
Pop-Location
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/start.ps1
~~~


## Installation sur un autre poste et répétition sans perte

Depuis le parent contenant Phase 1 HK_2026/KIT, utiliser un dépôt privé déjà publié par le responsable. Cette opération dépend du futur dépôt distant.

~~~powershell
$origin = Read-Host 'URL du dépôt privé'
git clone $origin HK2026_neural-hack
Set-Location HK2026_neural-hack
~~~

Reprendre les commandes de démarrage depuis cette racine. Vérifier les neuf références avec la liste du kit. Une erreur de clé ou de port impose de retrouver le fichier de configuration du bon projet. Ne jamais régénérer une clé pour un volume existant.

Valid et Invalid utilisent chacun 500 événements, sur le laboratoire uniquement. Lire codes dans le JSON de sortie, respectivement 202 et 429. Pour la montée, utiliser les commandes suivantes après le démarrage du laboratoire. Les trois quantiles sont p50, p95 et p99 en ms. Un miss désigne un créneau abandonné avant envoi. Une erreur de transport ne prouve pas un refus. Comparer avec le compteur custody. Le mode OfficialA utilise le code du kit et peut dépasser la fraîcheur.

~~~powershell
py -3.12 scripts/neural_generator.py A --rate 2 --seconds 2
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/benchmark.ps1 -Case A
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/benchmark.ps1 -Case OfficialA
~~~

Pour observer la base de la pile principale sans exposer de contenu, exécuter ce bloc depuis la racine. Pour le laboratoire, exécuter d’abord . ./scripts/common.ps1 puis Assert-Lab dans une console dédiée. Vérifier que les refus restent séparés et que deliveries revient à zéro après reprise. Si la file persiste, consulter les journaux des stockages et de l’API.

~~~powershell
'select count(*) from events; select count(*),count(distinct previous_hash) from custody; select cause,count(*) from rejections group by cause; select node,count(*) from deliveries group by node; select count(*) from integrity_incidents; select action,result,count(*) from audit_log group by action,result;' | docker compose exec -T hot sh -c 'psql -X -U $POSTGRES_USER -d $POSTGRES_DB'
~~~

Pour une réinitialisation explicite sans destruction, arrêter les piles, puis suivre la section de test hors ligne avec un nouvel extrait et un nouveau ProjectId par membre. Vérifier les quatre dépendances et la sortie du test. Garder les volumes et leur fichier privé. Consigner le résultat dans docs/GUIDE_EQUIPE.md. Ne pas employer down -v.

Après pack, depuis la racine, comparer les deux valeurs suivantes. En cas de différence, suspendre la remise.

~~~powershell
Get-FileHash ../version-suivante/HK2026_neural-hack.zip -Algorithm SHA256
Get-Content ../version-suivante/HK2026_neural-hack.sha256
~~~

## Lecture des derniers essais

Les commandes précédentes et les ports sont inchangés. Dans le laboratoire, benchmark Short reproduit les paliers de preuves/profile-final8.json. Le débit mesuré inclut la fin des écritures durables. Pour benchmark B, comparer sent_in_window, codes, elapsed et probes. Les horodatages body_complete_s des lignes PROFILE du laboratoire indiquent la fin de réception avant parsing. Pour le dernier essai, voir preuves/pass8/B.json. La commande benchmark A lance la campagne longue, encore hors cible sur cette machine.
