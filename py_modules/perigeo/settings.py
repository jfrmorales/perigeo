"""Ajustes del plugin: un JSON en la carpeta de ajustes de Decky. Sin secretos."""

import json
import os

from . import wol

METODOS_ENCENDER = ("wol", "orden")
METODOS_APAGAR = ("ssh", "orden")
ORDEN_REMOTA = "sudo -n systemctl poweroff"


def equipo_por_defecto():
    return {
        "power_on": {
            "method": "wol",
            "mac": "",  # vacía: la de Moonlight
            "broadcast": wol.DIFUSION,
            "port": wol.PUERTO,
            "command": [],
        },
        "power_off": {
            "method": "ssh",
            "user": "",
            "address": "",  # vacía: la que responda
            "port": 22,
            "key": "",
            "remote_command": ORDEN_REMOTA,
            "command": [],
        },
        "ask_off_after": True,
    }


def _texto(valor, defecto):
    return valor.strip() if isinstance(valor, str) else defecto


def _puerto(valor, defecto):
    valido = isinstance(valor, int) and not isinstance(valor, bool) and 0 < valor < 65536
    return valor if valido else defecto


def _orden(valor):
    if isinstance(valor, list) and all(isinstance(a, str) and "\0" not in a for a in valor):
        return valor
    return []


def normalizar_equipo(crudo):
    """Completa lo que falte y descarta lo que no tenga el tipo esperado."""
    resultado = equipo_por_defecto()
    if not isinstance(crudo, dict):
        return resultado
    for bloque, metodos in (("power_on", METODOS_ENCENDER), ("power_off", METODOS_APAGAR)):
        origen = crudo.get(bloque)
        if not isinstance(origen, dict):
            continue
        destino = resultado[bloque]
        for clave, defecto in destino.items():
            if clave not in origen:
                continue
            if clave == "method":
                destino[clave] = origen[clave] if origen[clave] in metodos else defecto
            elif clave == "command":
                destino[clave] = _orden(origen[clave])
            elif clave == "port":
                destino[clave] = _puerto(origen[clave], defecto)
            else:
                destino[clave] = _texto(origen[clave], defecto)
    if isinstance(crudo.get("ask_off_after"), bool):
        resultado["ask_off_after"] = crudo["ask_off_after"]
    return resultado


class Ajustes:
    def __init__(self, ruta):
        self.ruta = ruta
        self.datos = {"version": 1, "selected": "", "shortcut": None, "hosts": {}}
        self._cargar()

    def _cargar(self):
        try:
            with open(self.ruta, encoding="utf-8") as fichero:
                crudo = json.load(fichero)
            if not isinstance(crudo, dict):
                raise ValueError("no es un objeto")
        except FileNotFoundError:
            return
        except (OSError, ValueError):
            # Se aparta para no perderlo y se empieza de cero.
            try:
                os.replace(self.ruta, self.ruta + ".roto")
            except OSError:
                pass
            return
        self.datos["selected"] = _texto(crudo.get("selected"), "")
        acceso = crudo.get("shortcut")
        es_numero = isinstance(acceso, int) and not isinstance(acceso, bool)
        self.datos["shortcut"] = acceso if es_numero else None
        equipos = crudo.get("hosts")
        if isinstance(equipos, dict):
            self.datos["hosts"] = {u: normalizar_equipo(e) for u, e in equipos.items()}

    def guardar(self):
        os.makedirs(os.path.dirname(self.ruta), exist_ok=True)
        temporal = self.ruta + ".tmp"
        with open(temporal, "w", encoding="utf-8") as fichero:
            json.dump(self.datos, fichero, indent=2, ensure_ascii=False)
        os.replace(temporal, self.ruta)

    def equipo(self, uuid):
        return normalizar_equipo(self.datos["hosts"].get(uuid))

    def guardar_equipo(self, uuid, config):
        self.datos["hosts"][uuid] = normalizar_equipo(config)
        self.guardar()

    def preferencias(self):
        return {"selected": self.datos["selected"], "shortcut": self.datos["shortcut"]}

    def fijar_preferencia(self, clave, valor):
        if clave == "selected" and isinstance(valor, str):
            self.datos[clave] = valor
        elif clave == "shortcut" and (valor is None or isinstance(valor, int)):
            self.datos[clave] = valor
        else:
            raise ValueError("preferencia desconocida")
        self.guardar()
