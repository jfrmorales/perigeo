import os
import tempfile
import unittest

import base  # noqa: F401  (ajusta sys.path)
from perigeo import moonlight

# Tal como lo escribe QSettings: comillas, escapes, @ByteArray y claves con «\».
CONF = r"""[General]
width=1280
certificate="@ByteArray(-----BEGIN CERTIFICATE-----\nMIIB\n-----END CERTIFICATE-----\n)"

[hosts]
1\apps\1\hidden=false
1\apps\1\id=881448767
1\apps\1\name=Desktop
1\apps\2\id=1093255277
1\apps\2\name="Juego \"con comillas\""
1\apps\3\hidden=true
1\apps\3\id=3
1\apps\3\name=Oculto
1\apps\10\id=4
1\apps\10\name=Pok\xe9mon
1\apps\size=4
1\hostname=pc-juegos
1\localaddress=192.0.2.10
1\localport=47989
1\mac=@ByteArray(\x2\0\x11\x22\x33\x44)
1\manualaddress=pc-juegos.example
1\manualport=48000
1\remoteaddress=192.0.2.10
1\remoteport=47989
1\uuid=11111111-2222-3333-4444-555555555555
2\hostname=Salón de Ñu
2\localaddress=192.0.2.20
2\mac="@ByteArray(\xaa;\"=\x62\x63)"
2\uuid=66666666-7777-8888-9999-000000000000
size=2
"""


class Moonlight(unittest.TestCase):
    def setUp(self):
        self.equipos = moonlight.equipos_de(moonlight.leer_ini(CONF))

    def test_varios_equipos_en_orden(self):
        self.assertEqual([e["name"] for e in self.equipos], ["pc-juegos", "Salón de Ñu"])

    def test_mac_en_bytearray(self):
        self.assertEqual(self.equipos[0]["mac"], "02:00:11:22:33:44")
        self.assertEqual(self.equipos[1]["mac"], "aa:3b:22:3d:62:63")

    def test_direcciones_sin_repetir_y_manual_primero(self):
        self.assertEqual(
            self.equipos[0]["addresses"],
            [{"host": "pc-juegos.example", "port": 48000}, {"host": "192.0.2.10", "port": 47989}],
        )
        self.assertEqual(self.equipos[1]["addresses"], [{"host": "192.0.2.20", "port": 47989}])

    def test_aplicaciones_con_comillas_acentos_y_orden_numerico(self):
        apps = self.equipos[0]["apps"]
        self.assertEqual([a["name"] for a in apps],
                         ["Desktop", 'Juego "con comillas"', "Oculto", "Pokémon"])
        self.assertTrue(apps[2]["hidden"])

    def test_bytearray_del_certificado(self):
        general = moonlight.leer_ini(CONF)["General"]
        self.assertTrue(general["certificate"].startswith("-----BEGIN CERTIFICATE-----\n"))

    def test_fichero_ausente(self):
        with tempfile.TemporaryDirectory() as home:
            self.assertEqual(moonlight.leer_equipos(home), [])

    def test_fichero_a_medias(self):
        for corte in range(0, len(CONF), 7):
            moonlight.equipos_de(moonlight.leer_ini(CONF[:corte]))

    def test_lee_flatpak_y_nativo_sin_escribir(self):
        for relativa in moonlight.RUTAS:
            with tempfile.TemporaryDirectory() as home:
                ruta = os.path.join(home, relativa)
                os.makedirs(os.path.dirname(ruta))
                with open(ruta, "w", encoding="utf-8") as f:
                    f.write(CONF)
                os.chmod(ruta, 0o400)
                self.assertEqual(len(moonlight.leer_equipos(home)), 2)
                with open(ruta, encoding="utf-8") as f:
                    self.assertEqual(f.read(), CONF)


if __name__ == "__main__":
    unittest.main()
