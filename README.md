# Enedis Conso Downloader

Télécharge automatiquement les données de votre compteur depuis votre espace
client Enedis, à l'aide de Selenium et Chromium/Chrome.

Le script sélectionne **Courbe de charge (kW)**, choisit la période et récupère
les **fichiers XLSX fournis par le portail**. Cette courbe représente une
puissance moyenne par demi-heure : ce n'est pas directement un total d'énergie
en kWh. Le script ne transforme pas les données exportées.

**Par défaut : les 7 derniers jours jusqu'à hier, puis arrêt.**
Une période plus longue est découpée en sous-périodes de 7 jours maximum,
avec un téléchargement par sous-période réussie. Une seule session de navigateur
est utilisée pour l'ensemble du passage.

Ce projet n'est pas une API officielle Enedis. Il nécessite un compte ayant
accès au compteur et aux données souhaitées ; les changements du portail,
les captchas et les indisponibilités du service peuvent interrompre le parcours.

Les évolutions et consignes de migration sont dans les
[notes de version](CHANGELOG.md).

## Sommaire

- [Démarrage rapide avec Docker](#démarrage-rapide-avec-docker)
- [Récupérer une période ou une année](#récupérer-une-période-ou-une-année)
- [Exécution récurrente](#exécution-récurrente)
- [Installation et lancement sans Docker](#installation-et-lancement-sans-docker)
- [Configuration : Docker et Python ne fonctionnent pas pareil](#configuration--docker-et-python-ne-fonctionnent-pas-pareil)
- [Fichiers produits et logs](#fichiers-produits-et-logs)
- [Dépannage](#dépannage)
- [Sécurité et limites](#sécurité-et-limites)
- [Développement et tests](#développement-et-tests)

**Toutes les commandes de ce README sont à lancer depuis la racine du dépôt.**
La [documentation Docker détaillée](dockers/README.md) utilise, elle, le dossier
`dockers/` comme répertoire de travail.

## Démarrage rapide avec Docker

Prérequis : **Docker**, le plugin **Docker Compose**, une connexion Internet
et vos identifiants Enedis. Python, Chromium et ChromeDriver sont inclus dans
l'image ; il n'est pas nécessaire de les installer sur l'hôte.

Si vous n'avez pas encore le dépôt :

```bash
git clone https://github.com/goacid/enedis_conso_downloader.git
cd enedis_conso_downloader
```

### 1. Renseigner les identifiants

```bash
cp dockers/.env.example dockers/.env
chmod 600 dockers/.env
mkdir -p dockers/.data/downloads
chmod 700 dockers/.data dockers/.data/downloads
```

Éditez `dockers/.env` avec votre éditeur. Les deux valeurs obligatoires sont :

```dotenv
ACCOUNT_EMAIL=votre.email@example.com
ACCOUNT_PASSWORD='votre_mot_de_passe'
```

Remplacez ces exemples. Les guillemets simples évitent notamment
l'interpolation des `$` dans les mots de passe par Compose.
Laissez les dates et les paramètres de récupération à leur valeur par défaut
pour le premier essai.
Ne publiez jamais ce fichier : il est ignoré par Git et exclu du build Docker.

Pour les permissions du dossier monté, modifiez aussi `CONTAINER_UID` et
`CONTAINER_GID` **dans `dockers/.env`**, pas dans le modèle
[dockers/.env.example](dockers/.env.example).
Pour identifier le mode Docker :

```bash
docker info --format '{{json .SecurityOptions}}'
```

La présence de `rootless` indique le mode rootless. Dans ce cas, remplacez les
deux lignes dans `dockers/.env` par :

```dotenv
CONTAINER_UID=0
CONTAINER_GID=0
```

Avec Docker rootless, l'UID 0 du conteneur correspond à votre utilisateur hôte,
**pas au root de votre machine**. L'UID 1000 du conteneur est mappé vers un autre
utilisateur, qui ne peut pas écrire dans votre dossier `.data` privé.

Avec Docker standard, utilisez plutôt vos UID/GID (`id -u`, `id -g`).
**Ne choisissez pas `0:0` avec Docker standard.**

### 2. Construire et lancer

```bash
docker compose --project-directory dockers up --build
```

Si le conteneur existe déjà, appliquez les changements de `dockers/.env` avec :

```bash
docker compose --project-directory dockers up --build --force-recreate
```

Le conteneur démarre automatiquement en **mode headless**, télécharge les
7 derniers jours jusqu'à hier, affiche son bilan, puis s'arrête.
Un conteneur arrêté après une récupération ponctuelle est donc normal.

Pour qu'une commande automatisée récupère le code de sortie du téléchargement :

```bash
docker compose --project-directory dockers up --build \
  --abort-on-container-exit --exit-code-from downloader
```

Le script retourne `0` si toutes les sous-périodes ont réussi, `1` en cas
d'échec, y compris partiel. Une configuration invalide échoue également.

### 3. Retrouver les XLSX sur l'hôte

Les résultats sont directement dans **`dockers/.data/downloads/`**.
Compose monte `dockers/.data/` sur `/data` dans le conteneur :
aucune copie avec `docker compose cp` n'est nécessaire.
Les logs sont dans `dockers/.data/downloader.log`.
Le dossier `.data/` est ignoré par Git.

### 4. Arrêter et conserver les données

```bash
docker compose --project-directory dockers down
```

Les fichiers dans `dockers/.data/` restent sur l'hôte après l'arrêt ou la
suppression du conteneur. Le dossier doit être créé avant le lancement :
Compose ne le crée pas automatiquement.

Si vous utilisiez l'ancien volume nommé `consumption`, récupérez ses fichiers
avant de recréer le conteneur avec cette configuration. Le changement de montage
ne migre pas automatiquement les anciens téléchargements. Voir
[la documentation du stockage](dockers/README.md#volume-et-récupération-des-xlsx).

## Récupérer une période ou une année

Les dates utilisent le format **`JJ/MM/AAAA`**. Elles doivent être valides,
ordonnées et non futures ; privilégiez une date de fin au plus tard hier,
selon la disponibilité des données Enedis. L'écart entre début et fin est
limité à 365 jours.

### Avec Docker

Ponctuellement, sans modifier le fichier de configuration :

```bash
START_DATE=01/01/2025 END_DATE=31/01/2025 \
  docker compose --project-directory dockers up --build
```

Une année complète :

```bash
START_DATE=01/01/2025 END_DATE=31/12/2025 \
  docker compose --project-directory dockers up --build
```

Vous pouvez aussi renseigner `START_DATE` et `END_DATE` dans `dockers/.env`.
Les variables exportées dans le shell prennent priorité sur ce fichier.
Après modification des paramètres, utilisez `up --force-recreate` si nécessaire.

### Sans Docker

Après l'installation et la configuration décrites plus bas :

```bash
python conso_downloader.py --headless \
  --start-date 01/01/2025 --end-date 31/12/2025
```

Une année de 365 jours correspond à **53 sous-périodes**, donc jusqu'à
53 exports. Les fichiers ne sont ni fusionnés ni dédupliqués par le script.
Une nouvelle exécution peut produire des fichiers supplémentaires.

## Exécution récurrente

Le mode boucle refait une récupération complète, puis attend l'intervalle
indiqué **en minutes** avant le passage suivant. Ce n'est pas un horaire fixe :
la durée du téléchargement s'ajoute au délai.

Docker, en arrière-plan, toutes les 60 minutes :

```bash
LOOP=true INTERVAL=60 \
  docker compose --project-directory dockers up --build -d

docker compose --project-directory dockers logs -f downloader
```

Arrêt :

```bash
docker compose --project-directory dockers stop
```

Sans Docker :

```bash
python conso_downloader.py --headless --loop --interval 60
```

**Laissez les dates vides pour une fenêtre glissante.** Des dates explicites
seront retéléchargées à chaque passage. Le mode boucle n'effectue pas de reprise
incrémentale et continue après un échec ; surveillez les bilans dans les logs.
Choisissez toujours un intervalle strictement positif et évitez des connexions
inutilement fréquentes au portail.

## Installation et lancement sans Docker

Prérequis :

- Python 3.9 ou supérieur avec `venv` ; Python 3.12 est celui utilisé par l'image.
- Google Chrome ou Chromium.
- ChromeDriver compatible avec la version du navigateur, accessible dans le
  `PATH`.
- Un environnement graphique pour le mode visible ; sinon utilisez `--headless`.

### Installation automatique

```bash
./install.sh
source .venv/bin/activate
```

L'installateur crée ou réutilise `.venv`, installe
[requirements.txt](requirements.txt), crée `config.py` depuis
[config_example.py](config_example.py) s'il est absent et prépare `downloads/`.
Il conserve une configuration existante.

Sur Debian/Ubuntu, il tente d'installer `chromium-chromedriver` s'il est absent
du `PATH` et peut demander les droits `sudo`. Il ne garantit pas l'installation
du navigateur sur tous les systèmes : vérifiez votre installation de Chrome
ou Chromium.

### Installation manuelle

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp config_example.py config.py
chmod 600 config.py
```

La copie du modèle est à faire uniquement si vous n'avez pas déjà `config.py`.
Installez aussi le navigateur et son driver via les outils de votre système.

### Identifiants et premier lancement

Éditez `config.py` : renseignez `EMAIL` et `PASSWORD`, initialement vides.
Vous pouvez à la place fournir les variables d'environnement, prioritaires,
sans écrire le mot de passe dans l'historique Bash :

```bash
read -r -p "Email Enedis : " ACCOUNT_EMAIL
read -r -s -p "Mot de passe Enedis : " ACCOUNT_PASSWORD
printf '\n'
export ACCOUNT_EMAIL ACCOUNT_PASSWORD
```

Puis :

```bash
python conso_downloader.py --headless
```

Pour voir le navigateur lors d'un diagnostic, omettez `--headless`.
L'aide est disponible avec `python conso_downloader.py --help` ; les
identifiants doivent être configurés même pour afficher cette aide.
À chaque nouveau terminal, réactivez `.venv` et configurez les identifiants
si vous avez choisi les variables d'environnement.

### Options Python

| Option | Comportement |
| --- | --- |
| `--start-date JJ/MM/AAAA` | Début ; omis = 6 jours avant la date de fin |
| `--end-date JJ/MM/AAAA` | Fin ; omise = hier |
| `--headless` | Navigateur invisible ; sans cette option, mode visible |
| `--loop` | Répète les récupérations |
| `--interval N` | Attente en minutes en mode boucle ; défaut `30` |

## Configuration : Docker et Python ne fonctionnent pas pareil

| Paramètre | Docker Compose | Lancement Python direct |
| --- | --- | --- |
| Identifiants | `ACCOUNT_EMAIL`, `ACCOUNT_PASSWORD` dans `dockers/.env` ou le shell | Variables d'environnement, puis `EMAIL`/`PASSWORD` de `config.py` si manquants |
| Dates | `START_DATE`, `END_DATE`, vides par défaut | Options `--start-date` et `--end-date` |
| Boucle | `LOOP=false` par défaut ; `true`/`1` pour activer | Option `--loop` |
| Intervalle | `INTERVAL=30` par défaut, entier positif | Option `--interval`, défaut `30` |
| Fuseau | `TZ=Europe/Paris` par défaut | Fuseau de l'environnement d'exécution |
| Navigateur | Toujours headless | Visible par défaut |
| Sandbox | `CHROME_NO_SANDBOX=true`, exception Docker explicite | Activé par défaut ; désactivation explicite avec cette variable |
| UID/GID du processus | `CONTAINER_UID`/`CONTAINER_GID`, défaut `1000:1000` ; rootless `0:0` | Utilisateur qui lance Python |

**Python ne charge pas automatiquement un fichier `.env`.**
Le fichier `dockers/.env` est lu par Compose, pas par le script Python.
De même, définir `START_DATE` ou `LOOP` dans votre shell ne configure pas un
lancement Python direct : utilisez ses options de ligne de commande.

Plusieurs constantes du modèle `config_example.py` sont historiques et ne
pilotent pas le script actuel : ne comptez pas sur `HEADLESS_MODE`,
`DOWNLOAD_DIR`, `LOG_FILE` ou `SELECTORS` pour modifier son comportement.
Les fichiers sont écrits relativement au répertoire de travail ; gardez
la racine du dépôt pour l'exécution locale.

## Fichiers produits et logs

| Mode | XLSX | Logs |
| --- | --- | --- |
| Local | `downloads/` à la racine du dépôt | `downloader.log` à la racine |
| Docker | `dockers/.data/downloads/` sur l'hôte | `dockers/.data/downloader.log` sur l'hôte |

Les noms et le contenu des XLSX viennent du portail. Le script ne propose pas
de choix de compteur en ligne de commande : il utilise le compteur sélectionné
par le parcours du portail. Vérifiez que les données correspondent au compteur
et à la période souhaités.

Le script attend jusqu'à **60 secondes après le clic** pour détecter un fichier
nouveau ou remplacé, non vide et non temporaire. Cela confirme le transfert,
**pas la complétude des mesures** : un XLSX peut contenir des valeurs absentes.
Il ne valide pas le contenu métier de chaque classeur.

Les logs indiquent la connexion, la sélection du calendrier, les téléchargements
et le bilan des sous-périodes. Ils tournent à environ **10 Mo**, avec trois
archives : `downloader.log.1`, `.2` et `.3`.

```bash
# Local
tail -f downloader.log

# Docker
docker compose --project-directory dockers logs -f downloader
```

## Dépannage

| Symptôme | Vérification ou action |
| --- | --- |
| `ACCOUNT_EMAIL`/`ACCOUNT_PASSWORD` manquant avec Compose | Renseigner `dockers/.env` ; vérifier qu'une variable vide exportée dans le shell ne prend pas priorité |
| `Identifiants non configurés` avec Python | Renseigner `config.py` ou exporter les deux variables ; un `.env` seul ne suffit pas |
| Conteneur arrêté après le téléchargement | Normal en mode ponctuel ; consulter le bilan et le code de sortie |
| Mauvaise période récupérée | Vérifier les dates dans les arguments Python ou dans la configuration Compose, et les variables exportées |
| Captcha, mot de passe ou connexion en échec | Tester l'accès manuellement sur Enedis ; en local, essayer le mode visible ; ne pas multiplier les tentatives |
| ChromeDriver incompatible / Chrome ne démarre pas | Vérifier `chromedriver --version` et la version du navigateur ; Docker fournit une paire Debian compatible |
| `URL refusée` | Garder l'URL Enedis par défaut ; les autres origines, HTTP, identifiants dans l'URL et ports non standard sont refusés |
| Contrôles de l'iframe, courbe de charge ou calendrier introuvables | Vérifier le portail et les droits d'accès aux données ; l'interface a peut-être changé |
| Aucun XLSX / délai dépassé | Vérifier les logs, la disponibilité des mesures et l'accès en écriture au dossier ; un clic seul n'est pas un succès |
| Demande Chrome « télécharger plusieurs fichiers » | Relancer avec la version actuelle du script, qui autorise le domaine de mesures Enedis dans le profil Selenium |
| `Permission denied` avec le dossier Docker | Vérifier `CONTAINER_UID`/`CONTAINER_GID` et le mode rootless ; voir la documentation du montage local |
| `Impossible de protéger les logs` | Vérifier le propriétaire et les droits du dossier ; les liens symboliques de logs sont refusés |

Si le navigateur Chromium installé via Snap ne télécharge rien dans un dossier
temporaire de l'hôte, essayez le dossier `downloads/` du dépôt : le `/tmp` de
Snap peut être isolé de celui de l'hôte.

Avant d'ouvrir une [issue](https://github.com/goacid/enedis_conso_downloader/issues),
indiquez le mode d'exécution, la commande sans identifiants, la période, la
version du navigateur/driver et un extrait pertinent des logs.
Masquez email, adresse, numéro de compteur et autres données personnelles.

## Sécurité et limites

- Les identifiants ne sont saisis que sur les origines HTTPS autorisées :
  `mon-compte-particulier.enedis.fr` et `mon-compte.enedis.fr`, port `443`.
- L'email est masqué dans les logs. N'y ajoutez pas de mot de passe, cookie
  ou jeton pour un diagnostic.
- Sous Unix, les logs et exports sont protégés en `600`, le dossier de
  téléchargement en `700`, avec un umask `077`. Protégez également
  `config.py` et `dockers/.env` en `600`.
- `config.py`, les `.env`, les logs, `downloads/` et `dockers/.data/` sont ignorés par Git.
  Le contexte Docker filtré n'inclut pas les identifiants ni les téléchargements.
- Compose utilise un UID/GID configurable, sans port exposé, sans capacités
  Linux et avec `no-new-privileges`. Avec Docker rootless, l'UID 0 du conteneur
  correspond à l'utilisateur hôte non privilégié. Les administrateurs du daemon
  peuvent néanmoins inspecter les variables contenant les identifiants.
- Le sandbox Chromium reste activé hors Docker. L'image le désactive
  explicitement pour fonctionner avec les restrictions Docker sur les espaces
  de noms : c'est un **risque résiduel**, pas une garantie de sécurité.
  Ne rendez pas le conteneur privilégié pour contourner un problème.
- Respectez les conditions d'utilisation Enedis et n'automatisez que l'accès
  aux données auxquelles votre compte a droit.

Le contrôle local des permissions est disponible :

```bash
python check_security.py
```

Cet outil ne valide pas le mot de passe auprès d'Enedis et ne constitue pas un
audit complet. Il signale l'absence de variables d'environnement même si vous
utilisez une configuration locale ; interprétez alors les vérifications
individuelles plutôt que le seul bilan global.

## Développement et tests

### Repères dans le dépôt

| Fichier ou dossier | Rôle |
| --- | --- |
| [conso_downloader.py](conso_downloader.py) | Authentification, Selenium, calendrier et téléchargements |
| [config_example.py](config_example.py) | Modèle de configuration locale sans identifiants |
| [install.sh](install.sh) | Installation et préparation du virtualenv |
| [check_security.py](check_security.py) | Contrôle des permissions et de la configuration locale |
| [dockers/](dockers/) | Image, Compose, lanceur par environnement et tests du lanceur |
| [testing/](testing/) | Tests Python et outils de développement |

Dans le virtualenv actif :

```bash
python -m pip install -r testing/requirements-dev.txt

ACCOUNT_EMAIL=test@example.com ACCOUNT_PASSWORD=test-only \
  BASE_URL=https://mon-compte-particulier.enedis.fr/ PYTHONPATH=. \
  python -m pytest -c pyproject.toml testing/tests dockers/tests -q
```

Cette commande inclut les tests du lanceur Docker, mais ne construit pas l'image
et ne lance pas une récupération réelle. Les interactions Selenium des tests
sont simulées.

Pour les autres commandes de test, voir [testing/README.md](testing/README.md).
La [CI existante](.github/workflows/tests.yml) définit une matrice Python
3.9 à 3.12 sur Ubuntu et macOS ; ne confondez pas ces tests avec une validation
du portail en production.

## Licence

Projet sous **GNU AGPL v3**. Voir [LICENSE](LICENSE).
