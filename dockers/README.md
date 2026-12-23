# Enedis Conso Downloader avec Docker

Image Python slim avec Chromium et ChromeDriver Debian compatibles, sans bureau,
serveur web ni installation des outils de développement. Le conteneur tourne
avec l'utilisateur non privilégié `downloader` (UID/GID 1000).
Il lance automatiquement le script existant en **mode headless**.

## Lancement avec Compose

Prérequis : Docker avec le plugin Compose et accès Internet au portail Enedis.
Toutes les commandes ci-dessous sont exécutées **depuis `dockers/`**.
Depuis la racine du dépôt, commencer par `cd dockers`.

```bash
cp .env.example .env
chmod 600 .env
# Renseigner ACCOUNT_EMAIL et ACCOUNT_PASSWORD dans .env.
docker compose up --build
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

Compose crée le volume nommé `consumption` (préfixé par le nom du projet).
Il est monté sur `/data`, avec les **XLSX dans `/data/downloads`** et les logs
rotatifs dans `/data/downloader.log`. Il survit aux arrêts et recréations.

Copier les résultats sur l'hôte, même après l'arrêt du conteneur :

```bash
docker compose cp downloader:/data/downloads ./xls
```

Cette commande crée `dockers/xls` dans le dépôt.

`docker compose down` conserve le volume.
**Ne pas ajouter `-v`**, sauf pour supprimer volontairement toutes les données.

Pour utiliser un dossier de l'hôte à la place du volume nommé, remplacer la
ligne `consumption:/data` dans [compose.yaml](./compose.yaml) par `./data:/data`.
Créer préalablement ce dossier, accessible à l'UID/GID 1000 :

```bash
mkdir -p data/downloads
sudo chown -R 1000:1000 data
chmod 700 data data/downloads
```

Le dossier `./data` est relatif à `dockers/`. Les fichiers XLSX seront alors
directement disponibles dans `dockers/data/downloads/`.

## Sans Compose

Construire depuis `dockers/`, avec la racine du dépôt comme contexte :

```bash
docker build -f Dockerfile -t enedis-conso-downloader:local ..
# Exporter ACCOUNT_EMAIL et ACCOUNT_PASSWORD dans le shell au préalable.
docker run --rm --init \
  --env ACCOUNT_EMAIL --env ACCOUNT_PASSWORD \
  --mount type=volume,source=enedis-consumption,target=/data \
  enedis-conso-downloader:local
```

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
- En cas de permissions sur `/data`, vérifier l'UID/GID 1000 du dossier monté.
- Consulter `docker compose logs downloader` pour
  diagnostiquer un échec. Une période n'est réussie qu'après réception d'un
  fichier non vide ; le téléchargement est attendu jusqu'à 60 secondes.

Tests du lanceur (avec les dépendances de test installées) :

```bash
PYTHONPATH=.. ../.venv/bin/python -m pytest -c ../pyproject.toml tests -q
```
