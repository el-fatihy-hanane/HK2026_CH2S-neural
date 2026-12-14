# Mesures après passage au COPY binaire

Référence Git 90f1a47, laboratoire 29443 sous Docker Desktop. Le client profile_local utilise des lots mixtes signés du kit, 12 threads, deux secondes de créneaux puis attend les réponses. Comparer preuves/profile-ref8.json et preuves/profile-final8.json. À la cible haute, le temps nécessaire pour persister 60 lots passe de 37,953 à 9,438 s, la p99 de 21 154 à 3 400 ms. La référence plus ancienne remise7 mesurait 36 s et 14 201 ms. Ces campagnes courtes ne certifient pas le débit soutenu.

| Consigne év/s | Lots 202 | Durée s | Persistés/s | Serveur p50 / p95 / p99 ms |
|---:|---:|---:|---:|---|
| 1000 | 4 | 2.000 | 1000.0 | 82.33 / 102.91 / 102.91 |
| 3000 | 12 | 2.000 | 3000.0 | 93.2 / 111.67 / 111.67 |
| 5000 | 20 | 2.891 | 3459.0 | 765.11 / 1116.04 / 1177.22 |
| 10000 | 40 | 7.844 | 2549.7 | 2014.19 / 2864.21 / 2865.25 |
| 15000 | 60 | 9.438 | 3178.6 | 1372.46 / 2836.26 / 3400.03 |

Tous les lots des cinq paliers ont été confirmés. A reste en échec dès le premier palier sur la latence. La campagne longue n’a donc pas été relancée. Un arrêt complet du laboratoire a interrompu un essai initial, conservé dans profile-bin8.json avec une déconnexion. Après redémarrage, profile-candidate8.json donne 2 844 év/s et p99 de 2 292 ms à la dernière consigne. La version retenue améliore le débit et le pic B avec une p99 A moins favorable que cette variante intermédiaire.

## Écritures et réplication

Le pilote psycopg binaire déjà fourni encode les 16 colonnes HOT avec UUID, dates et entiers typés. Les groupes opportunistes passent de quatre à six lots, sans attente ajoutée. Un seul écrivain conserve le verrou de garde et confirme après commit. Les validations restent bornées à deux. La file des petites requêtes admet 80 corps. Les lectures JSON ne mettent en cache que les noms de champs. Aucun nouveau processus API ni nouvelle dépendance.

Six livraisons par destination peuvent progresser ensemble. Les mises à jour de versions, retraits des tâches et nettoyage du spool sont envoyés en pipeline dans une transaction par groupe. La vérification traite seize objets à la fois avec un intervalle visé plafonné à neuf secondes et conserve les notifications. Un cycle long reste possible. Les 60 derniers gros lots et leurs manifestes ont été relus par version. Maxima N1, N2 et N3 de 8,544, 9,528 et 8,651 s avec précision S3 à la seconde. Voir preuves/pass8/lag5.txt.

En moyenne au dernier palier, file 2 232 → 315 ms, COPY 1 263 → 150 ms, commit 222 → 72 ms. WAL global 51,94 → 43,23 Mo, WALWrite 17 885 → 260 ms, WALSync 10 205 → 522 ms. Aucun checkpoint demandé sur ces deux paliers. Les écarts d’activité disque et le redémarrage empêchent d’attribuer la totalité du gain au code. Le volume de données est natif Docker. Windows disposait de 988 504 Kio libres et de 3 241 Mio de fichier d’échange utilisés. Une comparaison Linux indépendante n’était pas disponible. Les index du socle et la durabilité sont inchangés.

## Pic local B

