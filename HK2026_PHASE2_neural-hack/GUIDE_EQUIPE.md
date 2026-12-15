# Notes de soutenance · 15 minutes, puis 10 minutes de questions

Répartir les quatre blocs selon les personnes présentes. Les rôles sont des suggestions de prise de parole, sans attribution de développement. Si l’équipe est plus nombreuse, séparer D3 de la preuve ou les limites de l’éthique. Chaque membre doit répondre à une question. Utiliser le PDF remis, sans retouche.

## A · Journaux et architecture — 3 minutes, diapositives 1 à 3

**1.** « Notre contrainte, ce sont les 250 lectures possibles chaque jour. Comment éviter qu’une seule campagne remplisse la file ? Nous suivons la couverture des campagnes en plus du classement événement par événement. »

**2.** Ouvrir D1. « Les copies rendent une activité banale plus fréquente. Nous restaurons les valeurs disponibles avant d’agréger. Les événements non datables restent dans le CSV, mais leur attribuer une journée aurait faussé le budget. »

**3.** Suivre les cinq étapes sur la diapo. Pointer la séparation entre calcul du score, décision et conservation de la preuve.

Questions à prendre en priorité
- Pourquoi Paris ? Les copies horodatées de plusieurs façons montrent un décalage compatible avant le changement. Un test couvre les deux côtés du passage et traite une heure impossible comme manquante. Le fuseau reste une hypothèse.
- Le système est-il temps réel ? Non. La journée doit être close. En continu, il faudrait recalculer des fenêtres passées et refaire toute la validation.
- Que devient l’IP ? Elle sert aux regroupements, puis seules des mesures de comportement entrent dans les arbres.

## B · Détection et évaluation — 4 minutes, diapositives 4 à 6

**4.** « Une succession de connexions réussies peut aussi justifier une revue. Le nombre de serveurs et le mode d’authentification complètent les échecs. Les quantiles nominaux permettent de signaler un comportement inhabituel même sans famille convaincante. »

**5.** Ouvrir D2. Lire le tableau dans l’ordre baseline, hybride, F1. Les 17 premiers jours servent à l’apprentissage et les quatre derniers à la validation. La mAP fait peser chaque famille autant que les autres. Le jury utilisera d’autres données.

**6.** « À score seul, 18 campagnes seraient visibles sur 31. Avec la priorité, nous en retrouvons 31. En retirant une famille avant d’apprendre, la détection de l’inédit reste bien plus difficile pour SQL que pour le balayage web. » Montrer les jours dans Grafana.

Questions à prendre en priorité
- Pourquoi pas Isolation Forest seul ? mAP 0,323 contre 0,717 pour le gradient boosting binaire seul. L’hybride atteint 0,889 sur la même période.
- Pourquoi le score n’est-il pas une probabilité ? Pondération, échantillonnage et transformation par risque modifient l’échelle. 0,99 ne signifie pas 99 % de certitude.
- Pourquoi séparer les jours ? Le partage aléatoire peut mettre une campagne des deux côtés. Sur l’échantillon, l’écart observé vaut environ 0,0034. Les prévalences de cet essai ne sont pas celles de la validation officielle.
- Comment tester une dégradation ? Comparer au témoin de la même simulation. Perdre des adresses est le scénario le plus coûteux.

## C · Investigation et preuve — 5 minutes, diapositives 7 à 9

**7.** Ouvrir l’alerte depuis GUIDE_DEMONSTRATION. Lire les trois observations. « Remplacer le premier facteur par sa référence abaisse le score de 0,151. Le rapprochement entre HTTP et DB utilise la proximité temporelle, sans certitude d’identité. »

**8.** Montrer la décision sous l’alerte et dans le journal. « La source est environ 5,22 fois au-dessus du 95e percentile. L’analyste choisit d’escalader et de vérifier la requête. Il n’y a pas de blocage. » Montrer le motif, la date et l’empreinte. Aucun besoin d’une seconde inscription.

**9.** Ouvrir Preuve. « Nous avons transformé deux alertes en événements minimisés, puis signé et ingéré ce lot en laboratoire. Nous avons comparé les copies, refait le calcul de la racine et contrôlé garde et audit. » Montrer les deux identifiants. L’archivage de démonstration est postérieur au fait historique.

Questions à prendre en priorité
- Une empreinte prouve-t-elle une attaque ? Elle permet de vérifier l’intégrité du lot à partir de l’ingestion. Le diagnostic est séparé.
- Peut-on modifier le motif ? Chaque correction s’ajoute. Le rôle de la console ne possède aucun droit d’édition sur les décisions. Un administrateur de base reste privilégié.
- Qui a autorisé la lecture ? La route de recherche exige le rôle d’enquête, un dossier et un motif. La réponse utilisée reste masquée.
- Pourquoi le reçu est-il absent sur une installation neuve ? Le journal et les preuves opérationnelles sont locaux. La soumission ne les précharge pas.

## D · Risques et décision — 3 minutes, diapositives 10 à 12

**10.** « Sur 1 000 lectures, 80 portent une étiquette légitime. Le taux de 0,174 % a un autre dénominateur, l’ensemble des événements légitimes. Les deux chiffres sont nécessaires. »

**11.** Distinguer le vrai cas de validation à 159 comptes et le cas public non étiqueté. Une adresse peut être partagée. Décider sur un score seul exposerait des personnes légitimes à une interruption.

**12.** Ouvrir D4. « Les seuils de ressources sont respectés sur notre poste. Nous proposons un pilote avec surveillance des extractions et de SQL. La décision de production reste humaine. »

Questions à prendre en priorité
- Que surveiller en premier ? Défauts de collecte, changement de la part suspecte, inconnus en attente, retours d’investigation.
- Pourquoi des réserves avec 31 campagnes ? La présence d’un événement ne garantit pas la détection complète. La période a servi au réglage et les labels sont imparfaits.
- Quelle réaction si un seuil technique est franchi ? D4 recommande de ne pas déployer. Conserver les preuves, diagnostiquer puis remesurer.
- Quelle est la limite éthique ? Le motif est obligatoire et la collecte minimisée. Une attribution automatique à une personne reste injustifiée.
