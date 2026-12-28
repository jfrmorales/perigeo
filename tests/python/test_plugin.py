"""main.py con un módulo `decky` falso, y los módulos de Python que se pueden usar."""

import ast
import asyncio
import importlib.util
import logging
import os
import sys
import tempfile
import types
import unittest

import base

# El Python de Decky solo trae lo que su empaquetado incluye. Añadir algo aquí
# exige comprobarlo en la Deck (ver docs/HALLAZGOS.md).
PERMITIDOS = {"asyncio", "http", "json", "os", "re", "signal", "socket", "decky", "perigeo"}


class Plugin(unittest.TestCase):
    def test_importaciones(self):
        ficheros = [os.path.join(base.RAIZ, "main.py")]
        paquete = os.path.join(base.RAIZ, "py_modules", "perigeo")
        ficheros += [os.path.join(paquete, f) for f in os.listdir(paquete) if f.endswith(".py")]
        for ruta in ficheros:
            with open(ruta, encoding="utf-8") as f:
                arbol = ast.parse(f.read())
            for nodo in ast.walk(arbol):
                if isinstance(nodo, ast.Import):
                    nombres = [a.name for a in nodo.names]
                elif isinstance(nodo, ast.ImportFrom) and nodo.level == 0:
                    nombres = [nodo.module]
                else:
                    continue
                for nombre in nombres:
                    self.assertIn(nombre.split(".")[0], PERMITIDOS, ruta)

    def test_metodos(self):
        with tempfile.TemporaryDirectory() as carpeta:
            falso = types.ModuleType("decky")
            falso.DECKY_USER_HOME = carpeta
            falso.DECKY_PLUGIN_SETTINGS_DIR = os.path.join(carpeta, "ajustes")
            falso.DECKY_PLUGIN_RUNTIME_DIR = os.path.join(carpeta, "datos")
            falso.logger = logging.getLogger("prueba")
            sys.modules["decky"] = falso
            self.addCleanup(sys.modules.pop, "decky")
            ruta = os.path.join(base.RAIZ, "main.py")
            spec = importlib.util.spec_from_file_location("main", ruta)
            modulo = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(modulo)
            plugin = modulo.Plugin()

            async def guion():
                self.assertEqual(await plugin.get_hosts(), [])
                with self.assertRaises(ValueError):
                    await plugin.power_on(base.UUID)
                self.assertTrue(os.access(await plugin.get_launcher(), os.X_OK))
                await plugin.set_pref("selected", base.UUID)
                self.assertEqual((await plugin.get_prefs())["selected"], base.UUID)
                self.assertTrue((await plugin.run_after_session(base.UUID))["ok"])
                self.assertFalse(await plugin.is_busy())
                await plugin._unload()

            asyncio.run(guion())


if __name__ == "__main__":
    unittest.main()
