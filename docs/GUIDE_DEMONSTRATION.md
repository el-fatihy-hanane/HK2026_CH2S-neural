# Démonstration

## Cinq minutes, laboratoire déjà démarré

| Temps | Action | Ce que le jury peut contrôler |
|---|---|---|
| 0–1 min | status.ps1 -Lab puis Grafana sur 29300 | Les quatre dépendances répondent et les services partagent le budget fixé. |
| 1–2 min | demo.ps1 Routes | Le générateur officiel produit un lot accepté et un PoW invalide refusé. Les dix routes sont appelées. |
| 2–3 min | demo.ps1 Cold | La recherche lit tour à tour chaque archive quand la table HOT de la session est vide. L’audit et la preuve restent valides. |
| 3–4 min | demo.ps1 C | Sur un nouveau lot synthétique, un octet et le hash voisin changent. Observer le compteur et le journal de réparation. |
| 4–5 min | Ouvrir preuves/C-F/recovery.txt puis PERFORMANCE_REPORT.md | Distinguer le rattrapage N2 déjà mesuré de la performance A encore insuffisante. |

Préparer les onglets avant la séance. Si un test dépasse le temps prévu, le laisser terminer et présenter son relevé antérieur en précisant sa date.

## Démonstration complète

Suivre START_HERE.md, section laboratoire. Enchaîner Routes, D, G, Worm et Cold. Montrer le 409 concurrent et les refus sans données de contenu. Pour C et F utiliser replica_test.py pour les chronos internes. Sur Grafana, regarder F3, F5 et F7 pendant la coupure. Attendre la fin de la reprise avant de lancer une charge. Terminer par B puis Short. Le cas Scale génère jusqu’à deux mille lots persistants, à réserver au laboratoire.

## Questions du jury

**Que prouve un 202 ?** Le commit de HOT, des preuves et des trois tâches. La livraison finale se vérifie dans storage/status et dans les métadonnées des versions.

**Pourquoi le hash voisin ne suffit-il pas ?** Un attaquant N1 peut modifier les deux. Le comparateur relit custody et vérifie les octets de la version froide avant réparation.

**Pourquoi un objet WORM et un effacement peuvent-ils coexister ?** La suppression porte sur la clé enveloppée. Le ciphertext immuable reste vérifiable. Une ancienne sauvegarde de clé est un risque distinct.

**Pourquoi ne pas ajouter des workers ?** Ils diviseraient la fenêtre de difficulté en plusieurs compteurs et lanceraient plusieurs consommateurs pour les mêmes tâches.

**Quels chiffres sont défendables ?** Les paliers courts et les temps de récupération mesurés. La campagne officielle complète reste à réussir.

