# Contrôle du lot final

Les fichiers sous preuves/final documentent les constats du dernier laboratoire isolé. Les noms de fichiers indiquent le test. BEFORE et AFTER encadrent le changement SQL. warm mesure la préconnexion seule et pic la variante retenue. Le diagnostic pendant la panne et celui après reprise sont partiels, le contrôle direct de postgres-exporter ayant expiré. Les premières tentatives routes5 et G sont conservées.

Les tests Docker ont exercé les cinq fonctions officielles et sept groupes locaux sans dépendre des bibliothèques Windows de développement. La nouvelle clé P-256 et les clés de protection temporaires sont vérifiées dans fresh_keys.txt. Les sondes WORM sur objets et manifestes confirment COMPLIANCE 365 jours et le refus de suppression. Le contrôle des refus n’a trouvé aucun des 394 identifiants rejetés hors rejeu dans les versions des trois archives. La simulation à froid masque HOT en transaction et utilise des versions réelles sans spool. Elle ne reproduit pas une attente effective de 24 h.

Les neuf identifiants d’image correspondent au relevé de validation. L’accord sur le miroir jcometki/minio et le manifeste SHA256SUMS.txt original restent à obtenir. Ne transmettre ni les fichiers privés ni le laboratoire. Le ZIP, son empreinte et le relevé hors ligne sont à conserver séparément du dépôt privé. Les contrôles d’archive et la comparaison Git se font après emballage pour éviter toute référence circulaire.

## Historique de cinquième passe

# Audit final · Neural_Hack

## Contrôles exercés

Sur le laboratoire, le générateur s’authentifie par signature P-256. Le lot est contrôlé dans l’ordre structure, PoW, hash canonique, empreinte autorisée, signature, date, rejeu. Les refus contiennent l’heure, le batch_id exploitable, un pseudonyme d’expéditeur, la cause et le code HTTP. Avant le test à grande échelle, 365 identifiants refusés hors rejeux étaient absents des cinq tables de contenu et de toutes les versions des trois stockages.

Les 108 valeurs ou marqueurs recherchés dans le test de confidentialité n’apparaissent pas dans les logs et les données vérifiées. Les deux nœuds froids ont refusé la suppression d’une version de sonde par le compte root. Les données et manifestes contrôlés sont protégés en COMPLIANCE 365 jours. Une nouvelle version peut néanmoins être créée. Le code conserve les versions épinglées et vérifie les octets.

Le test de lecture froide masque HOT par une table temporaire vide avec une vraie file vidée. L’effacement transactionnel de ce test est annulé. Le cas G effectue aussi un effacement HTTP réel sur un sujet synthétique. Le test Keys génère une nouvelle paire P-256 et des secrets aléatoires dans un processus séparé. Il ne remplace pas les clés du serveur.

La corruption d’un lot récent parmi 2 000 lots avec modification du hash voisin déclenche une relecture prioritaire. Les écritures légitimes déjà épinglées sont exclues de la file prioritaire. La rotation régulière les relit toujours. Une notification perdue, une saturation de la file ou une modification hors protocole S3 peuvent allonger la détection au-delà du seuil.

## Limites

- Les approbations sont des secrets partagés. Les identités des opérateurs ne sont pas attestées par un fournisseur d’identité. Les limites d’export ne constituent pas un quota global par enquêteur.
- Les marqueurs de secrets sont heuristiques. Les champs techniques supposent un producteur authentifié. Les copies externes de clés ou snapshots antérieurs restent un risque de réidentification.
- Une preuve de présence ne démontre pas la véracité de l’événement. Une compromission simultanée de la base, de l’application et des clés n’est pas couverte.
- Le profil de laboratoire ne journalise que des temps, sans payload ni clé. Les configurations locales et l’accès Docker restent sensibles.
- Les budgets déclarés totalisent 4 vCPU et 6 048 Mio. fsync et synchronous_commit sont actifs. La machine hôte WSL2 possède ses propres variations de charge.

## Provenance

Neuf images locales. Pour MinIO, le miroir déclaré jcometki/minio correspond localement au manifeste amd64 sha256:3f97c5651cb6662b880c787a232b6b34fec8d8922e08d6617b25d241a21164bb. Index du verrou sha256:a1ea29fa28355559ef137d71fc570e508a214ec84ff8083e39bc5428980b015e, non démontré par le seul ID local amd64. Obtenir la confirmation des organisateurs pour cette source et le SHA256SUMS.txt original manquant. Aucun verrou ni tableau du jury modifié.

