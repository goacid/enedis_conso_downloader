#!/bin/bash

# Script d'installation du récupérateur Enedis dans un environnement virtuel.

set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "🔧 Installation du récupérateur de données Enedis..."

if ! command -v python3 >/dev/null 2>&1; then
    echo "❌ Python 3 n'est pas installé"
    echo "Installation: sudo apt-get install python3 python3-venv python3-pip"
    exit 1
fi

echo "✅ Python 3 détecté: $(python3 --version)"

if [ ! -d ".venv" ]; then
    echo "🔧 Création de l'environnement virtuel..."
    python3 -m venv .venv
    echo "✅ Environnement virtuel créé"
else
    echo "✅ Environnement virtuel déjà existant"
fi

VENV_PYTHON="$SCRIPT_DIR/.venv/bin/python"
if [ ! -x "$VENV_PYTHON" ]; then
    echo "❌ L'environnement virtuel est invalide: $VENV_PYTHON"
    exit 1
fi

echo "📦 Mise à jour de pip..."
"$VENV_PYTHON" -m pip install --upgrade pip

echo "📦 Installation des dépendances Python..."
"$VENV_PYTHON" -m pip install -r "$SCRIPT_DIR/requirements.txt"

if command -v chromedriver >/dev/null 2>&1; then
    echo "✅ ChromeDriver détecté: $(chromedriver --version)"
elif command -v apt-get >/dev/null 2>&1; then
    echo "🌐 ChromeDriver non trouvé; tentative d'installation..."
    if [ "$(id -u)" -eq 0 ]; then
        apt-get update
        apt-get install -y chromium-chromedriver
    elif command -v sudo >/dev/null 2>&1; then
        sudo -A apt-get update
        sudo -A apt-get install -y chromium-chromedriver
    else
        echo "⚠️  sudo n'est pas disponible; installez chromium-chromedriver manuellement"
    fi

    if command -v chromedriver >/dev/null 2>&1; then
        echo "✅ ChromeDriver installé: $(chromedriver --version)"
    else
        echo "⚠️  ChromeDriver non trouvé dans PATH"
        echo "Installez manuellement une version compatible avec Chrome"
    fi
else
    echo "⚠️  Système non Debian/Ubuntu détecté"
    echo "Installez manuellement ChromeDriver et Chrome:"
    echo "https://chromedriver.chromium.org/"
fi

if [ ! -f "$SCRIPT_DIR/config.py" ]; then
    if [ ! -f "$SCRIPT_DIR/config_example.py" ]; then
        echo "❌ Modèle de configuration introuvable: config_example.py"
        exit 1
    fi

    echo "⚙️  Création du fichier de configuration..."
    cp "$SCRIPT_DIR/config_example.py" "$SCRIPT_DIR/config.py"
    chmod 600 "$SCRIPT_DIR/config.py"
    echo "✅ Fichier config.py créé avec les permissions 600"
    echo "🔑 IMPORTANT: éditez config.py ou utilisez ACCOUNT_EMAIL/ACCOUNT_PASSWORD"
else
    echo "✅ Fichier config.py existe déjà"
    chmod 600 "$SCRIPT_DIR/config.py"
fi

mkdir -p "$SCRIPT_DIR/downloads"
chmod 700 "$SCRIPT_DIR/downloads"
echo "✅ Dossier downloads créé avec les permissions 700"

echo ""
echo "🎉 Installation terminée !"
echo ""
echo "Prochaines étapes:"
echo "1. Activez l'environnement virtuel: source .venv/bin/activate"
echo "2. Éditez config.py ou exportez vos identifiants Enedis"
echo "3. Vérifiez la sécurité: python check_security.py"
echo "4. Affichez l'aide: python conso_downloader.py --help"
echo ""