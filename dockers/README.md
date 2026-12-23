# Enedis Conso Downloader avec Docker

Image Python slim avec Chromium et ChromeDriver Debian compatibles, sans bureau,
serveur web ni installation des outils de développement. Le conteneur tourne
avec l'UID/GID 1000 par défaut, configurable pour le dossier monté.
Il lance automatiquement le script existant en **mode headless**.

## Lancement avec Compose

Prérequis : Docker avec le plugin Compose et accès Internet au portail Enedis.
Toutes les commandes ci-dessous sont exécutées **depuis `dockers/`**.
Depuis la racine du dépôt, commencer par `cd dockers`.

```bash
cp .env.example .env
chmod 600 .env
# Renseigner ACCOUNT_EMAIL et ACCOUNT_PASSWORD dans .env.
mkdir -p .data/downloads
chmod 700 .data .data/downloads
# Ajuster CONTAINER_UID/CONTAINER_GID dans .env comme indiqué ci-dessous.
docker compose up --build
```

**Permissions du dossier monté : modifier `.env`, pas `.env.example`.**
Le fichier [.env.example](./.env.example) est le modèle partagé ; `.env` est
votre configuration locale, créée par la commande `cp` ci-dessus.

- Docker standard : renseigner `CONTAINER_UID` et `CONTAINER_GID` avec les
  résultats de `id -u` et `id -g`, afin d'utiliser votre utilisateur hôte.
- Docker **rootless** : remplacer les deux lignes dans `.env` par :

  ```dotenv
  CONTAINER_UID=0
  CONTAINER_GID=0
  ```

  L'UID 0 du conteneur correspond alors à votre utilisateur hôte non privilégié,
  et non au root de l'hôte. L'UID 1000 du conteneur est mappé vers un autre
  utilisateur, qui ne peut pas écrire dans votre dossier `.data` privé.
  Ne pas appliquer ce réglage à Docker standard.

Pour reconnaître le mode rootless : `docker info --format '{{json .SecurityOptions}}'`
doit contenir `rootless`. Ce réglage conserve les fichiers accessibles depuis
l'hôte avec des permissions privées, sans `chmod 777` ni ajout de privilèges.

Si le conteneur existe déjà, appliquer les changements de `.env` avec :

```bash
docker compose up --build --force-recreate
```

Compose résout `context: ..` depuis le dossier de [compose.yaml](./compose.yaml),
puis `dockerfile: dockers/Dockerfile` depuis ce contexte, c'est-à-dire la racine
du dépôt. Ce chemin est donc correct même lorsque la commande est lancée depuis
`dockers/` : il ne désigne pas `dockers/dockers/Dockerfile`.

Pour lancer depuis la racine sans changer de dossier, utiliser
`docker compose --project-directory dockers` au lieu de `docker compose`.

Par défaut, le conteneur récupère les **7 derniers jours jusqu'à hier**, puis
s'arrête. Une erreur de configuration ou un échec de récupération produit un
code de sortie non nul. Aucun redémarrage automatique n'est configuré : cela
évite de répéter les connexions en cas d'identifiants invalides.

Le fichier `.env` n'est pas copié dans l'image. Il est ignoré par Git.
Pour un mot de passe contenant `$` ou `#`, utiliser des guillemets simples dans
ce fichier, par exemple `ACCOUNT_PASSWORD='valeur à remplacer'`.
Les variables exportées dans le shell prennent priorité sur ce fichier.

## Variables d'environnement

| Variable | Défaut | Description |
| --- | --- | --- |
| `ACCOUNT_EMAIL` | Obligatoire | Identifiant Enedis |
| `ACCOUNT_PASSWORD` | Obligatoire | Mot de passe Enedis |
| `START_DATE` | Vide | Début au format `JJ/MM/AAAA` ; vide = 6 jours avant la fin |
| `END_DATE` | Vide | Fin au format `JJ/MM/AAAA` ; vide = hier |
| `LOOP` | `false` | `true` / `1` pour répéter, `false` / `0` pour un seul passage |
| `INTERVAL` | `30` | Entier strictement positif, en minutes, utilisé en boucle |
| `TZ` | `Europe/Paris` | Fuseau utilisé pour les dates par défaut et les logs |
| `CHROME_NO_SANDBOX` | `true` dans Docker | Désactivation explicite du sandbox ; `false` / `0` si l'hôte Docker permet son fonctionnement |
| `CONTAINER_UID` | `1000` | UID du processus ; votre UID avec Docker standard, `0` avec Docker rootless |
| `CONTAINER_GID` | `1000` | GID du processus ; votre GID avec Docker standard, `0` avec Docker rootless |

Les dates doivent être valides, ordonnées, non futures et espacées d'au plus
365 jours. Le script découpe la période en exports de 7 jours maximum.
En boucle, laisser les dates vides pour une fenêtre glissante ; des dates
explicites seront retéléchargées à chaque passage.

