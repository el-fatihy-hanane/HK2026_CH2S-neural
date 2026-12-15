# Fiche modèle · Neural_Hack
## 0. Nettoyage des données
7 030 455 lignes d’apprentissage et 1 515 633 publiques. Comptes avant/après indiqués ici dans l’ordre train / public. Ventilation dans rapport_validation.json.

| Défaut | Collecteurs | Train / public | Traitement |
|---|---|---:|---|
| Copies | multiples | 171 360 / 36 861 | Une ligne par événement, fusion valide |
| Dates perdues | multiples | 20 510 / 4 458 | ISO, ms, civil Paris vers UTC, sinon hors budget |
| IP invalides | multiples | 22 769 / 4 863 | IPv4 sans préfixe, port ni zéros, sinon manquant |
| Octets HTTP | web et legacy | 59 805 / 12 682 | kB × 1 000, négatifs et sentinelles exclus |

Sept jours anciens renommés, collecteur inféré. Durées DB en ms, catégories harmonisées. 41 157 libellés normalisés, 3 614 conflits exclus, omissions résiduelles possibles. Le kit écarte 2 218 familles illisibles. Témoin avec la seule normalisation du kit, mAP 0,89031 contre 0,88948 après harmonisation. Aucun gain mesuré. Les conflits restent exclus par cohérence.

## 1. Ce que fait le modèle
Journaux clos → risque relatif, famille ou unknown, priorité de revue. Gradient boosting binaire, ExtraTrees et queues de distribution nominales par source. Usage SOC avec revue humaine, aucune sanction automatique.

## 2. Variables utilisées
Les 87 noms exacts figurent dans rapport_validation.json et chaque justification dans VARIABLES.md. Type et statut distinguent les services. Volumes et durées situent les transferts. Comptes, routes et destinations agrégés séparent répétition et dispersion. Contexte HTTP probable des lectures DB dans les 60 ms précédentes. Valeurs brutes identifiantes exclues.

## 3. Validation
2–18 mars 2026 pour apprendre, 19–22 pour simuler quatre jours futurs. Modèle livré réajusté du 2 au 22. Baseline mAP 0,415, HGB seul 0,717, hybride 0,889. F1 macro 0,970. Campagnes vues 31/31 contre 10/31. Estimations sur validation de développement.

| Famille | AP | F1 | Rappel campagnes |
|---|---:|---:|---:|
| brute_force | 0,937 | 0,993 | 100 % |
| credential_stuffing | 0,873 | 0,973 | 100 % |
| web_scan | 0,922 | 0,977 | 100 % |
| sqli | 0,841 | 0,943 | 100 % |
| ddos | 0,892 | 0,964 | 100 % |
| exfiltration | 0,788 | 0,968 | 100 % |
| lateral_movement | 0,973 | 0,971 | 100 % |

Les exports légitimes ressemblent aux extractions. Pour SQL, les recherches chargées en caractères spéciaux et les correspondances temporelles ambiguës limitent le classement.

## 4. Pas de fuite
1. label, family et campaign_id absents des variables, vérifiés par substitution.
2. Aucun historique des identités. Les quantiles nominaux sont appris sur le train de chaque pli.
3. Même journée et fenêtres UTC de 1, 5 et 60 minutes. Contexte intrajournalier non causal.
4. Même modèle sur échantillon, mAP temporelle 0,99098 contre aléatoire 0,99441. Écart +0,00342. Des campagnes peuvent chevaucher le tirage aléatoire. Aucune sélection par cette mesure.
5. session_id ignoré, event_id réservé à la fusion, au rattachement et aux égalités. Test par permutation.

## 5. Priorité, explications et inconnu
Diversification par acteur, compte ou route, avec réserve pour les anomalies. Trois écarts de score par substitution à une référence nominale. Sans web_scan, 96,3 % reconnus unknown et 5 campagnes sur 6 vues. Sans sqli, 31,6 % et 7/8. Simulation de perte partielle d’IP, mAP 0,765 contre 0,893 témoin.

## 6. Tableaux de décision
D1 réserve à 1 % et quarantaine à 5 % pour limiter la perte de contexte. D2 surveillance si AP < 0,85 ou dérive > 2 points, proche du taux suspect de référence. Sous 0,30 de mAP, usage seul refusé. D3 au plus 250 lectures par jour, escalade de l’inconnu. D4 arrêt si dépassement de 900 s, 2 700 s, 8 192 Mio ou écart de mAP > 0,02, selon le contrat. Surveillance des faiblesses et écarts de découpage > 0,05. Seuils internes à réviser avec le SOC.

## 7. Ressources et limites
Entraînement 293,354 s, prédiction publique 78,260 s, pic 1 973,27 Mio, écart de mAP nul. 2 028 faux positifs sur 1 164 555 événements étiquetés légitimes, dont 80 dans le budget. Ne pas bloquer une adresse partagée. Python, scikit-learn, pandas, NumPy, PyArrow, joblib, kit officiel et OpenAI Codex. Détails dans README.md.
