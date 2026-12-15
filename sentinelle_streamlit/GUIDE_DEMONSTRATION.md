# Sentinelle en 2 min 35

Extension hors compétition. Demander l’accord des organisateurs avant toute projection, captures comprises. Sans cet accord, utiliser exclusivement les livrables officiels. Préouvrir les onglets locaux et laisser la console en lecture seule.

**0:00 à 0:30 · Vue d’ensemble**
« Pour la mAP des familles connues en validation, la baseline atteint 41,50 % et Neural_Hack 88,95 %. Pour l’analyste, la question est simple. Avec seulement 250 alertes à examiner, combien de campagnes pouvons-nous repérer ? »

**0:30 à 0:55 · Priorisation**
« Sur les 31 campagnes de validation, la baseline en couvre 10. Le classement par score en retrouve 18. À budget égal, la diversification en couvre 31. Ce résultat porte sur ce lot de validation. »

**0:55 à 1:25 · Investiguer le cas SQL, puis page 05**
« Voici les trois facteurs d’origine. L’activité atteint 386 événements contre 74 au 95e percentile, soit 5,22 fois cette référence. Le paramètre atteint 44,3 contre 7. Le compte est anonyme. Ces indices justifient une enquête. Le rapprochement HTTP repose sur le temps et ne permet pas d’attribuer la requête à cet utilisateur. »

**1:25 à 2:00 · Page 06, Investigation Assistant**
« L’assistant distingue les observations des hypothèses. Son plan est d’examiner la requête, de rapprocher les journaux HTTP et base de données, puis de rechercher un élément indépendant qui confirme ou infirme cette association. Il recommande d’escalader. Bloquer maintenant pourrait pénaliser un utilisateur légitime. »

**2:00 à 2:35 · Page 10, [journal](http://127.0.0.1:8080/journal) et [preuve](http://127.0.0.1:8080/preuve)**
« Neural_Hack_Analyst a déjà choisi ESCALADER. La décision numéro 1 reste dans le journal officiel. Le reçu de phase 1 documente l’intégrité de l’événement de démonstration. Il ne prouve pas une attaque. Nous aidons l’analyste à prioriser, comprendre, investiguer et décider, avec une trace vérifiable. »

## Questions du jury

1. **Pourquoi un agent ?** Il organise les vérifications autour de l’alerte choisie.
2. **Quel LLM ?** Aucun. Des règles locales produisent une réponse reproductible.
3. **Comment fonctionne-t-il ?** Il lit les facteurs, compare les références et consulte les traces disponibles.
4. **Comment éviter les inventions ?** Une donnée manquante reste inconnue. Une règle peut néanmoins se tromper.
5. **Qui mène l’enquête ?** L’analyste suit le plan et vérifie les journaux sources.
6. **Peut-il modifier le score ?** Non, il lit les sorties existantes.
7. **Peut-il bloquer ?** Non, aucune commande de remédiation.
8. **Où vont les données ?** Elles restent locales. Les exports doivent rester protégés.
9. **Pourquoi trois interfaces ?** Grafana supervise, Streamlit explique et la console consigne les décisions.
10. **Quel apport pour la partie 3 ?** Le plan et les incertitudes explicitent l’arbitrage humain.
11. **Sans Internet ?** Oui avec dépendances et résultats installés. Le journal exige la console locale.
12. **Quelles limites ?** Corrélation temporelle, couverture mesurée sur validation et dépendance au format HTML.
13. **Comment vérifier la conservation ?** Comparer les empreintes avant et après, puis relire le journal et la preuve.
