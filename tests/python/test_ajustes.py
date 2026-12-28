import json
import os
import tempfile
import unittest

import base
from perigeo import settings


class Ajustes(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.ruta = os.path.join(carpeta.name, "sub", "settings.json")

    def test_valores_por_defecto(self):
        ajustes = settings.Ajustes(self.ruta)
        config = ajustes.equipo(base.UUID)
        self.assertEqual(config["power_on"]["method"], "wol")
        self.assertEqual(config["power_off"]["method"], "ssh")
        self.assertTrue(config["ask_off_after"])
        self.assertEqual(config["after_session"], {"command": []})
        self.assertEqual(ajustes.preferencias(), {
            "selected": "", "shortcut": None, "session": None, "check_updates": True,
            "update_checked_at": 0, "update_found": None})
        self.assertFalse(os.path.exists(self.ruta))

    def test_ida_y_vuelta(self):
        ajustes = settings.Ajustes(self.ruta)
        ajustes.guardar_equipo(base.UUID, {
            "power_on": {"method": "orden", "command": ["~/encender"]},
            "ask_off_after": False})
        ajustes.fijar_preferencia("shortcut", 123)
        otro = settings.Ajustes(self.ruta)
        self.assertEqual(otro.equipo(base.UUID)["power_on"]["command"], ["~/encender"])
        self.assertFalse(otro.equipo(base.UUID)["ask_off_after"])
        self.assertEqual(otro.preferencias()["shortcut"], 123)

    def test_tipos_malos_se_descartan(self):
        config = settings.normalizar_equipo({
            "power_on": {"method": "otro", "port": "9", "command": "rm -rf /", "mac": 3},
            "power_off": [], "ask_off_after": "no", "sobra": 1})
        self.assertEqual(config, settings.equipo_por_defecto())

    def test_nombre(self):
        casos = (("Salón", "Salón"), (7, ""), (None, ""), ("a\nb", "a b"), ("x" * 99, "x" * 40))
        for crudo, esperado in casos:
            self.assertEqual(settings.normalizar_equipo({"name": crudo})["name"], esperado)

    def test_fichero_corrupto(self):
        os.makedirs(os.path.dirname(self.ruta))
        for contenido in ("{", "[]", ""):
            with open(self.ruta, "w") as f:
                f.write(contenido)
            self.assertEqual(settings.Ajustes(self.ruta).preferencias()["selected"], "")
            with open(self.ruta + ".roto") as f:
                self.assertEqual(f.read(), contenido)

    def test_secciones_de_tipo_raro(self):
        os.makedirs(os.path.dirname(self.ruta))
        with open(self.ruta, "w") as f:
            json.dump({"hosts": [1], "selected": 3, "shortcut": "x"}, f)
        preferencias = settings.Ajustes(self.ruta).preferencias()
        self.assertEqual((preferencias["selected"], preferencias["shortcut"]), ("", None))

    def test_preferencias_de_actualizacion(self):
        ajustes = settings.Ajustes(self.ruta)
        hallada = {"version": "0.3.0", "url": "u", "artifact": None, "hash": None}
        ajustes.fijar_preferencia("check_updates", False)
        ajustes.fijar_preferencia("update_checked_at", 1000)
        ajustes.fijar_preferencia("update_found", hallada)
        guardado = settings.Ajustes(self.ruta).preferencias()
        self.assertEqual((guardado["check_updates"], guardado["update_checked_at"]), (False, 1000))
        self.assertEqual(guardado["update_found"], hallada)
        for clave, valor in (("check_updates", 1), ("update_checked_at", -1),
                             ("update_checked_at", True), ("update_checked_at", float("nan")),
                             ("update_found", {"version": "0.3.0"}),
                             ("update_found", {**hallada, "version": "x"}),
                             ("update_found", {**hallada, "hash": 1})):
            with self.assertRaises(ValueError, msg=(clave, valor)):
                ajustes.fijar_preferencia(clave, valor)

    def test_sesion_abierta(self):
        sesion = {"host": base.UUID, "options": "PERIGEO_HOST=aA== %command%"}
        settings.Ajustes(self.ruta).fijar_preferencia("session", sesion)
        ajustes = settings.Ajustes(self.ruta)
        self.assertEqual(ajustes.preferencias()["session"], sesion)
        for malo in ("x", {}, {"host": base.UUID}, {**sesion, "options": 1}, {**sesion, "z": ""}):
            with self.assertRaises(ValueError, msg=malo):
                ajustes.fijar_preferencia("session", malo)
        ajustes.fijar_preferencia("session", None)
        self.assertIsNone(settings.Ajustes(self.ruta).preferencias()["session"])

    def test_fichero_de_la_0_1_0(self):
        equipo = {
            "power_on": {"method": "orden", "mac": "", "broadcast": "192.0.2.255", "port": 9,
                         "command": ["~/bin/encender"]},
            "power_off": {"method": "ssh", "user": "jugador", "address": "192.0.2.10", "port": 22,
                          "key": "~/.ssh/clave", "remote_command": "apagar", "command": []},
            "ask_off_after": False,
        }
        os.makedirs(os.path.dirname(self.ruta))
        with open(self.ruta, "w") as f:
            json.dump({"version": 1, "selected": base.UUID, "shortcut": 123,
                       "hosts": {base.UUID: equipo}}, f)
        ajustes = settings.Ajustes(self.ruta)
        defecto = settings.equipo_por_defecto()
        nuevos = {c: defecto[c] for c in ("name", "after_session", "vpn")}
        encendido = {**defecto["power_on"], **equipo["power_on"]}
        self.assertEqual(ajustes.equipo(base.UUID), {**equipo, **nuevos, "power_on": encendido})
        self.assertEqual((ajustes.preferencias()["selected"], ajustes.preferencias()["shortcut"]),
                         (base.UUID, 123))
        self.assertTrue(ajustes.preferencias()["check_updates"])

    def test_fichero_de_la_0_2_0(self):
        equipo = settings.equipo_por_defecto()
        del equipo["vpn"]
        equipo["power_on"] = {"method": "wol", "mac": "", "broadcast": "192.0.2.255", "port": 9,
                              "command": []}
        os.makedirs(os.path.dirname(self.ruta))
        with open(self.ruta, "w") as f:
            json.dump({"version": 1, "hosts": {base.UUID: equipo}}, f)
        leido = settings.Ajustes(self.ruta).equipo(base.UUID)
        self.assertEqual(leido["vpn"], {"kind": "", "connection": "", "home": ""})
        self.assertEqual({c: leido["power_on"][c] for c in equipo["power_on"]}, equipo["power_on"])
        self.assertEqual(leido["power_off"], equipo["power_off"])

    def test_vpn_y_rele(self):
        config = settings.normalizar_equipo({
            "vpn": {"kind": "otra", "connection": "casa", "home": "sin-puerto"},
            "power_on": {"method": "relay", "ssh_port": 99999}})
        self.assertEqual(config["vpn"], settings.equipo_por_defecto()["vpn"])
        self.assertEqual((config["power_on"]["method"], config["power_on"]["ssh_port"]), ("relay", 22))
        self.assertEqual(config["power_on"]["remote_command"], "wakeonlan {mac}")

    def test_orden_al_terminar(self):
        ajustes = settings.Ajustes(self.ruta)
        ajustes.guardar_equipo(base.UUID, {"after_session": {"command": ["~/cerrar"]}})
        self.assertEqual(settings.Ajustes(self.ruta).equipo(base.UUID)["after_session"],
                         {"command": ["~/cerrar"]})
        malo = settings.normalizar_equipo({"after_session": {"command": "rm -rf /"}})
        self.assertEqual(malo["after_session"], {"command": []})

    def test_preferencia_desconocida(self):
        with self.assertRaises(ValueError):
            settings.Ajustes(self.ruta).fijar_preferencia("hosts", {})


if __name__ == "__main__":
    unittest.main()