Exemple pour une année :

```bash
START_DATE=01/01/2025 END_DATE=31/12/2025 \
  docker compose up --build
```

Exécution récurrente toutes les 60 minutes :

```bash
LOOP=true INTERVAL=60 docker compose up --build -d
docker compose logs -f downloader
docker compose stop
```

Relancer avec `up --force-recreate` après modification des variables.
Les téléchargements multiples du domaine de mesures Enedis sont autorisés
automatiquement dans le profil Chrome temporaire.

## Volume et récupération des XLSX

Compose monte **`dockers/.data/` directement sur `/data`**, sans volume nommé :

| Dans le conteneur | Sur l'hôte, depuis la racine du dépôt |
| --- | --- |
| `/data/downloads/` | `dockers/.data/downloads/` — XLSX |
| `/data/downloader.log` | `dockers/.data/downloader.log` — logs et rotations |

Aucune commande `docker compose cp` n'est nécessaire. Les fichiers restent sur
l'hôte après `stop`, `down` ou la recréation du conteneur, et sont ignorés par Git.
Le chemin `./.data` est relatif au dossier de [compose.yaml](./compose.yaml),
quel que soit le dossier depuis lequel vous lancez Compose.

Créez `.data/downloads` avant le lancement : Compose refuse un dossier absent
plutôt que de le créer automatiquement avec un propriétaire inadapté.

Si vous utilisiez l'ancien volume nommé `consumption`, les fichiers déjà stockés
n'y sont pas déplacés automatiquement. Copiez-les depuis l'ancien conteneur
avant sa recréation ; ne supprimez pas l'ancien volume avant d'avoir récupéré
vos données.

## Sans Compose

Construire depuis `dockers/`, avec la racine du dépôt comme contexte :

```bash
docker build -f Dockerfile -t enedis-conso-downloader:local ..
# Exporter ACCOUNT_EMAIL et ACCOUNT_PASSWORD dans le shell au préalable.
docker run --rm --init \
  --cap-drop ALL --security-opt no-new-privileges \
  --env ACCOUNT_EMAIL --env ACCOUNT_PASSWORD \
  --user "$(id -u):$(id -g)" \
  --mount type=bind,source="$(pwd)/.data",target=/data \
  enedis-conso-downloader:local
```

Avec Docker rootless, remplacer `--user "$(id -u):$(id -g)"` par `--user 0:0`.
Préparer `.data/downloads` comme pour Compose.

Ajouter `--env START_DATE`, `--env END_DATE`, `--env LOOP` ou `--env INTERVAL`
pour transmettre ces variables si elles sont exportées dans le shell.
Le fichier `.env` utilisé par Compose n'est pas chargé automatiquement par
`docker run`.

Le contexte de build est filtré par
[Dockerfile.dockerignore](./Dockerfile.dockerignore) : seuls le script,
les dépendances et l'entrée Docker sont envoyés au build, jamais la
configuration locale, les logs ou les XLSX.

## Sécurité et dépannage

- Ne jamais committer les identifiants ni publier le fichier `.env`.
- Docker transmet les identifiants comme variables d'environnement : les
  administrateurs du daemon peuvent les inspecter. Protéger l'accès à Docker.
- Aucun port n'est exposé. Aucun navigateur graphique n'est nécessaire.
- Safe Browsing reste activé. Hors Docker, le sandbox Chromium est activé par
  défaut. L'image définit explicitement `CHROME_NO_SANDBOX=true` pour rester
  compatible avec les restrictions Docker sur les espaces de noms Linux.
  Cette exception est journalisée et constitue un risque résiduel ; n'ajoutez
  pas `privileged: true`, de capacités ou un profil seccomp non confiné pour
  contourner les restrictions. Utiliser `CHROME_NO_SANDBOX=false` uniquement si
  le sandbox fonctionne sur votre hôte Docker.
- Les identifiants ne sont saisis que sur les deux origines HTTPS autorisées :
  `mon-compte-particulier.enedis.fr` et `mon-compte.enedis.fr` (port 443).
- Les nouveaux logs, leurs rotations et les exports sont privés (`600`) ;
  le dossier de téléchargement est privé (`700`).
- Une connexion Internet et un compte disposant des données et autorisations
  Enedis restent nécessaires. Un captcha ou une panne du portail peut échouer.
- En cas de permissions sur `/data`, vérifier `CONTAINER_UID`/`CONTAINER_GID`
  et le mode rootless ou standard du daemon comme indiqué au démarrage.
- Consulter `docker compose logs downloader` pour
  diagnostiquer un échec. Une période n'est réussie qu'après réception d'un
  fichier non vide ; le téléchargement est attendu jusqu'à 60 secondes.

Tests du lanceur (avec les dépendances de test installées) :

```bash
PYTHONPATH=.. ../.venv/bin/python -m pytest -c ../pyproject.toml tests -q
```