Le générateur conserve la clé DEV par processus, tire les types selon les poids du kit, génère des adresses sans reparcourir les sous-réseaux et réutilise l’état SHA-256 du préfixe PoW. Il signe le tableau canonique de 500 événements. Sur le dernier pic, deux processus ont préparé 100 lots en 1,094 s, démarrage compris. Ce préremplissage permet un pic, sans prouver 50 000 événements/s de génération continue. Les connexions persistantes ont envoyé les 100 lots en une seconde. Le serveur a vu les 100 corps complets en 988,959 ms entre le premier et le dernier. Les horodatages monotones précèdent le parsing. La fenêtre PoW échantillonnée après parsing a culminé à 44 500, puis est revenue à zéro. La difficulté a suivi 6 → 8 → 6. Santé maximale 78 ms, dix 202 et 90 refus 429. Une seule confirmation 202 pendant la première seconde, fin des réponses à 1,700 s. Les offsets et les sondes sont dans preuves/pass8/B.json.


## Mesures précédentes conservées pour comparaison

# Mesures finales sur Docker Desktop

Les 5 paliers utilisent le même client à 12 threads, le générateur DEV, 500 événements par lot et deux secondes de créneaux. Le temps comprend la vidange HTTP. Tous les lots de ces paliers ont reçu 202. Le débit vient du delta de custody, distinct de la consigne. Les valeurs sent du fichier historique de profil incluent aussi la vidange. Elles ne mesurent pas la cadence réseau instantanée.

| Cible év/s | Lots | Temps s | Persistés/s | Serveur p50 / p95 / p99 ms | Livraisons en attente au relevé |
|---:|---:|---:|---:|---|---:|
| 1000 | 4 | 2.046 | 977.5 | 197.62 / 494.87 / 494.87 | 0.0 |
| 3000 | 12 | 4.000 | 1500.0 | 1102.87 / 2298.49 / 2298.49 | 7.0 |
| 5000 | 20 | 8.735 | 1144.8 | 2248.82 / 6393.51 / 6539.47 | 11.0 |
| 10000 | 40 | 18.734 | 1067.6 | 5084.0 / 6825.26 / 6853.91 | 13.0 |
| 15000 | 60 | 36.000 | 833.3 | 6227.71 / 14151.91 / 14201.06 | 54.0 |

Voir [profils, ressources et compteurs SQL](preuves/profile-final.json). À la dernière consigne, les temps moyens par requête incluent 4 164 ms de file, 863 ms de COPY, 163 ms de synchronisation avec le verrou de garde et 391 ms de commit. Le WAL global a augmenté de 44 149 546 octets, dont les tâches concurrentes. WALWrite et WALSync cumulés sur le palier valent 5 696 et 729 ms. Le volume PostgreSQL est un volume Linux Docker. Le relevé sql.txt montre 7 index sur le chunk, 8 sur custody et aucun verrou bloqué à cet instant. Un lot écrit 500 lignes HOT, un répertoire, un corps temporaire, trois livraisons, une ligne de garde et les clés absentes. Les accusés et les vérifications produisent aussi des mises à jour. La transaction partagée par un à quatre lots garde fsync et synchronous_commit actifs. Aucune suppression d’index officiel.

L’hôte disposait de 945 224 Kio libres sur 16 110 584 et utilisait 2 810 Mio de pagination. Le relevé cpu.txt indique 239 périodes bridées sur 1 585 pour l’API. Les coûts disque et la concurrence varient. Aucun essai Linux natif indépendant. Les chiffres de phases incluent l’attente de l’ordonnanceur. Ils ne doivent pas être additionnés comme des temps CPU.

### Comparaison et sélection

Les mesures BEFORE et AFTER de preuves/final portent sur cinq lots à 1/s puis quatre à 2/s. Le regroupement des requêtes de verrouillage et de lecture en pipeline préserve deux instructions avec instantanés distincts. Les refus utilisent une insertion par groupe avec unnest. La médiane à 1/s est passée de 405,77 à 227,48 ms et à 2/s de 396,54 à 363,30 ms. Les petits échantillons et le réchauffement limitent la comparaison. Sur le pic à connexions préouvertes, warm puis AFTER ont pris 6,060 et 6,247 s. La dernière variante limite à deux les validations CPU simultanées pour préserver les threads de stockage et admet 40 petits corps à la fois. Le pic a pris 4,763 s. Ce choix favorise la disponibilité. La p99 du dernier palier A est plus mauvaise qu’en passe 6 malgré le débit de 833 contre environ 780 év/s. Les volumes initiaux diffèrent. Aucun gain global garanti.

