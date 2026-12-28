import asyncio
import os
import sys
import tempfile
import time
import unittest

import base  # noqa: F401
from perigeo import commands, launcher


def ejecutar(codigo, **opciones):
    return asyncio.run(commands.ejecutar([sys.executable, "-c", codigo], "/tmp", **opciones))


class Ordenes(unittest.TestCase):
    def test_exito_y_progreso(self):
        lineas = []
        resultado = ejecutar(
            "print('2026-01-01 10:00:00 uno'); print('\\x1b[32mdos\\x1b[0m'); print()",
            progreso=lineas.append)
        self.assertTrue(resultado["ok"])
        self.assertEqual(lineas, ["uno", "dos"])
        self.assertEqual(resultado["last"], "dos")

    def test_fallo_con_su_mensaje_de_error(self):
        resultado = ejecutar("import sys; print('algo falló', file=sys.stderr); sys.exit(3)")
        self.assertEqual((resultado["ok"], resultado["code"], resultado["last"]),
                         (False, 3, "algo falló"))

    def test_tiempo_agotado_mata_tambien_a_los_hijos(self):
        inicio = time.monotonic()
        resultado = ejecutar(
            "import subprocess,time; subprocess.Popen(['sleep','30']); time.sleep(30)", espera=0.5)
        self.assertTrue(resultado["timed_out"])
        self.assertFalse(resultado["ok"])
        self.assertLess(time.monotonic() - inicio, 5)

    def test_no_existe(self):
        resultado = asyncio.run(commands.ejecutar(["/no/existe"], "/tmp"))
        self.assertFalse(resultado["ok"])
        self.assertTrue(resultado["last"])

    def test_vacia(self):
        self.assertFalse(asyncio.run(commands.ejecutar([], "/tmp"))["ok"])

    def test_sin_shell(self):
        resultado = asyncio.run(commands.ejecutar(["echo", "$HOME; id"], "/tmp"))
        self.assertEqual(resultado["last"], "$HOME; id")

    def test_virgulilla(self):
        self.assertEqual(commands.expandir("~/x", "/casa"), "/casa/x")
        self.assertEqual(commands.expandir("a~", "/casa"), "a~")

    def test_entorno_limpio(self):
        sucio = {"PATH": os.environ["PATH"], "LD_PRELOAD": "overlay.so",
                 "LD_LIBRARY_PATH": "/tmp/_MEI", "PYTHONHOME": "/x"}
        resultado = ejecutar(
            "import os; print([os.environ.get(k) for k in "
            "('LD_PRELOAD','LD_LIBRARY_PATH','PYTHONHOME','HOME')])", entorno=sucio)
        self.assertEqual(resultado["last"], "[None, None, None, '/tmp']")

    def test_restaura_library_path_original(self):
        limpio = commands.entorno_limpio(
            {"LD_LIBRARY_PATH": "/tmp/_MEI", "LD_LIBRARY_PATH_ORIG": "/usr/lib"}, "/casa")
        self.assertEqual(limpio["LD_LIBRARY_PATH"], "/usr/lib")


class Lanzador(unittest.TestCase):
    """El guion de verdad, con un `moonlight` falso en el PATH."""

    def lanzar(self, variables):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = launcher.instalar(carpeta)
            falso = os.path.join(carpeta, "moonlight")
            with open(falso, "w") as f:
                f.write('#!/bin/sh\nfor a in "$@"; do printf "[%s]" "$a"; done\necho fin\n')
            os.chmod(falso, 0o755)
            entorno = {"PATH": f"{carpeta}:/usr/bin:/bin", **variables}
            return asyncio.run(commands.ejecutar([ruta], carpeta, entorno=entorno))["last"]

    def test_transmitir(self):
        import base64

        def b64(texto):
            return base64.b64encode(texto.encode()).decode()

        salida = self.lanzar({"PERIGEO_HOST": b64("192.0.2.10"),
                              "PERIGEO_APP": b64("Juego \"raro\" $x; ñ")})
        self.assertEqual(salida, '[stream][192.0.2.10][Juego "raro" $x; ñ]fin')

    def test_solo_abrir(self):
        self.assertEqual(self.lanzar({}), "fin")


if __name__ == "__main__":
    unittest.main()
