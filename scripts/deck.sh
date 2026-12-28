#!/bin/sh
# Copia el zip a ~/Downloads de la Deck. Se instala desde Decky (modo desarrollador):
# así no hace falta sudo ni tocar la carpeta de plugins.
set -eu
cd "$(dirname "$0")/.."
if [ ! -f deck.local.env ]; then
	echo "error: falta deck.local.env (make setup lo crea)" >&2
	exit 1
fi
. ./deck.local.env
: "${DECK_HOST:?pon DECK_HOST en deck.local.env}"
: "${DECK_USER:=deck}"
zip=$(ls -1 dist/perigeo-*.zip)
scp "$zip" "$DECK_USER@$DECK_HOST:Downloads/"
echo "Copiado. En la Deck: Decky → Ajustes → Desarrollador → Instalar plugin desde ZIP."