### Client et pic B

Le client du kit a préconstruit 1 800 lots en 181 s avec une date commune, tous expirés lors de l’essai précédent. Voir DIAGNOSTIC_AB.md. Le client complémentaire alterne événements normaux diversifiés et cas du kit. Il signe les octets canoniques et réutilise ces octets dans le corps. Deux processus préparent jusqu’à 100 lots en avance. Les connexions locales sont réutilisées, les départs très tardifs ou périmés abandonnés et les erreurs comptées. La file ne garantit pas 30 lots/s soutenus. Le test A long n’a pas été relancé vu les paliers.

Pour reproduire B, lancer neural_generator.py B --rate 20 puis 50 et 100 selon START_HERE.md. Dans pic.jsonl chaque sonde donne état, durée de santé en ms, événements sur une seconde et bits. Sur 100 lots envoyés en une seconde, dix 202, quatre-vingt-dix 429, santé au plus 578 ms, pic observé à 22 500, retour à 6 bits. Aucun 202 dans la première seconde. Les 50 000 événements proposés ne sont pas tous comptés dans la même seconde serveur. Le test est local et bref. Dans sql.txt les 389 refus PoW cumulés n’ont aucune correspondance dans custody et les 199 lots acceptés représentent 99 500 lignes HOT. Le délai maximal de réplication reste hors cible.


## Historique conservé

# Neural_Hack · mesures du laboratoire

| Série | Cible | Générateur /s | Départs /s | Confirmés et SQL /s | p50 / p95 / p99 ms | File ms | CPU* | Mio* | Tâches |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|
| base5 | 1000 | 10789 | 1000 | 1000 | 118.36 / 133.64 / 133.64 | 0.2 | 1.23 | 1027 | 0 |
| base5 | 3000 | 16647 | 3000 | 2042 | 432.88 / 1122.85 / 1122.85 | 112.9 | 3.00 | 1097 | 0 |
| base5 | 5000 | 15481 | 4706 | 1916 | 2646.64 / 3287.95 / 3352.2 | 1066.0 | 3.16 | 1164 | 12 |
| base5 | 10000 | 12375 | 2689 | 2105 | 2256.14 / 3798.62 / 3813.21 | 1242.9 | 4.38 | 1306 | 65 |
| base5 | 15000 | 15517 | 2254 | 1841 | 2884.72 / 4274.88 / 4326.8 | 1604.1 | 3.60 | 1452 | 16 |
| opt5 | 1000 | 7760 | 1000 | 1000 | 104.61 / 142.53 / 142.53 | 0.2 | 0.88 | 1377 | 0 |
| opt5 | 3000 | 17808 | 3000 | 2704 | 190.68 / 473.31 / 473.31 | 27.2 | 2.41 | 1394 | 0 |
| opt5 | 5000 | 19282 | 5000 | 2909 | 711.66 / 1541.28 / 1576.96 | 242.2 | 2.80 | 1437 | 1 |
| opt5 | 10000 | 18808 | 571 | 533 | 6404.51 / 24868.35 / 25152.24 | 6545.5 | 9.39 | 1535 | 23 |
| opt5 | 15000 | 14768 | 3589 | 2832 | 1801.75 / 2182.71 / 2388.28 | 883.4 | 3.39 | 1565 | 30 |
| final5 | 1000 | 10466 | 1000 | 1000 | 474.72 / 752.97 / 752.97 | 102.4 | 0.86 | 1469 | 0 |
| final5 | 3000 | 20024 | 3000 | 1738 | 562.81 / 2032.82 / 2032.82 | 375.4 | 2.37 | 1481 | 13 |
| final5 | 5000 | 11697 | 4847 | 2012 | 2222.39 / 2854.74 / 2870.66 | 1056.0 | 2.47 | 1476 | 41 |
| final5 | 10000 | 17357 | 2612 | 1866 | 3045.97 / 4045.49 / 4256.26 | 1467.5 | 3.11 | 1527 | 54 |
| final5 | 15000 | 15338 | 1257 | 1101 | 3603.46 / 14140.03 / 14348.88 | 3007.8 | 5.63 | 1613 | 95 |
| retained | 1000 | 10424 | 1000 | 1000 | 143.36 / 163.16 / 163.16 | 0.3 | 1.09 | 1540 | 0 |
| retained | 3000 | 16851 | 3000 | 2648 | 200.36 / 432.87 / 432.87 | 35.5 | 2.46 | 1547 | 0 |
| retained | 5000 | 18311 | 5000 | 3764 | 616.86 / 993.5 / 1058.04 | 208.6 | 2.45 | 1553 | 24 |
| retained | 10000 | 16347 | 3432 | 2550 | 1967.29 / 2900.54 / 2983.95 | 915.8 | 3.04 | 1623 | 38 |
| retained | 15000 | 17194 | 3772 | 3048 | 1772.22 / 2022.95 / 2151.51 | 843.6 | 2.97 | 1612 | 27 |

