#!/usr/bin/env python3
"""Genera dist/perigeo-<versión>.zip con la estructura que Decky instala.

El zip es reproducible: mismo contenido, mismos bytes.
"""

import json
import os
import sys
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETA = "Perigeo"
FICHEROS = ("plugin.json", "package.json", "main.py", "README.md", "LICENSE", "dist/index.js")


def contenido():
    paquete = os.path.join(RAIZ, "py_modules", "perigeo")
    modulos = [f"py_modules/perigeo/{f}" for f in os.listdir(paquete) if f.endswith(".py")]
    return sorted([*FICHEROS, *modulos])


def main():
    with open(os.path.join(RAIZ, "package.json"), encoding="utf-8") as f:
        version = json.load(f)["version"]
    faltan = [r for r in contenido() if not os.path.isfile(os.path.join(RAIZ, r))]
    if faltan:
        sys.exit(f"error: faltan ficheros: {', '.join(faltan)}")
    os.makedirs(os.path.join(RAIZ, "dist"), exist_ok=True)
    destino = os.path.join(RAIZ, "dist", f"perigeo-{version}.zip")
    with zipfile.ZipFile(destino, "w") as z:
        for relativa in contenido():
            info = zipfile.ZipInfo(f"{CARPETA}/{relativa}", date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(os.path.join(RAIZ, relativa), "rb") as f:
                z.writestr(info, f.read())
    print(os.path.relpath(destino, RAIZ))


if __name__ == "__main__":
    main()
