"""Utilidades comunes de las pruebas. Datos siempre de ejemplo (192.0.2.0/24)."""

import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "py_modules"))

UUID = "11111111-2222-3333-4444-555555555555"


def equipo(**cambios):
    base = {
        "uuid": UUID,
        "name": "pc-juegos",
        "mac": "02:00:00:00:00:01",
        "addresses": [{"host": "192.0.2.10", "port": 47989}],
        "apps": [{"id": 7, "name": "Juego de ejemplo", "hidden": False}],
    }
    base.update(cambios)
    return base
