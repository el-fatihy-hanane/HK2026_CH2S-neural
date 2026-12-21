# SENTINELLE — Intelligent Cybersecurity Platform

**CH2S Neural · Hackathon DATAVERSE 5.0 · 2026**

**2ᵉ place nationale parmi 55 équipes**

Hanane El Fatihy · Hajar Elkhouchali · Chaimaâ SAYAHI · Salma BEN-TAHIR

Comment repérer plusieurs campagnes d’attaque quand une seule peut générer des centaines d’alertes ? Notre équipe a conçu SENTINELLE pour protéger les journaux, sélectionner jusqu’à 250 alertes par jour et donner aux analystes les éléments nécessaires pour motiver leurs décisions.

[Présentation de l’équipe](HK2026_PHASE2_neural-hack/CH2S%20Neural_Presentation.pdf) · [Présentation officielle de phase 2](HK2026_PHASE2_neural-hack/presentation/HK2026_PHASE2_neural-hack.pdf) · [Rapport de validation](HK2026_PHASE2_neural-hack/rapport_validation.json)

## Architecture

Les deux phases officielles s’exécutent séparément. La phase 2 analyse des fichiers Parquet sur des journées closes. La console peut aussi présenter un reçu de démonstration de la phase 1.

| Composant | Traitement | Résultat |
| --- | --- | --- |
| [Phase 1 · Infrastructure sécurisée](docs/ARCHITECTURE.md) | FastAPI vérifie les lots signés. PostgreSQL et TimescaleDB conservent les événements minimisés et la chaîne d’intégrité. MinIO stocke trois copies chiffrées. | Les enquêteurs consultent des pseudonymes. Deux approbations sont nécessaires pour déchiffrer les données. Prometheus et Grafana suivent l’ingestion. |
| [Phase 2 · Détection des cybermenaces](HK2026_PHASE2_neural-hack/ARCHITECTURE.md) | Le pipeline fusionne les doublons, harmonise les dates et les unités, puis calcule [87 variables](HK2026_PHASE2_neural-hack/VARIABLES.md) sur les journaux SSH, HTTP et SQL. | La console SOC affiche le risque, la famille proposée, la priorité et trois facteurs explicatifs. PostgreSQL conserve les décisions. |
| [Extension · AI Agent d’investigation](sentinelle_streamlit/ARCHITECTURE_AGENT.md) | Streamlit lit les résultats et consulte la console. Des règles locales distinguent les faits des hypothèses et proposent un plan de vérification. | L’analyste décide dans la console. L’agent ne modifie ni les prédictions ni le journal et ne déclenche aucun blocage. Cette extension est extérieure au rendu officiel. |

Le modèle combine **HistGradientBoosting** pour le risque, **Extra Trees** pour les familles connues et des profils statistiques par source pour les anomalies. Le tri réduit la priorité des répétitions liées à un même acteur. Pour expliquer un score, SENTINELLE mesure sa variation lorsqu’une valeur observée est remplacée par une valeur habituelle.

## Résultats de validation

Apprentissage du 2 au 18 mars 2026, puis validation du 19 au 22 mars sur **1 186 408 événements**. Ces mesures de développement sont distinctes des scores du jury sur les données cachées.

| Indicateur | Baseline | SENTINELLE |
| --- | ---: | ---: |
| Précision moyenne sur les sept familles connues (mAP) | 41,50 % | 88,95 % |
| F1 macro | 58,72 % | 96,99 % |
| Campagnes couvertes à budget égal | 10 sur 31 | 31 sur 31 |

Le score seul couvre 18 campagnes. La diversification en retrouve 13 de plus. La sélection contient encore 80 événements légitimes, ce qui justifie la revue humaine. Voir la [fiche modèle](HK2026_PHASE2_neural-hack/MODEL_CARD.md) et les [mesures de phase 1, limites comprises](PERFORMANCE_REPORT.md).

## Installation et exécution

Utiliser **PowerShell sous Windows**, Git, Python 3.12 avec le lanceur `py` et Docker Desktop en mode Linux amd64 avec Compose v2. Exécuter les blocs dans la même session sur un poste de confiance. Les services sont destinés à un usage local.

**À fournir séparément** — les neuf images Docker du kit déjà chargées, le dossier officiel `Phase 1 HK_2026/KIT` à côté du clone pour les tests, et un fichier Parquet autorisé conforme au schéma de phase 2. Les données, les secrets privés et les volumes ne sont pas distribués. Le modèle entraîné est inclus. Les installations Python sur Windows nécessitent un accès à un registre ou un répertoire de paquets compatible.

~~~powershell
git clone https://github.com/el-fatihy-hanane/HK2026_CH2S-neural.git
Set-Location HK2026_CH2S-neural
$racine = (Get-Location).Path
$phase2 = Join-Path $racine 'HK2026_PHASE2_neural-hack'
~~~

