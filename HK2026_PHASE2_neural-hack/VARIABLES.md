# Justification des 87 variables

Chaque nom correspond à une colonne float32 dans l’ordre du rapport. Une valeur manquante numérique est encodée −1. Les drapeaux valent 0 ou 1. Sauf mention de fenêtre, le contexte porte sur la journée UTC. Les identités servent uniquement aux regroupements en mémoire. Les variables dérivées ne sont pas nécessairement indépendantes.

| Colonnes | Source et apport de chaque mesure |
|---|---|
| ssh, base | Type SSH pour isoler les authentifications, DB pour isoler les requêtes. HTTP est la référence. |
| interne | Préfixe privé 10 pour distinguer un mouvement interne. Les autres plages privées ne sont pas couvertes. |
| code_http, refus_http | Statut précis pour les erreurs, regroupement 401/403/429 pour les refus et limitations. |
| connexion, recherche, methode_post | Route de connexion pour les essais, recherche pour les paramètres, méthode POST pour les envois. |
| octets, duree_ms | Volume sortant pour les transferts et durée harmonisée pour les traitements coûteux. |
| longueur, caracteres_speciaux | Taille de paramètres et part de caractères spéciaux fournie par le collecteur. Aucun contenu libre. |
| echec_ssh, mot_de_passe, utilisateur_invalide | Résultat, mode de connexion et compte inconnu séparent incident de clé et tentative systématique. |
| lignes_lues, erreur_db, lecture | Lignes retournées pour la masse, erreur pour une requête défaillante, SELECT pour l’accès en lecture. |
| automatisation, navigateur, nuit | Agent technique, agent interactif, créneau avant 06 h UTC. Indices faibles de routine, jamais preuve isolée. |
| activite_ip_jour, activite_ip_5min, activite_ip_heure | Le jour mesure la répétition lente, cinq minutes une rafale, l’heure une série intermédiaire. |
| comptes_ip, hotes_ip, sources_compte | Comptes par IP pour la dispersion, hôtes par IP pour le déplacement, IP par compte pour les accès répartis. |
| ssh_echecs, ssh_comptes, ssh_serveurs, ssh_total | Par adresse SSH, distinguer accumulation d’échecs, variété de comptes, dispersion des cibles et niveau d’activité. |
| echecs_compte, echecs_serveur_heure | Pression sur un compte et concentration horaire sur un serveur. |
| web_routes, web_introuvables, web_refus | Diversité de routes, erreurs 404 et refus par adresse différencient exploration et échecs d’accès. |
| web_connexions, web_agents, web_volume | Essais de connexion, diversité logicielle et transfert cumulé par adresse. |
| trafic_route_5min, sources_route_5min, refus_route_5min | Affluence, nombre de sources distinctes et pression sur les contrôles d’une route. |
| frequence_route, repetitions_ip_route, part_404 | Popularité relative, répétition par acteur et fraction d’erreurs 404 parmi les événements de la source. |
| db_volume, db_maximum, db_requetes, db_gabarits | Par compte DB, masse totale, plus gros résultat, cadence quotidienne et diversité des modèles de requête. |
| lignes_compte_heure, octets_compte_heure, volume_compte_jour | Séparer masse lue, masse transmise sur une heure et téléchargement étalé. |
| lecture_sensible | Catégorie fonctionnelle SQL pour contextualiser les lectures de données sensibles. |
| ssh_succes_ip, ssh_password_ip, ssh_hotes_compte, ssh_hotes_heure, ssh_ecarts_methodes | Succès, nombre d’usages du mot de passe, serveurs par compte, serveurs par adresse et par heure, part du mot de passe dans les événements de la source. Un pivot peut réussir sans échecs répétés. |
| anonyme, anonymes_route_5min | Compte absent ou générique à l’événement et masse de trafic sans compte sur une route. |
| erreurs_route_5min, erreurs_route_minute | Statuts 503 et 429, avec contexte de pression soutenue et de pointe brève. |
| agents_identiques_route_5min, part_agent_route, pic_route | Effectif du même agent, part de cet agent et rapport du trafic à la moyenne des 288 fenêtres quotidiennes. |
| route_sensible, lectures_ip, lectures_compte, lectures_compte_heure, lectures_ip_5min | Nature de la route, répétition par adresse, cumul par compte, pression horaire et rafale d’accès aux exports. |
| octets_sensibles_ip, fichiers_statiques_ip, recherches_ip, parametres_max_ip | Volume sensible, indices de navigation normale, répétition des recherches et forme la plus atypique des paramètres. |
| tentatives_compte, comptes_ip_5min, routes_ip_5min | Cible répétée, changements rapides de compte et balayage rapide de routes. |
| amont_lectures_ip, amont_parametres_max_ip, amont_web_connexions, amont_anonyme | Pour une requête SQL, contexte probable de l’accès HTTP le plus proche compatible dans les 60 ms précédentes. Distinguer extraction, paramètres inhabituels, authentification et accès anonyme. |
| amont_erreurs_route_5min, amont_pic_route, amont_activite_ip_jour, amont_activite_ip_5min | Distinguer erreurs, pic par route, activité quotidienne et brève de l’adresse HTTP probable. |
| amont_octets_compte_heure, amont_web_routes | Transferts du compte et diversité de navigation pour nuancer une lecture SQL volumineuse. |

Les rapprochements excluent les ex æquo à la milliseconde. Ils ne révèlent aucune identité. L’absence de correspondance donne −1. Le modèle ne permet pas d’attribuer avec certitude une requête SQL à une personne.
