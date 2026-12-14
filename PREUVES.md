# Neural_Hack · preuves cumulées

38 points vérifiés sur 45. Derniers essais dans pass8/ avec les scripts existants. Les observations antérieures sont cumulatives. Chemins des justificatifs relatifs à preuves/. Les contrôles externes de conditionnement sont conservés avec le ZIP.

## Partie 1 — Démarrer le socle

- [x] `docker compose up -d --pull never` démarre les 12 services, réseau coupé
  PASS — Construction sans téléchargement et démarrage complet, contrôle externe du ZIP conservé à côté de la remise.
- [x] `GET /health` répond `healthy` avec `hot`, `n1`, `n2`, `n3`
  PASS — Quatre dépendances healthy. validation/status.txt.
- [x] Grafana s'ouvre sur `http://localhost:${HK_GRAFANA_PORT}` sans mot de passe
  PASS — HTTP 200 sur 19300 sans authentification.
- [x] Grafana s'ouvre sur la Synthèse du jury ; les 6 tableaux de bord des épreuves sont présents
  PASS — GET /api/dashboards/home et /api/search, Synthèse et huit tableaux au total.
- [x] les tests de `api/tests` passent
  PASS — pytest 5/5 et check_local 7/7, validation/tests.txt.
- [x] un lot du générateur arrive sur `/ingest/batch`
  PASS — validation/Routes.txt, générateur du kit et dix routes.
- [ ] chaque membre de l'équipe sait réinitialiser la plateforme
  NON TESTÉ — Chaque membre doit encore effectuer lui-même la répétition.

## Partie 2 — Recevoir les lots sans se faire tromper

- [x] un lot valide du générateur est accepté (`202`)
  PASS — D et les 136 appels des paliers retained sont acceptés.
- [x] chaque lot fautif de `sample-corpus` reçoit le code attendu
  PASS — D/corpus.txt, séquence 202 202 202 403 202 409 429 422.
- [x] un lot qui cumule plusieurs défauts reçoit le code du premier contrôle raté
  PASS — check_local, ordre des contrôles et défauts combinés.
- [x] un lot signé correctement mais avec une autre clé est refusé en `403`
  PASS — D/D.txt, autre clé refusée en 403.
- [x] un rejeu est refusé en `409`, un lot décalé de 5 min en `422`
  PASS — D/D.txt, 11 rejeux sur 12 et horloge ±300 s.
- [x] après chaque refus : aucune ligne dans `events` ni `custody`, aucun objet MinIO, une ligne dans `rejections`
  PASS — D/Refusals.txt, 365 identifiants refusés absents des cinq tables et de toutes les versions. Les rejeux conservent leur original.
- [x] au-delà de 20 000 événements/s, `hk_pow_difficulty` passe à 8 en moins de 2 s, puis revient à 6
  PASS — B/retained.txt, difficulté 8 à 24 500 et retour à 6.
- [x] les 6 métriques de la partie, `hk_rejections_total{cause}` et `hk_pow_window_events` bougent dans Grafana
  PASS — validation/grafana5.txt, variation des huit familles via la source Grafana. 394 échantillons par série.
- [ ] tableaux de bord A, B et D : aucune case « pas de mesure » dans la lecture simple
  FAIL — pass8/panels.txt, A7 et D8 sont alimentés mais les séries par service manquent.

## Partie 3 — Nettoyer, ranger, prouver

- [x] aucune IP, aucun `subject_id`, aucun `actor` en clair dans `events`, N1, N2, N3 ni dans `docker compose logs`
  PASS — G/Worm.txt, contrôle des valeurs personnelles et marqueurs dans les objets, SQL et journaux.
- [x] aucun secret des lots de test ne se retrouve en clair, nulle part
  PASS — G/Worm.txt et check_local, lot secret_leak et marqueurs absents sur les données inspectées.
- [ ] chaque lot accepté a 1 ligne `custody`, ses lignes `events` et un objet dans N1, N2 et N3 en moins de 5 s
  FAIL — pass8/lag5.txt, N2 atteint 9,528 s selon les horodatages S3 à la seconde. Garantie stricte non établie.
- [x] racine Merkle et `current_hash` recalculés à la main identiques aux nôtres
  PASS — D/corpus.txt, recalcul indépendant de Merkle et custody.
- [x] après 100 lots envoyés en parallèle, la chaîne n'a aucune branche
  PASS — D/D.txt, 100 lots distincts concurrents et chaîne recalculée.
- [x] suppression ou écrasement d'un objet N2/N3 avec le compte root refusé
  PASS — G/Worm.txt, InvalidRequest sur les deux suppressions de versions root et relecture.
- [x] `/storage/status` répond selon le schéma ; zones 3 et 4 de Grafana alimentées
  PASS — validation/storage.json conforme à storage-status.schema.json, validation/live-panels.txt pour les zones.
- [x] tableau de bord G : « secrets suspects restés en clair » reste à 0
  PASS historique — G4 à zéro dans validation/panels.txt et live-panels.txt. G4 à zéro au dernier relevé pass8/panels.txt.

## Partie 4 — Détecter et réparer

- [x] un octet modifié dans un objet N1 : incident en moins de 15 s
  PASS — C-F/scale.txt, détection à 0,208211 s parmi 2 000 lots.
- [x] objet N1 réparé depuis N2 sans action humaine ; incident clos dans l'audit
  PASS — C-F/recovery.txt et scale.txt, audit N2 et octets restaurés.
