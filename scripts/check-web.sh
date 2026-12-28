#!/bin/sh
# Tipos, lint y pruebas de la interfaz (dentro del contenedor).
set -eu
corepack pnpm install --frozen-lockfile
corepack pnpm typecheck
corepack pnpm lint
corepack pnpm test
