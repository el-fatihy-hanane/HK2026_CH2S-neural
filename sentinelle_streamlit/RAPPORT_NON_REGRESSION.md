# Contrôle du 15 décembre 2026

Comparaison locale SHA-256 de 296 fichiers avec le manifeste initial, puis relecture HTTP. Exécuter `.venv\Scripts\python.exe tests\guard.py apres` depuis cette extension sur le poste initial. Les empreintes ci-dessous sont abrégées sauf celle de l’archive. Le contrôle utilise les valeurs complètes.

| N° | Objet | Résultat et preuve |
|---|---|---|
|1|Phase 1|PASS · fichiers suivis identiques|
|2|Phase 2|PASS · référence e08bd56 identique|
|3|model.joblib|PASS · 4dab87836dad|
|4|train.py|PASS · 75e1466c219c|
|5|predict.py|PASS · b108658f7fab|
|6|predictions.csv|PASS · ca85318fd200|
|7|alertes.jsonl|PASS · 9b83fc943b9a|
|8|qualite.json|PASS · 2a703129374f|
|9|rapport_validation.json|PASS · 84659f892d48|
|10|Console 8080|PASS · /sante ok|
|11|Grafana 3000|PASS · /api/health database ok|
|12|PostgreSQL|PARTIEL · lecture via la console opérationnelle, sans audit physique des volumes|
|13|Journal|PASS · HTML identique b6d02c6c53b0|
|14|Décision|PASS · ESCALADER, Neural_Hack_Analyst, empreinte 692be3d82ec7|
|15|Preuve|PASS · HTML identique 64f1ba9fc62d et service 29443 sain|
|16|Streamlit|PASS · port 8501 indépendant, arrêt et redémarrage testés|
|17|PDF officiel|PASS · 320733ca068b|
|18|ZIP officiel|PASS · ceb69f9ae26f4a2910cc92f95f4c3455c5dcaa33783309914c71b8646cb6a27a|

## Mesures sur le poste de démonstration

PASS pour les onze vues, le filtre unknown, la sélection persistante, les 1 000 alertes, les exports Markdown et JSON et les simulations de services indisponibles. Chrome à 1920 × 1080, aucun débordement horizontal observé. Premier affichage en 9,26 s avec 1,2 s de stabilisation, puis 1,49 à 2,40 s. Mémoire résidente finale du serveur de 149,35 Mio, pic non mesuré.

Hors ligne PARTIEL. Navigation testée avec accès externes bloqués dans le navigateur. Déconnexion physique du poste NON TESTÉE. Le contrôle d’intégrité compare les réponses reçues. Il ne recalcule pas une preuve cryptographique indépendante.
