"""Ajustes del plugin: un JSON en la carpeta de ajustes de Decky. Sin secretos."""

import json
import os
import re

from . import vpn, wol

METODOS_ENCENDER = ("wol", "orden", "relay")
METODOS_APAGAR = ("ssh", "orden")
ORDEN_REMOTA = "sudo -n systemctl poweroff"
ORDEN_RELE = "wakeonlan {mac}"
NOMBRE_MAXIMO = 40


def equipo_por_defecto():
    return {
        "name": "",  # vacío: el de Moonlight
        "power_on": {
            "method": "wol",
            "mac": "",  # vacía: la de Moonlight
            "broadcast": wol.DIFUSION,
            "port": wol.PUERTO,
            "command": [],
            # El equipo que envía el paquete (método «relay»).
            "user": "",
            "address": "",
            "ssh_port": 22,
            "key": "",
            "remote_command": ORDEN_RELE,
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
        "after_session": {"command": []},
        "vpn": {"kind": vpn.NINGUNA, "connection": "", "home": ""},
    }


# Globales, no por equipo. `selected` y `shortcut` ya venían en la 0.1.0.
PREFERENCIAS = ("selected", "shortcut", "session", "check_updates", "update_checked_at",
                "update_found")


def _es_entero(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)


def _es_version(valor):
    """La versión encontrada que la interfaz guarda para seguir avisando."""
    if not isinstance(valor, dict) or set(valor) != {"version", "url", "artifact", "hash"}:
        return False
    if not isinstance(valor["version"], str) or not isinstance(valor["url"], str):
        return False
    if not re.fullmatch(r"\d+\.\d+\.\d+", valor["version"]):
        return False
    return all(valor[c] is None or isinstance(valor[c], str) for c in ("artifact", "hash"))


def _es_sesion(valor):
    """La sesión abierta: {host: uuid, options: opciones de lanzamiento}."""
    return (isinstance(valor, dict) and set(valor) == {"host", "options"}
            and all(isinstance(v, str) for v in valor.values()))


def _valida(clave, valor):
    if clave == "selected":
        return isinstance(valor, str)
    if clave == "shortcut":
        return valor is None or _es_entero(valor)
    if clave == "session":
        return valor is None or _es_sesion(valor)
    if clave == "check_updates":
        return isinstance(valor, bool)
    if clave == "update_checked_at":
        return (_es_entero(valor) or isinstance(valor, float)) and 0 <= valor < float("inf")
    if clave == "update_found":
        return valor is None or _es_version(valor)
    return False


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
    resultado["name"] = " ".join(_texto(crudo.get("name"), "").split())[:NOMBRE_MAXIMO]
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
            elif clave in ("port", "ssh_port"):
                destino[clave] = _puerto(origen[clave], defecto)
            else:
                destino[clave] = _texto(origen[clave], defecto)
    if isinstance(crudo.get("ask_off_after"), bool):
        resultado["ask_off_after"] = crudo["ask_off_after"]
    final = crudo.get("after_session")
    if isinstance(final, dict):
        resultado["after_session"]["command"] = _orden(final.get("command"))
    red = crudo.get("vpn")
    if isinstance(red, dict):
        destino = resultado["vpn"]
        if red.get("kind") in vpn.TIPOS:
            destino["kind"] = red["kind"]
        if vpn.es_uuid(red.get("connection")):
            destino["connection"] = red["connection"]
        casa = _texto(red.get("home"), "")
        if vpn.direccion_de_casa(casa):
            destino["home"] = casa
    return resultado


class Ajustes:
    def __init__(self, ruta):
        self.ruta = ruta
        self.datos = {
            "version": 1,
            "selected": "",
            "shortcut": None,
            "session": None,
            "check_updates": True,
            "update_checked_at": 0,
            "update_found": None,
            "hosts": {},
        }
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
        for clave in PREFERENCIAS:
            if clave in crudo and _valida(clave, crudo[clave]):
                self.datos[clave] = crudo[clave]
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
        return {clave: self.datos[clave] for clave in PREFERENCIAS}

    def fijar_preferencia(self, clave, valor):
        if not _valida(clave, valor):
            raise ValueError("preferencia desconocida")
        self.datos[clave] = valor
        self.guardar()
