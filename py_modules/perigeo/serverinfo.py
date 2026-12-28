"""Consulta `GET /serverinfo` de GameStream por HTTP.

La respuesta es un XML plano; se lee con expresiones regulares porque el Python
de Decky no trae el paquete `xml`.
"""

import asyncio
import http.client
import re

ESPERA = 2.0


def interpretar(cuerpo):
    """{uuid, state, currentgame} o None si no es una respuesta válida."""
    estado = re.search(r'<root[^>]*\bstatus_code="(\d+)"', cuerpo)
    if estado is None or estado.group(1) != "200":
        return None

    def campo(nombre):
        hallado = re.search(rf"<{nombre}>([^<]*)</{nombre}>", cuerpo)
        return hallado.group(1).strip() if hallado else ""

    try:
        juego = int(campo("currentgame") or 0)
    except ValueError:
        juego = 0
    return {"uuid": campo("uniqueid"), "state": campo("state"), "currentgame": juego}


def pedir(host, puerto, espera=ESPERA):
    conexion = http.client.HTTPConnection(host, puerto, timeout=espera)
    try:
        conexion.request("GET", "/serverinfo")
        respuesta = conexion.getresponse()
        if respuesta.status != 200:
            return None
        return interpretar(respuesta.read(65536).decode("utf-8", "replace"))
    except (OSError, http.client.HTTPException, ValueError):
        return None
    finally:
        conexion.close()


async def consultar(equipo, espera=ESPERA):
    """Prueba a la vez todas las direcciones; gana la primera (en orden) que responda
    con el uuid del equipo. Devuelve la información con `host` y `port`, o None."""
    direcciones = equipo["addresses"]
    if not direcciones:
        return None
    respuestas = await asyncio.gather(
        *(asyncio.to_thread(pedir, d["host"], d["port"], espera) for d in direcciones)
    )
    for direccion, info in zip(direcciones, respuestas, strict=True):
        if info is None:
            continue
        # Una IP reutilizada por otra máquina no debe pasar por este equipo.
        if info["uuid"] and info["uuid"].lower() != equipo["uuid"].lower():
            continue
        return {**info, **direccion}
    return None
