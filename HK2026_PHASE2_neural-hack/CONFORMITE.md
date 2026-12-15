# Matrice de conformité · Sentinelle

Les 35 contrôles suivent les cinq listes du sujet officiel, dans leur ordre. PASS signifie vérifié sur le poste de l’équipe. PARTIEL indique la limite de preuve. NON TESTÉ réserve les étapes externes. Un contrôle du format ne prédit pas le classement. Voir aussi les compléments ci-dessous pour le contrat et le règlement.

## 1 · Données et D1

| Nº | Contrôle | État | Preuve ou limite |
|---|---|---|---|
| 01 | Python et baseline | PASS | Python 3.12, cinq versions du kit. Baseline générée et contrat accepté. Code 2 de la baseline pour six livrables absents. |
| 02 | Mesurer et traiter les anomalies | PASS | cleaning.py, qualite_train et qualite_publique, ventilation par collecteur. Les anciens collecteurs sont estimés. |
| 03 | Heures et transition vers l’heure d’été | PASS | tests/pipeline.py vérifie UTC, ms, décalage, heures inexistantes et ambiguës. |
| 04 | 21 fichiers, schéma unique | PASS | 7 030 455 lignes lues en entraînement complet, renommage des sept premiers jours. |
| 05 | Étiquettes bruitées | PASS | MODEL_CARD §0 et ARCHITECTURE. Alias, exclusions et campagnes manquantes comptés. |
| 06 | Rapport qualité, contrôles indépendants | PASS | tests/audit.py retrouve les six comptes. 1 515 633 − 1 478 772 = 36 861 doublons. Les 12 682 défauts HTTP divisés par 1 478 772 donnent 0,858 %. |
| 07 | D1 et motif | PASS | /, décision d’exploitation motivée, seuils de réserve et quarantaine. |
| 08 | Séparation temporelle et baseline | PASS | KIT/valider.py. Train du 2 au 18 mars puis contrôle du 19 au 22. Même période pour la référence. |

## 2 · Détection et D2

| Nº | Contrôle | État | Preuve ou limite |
|---|---|---|---|
| 09 | Variables de groupe | PASS | features.py, fréquences par compte, adresse, route et fenêtre. |
| 10 | Plusieurs validations temporelles | PASS | rapport, clé fenetres. Apprentissage progressif sur 9, 13 et 17 jours. Tirage aléatoire limité au diagnostic demandé. |
| 11 | Deux AP les plus faibles | PASS | Exfiltration et sqli, explications dans la fiche §3. |
| 12 | Absence d’identifiants et d’étiquettes dans les variables | PASS | Liste ordonnée du rapport, substitution de champs et permutation dans tests/pipeline.py. |
| 13 | Historique sans contamination | PASS | Aucun historique de présence d’identité. Quantiles ajustés uniquement sur le passé de chaque pli. |
| 14 | Un jour et quatre jours | PASS | 24,319 s et 78,260 s. Respect du budget vérifié par tests/pipeline.py. |
| 15 | Décision D2 | PASS | /, AP de validation, fréquence suspecte et dérive du lot, familles à surveiller. |

## 3 · Budget et D3

| Nº | Contrôle | État | Preuve ou limite |
|---|---|---|---|
| 16 | Plusieurs campagnes par jour | PASS | 5, 10, 13 et 10 campagnes par jour. Certaines reviennent. 31 distinctes au total. |
| 17 | Trois facteurs exacts | PASS | 3 000 impacts positifs. Revue de 10 alertes par recalcul de 30 valeurs et écarts, voir audit_public. |
| 18 | Interprétation opérationnelle | PASS | Texte, références, action et explication dans /alerte. Cas relu et arbitré par l’analyste. |
| 19 | Famille retirée | PASS | web_scan, 5 300 sur 5 501 classés unknown. Score médian de 0,800. Cas SQL plus faible. |
| 20 | Trafic légitime dans le budget | PASS | 80 entrées étiquetées légitimes dans les 1 000. Sous-groupes comportementaux dans ablation, sans présumer de leur origine réelle. |
| 21 | File, décision et motif | PASS | Décision D3 n° 1 du 15 décembre, auteur et motif contrôlés après redémarrage. Capture en diapositive 8. |

## 4 · Console et Grafana

