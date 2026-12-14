# Neural_Hack · diagnostic d’ingestion A et B

Les mesures du 14 décembre 2026 portent sur le laboratoire privé hk2026-neural-lab, sur 29443. Les onze services permanents fonctionnaient et storage-init avait terminé avec succès. Aucune modification du kit. Les chiffres historiques de QUALIFICATION.md concernent la passe précédente. Tous les tableaux de mesure de cette passe sont dans [preuves/AB6/mesures.md](preuves/AB6/mesures.md).

## Conclusion

Deux problèmes se cumulent. Le générateur public accumule des lots qui vieillissent avant l’envoi. Le serveur est également saturé avec des lots parfaitement frais. La file du consommateur de transactions et les écritures durables dominent à forte charge. Le délai de traitement d’un lot isolé est déjà supérieur à la cible. A et B restent en échec.

## Audit du client et du sujet

La partie 6 de SUJET.md prescrit load --rate 15000 --duration 60 comme essai public A. Le tableau des épreuves évoque également plusieurs minutes. Le kit calcule max(1, rate // batch_size), puis multiplie par la durée. Par défaut batch_size vaut 500, workers 32, timeout 10 s, difficulty 8. À 15 000, il planifie donc 30 POST par seconde. À 50 000, il en planifie 100. Les deux divisions tombent juste. Chaque requête utilise un lot entier.

Le générateur crée les événements, deux adresses IP, un UUID déterministe par log, le JSON canonique, le hash, la signature et le PoW. Il capture une seule date avant la boucle de production. Les graines des lots diffèrent au sein de la campagne. Réutiliser la graine par défaut dans une seconde campagne contre la même base reproduit les batch_id. Le nouveau lanceur choisit une graine de campagne distincte.

La fonction officielle run_load a été appelée directement avec une clé DEV dérivée en mémoire, sans écriture de clé dans le kit. Le minuteur de charge commence après préparation. Chaque worker attend son heure et sa propre réponse HTTP. Les 32 workers sont concurrents. Une fois tous occupés, les requêtes futures attendent un worker libre. urllib ouvre une connexion par requête. Les percentiles officiels excluent les non-2xx. Le code 0 regroupe expirations et erreurs réseau.

Le scénario ddos du kit change les événements et garde un PoW valide. Il n’existe pas de commande publique générant directement la majorité de PoW invalides du jury. B a donc été reproduit avec les fonctions officielles de génération et de recherche de nonce invalide. Les lots légitimes visent huit bits, suffisants aux deux difficultés. Le nonce invalide échoue dès six bits. Le jury privé reste inaccessible.

L’ancien benchmark.ps1 délègue à load_local.py, qui crée A pendant les envois avec 16 threads. B préfabrique 100 lots. profile_local.py utilise douze threads, avec préparation en amont. Les taux précédemment dénommés sent divisaient le volume par le temps jusqu’à la dernière réponse. Les nouveaux outils enregistrent les départs séparément. Les dates de réception serveur sont mesurées au début ASGI, après le transport HTTP. Un appel d’écriture socket ne prouve pas la réception à cet instant.

## Tests distincts

1. Génération seule. Les 100 lots de 500 événements sont distincts et validés par verify_batch. Débit observé 11,08 puis 14,33 lots/s. Sur 1 800 lots, 9,94 lots/s. Le profil cProfile du second essai impute environ 112 ms cumulées par lot à la fabrication des IP, 10,84 ms aux identifiants, 5,59 ms à la canonicalisation et 2,07 ms au PoW. Les coûts instrumentés imbriqués ne s’additionnent pas. La signature est incluse dans la génération. Son temps de création n’a pas été isolé du reste du générateur.
2. Transport seul. Un récepteur éphémère sur 127.0.0.1 lit intégralement les corps puis répond 204. Le client officiel a livré 60 et 200 lots sur deux secondes programmées, avec 60 puis 200 ports source. La variante persistante a utilisé huit connexions et atteint 30,29 et 100,17 lots/s sur l’intervalle premier–dernier corps. La rafale de rattrapage rend le taux premier–dernier trompeur si le premier paquet arrive tard. Aucun événement n’est persisté dans ce test.
3. CPU isolé dans le conteneur API. 25 passages mesurés après préchauffage sur un lot de 500, en excluant les entrées-sorties SQL et MinIO. Moyennes de temps CPU du thread de 121,74 puis 81,38 ms. Les compteurs détaillés ajoutent du coût et le périmètre du chronométrage des caches a changé. Comparaison appariée de 40 sérialisations sur un même lot, médiane 10,07 → 2,82 ms CPU. Égalité octet par octet vérifiée.
4. SQL isolé. Tables persistantes de diagnostic dans le schéma diag6, données synthétiques protégées, aucun enregistrement dans la chaîne publique. Index copiés depuis events. COPY seul, médiane 81,02 puis 29,60 ms, commit 22,43 puis 23,45 ms. Il ne s’agit pas de la table hypertable en production. Sur 24 transactions alternant l’ancien et le nouveau protocole par groupes de quatre, les écritures répertoire, outbox et livraisons ont pris 283,494 puis 243,134 ms en médiane. Commit séparé 13,833 puis 16,586 ms. Les tables de diagnostic restent confinées au laboratoire.
5. Pile complète. Tous les services, les vérifications, la réplication et les métriques sont conservés. Le laboratoire contenait déjà 2 027 lots, dont 584 de 500. La population et les conditions WSL2 diffèrent de la passe précédente. Les palier courts représentent deux secondes programmées chacun avec drainage. Les deux séries de 136 requêtes ont chacune reçu 136 réponses 202 sans timeout. Au dernier palier, le débit SQL baisse de 917 à 780 événements/s et la p99 descend de 10 790 à 9 903 ms. La file finale monte de 56 à 228 tâches. Aucun gain global de capacité démontré.

## A · trois expériences à distinguer

- Charge officielle de 60 secondes. 181,018 s de préparation, 78,284 s d’envoi jusqu’aux réponses. Environ 1 329 écritures client sur les 60 premières secondes et 1 319 démarrages ASGI dans les 60 secondes suivant le premier. Les 1 800 lots ont tous reçu 422. La base a enregistré 1 800 refus clock supplémentaires. Aucun timeout client et aucun 500. Il n’existe aucune p99 d’acceptation pour cette campagne.
- Contrôle officiel de deux secondes. 60 lots préparés en 4,29 s. 60 lots supplémentaires et 30 000 événements dans custody, 16 confirmations 202 côté client et 44 statuts 0. Le serveur a terminé des opérations après l’abandon du client. La durée client ne donne donc pas la durée exacte de persistance des 60 lots. Les 44 statuts 0 ne permettent pas de compter précisément les seuls timeouts.
- Essai complémentaire frais sur 60 secondes. Production concurrente, file de 48 lots, 16 clients persistants et aucun rattrapage de créneau manqué. Le producteur a construit 186 lots dont 137 sont partis. 1 663 créneaux manqués sur 1 800. 121 confirmations dans la minute et 137 après drainage en 69,294 s, 68 500 événements persistés, 101 tâches au relevé SQL. Aucun refus ni 500. Débit confirmé dans la minute 1 008,33 événements/s, puis 988,54 sur la durée totale. Les 18,20 s affichées dans la colonne préparation sont le temps cumulé de fabrication pendant la campagne, hors attente de la file pleine.

## B · pression proposée et débit traité

La rampe à 20, 40, 60, 80 et 100 lots/s a utilisé 90 % de lots invalides. Avec 32 connexions, le dernier palier n’a démarré que 34 requêtes ASGI dans la première seconde. Le second test OpenB prépare 100 connexions locales pour éliminer la dépendance aux réponses précédentes. Les 100 corps sont remis au transport en une seconde. L’API commence 83 requêtes dans la première seconde, les 100 en 1,214 s et termine en 5,329 s. Les 90 réponses 429 et dix réponses 202 concordent avec les deltas SQL. 5 000 événements légitimes persistés. Aucun timeout, aucun 500. 9 383 événements proposés traités par seconde sur toute la durée et 938 légitimes persistés/s. Health atteint 661 ms au maximum des sondes.

Client OpenB p50/p95/p99 tous statuts en ms 2 582 / 3 879 / 4 369. Serveur après réception pour les 429, 712 / 1 210 / 1 237. Pour les 202, 1 784 / 2 455 / 2 455. Pour les refus, 2,05 ms de PoW contre 651 ms dans la phase qui attend l’écriture de la preuve. Cette phase comprend aussi l’attente en file et la reprise de coroutine. Les sondes OpenB ont vu au plus 12 000 événements dans la fenêtre et six bits. La montée à huit bits n’a pas été démontrée pendant cette rafale. La fenêtre de l’API est mise à jour après admission et parsing, donc plus tard que le départ sur le réseau.

## Chemin critique et corrections

Voir le tableau détaillé de mesures.md. À un lot/s, la file ne prend que 1,82 ms, la préparation 86,91 ms, COPY 92,45 ms et le commit 23,51 ms. À la cible de 30 lots/s, la file représente 3 540 ms en moyenne, COPY 815 ms et le commit 501 ms par opération de groupe. Le pool prend 0,37 ms et le verrou de chaîne 9,34 ms. PostgreSQL a montré des attentes WALSync et WALWrite. Les coûts de HMAC, masquage et AES sont inclus dans la préparation. Les appels d’index et d’outbox partagent désormais une synchronisation, ils ne mesurent pas séparément le CPU SQL. Les phases par lot d’une transaction commune ne doivent pas être multipliées par quatre.

La nouvelle canonicalisation spécialisée ne s’applique qu’après validation du schéma plat. Elle trie les clés selon le contrat et utilise le sérialiseur déjà livré. Les recherches de marqueurs des champs personnels sont réutilisées. La transaction utilise un pipeline psycopg pour le répertoire, la file et les livraisons, avant de verrouiller la chaîne. Les lecteurs de clés restent protégés contre un effacement concurrent. Aucun 202 avant commit. La fenêtre globale et le consommateur unique sont maintenus. Les essais n’établissent pas qu’un autre partage CPU, une autre taille de groupe ou davantage de workers améliorerait cette charge.

Les mesures incluent HK_PROFILE. Les traces WIRE couvrent l’entrée ASGI jusqu’au retour du dernier envoi. Le profil server_ms approche le temps après réception complète et exclut l’admission. La p99 du kit est celle de hk_ingestion_seconds sur les acceptations, distincte de la p99 client. Les mesures individuelles et les refus sont conservés dans les JSON. Les maxima CPU et mémoire de mesures.md additionnent des maxima non simultanés. Docker stats n’a pas fourni de tour dans certaines fenêtres très courtes. Ces valeurs manquantes sont indiquées par un tiret. Elles ne signifient pas zéro.

## Régression

C, détection 0,398 s, réparation 0,499 s. F, neuf 202 et rattrapage en 32,657 s. D réussi. Premier contrôle G expiré après une rafale D avec tâches encore en file, puis G réussi en 5,953 s pour son contrôle de réplication. Lectures indépendantes des archives et effacement vérifiés. Le délai de cinq secondes reste non garanti. Les 2 529 identifiants rejetés hors rejeux sont absents des cinq tables et des trois inventaires de versions. Dernier état du laboratoire, 2 671 lots complets et file vide.

## Reproduction

Depuis le dossier équipe, arrêter le projet principal et lancer scripts/start.ps1 -Lab -Build comme indiqué dans START_HERE.md. Les tests restent limités à la boucle locale et au projet de laboratoire. Choisir un mode à la fois, en attendant que le laboratoire soit healthy. Les modes A et B historiques restent disponibles.

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/benchmark.ps1 Client
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/benchmark.ps1 Micro
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/benchmark.ps1 Low
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/benchmark.ps1 Short
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/benchmark.ps1 ShortOfficial
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/benchmark.ps1 OfficialA
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/benchmark.ps1 FreshA
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/benchmark.ps1 RampB
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/benchmark.ps1 OpenB
~~~

Le mode Micro crée les tables diag6 de laboratoire. La commande py -3.12 api/tests/run_compare6.py après Assert-Lab compare les deux protocoles. Les essais complets ajoutent de vrais lots de test aux volumes. Les résultats de la cinquième passe et son ZIP restent séparés et inchangés.

