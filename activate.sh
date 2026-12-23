#!/bin/bash
# Script d'activation rapide de l'environnement virtuel

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ ! -d "$SCRIPT_DIR/.venv" ]; then
    echo "❌ Environnement virtuel non trouvé"
    echo "Lancez d'abord: ./install.sh"
    exit 1
fi

echo "🔄 Activation de l'environnement virtuel..."
source "$SCRIPT_DIR/.venv/bin/activate"

echo "✅ Environnement virtuel activé"
echo ""
echo "📋 Commandes disponibles:"
echo "  • python check_security.py                # Vérifier la configuration"
echo "  • python conso_downloader.py --help      # Voir l'aide"
echo "  • deactivate                             # Désactiver l'environnement"
echo ""
echo "💡 Exemple d'utilisation:"
echo "  python conso_downloader.py --start-date 01/10/2025 --end-date 07/10/2025"
echo ""
echo "⚠️  IMPORTANT: Ce script doit être lancé avec 'source' pour fonctionner:"
echo "   source ./activate.sh"
echo "   (ou: . ./activate.sh)"