- [x] N2 arrêté : ingestion sans `5xx`, N2 indisponible visible dans Grafana en moins de 30 s
  PASS — C-F/recovery.txt, neuf 202, F3 à zéro et F5 à un dans les 10,156 s.
- [x] N2 relancé : objets manquants rattrapés en moins de 2 min
  PASS — C-F/recovery.txt, 13,516 s avec redémarrage et relecture des neuf lots et manifestes.
- [x] âge de la dernière vérification sous 15 s
  PASS — C7 à 0,962 s pendant F et War Room 21 à 2,008 s au relevé suivant. Mesures ponctuelles.
- [ ] tableaux de bord C et F : toutes les cases de la lecture simple alimentées pendant ces essais
  FAIL — F8 vide pendant la coupure dans pass8/replica_test.txt. La cible revient après la reprise.

## Partie 5 — Enquêter sans surveiller

- [x] sans rôle, dossier ou justification : `403` et une ligne d'audit
  PASS — G/G.txt, trois omissions refusées.
- [x] avec les trois en-têtes : résultat masqué, preuve Merkle valide, historique de garde
  PASS — G/G.txt et Routes.txt, réponse masquée et Merkle valide.
- [x] une seule approbation : pas de contenu déchiffré ; deux : contenu déchiffré, audité
  PASS — G/G.txt, A seul masqué et deux approbations autorisées.
- [x] export massif refusé
  PASS — G/G.txt, limite 101 refusée.
- [x] après effacement : données du sujet illisibles partout, Merkle et chaîne de garde toujours valides
  PASS — G/Cold.txt, chaque archive lue avec HOT temporaire vide et file réelle vide, racines et chaînes vérifiées.
- [x] l'effacement exige les deux approbations et laisse une preuve consultable
  PASS — D/corpus.txt et G/G.txt, les deux approbations et le jeton sont nécessaires.
- [x] chaîne `audit_log` recalculée intacte ; zone 5 de Grafana alimentée
  PASS — G/Cold.txt et live-panels.txt, chaînes et requêtes War Room.
- [x] tableau de bord G : accès refusés, exports bloqués, personnes effacées, « journal d'audit intact » affichés
  PASS — validation/panels.txt, G5 et G6 non nuls, G7 à 2, G8 à 1.

## Partie 6 — Tenir la charge et remettre

- [ ] 60 s à 15 000 événements/s : zéro `500`, zéro lot légitime perdu, p99 ≤ 50 ms
  FAIL — profil profile-final8.json, p99 serveur 3 400 ms. La campagne complète de la version actuelle reste non exécutée.
- [x] pic au-delà de 20 000 événements/s : lots légitimes acceptés, PoW invalides refusés en `429`, `/health` en moins d'1 s
  PASS — pass8/B.json, 100 corps complets en 989 ms, dix 202, 90 refus et santé au plus 78 ms.
- [x] les 14 métriques obligatoires et les 15 de tableau de bord exposées ; les 5 zones de la War Room avec des données réelles
  PASS — validation/metrics.json et live-panels.txt, 29 familles et 22 requêtes War Room.
- [ ] la Synthèse et les 6 tableaux de bord des épreuves alimentés pendant nos essais (aucune case « pas de mesure »)
  FAIL — 13 cibles vides au dernier relevé pass8/panels.txt, voir GUIDE_GRAFANA.md.
- [ ] `validate.py --base-url` et `preflight-submission.py --stage final` : PASS
  FAIL — Le contrôle final relève les preuves non validées.
- [x] archive décompressée dans un dossier neuf : démarre réseau coupé, `healthy` en moins de 5 min
  PASS — Essai hors ligne de l’extrait, voir le relevé de remise extérieur au ZIP.
- [x] `README.md` complet, aucun `.env` ni clé privée dans l'archive
  PASS — README et scripts/pack.py, noms, CRC, clés privées et secrets DEV contrôlés lors de la génération.




## Index de reproduction

Numérotation dans l’ordre des exigences ci-dessus. Chaque ligne précédente donne l’attendu et le constat avec sa pièce. Les mesures antérieures restent datées par leur rapport. Depuis la racine, utiliser la fonction Invoke-NeuralScript de START_HERE.md avec les arguments suivants. Les essais demo et benchmark visent le laboratoire. Pour replica_test et lag5 utiliser les blocs spécialisés du guide. Pour corpus utiliser py -3.12 api/tests/corpus_local.py sur la pile DEV principale. Pour offline et pack ajouter les identifiants neufs du guide.

1. start -Build
2. status
3. status
4. demo Dash
5. test-all
6. demo Routes
7. exercice équipe
8. demo Routes
9. corpus
10. test-all
11. demo D
12. demo D
13. demo Refusals
14. benchmark B
15. demo Dash
16. demo Dash
17. demo Worm
18. demo Worm
19. benchmark Short + lag5
20. demo Keys
21. demo D
22. demo Worm
23. status
24. demo Dash
25. replica_test
26. replica_test
27. replica_test
28. replica_test
29. demo Dash
30. demo Dash
31. demo G
32. demo G
33. demo G
34. demo G
35. demo G
36. demo G
37. demo Cold
38. demo Dash
39. benchmark A
40. benchmark B
41. demo Dash
42. demo Dash
43. test-all -Validate
44. offline
45. pack
