# Grafana · interpréter les cases vides

Ouvrir 19300 sur la pile principale ou 29300 au laboratoire. Choisir cinq minutes et lancer demo Dash. Les fichiers de preuves/validation contiennent les mesures brutes. Règle de lecture de panels.py, chaque ligne donne le tableau, le numéro du panneau, la requête, le nombre de valeurs puis les extrêmes. Pour SQL il compte les lignes. Un résultat None ne signifie pas zéro.

Les treize cibles observées sont joignables après reprise, voir after.txt. Pendant F, une cible MinIO était indisponible dans sources.txt. Les 29 métriques de l’API ont des échantillons. grafana5.txt confirme la variation des compteurs et de la difficulté via la source Grafana. Aucun tableau officiel modifié.

| Panneaux | Mesure attendue et cause | Contrôle et suite |
|---|---|---|
| Synthèse 21 et 23, A8 et A15, B16 | container_cpu_usage_seconds_total par projet et service | cAdvisor ne renvoie que l’agrégat sans labels Compose. Le journal signale une couche Docker non identifiée. |
| Synthèse 22 et 24, A16 | container_memory_working_set_bytes | Même absence de service et container_label_com_docker_compose_project. Docker stats fournit une observation indépendante. |
| B8 et B17 | container_start_time_seconds et container_network_receive_bytes_total | Les séries réseau sont par interface, sans service api. Le réétiquetage de Prometheus ne peut pas déduire le service. Vérifier sur le moteur Linux du jury. |
| A7 | hk_http_requests_total filtré sur codes 5xx | Aucun 5xx observé pendant le test. Le filtre ne renvoie aucune série, ne pas générer une panne pour remplir la case. |
| D8 | Différence entre somme des refus et hk_db_rows_rejections | La somme perd ses labels, la série PostgreSQL garde instance, job et server. La soustraction PromQL ne trouve aucune paire. Les deux entrées existent. Signaler au jury, sans changer sa requête. |
| B11 C, D11, D12, G12 B, G15 | Taux et hausses strictement positives des refus et accès sur 10 à 30 secondes | live_panels.py a rejoué des demandes pendant la collecte. Ces cases ont alors fourni des valeurs dans live-panels.txt. |
| F8 | minio_cluster_usage_object_total pour N1 et N2 | Valeur manquante pendant l’arrêt, de retour après reprise. Les manifestes supplémentaires doivent être distingués des lots. |

Les 22 cibles de la War Room ont répondu. Les compteurs API repartent au redémarrage du processus alors que les totaux SQL persistent. En cas d’écart, comparer les deltas sur une fenêtre sans redémarrage.

