#!/bin/sh
# --no-cache: que ruff no deje ficheros en el clon.
set -eu
ruff check --no-cache .
python -m unittest discover -s tests/python
