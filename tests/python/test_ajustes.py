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
        self.assertEqual(ajustes.preferencias(), {"selected": "", "shortcut": None})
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
        self.assertEqual(settings.Ajustes(self.ruta).preferencias(),
                         {"selected": "", "shortcut": None})

    def test_preferencia_desconocida(self):
        with self.assertRaises(ValueError):
            settings.Ajustes(self.ruta).fijar_preferencia("hosts", {})


if __name__ == "__main__":
    unittest.main()
