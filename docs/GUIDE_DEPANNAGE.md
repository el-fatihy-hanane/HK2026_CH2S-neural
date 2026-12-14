# Dépannage sans perte

| Symptôme | Vérification et action |
|---|---|
| Docker inaccessible | Démarrer Docker Desktop Linux, vérifier docker context show puis docker info. Le contexte observé est desktop-linux. |
| Mauvais projet ou port occupé | docker compose ls et docker ps. Arrêter la pile du hackathon concernée avec le bon commutateur. Ne pas arrêter un projet tiers. |
| Identifiants invalides | Retrouver le fichier privé d’origine. Ne pas générer de nouvelles clés pour des volumes déjà utilisés. |
| Tables manquantes | Les migrations initiales se jouent sur volume neuf. Vérifier les six migrations et faire contrôler toute migration d’un volume existant avant intervention. |
| degraded | Examiner health, status et les journaux de storage-init, puis le service en échec. Une sortie 0 de storage-init est normale. |
| F interrompu | Depuis le dossier équipe, charger common.ps1 et Set-NeuralTarget $true, puis docker compose start cold-n2. Attendre la diminution de la file. |
| 422 sur un vrai lot DEV | Régénérer le lot à l’heure courante et vérifier la synchronisation WSL2. Les signatures utilisent les octets canoniques. |
| Modules Python absents | Utiliser le lanceur py -3.12 et les dépendances de développement du poste. Les roues Linux servent à Docker. |
| Requête Grafana vide | Consulter GUIDE_GRAFANA.md. Vérifier la plage de temps et les cibles avant toute analyse. |
| Échec preflight | Lire PREFLIGHT_REPORT.json. Ne pas cocher une exigence en l’absence de preuve. |
| ZIP existant | Choisir un nouveau libellé pour pack.ps1. Les répertoires existants sont préservés. |

Le laboratoire historique hk2026-isolated reste arrêté. Ses douze conteneurs portent le préfixe hk2026-isolated- et le suffixe -1. Volumes hot-data, n1-data, n2-data, n3-data et prometheus-data préfixés par hk2026-isolated_. Dernier relevé SQL conservé de la quatrième passe, 3 349 665 événements, 7 534 lots, 513 triplement livrés, 7 021 corps en attente et 20 944 tâches. Aucun démarrage pour la cinquième passe.