## base5

CPU cumulé par lot en ms, API et HOT [276.57, 244.9]. Temps de requêtes par lot en ms selon pg_stat_statements, activité de fond incluse.

{'commit': 0.74, 'custody': 3.05, 'index': 4.39, 'integrity': 4.45, 'other': 88.61, 'rejections': 0.3, 'replication': 74.79, 'spool': 17.6}

Moyennes murales en ms au palier 15 000.

{'admission': 0.033, 'receive': 56.06, 'parse': 2.278, 'window': 0.079, 'dispatch': 26.409, 'schema': 2.994, 'pow': 0.659, 'canonical': 9.744, 'hash': 3.836, 'fingerprint': 0.159, 'signature': 0.499, 'fresh': 0.044, 'thread_return': 70.585, 'account': 0.032, 'queue': 1604.082, 'pool': 1.337, 'replay_lock': 23.973, 'replay_sql': 14.759, 'subjects': 2.141, 'keys': 17.709, 'before_prepare': 134.55, 'merkle': 8.581, 'mask': 5.755, 'hmac': 3.443, 'aes': 25.605, 'prepare': 64.02, 'archive': 5.697, 'encode': 7.053, 'after_prepare': 132.063, 'events': 211.96, 'locator': 74.592, 'outbox': 155.771, 'chain_lock': 2.349, 'custody': 57.118, 'commit': 134.899, 'response': 4.433}

B, 90 refus observés, temps moyens en ms.

{'admission': 0.055, 'receive': 24.513, 'parse': 2.671, 'window': 0.199, 'dispatch': 5.541, 'schema': 2.852, 'pow': 0.09, 'thread_return': 12.718, 'reject_sql': 183.283, 'response': 0.086}


## opt5

CPU cumulé par lot en ms, API et HOT [354.85, 366.73]. Temps de requêtes par lot en ms selon pg_stat_statements, activité de fond incluse.

{'commit': 0.09, 'custody': 10.66, 'index': 4.45, 'integrity': 16.13, 'other': 187.55, 'rejections': 0.47, 'replication': 142.07, 'spool': 65.17}

Moyennes murales en ms au palier 15 000.

{'admission': 0.027, 'receive': 96.685, 'parse': 1.933, 'window': 0.09, 'dispatch': 56.907, 'schema': 3.274, 'pow': 0.066, 'canonical': 11.194, 'hash': 6.742, 'fingerprint': 0.139, 'signature': 0.345, 'fresh': 0.04, 'leaf_hashes': 0.589, 'thread_return': 51.22, 'account': 0.034, 'queue': 883.4, 'pool': 0.102, 'replay_lock': 17.85, 'replay_sql': 7.931, 'subjects': 3.184, 'keys': 10.816, 'before_prepare': 137.906, 'merkle': 0.619, 'mask': 6.466, 'hmac': 3.41, 'aes': 31.536, 'prepare': 67.214, 'archive': 3.863, 'encode': 9.241, 'after_prepare': 125.342, 'events': 126.547, 'locator': 39.587, 'outbox': 66.708, 'chain_lock': 1.151, 'custody': 36.234, 'commit': 28.511, 'response': 8.904}

