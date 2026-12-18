#!/bin/sh
# Install the Brother TD-2120N CUPS driver (based on brother_ql) and create the print queue.
#
# Usage: sudo ./install.sh [printer URI] [queue name]
#   printer URI: e.g. socket://BRNxxxxxxxxxxxx.local:9100
#                default: the first TD printer found with mDNS (find-printer.py)
#   queue name:  default TD-2120N
# Uninstall: sudo ./install.sh --uninstall [queue name]
#
# brother_ql (with TD-2120N support) is installed from BROTHER_QL, a pip
# requirement: by default the td-2120n branch of github.com/tuxite/brother_ql.
# A local checkout works too: sudo BROTHER_QL=/path/to/brother_ql ./install.sh
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
PREFIX=/opt/brother-td2120n
FILTER_DIR=/usr/lib/cups/filter
PPD_DIR=/usr/share/ppd/brother-td2120n
BROTHER_QL=${BROTHER_QL:-git+https://github.com/tuxite/brother_ql.git@td-2120n}
PATH=$PATH:/usr/sbin:/sbin

if [ "$(id -u)" -ne 0 ]; then
    echo "À lancer avec sudo : sudo $0 $*" >&2
    exit 1
fi

if [ "${1:-}" = "--uninstall" ]; then
    QUEUE=${2:-TD-2120N}
    lpadmin -x "$QUEUE" 2>/dev/null || true
    rm -f "$FILTER_DIR/pdftotd2120n"
    rm -rf "$PPD_DIR" "$PREFIX"
    echo "Pilote TD-2120N et file « $QUEUE » supprimés."
    exit 0
fi

missing=""
for cmd in python3 pdftoppm lpadmin; do
    command -v "$cmd" >/dev/null 2>&1 || missing="$missing $cmd"
done
python3 -c 'import venv, ensurepip' 2>/dev/null || missing="$missing python3-venv"
case "$BROTHER_QL" in git+*) command -v git >/dev/null 2>&1 || missing="$missing git" ;; esac
if [ -n "$missing" ]; then
    echo "Manquant :$missing (Debian/Ubuntu : apt install python3-venv poppler-utils cups git)" >&2
    exit 1
fi

if [ -n "${1:-}" ]; then
    URI=$1
else
    echo "Recherche de l'imprimante (mDNS)..."
    URI=$(python3 "$HERE/find-printer.py" | head -n 1 | cut -f 1) || true
    if [ -z "$URI" ]; then
        echo "Aucune imprimante TD trouvée. Est-elle allumée ? Sinon, donnez son URI :" >&2
        echo "  sudo $0 socket://BRNxxxxxxxxxxxx.local:9100" >&2
        exit 1
    fi
    echo "Trouvée : $URI"
fi
QUEUE=${2:-TD-2120N}

echo "1/4 Environnement Python dans $PREFIX (brother_ql : $BROTHER_QL)"
python3 -m venv "$PREFIX/venv"
"$PREFIX/venv/bin/pip" install --quiet --upgrade pip
"$PREFIX/venv/bin/pip" install --quiet --upgrade "$BROTHER_QL"

echo "2/4 Filtre CUPS"
install -o root -g root -m 0755 "$HERE/filter/pdftotd2120n" "$FILTER_DIR/pdftotd2120n"

echo "3/4 Fichier PPD"
install -d -o root -g root -m 0755 "$PPD_DIR"
install -o root -g root -m 0644 "$HERE/ppd/brother-td2120n.ppd" "$PPD_DIR/brother-td2120n.ppd"

echo "4/4 File d'impression « $QUEUE » -> $URI"
lpadmin -p "$QUEUE" -E -v "$URI" -P "$PPD_DIR/brother-td2120n.ppd" \
        -D "Brother TD-2120N (étiquettes 51x26)" -o printer-is-shared=false
cupsenable "$QUEUE"
cupsaccept "$QUEUE"

echo
echo "Terminé. Mire de test : lp -d $QUEUE $HERE/test/mire_51x26.pdf"
