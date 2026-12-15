# Du journal à la décision

## Périmètre et contrat
Sentinelle traite un lot clos, de un à quatre jours. L’heure influence les fenêtres et le budget. Le modèle peut utiliser le reste du jour, donc les résultats ne sont pas des performances en temps réel. Le test public sert au contrat, aux mesures système, au contrôle qualité et à la démonstration. Les étiquettes viennent exclusivement de train.

~~~
Parquet → harmonisation → événement unique → contexte UTC → 87 variables float32
                                                 ↓
                              gradient boosting + forêt + profils
                                                 ↓
                          score de risque · famille · priorité
                                                 ↓
                              CSV · JSONL · rapport qualité
                                                 ↓
       rapport de validation → console → PostgreSQL → lecteur Grafana
                                  ↓
                    revue humaine → journal en ajout seul
~~~

## Nettoyage
Les sept premiers fichiers utilisent client_ip, host et ua. Le schéma moderne utilise src_ip, dst_host et user_agent. L’ancien collecteur est **inféré** selon la forme de la date et regroupé comme ancien-vector quand le format ne tranche pas. Cela ne prouve pas sa provenance. Les compteurs de collecteur concernent les événements uniques, attribués à la première ligne, après récupération de valeurs valides des copies. Le total des doubles se calcule avant cette attribution. Pour les champs de date, adresse et octets, priorité à une valeur valide, avec préférence pour un horodatage précis. Les autres champs proviennent de la première copie. Des copies contradictoires sur ces champs demanderaient une règle de résolution supplémentaire.

Les dates ISO avec décalage, les epochs en millisecondes et les dates civiles jour/mois/année sont converties en UTC. Le décalage civil observé en mars avant le passage à l’heure d’été est compatible avec Europe/Paris. Le choix de ce fuseau reste une hypothèse pour les autres périodes. Une heure locale ambiguë ou inexistante reste manquante. Une date antérieure à 2026 aussi. Ces événements reçoivent un score et une priorité de −1, sans jour inventé. Lors de l’apprentissage, un fichier représente une journée de collecte et inclut ces cas dans certains comptes de journée. À la prédiction ils forment un groupe séparé. Cette différence et la faible précision à la seconde des dates locales limitent les jointures temporelles.

IPv4 décimale, suppression des zéros initiaux, des ports et du préfixe IPv4 mappé. Les invalides ne sont pas regroupées en un faux acteur pour calculer les fréquences. Séparateurs de milliers retirés, kB décimaux, valeurs négatives et sentinelles HTTP à partir de 2³²−1 exclues. Le rapport les divise par tous les événements uniques. Les durées DB sont converties de secondes en ms. Les durées négatives sont manquantes. Le décompte SQL négatif est signalé puis ramené à zéro pour les agrégats. Chaînes en minuscules, espaces retirés, version de route et barre terminale normalisées. La colonne hors_ordre compte les inversions entre voisins, sans être utilisée pour apprendre.

## Apprentissage et classement
Chaque jour, conserver les exemples d’attaque cohérents et 4,5 % des exemples nominaux, tirés avec la graine 260315. Leur poids est l’inverse de cette probabilité. Des libellés synonymes et variantes de casse sont réconciliés. Les conflits entre label et famille sont exclus. Les attaques passées inaperçues parmi les lignes nominales ne sont pas récupérables avec certitude. La validation officielle utilise la normalisation du kit. Ni campagne, ni identifiant, ni indice de ligne ne sont variables du modèle.

HistGradientBoostingClassifier utilise 95 itérations, 23 feuilles et surpondère les attaques, en particulier le mouvement latéral. ExtraTreesClassifier utilise 48 arbres et prédit la famille. Le risque connu combine 67 % de la sortie binaire et 33 % du complément de la masse nominale de la forêt. Sur un pivot SSH interne vers au moins dix serveurs, le score binaire peut prévaloir. La branche anomalie compare vingt signaux aux quantiles 99,9 % nominaux par source. Les deux excursions les plus fortes font croître l’indice. Une nouveauté ≥ 0,96 et une masse maximale de famille connue < 0,36 ouvrent la classe unknown. En deçà de 0,54 de risque connu, les autres événements restent nominaux.

Une règle complémentaire exige SSH interne, au moins huit serveurs vus depuis l’adresse et par le compte, au moins quatre succès, au plus trois comptes, une part de mots de passe ≥ 35 % et un risque connu > 0,10. Elle ne s’applique que si la famille a été apprise. Elle peut confondre une maintenance avec un incident. La transformation monotone par famille 1 − (1 − score)^p relève les mouvements latéraux (p = 3), les extractions (2), la force brute et les suspicions SQL (1,15). Pour unknown, plusieurs excès renforcent le score. Ces choix proviennent de tests temporels de développement. Le résultat n’est pas une probabilité calibrée. Une validation externe reste nécessaire.