B, 90 refus observés, temps moyens en ms.

{'admission': 0.027, 'receive': 26.862, 'parse': 2.63, 'window': 0.204, 'dispatch': 41.463, 'schema': 2.916, 'pow': 0.072, 'thread_return': 11.418, 'reject_sql': 1178.308, 'response': 0.086}


## final5

CPU cumulé par lot en ms, API et HOT [263.86, 285.17]. Temps de requêtes par lot en ms selon pg_stat_statements, activité de fond incluse.

{'commit': 0.71, 'custody': 5.4, 'index': 5.08, 'integrity': 1.81, 'other': 44.3, 'rejections': 1.89, 'replication': 73.02, 'spool': 39.58}

Moyennes murales en ms au palier 15 000.

{'admission': 0.022, 'receive': 68.941, 'parse': 3.053, 'window': 0.064, 'dispatch': 197.907, 'schema': 2.916, 'pow': 0.063, 'canonical': 12.507, 'hash': 7.941, 'fingerprint': 0.129, 'signature': 0.308, 'fresh': 0.031, 'leaf_hashes': 0.588, 'thread_return': 30.358, 'account': 0.028, 'queue': 3007.787, 'pool': 0.078, 'replay_lock': 11.239, 'replay_sql': 4.482, 'subjects': 2.133, 'keys': 6.362, 'before_prepare': 101.336, 'merkle': 0.572, 'mask': 4.675, 'hmac': 2.849, 'aes': 19.684, 'prepare': 51.284, 'archive': 3.758, 'encode': 7.453, 'after_prepare': 106.013, 'events': 565.92, 'locator': 74.039, 'outbox': 393.363, 'chain_lock': 6.591, 'custody': 48.036, 'commit': 389.084, 'response': 5.136}

B, 90 refus observés, temps moyens en ms.

{'admission': 0.02, 'receive': 28.437, 'parse': 3.237, 'window': 0.162, 'dispatch': 7.548, 'schema': 3.424, 'pow': 0.13, 'thread_return': 32.926, 'reject_sql': 219.427, 'response': 0.045}


## retained

CPU cumulé par lot en ms, API et HOT [224.7, 117.59]. Temps de requêtes par lot en ms selon pg_stat_statements, activité de fond incluse.

{'commit': 0.03, 'custody': 2.44, 'index': 3.16, 'integrity': 1.28, 'other': 9.42, 'rejections': 0.19, 'replication': 18.07, 'spool': 5.93}

Moyennes murales en ms au palier 15 000.

{'admission': 0.019, 'receive': 41.676, 'parse': 2.578, 'window': 0.049, 'dispatch': 87.771, 'schema': 3.152, 'pow': 0.053, 'canonical': 10.427, 'hash': 6.145, 'fingerprint': 0.121, 'signature': 0.333, 'fresh': 0.033, 'leaf_hashes': 0.576, 'thread_return': 55.024, 'account': 0.029, 'queue': 843.601, 'pool': 0.062, 'replay_lock': 17.648, 'replay_sql': 4.533, 'subjects': 1.695, 'keys': 10.791, 'before_prepare': 112.41, 'merkle': 0.959, 'mask': 4.228, 'hmac': 2.614, 'aes': 29.858, 'prepare': 60.364, 'archive': 3.387, 'encode': 8.65, 'after_prepare': 121.131, 'events': 158.449, 'locator': 42.971, 'outbox': 29.819, 'chain_lock': 1.298, 'custody': 28.932, 'commit': 16.773, 'response': 4.494}

B, 90 refus observés, temps moyens en ms.

{'admission': 0.056, 'receive': 27.863, 'parse': 2.458, 'window': 0.407, 'dispatch': 45.879, 'schema': 3.209, 'pow': 0.089, 'thread_return': 20.4, 'reject_sql': 198.08, 'response': 0.04}


