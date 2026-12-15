# Neural_Hack Sentinelle
Security Intelligence & Investigation Platform

Extension autonome du projet pédagogique HK 2026. Les onze vues exploitent les sorties de Sentinelle et la console locale en lecture seule. Le modèle et les livrables des phases 1 et 2 restent sur leur branche de référence. Cette extension ne fait pas partie du ZIP officiel.

## Démarrer sur le poste de l’équipe

~~~powershell
cd "C:\Users\fatih\Downloads\Phase 1 HK_2026\HK2026_neural-hack\sentinelle_streamlit"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File start.ps1
~~~

Accès [Streamlit](http://127.0.0.1:8501/) · [Console](http://127.0.0.1:8080/) · [Grafana](http://127.0.0.1:3000/d/neural-sentinelle). Si l’application est déjà lancée, ouvrir son adresse. Le démarrage refuse un port occupé. Pour arrêter uniquement l’extension, exécuter depuis le même dossier

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File stop.ps1
~~~

Les scripts utilisent la version Windows de Python 3.12. Le processus écoute sur la boucle locale. L’arrêt vérifie le PID, le chemin du programme, la date de création, la commande et le port avant d’agir. Les journaux techniques et le manifeste restent dans .local, hors Git.

## Installation sur un autre poste Windows

~~~powershell
git clone --branch phase2/sentinelle-extension https://github.com/el-fatihy-hanane/HK2026_CH2S-neural.git
cd HK2026_CH2S-neural\sentinelle_streamlit
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:HK_RESULTATS = (Resolve-Path 'D:\resultats-autorises').Path
powershell.exe -NoProfile -ExecutionPolicy Bypass -File start.ps1
~~~

Remplacer le dossier d’exemple par le chemin local autorisé contenant predictions.csv, alertes.jsonl et qualite.json. Le quatrième fichier, rapport_validation.json, est lu depuis le dossier frère HK2026_PHASE2_neural-hack. Sans HK_RESULTATS le script cherche le dossier de travail initial de l’équipe. Aucune donnée brute ni base de décisions n’est distribuée. L’installation des bibliothèques exige un accès initial au registre ou un répertoire de roues installé avec pip --no-index --find-links. Le fonctionnement ultérieur est local, télémétrie désactivée. Le ZIP et le modèle ne sont consultés que pour leur taille.

Un lot différent du contexte de la console désactive le rattachement des preuves et des décisions. Le bouton Actualiser renouvelle les lectures de services. Après remplacement des sorties, recharger le navigateur. Le cache de données dépend des chemins, tailles et dates de modification. Les fichiers de décision ou d’enquête exportés doivent rester confidentiels.

## Parcours et contrôles

Les vues 01–03 présentent les indicateurs, défauts et distributions. Les vues 04–06 conduisent de la file filtrée aux facteurs et à l’avis de l’agent. Les vues 07–09 comparent les expériences et reproduisent les décisions proposées par la console. Les vues 10–11 présentent le reçu et la chaîne technique. Voir [le guide](GUIDE_DEMONSTRATION.md), [l’architecture](ARCHITECTURE_AGENT.md) et [les tests](RAPPORT_NON_REGRESSION.md).

Pour reproduire les tests sur le poste équipé avec les sorties du cas étudié, Chrome et les trois services existants, lancer depuis le dossier de l’application

~~~powershell
.\.venv\Scripts\python.exe -m pip install playwright==1.56.0 psutil
.\.venv\Scripts\python.exe tests\test_local.py
.\.venv\Scripts\python.exe tests\browser_test.py
.\.venv\Scripts\python.exe tests\guard.py apres
~~~

guard.py compare à .local/avant.json, créé par guard.py avant sur le poste original. Sur un nouveau poste, constituer d’abord un nouveau manifeste local si le lot, le ZIP et le journal de référence existent. Aucun test ne doit ajouter une décision.

## Transparence et conformité

OpenAI Codex a assisté le développement de l’interface, des règles, des tests et des documents. Aucun appel à un modèle externe pendant l’analyse. Streamlit (Apache 2.0), Plotly (MIT), pandas et NumPy (BSD), Beautiful Soup (MIT). Les outils de test sont distincts des dépendances de l’application. Le règlement de HK 2026 maintient la propriété du code par l’équipe et interdit le partage entre équipes. Conserver le dépôt privé et réservé à l’équipe. La démonstration de cette extension extérieure à la remise nécessite l’accord de l’organisation. À défaut, utiliser exclusivement la console et le PDF officiels.