### Phase 1 · API et supervision

Sur une installation neuve sans configuration fournie, générer le fichier privé une seule fois. Conserver les clés d’origine pour tout volume existant.

~~~powershell
if (-not (Test-Path .env)) { py -3.12 scripts/init_env.py main }
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/start.ps1 -Build
Invoke-RestMethod http://127.0.0.1:19443/health
~~~

[API](http://127.0.0.1:19443/docs) · [Grafana phase 1](http://127.0.0.1:19300) · [Guide de démarrage](START_HERE.md)

### Phase 2 · Prédiction, console SOC et Grafana

Choisir le fichier à analyser au moment de l’exécution. Chaque lot reçoit un dossier de sortie distinct à côté du dépôt. Charger uniquement un modèle de confiance.

~~~powershell
Set-Location $phase2
py -3.12 -m venv .venv
$ml = Join-Path $phase2 '.venv\Scripts\python.exe'
& $ml -m pip install -r requirements.txt
$source = (Resolve-Path -LiteralPath (Read-Host 'Chemin du fichier Parquet')).Path
$env:HK_RESULTATS = Join-Path (Split-Path $racine) ('resultats-' + (Get-Date -Format yyyyMMdd-HHmmss))
& $ml predict.py --input $source --output "$env:HK_RESULTATS\predictions.csv" --explain "$env:HK_RESULTATS\alertes.jsonl" --quality "$env:HK_RESULTATS\qualite.json"
if ($LASTEXITCODE -ne 0) { throw 'Prédiction interrompue' }
docker compose -f dashboard/docker-compose.yml up -d --pull never
docker compose -f dashboard/docker-compose.yml ps -a
~~~

Attendre la fin du chargement puis vérifier [la santé de la console](http://127.0.0.1:8080/sante). Ouvrir la [console SOC](http://127.0.0.1:8080) et [Grafana phase 2](http://127.0.0.1:3000/d/neural-sentinelle). Pour changer de lot, suivre le [guide de la console](HK2026_PHASE2_neural-hack/dashboard/README.md).

### Extension Streamlit

Conserver la même variable `HK_RESULTATS`. L’agent se lance avec [Streamlit](http://127.0.0.1:8501) dans la vue **Investigation Assistant**.

~~~powershell
Set-Location (Join-Path $racine 'sentinelle_streamlit')
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
powershell.exe -NoProfile -ExecutionPolicy Bypass -File start.ps1
~~~

### Tests et arrêt sans suppression des volumes

Les tests ci-dessous supposent la présence du kit de phase 1 et une console chargée avec le lot public de mars 2026. Pour les autres scénarios, consulter les [tests de phase 1](docs/GUIDE_TESTS.md), la [validation de phase 2](HK2026_PHASE2_neural-hack/START_HERE.md) et les [tests Streamlit](sentinelle_streamlit/README.md).

~~~powershell
Set-Location $racine
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/test-all.ps1
Set-Location $phase2
& $ml tests/soc.py $env:HK_RESULTATS
~~~

Pour arrêter les composants lancés, garder `HK_RESULTATS` défini et exécuter les commandes suivantes.

~~~powershell
Set-Location $racine
powershell.exe -NoProfile -ExecutionPolicy Bypass -File sentinelle_streamlit/stop.ps1
docker compose -f HK2026_PHASE2_neural-hack/dashboard/docker-compose.yml stop
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/stop.ps1
~~~

## Provenance, licences et remerciements

OpenAI Codex a assisté l’équipe pour l’analyse, les modifications du code, les commandes, les tests et la rédaction. L’équipe reste responsable du rendu. Socle, contrats, hklib, vecteurs et générateur DEV fournis par l’organisation.

Python sous PSF-2.0, FastAPI et Pydantic sous MIT, Uvicorn sous BSD-3-Clause, psycopg sous LGPL-3.0, cryptography sous Apache-2.0 ou BSD, client MinIO et prometheus-client sous Apache-2.0. Images TimescaleDB sous licences Apache-2.0 et Timescale, MinIO et Grafana sous AGPL-3.0 avec exceptions des composants, Prometheus et exporteurs sous Apache-2.0. Détails dans les métadonnées des roues et la liste de licences du kit. pytest sous MIT est un outil de développement externe. Aucune dépendance de production téléchargée.

Les compléments de la [phase 2](HK2026_PHASE2_neural-hack/README.md) et de [Streamlit](sentinelle_streamlit/README.md) précisent les contributions, la provenance des outils et les licences associées.

Nous remercions **M. Dario SALERNI** pour la conception du challenge, ainsi que les membres du jury et les organisateurs de **DATAVERSE 5.0**.