## Interprétation

base5 est la référence de quatrième passe réexécutée, opt5 teste les feuilles réutilisées, les acquittements de vérification groupés et COPY pour les refus. final5 ajoute les notifications sans filtre de version, remplace le calcul de taille et rétablit les insertions groupées des refus. retained est la livraison, avec filtrage des notifications de versions déjà relues. opt5 a donné seulement 4 720 événements/s sur B, final5 13 062, base5 16 756 et retained 17 781. Le regroupement par COPY des refus n’a donc pas été conservé. Variabilité importante entre passages, en particulier sur le disque. Les essais n’isolent pas causalement chaque changement.

Sur le même moteur WSL2 et avec les services complets, chaque série programme 136 lots préfabriqués de 500, deux secondes par palier, douze clients et trois répliques actives. Le volume en base augmente entre les passages. Chaque série obtient 136 réponses 202, zéro expiration et zéro erreur HTTP, 68 000 événements supplémentaires en SQL. Départs mesure le volume divisé par le maximum entre deux secondes et l’écart premier–dernier départ. Débit reçu, accepté, persisté et confirmé coïncident en moyenne jusqu’à la dernière réponse selon les deltas et le nombre de 202. Les compteurs ne mesurent pas les instants d’arrivée réseau individuels. Les demandes restent dans requests avec temps client et serveur. Les percentiles serveur couvrent toutes les réponses de ces paliers. Les temps du générateur sont exclus du service. Le dernier palier préfabrique 17 194 événements/s. Le point à 1 000 a une p99 plus élevée que la référence sur seulement quatre requêtes.

CPU* et Mio* additionnent les maxima par conteneur du palier, non nécessairement simultanés. Ni ces sommes ni un pic Docker stats ne prouvent une consommation soutenue supérieure au quota. Les deltas cgroup de la série retenue donnent 224,70 ms CPU API et 117,59 ms HOT par lot, tâches de fond, collecte et pauses inter-paliers comprises. Les catégories SQL utilisent des motifs sur pg_stat_statements et ne couvrent pas toutes les commandes COPY. Les mesures murales de COPY et du commit proviennent du profil applicatif. Une durée partagée par un groupe ne correspond pas à quatre transactions. Les sous-étapes imbriquées ne se somment pas. Le temps du compteur de fenêtre inclut ses mises à jour de métriques. Aucun chronométrage isolé du GIL.

Le consommateur séquentiel attend encore trop longtemps. Au dernier palier, 843,6 ms de file et 158,4 ms de COPY par groupe observé, loin du budget de 33,33 ms par lot. L’acquisition du pool coûte 0,062 ms. Multiplier les serveurs fragmenterait la fenêtre PoW. Les traitements hors transaction sont limités aux calculs indépendants des clés. Le traitement des personnes reste protégé contre un effacement concurrent. Aucun changement de quota, de durabilité, de taille de groupe ou de format des événements SQL sans bénéfice démontré. La préparation multiprocessus, COPY binaire pour les événements et un nouveau partage de CPU restent non testés.

Le calcul de taille Timescale a été comparé sur une table sans compression de chunks, 64 856 064 octets identiques, environ 624 ms contre 0,730 ms en additionnant les tailles réelles des relations. Réévaluer si la compression des chunks est introduite. La compression LZ4 des colonnes est maintenue. Les snapshots incluent compteurs WAL, CPU et écritures. La supervision n’a pas été arrêtée.

Sur les 60 derniers lots de 500, corps moyen de 309 773 octets. Les maximums observés entre received_at et Last-Modified sont de 4,072 s, 5,271 s et 4,834 s pour N1, N2 et N3. La précision à la seconde de S3 ne permet pas de certifier le seuil strict. Les manifestes et SHA ont été relus. Ces limites et le débit excluent une validation des 900 000 événements. La dernière campagne longue historique en mode dégradé a eu 32 expirations, latence des seuls succès non comparable.
