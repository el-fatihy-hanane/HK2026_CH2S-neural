# Qualification locale après optimisation

Référence 90f1a47. Les liens de cette section sont relatifs à preuves/pass8/. Les mesures de cette section remplacent les résultats historiques pour la décision de remise.

| Épreuve | Mesure | Verdict local |
|---|---|---|
| A | 30 000 événements persistés en 9,438 s, 60 réponses 202, p99 de 3 400 ms dans ../profile-final8.json | FAIL sur palier, campagne longue non relancée |
| B | 100 corps reçus en 989 ms, dix 202, 90 réponses 429, difficulté 6 → 8 → 6 et santé ≤ 78 ms dans B.json | PASS sur pic de 1 s |
| C | 0,205 s pour détecter et 0,231 s pour restaurer dans replica_test.txt | PASS |
| D | Rejeux et chaîne unique dans D.txt | PASS |
| F | Neuf acceptations pendant la panne et reprise en 9,453 s dans replica_test.txt | PASS |
| G | Masquage, double approbation, effacement, audit et recherche à froid simulée dans G.txt, cold_read.txt et fresh_keys.txt | PASS |

Les quatre recherches ont pris de 31 à 78 ms et la vérification manuelle 4,875 s. Les 791 lots du laboratoire étaient répliqués sur trois nœuds en fin d’essai. Les 581 identifiants de refus distincts des lots acceptés contrôlés par refusals.py étaient absents des archives au relevé. Les maxima de réplication restent supérieurs à cinq secondes. La surveillance périodique ne garantit pas la relecture de chaque objet sous dix secondes à toute charge.

Les 29 métriques API ont des séries. 13 requêtes du relevé panels.txt n’ont pas de valeur. Le compteur HTTP 500 de la route d’ingestion est initialisé à zéro puis incrémenté par le middleware. Prometheus retire les trois labels de collecte uniquement sur la jauge de refus de la base unique pour rendre la soustraction D8 compatible. La différence de 498 est réelle, la base contient les refus des exécutions précédentes et le compteur API repart à zéro. F8 reste vide pendant la panne puis revient après reprise. Sur Docker Desktop, cAdvisor échoue à lire le chemin layerdb des conteneurs overlayfs. Les tableaux du jury sont inchangés.

## Résultats historiques de remise7

# Qualification locale de Neural_Hack

Les résultats de cette section remplacent les mesures antérieures pour la décision de remise. Voir preuves/final et PERFORMANCE_REPORT.md. Les seuils de charge et la matrice complète ne sont pas atteints.

| Essai | Résultat local | Verdict |
|---|---|---|
| A | 60 lots de 500, tous 202 en 36 s, p99 serveur 14 201 ms, campagne longue non relancée | FAIL |
| B | 100 lots envoyés dans la seconde, dix 202 et 90 refus 429, santé maximale 578 ms. Réception étalée, 22 500 événements maximum observés, 6 → 8 → 6 | PASS sur pic proposé, débit serveur de 50 000 non démontré |
| C | 0,194 s pour détecter et 0,259 s pour restaurer, octets relus | PASS |
| D | 11 rejeux sur 12 envois concurrents, 100 lots distincts, garde recalculée | PASS |
| F | 9 lots disponibles hors N2, reprise en 42,593 s | PASS |
| G | Double approbation, suppression de clé, audit, tests à froid par masquage temporaire de HOT | PASS fonctionnel |

Le premier contrôle G a expiré pendant l’attente de réplication. La nouvelle attente externe de 9,109 s inclut Docker. Le premier parcours des routes a expiré à 10 s sur la vérification intégrale. Avec une limite client portée à 120 s sur cette seule opération, elle a répondu en 10,047 s. Les quatre recherches ont pris de 0,359 à 0,843 s. La durée d’un cycle sous charge et la relecture de tous les objets récents en dix secondes ne sont pas garanties.

Les 60 derniers gros lots ont été relus dans les trois archives. Les maxima N1, N2 et N3 sont 28,121, 31,725 et 42,880 s selon les dates S3 à la seconde. En fin de laboratoire, 315 lots, 99 711 événements et aucune livraison en attente. Les transactions annulées des tests expliquent les écarts des compteurs d’activité avec les lignes présentes.

Les 29 métriques API ont des séries. Les 22 requêtes War Room ont été exécutées. Le relevé Grafana complet contient 37 cibles sans valeur, dont G4 sans mesure au dernier instant, malgré des observations précédentes à zéro. Le contrôle direct de l’exporteur PostgreSQL a expiré à 20 s et cAdvisor n’expose pas les labels de service. Aucun tableau du jury n’a été modifié. Les 38 cases cochées sont cumulatives, sans garantie de visibilité permanente.

## Historique de cinquième passe

# Neural_Hack · qualification du 14 décembre 2026

| Épreuve | Objectif | Mesure sur la version retenue | Statut | Justificatif dans preuves/ |
|---|---|---|---|---|
| A | 15 000/s pendant 60 s et p99 ≤ 50 ms | 3 048/s et p99 2 151,51 ms au palier court. Campagne complète non lancée | FAIL sur paliers | A/profile-retained.json |
| B | 50 000/s | 17 781/s, 90 refus corrects, dix lots acceptés, difficulté 6 → 8 → 6, health ≤ 141 ms | FAIL débit | B/retained.txt |
| C | Détection en moins de 15 s et réparation | À 2 000 lots, détection 0,208 s, restauration N2 à 0,236 s | PASS | C-F/scale.txt |
| D | Signature, horloge, rejeu et garde | 11 refus sur 12 envois identiques et 100 acceptations distinctes, chaîne valide | PASS | D/corpus.txt et D/D.txt |
| F | Continuité et reprise en moins de deux minutes | Neuf lots acceptés, N1 et N3 vérifiés pendant la panne, reprise N2 13,516 s | PASS | C-F/recovery.txt |
| G | Confidentialité et effacement | Trois lectures indépendantes, masquage, approbations, WORM et audit contrôlés | PASS sur corpus | G/G.txt, Cold.txt, Keys.txt et Worm.txt |

La pile principale a retrouvé les 12 lots existants après changement du dossier. Le corpus public en a porté le total à 16, tous répliqués. Le laboratoire hk2026-neural-lab a terminé avec 2 027 lots complets, aucune tâche en attente. Le laboratoire historique est distinct et reste arrêté. Les projets n’ont pas fonctionné simultanément pendant les mesures.

La quatrième passe avait obtenu 2 819/s et 2 539 ms de p99 sur A court et 21 768/s sur B. La cinquième améliore A au dernier palier et reste inférieure au meilleur relevé historique sur B. Le nouvel essai de référence dans la même session donne 1 841/s et 4 327 ms sur A et 16 756/s sur B. Variabilité WSL2 et volume croissant rendent une attribution exacte impossible. Les résultats complets incluent les variantes moins performantes.

38 cases sur 45. Le validateur public et le contrôle final sont distincts. Consulter preuves/validation/live.json et PREFLIGHT_REPORT.json. Sept cases restent ouvertes. Hors des paliers, la durée de l’essai de démarrage et l’empreinte finale sont conservées séparément du ZIP.

Le règlement impose un nom technique compatible avec creer-equipe.py. Le projet est affiché Neural_Hack et conditionné sous HK2026_neural-hack. Seule la configuration privée du poste conserve l’identité Compose des volumes historiques. Aucun fichier secret n’est requis dans le ZIP.


