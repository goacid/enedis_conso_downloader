# Notes de version

## v1.1.0 - 2026-12-23

Cette version regroupe l'adaptation au portail Enedis actuel, l'exécution
automatisée avec Docker et le durcissement des accès et des fichiers locaux.

### Nouveautés

- Image Docker minimale avec Python, Chromium et ChromeDriver compatibles.
  Récupération automatique en mode headless, sans serveur ni port exposé.
- Configuration Docker par variables d'environnement : identifiants, dates,
  fuseau horaire et récupération récurrente. Par défaut, récupération des sept
  derniers jours jusqu'à hier, puis arrêt.
- Montage direct de `dockers/.data/` sur `/data` : les XLSX sont disponibles
  sur l'hôte dans `dockers/.data/downloads/`, sans commande de copie.
- UID/GID du conteneur configurables pour Docker standard et rootless.

### Corrections

- Installation indépendante du répertoire de lancement, réutilisation du
  virtualenv et du driver existants, et restauration du modèle de configuration.
- Sélection de « Courbe de charge (kW) » et de l'onglet « Heure » sur le portail
  actuel, avec maintien de la compatibilité avec l'ancien parcours.
- Protection contre les iframes de mesures réduites à une hauteur nulle.
- Vérification de la période affichée et prise en charge du rafraîchissement
  automatique des mesures.
- Autorisation des téléchargements multiples limitée au domaine de mesures
  Enedis, notamment pour les périodes annuelles.
- Confirmation des téléchargements par détection d'un fichier nouveau ou
  modifié, non vide et non temporaire, avec une attente maximale de 60 secondes.

### Sécurité

- Validation stricte des origines HTTPS Enedis avant la saisie et la soumission
  des identifiants.
- Permissions privées sous Unix : fichiers de logs, rotations et exports en
  `600`, dossier de téléchargement en `700`, umask `077`.
- Refus des liens symboliques pour les logs et les fichiers téléchargés.
- Sandbox Chromium activé par défaut hors Docker. Dans Docker,
  `CHROME_NO_SANDBOX=true` reste une exception explicite et journalisée pour
  fonctionner avec les restrictions du conteneur.
- Compose supprime les capacités Linux et utilise `no-new-privileges`,
  sans mode privilégié.

### Documentation

- Refonte du README principal : démarrage, périodes annuelles, boucle,
  configuration Docker/Python, fichiers produits, dépannage et limites.
- Guide Docker détaillant les chemins de build, le montage local, les
  permissions et la configuration rootless.

### Mise à jour et migration

1. Préparer le stockage depuis la racine du dépôt :

   ```bash
   mkdir -p dockers/.data/downloads
   chmod 700 dockers/.data dockers/.data/downloads
   ```

2. Adapter les valeurs dans votre fichier local `dockers/.env` :
   - Docker standard : `CONTAINER_UID` et `CONTAINER_GID` doivent correspondre
     aux résultats de `id -u` et `id -g`.
   - Docker rootless uniquement : utiliser `CONTAINER_UID=0` et
     `CONTAINER_GID=0`. Ces identifiants correspondent à votre utilisateur
     hôte non privilégié, pas au root de votre machine.
3. Si vous utilisiez le volume nommé `consumption`, récupérer les anciens
   exports avant de recréer le conteneur. Le changement de montage ne migre pas
   automatiquement les données ; ne pas supprimer le volume avant récupération.
4. Recréer le conteneur :

   ```bash
   docker compose --project-directory dockers up --build --force-recreate
   ```

### Validation et limites

- 96 tests automatisés réussis avant la préparation de cette version.
- Téléchargements réels vérifiés sur le portail, dont sept jours avec
  336 intervalles de demi-heure, et plusieurs exports consécutifs.
- Écriture et lecture depuis l'hôte vérifiées avec le montage Docker rootless.
- La réception d'un fichier ne garantit pas la complétude de ses mesures.
  Les exports ne sont ni fusionnés ni dédupliqués.
- Le sandbox désactivé dans Docker constitue un risque résiduel. Les captchas,
  les droits du compte et les changements du portail restent des limites.