| Nº | Contrôle | État | Preuve ou limite |
|---|---|---|---|
| 22 | Lancement local en moins de trois minutes | PASS | 40,05 s jusqu’aux deux sondes sur démarrage avec volumes neufs. Images locales, --pull never, pip --no-index, réseau sans masquage sortant. |
| 23 | Cinq éléments sur chaque tableau | PASS | /, question, indicateurs comparés, proposition, motif et formulaire. |
| 24 | Grafana, quatre rangées | PASS | tests/soc.py interroge les 16 panneaux via l’API. Séries UTC et décisions proposées en tête. |
| 25 | Changement de HK_RESULTATS | PASS | Lot isolé puis complet, 354 139 / 1 478 772 événements, 250 / 1 000 alertes, une / quatre dates dans Grafana. |
| 26 | Journal durable et non éditable | PASS | tests/journal.sql sur table temporaire, privilèges vérifiés, même décision et même empreinte après redémarrage. |
| 27 | Un autre membre explique chaque tableau en 30 s | NON TESTÉ | Répétition humaine à faire. Notes et questions dans GUIDE_EQUIPE.md. |

## 5 · Fiabilité et remise

| Nº | Contrôle | État | Preuve ou limite |
|---|---|---|---|
| 28 | Validateur officiel | PASS | Soumission conforme, code 0, 12 pages détectées. |
| 29 | Reproductibilité | PASS | Deux apprentissages indépendants sur les 17 jours, 303,879 s et 311,708 s. Inférence finale réappliquée à chacun. Écart de mAP nul. |
| 30 | Prédiction autonome | PASS | Environnement neuf du kit, appels réseau Python interdits lors de la recette. Chronométrage local, hors matériel du jury. |
| 31 | D4 et ressources | PASS | rapport, temps et pics RSS mesurés. Proposition de déploiement avec réserves. |
| 32 | Fiche modèle | PASS | Sections 0 à 7. Justifications détaillées dans VARIABLES.md. |
| 33 | PDF et sources | PASS | 12 diapositives. Rapport pour les mesures, GUIDE_DEMONSTRATION pour le reçu, capture D3 pour la décision. |
| 34 | Assistance déclarée | PASS | README.md, section Transparence. |
| 35 | Remise et envoi séparé du SHA-256 | NON TESTÉ | Seul le capitaine remet, vérifie l’accusé et gèle les fichiers. Procédure dans START_HERE. |

## Contrat technique, règlement et contrôles complémentaires

| Exigence | État | Justification |
|---|---|---|
| Commandes et structure | PASS | train.py et predict.py à la racine. Un seul PDF, modèle livré et dépendances épinglées. |
| Colonnes et couverture | PASS | CSV event_id, score, family, priority. Ensemble des identifiants égal à l’entrée dédoublonnée, nombres finis et familles autorisées. |
| Sorties JSON | PASS | 250 priorités par jour daté, UTC corrigée, trois facteurs, action, motif et qualité. Clés du rapport contrôlées par le kit. |
| CPU et mémoire | PARTIEL | 4 threads OpenMP, 4 travailleurs forêt, aucun GPU. RSS dans les limites sur le poste. Pas de reproduction matérielle exacte du quota Linux du jury. |
| Réseau physiquement coupé | PARTIEL | Aucune dépendance réseau distante. Test par interdiction logicielle des appels Python et démarrage des images et roues locales. Carte réseau de l’hôte laissée active. |
| Dépendances libres | PASS | ML du kit, roues Linux x86_64 de la phase 1 pour le tableau de bord et le pont facultatif. |
| Déroulement de l’incident | PASS | Recherche masquée et copies vérifiées, racine recalculée, garde et audit. GUIDE_DEMONSTRATION et diapos 7 à 9. |
| Alternatives et limites | PASS | Baseline, boosting, forêt d’isolation et hybride, validation bruitée, faux positifs, perte des adresses. |
| Éthique | PASS | Décision D3 explicitement autorisée et exemple contradictoire de validation. Aucune étiquette de test créée. |
| Participation de chacun et durée | NON TESTÉ | Plan de 15 minutes et questions réparties. Le jury dispose ensuite de 10 minutes. |
| Confidentialité et intégrité | PASS | Aucun jeu caché utilisé, aucune adaptation à la machine du jury, aucun changement du kit. Aucun entraînement sur le test. Livraison sans journaux bruts, secrets ni volumes. |
| Classement, test privé et score réel du jury | NON TESTÉ | Seule l’organisation peut les établir. |

### Revue des dix explications
La clé audit_public.controle_facteurs conserve les mesures contrôlées. Parmi elles, 27 hôtes pour un compte et 23 serveurs pour la source mesurent deux périmètres différents. Les 66 refus, 17 agents et 4 routes d’une alerte web sont cohérents avec des essais répétés. L’inconnu à 23 300 ms combine durée, 3 993 lignes et cumul horaire de 48 588 lignes. Les deux suspicions SQL associent 44,9, un compte non identifié et 471 événements probables en amont. La ressemblance n’atteste pas une relation causale. Les alertes 3, 5, 7, 9 et 10 mettent respectivement en avant les échecs SSH, deux ensembles de refus web, la diversité d’agents et le contexte de connexions HTTP. Les effets sont recalculés, sans les additionner.
