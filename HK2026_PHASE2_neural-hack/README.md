# Neural_Hack · Sentinelle
**Dataverse 5.0 · Phase 2** — Revue quotidienne des journaux SSH, HTTP et SQL. Le score ordonne le risque, la famille oriente l’enquête et la priorité répartit le temps disponible. L’analyste conserve la décision.

## Exécution du jury
Depuis la racine de la soumission, Python 3.12 avec les cinq bibliothèques du kit déjà installées. Les roues additionnelles Linux x86_64 proviennent du kit de phase 1 et servent à l’interface et à la démonstration. Le modèle livré est directement utilisable. Sous Linux, définir DATA sur le dossier Dataset autorisé.

~~~sh
python predict.py --input "$DATA/test_public.parquet" --output ../resultats/predictions.csv --explain ../resultats/alertes.jsonl --quality ../resultats/qualite.json
export HK_RESULTATS="$(cd ../resultats && pwd)"
docker compose -f dashboard/docker-compose.yml up -d --pull never
~~~

[Console](http://127.0.0.1:8080) · [Grafana](http://127.0.0.1:3000/d/neural-sentinelle) · [Décisions](http://127.0.0.1:8080/journal). Laisser démarrer PostgreSQL et charger le CSV. Pour changer de lot, redéfinir HK_RESULTATS puis recréer le service admin. Arrêt avec `docker compose -f dashboard/docker-compose.yml down`, sans supprimer les volumes.

Pour recréer le modèle dans une copie de travail, lancer `python train.py --data "$DATA"`. Ne jamais charger une sérialisation joblib non fiable. Ce dépôt ne contient aucun journal source. Préserver les fichiers de résultats et le journal des décisions sur une machine autorisée.

## Organisation et environnement
train.py ajuste model.joblib sur les 21 fichiers. predict.py traite le lot demandé. Le rapport combine les mesures de KIT/valider.py, les diagnostics et les ressources observées. Pour installer les compléments dans un environnement Linux du jury déjà équipé du socle, utiliser **python -m pip install --no-index --find-links wheels -r requirements.txt**. Docker emploie uniquement hk2026/python:3.12.11-slim, hk2026/timescaledb:2.18.2-pg16 et hk2026/grafana:12.1.0.

## Parcours
- [Démarrage PowerShell](START_HERE.md) et [console](dashboard/README.md)
- [Fiche modèle](MODEL_CARD.md), [architecture](ARCHITECTURE.md), [variables](VARIABLES.md) et [mesures](rapport_validation.json)
- [Matrice de conformité](CONFORMITE.md), [démonstration](GUIDE_DEMONSTRATION.md), [notes orales](GUIDE_EQUIPE.md) et [présentation](presentation/HK2026_PHASE2_neural-hack.pdf)

## Transparence
OpenAI Codex a servi à lire le kit, concevoir et écrire le code, lancer les expériences, corriger les défauts, créer la console, rédiger les documents et composer les diapositives. Les scripts officiels de mesure et de contrôle restent externes et inchangés. Le tableau de bord reprend le gabarit du kit. La démonstration réutilise les fonctions du générateur de développement et du laboratoire de phase 1. Mesure RSS locale par psutil, composition PDF par ReportLab, hors exécution du jury. Les contrôles automatisés incluent le validateur officiel, les essais de permutation et le recalcul des explications. L’analyste a explicitement choisi et autorisé l’escalade illustrée en diapositive 8. Aucune répétition collective n’est présumée.

Données et sujet confidentiels jusqu’à proclamation. Aucune action de blocage, de diffusion ou de remise automatique.
