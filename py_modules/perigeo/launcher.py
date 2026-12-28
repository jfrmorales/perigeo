"""El guion que ejecuta el acceso oculto de Steam.

Steam (gamescope) solo pone delante las ventanas de lo que él mismo lanza, así
que el guion termina con `exec` de Moonlight. El destino llega en las opciones
de lanzamiento, en base64 para que cualquier nombre sobreviva a Steam.
"""

import os

# deckman reconoce el acceso por este nombre para no tratarlo como un juego: si
# cambia aquí, hay que cambiarlo también allí (`lanzadorPerigeo`).
NOMBRE = "perigeo-moonlight"
GUION = """#!/bin/sh
# Generado por Perigeo. No lo edites: se reescribe.
#   PERIGEO_HOST=<base64> PERIGEO_APP=<base64>   transmitir esa aplicación
#   (sin variables)                              abrir Moonlight
if [ -n "${PERIGEO_HOST:-}" ] && [ -n "${PERIGEO_APP:-}" ]; then
\thost=$(printf '%s' "$PERIGEO_HOST" | base64 -d) || exit 1
\tapp=$(printf '%s' "$PERIGEO_APP" | base64 -d) || exit 1
\tset -- stream "$host" "$app"
else
\tset --
fi
# Sin esto, SDL abre el teclado en pantalla de Steam al crear la ventana.
export SDL_ENABLE_SCREEN_KEYBOARD=0
if command -v flatpak >/dev/null 2>&1 && flatpak info com.moonlight_stream.Moonlight >/dev/null 2>&1; then
\texec flatpak run --env=SDL_ENABLE_SCREEN_KEYBOARD=0 com.moonlight_stream.Moonlight "$@"
fi
exec moonlight "$@"
"""


def instalar(carpeta):
    """Escribe el guion si falta o ha cambiado y devuelve su ruta."""
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, NOMBRE)
    try:
        with open(ruta, encoding="utf-8") as fichero:
            actual = fichero.read()
    except OSError:
        actual = None
    if actual != GUION:
        with open(ruta + ".tmp", "w", encoding="utf-8") as fichero:
            fichero.write(GUION)
        os.replace(ruta + ".tmp", ruta)
    os.chmod(ruta, 0o755)
    return ruta
