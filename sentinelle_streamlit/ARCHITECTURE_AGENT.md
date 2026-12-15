# Sentinelle · Fonctionnement de l’agent

## Où intervient l’agent ?

Le modèle officiel traite les journaux et calcule 87 variables, une prédiction, une priorité puis trois facteurs. Streamlit lit les sorties terminées. Le moteur agent.py organise les vérifications après l’explication. Il ne charge aucun modèle, n’entraîne rien et ne modifie aucune prédiction. Ce moteur déterministe ne génère pas de conversation libre.

## Chaîne de consultation

1. **Contexte** — data_loader.py lit les quatre fichiers en lecture seule. Le CSV est projeté sur famille et score par blocs de 100 000 lignes. Les dates et les détails viennent du JSONL. Les rangs sont calculés avant les filtres. La pagination contient 25 lignes. Le condensat est calculé dans le même ordre que dans la console.
2. **Indices** — reference extrait la borne p95 du format produit par explainability.py. Le rapport est calculé seulement pour les mesures numériques avec référence strictement positive et variables non binaires. Une valeur manquante reste indisponible. Les facteurs originaux restent consultables. related compte uniquement les autres alertes de même famille et même jour. Ce décompte n’établit ni une identité, ni une campagne.
3. **Incertitude** — Toute alerte reste sans confirmation indépendante. Une liaison temporelle probable, une famille sans AP, une AP sous le seuil D2, des facteurs incomplets ou aucun dépassement exploitable conduisent à une incertitude élevée. Sinon elle est modérée. Ces catégories sont des précautions de revue et ne mesurent pas une probabilité. Un indicateur sous le p95 nuance une hypothèse sans la réfuter.
4. **Plan** — Relire le signal principal, comparer les alertes disponibles, vérifier sous autorisation la pièce manquante propre à la famille, puis documenter la conclusion. Les hypothèses légitimes viennent du référentiel PLAYBOOK. Ce sont des possibilités. Pour SQL, une recherche complexe est possible. Pour les transferts, un export planifié peut justifier le volume.
5. **Décision proposée** — ESCALADER par défaut. VALIDER concerne uniquement une action de vérification existante, si deux dépassements au moins concordent et que l’incertitude reste modérée, hors SQL et unknown. REJETER est une suggestion de clôture pour une classe nominale avec trois facteurs, au moins deux comparaisons sans dépassement et aucun indice supérieur au p95. Les seuils de concordance sont des choix conservateurs de conception, non ajustés sur une vérité cachée. La classe nominale est rarement représentée dans la file.
6. **Revue humaine** — La recommandation est calculée indépendamment de la décision historique. La console est seule responsable des écritures. Lecture de /sante, /, /journal et /preuve sur 8080. Seule la santé de Grafana est interrogée sur 3000. Les redirections sont refusées. Aucun accès SQL direct, aucun appel de blocage ou de mutation. Un reçu est lié uniquement à son événement principal.
7. **Rapport** — exports produit Markdown et JSON en mémoire, avec UTC, version du modèle, sources, faits, limites, plan, décision existante, preuve et historique des outils. Les extraits d’empreinte affichés restent des préfixes. Le reçu est celui de la démonstration, sans recalcul de Merkle dans Streamlit.

## Exemple et limites

Sur l’alerte e38e70e1be8f8f99b, le facteur d’activité associé au contexte HTTP vaut 386 contre un p95 de 74. Le rapport vaut environ 5,22. L’association à la requête DB reste temporelle. La décision recommandée est d’escalader sans blocage. La décision humaine n° 1 est lue séparément. Même une preuve d’intégrité valide ne confirme pas l’injection.

Les pages de console sont des vues HTML et non une API versionnée. Une modification de leur structure peut rendre certains champs indisponibles. Le cache des services dure douze secondes et se renouvelle lors d’une interaction ou manuellement. Les exports contenant un motif et un pseudonyme doivent être conservés sur le poste autorisé. L’application locale ne remplace pas une plateforme multiutilisateur authentifiée.