La priorité réduit les répétitions par famille et adresse, par compte pour les extractions et par route et demi-heure pour les dénis de service. Ce sont des approximations de campagne. L’utilité est divisée par 1 + 0,55 × log(1 + répétitions). Une première revue favorise jusqu’à 12 signaux par famille et 14 inconnus au-dessus de 0,35. Une anomalie isolée pèse moins qu’une série. Une priorité peut dépasser 1. event_id départage les égalités. Les explications rejouent le modèle en remplaçant une colonne à la fois par la médiane nominale de même source. Si nécessaire les bornes p5 et p95 sont essayées. On retient les trois plus fortes baisses observées. La référence peut être manquante. Ces variations ne sont ni additives ni causales et des variables corrélées peuvent masquer une contribution.

## Mesures reproductibles
Suivre START_HERE pour la mesure principale. La comparaison temporelle et aléatoire utilise les mêmes observations échantillonnées, les mêmes tailles et les mêmes hyperparamètres. Les AP y sont favorisées par la surreprésentation des attaques. Les fenêtres secondaires suivent les fichiers d’origine. Les simulations de robustesse utilisent les étiquettes harmonisées cohérentes, donc comparer uniquement à leur propre témoin. Les retraits enlèvent toutes les cibles de la famille avant estimation des arbres et des profils. Le contexte quotidien reste celui du trafic observé. Les modèles de retrait sont allégés (45 itérations, 20 arbres). Le score d’une campagne vue peut provenir d’une autre prédiction que unknown.

Dans une copie de travail après les étapes 1 et 4 du guide, conserver le modèle 17 jours dans $essai avant son remplacement, ou en recréer un. Tous les caches restent confidentiels et hors soumission.

~~~powershell
& $py "$essai/train.py" --data "$essai/validation"
$cache = "$essai/cache"
$recherche = "$essai/recherche"
New-Item -ItemType Directory $recherche
Copy-Item *.py $recherche
& $py "$recherche/train.py" --data $data --cache-validation $cache
foreach ($mode in 'rolling','compare','robust','omit') {
    & $py validation.py --data $data --kit $kit --cache $cache --mode $mode
}
& $py validation.py --data $data --kit $kit --cache $cache --mode omit --family sqli
& $py tests/comparaison.py $kit "$essai/validation" $cache $essai "$essai/ablation"
& $py tests/audit.py "$data/test_public.parquet" "$lab/results" "$essai/revue.json"
& $py tests/profil.py predict "$data/test_public.parquet" "$essai/profil"
~~~

Les temps de profil sont imbriqués. Les agrégations transform sont incluses dans les variables et la lecture dans le nettoyage. Le pic RSS échantillonné ne constitue pas une borne absolue. Les roues Linux fournies par le kit ne sont pas des dépendances de l’inférence Windows.

## Du signal à la preuve
demo_phase1.py récupère deux alertes réelles compatibles avec l’énumération du laboratoire, puis retrouve les lignes correspondantes par event_id. La date de l’alerte est conservée. Chaque log_id est un UUIDv5 du couple lot et événement pour éviter les collisions entre rejeux. Le type et la famille sont transposés. Statut numérique conservé si présent, sinon 0. Adresses de documentation et acteur anonyme remplacent les identités. L’action recommandée et la référence du signal sont consignées. Le reçu local associe les deux paires.

Le générateur de développement crée une enveloppe fraîche. Le lot transformé est recanonisé, signé en P-256 avec la clé de développement du kit et soumis au travail exigé. Lecture masquée avec rôle investigator, dossier et motif. Les trois objets sont comparés par hachage, les deux répliques protégées et les manifestes sont contrôlés par le laboratoire. La feuille est recalculée sur le contenu envoyé et vérifiée avec ses voisins et la racine. Les chaînes de garde et d’audit sont vérifiées séparément. La preuve porte sur le lot transformé à partir de l’ingestion de démonstration. Elle ne garantit ni l’authenticité antérieure du fichier historique, ni la justesse du diagnostic.

## Contrôles complémentaires

Pour isoler le traitement des cibles, tests/etiquettes.py réapprend sur les 17 mêmes jours avec la normalisation minimale des familles du kit, sans exclusion explicite des contradictions. La mAP vaut 0,890308 et le F1 macro 0,970371 contre 0,889477 et 0,969863 après harmonisation. Les deux variantes retrouvent 31 campagnes sur 31. Le léger écart est en faveur du témoin et ne justifie aucune affirmation de gain. Nous gardons la gestion explicite des conflits pour éviter une supervision contradictoire et documenter les exclusions. Un second test permute le fichier après ajout de 40 doublons et de valeurs atypiques. Sur 11 715 événements distincts, les 250 alertes restent dans le même ordre.

~~~powershell
& $py tests/etiquettes.py $kit "$essai/validation" "$essai/temoin"
& $py tests/permutation.py "$data/test_public.parquet"
~~~
