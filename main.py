"""Perigeo: métodos que la interfaz llama a través de Decky."""

import os

import decky
from perigeo import launcher, moonlight, power
from perigeo.settings import Ajustes


class Plugin:
    _ajustes = None
    _controlador = None

    # La interfaz puede llamar antes de que termine _main: se crean al primer uso.
    def ajustes(self):
        if self._ajustes is None:
            ruta = os.path.join(decky.DECKY_PLUGIN_SETTINGS_DIR, "settings.json")
            self._ajustes = Ajustes(ruta)
        return self._ajustes

    def controlador(self):
        if self._controlador is None:
            self._controlador = power.Controlador(decky.DECKY_USER_HOME)
        return self._controlador

    def _equipo(self, uuid):
        for equipo in moonlight.leer_equipos(decky.DECKY_USER_HOME):
            if equipo["uuid"] == uuid:
                return equipo
        raise ValueError("equipo desconocido")

    async def get_hosts(self):
        """Con el nombre elegido en los ajustes; el de Moonlight va aparte."""
        equipos = moonlight.leer_equipos(decky.DECKY_USER_HOME)
        for equipo in equipos:
            equipo["moonlight_name"] = equipo["name"]
            equipo["name"] = self.ajustes().equipo(equipo["uuid"])["name"] or equipo["name"]
        return equipos

    async def get_prefs(self):
        return self.ajustes().preferencias()

    async def set_pref(self, key, value):
        self.ajustes().fijar_preferencia(key, value)

    async def get_config(self, uuid):
        return self.ajustes().equipo(uuid)

    async def set_config(self, uuid, config):
        self._equipo(uuid)
        self.ajustes().guardar_equipo(uuid, config)

    async def get_status(self, uuid):
        return await self.controlador().estado(self._equipo(uuid))

    async def power_on(self, uuid):
        return self._iniciar(power.ENCENDER, uuid)

    async def power_off(self, uuid):
        return self._iniciar(power.APAGAR, uuid)

    def _iniciar(self, clase, uuid):
        equipo = self._equipo(uuid)
        decky.logger.info("Operación %s", clase)
        try:
            return self.controlador().iniciar(clase, equipo, self.ajustes().equipo(uuid))
        except power.Fallo as fallo:
            return {"kind": clase, "done": True, "ok": False, "code": fallo.code, "detail": ""}

    async def cancel(self, uuid):
        self.controlador().cancelar(uuid)

    async def run_after_session(self, uuid):
        orden = self.ajustes().equipo(uuid)["after_session"]["command"]
        if orden:
            decky.logger.info("Orden al terminar")
        return await self.controlador().al_terminar(orden)

    async def is_busy(self):
        return self.controlador().ocupado()

    async def get_launcher(self):
        return launcher.instalar(decky.DECKY_PLUGIN_RUNTIME_DIR)

    async def _main(self):
        decky.logger.info("Perigeo cargado")

    async def _unload(self):
        if self._controlador is not None:
            await self._controlador.cerrar()
        decky.logger.info("Perigeo descargado")
