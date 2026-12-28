#!/bin/sh
# Ejecuta una orden en el contenedor de «python» o de «web».
# Con PERIGEO_SIN_CONTENEDOR=1 (CI, que ya está dentro de la imagen) la ejecuta tal cual.
#   scripts/contenedor.sh web corepack pnpm test
set -eu
tipo=$1
shift
cd "$(dirname "$0")/.."
[ "${PERIGEO_SIN_CONTENEDOR:-}" = 1 ] && exec "$@"

if command -v podman >/dev/null 2>&1; then
	motor=podman
elif command -v distrobox-host-exec >/dev/null 2>&1 && distrobox-host-exec podman --version >/dev/null 2>&1; then
	motor="distrobox-host-exec podman"
elif command -v docker >/dev/null 2>&1; then
	motor=docker
else
	echo "error: hace falta podman o docker" >&2
	exit 1
fi
case $motor in
*podman) usuario="--userns=keep-id" ;;
*) usuario="--user $(id -u):$(id -g)" ;;
esac

case $tipo in
python)
	imagen=localhost/perigeo-python
	$motor build -q -t "$imagen" -f Containerfile . >/dev/null
	;;
web) imagen=docker.io/library/node:24.24.0-bookworm ;;
*)
	echo "error: tipo desconocido: $tipo" >&2
	exit 2
	;;
esac

# shellcheck disable=SC2086  # $motor y $usuario son varias palabras a propósito
exec $motor run --rm $usuario --security-opt label=disable -v "$PWD:/src" -w /src \
	-e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 -e COREPACK_HOME=/src/.cache/corepack \
	-e COREPACK_ENABLE_DOWNLOAD_PROMPT=0 -e npm_config_store_dir=/src/.cache/pnpm \
	"$imagen" "$@"
