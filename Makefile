# Entrada única. La lógica está en scripts/; aquí solo se le pone nombre.
# Requisitos: podman o docker. Ni Node ni Python se instalan en el sistema.

C := scripts/contenedor.sh

.DEFAULT_GOAL := help
.PHONY: help setup check check-python check-web build deck clean

help:
	@echo 'make setup   prepara el clon (deck.local.env y dependencias)'
	@echo 'make check   tipos, lint y pruebas'
	@echo 'make build   genera dist/perigeo-<versión>.zip'
	@echo 'make deck    build + copia el zip a tu Steam Deck'
	@echo 'make clean   borra lo generado'

setup:
	@[ -f deck.local.env ] || cp deck.local.env.ejemplo deck.local.env
	$(C) web corepack pnpm install --frozen-lockfile

check: check-python check-web

check-python:
	$(C) python sh scripts/check-python.sh

check-web:
	$(C) web sh scripts/check-web.sh

build:
	$(C) web sh scripts/build-web.sh
	$(C) python python scripts/empaquetar.py

deck: build
	@sh scripts/deck.sh

clean:
	rm -rf dist node_modules .cache
