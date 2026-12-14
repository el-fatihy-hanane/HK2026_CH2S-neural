# Exploitation du poste

[START_HERE.md](../START_HERE.md) regroupe toutes les commandes. Choisir la pile avant de commencer. Le navigateur du projet principal utilise 19443 et 19300. Le laboratoire utilise 29443 et 29300. Le script common.ps1 vérifie le nom du projet et la séparation des secrets. Le script start refuse la coexistence de deux piles du hackathon. stop conserve les volumes.

La configuration privée du poste conserve le projet Docker historique. Un extrait neuf du ZIP utilise le nom technique neural-hack, sauf surcharge explicite du jury. Ne jamais attacher ce déploiement neuf aux volumes d’un autre projet. Le profil de laboratoire active le chronométrage et pg_stat_statements. Les commandes normales ne publient ni MinIO, ni PostgreSQL, ni Prometheus.

Le répertoire scripts contient le démarrage, l’arrêt, le diagnostic, les tests et le conditionnement. init_env.py crée les paramètres locaux en mode exclusif. pack.py applique la sélection de fichiers du script officiel et compare le SHA avant extraction. Consulter GUIDE_DEPANNAGE.md si une étape échoue.

