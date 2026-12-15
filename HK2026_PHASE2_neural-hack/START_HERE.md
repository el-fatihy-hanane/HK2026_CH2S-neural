# Démarrer Sentinelle sous Windows

## 1 · Choisir le dossier et le moteur
Ouvrir PowerShell dans HK2026_PHASE2_neural-hack. Les chemins suivants correspondent à l’installation locale de l’équipe. Sur une autre machine, remplacer $lab et $off par les chemins de travail et du kit extrait. Utiliser un dossier de travail distinct du dépôt. Les cinq dépendances du kit sont préinstallées dans jury. Le modèle livré suffit pour la démonstration.

~~~powershell
$sub = (Get-Location).Path
$lab = (Resolve-Path '..\..\sentinelle-local').Path
$off = Join-Path $lab 'Phase 2 HK_2026'
$data = Join-Path $off Dataset
$kit = Join-Path $off KIT
$py = Join-Path $lab 'jury\Scripts\python.exe'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:OMP_WAIT_POLICY = 'PASSIVE'
& $py --version
& $py -c "import numpy,pandas,pyarrow,sklearn,joblib; print(numpy.__version__,pandas.__version__,pyarrow.__version__,sklearn.__version__,joblib.__version__)"
~~~

Sur une machine vierge, préparer Python 3.12 et les roues Windows des cinq bibliothèques du jury et de leurs dépendances dans un répertoire local indiqué par HK_WHEELHOUSE. Les roues Linux sous wheels sont réservées aux services Linux et à la démo optionnelle. Ne pas recréer le venv local existant.

~~~powershell
py -3.12 -m venv "$lab\env-equipe"
$py = "$lab\env-equipe\Scripts\python.exe"
& $py -m pip install --no-index --find-links "$env:HK_WHEELHOUSE" -r requirements.txt
~~~

## 2 · Consulter ou recréer les résultats
Le lot mesuré existe dans results. Pour le présenter tel quel, aller directement à l’étape 3. Pour créer un nouveau lot sans écraser les preuves, utiliser les lignes suivantes et garder $out comme HK_RESULTATS.

~~~powershell
$out = Join-Path $lab ('rejeu-' + (Get-Date -Format yyyyMMdd-HHmmss))
& $py predict.py --input "$data\test_public.parquet" --output "$out\predictions.csv" --explain "$out\alertes.jsonl" --quality "$out\qualite.json"
& $py tests/pipeline.py $data $out
~~~

## 3 · Console et Grafana
Démarrer Docker Desktop avec les images locales de phase 1. Depuis la racine de la soumission, utiliser le dossier déjà mesuré ou remplacer la première ligne par $env:HK_RESULTATS = $out.

~~~powershell
$env:HK_RESULTATS = "$lab\results"
docker compose -f dashboard/docker-compose.yml up -d --pull never
docker compose -f dashboard/docker-compose.yml ps -a
Invoke-RestMethod http://127.0.0.1:8080/sante
& $py tests/soc.py $env:HK_RESULTATS
~~~

Attendre que /sante réponde avant le test. Ouvrir [la console](http://127.0.0.1:8080) et [Grafana](http://127.0.0.1:3000/d/neural-sentinelle). Dans Alertes, sélectionner une ligne, lire les trois facteurs et vérifier le contexte. Choisir une décision réelle, saisir votre nom ou pseudonyme autorisé et votre motif puis cliquer sur Enregistrer. Contrôler la date UTC et l’empreinte dans [Décisions](http://127.0.0.1:8080/journal). Pour tester la persistance, relancer le service admin et rouvrir la page avec les mêmes fichiers.

~~~powershell
docker compose -f dashboard/docker-compose.yml restart admin
~~~

## 4 · Refaire la validation hors du rendu
Lancer après la démonstration pour éviter la concurrence CPU. Le répertoire de validation ne doit jamais contenir les jours réservés dans train. Chaque appel à train écrit model.joblib à côté du script. Travailler dans une copie neuve.

~~~powershell
$essai = Join-Path $lab ('essai-' + (Get-Date -Format yyyyMMdd-HHmmss))
New-Item -ItemType Directory -Path $essai | Out-Null
Copy-Item *.py,requirements.txt -Destination $essai
& $py "$kit\valider.py" preparer --data $data --out "$essai\validation"
& $py "$essai\train.py" --data "$essai\validation"
& $py "$essai\predict.py" --input "$essai\validation\entree.parquet" --output "$essai\predictions.csv" --explain "$essai\alertes.jsonl" --quality "$essai\qualite.json"
& $py "$kit\valider.py" mesurer --validation "$essai\validation" --pred "$essai\predictions.csv" --rapport "$essai\rapport_validation.json" --json "$essai\mesure.json"
& $py "$kit\baseline.py" --data "$essai\validation" --out "$essai\baseline"
& $py "$essai\baseline\predict.py" --input "$essai\validation\entree.parquet" --output "$essai\base.csv"
& $py "$kit\valider.py" mesurer --validation "$essai\validation" --pred "$essai\base.csv"
~~~

Le kit remplit quatre champs du rapport. Les autres champs du rendu proviennent des mesures complémentaires. Pour réentraîner sur les 21 jours, après la mesure, et tester le contrat du dossier livré sans le modifier, exécuter les deux commandes suivantes.

~~~powershell
& $py "$essai\train.py" --data $data
& $py "$kit\check_submission.py" --submission $sub --data $data
$LASTEXITCODE
~~~

## 5 · Relier l’alerte à la phase 1
Facultatif pour l’exécution du jury. Le poste de l’équipe utilise le Python global de développement avec cryptography et pyarrow, le KIT de phase 1 voisin, ses scripts, le fichier privé tmp/.env et le laboratoire isolé. Aucun jeton à copier. Si le laboratoire est déjà sain, sauter le démarrage. Chaque exécution de l’adaptateur ajoute un vrai lot au laboratoire et actualise le reçu. Pour relire une preuve existante, ouvrir directement [Preuve](http://127.0.0.1:8080/preuve).

~~~powershell
Push-Location ..
powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File scripts/start.ps1 -Lab
Pop-Location
Invoke-RestMethod http://127.0.0.1:29443/health
py -3.12 demo_phase1.py --phase1 .. --input "$data\test_public.parquet" --results "$env:HK_RESULTATS"
~~~

## 6 · Arrêter uniquement la phase 2
~~~powershell
docker compose -f dashboard/docker-compose.yml down
~~~

Pour arrêter le laboratoire de phase 1 après la soutenance si vous l’avez lancé, utiliser le script prévu depuis la racine de phase 1. Conserver les volumes.

~~~powershell
Push-Location ..
powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File scripts/stop.ps1 -Lab
Pop-Location
~~~

## 7 · Remise par le capitaine
Dans le dossier contenant le ZIP, recalculer l’empreinte et comparer les 64 caractères du fichier séparé. Une seule remise de l’archive, puis un message séparé avec son SHA-256 avant H27. Vérifier que l’organisation recopie exactement cette empreinte et conserver l’accusé horodaté. Geler le rendu dès la remise. Ne pas joindre les répertoires de travail.

~~~powershell
Get-FileHash .\HK2026_PHASE2_neural-hack.zip -Algorithm SHA256
Get-Content .\HK2026_PHASE2_neural-hack.sha256
~~~
