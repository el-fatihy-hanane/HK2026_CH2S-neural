# Les huit exigences encore ouvertes au début de la passe

| Exigence officielle | Cause | Correction ou contrôle | Commande | Résultat | Statut |
|---|---|---|---|---|---|
| chaque membre de l'équipe sait réinitialiser la plateforme | Compétence individuelle | Répétition documentée | status.ps1 | Chaque membre doit encore effectuer lui-même la répétition. | NON TESTÉ |
| les 6 métriques de la partie, `hk_rejections_total{cause}` et `hk_pow_window_events` bougent dans Grafana | Instantané insuffisant | Lire la plage de 40 min | py -3.12 api/tests/grafana5.py | validation/grafana5.txt, variation des huit familles via la source Grafana. 394 échantillons par série. | PASS |
| tableaux de bord A, B et D : aucune case « pas de mesure » dans la lecture simple | Labels et jointure | Contrôle des sources | demo.ps1 Dash | validation/live-panels.txt, séries par service manquantes et D8 vide. | FAIL |
| chaque lot accepté a 1 ligne `custody`, ses lignes `events` et un objet dans N1, N2 et N3 en moins de 5 s | File sous charge | Mesure par version | lag5.py dans api | A/lag.txt, N2 atteint 5,271 s selon les horodatages S3 à la seconde. Garantie stricte non établie. | FAIL |
| tableaux de bord C et F : toutes les cases de la lecture simple alimentées pendant ces essais | Inventaire indisponible | Comparer panne et reprise | py -3.12 api/tests/replica_test.py | F8 vide pendant la coupure. La cible revient après la reprise. | FAIL |
| 60 s à 15 000 événements/s : zéro `500`, zéro lot légitime perdu, p99 ≤ 50 ms | Coût par lot | Paliers avant essai long | benchmark.ps1 Short | Paliers insuffisants. La campagne complète de la version actuelle reste non exécutée. | FAIL |
| la Synthèse et les 6 tableaux de bord des épreuves alimentés pendant nos essais (aucune case « pas de mesure ») | Labels absents | Requêtes pendant activité | py -3.12 api/tests/live_panels.py | Douze cibles vides au second relevé, voir GUIDE_GRAFANA.md. | FAIL |
| `validate.py --base-url` et `preflight-submission.py --stage final` : PASS | Cases ouvertes | Deux contrôles officiels | test-all.ps1 -Validate | Le contrôle final relève les preuves non validées. | FAIL |

Exécuter les scripts PowerShell depuis scripts selon START_HERE.md. Les contrôles d’intégration utilisent le laboratoire. Voir PREUVES.md pour les 45 lignes.